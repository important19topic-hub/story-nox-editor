#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح VAD لاحق — تمييز ضجيج متغير وحده ومنع أكل الصمت.

يصلح بمبادئ عامة أسباب فشل بوابة مرشح VAD مراجعة تالٍ
المكشوفة (17/23: ضجيج متغير وحده أنتج جزرًا زائفة
adaptive/review، أكل صمت 2.20ث، بقاء v5 ‏1/2) وإعادة بذرة
20280119 (همس متوسط 0.333، زائفة 7.951ث، صمت 6/15 أكل 0)،
مع الحفاظ على حماية همس -33 (متوسط 0.928 مكشوفًا) وأعلام
غير كلامي (0.969) والتداخل. لا حفظ حالات ولا ضبط على بوابة
جديدة: التطوير على المكشوف فقط، والبوابة اللاحقة ببذور جديدة
ومعايير مجمدة ببصمة قبل التوليد.

المبادئ العامة:
1) رفض النمط المشترك (common-mode rejection): ارتفاع مستوى
   الضجيج المتغير يرفع كل النطاقات معًا بالمقدار نفسه تقريبًا،
   بينما الكلام يغيّر شكل الطيف (منخفض مهيمن للصوت المجهور،
   احتكاك مهيمن للهمس). جزيرة تشتت نسب نطاقاتها
   (low/mid/high/fric) ‏<=1.2dB وفائض احتكاكها فوق
   المنخفض <=0.8dB، لا دورية أو f0 عند سقف القياس
   (>=320Hz، أثر ارتباط ذاتي لضجيج منخفض لا صوت بشري)،
   هي ارتفاع مستوى ضجيج لا كلام: تُخفَّض إلى دفقة
   noise_level_review محمية لا جزيرة. استثناء حماية همس
   سياقي: في ملف فيه مرجع مجهور عالٍ حقيقي (f0 بشري
   ودورية قوية)، جزيرة نمط مشترك خافتة جدًا نسبة للمرجع
   (<=-22dB) وقصيرة (<=3.5ث) أو ضعيفة الفائض أصلًا
   (ذروة <=2.5dB فوق أرضية متتبعة جيدًا) تُحمى كهمس
   محتمل، لأن همسًا تحت ضجيج أبيض/متقطع قد يكون
   مشترك الشكل فعلًا بينما ارتفاع الضجيج المتغير ينتج
   فائضًا أكبر ومستوى أقرب للكلام. إن لم يبقَ أي جزيرة
   بعد التخفيض فالحالة
   no_speech (أو review إن وجدت دفقات همس مشتبهة الشكل)،
   وبلا اقتراحات قص قسرًا في الحالتين.
2) بقاء v5 عند عدم الانهيار: v5 يبقى فقط إن لم تنهار
   تغطيته، ولم تكن جُزره عند مستوى الأرضية المتكيفة،
   وأيّدتها جزر متكيفة مجهورة متداخلة معها تأييدًا شبه
   كامل (>=85% من زمن جزر v5؛ تأييد جزئي يعني جزر v5
   زائفة في وقفات ضجيج متغير فالمتكيف أولى). موسيقى/ضجيج وحده بلا جزر متكيفة لا
   يُبقي v5 ولا يرجع جُزره الزائفة: no_speech/review.
   همس متكيف في فجوة v5 يُضاف جزيرة محمية كما في التالي.
3) منع أكل الصمت بحماية عدم اليقين: همس -33 تحت ضجيج
   وردي عالٍ متغير أضعف من أن يُكشف بصدق (فائض احتكاكه
   ~0dB مكشوفًا)، فلا ادعاء كشف؛ بدلًا من ذلك لا يُقترح
   قص فجوة حساسية كشفها منخفضة: أرضية احتكاك عالية نسبة
   لمرجع الكلام العالي في الملف نفسه (>-30dB) مع تقلب
   أرضية قوي (انتشار p10-p90 ‏>=4dB) = همس خفي محتمل،
   تُحجب الفجوة وتُعلَّم low_sensitivity_gap للمراجعة.
   فجوات الضجيج المستقر (انتشار صغير) لا تُحجب لأن
   الأرضية مقدرة بدقة والهمس فيها مكشوف فعليًا.
   وحول الهمس/الضحك/البكاء/الدفقات المحمية هامش حماية
   إضافي 0.30ث قبل أي قص مقترح.
