#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابة-مرشح-hybrid-تالٍ.py — بوابة محتجزة جديدة تمامًا للمرشح
التالي (مرشح-hybrid-تالٍ.py) فوق hybrid.

الخطط الأربع (محطة قطار مهجورة، بئر مزرعة، مكتبة جامعة، شقة
الدور الثالث) والأزواج الـ36 والبذور أدناه كُتبت لهذه البوابة
فقط، بلا تقاطع جمل/أزواج مع بوابة hybrid ولا مع بيانات ضبط
المرشح (أخطاء hybrid الثلاثة المكشوفة وأزواج v3/القائم)، ولم
تُشغَّل عليها أي نسخة من المرشح قبل تثبيت هذا الملف. المعايير
CRITERIA معلنة هنا قبل التشغيل، وبصمة SHA-256 للخطط+الأزواج+
المعايير تُحفظ في النتائج؛ أي تعديل لاحق يغيّر البصمة ويُلزم
بوابة جديدة ببيانات جديدة (وضع «اختبار» يتحقق من البصمة).

المقارنة على نفس الخام الموسوم: hybrid مقابل المرشح التالي
(محاولات خطط وأزواج عند عتبة 0.55، صمت، محاذاة بلا/بمراسٍ).
قرار الفرض: نجاح كل المعايير = اقتراح فرض المرشح التالي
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
RESULTS_JSON = os.path.join(
    HERE, "نتائج-بوابة-مرشح-hybrid-تالٍ.json")
RESULTS_TXT = os.path.join(
    HERE, "تقرير-بوابة-مرشح-hybrid-تالٍ.txt")

