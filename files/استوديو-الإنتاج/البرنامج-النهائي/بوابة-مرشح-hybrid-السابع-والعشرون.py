#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-السابع-والعشرون.py — محتجزة جديدة
تمامًا لمرشح السابع والعشرين (فصل أطول من 12 كلمة مطابقة وجمع مفصول
بصفة مطابقة وفعلان/فعلى فوق السادس والعشرين). الخطط الأربع والأزواج الـ36 والتسلسلات
الخمس كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات
سابقة ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها
أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 82539011 و82539127 و82539243
و82539361 (بحث grep في ملفات المشروع قبل الكتابة:
صفر نتائج لأي منها). المعايير CRITERIA معلنة هنا قبل
التشغيل، وبصمة SHA-256 للخطط+الأزواج+التسلسلات+
المعايير وبصمتا المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-السابع-والعشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: السادس والعشرون مقابل
السابع والعشرين. قرار الفرض: لا يُفرض افتراضيًا أبدًا
حتى لو نجح (بيانات مركبة)؛ الدمج --opt-in صريح فقط
اقتراحات بمساعدة تذكر نتيجة البوابة بصدق، والدمج
لمسار لاحق. auto_delete/auto_apply=False دائمًا؛ لا
حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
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
    HERE, "نتائج-بوابة-مرشح-hybrid-السابع-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-السابع-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-السابع-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "مطحنة-القمح": {"seed": 82539011, "lead": 1.3, "plan": [
        ("دخلت مطحنة القمح قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت مطحنة القمح قبل المغرب وسمعت صرير حجر",
         "keep", 0.6),
        ("وقفت عند باب المطحنة", "keep", 3.0),
        ("شفت بومة رمادية واقفة عند باب المطحنة", "keep", 0.6),
        ("شفت صقر أبيض واقف عند باب المطحنة", "keep", 0.7),
        ("رجعت لمخزن ورا المطحنة في آخر الحارة الكبيرة "
         "بالليل بعد العشاء عند البئر قبل الفجر أسود",
         "keep", 0.6),
        ("رجعت لورشة ورا المطحنة في آخر الحارة الكبيرة "
         "بالليل بعد العشاء عند البئر قبل الفجر سوداء",
         "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والحبل بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند باب المطحنة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند باب المطحنة", "keep", 0.7),
        ("كنت أظن الصرير من الحجر", "keep", 0.6),
        ("طلع الصرير من الباب مو من الحجر", "keep", 2.7),
        ("حملت كيس الطحين إلى المطحنة",
         "propose_cut_retake", 0.6),
        ("شلت كيس الطحين إلى المطحنة", "keep", 0.0)]},
    "فرن-الحي": {"seed": 82539127, "lead": 1.4, "plan": [
        ("نزلت فرن الحي قبل الفجر ولمحت",
         "propose_cut_retake", 0.7),
        ("نزلت فرن الحي قبل الفجر ولمحت وميض نار",
         "keep", 0.6),
        ("جلست جنب تنور الفرن", "keep", 3.1),
        ("لمحت قط رمادي جالس جنب تنور الفرن", "keep", 0.6),
        ("لمحت ثعلب بني واقف جنب تنور الفرن", "keep", 0.7),
        ("مررت بمخزن ورا الفرن في آخر الوادي الكبير "
         "بالليل جوعان", "keep", 0.6),
        ("مررت بورشة ورا الفرن في آخر الوادي الكبير "
         "بالليل جوعى", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والمحراك بيدي",
         "keep_stumble", 2.9),
        ("وصلت الفرن الساعة أربع بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت الفرن الساعة أربع الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الوميض من التنور", "keep", 0.6),
        ("اتضح أن الوميض من المدخنة مو من التنور",
         "keep", 2.6),
        ("وقفت أطالع صواني الخبز", "keep", 0.6),
        ("سكرت باب الفرن ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة الفرن ونمت", "keep", 0.0)]},
    "ميناء-الصيد": {"seed": 82539243, "lead": 1.25, "plan": [
        ("دخلت ميناء الصيد قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت ميناء الصيد قبل الظهر وسمعت صرير حبل",
         "keep", 0.6),
        ("وقفت عند رصيف الميناء", "keep", 3.2),
        ("شفت إوزة بيضاء عند رصيف الميناء", "keep", 0.6),
        ("شفت بجعة بيضاء عند رصيف الميناء", "keep", 0.7),
        ("مررت بالبيوت ورا الميناء في آخر الرصيف الكبير "
         "بالليل القديمة", "keep", 0.6),
        ("مررت بالشقق ورا الميناء في آخر الرصيف الكبير "
         "بالليل القديمة", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والشبكة بيدي",
         "keep_stumble", 2.9),
        ("ناديته باسم سالم مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم ماجد مرتين مو سالم", "keep", 0.7),
        ("حسبت الصرير من الحبل", "keep", 0.6),
        ("اتضح أن الصرير من السارية مو من الحبل",
         "keep", 2.7),
        ("مشيت بين صناديق السمك", "keep", 0.6),
        ("لقيت كوخ صغير ورا الميناء",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا الميناء", "keep", 0.0)]},
    "محطة-القطار": {"seed": 82539361, "lead": 1.35, "plan": [
        ("صعدت محطة القطار بعد العشاء وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت محطة القطار بعد العشاء وسمعت صفير قطار",
         "keep", 0.6),
        ("وقفت عند رصيف المحطة", "keep", 3.0),
        ("سمعت صوت بوم عند رصيف المحطة", "keep", 0.6),
        ("شفت صقر أبيض واقف عند رصيف المحطة", "keep", 0.7),
        ("وصلت لمصنع ورا المحطة في آخر الحي الكبير "
         "بالليل بعد العشاء عند الجسر قبل الفجر أبيض",
         "keep", 0.6),
        ("وصلت لمحلات ورا المحطة في آخر الحي الكبير "
         "بالليل بعد العشاء عند الجسر قبل الفجر بيضاء",
         "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والحقيبة بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند رصيف المحطة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند رصيف المحطة", "keep", 0.7),
        ("كنت أظن الصفير من القطار", "keep", 0.6),
        ("طلع الصفير من الريح مو من القطار", "keep", 2.6),
        ("طفيت مصباح المحطة ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور المحطة ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("كان معي سالم عند باب المطحنة",
     "كان معي ماجد عند باب المطحنة", True, False),
    ("ناديته باسم سالم عند المطحنة",
     "لا ناديته باسم ماجد مو سالم", True, False),
    ("سمعت صوت إوزة عند رصيف الميناء",
     "لا سمعت صوت بجعة عند رصيف الميناء مو إوزة",
     True, False),
    ("دخلت مطحنة القمح قبل المغرب وسمعت",
     "دخلت مطحنة القمح قبل المغرب وسمعت صرير حجر",
     True, False),
    ("لقيت كوخ صغير ورا الميناء",
     "وجدت بيت صغير ورا الميناء", True, False),
    ("وصلت الفرن الساعة أربع بالليل",
     "لا وصلت الفرن الساعة أربع الصبح مو بالليل",
     True, False),
    ("كان عدد الصناديق ثلاثة عشر",
     "كان عدد الصناديق واحد وثلاثين مو ثلاثة عشر",
     True, False),
    ("سكرت باب الفرن ورقدت",
     "أغلقت بوابة الفرن ونمت", True, False),
    ("حملت كيس الطحين إلى المطحنة",
     "شلت كيس الطحين إلى المطحنة", True, False),
    ("قعدت جنب باب المطحنة أستنى أخوي",
     "جلست قرب باب المطحنة أنتظر أخوي", True, False),
    ("شفت صقر أبيض عند رصيف المحطة",
     "لمحت صقر أبيض عند رصيف المحطة", True, False),
    ("سمعت صوتا غريبا ورا باب المحطة",
     "سمعت صوتا عجيبا ورا باب المحطة", True, False),
    ("وقفت عند باب المطحنة أطالع الحقول",
     "وقفت عند باب المطحنة أنظر الحقول", True, False),
    ("طفيت مصباح المحطة ونمت",
     "أطفأت نور المحطة ورقدت", True, False),
    ("مشيت بسرعة نحو باب المطحنة",
     "مشيت بهدوء نحو باب المطحنة", True, False),
    ("رجعت لبيت ورا المطحنة في آخر الحارة الكبيرة بالليل "
     "بعد العشاء عند البئر قبل الفجر أبيض",
     "رجعت لدار ورا المطحنة في آخر الحارة الكبيرة بالليل "
     "بعد العشاء عند البئر قبل الفجر بيضاء", True, False),
    ("دخلت مخزن شفت فيه باب في آخر الحي بالليل بعد "
     "العشاء عند الجسر قبل الفجر أبيض",
     "دخلت ورشة شفت فيها باب في آخر الحي بالليل بعد "
     "العشاء عند الجسر قبل الفجر بيضاء", True, False),
    ("مررت بالبيوت في آخر الحارة القديمة",
     "مررت بالمنازل في آخر الحارة القديمة", True, False),
    ("رجعت لمخزن ورا المطحنة في آخر الحارة الكبيرة بالليل "
     "بعد العشاء عند البئر قبل الفجر أسود",
     "رجعت لورشة ورا المطحنة في آخر الحارة الكبيرة بالليل "
     "بعد العشاء عند البئر قبل الفجر سوداء", False, True),
    ("مررت بمعمل ورا الفرن في آخر الوادي الكبير بالليل "
     "بعد العشاء عند النهر قبل الفجر متهدم",
     "مررت بمكتبة ورا الفرن في آخر الوادي الكبير بالليل "
     "بعد العشاء عند النهر قبل الفجر متهدمة", False, True),
    ("نزلت لقبو في آخر الدار ورا الحوش الكبير بالليل بعد "
     "العشاء عند البئر أخضر",
     "نزلت لغرفة في آخر الدار ورا الحوش الكبير بالليل بعد "
     "العشاء عند البئر خضراء", False, True),
    ("مشيت لبرج فوق التل العالي ورا السور الكبير بالليل "
     "بعد العشاء عند الجسر قبل الفجر أبيض",
     "مشيت لمنارة فوق التل العالي ورا السور الكبير بالليل "
     "بعد العشاء عند الجسر قبل الفجر بيضاء", False, True),
    ("رحت إلى مخزني ورا الميناء في آخر الرصيف الكبير "
     "بالليل بعد العشاء عند السارية أزرق",
     "رحت إلى ورشتي ورا الميناء في آخر الرصيف الكبير "
     "بالليل بعد العشاء عند السارية زرقاء", False, True),
    ("دخلت المصنع في آخر الحي ورا السوق الكبير بالليل "
     "بعد العشاء عند النهر قبل الفجر الأبيض",
     "دخلت المدرسة في آخر الحي ورا السوق الكبير بالليل "
     "بعد العشاء عند النهر قبل الفجر البيضاء", False, True),
    ("وصلت لمصنع في آخر القرية عطشان",
     "وصلت لمدرسة في آخر القرية عطشى", False, True),
    ("مررت بمخزن ورا الفرن في آخر الوادي الكبير بالليل "
     "جوعان",
     "مررت بورشة ورا الفرن في آخر الوادي الكبير بالليل "
     "جوعى", False, True),
    ("دخلت المعمل في آخر الحي السكران",
     "دخلت المكتبة في آخر الحي السكرى", False, True),
    ("نزلت لقبو في آخر الدار شبعان",
     "نزلت لغرفة في آخر الدار شبعى", False, True),
    ("مشيت لبرج فوق التل العالي ورا السور الكبير بالليل "
     "كسلان",
     "مشيت لمنارة فوق التل العالي ورا السور الكبير بالليل "
     "كسلى", False, True),
    ("وصلت لمصنع في آخر القرية أبيض",
     "وصلت لمحلات في آخر القرية بيضاء", False, True),
    ("وصلت لمصنع ورا المحطة في آخر الحي الكبير بالليل "
     "متهدم",
     "وصلت لمحلات ورا المحطة في آخر الحي الكبير بالليل "
     "متهدمة", False, True),
    ("وصلت لمصنع في آخر القرية أبيض",
     "وصلت لمخازن في آخر القرية بيضاء", False, True),
    ("مررت بالبيوت في آخر الحارة القديمة",
     "مررت بالشقق في آخر الحارة القديمة", False, True),
    ("مررت بالبيوت ورا الميناء في آخر الرصيف الكبير "
     "بالليل المتهدمة",
     "مررت بالشقق ورا الميناء في آخر الرصيف الكبير "
     "بالليل المتهدمة", False, True),
    ("وقفت عند باب المطحنة",
     "شفت أرنب صغير واقف عند باب المطحنة", False, True),
    ("لقيت سنجاب صغير عند رصيف الميناء",
     "لقيت قنفذ صغير عند رصيف الميناء", False, True),
]

GATE_SEQUENCES = [
    ("خانة-فصل-أطول-تبقى", [
        (0.0, 2.0, "رجعت لمخزن ورا المطحنة في آخر الحارة "
                   "الكبيرة بالليل بعد العشاء عند البئر قبل "
                   "الفجر أسود"),
        (2.5, 4.5, "رجعت لورشة ورا المطحنة في آخر الحارة "
                   "الكبيرة بالليل بعد العشاء عند البئر قبل "
                   "الفجر سوداء")],
     False),
    ("خانة-فعلان-تبقى", [
        (0.0, 2.0, "مررت بمخزن ورا الفرن في آخر الوادي "
                   "الكبير بالليل جوعان"),
        (2.5, 4.5, "مررت بورشة ورا الفرن في آخر الوادي "
                   "الكبير بالليل جوعى")],
     False),
    ("خانة-جمع-مفصول-تبقى", [
        (0.0, 2.0, "مررت بالبيوت ورا الميناء في آخر "
                   "الرصيف الكبير بالليل القديمة"),
        (2.5, 4.5, "مررت بالشقق ورا الميناء في آخر "
                   "الرصيف الكبير بالليل القديمة")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي سالم عند رصيف المحطة"),
        (2.5, 3.0, "لا لحظة مو ماجد"),
        (3.5, 5.5, "كان معي ماجد عند رصيف المحطة")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت مطحنة القمح قبل المغرب وسمعت"),
        (2.5, 4.5,
         "دخلت مطحنة القمح قبل المغرب وسمعت صرير حجر")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_sixth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_sixth": True,
    "pairs_fp_lte_twenty_sixth": True,
    "pairs_fn_lte_twenty_sixth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twenty_sixth": True,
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
    body = ("بصمة بوابة مرشح hybrid السابع والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث grep قبل "
            "الكتابة في ملفات المشروع بصفر نتائج)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-السابع-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-السابع-والعشرون.py"),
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
    v3 = _load("gate27_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate27_twenty_sixth",
                "مرشح-hybrid-السادس-والعشرون.py")
    cand = _load("gate27_twenty_seventh",
                 "مرشح-hybrid-السابع-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_sixth", "ret_twenty_seventh")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae27 = [], []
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
        ev["retakes_twenty_sixth"] = v3._retake_metrics(
            prev.detect_retakes_twenty_sixth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_seventh(sents)
        ev["retakes_twenty_seventh"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_seventh_demoted"] = \
            det["twenty_seventh_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_seventh(
            data["realistic"])
        ev["silence_twenty_seventh"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_sixth(
            script, data["realistic"])
        w27, _ = cand.align_twenty_seventh(
            script, data["realistic"])
        ev["alignment_twenty_sixth"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_seventh"] = real.timing_metrics(
            w27, ref)
        ev["auto_delete_twenty_seventh"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_sixth", ev["retakes_twenty_sixth"]),
                ("ret_twenty_seventh", ev["retakes_twenty_seventh"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_seventh"]["hit"]
        sil_long += ev["silence_twenty_seventh"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_seventh"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twenty_sixth"]["mae_start_s"])
        mae27.append(ev["alignment_twenty_seventh"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_seventh"]
        print(name, ev["retakes_twenty_sixth"],
              ev["retakes_twenty_seventh"],
              ev["silence_twenty_seventh"],
              ev["alignment_twenty_seventh"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_sixth)
    pairs27, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_seventh)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_seventh(sents)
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
        "plans_retakes_twenty_sixth": agg["ret_twenty_sixth"],
        "plans_retakes_twenty_seventh": agg["ret_twenty_seventh"],
        "pairs_twenty_sixth": pairs_prev,
        "pairs_twenty_seventh": pairs27,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_sixth": mae_prev,
        "align_mae_twenty_seventh": mae27,
        "align_mae_twenty_seventh_worst_s": max(mae27),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات سابع وعشرون بلا FN",
         agg["ret_twenty_seventh"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_seventh"]),
        ("خطط محاولات سابع وعشرون بلا FP",
         agg["ret_twenty_seventh"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_seventh"]),
        ("خطط F1 سابع وعشرون >= سادس وعشرون",
         agg["ret_twenty_seventh"]["f1"] >= agg["ret_twenty_sixth"]["f1"],
         [agg["ret_twenty_sixth"], agg["ret_twenty_seventh"]]),
        ("أزواج TP سابع وعشرون >= 16/18",
         pairs27["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs27),
        ("أزواج FP سابع وعشرون <= 1/18",
         pairs27["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs27),
        ("أزواج سلبية شديدة FP=0",
         pairs27["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs27),
        ("أزواج TP سابع وعشرون >= سادس وعشرون",
         pairs27["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs27]),
        ("أزواج FP سابع وعشرون <= سادس وعشرون",
         pairs27["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs27]),
        ("أزواج FN سابع وعشرون <= سادس وعشرون",
         pairs27["fn"] <= pairs_prev["fn"],
         [pairs_prev, pairs27]),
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
         max(mae27)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae27)),
        ("محاذاة سابع وعشرون = سادس وعشرون حرفيًا (تفويض)",
         mae27 == mae_prev, [mae_prev, mae27]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid السابع والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات سادس وعشرون/سابع وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twenty_sixth"],
                ev["retakes_twenty_seventh"],
                ev["twenty_seventh_demoted"],
                ev["silence_twenty_seventh"],
                ev["alignment_twenty_seventh"]["mae_start_s"]))
    lines += ["أزواج سادس وعشرون: %s" % pairs_prev,
              "أزواج سابع وعشرون: %s" % pairs27]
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
            "والدمج لمسار لاحق" if verdict else
            "فشلت البوابة المحتجزة: لا فرض افتراضي، والدمج "
            "أمر اختياري صريح --opt-in فقط بمساعدة تذكر "
            "الفشل؛ الفشل موثق والبوابة صارت مكشوفة"))
    lines.append(
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، فصل "
        "أطول من 24 كلمة مطابقة أو جمع تكسير بلا علامة "
        "ولا قالب خماسي بصفة مطابقة أو صفة جمع مطابقة "
        "غير معرفة أو غير أخيرة قد يمر FP، حال بصفة "
        "متفقة مفصولة طويلًا واسم علم ملتصق وجمع مرادف "
        "غير سكني FN مراجعة لا قص، "
        "لا سماع/مشاهدة بشرية ولا فحص هاتف، غير جاهز "
        "لاعتماد نشر؛ اقتراحات فقط باعتماد بشري "
        "auto_delete/auto_apply=False.")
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
        cand = _load("gate27_test",
                     "مرشح-hybrid-السابع-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
