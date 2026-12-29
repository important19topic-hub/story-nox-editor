#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح VAD ثمن حماية — فوق مرشح حماية همس، اقتراحات فقط.

يصلح بمبادئ عامة أسباب فشل بوابة حماية الهمس المكشوفة
(25/28: زائفة قصوى 3.116>3 موروثة، بقاء v5 غير مثبت
محتجَزًا بحوض صفر، اقتراحات adaptive ‏0.600<0.70 ثمن
الحماية) دون حفظ حالات ودون ادعاء كشف همس:

1) خفض الزائفة القصوى بتخفيض لا حذف: جزيرة مصنفة whisper
   شكلها ليس شكل همس تُخفَّض إلى دفقة مراجعة محمية
   uncertain_whisper_review (الحماية من القص باقية كاملة،
   فلا يضيع همس حقيقي إن أخطأ التخفيض؛ ينخفض فقط ادعاء
   «جزيرة كلام» الزائف):
   أ) منخفضة النطاق مهيمنة: fric_minus_low <= -4dB.
      الهمس احتكاكي الشكل (مكشوفًا أدنى همس حقيقي -2.46)
      بينما دفقات مروحة/نَفَس في الوقفات منخفضة مهيمنة
      (-6.7 إلى -19.7 مكشوفًا) وكانت جزرًا زائفة.
   ب) نمط مشترك عالٍ نسبيًا: تشتت نطاقات <=1.6dB ومستوى
      >=-24dB نسبة لوسيط الملف ودورية <=0.30 وذروة
      >=4dB: ارتفاع ضجيج أبيض/أزرق متغير عند حواف
      الملف/الوقفات، لا همس خافت (الهمس الحقيقي المشترك
      الشكل مكشوفًا إما أخفت من -24 أو ذروته ~1dB).
   جزر normal/shout/laugh/cry لا تُمس، وأعلام المراجعة
   كما نقّاها مرشح حماية الهمس.

2) استرجاع اقتراحات صمت آمنة بتصنيف صريح لا بفك الحماية:
   حماية الهمس تحت أبيض/أزرق متغير تبقى كما هي (لا قص
   داخل فجوات حساسية منخفضة/مشتبهة؛ مكشوفًا لا يوجد قص
   صادق هناك لأن احتكاك الضجيج فوق همس -33 دائمًا).
   الاسترجاع من حيث الصمت آمن فعلًا وبعيد عن عدم اليقين:
   أ) safe_bound: فجوة بين مناطق محمية (بهوامش 0.30ث حول
      الدفقات والهمس/الضحك/البكاء) طولها >=0.65ث،
      واحتكاكها/متوسطها الخامان نسبة لمرجع الكلام لا
      يجعلانها حساسية منخفضة متغيرة (ليس fric>-35.5
      وmid>-37.5 وتقلب>=1.0 معًا). حد 0.65 بدل 0.9 لأن
      الهوامش حول المحمي محسوبة أصلًا؛ إبقاء 0.20-0.25ث
      لكل جهة في القص المقترح.
   ب) safe_noise_interior: داخل دفقة ضجيج مُعرَّفة الشكل
      (noise_burst/noise_level: لا دورية منخفضة النطاق
      أو نمط مشترك مخفَّض) طولها >=1.6ث واحتكاكها الخام
      <=-36dB نسبة للمرجع (مروحة/دفقات، نطاق الهمس فيها
      نظيف نسبيًا): قص مقترح لقلبها فقط بإبقاء 0.55ث من
      كل حافة. ضجيج أبيض/أزرق عالٍ الاحتكاك مستبعد.
   كل اقتراح موسوم بدرجته وأدلته الرقمية. review/
   no_speech بلا اقتراحات قسرًا، وكل شيء اقتراحات فقط
   auto_delete/auto_apply=False وباعتماد بشري.

3) بقاء v5: منطق التأييد شبه الكامل (>=85%) وسبب القرار
   الصريح من مرشح حماية الهمس كما هو بلا إبقاء قسري؛
   إثباته محتجَزًا يحتاج حالات من نظام v5 الأصلي
   (موسيقى+كلام بأرضية وردية شبه نظيفة) لا حالات انهار
   فيها أصلًا، وهذا ما تصممه البوابة الجديدة معلَنًا.

التطوير على المكشوف فقط (بوابتا اللاحق 7741xxx وحماية
الهمس 6647xxx صارتا مكشوفتين)، والبوابة الجديدة ببذور
7749001 فأعلى ومعايير مجمدة ببصمة قبل التوليد/التشغيل.
لا يُفرض افتراضيًا مهما كانت نتيجة بوابته في هذه الجولة.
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


_guard = None


def _guardmod():
    global _guard
    if _guard is None:
        _guard = _load("vad_cost_guard", "مرشح-vad-حماية-همس.py")
    return _guard


