#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-السادس-عشر.py — محتجزة جديدة تمامًا
لمرشح السادس عشر (امتناع مرجع مجهول-مجهول فوق
حيوان-لاحق). الخطط الأربع والأزواج الـ36 والتسلسلات
الأربع كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات
سابقة ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها
أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 70710678 و70710789 و70710891
و70710993 (بحث في ملفات البرنامج النهائي وحالة البناء
قبل الكتابة: لا ظهور لأي منها). المعايير CRITERIA معلنة
هنا قبل التشغيل، وبصمة SHA-256 للخطط+الأزواج+
التسلسلات+المعايير وبصمتا المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-السادس-عشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: حيوان-لاحق مقابل
السادس عشر. قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى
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
    HERE, "نتائج-بوابة-مرشح-hybrid-السادس-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-السادس-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-السادس-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "مخزن-الميناء": {"seed": 70710678, "lead": 1.3, "plan": [
        ("دخلت المخزن قبل المغرب وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت المخزن قبل المغرب ولمحت صناديق مكدسة",
         "keep", 0.6),
        ("مشيت بين الصناديق أشم ريحة الخشب", "keep", 3.0),
        ("شفت يربوعا صغيرا عند فتحة المخزن", "keep", 0.6),
        ("شفت وبرا صغيرا عند فتحة المخزن", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمفتاح بيدي",
         "keep_stumble", 2.8),
        ("كان معي ماجد عند باب المخزن",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو راشد", "keep_interjection", 0.5),
        ("كان معي راشد عند باب المخزن", "keep", 0.7),
        ("كنت أظن الصوت من الصناديق", "keep", 0.6),
        ("طلع الصوت من السطح مو من الصناديق", "keep", 2.7),
        ("طفيت لمبة المخزن ونمت", "propose_cut_retake", 0.6),
        ("أطفأت نور المخزن ورقدت", "keep", 0.0)]},
    "سوق-الليل": {"seed": 70710789, "lead": 1.4, "plan": [
        ("وصلت السوق بعد العشاء وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت السوق بعد العشاء وسمعت نداء الباعة",
         "keep", 0.6),
        ("مشيت بين الدكاكين أطالع الفوانيس", "keep", 3.1),
        ("شفت قطا أسودا عند دكان العسل", "keep", 0.6),
        ("شفت كلبا أسودا عند دكان العسل", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والسلة بيدي",
         "keep_stumble", 2.9),
        ("وصلت السوق الساعة تسع بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت السوق الساعة تسع الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع النداء من الدكان", "keep", 0.6),
        ("النداء كان من الساحة مو من الدكان", "keep", 2.6),
        ("سكرت شباك الدكان ورقدت", "propose_cut_retake", 0.6),
        ("أغلقت نافذة الدكان ونمت", "keep", 0.0)]},
    "مزرعة-الوادي": {"seed": 70710891, "lead": 1.25, "plan": [
        ("نزلت المزرعة قبل الفجر وشفت",
         "propose_cut_retake", 0.7),
        ("نزلت المزرعة قبل الفجر ولمحت ساقية تجري",
         "keep", 0.6),
        ("مشيت جنب الساقية أسمع خرير الماء", "keep", 3.2),
        ("لمحت حجلا صغيرا بين الزرع الأخضر", "keep", 0.6),
        ("لمحت سمانا صغيرا بين الزرع الأخضر", "keep", 0.7),
        ("سكت مكاني سكت مكاني والعصا بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم ماجد مرتين", "propose_cut_retake", 0.6),
        ("لا ناديته باسم راشد مرتين مو ماجد", "keep", 0.7),
        ("حسبت الخرير من الساقية", "keep", 0.6),
        ("اتضح أن الخرير من البئر مو من الساقية",
         "keep", 2.7),
        ("لقيت كوخا صغيرا آخر المزرعة",
         "propose_cut_retake", 0.6),
        ("وجدت بيتا صغيرا آخر المزرعة", "keep", 0.0)]},
    "برج-الساحل": {"seed": 70710993, "lead": 1.35, "plan": [
        ("طلعت البرج بعد العصر وسمعت",
         "propose_cut_retake", 0.7),
        ("طلعت البرج بعد العصر وسمعت صوت الموج",
         "keep", 0.6),
        ("وقفت فوق البرج أطالع البحر الواسع", "keep", 3.0),
        ("سمعت صوت جراد عند صخور الساحل", "keep", 0.6),
        ("سمعت صوت جندب عند صخور الساحل", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمنظار بيدي",
         "keep_stumble", 2.9),
        ("كان رقم الدرج أحد عشر", "propose_cut_retake", 0.6),
        ("كان رقم الدرج واحد وعشرين مو أحد عشر",
         "keep", 0.7),
        ("كنت أظن النور من المنارة", "keep", 0.6),
        ("طلع النور من القارب مو من المنارة", "keep", 2.6),
        ("حملت سلة السمك إلى البرج",
         "propose_cut_retake", 0.6),
        ("شلت سلة السمك إلى البرج", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("شفت وزة رمادية عند ساقية المزرعة",
     "شفت إوزة رمادية عند ساقية المزرعة", True, False),
    ("شفت جوادا بنيا عند بوابة المزرعة",
     "شفت حصانا بنيا عند بوابة المزرعة", True, False),
    ("كان معي ماجد عند باب المخزن",
     "كان معي راشد عند باب المخزن", True, False),
    ("ناديته باسم ماجد عند الرصيف",
     "لا ناديته باسم راشد مو ماجد", True, False),
    ("سمعت صوت بطة عند الساقية",
     "لا سمعت صوت بجعة عند الساقية مو بطة", True, False),
    ("دخلت المخزن قبل المغرب وشفت",
     "دخلت المخزن قبل المغرب ولمحت صناديق مكدسة",
     True, False),
    ("لقيت كوخا صغيرا آخر المزرعة",
     "وجدت بيتا صغيرا آخر المزرعة", True, False),
    ("وصلت السوق الساعة تسع بالليل",
     "لا وصلت السوق الساعة تسع الصبح مو بالليل",
     True, False),
    ("كان رقم الدرج أحد عشر",
     "كان رقم الدرج واحد وعشرين مو أحد عشر", True, False),
    ("سكرت شباك الدكان ورقدت",
     "أغلقت نافذة الدكان ونمت", True, False),
    ("حملت سلة السمك إلى البرج",
     "شلت سلة السمك إلى البرج", True, False),
    ("قعدت جنب باب المخزن أستنى أخوي",
     "جلست قرب باب المخزن أنتظر أخوي", True, False),
    ("كان الجو ملبد فوق المزرعة",
     "كان الجو غائم فوق المزرعة", True, False),
    ("سمعت صوتا غريبا ورا باب المخزن",
     "سمعت صوتا عجيبا ورا باب المخزن", True, False),
    ("وقفت عند سور المزرعة أطالع الطريق",
     "وقفت عند سور المزرعة أنظر الطريق", True, False),
    ("علقت المصباح فوق باب الدكان",
     "علقت الفانوس فوق باب الدكان", True, False),
    ("طفيت لمبة المخزن ونمت",
     "أطفأت نور المخزن ورقدت", True, False),
    ("جريت نحو الساقية وأنا خايف",
     "ركضت صوب الساقية وأنا خايف", True, False),
    ("شفت يربوعا صغيرا عند فتحة المخزن",
     "شفت وبرا صغيرا عند فتحة المخزن", False, True),
    ("سمعت صوت زنبور عند دكان العسل",
     "سمعت صوت يعسوب عند دكان العسل", False, True),
    ("لمحت حجلا صغيرا بين الزرع الأخضر",
     "لمحت سمانا صغيرا بين الزرع الأخضر", False, True),
    ("سمعت صوت جراد عند صخور الساحل",
     "سمعت صوت جندب عند صخور الساحل", False, True),
    ("حملت منظارا قديما إلى سطح البرج",
     "حملت مجهرا قديما إلى سطح البرج", False, True),
    ("زرت عند ماجد بعد صلاة المغرب",
     "زرت عند راشد بعد صلاة المغرب", False, True),
    ("مشيت مع ماجد نحو سوق الليل",
     "مشيت مع راشد نحو سوق الليل", False, True),
    ("شفت بطة رمادية عند الساقية",
     "شفت بجعة رمادية عند الساقية", False, True),
    ("شفت قطا أسودا عند الدكان",
     "شفت كلبا أسودا عند الدكان", False, True),
    ("كنت أظنها بطة عند الساقية",
     "طلعت بجعة عند الساقية مو بطة", False, True),
    ("ناديت ابن عمي من عند السوق",
     "ناديت ابن خالي من عند السوق", False, True),
    ("كان لون باب المخزن أخضر",
     "كان لون باب المخزن أصفر", False, True),
    ("كان جو المزرعة ضبابي والهواء بارد",
     "كان جو المزرعة مغبر والهواء حار", False, True),
    ("قابلته عند باب المخزن القديم",
     "قابلته عند باب المسجد القديم", False, True),
    ("طرقت باب المخزن أربع مرات",
     "طرقت باب المخزن تسع مرات", False, True),
    ("ما فتحت بوابة المزرعة ذيك الليلة",
     "فتحت بوابة المزرعة ذيك الليلة ووقفت", False, True),
    ("رجعنا إلى المزرعة يوم الأحد",
     "رجعنا إلى المزرعة يوم الأربعاء", False, True),
    ("شفت حجلا صغيرا عند سور المزرعة",
     "شفت سمانا صغيرا عند سور المزرعة", False, True),
]

GATE_SEQUENCES = [
    ("مجهول-مجهول-يبقى", [
        (0.0, 2.0, "شفت يربوعا صغيرا عند فتحة المخزن"),
        (2.5, 4.5, "شفت وبرا صغيرا عند فتحة المخزن")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي ماجد عند باب المخزن"),
        (2.5, 3.0, "لا لحظة مو راشد"),
        (3.5, 5.5, "كان معي راشد عند باب المخزن")], True),
    ("كشف-قصصي", [
        (0.0, 2.5, "كنت أظنها بطة عند الساقية"),
        (3.0, 5.5, "طلعت بجعة عند الساقية مو بطة")],
     False),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت المخزن قبل المغرب وشفت"),
        (2.5, 4.5,
         "دخلت المخزن قبل المغرب ولمحت صناديق مكدسة")],
     True),
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_animal": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_animal": True,
    "pairs_fp_lte_animal": True,
    "pairs_fn_lte_animal": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_animal": True,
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
    body = ("بصمة بوابة مرشح hybrid السادس عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات البرنامج النهائي وحالة "
            "البناء بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-السادس-عشر.py"),
               _sha("بوابة-مرشح-hybrid-السادس-عشر.py"),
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
    v3 = _load("gate16_v3", "تدريب-واقعي-أصعب.py")
    animal = _load("gate16_animal", "مرشح-حيوان-لاحق.py")
    cand = _load("gate16_sixteenth",
                 "مرشح-hybrid-السادس-عشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_animal", "ret_sixteenth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_animal, mae16 = [], []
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
        ev["retakes_animal"] = v3._retake_metrics(
            animal.detect_retakes_animal_later(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_sixteenth(sents)
        ev["retakes_sixteenth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["sixteenth_demoted"] = \
            det["sixteenth_demoted_proposals"]
        sil, _m = cand.propose_silence_sixteenth(
            data["realistic"])
        ev["silence_sixteenth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = animal.align_animal_later(
            script, data["realistic"])
        w16, _ = cand.align_sixteenth(
            script, data["realistic"])
        ev["alignment_animal"] = real.timing_metrics(wa, ref)
        ev["alignment_sixteenth"] = real.timing_metrics(
            w16, ref)
        ev["auto_delete_sixteenth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_animal", ev["retakes_animal"]),
                ("ret_sixteenth", ev["retakes_sixteenth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_sixteenth"]["hit"]
        sil_long += ev["silence_sixteenth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_sixteenth"].get("eaten_s", 0.0))
        mae_animal.append(ev["alignment_animal"]["mae_start_s"])
        mae16.append(ev["alignment_sixteenth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_sixteenth"]
        print(name, ev["retakes_animal"],
              ev["retakes_sixteenth"],
              ev["silence_sixteenth"],
              ev["alignment_sixteenth"]["mae_start_s"],
              flush=True)
    pairs_animal, _ = _pair_metrics(
        GATE_PAIRS, animal.pair_similarity_animal_later)
    pairs16, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_sixteenth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_sixteenth(sents)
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
        "plans_retakes_animal": agg["ret_animal"],
        "plans_retakes_sixteenth": agg["ret_sixteenth"],
        "pairs_animal": pairs_animal,
        "pairs_sixteenth": pairs16,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_animal": mae_animal,
        "align_mae_sixteenth": mae16,
        "align_mae_sixteenth_worst_s": max(mae16),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات سادس عشر بلا FN",
         agg["ret_sixteenth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_sixteenth"]),
        ("خطط محاولات سادس عشر بلا FP",
         agg["ret_sixteenth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_sixteenth"]),
        ("خطط F1 سادس عشر >= حيوان-لاحق",
         agg["ret_sixteenth"]["f1"] >= agg["ret_animal"]["f1"],
         [agg["ret_animal"], agg["ret_sixteenth"]]),
        ("أزواج TP سادس عشر >= 16/18",
         pairs16["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs16),
        ("أزواج FP سادس عشر <= 1/18",
         pairs16["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs16),
        ("أزواج سلبية شديدة FP=0",
         pairs16["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs16),
        ("أزواج TP سادس عشر >= حيوان-لاحق",
         pairs16["tp"] >= pairs_animal["tp"],
         [pairs_animal, pairs16]),
        ("أزواج FP سادس عشر <= حيوان-لاحق",
         pairs16["fp"] <= pairs_animal["fp"],
         [pairs_animal, pairs16]),
        ("أزواج FN سادس عشر <= حيوان-لاحق",
         pairs16["fn"] <= pairs_animal["fn"],
         [pairs_animal, pairs16]),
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
         max(mae16)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae16)),
        ("محاذاة سادس عشر = حيوان-لاحق حرفيًا (تفويض)",
         mae16 == mae_animal, [mae_animal, mae16]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid السادس عشر (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات حيوان/سادس عشر %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_animal"],
                ev["retakes_sixteenth"],
                ev["sixteenth_demoted"],
                ev["silence_sixteenth"],
                ev["alignment_sixteenth"]["mae_start_s"]))
    lines += ["أزواج حيوان-لاحق: %s" % pairs_animal,
              "أزواج سادس عشر: %s" % pairs16]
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
        "حدود: فورمانت/نص مركب لا راوٍ بشري موسوم، مرجع "
        "مجهول عارٍ بلا إطار مرجع صريح قد يمر، تصحيح صامت "
        "وحيد المرجع FN مراجعة لا قص، لا سماع/مشاهدة "
        "بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر؛ "
        "اقتراحات فقط باعتماد بشري "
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
        cand = _load("gate16_test",
                     "مرشح-hybrid-السادس-عشر.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
