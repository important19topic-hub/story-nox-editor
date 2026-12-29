#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الرابع-والعشرون.py — محتجزة جديدة
تمامًا لمرشح الرابع والعشرين (امتناع خانة مكان
باتفاق جنس عن بُعد فوق الثالث والعشرين). الخطط الأربع والأزواج
الـ36 والتسلسلات الخمس كُتبت لهذه البوابة فقط، بلا
تقاطع جمل مع بوابات سابقة ولا مع أمثلة المرشح
المكشوفة، ولم تُشغَّل عليها أي نسخة من المرشح قبل
تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 48291011 و48291127 و48291243
و48291361 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-الرابع-والعشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: الثالث والعشرون مقابل الرابع
والعشرين. قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى
لو نجح (بيانات مركبة)؛ الدمج --opt-in صريح فقط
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الرابع-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الرابع-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-الرابع-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "مرصد-التلال": {"seed": 48291011, "lead": 1.3, "plan": [
        ("دخلت مرصد التلال قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت مرصد التلال قبل المغرب وسمعت صفير هواء",
         "keep", 0.6),
        ("وقفت عند سور المرصد", "keep", 3.0),
        ("شفت ذئب رمادي واقف عند سور المرصد", "keep", 0.6),
        ("شفت ضبع رمادي واقف عند سور المرصد", "keep", 0.7),
        ("رجعت لمعملي في آخر الحي متصدع", "keep", 0.6),
        ("رجعت لمكتبتي في آخر الحي متصدعة", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والمنظار بيدي",
         "keep_stumble", 2.9),
        ("كان معي راشد عند سور المرصد",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند سور المرصد", "keep", 0.7),
        ("كنت أظن الصفير من التلسكوب", "keep", 0.6),
        ("طلع الصفير من السور مو من التلسكوب", "keep", 2.7),
        ("حملت حقيبة الخرائط إلى المرصد",
         "propose_cut_retake", 0.6),
        ("شلت حقيبة الخرائط إلى المرصد", "keep", 0.0)]},
    "منجم-الملح": {"seed": 48291127, "lead": 1.4, "plan": [
        ("نزلت منجم الملح قبل الفجر ولمحت",
         "propose_cut_retake", 0.7),
        ("نزلت منجم الملح قبل الفجر ولمحت بلورات لامعة",
         "keep", 0.6),
        ("جلست جنب مدخل المنجم", "keep", 3.1),
        ("لمحت بومة رمادية جالسة جنب مدخل المنجم",
         "keep", 0.6),
        ("لمحت غراب أسود جالس جنب مدخل المنجم",
         "keep", 0.7),
        ("مررت بمخزن ورا المنجم متشقق", "keep", 0.6),
        ("مررت بورشة ورا المنجم متشققة", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والعربة بيدي",
         "keep_stumble", 2.9),
        ("وصلت المنجم الساعة أربع بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت المنجم الساعة أربع الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الوميض من البلورات", "keep", 0.6),
        ("اتضح أن الوميض من المدخل مو من البلورات",
         "keep", 2.6),
        ("وقفت أطالع بلورات الملح", "keep", 0.6),
        ("سكرت باب المنجم ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة المنجم ونمت", "keep", 0.0)]},
    "سوق-النحاسين": {"seed": 48291243, "lead": 1.25, "plan": [
        ("دخلت سوق النحاسين قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت سوق النحاسين قبل الظهر وسمعت طرق مطارق",
         "keep", 0.6),
        ("وقفت عند دكان النحاس", "keep", 3.2),
        ("شفت سنجاب صغير واقف عند دكان النحاس", "keep", 0.6),
        ("شفت قنفذ صغير واقف عند دكان النحاس", "keep", 0.7),
        ("سكنت بقبوي في آخر البيت متصدع", "keep", 0.6),
        ("سكنت بغرفتي في آخر البيت متصدعة", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والمطرقة بيدي",
         "keep_stumble", 2.9),
        ("ناديته باسم راشد مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم ماجد مرتين مو راشد", "keep", 0.7),
        ("حسبت الطرق من الدكاكين", "keep", 0.6),
        ("اتضح أن الطرق من الحداد مو من الدكاكين",
         "keep", 2.7),
        ("مشيت بين دكاكين السوق", "keep", 0.6),
        ("لقيت كوخ صغير ورا السوق",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا السوق", "keep", 0.0)]},
    "قبو-الأرشيف": {"seed": 48291361, "lead": 1.35, "plan": [
        ("نزلت قبو الأرشيف بعد العشاء وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت قبو الأرشيف بعد العشاء وسمعت حفيف ورق",
         "keep", 0.6),
        ("وقفت عند رف الأرشيف", "keep", 3.0),
        ("سمعت صوت أوراق عند رف الأرشيف", "keep", 0.6),
        ("شفت سنجاب صغير واقف عند رف الأرشيف", "keep", 0.7),
        ("وصلت لميناء في آخر الشاطئ متآكل", "keep", 0.6),
        ("وصلت لسفينة في آخر الشاطئ متآكلة", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والمصباح بيدي",
         "keep_stumble", 2.9),
        ("كان معي راشد عند رف الأرشيف",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند رف الأرشيف", "keep", 0.7),
        ("كنت أظن الحفيف من الرفوف", "keep", 0.6),
        ("طلع الحفيف من الباب مو من الرفوف", "keep", 2.6),
        ("طفيت لمبة القبو ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور القبو ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("كان معي راشد عند سور المرصد",
     "كان معي ماجد عند سور المرصد", True, False),
    ("ناديته باسم راشد عند المنجم",
     "لا ناديته باسم ماجد مو راشد", True, False),
    ("سمعت صوت بطة عند سور المرصد",
     "لا سمعت صوت بجعة عند سور المرصد مو بطة",
     True, False),
    ("دخلت مرصد التلال بعد المغرب وسمعت",
     "دخلت مرصد التلال بعد المغرب وسمعت صفير هواء",
     True, False),
    ("لقيت كوخ صغير ورا السوق",
     "وجدت بيت صغير ورا السوق", True, False),
    ("وصلت المنجم الساعة أربع بالليل",
     "لا وصلت المنجم الساعة أربع الصبح مو بالليل",
     True, False),
    ("كان عدد الرفوف اثنا عشر",
     "كان عدد الرفوف واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب المنجم ورقدت",
     "أغلقت بوابة المنجم ونمت", True, False),
    ("حملت حقيبة الخرائط إلى المرصد",
     "شلت حقيبة الخرائط إلى المرصد", True, False),
    ("قعدت جنب سور المرصد أستنى أخوي",
     "جلست قرب سور المرصد أنتظر أخوي", True, False),
    ("شفت ذئب رمادي عند مدخل المنجم",
     "لمحت ذئب رمادي عند مدخل المنجم", True, False),
    ("سمعت صوتا غريبا ورا باب القبو",
     "سمعت صوتا عجيبا ورا باب القبو", True, False),
    ("وقفت عند سور المرصد أطالع التلال",
     "وقفت عند سور المرصد أنظر التلال", True, False),
    ("علقت مصباح قديم فوق باب المنجم",
     "علقت فانوس قديم فوق باب المنجم", True, False),
    ("طفيت لمبة القبو ونمت",
     "أطفأت نور القبو ورقدت", True, False),
    ("مشيت بسرعة نحو سور المرصد",
     "مشيت بهدوء نحو سور المرصد", True, False),
    ("رجعت لبيت في آخر الحي متصدع",
     "رجعت لدار في آخر الحي متصدعة", True, False),
    ("دخلت معمل شفت فيه رجل طويل",
     "دخلت مكتبة شفت فيها رجل طويلة", True, False),
    ("رجعت لمعملي في آخر الحي متصدع",
     "رجعت لمكتبتي في آخر الحي متصدعة", False, True),
    ("مررت بمخزن ورا المنجم متشقق",
     "مررت بورشة ورا المنجم متشققة", False, True),
    ("سكنت بقبوي في آخر البيت متصدع",
     "سكنت بغرفتي في آخر البيت متصدعة", False, True),
    ("وصلت لميناء في آخر الشاطئ متآكل",
     "وصلت لسفينة في آخر الشاطئ متآكلة", False, True),
    ("دخلت المعمل في آخر الحي المتصدع",
     "دخلت المكتبة في آخر الحي المتصدعة", False, True),
    ("وقفت عند باب معمل في الحي متصدع",
     "وقفت عند باب مكتبة في الحي متصدعة", False, True),
    ("رجعت لمكتبتي في آخر الحي متصدعة",
     "رجعت لمعملي في آخر الحي متصدع", False, True),
    ("مررت بمخزن كبير ورا السوق متشقق",
     "مررت بورشة كبيرة ورا السوق متشققة", False, True),
    ("نزلت لقبو تحت السوق متصدع بالليل",
     "نزلت لغرفة تحت السوق متصدعة بالليل", False, True),
    ("مشيت لمرصد فوق التل متشقق",
     "مشيت لمنارة فوق التل متشققة", False, True),
    ("وقفت عند معمل جنب السوق متصدع",
     "وقفت عند مكتبة جنب السوق متصدعة", False, True),
    ("رحت إلى مخزني ورا السوق متشقق",
     "رحت إلى ورشتي ورا السوق متشققة", False, True),
    ("وقفت عند سور المرصد",
     "شفت أرنب صغير واقف عند سور المرصد", False, True),
    ("جلست جنب مدخل المنجم",
     "لمحت بومة رمادية جالسة جنب مدخل المنجم",
     False, True),
    ("لقيت سنجاب صغير عند دكان النحاس",
     "لقيت قنفذ صغير عند دكان النحاس", False, True),
    ("شفت ذئب رمادي عند مدخل المنجم",
     "شفت ضبع رمادي عند مدخل المنجم", False, True),
    ("ناديت ابن عمي من عند المرصد",
     "ناديت ابن خالي من عند المرصد", False, True),
    ("كنت أظنها بطة عند المنجم",
     "طلعت بجعة عند المنجم مو بطة", False, True),
]

GATE_SEQUENCES = [
    ("خانة-مفصولة-تبقى", [
        (0.0, 2.0, "رجعت لمعملي في آخر الحي متصدع"),
        (2.5, 4.5, "رجعت لمكتبتي في آخر الحي متصدعة")],
     False),
    ("خانة-مكدسة-تبقى", [
        (0.0, 2.0, "مررت بمخزن كبير ورا السوق متشقق"),
        (2.5, 4.5, "مررت بورشة كبيرة ورا السوق متشققة")],
     False),
    ("حشو-إدراكي-يبقى", [
        (0.0, 2.0, "وقفت عند سور المرصد"),
        (5.0, 7.0, "شفت أرنب صغير واقف عند سور المرصد"),
        (7.6, 9.6, "شفت ثعلب صغير واقف عند سور المرصد")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي راشد عند رف الأرشيف"),
        (2.5, 3.0, "لا لحظة مو ماجد"),
        (3.5, 5.5, "كان معي ماجد عند رف الأرشيف")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت مرصد التلال بعد المغرب وسمعت"),
        (2.5, 4.5,
         "دخلت مرصد التلال بعد المغرب وسمعت صفير هواء")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_third": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_third": True,
    "pairs_fp_lte_twenty_third": True,
    "pairs_fn_lte_twenty_third": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twenty_third": True,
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
    body = ("بصمة بوابة مرشح hybrid الرابع والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الرابع-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-الرابع-والعشرون.py"),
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
    v3 = _load("gate24_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate24_twenty_third",
                "مرشح-hybrid-الثالث-والعشرون.py")
    cand = _load("gate24_twenty_fourth",
                 "مرشح-hybrid-الرابع-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_third", "ret_twenty_fourth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae24 = [], []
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
        ev["retakes_twenty_third"] = v3._retake_metrics(
            prev.detect_retakes_twenty_third(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_fourth(sents)
        ev["retakes_twenty_fourth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_fourth_demoted"] = \
            det["twenty_fourth_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_fourth(
            data["realistic"])
        ev["silence_twenty_fourth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_third(
            script, data["realistic"])
        w24, _ = cand.align_twenty_fourth(
            script, data["realistic"])
        ev["alignment_twenty_third"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_fourth"] = real.timing_metrics(
            w24, ref)
        ev["auto_delete_twenty_fourth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_third", ev["retakes_twenty_third"]),
                ("ret_twenty_fourth", ev["retakes_twenty_fourth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_fourth"]["hit"]
        sil_long += ev["silence_twenty_fourth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_fourth"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twenty_third"]["mae_start_s"])
        mae24.append(ev["alignment_twenty_fourth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_fourth"]
        print(name, ev["retakes_twenty_third"],
              ev["retakes_twenty_fourth"],
              ev["silence_twenty_fourth"],
              ev["alignment_twenty_fourth"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_third)
    pairs24, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_fourth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_fourth(sents)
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
        "plans_retakes_twenty_third": agg["ret_twenty_third"],
        "plans_retakes_twenty_fourth": agg["ret_twenty_fourth"],
        "pairs_twenty_third": pairs_prev,
        "pairs_twenty_fourth": pairs24,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_third": mae_prev,
        "align_mae_twenty_fourth": mae24,
        "align_mae_twenty_fourth_worst_s": max(mae24),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات رابع وعشرون بلا FN",
         agg["ret_twenty_fourth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_fourth"]),
        ("خطط محاولات رابع وعشرون بلا FP",
         agg["ret_twenty_fourth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_fourth"]),
        ("خطط F1 رابع وعشرون >= ثالث وعشرون",
         agg["ret_twenty_fourth"]["f1"] >= agg["ret_twenty_third"]["f1"],
         [agg["ret_twenty_third"], agg["ret_twenty_fourth"]]),
        ("أزواج TP رابع وعشرون >= 16/18",
         pairs24["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs24),
        ("أزواج FP رابع وعشرون <= 1/18",
         pairs24["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs24),
        ("أزواج سلبية شديدة FP=0",
         pairs24["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs24),
        ("أزواج TP رابع وعشرون >= ثالث وعشرون",
         pairs24["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs24]),
        ("أزواج FP رابع وعشرون <= ثالث وعشرون",
         pairs24["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs24]),
        ("أزواج FN رابع وعشرون <= ثالث وعشرون",
         pairs24["fn"] <= pairs_prev["fn"],
         [pairs_prev, pairs24]),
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
         max(mae24)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae24)),
        ("محاذاة رابع وعشرون = ثالث وعشرون حرفيًا (تفويض)",
         mae24 == mae_prev, [mae_prev, mae24]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid الرابع والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات ثالث وعشرون/رابع وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twenty_third"],
                ev["retakes_twenty_fourth"],
                ev["twenty_fourth_demoted"],
                ev["silence_twenty_fourth"],
                ev["alignment_twenty_fourth"]["mae_start_s"]))
    lines += ["أزواج ثالث وعشرون: %s" % pairs_prev,
              "أزواج رابع وعشرون: %s" % pairs24]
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
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، صفة لا تنقلب "
        "بالة أو فصل أطول من 6 أو جمع مفصول قد يمر FP، "
        "حال بصفة متفقة واسم علم ملتصق FN مراجعة لا قص، لا "
        "سماع/مشاهدة بشرية ولا فحص هاتف، غير جاهز لاعتماد "
        "نشر؛ اقتراحات فقط باعتماد بشري "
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
        cand = _load("gate24_test",
                     "مرشح-hybrid-الرابع-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
