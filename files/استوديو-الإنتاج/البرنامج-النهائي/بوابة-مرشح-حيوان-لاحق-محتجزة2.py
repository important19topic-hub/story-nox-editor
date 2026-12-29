#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-حيوان-لاحق-محتجزة2.py — محتجزة ثانية جديدة تمامًا
بعد فشل الأولى المكشوفة 14/16 (FN اسم علم سالم/فهد)
لمرشح حيوان-لاحق (حارس خانة حيوان فوق الخامس عشر).
الخطط الأربع والأزواج الـ36 والتسلسلات الأربع كُتبت لهذه
البوابة فقط، بلا تقاطع جمل مع بوابات سابقة ولا مع ضبط
المرشح (أمثلته المكشوفة في وحدته)، ولم تُشغَّل عليها أي
نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا وموثقة: خطط 61803551 و61803567
و61803583 و61803599 (بحث في ملفات البرنامج النهائي وحالة
البناء قبل الكتابة: لا ظهور لأي منها). المعايير CRITERIA
معلنة هنا قبل التشغيل، وبصمة SHA-256 للخطط+الأزواج+
التسلسلات+المعايير وبصمتا المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-حيوان-لاحق-محتجزة2-قبل-التشغيل.txt قبل التشغيل؛
أي تعديل لاحق يغيّر البصمة ويُلزم بوابة جديدة ببيانات
جديدة. المقارنة على نفس الخام الموسوم: الخامس عشر مقابل
حيوان-لاحق (محاولات خطط وأزواج وتسلسلات، صمت خطط،
محاذاة مفوّضة). قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى
لو نجح (بيانات مركبة)؛ الدمج --opt-in صريح فقط اقتراحات
بمساعدة تذكر نتيجة البوابة بصدق، والتكامل للمنسق.
auto_delete/auto_apply=False دائمًا؛ لا حذف آلي ولا
B-roll ولا ثري دي ولا نشر ولا مدفوع.
CLI: بصمة | تشغيل | اختبار
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_JSON = os.path.join(
    HERE, "نتائج-بوابة-مرشح-حيوان-لاحق-محتجزة2.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-حيوان-لاحق-محتجزة2.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-حيوان-لاحق-محتجزة2-قبل-التشغيل.txt")

