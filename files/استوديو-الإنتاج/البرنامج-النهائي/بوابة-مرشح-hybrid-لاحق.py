#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-تالٍ.py — بوابة محتجزة جديدة تمامًا للمرشح
التالي (مرشح-hybrid-تالٍ.py) فوق hybrid.

الخطط الأربع (ميناء صيد، مدرسة قديمة، استراحة طريق، سطح
عمارة) والأزواج الـ36 والبذور أدناه كُتبت لهذه البوابة
فقط، بلا تقاطع جمل/أزواج مع بوابتي hybrid/التالي ولا مع بيانات ضبط
المرشح (أخطاء بوابة التالي المكشوفة وأزواج v3/القائم)، ولم
تُشغَّل عليها أي نسخة من المرشح قبل تثبيت هذا الملف. المعايير
CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256 للخطط+الأزواج+
المعايير تُحفظ في النتائج؛ أي تعديل لاحق يغيّر البصمة ويُلزم
بوابة جديدة ببيانات جديدة (وضع «اختبار» يتحقق من البصمة).

المقارنة على نفس الخام الموسوم: hybrid والمرشح اللاحق
مقابل المرشح اللاحق
(محاولات خطط وأزواج عند عتبة 0.55، صمت، محاذاة بلا/بمراسٍ).
قرار الفرض: نجاح كل المعايير = اقتراح فرض المرشح اللاحق
اقتراحَ قص فقط مع مفتاح رجوع (الدمج في برنامج.py للمنسق، لا
يُعدَّل هنا). أي فشل = لا فرض ويبقى المرشح اختياريًا بسبب
مقاس موثق. auto_delete=False دائمًا؛ لا حذف آلي ولا B-roll
ولا ثري دي ولا نشر ولا مدفوع.
حدود: فورمانت مركّب معلوم التوقيت ليس راويًا بشريًا؛ الأرقام
دليل تعميم داخل هذا النموذج لا إثبات جودة نشر.
CLI: تشغيل | اختبار | بصمة
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(
    os.path.dirname(HERE), "جولة-vad-وداكن-وهجين", "ج")
RESULTS_JSON = os.path.join(
    RESULTS_DIR, "نتائج-بوابة-مرشح-hybrid-لاحق.json")
RESULTS_TXT = os.path.join(
    RESULTS_DIR, "تقرير-بوابة-مرشح-hybrid-لاحق.txt")

