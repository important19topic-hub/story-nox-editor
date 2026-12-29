#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-السادس.py — بوابة محتجزة جديدة تمامًا
للمرشح السادس (مرشح-hybrid-السادس.py).

الخطط الأربع (منارة الشاطئ، مخيم الوادي، دكان العطار،
كوخ البستان) والأزواج الـ36 والبذور أدناه كُتبت لهذه
البوابة فقط، بلا تقاطع جمل/أزواج مع بوابات
 hybrid/التالي/اللاحق/بعد اللاحق/الخامس ولا مع بيانات
ضبط المرشح (بوابة الخامس المكشوفة وأزواج v3/القائم
واختبارات المرشح الذاتية)، ولم تُشغَّل عليها أي نسخة
من المرشح قبل تثبيت هذا الملف وبصمته.
المعايير CRITERIA معلنة هنا قبل التشغيل بنفس عتبات بوابة
الخامس، وبصمة SHA-256 للخطط+الأزواج+المعايير تُحفظ في
بصمة-بوابة-مرشح-hybrid-السادس-قبل-التشغيل.txt قبل
التشغيل وفي النتائج؛ أي تعديل لاحق يغيّر البصمة ويُلزم
بوابة جديدة ببيانات جديدة (وضع «اختبار» يتحقق منها).

المقارنة على نفس الخام الموسوم: hybrid والمرشح الخامس
السابق مقابل المرشح السادس (محاولات خطط وأزواج عند
عتبة 0.55، صمت، محاذاة بلا/بمراسٍ). قرار الفرض: لا
يُفرض افتراضيًا مهما كانت النتيجة؛ نجاح كل المعايير
= دمج اختياري صريح --opt-in فقط اقتراحَ قص، وأي فشل
= اختياري صريح أيضًا بسبب مقاس موثق ومساعدة الأمر
تذكر نتيجة البوابة بصدق. auto_delete/auto_apply=False
دائمًا؛ لا حذف آلي ولا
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
    HERE, "نتائج-بوابة-مرشح-hybrid-السادس.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-السادس.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-السادس-قبل-التشغيل.txt")

GATE_PLANS = {
    "منارة-الشاطئ": {"seed": 20291003, "lead": 1.35, "plan": [
        ("طلعت منارة الشاطئ قبل الفجر وشفت",
         "propose_cut_retake", 0.7),
        ("طلعت منارة الشاطئ قبل الفجر ولمحت سفينة بعيدة",
         "keep", 0.6),
        ("مشيت على الصخور أجمع الأصداف", "keep", 3.0),
        ("حطيت الفانوس جنب الباب وقعدت",
         "propose_cut_retake", 0.6),
        ("لحظة أضبطها", "keep_interjection", 0.5),
        ("وضعت المصباح قرب البوابة وجلست", "keep", 0.7),
        ("سكت مكاني سكت مكاني والموج يضرب الصخر",
         "keep_stumble", 2.8),
        ("نزلت درج المنارة ورجعت الشاطئ",
         "propose_cut_retake", 0.8),
        ("هبطت سلم المنارة وعدت إلى الشاطئ", "keep", 0.6),
        ("هبطت سلم المنارة وعدت إلى الشاطئ ثم سمعت صفارة "
         "من البحر", "keep", 2.7),
        ("لمحت فيلا ضخما عند الصخور", "keep", 0.5),
        ("لمحت زرافة ضخمة عند الصخور", "keep", 0.6),
        ("نمت على صوت الموج آخر الليل", "keep", 0.0),
    ]},
    "مخيم-الوادي": {"seed": 20291017, "lead": 1.3, "plan": [
        ("وصلت مخيم الوادي مع الغروب وسمعت",
         "propose_cut_retake", 0.8),
        ("وصلت مخيم الوادي مع الغروب وسمعت عواء بعيدا",
         "keep", 0.6),
        ("جمعت الحطب حول الخيمة بهدوء", "keep", 3.1),
        ("قعدت قدام النار أستدفي",
         "propose_cut_retake", 0.6),
        ("دقيقة بس أجهزها", "keep_interjection", 0.5),
        ("جلست أمام النار أتدفأ", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والخيمة تهتز",
         "keep_stumble", 2.9),
        ("طفيت نار المخيم ونمت",
         "propose_cut_retake", 0.9),
        ("أطفأت نار المخيم ورقدت", "keep", 0.6),
        ("أطفأت نار المخيم ورقدت ثم سمعت خطوات بين الحجارة",
         "keep", 2.7),
        ("كان لون الخيمة أخضر", "keep", 0.5),
        ("كان لون الخيمة أصفر", "keep", 0.6),
        ("صحيت مع الشروق وجمعت أغراضي", "keep", 0.0),
    ]},
    "دكان-العطار": {"seed": 20291031, "lead": 1.45, "plan": [
        ("دخلت دكان العطار بعد العصر ولمحت",
         "propose_cut_retake", 0.7),
        ("دخلت دكان العطار بعد العصر ولمحت جرة غريبة",
         "keep", 0.6),
        ("مشيت بين الرفوف أشم الروائح", "keep", 3.2),
        ("حطيت الميزان على الطاولة وجلست",
         "propose_cut_retake", 0.6),
        ("ثانية أكملها", "keep_interjection", 0.5),
        ("وضعت الميزان فوق الميز وقعدت", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني والميزان بيدي",
         "keep_stumble", 2.8),
        ("قفلت دكان العطار ورجعت البيت",
         "propose_cut_retake", 0.8),
        ("سكرت محل العطار وعدت إلى المنزل", "keep", 0.6),
        ("سكرت محل العطار وعدت إلى المنزل ثم شممت رائحة "
         "العود", "keep", 2.6),
        ("عديت أكياس البهار خمسة أكياس", "keep", 0.5),
        ("عديت أكياس البهار تسعة أكياس", "keep", 0.6),
        ("نمت وأنا أفكر برائحة العود", "keep", 0.0),
    ]},
    "كوخ-البستان": {"seed": 20291114, "lead": 1.25, "plan": [
        ("فتحت باب كوخ البستان وشفت", "propose_cut_retake", 0.7),
        ("فتحت باب كوخ البستان ولمحت ظلا بين الأشجار",
         "keep", 0.6),
        ("مشيت في الممر بين أشجار البرتقال", "keep", 3.3),
        ("حطيت سلة البرتقال ورا الباب وجلست",
         "propose_cut_retake", 0.6),
        ("خليني أرتبها", "keep_interjection", 0.5),
        ("وضعت سلة البرتقال خلف البوابة وقعدت", "keep", 0.7),
        ("سكت مكاني سكت مكاني والسلة بيدي",
         "keep_stumble", 2.8),
        ("لقيت كتابا قديما تحت الشجرة",
         "propose_cut_retake", 0.8),
        ("وجدت كتاب قديم تحت الشجرة", "keep", 0.6),
        ("وجدت كتاب قديم تحت الشجرة ثم سمعت حفيف الأوراق",
         "keep", 2.7),
        ("سمعت صوت جدي يناديني من البستان", "keep", 0.5),
        ("سمعت صوت جدتي تناديني من البستان", "keep", 0.6),
        ("طلعت مع الفجر وقفلت باب الكوخ", "keep", 0.0),
    ]},
}