4) علم تداخل نسبي داخل الملف: فوق علم التالي المطلق،
   جزيرة مجهورة تسطّحها الطيفي الأقصى شاذ صعودًا عن
   وسيط جزر الملف ودوريتها شاذة نزولًا عنه = تداخل محتمل
   (المقارنة داخل الملف تلغي أثر لون الضجيج/مستواه).
5) أعلام غير كلامي/تداخل من جزر المتكيف بعد التخفيض،
   حاضرة في كل الحالات؛ لا علم من جزيرة مخفَّضة.

كل النواتج اقتراحات فقط: auto_delete/auto_apply=False
وباعتماد بشري، وreview/no_speech بلا اقتراحات قص أصلًا.
لا يُفرض افتراضيًا مهما كانت نتيجة بوابته في هذه الجولة؛
الدمج في برنامج.py اختياري صريح --opt-in فقط.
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


_prev = None


def _prevmod():
    global _prev
    if _prev is None:
        _prev = _load("vad_later_prev", "مرشح-vad-مراجعة-تالٍ.py")
    return _prev


def _shape_stats(isl):
    ratios = [isl["low_ratio_db"], isl["mid_ratio_db"],
              isl["high_ratio_db"], isl["fric_ratio_db"]]
    return {
        "band_dispersion_db": round(max(ratios) - min(ratios), 2),
        "common_mode_db": round(float(np.median(ratios)), 2),
        "fric_minus_low_db": round(
            isl["fric_ratio_db"] - isl["low_ratio_db"], 2),
    }


def _has_loud_voiced_reference(islands):
    """مرجع كلام مجهور عالٍ حقيقي في الملف (لا ضجيج بني دوري)."""
    return any(z.get("kind") in ("normal", "shout")
               and z.get("peak_score_db", 0) >= 10
               and z.get("per_median", 0) >= 0.45
               and z.get("f0_strong_frac", 0) >= 0.5
               and 70 <= z.get("f0_median", 0) <= 300
               for z in islands)


def _is_common_mode_noise(isl, has_reference=False):
    """ارتفاع مستوى ضجيج: كل النطاقات معًا، بلا شكل كلام.

    حماية همس سياقية: خافت جدًا نسبة لمرجع مجهور عالٍ
    وقصير، أو فائض ضعيف أصلًا، لا يُخفَّض.
    """
    st = _shape_stats(isl)
    aperiodic = ((isl.get("per_median", 1.0) <= 0.40
                  and isl.get("f0_strong_frac", 1.0) <= 0.35)
                 or isl.get("per_median", 1.0) <= 0.30)
    f0_cap_artifact = isl.get("f0_median", 0) >= 320
    dur = isl["end"] - isl["start"]
    whisper_context = (
        isl.get("peak_score_db", 99.0) <= 2.5
        or (has_reference
            and isl.get("rms_db_rel_median", 0.0) <= -22.0
            and dur <= 3.5))
    return ((aperiodic or f0_cap_artifact)
            and st["band_dispersion_db"] <= 1.2
            and st["fric_minus_low_db"] <= 0.8
            and not whisper_context), st


