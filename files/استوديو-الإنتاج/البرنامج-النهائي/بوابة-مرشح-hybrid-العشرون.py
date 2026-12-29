#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-العشرون.py — محتجزة جديدة تمامًا
لمرشح العشرون (امتناع تقديم إدراكي: حشو بفعل
إدراك مصرّف يقدّم مرجعًا نكرة جديدًا، فوق التاسع عشر). الخطط الأربع
والأزواج الـ36 والتسلسلات الخمس
كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات سابقة
ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها أي نسخة
من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 72411011 و72411127 و72411243
و72411361 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-العشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: التاسع عشر مقابل
العشرون. قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى
لو نجح (بيانات مركبة)؛ الدمج --opt-in صريح فقط
اقتراحات بمساعدة تذكر نتيجة البوابة بصدق، والتكامل
للمنسق. auto_delete/auto_apply=False دائمًا؛ لا حذف
آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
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
    HERE, "نتائج-بوابة-مرشح-hybrid-العشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-العشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-العشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "ورشة-النجارة": {"seed": 72411011, "lead": 1.3, "plan": [
        ("دخلت ورشة النجارة قبل المغرب وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت ورشة النجارة قبل المغرب ولمحت مناشير معلقة",
         "keep", 0.6),
        ("وقفت عند باب الورشة", "keep", 3.0),
        ("شفت قط صغير واقف عند باب الورشة", "keep", 0.6),
        ("شفت كلب صغير واقف عند باب الورشة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمفتاح بيدي",
         "keep_stumble", 2.8),
        ("كان معي وليد عند باب الورشة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو خالد", "keep_interjection", 0.5),
        ("كان معي خالد عند باب الورشة", "keep", 0.7),
        ("كنت أظن الصوت من المناشير", "keep", 0.6),
        ("طلع الصوت من الباب مو من المناشير", "keep", 2.7),
        ("حملت صندوق العدة إلى الباب",
         "propose_cut_retake", 0.6),
        ("شلت صندوق العدة إلى الباب", "keep", 0.0)]},
    "بئر-المزرعة": {"seed": 72411127, "lead": 1.4, "plan": [
        ("وصلت بئر المزرعة قبل الفجر وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت بئر المزرعة قبل الفجر وسمعت خرير خفيف",
         "keep", 0.6),
        ("جلست جنب بئر المزرعة", "keep", 3.1),
        ("لمحت حمامة بيضاء جالسة جنب بئر المزرعة",
         "keep", 0.6),
        ("لمحت غراب أسود جالس جنب بئر المزرعة",
         "keep", 0.7),
        ("سكت مكاني سكت مكاني والكشاف بيدي",
         "keep_stumble", 2.9),
        ("وصلت البئر الساعة خمس بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت البئر الساعة خمس الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الخرير من البئر", "keep", 0.6),
        ("الخرير كان من الساقية مو من البئر", "keep", 2.6),
        ("سكرت باب المزرعة ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة المزرعة ونمت", "keep", 0.0)]},
    "سطح-العمارة": {"seed": 72411243, "lead": 1.25, "plan": [
        ("طلعت سطح العمارة بعد العشاء وشفت",
         "propose_cut_retake", 0.7),
        ("طلعت سطح العمارة بعد العشاء ولمحت خزانات عالية",
         "keep", 0.6),
        ("وقفت عند سور السطح أطالع الشارع", "keep", 3.2),
        ("شفت ثعلب صغير واقف عند سور السطح يطالع الشارع",
         "keep", 0.6),
        ("شفت ذئب صغير واقف عند سور السطح", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والهاتف بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم وليد مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم خالد مرتين مو وليد", "keep", 0.7),
        ("حسبت الهمس من الشارع", "keep", 0.6),
        ("اتضح أن الهمس من السطح مو من الشارع",
         "keep", 2.7),
        ("لقيت كوخ صغير ورا العمارة",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا العمارة", "keep", 0.0)]},
    "مدخل-النفق": {"seed": 72411361, "lead": 1.35, "plan": [
        ("دخلت مدخل النفق قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت مدخل النفق قبل الظهر وسمعت صدى بعيد",
         "keep", 0.6),
        ("وقفت عند مدخل النفق", "keep", 3.0),
        ("سمعت صوت خطوات عند مدخل النفق", "keep", 0.6),
        ("شفت كلب صغير واقف عند مدخل النفق", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والحقيبة بيدي",
         "keep_stumble", 2.9),
        ("كان معي وليد عند مدخل النفق",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو خالد", "keep_interjection", 0.5),
        ("كان معي خالد عند مدخل النفق", "keep", 0.7),
        ("كنت أظن الصدى من النفق", "keep", 0.6),
        ("طلع الصدى من الشارع مو من النفق", "keep", 2.6),
        ("طفيت لمبة النفق ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور النفق ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("لقيت وزة بيضاء عند بئر المزرعة",
     "لقيت إوزة بيضاء عند بئر المزرعة", True, False),
    ("لقيت جواد بني عند باب الورشة",
     "لقيت حصان بني عند باب الورشة", True, False),
    ("كان معي وليد عند باب الورشة",
     "كان معي خالد عند باب الورشة", True, False),
    ("ناديته باسم وليد عند السطح",
     "لا ناديته باسم خالد مو وليد", True, False),
    ("سمعت صوت بطة عند البئر",
     "لا سمعت صوت بجعة عند البئر مو بطة", True, False),
    ("دخلت ورشة النجارة قبل المغرب وشفت",
     "دخلت ورشة النجارة قبل المغرب ولمحت مناشير معلقة",
     True, False),
    ("لقيت كوخ صغير ورا العمارة",
     "وجدت بيت صغير ورا العمارة", True, False),
    ("وصلت البئر الساعة خمس بالليل",
     "لا وصلت البئر الساعة خمس الصبح مو بالليل",
     True, False),
    ("كان عدد الأبواب اثنا عشر",
     "كان عدد الأبواب واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب المزرعة ورقدت",
     "أغلقت بوابة المزرعة ونمت", True, False),
    ("حملت صندوق العدة إلى الباب",
     "شلت صندوق العدة إلى الباب", True, False),
    ("قعدت جنب باب الورشة أستنى أخوي",
     "جلست قرب باب الورشة أنتظر أخوي", True, False),
    ("شفت قطا أسود عند سور السطح",
     "لمحت قطا أسود عند سور السطح", True, False),
    ("سمعت صوتا غريبا ورا باب الورشة",
     "سمعت صوتا عجيبا ورا باب الورشة", True, False),
    ("وقفت عند سور السطح أطالع الشارع",
     "وقفت عند سور السطح أنظر الشارع", True, False),
    ("علقت مصباح قديم فوق باب الورشة",
     "علقت فانوس قديم فوق باب الورشة", True, False),
    ("طفيت لمبة النفق ونمت",
     "أطفأت نور النفق ورقدت", True, False),
    ("مشيت بسرعة نحو مدخل النفق",
     "مشيت بهدوء نحو مدخل النفق", True, False),
    ("لقيت ثعلب صغير عند باب الورشة",
     "لقيت ذئب صغير عند باب الورشة", False, True),
    ("حطيت منظار قديم فوق رف الورشة",
     "حطيت مجهر قديم فوق رف الورشة", False, True),
    ("رجعت لبيت وليد بعد صلاة العشاء",
     "رجعت لبيت خالد بعد صلاة العشاء", False, True),
    ("ثعلب صغير واقف عند باب الورشة",
     "ذئب صغير واقف عند باب الورشة", False, True),
    ("طلع ثعلب من تحت رفوف الورشة",
     "طلع ذئب من تحت رفوف الورشة", False, True),
    ("دخلت من باب ورشة ضيق",
     "دخلت من باب مزرعة ضيق", False, True),
    ("كان ثعلب واقف عند بئر المزرعة",
     "كان ذئب واقف عند بئر المزرعة", False, True),
    ("وقفت عند باب الورشة",
     "شفت قط صغير واقف عند باب الورشة", False, True),
    ("لقيت بطة رمادية عند بئر المزرعة",
     "لقيت بجعة رمادية عند بئر المزرعة", False, True),
    ("شفت قط أسود عند مدخل النفق",
     "شفت كلب أسود عند مدخل النفق", False, True),
    ("كنت أظنها بطة عند البئر",
     "طلعت بجعة عند البئر مو بطة", False, True),
    ("ناديت ابن عمي من عند الورشة",
     "ناديت ابن خالي من عند الورشة", False, True),
    ("كان لون باب الورشة أخضر",
     "كان لون باب الورشة أصفر", False, True),
    ("كان جو السطح ضبابي والهواء بارد",
     "كان جو السطح مغبر والهواء حار", False, True),
    ("جلست جنب بئر المزرعة",
     "لمحت حمامة بيضاء جالسة جنب بئر المزرعة",
     False, True),
    ("طرقت باب الورشة أربع مرات",
     "طرقت باب الورشة تسع مرات", False, True),
    ("وقفت عند مدخل النفق",
     "سمعت صوت خطوات عند مدخل النفق", False, True),
    ("وقفت عند سور السطح أطالع الشارع",
     "شفت ثعلب صغير واقف عند سور السطح يطالع الشارع",
     False, True),
]

GATE_SEQUENCES = [
    ("حشو-إدراكي-يبقى", [
        (0.0, 2.0, "وقفت عند باب الورشة"),
        (5.0, 7.0, "شفت قط صغير واقف عند باب الورشة"),
        (7.6, 9.6, "شفت كلب صغير واقف عند باب الورشة")],
     False),
    ("حشو-إدراكي-عالي-الاحتواء-يبقى", [
        (0.0, 2.0, "وقفت عند سور السطح أطالع الشارع"),
        (5.0, 7.0,
         "شفت ثعلب صغير واقف عند سور السطح يطالع الشارع"),
        (7.6, 9.6, "شفت ذئب صغير واقف عند سور السطح")],
     False),
    ("مرجع-عارٍ-يبقى", [
        (0.0, 2.0, "لقيت ثعلب صغير عند باب الورشة"),
        (2.5, 4.5, "لقيت ذئب صغير عند باب الورشة")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي وليد عند باب الورشة"),
        (2.5, 3.0, "لا لحظة مو خالد"),
        (3.5, 5.5, "كان معي خالد عند باب الورشة")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت ورشة النجارة قبل المغرب وشفت"),
        (2.5, 4.5,
         "دخلت ورشة النجارة قبل المغرب ولمحت مناشير معلقة")],
     True),
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_nineteenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_nineteenth": True,
    "pairs_fp_lte_nineteenth": True,
    "pairs_fn_lte_nineteenth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_nineteenth": True,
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
    body = ("بصمة بوابة مرشح hybrid العشرون المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-العشرون.py"),
               _sha("بوابة-مرشح-hybrid-العشرون.py"),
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
    v3 = _load("gate20_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate20_nineteenth",
                "مرشح-hybrid-التاسع-عشر.py")
    cand = _load("gate20_twentieth",
                 "مرشح-hybrid-العشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_nineteenth", "ret_twentieth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae17 = [], []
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
        ev["retakes_nineteenth"] = v3._retake_metrics(
            prev.detect_retakes_nineteenth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twentieth(sents)
        ev["retakes_twentieth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twentieth_demoted"] = \
            det["twentieth_demoted_proposals"]
        sil, _m = cand.propose_silence_twentieth(
            data["realistic"])
        ev["silence_twentieth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_nineteenth(
            script, data["realistic"])
        w17, _ = cand.align_twentieth(
            script, data["realistic"])
        ev["alignment_nineteenth"] = real.timing_metrics(wa, ref)
        ev["alignment_twentieth"] = real.timing_metrics(
            w17, ref)
        ev["auto_delete_twentieth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_nineteenth", ev["retakes_nineteenth"]),
                ("ret_twentieth", ev["retakes_twentieth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twentieth"]["hit"]
        sil_long += ev["silence_twentieth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twentieth"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_nineteenth"]["mae_start_s"])
        mae17.append(ev["alignment_twentieth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twentieth"]
        print(name, ev["retakes_nineteenth"],
              ev["retakes_twentieth"],
              ev["silence_twentieth"],
              ev["alignment_twentieth"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_nineteenth)
    pairs17, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twentieth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twentieth(sents)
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
        "plans_retakes_nineteenth": agg["ret_nineteenth"],
        "plans_retakes_twentieth": agg["ret_twentieth"],
        "pairs_nineteenth": pairs_prev,
        "pairs_twentieth": pairs17,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_nineteenth": mae_prev,
        "align_mae_twentieth": mae17,
        "align_mae_twentieth_worst_s": max(mae17),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات عشرون بلا FN",
         agg["ret_twentieth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twentieth"]),
        ("خطط محاولات عشرون بلا FP",
         agg["ret_twentieth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twentieth"]),
        ("خطط F1 عشرون >= تاسع عشر",
         agg["ret_twentieth"]["f1"] >= agg["ret_nineteenth"]["f1"],
         [agg["ret_nineteenth"], agg["ret_twentieth"]]),
        ("أزواج TP عشرون >= 16/18",
         pairs17["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs17),
        ("أزواج FP عشرون <= 1/18",
         pairs17["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs17),
        ("أزواج سلبية شديدة FP=0",
         pairs17["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs17),
        ("أزواج TP عشرون >= تاسع عشر",
         pairs17["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs17]),
        ("أزواج FP عشرون <= تاسع عشر",
         pairs17["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs17]),
        ("أزواج FN عشرون <= تاسع عشر",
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
         max(mae17)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae17)),
        ("محاذاة عشرون = تاسع عشر حرفيًا (تفويض)",
         mae17 == mae_prev, [mae_prev, mae17]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid العشرون (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات تاسع عشر/عشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_nineteenth"],
                ev["retakes_twentieth"],
                ev["twentieth_demoted"],
                ev["silence_twentieth"],
                ev["alignment_twentieth"]["mae_start_s"]))
    lines += ["أزواج تاسع عشر: %s" % pairs_prev,
              "أزواج عشرون: %s" % pairs17]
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
            "والتكامل للمنسق" if verdict else
            "فشلت البوابة المحتجزة: لا فرض افتراضي، والدمج "
            "أمر اختياري صريح --opt-in فقط بمساعدة تذكر "
            "الفشل؛ الفشل موثق والبوابة صارت مكشوفة"))
    lines.append(
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، حشو "
        "بمرجع معرّف أو مذكور/مرادف أو بإدراك في "
        "الطرفين بمرجع مختلف غير حيواني أو بلا مسند "
        "بعد الكيان قد يمر FP، إعادة صياغة أضافت إدراك "
        "مرجع نكرة جديد FN مراجعة لا قص، لا "
        "سماع/مشاهدة بشرية ولا فحص "
        "هاتف، غير جاهز لاعتماد نشر؛ اقتراحات فقط باعتماد "
        "بشري auto_delete/auto_apply=False.")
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
        cand = _load("gate20_test",
                     "مرشح-hybrid-العشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
