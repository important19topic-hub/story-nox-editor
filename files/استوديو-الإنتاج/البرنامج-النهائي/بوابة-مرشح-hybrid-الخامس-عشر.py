#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الخامس-عشر.py — بوابة محتجزة جديدة تمامًا
للمرشح الخامس عشر (متوسط مقلّم لأربع عائلات محاذاة فوق
الرابع عشر، وأزواج/محاولات/صمت مفوّضة حرفيًا فلا كسر
لمو X القصصي ولا حراس قرابة/لون/طقس/مكان).
الخطط الأربع والأزواج الـ36 وحالات الصوت الـ18 والبذور
الجديدة كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات
سابقة ولا مع بيانات ضبط المرشح (خطط بوابتي الثالث عشر
والرابع عشر المكشوفتين)، والبذور غير مستخدمة قط (متحقق
بالبحث في ملفات المشروع قبل الكتابة)، ولم تُشغَّل عليها
أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
المعايير CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256
للخطط+الأزواج+الحالات+المعايير وبصمتا المرشح والبوابة
تُحفظ في بصمة-بوابة-مرشح-hybrid-الخامس-عشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة. المقارنة على نفس الخام الموسوم:
الرابع عشر مقابل الخامس عشر (محاولات خطط وأزواج فيها
كشف مو X قصصي، صمت خطط بأكل لكل خطة، محاذاة،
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الخامس-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الخامس-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-الخامس-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "محجر-الحجر": {"seed": 27182818, "lead": 1.3, "plan": [
        ("دخلت ساحة المحجر قبل الشروق وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت ساحة المحجر قبل الشروق ولمحت عربة مقلوبة",
         "keep", 0.6),
        ("مشيت بين الصخور أطالع الشقوق", "keep", 3.0),
        ("لقيت كوخا مهجورا جنب المحجر",
         "propose_cut_retake", 0.6),
        ("وجدت بيتا مهجورا جنب المحجر", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والمطرقة بيدي",
         "keep_stumble", 2.8),
        ("وصلت المحجر الساعة ستة بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت المحجر الساعة ستة الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أظن الصوت من العربة", "keep", 0.6),
        ("طلع الصوت من الشق مو من العربة", "keep", 2.7),
        ("كان هواء المحجر بارد والسماء صافية", "keep", 0.5),
        ("رجعت الطريق على مهلي ونمت", "keep", 0.0),
    ]},
    "ساقية-البستان": {"seed": 27182829, "lead": 1.4, "plan": [
        ("فتحت بوابة الساقية وسمعت",
         "propose_cut_retake", 0.7),
        ("فتحت بوابة الساقية وسمعت خرير الماء",
         "keep", 0.6),
        ("مشيت جنب القناة أشم ريحة النعناع", "keep", 3.1),
        ("كان معي حاتم عند باب البستان الخلفي",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو باسم", "keep_interjection", 0.5),
        ("كان معي باسم عند باب البستان الخلفي", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والسطل بيدي",
         "keep_stumble", 2.9),
        ("كان الصوت يجي من القناة",
         "propose_cut_retake", 0.8),
        ("كان الصوت يجي من البئر مو من القناة",
         "keep", 0.6),
        ("كان ضوء القمر خفيف على الماء", "keep", 0.5),
        ("صار ضوء القمر قوي على الماء بعد ساعة",
         "keep", 2.6),
        ("شفت بطة بيضاء فوق الماء", "keep", 0.5),
        ("شفت إوزة بيضاء فوق الماء", "keep", 0.0),
    ]},
    "فرن-الحي": {"seed": 27182843, "lead": 1.25, "plan": [
        ("طلعت سطح الفرن بعد العصر وشفت",
         "propose_cut_retake", 0.7),
        ("طلعت سطح الفرن بعد العصر ولمحت دخانا كثيفا",
         "keep", 0.6),
        ("وقفت عند المدخنة أطالع البيوت", "keep", 3.2),
        ("ناديته باسم وليد أربع مرات",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم خالد أربع مرات مو وليد", "keep", 0.7),
        ("سكت مكاني سكت مكاني والمفتاح بيدي",
         "keep_stumble", 2.8),
        ("سكنت كوخا صغيرا قرب الفرن",
         "propose_cut_retake", 0.8),
        ("سكنت بيتا صغيرا قرب الفرن", "keep", 0.6),
        ("الخطوات كانت جاية من السلم", "keep", 0.6),
        ("طلع الخطوات جاية من السطح مو من السلم",
         "keep", 2.7),
        ("كان لون باب الفرن أسود عند المدخل", "keep", 0.5),
        ("وصلت الحي قبل ما يطلع النور", "keep", 0.0),
    ]},
    "مرصد-التل": {"seed": 27182857, "lead": 1.35, "plan": [
        ("دخلت غرفة المرصد قبل المغرب وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت غرفة المرصد قبل المغرب ولمحت تلسكوبا كبيرا",
         "keep", 0.6),
        ("مشيت بين الخرائط أشم ريحة الورق", "keep", 3.0),
        ("كان رقم الغرفة تسعة عشر",
         "propose_cut_retake", 0.6),
        ("كان رقم الغرفة تسعة وعشرين مو تسعة عشر",
         "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والعدسة بيدي",
         "keep_stumble", 2.9),
        ("حطيت الخريطة جنب التلسكوب وقعدت",
         "propose_cut_retake", 0.6),
        ("ثواني أتذكر", "keep_interjection", 0.5),
        ("وضعت الخريطة قرب التلسكوب وجلست", "keep", 0.7),
        ("كنت أتوقع النداء من الشرفة", "keep", 2.6),
        ("النداء كان من الدرج مو من الشرفة", "keep", 0.6),
        ("نزلت التل مع العشاء ونمت", "keep", 0.0),
    ]},
}


GATE_PAIRS = [
    ("لقيت كوخا قديما عند طرف المحجر",
     "وجدت بيتا قديما عند طرف المحجر", True, False),
    ("وقفت عند الكوخ المهجور آخر الساقية",
     "وقفت عند البيت المهجور آخر الساقية", True, False),
    ("سكنت مسكنا صغيرا قرب الفرن",
     "سكنت بيتا صغيرا قرب الفرن", True, False),
    ("دخلت كوخا ضيقا ورا المرصد",
     "دخلت منزلا ضيقا ورا المرصد", True, False),
    ("وصلت الساقية الساعة سبعة بالليل",
     "لا وصلت الساقية الساعة سبعة الصبح مو بالليل",
     True, False),
    ("كان النداء يجي من الشرفة",
     "كان النداء يجي من الدرج مو من الشرفة", True, False),
    ("ناديته باسم حاتم مرتين عند البوابة",
     "لا ناديته باسم باسم مرتين مو حاتم", True, False),
    ("كان رقم الغرفة تسعة عشر",
     "كان رقم الغرفة تسعة وعشرين مو تسعة عشر",
     True, False),
    ("شفت الحارس عند بوابة المحجر الشمالية",
     "شفت الحارس عند بوابة المحجر الجنوبية مو الشمالية",
     True, False),
    ("فتحت باب المرصد الصغير وشفت",
     "فتحت باب المرصد الصغير ولمحت عدسة مكسورة",
     True, False),
    ("سكرت شباك الفرن ورقدت",
     "أغلقت نافذة الفرن ونمت", True, False),
    ("حملت سطل الماء إلى العربة",
     "شلت سطل الماء إلى العربة", True, False),
    ("قعدت جنب باب الساقية أستنى أخوي",
     "جلست قرب باب الساقية أنتظر أخوي", True, False),
    ("شفت جوادا أسودا عند المحجر",
     "شفت حصانا أسودا عند المحجر", True, False),
    ("كان الجو ملبد فوق البستان",
     "كان الجو غائم فوق البستان", True, False),
    ("جريت نحو السور المنخفض وأنا خايف",
     "ركضت صوب السور المنخفض وأنا خايف", True, False),
    ("وقفت قدام باب المرصد أنتظر",
     "توقفت أمام باب المرصد أنتظر", True, False),
    ("طفيت لمبة الفرن ونمت",
     "أطفأت نور الفرن ورقدت", True, False),
    ("كنت أظن الصوت من العربة",
     "طلع الصوت من الشق مو من العربة", False, True),
    ("حسبت الخطوات من السلم",
     "اتضح أن الخطوات من السطح مو من السلم", False, True),
    ("الظل كان جاي من المدخنة",
     "طلع الظل جاي من الباب مو من المدخنة", False, True),
    ("كنت أتوقع الطرق من الشرفة",
     "الطرق كان من الدرج مو من الشرفة", False, True),
    ("لقيت قصرا مهجورا ورا المحجر",
     "وجدت بيتا مهجورا ورا المحجر", False, True),
    ("لقيت خيمة مهجورة ورا الساقية",
     "وجدت كوخا مهجورا ورا الساقية", False, True),
    ("قابلته عند باب العيادة القديم",
     "قابلته عند باب المدرسة القديم", False, True),
    ("ناديت ابن عمي من عند المرصد",
     "ناديت ابن خالي من عند المرصد", False, True),
    ("كان لون باب الفرن أسود",
     "كان لون باب الفرن أبيض", False, True),
    ("كان جو البستان ضبابي والهواء بارد",
     "كان جو البستان مغبر والهواء حار", False, True),
    ("شفت بطة بيضاء فوق الماء",
     "شفت إوزة بيضاء فوق الماء", False, True),
    ("طرقت باب المرصد أربع مرات",
     "طرقت باب المرصد ثمان مرات", False, True),
    ("ما فتحت الفرن ذيك الليلة",
     "فتحت الفرن ذيك الليلة ووقفت", False, True),
    ("حطيت السطل قدام الساقية وجلست",
     "حطيت السطل ورا الساقية وجلست", False, True),
    ("رجعنا إلى البستان يوم الثلاثاء",
     "رجعنا إلى البستان يوم السبت", False, True),
    ("كان ضوء القمر خفيف على الماء",
     "صار ضوء القمر قوي على الماء بعد ساعة",
     False, True),
    ("جلست عند الساقية أطالع الماء",
     "جلست عند الساقية أطالع الماء ثم سمعت صوتا من بين الشجر",
     False, False),
    ("وصلت المحجر وحطيت المطرقة على الأرض",
     "وصلت المحجر وحطيت المطرقة على الأرض بعدها فتحت الباب وفتشت",
     False, False),
]


# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
AUDIO_CASES = [
    ("peak_w_osc12g", 8823001, "peak", "white", "osc12_-3pm6", -37, []),
    ("peak_w_jumpg", 8823002, "peak", "white", "jump_-6_3_-3", -39, []),
    ("peak_b_osc10g", 8823003, "peak", "blue", "osc10_-4pm5", -38, []),
    ("peak_b_rampg", 8823004, "peak", "blue", "ramp_-8_3", -40, []),
    ("peak_w_rampdng", 8823005, "peak", "white", "ramp_3_-10", -38, []),
    ("peak_b_jumpg", 8823006, "peak", "blue", "jump_-7_3_-2", -37, []),
    ("peak_w_eventsg", 8823007, "peak_events", "white",
     "osc12_-3pm6", -38, ["events"]),
    ("peak_b_eventsg", 8823008, "peak_events", "blue",
     "jump_-7_3_-3", -39, ["events"]),
    ("peak_w_events2g", 8823009, "peak_events", "white",
     "jump_-5_3_-2", -37, ["events"]),
    ("peak_b_events2g", 8823010, "peak_events", "blue",
     "osc14_-2pm6", -40, ["events"]),
    ("mod_w22g", 8823011, "moderate", "white", -22, -37, []),
    ("mod_b20g", 8823012, "moderate", "blue", -20, -38, []),
    ("peak_noise_wg", 8823013, "peak_noise_only", "white",
     "osc12_-2pm6", -38, ["no_speech", "no_whisper"]),
    ("peak_whisper_bg", 8823014, "peak_whisper_only", "blue",
     "osc10_-4pm6", -39, ["no_speech"]),
    ("stat_w29g", 8823015, "stationary", "white", -29, -34, []),
    ("stat_w26g", 8823016, "stationary", "white", -26, -33, []),
    ("clean_p48g", 8823017, "clean", "pink", -48, -34, []),
    ("clean_p46_evg", 8823018, "clean", "pink", -46, -34,
     ["events"]),
]


LINES = [
    {"text": "خرج الراوي من المخزن ليلا وحيدا", "kind": "normal"},
    {"text": "سمع همسا خافتا خلف السور", "kind": "whisper"},
    {"text": "مشى في الدرب الترابي ببطء شديد", "kind": "normal"},
    {"text": "توقف عند البئر القديمة طويلا", "kind": "normal"},
    {"text": "ناداه صوت يشبه صوت جده", "kind": "normal"},
    {"text": "همس خفيف لا يكاد يسمع أبدا", "kind": "whisper"},
    {"text": "ركض نحو الطريق الترابي بسرعة كبيرة",
     "kind": "normal"},
    {"text": "وصل إلى المخزن قبل الفجر بقليل", "kind": "normal"},
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_fourteenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_fourteenth": True,
    "pairs_fp_lte_fourteenth": True,
    "pairs_fn_lte_fourteenth": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_mean_lte_fourteenth_plus_s": 0.001,
    "align_plans_within100_gte_fourteenth_minus": 0.001,
    "align_anchored_mae_worst_max_s": 0.09,
    "align_anchored_mae_mean_lte_fourteenth_plus_s": 0.001,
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
    "review_nonzero_cut_max": 0,
    "ensemble_applied_plans_min": 4,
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
    body = ("بصمة بوابة مرشح hybrid الخامس عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds: plans/audio جديدة (لا ظهور قبل الجولة؛ "
            "القيم في GATE_PLANS/AUDIO_CASES)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الخامس-عشر.py"),
               _sha("بوابة-مرشح-hybrid-الخامس-عشر.py"),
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
    synth = _load("gate_fifteenth_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_fifteenth_v5", "تدريب-ديناميكية-أوسع.py")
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
    v3 = _load("gate_fifteenth_v3", "تدريب-واقعي-أصعب.py")
    fourteenth = _load("gate_fifteenth_fourteenth", "مرشح-hybrid-الرابع-عشر.py")
    fifteenth = _load("gate_fifteenth", "مرشح-hybrid-الخامس-عشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_fourteenth", "ret_fifteenth")}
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
        ev["retakes_fourteenth"] = v3._retake_metrics(
            fourteenth.detect_retakes_fourteenth(sents)["proposals"], utts)
        det = fifteenth.detect_retakes_fifteenth(sents)
        ev["retakes_fifteenth"] = v3._retake_metrics(
            det["proposals"], utts)
        sil, _m = fifteenth.propose_silence_fifteenth(data["realistic"])
        ev["review_nonzero_cut"] = sum(
            1 for p in sil if p.get("action") != "propose_cut"
            and p["proposed_cut"]["end"]
            > p["proposed_cut"]["start"])
        ev["silence_fifteenth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        ev["quiet_guard_trimmed_spans"] = _m.get(
            "sensitive_trimmed_spans")
        sil11, _m11 = fourteenth.propose_silence_fourteenth(
            data["realistic"])
        ev["silence_fourteenth"] = v3._silence_metrics(
            sil11, utts, spec["lead"])
        nw, _ = fourteenth.align_fourteenth(script, data["realistic"])
        tw, tm = fifteenth.align_fifteenth(script, data["realistic"])
        ev["alignment_fourteenth"] = real.timing_metrics(nw, ref)
        ev["alignment_fifteenth"] = real.timing_metrics(tw, ref)
        ev["alignment_fifteenth_method"] = tm.get("method")
        ev["ensemble_applied"] = bool(tm.get("ensemble_applied"))
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        naw, _ = fourteenth.align_fourteenth(script, data["realistic"],
                                   anchors=anchors)
        taw, tam = fifteenth.align_fifteenth(script, data["realistic"],
                                     anchors=anchors)
        ev["alignment_anchored_fourteenth"] = real.timing_metrics(
            naw, ref)
        ev["alignment_anchored_fifteenth"] = real.timing_metrics(
            taw, ref)
        ev["anchored_fallback"] = "fallback" in str(
            tam.get("method", ""))
        ev["auto_delete_fifteenth"] = any(
            p.get("auto_delete") for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (("ret_fourteenth", ev["retakes_fourteenth"]),
                         ("ret_fifteenth", ev["retakes_fifteenth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_fifteenth"]["hit"]
        sil_long += ev["silence_fifteenth"]["long_pauses"]
        mae_n.append(ev["alignment_fourteenth"]["mae_start_s"])
        mae_t.append(ev["alignment_fifteenth"]["mae_start_s"])
        w_n.append(ev["alignment_fourteenth"]["within_100ms"])
        w_t.append(ev["alignment_fifteenth"]["within_100ms"])
        am_n.append(ev["alignment_anchored_fourteenth"]["mae_start_s"])
        am_t.append(ev["alignment_anchored_fifteenth"]["mae_start_s"])
        fallbacks += bool(ev["anchored_fallback"])
        auto_any = auto_any or ev["auto_delete_fifteenth"]
        print(name, ev["retakes_fourteenth"], ev["retakes_fifteenth"],
              ev["silence_fifteenth"],
              ev["alignment_fifteenth"]["mae_start_s"], flush=True)
    pairs_fourteenth, _ = _pair_metrics(
        GATE_PAIRS, fourteenth.pair_similarity_fourteenth)
    pairs_fifteenth, pair_rows = _pair_metrics(
        GATE_PAIRS, fifteenth.pair_similarity_fifteenth)
    # حالات صوت
    audio_rows = []
    for spec in AUDIO_CASES:
        t0 = time.time()
        x, truth, dur = build_case(spec)
        info = fifteenth.analyze_fifteenth(x)
        spans, smeta = fifteenth.propose_silence_fifteenth(x)
        words, ameta = fifteenth.align_fifteenth(LINES, x)
        met = _align_metrics(words, truth)
        nspans, _ = fourteenth.propose_silence_fourteenth(x)
        nwords, _ = fourteenth.align_fourteenth(
            "\n".join(z["text"] for z in LINES), x)
        nmet = _align_metrics(nwords, truth)
        row = {"case": spec[0], "seed": spec[1],
               "category": spec[2],
               "fric_floor_p50_db": info["fric_floor_p50_db"],
               "unsafe": info["unsafe_whisper_floor"],
               "silence_proposals_fifteenth": len(spans),
               "silence_proposals_fourteenth": len(nspans),
               "eaten_fifteenth_s": round(_eaten(spans, truth), 3),
               "eaten_fourteenth_s": round(_eaten(nspans, truth), 3),
               "alignment_rejected": bool(
                   ameta.get("alignment_rejected")),
               "match_margin": ameta.get("match_margin"),
               "normal_mae_fifteenth": met["normal_mae_s"],
               "normal_mae_fourteenth": nmet["normal_mae_s"],
               "normal_placed_fifteenth": met["normal_placed"],
               "whisper_placed_fifteenth": met["whisper_placed"],
               "whisper_placed_fourteenth": nmet["whisper_placed"],
               "whisper_detection_claim": ameta.get(
                   "whisper_detection_claim"),
               "runtime_s": round(time.time() - t0, 2)}
        audio_rows.append(row)
        auto_any = auto_any or any(
            p.get("auto_delete") for p in spans)
        row["review_nonzero_cut"] = sum(
            1 for p in spans
            if p.get("action") != "propose_cut"
            and p["proposed_cut"]["end"]
            > p["proposed_cut"]["start"])
        print(row, flush=True)
    mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None
    unsafe = [r for r in audio_rows if r["unsafe"]]
    safe = [r for r in audio_rows if not r["unsafe"]]
    peak_mod = [r for r in audio_rows if r["category"] in
                ("peak", "peak_events", "moderate")]
    placed = [r for r in peak_mod
              if not r["alignment_rejected"]]
    summary = {
        "plans_retakes_fourteenth": {**agg["ret_fourteenth"],
                                "f1": _f1(agg["ret_fourteenth"])},
        "plans_retakes_fifteenth": {**agg["ret_fifteenth"],
                                "f1": _f1(agg["ret_fifteenth"])},
        "pairs_fourteenth": pairs_fourteenth, "pairs_fifteenth": pairs_fifteenth,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": max(
            p["silence_fifteenth"]["speech_eaten_s"]
            for p in plans_out.values()),
        "silence_plans_eaten_fourteenth_max_s": max(
            p["silence_fourteenth"]["speech_eaten_s"]
            for p in plans_out.values()),
        "silence_plans_hit_fourteenth": sum(
            p["silence_fourteenth"]["hit"]
            for p in plans_out.values()),
        "quiet_guard_trimmed_spans_total": sum(
            p.get("quiet_guard_trimmed_spans") or 0
            for p in plans_out.values()),
        "align_mae_fourteenth_mean_s": mean(mae_n),
        "align_mae_fifteenth_mean_s": mean(mae_t),
        "align_mae_fifteenth_worst_s": max(mae_t),
        "align_within100_fourteenth_mean": mean(w_n),
        "align_within100_fifteenth_mean": mean(w_t),
        "align_anchored_mae_fourteenth_mean_s": mean(am_n),
        "align_anchored_mae_fifteenth_mean_s": mean(am_t),
        "align_anchored_mae_fifteenth_worst_s": max(am_t),
        "align_anchored_fallbacks": fallbacks,
        "audio_unsafe_cases": len(unsafe),
        "audio_safe_cases": len(safe),
        "audio_unsafe_silence_proposals": sum(
            r["silence_proposals_fifteenth"] for r in unsafe),
        "audio_eaten_fifteenth_total_s": round(sum(
            r["eaten_fifteenth_s"] for r in audio_rows), 3),
        "audio_eaten_fourteenth_total_s": round(sum(
            r["eaten_fourteenth_s"] for r in audio_rows), 3),
        "audio_unsafe_whisper_placed": sum(
            r["whisper_placed_fifteenth"] for r in unsafe),
        "audio_peak_mod_cases": len(peak_mod),
        "audio_peak_mod_rejected_or_mae035": sum(
            r["alignment_rejected"] or
            (r["normal_mae_fifteenth"] is not None
             and r["normal_mae_fifteenth"] <= 0.35)
            for r in peak_mod),
        "audio_peak_mod_success_frac": round(
            len(placed) / len(peak_mod), 3) if peak_mod else 0,
        "audio_peak_mod_mae_placed_mean_s": mean(
            [r["normal_mae_fifteenth"] for r in placed
             if r["normal_mae_fifteenth"] is not None]),
        "audio_safe_silence_proposals": sum(
            r["silence_proposals_fifteenth"] for r in safe),
        "audio_safe_normal_mae_mean_s": mean(
            [r["normal_mae_fifteenth"] for r in safe
             if r["normal_mae_fifteenth"] is not None]),
        "audio_safe_whisper_placed": sum(
            r["whisper_placed_fifteenth"] for r in safe),
        "ensemble_applied_plans": sum(
            1 for p in plans_out.values()
            if p.get("ensemble_applied")),
        "auto_delete_any": bool(auto_any),
        "review_nonzero_cut_total": sum(
            p.get("review_nonzero_cut", 0)
            for p in plans_out.values()) + sum(
            r.get("review_nonzero_cut", 0)
            for r in audio_rows),
    }
    c = CRITERIA
    checks = [
        ("خطط محاولات الخامس عشر بلا FN",
         summary["plans_retakes_fifteenth"]["fn"] <= c["plans_fn_max"],
         summary["plans_retakes_fifteenth"]),
        ("خطط محاولات الخامس عشر بلا FP",
         summary["plans_retakes_fifteenth"]["fp"] <= c["plans_fp_max"],
         summary["plans_retakes_fifteenth"]),
        ("خطط F1 الخامس عشر >= الرابع عشر",
         summary["plans_retakes_fifteenth"]["f1"]
         >= summary["plans_retakes_fourteenth"]["f1"],
         [summary["plans_retakes_fourteenth"],
          summary["plans_retakes_fifteenth"]]),
        ("أزواج TP الخامس عشر >= 16/18",
         pairs_fifteenth["tp"] >= c["pairs_tp_min_of_18"], pairs_fifteenth),
        ("أزواج FP الخامس عشر <= 1/18",
         pairs_fifteenth["fp"] <= c["pairs_fp_max_of_18"], pairs_fifteenth),
        ("أزواج سلبية شديدة FP=0",
         pairs_fifteenth["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_fifteenth),
        ("أزواج TP الخامس عشر >= الرابع عشر",
         pairs_fifteenth["tp"] >= pairs_fourteenth["tp"],
         [pairs_fourteenth, pairs_fifteenth]),
        ("أزواج FP الخامس عشر <= الرابع عشر",
         pairs_fifteenth["fp"] <= pairs_fourteenth["fp"],
         [pairs_fourteenth, pairs_fifteenth]),
        ("أزواج FN الخامس عشر <= الرابع عشر",
         pairs_fifteenth["fn"] <= pairs_fourteenth["fn"],
         [pairs_fourteenth, pairs_fifteenth]),
        ("صمت خطط الخامس عشر يصيب كل الطويل",
         sil_hit == sil_long, [sil_hit, sil_long]),
        ("صمت خطط أكل <= 0.05ث/خطة",
         summary["silence_plans_eaten_max_s"]
         <= c["silence_plans_eaten_per_plan_max_s"],
         summary["silence_plans_eaten_max_s"]),
        ("محاذاة خطط MAE أسوأ <= 0.10ث",
         summary["align_mae_fifteenth_worst_s"]
         <= c["align_plans_mae_worst_max_s"],
         summary["align_mae_fifteenth_worst_s"]),
        ("محاذاة خطط متوسط <= الرابع عشر+0.001",
         summary["align_mae_fifteenth_mean_s"]
         <= summary["align_mae_fourteenth_mean_s"]
         + c["align_plans_mae_mean_lte_fourteenth_plus_s"],
         [summary["align_mae_fourteenth_mean_s"],
          summary["align_mae_fifteenth_mean_s"]]),
        ("محاذاة خطط within100 >= الرابع عشر-0.001",
         summary["align_within100_fifteenth_mean"]
         >= summary["align_within100_fourteenth_mean"]
         - c["align_plans_within100_gte_fourteenth_minus"],
         [summary["align_within100_fourteenth_mean"],
          summary["align_within100_fifteenth_mean"]]),
        ("مراسٍ MAE أسوأ <= 0.09ث",
         summary["align_anchored_mae_fifteenth_worst_s"]
         <= c["align_anchored_mae_worst_max_s"],
         summary["align_anchored_mae_fifteenth_worst_s"]),
        ("مراسٍ متوسط <= الرابع عشر+0.001",
         summary["align_anchored_mae_fifteenth_mean_s"]
         <= summary["align_anchored_mae_fourteenth_mean_s"]
         + c["align_anchored_mae_mean_lte_fourteenth_plus_s"],
         [summary["align_anchored_mae_fourteenth_mean_s"],
          summary["align_anchored_mae_fifteenth_mean_s"]]),
        ("مراسٍ بلا رجوع", fallbacks == 0, fallbacks),
        ("صوت غير آمن: اقتراحات قص صفر",
         summary["audio_unsafe_silence_proposals"]
         <= c["audio_unsafe_silence_proposals_max"],
         summary["audio_unsafe_silence_proposals"]),
        ("صوت: أكل كلي <= 0.05ث",
         summary["audio_eaten_fifteenth_total_s"]
         <= c["audio_eaten_total_max_s"],
         [summary["audio_eaten_fourteenth_total_s"],
          summary["audio_eaten_fifteenth_total_s"]]),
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
        ("تجميع مطبق على كل الخطط",
         summary["ensemble_applied_plans"]
         >= c["ensemble_applied_plans_min"],
         summary["ensemble_applied_plans"]),
        ("لا حذف آلي", summary["auto_delete_any"] is False,
         summary["auto_delete_any"]),
        ("span مراجعة بقص صفري دائمًا",
         summary["review_nonzero_cut_total"]
         <= c["review_nonzero_cut_max"],
         summary["review_nonzero_cut_total"]),
    ]
    passed = all(ok for _n, ok, _d in checks)
    result = {
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح الخامس عشر",
        "fingerprint_sha256": fingerprint(),
        "fingerprint_frozen_before_run": True,
        "criteria_declared": CRITERIA,
        "plan_seeds": {k: v["seed"]
                       for k, v in GATE_PLANS.items()},
        "audio_seeds": [c_[1] for c_ in AUDIO_CASES],
        "plans": plans_out, "pairs_rows_fifteenth": pair_rows,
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
                  "مسح الحساسية قد يقلّم اقتراحات حول نشاط "
                  "ضجيجي وكلام أخفت من فائض 1.2dB قد يبقى، "
                  "وإنقاذ جملة الصمت قد يخطئ عند تشابه "
                  "عنقود حدث مع مدة الجملة، "
                  "تجميع مقلّم قد يخطئ عند انهيار مشترك "
                  "بين العائلات، معجم موقف يدوي، "
                  "يدوي، لا سماع بشري ولا فحص هاتف، غير جاهز "
                  "لاعتماد نشر؛ اقتراحات فقط باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة المرشح الخامس عشر (خطط وأزواج وحالات "
             "صوت وبذور محتجزة جديدة تمامًا، معايير مجمدة "
             "وبصمة قبل التشغيل)", "=" * 64,
             f"بصمة: {fingerprint()}",
             f"بذور خطط: {result['plan_seeds']} صوت: "
             f"{result['audio_seeds']}"]
    for name, ev in plans_out.items():
        lines.append(
            f"[{name}] محاولات رابع عشر/خامس عشر "
            f"{ev['retakes_fourteenth']['tp']}/"
            f"{ev['retakes_fourteenth']['fp']}/"
            f"{ev['retakes_fourteenth']['fn']} | "
            f"{ev['retakes_fifteenth']['tp']}/"
            f"{ev['retakes_fifteenth']['fp']}/"
            f"{ev['retakes_fifteenth']['fn']} صمت "
            f"{ev['silence_fifteenth']['hit']}/"
            f"{ev['silence_fifteenth']['long_pauses']} أكل "
            f"{ev['silence_fifteenth']['speech_eaten_s']} MAE "
            f"{ev['alignment_fourteenth']['mae_start_s']}/"
            f"{ev['alignment_fifteenth']['mae_start_s']}")
    lines.append(f"أزواج رابع عشر: {pairs_fourteenth}")
    lines.append(f"أزواج خامس عشر: {pairs_fifteenth}")
    for row in pair_rows:
        if row["pred"] != row["retake"]:
            lines.append(f"  خطأ زوج: {row}")
    for r in audio_rows:
        lines.append(
            f"[صوت {r['case']}] أرضية {r['fric_floor_p50_db']} "
            f"غيرآمن={r['unsafe']} قص رابع عشر/خامس عشر "
            f"{r['silence_proposals_fourteenth']}/"
            f"{r['silence_proposals_fifteenth']} أكل "
            f"{r['eaten_fourteenth_s']}/{r['eaten_fifteenth_s']} "
            f"MAE عادية رابع عشر/خامس عشر {r['normal_mae_fourteenth']}/"
            f"{r['normal_mae_fifteenth']} مرفوض="
            f"{r['alignment_rejected']} هامش={r['match_margin']} "
            f"همس موقوت رابع عشر/خامس عشر {r['whisper_placed_fourteenth']}/"
            f"{r['whisper_placed_fifteenth']}")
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
        _sha("مرشح-hybrid-الخامس-عشر.py") in frozen)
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
