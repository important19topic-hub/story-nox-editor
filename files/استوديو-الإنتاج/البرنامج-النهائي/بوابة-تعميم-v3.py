#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-تعميم-v3.py — بوابة تعميم v3 (تدريب-واقعي-أصعب.py: محاولات/
صمت/محاذاة) على بذور وخطط محتجزة جديدة لم تُستخدم في ضبط v3.

الخطط الأربع والأزواج الـ24 والبذور أدناه كُتبت لهذه البوابة فقط
(قصص/مفردات/صياغات جديدة: بئر قرية، محطة مهجورة، مزرعة جد، شقة
جيران) ولم تُشغَّل عليها أي نسخة من v3 قبل تثبيت هذا الملف.
المعايير CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256 للخطط+
الأزواج+المعايير+البذور تُحفظ في النتائج؛ أي تعديل لاحق عليها
يغيّر البصمة ويُلزم إعادة تشغيل البوابة (وضع «اختبار» يتحقق).

المقارنة بالقائم على نفس الخام الموسوم:
- محاولات: detect_retakes (قائم) مقابل detect_retakes_v3، على
  جمل الخطط بتوقيتها المرجعي + أزواج زوجية عند عتبة 0.55.
- صمت: propose_silence_cuts (قائم) مقابل propose_silence_cuts_v3
  (إصابة الصمت الطويل >=2.5ث + القيادي، وأكل الكلام بالثواني).
- محاذاة بلا مراسٍ: align_with_guard (قلب align_realistic في
  مسار --align-script القائم) مقابل align_harder robust.
- محاذاة بمراسٍ: align_with_guard بمراسٍ جمل (نوافذ مرجعية
  بحشوة كابشن: -0.12/+0.30ث) مقابل مرشّح الافتراضي
  align_harder_default بنفس المراسٍ — وهو ما سيُفرض في
  --align-script إن نجحت البوابة، فتُبوَّب الصيغة المفرضة نفسها.

قرار الفرض: نجاح كل المعايير = v3 افتراضيًا في --align-script
و«محاولات» مع مفتاح رجوع --no-v3. أي فشل = لا فرض، وتوثيق
الفشل بالأرقام. كل الاقتراحات auto_delete=False باعتماد بشري؛
لا حذف آلي ولا نشر ولا مدفوع ولا B-roll.
حدود: فورمانت مركّب معلوم التوقيت ليس راويًا بشريًا؛ الأرقام
دليل تعميم داخل هذا النموذج لا إثبات جودة نشر.

CLI: تشغيل (بوابة كاملة + نتائج JSON/TXT، خروج 0 نجاح/1 فشل)
     اختبار (تحقق بصمة + اتساق افتراضيات برنامج.py مع الحكم)
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_JSON = os.path.join(HERE, "نتائج-بوابة-تعميم-v3.json")
RESULTS_TXT = os.path.join(HERE, "تقرير-بوابة-تعميم-v3.txt")

