#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الخامس-والعشرون.py — محتجزة جديدة
تمامًا لمرشح الخامس والعشرين (امتناع خانة مكان
باتفاق جنس غير قياسي أفعل/فعلاء وفعلى فوق الرابع والعشرين). الخطط الأربع والأزواج
الـ36 والتسلسلات الخمس كُتبت لهذه البوابة فقط، بلا
تقاطع جمل مع بوابات سابقة ولا مع أمثلة المرشح
المكشوفة، ولم تُشغَّل عليها أي نسخة من المرشح قبل
تثبيت هذا الملف وبصمته.
البذور جديدة تمامًا: خطط 59381011 و59381127 و59381243
و59381361 (بحث في ملفات المشروع قبل الكتابة: لا ظهور
لأي منها). المعايير CRITERIA معلنة هنا قبل التشغيل،
وبصمة SHA-256 للخطط+الأزواج+التسلسلات+المعايير وبصمتا
المرشح والبوابة تُحفظ في
بصمة-بوابة-مرشح-hybrid-الخامس-والعشرون-قبل-التشغيل.txt
قبل التشغيل؛ أي تعديل لاحق يغيّر البصمة ويُلزم بوابة
جديدة ببيانات جديدة، وتُشغَّل البوابة مرة واحدة فقط.
المقارنة على نفس الخام الموسوم: الرابع والعشرون مقابل الخامس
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الخامس-والعشرون.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الخامس-والعشرون.txt")
FINGERPRINT_TXT = os.path.join(
    HERE,
    "بصمة-بوابة-مرشح-hybrid-الخامس-والعشرون-قبل-التشغيل.txt")

