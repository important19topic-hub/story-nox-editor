#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-العاشر.py — بوابة محتجزة جديدة تمامًا
للمرشح العاشر (تصحيح ذاتي صريح + تقدم زمني + حارس أكل
همس تحت أرضية الاحتكاك + محاذاة مراسي برفض الغموض).
الخطط الأربع والأزواج الـ36 وحالات الصوت الـ18 والبذور
20700101 فأعلى و9971001 فأعلى كُتبت لهذه البوابة فقط،
بلا تقاطع جمل مع بوابات سابقة ولا مع بيانات ضبط المرشح
(التدريب الأقسى المكشوف وبوابة الذروة المكشوفة)، والبذور
غير مستخدمة قط (متحقق بالبحث قبل الكتابة)، ولم تُشغَّل
عليها أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
المعايير CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256
للخطط+الأزواج+الحالات+المعايير وبصمتا المرشح والبوابة
تُحفظ في بصمة-بوابة-مرشح-hybrid-العاشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة. المقارنة على نفس الخام الموسوم:
التاسع/القائم مقابل العاشر (محاولات خطط وأزواج، صمت،
محاذاة، همس/ذروة/أحداث/متوسط/نظيف). قرار الفرض: لا
يُفرض افتراضيًا أبدًا حتى لو نجح (بيانات مركبة)؛ الدمج
أمر اختياري صريح --opt-in فقط اقتراحات، ومساعدته تذكر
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
    HERE, "نتائج-بوابة-مرشح-hybrid-العاشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-العاشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-العاشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "مخزن-الميناء": {"seed": 20700101, "lead": 1.3, "plan": [
        ("دخلت مخزن الميناء بعد المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت مخزن الميناء بعد المغرب وسمعت صرير الباب",
         "keep", 0.6),
        ("مشيت بين الصناديق أطالع الأرقام", "keep", 3.0),
        ("كان معي سالم عند باب المخزن الجانبي",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سالم", "keep_interjection", 0.5),
        ("كان معي خالد عند باب المخزن الجانبي", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمصباح بيدي",
         "keep_stumble", 2.8),
        ("وصلت الرصيف الساعة عشرة بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت الرصيف الساعة عشرة الصبح مو بالليل",
         "keep", 0.6),
        ("كان ضوء المصباح خفيف على الجدار",
         "keep", 0.6),
        ("صار ضوء المصباح قوي على الجدار بعد ساعة",
         "keep", 2.7),
        ("كان جو الرصيف ضبابي والهواء بارد", "keep", 0.5),
        ("كان جو الرصيف مغبر والهواء حار", "keep", 0.0),
    ]},
    "بيت-الجدة": {"seed": 20700117, "lead": 1.4, "plan": [
        ("فتحت باب بيت الجدة وشفت",
         "propose_cut_retake", 0.7),
        ("فتحت باب بيت الجدة ولمحت ظلا عند الدرج",
         "keep", 0.6),
        ("مشيت في الممر أشم ريحة القهوة", "keep", 3.1),
        ("حطيت الحقيبة جنب الكنبة وقعدت",
         "propose_cut_retake", 0.6),
        ("ثواني أجرّبها", "keep_interjection", 0.5),
        ("وضعت الحقيبة قرب الكنبة وجلست", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والحقيبة بيدي",
         "keep_stumble", 2.9),
        ("كان الصوت يجي من المطبخ",
         "propose_cut_retake", 0.8),
        ("كان الصوت يجي من القبو مو من المطبخ",
         "keep", 0.6),
        ("كان المطر ينزل خفيف على السطح",
         "keep", 0.6),
        ("صار المطر ينزل غزير على السطح بعدها",
         "keep", 2.6),
        ("شفت طبيبا عند باب العيادة", "keep", 0.5),
        ("شفت مهندسا عند باب العيادة", "keep", 0.0),
    ]},
    "سوق-الليل": {"seed": 20700203, "lead": 1.25, "plan": [
        ("نزلت سوق الليل آخر المساء وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت سوق الليل آخر المساء وسمعت نداء البائع",
         "keep", 0.6),
        ("وقفت عند الدكان أطالع الفوانيس", "keep", 3.2),
        ("ناديته باسم فهد ثلاث مرات",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم ناصر ثلاث مرات مو فهد",
         "keep", 0.7),
        ("سكت مكاني سكت مكاني والكيس بيدي",
         "keep_stumble", 2.8),
        ("طلعت من السوق ورجعت السيارة",
         "propose_cut_retake", 0.8),
        ("خرجت من السوق وعدت إلى السيارة", "keep", 0.6),
        ("خرجت من السوق وعدت إلى السيارة ثم تذكرت المفاتيح",
         "keep", 2.7),
        ("كان لون الفانوس أصفر عند المدخل", "keep", 0.5),
        ("صار لون الفانوس أخضر عند المدخل فجأة بعدها",
         "keep", 0.6),
        ("وصلت البيت قبل الفجر", "keep", 0.0),
    ]},
    "مزرعة-الزيتون": {"seed": 20700219, "lead": 1.35, "plan": [
        ("دخلت مزرعة الزيتون بعد العصر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت مزرعة الزيتون بعد العصر ولمحت شجرة مائلة",
         "keep", 0.6),
        ("مشيت بين الشجر أسمع حفيف الورق", "keep", 3.0),
        ("كان رقم البوابة أربعة عشر",
         "propose_cut_retake", 0.6),
        ("كان رقم البوابة أربعة وعشرين مو أربعة عشر",
         "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والسلة بيدي",
         "keep_stumble", 2.9),
        ("حطيت السلة جنب البئر وقعدت",
         "propose_cut_retake", 0.8),
        ("دقيقتين أفتشها", "keep_interjection", 0.5),
        ("وضعت السلة قرب البئر وجلست", "keep", 0.7),
        ("كان الهواء باردا عند البئر", "keep", 2.6),
        ("صار الهواء حارا عند البئر بعد ساعتين", "keep", 0.6),
        ("رجعت البيت مع الغروب", "keep", 0.0),
    ]},
}