# =====================================================================
# خطط محتجزة جديدة (لم تُستخدم في الضبط) — kind كما في وحدة v3:
# propose_cut_retake تُقترح، وكل ما عداها يُبقى (keep/تعثر/اعتراض)
# =====================================================================
GATE_PLANS = {
    "بير-القرية": {"seed": 20270301, "lead": 1.5, "plan": [
        ("وصلت بئر القرية قبل المغرب ولقيت الحبل مقطوع",
         "propose_cut_retake", 0.8),
        ("وصلت إلى بير القرية قبل الغروب وكان الحبل مقطوعا",
         "keep", 0.6),
        ("نظرت داخل البئر فشفت ماء أسود يتحرك ببطء", "keep", 3.2),
        ("سمعت صوت طفل ينادي من تحت", "propose_cut_retake", 0.6),
        ("يعني لحظة", "keep_interjection", 0.5),
        ("سمعت صوت طفل يناديني من تحت الأرض ويبكي", "keep", 0.7),
        ("رجعت خطوة رجعت خطوة وقلبي يدق بقوة", "keep_stumble", 2.7),
        ("حاولت أرفع الحبل فوجدته ثقيلا", "propose_cut_retake", 0.9),
        ("حاولت رفع الحبل ولقيته ثقيل ما يتحرك", "keep", 0.6),
        ("عديت آثار أقدام حول البئر أربع مرات", "keep", 0.5),
        ("عديت آثار أقدام حول البئر خمس مرات", "keep", 0.5),
        ("هربت نحو الطريق وما التفت وراي أبدا", "keep", 0.0),
    ]},
    "محطة-مهجورة": {"seed": 20270317, "lead": 1.1, "plan": [
        ("دخلت المحطة القديمة وسمعت صفير", "propose_cut_retake", 0.7),
        ("دخلت المحطة المهجورة وسمعت صفير قطار بعيد", "keep", 0.6),
        ("وقفت على الرصيف أطالع السكة الفاضية في الظلام",
         "keep", 3.6),
        ("شفت رجل واقف عند آخر عربة", "propose_cut_retake", 0.8),
        ("لمحت شخصا ثابتا قرب آخر عربة في القطار", "keep", 0.6),
        ("ناديت عليه مرتين فما التفت ولا رد", "keep", 0.6),
        ("مشيت صوب العربة ويدي ترتجف", "propose_cut_retake", 0.6),
        ("لا لحظة", "keep_interjection", 0.5),
        ("مشيت نحو العربة ويدي ترتجف من الخوف", "keep", 0.7),
        ("سمعت خطوات خطوات تقترب من ورا الجدار",
         "keep_stumble", 2.9),
        ("فتحت باب العربة وشفت مقعدا فارغا", "keep", 0.5),
        ("ما فتحت باب العربة ولا شفت المقعد", "keep", 0.5),
        ("رجعت أركض صوب بوابة المحطة قبل الفجر", "keep", 0.0),
    ]},
    "مزرعة-الجد": {"seed": 20270402, "lead": 1.8, "plan": [
        ("وصلت مزرعة جدي آخر الليل ولقيت البوابة مفتوحة",
         "propose_cut_retake", 0.8),
        ("وصلت إلى مزرعة الجد آخر الليل وكانت البوابة مفتوحة "
         "على وسعها", "keep", 0.6),
        ("سمعت نباح كلب بعيد ثم سكت فجأة", "keep", 3.0),
        ("فتحت باب المخزن وشفت", "propose_cut_retake", 0.7),
        ("طيب فتحت باب المخزن وشفت صندوقا مغطى بالتراب",
         "keep", 0.6),
        ("رفعت الغطاء ببطء ولقيت صورا قديمة لعائلتي", "keep", 0.6),
        ("حاولت أشغل المصباح فلقِيته مطفي", "propose_cut_retake", 0.9),
        ("حاولت تشغيل الكشاف فوجدته مطفيا تماما", "keep", 0.6),
        ("ثم انطفأ نور الحوش نور الحوش كله مرة وحدة",
         "keep_stumble", 2.6),
        ("سمعت صوت جدتي تناديني من المطبخ", "keep", 0.5),
        ("سمعت صوت جدي يناديني من المطبخ", "keep", 0.5),
        ("طلعت من المزرعة وما رجعت لها بعد تلك الليلة",
         "keep", 0.0),
    ]},
    "شقة-الجيران": {"seed": 20270419, "lead": 1.25, "plan": [
        ("سكنت شقة جديدة فوق شقة الجيران", "propose_cut_retake", 0.8),
        ("انتقلت إلى شقة جديدة فوق شقة الجيران تماما", "keep", 0.6),
        ("كل ليلة أسمع كرسي يتحرك فوق راسي", "keep", 3.3),
        ("طلعت الدرج وناديت جارنا", "propose_cut_retake", 0.6),
        ("يعني لحظة", "keep_interjection", 0.5),
        ("صعدت السلم وناديت جارنا فما فتح الباب", "keep", 0.6),
        ("رجعت شقتي وقفلت الباب بالمفتاح مرتين", "keep", 0.6),
        ("شفت ظل رجل يمر تحت باب الشقة", "propose_cut_retake", 0.9),
        ("لمحت خيال شخص يمر أسفل باب الشقة ببطء", "keep", 0.6),
        ("وقفت مكاني وقفت مكاني ما أقدر أتحرك", "keep_stumble", 2.8),
        ("جلست في المجلس أطالع التلفزيون", "keep", 0.5),
        ("جلست في المجلس وسمعت طرقا خفيفا على الحائط",
         "keep", 0.5),
        ("من يومها صرت أنام والنور شغال طول الليل", "keep", 0.0),
    ]},
}

