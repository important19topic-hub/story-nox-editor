#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الثامن-عشر.py — محتجزة جديدة تمامًا
لمرشح الثامن عشر (امتناع تقدّم سردي ثنائي المحتوى:
حشو قبل مرجع عارٍ، فوق السابع عشر). الخطط الأربع
والأزواج الـ36 والتسلسلات الخمس
كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات سابقة
ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها أي نسخة
من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 50271963 و50272081 و50272197
و50272313 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-الثامن-عشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: السابع عشر مقابل
الثامن عشر. قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى
لو نجح (بيانات مركبة)؛ الدمج --opt-in صريح فقط
اقتراحات بمساعدة تذكر نتيجة البوابة بصدق، والتكامل
للمنسق. auto_delete/auto_apply=False دائمًا؛ لا حذف
آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الثامن-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الثامن-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-الثامن-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "مخزن-الحارة": {"seed": 50271963, "lead": 1.3, "plan": [
        ("دخلت المخزن قبل العصر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت المخزن قبل العصر ولمحت صناديق متراكمة",
         "keep", 0.6),
        ("وقفت على سطح المخزن أطالع الحارة", "keep", 3.0),
        ("يربوع صغير واقف عند سطح المخزن", "keep", 0.6),
        ("وبر صغير واقف عند سطح المخزن", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والعصا بيدي",
         "keep_stumble", 2.8),
        ("كان معي راكان عند باب المخزن",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سطام", "keep_interjection", 0.5),
        ("كان معي سطام عند باب المخزن", "keep", 0.7),
        ("كنت أظن الصوت من الصناديق", "keep", 0.6),
        ("طلع الصوت من السطح مو من الصناديق", "keep", 2.7),
        ("حملت صندوق التمر إلى السطح",
         "propose_cut_retake", 0.6),
        ("شلت صندوق التمر إلى السطح", "keep", 0.0)]},
    "مزرعة-الوادي": {"seed": 50272081, "lead": 1.4, "plan": [
        ("وصلت المزرعة قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت المزرعة قبل المغرب وسمعت حفيف خفيف",
         "keep", 0.6),
        ("وقفت على حافة الساقية أطالع النخل", "keep", 3.1),
        ("يربوع صغير واقف عند حافة الساقية", "keep", 0.6),
        ("وبر صغير واقف عند حافة الساقية", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والسلة بيدي",
         "keep_stumble", 2.9),
        ("وصلت المزرعة الساعة خمس بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت المزرعة الساعة خمس الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الحفيف من النخل", "keep", 0.6),
        ("الحفيف كان من الساقية مو من النخل", "keep", 2.6),
        ("سكرت باب المزرعة ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة المزرعة ونمت", "keep", 0.0)]},
    "سوق-القديم": {"seed": 50272197, "lead": 1.25, "plan": [
        ("دخلت السوق بعد العشاء وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت السوق بعد العشاء ولمحت دكاكين مسكرة",
         "keep", 0.6),
        ("وقفت على درج السوق أطالع الزقاق", "keep", 3.2),
        ("يربوع صغير واقف عند درج السوق", "keep", 0.6),
        ("وبر صغير واقف عند درج السوق", "keep", 0.7),
        ("سكت مكاني سكت مكاني والمفتاح بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم راكان مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم سطام مرتين مو راكان", "keep", 0.7),
        ("حسبت الهمس من الدكاكين", "keep", 0.6),
        ("اتضح أن الهمس من الزقاق مو من الدكاكين",
         "keep", 2.7),
        ("لقيت كوخ صغير ورا السوق",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا السوق", "keep", 0.0)]},
    "ميناء-الصيادين": {"seed": 50272313, "lead": 1.35, "plan": [
        ("وصلت الميناء قبل الفجر وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت الميناء قبل الفجر وسمعت هدير بعيد",
         "keep", 0.6),
        ("وقفت على رصيف الميناء أطالع البحر", "keep", 3.0),
        ("يربوع صغير واقف عند رصيف الميناء", "keep", 0.6),
        ("وبر صغير واقف عند رصيف الميناء", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والحبل بيدي",
         "keep_stumble", 2.9),
        ("كان معي راكان عند باب الميناء",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سطام", "keep_interjection", 0.5),
        ("كان معي سطام عند باب الميناء", "keep", 0.7),
        ("كنت أظن الهدير من القوارب", "keep", 0.6),
        ("طلع الهدير من البحر مو من القوارب", "keep", 2.6),
        ("طفيت لمبة الميناء ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور الميناء ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("لقيت وزة بيضاء عند حافة الساقية",
     "لقيت إوزة بيضاء عند حافة الساقية", True, False),
    ("لقيت جواد بني عند سور المزرعة",
     "لقيت حصان بني عند سور المزرعة", True, False),
    ("كان معي راكان عند باب المخزن",
     "كان معي سطام عند باب المخزن", True, False),
    ("ناديته باسم راكان عند الدرج",
     "لا ناديته باسم سطام مو راكان", True, False),
    ("سمعت صوت بطة عند الساقية",
     "لا سمعت صوت بجعة عند الساقية مو بطة", True, False),
    ("دخلت السوق بعد العشاء وشفت",
     "دخلت السوق بعد العشاء ولمحت دكاكين مسكرة",
     True, False),
    ("لقيت كوخ صغير ورا السوق",
     "وجدت بيت صغير ورا السوق", True, False),
    ("وصلت المزرعة الساعة خمس بالليل",
     "لا وصلت المزرعة الساعة خمس الصبح مو بالليل",
     True, False),
    ("كان عدد القوارب اثنا عشر",
     "كان عدد القوارب واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب المزرعة ورقدت",
     "أغلقت بوابة المزرعة ونمت", True, False),
    ("حملت صندوق التمر إلى السطح",
     "شلت صندوق التمر إلى السطح", True, False),
    ("قعدت جنب باب المخزن أستنى أخوي",
     "جلست قرب باب المخزن أنتظر أخوي", True, False),
    ("كان الجو ملبد فوق الميناء",
     "كان الجو غائم فوق الميناء", True, False),
    ("سمعت صوتا غريبا ورا صناديق المخزن",
     "سمعت صوتا عجيبا ورا صناديق المخزن", True, False),
    ("وقفت عند درج السوق أطالع الزقاق",
     "وقفت عند درج السوق أنظر الزقاق", True, False),
    ("علقت مصباح قديم فوق باب السوق",
     "علقت فانوس قديم فوق باب السوق", True, False),
    ("طفيت لمبة الميناء ونمت",
     "أطفأت نور الميناء ورقدت", True, False),
    ("مشيت بسرعة نحو درج السوق",
     "مشيت بهدوء نحو درج السوق", True, False),
    ("لقيت يربوع صغير عند سطح المخزن",
     "لقيت وبر صغير عند سطح المخزن", False, True),
    ("حطيت منظار قديم فوق صندوق المخزن",
     "حطيت مجهر قديم فوق صندوق المخزن", False, True),
    ("رجعت لبيت راكان بعد صلاة العشاء",
     "رجعت لبيت سطام بعد صلاة العشاء", False, True),
    ("يربوع صغير واقف عند رصيف الميناء",
     "وبر صغير واقف عند رصيف الميناء", False, True),
    ("طلع يربوع من تحت صناديق المخزن",
     "طلع وبر من تحت صناديق المخزن", False, True),
    ("دخلت من باب مخزن ضيق",
     "دخلت من باب مستودع ضيق", False, True),
    ("كان يربوع واقف عند حافة الساقية",
     "كان وبر واقف عند حافة الساقية", False, True),
    ("رفعت منظار قديم من فوق الصندوق",
     "رفعت مجهر قديم من فوق الصندوق", False, True),
    ("لقيت بطة رمادية عند حافة الساقية",
     "لقيت بجعة رمادية عند حافة الساقية", False, True),
    ("لقيت قط أسود عند باب السوق",
     "لقيت كلب أسود عند باب السوق", False, True),
    ("كنت أظنها بطة عند الساقية",
     "طلعت بجعة عند الساقية مو بطة", False, True),
    ("ناديت ابن عمي من عند السوق",
     "ناديت ابن خالي من عند السوق", False, True),
    ("كان لون باب المخزن أخضر",
     "كان لون باب المخزن أصفر", False, True),
    ("كان جو الميناء ضبابي والهواء بارد",
     "كان جو الميناء مغبر والهواء حار", False, True),
    ("قابلته عند باب المخزن القديم",
     "قابلته عند باب السوق القديم", False, True),
    ("طرقت باب السوق أربع مرات",
     "طرقت باب السوق تسع مرات", False, True),
    ("وقفت على سطح المخزن أطالع الحارة",
     "يربوع صغير واقف عند سطح المخزن", False, True),
    ("وقفت على رصيف الميناء أطالع البحر",
     "وبر صغير واقف عند رصيف الميناء", False, True),
]

GATE_SEQUENCES = [
    ("حشو-قبل-مرجع-يبقى", [
        (0.0, 2.0, "وقفت على سطح المخزن أطالع الحارة"),
        (5.0, 7.0, "يربوع صغير واقف عند سطح المخزن"),
        (7.6, 9.6, "وبر صغير واقف عند سطح المخزن")],
     False),
    ("مرجع-عارٍ-يبقى", [
        (0.0, 2.0, "لقيت يربوع صغير عند سطح المخزن"),
        (2.5, 4.5, "لقيت وبر صغير عند سطح المخزن")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي راكان عند باب المخزن"),
        (2.5, 3.0, "لا لحظة مو سطام"),
        (3.5, 5.5, "كان معي سطام عند باب المخزن")], True),
    ("كشف-قصصي", [
        (0.0, 2.5, "كنت أظنها بطة عند الساقية"),
        (3.0, 5.5, "طلعت بجعة عند الساقية مو بطة")],
     False),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت السوق بعد العشاء وشفت"),
        (2.5, 4.5,
         "دخلت السوق بعد العشاء ولمحت دكاكين مسكرة")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_seventeenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_seventeenth": True,
    "pairs_fp_lte_seventeenth": True,
    "pairs_fn_lte_seventeenth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_seventeenth": True,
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
    body = ("بصمة بوابة مرشح hybrid الثامن عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الثامن-عشر.py"),
               _sha("بوابة-مرشح-hybrid-الثامن-عشر.py"),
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
    if os.path.exists(RESULTS_JSON):
        raise SystemExit("البوابة شُغّلت مرة واحدة أصلًا — "
                         "لا إعادة تشغيل، صارت مكشوفة")
    v3 = _load("gate18_v3", "تدريب-واقعي-أصعب.py")
    six = _load("gate18_seventeenth",
                "مرشح-hybrid-السابع-عشر.py")
    cand = _load("gate18_eighteenth",
                 "مرشح-hybrid-الثامن-عشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_seventeenth", "ret_eighteenth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_six, mae17 = [], []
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
        ev["retakes_seventeenth"] = v3._retake_metrics(
            six.detect_retakes_seventeenth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_eighteenth(sents)
        ev["retakes_eighteenth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["eighteenth_demoted"] = \
            det["eighteenth_demoted_proposals"]
        sil, _m = cand.propose_silence_eighteenth(
            data["realistic"])
        ev["silence_eighteenth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = six.align_seventeenth(
            script, data["realistic"])
        w17, _ = cand.align_eighteenth(
            script, data["realistic"])
        ev["alignment_seventeenth"] = real.timing_metrics(wa, ref)
        ev["alignment_eighteenth"] = real.timing_metrics(
            w17, ref)
        ev["auto_delete_eighteenth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_seventeenth", ev["retakes_seventeenth"]),
                ("ret_eighteenth", ev["retakes_eighteenth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_eighteenth"]["hit"]
        sil_long += ev["silence_eighteenth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_eighteenth"].get("eaten_s", 0.0))
        mae_six.append(ev["alignment_seventeenth"]["mae_start_s"])
        mae17.append(ev["alignment_eighteenth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_eighteenth"]
        print(name, ev["retakes_seventeenth"],
              ev["retakes_eighteenth"],
              ev["silence_eighteenth"],
              ev["alignment_eighteenth"]["mae_start_s"],
              flush=True)
    pairs_six, _ = _pair_metrics(
        GATE_PAIRS, six.pair_similarity_seventeenth)
    pairs17, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_eighteenth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_eighteenth(sents)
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
        "plans_retakes_seventeenth": agg["ret_seventeenth"],
        "plans_retakes_eighteenth": agg["ret_eighteenth"],
        "pairs_seventeenth": pairs_six,
        "pairs_eighteenth": pairs17,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_seventeenth": mae_six,
        "align_mae_eighteenth": mae17,
        "align_mae_eighteenth_worst_s": max(mae17),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات ثامن عشر بلا FN",
         agg["ret_eighteenth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_eighteenth"]),
        ("خطط محاولات ثامن عشر بلا FP",
         agg["ret_eighteenth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_eighteenth"]),
        ("خطط F1 ثامن عشر >= سابع عشر",
         agg["ret_eighteenth"]["f1"] >= agg["ret_seventeenth"]["f1"],
         [agg["ret_seventeenth"], agg["ret_eighteenth"]]),
        ("أزواج TP ثامن عشر >= 16/18",
         pairs17["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs17),
        ("أزواج FP ثامن عشر <= 1/18",
         pairs17["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs17),
        ("أزواج سلبية شديدة FP=0",
         pairs17["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs17),
        ("أزواج TP ثامن عشر >= سابع عشر",
         pairs17["tp"] >= pairs_six["tp"],
         [pairs_six, pairs17]),
        ("أزواج FP ثامن عشر <= سابع عشر",
         pairs17["fp"] <= pairs_six["fp"],
         [pairs_six, pairs17]),
        ("أزواج FN ثامن عشر <= سابع عشر",
         pairs17["fn"] <= pairs_six["fn"],
         [pairs_six, pairs17]),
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
         max(mae17)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae17)),
        ("محاذاة ثامن عشر = سابع عشر حرفيًا (تفويض)",
         mae17 == mae_six, [mae_six, mae17]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid الثامن عشر (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات سابع عشر/ثامن عشر %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_seventeenth"],
                ev["retakes_eighteenth"],
                ev["eighteenth_demoted"],
                ev["silence_eighteenth"],
                ev["alignment_eighteenth"]["mae_start_s"]))
    lines += ["أزواج سابع عشر: %s" % pairs_six,
              "أزواج ثامن عشر: %s" % pairs17]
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
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، حشو "
        "بفرق أحادي أو احتواء >0.70 قد يمر FP، إعادة "
        "صياغة واسعة بفرق ثنائي FN مراجعة لا قص، لا "
        "سماع/مشاهدة بشرية ولا فحص "
        "هاتف، غير جاهز لاعتماد نشر؛ اقتراحات فقط باعتماد "
        "بشري auto_delete/auto_apply=False.")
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
        cand = _load("gate18_test",
                     "مرشح-hybrid-الثامن-عشر.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
