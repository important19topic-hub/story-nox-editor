#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الثالث-والعشرون.py — محتجزة جديدة
تمامًا لمرشح الثالث والعشرين (امتناع خانة مكان
باتفاق جنس صرفي فوق الثاني والعشرين). الخطط الأربع والأزواج
الـ36 والتسلسلات الخمس كُتبت لهذه البوابة فقط، بلا
تقاطع جمل مع بوابات سابقة ولا مع أمثلة المرشح
المكشوفة، ولم تُشغَّل عليها أي نسخة من المرشح قبل
تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 97123011 و97123127 و97123243
و97123361 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-الثالث-والعشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: الثاني والعشرون مقابل الثالث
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الثالث-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الثالث-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-الثالث-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "ميناء-الضباب": {"seed": 97123011, "lead": 1.3, "plan": [
        ("دخلت ميناء الضباب قبل العشاء وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت ميناء الضباب قبل العشاء ولمحت قوارب مربوطة",
         "keep", 0.6),
        ("وقفت عند رصيف الميناء", "keep", 3.0),
        ("شفت سنجاب صغير واقف عند رصيف الميناء", "keep", 0.6),
        ("شفت قنفذ صغير واقف عند رصيف الميناء", "keep", 0.7),
        ("رجعت لمخزني المتصدع", "keep", 0.6),
        ("رجعت لورشتي المتصدعة", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والكشاف بيدي",
         "keep_stumble", 2.8),
        ("كان معي سالم عند رصيف الميناء",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو طارق", "keep_interjection", 0.5),
        ("كان معي طارق عند رصيف الميناء", "keep", 0.7),
        ("كنت أظن الصفير من القوارب", "keep", 0.6),
        ("طلع الصفير من الرصيف مو من القوارب", "keep", 2.7),
        ("حملت صندوق الحبال إلى القارب",
         "propose_cut_retake", 0.6),
        ("شلت صندوق الحبال إلى القارب", "keep", 0.0)]},
    "قلعة-الرمال": {"seed": 97123127, "lead": 1.4, "plan": [
        ("صعدت قلعة الرمال بعد المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت قلعة الرمال بعد المغرب وسمعت صفير ريح",
         "keep", 0.6),
        ("جلست جنب سور القلعة", "keep", 3.1),
        ("لمحت بومة رمادية جالسة جنب سور القلعة",
         "keep", 0.6),
        ("لمحت غراب أسود جالس جنب سور القلعة",
         "keep", 0.7),
        ("مررت بالمخازن القديمة", "keep", 0.6),
        ("مررت بالورش القديمة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمصباح بيدي",
         "keep_stumble", 2.9),
        ("وصلت القلعة الساعة ثلاث بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت القلعة الساعة ثلاث الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الصفير من الأبراج", "keep", 0.6),
        ("الصفير كان من السور مو من الأبراج", "keep", 2.6),
        ("سكرت باب القلعة ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة القلعة ونمت", "keep", 0.0)]},
    "محجر-الحجر": {"seed": 97123243, "lead": 1.25, "plan": [
        ("نزلت محجر الحجر قبل الفجر وشفت",
         "propose_cut_retake", 0.7),
        ("نزلت محجر الحجر قبل الفجر ولمحت صخورا مكسرة",
         "keep", 0.6),
        ("وقفت عند حافة المحجر", "keep", 3.2),
        ("شفت ذئب رمادي واقف عند حافة المحجر", "keep", 0.6),
        ("شفت ضبع رمادي واقف عند حافة المحجر", "keep", 0.7),
        ("سكنت ببرجي المتشقق", "keep", 0.6),
        ("سكنت بمنارتي المتشققة", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والحقيبة بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم سالم مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم طارق مرتين مو سالم", "keep", 0.7),
        ("حسبت الوميض من الصخور", "keep", 0.6),
        ("اتضح أن الوميض من الحافة مو من الصخور",
         "keep", 2.7),
        ("لقيت كوخ صغير ورا المحجر",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا المحجر", "keep", 0.0)]},
    "بستان-الليمون": {"seed": 97123361, "lead": 1.35, "plan": [
        ("دخلت بستان الليمون قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت بستان الليمون قبل الظهر وسمعت حفيف أوراق",
         "keep", 0.6),
        ("وقفت عند سور البستان", "keep", 3.0),
        ("سمعت صوت حجارة عند سور البستان", "keep", 0.6),
        ("شفت سنجاب صغير واقف عند سور البستان", "keep", 0.7),
        ("وصلت لميناء متآكل", "keep", 0.6),
        ("وصلت لسفينة متآكلة", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والكشاف بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند سور البستان",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو طارق", "keep_interjection", 0.5),
        ("كان معي طارق عند سور البستان", "keep", 0.7),
        ("كنت أظن الحفيف من الأشجار", "keep", 0.6),
        ("طلع الحفيف من السور مو من الأشجار", "keep", 2.6),
        ("طفيت لمبة البستان ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور البستان ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("كان معي سالم عند رصيف الميناء",
     "كان معي طارق عند رصيف الميناء", True, False),
    ("ناديته باسم سالم عند القلعة",
     "لا ناديته باسم طارق مو سالم", True, False),
    ("سمعت صوت بطة عند رصيف الميناء",
     "لا سمعت صوت بجعة عند رصيف الميناء مو بطة",
     True, False),
    ("دخلت ميناء الضباب بعد العشاء وشفت",
     "دخلت ميناء الضباب بعد العشاء ولمحت قوارب مربوطة",
     True, False),
    ("لقيت كوخ صغير ورا المحجر",
     "وجدت بيت صغير ورا المحجر", True, False),
    ("وصلت القلعة الساعة ثلاث بالليل",
     "لا وصلت القلعة الساعة ثلاث الصبح مو بالليل",
     True, False),
    ("كان عدد الأعمدة اثنا عشر",
     "كان عدد الأعمدة واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب القلعة ورقدت",
     "أغلقت بوابة القلعة ونمت", True, False),
    ("حملت صندوق الحبال إلى القارب",
     "شلت صندوق الحبال إلى القارب", True, False),
    ("قعدت جنب سور البستان أستنى أخوي",
     "جلست قرب سور البستان أنتظر أخوي", True, False),
    ("شفت ذئب رمادي عند حافة المحجر",
     "لمحت ذئب رمادي عند حافة المحجر", True, False),
    ("سمعت صوتا غريبا ورا باب القلعة",
     "سمعت صوتا عجيبا ورا باب القلعة", True, False),
    ("وقفت عند رصيف الميناء أطالع الماء",
     "وقفت عند رصيف الميناء أنظر الماء", True, False),
    ("علقت مصباح قديم فوق باب المحجر",
     "علقت فانوس قديم فوق باب المحجر", True, False),
    ("طفيت لمبة البستان ونمت",
     "أطفأت نور البستان ورقدت", True, False),
    ("مشيت بسرعة نحو رصيف الميناء",
     "مشيت بهدوء نحو رصيف الميناء", True, False),
    ("رجعت لبيت متصدع",
     "رجعت لدار متصدعة", True, False),
    ("مررت بالبيوت القديمة",
     "مررت بالمنازل القديمة", True, False),
    ("رجعت لمخزني المتصدع",
     "رجعت لورشتي المتصدعة", False, True),
    ("مررت بالمخازن القديمة",
     "مررت بالورش القديمة", False, True),
    ("سكنت ببرجي المتشقق",
     "سكنت بمنارتي المتشققة", False, True),
    ("وصلت لميناء متآكل",
     "وصلت لسفينة متآكلة", False, True),
    ("دخلت المخازن القديمة",
     "دخلت الورش القديمة", False, True),
    ("رحت إلى مخزني المتصدع",
     "رحت إلى ورشتي المتصدعة", False, True),
    ("وقفت عند باب مخزن متصدع",
     "وقفت عند باب ورشة متصدعة", False, True),
    ("رجعت لمخزني المتصدع",
     "رجعت لورشتي المتصدعة مرة", False, True),
    ("وصلت لورشة متهالكة",
     "وصلت لمخزن متهالك", False, True),
    ("دخلت الميناء المتآكل",
     "دخلت السفينة المتآكلة", False, True),
    ("نمت ببرجي المتشقق",
     "نمت بمنارتي المتشققة", False, True),
    ("مشيت لمحجر متشقق",
     "مشيت لقلعة متشققة", False, True),
    ("وقفت عند رصيف الميناء",
     "شفت أرنب صغير واقف عند رصيف الميناء", False, True),
    ("جلست جنب سور القلعة",
     "لمحت بومة رمادية جالسة جنب سور القلعة",
     False, True),
    ("لقيت سنجاب صغير عند سور البستان",
     "لقيت قنفذ صغير عند سور البستان", False, True),
    ("شفت ذئب رمادي عند حافة المحجر",
     "شفت ضبع رمادي عند حافة المحجر", False, True),
    ("ناديت ابن عمي من عند الميناء",
     "ناديت ابن خالي من عند الميناء", False, True),
    ("كنت أظنها بطة عند القلعة",
     "طلعت بجعة عند القلعة مو بطة", False, True),
]

GATE_SEQUENCES = [
    ("خانة-صرفية-تبقى", [
        (0.0, 2.0, "رجعت لمخزني المتصدع"),
        (2.5, 4.5, "رجعت لورشتي المتصدعة")],
     False),
    ("خانة-جمع-تبقى", [
        (0.0, 2.0, "مررت بالمخازن القديمة"),
        (2.5, 4.5, "مررت بالورش القديمة")],
     False),
    ("حشو-إدراكي-يبقى", [
        (0.0, 2.0, "وقفت عند رصيف الميناء"),
        (5.0, 7.0, "شفت أرنب صغير واقف عند رصيف الميناء"),
        (7.6, 9.6, "شفت ثعلب صغير واقف عند رصيف الميناء")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي سالم عند سور البستان"),
        (2.5, 3.0, "لا لحظة مو طارق"),
        (3.5, 5.5, "كان معي طارق عند سور البستان")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت ميناء الضباب بعد العشاء وشفت"),
        (2.5, 4.5,
         "دخلت ميناء الضباب بعد العشاء ولمحت قوارب مربوطة")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_second": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_second": True,
    "pairs_fp_lte_twenty_second": True,
    "pairs_fn_lte_twenty_second": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twenty_second": True,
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
    body = ("بصمة بوابة مرشح hybrid الثالث والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الثالث-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-الثالث-والعشرون.py"),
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
    v3 = _load("gate23_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate23_twenty_second",
                "مرشح-hybrid-الثاني-والعشرون.py")
    cand = _load("gate23_twenty_third",
                 "مرشح-hybrid-الثالث-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_second", "ret_twenty_third")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae23 = [], []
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
        ev["retakes_twenty_second"] = v3._retake_metrics(
            prev.detect_retakes_twenty_second(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_third(sents)
        ev["retakes_twenty_third"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_third_demoted"] = \
            det["twenty_third_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_third(
            data["realistic"])
        ev["silence_twenty_third"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_second(
            script, data["realistic"])
        w17, _ = cand.align_twenty_third(
            script, data["realistic"])
        ev["alignment_twenty_second"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_third"] = real.timing_metrics(
            w17, ref)
        ev["auto_delete_twenty_third"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_second", ev["retakes_twenty_second"]),
                ("ret_twenty_third", ev["retakes_twenty_third"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_third"]["hit"]
        sil_long += ev["silence_twenty_third"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_third"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twenty_second"]["mae_start_s"])
        mae23.append(ev["alignment_twenty_third"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_third"]
        print(name, ev["retakes_twenty_second"],
              ev["retakes_twenty_third"],
              ev["silence_twenty_third"],
              ev["alignment_twenty_third"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_second)
    pairs23, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_third)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_third(sents)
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
        "plans_retakes_twenty_second": agg["ret_twenty_second"],
        "plans_retakes_twenty_third": agg["ret_twenty_third"],
        "pairs_twenty_second": pairs_prev,
        "pairs_twenty_third": pairs23,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_second": mae_prev,
        "align_mae_twenty_third": mae23,
        "align_mae_twenty_third_worst_s": max(mae23),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات ثالث وعشرون بلا FN",
         agg["ret_twenty_third"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_third"]),
        ("خطط محاولات ثالث وعشرون بلا FP",
         agg["ret_twenty_third"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_third"]),
        ("خطط F1 ثالث وعشرون >= حادي وعشرون",
         agg["ret_twenty_third"]["f1"] >= agg["ret_twenty_second"]["f1"],
         [agg["ret_twenty_second"], agg["ret_twenty_third"]]),
        ("أزواج TP ثالث وعشرون >= 16/18",
         pairs23["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs23),
        ("أزواج FP ثالث وعشرون <= 1/18",
         pairs23["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs23),
        ("أزواج سلبية شديدة FP=0",
         pairs23["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs23),
        ("أزواج TP ثالث وعشرون >= حادي وعشرون",
         pairs23["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs23]),
        ("أزواج FP ثالث وعشرون <= حادي وعشرون",
         pairs23["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs23]),
        ("أزواج FN ثالث وعشرون <= حادي وعشرون",
         pairs23["fn"] <= pairs_prev["fn"],
         [pairs_prev, pairs23]),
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
         max(mae23)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae23)),
        ("محاذاة ثالث وعشرون = حادي وعشرون حرفيًا (تفويض)",
         mae23 == mae_prev, [mae_prev, mae23]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid الثالث والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات حادي وعشرون/ثالث وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twenty_second"],
                ev["retakes_twenty_third"],
                ev["twenty_third_demoted"],
                ev["silence_twenty_third"],
                ev["alignment_twenty_third"]["mae_start_s"]))
    lines += ["أزواج حادي وعشرون: %s" % pairs_prev,
              "أزواج ثالث وعشرون: %s" % pairs23]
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
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، صفة غير "
        "معجمية أو غير مجاورة أو جنس لا ينقلب قد يمر FP، "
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
        cand = _load("gate23_test",
                     "مرشح-hybrid-الثالث-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