def speech_islands_later(samples, sr=SR):
    """جزر المتكيف التالي بعد رفض النمط المشترك + أعلام.

    يرجع (islands, bursts, meta) بنفس عقد التالي، مع
    meta['demoted_common_mode'] وmeta['_score']/_t داخليًا.
    """
    prev = _prevmod()
    islands, bursts, meta = prev.speech_islands_next(samples, sr)
    kept, demoted = [], []
    has_reference = _has_loud_voiced_reference(islands)
    for isl in islands:
        common, st = _is_common_mode_noise(isl, has_reference)
        isl.update(st)
        if common:
            demoted.append({
                "start": isl["start"], "end": isl["end"],
                "type": "noise_level_review",
                "action": "propose_review", "auto_delete": False,
                "auto_apply": False, "needs_human_approval": True,
                "protected_from_silence_cut": True,
                "peak_score_db": isl["peak_score_db"],
                **st,
                "note": "ارتفاع نمط مشترك: كل النطاقات صعدت معًا "
                        "بلا شكل طيف كلام ولا دورية — مستوى ضجيج "
                        "متغير محتمل، دفقة مراجعة محمية لا جزيرة "
                        "كلام ولا قص"})
        else:
            isl["source"] = "adaptive_later"
            kept.append(isl)
    bursts = sorted(bursts + demoted, key=lambda z: z["start"])
    # أعلام: لا علم من جزيرة مخفَّضة؛ علم تداخل نسبي داخل الملف
    flags = [f for f in meta.get("review_flags", [])
             if not any(min(f["end"], d["end"])
                        - max(f["start"], d["start"]) > 0.3
                        for d in demoted)]
    pool = [z for z in kept
            if z["kind"] in ("normal", "shout")
            and z["end"] - z["start"] >= 1.2]
    if len(pool) >= 4:
        med_per = float(np.median([z["per_median"] for z in pool]))
        med_flat = float(np.median(
            [z["flat_window_max"] for z in pool]))
        for isl in pool:
            already = any(f["type"] == "overlap_review"
                          and min(f["end"], isl["end"])
                          - max(f["start"], isl["start"]) > 0.3
                          for f in flags)
            if (not already
                    and isl["flat_window_max"] >= 0.023
                    and isl["flat_window_max"] >= 1.18 * med_flat
                    and isl["per_median"] <= med_per - 0.07
                    and isl["per_median"] <= 0.55
                    and isl["f0_strong_frac"] >= 0.5):
                flags.append({
                    "type": "overlap_review",
                    "start": isl["start"], "end": isl["end"],
                    "flat_median_window": isl["flat_window_max"],
                    "action": "propose_review",
                    "auto_delete": False, "auto_apply": False,
                    "needs_human_approval": True,
                    "source": "adaptive_later_relative",
                    "note": "تسطّح طيفي شاذ صعودًا ودورية شاذة "
                            "نزولًا عن وسيط جزر الملف نفسه: "
                            "تداخل صوتين محتمل، مراجعة سماعية "
                            "لا قص آلي"})
    flags.sort(key=lambda z: z["start"])
    meta = dict(meta)
    meta["method"] = "common_mode_rejection_over_adaptive_next"
    meta["islands"] = len(kept)
    meta["bursts"] = len(bursts)
    meta["kinds"] = {k: sum(1 for z in kept if z["kind"] == k)
                     for k in ("normal", "whisper", "shout",
                               "laugh", "cry")}
    meta["review_flags"] = flags
    meta["demoted_common_mode"] = demoted
    return kept, bursts, meta