GATE_PLANS = {
    "بئر-الضيعة": {"seed": 61803551, "lead": 1.3, "plan": [
        ("وصلت البئر قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت البئر قبل المغرب وسمعت صوت الماء",
         "keep", 0.6),
        ("جلست على حافة البئر أطالع النخيل", "keep", 3.0),
        ("سمعت صوت ضفدع عند ماء البئر", "keep", 0.6),
        ("سمعت صوت بطة عند ماء البئر", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والدلو بيدي",
         "keep_stumble", 2.8),
        ("كان معي ناصر عند باب الضيعة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو فهد", "keep_interjection", 0.5),
        ("كان معي فهد عند باب الضيعة", "keep", 0.7),
        ("كنت أظن النداء من النخيل", "keep", 0.6),
        ("طلع النداء من البئر مو من النخيل", "keep", 2.7),
        ("حطيت الدلو جنب البئر وقعدت",
         "propose_cut_retake", 0.6),
        ("وضعت الدلو قرب البئر وجلست", "keep", 0.0),
    ]},
    "مكتبة-الحي": {"seed": 61803567, "lead": 1.4, "plan": [
        ("دخلت المكتبة بعد الظهر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت المكتبة بعد الظهر ولمحت رفا مقلوبا",
         "keep", 0.6),
        ("مشيت بين الرفوف أشم ريحة الورق", "keep", 3.1),
        ("شفت قطا رماديا عند شباك المكتبة", "keep", 0.6),
        ("شفت كلبا رماديا عند شباك المكتبة", "keep", 0.7),
        ("سكت مكاني سكت مكاني والكتاب بيدي",
         "keep_stumble", 2.9),
        ("وصلت المكتبة الساعة أربع بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت المكتبة الساعة أربع العصر مو بالليل",
         "keep", 0.6),
        ("كان رقم الرف أحد عشر",
         "propose_cut_retake", 0.6),
        ("كان رقم الرف واحد وعشرين مو أحد عشر",
         "keep", 2.6),
        ("سكرت باب المكتبة ورقدت", "keep", 0.6),
        ("رجعت الحي مع العشاء ونمت", "keep", 0.0),
    ]},
    "محطة-القطار": {"seed": 61803583, "lead": 1.25, "plan": [
        ("نزلت المحطة قبل الفجر وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت المحطة قبل الفجر وسمعت صفير القطار",
         "keep", 0.6),
        ("وقفت على الرصيف أطالع السكة", "keep", 3.2),
        ("سمعت حمامة فوق سقف المحطة", "keep", 0.6),
        ("سمعت بومة فوق سقف المحطة", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والحقيبة بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم طارق مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم زياد مرتين مو طارق", "keep", 0.7),
        ("حسبت الصفير من القطار", "keep", 0.6),
        ("اتضح أن الصفير من النفق مو من القطار",
         "keep", 2.7),
        ("لقيت كوخا صغيرا ورا المحطة",
         "propose_cut_retake", 0.6),
        ("وجدت بيتا صغيرا ورا المحطة", "keep", 0.0),
    ]},
    "حديقة-النخيل": {"seed": 61803599, "lead": 1.35, "plan": [
        ("دخلت الحديقة بعد العصر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت الحديقة بعد العصر ولمحت نخلة مائلة",
         "keep", 0.6),
        ("مشيت بين النخيل أشم ريحة الرطب", "keep", 3.0),
        ("شفت أرنبا بنيا تحت النخلة", "keep", 0.6),
        ("شفت قطا بنيا تحت النخلة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والسلة بيدي",
         "keep_stumble", 2.9),
        ("كان معي ريم عند بوابة الحديقة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سارة", "keep_interjection", 0.5),
        ("كان معي سارة عند بوابة الحديقة", "keep", 0.7),
        ("كنت أتوقع الصوت من الساقية", "keep", 0.6),
        ("الصوت كان من النخيل مو من الساقية", "keep", 2.6),
        ("طفيت لمبة الحديقة ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور الحديقة ورقدت", "keep", 0.0),
    ]},
}

GATE_PAIRS = [
    ("شفت وزة بنية عند ماء البئر",
     "شفت إوزة بنية عند ماء البئر", True, False),
    ("شفت جوادا رماديا عند بوابة الحديقة",
     "شفت حصانا رماديا عند بوابة الحديقة", True, False),
    ("كان معي ناصر عند باب الضيعة",
     "كان معي فهد عند باب الضيعة", True, False),
    ("كان معي ريم عند بوابة الحديقة",
     "كان معي سارة عند بوابة الحديقة", True, False),
    ("سمعت صوت ضفدع عند البئر",
     "لا سمعت صوت بطة عند البئر مو ضفدع", True, False),
    ("دخلت المكتبة بعد الظهر وشفت",
     "دخلت المكتبة بعد الظهر ولمحت رفا مقلوبا",
     True, False),
    ("لقيت كوخا صغيرا ورا المحطة",
     "وجدت بيتا صغيرا ورا المحطة", True, False),
    ("وصلت المحطة الساعة ستة بالليل",
     "لا وصلت المحطة الساعة ستة الصبح مو بالليل",
     True, False),
    ("ناديته باسم طارق مرتين عند الرصيف",
     "لا ناديته باسم زياد مرتين مو طارق", True, False),
    ("كان رقم الرف أحد عشر",
     "كان رقم الرف واحد وعشرين مو أحد عشر", True, False),
    ("سكرت شباك المكتبة ورقدت",
     "أغلقت نافذة المكتبة ونمت", True, False),
    ("حملت سلة الرطب إلى البوابة",
     "شلت سلة الرطب إلى البوابة", True, False),
    ("قعدت جنب باب المحطة أستنى أخوي",
     "جلست قرب باب المحطة أنتظر أخوي", True, False),
    ("كان الجو ملبد فوق الحديقة",
     "كان الجو غائم فوق الحديقة", True, False),
    ("جريت نحو البئر وأنا خايف",
     "ركضت صوب البئر وأنا خايف", True, False),
    ("طفيت لمبة الحديقة ونمت",
     "أطفأت نور الحديقة ورقدت", True, False),
    ("شفت أرنبا بنيا تحت النخلة",
     "لمحت أرنبا بنيا تحت النخلة", True, False),
    ("حطيت الدلو جنب البئر وقعدت",
     "وضعت الدلو قرب البئر وجلست", True, False),
    ("شفت بطة بنية عند ماء البئر",
     "شفت بجعة بنية عند ماء البئر", False, True),
    ("سمعت حمامة فوق سقف المحطة",
     "سمعت غرابا فوق سقف المحطة", False, True),
    ("شفت قطا رماديا عند الشباك",
     "شفت أرنبا رماديا عند الشباك", False, True),
    ("شفت حصانا رماديا عند البوابة",
     "شفت جملا رماديا عند البوابة", False, True),
    ("سمعت بومة فوق نخلة الحديقة",
     "سمعت عصفورا فوق نخلة الحديقة", False, True),
    ("شفت سمكة صغيرة في ماء الساقية",
     "شفت ضفدعا صغيرا في ماء الساقية", False, True),
    ("شفت بطة بنية عند البئر",
     "شفت قمريا بنيا عند البئر", False, True),
    ("كنت أظنها بطة عند ماء البئر",
     "طلعت بجعة عند ماء البئر مو بطة", False, True),
    ("كنت أظن النداء من النخيل",
     "طلع النداء من البئر مو من النخيل", False, True),
    ("ناديت ابن عمي من عند المحطة",
     "ناديت ابن خالي من عند المحطة", False, True),
    ("كان لون باب المكتبة بنيا",
     "كان لون باب المكتبة أزرق", False, True),
    ("كان جو الحديقة ضبابي والهواء بارد",
     "كان جو الحديقة مغبر والهواء حار", False, True),
    ("قابلته عند باب المكتبة القديم",
     "قابلته عند باب المدرسة القديم", False, True),
    ("طرقت باب الضيعة أربع مرات",
     "طرقت باب الضيعة تسع مرات", False, True),
    ("ما فتحت بوابة الحديقة ذيك الليلة",
     "فتحت بوابة الحديقة ذيك الليلة ووقفت", False, True),
    ("رجعنا إلى الضيعة يوم الأحد",
     "رجعنا إلى الضيعة يوم الأربعاء", False, True),
    ("جلست عند البئر أطالع الماء",
     "جلست عند البئر أطالع الماء ثم سمعت صوتا من "
     "ورا النخيل", False, False),
    ("وصلت المحطة وحطيت الحقيبة على الأرض",
     "وصلت المحطة وحطيت الحقيبة على الأرض بعدها "
     "فتحت الباب وفتشت", False, False),
]

# تسلسلات: (اسم، جمل بتوقيت، أول جملة تُقترح؟)
GATE_SEQUENCES = [
    ("حيوان-مختلف-يبقى2", [
        (0.0, 2.0, "سمعت صوت ضفدع عند ماء البئر"),
        (2.5, 4.5, "سمعت صوت بطة عند ماء البئر")], False),
    ("تصحيح-اسم-علم-حيوان", [
        (0.0, 2.0, "كان معي ناصر عند باب الضيعة"),
        (2.5, 3.0, "لا لحظة مو فهد"),
        (3.5, 5.5, "كان معي فهد عند باب الضيعة")], True),
    ("كشف-حيوان-قصصي2", [
        (0.0, 2.5, "كنت أظنها بطة عند ماء البئر"),
        (3.0, 5.5, "طلعت بجعة عند ماء البئر مو بطة")],
     False),
    ("محاولة-ناقصة-حقيقية2", [
        (0.0, 2.0, "دخلت المكتبة بعد الظهر وشفت"),
        (2.5, 4.5,
         "دخلت المكتبة بعد الظهر ولمحت رفا مقلوبا")],
     True),
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_fifteenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_fifteenth": True,
    "pairs_fp_lte_fifteenth": True,
    "pairs_fn_lte_fifteenth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_fifteenth": True,
    "auto_delete_any": False,
    "review_nonzero_cut_max": 0,
}


def fingerprint():
    payload = json.dumps(
        {"plans": GATE_PLANS, "pairs": GATE_PAIRS,
         "sequences": GATE_SEQUENCES, "criteria": CRITERIA},
        ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _sha(filename):
    with open(os.path.join(HERE, filename),
                               "rb") as _f2_file:
        return hashlib.sha256(_f2_file.read()).hexdigest()


def freeze():
    if os.path.exists(FINGERPRINT_TXT):
        print("البصمة موجودة أصلًا، لا إعادة تجميد",
              file=sys.stderr)
        return 2
    seeds = [s["seed"] for s in GATE_PLANS.values()]
    body = ("بصمة بوابة مرشح حيوان-لاحق المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات البرنامج النهائي وحالة "
            "البناء بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-حيوان-لاحق.py"),
               _sha("بوابة-مرشح-حيوان-لاحق-محتجزة2.py"),
               seeds,
               json.dumps(CRITERIA, ensure_ascii=False,
                          sort_keys=True)))
    with open(FINGERPRINT_TXT, "w", encoding="utf-8") as f:
        f.write(body)
    print(body)
    return 0


