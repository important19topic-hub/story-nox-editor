#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة-مرشح-hybrid-الثامن-والعشرون.py — محتجزة جديدة
تمامًا لمرشح الثامن والعشرين (فصل أطول من 24 كلمة مطابقة وجمع
تكسير بلا علامة/قالب وصفة جمع غير معرفة/غير أخيرة أو بلا
إطار مكان فوق السابع والعشرين). الخطط الأربع والأزواج الـ36
والتسلسلات الخمس كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع
بوابات سابقة ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها
أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 93641011 و93641127 و93641243
و93641361 (بحث rg في ملفات المشروع قبل الكتابة:
صفر نتائج لأي منها). المعايير CRITERIA معلنة هنا قبل
التشغيل وتشمل تحسنًا مثبتًا مقابل السابع والعشرين
(انخفاض FP خططًا أو أزواجًا بلا تراجع TP/FN) وعدم
تراجع في الصمت/المحاذاة، وبصمة SHA-256 للخطط+
الأزواج+التسلسلات+المعايير وبصمتا المرشح والبوابة
تُحفظ في بصمة-بوابة-مرشح-hybrid-الثامن-والعشرون-
قبل-التشغيل.txt قبل التشغيل؛ أي تعديل لاحق يغيّر
البصمة ويُلزم بوابة جديدة ببيانات جديدة، وتُشغَّل
البوابة مرة واحدة فقط. المقارنة على نفس الخام
الموسوم: السابع والعشرون مقابل الثامن والعشرين.
قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى لو نجح
(بيانات مركبة)؛ الدمج --opt-in صريح فقط اقتراحات
بمساعدة تذكر نتيجة البوابة بصدق، والدمج لمسار لاحق.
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الثامن-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الثامن-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-الثامن-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "منجم-الفحم": {"seed": 93641011, "lead": 1.3, "plan": [
        ("نزلت منجم الفحم قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت منجم الفحم قبل المغرب وسمعت صرير عربة",
         "keep", 0.6),
        ("وقفت عند مدخل المنجم", "keep", 3.0),
        ("شفت بومة رمادية واقفة عند مدخل المنجم", "keep", 0.6),
        ("شفت صقر أبيض واقف عند مدخل المنجم", "keep", 0.7),
        ("رجعت لمخزن ورا المنجم في آخر الوادي الكبير "
         "بالليل بعد العشاء عند البئر قبل الفجر بوقت "
         "طويل وكانت الدنيا ساكنة والهوا بارد والطريق "
         "فاضي تماما وما فيه احد وكنت وحدي أسود",
         "keep", 0.6),
        ("رجعت لورشة ورا المنجم في آخر الوادي الكبير "
         "بالليل بعد العشاء عند البئر قبل الفجر بوقت "
         "طويل وكانت الدنيا ساكنة والهوا بارد والطريق "
         "فاضي تماما وما فيه احد وكنت وحدي سوداء",
         "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والحبل بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند مدخل المنجم",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند مدخل المنجم", "keep", 0.7),
        ("كنت أظن الصرير من العربة", "keep", 0.6),
        ("طلع الصرير من السكة مو من العربة", "keep", 2.7),
        ("حملت كيس الفحم إلى المنجم",
         "propose_cut_retake", 0.6),
        ("شلت كيس الفحم إلى المنجم", "keep", 0.0)]},
    "مزرعة-التمر": {"seed": 93641127, "lead": 1.4, "plan": [
        ("دخلت مزرعة التمر قبل الفجر ولمحت",
         "propose_cut_retake", 0.7),
        ("دخلت مزرعة التمر قبل الفجر ولمحت وميض قمر",
         "keep", 0.6),
        ("جلست جنب بئر المزرعة", "keep", 3.1),
        ("لمحت قط رمادي جالس جنب بئر المزرعة", "keep", 0.6),
        ("لمحت ثعلب بني واقف جنب بئر المزرعة", "keep", 0.7),
        ("وصلت لمعمل ورا المزرعة في آخر الحارة أبيض",
         "keep", 0.6),
        ("وصلت لشقق ورا المزرعة في آخر الحارة بيضاء",
         "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والمنجل بيدي",
         "keep_stumble", 2.9),
        ("وصلت المزرعة الساعة أربع بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت المزرعة الساعة أربع الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الوميض من القمر", "keep", 0.6),
        ("اتضح أن الوميض من الماء مو من القمر",
         "keep", 2.6),
        ("وقفت أطالع صناديق التمر", "keep", 0.6),
        ("سكرت باب المزرعة ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة المزرعة ونمت", "keep", 0.0)]},
    "ورشة-الحدادة": {"seed": 93641243, "lead": 1.25, "plan": [
        ("دخلت ورشة الحدادة قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت ورشة الحدادة قبل الظهر وسمعت صرير مطرقة",
         "keep", 0.6),
        ("وقفت عند باب الورشة", "keep", 3.2),
        ("شفت إوزة بيضاء عند باب الورشة", "keep", 0.6),
        ("شفت بجعة بيضاء عند باب الورشة", "keep", 0.7),
        ("مررت بالبيوت ورا الورشة في آخر الحارة قديمة",
         "keep", 0.6),
        ("مررت بالشقق ورا الورشة في آخر الحارة قديمة",
         "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والمطرقة بيدي",
         "keep_stumble", 2.9),
        ("ناديته باسم سالم مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم ماجد مرتين مو سالم", "keep", 0.7),
        ("حسبت الصرير من المطرقة", "keep", 0.6),
        ("اتضح أن الصرير من السندان مو من المطرقة",
         "keep", 2.7),
        ("مشيت بين قطع الحديد", "keep", 0.6),
        ("لقيت كوخ صغير ورا الورشة",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا الورشة", "keep", 0.0)]},
    "برج-المراقبة": {"seed": 93641361, "lead": 1.35, "plan": [
        ("صعدت برج المراقبة بعد العشاء وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت برج المراقبة بعد العشاء وسمعت صفير ريح",
         "keep", 0.6),
        ("وقفت عند سلم البرج", "keep", 3.0),
        ("سمعت صوت بوم عند سلم البرج", "keep", 0.6),
        ("شفت صقر أبيض واقف عند سلم البرج", "keep", 0.7),
        ("شفت معمل ورا البرج في آخر الحي أبيض",
         "keep", 0.6),
        ("شفت مكتبة ورا البرج في آخر الحي بيضاء",
         "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والحقيبة بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند سلم البرج",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند سلم البرج", "keep", 0.7),
        ("كنت أظن الصفير من الريح", "keep", 0.6),
        ("طلع الصفير من النافذة مو من الريح", "keep", 2.6),
        ("طفيت مصباح البرج ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور البرج ورقدت", "keep", 0.0)]},
}

_LONG = ("ورا المنجم في آخر الوادي الكبير بالليل بعد "
         "العشاء عند البئر قبل الفجر بوقت طويل وكانت "
         "الدنيا ساكنة والهوا بارد والطريق فاضي تماما "
         "وما فيه احد وكنت وحدي")

GATE_PAIRS = [
    ("كان معي سالم عند مدخل المنجم",
     "كان معي ماجد عند مدخل المنجم", True, False),
    ("ناديته باسم سالم عند الورشة",
     "لا ناديته باسم ماجد مو سالم", True, False),
    ("سمعت صوت إوزة عند باب الورشة",
     "لا سمعت صوت بجعة عند باب الورشة مو إوزة",
     True, False),
    ("نزلت منجم الفحم قبل المغرب وسمعت",
     "نزلت منجم الفحم قبل المغرب وسمعت صرير عربة",
     True, False),
    ("لقيت كوخ صغير ورا الورشة",
     "وجدت بيت صغير ورا الورشة", True, False),
    ("وصلت المزرعة الساعة أربع بالليل",
     "لا وصلت المزرعة الساعة أربع الصبح مو بالليل",
     True, False),
    ("كان عدد الصناديق ثلاثة عشر",
     "كان عدد الصناديق واحد وثلاثين مو ثلاثة عشر",
     True, False),
    ("سكرت باب المزرعة ورقدت",
     "أغلقت بوابة المزرعة ونمت", True, False),
    ("حملت كيس الفحم إلى المنجم",
     "شلت كيس الفحم إلى المنجم", True, False),
    ("قعدت جنب مدخل المنجم أستنى أخوي",
     "جلست قرب مدخل المنجم أنتظر أخوي", True, False),
    ("شفت صقر أبيض عند سلم البرج",
     "لمحت صقر أبيض عند سلم البرج", True, False),
    ("سمعت صوتا غريبا ورا باب الورشة",
     "سمعت صوتا عجيبا ورا باب الورشة", True, False),
    ("وقفت عند مدخل المنجم أطالع الحقول",
     "وقفت عند مدخل المنجم أنظر الحقول", True, False),
    ("طفيت مصباح البرج ونمت",
     "أطفأت نور البرج ورقدت", True, False),
    ("مشيت بسرعة نحو مدخل المنجم",
     "مشيت بهدوء نحو مدخل المنجم", True, False),
    ("رجعت لبيت " + _LONG + " أبيض",
     "رجعت لدار " + _LONG + " بيضاء", True, False),
    ("دخلت مخزن شفت فيه باب " + _LONG + " أبيض",
     "دخلت ورشة شفت فيها باب " + _LONG + " بيضاء",
     True, False),
    ("مررت بالبيوت في آخر الحارة قديمة",
     "مررت بالمنازل في آخر الحارة قديمة", True, False),
    ("رجعت لمخزن " + _LONG + " أسود",
     "رجعت لورشة " + _LONG + " سوداء", False, True),
    ("مررت بمعمل " + _LONG + " متهدم",
     "مررت بمكتبة " + _LONG + " متهدمة", False, True),
    ("نزلت لقبو " + _LONG + " أخضر",
     "نزلت لغرفة " + _LONG + " خضراء", False, True),
    ("مشيت لبرج " + _LONG + " عطشان",
     "مشيت لمنارة " + _LONG + " عطشى", False, True),
    ("مررت بالبيوت " + _LONG + " القديمة",
     "مررت بالشقق " + _LONG + " القديمة", False, True),
    ("وصلت لمصنع " + _LONG + " الأبيض",
     "وصلت لمحلات " + _LONG + " البيضاء", False, True),
    ("وصلت لمعمل ورا المزرعة في آخر الحارة أبيض",
     "وصلت لشقق ورا المزرعة في آخر الحارة بيضاء",
     False, True),
    ("وصلت لمصنع في آخر الحي متهدم",
     "وصلت لغرف في آخر الحي متهدمة", False, True),
    ("وصلت لمخزن في آخر الحي أبيض",
     "وصلت لأبواب في آخر الحي بيضاء", False, True),
    ("وصلت لمعمل في آخر الحي أسود",
     "وصلت لجبال في آخر الحي سوداء", False, True),
    ("وصلت لمصنع في آخر الحي أزرق",
     "وصلت لمدن في آخر الحي زرقاء", False, True),
    ("مررت بالبيوت ورا الورشة في آخر الحارة قديمة",
     "مررت بالشقق ورا الورشة في آخر الحارة قديمة",
     False, True),
    ("مررت بالبيوت ورا الورشة في آخر الحارة متهدمة",
     "مررت بالغرف ورا الورشة في آخر الحارة متهدمة",
     False, True),
    ("مررت بالبيوت قديمة ورا الورشة في آخر الحارة",
     "مررت بالشقق قديمة ورا الورشة في آخر الحارة",
     False, True),
    ("شفت معمل ورا البرج في آخر الحي أبيض",
     "شفت مكتبة ورا البرج في آخر الحي بيضاء",
     False, True),
    ("شفت مخزن ورا البرج في آخر الحي متهدم",
     "شفت ورشة ورا البرج في آخر الحي متهدمة",
     False, True),
    ("المعمل ورا البرج في آخر الحي أبيض",
     "المكتبة ورا البرج في آخر الحي بيضاء",
     False, True),
    ("المخزن ورا البرج في آخر الحي أسود",
     "الشقق ورا البرج في آخر الحي سوداء",
     False, True),
]

GATE_SEQUENCES = [
    ("خانة-فصل-بلا-سقف-تبقى", [
        (0.0, 2.0, "رجعت لمخزن " + _LONG + " أسود"),
        (2.5, 4.5, "رجعت لورشة " + _LONG + " سوداء")],
     False),
    ("خانة-تكسير-تبقى", [
        (0.0, 2.0,
         "وصلت لمعمل ورا المزرعة في آخر الحارة أبيض"),
        (2.5, 4.5,
         "وصلت لشقق ورا المزرعة في آخر الحارة بيضاء")],
     False),
    ("خانة-صفة-غير-معرفة-تبقى", [
        (0.0, 2.0,
         "مررت بالبيوت ورا الورشة في آخر الحارة قديمة"),
        (2.5, 4.5,
         "مررت بالشقق ورا الورشة في آخر الحارة قديمة")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي سالم عند سلم البرج"),
        (2.5, 3.0, "لا لحظة مو ماجد"),
        (3.5, 5.5, "كان معي ماجد عند سلم البرج")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "نزلت منجم الفحم قبل المغرب وسمعت"),
        (2.5, 4.5,
         "نزلت منجم الفحم قبل المغرب وسمعت صرير عربة")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_seventh": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_seventh": True,
    "pairs_fp_lte_twenty_seventh": True,
    "pairs_fn_lte_twenty_seventh": True,
    "improvement_proven_vs_twenty_seventh": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twenty_seventh": True,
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
    body = ("بصمة بوابة مرشح hybrid الثامن والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث grep قبل "
            "الكتابة في ملفات المشروع بصفر نتائج)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الثامن-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-الثامن-والعشرون.py"),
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
    v3 = _load("gate28_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate28_twenty_seventh",
                "مرشح-hybrid-السابع-والعشرون.py")
    cand = _load("gate28_twenty_eighth",
                 "مرشح-hybrid-الثامن-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_seventh", "ret_twenty_eighth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae28 = [], []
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
        ev["retakes_twenty_seventh"] = v3._retake_metrics(
            prev.detect_retakes_twenty_seventh(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_eighth(sents)
        ev["retakes_twenty_eighth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_eighth_demoted"] = \
            det["twenty_eighth_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_eighth(
            data["realistic"])
        ev["silence_twenty_eighth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_seventh(
            script, data["realistic"])
        w28, _ = cand.align_twenty_eighth(
            script, data["realistic"])
        ev["alignment_twenty_seventh"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_eighth"] = real.timing_metrics(
            w28, ref)
        ev["auto_delete_twenty_eighth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_seventh", ev["retakes_twenty_seventh"]),
                ("ret_twenty_eighth", ev["retakes_twenty_eighth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_eighth"]["hit"]
        sil_long += ev["silence_twenty_eighth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_eighth"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twenty_seventh"]["mae_start_s"])
        mae28.append(ev["alignment_twenty_eighth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_eighth"]
        print(name, ev["retakes_twenty_seventh"],
              ev["retakes_twenty_eighth"],
              ev["silence_twenty_eighth"],
              ev["alignment_twenty_eighth"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_seventh)
    pairs28, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_eighth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_eighth(sents)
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
        "plans_retakes_twenty_seventh": agg["ret_twenty_seventh"],
        "plans_retakes_twenty_eighth": agg["ret_twenty_eighth"],
        "pairs_twenty_seventh": pairs_prev,
        "pairs_twenty_eighth": pairs28,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_seventh": mae_prev,
        "align_mae_twenty_eighth": mae28,
        "align_mae_twenty_eighth_worst_s": max(mae28),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات ثامن وعشرون بلا FN",
         agg["ret_twenty_eighth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_eighth"]),
        ("خطط محاولات ثامن وعشرون بلا FP",
         agg["ret_twenty_eighth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_eighth"]),
        ("خطط F1 ثامن وعشرون >= سابع وعشرون",
         agg["ret_twenty_eighth"]["f1"] >= agg["ret_twenty_seventh"]["f1"],
         [agg["ret_twenty_seventh"], agg["ret_twenty_eighth"]]),
        ("أزواج TP ثامن وعشرون >= 16/18",
         pairs28["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs28),
        ("أزواج FP ثامن وعشرون <= 1/18",
         pairs28["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs28),
        ("أزواج سلبية شديدة FP=0",
         pairs28["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs28),
        ("أزواج TP ثامن وعشرون >= سابع وعشرون",
         pairs28["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs28]),
        ("أزواج FP ثامن وعشرون <= سابع وعشرون",
         pairs28["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs28]),
        ("أزواج FN ثامن وعشرون <= سابع وعشرون",
         pairs28["fn"] <= pairs_prev["fn"],
         [pairs_prev, pairs28]),
        ("تحسن مثبت مقابل سابع وعشرون بلا تراجع",
         (agg["ret_twenty_eighth"]["fp"]
          < agg["ret_twenty_seventh"]["fp"]
          or pairs28["fp"] < pairs_prev["fp"])
         and pairs28["tp"] >= pairs_prev["tp"]
         and agg["ret_twenty_eighth"]["fn"]
         <= agg["ret_twenty_seventh"]["fn"],
         [agg["ret_twenty_seventh"],
          agg["ret_twenty_eighth"], pairs_prev, pairs28]),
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
         max(mae28)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae28)),
        ("محاذاة ثامن وعشرون = سابع وعشرون حرفيًا (تفويض)",
         mae28 == mae_prev, [mae_prev, mae28]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid الثامن والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات سابع وعشرون/ثامن وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twenty_seventh"],
                ev["retakes_twenty_eighth"],
                ev["twenty_eighth_demoted"],
                ev["silence_twenty_eighth"],
                ev["alignment_twenty_eighth"]["mae_start_s"]))
    lines += ["أزواج سابع وعشرون: %s" % pairs_prev,
              "أزواج ثامن وعشرون: %s" % pairs28]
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
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، ذيل "
        "غير مطابق الطول أو فرق لاحق غير جنسي أو صفة "
        "مطابقة مذكرة/فعلى ملتبسة بالنسبي أو قيمة بلا "
        "صفة لاحقة قد يمر FP، حال أو اسم علم ملتصق "
        "بصفة متفقة مفصولة طويلًا وجمع مرادف غير سكني "
        "وقيمة غير مكان باتفاق جنس وثلاثي مفرد مذكر "
        "بصفة مؤنثة FN مراجعة لا قص، لا سماع/مشاهدة "
        "بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر؛ "
        "اقتراحات فقط باعتماد بشري "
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
        cand = _load("gate28_test",
                     "مرشح-hybrid-الثامن-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