def select_vad_later(samples, sr=SR):
    """حالة صريحة: v5 / adaptive / review / no_speech.

    ضجيج/موسيقى وحده = no_speech أو review بلا جزر زائفة
    وبلا اقتراحات قص. v5 يبقى عند عدم الانهيار مع تأييد
    متكيف مجهور فقط. اقتراحات فقط دائمًا.
    """
    prev = _prevmod()
    base = prev._basemod()
    v5 = base._v5mod()
    x = np.asarray(samples, dtype=np.float64)
    dur = max(len(x) / sr, 1e-9)
    isl5, _bur5, _meta5 = v5.speech_islands_v5(x, sr)
    isl_a, bur_a, meta_a = speech_islands_later(x, sr)
    cov5 = sum(z["end"] - z["start"] for z in isl5) / dur
    cov_a = sum(z["end"] - z["start"] for z in isl_a) / dur
    collapsed = cov5 >= 0.88
    score, t = meta_a.get("_score"), meta_a.get("_t")
    floor_frac = 0.0
    if score is not None and isl5:
        hop_s = prev.HOP / sr
        tot = floor_t = 0.0
        for z in isl5:
            i0 = max(0, int(z["start"] / hop_s))
            i1 = min(len(score), int(z["end"] / hop_s))
            if i1 > i0:
                tot += (i1 - i0) * hop_s
                floor_t += float(np.mean(score[i0:i1] < 0.0)) \
                    * (i1 - i0) * hop_s
        floor_frac = floor_t / tot if tot else 0.0
    # تأييد v5 من جزر متكيفة مجهورة/مشكّلة
    v5_time = sum(z["end"] - z["start"] for z in isl5)
    corroborated = 0.0
    if v5_time > 0:
        corroborated = sum(
            max(0.0, min(z["end"], w["end"])
                - max(z["start"], w["start"]))
            for z in isl5 for w in isl_a) / v5_time
    voiced = [z for z in isl_a if z["kind"] in
              ("normal", "shout", "laugh", "cry")]
    suspect = [b for b in bur_a
               if b["type"] in ("suspect_quiet_review",
                                "low_confidence_review")]
    adaptive_ok = cov_a <= 0.85 and (
        len(isl_a) >= 3
        or (len(isl_a) >= 2
            and all(z["kind"] == "whisper" for z in isl_a)))
    flags = list(meta_a.get("review_flags", []))
    if not isl_a:
        if suspect:
            state, islands, bursts = "review", [], bur_a
            warning = ("لا جزيرة كلام مشكّلة الطيف، لكن دفقات "
                       "همس مشتبهة: حالة review صريحة، بلا جزر "
                       "زائفة وبلا اقتراحات قص دون مراجعة بشرية")
            needs_review = True
        else:
            state, islands, bursts = "no_speech", [], bur_a
            warning = ("لا كلام مشكّل الطيف فوق أرضية الضجيج "
                       "(ارتفاعات النمط المشترك رُفضت كضجيج "
                       "متغير): حالة no_speech صريحة، لا جزر "
                       "v5 منهارة/زائفة ولا اقتراح قص")
            needs_review = False
    elif (not collapsed and floor_frac < 0.25 and isl5
            and voiced and corroborated >= 0.85):
        state, bursts = "v5", bur_a
        islands = [dict(z, source="v5") for z in isl5]
        for z in isl_a:
            if z["kind"] == "whisper" and not any(
                    min(z["end"], w["end"])
                    - max(z["start"], w["start"]) > 0.2
                    for w in islands):
                islands.append(dict(z, added_whisper_protection=True))
        islands.sort(key=lambda z: z["start"])
        warning = ""
        needs_review = False
    elif adaptive_ok:
        state, islands, bursts = "adaptive", isl_a, bur_a
        warning = ("v5 منهار/جزئي الانهيار أو غير مؤيَّد تحت "
                   "ضجيج: جزر المتكيف اللاحق بعد رفض النمط "
                   "المشترك")
        needs_review = False
    else:
        state, islands, bursts = "review", isl_a, bur_a
        warning = ("جزر متكيفة قليلة/غير معقولة التغطية: حالة "
                   "review صريحة، جزر كأفضل جهد وبلا اقتراحات "
                   "قص دون مراجعة بشرية")
        needs_review = True
    return {
        "state": state, "mode": state,
        "islands": islands, "bursts": bursts,
        "review_flags": flags,
        "needs_review": needs_review, "warning": warning,
        "v5_islands": len(isl5), "v5_coverage": round(cov5, 3),
        "v5_collapsed": bool(collapsed),
        "v5_floor_level_frac": round(floor_frac, 3),
        "v5_corroborated_frac": round(corroborated, 3),
        "adaptive_islands": len(isl_a),
        "adaptive_coverage": round(cov_a, 3),
        "adaptive_plausible": bool(adaptive_ok),
        "demoted_common_mode": len(meta_a.get(
            "demoted_common_mode", [])),
        "floor": meta_a.get("floor"),
        "kinds": meta_a.get("kinds"),
        "auto_delete": False, "auto_apply": False,
        "needs_human_approval": True, "proposals_only": True,
    }


def _fric_floor_rel_loud(samples, sr, islands):
    """أرضية احتكاك (dB) نسبة لمرجع كلام عالٍ في الملف نفسه.

    يرجع (t, fric_floor_rel_db array) أو (None, None) بلا مرجع.
    """
    prev = _prevmod()
    loud = [z for z in islands
            if z.get("kind") in ("normal", "shout")
            and z.get("peak_score_db", 0) >= 10]
    if not loud:
        return None, None
    est = prev.estimate_floor_fast(samples, sr)
    freqs, t = est["freqs"], est["t"]
    fric = (freqs >= 3200) & (freqs < 5200)
    band = (freqs >= 100) & (freqs < 5200)
    tot = []
    for z in loud:
        m = (t >= z["start"]) & (t < z["end"])
        if m.any():
            tot.append(np.median(
                est["power"][m][:, band].sum(axis=1)))
    if not tot:
        return None, None
    loud_tot = float(np.median(tot))
    rel = 10 * np.log10(np.maximum(
        est["floor_psd"][:, fric].sum(axis=1), 1e-12) / loud_tot)
    return t, rel


