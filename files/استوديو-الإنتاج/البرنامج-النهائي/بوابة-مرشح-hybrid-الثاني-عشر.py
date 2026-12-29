#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الثاني-عشر.py — بوابة محتجزة جديدة تمامًا
للمرشح الثاني عشر (حارس قص صمت مُتحقق من هدوئه فوق الحادي
عشر، دون مس كشف «مو X» القصصي).
الخطط الأربع والأزواج الـ36 وحالات الصوت الـ18 والبذور
20900101 فأعلى و9991001 فأعلى كُتبت لهذه البوابة فقط،
بلا تقاطع جمل مع بوابات سابقة ولا مع بيانات ضبط المرشح
(بوابة الحادي عشر المكشوفة وخطط المكشوفة)، والبذور غير
مستخدمة قط (متحقق بالبحث قبل الكتابة)، ولم تُشغَّل عليها
أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
المعايير CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256
للخطط+الأزواج+الحالات+المعايير وبصمتا المرشح والبوابة
تُحفظ في بصمة-بوابة-مرشح-hybrid-الثاني-عشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة. المقارنة على نفس الخام الموسوم:
الحادي عشر/القائم مقابل الثاني عشر (محاولات خطط وأزواج
فيها كشف مو X قصصي، صمت خطط بأكل لكل خطة، محاذاة،
همس/ذروة/أحداث/متوسط/نظيف). قرار الفرض: لا يُفرض
افتراضيًا أبدًا حتى لو نجح (بيانات مركبة)؛ الدمج أمر
اختياري صريح --opt-in فقط اقتراحات، ومساعدته تذكر
نتيجة البوابة بصدق. auto_delete/auto_apply=False دائمًا؛
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
حدود: فورمانت مركب معلوم التوقيت ليس راويًا بشريًا؛
الهمس تحت الأرضية حماية قص وreview لا كشف.
CLI: تشغيل | اختبار | بصمة
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
SPEECH_RMS = 0.22
RESULTS_JSON = os.path.join(
    HERE, "نتائج-بوابة-مرشح-hybrid-الثاني-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الثاني-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-الثاني-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "صومعة-الحبوب": {"seed": 20900101, "lead": 1.3, "plan": [
        ("طلعت صومعة الحبوب قبل الفجر وسمعت",
         "propose_cut_retake", 0.7),
        ("طلعت صومعة الحبوب قبل الفجر وسمعت طقطقة المعدن",
         "keep", 0.6),
        ("مشيت على الممشى الضيق أطالع الصوامع", "keep", 3.0),
        ("كان معي سالم عند سلم الصومعة الحديدي",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو فيصل", "keep_interjection", 0.5),
        ("كان معي فيصل عند سلم الصومعة الحديدي", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والكشاف بيدي",
         "keep_stumble", 2.8),
        ("وصلت قاعدة الصومعة الساعة اثنعش بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت قاعدة الصومعة الساعة اثنعش الظهر مو بالليل",
         "keep", 0.6),
        ("كنت أظن الطقطقة من السقف المعدني", "keep", 0.6),
        ("طلع الطقطقة من باب الصومعة مو من السقف",
         "keep", 2.7),
        ("كان هواء الممشى بارد والسماء صافية", "keep", 0.5),
        ("نزلت السلم الحديدي على مهلي ورجعت", "keep", 0.0),
    ]},
    "بستان-الليمون": {"seed": 20900117, "lead": 1.4, "plan": [
        ("فتحت بوابة بستان الليمون وشفت",
         "propose_cut_retake", 0.7),
        ("فتحت بوابة بستان الليمون ولمحت غرفة المضخة",
         "keep", 0.6),
        ("مشيت بين الشجر أسمع خرير الساقية", "keep", 3.1),
        ("حطيت الصندوق الخشبي جنب المضخة وقعدت",
         "propose_cut_retake", 0.6),
        ("ثواني أوزنها", "keep_interjection", 0.5),
        ("وضعت الصندوق الخشبي قرب المضخة وجلست", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والليمونة بيدي",
         "keep_stumble", 2.9),
        ("كان الصوت يجي من غرفة المضخة",
         "propose_cut_retake", 0.8),
        ("كان الصوت يجي من الساقية مو من المضخة",
         "keep", 0.6),
        ("كان ضوء القمر خفيف على الشجر", "keep", 0.6),
        ("صار ضوء القمر قوي على الشجر بعد ساعة",
         "keep", 2.6),
        ("شفت كلبا بنيا عند السور", "keep", 0.5),
        ("شفت قطا بنيا عند السور", "keep", 0.0),
    ]},
    "محطة-الحافلات": {"seed": 20900203, "lead": 1.25, "plan": [
        ("دخلت محطة الحافلات آخر الليل وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت محطة الحافلات آخر الليل وسمعت صفير الريح",
         "keep", 0.6),
        ("وقفت في الساحة أطالع لوحات المواعيد", "keep", 3.2),
        ("ناديته باسم ماجد خمس مرات",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم وليد خمس مرات مو ماجد", "keep", 0.7),
        ("سكت مكاني سكت مكاني والتذكرة بيدي",
         "keep_stumble", 2.8),
        ("طلعت من المحطة ورجعت الشارع",
         "propose_cut_retake", 0.8),
        ("خرجت من المحطة وعدت إلى الشارع", "keep", 0.6),
        ("الخطوات كانت جاية من الممر الجانبي", "keep", 0.6),
        ("طلع الخطوات جاية من المستودع مو من الممر",
         "keep", 2.7),
        ("كان لون باب المحطة رمادي عند المدخل", "keep", 0.5),
        ("وصلت الشارع قبل ما يطلع النور", "keep", 0.0),
    ]},
    "ورشة-الحدادة": {"seed": 20900219, "lead": 1.35, "plan": [
        ("دخلت ورشة الحدادة بعد العصر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت ورشة الحدادة بعد العصر ولمحت سندانا كبيرا",
         "keep", 0.6),
        ("مشيت بين طاولات الحديد أشم ريحة الفحم",
         "keep", 3.0),
        ("كان رقم الطلب ثمانية عشر",
         "propose_cut_retake", 0.6),
        ("كان رقم الطلب ثمانية وعشرين مو ثمانية عشر",
         "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمطرقة بيدي",
         "keep_stumble", 2.9),
        ("حطيت الحديد جنب الكير وقعدت",
         "propose_cut_retake", 0.8),
        ("مهلة أجرّبها", "keep_interjection", 0.5),
        ("وضعت الحديد قرب الكير وجلست", "keep", 0.7),
        ("كنت أتوقع الصوت من المنفاخ", "keep", 2.6),
        ("الصوت كان من الباب الخلفي مو من المنفاخ",
         "keep", 0.6),
        ("رجعت الدار مع المغرب", "keep", 0.0),
    ]},
}

