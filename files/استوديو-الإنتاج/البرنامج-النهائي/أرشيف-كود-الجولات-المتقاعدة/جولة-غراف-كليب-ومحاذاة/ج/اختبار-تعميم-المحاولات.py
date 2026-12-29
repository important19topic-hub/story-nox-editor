#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس تعميم كاشف المحاولات: مجموعة محتجزة جديدة + عينة الضبط الأصلية.

الاستعمال: python3 اختبار-تعميم-المحاولات.py قبل|بعد
- يتحقق أن لا جملة محتجزة تتقاطع (بعد التطبيع) مع جمل الضبط/العينة.
- إيجابي = اقتراح قص فعلي من detect_retakes (علم مراجعة لا يُحسب قصًا).
- يكتب نتائج-<وسم>.json بجانبه ويطبع الخلاصة والأخطاء.
- بوسم «بعد» يؤكد: FP محتجزة <= 1، ولا تراجع على الضبط 32 (FP=FN=0)،
  وauto_delete=False دائمًا.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "البرنامج-النهائي",
                      "محاولات-وغراف-معزول.py")


def load_module():
    spec = importlib.util.spec_from_file_location("retakes_mod", MODULE)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["retakes_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def evaluate(mod, pairs):
    tp = fp = fn = tn = 0
    rows = []
    for p in pairs:
        a, b, gap, label = p["أ"], p["ب"], p["فاصل"], p["محاولة"]
        sents = [{"start": 0.0, "end": 2.0, "text": a},
                 {"start": 2.0 + gap, "end": 4.0 + gap, "text": b}]
        res = mod.detect_retakes(sents)
        pred = bool(res["proposals"])
        assert res["auto_delete"] is False
        assert all(x["auto_delete"] is False for x in res["proposals"])
        sim = mod.pair_similarity(a, b)
        kind = ("TP" if pred and label else "FP" if pred else
                "FN" if label else "TN")
        tp += kind == "TP"; fp += kind == "FP"
        fn += kind == "FN"; tn += kind == "TN"
        rows.append({"أ": a, "ب": b, "فاصل": gap, "محاولة": label,
                     "صنف": p.get("صنف", ""), "نتيجة": kind,
                     "درجة": sim["score"], "عقوبات": sim["penalties"],
                     "مفاهيم_مشتركة": sim["shared_concepts"],
                     "أعلام_مراجعة": len(res["review_flags"])})
    n = len(pairs)
    return {"أزواج": n, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
            "دقة_الاقتراح": round(tp / (tp + fp), 4) if tp + fp else 1.0,
            "استدعاء": round(tp / (tp + fn), 4) if tp + fn else 1.0,
            "معدل_إنذار_كاذب": round(fp / (fp + tn), 4) if fp + tn else 0.0,
            "صفوف": rows}


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "قبل"
    mod = load_module()
    with open(os.path.join(HERE, "مجموعة-محتجزة.json"),
              encoding="utf-8") as f:
        held = json.load(f)["أزواج"]
    # لا تقاطع جمل مع الضبط ولا عينة التفريغ (بعد التطبيع)
    tuning_sents = set()
    for a, b, _g, _l in mod.LABELED_PAIRS:
        tuning_sents.add(mod.normalize(a)); tuning_sents.add(mod.normalize(b))
    for s in mod.SAMPLE_TRANSCRIPT:
        tuning_sents.add(mod.normalize(s["text"]))
    overlap = [s for p in held for s in (p["أ"], p["ب"])
               if mod.normalize(s) in tuning_sents]
    assert not overlap, f"تقاطع مع عينة الضبط: {overlap}"
    held_sents = [mod.normalize(s) for p in held for s in (p["أ"], p["ب"])]
    # تكرار داخل المحتجزة مسموح فقط لزوج اللازمة البعيدة (نفس الجملة مرتين)
    dupes = len(held_sents) - len(set(held_sents))

    tuning_pairs = [{"أ": a, "ب": b, "فاصل": g, "محاولة": l, "صنف": "ضبط"}
                    for a, b, g, l in mod.LABELED_PAIRS]
    held_res = evaluate(mod, held)
    tune_res = evaluate(mod, tuning_pairs)
    out = {"وسم": tag, "تقاطع_مع_الضبط": 0,
           "جمل_مكررة_داخل_المحتجزة": dupes,
           "محتجزة": held_res, "ضبط": tune_res}
    path = os.path.join(HERE, f"نتائج-{tag}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for name, r in (("محتجزة", held_res), ("ضبط", tune_res)):
        print(f"{name}: {r['أزواج']} زوجًا TP{r['TP']} FP{r['FP']} "
              f"FN{r['FN']} TN{r['TN']} دقة={r['دقة_الاقتراح']} "
              f"استدعاء={r['استدعاء']} إنذار_كاذب={r['معدل_إنذار_كاذب']}")
    for r in held_res["صفوف"]:
        if r["نتيجة"] in ("FP", "FN"):
            print(f"  {r['نتيجة']} [{r['صنف']}] درجة={r['درجة']} "
                  f"«{r['أ']}» ← «{r['ب']}» عقوبات={r['عقوبات']}")
    print("كُتب:", path)
    if tag == "بعد":
        assert held_res["FP"] <= 1, "FP المحتجزة أعلى من 1"
        assert tune_res["FP"] == 0 and tune_res["FN"] == 0, "تراجع على الضبط"
        assert held_res["TP"] >= 24, "استدعاء المحتجزة منخفض جدًا"
        print("تأكيدات بعد: ناجحة (FP<=1، لا تراجع ضبط، TP>=24)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