def propose_silence_cuts_later(samples, sr=SR, min_silence=0.9,
                               keep=0.25, sel=None):
    """قص صمت مقترح بحسب الحالة؛ review/no_speech = لا اقتراح.

    حماية عدم يقين: فجوة أرضية احتكاكها عالية نسبة لمرجع
    الكلام مع تقلب أرضية قوي تُحجب وتُعلَّم، لأن همسًا خفيًا
    قد يختبئ فيها دون حد الكشف الصادق.
    """
    x = np.asarray(samples, dtype=np.float64)
    sel = sel or select_vad_later(x, sr)
    total = len(x) / sr
    if sel["state"] in ("review", "no_speech"):
        return [], {**sel, "silence_proposals_blocked": sel["state"],
                    "low_sensitivity_gaps": []}
    protected = []
    for z in sel["islands"]:
        pad = 0.30 if z.get("kind") in ("whisper", "laugh",
                                        "cry") else 0.05
        protected.append((max(0.0, z["start"] - pad),
                          min(total, z["end"] + pad)))
    for b in sel["bursts"]:
        protected.append((max(0.0, b["start"] - 0.30),
                          min(total, b["end"] + 0.30)))
    protected.sort()
    merged = []
    for a, b in protected:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    bounds = []
    if merged:
        bounds.append((0.0, merged[0][0]))
        bounds += [(a[1], b[0]) for a, b in zip(merged, merged[1:])]
        bounds.append((merged[-1][1], total))
    else:
        bounds = [(0.0, total)]
    spread = (sel.get("floor") or {}).get(
        "floor_spread_p10_p90_db", 0.0)
    t_ff, ff_rel = (None, None)
    if spread >= 4.0:
        # مرجع عالٍ من جزر الحالة أو المتكيف (v5 بلا peak)
        _isl, _bur, _meta = speech_islands_later(x, sr)
        t_ff, ff_rel = _fric_floor_rel_loud(x, sr, _isl)
    spans, low_sens = [], []
    for a, b in bounds:
        if b - a < min_silence:
            continue
        if t_ff is not None:
            m = (t_ff >= a) & (t_ff < b)
            gap_ff = float(np.median(ff_rel[m])) if m.any() else None
            if gap_ff is not None and gap_ff > -30.0:
                low_sens.append({
                    "type": "low_sensitivity_gap_review",
                    "start": round(a, 3), "end": round(b, 3),
                    "fric_floor_rel_loud_db": round(gap_ff, 2),
                    "floor_spread_db": spread,
                    "action": "propose_review",
                    "auto_delete": False, "auto_apply": False,
                    "needs_human_approval": True,
                    "note": "أرضية احتكاك عالية مع تقلب ضجيج "
                            "قوي: همس خفي قد يختبئ دون حد "
                            "الكشف، لا اقتراح قص هنا دون "
                            "مراجعة سماعية"})
                continue
        spans.append({
            "type": "silence_trim", "start": round(a, 3),
            "end": round(b, 3), "duration": round(b - a, 3),
            "proposed_cut": {
                "start": round(a + keep, 3),
                "end": round(max(a + keep, b - keep), 3)},
            "keep_each_side_s": keep,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "action": "propose_cut",
            "note": "وقفة بلا جزيرة/نَفَس/همس مشتبه محمي "
                    "وحساسية كشف كافية: اعتماد صريح قبل القص"})
    sel2 = {**sel, "low_sensitivity_gaps": low_sens,
            "review_flags": list(sel.get("review_flags", []))
            + low_sens}
    return spans, sel2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        base = _prevmod()._basemod()
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_later(x, sr),
                         ensure_ascii=False, indent=1))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _prevmod()._basemod()
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_later(x, sr)
        print(json.dumps({"state": sel["state"], "spans": spans,
                          "review_flags": sel["review_flags"],
                          "low_sensitivity_gaps":
                              sel.get("low_sensitivity_gaps", [])},
                         ensure_ascii=False, indent=1))
        return 0
    print("استعمال: اختيار <wav> | صمت <wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