GATE_PLANS = {
    "ميناء-الصيد": {"seed": 20290411, "lead": 1.35, "plan": [
        ("نزلت رصيف الميناء قبل الشروق ولقيت",
         "propose_cut_retake", 0.7),
        ("نزلت رصيف الميناء قبل الشروق ووجدت القارب مربوطا",
         "keep", 0.6),
        ("مشيت بين القوارب وأنا أسمع صوت الموج", "keep", 3.1),
        ("سمعت صفارة من آخر الرصيف", "propose_cut_retake", 0.6),
        ("لحظة واحدة", "keep_interjection", 0.5),
        ("وصلني صوت صفارة من آخر الرصيف", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني ويدي على الحبل",
         "keep_stumble", 2.8),
        ("قعدت جنب الشباك أنتظر الصياد", "propose_cut_retake", 0.8),
        ("جلست قرب النافذة أستنى الصياد", "keep", 0.6),
        ("جلست قرب النافذة أستنى الصياد ثم سمعت محرك قارب ووقفت",
         "keep", 2.7),
        ("شفت حارستنا واقفة عند البوابة", "keep", 0.5),
        ("شفت حارسنا واقفا عند البوابة", "keep", 0.6),
        ("رجعت من الميناء مع طلوع الشمس", "keep", 0.0),
    ]},
    "مدرسة-قديمة": {"seed": 20290427, "lead": 1.2, "plan": [
        ("دخلت فصل المدرسة القديمة وشفت",
         "propose_cut_retake", 0.7),
        ("دخلت فصل المدرسة القديمة ولمحت سبورة مكسورة",
         "keep", 0.6),
        ("مشيت في الممر الطويل وأنا أدور المخرج", "keep", 3.3),
        ("فتحت باب الفصل ولقيت", "propose_cut_retake", 0.6),
        ("استنى شوي", "keep_interjection", 0.5),
        ("فتحت باب الفصل ووجدت كراسيا متراكمة", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني وقلبي يدق بسرعة",
         "keep_stumble", 2.9),
        ("حطيت حقيبتي على الطاولة وجلست",
         "propose_cut_retake", 0.8),
        ("وضعت شنطتي فوق الميز وقعدت", "keep", 0.6),
        ("كان لون باب الفصل بني", "keep", 0.5),
        ("كان لون باب الفصل رمادي", "keep", 2.6),
        ("طلعت من المدرسة قبل ما يظلم الجو", "keep", 0.0),
    ]},
    "استراحة-الطريق": {"seed": 20290509, "lead": 1.5, "plan": [
        ("وصلت استراحة الطريق نص الليل ولقيت",
         "propose_cut_retake", 0.8),
        ("وصلت استراحة الطريق نص الليل ووجدت المحل مقفلا",
         "keep", 0.6),
        ("وقفت عند المضخة وأنا أنتظر العامل", "keep", 3.0),
        ("سمعت طرقا على زجاج السيارة", "propose_cut_retake", 0.6),
        ("طيب بس لحظة", "keep_interjection", 0.5),
        ("وصلني صوت طرق على زجاج العربية", "keep", 0.7),
        ("طفيت الفانوس ونمت في السيارة", "propose_cut_retake", 0.9),
        ("أطفأت المصباح ورقدت في العربية", "keep", 0.6),
        ("أطفأت المصباح ورقدت في العربية ثم سمعت بابا ينفتح وصحيت",
         "keep", 2.8),
        ("عديت أعمدة الاستراحة ستة أعمدة", "keep", 0.5),
        ("عديت أعمدة الاستراحة تسعة أعمدة", "keep", 2.6),
        ("كملت طريقي مع أول الفجر", "keep", 0.0),
    ]},
    "سطح-العمارة": {"seed": 20290523, "lead": 1.4, "plan": [
        ("طلعت سطح العمارة آخر الليل وشفت",
         "propose_cut_retake", 0.7),
        ("طلعت سطح العمارة آخر الليل ولمحت خزان الماء مفتوحا",
         "keep", 0.6),
        ("مشيت على السطح وأنا أسمع صوت الهواء", "keep", 3.2),
        ("رفعت غطاء الخزان ولقيت", "propose_cut_retake", 0.6),
        ("ثانية واحدة بس", "keep_interjection", 0.5),
        ("شلت غطاء الخزان ووجدت حبلا طويلا", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني وأنا أرتجف",
         "keep_stumble", 2.8),
        ("قعدت جنب السور أطالع الحي", "propose_cut_retake", 0.8),
        ("جلست قرب السور أنظر إلى الحي", "keep", 0.6),
        ("جلست قرب السور أنظر إلى الحي ثم لمحت ظلا عند الدرج",
         "keep", 2.7),
        ("شفت قطة سوداء عند الخزان", "keep", 0.5),
        ("شفت كلبا أسود عند الخزان", "keep", 0.6),
        ("نزلت من السطح ورجعت شقتي", "keep", 0.0),
    ]},
}