GATE_PAIRS = [
    ("وصلت المطار الساعة تسعة بالليل",
     "لا وصلت المطار الساعة تسعة الصبح مو بالليل", True, False),
    ("كان النداء يجي من الباحة",
     "كان النداء يجي من الشرفة مو من الباحة", True, False),
    ("ناديته باسم راكان مرتين عند المدخل",
     "لا ناديته باسم سلمان مرتين مو راكان", True, False),
    ("كان رقم الغرفة أربعة عشر",
     "كان رقم الغرفة أربعة وعشرين مو أربعة عشر", True, False),
    ("شفت الحارس عند البوابة الشرقية",
     "شفت الحارس عند البوابة الغربية مو الشرقية", True, False),
    ("دخلت المخزن ووقفت عند الرف الخشبي",
     "دخلت المخزن ووقفت عند الباب مو عند الرف الخشبي", True, False),
    ("فتحت باب الورشة الصغيرة وشفت",
     "فتحت باب الورشة الصغيرة ولمحت طاولة مائلة", True, False),
    ("أغلقت باب غرفة الجلوس ونمت",
     "سكرت باب حجرة الجلوس ورقدت", True, False),
    ("حملت حقيبة الأدوات إلى السيارة",
     "شلت حقيبة الأدوات إلى السيارة", True, False),
    ("قعدت جنب شباك الصالة أستنى صاحبي",
     "جلست قرب نافذة الصالة أنتظر صاحبي", True, False),
    ("شفت جوادا بنيا عند الإسطبل",
     "شفت حصانا بنيا عند الإسطبل", True, False),
    ("كان الجو غائم فوق السهل",
     "كان الجو ملبد فوق السهل", True, False),
    ("كان الهواء قارس عند الكوخ",
     "كان الهواء بارد عند الكوخ", True, False),
    ("جريت نحو الممر الضيق وأنا خايف",
     "ركضت صوب الممر الضيق وأنا خايف", True, False),
    ("وقفت قدام باب الصالة أنتظر",
     "توقفت أمام باب الصالة أنتظر", True, False),
    ("لقيت منزلا مهجورا آخر القرية",
     "وجدت بيتا مهجورا آخر القرية", True, False),
    ("طفيت لمبة الصالة ونمت",
     "أطفأت نور الصالة ورقدت", True, False),
    ("فتحت باب السرداب الصغير ولمحت",
     "فتحت باب السرداب الصغير وشفت صندوقا غريبا", True, False),
    ("كنت أظن النداء من الباحة",
     "طلع النداء من الشرفة مو من الباحة", False, True),
    ("حسبت الخطوات من الممر",
     "اتضح أن الخطوات من المستودع مو من الممر", False, True),
    ("الظل كان جاي من الشباك",
     "طلع الظل جاي من الباب مو من الشباك", False, True),
    ("كنت أتوقع الصوت من المنفاخ",
     "الصوت كان من الباب الخلفي مو من المنفاخ", False, True),
    ("كان المطر ينزل خفيف على سقف الحظيرة",
     "صار المطر ينزل غزير على سقف الحظيرة بعد ساعة",
     False, True),
    ("كان ضوء المصباح أصفر على الجدار الرطب",
     "صار ضوء المصباح أخضر على الجدار الرطب بعدها",
     False, True),
    ("ناديت ابن عمي من عند الحظيرة",
     "ناديت ابن خالي من عند الحظيرة", False, True),
    ("كان لون باب المشغل كحلي",
     "كان لون باب المشغل زيتي", False, True),
    ("شفت ذئبا كبيرا عند الحظيرة",
     "شفت ثعلبا كبيرا عند الحظيرة", False, True),
    ("أكلت تمرا مع لبن الصباح",
     "أكلت عنبا مع لبن الصباح", False, True),
    ("طرقت باب الشرفة مرتين",
     "طرقت باب الشرفة خمس مرات", False, True),
    ("ما دخلت المستودع ذيك الليلة",
     "دخلت المستودع ذيك الليلة ووقفت", False, True),
    ("حطيت الصندوق قدام الحظيرة وجلست",
     "حطيت الصندوق ورا الحظيرة وجلست", False, True),
    ("رجعنا إلى البستان يوم الاثنين",
     "رجعنا إلى البستان يوم الخميس", False, True),
    ("كان جو السهل ضبابي والهواء بارد",
     "كان جو السهل مغبر والهواء حار", False, True),
    ("جلست عند الساقية أطالع الماء",
     "جلست عند الساقية أطالع الماء ثم سمعت صوتا من بين الشجر",
     False, False),
    ("وصلت البستان وحطيت السلة على الأرض",
     "وصلت البستان وحطيت السلة على الأرض بعدها فتحت الباب وفتشت",
     False, False),
    ("قفلت باب المشغل ورجعت مكاني",
     "قفلت باب المشغل ورجعت مكاني بعدين ناديت النجار وسألته عن اللوح",
     False, False),
]

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
AUDIO_CASES = [
    ("peak_w_osc12d", 9991001, "peak", "white", "osc12_-4pm5", -37, []),
    ("peak_w_jumpd", 9991002, "peak", "white", "jump_-7_2_-2", -39, []),
    ("peak_b_osc10d", 9991003, "peak", "blue", "osc10_-5pm6", -36, []),
    ("peak_b_rampd", 9991004, "peak", "blue", "ramp_-9_2", -40, []),
    ("peak_w_rampdnd", 9991005, "peak", "white", "ramp_2_-11", -38, []),
    ("peak_b_jumpd", 9991006, "peak", "blue", "jump_-8_2_-3", -37, []),
    ("peak_w_eventsd", 9991007, "peak_events", "white",
     "osc12_-4pm5", -38, ["events"]),
    ("peak_b_eventsd", 9991008, "peak_events", "blue",
     "jump_-8_2_-4", -36, ["events"]),
    ("peak_w_events2d", 9991009, "peak_events", "white",
     "jump_-6_2_-1", -40, ["events"]),
    ("peak_b_events2d", 9991010, "peak_events", "blue",
     "osc14_-3pm5", -39, ["events"]),
    ("mod_w21d", 9991011, "moderate", "white", -21, -37, []),
    ("mod_b19d", 9991012, "moderate", "blue", -19, -36, []),
    ("peak_noise_wd", 9991013, "peak_noise_only", "white",
     "osc12_-3pm5", -38, ["no_speech", "no_whisper"]),
    ("peak_whisper_bd", 9991014, "peak_whisper_only", "blue",
     "osc10_-5pm7", -39, ["no_speech"]),
    ("stat_w28d", 9991015, "stationary", "white", -28, -33, []),
    ("stat_w25d", 9991016, "stationary", "white", -25, -34, []),
    ("clean_p47d", 9991017, "clean", "pink", -47, -33, []),
    ("clean_p45_evd", 9991018, "clean", "pink", -45, -33,
     ["events"]),
]