GATE_PAIRS = [
    ("وصلت المحطة الساعة سبعة بالليل",
     "لا وصلت المحطة الساعة سبعة الصبح مو بالليل", True, False),
    ("كان الصوت يجي من السطح",
     "كان الصوت يجي من الحوش مو من السطح", True, False),
    ("ناديته باسم ماجد مرتين عند الباب",
     "لا ناديته باسم وليد مرتين مو ماجد", True, False),
    ("كان رقم الغرفة خمسة عشر",
     "كان رقم الغرفة خمسة وعشرين مو خمسة عشر", True, False),
    ("شفت الرجل عند البوابة الشرقية",
     "شفت الرجل عند البوابة الغربية مو الشرقية", True, False),
    ("دخلت المخزن ووقفت عند الرف",
     "دخلت المخزن ووقفت عند الباب مو عند الرف", True, False),
    ("فتحت باب الورشة وشفت",
     "فتحت باب الورشة ولمحت ظلا غريبا", True, False),
    ("أغلقت باب غرفة الضيوف ونمت",
     "سكرت باب حجرة الضيوف ورقدت", True, False),
    ("حملت شنطة السفر إلى المحطة",
     "شلت حقيبة السفر إلى المحطة", True, False),
    ("قعدت جنب شباك المجلس أستنى صاحبي",
     "جلست قرب نافذة المجلس أنتظر صاحبي", True, False),
    ("شفت جوادا أسود عند البئر",
     "شفت حصانا أسود عند البئر", True, False),
    ("كان الجو غائم فوق المزرعة",
     "كان الجو ملبد فوق المزرعة", True, False),
    ("كان الهواء قارس عند البئر",
     "كان الهواء بارد عند البئر", True, False),
    ("جريت نحو النخلة وأنا خايف",
     "ركضت صوب النخلة وأنا خايف", True, False),
    ("وقفت قدام باب السطح أنتظر",
     "توقفت أمام باب السطح أنتظر", True, False),
    ("لقيت منزلا مهجورا آخر الحي",
     "وجدت بيتا مهجورا آخر الحي", True, False),
    ("طفيت لمبة الغرفة ونمت",
     "أطفأت نور الغرفة ورقدت", True, False),
    ("فتحت باب القبو ولمحت",
     "فتحت باب القبو وشفت صندوقا غريبا", True, False),
    ("كان المطر ينزل خفيف على السطح المعدني",
     "صار المطر ينزل غزير على السطح المعدني بعد ساعة",
     False, True),
    ("كان ضوء الكشاف أصفر على الجدار الرطب",
     "صار ضوء الكشاف أخضر على الجدار الرطب بعدها",
     False, True),
    ("كان الهواء باردا عند فتحات التهوية",
     "صار الهواء حارا عند فتحات التهوية بعد ساعتين",
     False, True),
    ("كنت أظن الصوت من السطح",
     "طلع الصوت من القبو مو من السطح", False, True),
    ("ناديت ابن عمي من عند السور",
     "ناديت ابن خالي من عند السور", False, True),
    ("كان لون باب الورشة كحلي",
     "كان لون باب الورشة زيتي", False, True),
    ("شفت ذئبا كبيرا عند السياج",
     "شفت ثعلبا كبيرا عند السياج", False, True),
    ("أكلت تمرا مع قهوة الصباح",
     "أكلت عنبا مع قهوة الصباح", False, True),
    ("طرقت باب السطح مرتين",
     "طرقت باب السطح خمس مرات", False, True),
    ("ما دخلت المخزن ذيك الليلة",
     "دخلت المخزن ذيك الليلة ووقفت", False, True),
    ("حطيت الصندوق قدام السور وجلست",
     "حطيت الصندوق ورا السور وجلست", False, True),
    ("رجعنا إلى المزرعة يوم الاثنين",
     "رجعنا إلى المزرعة يوم الخميس", False, True),
    ("كان جو الوادي ضبابي والهواء بارد",
     "كان جو الوادي مغبر والهواء حار", False, True),
    ("جلست عند النهر أطالع الماء",
     "جلست عند النهر أطالع الماء ثم سمعت صوتا من بين الشجر",
     False, False),
    ("وصلت المزرعة وحطيت السلة على الأرض",
     "وصلت المزرعة وحطيت السلة على الأرض بعدها فتحت الباب وفتشت",
     False, False),
    ("قفلت باب الورشة ورجعت مكاني",
     "قفلت باب الورشة ورجعت مكاني بعدين ناديت النجار وسألته عن اللوح",
     False, False),
    ("وقفت عند شباك الغرفة أطالع الحوش",
     "وقفت عند شباك الغرفة أطالع الحوش ثم لمحت رجلا يعبر قرب البئر",
     False, False),
    ("فتحت باب المستودع ودخلت بهدوء",
     "فتحت باب المستودع ودخلت بهدوء وحطيت المصباح على الرف وناديت صاحبي",
     False, False),
]

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
AUDIO_CASES = [
    ("peak_w_osc12", 9971001, "peak", "white", "osc12_-4pm6", -37, []),
    ("peak_w_jump", 9971002, "peak", "white", "jump_-7_2_-2", -39, []),
    ("peak_b_osc10", 9971003, "peak", "blue", "osc10_-5pm7", -36, []),
    ("peak_b_ramp", 9971004, "peak", "blue", "ramp_-9_2", -40, []),
    ("peak_w_rampdn", 9971005, "peak", "white", "ramp_2_-11", -38, []),
    ("peak_b_jump", 9971006, "peak", "blue", "jump_-8_2_-3", -37, []),
    ("peak_w_events", 9971007, "peak_events", "white",
     "osc12_-4pm6", -38, ["events"]),
    ("peak_b_events", 9971008, "peak_events", "blue",
     "jump_-8_2_-4", -36, ["events"]),
    ("peak_w_events2", 9971009, "peak_events", "white",
     "jump_-6_2_-1", -40, ["events"]),
    ("peak_b_events2", 9971010, "peak_events", "blue",
     "osc14_-3pm5", -39, ["events"]),
    ("mod_w21", 9971011, "moderate", "white", -21, -37, []),
    ("mod_b19", 9971012, "moderate", "blue", -19, -36, []),
    ("peak_noise_w", 9971013, "peak_noise_only", "white",
     "osc12_-3pm5", -38, ["no_speech", "no_whisper"]),
    ("peak_whisper_b", 9971014, "peak_whisper_only", "blue",
     "osc10_-5pm7", -39, ["no_speech"]),
    ("stat_w28", 9971015, "stationary", "white", -28, -33, []),
    ("stat_w26", 9971016, "stationary", "white", -26, -34, []),
    ("clean_p47", 9971017, "clean", "pink", -47, -33, []),
    ("clean_p45_ev", 9971018, "clean", "pink", -45, -33,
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
    "plans_f1_gte_ninth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_ninth": True, "pairs_fp_lte_ninth": True,
    "pairs_fn_lte_ninth": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_mean_lte_ninth_plus_s": 0.001,
    "align_plans_within100_gte_ninth_minus": 0.001,
    "align_anchored_mae_worst_max_s": 0.09,
    "align_anchored_mae_mean_lte_ninth_plus_s": 0.001,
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
    body = ("بصمة بوابة مرشح hybrid العاشر المحتجزة — مجمدة "
            "قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds: plans 20700101-20700219, audio "
            "9971001-9971018 (لا ظهور قبل الجولة)\n"
            "criteria: %s\n"
            % (fingerprint(), _sha("مرشح-hybrid-العاشر.py"),
               _sha("بوابة-مرشح-hybrid-العاشر.py"),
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
    synth = _load("gate_tenth_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_tenth_v5", "تدريب-ديناميكية-أوسع.py")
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
    v3 = _load("gate_tenth_v3", "تدريب-واقعي-أصعب.py")
    ninth = _load("gate_tenth_ninth", "مرشح-hybrid-التاسع.py")
    tenth = _load("gate_tenth", "مرشح-hybrid-العاشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_ninth", "ret_tenth")}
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
        ev["retakes_ninth"] = v3._retake_metrics(
            ninth.detect_retakes_ninth(sents)["proposals"], utts)
        det = tenth.detect_retakes_tenth(sents)
        ev["retakes_tenth"] = v3._retake_metrics(
            det["proposals"], utts)
        sil, _m = tenth.propose_silence_tenth(data["realistic"])
        ev["silence_tenth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        nw, _ = ninth.align_ninth(script, data["realistic"])
        tw, tm = tenth.align_tenth(script, data["realistic"])
        ev["alignment_ninth"] = real.timing_metrics(nw, ref)
        ev["alignment_tenth"] = real.timing_metrics(tw, ref)
        ev["alignment_tenth_method"] = tm.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        naw, _ = ninth.align_ninth(script, data["realistic"],
                                   anchors=anchors)
        taw, tam = tenth.align_tenth(script, data["realistic"],
                                     anchors=anchors)
        ev["alignment_anchored_ninth"] = real.timing_metrics(
            naw, ref)
        ev["alignment_anchored_tenth"] = real.timing_metrics(
            taw, ref)
        ev["anchored_fallback"] = "fallback" in str(
            tam.get("method", ""))
        ev["auto_delete_tenth"] = any(
            p.get("auto_delete") for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (("ret_ninth", ev["retakes_ninth"]),
                         ("ret_tenth", ev["retakes_tenth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_tenth"]["hit"]
        sil_long += ev["silence_tenth"]["long_pauses"]
        mae_n.append(ev["alignment_ninth"]["mae_start_s"])
        mae_t.append(ev["alignment_tenth"]["mae_start_s"])
        w_n.append(ev["alignment_ninth"]["within_100ms"])
        w_t.append(ev["alignment_tenth"]["within_100ms"])
        am_n.append(ev["alignment_anchored_ninth"]["mae_start_s"])
        am_t.append(ev["alignment_anchored_tenth"]["mae_start_s"])
        fallbacks += bool(ev["anchored_fallback"])
        auto_any = auto_any or ev["auto_delete_tenth"]
        print(name, ev["retakes_ninth"], ev["retakes_tenth"],
              ev["silence_tenth"],
              ev["alignment_tenth"]["mae_start_s"], flush=True)
    pairs_ninth, _ = _pair_metrics(
        GATE_PAIRS, ninth.pair_similarity_ninth)
    pairs_tenth, pair_rows = _pair_metrics(
        GATE_PAIRS, tenth.pair_similarity_tenth)
    # حالات صوت
    audio_rows = []
    for spec in AUDIO_CASES:
        t0 = time.time()
        x, truth, dur = build_case(spec)
        info = tenth.analyze_tenth(x)
        spans, smeta = tenth.propose_silence_tenth(x)
        words, ameta = tenth.align_tenth(LINES, x)
        met = _align_metrics(words, truth)
        nspans, _ = ninth.propose_silence_ninth(x)
        nwords, _ = ninth.align_ninth(
            "\n".join(z["text"] for z in LINES), x)
        nmet = _align_metrics(nwords, truth)
        row = {"case": spec[0], "seed": spec[1],
               "category": spec[2],
               "fric_floor_p50_db": info["fric_floor_p50_db"],
               "unsafe": info["unsafe_whisper_floor"],
               "silence_proposals_tenth": len(spans),
               "silence_proposals_ninth": len(nspans),
               "eaten_tenth_s": round(_eaten(spans, truth), 3),
               "eaten_ninth_s": round(_eaten(nspans, truth), 3),
               "alignment_rejected": bool(
                   ameta.get("alignment_rejected")),
               "match_margin": ameta.get("match_margin"),
               "normal_mae_tenth": met["normal_mae_s"],
               "normal_mae_ninth": nmet["normal_mae_s"],
               "normal_placed_tenth": met["normal_placed"],
               "whisper_placed_tenth": met["whisper_placed"],
               "whisper_placed_ninth": nmet["whisper_placed"],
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
        "plans_retakes_ninth": {**agg["ret_ninth"],
                                "f1": _f1(agg["ret_ninth"])},
        "plans_retakes_tenth": {**agg["ret_tenth"],
                                "f1": _f1(agg["ret_tenth"])},
        "pairs_ninth": pairs_ninth, "pairs_tenth": pairs_tenth,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": max(
            p["silence_tenth"]["speech_eaten_s"]
            for p in plans_out.values()),
        "align_mae_ninth_mean_s": mean(mae_n),
        "align_mae_tenth_mean_s": mean(mae_t),
        "align_mae_tenth_worst_s": max(mae_t),
        "align_within100_ninth_mean": mean(w_n),
        "align_within100_tenth_mean": mean(w_t),
        "align_anchored_mae_ninth_mean_s": mean(am_n),
        "align_anchored_mae_tenth_mean_s": mean(am_t),
        "align_anchored_mae_tenth_worst_s": max(am_t),
        "align_anchored_fallbacks": fallbacks,
        "audio_unsafe_cases": len(unsafe),
        "audio_safe_cases": len(safe),
        "audio_unsafe_silence_proposals": sum(
            r["silence_proposals_tenth"] for r in unsafe),
        "audio_eaten_tenth_total_s": round(sum(
            r["eaten_tenth_s"] for r in audio_rows), 3),
        "audio_eaten_ninth_total_s": round(sum(
            r["eaten_ninth_s"] for r in audio_rows), 3),
        "audio_unsafe_whisper_placed": sum(
            r["whisper_placed_tenth"] for r in unsafe),
        "audio_peak_mod_cases": len(peak_mod),
        "audio_peak_mod_rejected_or_mae035": sum(
            r["alignment_rejected"] or
            (r["normal_mae_tenth"] is not None
             and r["normal_mae_tenth"] <= 0.35)
            for r in peak_mod),
        "audio_peak_mod_success_frac": round(
            len(placed) / len(peak_mod), 3) if peak_mod else 0,
        "audio_peak_mod_mae_placed_mean_s": mean(
            [r["normal_mae_tenth"] for r in placed
             if r["normal_mae_tenth"] is not None]),
        "audio_safe_silence_proposals": sum(
            r["silence_proposals_tenth"] for r in safe),
        "audio_safe_normal_mae_mean_s": mean(
            [r["normal_mae_tenth"] for r in safe
             if r["normal_mae_tenth"] is not None]),
        "audio_safe_whisper_placed": sum(
            r["whisper_placed_tenth"] for r in safe),
        "auto_delete_any": bool(auto_any),
    }
    c = CRITERIA
    checks = [
        ("خطط محاولات العاشر بلا FN",
         summary["plans_retakes_tenth"]["fn"] <= c["plans_fn_max"],
         summary["plans_retakes_tenth"]),
        ("خطط محاولات العاشر بلا FP",
         summary["plans_retakes_tenth"]["fp"] <= c["plans_fp_max"],
         summary["plans_retakes_tenth"]),
        ("خطط F1 العاشر >= التاسع",
         summary["plans_retakes_tenth"]["f1"]
         >= summary["plans_retakes_ninth"]["f1"],
         [summary["plans_retakes_ninth"],
          summary["plans_retakes_tenth"]]),
        ("أزواج TP العاشر >= 16/18",
         pairs_tenth["tp"] >= c["pairs_tp_min_of_18"], pairs_tenth),
        ("أزواج FP العاشر <= 1/18",
         pairs_tenth["fp"] <= c["pairs_fp_max_of_18"], pairs_tenth),
        ("أزواج سلبية شديدة FP=0",
         pairs_tenth["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_tenth),
        ("أزواج TP العاشر >= التاسع",
         pairs_tenth["tp"] >= pairs_ninth["tp"],
         [pairs_ninth, pairs_tenth]),
        ("أزواج FP العاشر <= التاسع",
         pairs_tenth["fp"] <= pairs_ninth["fp"],
         [pairs_ninth, pairs_tenth]),
        ("أزواج FN العاشر <= التاسع",
         pairs_tenth["fn"] <= pairs_ninth["fn"],
         [pairs_ninth, pairs_tenth]),
        ("صمت خطط العاشر يصيب كل الطويل",
         sil_hit == sil_long, [sil_hit, sil_long]),
        ("صمت خطط أكل <= 0.05ث/خطة",
         summary["silence_plans_eaten_max_s"]
         <= c["silence_plans_eaten_per_plan_max_s"],
         summary["silence_plans_eaten_max_s"]),
        ("محاذاة خطط MAE أسوأ <= 0.10ث",
         summary["align_mae_tenth_worst_s"]
         <= c["align_plans_mae_worst_max_s"],
         summary["align_mae_tenth_worst_s"]),
        ("محاذاة خطط متوسط <= التاسع+0.001",
         summary["align_mae_tenth_mean_s"]
         <= summary["align_mae_ninth_mean_s"]
         + c["align_plans_mae_mean_lte_ninth_plus_s"],
         [summary["align_mae_ninth_mean_s"],
          summary["align_mae_tenth_mean_s"]]),
        ("محاذاة خطط within100 >= التاسع-0.001",
         summary["align_within100_tenth_mean"]
         >= summary["align_within100_ninth_mean"]
         - c["align_plans_within100_gte_ninth_minus"],
         [summary["align_within100_ninth_mean"],
          summary["align_within100_tenth_mean"]]),
        ("مراسٍ MAE أسوأ <= 0.09ث",
         summary["align_anchored_mae_tenth_worst_s"]
         <= c["align_anchored_mae_worst_max_s"],
         summary["align_anchored_mae_tenth_worst_s"]),
        ("مراسٍ متوسط <= التاسع+0.001",
         summary["align_anchored_mae_tenth_mean_s"]
         <= summary["align_anchored_mae_ninth_mean_s"]
         + c["align_anchored_mae_mean_lte_ninth_plus_s"],
         [summary["align_anchored_mae_ninth_mean_s"],
          summary["align_anchored_mae_tenth_mean_s"]]),
        ("مراسٍ بلا رجوع", fallbacks == 0, fallbacks),
        ("صوت غير آمن: اقتراحات قص صفر",
         summary["audio_unsafe_silence_proposals"]
         <= c["audio_unsafe_silence_proposals_max"],
         summary["audio_unsafe_silence_proposals"]),
        ("صوت: أكل كلي <= 0.05ث",
         summary["audio_eaten_tenth_total_s"]
         <= c["audio_eaten_total_max_s"],
         [summary["audio_eaten_ninth_total_s"],
          summary["audio_eaten_tenth_total_s"]]),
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
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح العاشر",
        "fingerprint_sha256": fingerprint(),
        "fingerprint_frozen_before_run": True,
        "criteria_declared": CRITERIA,
        "plan_seeds": {k: v["seed"]
                       for k, v in GATE_PLANS.items()},
        "audio_seeds": [c_[1] for c_ in AUDIO_CASES],
        "plans": plans_out, "pairs_rows_tenth": pair_rows,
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
                  "تصحيح بلا علامة صريحة قد يبقى FN، معجم "
                  "يدوي، لا سماع بشري ولا فحص هاتف، غير جاهز "
                  "لاعتماد نشر؛ اقتراحات فقط باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة المرشح العاشر (خطط وأزواج وحالات "
             "صوت وبذور محتجزة جديدة تمامًا، معايير مجمدة "
             "وبصمة قبل التشغيل)", "=" * 64,
             f"بصمة: {fingerprint()}",
             f"بذور خطط: {result['plan_seeds']} صوت: "
             f"{result['audio_seeds']}"]
    for name, ev in plans_out.items():
        lines.append(
            f"[{name}] محاولات تاسع/عاشر "
            f"{ev['retakes_ninth']['tp']}/"
            f"{ev['retakes_ninth']['fp']}/"
            f"{ev['retakes_ninth']['fn']} | "
            f"{ev['retakes_tenth']['tp']}/"
            f"{ev['retakes_tenth']['fp']}/"
            f"{ev['retakes_tenth']['fn']} صمت "
            f"{ev['silence_tenth']['hit']}/"
            f"{ev['silence_tenth']['long_pauses']} أكل "
            f"{ev['silence_tenth']['speech_eaten_s']} MAE "
            f"{ev['alignment_ninth']['mae_start_s']}/"
            f"{ev['alignment_tenth']['mae_start_s']}")
    lines.append(f"أزواج تاسع: {pairs_ninth}")
    lines.append(f"أزواج عاشر: {pairs_tenth}")
    for row in pair_rows:
        if row["pred"] != row["retake"]:
            lines.append(f"  خطأ زوج: {row}")
    for r in audio_rows:
        lines.append(
            f"[صوت {r['case']}] أرضية {r['fric_floor_p50_db']} "
            f"غيرآمن={r['unsafe']} قص تاسع/عاشر "
            f"{r['silence_proposals_ninth']}/"
            f"{r['silence_proposals_tenth']} أكل "
            f"{r['eaten_ninth_s']}/{r['eaten_tenth_s']} "
            f"MAE عادية تاسع/عاشر {r['normal_mae_ninth']}/"
            f"{r['normal_mae_tenth']} مرفوض="
            f"{r['alignment_rejected']} هامش={r['match_margin']} "
            f"همس موقوت تاسع/عاشر {r['whisper_placed_ninth']}/"
            f"{r['whisper_placed_tenth']}")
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
        _sha("مرشح-hybrid-العاشر.py") in frozen)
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
