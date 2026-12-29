#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-الخامس.py — بوابة محتجزة جديدة تمامًا
للمرشح الخامس (مرشح-hybrid-الخامس.py).

الخطط الأربع (ورشة النجار، مزرعة الجد، محطة الليل، بيت
الطين) والأزواج الـ36 والبذور أدناه كُتبت لهذه البوابة
فقط، بلا تقاطع جمل/أزواج مع بوابات hybrid/التالي/اللاحق/بعد اللاحق
ولا مع بيانات ضبط المرشح (أخطاء بوابة بعد اللاحق المكشوفة
وأزواج v3/القائم واختبارات المرشح الذاتية)، ولم تُشغَّل
عليها أي نسخة من المرشح قبل تثبيت هذا الملف وبصمته.
المعايير CRITERIA معلنة هنا قبل التشغيل بنفس عتبات بوابة
بعد اللاحق، وبصمة SHA-256 للخطط+الأزواج+المعايير تُحفظ في
بصمة-بوابة-مرشح-hybrid-الخامس-قبل-التشغيل.txt قبل
التشغيل وفي النتائج؛ أي تعديل لاحق يغيّر البصمة ويُلزم
بوابة جديدة ببيانات جديدة (وضع «اختبار» يتحقق منها).

المقارنة على نفس الخام الموسوم: hybrid والمرشح اللاحق
السابق مقابل المرشح الخامس (محاولات خطط وأزواج عند
عتبة 0.55، صمت، محاذاة بلا/بمراسٍ). قرار الفرض: نجاح
كل المعايير = تجهيز المرشح للدمج اقتراحَ قص فقط مع
مفتاح رجوع (الدمج في برنامج.py للمنسق، لا يُعدَّل هنا).
أي فشل = لا فرض ولا دمج افتراضي ويبقى اختياريًا بسبب
مقاس موثق. auto_delete=False دائمًا؛ لا حذف آلي ولا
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
    HERE, "نتائج-بوابة-مرشح-hybrid-الخامس.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-الخامس.txt")
FINGERPRINT_TXT = os.path.join(
    HERE, "بصمة-بوابة-مرشح-hybrid-الخامس-قبل-التشغيل.txt")

