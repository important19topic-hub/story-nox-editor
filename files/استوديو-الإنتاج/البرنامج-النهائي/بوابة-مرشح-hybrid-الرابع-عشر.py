#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الرابع-عشر.py — بوابة محتجزة جديدة تمامًا
للمرشح الرابع عشر (إكمال فئة السكن العام كوخ/بيت/منزل/
دار/مسكن فوق الثالث عشر دون مس كشف «مو X» القصصي ولا
حراس قرابة/لون/طقس/مكان مميز، وصمت/محاذاة مفوّضة).
الخطط الأربع والأزواج الـ36 وحالات الصوت الـ18 والبذور
الجديدة كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات
سابقة ولا مع بيانات ضبط المرشح (بوابة الثالث عشر
المكشوفة FN كوخ/بيت)، والبذور غير مستخدمة قط (متحقق بالبحث في
ملفات المشروع قبل الكتابة)، ولم تُشغَّل عليها أي نسخة
من المرشح قبل تثبيت هذا الملف وبصمته.
المعايير CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256
للخطط+الأزواج+الحالات+المعايير وبصمتا المرشح والبوابة
تُحفظ في بصمة-بوابة-مرشح-hybrid-الرابع-عشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة. المقارنة على نفس الخام الموسوم:
الثالث عشر مقابل الرابع عشر (محاولات خطط وأزواج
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الرابع-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الرابع-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-الرابع-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "بئر-القرية": {"seed": 31415926, "lead": 1.3, "plan": [
        ("دخلت حوش البئر قبل الفجر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت حوش البئر قبل الفجر ولمحت دلوا مقلوبا",
         "keep", 0.6),
        ("مشيت حول السور أطالع الحجارة", "keep", 3.0),
        ("لقيت كوخا مهجورا ورا البئر",
         "propose_cut_retake", 0.6),
        ("وجدت بيتا مهجورا ورا البئر", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والدلو بيدي",
         "keep_stumble", 2.8),
        ("وصلت البئر الساعة حدعش بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت البئر الساعة حدعش الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أظن الصوت من الدلو", "keep", 0.6),
        ("طلع الصوت من البئر مو من الدلو", "keep", 2.7),
        ("كان هواء الحوش بارد والسماء صافية", "keep", 0.5),
        ("رجعت الدرب على مهلي ونمت", "keep", 0.0),
    ]},
    "مخزن-التمر": {"seed": 31415937, "lead": 1.4, "plan": [
        ("فتحت باب مخزن التمر وسمعت",
         "propose_cut_retake", 0.7),
        ("فتحت باب مخزن التمر وسمعت حفيف الأكياس",
         "keep", 0.6),
        ("مشيت بين الأكياس أشم ريحة التمر", "keep", 3.1),
        ("كان معي راشد عند باب المخزن الخلفي",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند باب المخزن الخلفي", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والتمر بيدي",
         "keep_stumble", 2.9),
        ("كان الصوت يجي من السقف",
         "propose_cut_retake", 0.8),
        ("كان الصوت يجي من الأرضية مو من السقف",
         "keep", 0.6),
        ("كان ضوء المصباح خفيف على الأكياس", "keep", 0.5),
        ("صار ضوء المصباح قوي على الأكياس بعد ساعة",
         "keep", 2.6),
        ("شفت قطة سوداء فوق الأكياس", "keep", 0.5),
        ("شفت كلبا أسود فوق الأكياس", "keep", 0.0),
    ]},
    "صومعة-القمح": {"seed": 31415953, "lead": 1.25, "plan": [
        ("طلعت سلم الصومعة بعد العصر وشفت",
         "propose_cut_retake", 0.7),
        ("طلعت سلم الصومعة بعد العصر ولمحت غبارا كثيفا",
         "keep", 0.6),
        ("وقفت عند الشباك أطالع الحقول", "keep", 3.2),
        ("ناديته باسم فهد أربع مرات",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم سعد أربع مرات مو فهد", "keep", 0.7),
        ("سكت مكاني سكت مكاني والجرس بيدي",
         "keep_stumble", 2.8),
        ("سكنت كوخا صغيرا قرب الصومعة",
         "propose_cut_retake", 0.8),
        ("سكنت بيتا صغيرا قرب الصومعة", "keep", 0.6),
        ("الخطوات كانت جاية من الدرج", "keep", 0.6),
        ("طلع الخطوات جاية من السطح مو من الدرج",
         "keep", 2.7),
        ("كان لون باب الصومعة رمادي عند المدخل",
         "keep", 0.5),
        ("وصلت الحقل قبل ما يطلع النور", "keep", 0.0),
    ]},
    "ورشة-الحدادة": {"seed": 31415971, "lead": 1.35, "plan": [
        ("دخلت ورشة الحدادة قبل المغرب وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت ورشة الحدادة قبل المغرب ولمحت سندانا كبيرا",
         "keep", 0.6),
        ("مشيت بين الأدوات أشم ريحة الفحم", "keep", 3.0),
        ("كان رقم الطلب سبعة عشر",
         "propose_cut_retake", 0.6),
        ("كان رقم الطلب سبعة وعشرين مو سبعة عشر",
         "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والحديد بيدي",
         "keep_stumble", 2.9),
        ("حطيت المطرقة جنب السندان وقعدت",
         "propose_cut_retake", 0.6),
        ("ثواني أتذكر", "keep_interjection", 0.5),
        ("وضعت المطرقة قرب السندان وجلست", "keep", 0.7),
        ("كنت أتوقع الطرق من المدخنة", "keep", 2.6),
        ("الطرق كان من الباب الخلفي مو من المدخنة",
         "keep", 0.6),
        ("رجعت المنزل مع العشاء", "keep", 0.0),
    ]},
}


GATE_PAIRS = [
    ("لقيت كوخا قديما عند طرف القرية",
     "وجدت بيتا قديما عند طرف القرية", True, False),
    ("وقفت عند الكوخ المهجور آخر الليل",
     "وقفت عند البيت المهجور آخر الليل", True, False),
    ("سكنت مسكنا صغيرا قرب المزرعة",
     "سكنت بيتا صغيرا قرب المزرعة", True, False),
    ("دخلت كوخا ضيقا ورا السور",
     "دخلت منزلا ضيقا ورا السور", True, False),
    ("وصلت المخزن الساعة ثمانية بالليل",
     "لا وصلت المخزن الساعة ثمانية الصبح مو بالليل",
     True, False),
    ("كان النداء يجي من السطح",
     "كان النداء يجي من الحوش مو من السطح", True, False),
    ("ناديته باسم راشد مرتين عند المدخل",
     "لا ناديته باسم ماجد مرتين مو راشد", True, False),
    ("كان رقم الصندوق تسعة عشر",
     "كان رقم الصندوق تسعة وعشرين مو تسعة عشر",
     True, False),
    ("شفت الحارس عند بوابة المخزن الشرقية",
     "شفت الحارس عند بوابة المخزن الغربية مو الشرقية",
     True, False),
    ("فتحت باب الصومعة الصغيرة وشفت",
     "فتحت باب الصومعة الصغيرة ولمحت سلما حديديا",
     True, False),
    ("سكرت شباك المطبخ ورقدت",
     "أغلقت نافذة المطبخ ونمت", True, False),
    ("حملت كيس التمر إلى العربة",
     "شلت كيس التمر إلى العربة", True, False),
    ("قعدت جنب باب المخزن أستنى أخوي",
     "جلست قرب باب المخزن أنتظر أخوي", True, False),
    ("شفت جوادا أبيضا عند البئر",
     "شفت حصانا أبيضا عند البئر", True, False),
    ("كان الجو ملبد فوق الحقول",
     "كان الجو غائم فوق الحقول", True, False),
    ("جريت نحو السور العالي وأنا خايف",
     "ركضت صوب السور العالي وأنا خايف", True, False),
    ("وقفت قدام باب الصومعة أنتظر",
     "توقفت أمام باب الصومعة أنتظر", True, False),
    ("طفيت لمبة المخزن ونمت",
     "أطفأت نور المخزن ورقدت", True, False),
    ("كنت أظن الصوت من الدلو",
     "طلع الصوت من البئر مو من الدلو", False, True),
    ("حسبت الخطوات من الدرج",
     "اتضح أن الخطوات من السطح مو من الدرج", False, True),
    ("الظل كان جاي من المدخنة",
     "طلع الظل جاي من الباب مو من المدخنة", False, True),
    ("كنت أتوقع الطرق من السقف",
     "الطرق كان من الأرضية مو من السقف", False, True),
    ("لقيت قصرا مهجورا ورا البئر",
     "وجدت بيتا مهجورا ورا البئر", False, True),
    ("لقيت خيمة مهجورة ورا البئر",
     "وجدت كوخا مهجورا ورا البئر", False, True),
    ("قابلته عند باب المستشفى القديم",
     "قابلته عند باب المدرسة القديم", False, True),
    ("ناديت ابن عمي من عند المخزن",
     "ناديت ابن خالي من عند المخزن", False, True),
    ("كان لون باب المخزن بني",
     "كان لون باب المخزن رمادي", False, True),
    ("كان جو الحقول ضبابي والهواء بارد",
     "كان جو الحقول مغبر والهواء حار", False, True),
    ("شفت قطة سوداء فوق الأكياس",
     "شفت كلبا أسود فوق الأكياس", False, True),
    ("طرقت باب المخزن ثلاث مرات",
     "طرقت باب المخزن سبع مرات", False, True),
    ("ما فتحت المخزن ذيك الليلة",
     "فتحت المخزن ذيك الليلة ووقفت", False, True),
    ("حطيت الكيس قدام المخزن وجلست",
     "حطيت الكيس ورا المخزن وجلست", False, True),
    ("رجعنا إلى المزرعة يوم الاثنين",
     "رجعنا إلى المزرعة يوم الخميس", False, True),
    ("كان ضوء المصباح خفيف على الأكياس",
     "صار ضوء المصباح قوي على الأكياس بعد ساعة",
     False, True),
    ("جلست عند البئر أطالع الماء",
     "جلست عند البئر أطالع الماء ثم سمعت صوتا من بين النخيل",
     False, False),
    ("وصلت المخزن وحطيت الكيس على الأرض",
     "وصلت المخزن وحطيت الكيس على الأرض بعدها فتحت الباب وفتشت",
     False, False),
]


# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
AUDIO_CASES = [
    ("peak_w_osc12f", 7714001, "peak", "white", "osc12_-3pm6", -37, []),
    ("peak_w_jumpf", 7714002, "peak", "white", "jump_-6_3_-3", -39, []),
    ("peak_b_osc10f", 7714003, "peak", "blue", "osc10_-4pm5", -38, []),
    ("peak_b_rampf", 7714004, "peak", "blue", "ramp_-8_3", -40, []),
    ("peak_w_rampdnf", 7714005, "peak", "white", "ramp_3_-10", -38, []),
    ("peak_b_jumpf", 7714006, "peak", "blue", "jump_-7_3_-2", -37, []),
    ("peak_w_eventsf", 7714007, "peak_events", "white",
     "osc12_-3pm6", -38, ["events"]),
    ("peak_b_eventsf", 7714008, "peak_events", "blue",
     "jump_-7_3_-3", -39, ["events"]),
    ("peak_w_events2f", 7714009, "peak_events", "white",
     "jump_-5_3_-2", -37, ["events"]),
    ("peak_b_events2f", 7714010, "peak_events", "blue",
     "osc14_-2pm6", -40, ["events"]),
    ("mod_w22f", 7714011, "moderate", "white", -22, -37, []),
    ("mod_b20f", 7714012, "moderate", "blue", -20, -38, []),
    ("peak_noise_wf", 7714013, "peak_noise_only", "white",
     "osc12_-2pm6", -38, ["no_speech", "no_whisper"]),
    ("peak_whisper_bf", 7714014, "peak_whisper_only", "blue",
     "osc10_-4pm6", -39, ["no_speech"]),
    ("stat_w29f", 7714015, "stationary", "white", -29, -34, []),
    ("stat_w26f", 7714016, "stationary", "white", -26, -33, []),
    ("clean_p48f", 7714017, "clean", "pink", -48, -34, []),
    ("clean_p46_evf", 7714018, "clean", "pink", -46, -34,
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
    "plans_f1_gte_thirteenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_thirteenth": True,
    "pairs_fp_lte_thirteenth": True,
    "pairs_fn_lte_thirteenth": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_mean_lte_thirteenth_plus_s": 0.001,
    "align_plans_within100_gte_thirteenth_minus": 0.001,
    "align_anchored_mae_worst_max_s": 0.09,
    "align_anchored_mae_mean_lte_thirteenth_plus_s": 0.001,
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
    body = ("بصمة بوابة مرشح hybrid الرابع عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds: plans/audio جديدة (لا ظهور قبل الجولة؛ "
            "القيم في GATE_PLANS/AUDIO_CASES)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الرابع-عشر.py"),
               _sha("بوابة-مرشح-hybrid-الرابع-عشر.py"),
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
    synth = _load("gate_fourteenth_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_fourteenth_v5", "تدريب-ديناميكية-أوسع.py")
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
    v3 = _load("gate_fourteenth_v3", "تدريب-واقعي-أصعب.py")
    thirteenth = _load("gate_fourteenth_thirteenth", "مرشح-hybrid-الثالث-عشر.py")
    fourteenth = _load("gate_fourteenth", "مرشح-hybrid-الرابع-عشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_thirteenth", "ret_fourteenth")}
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
        ev["retakes_thirteenth"] = v3._retake_metrics(
            thirteenth.detect_retakes_thirteenth(sents)["proposals"], utts)
        det = fourteenth.detect_retakes_fourteenth(sents)
        ev["retakes_fourteenth"] = v3._retake_metrics(
            det["proposals"], utts)
        sil, _m = fourteenth.propose_silence_fourteenth(data["realistic"])
        ev["review_nonzero_cut"] = sum(
            1 for p in sil if p.get("action") != "propose_cut"
            and p["proposed_cut"]["end"]
            > p["proposed_cut"]["start"])
        ev["silence_fourteenth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        ev["quiet_guard_trimmed_spans"] = _m.get(
            "sensitive_trimmed_spans")
        sil11, _m11 = thirteenth.propose_silence_thirteenth(
            data["realistic"])
        ev["silence_thirteenth"] = v3._silence_metrics(
            sil11, utts, spec["lead"])
        nw, _ = thirteenth.align_thirteenth(script, data["realistic"])
        tw, tm = fourteenth.align_fourteenth(script, data["realistic"])
        ev["alignment_thirteenth"] = real.timing_metrics(nw, ref)
        ev["alignment_fourteenth"] = real.timing_metrics(tw, ref)
        ev["alignment_fourteenth_method"] = tm.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        naw, _ = thirteenth.align_thirteenth(script, data["realistic"],
                                   anchors=anchors)
        taw, tam = fourteenth.align_fourteenth(script, data["realistic"],
                                     anchors=anchors)
        ev["alignment_anchored_thirteenth"] = real.timing_metrics(
            naw, ref)
        ev["alignment_anchored_fourteenth"] = real.timing_metrics(
            taw, ref)
        ev["anchored_fallback"] = "fallback" in str(
            tam.get("method", ""))
        ev["auto_delete_fourteenth"] = any(
            p.get("auto_delete") for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (("ret_thirteenth", ev["retakes_thirteenth"]),
                         ("ret_fourteenth", ev["retakes_fourteenth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_fourteenth"]["hit"]
        sil_long += ev["silence_fourteenth"]["long_pauses"]
        mae_n.append(ev["alignment_thirteenth"]["mae_start_s"])
        mae_t.append(ev["alignment_fourteenth"]["mae_start_s"])
        w_n.append(ev["alignment_thirteenth"]["within_100ms"])
        w_t.append(ev["alignment_fourteenth"]["within_100ms"])
        am_n.append(ev["alignment_anchored_thirteenth"]["mae_start_s"])
        am_t.append(ev["alignment_anchored_fourteenth"]["mae_start_s"])
        fallbacks += bool(ev["anchored_fallback"])
        auto_any = auto_any or ev["auto_delete_fourteenth"]
        print(name, ev["retakes_thirteenth"], ev["retakes_fourteenth"],
              ev["silence_fourteenth"],
              ev["alignment_fourteenth"]["mae_start_s"], flush=True)
    pairs_thirteenth, _ = _pair_metrics(
        GATE_PAIRS, thirteenth.pair_similarity_thirteenth)
    pairs_fourteenth, pair_rows = _pair_metrics(
        GATE_PAIRS, fourteenth.pair_similarity_fourteenth)
    # حالات صوت
    audio_rows = []
    for spec in AUDIO_CASES:
        t0 = time.time()
        x, truth, dur = build_case(spec)
        info = fourteenth.analyze_fourteenth(x)
        spans, smeta = fourteenth.propose_silence_fourteenth(x)
        words, ameta = fourteenth.align_fourteenth(LINES, x)
        met = _align_metrics(words, truth)
        nspans, _ = thirteenth.propose_silence_thirteenth(x)
        nwords, _ = thirteenth.align_thirteenth(
            "\n".join(z["text"] for z in LINES), x)
        nmet = _align_metrics(nwords, truth)
        row = {"case": spec[0], "seed": spec[1],
               "category": spec[2],
               "fric_floor_p50_db": info["fric_floor_p50_db"],
               "unsafe": info["unsafe_whisper_floor"],
               "silence_proposals_fourteenth": len(spans),
               "silence_proposals_thirteenth": len(nspans),
               "eaten_fourteenth_s": round(_eaten(spans, truth), 3),
               "eaten_thirteenth_s": round(_eaten(nspans, truth), 3),
               "alignment_rejected": bool(
                   ameta.get("alignment_rejected")),
               "match_margin": ameta.get("match_margin"),
               "normal_mae_fourteenth": met["normal_mae_s"],
               "normal_mae_thirteenth": nmet["normal_mae_s"],
               "normal_placed_fourteenth": met["normal_placed"],
               "whisper_placed_fourteenth": met["whisper_placed"],
               "whisper_placed_thirteenth": nmet["whisper_placed"],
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
        "plans_retakes_thirteenth": {**agg["ret_thirteenth"],
                                "f1": _f1(agg["ret_thirteenth"])},
        "plans_retakes_fourteenth": {**agg["ret_fourteenth"],
                                "f1": _f1(agg["ret_fourteenth"])},
        "pairs_thirteenth": pairs_thirteenth, "pairs_fourteenth": pairs_fourteenth,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": max(
            p["silence_fourteenth"]["speech_eaten_s"]
            for p in plans_out.values()),
        "silence_plans_eaten_thirteenth_max_s": max(
            p["silence_thirteenth"]["speech_eaten_s"]
            for p in plans_out.values()),
        "silence_plans_hit_thirteenth": sum(
            p["silence_thirteenth"]["hit"]
            for p in plans_out.values()),
        "quiet_guard_trimmed_spans_total": sum(
            p.get("quiet_guard_trimmed_spans") or 0
            for p in plans_out.values()),
        "align_mae_thirteenth_mean_s": mean(mae_n),
        "align_mae_fourteenth_mean_s": mean(mae_t),
        "align_mae_fourteenth_worst_s": max(mae_t),
        "align_within100_thirteenth_mean": mean(w_n),
        "align_within100_fourteenth_mean": mean(w_t),
        "align_anchored_mae_thirteenth_mean_s": mean(am_n),
        "align_anchored_mae_fourteenth_mean_s": mean(am_t),
        "align_anchored_mae_fourteenth_worst_s": max(am_t),
        "align_anchored_fallbacks": fallbacks,
        "audio_unsafe_cases": len(unsafe),
        "audio_safe_cases": len(safe),
        "audio_unsafe_silence_proposals": sum(
            r["silence_proposals_fourteenth"] for r in unsafe),
        "audio_eaten_fourteenth_total_s": round(sum(
            r["eaten_fourteenth_s"] for r in audio_rows), 3),
        "audio_eaten_thirteenth_total_s": round(sum(
            r["eaten_thirteenth_s"] for r in audio_rows), 3),
        "audio_unsafe_whisper_placed": sum(
            r["whisper_placed_fourteenth"] for r in unsafe),
        "audio_peak_mod_cases": len(peak_mod),
        "audio_peak_mod_rejected_or_mae035": sum(
            r["alignment_rejected"] or
            (r["normal_mae_fourteenth"] is not None
             and r["normal_mae_fourteenth"] <= 0.35)
            for r in peak_mod),
        "audio_peak_mod_success_frac": round(
            len(placed) / len(peak_mod), 3) if peak_mod else 0,
        "audio_peak_mod_mae_placed_mean_s": mean(
            [r["normal_mae_fourteenth"] for r in placed
             if r["normal_mae_fourteenth"] is not None]),
        "audio_safe_silence_proposals": sum(
            r["silence_proposals_fourteenth"] for r in safe),
        "audio_safe_normal_mae_mean_s": mean(
            [r["normal_mae_fourteenth"] for r in safe
             if r["normal_mae_fourteenth"] is not None]),
        "audio_safe_whisper_placed": sum(
            r["whisper_placed_fourteenth"] for r in safe),
        "auto_delete_any": bool(auto_any),
        "review_nonzero_cut_total": sum(
            p.get("review_nonzero_cut", 0)
            for p in plans_out.values()) + sum(
            r.get("review_nonzero_cut", 0)
            for r in audio_rows),
    }
    c = CRITERIA
    checks = [
        ("خطط محاولات الرابع عشر بلا FN",
         summary["plans_retakes_fourteenth"]["fn"] <= c["plans_fn_max"],
         summary["plans_retakes_fourteenth"]),
        ("خطط محاولات الرابع عشر بلا FP",
         summary["plans_retakes_fourteenth"]["fp"] <= c["plans_fp_max"],
         summary["plans_retakes_fourteenth"]),
        ("خطط F1 الرابع عشر >= الثالث عشر",
         summary["plans_retakes_fourteenth"]["f1"]
         >= summary["plans_retakes_thirteenth"]["f1"],
         [summary["plans_retakes_thirteenth"],
          summary["plans_retakes_fourteenth"]]),
        ("أزواج TP الرابع عشر >= 16/18",
         pairs_fourteenth["tp"] >= c["pairs_tp_min_of_18"], pairs_fourteenth),
        ("أزواج FP الرابع عشر <= 1/18",
         pairs_fourteenth["fp"] <= c["pairs_fp_max_of_18"], pairs_fourteenth),
        ("أزواج سلبية شديدة FP=0",
         pairs_fourteenth["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_fourteenth),
        ("أزواج TP الرابع عشر >= الثالث عشر",
         pairs_fourteenth["tp"] >= pairs_thirteenth["tp"],
         [pairs_thirteenth, pairs_fourteenth]),
        ("أزواج FP الرابع عشر <= الثالث عشر",
         pairs_fourteenth["fp"] <= pairs_thirteenth["fp"],
         [pairs_thirteenth, pairs_fourteenth]),
        ("أزواج FN الرابع عشر <= الثالث عشر",
         pairs_fourteenth["fn"] <= pairs_thirteenth["fn"],
         [pairs_thirteenth, pairs_fourteenth]),
        ("صمت خطط الرابع عشر يصيب كل الطويل",
         sil_hit == sil_long, [sil_hit, sil_long]),
        ("صمت خطط أكل <= 0.05ث/خطة",
         summary["silence_plans_eaten_max_s"]
         <= c["silence_plans_eaten_per_plan_max_s"],
         summary["silence_plans_eaten_max_s"]),
        ("محاذاة خطط MAE أسوأ <= 0.10ث",
         summary["align_mae_fourteenth_worst_s"]
         <= c["align_plans_mae_worst_max_s"],
         summary["align_mae_fourteenth_worst_s"]),
        ("محاذاة خطط متوسط <= الثالث عشر+0.001",
         summary["align_mae_fourteenth_mean_s"]
         <= summary["align_mae_thirteenth_mean_s"]
         + c["align_plans_mae_mean_lte_thirteenth_plus_s"],
         [summary["align_mae_thirteenth_mean_s"],
          summary["align_mae_fourteenth_mean_s"]]),
        ("محاذاة خطط within100 >= الثالث عشر-0.001",
         summary["align_within100_fourteenth_mean"]
         >= summary["align_within100_thirteenth_mean"]
         - c["align_plans_within100_gte_thirteenth_minus"],
         [summary["align_within100_thirteenth_mean"],
          summary["align_within100_fourteenth_mean"]]),
        ("مراسٍ MAE أسوأ <= 0.09ث",
         summary["align_anchored_mae_fourteenth_worst_s"]
         <= c["align_anchored_mae_worst_max_s"],
         summary["align_anchored_mae_fourteenth_worst_s"]),
        ("مراسٍ متوسط <= الثالث عشر+0.001",
         summary["align_anchored_mae_fourteenth_mean_s"]
         <= summary["align_anchored_mae_thirteenth_mean_s"]
         + c["align_anchored_mae_mean_lte_thirteenth_plus_s"],
         [summary["align_anchored_mae_thirteenth_mean_s"],
          summary["align_anchored_mae_fourteenth_mean_s"]]),
        ("مراسٍ بلا رجوع", fallbacks == 0, fallbacks),
        ("صوت غير آمن: اقتراحات قص صفر",
         summary["audio_unsafe_silence_proposals"]
         <= c["audio_unsafe_silence_proposals_max"],
         summary["audio_unsafe_silence_proposals"]),
        ("صوت: أكل كلي <= 0.05ث",
         summary["audio_eaten_fourteenth_total_s"]
         <= c["audio_eaten_total_max_s"],
         [summary["audio_eaten_thirteenth_total_s"],
          summary["audio_eaten_fourteenth_total_s"]]),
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
        ("span مراجعة بقص صفري دائمًا",
         summary["review_nonzero_cut_total"]
         <= c["review_nonzero_cut_max"],
         summary["review_nonzero_cut_total"]),
    ]
    passed = all(ok for _n, ok, _d in checks)
    result = {
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح الرابع عشر",
        "fingerprint_sha256": fingerprint(),
        "fingerprint_frozen_before_run": True,
        "criteria_declared": CRITERIA,
        "plan_seeds": {k: v["seed"]
                       for k, v in GATE_PLANS.items()},
        "audio_seeds": [c_[1] for c_ in AUDIO_CASES],
        "plans": plans_out, "pairs_rows_fourteenth": pair_rows,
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
                  "معجم موقف يدوي، "
                  "يدوي، لا سماع بشري ولا فحص هاتف، غير جاهز "
                  "لاعتماد نشر؛ اقتراحات فقط باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة المرشح الرابع عشر (خطط وأزواج وحالات "
             "صوت وبذور محتجزة جديدة تمامًا، معايير مجمدة "
             "وبصمة قبل التشغيل)", "=" * 64,
             f"بصمة: {fingerprint()}",
             f"بذور خطط: {result['plan_seeds']} صوت: "
             f"{result['audio_seeds']}"]
    for name, ev in plans_out.items():
        lines.append(
            f"[{name}] محاولات ثالث عشر/ثالث عشر "
            f"{ev['retakes_thirteenth']['tp']}/"
            f"{ev['retakes_thirteenth']['fp']}/"
            f"{ev['retakes_thirteenth']['fn']} | "
            f"{ev['retakes_fourteenth']['tp']}/"
            f"{ev['retakes_fourteenth']['fp']}/"
            f"{ev['retakes_fourteenth']['fn']} صمت "
            f"{ev['silence_fourteenth']['hit']}/"
            f"{ev['silence_fourteenth']['long_pauses']} أكل "
            f"{ev['silence_fourteenth']['speech_eaten_s']} MAE "
            f"{ev['alignment_thirteenth']['mae_start_s']}/"
            f"{ev['alignment_fourteenth']['mae_start_s']}")
    lines.append(f"أزواج ثالث عشر: {pairs_thirteenth}")
    lines.append(f"أزواج ثالث عشر: {pairs_fourteenth}")
    for row in pair_rows:
        if row["pred"] != row["retake"]:
            lines.append(f"  خطأ زوج: {row}")
    for r in audio_rows:
        lines.append(
            f"[صوت {r['case']}] أرضية {r['fric_floor_p50_db']} "
            f"غيرآمن={r['unsafe']} قص ثالث عشر/ثالث عشر "
            f"{r['silence_proposals_thirteenth']}/"
            f"{r['silence_proposals_fourteenth']} أكل "
            f"{r['eaten_thirteenth_s']}/{r['eaten_fourteenth_s']} "
            f"MAE عادية ثالث عشر/ثالث عشر {r['normal_mae_thirteenth']}/"
            f"{r['normal_mae_fourteenth']} مرفوض="
            f"{r['alignment_rejected']} هامش={r['match_margin']} "
            f"همس موقوت ثالث عشر/ثالث عشر {r['whisper_placed_thirteenth']}/"
            f"{r['whisper_placed_fourteenth']}")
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
        _sha("مرشح-hybrid-الرابع-عشر.py") in frozen)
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