# أزواج زوجية جديدة: (أ، ب، محاولة؟، سلبي شديد؟) — الشديد اختلاف
# رقم/شخص/نفي/قطبية/زمن/سؤال/مكان/ضمير/طقس/شيء يجب ألا يُقترح أبدًا
GATE_PAIRS = [
    ("رجعت البيت ولقيت الباب مسكر",
     "رجعت إلى الدار فوجدت الباب مغلقا", True, False),
    ("سمعت خطوات ورا الجدار بالليل",
     "وصلني حس أقدام خلف الحائط في الليل", True, False),
    ("فتحت صندوق أمي القديم وشفت",
     "فتحت صندوق أمي العتيق وشفت رسائل صفرا", True, False),
    ("نمت بدري وصحيت على طرق الباب",
     "رقدت مبكرا واستيقظت على خبط الباب", True, False),
    ("حاولت أقفل الشباك فلقِيته مكسور",
     "حاولت قفل النافذة فوجدتها مكسورة", True, False),
    ("مشيت صوب البير وحدي",
     "لا لحظة مشيت نحو البير وحدي بالظلام", True, False),
    ("شفت عيون تلمع في الظلام",
     "لمحت عيونا تبرق وسط العتمة", True, False),
    ("ركضت أهرب من الكلب اللي ينبح",
     "جريت هاربا من الكلب النباح وراي", True, False),
    ("قعدت أنتظر أخوي عند المحطة",
     "جلست أستنى أخي قرب المحطة", True, False),
    ("طاح الجوال من يدي وانكسرت شاشته",
     "سقط الهاتف من كفي وتحطمت شاشته", True, False),
    ("سمعت همس يردد اسمي من القبو",
     "وصلني وشوشة تكرر اسمي من البدروم", True, False),
    ("دخلت الحمام ولقيت المراية مكسورة",
     "دخلت دورة المياه فوجدت المرآة محطمة", True, False),
    ("سمعت الطرق ثلاث مرات ورا بعض",
     "سمعت الطرق خمس مرات ورا بعض", False, True),
    ("شفت أختي واقفة عند الباب",
     "شفت أخي واقفا عند الباب", False, True),
    ("رجعت البيت قبل المغرب",
     "ما رجعت البيت قبل المغرب", False, True),
    ("كان نور المجلس شغال طول الليل",
     "كان نور المجلس مطفي طول الليل", False, True),
    ("وصلنا القرية يوم الجمعة بالليل",
     "وصلنا القرية يوم السبت بالليل", False, True),
    ("هل طرق أحد الباب قبل شوي",
     "طرق أحد الباب قبل شوي ثم اختفى في الظلام", False, True),
    ("نمت في غرفة أخوي ذيك الليلة",
     "نمت في مجلس البيت ذيك الليلة", False, True),
    ("هي اللي نادتني من فوق",
     "هو اللي ناداني من فوق", False, True),
    ("كان الجو مطر والهوا قوي",
     "كان الجو صحو والهوا هادي", False, True),
    ("لقيت مفتاحا قديما تحت السجادة",
     "لقيت سكينا قديمة تحت السجادة", False, True),
    ("وصلت الحوش ووقفت عند السيارة",
     "وصلت الحوش ثم دخلت البيت وسمعت صراخا من فوق",
     False, False),
    ("فتحت باب الحوش وطلعت",
     "فتحت باب الحوش وطلعت أركض صوب الشارع وأنا أصرخ",
     False, False),
]