GATE_PLANS = {
    "ورشة-النجار": {"seed": 20290803, "lead": 1.35, "plan": [
        ("دخلت ورشة النجار بعد المغرب وسمعت",
         "propose_cut_retake", 0.7),
        ("دخلت ورشة النجار بعد المغرب وسمعت صوت منشار",
         "keep", 0.6),
        ("مشيت بين ألواح الخشب وأنا أدور المسامير", "keep", 3.0),
        ("حطيت المطرقة على الطاولة وجلست",
         "propose_cut_retake", 0.6),
        ("لحظة بس أجهزها", "keep_interjection", 0.5),
        ("وضعت المطرقة فوق الميز وقعدت", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والمطرقة بيدي",
         "keep_stumble", 2.8),
        ("قفلت باب الورشة ورجعت البيت",
         "propose_cut_retake", 0.8),
        ("سكرت باب الورشة وعدت إلى المنزل", "keep", 0.6),
        ("سكرت باب الورشة وعدت إلى المنزل ثم سمعت طرقا وراي",
         "keep", 2.7),
        ("شفت كاميرا صغيرة فوق الرف", "keep", 0.5),
        ("شفت سماعة صغيرة فوق الرف", "keep", 0.6),
        ("نمت وأنا أفكر بصوت المنشار", "keep", 0.0),
    ]},
    "مزرعة-الجد": {"seed": 20290817, "lead": 1.3, "plan": [
        ("نزلت مزرعة الجد مع الشروق ولمحت",
         "propose_cut_retake", 0.8),
        ("نزلت مزرعة الجد مع الشروق ولمحت ظلا عند البئر",
         "keep", 0.6),
        ("مشيت بين أشجار الليمون أجمع الثمر", "keep", 3.1),
        ("قعدت قدام باب المخزن أستريح",
         "propose_cut_retake", 0.6),
        ("دقيقة أضبط الكاميرا", "keep_interjection", 0.5),
        ("جلست أمام باب المخزن أرتاح", "keep", 0.7),
        ("سكت مكاني سكت مكاني وأنا أسمع الخرير",
         "keep_stumble", 2.9),
        ("شلت سلة الليمون وحطيتها عند الباب",
         "propose_cut_retake", 0.9),
        ("رفعت سلة الليمون ووضعتها قرب البوابة", "keep", 0.6),
        ("رفعت سلة الليمون ووضعتها قرب البوابة ثم لمحت رجلا "
         "بين الأشجار", "keep", 2.7),
        ("كان لون باب المخزن أزرق", "keep", 0.5),
        ("كان لون باب المخزن أخضر", "keep", 0.6),
        ("رجعت البيت قبل حر الظهر", "keep", 0.0),
    ]},
    "محطة-الليل": {"seed": 20290831, "lead": 1.45, "plan": [
        ("وصلت محطة الليل آخر الليل وشفت",
         "propose_cut_retake", 0.7),
        ("وصلت محطة الليل آخر الليل ولمحت قطارا واقفا",
         "keep", 0.6),
        ("قعدت على مقعد خشبي أطالع السكة", "keep", 3.2),
        ("سمعت صفارة بعيدة من ورا المحطة",
         "propose_cut_retake", 0.6),
        ("خليني أعيدها", "keep_interjection", 0.5),
        ("وصلني صوت صفارة بعيدة من خلف المحطة", "keep", 0.7),
        ("وقفت مكاني وقفت مكاني وحقيبتي بيدي",
         "keep_stumble", 2.8),
        ("مشيت حتى وصلت المسجد الصغير",
         "propose_cut_retake", 0.8),
        ("سرت لين وصلت الجامع الصغير", "keep", 0.6),
        ("سرت لين وصلت الجامع الصغير ثم سمعت الأذان",
         "keep", 2.6),
        ("عديت المقاعد حول المحطة خمسة مقاعد", "keep", 0.5),
        ("عديت المقاعد حول المحطة تسعة مقاعد", "keep", 0.6),
        ("ركبت القطار وأنا أرتجف من البرد", "keep", 0.0),
    ]},
    "بيت-الطين": {"seed": 20290914, "lead": 1.25, "plan": [
        ("فتحت باب بيت الطين وشفت", "propose_cut_retake", 0.7),
        ("فتحت باب بيت الطين ولمحت فانوسا مضيئا", "keep", 0.6),
        ("مشيت في الممر الطويل أمسك الجدار", "keep", 3.3),
        ("وضعت المقعد خلف الشباك وقعدت",
         "propose_cut_retake", 0.6),
        ("ثانية بس أكملها", "keep_interjection", 0.5),
        ("حطيت المقعد ورا النافذة وجلست", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني والفانوس بيدي",
         "keep_stumble", 2.8),
        ("طفيت فانوس الممر ونمت", "propose_cut_retake", 0.8),
        ("أطفأت مصباح الممر ورقدت", "keep", 0.6),
        ("أطفأت مصباح الممر ورقدت ثم سمعت خطوات على السطح",
         "keep", 2.7),
        ("سمعت صوت أخوي يناديني من الحوش", "keep", 0.5),
        ("سمعت صوت أختي تناديني من الحوش", "keep", 0.6),
        ("طلعت مع الفجر وسكرت الباب وراي", "keep", 0.0),
    ]},
}