# أزواج جديدة: (أ، ب، محاولة؟، سلبي شديد؟) 18 موجبة + 18 سالبة
GATE_PAIRS = [
    ("فتحت درج المكتبة ولقيت",
     "فتحت درج المكتبة ووجدت ختما قديما", True, False),
    ("أغلقت باب الحوش ونمت بدري",
     "سكرت باب الفناء ورقدت مبكرا", True, False),
    ("شلت الوسادة من على السرير",
     "رفعت المخدة عن التخت", True, False),
    ("طفيت الكشاف وقعدت في الظلام",
     "أطفأت الفانوس وجلست في العتمة", True, False),
    ("سمعت وشوشة من ورا الباب",
     "وصلني همس خلف البوابة", True, False),
    ("حطيت المفاتيح في الشنطة",
     "وضعت المفاتيح داخل الحقيبة", True, False),
    ("قعدت جنب النافذة أستنى أخوي",
     "جلست قرب الشباك أنتظر أخي", True, False),
    ("ركضت صوب الباب وأنا خائف",
     "جريت نحو البوابة وأنا مرعوب", True, False),
    ("ناديت جارنا من عند السور فما رد",
     "ناديت جارنا من قرب السور فما جاوب", True, False),
    ("نزلت الدرج ببطء وأنا أمسك الجدار",
     "هبطت السلم على مهل وأنا أمسك الحائط", True, False),
    ("وقفت قدام المراية وشفت وجهي تعبان",
     "وقفت أمام المرآة ولمحت وجهي مرهقا", True, False),
    ("مشيت في القرية حتى وصلت المزرعة",
     "سرت في الضيعة لين وصلت الحقل", True, False),
    ("وقفت عند باب البقالة أنتظر صاحبه",
     "توقفت قرب باب الدكان أنتظر صاحبه", True, False),
    ("سمعت صوت قارب يقترب من بعيد",
     "وصلني حس قارب يقترب من مسافة", True, False),
    ("وقفت عند الشباك وسمعت",
     "توقفت قرب النافذة وسمعت خطوات في الممر", True, False),
    ("حطيت الرسالة على الطاولة وطلعت",
     "وضعت الخطاب فوق الميز وخرجت", True, False),
    ("فتحت الصندوق وشفت",
     "فتحت العلبة ولمحت صورة قديمة", True, False),
    ("قفلت باب الشقة ورجعت المجلس",
     "سكرت باب الشقة وعدت إلى المجلس", True, False),
    ("وجدت مفتاحا صدئا تحت الوسادة",
     "وجدت خاتما صدئا تحت الوسادة", False, True),
    ("سمعت صوت كلب ورا السور",
     "سمعت صوت قطة ورا السور", False, True),
    ("شفت طبيبتنا واقفة عند المدخل",
     "شفت طبيبنا واقفا عند المدخل", False, True),
    ("سمعت صوت أمي تناديني من المطبخ",
     "سمعت صوت أبوي يناديني من المطبخ", False, True),
    ("دقيت باب الجيران ثلاث مرات",
     "دقيت باب الجيران سبع مرات", False, True),
    ("ما دخلت غرفة التخزين ذيك الليلة",
     "دخلت غرفة التخزين ذيك الليلة وفتحت الصندوق", False, True),
    ("كان لون سيارته أبيض",
     "كان لون سيارته أسود", False, True),
    ("سافرنا إلى القرية يوم الخميس",
     "سافرنا إلى القرية يوم السبت", False, True),
    ("قابلته عند السوق بعد المغرب",
     "قابلته عند المسجد بعد المغرب", False, True),
    ("كان الجو غيم والهوا بارد",
     "كان الجو مشمس والهوا حار", False, True),
    ("لقيت ساعة يد في الحقيبة",
     "لقيت نظارة شمس في الحقيبة", False, True),
    ("طلعت فوق السطح أصلح الخزان",
     "نزلت تحت القبو أصلح الخزان", False, True),
    ("شربت قهوة مع أخوي في المجلس",
     "شربت شاي مع أخوي في المجلس", False, True),
    ("جلست على الكنبة وطفيت التلفزيون",
     "جلست على الكنبة وطفيت التلفزيون ثم سمعت طرقا على الباب",
     False, False),
    ("وصلت البيت وحطيت أغراضي في المجلس",
     "وصلت البيت وحطيت أغراضي في المجلس بعدها دخلت المطبخ "
     "وسخنت العشاء", False, False),
    ("قفلت باب العمارة ورجعت شقتي",
     "قفلت باب العمارة ورجعت شقتي بعدين ناديت الحارس وسألته "
     "عن المفتاح", False, False),
    ("وقفت عند شباك المطبخ أطالع الحوش",
     "وقفت عند شباك المطبخ أطالع الحوش ثم لمحت ظلا يعبر "
     "بين السيارات", False, False),
    ("فتحت باب المجلس ودخلت بهدوء",
     "فتحت باب المجلس ودخلت بهدوء وحطيت حقيبتي على الكنبة "
     "وناديت أمي", False, False),
]