GATE_PLANS = {
    "برج-الماء": {"seed": 59381011, "lead": 1.3, "plan": [
        ("صعدت برج الماء قبل الغروب وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت برج الماء قبل الغروب وسمعت خبط حديد",
         "keep", 0.6),
        ("وقفت عند خزان البرج", "keep", 3.0),
        ("شفت غراب أسود واقف عند خزان البرج", "keep", 0.6),
        ("شفت بومة رمادية واقفة عند خزان البرج", "keep", 0.7),
        ("رجعت لمعملي جنب البرج أبيض", "keep", 0.6),
        ("رجعت لمكتبتي جنب البرج بيضاء", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والسلم بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند خزان البرج",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو طارق", "keep_interjection", 0.5),
        ("كان معي طارق عند خزان البرج", "keep", 0.7),
        ("كنت أظن الخبط من الخزان", "keep", 0.6),
        ("طلع الخبط من السلم مو من الخزان", "keep", 2.7),
        ("حملت صندوق العدة إلى البرج",
         "propose_cut_retake", 0.6),
        ("شلت صندوق العدة إلى البرج", "keep", 0.0)]},
    "محطة-الضخ": {"seed": 59381127, "lead": 1.4, "plan": [
        ("دخلت محطة الضخ قبل الفجر ولمحت",
         "propose_cut_retake", 0.7),
        ("دخلت محطة الضخ قبل الفجر ولمحت وميض أزرق",
         "keep", 0.6),
        ("جلست جنب مضخة المحطة", "keep", 3.1),
        ("لمحت قط رمادي جالس جنب مضخة المحطة",
         "keep", 0.6),
        ("لمحت كلب بني واقف جنب مضخة المحطة",
         "keep", 0.7),
        ("مررت بمخزن ورا المحطة أسود", "keep", 0.6),
        ("مررت بورشة ورا المحطة سوداء", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والمفتاح بيدي",
         "keep_stumble", 2.9),
        ("وصلت المحطة الساعة خمس بالليل",
         "propose_cut_retake", 0.8),
        ("لا وصلت المحطة الساعة خمس الصبح مو بالليل",
         "keep", 0.6),
        ("كنت أتوقع الوميض من المضخة", "keep", 0.6),
        ("اتضح أن الوميض من الباب مو من المضخة",
         "keep", 2.6),
        ("وقفت أطالع عدادات الضغط", "keep", 0.6),
        ("سكرت باب المحطة ورقدت",
         "propose_cut_retake", 0.6),
        ("أغلقت بوابة المحطة ونمت", "keep", 0.0)]},
    "مطحن-القمح": {"seed": 59381243, "lead": 1.25, "plan": [
        ("دخلت مطحن القمح قبل الظهر وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت مطحن القمح قبل الظهر وسمعت طحن حبوب",
         "keep", 0.6),
        ("وقفت عند حجر المطحن", "keep", 3.2),
        ("شفت بطة بيضاء عند قناة المطحن", "keep", 0.6),
        ("شفت بجعة بيضاء عند قناة المطحن", "keep", 0.7),
        ("سكنت بقبوي في آخر الدار أخضر", "keep", 0.6),
        ("سكنت بغرفتي في آخر الدار خضراء", "keep", 0.7),
        ("ثبت مكاني ثبت مكاني والكيس بيدي",
         "keep_stumble", 2.9),
        ("ناديته باسم سالم مرتين",
         "propose_cut_retake", 0.6),
        ("لا ناديته باسم طارق مرتين مو سالم", "keep", 0.7),
        ("حسبت الطحن من الحجر", "keep", 0.6),
        ("اتضح أن الطحن من السير مو من الحجر",
         "keep", 2.7),
        ("مشيت بين أكياس القمح", "keep", 0.6),
        ("لقيت كوخ صغير ورا المطحن",
         "propose_cut_retake", 0.6),
        ("وجدت بيت صغير ورا المطحن", "keep", 0.0)]},
    "منارة-الشاطئ": {"seed": 59381361, "lead": 1.35, "plan": [
        ("صعدت منارة الشاطئ بعد العشاء وسمعت",
         "propose_cut_retake", 0.7),
        ("صعدت منارة الشاطئ بعد العشاء وسمعت صفير ريح",
         "keep", 0.6),
        ("وقفت عند عدسة المنارة", "keep", 3.0),
        ("سمعت صوت موج عند عدسة المنارة", "keep", 0.6),
        ("شفت نورس أبيض واقف عند عدسة المنارة", "keep", 0.7),
        ("وصلت لميناء في آخر الرصيف أصفر", "keep", 0.6),
        ("وصلت لسفينة في آخر الرصيف صفراء", "keep", 0.7),
        ("لزمت مكاني لزمت مكاني والمجداف بيدي",
         "keep_stumble", 2.9),
        ("كان معي سالم عند عدسة المنارة",
         "propose_cut_retake", 0.6),
        ("لا لحظة مو طارق", "keep_interjection", 0.5),
        ("كان معي طارق عند عدسة المنارة", "keep", 0.7),
        ("كنت أظن الصفير من العدسة", "keep", 0.6),
        ("طلع الصفير من الباب مو من العدسة", "keep", 2.6),
        ("طفيت لمبة المنارة ونمت",
         "propose_cut_retake", 0.6),
        ("أطفأت نور المنارة ورقدت", "keep", 0.0)]},
}