# =====================================================================
# معايير معلنة قبل التشغيل — نجاحها كلها شرط فرض v3 افتراضيًا
# =====================================================================
CRITERIA = {
    "plans_retakes_v3_fn_max": 0,          # كل محاولات الخطط تُقترح
    "plans_retakes_v3_fp_max": 0,          # ولا اقتراح قص خاطئ واحد
    "plans_retakes_v3_f1_gte_old": True,
    "pairs_v3_tp_min_of_12": 10,
    "pairs_v3_fp_max_of_12": 1,
    "pairs_severe_fp_max": 0,              # سلبي شديد لا يُقترح أبدًا
    "pairs_v3_tp_gte_old": True,
    "pairs_v3_fp_lte_old": True,
    "silence_v3_all_long_hit": True,       # قيادي + كل صمت >=2.5ث
    "silence_v3_speech_eaten_per_plan_max_s": 0.05,
    "silence_v3_hit_gte_old": True,
    "align_v3_mae_per_plan_max_s": 0.085,
    "align_v3_mae_mean_lte_old_mean": True,
    "align_v3_mae_worst_lte_old_worst": True,
    "align_v3_within100_mean_gte_old_minus": 0.02,
    "align_anchored_v3_mae_per_plan_max_s": 0.09,
    "align_anchored_v3_mae_mean_lte_old_plus_s": 0.01,
    "align_anchored_no_fallback": True,    # مرشّح الفرض يعمل فعلًا
    "auto_delete_any": False,
}


def fingerprint():
    payload = json.dumps(
        {"plans": GATE_PLANS, "pairs": GATE_PAIRS,
         "criteria": CRITERIA},
        ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        path = os.path.join(HERE, filename)
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _pair_metrics(pairs, fn):
    tp = fp = fn_ = tn = severe_fp = 0
    rows = []
    for a, b, is_retake, severe in pairs:
        score = fn(a, b)["score"]
        pred = score >= 0.55
        if pred and is_retake:
            tp += 1
        elif pred:
            fp += 1
            severe_fp += 1 if severe else 0
        elif is_retake:
            fn_ += 1
        else:
            tn += 1
        rows.append({"a": a, "b": b, "retake": is_retake,
                     "severe_negative": severe,
                     "score": score, "pred": pred})
    return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
            "severe_fp": severe_fp, "n": len(pairs)}, rows


def _f1(m):
    denom = 2 * m["tp"] + m["fp"] + m["fn"]
    return round(2 * m["tp"] / denom, 4) if denom else 0.0


