#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-السادس-والعشرون.py — محتجزة جديدة
تمامًا لمرشح السادس والعشرين (امتناع خانة مكان
باتفاق جنس مفصول طويلًا 7-12 كلمة مطابقة فوق الخامس
والعشرين). الخطط الأربع والأزواج الـ36 والتسلسلات
الخمس كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات
سابقة ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها
أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 71429011 و71429127 و71429243
و71429361 (بحث grep في ملفات المشروع قبل الكتابة:
صفر نتائج لأي منها). المعايير CRITERIA معلنة هنا قبل
التشغيل، وبصمة SHA-256 للخطط+الأزواج+التسلسلات+
المعايير وبصمتا المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-السادس-والعشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: الخامس والعشرون مقابل
السادس والعشرين. قرار الفرض: لا يُفرض افتراضيًا أبدًا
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
    HERE, "نتائج-بوابة-مرشح-hybrid-السادس-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-السادس-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-السادس-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "صومعة-الغلال": {"seed": 71429011, "lead": 1.3, "plan": [
        ("صعدت صومعة الغلال قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت صومعة الغلال قبل المغرب وسمعت حفيف قمح",
         "keep", 0.6),
        ("وقفت عند باب الصومعة", "keep", 3.0),
        ("شفت غراب أسود واقف عند باب الصومعة", "keep", 0.6),
        ("شفت حمامة بيضاء واقفة عند باب الصومعة",
         "keep", 0.7),
        ("رجعت لمخزني ورا الصومعة في آخر الحارة الكبيرة "
         "بالليل أسود", "keep", 0.6),
        ("رجعت لورشتي ورا الصومعة في آخر الحارة الكبيرة "
         "بالليل سوداء", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والحبل بيدي",
         "keep_stumble", 2.9),
        ("كان معي وليد عند باب الصومعة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو خالد", "keep_interjection", 0.5),
        ("كان معي خالد عند باب الصومعة", "keep", 0.7),
        ("كنت أظن الحفيف من القمح", "keep", 0.6),
        ("طلع الحفيف من الباب مو من القمح", "keep", 2.7),
        ("حملت كيس القمح إلى الصومعة",
         "propose_cut_retake", 0.6),
        ("شلت كيس القمح إلى الصومعة", "keep", 0.0)]},
    "منجم-الفحم": {"seed": 71429127, "lead": 1.4, "plan": [
        ("نزلت منجم الفحم قبل الفجر ولمحت",
         "propose_cut_retake", 0.7),
        ("نزلت منجم الفحم قبل الفجر ولمحت وميض مصباح",
         "keep", 0.6),
        ("جلست جنب عربة المنجم", "keep", 3.1),
        ("لمحت قط رمادي جالس جنب عربة المنجم",
         "keep", 0.6),
        ("لمحت ثعلب بني واقف جنب عربة المنجم",
         "keep", 0.7),
        ("مررت بمعمل ورا المنجم في آخر الوادي الكبير "
         "بالليل متهدم", "keep", 0.6),
        ("مررت بورشة ورا المنجم في آخر الوادي الكبير "
         "بالليل متهدمة", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والفأس بيدي",
         "keep_stumble", 2.9),
        ("وصلت المنجم الساعة أربع بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت المنجم الساعة أربع الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الوميض من العربة", "keep", 0.6),
        ("اتضح أن الوميض من النفق مو من العربة",
         "keep", 2.6),
        ("وقفت أطالع سكة العربات", "keep", 0.6),
        ("سكرت باب المنجم ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة المنجم ونمت", "keep", 0.0)]},
    "معصرة-الزيتون": {"seed": 71429243, "lead": 1.25, "plan": [
        ("دخلت معصرة الزيتون قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت معصرة الزيتون قبل الظهر وسمعت صرير حجر",
         "keep", 0.6),
        ("وقفت عند حجر المعصرة", "keep", 3.2),
        ("شفت إوزة بيضاء عند ساقية المعصرة", "keep", 0.6),
        ("شفت بجعة بيضاء عند ساقية المعصرة", "keep", 0.7),
        ("سكنت بقبوي في آخر الدار ورا الحوش الكبير "
         "بالليل أخضر", "keep", 0.6),
        ("سكنت بغرفتي في آخر الدار ورا الحوش الكبير "
         "بالليل خضراء", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والجرة بيدي",
         "keep_stumble", 2.9),
        ("ناديته باسم وليد مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم خالد مرتين مو وليد", "keep", 0.7),
        ("حسبت الصرير من الحجر", "keep", 0.6),
        ("اتضح أن الصرير من السير مو من الحجر",
         "keep", 2.7),
        ("مشيت بين جرار الزيت", "keep", 0.6),
        ("لقيت كوخ صغير ورا المعصرة",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا المعصرة", "keep", 0.0)]},
    "قلعة-التل": {"seed": 71429361, "lead": 1.35, "plan": [
        ("صعدت قلعة التل بعد العشاء وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت قلعة التل بعد العشاء وسمعت صفير هواء",
         "keep", 0.6),
        ("وقفت عند برج القلعة", "keep", 3.0),
        ("سمعت صوت بوم عند برج القلعة", "keep", 0.6),
        ("شفت صقر أبيض واقف عند برج القلعة", "keep", 0.7),
        ("وصلت لمخزن في آخر الرصيف ورا السور الكبير "
         "بالليل أصفر", "keep", 0.6),
        ("وصلت لسفينة في آخر الرصيف ورا السور الكبير "
         "بالليل صفراء", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والراية بيدي",
         "keep_stumble", 2.9),
        ("كان معي وليد عند برج القلعة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو خالد", "keep_interjection", 0.5),
        ("كان معي خالد عند برج القلعة", "keep", 0.7),
        ("كنت أظن الصفير من البرج", "keep", 0.6),
        ("طلع الصفير من الباب مو من البرج", "keep", 2.6),
        ("طفيت مشعل القلعة ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور القلعة ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("كان معي وليد عند باب الصومعة",
     "كان معي خالد عند باب الصومعة", True, False),
    ("ناديته باسم وليد عند المعصرة",
     "لا ناديته باسم خالد مو وليد", True, False),
    ("سمعت صوت إوزة عند ساقية المعصرة",
     "لا سمعت صوت بجعة عند ساقية المعصرة مو إوزة",
     True, False),
    ("صعدت صومعة الغلال بعد المغرب وسمعت",
     "صعدت صومعة الغلال بعد المغرب وسمعت حفيف قمح",
     True, False),
    ("لقيت كوخ صغير ورا المعصرة",
     "وجدت بيت صغير ورا المعصرة", True, False),
    ("وصلت المنجم الساعة أربع بالليل",
     "لا وصلت المنجم الساعة أربع الصبح مو بالليل",
     True, False),
    ("كان عدد الأكياس ثلاثة عشر",
     "كان عدد الأكياس واحد وثلاثين مو ثلاثة عشر",
     True, False),
    ("سكرت باب المنجم ورقدت",
     "أغلقت بوابة المنجم ونمت", True, False),
    ("حملت كيس القمح إلى الصومعة",
     "شلت كيس القمح إلى الصومعة", True, False),
    ("قعدت جنب باب الصومعة أستنى أخوي",
     "جلست قرب باب الصومعة أنتظر أخوي", True, False),
    ("شفت صقر أبيض عند برج القلعة",
     "لمحت صقر أبيض عند برج القلعة", True, False),
    ("سمعت صوتا غريبا ورا باب القلعة",
     "سمعت صوتا عجيبا ورا باب القلعة", True, False),
    ("وقفت عند باب الصومعة أطالع الحقول",
     "وقفت عند باب الصومعة أنظر الحقول", True, False),
    ("علقت مشعل قديم فوق باب المنجم",
     "علقت فانوس قديم فوق باب المنجم", True, False),
    ("طفيت مشعل القلعة ونمت",
     "أطفأت نور القلعة ورقدت", True, False),
    ("مشيت بسرعة نحو باب الصومعة",
     "مشيت بهدوء نحو باب الصومعة", True, False),
    ("رجعت لبيت في آخر الحارة ورا السوق الكبير بالليل أبيض",
     "رجعت لدار في آخر الحارة ورا السوق الكبير بالليل بيضاء",
     True, False),
    ("دخلت مخزن شفت فيه باب في آخر الحي بالليل أبيض",
     "دخلت ورشة شفت فيها باب في آخر الحي بالليل بيضاء",
     True, False),
    ("رجعت لمخزني ورا الصومعة في آخر الحارة الكبيرة "
     "بالليل أسود",
     "رجعت لورشتي ورا الصومعة في آخر الحارة الكبيرة "
     "بالليل سوداء", False, True),
    ("مررت بمعمل ورا المنجم في آخر الوادي الكبير بالليل "
     "متهدم",
     "مررت بورشة ورا المنجم في آخر الوادي الكبير بالليل "
     "متهدمة", False, True),
    ("سكنت بقبوي في آخر الدار ورا الحوش الكبير بالليل أخضر",
     "سكنت بغرفتي في آخر الدار ورا الحوش الكبير بالليل "
     "خضراء", False, True),
    ("وصلت لمخزن في آخر الرصيف ورا السور الكبير بالليل "
     "أصفر",
     "وصلت لسفينة في آخر الرصيف ورا السور الكبير بالليل "
     "صفراء", False, True),
    ("دخلت المعمل في آخر الحي ورا السوق الكبير بالليل "
     "الأبيض",
     "دخلت المكتبة في آخر الحي ورا السوق الكبير بالليل "
     "البيضاء", False, True),
    ("وقفت عند باب معمل في آخر الحي ورا السوق الكبير "
     "بالليل أزرق",
     "وقفت عند باب مكتبة في آخر الحي ورا السوق الكبير "
     "بالليل زرقاء", False, True),
    ("رجعت لورشتي ورا الصومعة في آخر الحارة الكبيرة "
     "بالليل سوداء",
     "رجعت لمخزني ورا الصومعة في آخر الحارة الكبيرة "
     "بالليل أسود", False, True),
    ("مررت بمخزن كبير ورا المنجم في آخر الوادي الكبير "
     "بالليل أسود",
     "مررت بورشة كبيرة ورا المنجم في آخر الوادي الكبير "
     "بالليل سوداء", False, True),
    ("نزلت لقبو في آخر الدار ورا الحوش الكبير بالليل أخضر",
     "نزلت لغرفة في آخر الدار ورا الحوش الكبير بالليل "
     "خضراء", False, True),
    ("مشيت لبرج فوق التل العالي ورا السور الكبير بالليل "
     "أبيض",
     "مشيت لمنارة فوق التل العالي ورا السور الكبير بالليل "
     "بيضاء", False, True),
    ("وقفت عند معمل جنب المنجم في آخر الوادي الكبير "
     "بالليل أصفر",
     "وقفت عند مكتبة جنب المنجم في آخر الوادي الكبير "
     "بالليل صفراء", False, True),
    ("رحت إلى مخزني ورا المعصرة في آخر الحوش الكبير "
     "بالليل أزرق",
     "رحت إلى ورشتي ورا المعصرة في آخر الحوش الكبير "
     "بالليل زرقاء", False, True),
    ("وقفت عند باب الصومعة",
     "شفت أرنب صغير واقف عند باب الصومعة", False, True),
    ("جلست جنب عربة المنجم",
     "لمحت بومة رمادية جالسة جنب عربة المنجم",
     False, True),
    ("لقيت سنجاب صغير عند حجر المعصرة",
     "لقيت قنفذ صغير عند حجر المعصرة", False, True),
    ("شفت ذئب رمادي عند عربة المنجم",
     "شفت ضبع رمادي عند عربة المنجم", False, True),
    ("ناديت ابن عمي من عند الصومعة",
     "ناديت ابن خالي من عند الصومعة", False, True),
    ("كنت أظنها إوزة عند المعصرة",
     "طلعت بجعة عند المعصرة مو إوزة", False, True),
]

GATE_SEQUENCES = [
    ("خانة-فصل-طويل-تبقى", [
        (0.0, 2.0, "رجعت لمخزني ورا الصومعة في آخر الحارة "
                   "الكبيرة بالليل أسود"),
        (2.5, 4.5, "رجعت لورشتي ورا الصومعة في آخر الحارة "
                   "الكبيرة بالليل سوداء")],
     False),
    ("خانة-مختلطة-فصل-طويل-تبقى", [
        (0.0, 2.0, "مررت بمخزن كبير ورا المنجم في آخر "
                   "الوادي الكبير بالليل أسود"),
        (2.5, 4.5, "مررت بورشة كبيرة ورا المنجم في آخر "
                   "الوادي الكبير بالليل سوداء")],
     False),
    ("حشو-إدراكي-يبقى", [
        (0.0, 2.0, "وقفت عند باب الصومعة"),
        (5.0, 7.0, "شفت أرنب صغير واقف عند باب الصومعة"),
        (7.6, 9.6, "شفت ثعلب صغير واقف عند باب الصومعة")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي وليد عند برج القلعة"),
        (2.5, 3.0, "لا لحظة مو خالد"),
        (3.5, 5.5, "كان معي خالد عند برج القلعة")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "صعدت صومعة الغلال بعد المغرب وسمعت"),
        (2.5, 4.5,
         "صعدت صومعة الغلال بعد المغرب وسمعت حفيف قمح")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_fifth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_fifth": True,
    "pairs_fp_lte_twenty_fifth": True,
    "pairs_fn_lte_twenty_fifth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twenty_fifth": True,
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
    body = ("بصمة بوابة مرشح hybrid السادس والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث grep قبل "
            "الكتابة في ملفات المشروع بصفر نتائج)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-السادس-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-السادس-والعشرون.py"),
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
    v3 = _load("gate26_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate26_twenty_fifth",
                "مرشح-hybrid-الخامس-والعشرون.py")
    cand = _load("gate26_twenty_sixth",
                 "مرشح-hybrid-السادس-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_fifth", "ret_twenty_sixth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae26 = [], []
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
        ev["retakes_twenty_fifth"] = v3._retake_metrics(
            prev.detect_retakes_twenty_fifth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_sixth(sents)
        ev["retakes_twenty_sixth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_sixth_demoted"] = \
            det["twenty_sixth_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_sixth(
            data["realistic"])
        ev["silence_twenty_sixth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_fifth(
            script, data["realistic"])
        w26, _ = cand.align_twenty_sixth(
            script, data["realistic"])
        ev["alignment_twenty_fifth"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_sixth"] = real.timing_metrics(
            w26, ref)
        ev["auto_delete_twenty_sixth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_fifth", ev["retakes_twenty_fifth"]),
                ("ret_twenty_sixth", ev["retakes_twenty_sixth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_sixth"]["hit"]
        sil_long += ev["silence_twenty_sixth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_sixth"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twenty_fifth"]["mae_start_s"])
        mae26.append(ev["alignment_twenty_sixth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_sixth"]
        print(name, ev["retakes_twenty_fifth"],
              ev["retakes_twenty_sixth"],
              ev["silence_twenty_sixth"],
              ev["alignment_twenty_sixth"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_fifth)
    pairs26, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_sixth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_sixth(sents)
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
        "plans_retakes_twenty_fifth": agg["ret_twenty_fifth"],
        "plans_retakes_twenty_sixth": agg["ret_twenty_sixth"],
        "pairs_twenty_fifth": pairs_prev,
        "pairs_twenty_sixth": pairs26,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_fifth": mae_prev,
        "align_mae_twenty_sixth": mae26,
        "align_mae_twenty_sixth_worst_s": max(mae26),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات سادس وعشرون بلا FN",
         agg["ret_twenty_sixth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_sixth"]),
        ("خطط محاولات سادس وعشرون بلا FP",
         agg["ret_twenty_sixth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_sixth"]),
        ("خطط F1 سادس وعشرون >= خامس وعشرون",
         agg["ret_twenty_sixth"]["f1"] >= agg["ret_twenty_fifth"]["f1"],
         [agg["ret_twenty_fifth"], agg["ret_twenty_sixth"]]),
        ("أزواج TP سادس وعشرون >= 16/18",
         pairs26["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs26),
        ("أزواج FP سادس وعشرون <= 1/18",
         pairs26["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs26),
        ("أزواج سلبية شديدة FP=0",
         pairs26["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs26),
        ("أزواج TP سادس وعشرون >= خامس وعشرون",
         pairs26["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs26]),
        ("أزواج FP سادس وعشرون <= خامس وعشرون",
         pairs26["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs26]),
        ("أزواج FN سادس وعشرون <= خامس وعشرون",
         pairs26["fn"] <= pairs_prev["fn"],
         [pairs_prev, pairs26]),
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
         max(mae26)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae26)),
        ("محاذاة سادس وعشرون = خامس وعشرون حرفيًا (تفويض)",
         mae26 == mae_prev, [mae_prev, mae26]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid السادس والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات خامس وعشرون/سادس وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twenty_fifth"],
                ev["retakes_twenty_sixth"],
                ev["twenty_sixth_demoted"],
                ev["silence_twenty_sixth"],
                ev["alignment_twenty_sixth"]["mae_start_s"]))
    lines += ["أزواج خامس وعشرون: %s" % pairs_prev,
              "أزواج سادس وعشرون: %s" % pairs26]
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
        "أطول من 12 كلمة مطابقة أو فعلان/فعلى أو جمع "
        "مفصول بصفة مطابقة قد يمر FP، حال بصفة متفقة "
        "مفصولة طويلًا واسم علم ملتصق FN مراجعة لا قص، "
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
        cand = _load("gate26_test",
                     "مرشح-hybrid-السادس-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