CRITERIA = {
    "plans_retakes_next_fn_max": 0,
    "plans_retakes_next_fp_max": 0,
    "plans_retakes_next_f1_gte_hybrid": True,
    "pairs_next_tp_min_of_18": 16,
    "pairs_next_fp_max_of_18": 1,
    "pairs_severe_fp_max": 0,
    "pairs_next_tp_gte_hybrid": True,
    "pairs_next_fp_lte_hybrid": True,
    "pairs_next_fn_lte_hybrid": True,
    "silence_next_all_long_hit": True,
    "silence_next_speech_eaten_per_plan_max_s": 0.05,
    "align_next_mae_per_plan_max_s": 0.10,
    "align_next_mae_mean_lte_hybrid_plus_s": 0.001,
    "align_next_within100_mean_gte_hybrid_minus": 0.001,
    "align_anchored_next_mae_per_plan_max_s": 0.09,
    "align_anchored_next_mae_mean_lte_hybrid_plus_s": 0.001,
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
    v3 = _load("gate_next_v3", "تدريب-واقعي-أصعب.py")
    hyb = _load("gate_next_hybrid", "hybrid-محاذاة-وكشف.py")
    nxt = _load("gate_later", "مرشح-hybrid-لاحق.py")
    prev = _load("gate_prev_next", "مرشح-hybrid-تالٍ.py")
    real = v3._realistic()
    plans_out = {}
    agg = {k: {"tp": 0, "fp": 0, "fn": 0}
           for k in ("ret_hybrid", "ret_next")}
    agg.update({"sil_next_hit": 0, "sil_long": 0,
                "mae_hybrid": [], "mae_next": [],
                "w100_hybrid": [], "w100_next": [],
                "mae_anchor_hybrid": [], "mae_anchor_next": [],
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
        n_det = nxt.detect_retakes_later(sents)
        ev["retakes_next"] = v3._retake_metrics(
            n_det["proposals"], utts)
        p_det = prev.detect_retakes_next(sents)
        ev["retakes_prev_candidate"] = v3._retake_metrics(
            p_det["proposals"], utts)
        n_sil, _sm = nxt.propose_silence_later(data["realistic"])
        ev["silence_next"] = v3._silence_metrics(
            n_sil, utts, spec["lead"])
        h_words, _hm = hyb.align_hybrid(script, data["realistic"])
        ev["alignment_hybrid"] = real.timing_metrics(h_words, ref)
        n_words, n_meta = nxt.align_later(script, data["realistic"])
        ev["alignment_next"] = real.timing_metrics(n_words, ref)
        ev["alignment_next_method"] = n_meta.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        h_aw, _ham = hyb.align_hybrid(
            script, data["realistic"], anchors=anchors)
        n_aw, n_ameta = nxt.align_later(
            script, data["realistic"], anchors=anchors)
        ev["alignment_anchored_hybrid"] = real.timing_metrics(
            h_aw, ref)
        ev["alignment_anchored_next"] = real.timing_metrics(
            n_aw, ref)
        ev["alignment_anchored_next_method"] = n_ameta.get("method")
        ev["alignment_anchored_fallback"] = (
            "fallback" in str(n_ameta.get("method", "")))
        ev["auto_delete_next"] = any(
            p.get("auto_delete")
            for p in n_det["proposals"] + n_sil)
        plans_out[name] = ev
        for key, src in (("ret_hybrid", ev["retakes_hybrid"]),
                         ("ret_next", ev["retakes_next"])):
            for k in ("tp", "fp", "fn"):
                agg[key][k] += src[k]
        agg["sil_next_hit"] += ev["silence_next"]["hit"]
        agg["sil_long"] += ev["silence_next"]["long_pauses"]
        agg["mae_hybrid"].append(ev["alignment_hybrid"]["mae_start_s"])
        agg["mae_next"].append(ev["alignment_next"]["mae_start_s"])
        agg["w100_hybrid"].append(
            ev["alignment_hybrid"]["within_100ms"])
        agg["w100_next"].append(ev["alignment_next"]["within_100ms"])
        agg["mae_anchor_hybrid"].append(
            ev["alignment_anchored_hybrid"]["mae_start_s"])
        agg["mae_anchor_next"].append(
            ev["alignment_anchored_next"]["mae_start_s"])
        agg["anchor_fallbacks"] += 1 if ev[
            "alignment_anchored_fallback"] else 0
        print(f"[{name}] محاولات hybrid/next "
              f"{ev['retakes_hybrid']['tp']}/"
              f"{ev['retakes_hybrid']['fp']}/"
              f"{ev['retakes_hybrid']['fn']} | "
              f"{ev['retakes_next']['tp']}/{ev['retakes_next']['fp']}/"
              f"{ev['retakes_next']['fn']} | صمت "
              f"{ev['silence_next']['hit']}/"
              f"{ev['silence_next']['long_pauses']} | MAE "
              f"{ev['alignment_hybrid']['mae_start_s']}/"
              f"{ev['alignment_next']['mae_start_s']}", flush=True)
    pairs_hybrid, _ = _pair_metrics(
        GATE_PAIRS, hyb.pair_similarity_hybrid)
    pairs_next, pair_rows = _pair_metrics(
        GATE_PAIRS, nxt.pair_similarity_later)
    pairs_prev, _ = _pair_metrics(
        GATE_PAIRS, prev.pair_similarity_next)
    mean = lambda xs: round(sum(xs) / len(xs), 4)
    summary = {
        "plans_retakes_hybrid": {**agg["ret_hybrid"],
                                 "f1": _f1(agg["ret_hybrid"])},
        "plans_retakes_next": {**agg["ret_next"],
                               "f1": _f1(agg["ret_next"])},
        "pairs_hybrid": pairs_hybrid, "pairs_next": pairs_next,
        "pairs_prev_candidate": pairs_prev,
        "silence_next_hit": agg["sil_next_hit"],
        "silence_long_total": agg["sil_long"],
        "silence_next_speech_eaten_max_s": max(
            p["silence_next"]["speech_eaten_s"]
            for p in plans_out.values()),
        "align_mae_hybrid_mean_s": mean(agg["mae_hybrid"]),
        "align_mae_next_mean_s": mean(agg["mae_next"]),
        "align_mae_next_worst_s": max(agg["mae_next"]),
        "align_within100_hybrid_mean": mean(agg["w100_hybrid"]),
        "align_within100_next_mean": mean(agg["w100_next"]),
        "align_anchored_mae_hybrid_mean_s": mean(
            agg["mae_anchor_hybrid"]),
        "align_anchored_mae_next_mean_s": mean(agg["mae_anchor_next"]),
        "align_anchored_mae_next_worst_s": max(agg["mae_anchor_next"]),
        "align_anchored_fallbacks": agg["anchor_fallbacks"],
        "auto_delete_any": any(
            p["auto_delete_next"] for p in plans_out.values()),
    }
    c = CRITERIA
    checks = [
        ("خطط محاولات المرشح اللاحق بلا FN",
         summary["plans_retakes_next"]["fn"]
         <= c["plans_retakes_next_fn_max"],
         summary["plans_retakes_next"]),
        ("خطط محاولات المرشح اللاحق بلا FP",
         summary["plans_retakes_next"]["fp"]
         <= c["plans_retakes_next_fp_max"],
         summary["plans_retakes_next"]),
        ("خطط محاولات F1 المرشح >= hybrid",
         summary["plans_retakes_next"]["f1"]
         >= summary["plans_retakes_hybrid"]["f1"],
         [summary["plans_retakes_hybrid"]["f1"],
          summary["plans_retakes_next"]["f1"]]),
        ("أزواج TP المرشح >= 16/18",
         pairs_next["tp"] >= c["pairs_next_tp_min_of_18"],
         pairs_next),
        ("أزواج FP المرشح <= 1/18",
         pairs_next["fp"] <= c["pairs_next_fp_max_of_18"],
         pairs_next),
        ("أزواج سلبية شديدة FP=0",
         pairs_next["severe_fp"] <= c["pairs_severe_fp_max"],
         pairs_next),
        ("أزواج TP المرشح >= hybrid",
         pairs_next["tp"] >= pairs_hybrid["tp"],
         [pairs_hybrid, pairs_next]),
        ("أزواج FP المرشح <= hybrid",
         pairs_next["fp"] <= pairs_hybrid["fp"],
         [pairs_hybrid, pairs_next]),
        ("أزواج FN المرشح <= hybrid",
         pairs_next["fn"] <= pairs_hybrid["fn"],
         [pairs_hybrid, pairs_next]),
        ("صمت المرشح يصيب كل الطويل",
         summary["silence_next_hit"] == summary["silence_long_total"],
         [summary["silence_next_hit"], summary["silence_long_total"]]),
        ("صمت المرشح أكل كلام <= 0.05ث/خطة",
         summary["silence_next_speech_eaten_max_s"]
         <= c["silence_next_speech_eaten_per_plan_max_s"],
         summary["silence_next_speech_eaten_max_s"]),
        ("محاذاة MAE المرشح <= 0.10ث/خطة",
         summary["align_mae_next_worst_s"]
         <= c["align_next_mae_per_plan_max_s"],
         summary["align_mae_next_worst_s"]),
        ("محاذاة MAE متوسط المرشح <= hybrid+0.001",
         summary["align_mae_next_mean_s"]
         <= summary["align_mae_hybrid_mean_s"]
         + c["align_next_mae_mean_lte_hybrid_plus_s"],
         [summary["align_mae_hybrid_mean_s"],
          summary["align_mae_next_mean_s"]]),
        ("محاذاة within100 المرشح >= hybrid-0.001",
         summary["align_within100_next_mean"]
         >= summary["align_within100_hybrid_mean"]
         - c["align_next_within100_mean_gte_hybrid_minus"],
         [summary["align_within100_hybrid_mean"],
          summary["align_within100_next_mean"]]),
        ("محاذاة مراسٍ MAE المرشح <= 0.09ث/خطة",
         summary["align_anchored_mae_next_worst_s"]
         <= c["align_anchored_next_mae_per_plan_max_s"],
         summary["align_anchored_mae_next_worst_s"]),
        ("محاذاة مراسٍ متوسط المرشح <= hybrid+0.001",
         summary["align_anchored_mae_next_mean_s"]
         <= summary["align_anchored_mae_hybrid_mean_s"]
         + c["align_anchored_next_mae_mean_lte_hybrid_plus_s"],
         [summary["align_anchored_mae_hybrid_mean_s"],
          summary["align_anchored_mae_next_mean_s"]]),
        ("محاذاة مراسٍ بلا رجوع",
         summary["align_anchored_fallbacks"] == 0,
         summary["align_anchored_fallbacks"]),
        ("لا حذف آلي", summary["auto_delete_any"] is False,
         summary["auto_delete_any"]),
    ]
    passed = all(ok for _n, ok, _d in checks)
    result = {
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح اللاحق فوق hybrid",
        "fingerprint_sha256": fingerprint(),
        "criteria_declared": CRITERIA,
        "seeds": {k: v["seed"] for k, v in GATE_PLANS.items()},
        "leads": {k: v["lead"] for k, v in GATE_PLANS.items()},
        "plans": plans_out, "pairs_rows_next": pair_rows,
        "summary": summary,
        "checks": [{"name": n, "pass": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("اقتراح فرض المرشح اللاحق اقتراحَ قص فقط مع "
                     "مفتاح رجوع؛ الدمج في برنامج.py للمنسق"
                     if passed else
                     "لا فرض: بقي القائم افتراضيًا وhybrid/التالي/اللاحق "
                     "اختياريين؛ الفشل موثّق بالأرقام أعلاه"),
        "limits": "فورمانت مركّب لا راوٍ بشري، معجم يدوي بلا "
                  "تضمين دلالي، محاذاة بلا نموذج فونيمي، لا سماع "
                  "بشري ولا فحص هاتف، غير جاهز لاعتماد نشر؛ "
                  "اقتراحات قص فقط auto_delete=False باعتماد بشري.",
    }
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1, default=str)
    lines = ["تقرير بوابة المرشح اللاحق فوق التالي/hybrid (خطط وبذور "
             "وأزواج محتجزة جديدة تمامًا، معايير مجمدة قبل التشغيل)",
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
            f"{ev['retakes_next']['tp']}/{ev['retakes_next']['fp']}/"
            f"{ev['retakes_next']['fn']}",
            f"  صمت طويل المرشح: {ev['silence_next']['hit']}/"
            f"{ev['silence_next']['long_pauses']} "
            f"(أكل {ev['silence_next']['speech_eaten_s']}ث)",
            f"  محاذاة MAE hybrid/المرشح: "
            f"{ev['alignment_hybrid']['mae_start_s']}ث | "
            f"{ev['alignment_next']['mae_start_s']}ث "
            f"(within100: {ev['alignment_hybrid']['within_100ms']} | "
            f"{ev['alignment_next']['within_100ms']})",
            f"  محاذاة بمراسٍ MAE hybrid/المرشح: "
            f"{ev['alignment_anchored_hybrid']['mae_start_s']}ث | "
            f"{ev['alignment_anchored_next']['mae_start_s']}ث"]
    lines.append(f"أزواج hybrid: {pairs_hybrid}")
    lines.append(f"أزواج المرشح التالي السابق: {pairs_prev}")
    lines.append(f"أزواج المرشح اللاحق: {pairs_next}")
    for row in pair_rows:
        if row["pred"] != row["retake"]:
            lines.append(f"  خطأ زوج: {row}")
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
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:400]})

    if not os.path.isfile(RESULTS_JSON):
        chk("results_exist", False,
            "شغّل: بوابة-مرشح-hybrid-لاحق.py تشغيل")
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