def _demote_reason(isl):
    """سبب تخفيض جزيرة whisper غير مؤكدة الشكل، أو None."""
    if isl.get("kind") != "whisper":
        return None
    fml = isl.get("fric_minus_low_db")
    if fml is not None and fml <= -4.0:
        return ("low_dominated_aperiodic: fric_minus_low "
                "%.2fdB <= -4، شكل دفقة منخفضة النطاق لا "
                "همس احتكاكي" % fml)
    if (isl.get("band_dispersion_db", 99.0) <= 1.6
            and isl.get("rms_db_rel_median", -99.0) >= -24.0
            and isl.get("per_median", 99.0) <= 0.30
            and isl.get("peak_score_db", 0.0) >= 4.0):
        return ("common_mode_loud: تشتت %.2fdB ومستوى "
                "%.1fdB ودورية %.2f وذروة %.1fdB، ارتفاع "
                "ضجيج متغير لا همس خافت"
                % (isl["band_dispersion_db"],
                   isl["rms_db_rel_median"], isl["per_median"],
                   isl["peak_score_db"]))
    return None


def _demote_uncertain_whisper(islands, bursts):
    """تخفيض همس غير مؤكد الشكل إلى دفقة محمية (لا حذف)."""
    kept, demoted = [], []
    for isl in islands:
        reason = _demote_reason(isl)
        if reason is None:
            kept.append(isl)
        else:
            demoted.append({
                "start": isl["start"], "end": isl["end"],
                "type": "uncertain_whisper_review",
                "action": "propose_review",
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True,
                "protected_from_silence_cut": True,
                "detection_claim": False,
                "demote_reason": reason,
                "note": "جزيرة همس شكلها غير مؤكد: دفقة "
                        "مراجعة محمية من القص لا جزيرة كلام "
                        "ولا قص، بلا ادعاء كشف أو نفي همس"})
    bursts = sorted(list(bursts) + demoted,
                    key=lambda z: z["start"])
    return kept, bursts, demoted