def run_gate():
    v3 = _load("gate_v3", "تدريب-واقعي-أصعب.py")
    ret = v3._retakes()
    real = v3._realistic()
    plans_out = {}
    agg = {"ret_old": {"tp": 0, "fp": 0, "fn": 0},
           "ret_v3": {"tp": 0, "fp": 0, "fn": 0},
           "sil_old_hit": 0, "sil_v3_hit": 0, "sil_long": 0,
           "mae_old": [], "mae_v3": [], "w100_old": [],
           "w100_v3": [], "mae_anchor_old": [],
           "mae_anchor_v3": [], "anchor_fallbacks": 0}
    for name, spec in GATE_PLANS.items():
        ev = v3.evaluate_plan(spec["plan"], spec["seed"],
                              lead=spec["lead"], label=name)
        data = ev.pop("_data")
        ev.pop("_new")
        utts, ref = data["utterances"], data["words_ref"]
        script = "\n".join(u["text"] for u in utts)
        # محاذاة بمراسٍ: نوافذ مرجعية بحشوة كابشن معلنة
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        old_aw, _gm, _d = real.align_with_guard(
            script, data["realistic"], anchors_ext=anchors)
        v3_aw, v3_ameta = v3.align_harder_default(
            script, data["realistic"], anchors=anchors)
        ev["alignment_anchored_before"] = real.timing_metrics(
            old_aw, ref)
        ev["alignment_anchored_after"] = real.timing_metrics(
            v3_aw, ref)
        ev["alignment_anchored_method_after"] = v3_ameta.get("method")
        ev["alignment_anchored_fallback"] = (
            v3_ameta.get("method") == "v3_fallback_align_with_guard")
        plans_out[name] = ev
        for key, src in (("ret_old", ev["retakes_before"]),
                         ("ret_v3", ev["retakes_after"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        agg["sil_old_hit"] += ev["silence_before"]["hit"]
        agg["sil_v3_hit"] += ev["silence_after"]["hit"]
        agg["sil_long"] += ev["silence_after"]["long_pauses"]
        agg["mae_old"].append(ev["alignment_before"]["mae_start_s"])
        agg["mae_v3"].append(ev["alignment_after"]["mae_start_s"])
        agg["w100_old"].append(ev["alignment_before"]["within_100ms"])
        agg["w100_v3"].append(ev["alignment_after"]["within_100ms"])
        agg["mae_anchor_old"].append(
            ev["alignment_anchored_before"]["mae_start_s"])
        agg["mae_anchor_v3"].append(
            ev["alignment_anchored_after"]["mae_start_s"])
        agg["anchor_fallbacks"] += 1 if ev[
            "alignment_anchored_fallback"] else 0
        print(f"[{name}] محاولات v3 TP{ev['retakes_after']['tp']} "
              f"FP{ev['retakes_after']['fp']} "
              f"FN{ev['retakes_after']['fn']} | صمت "
              f"{ev['silence_after']['hit']}/"
              f"{ev['silence_after']['long_pauses']} | MAE "
              f"{ev['alignment_before']['mae_start_s']}←"
              f"{ev['alignment_after']['mae_start_s']} | مراسٍ "
              f"{ev['alignment_anchored_before']['mae_start_s']}←"
              f"{ev['alignment_anchored_after']['mae_start_s']}",
              flush=True)
    pairs_old, _ = _pair_metrics(GATE_PAIRS, ret.pair_similarity)
    pairs_v3, pair_rows = _pair_metrics(GATE_PAIRS,
                                        v3.pair_similarity_v3)
    mean = lambda xs: round(sum(xs) / len(xs), 4)
    summary = {
        "plans_retakes_old": {**agg["ret_old"],
                              "f1": _f1(agg["ret_old"])},
        "plans_retakes_v3": {**agg["ret_v3"],
                             "f1": _f1(agg["ret_v3"])},
        "pairs_old": pairs_old, "pairs_v3": pairs_v3,
        "silence_old_hit": agg["sil_old_hit"],
        "silence_v3_hit": agg["sil_v3_hit"],
        "silence_long_total": agg["sil_long"],
        "silence_v3_speech_eaten_max_s": max(
            p["silence_after"]["speech_eaten_s"]
            for p in plans_out.values()),
        "align_mae_old_mean_s": mean(agg["mae_old"]),
        "align_mae_v3_mean_s": mean(agg["mae_v3"]),
        "align_mae_old_worst_s": max(agg["mae_old"]),
        "align_mae_v3_worst_s": max(agg["mae_v3"]),
        "align_within100_old_mean": mean(agg["w100_old"]),
        "align_within100_v3_mean": mean(agg["w100_v3"]),
        "align_anchored_mae_old_mean_s": mean(agg["mae_anchor_old"]),
        "align_anchored_mae_v3_mean_s": mean(agg["mae_anchor_v3"]),
        "align_anchored_mae_v3_worst_s": max(agg["mae_anchor_v3"]),
        "align_anchored_fallbacks": agg["anchor_fallbacks"],
        "auto_delete_any": any(p["auto_delete_any"]
                               for p in plans_out.values()),
    }
    c = CRITERIA
    checks = [
        ("خطط محاولات v3 بلا FN",
         summary["plans_retakes_v3"]["fn"]
         <= c["plans_retakes_v3_fn_max"],
         summary["plans_retakes_v3"]),
        ("خطط محاولات v3 بلا FP",
         summary["plans_retakes_v3"]["fp"]
         <= c["plans_retakes_v3_fp_max"],
         summary["plans_retakes_v3"]),
        ("خطط محاولات F1 v3 >= قائم",
         summary["plans_retakes_v3"]["f1"]
         >= summary["plans_retakes_old"]["f1"],
         [summary["plans_retakes_old"]["f1"],
          summary["plans_retakes_v3"]["f1"]]),
        ("أزواج TP v3 >= 10/12",
         pairs_v3["tp"] >= c["pairs_v3_tp_min_of_12"], pairs_v3),
        ("أزواج FP v3 <= 1/12",
         pairs_v3["fp"] <= c["pairs_v3_fp_max_of_12"], pairs_v3),
        ("أزواج سلبية شديدة FP=0",
         pairs_v3["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_v3),
        ("أزواج TP v3 >= قائم", pairs_v3["tp"] >= pairs_old["tp"],
         [pairs_old, pairs_v3]),
        ("أزواج FP v3 <= قائم", pairs_v3["fp"] <= pairs_old["fp"],
         [pairs_old, pairs_v3]),
        ("صمت v3 يصيب كل الطويل",
         summary["silence_v3_hit"] == summary["silence_long_total"],
         [summary["silence_v3_hit"], summary["silence_long_total"]]),
        ("صمت v3 أكل كلام <= 0.05ث/خطة",
         summary["silence_v3_speech_eaten_max_s"]
         <= c["silence_v3_speech_eaten_per_plan_max_s"],
         summary["silence_v3_speech_eaten_max_s"]),
        ("صمت v3 إصابة >= قائم",
         summary["silence_v3_hit"] >= summary["silence_old_hit"],
         [summary["silence_old_hit"], summary["silence_v3_hit"]]),
        ("محاذاة MAE v3 <= 0.085ث/خطة",
         summary["align_mae_v3_worst_s"]
         <= c["align_v3_mae_per_plan_max_s"],
         summary["align_mae_v3_worst_s"]),
        ("محاذاة MAE متوسط v3 <= قائم",
         summary["align_mae_v3_mean_s"]
         <= summary["align_mae_old_mean_s"],
         [summary["align_mae_old_mean_s"],
          summary["align_mae_v3_mean_s"]]),
        ("محاذاة MAE أسوأ v3 <= أسوأ قائم",
         summary["align_mae_v3_worst_s"]
         <= summary["align_mae_old_worst_s"],
         [summary["align_mae_old_worst_s"],
          summary["align_mae_v3_worst_s"]]),
        ("محاذاة within100 v3 >= قائم-0.02",
         summary["align_within100_v3_mean"]
         >= summary["align_within100_old_mean"]
         - c["align_v3_within100_mean_gte_old_minus"],
         [summary["align_within100_old_mean"],
          summary["align_within100_v3_mean"]]),
        ("محاذاة مراسٍ MAE v3 <= 0.09ث/خطة",
         summary["align_anchored_mae_v3_worst_s"]
         <= c["align_anchored_v3_mae_per_plan_max_s"],
         summary["align_anchored_mae_v3_worst_s"]),
        ("محاذاة مراسٍ متوسط v3 <= قائم+0.01",
         summary["align_anchored_mae_v3_mean_s"]
         <= summary["align_anchored_mae_old_mean_s"]
         + c["align_anchored_v3_mae_mean_lte_old_plus_s"],
         [summary["align_anchored_mae_old_mean_s"],
          summary["align_anchored_mae_v3_mean_s"]]),
        ("محاذاة مراسٍ بلا رجوع للحارس",
         summary["align_anchored_fallbacks"] == 0,
         summary["align_anchored_fallbacks"]),
        ("لا حذف آلي", summary["auto_delete_any"] is False,
         summary["auto_delete_any"]),
    ]
    passed = all(ok for _n, ok, _d in checks)
    result = {
        "gate": "بوابة تعميم v3 على بذور وخطط محتجزة جديدة",
        "fingerprint_sha256": fingerprint(),
        "criteria_declared": CRITERIA,
        "seeds": {k: v["seed"] for k, v in GATE_PLANS.items()},
        "leads": {k: v["lead"] for k, v in GATE_PLANS.items()},
        "plans": plans_out, "pairs_rows_v3": pair_rows,
        "summary": summary,
        "checks": [{"name": n, "pass": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("فرض v3 افتراضيًا في --align-script و«محاولات» "
                     "مع مفتاح رجوع --no-v3" if passed else
                     "لا فرض: بقي القائم افتراضيًا وv3 خلف --v3؛ "
                     "الفشل موثّق بالأرقام أعلاه"),
        "limits": "فورمانت مركّب لا راوٍ بشري، VAD/محاذاة خوارزمية "
                  "بلا نموذج عصبي/فونيمي، لا سماع بشري ولا فحص "
                  "هاتف، غير جاهز لاعتماد نشر؛ اقتراحات فقط "
                  "auto_delete=False باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة تعميم v3 (بذور وخطط محتجزة جديدة، "
             "معايير معلنة قبل التشغيل)",
             "=" * 64,
             f"بصمة الخطط+الأزواج+المعايير: {result['fingerprint_sha256']}",
             f"بذور: {result['seeds']}"]
    for name, ev in plans_out.items():
        rb, ra = ev["retakes_before"], ev["retakes_after"]
        sb, sa = ev["silence_before"], ev["silence_after"]
        ab, aa = ev["alignment_before"], ev["alignment_after"]
        xb, xa = (ev["alignment_anchored_before"],
                  ev["alignment_anchored_after"])
        lines += [
            f"[{name}] مدة {ev['duration_s']}ث بذرة {ev['seed']}",
            f"  محاولات TP/FP/FN: {rb['tp']}/{rb['fp']}/{rb['fn']} "
            f"← {ra['tp']}/{ra['fp']}/{ra['fn']}",
            f"  صمت طويل: {sb['hit']}/{sb['long_pauses']} "
            f"(أكل {sb['speech_eaten_s']}ث) ← "
            f"{sa['hit']}/{sa['long_pauses']} "
            f"(أكل {sa['speech_eaten_s']}ث)",
            f"  محاذاة MAE بداية: {ab['mae_start_s']}ث ← "
            f"{aa['mae_start_s']}ث (within100: "
            f"{ab['within_100ms']} ← {aa['within_100ms']})",
            f"  محاذاة بمراسٍ MAE: {xb['mae_start_s']}ث ← "
            f"{xa['mae_start_s']}ث ({ev['alignment_anchored_method_after']})"]
    lines.append(f"أزواج زوجية قائم: {pairs_old}")
    lines.append(f"أزواج زوجية v3: {pairs_v3}")
    lines.append(f"ملخص: {json.dumps(summary, ensure_ascii=False)}")
    for n, ok, d in checks:
        lines.append(f"[{'ناجح' if ok else 'فاشل'}] {n} — {d}")
    lines.append(f"الحكم: {'نجاح' if passed else 'فشل'} — "
                 f"{result['decision']}")
    lines.append("حدود: " + result["limits"])
    with open(RESULTS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return result


def run_consistency_tests():
    """اختبار اتساق: بصمة النتائج = الحالية، وافتراضيات برنامج.py
    تطابق حكم البوابة (فرض عند النجاح فقط، ورجوع --no-v3 يعمل)."""
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:400]})

    if not os.path.isfile(RESULTS_JSON):
        chk("results_exist", False, "شغّل: بوابة-تعميم-v3.py تشغيل")
        return {"passed": 0, "total": 1, "all_pass": False,
                "checks": checks}
    with open(RESULTS_JSON, encoding="utf-8") as f:
        result = json.load(f)
    chk("fingerprint_matches_declared",
        result.get("fingerprint_sha256") == fingerprint(),
        result.get("fingerprint_sha256"))
    chk("no_auto_delete_in_results",
        result["summary"]["auto_delete_any"] is False)
    prog = _load("gate_program", "برنامج.py")
    opts = prog.normalize_export_options(
        align_script_path=os.path.join(HERE, "دليل-التشغيل.txt"))
    expect_v3 = bool(result["passed"])
    # نجاح البوابة وحده يفرض v3 افتراضيًا؛ عند فشلها يجب أن يبقى
    # الافتراضي هو القائم (لا align_v3 مفعّلًا) وv3 اختياريًا فقط
    chk("align_script_default_matches_gate",
        bool(opts.get("align_v3", False)) is expect_v3,
        opts.get("align_v3"))
    if expect_v3:
        opts_off = prog.normalize_export_options(
            align_script_path=os.path.join(HERE, "دليل-التشغيل.txt"),
            align_v3=False)
        chk("align_v3_opt_out_recorded",
            opts_off.get("align_v3") is False,
            opts_off.get("align_v3"))
    # محاولات عبر CLI الحقيقي: افتراضي مقابل --no-v3 مقابل --v3
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "حاولت فتح الباب فوجدته مقفلا"},
        {"start": 2.8, "end": 5.0,
         "text": "حاولت أفتح الباب ولقيته مقفل من داخل بإحكام"}]
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "تفريغ.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(sents, f, ensure_ascii=False)
        outs = {}
        variants = [("default", []), ("v3", ["--v3"])]
        if expect_v3:      # مفتاح الرجوع يُشترط عند الفرض فقط
            variants.append(("no_v3", ["--no-v3"]))
        for label, extra in variants:
            r = subprocess.run(
                [sys.executable, os.path.join(HERE, "برنامج.py"),
                 "محاولات", path] + extra,
                capture_output=True, text=True, timeout=300)
            outs[label] = (r.returncode,
                           json.loads(r.stdout) if r.stdout.strip()
                           else {})
    def n_props(out):
        return len(out[1].get("proposals", []))
    chk("retakes_cli_all_exit_0",
        all(v[0] == 0 for v in outs.values()),
        {k: v[0] for k, v in outs.items()})
    chk("retakes_v3_flag_proposes_fn_case", n_props(outs["v3"]) >= 1,
        n_props(outs["v3"]))
    chk("retakes_default_matches_gate",
        (n_props(outs["default"]) >= 1) is expect_v3,
        {"default": n_props(outs["default"]),
         "expect_v3": expect_v3})
    if expect_v3:
        chk("retakes_no_v3_is_old_behavior",
            n_props(outs["no_v3"]) == 0, n_props(outs["no_v3"]))
    chk("retakes_no_auto_delete_cli", all(
        not p.get("auto_delete")
        for v in outs.values()
        for p in v[1].get("proposals", [])))
    passed = sum(c_["pass"] for c_ in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "gate_passed": result["passed"]}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("تشغيل", "run"):
        result = run_gate()
        return 0 if result["passed"] else 1
    if argv[0] in ("اختبار", "test"):
        res = run_consistency_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    print("استخدام: تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
