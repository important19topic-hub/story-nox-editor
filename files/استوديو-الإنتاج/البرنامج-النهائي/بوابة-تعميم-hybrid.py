#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-تعميم-hybrid.py — بوابة تعميم مرشّح hybrid
(hybrid-محاذاة-وكشف.py: اختيار/دمج بثقة بين القائم الافتراضي
وv3 للمحاذاة وكشف المحاولات) على بذور وخطط وأزواج محتجزة
جديدة تمامًا لم تُستخدم في ضبط المرشّح.

الخطط الأربع والأزواج الـ24 والبذور أدناه كُتبت لهذه البوابة
فقط (قصص جديدة: منارة ساحل، نفق طريق، بيت طين، سوق قديم)
ولم تُشغَّل عليها أي نسخة من hybrid قبل تثبيت هذا الملف.
المعايير CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256
للخطط+الأزواج+المعايير تُحفظ في النتائج؛ أي تعديل لاحق
عليها يغيّر البصمة ويُلزم إعادة تشغيل البوابة ببيانات جديدة
(وضع «اختبار» يتحقق من البصمة).

المقارنة على نفس الخام الموسوم بثلاثة: القائم الافتراضي،
v3 الاختياري، وhybrid المرشّح:
- محاولات خطط وأزواج زوجية عند عتبة 0.55.
- صمت: مكوّن v3 داخل hybrid (إصابة الطويل >=2.5ث + قيادي،
  وأكل كلام بالثواني) مقابل القائم.
- محاذاة بلا مراسٍ: حارس القائم مقابل v3 robust مقابل hybrid.
- محاذاة بمراسٍ جمل (نوافذ مرجعية بحشوة كابشن -0.12/+0.30ث):
  حارس بمراسٍ مقابل v3 بمراسٍ مقابل hybrid بمراسٍ.

قرار الفرض: نجاح كل المعايير = اقتراح فرض hybrid افتراضيًا
في --align-script و«محاولات» مع مفتاح رجوع للقائم (الدمج في
برنامج.py للمنسق، لا يُعدَّل هنا). أي فشل = لا فرض، يبقى
hybrid اختياريًا مع سبب مقاس موثّق. كل الاقتراحات
auto_delete=False باعتماد بشري؛ لا حذف آلي ولا نشر ولا
مدفوع ولا B-roll ولا ثري دي.
حدود: فورمانت مركّب معلوم التوقيت ليس راويًا بشريًا؛ الأرقام
دليل تعميم داخل هذا النموذج لا إثبات جودة نشر.

CLI: تشغيل (بوابة كاملة + نتائج JSON/TXT، خروج 0 نجاح/1 فشل)
     اختبار (تحقق بصمة + اتساق الحكم مع النتائج)
     بصمة (طباعة بصمة الخطط+الأزواج+المعايير دون تشغيل)
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_JSON = os.path.join(HERE, "نتائج-بوابة-تعميم-hybrid.json")
RESULTS_TXT = os.path.join(HERE, "تقرير-بوابة-تعميم-hybrid.txt")

