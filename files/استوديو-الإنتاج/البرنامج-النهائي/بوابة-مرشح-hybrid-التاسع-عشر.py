#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-التاسع-عشر.py — محتجزة جديدة تمامًا
لمرشح التاسع عشر (امتناع تحوّل موضوع وتقديم مرجع:
حشو أحادي الفرق أو عالي الاحتواء، فوق الثامن عشر). الخطط الأربع
والأزواج الـ36 والتسلسلات الخمس
كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات سابقة
ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها أي نسخة
من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 61337011 و61337127 و61337243
و61337361 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-التاسع-عشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: الثامن عشر مقابل
التاسع عشر. قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى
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
    HERE, "نتائج-بوابة-مرشح-hybrid-التاسع-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-التاسع-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-التاسع-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "مكتبة-الحي": {"seed": 61337011, "lead": 1.3, "plan": [
        ("دخلت المكتبة قبل العصر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت المكتبة قبل العصر ولمحت رفوف عالية",
         "keep", 0.6),
        ("وقفت عند درج المكتبة", "keep", 3.0),
        ("ثعلب صغير واقف عند درج المكتبة", "keep", 0.6),
        ("ذئب صغير واقف عند درج المكتبة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والكتاب بيدي",
         "keep_stumble", 2.8),
        ("كان معي ماجد عند باب المكتبة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سامر", "keep_interjection", 0.5),
        ("كان معي سامر عند باب المكتبة", "keep", 0.7),
        ("كنت أظن الصوت من الرفوف", "keep", 0.6),
        ("طلع الصوت من الدرج مو من الرفوف", "keep", 2.7),
        ("حملت كتاب القصص إلى الدرج",
         "propose_cut_retake", 0.6),
        ("شلت كتاب القصص إلى الدرج", "keep", 0.0)]},
    "موقف-الحافلات": {"seed": 61337127, "lead": 1.4, "plan": [
        ("وصلت الموقف قبل المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت الموقف قبل المغرب وسمعت هدير خفيف",
         "keep", 0.6),
        ("وقفت على رصيف الحافلات أطالع الشارع", "keep", 3.1),
        ("قط صغير واقف على رصيف الحافلات يطالع الشارع",
         "keep", 0.6),
        ("كلب صغير واقف عند رصيف الحافلات", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والشنطة بيدي",
         "keep_stumble", 2.9),
        ("وصلت الموقف الساعة ست بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت الموقف الساعة ست الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الهدير من الحافلات", "keep", 0.6),
        ("الهدير كان من الشارع مو من الحافلات", "keep", 2.6),
        ("سكرت باب الموقف ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة الموقف ونمت", "keep", 0.0)]},
    "حديقة-النافورة": {"seed": 61337243, "lead": 1.25, "plan": [
        ("دخلت الحديقة بعد العشاء وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت الحديقة بعد العشاء ولمحت أشجار عالية",
         "keep", 0.6),
        ("جلست جنب نافورة الحديقة", "keep", 3.2),
        ("حمامة صغيرة جالسة جنب نافورة الحديقة",
         "keep", 0.6),
        ("غراب صغير جالس جنب نافورة الحديقة", "keep", 0.7),
        ("سكت مكاني سكت مكاني والمحفظة بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم ماجد مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم سامر مرتين مو ماجد", "keep", 0.7),
        ("حسبت الهمس من الأشجار", "keep", 0.6),
        ("اتضح أن الهمس من النافورة مو من الأشجار",
         "keep", 2.7),
        ("لقيت كوخ صغير ورا الحديقة",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا الحديقة", "keep", 0.0)]},
    "بوابة-المدرسة": {"seed": 61337361, "lead": 1.35, "plan": [
        ("وصلت المدرسة قبل الفجر وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت المدرسة قبل الفجر وسمعت صرير بعيد",
         "keep", 0.6),
        ("كنت واقف عند بوابة المدرسة", "keep", 3.0),
        ("رجل غريب واقف عند بوابة المدرسة", "keep", 0.6),
        ("شاب غريب واقف عند بوابة المدرسة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والحقيبة بيدي",
         "keep_stumble", 2.9),
        ("كان معي ماجد عند باب المدرسة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو سامر", "keep_interjection", 0.5),
        ("كان معي سامر عند باب المدرسة", "keep", 0.7),
        ("كنت أظن الصرير من البوابة", "keep", 0.6),
        ("طلع الصرير من الساحة مو من البوابة", "keep", 2.6),
        ("طفيت لمبة المدرسة ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور المدرسة ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("لقيت وزة بيضاء عند نافورة الحديقة",
     "لقيت إوزة بيضاء عند نافورة الحديقة", True, False),
    ("لقيت جواد بني عند بوابة المدرسة",
     "لقيت حصان بني عند بوابة المدرسة", True, False),
    ("كان معي ماجد عند باب المكتبة",
     "كان معي سامر عند باب المكتبة", True, False),
    ("ناديته باسم ماجد عند الدرج",
     "لا ناديته باسم سامر مو ماجد", True, False),
    ("سمعت صوت بطة عند النافورة",
     "لا سمعت صوت بجعة عند النافورة مو بطة", True, False),
    ("دخلت الحديقة بعد العشاء وشفت",
     "دخلت الحديقة بعد العشاء ولمحت أشجار عالية",
     True, False),
    ("لقيت كوخ صغير ورا الحديقة",
     "وجدت بيت صغير ورا الحديقة", True, False),
    ("وصلت الموقف الساعة ست بالليل",
     "لا وصلت الموقف الساعة ست الصبح مو بالليل",
     True, False),
    ("كان عدد الحافلات اثنا عشر",
     "كان عدد الحافلات واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب الموقف ورقدت",
     "أغلقت بوابة الموقف ونمت", True, False),
    ("حملت كتاب القصص إلى الدرج",
     "شلت كتاب القصص إلى الدرج", True, False),
    ("قعدت جنب باب المكتبة أستنى أخوي",
     "جلست قرب باب المكتبة أنتظر أخوي", True, False),
    ("كان الجو ملبد فوق الحديقة",
     "كان الجو غائم فوق الحديقة", True, False),
    ("سمعت صوتا غريبا ورا رفوف المكتبة",
     "سمعت صوتا عجيبا ورا رفوف المكتبة", True, False),
    ("وقفت عند درج المكتبة أطالع الساحة",
     "وقفت عند درج المكتبة أنظر الساحة", True, False),
    ("علقت مصباح قديم فوق باب المدرسة",
     "علقت فانوس قديم فوق باب المدرسة", True, False),
    ("طفيت لمبة المدرسة ونمت",
     "أطفأت نور المدرسة ورقدت", True, False),
    ("مشيت بسرعة نحو بوابة المدرسة",
     "مشيت بهدوء نحو بوابة المدرسة", True, False),
    ("لقيت ثعلب صغير عند درج المكتبة",
     "لقيت ذئب صغير عند درج المكتبة", False, True),
    ("حطيت منظار قديم فوق رف المكتبة",
     "حطيت مجهر قديم فوق رف المكتبة", False, True),
    ("رجعت لبيت ماجد بعد صلاة العشاء",
     "رجعت لبيت سامر بعد صلاة العشاء", False, True),
    ("ثعلب صغير واقف عند درج المكتبة",
     "ذئب صغير واقف عند درج المكتبة", False, True),
    ("طلع ثعلب من تحت رفوف المكتبة",
     "طلع ذئب من تحت رفوف المكتبة", False, True),
    ("دخلت من باب مكتبة ضيق",
     "دخلت من باب مدرسة ضيق", False, True),
    ("كان ثعلب واقف عند نافورة الحديقة",
     "كان ذئب واقف عند نافورة الحديقة", False, True),
    ("كنت واقف عند بوابة المدرسة",
     "رجل غريب واقف عند بوابة المدرسة", False, True),
    ("لقيت بطة رمادية عند نافورة الحديقة",
     "لقيت بجعة رمادية عند نافورة الحديقة", False, True),
    ("لقيت قط أسود عند بوابة المدرسة",
     "لقيت كلب أسود عند بوابة المدرسة", False, True),
    ("كنت أظنها بطة عند النافورة",
     "طلعت بجعة عند النافورة مو بطة", False, True),
    ("ناديت ابن عمي من عند المكتبة",
     "ناديت ابن خالي من عند المكتبة", False, True),
    ("كان لون باب المكتبة أخضر",
     "كان لون باب المكتبة أصفر", False, True),
    ("كان جو الحديقة ضبابي والهواء بارد",
     "كان جو الحديقة مغبر والهواء حار", False, True),
    ("جلست جنب نافورة الحديقة",
     "حمامة صغيرة جالسة جنب نافورة الحديقة", False, True),
    ("طرقت باب المكتبة أربع مرات",
     "طرقت باب المكتبة تسع مرات", False, True),
    ("وقفت عند درج المكتبة",
     "ثعلب صغير واقف عند درج المكتبة", False, True),
    ("وقفت على رصيف الحافلات أطالع الشارع",
     "قط صغير واقف على رصيف الحافلات يطالع الشارع",
     False, True),
]

GATE_SEQUENCES = [
    ("حشو-أحادي-يبقى", [
        (0.0, 2.0, "وقفت عند درج المكتبة"),
        (5.0, 7.0, "ثعلب صغير واقف عند درج المكتبة"),
        (7.6, 9.6, "ذئب صغير واقف عند درج المكتبة")],
     False),
    ("حشو-عالي-الاحتواء-يبقى", [
        (0.0, 2.0, "وقفت على رصيف الحافلات أطالع الشارع"),
        (5.0, 7.0,
         "قط صغير واقف على رصيف الحافلات يطالع الشارع"),
        (7.6, 9.6, "كلب صغير واقف عند رصيف الحافلات")],
     False),
    ("مرجع-عارٍ-يبقى", [
        (0.0, 2.0, "لقيت ثعلب صغير عند درج المكتبة"),
        (2.5, 4.5, "لقيت ذئب صغير عند درج المكتبة")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي ماجد عند باب المكتبة"),
        (2.5, 3.0, "لا لحظة مو سامر"),
        (3.5, 5.5, "كان معي سامر عند باب المكتبة")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت الحديقة بعد العشاء وشفت"),
        (2.5, 4.5,
         "دخلت الحديقة بعد العشاء ولمحت أشجار عالية")],
     True),
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_eighteenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_eighteenth": True,
    "pairs_fp_lte_eighteenth": True,
    "pairs_fn_lte_eighteenth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_eighteenth": True,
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
    body = ("بصمة بوابة مرشح hybrid التاسع عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-التاسع-عشر.py"),
               _sha("بوابة-مرشح-hybrid-التاسع-عشر.py"),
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
    v3 = _load("gate19_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate19_eighteenth",
                "مرشح-hybrid-الثامن-عشر.py")
    cand = _load("gate19_nineteenth",
                 "مرشح-hybrid-التاسع-عشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_eighteenth", "ret_nineteenth")}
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
        ev["retakes_eighteenth"] = v3._retake_metrics(
            prev.detect_retakes_eighteenth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_nineteenth(sents)
        ev["retakes_nineteenth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["nineteenth_demoted"] = \
            det["nineteenth_demoted_proposals"]
        sil, _m = cand.propose_silence_nineteenth(
            data["realistic"])
        ev["silence_nineteenth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_eighteenth(
            script, data["realistic"])
        w17, _ = cand.align_nineteenth(
            script, data["realistic"])
        ev["alignment_eighteenth"] = real.timing_metrics(wa, ref)
        ev["alignment_nineteenth"] = real.timing_metrics(
            w17, ref)
        ev["auto_delete_nineteenth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_eighteenth", ev["retakes_eighteenth"]),
                ("ret_nineteenth", ev["retakes_nineteenth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_nineteenth"]["hit"]
        sil_long += ev["silence_nineteenth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_nineteenth"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_eighteenth"]["mae_start_s"])
        mae17.append(ev["alignment_nineteenth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_nineteenth"]
        print(name, ev["retakes_eighteenth"],
              ev["retakes_nineteenth"],
              ev["silence_nineteenth"],
              ev["alignment_nineteenth"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_eighteenth)
    pairs17, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_nineteenth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_nineteenth(sents)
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
        "plans_retakes_eighteenth": agg["ret_eighteenth"],
        "plans_retakes_nineteenth": agg["ret_nineteenth"],
        "pairs_eighteenth": pairs_prev,
        "pairs_nineteenth": pairs17,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_eighteenth": mae_prev,
        "align_mae_nineteenth": mae17,
        "align_mae_nineteenth_worst_s": max(mae17),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات ثامن عشر بلا FN",
         agg["ret_nineteenth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_nineteenth"]),
        ("خطط محاولات ثامن عشر بلا FP",
         agg["ret_nineteenth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_nineteenth"]),
        ("خطط F1 ثامن عشر >= سابع عشر",
         agg["ret_nineteenth"]["f1"] >= agg["ret_eighteenth"]["f1"],
         [agg["ret_eighteenth"], agg["ret_nineteenth"]]),
        ("أزواج TP ثامن عشر >= 16/18",
         pairs17["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs17),
        ("أزواج FP ثامن عشر <= 1/18",
         pairs17["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs17),
        ("أزواج سلبية شديدة FP=0",
         pairs17["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs17),
        ("أزواج TP ثامن عشر >= سابع عشر",
         pairs17["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs17]),
        ("أزواج FP ثامن عشر <= سابع عشر",
         pairs17["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs17]),
        ("أزواج FN ثامن عشر <= سابع عشر",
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
        ("محاذاة ثامن عشر = سابع عشر حرفيًا (تفويض)",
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
        "تقرير بوابة مرشح hybrid التاسع عشر (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات سابع عشر/ثامن عشر %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_eighteenth"],
                ev["retakes_nineteenth"],
                ev["nineteenth_demoted"],
                ev["silence_nineteenth"],
                ev["alignment_nineteenth"]["mae_start_s"]))
    lines += ["أزواج سابع عشر: %s" % pairs_prev,
              "أزواج ثامن عشر: %s" % pairs17]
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
        "بفعل إدراك مصرّف في الطرفين أو بمرجع مذكور/"
        "مرادف أو بلا مسند تقديم قد يمر FP، إعادة صياغة "
        "حوّلت الموضوع بلفظ جديد FN مراجعة لا قص، لا "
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
        cand = _load("gate19_test",
                     "مرشح-hybrid-التاسع-عشر.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
