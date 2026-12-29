#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-التاسع.py — بوابة محتجزة جديدة تمامًا
للمرشح التاسع (مرشح-hybrid-التاسع.py) الذي يصلح فشلي
الثامن (FN اعتراض زمني وشديدة FP طقس) باعتراضات
زمنية عامة وصفات طقس مشتقة وكانن يسبق حارس التنوين.
الخطط الأربع (مكتبة الجامعة، ورشة النجارة، محطة
القطار، مزرعة التمر) والأزواج الـ36 والبذور 20500101 فأعلى
أدناه كُتبت لهذه البوابة فقط، بلا تقاطع جمل/أزواج مع
بوابات hybrid/التالي/اللاحق/بعد اللاحق/الخامس/السادس/
السابع/الثامن/v3 ولا مع بيانات ضبط المرشح (البوابات المكشوفة)،
والبذور غير مستخدمة قط (متحقق بالبحث في ملفات المشروع
قبل الكتابة)، ولم تُشغَّل عليها أي نسخة من المرشح قبل
تثبيت هذا الملف وبصمته. المعايير CRITERIA معلنة هنا
قبل التشغيل بنفس عتبات بوابة الثامن، وبصمة SHA-256
للخطط+الأزواج+المعايير تُحفظ في
بصمة-بوابة-مرشح-hybrid-التاسع-قبل-التشغيل.txt قبل
التشغيل وفي النتائج؛ أي تعديل لاحق يغيّر البصمة ويُلزم
بوابة جديدة ببيانات جديدة (وضع «اختبار» يتحقق منها).
المقارنة على نفس الخام الموسوم: hybrid والمرشح الثامن
السابق مقابل المرشح التاسع (محاولات خطط وأزواج عند
عتبة 0.55، صمت، محاذاة بلا/بمراسٍ). قرار الفرض: لا
يُفرض افتراضيًا أبدًا حتى لو نجح (بيانات مركبة)؛ الدمج في برنامج.py
لمسار ج أمر اختياري صريح --opt-in فقط اقتراحَ قص،
ومساعدة الأمر تذكر نتيجة البوابة بصدق.
auto_delete/auto_apply=False دائمًا؛ لا حذف آلي ولا
B-roll ولا ثري دي ولا نشر ولا مدفوع.
حدود: فورمانت مركّب معلوم التوقيت ليس راويًا بشريًا؛
الأرقام دليل تعميم داخل هذا النموذج لا إثبات جودة نشر.
CLI: تشغيل | اختبار | بصمة
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_JSON = os.path.join(
    HERE, "نتائج-بوابة-مرشح-hybrid-التاسع.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-التاسع.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-التاسع-قبل-التشغيل.txt")