LINES = [
    {"text": "خرج الراوي من الدار ليلا وحيدا", "kind": "normal"},
    {"text": "سمع همسا خافتا خلف الجدار", "kind": "whisper"},
    {"text": "مشى في الدرب الضيق ببطء شديد", "kind": "normal"},
    {"text": "توقف عند البوابة القديمة طويلا", "kind": "normal"},
    {"text": "ناداه صوت يشبه صوت أخيه", "kind": "normal"},
    {"text": "همس ثان لا يكاد يسمع أبدا", "kind": "whisper"},
    {"text": "ركض نحو الطريق الرئيسي بسرعة كبيرة",
     "kind": "normal"},
    {"text": "وصل إلى الدار قبل الفجر بقليل", "kind": "normal"},
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_eleventh": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_eleventh": True,
    "pairs_fp_lte_eleventh": True,
    "pairs_fn_lte_eleventh": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_mean_lte_eleventh_plus_s": 0.001,
    "align_plans_within100_gte_eleventh_minus": 0.001,
    "align_anchored_mae_worst_max_s": 0.09,
    "align_anchored_mae_mean_lte_eleventh_plus_s": 0.001,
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
    body = ("بصمة بوابة مرشح hybrid الثاني عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds: plans 20900101-20900219, audio "
            "9991001-9991018 (لا ظهور قبل الجولة)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الثاني-عشر.py"),
               _sha("بوابة-مرشح-hybrid-الثاني-عشر.py"),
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


def build_case(spec):
    name, seed, cat, color, level, whisper_db, extras = spec
    synth = _load("gate_twelfth_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_twelfth_v5", "تدريب-ديناميكية-أوسع.py")
    rng = np.random.default_rng(seed)
    dur, n = 52.0, int(52.0 * SR)
    voice, truth = np.zeros(n), []

    def place(seg, at, kind, db=0.0):
        seg = np.asarray(seg, float)
        seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) \
            * SPEECH_RMS * 10 ** (db / 20)
        a = int(at * SR)
        voice[a:a + len(seg)] += seg[:max(0, n - a)]
        truth.append((round(at, 3),
                      round(at + len(seg) / SR, 3), kind))

    sent = []
    if "no_speech" not in extras:
        for s in (2., 10., 18., 27., 36., 45.):
            length = float(rng.uniform(2.8, 3.4))
            at = s + rng.uniform(-.3, .3)
            place(synth._speech(int(length * SR), rng,
                                f0=float(rng.uniform(98, 132))),
                  at, "normal")
            sent.append((at, at + length))
    if "no_whisper" not in extras:
        for at in (6.2, 32.2):
            place(synth._whisper(int(2.2 * SR), rng),
                  at + rng.uniform(-.4, .4), "whisper",
                  whisper_db)
    if "events" in extras and sent:
        seg = synth._colored(int(0.55 * SR), rng, "white")
        sp = np.fft.rfft(seg)
        fr = np.fft.rfftfreq(len(seg), 1 / SR)
        sp[(fr < 500) | (fr > 3200)] *= 0.1
        place(np.fft.irfft(sp, len(seg)),
              41.3 + rng.uniform(-.3, .3), "breath", -14)
        place(v5._synth_laugh(rng, 1.35),
              14.5 + rng.uniform(-.3, .3), "laugh", -3)
        place(v5._synth_cry(rng, 1.7),
              22.5 + rng.uniform(-.3, .3), "cry", -2)
        place(synth._speech(int(2.4 * SR), rng, f0=168.0),
              sent[3][0] + 0.8, "overlap", -2)
    t = np.arange(n) / SR
    if isinstance(level, str) and level.startswith("osc"):
        head, rest = level[3:].split("_", 1)
        c, a = rest.split("pm")
        lvl = float(c) + float(a) * np.sin(
            2 * np.pi * t / float(head) + rng.uniform(0, 6))
    elif isinstance(level, str) and level.startswith("jump"):
        v = [float(z) for z in level.split("_")[1:]]
        lvl = np.where(t < 21, v[0], v[1])
        lvl = np.where(t > 39, v[2], lvl)
    elif isinstance(level, str) and level.startswith("ramp"):
        _, lo, hi = level.split("_")
        lvl = np.linspace(float(lo), float(hi), n)
    else:
        lvl = np.full(n, float(level))
    x = voice + synth._colored(n, rng, color) * SPEECH_RMS \
        * 10 ** (lvl / 20)
    pk = np.abs(x).max()
    if pk > 0.98:
        x = x / pk * 0.98
    truth.sort()
    return x, truth, dur


