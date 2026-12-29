#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-السابع-عشر.py — محتجزة جديدة تمامًا
لمرشح السابع عشر (امتناع مرجع مجهول عارٍ فوق السادس
عشر). الخطط الأربع والأزواج الـ36 والتسلسلات الأربع
كُتبت لهذه البوابة فقط، بلا تقاطع جمل مع بوابات سابقة
ولا مع أمثلة المرشح المكشوفة، ولم تُشغَّل عليها أي نسخة
من المرشح قبل تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 81420517 و81420629 و81420731
و81420843 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-السابع-عشر-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: السادس عشر مقابل
السابع عشر. قرار الفرض: لا يُفرض افتراضيًا أبدًا حتى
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
    HERE, "نتائج-بوابة-مرشح-hybrid-السابع-عشر.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-السابع-عشر.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-السابع-عشر-قبل-التشغيل.txt")

GATE_PLANS = {
    "مطبعة-الحارة": {"seed": 81420517, "lead": 1.3, "plan": [
        ("دخلت المطبعة قبل الفجر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت المطبعة قبل الفجر ولمحت أوراق متراكمة",
         "keep", 0.6),
        ("مشيت بين الرفوف أشم ريحة الحبر", "keep", 3.0),
        ("لقيت نيص صغير عند ركن المطبعة", "keep", 0.6),
        ("لقيت ضربان صغير عند ركن المطبعة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمفتاح بيدي",
         "keep_stumble", 2.8),
        ("كان معي طارق عند باب المطبعة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو زياد", "keep_interjection", 0.5),
        ("كان معي زياد عند باب المطبعة", "keep", 0.7),
        ("كنت أظن الصوت من الرفوف", "keep", 0.6),
        ("طلع الصوت من السطح مو من الرفوف", "keep", 2.7),
        ("طفيت لمبة المطبعة ونمت", "propose_cut_retake", 0.6),
        ("أطفأت نور المطبعة ورقدت", "keep", 0.0)]},
    "بئر-الضيعة": {"seed": 81420629, "lead": 1.4, "plan": [
        ("نزلت عند البئر قبل الشروق وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت عند البئر قبل الشروق وسمعت خرير خفيف",
         "keep", 0.6),
        ("قعدت جنب حافة البئر أطالع الماء", "keep", 3.1),
        ("حطيت منظار قديم فوق حجر البئر", "keep", 0.6),
        ("حطيت مجهر قديم فوق حجر البئر", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والسلة بيدي",
         "keep_stumble", 2.9),
        ("وصلت البئر الساعة ست بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت البئر الساعة ست الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الخرير من الحافة", "keep", 0.6),
        ("الخرير كان من القاع مو من الحافة", "keep", 2.6),
        ("سكرت باب الحوش ورقدت", "propose_cut_retake", 0.6),
        ("أغلقت بوابة الحوش ونمت", "keep", 0.0)]},
    "مكتبة-المدرسة": {"seed": 81420731, "lead": 1.25, "plan": [
        ("دخلت المكتبة بعد الظهر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت المكتبة بعد الظهر ولمحت رفوف عالية",
         "keep", 0.6),
        ("مشيت بين الرفوف أدور كتاب قديم", "keep", 3.2),
        ("رجعت لبيت طارق بعد صلاة المغرب", "keep", 0.6),
        ("رجعت لبيت زياد بعد صلاة المغرب", "keep", 0.7),
        ("سكت مكاني سكت مكاني والعصا بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم طارق مرتين", "propose_cut_retake", 0.6),
        ("لا ناديته باسم زياد مرتين مو طارق", "keep", 0.7),
        ("حسبت الهمس من الرفوف", "keep", 0.6),
        ("اتضح أن الهمس من الشباك مو من الرفوف",
         "keep", 2.7),
        ("لقيت كوخ صغير ورا المكتبة",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا المكتبة", "keep", 0.0)]},
    "محطة-القطار": {"seed": 81420843, "lead": 1.35, "plan": [
        ("وصلت المحطة قبل الغروب وسمعت",
         "propose_cut_retake", 0.7),
        ("وصلت المحطة قبل الغروب وسمعت صفير بعيد",
         "keep", 0.6),
        ("وقفت على رصيف المحطة أطالع السكة", "keep", 3.0),
        ("نيص صغير واقف عند رصيف المحطة", "keep", 0.6),
        ("ضربان صغير واقف عند رصيف المحطة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمنظار بيدي",
         "keep_stumble", 2.9),
        ("كان عدد المقاعد أحد عشر", "propose_cut_retake", 0.6),
        ("كان عدد المقاعد واحد وعشرين مو أحد عشر",
         "keep", 0.7),
        ("كنت أظن الصفير من القطار", "keep", 0.6),
        ("طلع الصفير من المصنع مو من القطار", "keep", 2.6),
        ("حملت حقيبة السفر إلى الرصيف",
         "propose_cut_retake", 0.6),
        ("شلت حقيبة السفر إلى الرصيف", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("لقيت وزة بيضاء عند حافة البئر",
     "لقيت إوزة بيضاء عند حافة البئر", True, False),
    ("لقيت جواد بني عند باب المطبعة",
     "لقيت حصان بني عند باب المطبعة", True, False),
    ("كان معي طارق عند باب المطبعة",
     "كان معي زياد عند باب المطبعة", True, False),
    ("ناديته باسم طارق عند الرصيف",
     "لا ناديته باسم زياد مو طارق", True, False),
    ("سمعت صوت بطة عند البئر",
     "لا سمعت صوت بجعة عند البئر مو بطة", True, False),
    ("دخلت المكتبة بعد الظهر وشفت",
     "دخلت المكتبة بعد الظهر ولمحت رفوف عالية",
     True, False),
    ("لقيت كوخ صغير ورا المكتبة",
     "وجدت بيت صغير ورا المكتبة", True, False),
    ("وصلت البئر الساعة ست بالليل",
     "لا وصلت البئر الساعة ست الصبح مو بالليل",
     True, False),
    ("كان عدد المقاعد أحد عشر",
     "كان عدد المقاعد واحد وعشرين مو أحد عشر", True, False),
    ("سكرت باب الحوش ورقدت",
     "أغلقت بوابة الحوش ونمت", True, False),
    ("حملت حقيبة السفر إلى الرصيف",
     "شلت حقيبة السفر إلى الرصيف", True, False),
    ("قعدت جنب باب المطبعة أستنى أخوي",
     "جلست قرب باب المطبعة أنتظر أخوي", True, False),
    ("كان الجو ملبد فوق المحطة",
     "كان الجو غائم فوق المحطة", True, False),
    ("سمعت صوتا غريبا ورا رفوف المكتبة",
     "سمعت صوتا عجيبا ورا رفوف المكتبة", True, False),
    ("وقفت عند رصيف المحطة أطالع السكة",
     "وقفت عند رصيف المحطة أنظر السكة", True, False),
    ("علقت مصباح قديم فوق باب المطبعة",
     "علقت فانوس قديم فوق باب المطبعة", True, False),
    ("طفيت لمبة المكتبة ونمت",
     "أطفأت نور المكتبة ورقدت", True, False),
    ("مشيت بسرعة نحو رصيف المحطة",
     "مشيت بهدوء نحو رصيف المحطة", True, False),
    ("لقيت نيص صغير عند ركن المطبعة",
     "لقيت ضربان صغير عند ركن المطبعة", False, True),
    ("حطيت منظار قديم فوق حجر البئر",
     "حطيت مجهر قديم فوق حجر البئر", False, True),
    ("رجعت لبيت طارق بعد صلاة المغرب",
     "رجعت لبيت زياد بعد صلاة المغرب", False, True),
    ("نيص صغير واقف عند رصيف المحطة",
     "ضربان صغير واقف عند رصيف المحطة", False, True),
    ("طلع نيص من تحت رفوف المكتبة",
     "طلع ضربان من تحت رفوف المكتبة", False, True),
    ("دخلت من باب قبو ضيق",
     "دخلت من باب سرداب ضيق", False, True),
    ("كان نيص واقف عند حافة البئر",
     "كان ضربان واقف عند حافة البئر", False, True),
    ("رفعت منظار قديم من فوق الرف",
     "رفعت مجهر قديم من فوق الرف", False, True),
    ("لقيت بطة رمادية عند حافة البئر",
     "لقيت بجعة رمادية عند حافة البئر", False, True),
    ("لقيت قط أسود عند باب المطبعة",
     "لقيت كلب أسود عند باب المطبعة", False, True),
    ("كنت أظنها بطة عند البئر",
     "طلعت بجعة عند البئر مو بطة", False, True),
    ("ناديت ابن عمي من عند المحطة",
     "ناديت ابن خالي من عند المحطة", False, True),
    ("كان لون باب المطبعة أخضر",
     "كان لون باب المطبعة أصفر", False, True),
    ("كان جو المحطة ضبابي والهواء بارد",
     "كان جو المحطة مغبر والهواء حار", False, True),
    ("قابلته عند باب المطبعة القديم",
     "قابلته عند باب المكتبة القديم", False, True),
    ("طرقت باب المكتبة أربع مرات",
     "طرقت باب المكتبة تسع مرات", False, True),
    ("ما فتحت بوابة المحطة ذيك الليلة",
     "فتحت بوابة المحطة ذيك الليلة ووقفت", False, True),
    ("رجعنا إلى المكتبة يوم الأحد",
     "رجعنا إلى المكتبة يوم الأربعاء", False, True),
]

GATE_SEQUENCES = [
    ("مرجع-عارٍ-يبقى", [
        (0.0, 2.0, "لقيت نيص صغير عند ركن المطبعة"),
        (2.5, 4.5, "لقيت ضربان صغير عند ركن المطبعة")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي طارق عند باب المطبعة"),
        (2.5, 3.0, "لا لحظة مو زياد"),
        (3.5, 5.5, "كان معي زياد عند باب المطبعة")], True),
    ("كشف-قصصي", [
        (0.0, 2.5, "كنت أظنها بطة عند البئر"),
        (3.0, 5.5, "طلعت بجعة عند البئر مو بطة")],
     False),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت المكتبة بعد الظهر وشفت"),
        (2.5, 4.5,
         "دخلت المكتبة بعد الظهر ولمحت رفوف عالية")],
     True),
]

CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_sixteenth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_sixteenth": True,
    "pairs_fp_lte_sixteenth": True,
    "pairs_fn_lte_sixteenth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_sixteenth": True,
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
    body = ("بصمة بوابة مرشح hybrid السابع عشر المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-السابع-عشر.py"),
               _sha("بوابة-مرشح-hybrid-السابع-عشر.py"),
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
    v3 = _load("gate17_v3", "تدريب-واقعي-أصعب.py")
    six = _load("gate17_sixteenth",
                "مرشح-hybrid-السادس-عشر.py")
    cand = _load("gate17_seventeenth",
                 "مرشح-hybrid-السابع-عشر.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_sixteenth", "ret_seventeenth")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_six, mae17 = [], []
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
        ev["retakes_sixteenth"] = v3._retake_metrics(
            six.detect_retakes_sixteenth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_seventeenth(sents)
        ev["retakes_seventeenth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["seventeenth_demoted"] = \
            det["seventeenth_demoted_proposals"]
        sil, _m = cand.propose_silence_seventeenth(
            data["realistic"])
        ev["silence_seventeenth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = six.align_sixteenth(
            script, data["realistic"])
        w17, _ = cand.align_seventeenth(
            script, data["realistic"])
        ev["alignment_sixteenth"] = real.timing_metrics(wa, ref)
        ev["alignment_seventeenth"] = real.timing_metrics(
            w17, ref)
        ev["auto_delete_seventeenth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_sixteenth", ev["retakes_sixteenth"]),
                ("ret_seventeenth", ev["retakes_seventeenth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_seventeenth"]["hit"]
        sil_long += ev["silence_seventeenth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_seventeenth"].get("eaten_s", 0.0))
        mae_six.append(ev["alignment_sixteenth"]["mae_start_s"])
        mae17.append(ev["alignment_seventeenth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_seventeenth"]
        print(name, ev["retakes_sixteenth"],
              ev["retakes_seventeenth"],
              ev["silence_seventeenth"],
              ev["alignment_seventeenth"]["mae_start_s"],
              flush=True)
    pairs_six, _ = _pair_metrics(
        GATE_PAIRS, six.pair_similarity_sixteenth)
    pairs17, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_seventeenth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_seventeenth(sents)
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
        "plans_retakes_sixteenth": agg["ret_sixteenth"],
        "plans_retakes_seventeenth": agg["ret_seventeenth"],
        "pairs_sixteenth": pairs_six,
        "pairs_seventeenth": pairs17,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_sixteenth": mae_six,
        "align_mae_seventeenth": mae17,
        "align_mae_seventeenth_worst_s": max(mae17),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات سابع عشر بلا FN",
         agg["ret_seventeenth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_seventeenth"]),
        ("خطط محاولات سابع عشر بلا FP",
         agg["ret_seventeenth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_seventeenth"]),
        ("خطط F1 سابع عشر >= سادس عشر",
         agg["ret_seventeenth"]["f1"] >= agg["ret_sixteenth"]["f1"],
         [agg["ret_sixteenth"], agg["ret_seventeenth"]]),
        ("أزواج TP سابع عشر >= 16/18",
         pairs17["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs17),
        ("أزواج FP سابع عشر <= 1/18",
         pairs17["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs17),
        ("أزواج سلبية شديدة FP=0",
         pairs17["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs17),
        ("أزواج TP سابع عشر >= سادس عشر",
         pairs17["tp"] >= pairs_six["tp"],
         [pairs_six, pairs17]),
        ("أزواج FP سابع عشر <= سادس عشر",
         pairs17["fp"] <= pairs_six["fp"],
         [pairs_six, pairs17]),
        ("أزواج FN سابع عشر <= سادس عشر",
         pairs17["fn"] <= pairs_six["fn"],
         [pairs_six, pairs17]),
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
        ("محاذاة سابع عشر = سادس عشر حرفيًا (تفويض)",
         mae17 == mae_six, [mae_six, mae17]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid السابع عشر (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات سادس عشر/سابع عشر %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_sixteenth"],
                ev["retakes_seventeenth"],
                ev["seventeenth_demoted"],
                ev["silence_seventeenth"],
                ev["alignment_seventeenth"]["mae_start_s"]))
    lines += ["أزواج سادس عشر: %s" % pairs_six,
              "أزواج سابع عشر: %s" % pairs17]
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
        "عارٍ بصيغة صفة/اسم فاعل خبري أو ببادئة جر أو بعد "
        "اسم معرّف قد يمر، تصحيح صامت وحيد المرجع العاري "
        "FN مراجعة لا قص، لا سماع/مشاهدة بشرية ولا فحص "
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
        cand = _load("gate17_test",
                     "مرشح-hybrid-السابع-عشر.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