# أزواج جديدة: (أ، ب، محاولة؟، سلبي شديد؟) 18 موجبة + 18 سالبة
GATE_PAIRS = [
    ("فتحت درج المكتب وشفت",
     "فتحت درج المكتب ولمحت رسالة قديمة", True, False),
    ("سكرت شباك المجلس ورجعت مكاني",
     "أغلقت نافذة المجلس وعدت إلى مكاني", True, False),
    ("حملت صندوقا ثقيلا إلى السطح",
     "رفعت علبة ثقيلة إلى السطح", True, False),
    ("قعدت جنب النافذة أستنى أختي",
     "جلست قرب الشباك أنتظر أختي", True, False),
    ("سمعت خبطا قويا على باب المخزن",
     "وصلني طرق قوي على باب المخزن", True, False),
    ("حطيت هاتفي في جيبي وطلعت",
     "وضعت جوالي داخل جيبي وخرجت", True, False),
    ("ركضت صوب النهر وأنا خايف",
     "جريت نحو النهر وأنا خايف", True, False),
    ("وقفت ورا الشجرة أطالع البيت",
     "توقفت خلف الشجرة أنظر إلى البيت", True, False),
    ("مشيت لين وصلت السوق",
     "سرت حتى وصلت البازار", True, False),
    ("قعدت في الكوفي جنب الباب",
     "جلست في المقهى قرب الباب", True, False),
    ("طفيت لمبة الممر وقعدت",
     "أطفأت نور الممر وجلست", True, False),
    ("لقيت مفتاحا صدئا جنب العتبة",
     "وجدت مفتاح صدئ قرب العتبة", True, False),
    ("فتحت باب الفرن ولمحت",
     "فتحت باب الفرن وشفت صينية سوداء", True, False),
    ("قفلت باب الحوش ونزلت الدرج",
     "سكرت باب الحوش وهبطت السلم", True, False),
    ("شفت رجلا يعبر عند باب الحديقة",
     "لمحت رجلا يمر قرب بوابة الحديقة", True, False),
    ("حطيت كاميرا صغيرة على الرف وجلست",
     "وضعت الكاميرا الصغيرة فوق الرف وقعدت", True, False),
    ("وقفت قدام باب المخزن أنتظر",
     "توقفت أمام باب المخزن أنتظر", True, False),
    ("نزلت من القطار ومشيت صوب الحوش",
     "هبطت من القطار وسرت نحو الحوش", True, False),
    ("شفت نسرا رماديا فوق الجبل",
     "شفت قردا رماديا فوق الجبل", False, True),
    ("شفت بومة بيضاء عند الشجرة",
     "شفت حمامة بيضاء عند الشجرة", False, True),
    ("كان لون باب الحوش بني",
     "كان لون باب الحوش رمادي", False, True),
    ("دقيت باب المخزن ثلاث مرات",
     "دقيت باب المخزن سبع مرات", False, True),
    ("ما فتحت باب السرداب ذيك الليلة",
     "فتحت باب السرداب ذيك الليلة ودخلت", False, True),
    ("سمعت صوت عمتي تناديني من الحوش",
     "سمعت صوت خالتي تناديني من الحوش", False, True),
    ("وقفت عند الجامعة أنتظر أخوي",
     "وقفت عند الجامع أنتظر أخوي", False, True),
    ("شربت عصيرا باردا مع العشاء",
     "شربت حليبا باردا مع العشاء", False, True),
    ("لقيت دفترا جديدا في الحقيبة",
     "لقيت قلما جديدا في الحقيبة", False, True),
    ("كان الجو مطر والهواء رطب",
     "كان الجو شمس والهواء جاف", False, True),
    ("حطيت السلة قدام الباب وجلست",
     "حطيت السلة ورا الباب وجلست", False, True),
    ("رجعنا إلى المخيم يوم الخميس",
     "رجعنا إلى المخيم يوم الجمعة", False, True),
    ("وقفت عند الكنيسة أنتظر الباص",
     "وقفت عند المسجد أنتظر الباص", False, True),
    ("جلست في المجلس وطفيت اللمبة",
     "جلست في المجلس وطفيت اللمبة ثم سمعت صوتا عند الشباك",
     False, False),
    ("وصلت الشقة وحطيت حقيبتي عند الباب",
     "وصلت الشقة وحطيت حقيبتي عند الباب بعدها دخلت المطبخ "
     "وسخنت الشاي", False, False),
    ("قفلت باب الحجرة ورجعت مكاني",
     "قفلت باب الحجرة ورجعت مكاني بعدين ناديت أختي "
     "وسألتها عن الصوت", False, False),
    ("وقفت عند شباك الحوش أطالع الطريق",
     "وقفت عند شباك الحوش أطالع الطريق ثم لمحت ظلا يعبر "
     "قرب السيارة", False, False),
    ("فتحت باب الكوخ ودخلت بهدوء",
     "فتحت باب الكوخ ودخلت بهدوء وحطيت السلة على الأرض "
     "وناديت جدي", False, False),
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
    aft = _load("gate_sixth", "مرشح-hybrid-السادس.py")
    prev = _load("gate_sixth_prev", "مرشح-hybrid-الخامس.py")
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
        a_det = aft.detect_retakes_sixth(sents)
        ev["retakes_after"] = v3._retake_metrics(
            a_det["proposals"], utts)
        p_det = prev.detect_retakes_fifth(sents)
        ev["retakes_prev_candidate"] = v3._retake_metrics(
            p_det["proposals"], utts)
        a_sil, _sm = aft.propose_silence_sixth(data["realistic"])
        ev["silence_after"] = v3._silence_metrics(
            a_sil, utts, spec["lead"])
        h_words, _hm = hyb.align_hybrid(script, data["realistic"])
        ev["alignment_hybrid"] = real.timing_metrics(h_words, ref)
        a_words, a_meta = aft.align_sixth(script, data["realistic"])
        ev["alignment_after"] = real.timing_metrics(a_words, ref)
        ev["alignment_after_method"] = a_meta.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        h_aw, _ham = hyb.align_hybrid(
            script, data["realistic"], anchors=anchors)
        a_aw, a_ameta = aft.align_sixth(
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
        print(f"[{name}] محاولات hybrid/السادس "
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
        GATE_PAIRS, aft.pair_similarity_sixth)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_fifth)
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
        ("خطط محاولات المرشح السادس بلا FN",
         summary["plans_retakes_after"]["fn"]
         <= c["plans_retakes_after_fn_max"],
         summary["plans_retakes_after"]),
        ("خطط محاولات المرشح السادس بلا FP",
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
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح السادس",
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
                     "افتراضي: الدمج في برنامج.py أمر اختياري "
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
    lines = ["تقرير بوابة المرشح السادس (خطط وبذور وأزواج "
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
            f"(الخامس السابق: "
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
    lines.append(f"أزواج المرشح الخامس السابق: {pairs_prev}")
    lines.append(f"أزواج المرشح السادس: {pairs_after}")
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
            "شغّل: بوابة-مرشح-hybrid-السادس.py تشغيل")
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