GATE_PAIRS = [
    ("كان معي سالم عند خزان البرج",
     "كان معي طارق عند خزان البرج", True, False),
    ("ناديته باسم سالم عند المطحن",
     "لا ناديته باسم طارق مو سالم", True, False),
    ("سمعت صوت بطة عند قناة المطحن",
     "لا سمعت صوت بجعة عند قناة المطحن مو بطة",
     True, False),
    ("صعدت برج الماء بعد الغروب وسمعت",
     "صعدت برج الماء بعد الغروب وسمعت خبط حديد",
     True, False),
    ("لقيت كوخ صغير ورا المطحن",
     "وجدت بيت صغير ورا المطحن", True, False),
    ("وصلت المحطة الساعة خمس بالليل",
     "لا وصلت المحطة الساعة خمس الصبح مو بالليل",
     True, False),
    ("كان عدد الأكياس اثنا عشر",
     "كان عدد الأكياس واحد وعشرين مو اثنا عشر",
     True, False),
    ("سكرت باب المحطة ورقدت",
     "أغلقت بوابة المحطة ونمت", True, False),
    ("حملت صندوق العدة إلى البرج",
     "شلت صندوق العدة إلى البرج", True, False),
    ("قعدت جنب خزان البرج أستنى أخوي",
     "جلست قرب خزان البرج أنتظر أخوي", True, False),
    ("شفت غراب أسود عند مضخة المحطة",
     "لمحت غراب أسود عند مضخة المحطة", True, False),
    ("سمعت صوتا غريبا ورا باب المنارة",
     "سمعت صوتا عجيبا ورا باب المنارة", True, False),
    ("وقفت عند خزان البرج أطالع الحقول",
     "وقفت عند خزان البرج أنظر الحقول", True, False),
    ("علقت مصباح قديم فوق باب المحطة",
     "علقت فانوس قديم فوق باب المحطة", True, False),
    ("طفيت لمبة المنارة ونمت",
     "أطفأت نور المنارة ورقدت", True, False),
    ("مشيت بسرعة نحو خزان البرج",
     "مشيت بهدوء نحو خزان البرج", True, False),
    ("رجعت لبيت في آخر الحي أبيض",
     "رجعت لدار في آخر الحي بيضاء", True, False),
    ("دخلت مخزن شفت فيه عامل طويل",
     "دخلت ورشة شفت فيها عامل طويلة", True, False),
    ("رجعت لمعملي جنب البرج أبيض",
     "رجعت لمكتبتي جنب البرج بيضاء", False, True),
    ("مررت بمخزن ورا المحطة أسود",
     "مررت بورشة ورا المحطة سوداء", False, True),
    ("سكنت بقبوي في آخر الدار أخضر",
     "سكنت بغرفتي في آخر الدار خضراء", False, True),
    ("وصلت لميناء في آخر الرصيف أصفر",
     "وصلت لسفينة في آخر الرصيف صفراء", False, True),
    ("دخلت المعمل في آخر الحي الأبيض",
     "دخلت المكتبة في آخر الحي البيضاء", False, True),
    ("وقفت عند باب معمل في الحي أزرق",
     "وقفت عند باب مكتبة في الحي زرقاء", False, True),
    ("رجعت لمكتبتي جنب البرج بيضاء",
     "رجعت لمعملي جنب البرج أبيض", False, True),
    ("مررت بمخزن كبير ورا المطحن أسود",
     "مررت بورشة كبيرة ورا المطحن سوداء", False, True),
    ("نزلت لقبو تحت المطحن أخضر بالليل",
     "نزلت لغرفة تحت المطحن خضراء بالليل", False, True),
    ("مشيت لبرج فوق التل أبيض",
     "مشيت لمنارة فوق التل بيضاء", False, True),
    ("وقفت عند معمل جنب المحطة أصفر",
     "وقفت عند مكتبة جنب المحطة صفراء", False, True),
    ("رحت إلى مخزني ورا المطحن أزرق",
     "رحت إلى ورشتي ورا المطحن زرقاء", False, True),
    ("وقفت عند خزان البرج",
     "شفت أرنب صغير واقف عند خزان البرج", False, True),
    ("جلست جنب مضخة المحطة",
     "لمحت بومة رمادية جالسة جنب مضخة المحطة",
     False, True),
    ("لقيت سنجاب صغير عند حجر المطحن",
     "لقيت قنفذ صغير عند حجر المطحن", False, True),
    ("شفت ذئب رمادي عند مضخة المحطة",
     "شفت ضبع رمادي عند مضخة المحطة", False, True),
    ("ناديت ابن عمي من عند البرج",
     "ناديت ابن خالي من عند البرج", False, True),
    ("كنت أظنها بطة عند المطحن",
     "طلعت بجعة عند المطحن مو بطة", False, True),
]

GATE_SEQUENCES = [
    ("خانة-غير-قياسية-تبقى", [
        (0.0, 2.0, "رجعت لمعملي جنب البرج أبيض"),
        (2.5, 4.5, "رجعت لمكتبتي جنب البرج بيضاء")],
     False),
    ("خانة-مختلطة-تبقى", [
        (0.0, 2.0, "مررت بمخزن كبير ورا المطحن أسود"),
        (2.5, 4.5, "مررت بورشة كبيرة ورا المطحن سوداء")],
     False),
    ("حشو-إدراكي-يبقى", [
        (0.0, 2.0, "وقفت عند خزان البرج"),
        (5.0, 7.0, "شفت أرنب صغير واقف عند خزان البرج"),
        (7.6, 9.6, "شفت ثعلب صغير واقف عند خزان البرج")],
     False),
    ("تصحيح-اسم-علم", [
        (0.0, 2.0, "كان معي سالم عند عدسة المنارة"),
        (2.5, 3.0, "لا لحظة مو طارق"),
        (3.5, 5.5, "كان معي طارق عند عدسة المنارة")], True),
    ("محاولة-ناقصة", [
        (0.0, 2.0, "صعدت برج الماء بعد الغروب وسمعت"),
        (2.5, 4.5,
         "صعدت برج الماء بعد الغروب وسمعت خبط حديد")],
     True),
]