GATE_PLANS = {
    "مكتبة-الجامعة": {"seed": 20500101, "lead": 1.3, "plan": [
        ("دخلت مكتبة الجامعة قبل المحاضرة وفتحت",
         "propose_cut_retake", 0.7),
        ("دخلت مكتبة الجامعة قبل المحاضرة وفتحت كتاب التاريخ",
         "keep", 0.6),
        ("مشيت بين الرفوف أدور مرجع القصص", "keep", 3.0),
        ("حطيت الدفتر جنب الشباك وقعدت",
         "propose_cut_retake", 0.6),
        ("لحظة أعدّ الصفحات", "keep_interjection", 0.5),
        ("وضعت الدفتر قرب النافذة وجلست", "keep", 0.7),
        ("سكت مكاني سكت مكاني والدفتر بيدي",
         "keep_stumble", 2.8),
        ("طلعت من المكتبة ورجعت السكن",
         "propose_cut_retake", 0.8),
        ("خرجت من المكتبة وعدت إلى السكن", "keep", 0.6),
        ("خرجت من المكتبة وعدت إلى السكن ثم تذكرت البطاقة",
         "keep", 2.7),
        ("كان جو الحديقة غائم والهواء رطب", "keep", 0.5),
        ("كان جو الحديقة مشمس والهواء جاف", "keep", 0.6),
        ("رجعت غرفتي ونمت بدري", "keep", 0.0),
    ]},
    "ورشة-النجارة": {"seed": 20500117, "lead": 1.4, "plan": [
        ("وصلت ورشة النجارة مع الصباح وحملت",
         "propose_cut_retake", 0.7),
        ("وصلت ورشة النجارة مع الصباح وحملت صندوق العدة",
         "keep", 0.6),
        ("مشيت بين الطاولات أشم ريحة الخشب", "keep", 3.1),
        ("حطيت المنشار جنب اللوح وقعدت",
         "propose_cut_retake", 0.6),
        ("ثواني أجرّبه", "keep_interjection", 0.5),
        ("وضعت المنشار قرب اللوح وجلست", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والمنشار بيدي",
         "keep_stumble", 2.9),
        ("طلعت من الورشة ورجعت البيت",
         "propose_cut_retake", 0.8),
        ("خرجت من الورشة وعدت إلى المنزل", "keep", 0.6),
        ("خرجت من الورشة وعدت إلى المنزل ثم لمحت الغبار على الثوب",
         "keep", 2.6),
        ("شفت نجارا ماهرا عند المدخل", "keep", 0.5),
        ("شفت حدادا ماهرا عند المدخل", "keep", 0.6),
        ("قفلت باب الورشة ومشيت", "keep", 0.0),
    ]},
    "محطة-القطار": {"seed": 20500203, "lead": 1.25, "plan": [
        ("نزلت محطة القطار آخر الليل وسمعت",
         "propose_cut_retake", 0.7),
        ("نزلت محطة القطار آخر الليل وسمعت صفير القطار",
         "keep", 0.6),
        ("وقفت عند الرصيف أطالع اللوحات", "keep", 3.2),
        ("حطيت الحقيبة جنب الكرسي وقعدت",
         "propose_cut_retake", 0.6),
        ("شوي أتأكد منها", "keep_interjection", 0.5),
        ("وضعت الحقيبة قرب الكرسي وجلست", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والحقيبة بيدي",
         "keep_stumble", 2.8),
        ("طلعت من المحطة ورجعت الفندق",
         "propose_cut_retake", 0.8),
        ("خرجت من المحطة وعدت إلى الفندق", "keep", 0.6),
        ("خرجت من المحطة وعدت إلى الفندق ثم سمعت هاتفي يرن",
         "keep", 2.7),
        ("كان هواء الرصيف باردا عند الفجر", "keep", 0.5),
        ("كان هواء الرصيف حارا عند الفجر", "keep", 0.6),
        ("دخلت غرفتي قبل المطر", "keep", 0.0),
    ]},
    "مزرعة-التمر": {"seed": 20500219, "lead": 1.35, "plan": [
        ("دخلت مزرعة التمر بعد العصر وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت مزرعة التمر بعد العصر ولمحت نخلة مائلة",
         "keep", 0.6),
        ("مشيت بين النخيل أسمع حفيف السعف", "keep", 3.0),
        ("حطيت السلة جنب البئر وقعدت",
         "propose_cut_retake", 0.6),
        ("دقيقتين أفتشها", "keep_interjection", 0.5),
        ("وضعت السلة قرب البئر وجلست", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والسلة بيدي",
         "keep_stumble", 2.9),
        ("طلعت من المزرعة ورجعت السيارة",
         "propose_cut_retake", 0.8),
        ("خرجت من المزرعة وعدت إلى السيارة", "keep", 0.6),
        ("خرجت من المزرعة وعدت إلى السيارة ثم تذكرت المفاتيح",
         "keep", 2.6),
        ("صارت السماء غائمة فوق النخيل", "keep", 0.5),
        ("صارت السماء صافية فوق النخيل", "keep", 0.6),
        ("وصلت البيت مع أذان العشاء", "keep", 0.0),
    ]},
}

