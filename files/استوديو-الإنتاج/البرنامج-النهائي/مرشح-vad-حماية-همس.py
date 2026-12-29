#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح VAD حماية همس — فوق مرشح VAD اللاحق، اقتراحات فقط.

يصلح بمبادئ عامة أسباب فشل بوابة اللاحق المكشوفة (22/26):
1) همس متغير صعب محمي 0.373 وأكل صمت 4.592ث (أبيض متغير
   وحده 4.400ث): حماية عدم اليقين القديمة اعتمدت انتشار
   أرضية متتبعة، لكن تحت أبيض/أزرق متغير تنهار الأرضية
   نفسها (انتشار مقاس 0.14dB رغم تموج ±6dB، مراسٍ 14 فقط)
   فلا تُفعَّل الحماية. هنا حساسية خام مستقلة عن الأرضية:
   في كل فجوة بين جزر/دفقات، مستوى نطاقي الاحتكاك
   (3200-5200) والمتوسط (900-3200) الخام نسبة لمرجع كلام
   عالٍ في الملف نفسه، وتقلب الاحتكاك داخل الفجوة
   (p90-p10 بعد تنعيم 0.5ث واقتطاع حواف 0.4ث)، وانتشار
   مستويات الفجوات عبر الملف. همس -33 احتكاكه الخام نحو
   -37.5dB نسبة للمرجع؛ فإذا كان ضجيج الفجوة فوق
   -35.5dB احتكاكًا و-37.5dB متوسطًا وكان متغيرًا
   (تقلب داخل الفجوة >=1.0dB أو انتشار عبر الملف >=3dB
   كقفز/انحدار) فحساسية الكشف منخفضة بصدق: همس خفي قد
   يختبئ ولا يمكن نفيه، فتُحمى الفجوة كلها دفقة
   low_sensitivity_review بلا ادعاء كشف همس وبلا جزيرة
   وبلا اقتراح قص. ضجيج مستقر عالٍ الاحتكاك (أبيض/أزرق
   ثابت) تقلبه ~0.3dB وانتشاره ~0 فلا يُحجب، لأن
   الأرضية الثابتة مقدرة بدقة والهمس فيه مشتبه/مكشوف
   فعلًا؛ وضجيج منخفض الاحتكاك (مروحة/وردي/بني) لا
   يُحجب لأن نطاق الهمس فيه نظيف نسبيًا.
2) أعلام زائفة 17: أغلبها علم تداخل مطلق (تسطح >=0.028)
   على جزر طبيعية رفع الضجيج المتغير تسطحها، وبعضها على
   همس مصنف normal بـf0>=320. هنا يُلغى العلم المطلق
   ويُولَّد التداخل نسبيًا داخل الملف فقط: جزيرة مجهورة
   بشرية f0 (70-300) تسطحها >=0.024 ودوريتها شاذة نزولًا
   عن وسيط جزر الملف المجهورة (>=0.08)؛ المقارنة داخل
   الملف تلغي أثر لون/مستوى الضجيج. أعلام غير كلامي
   تبقى كما هي (زائفتها صفر مكشوفًا).
3) بقاء v5 ‏1/3 بمعيار تغطية <0.80: التغطية وحدها لا
   تعني صلاحية v5 (أبيض/أزرق متغير تغطيته 0.68/0.71
   لكن تأييده المتكيف 0.59/0.62 وجُزره زائفة في الوقفات).
   يبقى v5 فقط بتأييد متكيف شبه كامل >=85% وعدم انهيار
   ومرجع مجهور، مع سبب قرار صريح في الناتج؛ غير ذلك
   adaptive/review/no_speech. لا إبقاء قسري لـv5.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، وreview/no_speech بلا اقتراحات قص قسرًا.