# =====================================================================
# خطط محتجزة جديدة (لم تُستخدم في الضبط) — kind كما في وحدة v3:
# propose_cut_retake تُقترح، وكل ما عداها يُبقى
# =====================================================================
GATE_PLANS = {
    "منارة-الساحل": {"seed": 20270511, "lead": 1.4, "plan": [
        ("وصلت المنارة قبل العشاء ولقيت بابها مفتوح",
         "propose_cut_retake", 0.8),
        ("وصلت إلى المنارة قبل العشاء وكان بابها مفتوحا",
         "keep", 0.6),
        ("صعدت الدرج الحلزوني وأنا أسمع صوت البحر",
         "keep", 3.1),
        ("شفت نورا يتحرك فوق", "propose_cut_retake", 0.6),
        ("يعني لحظة", "keep_interjection", 0.5),
        ("لمحت ضوءا يتحرك فوق رأسي ببطء", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني وقلبي يدق", "keep_stumble", 2.8),
        ("حاولت أشغل الكشاف فلقِيته مطفي", "propose_cut_retake", 0.9),
        ("حاولت تشغيل المصباح فوجدته مطفيا تماما", "keep", 0.6),
        ("عديت درجات السلم عشرين درجة", "keep", 0.5),
        ("عديت درجات السلم ثلاثين درجة", "keep", 0.5),
        ("نزلت أركض صوب الشاطئ وما التفت وراي", "keep", 0.0),
    ]},
    "نفق-الطريق": {"seed": 20270529, "lead": 1.15, "plan": [
        ("تعطلت سيارتي عند مدخل النفق آخر الليل",
         "propose_cut_retake", 0.7),
        ("وقفت عربيتي عند مدخل النفق آخر الليل فجأة",
         "keep", 0.6),
        ("مشيت داخل النفق وأنا أطالع الظلام قدامي",
         "keep", 3.4),
        ("سمعت صوت محرك يقترب من وراي", "propose_cut_retake", 0.8),
        ("وصلني حس محرك يقترب من خلفي ببطء", "keep", 0.6),
        ("التفت بسرعة فما شفت أي سيارة", "keep", 0.6),
        ("ركضت صوب مخرج النفق ويدي ترتجف",
         "propose_cut_retake", 0.6),
        ("لا لحظة", "keep_interjection", 0.5),
        ("جريت نحو مخرج النفق ويدي ترتجف من الخوف", "keep", 0.7),
        ("سمعت خطوات خطوات تردد صداها في النفق",
         "keep_stumble", 2.7),
        ("شفت رجلا واقفا عند آخر النفق", "keep", 0.5),
        ("شفت امرأة واقفة عند آخر النفق", "keep", 0.5),
        ("طلعت من النفق مع أول نور الفجر", "keep", 0.0),
    ]},
    "بيت-الطين": {"seed": 20270613, "lead": 1.7, "plan": [
        ("دخلت بيت الطين القديم ولقيت ريحته غريبة",
         "propose_cut_retake", 0.8),
        ("دخلت إلى بيت الطين العتيق وكانت ريحته غريبة",
         "keep", 0.6),
        ("سمعت صرير خشب من فوق السقف", "keep", 3.0),
        ("فتحت باب الغرفة الداخلية وشفت", "propose_cut_retake", 0.7),
        ("طيب فتحت باب الحجرة الداخلية وشفت سريرا مغطى",
         "keep", 0.6),
        ("رفعت الغطاء ببطء ولقيت تحته صندوقا صغيرا", "keep", 0.6),
        ("حاولت أفتح الصندوق فلقِيته مقفل", "propose_cut_retake", 0.9),
        ("حاولت فتح الصندوق فوجدته مقفلا بإحكام", "keep", 0.6),
        ("ثم انطفأ نور الفانوس نور الفانوس فجأة",
         "keep_stumble", 2.6),
        ("لقيت مفتاحا صدئا تحت السجادة", "keep", 0.5),
        ("لقيت سكينا صدئة تحت السجادة", "keep", 0.5),
        ("طلعت من البيت وما رجعت له أبدا", "keep", 0.0),
    ]},
    "سوق-قديم": {"seed": 20270627, "lead": 1.3, "plan": [
        ("مشيت في السوق القديم بعد ما سكرت المحلات",
         "propose_cut_retake", 0.8),
        ("سرت في السوق العتيق بعد ما أغلقت المحلات",
         "keep", 0.6),
        ("كل ليلة أسمع صوت أجراس من آخر الزقاق", "keep", 3.3),
        ("ناديت صاحب الدكان", "propose_cut_retake", 0.6),
        ("يعني لحظة", "keep_interjection", 0.5),
        ("ناديت صاحب الدكان فما رد علي أحد", "keep", 0.6),
        ("رجعت صوب بوابة السوق وقفلت الباب وراي", "keep", 0.6),
        ("شفت ظل طفل يمر بين المحلات", "propose_cut_retake", 0.9),
        ("لمحت خيال صغير يمر بين المحلات ببطء", "keep", 0.6),
        ("وقفت مكاني وقفت مكاني ما أقدر أتحرك",
         "keep_stumble", 2.9),
        ("كان الجو غيما والهوا هادي", "keep", 0.5),
        ("كان الجو صحوا والهوا قوي", "keep", 0.5),
        ("من يومها ما عاد دخلت السوق بالليل", "keep", 0.0),
    ]},
}

# أزواج زوجية جديدة: (أ، ب، محاولة؟، سلبي شديد؟)
GATE_PAIRS = [
    ("أطفأت مصباح المجلس ونمت على الكنبة",
     "طفيت كشاف المجلس ورقدت على الأريكة", True, False),
    ("سمعت نباح كلب من بعيد",
     "وصلني صوت كلب ينبح من مسافة", True, False),
    ("فتحت حقيبتي ولقيت",
     "فتحت شنطتي ووجدت مفتاحا صغيرا", True, False),
    ("ركضت نحو الباب وأنا خائف",
     "جريت صوب الباب وأنا مرعوب", True, False),
    ("وقفت أمام المرآة وشفت وجهي",
     "وقفت قدام المراية ولمحت وجهي شاحبا", True, False),
    ("نزلت إلى القبو ببطء",
     "هبطت إلى البدروم على مهل", True, False),
    ("حاولت أشغل المروحة وما اشتغلت",
     "حاولت تشغيل المروحة فلم تعمل أبدا", True, False),
    ("طلعت فوق السطح أدور أخوي",
     "صعدت إلى السقف أبحث عن أخي", True, False),
    ("سمعت همسا خلف الستارة",
     "وصلني وشوشة ورا الستارة", True, False),
    ("قعدت جنب النافذة أنتظر",
     "جلست قرب الشباك أستنى", True, False),
    ("طاح الكتاب من الرف فجأة",
     "سقط الكتاب من الرف بغتة", True, False),
    ("دخلت المطبخ ولقيت النور شغال",
     "دخلت المطبخ وكان الضوء شغالا", True, False),
    ("لقيت خاتما ذهبيا تحت الوسادة",
     "لقيت سلسلة ذهبية تحت الوسادة", False, True),
    ("كان الجو غيما والريح هادية",
     "كان الجو صحوا والريح قوية", False, True),
    ("شفت زوجتي واقفة عند الشباك",
     "شفت زوجي واقفا عند الشباك", False, True),
    ("سمعت الطرق أربع مرات ورا بعض",
     "سمعت الطرق سبع مرات ورا بعض", False, True),
    ("ما دخلت الغرفة ذيك الليلة",
     "دخلت الغرفة ذيك الليلة ثم نمت", False, True),
    ("نمت في بيت جدي ذيك الليلة",
     "نمت في بيت خالي ذيك الليلة", False, True),
    ("وصلنا السوق يوم الخميس بالليل",
     "وصلنا السوق يوم الجمعة بالليل", False, True),
    ("هي اللي فتحت باب الحوش",
     "هو اللي فتح باب الحوش", False, True),
    ("كان لون السيارة أسود تماما",
     "كان لون السيارة أبيض تماما", False, True),
    ("شفت كلبا أسود عند البوابة",
     "شفت قطا أسود عند البوابة", False, True),
    ("وصلت باب البيت ووقفت",
     "وصلت باب البيت ووقفت ثم سمعت صراخا من الداخل وركضت",
     False, False),
    ("فتحت الدرج ببطء",
     "فتحت الدرج ببطء وطلعت منه رسائل قديمة وصورا ممزقة",
     False, False),
]

# =====================================================================
# معايير مجمدة معلنة قبل التشغيل — نجاحها كلها شرط اقتراح الفرض
# =====================================================================
CRITERIA = {
    "plans_retakes_hybrid_fn_max": 0,
    "plans_retakes_hybrid_fp_max": 0,
    "plans_retakes_hybrid_f1_gte_old": True,
    "plans_retakes_hybrid_f1_gte_v3": True,
    "pairs_hybrid_tp_min_of_12": 10,
    "pairs_hybrid_fp_max_of_12": 1,
    "pairs_severe_fp_max": 0,
    "pairs_hybrid_tp_gte_old": True,
    "pairs_hybrid_fp_lte_old": True,
    "pairs_hybrid_tp_gte_v3": True,
    "pairs_hybrid_fp_lte_v3": True,
    "silence_hybrid_all_long_hit": True,
    "silence_hybrid_speech_eaten_per_plan_max_s": 0.05,
    "silence_hybrid_hit_gte_old": True,
    "align_hybrid_mae_per_plan_max_s": 0.10,
    "align_hybrid_mae_mean_lte_old_mean": True,
    "align_hybrid_mae_mean_lte_v3_mean": True,
    "align_hybrid_mae_worst_lte_old_worst": True,
    "align_hybrid_mae_worst_lte_v3_worst": True,
    "align_hybrid_within100_mean_gte_old_minus": 0.02,
    "align_hybrid_within100_mean_gte_v3": True,
    "align_hybrid_mixes_guard_and_v3": True,
    "align_anchored_hybrid_mae_per_plan_max_s": 0.09,
    "align_anchored_hybrid_mae_mean_lte_old_plus_s": 0.005,
    "align_anchored_hybrid_mae_worst_lte_old_worst_plus_s": 0.01,
    "align_anchored_hybrid_within100_gte_old_minus": 0.02,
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
    v3 = _load("gate_hybrid_v3", "تدريب-واقعي-أصعب.py")
    hyb = _load("gate_hybrid", "hybrid-محاذاة-وكشف.py")
    ret = v3._retakes()
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_old", "ret_v3", "ret_hybrid")}
    agg.update({
        "sil_old_hit": 0, "sil_hybrid_hit": 0, "sil_long": 0,
        "mae_old": [], "mae_v3": [], "mae_hybrid": [],
        "w100_old": [], "w100_v3": [], "w100_hybrid": [],
        "mae_anchor_old": [], "mae_anchor_v3": [],
        "mae_anchor_hybrid": [], "w100_anchor_old": [],
        "w100_anchor_hybrid": [], "anchor_fallbacks": 0,
        "picks": {}})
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
        # hybrid: محاولات + صمت + محاذاة بلا/بمراسٍ
        h_det = hyb.detect_retakes_hybrid(sents)
        ev["retakes_hybrid"] = v3._retake_metrics(
            h_det["proposals"], utts)
        h_sil, _sm = hyb.propose_silence_hybrid(data["realistic"])
        ev["silence_hybrid"] = v3._silence_metrics(
            h_sil, utts, spec["lead"])
        h_words, h_meta = hyb.align_hybrid(script, data["realistic"])
        ev["alignment_hybrid"] = real.timing_metrics(h_words, ref)
        ev["alignment_hybrid_method"] = h_meta.get("method")
        ev["alignment_hybrid_picks"] = h_meta.get("picks")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        old_aw, _gm, _d = real.align_with_guard(
            script, data["realistic"], anchors_ext=anchors)
        v3_aw, v3_ameta = v3.align_harder_default(
            script, data["realistic"], anchors=anchors)
        h_aw, h_ameta = hyb.align_hybrid(
            script, data["realistic"], anchors=anchors)
        ev["alignment_anchored_before"] = real.timing_metrics(
            old_aw, ref)
        ev["alignment_anchored_v3"] = real.timing_metrics(v3_aw, ref)
        ev["alignment_anchored_hybrid"] = real.timing_metrics(
            h_aw, ref)
        ev["alignment_anchored_hybrid_method"] = h_ameta.get("method")
        ev["alignment_anchored_hybrid_picks"] = h_ameta.get("picks")
        ev["alignment_anchored_fallback"] = (
            "fallback" in str(h_ameta.get("method", "")))
        ev["auto_delete_hybrid"] = any(
            p.get("auto_delete")
            for p in h_det["proposals"] + h_sil)
        plans_out[name] = ev
        for key, src in (("ret_old", ev["retakes_before"]),
                         ("ret_v3", ev["retakes_after"]),
                         ("ret_hybrid", ev["retakes_hybrid"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        agg["sil_old_hit"] += ev["silence_before"]["hit"]
        agg["sil_hybrid_hit"] += ev["silence_hybrid"]["hit"]
        agg["sil_long"] += ev["silence_hybrid"]["long_pauses"]
        agg["mae_old"].append(ev["alignment_before"]["mae_start_s"])
        agg["mae_v3"].append(ev["alignment_after"]["mae_start_s"])
        agg["mae_hybrid"].append(
            ev["alignment_hybrid"]["mae_start_s"])
        agg["w100_old"].append(ev["alignment_before"]["within_100ms"])
        agg["w100_v3"].append(ev["alignment_after"]["within_100ms"])
        agg["w100_hybrid"].append(
            ev["alignment_hybrid"]["within_100ms"])
        agg["mae_anchor_old"].append(
            ev["alignment_anchored_before"]["mae_start_s"])
        agg["mae_anchor_v3"].append(
            ev["alignment_anchored_v3"]["mae_start_s"])
        agg["mae_anchor_hybrid"].append(
            ev["alignment_anchored_hybrid"]["mae_start_s"])
        agg["w100_anchor_old"].append(
            ev["alignment_anchored_before"]["within_100ms"])
        agg["w100_anchor_hybrid"].append(
            ev["alignment_anchored_hybrid"]["within_100ms"])
        agg["anchor_fallbacks"] += 1 if ev[
            "alignment_anchored_fallback"] else 0
        for pk, n in (h_meta.get("picks") or {}).items():
            agg["picks"][pk] = agg["picks"].get(pk, 0) + n
        print(f"[{name}] محاولات hybrid "
              f"TP{ev['retakes_hybrid']['tp']} "
              f"FP{ev['retakes_hybrid']['fp']} "
              f"FN{ev['retakes_hybrid']['fn']} | صمت "
              f"{ev['silence_hybrid']['hit']}/"
              f"{ev['silence_hybrid']['long_pauses']} | MAE قائم/v3/"
              f"hybrid {ev['alignment_before']['mae_start_s']}/"
              f"{ev['alignment_after']['mae_start_s']}/"
              f"{ev['alignment_hybrid']['mae_start_s']} | مراسٍ "
              f"{ev['alignment_anchored_before']['mae_start_s']}/"
              f"{ev['alignment_anchored_v3']['mae_start_s']}/"
              f"{ev['alignment_anchored_hybrid']['mae_start_s']}",
              flush=True)
    pairs_old, _ = _pair_metrics(GATE_PAIRS, ret.pair_similarity)
    pairs_v3, _ = _pair_metrics(GATE_PAIRS, v3.pair_similarity_v3)
    pairs_hybrid, pair_rows = _pair_metrics(
        GATE_PAIRS, hyb.pair_similarity_hybrid)
    mean = lambda xs: round(sum(xs) / len(xs), 4)
    summary = {
        "plans_retakes_old": {**agg["ret_old"],
                              "f1": _f1(agg["ret_old"])},
        "plans_retakes_v3": {**agg["ret_v3"],
                             "f1": _f1(agg["ret_v3"])},
        "plans_retakes_hybrid": {**agg["ret_hybrid"],
                                 "f1": _f1(agg["ret_hybrid"])},
        "pairs_old": pairs_old, "pairs_v3": pairs_v3,
        "pairs_hybrid": pairs_hybrid,
        "silence_old_hit": agg["sil_old_hit"],
        "silence_hybrid_hit": agg["sil_hybrid_hit"],
        "silence_long_total": agg["sil_long"],
        "silence_hybrid_speech_eaten_max_s": max(
            p["silence_hybrid"]["speech_eaten_s"]
            for p in plans_out.values()),
        "align_mae_old_mean_s": mean(agg["mae_old"]),
        "align_mae_v3_mean_s": mean(agg["mae_v3"]),
        "align_mae_hybrid_mean_s": mean(agg["mae_hybrid"]),
        "align_mae_old_worst_s": max(agg["mae_old"]),
        "align_mae_v3_worst_s": max(agg["mae_v3"]),
        "align_mae_hybrid_worst_s": max(agg["mae_hybrid"]),
        "align_within100_old_mean": mean(agg["w100_old"]),
        "align_within100_v3_mean": mean(agg["w100_v3"]),
        "align_within100_hybrid_mean": mean(agg["w100_hybrid"]),
        "align_hybrid_picks": agg["picks"],
        "align_anchored_mae_old_mean_s": mean(agg["mae_anchor_old"]),
        "align_anchored_mae_v3_mean_s": mean(agg["mae_anchor_v3"]),
        "align_anchored_mae_hybrid_mean_s": mean(
            agg["mae_anchor_hybrid"]),
        "align_anchored_mae_hybrid_worst_s": max(
            agg["mae_anchor_hybrid"]),
        "align_anchored_mae_old_worst_s": max(agg["mae_anchor_old"]),
        "align_anchored_within100_old_mean": mean(
            agg["w100_anchor_old"]),
        "align_anchored_within100_hybrid_mean": mean(
            agg["w100_anchor_hybrid"]),
        "align_anchored_fallbacks": agg["anchor_fallbacks"],
        "auto_delete_any": any(
            p["auto_delete_any"] or p["auto_delete_hybrid"]
            for p in plans_out.values()),
    }
    c = CRITERIA
    mixes = (agg["picks"].get("guard", 0)
             + agg["picks"].get("blend_guard_v3", 0) > 0
             and agg["picks"].get("v3_island", 0)
             + agg["picks"].get("blend_guard_v3", 0) > 0)
    checks = [
        ("خطط محاولات hybrid بلا FN",
         summary["plans_retakes_hybrid"]["fn"]
         <= c["plans_retakes_hybrid_fn_max"],
         summary["plans_retakes_hybrid"]),
        ("خطط محاولات hybrid بلا FP",
         summary["plans_retakes_hybrid"]["fp"]
         <= c["plans_retakes_hybrid_fp_max"],
         summary["plans_retakes_hybrid"]),
        ("خطط محاولات F1 hybrid >= قائم",
         summary["plans_retakes_hybrid"]["f1"]
         >= summary["plans_retakes_old"]["f1"],
         [summary["plans_retakes_old"]["f1"],
          summary["plans_retakes_hybrid"]["f1"]]),
        ("خطط محاولات F1 hybrid >= v3",
         summary["plans_retakes_hybrid"]["f1"]
         >= summary["plans_retakes_v3"]["f1"],
         [summary["plans_retakes_v3"]["f1"],
          summary["plans_retakes_hybrid"]["f1"]]),
        ("أزواج TP hybrid >= 10/12",
         pairs_hybrid["tp"] >= c["pairs_hybrid_tp_min_of_12"],
         pairs_hybrid),
        ("أزواج FP hybrid <= 1/12",
         pairs_hybrid["fp"] <= c["pairs_hybrid_fp_max_of_12"],
         pairs_hybrid),
        ("أزواج سلبية شديدة FP=0",
         pairs_hybrid["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_hybrid),
        ("أزواج TP hybrid >= قائم",
         pairs_hybrid["tp"] >= pairs_old["tp"],
         [pairs_old, pairs_hybrid]),
        ("أزواج FP hybrid <= قائم",
         pairs_hybrid["fp"] <= pairs_old["fp"],
         [pairs_old, pairs_hybrid]),
        ("أزواج TP hybrid >= v3",
         pairs_hybrid["tp"] >= pairs_v3["tp"],
         [pairs_v3, pairs_hybrid]),
        ("أزواج FP hybrid <= v3",
         pairs_hybrid["fp"] <= pairs_v3["fp"],
         [pairs_v3, pairs_hybrid]),
        ("صمت hybrid يصيب كل الطويل",
         summary["silence_hybrid_hit"]
         == summary["silence_long_total"],
         [summary["silence_hybrid_hit"],
          summary["silence_long_total"]]),
        ("صمت hybrid أكل كلام <= 0.05ث/خطة",
         summary["silence_hybrid_speech_eaten_max_s"]
         <= c["silence_hybrid_speech_eaten_per_plan_max_s"],
         summary["silence_hybrid_speech_eaten_max_s"]),
        ("صمت hybrid إصابة >= قائم",
         summary["silence_hybrid_hit"] >= summary["silence_old_hit"],
         [summary["silence_old_hit"], summary["silence_hybrid_hit"]]),
        ("محاذاة MAE hybrid <= 0.10ث/خطة",
         summary["align_mae_hybrid_worst_s"]
         <= c["align_hybrid_mae_per_plan_max_s"],
         summary["align_mae_hybrid_worst_s"]),
        ("محاذاة MAE متوسط hybrid <= قائم",
         summary["align_mae_hybrid_mean_s"]
         <= summary["align_mae_old_mean_s"],
         [summary["align_mae_old_mean_s"],
          summary["align_mae_hybrid_mean_s"]]),
        ("محاذاة MAE متوسط hybrid <= v3",
         summary["align_mae_hybrid_mean_s"]
         <= summary["align_mae_v3_mean_s"],
         [summary["align_mae_v3_mean_s"],
          summary["align_mae_hybrid_mean_s"]]),
        ("محاذاة MAE أسوأ hybrid <= أسوأ قائم",
         summary["align_mae_hybrid_worst_s"]
         <= summary["align_mae_old_worst_s"],
         [summary["align_mae_old_worst_s"],
          summary["align_mae_hybrid_worst_s"]]),
        ("محاذاة MAE أسوأ hybrid <= أسوأ v3",
         summary["align_mae_hybrid_worst_s"]
         <= summary["align_mae_v3_worst_s"],
         [summary["align_mae_v3_worst_s"],
          summary["align_mae_hybrid_worst_s"]]),
        ("محاذاة within100 hybrid >= قائم-0.02",
         summary["align_within100_hybrid_mean"]
         >= summary["align_within100_old_mean"]
         - c["align_hybrid_within100_mean_gte_old_minus"],
         [summary["align_within100_old_mean"],
          summary["align_within100_hybrid_mean"]]),
        ("محاذاة within100 hybrid >= v3",
         summary["align_within100_hybrid_mean"]
         >= summary["align_within100_v3_mean"],
         [summary["align_within100_v3_mean"],
          summary["align_within100_hybrid_mean"]]),
        ("محاذاة hybrid يمزج قائمًا وv3 فعلًا", mixes, agg["picks"]),
        ("محاذاة مراسٍ MAE hybrid <= 0.09ث/خطة",
         summary["align_anchored_mae_hybrid_worst_s"]
         <= c["align_anchored_hybrid_mae_per_plan_max_s"],
         summary["align_anchored_mae_hybrid_worst_s"]),
        ("محاذاة مراسٍ متوسط hybrid <= قائم+0.005",
         summary["align_anchored_mae_hybrid_mean_s"]
         <= summary["align_anchored_mae_old_mean_s"]
         + c["align_anchored_hybrid_mae_mean_lte_old_plus_s"],
         [summary["align_anchored_mae_old_mean_s"],
          summary["align_anchored_mae_hybrid_mean_s"]]),
        ("محاذاة مراسٍ أسوأ hybrid <= أسوأ قائم+0.01",
         summary["align_anchored_mae_hybrid_worst_s"]
         <= summary["align_anchored_mae_old_worst_s"]
         + c["align_anchored_hybrid_mae_worst_lte_old_worst_plus_s"],
         [summary["align_anchored_mae_old_worst_s"],
          summary["align_anchored_mae_hybrid_worst_s"]]),
        ("محاذاة مراسٍ within100 hybrid >= قائم-0.02",
         summary["align_anchored_within100_hybrid_mean"]
         >= summary["align_anchored_within100_old_mean"]
         - c["align_anchored_hybrid_within100_gte_old_minus"],
         [summary["align_anchored_within100_old_mean"],
          summary["align_anchored_within100_hybrid_mean"]]),
        ("محاذاة مراسٍ بلا رجوع للقائم وحده",
         summary["align_anchored_fallbacks"] == 0,
         summary["align_anchored_fallbacks"]),
        ("لا حذف آلي", summary["auto_delete_any"] is False,
         summary["auto_delete_any"]),
    ]
    passed = all(ok for _n, ok, _d in checks)
    result = {
        "gate": "بوابة تعميم hybrid على بذور وخطط وأزواج محتجزة جديدة",
        "fingerprint_sha256": fingerprint(),
        "criteria_declared": CRITERIA,
        "seeds": {k: v["seed"] for k, v in GATE_PLANS.items()},
        "leads": {k: v["lead"] for k, v in GATE_PLANS.items()},
        "plans": plans_out, "pairs_rows_hybrid": pair_rows,
        "summary": summary,
        "checks": [{"name": n, "pass": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("اقتراح فرض hybrid افتراضيًا في --align-script "
                     "و«محاولات» مع مفتاح رجوع للقائم؛ الدمج في "
                     "برنامج.py للمنسق" if passed else
                     "لا فرض: بقي القائم افتراضيًا وhybrid اختياريًا؛ "
                     "الفشل موثّق بالأرقام أعلاه"),
        "limits": "فورمانت مركّب لا راوٍ بشري، VAD/محاذاة خوارزمية "
                  "بلا نموذج عصبي/فونيمي، معجم يدوي بلا تضمين، "
                  "لا سماع بشري ولا فحص هاتف، غير جاهز لاعتماد "
                  "نشر؛ اقتراحات فقط auto_delete=False باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1, default=str)
    lines = ["تقرير بوابة تعميم hybrid (بذور وخطط وأزواج محتجزة "
             "جديدة، معايير مجمدة قبل التشغيل)",
             "=" * 64,
             f"بصمة الخطط+الأزواج+المعايير: {fingerprint()}",
             f"بذور: {result['seeds']}"]
    for name, ev in plans_out.items():
        lines += [
            f"[{name}] مدة {ev['duration_s']}ث بذرة {ev['seed']}",
            f"  محاولات TP/FP/FN قائم/v3/hybrid: "
            f"{ev['retakes_before']['tp']}/{ev['retakes_before']['fp']}/"
            f"{ev['retakes_before']['fn']} | "
            f"{ev['retakes_after']['tp']}/{ev['retakes_after']['fp']}/"
            f"{ev['retakes_after']['fn']} | "
            f"{ev['retakes_hybrid']['tp']}/"
            f"{ev['retakes_hybrid']['fp']}/"
            f"{ev['retakes_hybrid']['fn']}",
            f"  صمت طويل قائم/hybrid: "
            f"{ev['silence_before']['hit']}/"
            f"{ev['silence_before']['long_pauses']} | "
            f"{ev['silence_hybrid']['hit']}/"
            f"{ev['silence_hybrid']['long_pauses']} "
            f"(أكل {ev['silence_hybrid']['speech_eaten_s']}ث)",
            f"  محاذاة MAE قائم/v3/hybrid: "
            f"{ev['alignment_before']['mae_start_s']}ث | "
            f"{ev['alignment_after']['mae_start_s']}ث | "
            f"{ev['alignment_hybrid']['mae_start_s']}ث "
            f"(within100: {ev['alignment_before']['within_100ms']} | "
            f"{ev['alignment_after']['within_100ms']} | "
            f"{ev['alignment_hybrid']['within_100ms']}) "
            f"picks={ev['alignment_hybrid_picks']}",
            f"  محاذاة بمراسٍ MAE قائم/v3/hybrid: "
            f"{ev['alignment_anchored_before']['mae_start_s']}ث | "
            f"{ev['alignment_anchored_v3']['mae_start_s']}ث | "
            f"{ev['alignment_anchored_hybrid']['mae_start_s']}ث "
            f"picks={ev['alignment_anchored_hybrid_picks']}"]
    lines.append(f"أزواج قائم: {pairs_old}")
    lines.append(f"أزواج v3: {pairs_v3}")
    lines.append(f"أزواج hybrid: {pairs_hybrid}")
    lines.append(f"ملخص: {json.dumps(summary, ensure_ascii=False)}")
    for n, ok, d in checks:
        lines.append(f"[{'ناجح' if ok else 'فاشل'}] {n} — {d}")
    lines.append(f"الحكم: {'نجاح' if passed else 'فشل'} "
                 f"({sum(ok for _n, ok, _d in checks)}/{len(checks)}) — "
                 f"{result['decision']}")
    lines.append("حدود: " + result["limits"])
    with open(RESULTS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return result


def run_consistency_tests():
    """اختبار اتساق: بصمة النتائج = الحالية، الحكم يطابق الفحوص،
    ولا حذف آلي. لا يفحص برنامج.py: الدمج والفرض للمنسق."""
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:400]})

    if not os.path.isfile(RESULTS_JSON):
        chk("results_exist", False,
            "شغّل: بوابة-تعميم-hybrid.py تشغيل")
        return {"passed": 0, "total": 1, "all_pass": False,
                "checks": checks}
    with open(RESULTS_JSON, encoding="utf-8") as f:
        result = json.load(f)
    chk("fingerprint_matches_declared",
        result.get("fingerprint_sha256") == fingerprint(),
        result.get("fingerprint_sha256"))
    chk("criteria_match_declared",
        result.get("criteria_declared") == CRITERIA)
    chk("passed_matches_checks",
        result["passed"] == all(c["pass"] for c in result["checks"]),
        result["passed"])
    chk("decision_matches_gate",
        ("اقتراح فرض" in result["decision"]) == bool(result["passed"]),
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