# أزواج جديدة: (أ، ب، محاولة؟، سلبي شديد؟) 18 موجبة + 18 سالبة
GATE_PAIRS = [
    ("فتحت باب الورشة وشفت",
     "فتحت باب الورشة ولمحت ظلا غريبا", True, False),
    ("أغلقت باب غرفة الضيوف ونمت",
     "سكرت باب حجرة الضيوف ورقدت", True, False),
    ("ناداني أخوي من عند البوابة",
     "ناداني أخي من عند البوابة", True, False),
    ("رجعت يمه من السوق بدري",
     "رجعت والدتي من السوق مبكرا", True, False),
    ("حملت شنطة السفر إلى المحطة",
     "شلت حقيبة السفر إلى المحطة", True, False),
    ("قعدت جنب شباك المجلس أستنى صاحبي",
     "جلست قرب نافذة المجلس أنتظر صاحبي", True, False),
    ("شفت جوادا أسود عند البئر",
     "شفت حصانا أسود عند البئر", True, False),
    ("طفيت لمبة الغرفة ونمت",
     "أطفأت نور الغرفة ورقدت", True, False),
    ("كان الجو غائم فوق المزرعة",
     "كان الجو ملبد فوق المزرعة", True, False),
    ("كان الهواء قارس عند البئر",
     "كان الهواء بارد عند البئر", True, False),
    ("صار الجو ممطر بعد المغرب",
     "صار الجو ماطر بعد المغرب", True, False),
    ("طلعت السماء مشمسة ذاك الصباح",
     "طلعت السماء صافية ذاك الصباح", True, False),
    ("شفت معلما يعبر عند باب المدرسة",
     "لمحت أستاذا يمر قرب بوابة المدرسة", True, False),
    ("لقيت منزلا مهجورا آخر الحي",
     "وجدت بيتا مهجورا آخر الحي", True, False),
    ("جريت نحو النخلة وأنا خايف",
     "ركضت صوب النخلة وأنا خايف", True, False),
    ("وقفت قدام باب السطح أنتظر",
     "توقفت أمام باب السطح أنتظر", True, False),
    ("نزلت من الباص ومشيت صوب السوق",
     "هبطت من الباص وسرت نحو السوق", True, False),
    ("فتحت باب القبو ولمحت",
     "فتحت باب القبو وشفت صندوقا غريبا", True, False),
    ("ناديت ابن عمي من عند السور",
     "ناديت ابن خالي من عند السور", False, True),
    ("كان لون باب الورشة كحلي",
     "كان لون باب الورشة زيتي", False, True),
    ("وصلت جدتي إلى المجلس بدري",
     "وصلت عمتي إلى المجلس بدري", False, True),
    ("صارت السماء وردية عند الغروب",
     "صارت السماء رمادية عند الغروب", False, True),
    ("شفت ذئبا كبيرا عند السياج",
     "شفت ثعلبا كبيرا عند السياج", False, True),
    ("وقفت عند برج المراقبة أنتظر صاحبي",
     "وقفت عند محطة القطار أنتظر صاحبي", False, True),
    ("أكلت تمرا مع قهوة الصباح",
     "أكلت عنبا مع قهوة الصباح", False, True),
    ("لقيت مفتاحا صغيرا في الدرج",
     "لقيت خاتما صغيرا في الدرج", False, True),
    ("طرقت باب السطح مرتين",
     "طرقت باب السطح خمس مرات", False, True),
    ("ما دخلت المخزن ذيك الليلة",
     "دخلت المخزن ذيك الليلة ووقفت", False, True),
    ("حطيت الصندوق قدام السور وجلست",
     "حطيت الصندوق ورا السور وجلست", False, True),
    ("رجعنا إلى المزرعة يوم الاثنين",
     "رجعنا إلى المزرعة يوم الخميس", False, True),
    ("كان جو الوادي ضبابي والهواء بارد",
     "كان جو الوادي مغبر والهواء حار", False, True),
    ("جلست عند النهر أطالع الماء",
     "جلست عند النهر أطالع الماء ثم سمعت صوتا من "
     "بين الشجر", False, False),
    ("وصلت المزرعة وحطيت السلة على الأرض",
     "وصلت المزرعة وحطيت السلة على الأرض بعدها فتحت "
     "الباب وفتشت", False, False),
    ("قفلت باب الورشة ورجعت مكاني",
     "قفلت باب الورشة ورجعت مكاني بعدين ناديت النجار "
     "وسألته عن اللوح", False, False),
    ("وقفت عند شباك الغرفة أطالع الحوش",
     "وقفت عند شباك الغرفة أطالع الحوش ثم لمحت رجلا "
     "يعبر قرب البئر", False, False),
    ("فتحت باب المستودع ودخلت بهدوء",
     "فتحت باب المستودع ودخلت بهدوء وحطيت المصباح على "
     "الرف وناديت صاحبي", False, False),
]