def _pair_metrics(pairs, fn):
    tp = fp = fn_ = tn = severe = 0
    rows = []
    for a, b, is_retake, sev in pairs:
        score = fn(a, b)["score"]
        pred = score >= 0.55
        tp += pred and is_retake
        fp += pred and not is_retake
        severe += pred and not is_retake and sev
        fn_ += (not pred) and is_retake
        tn += (not pred) and not is_retake
        rows.append({"a": a, "b": b, "retake": is_retake,
                     "severe_negative": sev, "score": score,
                     "pred": pred})
    return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
            "severe_fp": severe, "n": len(pairs)}, rows


def _f1(m):
    d = 2 * m["tp"] + m["fp"] + m["fn"]
    return round(2 * m["tp"] / d, 4) if d else 0.0


def run_gate():
    if not os.path.isfile(FINGERPRINT_TXT):
        raise SystemExit("لا بصمة قبل التشغيل: شغّل «بصمة» أولًا")
    with open(FINGERPRINT_TXT, encoding="utf-8") as _f2_file:
        frozen = _f2_file.read()
    if fingerprint() not in frozen:
        raise SystemExit("البصمة لا تطابق المجمدة — بوابة جديدة لازمة")
    v3 = _load("gate_animal_v3", "تدريب-واقعي-أصعب.py")
    fifteenth = _load("gate_animal_fifteenth",
                      "مرشح-hybrid-الخامس-عشر.py")
    cand = _load("gate_animal_later", "مرشح-حيوان-لاحق.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_fifteenth", "ret_animal")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae15, mae_animal = [], []
    auto_any = False
    review_nonzero = 0
    for name, spec in GATE_PLANS.items():
        ev = v3.evaluate_plan(spec["plan"], spec["seed"],
                              lead=spec["lead"], label=name)
        data = ev.pop("_data")
        ev.pop("_new")
        utts, ref = data["utterances"], data["words_ref"]
        script = "\n".join(u["text"] for u in utts)
        sents, pos = [], 0
        for u in utts:
            k = len(u["text"].split())
            sents.append({"start": u["start"], "end": u["end"],
                          "text": u["text"],
                          "words": [{"word": w["word"],
                                     "start": w["start"],
                                     "end": w["end"]}
                                    for w in ref[pos:pos + k]]})
            pos += k
        ev["retakes_fifteenth"] = v3._retake_metrics(
            fifteenth.detect_retakes_fifteenth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_animal_later(sents)
        ev["retakes_animal"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["animal_demoted"] = det["animal_demoted_proposals"]
        sil, _m = cand.propose_silence_animal_later(
            data["realistic"])
        ev["silence_animal"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        w15, _ = fifteenth.align_fifteenth(
            script, data["realistic"])
        wa, _ = cand.align_animal_later(
            script, data["realistic"])
        ev["alignment_fifteenth"] = real.timing_metrics(
            w15, ref)
        ev["alignment_animal"] = real.timing_metrics(wa, ref)
        ev["auto_delete_animal"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_fifteenth", ev["retakes_fifteenth"]),
                ("ret_animal", ev["retakes_animal"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_animal"]["hit"]
        sil_long += ev["silence_animal"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_animal"].get("eaten_s", 0.0))
        mae15.append(ev["alignment_fifteenth"]["mae_start_s"])
        mae_animal.append(
            ev["alignment_animal"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_animal"]
        print(name, ev["retakes_fifteenth"],
              ev["retakes_animal"],
              ev["silence_animal"],
              ev["alignment_animal"]["mae_start_s"],
              flush=True)
    pairs15, _ = _pair_metrics(
        GATE_PAIRS, fifteenth.pair_similarity_fifteenth)
    pairs_animal, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_animal_later)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_animal_later(sents)
        first = any(p["first_index"] == 0
                    for p in det["proposals"])
        seq_rows.append({
            "name": name, "expect_first_proposed": expect,
            "first_proposed": first, "ok": first == expect,
            "proposals": len(det["proposals"]),
            "review_flags": len(det["review_flags"]),
            "auto_delete": det["auto_delete"]})
        auto_any = auto_any or det["auto_delete"]
    for k in agg:
        agg[k]["f1"] = _f1(agg[k])
    summary = {
        "plans_retakes_fifteenth": agg["ret_fifteenth"],
        "plans_retakes_animal": agg["ret_animal"],
        "pairs_fifteenth": pairs15,
        "pairs_animal": pairs_animal,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_fifteenth": mae15,
        "align_mae_animal": mae_animal,
        "align_mae_animal_worst_s": max(mae_animal),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero,
    }
    checks = [
        ("خطط محاولات حيوان بلا FN",
         agg["ret_animal"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_animal"]),
        ("خطط محاولات حيوان بلا FP",
         agg["ret_animal"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_animal"]),
        ("خطط F1 حيوان >= الخامس عشر",
         agg["ret_animal"]["f1"]
         >= agg["ret_fifteenth"]["f1"],
         [agg["ret_fifteenth"], agg["ret_animal"]]),
        ("أزواج TP حيوان >= 16/18",
         pairs_animal["tp"]
         >= CRITERIA["pairs_tp_min_of_18"], pairs_animal),
        ("أزواج FP حيوان <= 1/18",
         pairs_animal["fp"]
         <= CRITERIA["pairs_fp_max_of_18"], pairs_animal),
        ("أزواج سلبية شديدة FP=0",
         pairs_animal["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs_animal),
        ("أزواج TP حيوان >= الخامس عشر",
         pairs_animal["tp"] >= pairs15["tp"],
         [pairs15, pairs_animal]),
        ("أزواج FP حيوان <= الخامس عشر",
         pairs_animal["fp"] <= pairs15["fp"],
         [pairs15, pairs_animal]),
        ("أزواج FN حيوان <= الخامس عشر",
         pairs_animal["fn"] <= pairs15["fn"],
         [pairs15, pairs_animal]),
        ("تسلسلات كلها صحيحة",
         all(r["ok"] for r in seq_rows), seq_rows),
        ("صمت خطط يصيب كل الطويل",
         sil_hit == sil_long and sil_long > 0,
         [sil_hit, sil_long]),
        ("صمت خطط أكل <= 0.05ث/خطة",
         sil_eaten_max
         <= CRITERIA["silence_plans_eaten_per_plan_max_s"],
         sil_eaten_max),
        ("محاذاة خطط MAE أسوأ <= 0.10ث",
         max(mae_animal)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae_animal)),
        ("محاذاة حيوان = الخامس عشر حرفيًا (تفويض)",
         mae_animal == mae15, [mae15, mae_animal]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero),
    ]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح حيوان-لاحق محتجزة2 (خطط وأزواج وتسلسلات "
        "وبذور محتجزة جديدة تمامًا، معايير مجمدة وبصمة "
        "قبل التشغيل)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()},
    ]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات خامس عشر/حيوان %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_fifteenth"],
                ev["retakes_animal"], ev["animal_demoted"],
                ev["silence_animal"],
                ev["alignment_animal"]["mae_start_s"]))
    lines += [
        "أزواج خامس عشر: %s" % pairs15,
        "أزواج حيوان-لاحق: %s" % pairs_animal,
    ]
    for r in errors:
        lines.append("  خطأ زوج: %s" % r)
    lines.append("ملخص: %s" % json.dumps(
        summary, ensure_ascii=False))
    for name, ok, detail in checks:
        lines.append("[%s] %s — %s" % (
            "ناجح" if ok else "فاشل", name, detail))
    verdict = passed == len(checks)
    lines.append(
        "الحكم: %s (%d/%d) — %s" % (
            "نجاح" if verdict else "فشل", passed, len(checks),
            "رغم النجاح لا فرض افتراضي لكون البيانات مركبة؛ "
            "الدمج --opt-in صريح فقط بمساعدة تذكر النجاح، "
            "والتكامل للمنسق" if verdict else
            "فشلت البوابة المحتجزة: لا فرض افتراضي، والدمج "
            "أمر اختياري صريح --opt-in فقط بمساعدة تذكر "
            "الفشل؛ الفشل موثق والبوابة صارت مكشوفة"))
    lines.append(
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، معجم "
        "حيوان يدوي ونوع مجهول مقابل مجهول قد يمر، مرادف "
        "مجهول امتناع مراجعة، لا سماع/مشاهدة بشرية ولا "
        "فحص هاتف، غير جاهز لاعتماد نشر؛ اقتراحات فقط "
        "باعتماد بشري auto_delete/auto_apply=False.")
    report = "\n".join(lines) + "\n"
    with open(RESULTS_TXT, "w", encoding="utf-8") as f:
        f.write(report)
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump({"fingerprint": fingerprint(),
                   "summary": summary,
                   "checks": [{"name": n, "ok": bool(ok),
                               "detail": str(d)}
                              for n, ok, d in checks],
                   "passed": passed, "total": len(checks),
                   "verdict_pass": verdict,
                   "pair_errors": errors},
                  f, ensure_ascii=False, indent=1)
    print(report)
    return 0 if verdict else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "تشغيل"
    if cmd in ("بصمة", "freeze"):
        return freeze()
    if cmd in ("اختبار", "test"):
        cand = _load("gate_animal_test", "مرشح-حيوان-لاحق.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
