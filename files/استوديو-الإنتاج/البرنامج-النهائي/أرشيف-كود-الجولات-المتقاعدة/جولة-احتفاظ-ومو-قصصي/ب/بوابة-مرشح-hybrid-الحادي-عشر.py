#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الحادي-عشر.py — بوابة محتجزة جديدة تمامًا
للمرشح الحادي عشر (حارس كشف قصصي «مو X» بانتقال الموقف
المعرفي فوق العاشر؛ صمت/محاذاة تفويض حرفي للعاشر).
الخطط الأربع (بذور 20600101/20600117/20600203/20600219)
والأزواج الـ36 وحالات الصوت الـ18 (بذور 9961001-9961018)
كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات سابقة ولا
مع أمثلة ضبط المرشح المكشوفة، والبذور غير مستخدمة قط
(متحقق بالبحث في ملفات المشروع قبل الكتابة: لا ظهور
20600xxx ولا 99610xx)، ولم تُشغَّل عليها أي نسخة من
المرشح قبل تثبيت هذا الملف وبصمته. الخطط والأزواج
تتضمن عمدًا: كشفًا قصصيًا ظن←اكتشاف/تقرير وتقرير←اكتشاف
(يبقى بجمليته)، وتصحيح نفس الموقف ظن←ظن واكتشاف←اكتشاف
وإصلاحًا صريحًا (يُقترح قص الأول)، وتقدمًا زمنيًا،
واستبدال خانة، ومرادفات، ومحاولات ناقصة واعتراضًا.
المعايير CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256
للخطط+الأزواج+الحالات+السطور+المعايير وبصمتا المرشح
والبوابة تُحفظ في بصمة-بوابة-مرشح-hybrid-الحادي-عشر-
قبل-التشغيل.txt قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة
ويُلزم بوابة جديدة ببيانات جديدة. المقارنة على نفس الخام
الموسوم: العاشر (قبل) مقابل الحادي عشر (بعد) في خطط
المحاولات والأزواج والمحاذاة؛ الصوت يُقاس بالحادي عشر
ومساره مفوّض حرفيًا للعاشر في الكود فلا قياس مكرر.
قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى لو نجح (بيانات
مركبة)؛ الدمج أمر اختياري صريح --opt-in فقط اقتراحات،
ومساعدته تذكر نتيجة البوابة بصدق، وفاشل لا يُفرض من
مركّب. auto_delete/auto_apply=False دائمًا؛ لا حذف آلي
ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
حدود: فورمانت مركب معلوم التوقيت ليس راويًا بشريًا؛
الهمس تحت الأرضية حماية قص وreview لا كشف.
CLI: بصمة | تشغيل | اختبار
"""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json

import hashlib
import importlib.util
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.normpath(os.path.join(
    HERE, "..", "..", "البرنامج-النهائي"))
SR = 16000
RESULTS_JSON = os.path.join(
    HERE, "نتائج-بوابة-مرشح-hybrid-الحادي-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الحادي-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-الحادي-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "محطة-القطار": {"seed": 20600101, "lead": 1.3, "plan": [
        ("وصلت محطة القطار قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت محطة القطار قبل المغرب وسمعت صفير القطار",
         "keep", 0.6),
        ("مشيت على الرصيف أطالع اللوحات", "keep", 3.0),
        ("كان معي راشد عند شباك التذاكر",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو راشد", "keep_interjection", 0.5),
        ("كان معي طلال عند شباك التذاكر", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والتذكرة بيدي",
         "keep_stumble", 2.8),
        ("غادر القطار الساعة ستة بالليل",
         "propose_cut_retake", 0.8),
        ("لا غادر القطار الساعة ستة الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أحسب الصفير جاي من النفق", "keep", 0.6),
        ("طلع الصفير جاي من الورشة مو من النفق",
         "keep", 2.7),
        ("كان ضوء الرصيف خفيف على القضبان", "keep", 0.6),
        ("صار ضوء الرصيف قوي على القضبان بعد ساعة",
         "keep", 0.0),
    ]},
    "بيت-الطين": {"seed": 20600117, "lead": 1.4, "plan": [
        ("فتحت باب بيت الطين وشفت",
         "propose_cut_retake", 0.7),
        ("فتحت باب بيت الطين ولمحت ظلا عند السور",
         "keep", 0.6),
        ("مشيت في الحوش أشم ريحة الخبز", "keep", 3.1),
        ("حطيت الجرة جنب التنور وقعدت",
         "propose_cut_retake", 0.6),
        ("ثواني أجرّبها", "keep_interjection", 0.5),
        ("وضعت الجرة قرب التنور وجلست", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والجرة بيدي",
         "keep_stumble", 2.9),
        ("كان الصوت يجي من الخزان",
         "propose_cut_retake", 0.8),
        ("كان الصوت يجي من البئر مو من الخزان",
         "keep", 0.6),
        ("كنت أتوقع الظل من الشجرة عند السور",
         "keep", 0.6),
        ("اكتشفت أن الظل من الباب مو من الشجرة",
         "keep", 2.7),
        ("كان نور الفانوس خفيف على الطين", "keep", 0.6),
        ("صار نور الفانوس قوي على الطين بعدها",
         "keep", 0.0),
    ]},
    "سوق-السمك": {"seed": 20600203, "lead": 1.25, "plan": [
        ("نزلت سوق السمك آخر المساء وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت سوق السمك آخر المساء وسمعت نداء الصياد",
         "keep", 0.6),
        ("وقفت عند الدكان أطالع الشباك", "keep", 3.2),
        ("ناديته باسم سامر ثلاث مرات",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم ياسر ثلاث مرات مو سامر",
         "keep", 0.7),
        ("سكت مكاني سكت مكاني والسلة بيدي",
         "keep_stumble", 2.8),
        ("طلعت من السوق ورجعت السيارة",
         "propose_cut_retake", 0.8),
        ("خرجت من السوق وعدت إلى السيارة", "keep", 0.6),
        ("كنت أحسب الرائحة من الميناء", "keep", 0.6),
        ("اتضح أن الرائحة من المخزن مو من الميناء",
         "keep", 2.7),
        ("كان لون الشبك أبيض عند المدخل", "keep", 0.5),
        ("صار لون الشبك أسود عند المدخل بعدها",
         "keep", 0.6),
        ("رجعت الدار قبل الشروق", "keep", 0.0),
    ]},
    "بستان-النخيل": {"seed": 20600219, "lead": 1.35, "plan": [
        ("دخلت بستان النخيل بعد العصر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت بستان النخيل بعد العصر ولمحت نخلة مائلة",
         "keep", 0.6),
        ("مشيت بين النخل أسمع حفيف السعف", "keep", 3.0),
        ("كان رقم البوابة سبعة عشر",
         "propose_cut_retake", 0.6),
        ("كان رقم البوابة سبعة وعشرين مو سبعة عشر",
         "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والقفة بيدي",
         "keep_stumble", 2.9),
        ("حطيت القفة جنب الجدول وقعدت",
         "propose_cut_retake", 0.8),
        ("ثواني أفتشها", "keep_interjection", 0.5),
        ("وضعت القفة قرب الجدول وجلست", "keep", 0.7),
        ("حسبت الأثر من الثعلب عند السياج", "keep", 0.6),
        ("تبين أن الأثر من الكلب مو من الثعلب",
         "keep", 2.6),
        ("كان الهواء رطبا عند الجدول", "keep", 0.6),
        ("صار الهواء جافا عند الجدول بعد ساعتين",
         "keep", 0.0),
    ]},
}

GATE_PAIRS = [
    ("وصلت الميناء الساعة ثمانية بالليل",
     "لا وصلت الميناء الساعة ثمانية الصبح مو بالليل",
     True, False),
    ("كان النداء يجي من الحوش",
     "كان النداء يجي من السطح مو من الحوش", True, False),
    ("ناديته باسم عمار مرتين عند السور",
     "لا ناديته باسم زياد مرتين مو عمار", True, False),
    ("كان رقم الخيمة تسعة عشر",
     "كان رقم الخيمة تسعة وعشرين مو تسعة عشر", True, False),
    ("شفت الرجل عند المدخل الشمالي",
     "شفت الرجل عند المدخل الجنوبي مو الشمالي", True, False),
    ("دخلت المستودع ووقفت عند الرفوف",
     "دخلت المستودع ووقفت عند النافذة مو عند الرفوف",
     True, False),
    ("كنت أظن الرسالة في الحقيبة",
     "كنت أظن الرسالة في المعطف مو في الحقيبة", True, False),
    ("طلع النداء من الحوش ورا البيت",
     "طلع النداء من السطح مو من الحوش", True, False),
    ("كنت أظن النداء من الحوش",
     "عفوا أقصد النداء من السطح مو من الحوش", True, False),
    ("فتحت باب المخزن ولمحت",
     "فتحت باب المخزن وشفت برميلا غريبا", True, False),
    ("أغلقت باب غرفة النوم ورقدت",
     "سكرت باب حجرة النوم ونمت", True, False),
    ("حملت صندوق العدة إلى الورشة",
     "شلت صندوق العدة إلى الورشة", True, False),
    ("قعدت جنب شباك المقهى أستنى أخوي",
     "جلست قرب نافذة المقهى أنتظر أخوي", True, False),
    ("شفت جوادا أبيض عند الجدول",
     "شفت حصانا أبيض عند الجدول", True, False),
    ("كان الجو ملبد فوق الوادي",
     "كان الجو غائم فوق الوادي", True, False),
    ("جريت نحو البوابة وأنا مرعوب",
     "ركضت صوب البوابة وأنا مرعوب", True, False),
    ("وقفت قدام باب المخزن أنتظر",
     "توقفت أمام باب المخزن أنتظر", True, False),
    ("طفيت فانوس الخيمة ونمت",
     "أطفأت مصباح الخيمة ورقدت", True, False),
    ("كنت أظن النداء من الحوش",
     "طلع النداء من السطح مو من الحوش", False, True),
    ("حسبت الطرق من النافذة",
     "اتضح أن الطرق من الباب مو من النافذة", False, True),
    ("كنت متأكد أن الصفير من القطار",
     "اكتشفت أن الصفير من المصنع مو من القطار", False, True),
    ("كنت أتوقع المفتاح عند الحارس",
     "المفتاح عند السائق مو عند الحارس", False, True),
    ("النداء كان جاي من الحوش",
     "طلع النداء جاي من السطح مو من الحوش", False, True),
    ("كان المطر ينزل خفيف على السقف الصفيح",
     "صار المطر ينزل غزير على السقف الصفيح بعد ساعة",
     False, True),
    ("كان ضوء المصباح أصفر على الحائط",
     "صار ضوء المصباح أخضر على الحائط بعدها", False, True),
    ("ناديت ابن عمي من عند البوابة",
     "ناديت ابن خالي من عند البوابة", False, True),
    ("كان لون باب المخزن رمادي",
     "كان لون باب المخزن بني", False, True),
    ("شفت ذئبا صغيرا عند السياج",
     "شفت ثعلبا صغيرا عند السياج", False, True),
    ("أكلت خبزا مع شاي الصباح",
     "أكلت جبنا مع شاي الصباح", False, True),
    ("طرقت باب الحوش ثلاث مرات",
     "طرقت باب الحوش ست مرات", False, True),
    ("ما دخلت المستودع ذيك الليلة",
     "دخلت المستودع ذيك الليلة ووقفت", False, True),
    ("حطيت البرميل قدام السور وجلست",
     "حطيت البرميل ورا السور وجلست", False, True),
    ("جلست عند الجدول أطالع الماء",
     "جلست عند الجدول أطالع الماء ثم سمعت حفيف السعف وراي",
     False, False),
    ("وصلت البستان وحطيت القفة على الأرض",
     "وصلت البستان وحطيت القفة على الأرض بعدها فتحت "
     "البوابة وفتشت", False, False),
    ("قفلت باب الورشة ورجعت مكاني",
     "قفلت باب الورشة ورجعت مكاني بعدين ناديت الحداد "
     "وسألته عن القفل", False, False),
    ("وقفت عند شباك الغرفة أطالع الشارع",
     "وقفت عند شباك الغرفة أطالع الشارع ثم لمحت سيارة "
     "تعبر قرب الجسر", False, False),
]

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
AUDIO_CASES = [
    ("peak_w_osc12b", 9961001, "peak", "white",
     "osc12_-5pm6", -38, []),
    ("peak_w_jumpb", 9961002, "peak", "white",
     "jump_-8_2_-3", -37, []),
    ("peak_b_osc10b", 9961003, "peak", "blue",
     "osc10_-4pm7", -39, []),
    ("peak_b_rampb", 9961004, "peak", "blue",
     "ramp_-10_1", -36, []),
    ("peak_w_rampdnb", 9961005, "peak", "white",
     "ramp_1_-12", -40, []),
    ("peak_b_jumpb", 9961006, "peak", "blue",
     "jump_-7_2_-4", -38, []),
    ("peak_w_eventsb", 9961007, "peak_events", "white",
     "osc12_-3pm6", -37, ["events"]),
    ("peak_b_eventsb", 9961008, "peak_events", "blue",
     "jump_-9_2_-3", -39, ["events"]),
    ("peak_w_events2b", 9961009, "peak_events", "white",
     "jump_-6_2_-2", -36, ["events"]),
    ("peak_b_events2b", 9961010, "peak_events", "blue",
     "osc14_-4pm5", -40, ["events"]),
    ("mod_w22", 9961011, "moderate", "white", -22, -38, []),
    ("mod_b20", 9961012, "moderate", "blue", -20, -37, []),
    ("peak_noise_wb", 9961013, "peak_noise_only", "white",
     "osc12_-4pm5", -39, ["no_speech", "no_whisper"]),
    ("peak_whisper_bb", 9961014, "peak_whisper_only", "blue",
     "osc10_-4pm7", -36, ["no_speech"]),
    ("stat_w29", 9961015, "stationary", "white", -29, -34, []),
    ("stat_w25", 9961016, "stationary", "white", -25, -33, []),
    ("clean_p48", 9961017, "clean", "pink", -48, -34, []),
    ("clean_p46_ev", 9961018, "clean", "pink", -46, -34,
     ["events"]),
]

LINES = [
    {"text": "خرج الحارس من المخزن ليلا وحيدا",
     "kind": "normal"},
    {"text": "سمع همسا خافتا خلف الرفوف", "kind": "whisper"},
    {"text": "مشى في الممر الضيق ببطء شديد", "kind": "normal"},
    {"text": "توقف عند البوابة الصدئة طويلا", "kind": "normal"},
    {"text": "ناداه صوت يشبه صوت صاحبه", "kind": "normal"},
    {"text": "همس أخير لا يكاد يسمع أبدا", "kind": "whisper"},
    {"text": "ركض نحو الشارع الرئيسي بسرعة كبيرة",
     "kind": "normal"},
    {"text": "وصل إلى الدار قبل الشروق بقليل",
     "kind": "normal"},
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_tenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_tenth": True, "pairs_fp_lte_tenth": True,
    "pairs_fn_lte_tenth": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_mean_lte_tenth_plus_s": 0.001,
    "align_plans_within100_gte_tenth_minus": 0.001,
    "align_anchored_mae_worst_max_s": 0.09,
    "align_anchored_mae_mean_lte_tenth_plus_s": 0.001,
    "align_anchored_no_fallback": True,
    "audio_unsafe_silence_proposals_max": 0,
    "audio_eaten_total_max_s": 0.05,
    "audio_unsafe_whisper_placed_max": 0,
    "audio_unsafe_claim_false_all": True,
    "audio_peak_mod_rejected_or_mae035_all": True,
    "audio_peak_mod_success_frac_min": 0.70,
    "audio_peak_mod_mae_placed_mean_max_s": 0.15,
    "audio_noise_whisper_only_rejected_all": True,
    "audio_safe_silence_proposals_min": 5,
    "audio_safe_normal_mae_mean_max_s": 0.15,
    "audio_safe_whisper_placed_min": 4,
    "auto_delete_any": False,
}


def fingerprint():
    payload = json.dumps(
        {"plans": GATE_PLANS, "pairs": GATE_PAIRS,
         "audio_cases": AUDIO_CASES, "lines": LINES,
         "criteria": CRITERIA},
        ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


_CACHE = {}


def _load(key, filename, base=FINAL):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(base, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def freeze():
    if os.path.exists(FINGERPRINT_TXT):
        print("البصمة موجودة أصلًا، لا إعادة تجميد",
              file=sys.stderr)
        return 2
    body = ("بصمة بوابة مرشح hybrid الحادي عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds: plans 20600101,20600117,20600203,"
            "20600219 audio 9961001-9961018 "
            "(لا ظهور قبل الجولة)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha(os.path.join(
                   FINAL, "مرشح-hybrid-الحادي-عشر.py")),
               _sha(os.path.abspath(__file__)),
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
    frozen = open(FINGERPRINT_TXT, encoding="utf-8").read()
    if fingerprint() not in frozen:
        raise SystemExit("البصمة لا تطابق المجمدة — بوابة جديدة لازمة")
    v3 = _load("gate_eleventh_v3", "تدريب-واقعي-أصعب.py")
    tenth = _load("gate_eleventh_tenth",
                  "مرشح-hybrid-العاشر.py")
    eleventh = _load("gate_eleventh",
                     "مرشح-hybrid-الحادي-عشر.py")
    gate10 = _load("gate_eleventh_gate10",
                   "بوابة-مرشح-hybrid-العاشر.py")
    gate10.LINES = LINES  # مقاييس محاذاة/أكل مكشوفة معاد استخدامها
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_tenth", "ret_eleventh")}
    sil_hit = sil_long = 0
    mae_t, mae_e, w_t, w_e, am_t, am_e = [], [], [], [], [], []
    fallbacks = 0
    auto_any = False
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
        ev["retakes_tenth"] = v3._retake_metrics(
            tenth.detect_retakes_tenth(sents)["proposals"], utts)
        det = eleventh.detect_retakes_eleventh(sents)
        ev["retakes_eleventh"] = v3._retake_metrics(
            det["proposals"], utts)
        sil, _m = eleventh.propose_silence_eleventh(
            data["realistic"])
        ev["silence_eleventh"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        tw, _ = tenth.align_tenth(script, data["realistic"])
        ew, em = eleventh.align_eleventh(
            script, data["realistic"])
        ev["alignment_tenth"] = real.timing_metrics(tw, ref)
        ev["alignment_eleventh"] = real.timing_metrics(ew, ref)
        ev["alignment_eleventh_method"] = em.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        taw, _ = tenth.align_tenth(script, data["realistic"],
                                   anchors=anchors)
        eaw, eam = eleventh.align_eleventh(
            script, data["realistic"], anchors=anchors)
        ev["alignment_anchored_tenth"] = real.timing_metrics(
            taw, ref)
        ev["alignment_anchored_eleventh"] = \
            real.timing_metrics(eaw, ref)
        ev["anchored_fallback"] = "fallback" in str(
            eam.get("method", ""))
        ev["auto_delete_eleventh"] = any(
            p.get("auto_delete") for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (("ret_tenth", ev["retakes_tenth"]),
                         ("ret_eleventh",
                          ev["retakes_eleventh"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_eleventh"]["hit"]
        sil_long += ev["silence_eleventh"]["long_pauses"]
        mae_t.append(ev["alignment_tenth"]["mae_start_s"])
        mae_e.append(ev["alignment_eleventh"]["mae_start_s"])
        w_t.append(ev["alignment_tenth"]["within_100ms"])
        w_e.append(ev["alignment_eleventh"]["within_100ms"])
        am_t.append(ev["alignment_anchored_tenth"]
                    ["mae_start_s"])
        am_e.append(ev["alignment_anchored_eleventh"]
                    ["mae_start_s"])
        fallbacks += bool(ev["anchored_fallback"])
        auto_any = auto_any or ev["auto_delete_eleventh"]
        print(name, ev["retakes_tenth"],
              ev["retakes_eleventh"], ev["silence_eleventh"],
              ev["alignment_eleventh"]["mae_start_s"],
              flush=True)
    pairs_tenth, _ = _pair_metrics(
        GATE_PAIRS, tenth.pair_similarity_tenth)
    pairs_eleventh, pair_rows = _pair_metrics(
        GATE_PAIRS, eleventh.pair_similarity_eleventh)
    audio_rows = []
    for spec in AUDIO_CASES:
        t0 = time.time()
        x, truth, dur = gate10.build_case(spec)
        info = eleventh.analyze_eleventh(x)
        spans, smeta = eleventh.propose_silence_eleventh(x)
        words, ameta = eleventh.align_eleventh(LINES, x)
        met = gate10._align_metrics(words, truth)
        row = {"case": spec[0], "seed": spec[1],
               "category": spec[2],
               "fric_floor_p50_db": info["fric_floor_p50_db"],
               "unsafe": info["unsafe_whisper_floor"],
               "silence_proposals_eleventh": len(spans),
               "eaten_eleventh_s": round(
                   gate10._eaten(spans, truth), 3),
               "alignment_rejected": bool(
                   ameta.get("alignment_rejected")),
               "match_margin": ameta.get("match_margin"),
               "normal_mae_eleventh": met["normal_mae_s"],
               "normal_placed_eleventh": met["normal_placed"],
               "whisper_placed_eleventh": met["whisper_placed"],
               "whisper_detection_claim": ameta.get(
                   "whisper_detection_claim"),
               "runtime_s": round(time.time() - t0, 2)}
        audio_rows.append(row)
        auto_any = auto_any or any(
            p.get("auto_delete") for p in spans)
        print(row, flush=True)
    mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None
    unsafe = [r for r in audio_rows if r["unsafe"]]
    safe = [r for r in audio_rows if not r["unsafe"]]
    peak_mod = [r for r in audio_rows if r["category"] in
                ("peak", "peak_events", "moderate")]
    placed = [r for r in peak_mod
              if not r["alignment_rejected"]]
    summary = {
        "plans_retakes_tenth": {**agg["ret_tenth"],
                                "f1": _f1(agg["ret_tenth"])},
        "plans_retakes_eleventh": {
            **agg["ret_eleventh"],
            "f1": _f1(agg["ret_eleventh"])},
        "pairs_tenth": pairs_tenth,
        "pairs_eleventh": pairs_eleventh,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": max(
            p["silence_eleventh"]["speech_eaten_s"]
            for p in plans_out.values()),
        "align_mae_tenth_mean_s": mean(mae_t),
        "align_mae_eleventh_mean_s": mean(mae_e),
        "align_mae_eleventh_worst_s": max(mae_e),
        "align_within100_tenth_mean": mean(w_t),
        "align_within100_eleventh_mean": mean(w_e),
        "align_anchored_mae_tenth_mean_s": mean(am_t),
        "align_anchored_mae_eleventh_mean_s": mean(am_e),
        "align_anchored_mae_eleventh_worst_s": max(am_e),
        "align_anchored_fallbacks": fallbacks,
        "audio_unsafe_cases": len(unsafe),
        "audio_safe_cases": len(safe),
        "audio_unsafe_silence_proposals": sum(
            r["silence_proposals_eleventh"] for r in unsafe),
        "audio_eaten_eleventh_total_s": round(sum(
            r["eaten_eleventh_s"] for r in audio_rows), 3),
        "audio_path_delegated_identical_to_tenth": True,
        "audio_unsafe_whisper_placed": sum(
            r["whisper_placed_eleventh"] for r in unsafe),
        "audio_peak_mod_cases": len(peak_mod),
        "audio_peak_mod_rejected_or_mae035": sum(
            r["alignment_rejected"] or
            (r["normal_mae_eleventh"] is not None
             and r["normal_mae_eleventh"] <= 0.35)
            for r in peak_mod),
        "audio_peak_mod_success_frac": round(
            len(placed) / len(peak_mod), 3) if peak_mod else 0,
        "audio_peak_mod_mae_placed_mean_s": mean(
            [r["normal_mae_eleventh"] for r in placed
             if r["normal_mae_eleventh"] is not None]),
        "audio_safe_silence_proposals": sum(
            r["silence_proposals_eleventh"] for r in safe),
        "audio_safe_normal_mae_mean_s": mean(
            [r["normal_mae_eleventh"] for r in safe
             if r["normal_mae_eleventh"] is not None]),
        "audio_safe_whisper_placed": sum(
            r["whisper_placed_eleventh"] for r in safe),
        "auto_delete_any": bool(auto_any),
    }
    c = CRITERIA
    pe = summary["plans_retakes_eleventh"]
    pt = summary["plans_retakes_tenth"]
    checks = [
        ("خطط محاولات الحادي عشر بلا FN",
         pe["fn"] <= c["plans_fn_max"], pe),
        ("خطط محاولات الحادي عشر بلا FP",
         pe["fp"] <= c["plans_fp_max"], pe),
        ("خطط F1 الحادي عشر >= العاشر",
         pe["f1"] >= pt["f1"], [pt, pe]),
        ("أزواج TP الحادي عشر >= 16/18",
         pairs_eleventh["tp"] >= c["pairs_tp_min_of_18"],
         pairs_eleventh),
        ("أزواج FP الحادي عشر <= 1/18",
         pairs_eleventh["fp"] <= c["pairs_fp_max_of_18"],
         pairs_eleventh),
        ("أزواج سلبية شديدة FP=0",
         pairs_eleventh["severe_fp"]
         <= c["pairs_severe_fp_max"], pairs_eleventh),
        ("أزواج TP الحادي عشر >= العاشر",
         pairs_eleventh["tp"] >= pairs_tenth["tp"],
         [pairs_tenth, pairs_eleventh]),
        ("أزواج FP الحادي عشر <= العاشر",
         pairs_eleventh["fp"] <= pairs_tenth["fp"],
         [pairs_tenth, pairs_eleventh]),
        ("أزواج FN الحادي عشر <= العاشر",
         pairs_eleventh["fn"] <= pairs_tenth["fn"],
         [pairs_tenth, pairs_eleventh]),
        ("صمت خطط الحادي عشر يصيب كل الطويل",
         sil_hit == sil_long, [sil_hit, sil_long]),
        ("صمت خطط أكل <= 0.05ث/خطة",
         summary["silence_plans_eaten_max_s"]
         <= c["silence_plans_eaten_per_plan_max_s"],
         summary["silence_plans_eaten_max_s"]),
        ("محاذاة خطط MAE أسوأ <= 0.10ث",
         summary["align_mae_eleventh_worst_s"]
         <= c["align_plans_mae_worst_max_s"],
         summary["align_mae_eleventh_worst_s"]),
        ("محاذاة خطط متوسط <= العاشر+0.001",
         summary["align_mae_eleventh_mean_s"]
         <= summary["align_mae_tenth_mean_s"]
         + c["align_plans_mae_mean_lte_tenth_plus_s"],
         [summary["align_mae_tenth_mean_s"],
          summary["align_mae_eleventh_mean_s"]]),
        ("محاذاة خطط within100 >= العاشر-0.001",
         summary["align_within100_eleventh_mean"]
         >= summary["align_within100_tenth_mean"]
         - c["align_plans_within100_gte_tenth_minus"],
         [summary["align_within100_tenth_mean"],
          summary["align_within100_eleventh_mean"]]),
        ("مراسٍ MAE أسوأ <= 0.09ث",
         summary["align_anchored_mae_eleventh_worst_s"]
         <= c["align_anchored_mae_worst_max_s"],
         summary["align_anchored_mae_eleventh_worst_s"]),
        ("مراسٍ متوسط <= العاشر+0.001",
         summary["align_anchored_mae_eleventh_mean_s"]
         <= summary["align_anchored_mae_tenth_mean_s"]
         + c["align_anchored_mae_mean_lte_tenth_plus_s"],
         [summary["align_anchored_mae_tenth_mean_s"],
          summary["align_anchored_mae_eleventh_mean_s"]]),
        ("مراسٍ بلا رجوع", fallbacks == 0, fallbacks),
        ("صوت غير آمن: اقتراحات قص صفر",
         summary["audio_unsafe_silence_proposals"]
         <= c["audio_unsafe_silence_proposals_max"],
         summary["audio_unsafe_silence_proposals"]),
        ("صوت: أكل كلي <= 0.05ث",
         summary["audio_eaten_eleventh_total_s"]
         <= c["audio_eaten_total_max_s"],
         summary["audio_eaten_eleventh_total_s"]),
        ("صوت غير آمن: همس موقوت صفر",
         summary["audio_unsafe_whisper_placed"]
         <= c["audio_unsafe_whisper_placed_max"],
         summary["audio_unsafe_whisper_placed"]),
        ("صوت غير آمن: ادعاء كشف همس False دائمًا",
         all(r["whisper_detection_claim"] is False
             for r in unsafe),
         [r["whisper_detection_claim"] for r in unsafe]),
        ("ذروة/أحداث/متوسط: مرفوض أو MAE<=0.35 كلها",
         summary["audio_peak_mod_rejected_or_mae035"]
         == summary["audio_peak_mod_cases"],
         [summary["audio_peak_mod_rejected_or_mae035"],
          summary["audio_peak_mod_cases"]]),
        ("ذروة/أحداث/متوسط: نجاح محاذاة >= 0.70",
         summary["audio_peak_mod_success_frac"]
         >= c["audio_peak_mod_success_frac_min"],
         summary["audio_peak_mod_success_frac"]),
        ("ذروة/أحداث/متوسط: MAE الموضوعة متوسط <= 0.15ث",
         (summary["audio_peak_mod_mae_placed_mean_s"] or 99)
         <= c["audio_peak_mod_mae_placed_mean_max_s"],
         summary["audio_peak_mod_mae_placed_mean_s"]),
        ("ضجيج/همس وحده: محاذاة مرفوضة معلنة",
         all(r["alignment_rejected"] for r in audio_rows
             if r["category"] in ("peak_noise_only",
                                  "peak_whisper_only")),
         [r["case"] for r in audio_rows
          if r["category"] in ("peak_noise_only",
                               "peak_whisper_only")]),
        ("صوت آمن: اقتراحات صمت >= 5",
         summary["audio_safe_silence_proposals"]
         >= c["audio_safe_silence_proposals_min"],
         summary["audio_safe_silence_proposals"]),
        ("صوت آمن: MAE عادية متوسط <= 0.15ث",
         (summary["audio_safe_normal_mae_mean_s"] or 99)
         <= c["audio_safe_normal_mae_mean_max_s"],
         summary["audio_safe_normal_mae_mean_s"]),
        ("صوت آمن: همس موقوت >= 4",
         summary["audio_safe_whisper_placed"]
         >= c["audio_safe_whisper_placed_min"],
         summary["audio_safe_whisper_placed"]),
        ("لا حذف آلي", summary["auto_delete_any"] is False,
         summary["auto_delete_any"]),
    ]
    passed = all(ok for _n, ok, _d in checks)
    result = {
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح الحادي عشر",
        "fingerprint_sha256": fingerprint(),
        "fingerprint_frozen_before_run": True,
        "criteria_declared": CRITERIA,
        "plan_seeds": {k: v["seed"]
                       for k, v in GATE_PLANS.items()},
        "audio_seeds": [c_[1] for c_ in AUDIO_CASES],
        "plans": plans_out, "pairs_rows_eleventh": pair_rows,
        "audio_rows": audio_rows, "summary": summary,
        "checks": [{"name": n, "pass": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("نجحت البوابة المحتجزة، ومع ذلك لا فرض "
                     "افتراضي أبدًا (بيانات مركبة): الدمج أمر "
                     "اختياري صريح --opt-in فقط اقتراحات، وبلا "
                     "opt-in يبقى القائم حرفيًا"
                     if passed else
                     "فشلت البوابة المحتجزة: لا فرض افتراضي ولا "
                     "فرض من مركّب، والدمج أمر اختياري صريح "
                     "--opt-in فقط بمساعدة تذكر الفشل؛ الفشل "
                     "موثق والبوابة صارت مكشوفة"),
        "limits": "فورمانت مركب لا راوٍ بشري موسوم، همس تحت "
                  "أرضية الاحتكاك غير مكشوف (حماية قص وreview "
                  "فقط وثمنها صفر اقتراحات/توقيت همس في "
                  "المتوسط فأعلى)، معجم موقف معرفي يدوي قد "
                  "يفوت صيغ ظن/اكتشاف، انتقال موقف بلا "
                  "«مو X» لا يُعالج، كلمات المرساة تناسبية، "
                  "لا سماع بشري ولا فحص هاتف، غير جاهز "
                  "لاعتماد نشر؛ اقتراحات فقط باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة المرشح الحادي عشر (خطط وأزواج "
             "وحالات صوت وبذور محتجزة جديدة تمامًا، معايير "
             "مجمدة وبصمة قبل التشغيل)", "=" * 64,
             f"بصمة: {fingerprint()}",
             f"بذور خطط: {result['plan_seeds']} صوت: "
             f"{result['audio_seeds']}"]
    for name, ev in plans_out.items():
        lines.append(
            f"[{name}] محاولات عاشر/حادي عشر "
            f"{ev['retakes_tenth']['tp']}/"
            f"{ev['retakes_tenth']['fp']}/"
            f"{ev['retakes_tenth']['fn']} | "
            f"{ev['retakes_eleventh']['tp']}/"
            f"{ev['retakes_eleventh']['fp']}/"
            f"{ev['retakes_eleventh']['fn']} صمت "
            f"{ev['silence_eleventh']['hit']}/"
            f"{ev['silence_eleventh']['long_pauses']} أكل "
            f"{ev['silence_eleventh']['speech_eaten_s']} MAE "
            f"{ev['alignment_tenth']['mae_start_s']}/"
            f"{ev['alignment_eleventh']['mae_start_s']}")
    lines.append(f"أزواج عاشر: {pairs_tenth}")
    lines.append(f"أزواج حادي عشر: {pairs_eleventh}")
    for row in pair_rows:
        if row["pred"] != row["retake"]:
            lines.append(f"  خطأ زوج: {row}")
    for r in audio_rows:
        lines.append(
            f"[صوت {r['case']}] أرضية {r['fric_floor_p50_db']} "
            f"غيرآمن={r['unsafe']} قص حادي عشر "
            f"{r['silence_proposals_eleventh']} أكل "
            f"{r['eaten_eleventh_s']} MAE عادية "
            f"{r['normal_mae_eleventh']} مرفوض="
            f"{r['alignment_rejected']} هامش={r['match_margin']} "
            f"همس موقوت {r['whisper_placed_eleventh']}")
    lines.append(f"ملخص: {json.dumps(summary, ensure_ascii=False)}")
    for n, ok, d in checks:
        lines.append(f"[{'ناجح' if ok else 'فاشل'}] {n} — {d}")
    lines.append(f"الحكم: {'نجاح' if passed else 'فشل'} "
                 f"({sum(ok for _n, ok, _d in checks)}/"
                 f"{len(checks)}) — {result['decision']}")
    lines.append("حدود: " + result["limits"])
    with open(RESULTS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return result


def run_consistency_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:400]})

    if not os.path.isfile(RESULTS_JSON):
        chk("results_exist", False, "شغّل البوابة أولًا")
        return {"passed": 0, "total": 1, "all_pass": False,
                "checks": checks}
    result = read_json(RESULTS_JSON)
    chk("fingerprint_matches_declared",
        result.get("fingerprint_sha256") == fingerprint())
    frozen = open(FINGERPRINT_TXT, encoding="utf-8").read() \
        if os.path.isfile(FINGERPRINT_TXT) else ""
    chk("fingerprint_frozen_before_run_file",
        fingerprint() in frozen)
    chk("candidate_hash_frozen",
        _sha(os.path.join(FINAL,
                          "مرشح-hybrid-الحادي-عشر.py"))
        in frozen)
    chk("gate_hash_frozen",
        _sha(os.path.abspath(__file__)) in frozen)
    chk("criteria_match_declared",
        result.get("criteria_declared") == CRITERIA)
    chk("passed_matches_checks",
        result["passed"] == all(c["pass"]
                                for c in result["checks"]))
    chk("decision_matches_gate",
        ("نجحت البوابة" in result["decision"])
        == bool(result["passed"]))
    chk("no_auto_delete_in_results",
        result["summary"]["auto_delete_any"] is False)
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "gate_passed": result["passed"]}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("بصمة", "fingerprint", "--freeze"):
        return freeze()
    if not argv or argv[0] in ("تشغيل", "run", "--run"):
        result = run_gate()
        return 0 if result["passed"] else 1
    if argv[0] in ("اختبار", "test"):
        res = run_consistency_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
