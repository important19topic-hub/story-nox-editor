#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة-مرشح-hybrid-التاسع-والعشرون.py — محتجزة جديدة
تمامًا لمرشح التاسع والعشرين (انكماش انجراف داخلي
لجملة طويلة فوق الثامن والعشرين، يصلح بند محاذاة
الخطط الذي فشلت به بوابة الثامن والعشرين 16/17
بـMAE أسوأ 0.1086>0.10). الخطط الأربع (في كل منها
جملتان طويلتان 31 كلمة) والأزواج الـ36 والتسلسلات
الخمس كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع
بوابات سابقة ولا مع أمثلة المرشح المكشوفة، ولم
تُشغَّل عليها أي نسخة من المرشح قبل تثبيت هذا
الملف وبصمته. البذور جديدة تمامًا: خطط 104729011
و104729127 و104729243 و104729361 (بحث grep في
ملفات المشروع النصية قبل الكتابة: صفر نتائج لأي
منها). المعايير CRITERIA معلنة هنا قبل التشغيل
وتشمل محاذاة أسوأ <= 0.10ث بلا تخفيف عتبة، وعدم
تراجع أسوأ محاذاة عن الثامن والعشرين، وتحسنًا
مثبتًا في المحاذاة (أسوأ أو متوسط أدنى قطعًا)،
وعدم تراجع خطط/أزواج/صمت. بصمة SHA-256 للخطط+
الأزواج+التسلسلات+المعايير وبصمتا المرشح والبوابة
تُحفظ في بصمة-بوابة-مرشح-hybrid-التاسع-والعشرون-
قبل-التشغيل.txt قبل التشغيل؛ أي تعديل لاحق يغيّر
البصمة ويُلزم بوابة جديدة ببيانات جديدة، وتُشغَّل
البوابة مرة واحدة فقط. المقارنة على نفس الخام
الموسوم: الثامن والعشرون مقابل التاسع والعشرين.
قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى لو نجح
(بيانات مركبة)؛ الدمج --opt-in صريح فقط اقتراحات
بمساعدة تذكر نتيجة البوابة بصدق.
auto_delete/auto_apply=False دائمًا؛ لا حذف آلي ولا
B-roll ولا ثري دي ولا نشر ولا مدفوع.
CLI: بصمة | تشغيل | اختبار
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_JSON = os.path.join(
    HERE, "نتائج-بوابة-مرشح-hybrid-التاسع-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-التاسع-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-التاسع-والعشرون-قبل-التشغيل.txt")

_F1 = ("ورا السوق في آخر الشارع الضيق بالليل بعد العشاء "
       "عند الرصيف قبل الفجر بوقت طويل وكانت الدنيا "
       "ساكنة والهوا بارد والطريق فاضي تماما وما فيه "
       "احد وكنت وحدي")
_F2 = ("ورا البئر في آخر الدرب الترابي بالليل بعد العشاء "
       "عند الساقية قبل الفجر بوقت طويل وكانت الدنيا "
       "ساكنة والهوا بارد والطريق فاضي تماما وما فيه "
       "احد وكنت وحدي")
_F3 = ("ورا المكتبة في آخر الزقاق القديم بالليل بعد "
       "العشاء عند النافورة قبل الفجر بوقت طويل وكانت "
       "الدنيا ساكنة والهوا بارد والطريق فاضي تماما "
       "وما فيه احد وكنت وحدي")
_F4 = ("ورا المرصد في آخر الطريق الجبلي بالليل بعد "
       "العشاء عند الصخرة قبل الفجر بوقت طويل وكانت "
       "الدنيا ساكنة والهوا بارد والطريق فاضي تماما "
       "وما فيه احد وكنت وحدي")