CRITERIA = {
    "plans_fn_max": 0, "plans_fp_max": 0,
    "plans_f1_gte_twenty_fourth": True,
    "pairs_tp_min_of_18": 16, "pairs_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_tp_gte_twenty_fourth": True,
    "pairs_fp_lte_twenty_fourth": True,
    "pairs_fn_lte_twenty_fourth": True,
    "sequences_all_correct": True,
    "silence_plans_all_long_hit": True,
    "silence_plans_eaten_per_plan_max_s": 0.05,
    "align_plans_mae_worst_max_s": 0.10,
    "align_plans_mae_equals_twenty_fourth": True,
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
    body = ("بصمة بوابة مرشح hybrid الخامس والعشرين المحتجزة — "
            "مجمدة قبل أي توليد/تشغيل\n"
            "fingerprint_sha256: %s\n"
            "candidate_sha256: %s\n"
            "gate_sha256: %s\n"
            "seeds_plans: %s (جديدة تمامًا؛ بحث قبل "
            "الكتابة في ملفات المشروع بلا ظهور)\n"
            "criteria: %s\n"
            % (fingerprint(),
               _sha("مرشح-hybrid-الخامس-والعشرون.py"),
               _sha("بوابة-مرشح-hybrid-الخامس-والعشرون.py"),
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
    v3 = _load("gate25_v3", "تدريب-واقعي-أصعب.py")
    prev = _load("gate25_twenty_fourth",
                "مرشح-hybrid-الرابع-والعشرون.py")
    cand = _load("gate25_twenty_fifth",
                 "مرشح-hybrid-الخامس-والعشرون.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_twenty_fourth", "ret_twenty_fifth")}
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
        ev["retakes_twenty_fourth"] = v3._retake_metrics(
            prev.detect_retakes_twenty_fourth(sents)
            ["proposals"], utts)
        det = cand.detect_retakes_twenty_fifth(sents)
        ev["retakes_twenty_fifth"] = v3._retake_metrics(
            det["proposals"], utts)
        ev["twenty_fifth_demoted"] = \
            det["twenty_fifth_demoted_proposals"]
        sil, _m = cand.propose_silence_twenty_fifth(
            data["realistic"])
        ev["silence_twenty_fifth"] = v3._silence_metrics(
            sil, utts, spec["lead"])
        review_nonzero += sum(
            1 for r in det["review_flags"]
            if r.get("cut") and r["cut"]["end"]
            > r["cut"]["start"]
            and r.get("action") == "review")
        wa, _ = prev.align_twenty_fourth(
            script, data["realistic"])
        w24, _ = cand.align_twenty_fifth(
            script, data["realistic"])
        ev["alignment_twenty_fourth"] = real.timing_metrics(wa, ref)
        ev["alignment_twenty_fifth"] = real.timing_metrics(
            w24, ref)
        ev["auto_delete_twenty_fifth"] = any(
            p.get("auto_delete")
            for p in det["proposals"] + sil)
        plans_out[name] = ev
        for key, src in (
                ("ret_twenty_fourth", ev["retakes_twenty_fourth"]),
                ("ret_twenty_fifth", ev["retakes_twenty_fifth"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        sil_hit += ev["silence_twenty_fifth"]["hit"]
        sil_long += ev["silence_twenty_fifth"]["long_pauses"]
        sil_eaten_max = max(
            sil_eaten_max,
            ev["silence_twenty_fifth"].get("eaten_s", 0.0))
        mae_prev.append(ev["alignment_twenty_fourth"]["mae_start_s"])
        mae24.append(ev["alignment_twenty_fifth"]["mae_start_s"])
        auto_any = auto_any or ev["auto_delete_twenty_fifth"]
        print(name, ev["retakes_twenty_fourth"],
              ev["retakes_twenty_fifth"],
              ev["silence_twenty_fifth"],
              ev["alignment_twenty_fifth"]["mae_start_s"],
              flush=True)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_twenty_fourth)
    pairs24, pair_rows = _pair_metrics(
        GATE_PAIRS, cand.pair_similarity_twenty_fifth)
    seq_rows = []
    for name, rows, expect in GATE_SEQUENCES:
        sents = [{"start": a, "end": b, "text": t}
                 for a, b, t in rows]
        det = cand.detect_retakes_twenty_fifth(sents)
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
        "plans_retakes_twenty_fourth": agg["ret_twenty_fourth"],
        "plans_retakes_twenty_fifth": agg["ret_twenty_fifth"],
        "pairs_twenty_fourth": pairs_prev,
        "pairs_twenty_fifth": pairs24,
        "sequences": seq_rows,
        "silence_plans_hit": sil_hit,
        "silence_plans_long": sil_long,
        "silence_plans_eaten_max_s": sil_eaten_max,
        "align_mae_twenty_fourth": mae_prev,
        "align_mae_twenty_fifth": mae24,
        "align_mae_twenty_fifth_worst_s": max(mae24),
        "auto_delete_any": auto_any,
        "review_nonzero_cut_total": review_nonzero}
    checks = [
        ("خطط محاولات خامس وعشرون بلا FN",
         agg["ret_twenty_fifth"]["fn"] <= CRITERIA["plans_fn_max"],
         agg["ret_twenty_fifth"]),
        ("خطط محاولات خامس وعشرون بلا FP",
         agg["ret_twenty_fifth"]["fp"] <= CRITERIA["plans_fp_max"],
         agg["ret_twenty_fifth"]),
        ("خطط F1 خامس وعشرون >= رابع وعشرون",
         agg["ret_twenty_fifth"]["f1"] >= agg["ret_twenty_fourth"]["f1"],
         [agg["ret_twenty_fourth"], agg["ret_twenty_fifth"]]),
        ("أزواج TP خامس وعشرون >= 16/18",
         pairs24["tp"] >= CRITERIA["pairs_tp_min_of_18"],
         pairs24),
        ("أزواج FP خامس وعشرون <= 1/18",
         pairs24["fp"] <= CRITERIA["pairs_fp_max_of_18"],
         pairs24),
        ("أزواج سلبية شديدة FP=0",
         pairs24["severe_fp"]
         <= CRITERIA["pairs_severe_fp_max"], pairs24),
        ("أزواج TP خامس وعشرون >= رابع وعشرون",
         pairs24["tp"] >= pairs_prev["tp"],
         [pairs_prev, pairs24]),
        ("أزواج FP خامس وعشرون <= رابع وعشرون",
         pairs24["fp"] <= pairs_prev["fp"],
         [pairs_prev, pairs24]),
        ("أزواج FN خامس وعشرون <= رابع وعشرون",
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
        ("محاذاة خامس وعشرون = رابع وعشرون حرفيًا (تفويض)",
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
        "تقرير بوابة مرشح hybrid الخامس والعشرين (خطط وأزواج "
        "وتسلسلات وبذور محتجزة جديدة تمامًا، معايير مجمدة "
        "وبصمة قبل التشغيل، تشغيل واحد)",
        "=" * 64,
        "بصمة: %s" % fingerprint(),
        "بذور خطط: %s" % {k: v["seed"] for k, v
                           in GATE_PLANS.items()}]
    for name, ev in plans_out.items():
        lines.append(
            "[%s] محاولات رابع وعشرون/خامس وعشرون %s | %s تنزيل %d "
            "صمت %s MAE %s" % (
                name, ev["retakes_twenty_fourth"],
                ev["retakes_twenty_fifth"],
                ev["twenty_fifth_demoted"],
                ev["silence_twenty_fifth"],
                ev["alignment_twenty_fifth"]["mae_start_s"]))
    lines += ["أزواج رابع وعشرون: %s" % pairs_prev,
              "أزواج خامس وعشرون: %s" % pairs24]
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
        "قياسية بجذر غير ثلاثي أو قالب فعلان/فعلى أو فصل "
        "أطول من 6 أو جمع مفصول قد يمر FP، حال بصفة غير "
        "قياسية متفقة واسم علم ملتصق FN مراجعة لا قص، لا "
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
        cand = _load("gate25_test",
                     "مرشح-hybrid-الخامس-والعشرون.py")
        res = cand.run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if cmd in ("تشغيل", "run"):
        return run_gate()
    print("استخدام: بصمة | تشغيل | اختبار")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