# أزواج جديدة: (أ، ب، محاولة؟، سلبي شديد؟) 18 موجبة + 18 سالبة
GATE_PAIRS = [
    ("فتحت خزانة الملابس وشفت",
     "فتحت خزانة الملابس ولمحت ثوبا غريبا", True, False),
    ("سكرت شباك الغرفة ورجعت السرير",
     "أغلقت نافذة الحجرة وعدت إلى السرير", True, False),
    ("شلت الصندوق من عند الخزانة",
     "رفعت العلبة من قرب الخزانة", True, False),
    ("قعدت جنب الباب أستنى أخوي",
     "جلست قرب الباب أنتظر أخي", True, False),
    ("سمعت طرقا قويا على باب الشقة",
     "وصلني خبط قوي على باب الشقة", True, False),
    ("حطيت جوالي في جيبي وطلعت",
     "وضعت هاتفي داخل جيبي وخرجت", True, False),
    ("ركضت صوب البئر وأنا خايف",
     "جريت نحو البئر وأنا خايف", True, False),
    ("وقفت ورا السيارة أطالع الطريق",
     "توقفت خلف العربية أنظر إلى الطريق", True, False),
    ("مشيت لين وصلت الدكان",
     "سرت حتى وصلت المحل", True, False),
    ("قعدت في المقهى جنب الشباك",
     "جلست في الكوفي قرب النافذة", True, False),
    ("طفيت لمبة الصالة وقعدت",
     "أطفأت نور المجلس وجلست", True, False),
    ("لقيت مفتاحا قديما في الدرج",
     "وجدت مفتاحا قديما داخل الدرج", True, False),
    ("فتحت باب الثلاجة ولمحت",
     "فتحت باب الثلاجة وشفت علبة سوداء", True, False),
    ("قفلت باب السطح ونزلت الدرج",
     "سكرت باب السطح وهبطت السلم", True, False),
    ("شفت رجلا يعبر عند باب السوق",
     "لمحت رجلا يمر قرب بوابة السوق", True, False),
    ("حطيت الكاميرا على الطاولة وجلست",
     "وضعت كاميرا فوق الميز وقعدت", True, False),
    ("وقفت قدام باب المدرسة أنتظر",
     "توقفت أمام باب المدرسة أنتظر", True, False),
    ("نزلت من الباص ومشيت صوب البيت",
     "هبطت من الباص وسرت نحو المنزل", True, False),
    ("شفت حصانا أبيض عند البئر",
     "شفت حمارا أبيض عند البئر", False, True),
    ("شفت قطة سوداء عند البركة",
     "شفت بطة سوداء عند البركة", False, True),
    ("كان لون سيارتي أبيض",
     "كان لون سيارتي أسود", False, True),
    ("دقيت باب الجيران أربع مرات",
     "دقيت باب الجيران تسع مرات", False, True),
    ("ما دخلت غرفة الضيوف ذيك الليلة",
     "دخلت غرفة الضيوف ذيك الليلة وقعدت", False, True),
    ("سمعت صوت خالتي تناديني من المطبخ",
     "سمعت صوت أختي تناديني من المطبخ", False, True),
    ("وقفت عند الجامعة أنتظر الباص",
     "وقفت عند الجامع أنتظر الباص", False, True),
    ("شربت قهوة ساخنة مع الفطور",
     "شربت شايا ساخنا مع الفطور", False, True),
    ("لقيت جوالا جديدا في الحقيبة",
     "لقيت كاميرا جديدة في الحقيبة", False, True),
    ("كان الجو غيم والهواء بارد",
     "كان الجو صحو والهواء حار", False, True),
    ("حطيت المقعد قدام الباب وجلست",
     "حطيت المقعد ورا الباب وجلست", False, True),
    ("سافرنا إلى القرية يوم الاثنين",
     "سافرنا إلى القرية يوم الأحد", False, True),
    ("وقفت عند الكنيسة أنتظر أخوي",
     "وقفت عند المسجد أنتظر أخوي", False, True),
    ("جلست في الحوش وطفيت اللمبة",
     "جلست في الحوش وطفيت اللمبة ثم سمعت صوتا عند البوابة",
     False, False),
    ("وصلت البيت وحطيت حقيبتي عند الدرج",
     "وصلت البيت وحطيت حقيبتي عند الدرج بعدها دخلت المطبخ "
     "وسخنت العشاء", False, False),
    ("قفلت باب الغرفة ورجعت سريري",
     "قفلت باب الغرفة ورجعت سريري بعدين ناديت أخوي وسألته "
     "عن الصوت", False, False),
    ("وقفت عند شباك المجلس أطالع الحوش",
     "وقفت عند شباك المجلس أطالع الحوش ثم لمحت ظلا يعبر "
     "قرب البئر", False, False),
    ("فتحت باب المخزن ودخلت بهدوء",
     "فتحت باب المخزن ودخلت بهدوء وحطيت الصندوق على الرف "
     "وناديت أمي", False, False),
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
    aft = _load("gate_fifth", "مرشح-hybrid-الخامس.py")
    prev = _load("gate_fifth_prev", "مرشح-hybrid-بعد-اللاحق.py")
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
        a_det = aft.detect_retakes_fifth(sents)
        ev["retakes_after"] = v3._retake_metrics(
            a_det["proposals"], utts)
        p_det = prev.detect_retakes_after(sents)
        ev["retakes_prev_candidate"] = v3._retake_metrics(
            p_det["proposals"], utts)
        a_sil, _sm = aft.propose_silence_fifth(data["realistic"])
        ev["silence_after"] = v3._silence_metrics(
            a_sil, utts, spec["lead"])
        h_words, _hm = hyb.align_hybrid(script, data["realistic"])
        ev["alignment_hybrid"] = real.timing_metrics(h_words, ref)
        a_words, a_meta = aft.align_fifth(script, data["realistic"])
        ev["alignment_after"] = real.timing_metrics(a_words, ref)
        ev["alignment_after_method"] = a_meta.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        h_aw, _ham = hyb.align_hybrid(
            script, data["realistic"], anchors=anchors)
        a_aw, a_ameta = aft.align_fifth(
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
        print(f"[{name}] محاولات hybrid/الخامس "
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
        GATE_PAIRS, aft.pair_similarity_fifth)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_after)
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
        ("خطط محاولات المرشح الخامس بلا FN",
         summary["plans_retakes_after"]["fn"]
         <= c["plans_retakes_after_fn_max"],
         summary["plans_retakes_after"]),
        ("خطط محاولات المرشح الخامس بلا FP",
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
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح الخامس",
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
        "decision": ("تجهيز المرشح الخامس للدمج اقتراحَ قص "
                     "فقط مع مفتاح رجوع؛ الدمج في برنامج.py "
                     "للمنسق اختياريًا بلا فرض افتراضي حتى "
                     "يراجعه"
                     if passed else
                     "لا فرض ولا دمج افتراضي: بقي القائم "
                     "افتراضيًا وhybrid/بعد اللاحق/الخامس "
                     "اختياريين؛ الفشل موثّق بالأرقام أعلاه"),
        "limits": "فورمانت مركّب لا راوٍ بشري، معجم يدوي بلا "
                  "تضمين دلالي، محاذاة بلا نموذج فونيمي، لا "
                  "سماع بشري ولا فحص هاتف، غير جاهز لاعتماد "
                  "نشر؛ اقتراحات قص فقط auto_delete=False "
                  "باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1,
                  default=str)
    lines = ["تقرير بوابة المرشح الخامس (خطط وبذور وأزواج "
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
            f"(بعد اللاحق السابق: "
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
    lines.append(f"أزواج المرشح بعد اللاحق السابق: {pairs_prev}")
    lines.append(f"أزواج المرشح الخامس: {pairs_after}")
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
    round_dir = os.path.join(
        os.path.dirname(HERE), "جولة-vad-مراجعة-وهجين", "ب")
    os.makedirs(round_dir, exist_ok=True)
    for src_path in (RESULTS_JSON, RESULTS_TXT, FINGERPRINT_TXT):
        with open(src_path, encoding="utf-8") as f:
            content = f.read()
        with open(os.path.join(round_dir,
                               os.path.basename(src_path)),
                  "w", encoding="utf-8") as f:
            f.write(content)
    print("\n".join(lines))
    return result


def run_consistency_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:400]})

    if not os.path.isfile(RESULTS_JSON):
        chk("results_exist", False,
            "شغّل: بوابة-مرشح-hybrid-الخامس.py تشغيل")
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
        ("تجهيز المرشح" in result["decision"])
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
