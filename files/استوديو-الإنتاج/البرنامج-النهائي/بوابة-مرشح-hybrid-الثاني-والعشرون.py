#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الثاني-والعشرون.py — محتجزة جديدة
تمامًا لمرشح الثاني والعشرين (امتناع خانة مكان
متفقة الجنس فوق الحادي والعشرين). الخطط الأربع والأزواج
الـ36 والتسلسلات الخمس كُتبت لهذه البوابة فقط، بلا
تقاطع جمل مع بوابات سابقة ولا مع أمثلة المرشح
المكشوفة، ولم تُشغَّل عليها أي نسخة من المرشح قبل
تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 94631011 و94631127 و94631243
و94631361 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-الثاني-والعشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: الحادي والعشرون مقابل الثاني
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الثاني-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الثاني-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-الثاني-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "سوق-الليل": {"seed": 94631011, "lead": 1.3, "plan": [
        ("دخلت سوق الليل قبل العشاء وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت سوق الليل قبل العشاء ولمحت دكاكين مسكرة",
         "keep", 0.6),
        ("وقفت عند مدخل السوق", "keep", 3.0),
        ("شفت سنجاب صغير واقف عند مدخل السوق", "keep", 0.6),
        ("شفت قنفذ صغير واقف عند مدخل السوق", "keep", 0.7),
        ("رجعت لسوق قديم", "keep", 0.6),
        ("رجعت لمحطة قديمة", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والكشاف بيدي",
         "keep_stumble", 2.8),
        ("كان معي راشد عند مدخل السوق",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند مدخل السوق", "keep", 0.7),
        ("كنت أظن الصفير من الدكاكين", "keep", 0.6),
        ("طلع الصفير من المدخل مو من الدكاكين", "keep", 2.7),
        ("حملت صندوق الخشب إلى الدكان",
         "propose_cut_retake", 0.6),
        ("شلت صندوق الخشب إلى الدكان", "keep", 0.0)]},
    "نفق-الجبل": {"seed": 94631127, "lead": 1.4, "plan": [
        ("نزلت نفق الجبل بعد المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت نفق الجبل بعد المغرب وسمعت قطرات ماء",
         "keep", 0.6),
        ("جلست جنب فتحة النفق", "keep", 3.1),
        ("لمحت بومة رمادية جالسة جنب فتحة النفق",
         "keep", 0.6),
        ("لمحت غراب أسود جالس جنب فتحة النفق",
         "keep", 0.7),
        ("مررت بنفق طويل", "keep", 0.6),
        ("مررت بمغارة طويلة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمصباح بيدي",
         "keep_stumble", 2.9),
        ("وصلت النفق الساعة ثلاث بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت النفق الساعة ثلاث الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع القطرات من السقف", "keep", 0.6),
        ("القطرات كانت من الجدار مو من السقف", "keep", 2.6),
        ("سكرت باب النفق ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة النفق ونمت", "keep", 0.0)]},
    "برج-الساحل": {"seed": 94631243, "lead": 1.25, "plan": [
        ("صعدت برج الساحل قبل الفجر وشفت",
         "propose_cut_retake", 0.7),
        ("صعدت برج الساحل قبل الفجر ولمحت سفنا بعيدة",
         "keep", 0.6),
        ("وقفت عند سور البرج", "keep", 3.2),
        ("شفت ذئب رمادي واقف عند سور البرج", "keep", 0.6),
        ("شفت ضبع رمادي واقف عند سور البرج", "keep", 0.7),
        ("نمت ببرج عالي", "keep", 0.6),
        ("نمت بمنارة عالية", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والحقيبة بيدي",
         "keep_stumble", 2.8),
        ("ناديته باسم راشد مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم ماجد مرتين مو راشد", "keep", 0.7),
        ("حسبت الوميض من السفن", "keep", 0.6),
        ("اتضح أن الوميض من المنارة مو من السفن",
         "keep", 2.7),
        ("لقيت كوخ صغير ورا البرج",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا البرج", "keep", 0.0)]},
    "وادي-الهضبة": {"seed": 94631361, "lead": 1.35, "plan": [
        ("نزلت وادي الهضبة قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت وادي الهضبة قبل الظهر وسمعت صفير ريح",
         "keep", 0.6),
        ("وقفت عند ضفة الوادي", "keep", 3.0),
        ("سمعت صوت حجارة عند ضفة الوادي", "keep", 0.6),
        ("شفت سنجاب صغير واقف عند ضفة الوادي", "keep", 0.7),
        ("مشيت لوادي طويل", "keep", 0.6),
        ("مشيت لهضبة طويلة", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والكشاف بيدي",
         "keep_stumble", 2.9),
        ("كان معي راشد عند ضفة الوادي",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو ماجد", "keep_interjection", 0.5),
        ("كان معي ماجد عند ضفة الوادي", "keep", 0.7),
        ("كنت أظن الصفير من الأشجار", "keep", 0.6),
        ("طلع الصفير من الضفة مو من الأشجار", "keep", 2.6),
        ("طفيت لمبة الوادي ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور الوادي ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("لقيت وزة بيضاء عند مدخل السوق",
     "لقيت إوزة بيضاء عند مدخل السوق", True, False),
    ("لقيت جواد بني عند باب النفق",
     "لقيت حصان بني عند باب النفق", True, False),
    ("كان معي راشد عند ضفة الوادي",
     "كان معي ماجد عند ضفة الوادي", True, False),
    ("ناديته باسم راشد عند البرج",
     "لا ناديته باسم ماجد مو راشد", True, False),
    ("سمعت صوت بطة عند مدخل السوق",
     "لا سمعت صوت بجعة عند مدخل السوق مو بطة",
     True, False),
    ("دخلت نفق الجبل بعد العشاء وشفت",
     "دخلت نفق الجبل بعد العشاء ولمحت صخورا مبللة",
     True, False),
    ("لقيت كوخ صغير ورا البرج",
     "وجدت بيت صغير ورا البرج", True, False),
    ("وصلت المحطة الساعة ثلاث بالليل",
     "لا وصلت المحطة الساعة ثلاث الصبح مو بالليل",
     True, False),
    ("كان عدد الأعمدة اثنا عشر",
     "كان عدد الأعمدة واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب النفق ورقدت",
     "أغلقت بوابة النفق ونمت", True, False),
    ("حملت صندوق الخشب إلى الدكان",
     "شلت صندوق الخشب إلى الدكان", True, False),
    ("قعدت جنب سور البرج أستنى أخوي",
     "جلست قرب سور البرج أنتظر أخوي", True, False),
    ("شفت ذئب رمادي عند سور البرج",
     "لمحت ذئب رمادي عند سور البرج", True, False),
    ("سمعت صوتا غريبا ورا باب النفق",
     "سمعت صوتا عجيبا ورا باب النفق", True, False),
    ("وقفت عند ضفة الوادي أطالع الماء",
     "وقفت عند ضفة الوادي أنظر الماء", True, False),
    ("علقت مصباح قديم فوق باب السوق",
     "علقت فانوس قديم فوق باب السوق", True, False),
    ("طفيت لمبة الوادي ونمت",
     "أطفأت نور الوادي ورقدت", True, False),
    ("مشيت بسرعة نحو فتحة النفق",
     "مشيت بهدوء نحو فتحة النفق", True, False),
    ("رجعت لسوق قديم",
     "رجعت لمحطة قديمة", False, True),
    ("مررت بنفق طويل",
     "مررت بمغارة طويلة", False, True),
    ("نمت ببرج عالي",
     "نمت بمنارة عالية", False, True),
    ("مشيت لوادي طويل",
     "مشيت لهضبة طويلة", False, True),
    ("وصلت لمرفأ قديم",
     "وصلت لسفينة قديمة", False, True),
    ("أقمت بفندق قديم",
     "أقمت بشقة قديمة", False, True),
    ("رحت إلى سوق قديم",
     "رحت إلى محطة قديمة", False, True),
    ("وقفت عند باب نفق طويل",
     "وقفت عند باب مغارة طويلة", False, True),
    ("رجعت لسوق قديم",
     "رجعت لمحطة قديمة مرة", False, True),
    ("دخلت من باب سوق ضيق",
     "دخلت من باب محطة ضيق", False, True),
    ("وقفت عند سور محطة عالي",
     "وقفت عند سور سوق عالي", False, True),
    ("وقفت عند مدخل السوق",
     "شفت أرنب صغير واقف عند مدخل السوق", False, True),
    ("جلست جنب فتحة النفق",
     "لمحت بومة رمادية جالسة جنب فتحة النفق",
     False, True),
    ("لقيت سنجاب صغير عند ضفة الوادي",
     "لقيت قنفذ صغير عند ضفة الوادي", False, True),
    ("شفت ذئب رمادي عند سور البرج",
     "شفت ضبع رمادي عند سور البرج", False, True),
    ("ناديت ابن عمي من عند السوق",
     "ناديت ابن خالي من عند السوق", False, True),
    ("كان لون باب النفق أخضر",
     "كان لون باب النفق أصفر", False, True),
    ("كنت أظنها بطة عند المحطة",
     "طلعت بجعة عند المحطة مو بطة", False, True),
]

GATE_SEQUENCES = [
    ("خانة-متفقة-الجنس-تبقى", [
        (0.0, 2.0, "رجعت لسوق قديم"),
        (2.5, 4.5, "رجعت لمحطة قديمة")],
     False),
    ("خانة-ب-تبقى", [
        (0.0, 2.0, "نمت ببرج عالي"),
        (2.5, 4.5, "نمت بمنارة عالية")],
     False),
    ("حشو-إدراكي-يبقى", [
        (0.0, 2.0, "وقفت عند مدخل السوق"),
        (5.0, 7.0, "شفت أرنب صغير واقف عند مدخل السوق"),
        (7.6, 9.6, "شفت ثعلب صغير واقف عند مدخل السوق")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي راشد عند ضفة الوادي"),
        (2.5, 3.0, "لا لحظة مو ماجد"),
        (3.5, 5.5, "كان معي ماجد عند ضفة الوادي")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "دخلت نفق الجبل بعد العشاء وشفت"),
        (2.5, 4.5,
         "دخلت نفق الجبل بعد العشاء ولمحت صخورا مبللة")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_first": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_first": True,
    "pairs_fp_lte_twenty_first": True,
    "pairs_fn_lte_twenty_first": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twenty_first": True,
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
    body = ("بصمة بوابة مرشح hybrid الثاني والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الثاني-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-الثاني-والعشرون.py"),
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
    v3 = _load("gate22_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate22_twenty_first",
                "مرشح-hybrid-الحادي-والعشرون.py")
    cand = _load("gate22_twenty_second",
                 "مرشح-hybrid-الثاني-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_first", "ret_twenty_second")}
    sil_hit = sil_long = 0
    sil_eaten_max = 0.0
    mae_prev, mae22 = [], []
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
        ev["retakes_twenty_first"] = v3._retake_metrics(
            prev.detect_retakes_twenty_first(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_second(sents)
        ev["retakes_twenty_second"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_second_demoted"] = \
            det["twenty_second_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_second(
            data["realistic"])
        ev["silence_twenty_second"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_first(
            script, data["realistic"])
        w17, _ = cand.align_twenty_second(
            script, data["realistic"])
        ev["alignment_twenty_first"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_second"] = real.timing_metrics(
            w17, ref)
        ev["auto_delete_twenty_second"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_first", ev["retakes_twenty_first"]),
                ("ret_twenty_second", ev["retakes_twenty_second"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_second"]["hit"]
        sil_long += ev["silence_twenty_second"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_second"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twenty_first"]["mae_start_s"])
        mae22.append(ev["alignment_twenty_second"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_second"]
        print(name, ev["retakes_twenty_first"],
              ev["retakes_twenty_second"],
              ev["silence_twenty_second"],
              ev["alignment_twenty_second"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_first)
    pairs17, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_second)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_second(sents)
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
        "plans_retakes_twenty_first": agg["ret_twenty_first"],
        "plans_retakes_twenty_second": agg["ret_twenty_second"],
        "pairs_twenty_first": pairs_prev,
        "pairs_twenty_second": pairs17,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_first": mae_prev,
        "align_mae_twenty_second": mae22,
        "align_mae_twenty_second_worst_s": max(mae22),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات ثانٍ وعشرون بلا FN",
         agg["ret_twenty_second"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_second"]),
        ("خطط محاولات ثانٍ وعشرون بلا FP",
         agg["ret_twenty_second"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_second"]),
        ("خطط F1 ثانٍ وعشرون >= حادي وعشرون",
         agg["ret_twenty_second"]["f1"] >= agg["ret_twenty_first"]["f1"],
         [agg["ret_twenty_first"], agg["ret_twenty_second"]]),
        ("أزواج TP ثانٍ وعشرون >= 16/18",
         pairs17["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs17),
        ("أزواج FP ثانٍ وعشرون <= 1/18",
         pairs17["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs17),
        ("أزواج سلبية شديدة FP=0",
         pairs17["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs17),
        ("أزواج TP ثانٍ وعشرون >= حادي وعشرون",
         pairs17["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs17]),
        ("أزواج FP ثانٍ وعشرون <= حادي وعشرون",
         pairs17["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs17]),
        ("أزواج FN ثانٍ وعشرون <= حادي وعشرون",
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
         max(mae22)
         <= CRITERIA["align_plans_mae_worst_max_s"],
         max(mae22)),
        ("محاذاة ثانٍ وعشرون = حادي وعشرون حرفيًا (تفويض)",
         mae22 == mae_prev, [mae_prev, mae22]),
        ("لا حذف آلي", auto_any is False, auto_any),
        ("مراجعة بقص صفري دائمًا",
         review_nonzero
         <= CRITERIA["review_nonzero_cut_max"],
         review_nonzero)]
    passed = sum(ok for _, ok, _ in checks)
    errors = [r for r in pair_rows
              if r["pred"] != r["retake"]]
    lines = [
        "تقرير بوابة مرشح hybrid الثاني والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات حادي وعشرون/ثانٍ وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twenty_first"],
                ev["retakes_twenty_second"],
                ev["twenty_second_demoted"],
                ev["silence_twenty_second"],
                ev["alignment_twenty_second"]["mae_start_s"]))
    lines += ["أزواج حادي وعشرون: %s" % pairs_prev,
              "أزواج ثانٍ وعشرون: %s" % pairs17]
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
        cand = _load("gate22_test",
                     "مرشح-hybrid-الثاني-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