لا يُفرض افتراضيًا مهما كانت نتيجة بوابته في هذه الجولة؛
الدمج في برنامج.py اختياري صريح --opt-in فقط (مسار ج).
التطوير على المكشوف فقط (بوابة اللاحق 7741xxx وبذور
تطوير)، والبوابة الجديدة ببذور جديدة ومعايير مجمدة
ببصمة قبل التوليد/التشغيل.
"""
import importlib.util
import json
import os
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


_later = None


def _latermod():
    global _later
    if _later is None:
        _later = _load("vad_guard_later", "مرشح-vad-لاحق.py")
    return _later


def _prune_flags(islands, flags):
    """أعلام: غير كلامي كما هو، تداخل نسبي داخل الملف فقط."""
    kept = [dict(f) for f in flags
            if f.get("type") == "nonverbal_review"]
    pool = [z for z in islands
            if z.get("kind") in ("normal", "shout")
            and z["end"] - z["start"] >= 1.2
            and 70 <= z.get("f0_median", 0) <= 300
            and z.get("flat_median", 1.0) <= 0.08
            and z.get("per_median") is not None
            and z.get("flat_window_max") is not None]
    info = {"pool": len(pool), "med_per": None,
            "overlap_flags": 0}
    if len(pool) >= 3:
        med_per = float(np.median([z["per_median"] for z in pool]))
        info["med_per"] = round(med_per, 3)
        for isl in pool:
            per = isl["per_median"]
            flat = isl["flat_window_max"]
            anomalous = per <= med_per - 0.08 and per <= 0.58
            strong = per <= 0.42 and flat >= 0.030
            if (flat >= 0.024 and (anomalous or strong)
                    and isl.get("f0_strong_frac", 0) >= 0.5):
                kept.append({
                    "type": "overlap_review",
                    "start": isl["start"], "end": isl["end"],
                    "flat_median_window": flat,
                    "per_median": per,
                    "pool_med_per": round(med_per, 3),
                    "action": "propose_review",
                    "auto_delete": False, "auto_apply": False,
                    "needs_human_approval": True,
                    "source": "adaptive_guard_relative",
                    "note": "دورية شاذة نزولًا عن وسيط جزر "
                            "الملف المجهورة مع تسطح طيفي عالٍ: "
                            "تداخل صوتين محتمل، مراجعة سماعية "
                            "لا قص آلي"})
                info["overlap_flags"] += 1
    kept.sort(key=lambda z: z["start"])
    return kept, info


def _bounds(islands, bursts, total):
    prot = sorted([(z["start"], z["end"]) for z in islands]
                  + [(b["start"], b["end"]) for b in bursts])
    merged = []
    for a, b in prot:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    if not merged:
        return [(0.0, total)]
    out = [(0.0, merged[0][0])]
    out += [(a[1], b[0]) for a, b in zip(merged, merged[1:])]
    out.append((merged[-1][1], total))
    return [(a, b) for a, b in out if b - a >= 0.9]


def _low_sensitivity_bursts(samples, sr, islands, bursts,
                            ref_islands=None):
    """فجوات حساسية كشف منخفضة بحساب خام مستقل عن الأرضية.

    يرجع دفقات حماية low_sensitivity_review (لا ادعاء كشف).
    بلا مرجع كلام عالٍ في الملف لا حماية (لا مقياس نسبي).
    """
    later = _latermod()
    prev = later._prevmod()
    base = prev._basemod()
    x = np.asarray(samples, dtype=np.float64)
    total = len(x) / sr
    loud = [z for z in (ref_islands or islands)
            if z.get("kind") in ("normal", "shout")
            and z.get("peak_score_db", 0) >= 10
            and z.get("per_median", 0) >= 0.4]
    bounds = _bounds(islands, bursts, total)
    if not loud or not bounds:
        return [], {"bounds": len(bounds), "loud_ref": len(loud)}
    spec, freqs = base._stft(x, sr)
    power = np.abs(spec) ** 2
    t = np.arange(len(power)) * prev.HOP / sr

    def band_db(lo, hi, ref):
        p = power[:, (freqs >= lo) & (freqs < hi)].sum(axis=1)
        return 10 * np.log10(np.maximum(p, 1e-12) / ref), p

    tot_p = power[:, (freqs >= 100) & (freqs < 5200)].sum(axis=1)
    ref = float(np.median([
        np.median(tot_p[(t >= z["start"]) & (t < z["end"])])
        for z in loud]))
    fric_db, _ = band_db(3200, 5200, ref)
    mid_db, _ = band_db(900, 3200, ref)
    k = max(1, int(0.5 / (prev.HOP / sr)))
    if k % 2 == 0:
        k += 1
    fric_s = np.convolve(np.pad(fric_db, k // 2, mode="edge"),
                         np.ones(k) / k, mode="valid")
    stats = []
    for a, b in bounds:
        trim = 0.4 if b - a >= 1.6 else 0.15
        m = (t >= a + trim) & (t < b - trim)
        if m.sum() < 10:
            m = (t >= a) & (t < b)
        if not m.any():
            continue
        stats.append({
            "start": a, "end": b,
            "fric_rel_db": float(np.median(fric_db[m])),
            "mid_rel_db": float(np.median(mid_db[m])),
            "fric_var_db": float(np.percentile(fric_s[m], 90)
                                 - np.percentile(fric_s[m], 10)),
        })
    if len(stats) >= 3:
        meds = [s["fric_rel_db"] for s in stats]
        file_spread = float(np.percentile(meds, 90)
                            - np.percentile(meds, 10))
    else:
        file_spread = 0.0
    out = []
    for s in stats:
        variable = s["fric_var_db"] >= 1.0 or file_spread >= 3.0
        if (s["fric_rel_db"] > -35.5 and s["mid_rel_db"] > -37.5
                and variable):
            out.append({
                "start": round(s["start"], 3),
                "end": round(s["end"], 3),
                "type": "low_sensitivity_review",
                "action": "propose_review",
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True,
                "protected_from_silence_cut": True,
                "detection_claim": False,
                "fric_rel_loud_db": round(s["fric_rel_db"], 2),
                "mid_rel_loud_db": round(s["mid_rel_db"], 2),
                "fric_var_db": round(s["fric_var_db"], 2),
                "file_fric_spread_db": round(file_spread, 2),
                "note": "ضجيج احتكاك/متوسط عالٍ ومتغير نسبة "
                        "لمرجع الكلام: حساسية كشف همس خفي "
                        "منخفضة ولا يمكن نفيه، حماية الفجوة "
                        "ومراجعة سماعية بلا ادعاء كشف وبلا قص"})
    info = {"bounds": len(bounds), "loud_ref": len(loud),
            "file_fric_spread_db": round(file_spread, 2),
            "gap_stats": [{**s,
                           "fric_rel_db": round(s["fric_rel_db"], 2),
                           "mid_rel_db": round(s["mid_rel_db"], 2),
                           "fric_var_db": round(s["fric_var_db"], 2)}
                          for s in stats]}
    return out, info


def speech_islands_guard(samples, sr=SR):
    """جزر اللاحق + أعلام منقاة + دفقات حماية حساسية منخفضة."""
    later = _latermod()
    islands, bursts, meta = later.speech_islands_later(samples, sr)
    flags, flag_info = _prune_flags(
        islands, meta.get("review_flags", []))
    low, low_info = _low_sensitivity_bursts(
        samples, sr, islands, bursts)
    bursts = sorted(bursts + low, key=lambda z: z["start"])
    meta = dict(meta)
    meta["method"] = "whisper_guard_over_adaptive_later"
    meta["review_flags"] = flags
    meta["flag_pruning"] = flag_info
    meta["low_sensitivity_gaps"] = low
    meta["sensitivity"] = low_info
    meta["bursts"] = len(bursts)
    return islands, bursts, meta


def select_vad_guard(samples, sr=SR):
    """حالة صريحة v5/adaptive/review/no_speech بحماية همس.

    v5 يبقى بالتأييد شبه الكامل فقط مع سبب قرار؛ فجوات
    الحساسية المنخفضة دفقات حماية في adaptive/v5.
    اقتراحات فقط دائمًا.
    """
    later = _latermod()
    x = np.asarray(samples, dtype=np.float64)
    sel = later.select_vad_later(x, sr)
    isl_a, bur_a, meta_a = later.speech_islands_later(x, sr)
    flags, flag_info = _prune_flags(
        isl_a, meta_a.get("review_flags", []))
    sel = dict(sel)
    sel["review_flags"] = flags
    sel["flag_pruning"] = flag_info
    low = []
    if sel["state"] in ("adaptive", "v5"):
        # حدود من جزر الحالة المختارة، مرجع عالٍ من المتكيف
        low, low_info = _low_sensitivity_bursts(
            x, sr, sel["islands"], sel["bursts"],
            ref_islands=isl_a)
        sel["sensitivity"] = low_info
        if low:
            sel["bursts"] = sorted(sel["bursts"] + low,
                                   key=lambda z: z["start"])
            sel["needs_review"] = True
    sel["low_sensitivity_gaps"] = low
    if sel["state"] == "v5":
        reason = ("v5 بقي: غير منهار وتأييد متكيف %.3f "
                  ">=0.85 مع مرجع مجهور" % sel["v5_corroborated_frac"])
    elif sel.get("v5_collapsed"):
        reason = "v5 منهار التغطية %.3f" % sel["v5_coverage"]
    elif sel["state"] in ("no_speech", "review") and not isl_a:
        reason = ("لا جزر متكيفة مشكّلة: %s بلا جزر v5 زائفة"
                  % sel["state"])
    else:
        reason = ("v5 لم يبقَ: تأييد متكيف %.3f دون 0.85 "
                  "أو بلا مرجع مجهور، فجُزره في الوقفات "
                  "غير مؤيَّدة" % sel["v5_corroborated_frac"])
    sel["v5_decision_reason"] = reason
    sel["candidate"] = "vad_whisper_guard"
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_guard(samples, sr=SR, min_silence=0.9,
                               keep=0.25, sel=None):
    """قص صمت مقترح؛ review/no_speech = لا اقتراح قسرًا.

    فجوات الحساسية المنخفضة دفقات محمية في sel فلا يمر
    قص فوقها، فوق حماية عدم يقين اللاحق الأصلية.
    """
    later = _latermod()
    x = np.asarray(samples, dtype=np.float64)
    sel = sel or select_vad_guard(x, sr)
    if sel["state"] in ("review", "no_speech"):
        return [], {**sel,
                    "silence_proposals_blocked": sel["state"]}
    spans, sel2 = later.propose_silence_cuts_later(
        x, sr, min_silence=min_silence, keep=keep, sel=sel)
    for p in spans:
        p["auto_delete"] = False
        p["auto_apply"] = False
        p["needs_human_approval"] = True
    low = list(sel.get("low_sensitivity_gaps", []))
    extra = [g for g in sel2.get("low_sensitivity_gaps", [])
             if g not in low]
    sel2 = {**sel2, "low_sensitivity_gaps": low + extra,
            "review_flags": list(sel.get("review_flags", []))
            + low + extra}
    return spans, sel2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        base = _latermod()._prevmod()._basemod()
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_guard(x, sr),
                         ensure_ascii=False, indent=1, default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _latermod()._prevmod()._basemod()
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_guard(x, sr)
        print(json.dumps({"state": sel["state"], "spans": spans,
                          "review_flags": sel["review_flags"],
                          "low_sensitivity_gaps":
                              sel.get("low_sensitivity_gaps", [])},
                         ensure_ascii=False, indent=1, default=str))
        return 0
    print("استعمال: اختيار <wav> | صمت <wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