CRITERIA = {
    "plans_retakes_after_fn_max": 0,
    "plans_retakes_after_fp_max": 0,
    "plans_retakes_after_f1_gte_hybrid": True,
    "pairs_after_tp_min_of_18": 16,
    "pairs_after_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_after_tp_gte_hybrid": True,
    "pairs_after_fp_lte_hybrid": True,
    "pairs_after_fn_lte_hybrid": True,
    "silence_after_all_long_hit": True,
    "silence_after_speech_eaten_per_plan_max_s": 0.05,
    "align_after_mae_per_plan_max_s": 0.10,
    "align_after_mae_mean_lte_hybrid_plus_s": 0.001,
    "align_after_within100_mean_gte_hybrid_minus": 0.001,
    "align_anchored_after_mae_per_plan_max_s": 0.09,
    "align_anchored_after_mae_mean_lte_hybrid_plus_s": 0.001,
    "align_anchored_no_fallback": True,
    "auto_delete_any": False,
}


def fingerprint():
    payload = json.dumps(
        {"plans": GATE_PLANS, "pairs": GATE_PAIRS,
         "criteria": CRITERIA},
        ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        path = os.path.join(HERE, filename)
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _pair_metrics(pairs, fn):
    tp = fp = fn_ = tn = severe_fp = 0
    rows = []
    for a, b, is_retake, severe in pairs:
        score = fn(a, b)["score"]
        pred = score >= 0.55
        if pred and is_retake:
            tp += 1
        elif pred:
            fp += 1
            severe_fp += 1 if severe else 0
        elif is_retake:
            fn_ += 1
        else:
            tn += 1
        rows.append({"a": a, "b": b, "retake": is_retake,
                     "severe_negative": severe,
                     "score": score, "pred": pred})
    return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
            "severe_fp": severe_fp, "n": len(pairs)}, rows


def _f1(m):
    denom = 2 * m["tp"] + m["fp"] + m["fn"]
    return round(2 * m["tp"] / denom, 4) if denom else 0.0