def _band_series(samples, sr, islands):
    """احتكاك/متوسط خامان (dB) نسبة لمرجع كلام الملف، منعمين.

    المرجع وسيط طاقة جزر مجهورة عالية إن وجدت، وإلا وسيط
    أعلى عُشر إطارات الطاقة (حالة v5 بلا سمات جزر).
    يرجع (t, fric_s, mid_s) أو (None, None, None).
    """
    guard = _guardmod()
    later = guard._latermod()
    prev = later._prevmod()
    base = prev._basemod()
    x = np.asarray(samples, dtype=np.float64)
    if len(x) < sr // 5 or not np.any(x):
        return None, None, None
    spec, freqs = base._stft(x, sr)
    power = np.abs(spec) ** 2
    t = np.arange(len(power)) * prev.HOP / sr
    tot_p = power[:, (freqs >= 100) & (freqs < 5200)].sum(axis=1)
    loud = [z for z in islands
            if z.get("kind") in ("normal", "shout")
            and z.get("peak_score_db", 0) >= 10]
    if loud:
        ref = float(np.median([
            np.median(tot_p[(t >= z["start"]) & (t < z["end"])])
            for z in loud
            if ((t >= z["start"]) & (t < z["end"])).any()]))
    else:
        ref = float(np.median(
            tot_p[tot_p >= np.percentile(tot_p, 90)]))
    if not np.isfinite(ref) or ref <= 0:
        return None, None, None

    def band_db(lo, hi):
        p = power[:, (freqs >= lo) & (freqs < hi)].sum(axis=1)
        return 10 * np.log10(np.maximum(p, 1e-12) / ref)

    k = max(1, int(0.5 / (prev.HOP / sr)))
    if k % 2 == 0:
        k += 1

    def smooth(v):
        return np.convolve(np.pad(v, k // 2, mode="edge"),
                           np.ones(k) / k, mode="valid")

    return t, smooth(band_db(3200, 5200)), smooth(band_db(900, 3200))


def _seg_stats(t, fric_s, mid_s, a, b):
    if t is None:
        return None
    m = (t >= a) & (t < b)
    if m.sum() < 5:
        return None
    return {
        "fric_rel_db": round(float(np.median(fric_s[m])), 2),
        "mid_rel_db": round(float(np.median(mid_s[m])), 2),
        "fric_var_db": round(float(
            np.percentile(fric_s[m], 90)
            - np.percentile(fric_s[m], 10)), 2),
    }


def speech_islands_cost(samples, sr=SR):
    """جزر حماية الهمس بعد تخفيض همس غير مؤكد الشكل."""
    guard = _guardmod()
    islands, bursts, meta = guard.speech_islands_guard(samples, sr)
    islands, bursts, demoted = _demote_uncertain_whisper(
        islands, bursts)
    meta = dict(meta)
    meta["method"] = "whisper_cost_over_guard"
    meta["demoted_uncertain_whisper"] = demoted
    meta["islands"] = len(islands)
    meta["bursts"] = len(bursts)
    return islands, bursts, meta


def select_vad_cost(samples, sr=SR):
    """حالة v5/adaptive/review/no_speech بثمن حماية مُصلح.

    اختيار حماية الهمس كما هو (v5 بالتأييد فقط مع سبب)،
    ثم تخفيض جزر همس غير مؤكدة الشكل إلى دفقات محمية.
    اقتراحات فقط دائمًا.
    """
    guard = _guardmod()
    x = np.asarray(samples, dtype=np.float64)
    sel = dict(guard.select_vad_guard(x, sr))
    islands, bursts, demoted = _demote_uncertain_whisper(
        sel["islands"], sel["bursts"])
    sel["islands"] = islands
    sel["bursts"] = bursts
    sel["demoted_uncertain_whisper"] = demoted
    sel["candidate"] = "vad_whisper_cost"
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_cost(samples, sr=SR, min_silence=0.65,
                              keep=0.25, sel=None):
    """قص صمت آمن مقترح بدرجات معلنة؛ review/no_speech = لا قص.

    safe_bound بين مناطق محمية بهوامشها إن لم تكن حساسية
    منخفضة متغيرة، وsafe_noise_interior داخل ضجيج مُعرَّف
    منخفض الاحتكاك فقط. فجوات الحماية/الاشتباه لا تُمس.
    """
    x = np.asarray(samples, dtype=np.float64)
    total = len(x) / sr
    sel = sel or select_vad_cost(x, sr)
    if sel["state"] in ("review", "no_speech"):
        return [], {**sel,
                    "silence_proposals_blocked": sel["state"],
                    "safe_silence": {"safe_bound": 0,
                                     "safe_noise_interior": 0,
                                     "uncertain_bounds": 0}}
    t, fric_s, mid_s = _band_series(x, sr, sel["islands"])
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
    if merged:
        bounds = ([(0.0, merged[0][0])]
                  + [(a[1], b[0])
                     for a, b in zip(merged, merged[1:])]
                  + [(merged[-1][1], total)])
    else:
        bounds = [(0.0, total)]
    spans, uncertain = [], 0
    for a, b in bounds:
        if b - a < min_silence:
            continue
        st = _seg_stats(t, fric_s, mid_s, a, b)
        if (st is not None and st["fric_rel_db"] > -35.5
                and st["mid_rel_db"] > -37.5
                and st["fric_var_db"] >= 1.0):
            uncertain += 1
            continue
        k = keep if b - a >= 0.9 else min(keep, 0.20)
        spans.append({
            "type": "silence_trim", "tier": "safe_bound",
            "start": round(a, 3), "end": round(b, 3),
            "duration": round(b - a, 3),
            "proposed_cut": {"start": round(a + k, 3),
                             "end": round(max(a + k, b - k), 3)},
            "keep_each_side_s": k,
            "safety_evidence": st,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "action": "propose_cut",
            "note": "صمت آمن بعيد عن مناطق الحماية/عدم اليقين "
                    "بهوامشها وحساسية كشف كافية: اعتماد صريح "
                    "قبل القص"})
    for b in sel["bursts"]:
        if (b.get("type") in ("noise_burst_review",
                              "noise_level_review")
                and b["end"] - b["start"] >= 1.6):
            st = _seg_stats(t, fric_s, mid_s, b["start"], b["end"])
            if st is None or st["fric_rel_db"] > -36.0:
                continue
            spans.append({
                "type": "silence_trim",
                "tier": "safe_noise_interior",
                "start": round(b["start"], 3),
                "end": round(b["end"], 3),
                "duration": round(b["end"] - b["start"], 3),
                "proposed_cut": {
                    "start": round(b["start"] + 0.55, 3),
                    "end": round(b["end"] - 0.55, 3)},
                "keep_each_side_s": 0.55,
                "safety_evidence": st,
                "detection_claim": False,
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True,
                "action": "propose_cut",
                "note": "قلب ضجيج مُعرَّف الشكل منخفض الاحتكاك "
                        "فقط، بإبقاء حوافه: اعتماد صريح قبل "
                        "القص وبلا ادعاء نفي همس مطلق"})
    spans.sort(key=lambda s: s["proposed_cut"]["start"])
    info = {
        "safe_bound": sum(1 for s in spans
                          if s["tier"] == "safe_bound"),
        "safe_noise_interior": sum(
            1 for s in spans
            if s["tier"] == "safe_noise_interior"),
        "uncertain_bounds": uncertain,
    }
    return spans, {**sel, "safe_silence": info}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        base = _guardmod()._latermod()._prevmod()._basemod()
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_cost(x, sr),
                         ensure_ascii=False, indent=1, default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _guardmod()._latermod()._prevmod()._basemod()
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_cost(x, sr)
        print(json.dumps({"state": sel["state"], "spans": spans,
                          "review_flags": sel["review_flags"],
                          "safe_silence": sel.get("safe_silence"),
                          "demoted_uncertain_whisper":
                              sel.get("demoted_uncertain_whisper",
                                      [])},
                         ensure_ascii=False, indent=1, default=str))
        return 0
    print("استعمال: اختيار <wav> | صمت <wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