GATE_PLANS = {
    "محطة-قطار-مهجورة": {"seed": 20280117, "lead": 1.25, "plan": [
        ("وصلت رصيف المحطة قبل الفجر ولقيت",
         "propose_cut_retake", 0.7),
        ("وصلت رصيف المحطة قبل الفجر ووجدت الباب مقفلا",
         "keep", 0.6),
        ("مشيت على الرصيف وأنا أسمع صفارة بعيدة", "keep", 3.2),
        ("شفت ظلا يعبر بين العربات", "propose_cut_retake", 0.6),
        ("طيب لحظة", "keep_interjection", 0.5),
        ("لمحت خيالا يعبر بين العربات ببطء", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني وقلبي يدق", "keep_stumble", 2.8),
        ("جلست على مقعد المحطة وانتظرت", "keep", 0.5),
        ("جلست على مقعد المحطة وانتظرت ثم سمعت خطوات وراي ووقفت",
         "keep", 0.6),
        ("ناديت عامل المحطة من بعيد", "propose_cut_retake", 0.8),
        ("ناديت عامل المحطة من مسافة فما رد", "keep", 2.6),
        ("شفت غرابا أسود فوق السور", "keep", 0.5),
        ("شفت بومة سوداء فوق السور", "keep", 0.5),
        ("طلعت من المحطة مع أول ضوء الصبح", "keep", 0.0),
    ]},
    "بئر-المزرعة": {"seed": 20280203, "lead": 1.55, "plan": [
        ("نزلت صوب البئر القديم آخر العصر",
         "propose_cut_retake", 0.8),
        ("هبطت نحو البئر العتيق آخر العصر", "keep", 0.6),
        ("سمعت صوت الماء يتحرك تحت", "keep", 3.0),
        ("رفعت غطاء البئر وشفت", "propose_cut_retake", 0.7),
        ("رفعت غطاء البئر ولمحت حبلا مقطوعا", "keep", 2.9),
        ("حاولت أشغل المضخة وما اشتغلت", "propose_cut_retake", 0.9),
        ("حاولت تشغيل المضخة فلم تعمل أبدا", "keep", 0.6),
        ("عديت حبال البئر أربعة حبال", "keep", 0.5),
        ("عديت حبال البئر سبعة حبال", "keep", 2.7),
        ("وقفت عند البئر وانتظرت", "keep", 0.5),
        ("وقفت عند البئر وانتظرت ثم سمعت صوتا من القاع ورجعت",
         "keep", 0.6),
        ("رجعت صوب بيت المزرعة وما التفت", "keep", 0.0),
    ]},
    "مكتبة-الجامعة": {"seed": 20280219, "lead": 1.1, "plan": [
        ("دخلت المكتبة بعد المحاضرة ولقيت",
         "propose_cut_retake", 0.7),
        ("دخلت المكتبة بعد المحاضرة ووجدت القاعة فاضية",
         "keep", 0.6),
        ("مشيت بين الرفوف وأنا أدور كتاب التاريخ", "keep", 3.3),
        ("سمعت همسا من آخر الممر", "propose_cut_retake", 0.6),
        ("لحظة بس", "keep_interjection", 0.5),
        ("وصلني وشوشة من آخر الممر", "keep", 0.7),
        ("تجمدت مكاني تجمدت مكاني ويدي ترتجف", "keep_stumble", 2.8),
        ("فتحت درج المكتب ولقيت", "propose_cut_retake", 0.8),
        ("فتحت درج المكتب ووجدت مفتاحا صدئا", "keep", 2.6),
        ("كان لون غلاف الكتاب أخضر", "keep", 0.5),
        ("كان لون غلاف الكتاب أزرق", "keep", 0.5),
        ("طلعت من المكتبة قبل ما تسكر", "keep", 0.0),
    ]},
    "شقة-الدور-الثالث": {"seed": 20280307, "lead": 1.45, "plan": [
        ("وصلت شقتي آخر الليل ولقيت", "propose_cut_retake", 0.8),
        ("وصلت شقتي آخر الليل ووجدت النور شغالا", "keep", 0.6),
        ("دخلت المجلس وحطيت حقيبتي على الكنبة", "keep", 3.1),
        ("سمعت طرقا على باب الشقة", "propose_cut_retake", 0.6),
        ("استنى لحظة", "keep_interjection", 0.5),
        ("وصلني صوت طرق على باب الشقة", "keep", 0.7),
        ("قعدت جنب النافذة أنتظر أخوي", "propose_cut_retake", 0.9),
        ("جلست قرب الشباك أستنى أخي", "keep", 0.6),
        ("جلست قرب الشباك أستنى أخي ثم سمعت صراخا من الشارع ووقفت",
         "keep", 2.9),
        ("شفت جارنا واقفا عند المصعد", "keep", 0.5),
        ("شفت جارتنا واقفة عند المصعد", "keep", 2.6),
        ("نمت في المجلس ذيك الليلة", "keep", 0.0),
    ]},
}

# أزواج جديدة: (أ، ب، محاولة؟، سلبي شديد؟) 18 موجبة + 18 سالبة
GATE_PAIRS = [
    ("أغلقت نافذة غرفتي ونمت بدري",
     "سكرت شباك حجرتي ورقدت مبكرا", True, False),
    ("رفعت الوسادة ولقيت",
     "شلت المخدة ووجدت ورقة مطوية", True, False),
    ("فتحت باب المخزن وشفت",
     "فتحت باب المستودع ولمحت صناديق متراكمة", True, False),
    ("نزلت السلم ثم وقفت عند الباب",
     "هبطت الدرج ثم توقفت قرب البوابة", True, False),
    ("سمعت طرقا على الجدار",
     "وصلني صوت طرق على الحائط", True, False),
    ("حطيت المفتاح في حقيبتي",
     "وضعت المفتاح داخل شنطتي", True, False),
    ("قعدت جنب الشباك أطالع الشارع",
     "جلست قرب النافذة أنظر إلى الطريق", True, False),
    ("ركضت صوب السيارة وأنا مرعوب",
     "جريت نحو العربية وأنا خائف", True, False),
    ("طفيت الفانوس ونمت",
     "أطفأت المصباح ورقدت", True, False),
    ("سمعت وشوشة ورا الستارة",
     "وصلني همس خلف الستارة", True, False),
    ("ناديت أخوي من الحوش",
     "ناديت أخي من الفناء فما رد علي", True, False),
    ("نزلت الدرج على مهل ويدي ترتجف",
     "هبطت السلم ببطء ويدي ترتجف", True, False),
    ("وقفت قدام المراية وشفت وجهي شاحب",
     "وقفت أمام المرآة ولمحت وجهي شاحبا", True, False),
    ("مشيت في الضيعة لين وصلت البستان",
     "سرت في القرية حتى وصلت الحديقة", True, False),
    ("وقفت عند باب الدكان أنتظر صاحبه",
     "توقفت قرب باب الدكان أستنى صاحبه", True, False),
    ("سمعت صوت سيارة تقترب من بعيد",
     "وصلني حس عربية تقترب من مسافة", True, False),
    ("وقفت عند الباب وسمعت",
     "توقفت قرب البوابة وسمعت خطوات تقترب ببطء", True, False),
    ("حطيت الكتاب على الطاولة وجلست",
     "وضعت الكتاب فوق الميز وقعدت", True, False),
    ("شفت غرابا أسود فوق السور",
     "شفت بومة سوداء فوق السور", False, True),
    ("وجدت مقصا حادا تحت السرير",
     "وجدت سكينا حادة تحت السرير", False, True),
    ("سمعت صوت حصان ورا الحوش",
     "سمعت صوت حمار ورا الحوش", False, True),
    ("شفت أختي واقفة عند الدرج",
     "شفت أخي واقفا عند الدرج", False, True),
    ("دقيت الباب خمس مرات",
     "دقيت الباب تسع مرات", False, True),
    ("ما فتحت باب القبو ذيك الليلة",
     "فتحت باب القبو ذيك الليلة ونزلت", False, True),
    ("كان لون الباب أخضر غامق",
     "كان لون الباب أزرق غامق", False, True),
    ("رجعنا من المزرعة يوم الاثنين",
     "رجعنا من المزرعة يوم الأربعاء", False, True),
    ("قابلته عند المسجد بعد العشاء",
     "قابلته عند المدرسة بعد العشاء", False, True),
    ("كان الجو مطر والهوا بارد",
     "كان الجو صحو والهوا حار", False, True),
    ("لقيت ساعة قديمة في الدرج",
     "لقيت نظارة قديمة في الدرج", False, True),
    ("طلعت فوق السطح أشوف الحوش",
     "نزلت تحت القبو أشوف الحوش", False, True),
    ("سمعت صوت المطر على السطح",
     "سمعت صوت الريح على السطح", False, True),
    ("جلست على الكنبة وطفيت النور",
     "جلست على الكنبة وطفيت النور ثم سمعت باب المطبخ ينفتح",
     False, False),
    ("وصلت الشقة وحطيت أغراضي",
     "وصلت الشقة وحطيت أغراضي بعدها دخلت الحمام وغسلت وجهي",
     False, False),
    ("قفلت باب الحوش ورجعت المجلس",
     "قفلت باب الحوش ورجعت المجلس بعدين ناديت أخوي وسألته",
     False, False),
    ("وقفت عند شباك غرفتي أطالع",
     "وقفت عند شباك غرفتي أطالع ثم لمحت ظلا يعبر الشارع",
     False, False),
    ("فتحت باب الشقة ودخلت بهدوء",
     "فتحت باب الشقة ودخلت بهدوء وحطيت المفتاح على الطاولة "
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
    nxt = _load("gate_next", "مرشح-hybrid-تالٍ.py")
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
        n_det = nxt.detect_retakes_next(sents)
        ev["retakes_next"] = v3._retake_metrics(
            n_det["proposals"], utts)
        n_sil, _sm = nxt.propose_silence_next(data["realistic"])
        ev["silence_next"] = v3._silence_metrics(
            n_sil, utts, spec["lead"])
        h_words, _hm = hyb.align_hybrid(script, data["realistic"])
        ev["alignment_hybrid"] = real.timing_metrics(h_words, ref)
        n_words, n_meta = nxt.align_next(script, data["realistic"])
        ev["alignment_next"] = real.timing_metrics(n_words, ref)
        ev["alignment_next_method"] = n_meta.get("method")
        anchors = [{"text": u["text"],
                    "start": max(0.0, u["start"] - 0.12),
                    "end": u["end"] + 0.30} for u in utts]
        h_aw, _ham = hyb.align_hybrid(
            script, data["realistic"], anchors=anchors)
        n_aw, n_ameta = nxt.align_next(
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
        GATE_PAIRS, nxt.pair_similarity_next)
    mean = lambda xs: round(sum(xs) / len(xs), 4)
    summary = {
        "plans_retakes_hybrid": {**agg["ret_hybrid"],
                                 "f1": _f1(agg["ret_hybrid"])},
        "plans_retakes_next": {**agg["ret_next"],
                               "f1": _f1(agg["ret_next"])},
        "pairs_hybrid": pairs_hybrid, "pairs_next": pairs_next,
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
        ("خطط محاولات المرشح التالي بلا FN",
         summary["plans_retakes_next"]["fn"]
         <= c["plans_retakes_next_fn_max"],
         summary["plans_retakes_next"]),
        ("خطط محاولات المرشح التالي بلا FP",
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
        "gate": "بوابة محتجزة جديدة تمامًا للمرشح التالي فوق hybrid",
        "fingerprint_sha256": fingerprint(),
        "criteria_declared": CRITERIA,
        "seeds": {k: v["seed"] for k, v in GATE_PLANS.items()},
        "leads": {k: v["lead"] for k, v in GATE_PLANS.items()},
        "plans": plans_out, "pairs_rows_next": pair_rows,
        "summary": summary,
        "checks": [{"name": n, "pass": bool(ok), "detail": d}
                   for n, ok, d in checks],
        "passed": passed,
        "decision": ("اقتراح فرض المرشح التالي اقتراحَ قص فقط مع "
                     "مفتاح رجوع؛ الدمج في برنامج.py للمنسق"
                     if passed else
                     "لا فرض: بقي القائم افتراضيًا وhybrid/المرشح "
                     "اختياريين؛ الفشل موثّق بالأرقام أعلاه"),
        "limits": "فورمانت مركّب لا راوٍ بشري، معجم يدوي بلا "
                  "تضمين دلالي، محاذاة بلا نموذج فونيمي، لا سماع "
                  "بشري ولا فحص هاتف، غير جاهز لاعتماد نشر؛ "
                  "اقتراحات قص فقط auto_delete=False باعتماد بشري.",
    }
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1, default=str)
    lines = ["تقرير بوابة المرشح التالي فوق hybrid (خطط وبذور "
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
    lines.append(f"أزواج المرشح التالي: {pairs_next}")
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
            "شغّل: بوابة-مرشح-hybrid-تالٍ.py تشغيل")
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