def run_gate():
    # البصمة يجب أن تكون مثبتة قبل التشغيل
    if not os.path.isfile(FINGERPRINT_TXT):
        raise SystemExit(
            "لا بصمة قبل التشغيل: شغّل «بصمة» أولًا ووثّقها")
    with open(FINGERPRINT_TXT, encoding="utf-8") as f:
        frozen = f.read()
    if fingerprint() not in frozen:
        raise SystemExit(
            "بصمة الخطط+الأزواج+المعايير لا تطابق المثبتة قبل "
            "التشغيل — بوابة جديدة ببيانات جديدة لازمة")
    v3 = _load("gate_after_v3", "تدريب-واقعي-أصعب.py")
    hyb = _load("gate_after_hybrid", "hybrid-محاذاة-وكشف.py")
    aft = _load("gate_ninth", "مرشح-hybrid-التاسع.py")
    prev = _load("gate_ninth_prev", "مرشح-hybrid-الثامن.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_hybrid", "ret_after")}
    agg.update({"sil_after_hit": 0, "sil_long": 0,
                "mae_hybrid": [], "mae_after": [],
                "w100_hybrid": [], "w100_after": [],
                "mae_anchor_hybrid": [], "mae_anchor_after": [],
                "anchor_fallbacks": 0})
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
        h_det = hyb.detect_retakes_hybrid(sents)
        ev["retakes_hybrid"] = v3._retake_metrics(
            h_det["proposals"], utts)
        a_det = aft.detect_retakes_ninth(sents)
        ev["retakes_after"] = v3._retake_metrics(
            a_det["proposals"], utts)
        p_det = prev.detect_retakes_eighth(sents)
        ev["retakes_prev_candidate"] = v3._retake_metrics(
            p_det["proposals"], utts)
        a_sil, _sm = aft.propose_silence_ninth(data["realistic"])
        ev["silence_after"] = v3._silence_metrics(
            a_sil, utts, spec["lead"])
        h_words, _hm = hyb.align_hybrid(script, data["realistic"])
        ev["alignment_hybrid"] = real.timing_metrics(h_words, ref)
        a_words, a_meta = aft.align_ninth(script, data["realistic"])
        ev["alignment_after"] = real.timing_metrics(a_words, ref)
        ev["alignment_after_method"] = a_meta.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        h_aw, _ham = hyb.align_hybrid(
            script, data["realistic"], anchors=anchors)
        a_aw, a_ameta = aft.align_ninth(
            script, data["realistic"], anchors=anchors)
        ev["alignment_anchored_hybrid"] = real.timing_metrics(
            h_aw, ref)
        ev["alignment_anchored_after"] = real.timing_metrics(
            a_aw, ref)
        ev["alignment_anchored_after_method"] = a_ameta.get("method")
        ev["alignment_anchored_fallback"] = (
            "fallback" in str(a_ameta.get("method", "")))
        ev["auto_delete_after"] = any(
            p.get("auto_delete")
            for p in a_det["proposals"] + a_sil)
        plans_out[name] = ev
        for key, src in (("ret_hybrid", ev["retakes_hybrid"]),
                         ("ret_after", ev["retakes_after"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        agg["sil_after_hit"] += ev["silence_after"]["hit"]
        agg["sil_long"] += ev["silence_after"]["long_pauses"]
        agg["mae_hybrid"].append(ev["alignment_hybrid"]["mae_start_s"])
        agg["mae_after"].append(ev["alignment_after"]["mae_start_s"])
        agg["w100_hybrid"].append(
            ev["alignment_hybrid"]["within_100ms"])
        agg["w100_after"].append(ev["alignment_after"]["within_100ms"])
        agg["mae_anchor_hybrid"].append(
            ev["alignment_anchored_hybrid"]["mae_start_s"])
        agg["mae_anchor_after"].append(
            ev["alignment_anchored_after"]["mae_start_s"])
        agg["anchor_fallbacks"] += 1 if ev[
            "alignment_anchored_fallback"] else 0
        print(f"[{name}] محاولات hybrid/التاسع "
              f"{ev['retakes_hybrid']['tp']}/"
              f"{ev['retakes_hybrid']['fp']}/"
              f"{ev['retakes_hybrid']['fn']} | "
              f"{ev['retakes_after']['tp']}/"
              f"{ev['retakes_after']['fp']}/"
              f"{ev['retakes_after']['fn']} | صمت "
              f"{ev['silence_after']['hit']}/"
              f"{ev['silence_after']['long_pauses']} | MAE "
              f"{ev['alignment_hybrid']['mae_start_s']}/"
              f"{ev['alignment_after']['mae_start_s']}", flush=True)
    pairs_hybrid, _ = _pair_metrics(
        GATE_PAIRS, hyb.pair_similarity_hybrid)
    pairs_after, pair_rows = _pair_metrics(
        GATE_PAIRS, aft.pair_similarity_ninth)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_eighth)
    mean = lambda xs: round(sum(xs) / len(xs), 4)
    summary = {
        "plans_retakes_hybrid": {**agg["ret_hybrid"],
                                 "f1": _f1(agg["ret_hybrid"])},
        "plans_retakes_after": {**agg["ret_after"],
                                "f1": _f1(agg["ret_after"])},
        "pairs_hybrid": pairs_hybrid, "pairs_after": pairs_after,
        "pairs_prev_candidate": pairs_prev,
        "silence_after_hit": agg["sil_after_hit"],
        "silence_long_total": agg["sil_long"],
        "silence_after_speech_eaten_max_s": max(
            p["silence_after"]["speech_eaten_s"]
            for p in plans_out.values()),
        "align_mae_hybrid_mean_s": mean(agg["mae_hybrid"]),
        "align_mae_after_mean_s": mean(agg["mae_after"]),
        "align_mae_after_worst_s": max(agg["mae_after"]),
        "align_within100_hybrid_mean": mean(agg["w100_hybrid"]),
        "align_within100_after_mean": mean(agg["w100_after"]),
        "align_anchored_mae_hybrid_mean_s": mean(
            agg["mae_anchor_hybrid"]),
        "align_anchored_mae_after_mean_s": mean(
            agg["mae_anchor_after"]),
        "align_anchored_mae_after_worst_s": max(
            agg["mae_anchor_after"]),
        "align_anchored_fallbacks": agg["anchor_fallbacks"],
        "auto_delete_any": any(
            p["auto_delete_after"] for p in plans_out.values()),
    }
    c = CRITERIA
    checks = [
        ("خطط محاولات المرشح التاسع بلا FN",
         summary["plans_retakes_after"]["fn"]
         <= c["plans_retakes_after_fn_max"],
         summary["plans_retakes_after"]),
        ("خطط محاولات المرشح التاسع بلا FP",
         summary["plans_retakes_after"]["fp"]
         <= c["plans_retakes_after_fp_max"],
         summary["plans_retakes_after"]),
        ("خطط محاولات F1 المرشح >= hybrid",
         summary["plans_retakes_after"]["f1"]
         >= summary["plans_retakes_hybrid"]["f1"],
         [summary["plans_retakes_hybrid"]["f1"],
          summary["plans_retakes_after"]["f1"]]),
        ("أزواج TP المرشح >= 16/18",
         pairs_after["tp"] >= c["pairs_after_tp_min_of_18"],
         pairs_after),
        ("أزواج FP المرشح <= 1/18",
         pairs_after["fp"] <= c["pairs_after_fp_max_of_18"],
         pairs_after),
        ("أزواج سلبية شديدة FP=0",
         pairs_after["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_after),
        ("أزواج TP المرشح >= hybrid",
         pairs_after["tp"] >= pairs_hybrid["tp"],
         [pairs_hybrid, pairs_after]),
        ("أزواج FP المرشح <= hybrid",
         pairs_after["fp"] <= pairs_hybrid["fp"],
         [pairs_hybrid, pairs_after]),
        ("أزواج FN المرشح <= hybrid",
         pairs_after["fn"] <= pairs_hybrid["fn"],
         [pairs_hybrid, pairs_after]),
        ("صمت المرشح يصيب كل الطويل",
         summary["silence_after_hit"]
         == summary["silence_long_total"],
         [summary["silence_after_hit"],
          summary["silence_long_total"]]),
        ("صمت المرشح أكل كلام <= 0.05ث/خطة",
         summary["silence_after_speech_eaten_max_s"]
         <= c["silence_after_speech_eaten_per_plan_max_s"],
         summary["silence_after_speech_eaten_max_s"]),
        ("محاذاة MAE المرشح <= 0.10ث/خطة",
         summary["align_mae_after_worst_s"]
         <= c["align_after_mae_per_plan_max_s"],
         summary["align_mae_after_worst_s"]),
        ("محاذاة MAE متوسط المرشح <= hybrid+0.001",
         summary["align_mae_after_mean_s"]
         <= summary["align_mae_hybrid_mean_s"]
         + c["align_after_mae_mean_lte_hybrid_plus_s"],
         [summary["align_mae_hybrid_mean_s"],
          summary["align_mae_after_mean_s"]]),
        ("محاذاة within100 المرشح >= hybrid-0.001",
         summary["align_within100_after_mean"]
         >= summary["align_within100_hybrid_mean"]
         - c["align_after_within100_mean_gte_hybrid_minus"],
         [summary["align_within100_hybrid_mean"],
          summary["align_within100_after_mean"]]),
        ("محاذاة مراسٍ MAE المرشح <= 0.09ث/خطة",
         summary["align_anchored_mae_after_worst_s"]
         <= c["align_anchored_after_mae_per_plan_max_s"],
         summary["align_anchored_mae_after_worst_s"]),
        ("محاذاة مراسٍ متوسط المرشح <= hybrid+0.001",
         summary["align_anchored_mae_after_mean_s"]
         <= summary["align_anchored_mae_hybrid_mean_s"]
         + c["align_anchored_after_mae_mean_lte_hybrid_plus_s"],
         [summary["align_anchored_mae_hybrid_mean_s"],
          summary["align_anchored_mae_after_mean_s"]]),
        ("محاذاة مراسٍ بلا رجوع",
         summary["align_anchored_fallbacks"] == 0,
         summary["align_anchored_fallbacks"]),
        ("لا حذف آلي", summary["auto_delete_any"] is False,
         summary["auto_delete_any"]),
    ]
    passed = all(ok for _n, ok, _d in checks)
    result = {
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح التاسع",
        "fingerprint_sha256": fingerprint(),
        "fingerprint_frozen_before_run": True,
        "criteria_declared": CRITERIA,
        "seeds": {k: v["seed"] for k, v in GATE_PLANS.items()},
        "leads": {k: v["lead"] for k, v in GATE_PLANS.items()},
        "plans": plans_out, "pairs_rows_after": pair_rows,
        "summary": summary,
        "checks": [{"name": n, "pass": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("نجحت البوابة المحتجزة، ومع ذلك لا فرض "
                     "افتراضي أبدًا (بيانات مركبة): الدمج في برنامج.py أمر اختياري "
                     "صريح --opt-in فقط اقتراحَ قص، وبلا opt-in "
                     "يبقى القائم حرفيًا"
                     if passed else
                     "فشلت البوابة المحتجزة: لا فرض افتراضي، "
                     "والدمج في برنامج.py أمر اختياري صريح "
                     "--opt-in فقط بمساعدة تذكر الفشل؛ الفشل "
                     "موثّق بالأرقام أعلاه والبوابة صارت مكشوفة"),
        "limits": "فورمانت مركّب لا راوٍ بشري، معجم يدوي بلا "
                  "تضمين دلالي، محاذاة بلا نموذج فونيمي، لا "
                  "سماع بشري ولا فحص هاتف، غير جاهز لاعتماد "
                  "نشر؛ اقتراحات قص فقط auto_delete=False "
                  "باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة المرشح التاسع (خطط وبذور وأزواج "
             "محتجزة جديدة تمامًا، معايير مجمدة وبصمة قبل التشغيل)",
             "=" * 64,
             f"بصمة الخطط+الأزواج+المعايير: {fingerprint()}",
             f"بذور: {result['seeds']}"]
    for name, ev in plans_out.items():
        lines += [
            f"[{name}] مدة {ev['duration_s']}ث بذرة {ev['seed']}",
            f"  محاولات TP/FP/FN hybrid/المرشح: "
            f"{ev['retakes_hybrid']['tp']}/"
            f"{ev['retakes_hybrid']['fp']}/"
            f"{ev['retakes_hybrid']['fn']} | "
            f"{ev['retakes_after']['tp']}/"
            f"{ev['retakes_after']['fp']}/"
            f"{ev['retakes_after']['fn']} "
            f"(الثامن السابق: "
            f"{ev['retakes_prev_candidate']['tp']}/"
            f"{ev['retakes_prev_candidate']['fp']}/"
            f"{ev['retakes_prev_candidate']['fn']})",
            f"  صمت طويل المرشح: {ev['silence_after']['hit']}/"
            f"{ev['silence_after']['long_pauses']} "
            f"(أكل {ev['silence_after']['speech_eaten_s']}ث)",
            f"  محاذاة MAE hybrid/المرشح: "
            f"{ev['alignment_hybrid']['mae_start_s']}ث | "
            f"{ev['alignment_after']['mae_start_s']}ث "
            f"(within100: {ev['alignment_hybrid']['within_100ms']} "
            f"| {ev['alignment_after']['within_100ms']})",
            f"  محاذاة بمراسٍ MAE hybrid/المرشح: "
            f"{ev['alignment_anchored_hybrid']['mae_start_s']}ث | "
            f"{ev['alignment_anchored_after']['mae_start_s']}ث"]
    lines.append(f"أزواج hybrid: {pairs_hybrid}")
    lines.append(f"أزواج المرشح الثامن السابق: {pairs_prev}")
    lines.append(f"أزواج المرشح التاسع: {pairs_after}")
    for row in pair_rows:
        if row["pred"] != row["retake"]:
            lines.append(f"  خطأ زوج: {row}")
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
        chk("results_exist", False,
            "شغّل: بوابة-مرشح-hybrid-التاسع.py تشغيل")
        return {"passed": 0, "total": 1, "all_pass": False,
                "checks": checks}
    with open(RESULTS_JSON, encoding="utf-8") as f:
        result = json.load(f)
    chk("fingerprint_matches_declared",
        result.get("fingerprint_sha256") == fingerprint(),
        result.get("fingerprint_sha256"))
    frozen_ok = False
    if os.path.isfile(FINGERPRINT_TXT):
        with open(FINGERPRINT_TXT, encoding="utf-8") as f:
            frozen_ok = fingerprint() in f.read()
    chk("fingerprint_frozen_before_run_file", frozen_ok)
    chk("criteria_match_declared",
        result.get("criteria_declared") == CRITERIA)
    chk("passed_matches_checks",
        result["passed"] == all(c["pass"] for c in result["checks"]),
        result["passed"])
    chk("decision_matches_gate",
        ("نجحت البوابة" in result["decision"])
        == bool(result["passed"]),
        result["decision"])
    chk("no_auto_delete_in_results",
        result["summary"]["auto_delete_any"] is False)
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "gate_passed": result["passed"]}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("تشغيل", "run"):
        result = run_gate()
        return 0 if result["passed"] else 1
    if argv[0] in ("اختبار", "test"):
        res = run_consistency_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if argv[0] in ("بصمة", "fingerprint"):
        print(fingerprint())
        return 0
    print("استخدام: تشغيل | اختبار | بصمة")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
