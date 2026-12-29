#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الحادي-والعشرون.py — محتجزة جديدة
تمامًا لمرشح الحادي والعشرين (امتناع خانة مكان
إضافية/حركية فوق العشرين). الخطط الأربع والأزواج
الـ36 والتسلسلات الخمس كُتبت لهذه البوابة فقط، بلا
تقاطع جمل مع بوابات سابقة ولا مع أمثلة المرشح
المكشوفة، ولم تُشغَّل عليها أي نسخة من المرشح قبل
تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 83521011 و83521127 و83521243
و83521361 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-الحادي-والعشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: العشرون مقابل الحادي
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الحادي-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الحادي-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-الحادي-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "مخيم-الوادي": {"seed": 83521011, "lead": 1.3, "plan": [
        ("نزلت مخيم الوادي قبل الغروب وشفت",
         "propose_cut_retake", 0.7),
        ("نزلت مخيم الوادي قبل الغروب ولمحت خياما بعيدة",
         "keep", 0.6),
        ("وقفت عند سور المخيم", "keep", 3.0),
        ("شفت أرنب صغير واقف عند سور المخيم", "keep", 0.6),
        ("شفت ثعلب صغير واقف عند سور المخيم", "keep", 0.7),
        ("دخلت من باب مخيم ضيق", "keep", 0.6),
        ("دخلت من باب استراحة ضيق", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والمصباح بيدي",
         "keep_stumble", 2.8),
        ("كان معي سالم عند سور المخيم",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو فارس", "keep_interjection", 0.5),
        ("كان معي فارس عند سور المخيم", "keep", 0.7),
        ("كنت أظن الهمس من الخيام", "keep", 0.6),
        ("طلع الهمس من السور مو من الخيام", "keep", 2.7),
        ("حملت حقيبة النوم إلى الخيمة",
         "propose_cut_retake", 0.6),
        ("شلت حقيبة النوم إلى الخيمة", "keep", 0.0)]},
    "استراحة-الطريق": {"seed": 83521127, "lead": 1.4, "plan": [
        ("وصلت استراحة الطريق قبل الفجر وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت استراحة الطريق قبل الفجر وسمعت محركا بعيدا",
         "keep", 0.6),
        ("جلست جنب مدخل الاستراحة", "keep", 3.1),
        ("لمحت حمامة رمادية جالسة جنب مدخل الاستراحة",
         "keep", 0.6),
        ("لمحت غراب أسود جالس جنب مدخل الاستراحة",
         "keep", 0.7),
        ("وقفت عند سور استراحة عالي", "keep", 0.6),
        ("وقفت عند سور ورشة عالي", "keep", 0.7),
        ("سكت مكاني سكت مكاني والجوال بيدي",
         "keep_stumble", 2.9),
        ("وصلت الاستراحة الساعة أربع بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت الاستراحة الساعة أربع الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع المحرك من الشارع", "keep", 0.6),
        ("المحرك كان من الاستراحة مو من الشارع",
         "keep", 2.6),
        ("سكرت باب الاستراحة ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة الاستراحة ونمت", "keep", 0.0)]},
    "معمل-القرية": {"seed": 83521243, "lead": 1.25, "plan": [
        ("دخلت معمل القرية بعد العشاء وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت معمل القرية بعد العشاء ولمحت أجهزة قديمة",
         "keep", 0.6),
        ("وقفت عند باب المعمل", "keep", 3.2),
        ("شفت قط رمادي واقف عند باب المعمل", "keep", 0.6),
        ("شفت كلب رمادي واقف عند باب المعمل", "keep", 0.7),
        ("مشيت في طريق معمل ضيق", "keep", 0.6),
        ("مشيت في طريق استراحة ضيق", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والمصباح بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم سالم مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم فارس مرتين مو سالم", "keep", 0.7),
        ("حسبت الطنين من الأجهزة", "keep", 0.6),
        ("اتضح أن الطنين من الجدار مو من الأجهزة",
         "keep", 2.7),
        ("لقيت كوخ صغير ورا المعمل",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا المعمل", "keep", 0.0)]},
    "ساحة-الميناء": {"seed": 83521361, "lead": 1.35, "plan": [
        ("نزلت ساحة الميناء قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت ساحة الميناء قبل الظهر وسمعت صفارة بعيدة",
         "keep", 0.6),
        ("وقفت عند رصيف الميناء", "keep", 3.0),
        ("سمعت صوت سلاسل عند رصيف الميناء", "keep", 0.6),
        ("شفت كلب صغير واقف عند رصيف الميناء", "keep", 0.7),
        ("جلست عند مدخل ساحة واسع", "keep", 0.6),
        ("جلست عند مدخل ورشة واسع", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والحقيبة بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند رصيف الميناء",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو فارس", "keep_interjection", 0.5),
        ("كان معي فارس عند رصيف الميناء", "keep", 0.7),
        ("كنت أظن الصفارة من السفينة", "keep", 0.6),
        ("طلعت الصفارة من الرصيف مو من السفينة",
         "keep", 2.6),
        ("طفيت لمبة الميناء ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور الميناء ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("لقيت وزة بيضاء عند سور المخيم",
     "لقيت إوزة بيضاء عند سور المخيم", True, False),
    ("لقيت جواد بني عند باب الاستراحة",
     "لقيت حصان بني عند باب الاستراحة", True, False),
    ("كان معي سالم عند رصيف الميناء",
     "كان معي فارس عند رصيف الميناء", True, False),
    ("ناديته باسم سالم عند المعمل",
     "لا ناديته باسم فارس مو سالم", True, False),
    ("سمعت صوت بطة عند مدخل الاستراحة",
     "لا سمعت صوت بجعة عند مدخل الاستراحة مو بطة",
     True, False),
    ("دخلت معمل القرية بعد العشاء وشفت",
     "دخلت معمل القرية بعد العشاء ولمحت أجهزة قديمة",
     True, False),
    ("لقيت كوخ صغير ورا المعمل",
     "وجدت بيت صغير ورا المعمل", True, False),
    ("وصلت الاستراحة الساعة أربع بالليل",
     "لا وصلت الاستراحة الساعة أربع الصبح مو بالليل",
     True, False),
    ("كان عدد الخيام اثنا عشر",
     "كان عدد الخيام واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب الاستراحة ورقدت",
     "أغلقت بوابة الاستراحة ونمت", True, False),
    ("حملت حقيبة النوم إلى الخيمة",
     "شلت حقيبة النوم إلى الخيمة", True, False),
    ("قعدت جنب سور المخيم أستنى أخوي",
     "جلست قرب سور المخيم أنتظر أخوي", True, False),
    ("شفت أرنب رمادي عند سور المخيم",
     "لمحت أرنب رمادي عند سور المخيم", True, False),
    ("سمعت صوتا غريبا ورا باب المعمل",
     "سمعت صوتا عجيبا ورا باب المعمل", True, False),
    ("وقفت عند رصيف الميناء أطالع البحر",
     "وقفت عند رصيف الميناء أنظر البحر", True, False),
    ("علقت مصباح قديم فوق باب المعمل",
     "علقت فانوس قديم فوق باب المعمل", True, False),
    ("طفيت لمبة الميناء ونمت",
     "أطفأت نور الميناء ورقدت", True, False),
    ("مشيت بسرعة نحو مدخل الساحة",
     "مشيت بهدوء نحو مدخل الساحة", True, False),
    ("دخلت من باب مخيم ضيق",
     "دخلت من باب استراحة ضيق", False, True),
    ("وقفت عند سور استراحة عالي",
     "وقفت عند سور ورشة عالي", False, True),
    ("مشيت في طريق معمل ضيق",
     "مشيت في طريق استراحة ضيق", False, True),
    ("جلست عند مدخل ساحة واسع",
     "جلست عند مدخل ورشة واسع", False, True),
    ("وقفت في زاوية مزرعة مظلمة",
     "وقفت في زاوية ورشة مظلمة", False, True),
    ("دخلت مخيما قبل الليل",
     "دخلت استراحة قبل الليل", False, True),
    ("رجعت لمخيم قديم",
     "رجعت لاستراحة قديمة", False, True),
    ("مررت بمعمل قديم",
     "مررت بمزرعة قديمة", False, True),
    ("وقفت عند سور المخيم",
     "شفت أرنب صغير واقف عند سور المخيم", False, True),
    ("جلست جنب مدخل الاستراحة",
     "لمحت حمامة رمادية جالسة جنب مدخل الاستراحة",
     False, True),
    ("لقيت أرنب صغير عند باب المعمل",
     "لقيت ثعلب صغير عند باب المعمل", False, True),
    ("شفت قط رمادي عند باب المعمل",
     "شفت كلب رمادي عند باب المعمل", False, True),
    ("ناديت ابن عمي من عند المخيم",
     "ناديت ابن خالي من عند المخيم", False, True),
    ("كان لون باب المعمل أخضر",
     "كان لون باب المعمل أصفر", False, True),
    ("كان جو الميناء ضبابي والهواء بارد",
     "كان جو الميناء مغبر والهواء حار", False, True),
    ("كنت أظنها بطة عند الاستراحة",
     "طلعت بجعة عند الاستراحة مو بطة", False, True),
    ("وقفت عند رصيف الميناء أطالع البحر",
     "شفت كلب صغير واقف عند رصيف الميناء يطالع البحر",
     False, True),
    ("أرنب صغير واقف عند سور المخيم",
     "ثعلب صغير واقف عند سور المخيم", False, True),
]

GATE_SEQUENCES = [
    ("خانة-مكان-تبقى", [
        (0.0, 2.0, "دخلت من باب مخيم ضيق"),
        (2.5, 4.5, "دخلت من باب استراحة ضيق")],
     False),
    ("خانة-مكان-قصيرة-تبقى", [
        (0.0, 2.0, "دخلت مخيم"),
        (2.5, 4.5, "دخلت استراحة")],
     False),
    ("حشو-إدراكي-يبقى", [
        (0.0, 2.0, "وقفت عند سور المخيم"),
        (5.0, 7.0, "شفت أرنب صغير واقف عند سور المخيم"),
        (7.6, 9.6, "شفت ثعلب صغير واقف عند سور المخيم")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي سالم عند رصيف الميناء"),
        (2.5, 3.0, "لا لحظة مو فارس"),
        (3.5, 5.5, "كان معي فارس عند رصيف الميناء")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت معمل القرية بعد العشاء وشفت"),
        (2.5, 4.5,
         "دخلت معمل القرية بعد العشاء ولمحت أجهزة قديمة")],
     True),
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twentieth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twentieth": True,
    "pairs_fp_lte_twentieth": True,
    "pairs_fn_lte_twentieth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twentieth": True,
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
    body = ("بصمة بوابة مرشح hybrid الحادي والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الحادي-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-الحادي-والعشرون.py"),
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
    v3 = _load("gate21_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate21_twentieth",
                "مرشح-hybrid-العشرون.py")
    cand = _load("gate21_twenty_first",
                 "مرشح-hybrid-الحادي-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twentieth", "ret_twenty_first")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae21 = [], []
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
        ev["retakes_twentieth"] = v3._retake_metrics(
            prev.detect_retakes_twentieth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_first(sents)
        ev["retakes_twenty_first"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_first_demoted"] = \
            det["twenty_first_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_first(
            data["realistic"])
        ev["silence_twenty_first"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twentieth(
            script, data["realistic"])
        w17, _ = cand.align_twenty_first(
            script, data["realistic"])
        ev["alignment_twentieth"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_first"] = real.timing_metrics(
            w17, ref)
        ev["auto_delete_twenty_first"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twentieth", ev["retakes_twentieth"]),
                ("ret_twenty_first", ev["retakes_twenty_first"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_first"]["hit"]
        sil_long += ev["silence_twenty_first"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_first"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twentieth"]["mae_start_s"])
        mae21.append(ev["alignment_twenty_first"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_first"]
        print(name, ev["retakes_twentieth"],
              ev["retakes_twenty_first"],
              ev["silence_twenty_first"],
              ev["alignment_twenty_first"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twentieth)
    pairs17, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_first)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_first(sents)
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
        "plans_retakes_twentieth": agg["ret_twentieth"],
        "plans_retakes_twenty_first": agg["ret_twenty_first"],
        "pairs_twentieth": pairs_prev,
        "pairs_twenty_first": pairs17,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twentieth": mae_prev,
        "align_mae_twenty_first": mae21,
        "align_mae_twenty_first_worst_s": max(mae21),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات حادي وعشرون بلا FN",
         agg["ret_twenty_first"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_first"]),
        ("خطط محاولات حادي وعشرون بلا FP",
         agg["ret_twenty_first"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_first"]),
        ("خطط F1 حادي وعشرون >= عشرون",
         agg["ret_twenty_first"]["f1"] >= agg["ret_twentieth"]["f1"],
         [agg["ret_twentieth"], agg["ret_twenty_first"]]),
        ("أزواج TP حادي وعشرون >= 16/18",
         pairs17["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs17),
        ("أزواج FP حادي وعشرون <= 1/18",
         pairs17["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs17),
        ("أزواج سلبية شديدة FP=0",
         pairs17["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs17),
        ("أزواج TP حادي وعشرون >= عشرون",
         pairs17["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs17]),
        ("أزواج FP حادي وعشرون <= عشرون",
         pairs17["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs17]),
        ("أزواج FN حادي وعشرون <= عشرون",
         pairs17["fn"] <= pairs_prev["fn"],
         [pairs_prev, pairs17]),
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
         max(mae21)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae21)),
        ("محاذاة حادي وعشرون = عشرون حرفيًا (تفويض)",
         mae21 == mae_prev, [mae_prev, mae21]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid الحادي والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات عشرون/حادي وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twentieth"],
                ev["retakes_twenty_first"],
                ev["twenty_first_demoted"],
                ev["silence_twenty_first"],
                ev["alignment_twenty_first"]["mae_start_s"]))
    lines += ["أزواج عشرون: %s" % pairs_prev,
              "أزواج حادي وعشرون: %s" % pairs17]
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
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، قيمة مكان "
        "بعد رأس خارج فئة الرؤوس أو بفرقين غير صفة أو بلا "
        "إطار مكان صريح قد تمر FP، مرادف مكان مجهول واسم "
        "علم مضاف إليه بلا سياق صريح FN مراجعة لا قص، لا "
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
        cand = _load("gate21_test",
                     "مرشح-hybrid-الحادي-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