def _eaten(spans, truth):
    return sum(max(0.0, min(p["proposed_cut"]["end"], b)
                   - max(p["proposed_cut"]["start"], a))
               for p in spans for a, b, k in truth
               if k != "breath")


def _align_metrics(words, truth):
    starts = {}
    for w in words:
        starts.setdefault(w["sent"], w["start"])
    out = {}
    for kind in ("normal", "whisper"):
        sents = [i for i, z in enumerate(LINES)
                 if z["kind"] == kind]
        truths = [a for a, b, k in truth if k == kind]
        errs = [abs(starts[i] - t)
                for i, t in zip(sents, truths) if i in starts]
        out[kind + "_placed"] = len(errs)
        out[kind + "_mae_s"] = round(float(np.mean(errs)), 4) \
            if errs else None
    return out


def run_gate():
    if not os.path.isfile(FINGERPRINT_TXT):
        raise SystemExit("لا بصمة قبل التشغيل: شغّل «بصمة» أولًا")
    with open(FINGERPRINT_TXT, encoding="utf-8") as _f2_file:
        frozen = _f2_file.read()
    if fingerprint() not in frozen:
        raise SystemExit("البصمة لا تطابق المجمدة — بوابة جديدة لازمة")
    v3 = _load("gate_twelfth_v3", "تدريب-واقعي-أصعب.py")
    eleventh = _load("gate_twelfth_eleventh", "مرشح-hybrid-الحادي-عشر.py")
    twelfth = _load("gate_twelfth", "مرشح-hybrid-الثاني-عشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_eleventh", "ret_twelfth")}
    sil_hit = sil_long = 0
    mae_n, mae_t, w_n, w_t, am_n, am_t = [], [], [], [], [], []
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
        ev["retakes_eleventh"] = v3._retake_metrics(
            eleventh.detect_retakes_eleventh(sents)["proposals"], utts)
        det = twelfth.detect_retakes_twelfth(sents)
        ev["retakes_twelfth"] = v3._retake_metrics(
            det["proposals"], utts)
        sil, _m = twelfth.propose_silence_twelfth(data["realistic"])
        ev["silence_twelfth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        ev["quiet_guard_trimmed_spans"] = _m.get(
            "quiet_guard_trimmed_spans")
        sil11, _m11 = eleventh.propose_silence_eleventh(
            data["realistic"])
        ev["silence_eleventh"] = v3._silence_metrics(
            sil11, utts, spec["lead"])
        nw, _ = eleventh.align_eleventh(script, data["realistic"])
        tw, tm = twelfth.align_twelfth(script, data["realistic"])
        ev["alignment_eleventh"] = real.timing_metrics(nw, ref)
        ev["alignment_twelfth"] = real.timing_metrics(tw, ref)
        ev["alignment_twelfth_method"] = tm.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        naw, _ = eleventh.align_eleventh(script, data["realistic"],
                                   anchors=anchors)
        taw, tam = twelfth.align_twelfth(script, data["realistic"],
                                     anchors=anchors)
        ev["alignment_anchored_eleventh"] = real.timing_metrics(
            naw, ref)
        ev["alignment_anchored_twelfth"] = real.timing_metrics(
            taw, ref)
        ev["anchored_fallback"] = "fallback" in str(
            tam.get("method", ""))
        ev["auto_delete_twelfth"] = any(
            p.get("auto_delete") for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (("ret_eleventh", ev["retakes_eleventh"]),
                         ("ret_twelfth", ev["retakes_twelfth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twelfth"]["hit"]
        sil_long += ev["silence_twelfth"]["long_pauses"]
        mae_n.append(ev["alignment_eleventh"]["mae_start_s"])
        mae_t.append(ev["alignment_twelfth"]["mae_start_s"])
        w_n.append(ev["alignment_eleventh"]["within_100ms"])
        w_t.append(ev["alignment_twelfth"]["within_100ms"])
        am_n.append(ev["alignment_anchored_eleventh"]["mae_start_s"])
        am_t.append(ev["alignment_anchored_twelfth"]["mae_start_s"])
        fallbacks += bool(ev["anchored_fallback"])
        auto_any = auto_any or ev["auto_delete_twelfth"]
        print(name, ev["retakes_eleventh"], ev["retakes_twelfth"],
              ev["silence_twelfth"],
              ev["alignment_twelfth"]["mae_start_s"], flush=True)
    pairs_eleventh, _ = _pair_metrics(
        GATE_PAIRS, eleventh.pair_similarity_eleventh)
    pairs_twelfth, pair_rows = _pair_metrics(
        GATE_PAIRS, twelfth.pair_similarity_twelfth)
    # حالات صوت
    audio_rows = []
    for spec in AUDIO_CASES:
        t0 = time.time()
        x, truth, dur = build_case(spec)
        info = twelfth.analyze_twelfth(x)
        spans, smeta = twelfth.propose_silence_twelfth(x)
        words, ameta = twelfth.align_twelfth(LINES, x)
        met = _align_metrics(words, truth)
        nspans, _ = eleventh.propose_silence_eleventh(x)
        nwords, _ = eleventh.align_eleventh(
            "\n".join(z["text"] for z in LINES), x)
        nmet = _align_metrics(nwords, truth)
        row = {"case": spec[0], "seed": spec[1],
               "category": spec[2],
               "fric_floor_p50_db": info["fric_floor_p50_db"],
               "unsafe": info["unsafe_whisper_floor"],
               "silence_proposals_twelfth": len(spans),
               "silence_proposals_eleventh": len(nspans),
               "eaten_twelfth_s": round(_eaten(spans, truth), 3),
               "eaten_eleventh_s": round(_eaten(nspans, truth), 3),
               "alignment_rejected": bool(
                   ameta.get("alignment_rejected")),
               "match_margin": ameta.get("match_margin"),
               "normal_mae_twelfth": met["normal_mae_s"],
               "normal_mae_eleventh": nmet["normal_mae_s"],
               "normal_placed_twelfth": met["normal_placed"],
               "whisper_placed_twelfth": met["whisper_placed"],
               "whisper_placed_eleventh": nmet["whisper_placed"],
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
        "plans_retakes_eleventh": {**agg["ret_eleventh"],
                                "f1": _f1(agg["ret_eleventh"])},
        "plans_retakes_twelfth": {**agg["ret_twelfth"],
                                "f1": _f1(agg["ret_twelfth"])},
        "pairs_eleventh": pairs_eleventh, "pairs_twelfth": pairs_twelfth,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": max(
            p["silence_twelfth"]["speech_eaten_s"]
            for p in plans_out.values()),
        "silence_plans_eaten_eleventh_max_s": max(
            p["silence_eleventh"]["speech_eaten_s"]
            for p in plans_out.values()),
        "silence_plans_hit_eleventh": sum(
            p["silence_eleventh"]["hit"]
            for p in plans_out.values()),
        "quiet_guard_trimmed_spans_total": sum(
            p.get("quiet_guard_trimmed_spans") or 0
            for p in plans_out.values()),
        "align_mae_eleventh_mean_s": mean(mae_n),
        "align_mae_twelfth_mean_s": mean(mae_t),
        "align_mae_twelfth_worst_s": max(mae_t),
        "align_within100_eleventh_mean": mean(w_n),
        "align_within100_twelfth_mean": mean(w_t),
        "align_anchored_mae_eleventh_mean_s": mean(am_n),
        "align_anchored_mae_twelfth_mean_s": mean(am_t),
        "align_anchored_mae_twelfth_worst_s": max(am_t),
        "align_anchored_fallbacks": fallbacks,
        "audio_unsafe_cases": len(unsafe),
        "audio_safe_cases": len(safe),
        "audio_unsafe_silence_proposals": sum(
            r["silence_proposals_twelfth"] for r in unsafe),
        "audio_eaten_twelfth_total_s": round(sum(
            r["eaten_twelfth_s"] for r in audio_rows), 3),
        "audio_eaten_eleventh_total_s": round(sum(
            r["eaten_eleventh_s"] for r in audio_rows), 3),
        "audio_unsafe_whisper_placed": sum(
            r["whisper_placed_twelfth"] for r in unsafe),
        "audio_peak_mod_cases": len(peak_mod),
        "audio_peak_mod_rejected_or_mae035": sum(
            r["alignment_rejected"] or
            (r["normal_mae_twelfth"] is not None
             and r["normal_mae_twelfth"] <= 0.35)
            for r in peak_mod),
        "audio_peak_mod_success_frac": round(
            len(placed) / len(peak_mod), 3) if peak_mod else 0,
        "audio_peak_mod_mae_placed_mean_s": mean(
            [r["normal_mae_twelfth"] for r in placed
             if r["normal_mae_twelfth"] is not None]),
        "audio_safe_silence_proposals": sum(
            r["silence_proposals_twelfth"] for r in safe),
        "audio_safe_normal_mae_mean_s": mean(
            [r["normal_mae_twelfth"] for r in safe
             if r["normal_mae_twelfth"] is not None]),
        "audio_safe_whisper_placed": sum(
            r["whisper_placed_twelfth"] for r in safe),
        "auto_delete_any": bool(auto_any),
    }
    c = CRITERIA
    checks = [
        ("خطط محاولات الثاني عشر بلا FN",
         summary["plans_retakes_twelfth"]["fn"] <= c["plans_fn_max"],
         summary["plans_retakes_twelfth"]),
        ("خطط محاولات الثاني عشر بلا FP",
         summary["plans_retakes_twelfth"]["fp"] <= c["plans_fp_max"],
         summary["plans_retakes_twelfth"]),
        ("خطط F1 الثاني عشر >= الحادي عشر",
         summary["plans_retakes_twelfth"]["f1"]
         >= summary["plans_retakes_eleventh"]["f1"],
         [summary["plans_retakes_eleventh"],
          summary["plans_retakes_twelfth"]]),
        ("أزواج TP الثاني عشر >= 16/18",
         pairs_twelfth["tp"] >= c["pairs_tp_min_of_18"], pairs_twelfth),
        ("أزواج FP الثاني عشر <= 1/18",
         pairs_twelfth["fp"] <= c["pairs_fp_max_of_18"], pairs_twelfth),
        ("أزواج سلبية شديدة FP=0",
         pairs_twelfth["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_twelfth),
        ("أزواج TP الثاني عشر >= الحادي عشر",
         pairs_twelfth["tp"] >= pairs_eleventh["tp"],
         [pairs_eleventh, pairs_twelfth]),
        ("أزواج FP الثاني عشر <= الحادي عشر",
         pairs_twelfth["fp"] <= pairs_eleventh["fp"],
         [pairs_eleventh, pairs_twelfth]),
        ("أزواج FN الثاني عشر <= الحادي عشر",
         pairs_twelfth["fn"] <= pairs_eleventh["fn"],
         [pairs_eleventh, pairs_twelfth]),
        ("صمت خطط الثاني عشر يصيب كل الطويل",
         sil_hit == sil_long, [sil_hit, sil_long]),
        ("صمت خطط أكل <= 0.05ث/خطة",
         summary["silence_plans_eaten_max_s"]
         <= c["silence_plans_eaten_per_plan_max_s"],
         summary["silence_plans_eaten_max_s"]),
        ("محاذاة خطط MAE أسوأ <= 0.10ث",
         summary["align_mae_twelfth_worst_s"]
         <= c["align_plans_mae_worst_max_s"],
         summary["align_mae_twelfth_worst_s"]),
        ("محاذاة خطط متوسط <= الحادي عشر+0.001",
         summary["align_mae_twelfth_mean_s"]
         <= summary["align_mae_eleventh_mean_s"]
         + c["align_plans_mae_mean_lte_eleventh_plus_s"],
         [summary["align_mae_eleventh_mean_s"],
          summary["align_mae_twelfth_mean_s"]]),
        ("محاذاة خطط within100 >= الحادي عشر-0.001",
         summary["align_within100_twelfth_mean"]
         >= summary["align_within100_eleventh_mean"]
         - c["align_plans_within100_gte_eleventh_minus"],
         [summary["align_within100_eleventh_mean"],
          summary["align_within100_twelfth_mean"]]),
        ("مراسٍ MAE أسوأ <= 0.09ث",
         summary["align_anchored_mae_twelfth_worst_s"]
         <= c["align_anchored_mae_worst_max_s"],
         summary["align_anchored_mae_twelfth_worst_s"]),
        ("مراسٍ متوسط <= الحادي عشر+0.001",
         summary["align_anchored_mae_twelfth_mean_s"]
         <= summary["align_anchored_mae_eleventh_mean_s"]
         + c["align_anchored_mae_mean_lte_eleventh_plus_s"],
         [summary["align_anchored_mae_eleventh_mean_s"],
          summary["align_anchored_mae_twelfth_mean_s"]]),
        ("مراسٍ بلا رجوع", fallbacks == 0, fallbacks),
        ("صوت غير آمن: اقتراحات قص صفر",
         summary["audio_unsafe_silence_proposals"]
         <= c["audio_unsafe_silence_proposals_max"],
         summary["audio_unsafe_silence_proposals"]),
        ("صوت: أكل كلي <= 0.05ث",
         summary["audio_eaten_twelfth_total_s"]
         <= c["audio_eaten_total_max_s"],
         [summary["audio_eaten_eleventh_total_s"],
          summary["audio_eaten_twelfth_total_s"]]),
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
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح الثاني عشر",
        "fingerprint_sha256": fingerprint(),
        "fingerprint_frozen_before_run": True,
        "criteria_declared": CRITERIA,
        "plan_seeds": {k: v["seed"]
                       for k, v in GATE_PLANS.items()},
        "audio_seeds": [c_[1] for c_ in AUDIO_CASES],
        "plans": plans_out, "pairs_rows_twelfth": pair_rows,
        "audio_rows": audio_rows, "summary": summary,
        "checks": [{"name": n, "pass": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("نجحت البوابة المحتجزة، ومع ذلك لا فرض "
                     "افتراضي أبدًا (بيانات مركبة): الدمج أمر "
                     "اختياري صريح --opt-in فقط اقتراحات، وبلا "
                     "opt-in يبقى القائم حرفيًا"
                     if passed else
                     "فشلت البوابة المحتجزة: لا فرض افتراضي، "
                     "والدمج أمر اختياري صريح --opt-in فقط "
                     "بمساعدة تذكر الفشل؛ الفشل موثق والبوابة "
                     "صارت مكشوفة"),
        "limits": "فورمانت مركب لا راوٍ بشري موسوم، همس تحت "
                  "أرضية الاحتكاك غير مكشوف (حماية قص وreview "
                  "فقط وثمنها صفر اقتراحات/توقيت همس في "
                  "المتوسط فأعلى)، كلمات المرساة تناسبية، "
                  "حارس الهدوء قد يقلّم اقتراحات حول نشاط "
                  "ضجيجي وكلام أخفت من فائض 1.8dB قد يبقى، "
                  "معجم موقف يدوي، "
                  "يدوي، لا سماع بشري ولا فحص هاتف، غير جاهز "
                  "لاعتماد نشر؛ اقتراحات فقط باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة المرشح الثاني عشر (خطط وأزواج وحالات "
             "صوت وبذور محتجزة جديدة تمامًا، معايير مجمدة "
             "وبصمة قبل التشغيل)", "=" * 64,
             f"بصمة: {fingerprint()}",
             f"بذور خطط: {result['plan_seeds']} صوت: "
             f"{result['audio_seeds']}"]
    for name, ev in plans_out.items():
        lines.append(
            f"[{name}] محاولات حادي عشر/ثانٍ عشر "
            f"{ev['retakes_eleventh']['tp']}/"
            f"{ev['retakes_eleventh']['fp']}/"
            f"{ev['retakes_eleventh']['fn']} | "
            f"{ev['retakes_twelfth']['tp']}/"
            f"{ev['retakes_twelfth']['fp']}/"
            f"{ev['retakes_twelfth']['fn']} صمت "
            f"{ev['silence_twelfth']['hit']}/"
            f"{ev['silence_twelfth']['long_pauses']} أكل "
            f"{ev['silence_twelfth']['speech_eaten_s']} MAE "
            f"{ev['alignment_eleventh']['mae_start_s']}/"
            f"{ev['alignment_twelfth']['mae_start_s']}")
    lines.append(f"أزواج حادي عشر: {pairs_eleventh}")
    lines.append(f"أزواج ثانٍ عشر: {pairs_twelfth}")
    for row in pair_rows:
        if row["pred"] != row["retake"]:
            lines.append(f"  خطأ زوج: {row}")
    for r in audio_rows:
        lines.append(
            f"[صوت {r['case']}] أرضية {r['fric_floor_p50_db']} "
            f"غيرآمن={r['unsafe']} قص حادي عشر/ثانٍ عشر "
            f"{r['silence_proposals_eleventh']}/"
            f"{r['silence_proposals_twelfth']} أكل "
            f"{r['eaten_eleventh_s']}/{r['eaten_twelfth_s']} "
            f"MAE عادية حادي عشر/ثانٍ عشر {r['normal_mae_eleventh']}/"
            f"{r['normal_mae_twelfth']} مرفوض="
            f"{r['alignment_rejected']} هامش={r['match_margin']} "
            f"همس موقوت حادي عشر/ثانٍ عشر {r['whisper_placed_eleventh']}/"
            f"{r['whisper_placed_twelfth']}")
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
    with open(RESULTS_JSON, encoding="utf-8") as _json_file:
        result = json.load(_json_file)
    chk("fingerprint_matches_declared",
        result.get("fingerprint_sha256") == fingerprint())
    if os.path.isfile(FINGERPRINT_TXT):
        with open(FINGERPRINT_TXT, encoding="utf-8") as _f2_file:
            frozen = _f2_file.read()
    else:
        frozen = ""
    chk("fingerprint_frozen_before_run_file",
        fingerprint() in frozen)
    chk("candidate_hash_frozen",
        _sha("مرشح-hybrid-الثاني-عشر.py") in frozen)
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