GATE_PLANS = {
    "سوق-السمك": {"seed": 104729011, "lead": 1.3, "plan": [
        ("دخلت سوق السمك قبل المغرب ولمحت",
         "propose_cut_retake", 0.7),
        ("دخلت سوق السمك قبل المغرب ولمحت وميض مصباح",
         "keep", 0.6),
        ("وقفت عند رصيف السوق", "keep", 3.0),
        ("شفت بومة رمادية واقفة عند رصيف السوق", "keep", 0.6),
        ("شفت صقر أبيض واقف عند رصيف السوق", "keep", 0.7),
        ("رجعت لقبو " + _F1 + " أسود", "keep", 0.6),
        ("رجعت لغرفة " + _F1 + " سوداء", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والشبكة بيدي",
         "keep_stumble", 2.9),
        ("كان معي راكان عند رصيف السوق",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سلمان", "keep_interjection", 0.5),
        ("كان معي سلمان عند رصيف السوق", "keep", 0.7),
        ("كنت أظن الوميض من المصباح", "keep", 0.6),
        ("طلع الوميض من الماء مو من المصباح", "keep", 2.7),
        ("حملت صندوق السمك إلى السوق",
         "propose_cut_retake", 0.6),
        ("شلت صندوق السمك إلى السوق", "keep", 0.0)]},
    "بئر-الضيعة": {"seed": 104729127, "lead": 1.4, "plan": [
        ("نزلت درب البئر قبل الفجر وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت درب البئر قبل الفجر وسمعت خرير ماء",
         "keep", 0.6),
        ("جلست جنب حافة البئر", "keep", 3.1),
        ("لمحت قط رمادي جالس جنب حافة البئر", "keep", 0.6),
        ("لمحت ثعلب بني واقف جنب حافة البئر", "keep", 0.7),
        ("وصلت لمعمل " + _F2 + " أبيض", "keep", 0.6),
        ("وصلت لقاعة " + _F2 + " بيضاء", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والدلو بيدي",
         "keep_stumble", 2.9),
        ("وصلت البئر الساعة ثلاث بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت البئر الساعة ثلاث الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الخرير من الساقية", "keep", 0.6),
        ("اتضح أن الخرير من القناة مو من الساقية",
         "keep", 2.6),
        ("وقفت أطالع سطح الماء", "keep", 0.6),
        ("سكرت غطاء البئر ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت غطاء البئر ونمت", "keep", 0.0)]},
    "مكتبة-الحارة": {"seed": 104729243, "lead": 1.25, "plan": [
        ("دخلت مكتبة الحارة قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت مكتبة الحارة قبل الظهر وسمعت حفيف ورق",
         "keep", 0.6),
        ("وقفت عند باب المكتبة", "keep", 3.2),
        ("شفت إوزة بيضاء عند باب المكتبة", "keep", 0.6),
        ("شفت بجعة بيضاء عند باب المكتبة", "keep", 0.7),
        ("مررت بمخزن " + _F3 + " متهدم", "keep", 0.6),
        ("مررت بصالة " + _F3 + " متهدمة", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والكتاب بيدي",
         "keep_stumble", 2.9),
        ("ناديته باسم راكان مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم سلمان مرتين مو راكان", "keep", 0.7),
        ("حسبت الحفيف من الورق", "keep", 0.6),
        ("اتضح أن الحفيف من الستارة مو من الورق",
         "keep", 2.7),
        ("مشيت بين رفوف الكتب", "keep", 0.6),
        ("لقيت كوخ صغير ورا المكتبة",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا المكتبة", "keep", 0.0)]},
    "مرصد-التل": {"seed": 104729361, "lead": 1.35, "plan": [
        ("صعدت مرصد التل بعد العشاء وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت مرصد التل بعد العشاء وسمعت صفير ريح",
         "keep", 0.6),
        ("وقفت عند سلم المرصد", "keep", 3.0),
        ("سمعت صوت بوم عند سلم المرصد", "keep", 0.6),
        ("شفت صقر أبيض واقف عند سلم المرصد", "keep", 0.7),
        ("مشيت لبرج " + _F4 + " أخضر", "keep", 0.6),
        ("مشيت لمنارة " + _F4 + " خضراء", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والمنظار بيدي",
         "keep_stumble", 2.9),
        ("كان معي راكان عند سلم المرصد",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سلمان", "keep_interjection", 0.5),
        ("كان معي سلمان عند سلم المرصد", "keep", 0.7),
        ("كنت أظن الصفير من الريح", "keep", 0.6),
        ("طلع الصفير من القبة مو من الريح", "keep", 2.6),
        ("طفيت مصباح المرصد ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور المرصد ورقدت", "keep", 0.0)]},
}

_LONG = _F1

GATE_PAIRS = [
    ("كان معي راكان عند رصيف السوق",
     "كان معي سلمان عند رصيف السوق", True, False),
    ("ناديته باسم راكان عند المكتبة",
     "لا ناديته باسم سلمان مو راكان", True, False),
    ("سمعت صوت إوزة عند باب المكتبة",
     "لا سمعت صوت بجعة عند باب المكتبة مو إوزة",
     True, False),
    ("دخلت سوق السمك قبل المغرب ولمحت",
     "دخلت سوق السمك قبل المغرب ولمحت وميض مصباح",
     True, False),
    ("لقيت كوخ صغير ورا المكتبة",
     "وجدت بيت صغير ورا المكتبة", True, False),
    ("وصلت البئر الساعة ثلاث بالليل",
     "لا وصلت البئر الساعة ثلاث الصبح مو بالليل",
     True, False),
    ("كان عدد الصناديق خمسة عشر",
     "كان عدد الصناديق واحد وخمسين مو خمسة عشر",
     True, False),
    ("سكرت غطاء البئر ورقدت",
     "أغلقت غطاء البئر ونمت", True, False),
    ("حملت صندوق السمك إلى السوق",
     "شلت صندوق السمك إلى السوق", True, False),
    ("قعدت جنب رصيف السوق أستنى أخوي",
     "جلست قرب رصيف السوق أنتظر أخوي", True, False),
    ("شفت صقر أبيض عند سلم المرصد",
     "لمحت صقر أبيض عند سلم المرصد", True, False),
    ("سمعت صوتا غريبا ورا باب المكتبة",
     "سمعت صوتا عجيبا ورا باب المكتبة", True, False),
    ("وقفت عند رصيف السوق أطالع القوارب",
     "وقفت عند رصيف السوق أنظر القوارب", True, False),
    ("طفيت مصباح المرصد ونمت",
     "أطفأت نور المرصد ورقدت", True, False),
    ("مشيت بسرعة نحو رصيف السوق",
     "مشيت بهدوء نحو رصيف السوق", True, False),
    ("رجعت لبيت " + _LONG + " أبيض",
     "رجعت لدار " + _LONG + " بيضاء", True, False),
    ("دخلت قبو شفت فيه باب " + _LONG + " أبيض",
     "دخلت غرفة شفت فيها باب " + _LONG + " بيضاء",
     True, False),
    ("مررت بالبيوت في آخر الزقاق قديمة",
     "مررت بالمنازل في آخر الزقاق قديمة", True, False),
    ("رجعت لقبو " + _LONG + " أسود",
     "رجعت لغرفة " + _LONG + " سوداء", False, True),
    ("مررت بمعمل " + _LONG + " متهدم",
     "مررت بقاعة " + _LONG + " متهدمة", False, True),
    ("نزلت لمخزن " + _LONG + " أخضر",
     "نزلت لصالة " + _LONG + " خضراء", False, True),
    ("مشيت لبرج " + _LONG + " عطشان",
     "مشيت لمنارة " + _LONG + " عطشى", False, True),
    ("مررت بالبيوت " + _LONG + " القديمة",
     "مررت بالشقق " + _LONG + " القديمة", False, True),
    ("وصلت لمعمل " + _LONG + " الأبيض",
     "وصلت لمحلات " + _LONG + " البيضاء", False, True),
    ("وصلت لمعمل ورا البئر في آخر الدرب أبيض",
     "وصلت لشقق ورا البئر في آخر الدرب بيضاء",
     False, True),
    ("وصلت لقبو في آخر الحي متهدم",
     "وصلت لغرف في آخر الحي متهدمة", False, True),
    ("وصلت لمخزن في آخر الحي أبيض",
     "وصلت لأبواب في آخر الحي بيضاء", False, True),
    ("وصلت لمعمل في آخر الحي أسود",
     "وصلت لجبال في آخر الحي سوداء", False, True),
    ("وصلت لقبو في آخر الحي أزرق",
     "وصلت لمدن في آخر الحي زرقاء", False, True),
    ("مررت بالبيوت ورا المكتبة في آخر الزقاق قديمة",
     "مررت بالشقق ورا المكتبة في آخر الزقاق قديمة",
     False, True),
    ("مررت بالبيوت ورا المكتبة في آخر الزقاق متهدمة",
     "مررت بالغرف ورا المكتبة في آخر الزقاق متهدمة",
     False, True),
    ("مررت بالبيوت قديمة ورا المكتبة في آخر الزقاق",
     "مررت بالشقق قديمة ورا المكتبة في آخر الزقاق",
     False, True),
    ("شفت معمل ورا المرصد في آخر الحي أبيض",
     "شفت مكتبة ورا المرصد في آخر الحي بيضاء",
     False, True),
    ("شفت مخزن ورا المرصد في آخر الحي متهدم",
     "شفت صالة ورا المرصد في آخر الحي متهدمة",
     False, True),
    ("المعمل ورا المرصد في آخر الحي أبيض",
     "المكتبة ورا المرصد في آخر الحي بيضاء",
     False, True),
    ("المخزن ورا المرصد في آخر الحي أسود",
     "الشقق ورا المرصد في آخر الحي سوداء",
     False, True),
]

GATE_SEQUENCES = [
    ("خانة-فصل-بلا-سقف-تبقى", [
        (0.0, 2.0, "رجعت لقبو " + _LONG + " أسود"),
        (2.5, 4.5, "رجعت لغرفة " + _LONG + " سوداء")],
     False),
    ("خانة-تكسير-تبقى", [
        (0.0, 2.0,
         "وصلت لمعمل ورا البئر في آخر الدرب أبيض"),
        (2.5, 4.5,
         "وصلت لشقق ورا البئر في آخر الدرب بيضاء")],
     False),
    ("خانة-صفة-غير-معرفة-تبقى", [
        (0.0, 2.0,
         "مررت بالبيوت ورا المكتبة في آخر الزقاق قديمة"),
        (2.5, 4.5,
         "مررت بالشقق ورا المكتبة في آخر الزقاق قديمة")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي راكان عند سلم المرصد"),
        (2.5, 3.0, "لا لحظة مو سلمان"),
        (3.5, 5.5, "كان معي سلمان عند سلم المرصد")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت سوق السمك قبل المغرب ولمحت"),
        (2.5, 4.5,
         "دخلت سوق السمك قبل المغرب ولمحت وميض مصباح")],
     True),
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_eighth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_eighth": True,
    "pairs_fp_lte_twenty_eighth": True,
    "pairs_fn_lte_twenty_eighth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_worst_lte_twenty_eighth": True,
    "align_improvement_proven_vs_twenty_eighth": True,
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
    body = ("بصمة بوابة مرشح hybrid التاسع والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث grep قبل "
            "الكتابة في ملفات المشروع النصية بصفر نتائج)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-التاسع-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-التاسع-والعشرون.py"),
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
    v3 = _load("gate29_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate29_twenty_eighth",
                 "مرشح-hybrid-الثامن-والعشرون.py")
    cand = _load("gate29_twenty_ninth",
                 "مرشح-hybrid-التاسع-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_eighth", "ret_twenty_ninth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae29 = [], []
    auto_any = False
    review_nonzero = 0
    for name, spec in GATE_PLANS.items():
        data = v3._build_plan_audio(
            spec["plan"], spec["seed"], lead=spec["lead"])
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
        ev = {}
        ev["retakes_twenty_eighth"] = v3._retake_metrics(
            prev.detect_retakes_twenty_eighth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_ninth(sents)
        ev["retakes_twenty_ninth"] = v3._retake_metrics(
            det["proposals"], utts)
        sil, _m = cand.propose_silence_twenty_ninth(
            data["realistic"])
        ev["silence_twenty_ninth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_eighth(
            script, data["realistic"])
        w29, meta29 = cand.align_twenty_ninth(
            script, data["realistic"])
        ev["alignment_twenty_eighth"] = \
            real.timing_metrics(wa, ref)
        ev["alignment_twenty_ninth"] = \
            real.timing_metrics(w29, ref)
        ev["drift_shrink_applied"] = bool(
            meta29.get("drift_shrink_applied"))
        ev["drift_shrink_report"] = \
            meta29.get("drift_shrink_report")
        ev["auto_delete_twenty_ninth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_eighth",
                 ev["retakes_twenty_eighth"]),
                ("ret_twenty_ninth",
                 ev["retakes_twenty_ninth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_ninth"]["hit"]
        sil_long += ev["silence_twenty_ninth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_ninth"].get(
                "speech_eaten_s", 0.0))
        mae_prev.append(
            ev["alignment_twenty_eighth"]["mae_start_s"])
        mae29.append(
            ev["alignment_twenty_ninth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_ninth"]
        print(name, ev["retakes_twenty_eighth"],
              ev["retakes_twenty_ninth"],
              ev["silence_twenty_ninth"],
              "MAE28", mae_prev[-1], "MAE29", mae29[-1],
              "shrink", ev["drift_shrink_applied"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_eighth)
    pairs29, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_ninth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_ninth(sents)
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
        "plans_retakes_twenty_eighth": agg["ret_twenty_eighth"],
        "plans_retakes_twenty_ninth": agg["ret_twenty_ninth"],
        "pairs_twenty_eighth": pairs_prev,
        "pairs_twenty_ninth": pairs29,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_eighth": mae_prev,
        "align_mae_twenty_ninth": mae29,
        "align_mae_twenty_eighth_worst_s": max(mae_prev),
        "align_mae_twenty_ninth_worst_s": max(mae29),
        "align_mae_twenty_eighth_mean_s":
            round(statistics.mean(mae_prev), 4),
        "align_mae_twenty_ninth_mean_s":
            round(statistics.mean(mae29), 4),
        "drift_shrink_plans": [
            n for n, ev in plans_out.items()
            if ev["drift_shrink_applied"]],
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات تاسع وعشرون بلا FN",
         agg["ret_twenty_ninth"]["fn"]
         <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_ninth"]),
        ("خطط محاولات تاسع وعشرون بلا FP",
         agg["ret_twenty_ninth"]["fp"]
         <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_ninth"]),
        ("خطط F1 تاسع وعشرون >= ثامن وعشرون",
         agg["ret_twenty_ninth"]["f1"]
         >= agg["ret_twenty_eighth"]["f1"],
         [agg["ret_twenty_eighth"],
          agg["ret_twenty_ninth"]]),
        ("أزواج TP تاسع وعشرون >= 16/18",
         pairs29["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs29),
        ("أزواج FP تاسع وعشرون <= 1/18",
         pairs29["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs29),
        ("أزواج سلبية شديدة FP=0",
         pairs29["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs29),
        ("أزواج TP تاسع وعشرون >= ثامن وعشرون",
         pairs29["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs29]),
        ("أزواج FP تاسع وعشرون <= ثامن وعشرون",
         pairs29["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs29]),
        ("أزواج FN تاسع وعشرون <= ثامن وعشرون",
         pairs29["fn"] <= pairs_prev["fn"],
         [pairs_prev, pairs29]),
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
         max(mae29)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae29)),
        ("محاذاة أسوأ تاسع وعشرون <= ثامن وعشرون",
         max(mae29) <= max(mae_prev),
         [mae_prev, mae29]),
        ("تحسن محاذاة مثبت مقابل ثامن وعشرون",
         max(mae29) < max(mae_prev)
         or statistics.mean(mae29)
         < statistics.mean(mae_prev),
         [mae_prev, mae29]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid التاسع والعشرين (خطط "
        "وأزواج وتسلسلات وبذور محتجزة جديدة تمامًا، "
        "معايير مجمدة وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات ثامن وعشرون/تاسع وعشرون %s | %s "
            "صمت %s MAE ثامن وعشرون %s تاسع وعشرون %s "
            "انكماش %s" % (
                name, ev["retakes_twenty_eighth"],
                ev["retakes_twenty_ninth"],
                ev["silence_twenty_ninth"],
                ev["alignment_twenty_eighth"]["mae_start_s"],
                ev["alignment_twenty_ninth"]["mae_start_s"],
                ev["drift_shrink_applied"]))
    lines += ["أزواج ثامن وعشرون: %s" % pairs_prev,
              "أزواج تاسع وعشرون: %s" % pairs29]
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
            "رغم النجاح لا فرض افتراضي لكون البيانات "
            "مركبة؛ الدمج --opt-in صريح فقط بمساعدة تذكر "
            "النجاح" if verdict else
            "فشلت البوابة المحتجزة: لا فرض افتراضي، "
            "والدمج أمر اختياري صريح --opt-in فقط "
            "بمساعدة تذكر الفشل إن ثبت تحسن فئات الهدف؛ "
            "الفشل موثق والبوابة صارت مكشوفة"))
    lines.append(
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، "
        "انجراف جملة قصيرة أو دون حدي الانحراف يبقى، "
        "أولوية جذر الحروف تقريب مدة فقد يضر انكماش "
        "جملة منحرفة شرعيًا بوقفات داخلية، لا "
        "سماع/مشاهدة بشرية ولا فحص هاتف، غير جاهز "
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
        cand = _load("gate29_test",
                     "مرشح-hybrid-التاسع-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
