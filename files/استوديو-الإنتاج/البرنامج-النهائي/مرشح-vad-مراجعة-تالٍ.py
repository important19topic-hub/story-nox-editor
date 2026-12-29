#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح VAD تالٍ — حالة review/no-speech صريحة (اقتراحات فقط).

يصلح بمبادئ عامة أنماط فشل بوابة إنقاذ VAD المحتجزة المكشوفة
(12/19) وحدّ التدريب الأقسى بذرة 20280119 (ضجيج متغير يُسقط
حماية الهمس، أعلام غير كلامي/تداخل 0/5):
1) ضجيج وحده صفر جزر متكيفة لم يعد يرجع v5 المنهار صامتًا:
   حالة صريحة no_speech (بلا جزر وبلا اقتراح قص) إن لم توجد
   دفقات مشتبهة والمدى الديناميكي ضيق، وreview إن وجدت دفقات
   همس/نَفَس مشتبهة أو متكيف غير معقول. لا انهيار صامت أبدًا.
2) تتبع ضجيج متغير: أرضية PSD بمرحلتين — أولى خشنة لقناع
   الكلام العالي/الهمس المشتبه، ثم مراسٍ كل 0.25ث من إطارات
   غير مقنّعة فقط داخل ±0.75ث (توسيع عند الحاجة واستيفاء
   لوغاريتمي عبر الكلام). قفزة مستوى تظهر في أول وقفة بعدها
   فتتبعها الأرضية خلال ~ثانية بدل نافذة 24ث، والتموّج يُعايَن
   عند الوقفات ويُستوفى عبر الجمل.
3) حماية همس داخل المتكيف: نطاق احتكاك 3200-5200Hz في الدرجة
   (مروحة/درون منخفضة-متوسطة، همس عريض يرفع الاحتكاك فوق
   الأرضية حتى تحت مروحة -15dB مقاسًا على مكشوف) + إخفاء
   إطارات الهمس المشتبه من مراسي الأرضية حتى لا تلوّثها،
   وحماية فجوات مشتبهة من قص الصمت كما في المتكيف القائم.
4) نَفَس: قصير (<1.05ث) لا دوري بلا f0 وطاقته تحت الاحتكاك
   = دفقة مراجعة محمية لا جزيرة، مهما علا مستواه. جزيرة طويلة
   لا دورية منخفضة النطاق مسطحة المغلف = ضجيج متقطع مراجعة.
5) أعلام غير كلامي/تداخل من جزر المتكيف التالي دائمًا (حتى
   عند بقاء v5 للجزر): ضحك/بكاء/تداخل على إشارة منظّفة
   بأرضية التتبع السريع، وتُدمج بلا تكرار.
6) بقاء v5 بلا انهيار: v5 يبقى إن لم تنهار تغطيته (<0.88)
   ولم تكن نسبة كبيرة من جُزره عند مستوى الأرضية المتكيفة
   (انهيار جزئي)؛ همس متكيف في فجوة v5 يُضاف جزيرة محمية.

كل النواتج اقتراحات: auto_delete/auto_apply=False، وحالتا
review/no_speech بلا اقتراحات قص صمت أصلًا. لا يُفرض افتراضيًا
قبل بوابته المحتجزة الجديدة وقرار المنسق.
"""
import importlib.util
import json
import math
import os
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
NFFT, HOP = 512, 160
BANDS = {"low": (100, 900), "mid": (900, 2500),
         "high": (2500, 5000), "fric": (3200, 5200),
         "fric_hi": (3800, 5600)}
BAND_OFFSET = {"low": 3.0, "mid": 1.0, "high": 1.0, "fric": 2.0,
               "fric_hi": 2.0}
CORE_THR, EXT_THR = 0.7, 0.2


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_base = None


def _basemod():
    global _base
    if _base is None:
        _base = _load("vad_next_base", "vad-متكيف-ضجيج.py")
    return _base


def _smooth(a, k):
    if k <= 1 or len(a) == 0:
        return a.astype(np.float64)
    ker = np.ones(k) / k
    return np.convolve(np.pad(a, k // 2, mode="edge"), ker,
                       mode="valid")[:len(a)]


def _runs(mask):
    runs, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j + 1 < len(mask) and mask[j + 1]:
                j += 1
            runs.append([i, j])
            i = j + 1
        else:
            i += 1
    return runs


def _band_ratios(power, floor_psd, freqs, smooth_frames):
    ratios = {}
    for name, (lo, hi) in BANDS.items():
        m = (freqs >= lo) & (freqs < hi)
        ratios[name] = 10 * np.log10(
            np.maximum(_smooth(power[:, m].sum(axis=1),
                               smooth_frames), 1e-12)
            / np.maximum(_smooth(floor_psd[:, m].sum(axis=1),
                                 smooth_frames), 1e-12))
    return ratios


def _score(ratios):
    out = None
    for name in BANDS:
        v = ratios[name] - BAND_OFFSET[name]
        out = v if out is None else np.maximum(out, v)
    return out


def _interp_floor(centers, floors, t):
    floors = np.maximum(np.asarray(floors, dtype=np.float64), 1e-12)
    if len(centers) == 1:
        return np.repeat(floors, len(t), axis=0)
    logf = np.log(floors)
    return np.exp(np.array(
        [np.interp(t, centers, logf[:, j])
         for j in range(floors.shape[1])]).T)


def estimate_floor_fast(samples, sr=SR):
    """أرضية PSD سريعة التتبع بمرحلتين + meta (انظر ترويسة الملف)."""
    base = _basemod()
    x = np.asarray(samples, dtype=np.float64)
    spec, freqs = base._stft(x, sr)
    power = np.abs(spec) ** 2
    nf = len(power)
    t = np.arange(nf) * HOP / sr
    dur = len(x) / sr
    band = (freqs >= 100) & (freqs < 5000)
    bp = power[:, band].sum(axis=1)
    hop_s = HOP / sr
    # مرحلة 1: مراسٍ خشنة ±3ث، أخفت 30% إطارات بالنطاق العريض
    centers1 = np.arange(0.0, dur + 0.5, 0.5)
    floors1 = []
    for c in centers1:
        sel = np.where(np.abs(t - c) <= 3.0)[0]
        if len(sel) < 50:
            sel = np.arange(nf)
        thr = np.percentile(bp[sel], 30)
        quiet = sel[bp[sel] <= thr]
        floors1.append(power[quiet].mean(axis=0))
    floor1 = _interp_floor(centers1, floors1, t)
    ratios1 = _band_ratios(power, floor1, freqs, 5)
    score1 = _score(ratios1)
    # قناع: كلام عالٍ أو همس مشتبه (احتكاك مرتفع) + تمديد 0.35ث
    # قناع مشتبه منخفض العتبة: همس عريض الشكل كالضجيج لا يرفع
    # الدرجة كثيرًا لكنه يلوّث مراسي الأرضية إن بقي غير مقنّع
    # فيبتلع نفسه؛ صعود الضجيج المتغير يُقنّع جزئيًا أيضًا
    # فتلتحم جزر أحيانًا — يُشقّ الالتحام لاحقًا بدرجة الشكل
    mask = (score1 >= 1.0) | (ratios1["fric"] >= 1.0) \
        | (ratios1["fric_hi"] >= 1.0) | (ratios1["mid"] >= 2.0)
    dil = int(0.5 / hop_s)
    if dil > 0 and mask.any():
        ker = np.ones(2 * dil + 1)
        mask = np.convolve(mask.astype(float), ker,
                           mode="same") > 0
    # مرحلة 2: مراسٍ 0.25ث من غير المقنّع فقط
    centers = np.arange(0.0, dur + 0.25, 0.25)
    floors, valid = [], []
    for c in centers:
        got = None
        for half in (0.75, 1.5, 2.5, 4.0):
            sel = np.where((np.abs(t - c) <= half) & ~mask)[0]
            if len(sel) >= 30:
                # وسيط PSD (متين ضد بقايا كلام/همس غير مقنّع
                # ويتبع القفزة عند تجاوزها نصف النافذة) مع
                # تصحيح انحياز وسيط/متوسط قدرة الضجيج
                got = np.median(power[sel], axis=0) * 1.35
                break
        floors.append(got)
        valid.append(got is not None)
    valid = np.array(valid)
    if not valid.any():            # كلام متصل كليًا: أرضية مرحلة 1
        floor_psd = floor1
        centers_used, floors_used = centers1, floors1
    else:
        centers_used = centers[valid]
        floors_used = [f for f, v in zip(floors, valid) if v]
        # وسيط 3 مراسٍ لكل خانة: يخفف التقلب ويحفظ القفزة
        arr = np.array(floors_used)
        if len(arr) >= 3:
            med = np.median(np.stack([np.roll(arr, 1, axis=0), arr,
                                      np.roll(arr, -1, axis=0)]),
                            axis=0)
            med[0], med[-1] = arr[0], arr[-1]
            floors_used = list(med)
        floor_psd = _interp_floor(centers_used, floors_used, t)
    floor_bp = floor_psd[:, band].sum(axis=1)
    floor_db = 10 * np.log10(np.maximum(floor_bp, 1e-12))
    dyn_db = float(10 * np.log10(
        (np.percentile(bp, 90) + 1e-12)
        / (np.median(floor_bp) + 1e-12)))
    # تقلب الأرضية نفسها (قفز/تموج مقاس لا مفترض)
    spread = float(np.percentile(floor_db, 90)
                   - np.percentile(floor_db, 10))
    warnings = []
    if dyn_db < 8.0:
        warnings.append(
            "مدى ديناميكي ضيق (%.1fdB): لا كلام واضح فوق "
            "الأرضية أو أرضية ملوثة — ثقة أقل" % dyn_db)
    if spread >= 6.0:
        warnings.append(
            "أرضية ضجيج متغيرة بقوة (مدى p10-p90 ‏%.1fdB): "
            "تُتبعت عند الوقفات وتُستوفى عبر الكلام" % spread)
    meta = {
        "method": "two_pass_unmasked_anchor_floor_0.25s",
        "anchors": int(len(centers_used)),
        "masked_frac": round(float(mask.mean()), 3),
        "floor_broadband_db_median": round(
            float(np.median(floor_db)), 2),
        "floor_spread_p10_p90_db": round(spread, 2),
        "dynamic_range_db": round(dyn_db, 2),
        "warnings": warnings,
    }
    return {"spec": spec, "power": power, "freqs": freqs, "t": t,
            "floor_psd": floor_psd, "meta": meta}


def _denoise(x, est, alpha=1.3, gain_floor=0.08):
    """وينر من الأرضية السريعة — لتحليل التصنيف فقط لا للنشر."""
    spec, power, floor_psd = est["spec"], est["power"], est["floor_psd"]
    gain = np.sqrt(np.maximum(power - alpha * floor_psd, 0.0)
                   / np.maximum(power, 1e-12))
    gain = np.clip(gain, gain_floor, 1.0)
    gain = np.apply_along_axis(
        lambda m: np.convolve(np.pad(m, 2, mode="edge"),
                              np.ones(5) / 5, mode="valid"), 0, gain)
    win = np.hanning(NFFT)
    out = np.zeros(len(x) + NFFT)
    norm = np.zeros(len(x) + NFFT)
    cleaned = spec * gain
    for i in range(len(cleaned)):
        s = i * HOP
        out[s:s + NFFT] += np.fft.irfft(cleaned[i], NFFT) * win
        norm[s:s + NFFT] += win ** 2
    return (out / np.maximum(norm, 1e-8))[:len(x)]


def _extract_islands(score, score_fast, t, sr=SR):
    """هستيريسيس + دمج فجوات + شق وديان + قص حواف نسبي (كقائم)."""
    hop_s = HOP / sr
    core, ext = score >= CORE_THR, score >= EXT_THR
    raw = [[a, b] for a, b in _runs(ext) if core[a:b + 1].any()]
    merged = []
    for a, b in raw:
        if merged and (a - merged[-1][1] - 1) * hop_s < 0.18:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    parts = []
    for a, b in merged:
        peak = float(np.percentile(score[a:b + 1], 95))
        split_thr = min(6.0, max(0.6, peak * 0.3))
        start = a
        for la, lb in _runs(score_fast[a:b + 1] < split_thr):
            if (lb - la + 1) * hop_s >= 0.22 and la > 10 \
                    and (b - a) - lb > 10:
                parts.append([start, a + la - 1])
                start = a + lb + 1
        parts.append([start, b])
    islands = []
    for a, b in parts:
        if b - a < 5:
            continue
        peak = float(np.percentile(score[a:b + 1], 95))
        edge_thr = max(EXT_THR, 0.35 * peak,
                       min(14.0, 0.55 * peak - 1.2))
        aa, bb = a, b
        while aa < b and score_fast[aa] < edge_thr:
            aa += 1
        while bb > a and score_fast[bb] < edge_thr:
            bb -= 1
        if bb - aa < 5:
            aa, bb = a, b
        islands.append({"i0": int(aa), "i1": int(bb),
                        "start": round(float(t[aa]), 3),
                        "end": round(float(t[bb] + hop_s), 3),
                        "peak_score_db": round(peak, 2)})
    return islands


def speech_islands_next(samples, sr=SR):
    """جزر المتكيف التالي مصنفة + دفقات + أعلام + meta.

    kind: normal/whisper/shout/laugh/cry؛ نَفَس/ضجيج متقطع/
    مشتبه خافت دفقات مراجعة محمية. meta فيه _score/_denoised
    للتحليل الداخلي فقط.
    """
    base = _basemod()
    v5 = base._v5mod()
    hard = v5._harder()
    x = np.asarray(samples, dtype=np.float64)
    if len(x) < int(0.2 * sr) or not np.any(x):
        return [], [], {"error": "صوت قصير/صامت جدًا",
                        "review_flags": [], "floor": None}
    est = estimate_floor_fast(x, sr)
    power, floor_psd, freqs, t = (est["power"], est["floor_psd"],
                                  est["freqs"], est["t"])
    ratios = _band_ratios(power, floor_psd, freqs, 13)
    ratios_fast = _band_ratios(power, floor_psd, freqs, 5)
    score, score_fast = _score(ratios), _score(ratios_fast)
    cand = _extract_islands(score, score_fast, t, sr)
    # شقّ التحام ضجيج متغير: داخل جزيرة طويلة، مقطع درجة شكله
    # (فائض نطاق فوق النمط المشترك لكل النطاقات) منخفض مستدام
    # = وقفة ضجيج صاعد لحمت الجزر، لا كلام. الهمس فوق مروحة
    # شكله عالٍ (احتكاك) فلا يُشقّ؛ الهمس العريض كالضجيج قد
    # يُشقّ لكنه يبقى مرشحًا مصنفًا/محميًا لا محذوفًا.
    common_f = np.median(np.stack([ratios_fast[k] for k in
                                   ("low", "mid", "high", "fric")]),
                         axis=0)
    shape_fast = np.maximum.reduce(
        [ratios_fast[k] - BAND_OFFSET[k] - common_f
         for k in BANDS])
    split_cand = []
    for isl in cand:
        a, b = isl["i0"], isl["i1"]
        if (b - a) * HOP / sr < 4.0:
            split_cand.append(isl)
            continue
        start = a
        for la, lb in _runs(shape_fast[a:b + 1] < 0.3):
            if (lb - la + 1) * HOP / sr >= 0.35 and la > 30 \
                    and (b - a) - lb > 30:
                split_cand.append({**isl, "i0": start,
                                   "i1": a + la - 1,
                                   "start": round(float(t[start]), 3),
                                   "end": round(float(
                                       t[a + la - 1] + HOP / sr), 3)})
                start = a + lb + 1
        split_cand.append({**isl, "i0": start, "i1": b,
                           "start": round(float(t[start]), 3),
                           "end": isl["end"]})
    cand = [z for z in split_cand if z["end"] - z["start"] >= 0.2]
    for isl in cand:      # ذروة كل جزء بعد الشق لا ذروة الملتحم
        isl["peak_score_db"] = round(float(np.percentile(
            score[isl["i0"]:isl["i1"] + 1], 95)), 2)
    denoised = _denoise(x, est)
    den_spec, _ = base._stft(denoised, sr)
    den_power = np.abs(den_spec) ** 2
    feats = hard._frame_features(denoised, sr)
    pitch = v5._pitch_track(denoised, sr)
    hop20 = feats["hop_s"]

    for isl in cand:
        a, b = isl["i0"], isl["i1"]
        isl["score_mean_db"] = round(float(np.mean(score[a:b + 1])), 2)
        for name in BANDS:
            isl[name + "_ratio_db"] = round(
                float(np.median(ratios[name][a:b + 1])), 2)
        seg = x[int(isl["start"] * sr):int(isl["end"] * sr)]
        isl["_rms"] = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        isl["clip_plateau90"] = round(float(v5._clip_plateau90(seg)), 4) \
            if len(seg) else 0.0
        i0, i1 = int(isl["start"] / hop20), int(isl["end"] / hop20)
        pseg = pitch[i0:i1]
        strong = pseg[pseg[:, 1] >= 0.35] if len(pseg) else pseg
        isl["f0_median"] = round(
            float(np.median(strong[:, 0])) if len(strong) else 0.0)
        isl["f0_strong_frac"] = round(
            float(len(strong) / max(len(pseg), 1)), 2)
        isl["per_median"] = round(float(np.median(
            feats["periodicity"][i0:i1])), 2) if i1 > i0 else 0.0
        isl["flat_median"] = round(float(np.median(
            feats["flatness"][i0:i1])), 4) if i1 > i0 else 0.0
        seg_db = feats["db"][i0:i1]
        isl["duty"] = round(float(np.mean(
            seg_db >= np.percentile(seg_db, 90) - 12)), 2) \
            if len(seg_db) else 1.0
        # تعديل مغلف (مقطعي للهمس/الضحك، مسطح للضجيج المستقر)
        isl["env_std_db"] = round(float(np.std(seg_db)), 2) \
            if len(seg_db) else 0.0
        # بصمة طيفية على المنظّفة: حصة الاحتكاك/المنخفض من
        # الطاقة (نسب الأرضية تخدع حين تختلف أطياف الضجيج)
        dseg = den_power[a:b + 1]
        tot = dseg[:, (freqs >= 100) & (freqs < 5200)].sum(axis=1)
        for nm, (lo, hi) in (("fric_frac", (3200, 5200)),
                             ("low_frac", (100, 900))):
            m = (freqs >= lo) & (freqs < hi)
            isl[nm] = round(float(np.median(
                dseg[:, m].sum(axis=1)
                / np.maximum(tot, 1e-12))), 3)
        win = int(0.6 / hop20)
        best_flat, best_i = 0.0, None
        for i in range(i0 + int(0.4 / hop20), max(i0, i1 - win)):
            fm = float(np.median(feats["flatness"][i:i + win]))
            if fm > best_flat:
                best_flat, best_i = fm, i
        isl["_flat_window_max"] = best_flat
        isl["flat_window_max"] = round(best_flat, 4)
        isl["_flat_window_at"] = (best_i * hop20
                                  if best_i is not None else None)

    loud_rms = [z["_rms"] for z in cand if z["peak_score_db"] >= 10]
    med_rms = float(np.median(loud_rms)) if loud_rms else 1e-9
    islands, bursts, review_flags = [], [], []

    def burst(isl, typ, note):
        bursts.append({
            "start": isl["start"], "end": isl["end"], "type": typ,
            "action": "propose_review", "auto_delete": False,
            "needs_human_approval": True,
            "protected_from_silence_cut": True,
            "peak_score_db": isl["peak_score_db"],
            "note": note})

    for isl in cand:
        dur = isl["end"] - isl["start"]
        rel_db = 20 * math.log10(max(isl["_rms"], 1e-12)
                                 / max(med_rms, 1e-12))
        isl["rms_db_rel_median"] = round(rel_db, 2)
        aperiodic = (isl["per_median"] <= 0.40
                     and isl["f0_strong_frac"] <= 0.35)
        # نَفَس: قصير لا دوري وطاقته تحت نطاق الاحتكاك (الهمس
        # يرفع الاحتكاك؛ النَفَس/الدفقة العريضة المنخفضة لا)
        breath_like = (dur < 1.30 and aperiodic
                       and isl["f0_strong_frac"] <= 0.20
                       and isl["fric_frac"] <= 0.03)
        # ضجيج متقطع في وقفة: طويل لا دوري منخفض النطاق مسطح
        noise_like = (dur >= 1.2 and aperiodic
                      and isl["low_frac"] >= 0.55
                      and isl["duty"] >= 0.85
                      and isl["env_std_db"] <= 3.5)
        # ضجيج مستقر خافت (وقفة ضجيج متقطع فوق أرضية هادئة):
        # مغلف مسطح وحصة احتكاك شبه صفر، عكس الهمس العريض
        stationary_noise = (isl["peak_score_db"] < 6.0
                            and isl["duty"] >= 0.92
                            and isl["env_std_db"] <= 2.2
                            and isl["fric_frac"] <= 0.02
                            and aperiodic)
        weak_low = (isl["peak_score_db"] < 6.0
                    and (dur < 0.65 or isl["score_mean_db"] < 0.55))
        if weak_low and isl["peak_score_db"] < 3.0 \
                and not breath_like:
            continue
        if breath_like:
            burst(isl, "breath_or_burst_review",
                  "نَفَس/دفقة قصيرة لا دورية تحت الاحتكاك: حماية "
                  "من قص الصمت ومراجعة، لا جزيرة كلام ولا قص")
            continue
        if noise_like or stationary_noise:
            burst(isl, "noise_burst_review",
                  "جزيرة طويلة لا دورية منخفضة النطاق مسطحة "
                  "المغلف: ضجيج متقطع محتمل، مراجعة لا كلام")
            continue
        if dur < 0.30 or weak_low:
            burst(isl, "breath_or_burst_review",
                  "دفقة قصيرة/خافتة: حماية ومراجعة لا جزيرة")
            continue
        if isl["f0_median"] >= 165 and isl["per_median"] >= 0.62 \
                and isl["flat_median"] <= 0.02 and dur >= 0.8:
            kind = "cry"
        elif isl["duty"] <= 0.62 and dur >= 0.8 \
                and isl["f0_median"] >= 140:
            kind = "laugh"
        elif isl["per_median"] <= 0.40 \
                and isl["flat_median"] >= 0.08:
            kind = "whisper"   # عريض لا دوري ولو علت ذروة احتكاكه
        elif isl["peak_score_db"] < 6.0 and isl["low_ratio_db"] < 6.0:
            kind = "whisper"
        elif rel_db >= 7.0 or isl["clip_plateau90"] >= 0.005:
            kind = "shout"
        else:
            kind = "normal"
        isl["kind"] = kind
        isl["source"] = "adaptive_next"
        isl["protected_from_silence_cut"] = kind in (
            "whisper", "laugh", "cry")
        if kind in ("laugh", "cry"):
            review_flags.append({
                "type": "nonverbal_review", "kind": kind,
                "start": isl["start"], "end": isl["end"],
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "source": "adaptive_next",
                "note": "حدث غير كلامي محتمل (%s) من جزر المتكيف "
                        "التالي: حماية ومراجعة، لا حذف آلي" % kind})
        if kind == "normal" and dur >= 1.2 \
                and isl["per_median"] >= 0.45 \
                and isl["f0_strong_frac"] >= 0.5 \
                and isl["_flat_window_max"] >= 0.028:
            review_flags.append({
                "type": "overlap_review",
                "start": round(float(isl["_flat_window_at"]), 3),
                "end": isl["end"],
                "flat_median_window": round(isl["_flat_window_max"], 4),
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "source": "adaptive_next",
                "note": "تسطّح طيفي عالٍ مستدام بعد إزالة ضجيج "
                        "بأرضية سريعة: تداخل صوتين محتمل، مراجعة "
                        "سماعية لا قص آلي"})
        islands.append(isl)
    # حماية همس أخفت من عتبة الجزيرة في فجوات بين جزر عالية:
    # ارتفاع مستدام للدرجة (وقفة حقيقية حول -1.3dB) = مشتبه
    loud = [z for z in islands if z["peak_score_db"] >= 10]
    if len(loud) >= 2:
        score31 = _smooth(score, 31)
        protected = sorted([(z["start"], z["end"]) for z in islands]
                           + [(z["start"], z["end"]) for z in bursts])
        gaps = [(protected[i][1], protected[i + 1][0])
                for i in range(len(protected) - 1)]
        for ga, gb in gaps:
            if gb - ga < 1.0:
                continue
            i0 = int((ga + 0.25) / (HOP / sr))
            i1 = int((gb - 0.25) / (HOP / sr))
            if i1 - i0 < 35:
                continue
            for ra, rb in _runs(score31[i0:i1] >= -0.3):
                if (rb - ra + 1) * HOP / sr >= 0.35:
                    bursts.append({
                        "start": round(float(t[i0 + ra]), 3),
                        "end": round(float(t[i0 + rb] + HOP / sr), 3),
                        "type": "suspect_quiet_review",
                        "action": "propose_review",
                        "auto_delete": False,
                        "needs_human_approval": True,
                        "protected_from_silence_cut": True,
                        "note": "ارتفاع مستدام فوق أرضية سريعة "
                                "التتبع في وقفة: همس خافت محتمل، "
                                "حماية من قص الصمت ومراجعة"})
        bursts.sort(key=lambda z: z["start"])
    # بلا مرجع عالٍ ومدى ضيق: الخافت مراجعة محمية لا جزيرة
    if islands and est["meta"]["dynamic_range_db"] < 8.0 and \
            max(z["peak_score_db"] for z in islands) < 6.0:
        for isl in islands:
            burst(isl, "low_confidence_review",
                  "مدى ديناميكي ضيق بلا مرجع عالٍ: همس أو تقلب "
                  "أرضية، مراجعة محمية لا جزيرة مؤكدة")
        islands = []
        bursts.sort(key=lambda z: z["start"])
    for isl in islands:
        for k in ("i0", "i1", "_rms", "_flat_window_max",
                  "_flat_window_at"):
            isl.pop(k, None)
    meta = {
        "method": "fast_floor_band_excess_fric_whisper",
        "floor": est["meta"], "islands": len(islands),
        "bursts": len(bursts),
        "kinds": {k: sum(1 for z in islands if z["kind"] == k)
                  for k in ("normal", "whisper", "shout", "laugh",
                            "cry")},
        "review_flags": review_flags,
        "auto_delete": False, "proposals_only": True,
        "_denoised": denoised, "_score": score, "_t": t,
    }
    return islands, bursts, meta


def _merge_flags(*flag_lists):
    out = []
    for flags in flag_lists:
        for f in flags or []:
            dup = any(g["type"] == f["type"]
                      and min(g["end"], f["end"])
                      - max(g["start"], f["start"]) > 0.3
                      for g in out)
            if not dup:
                out.append(dict(f))
    out.sort(key=lambda z: z["start"])
    return out


def select_vad_next(samples, sr=SR):
    """حالة صريحة: v5 / adaptive / review / no_speech.

    لا رجوع صامت لـv5 المنهار أبدًا. أعلام المتكيف التالي
    حاضرة في كل الحالات. اقتراحات فقط.
    """
    base = _basemod()
    v5 = base._v5mod()
    x = np.asarray(samples, dtype=np.float64)
    dur = max(len(x) / sr, 1e-9)
    isl5, bur5, meta5 = v5.speech_islands_v5(x, sr)
    isl_a, bur_a, meta_a = speech_islands_next(x, sr)
    cov5 = sum(z["end"] - z["start"] for z in isl5) / dur
    cov_a = sum(z["end"] - z["start"] for z in isl_a) / dur
    collapsed = cov5 >= 0.88
    # انهيار جزئي: نسبة وقت جزر v5 الواقع عند مستوى الأرضية
    score, t = meta_a.get("_score"), meta_a.get("_t")
    floor_frac = 0.0
    if score is not None and isl5:
        hop_s = HOP / sr
        tot = floor_t = 0.0
        for z in isl5:
            i0 = max(0, int(z["start"] / hop_s))
            i1 = min(len(score), int(z["end"] / hop_s))
            if i1 > i0:
                tot += (i1 - i0) * hop_s
                floor_t += float(np.mean(score[i0:i1] < 0.0)) \
                    * (i1 - i0) * hop_s
        floor_frac = floor_t / tot if tot else 0.0
    dyn = (meta_a.get("floor") or {}).get("dynamic_range_db", 0.0)
    suspect = [b for b in bur_a
               if b["type"] in ("suspect_quiet_review",
                                "low_confidence_review",
                                "breath_or_burst_review")]
    adaptive_ok = cov_a <= 0.85 and len(isl_a) >= 3
    # أعلام من جزر المتكيف التالي فقط (لا توريث أعلام v5 التي
    # تنهار/تخطئ تحت الضجيج)؛ تبقى حاضرة في كل الحالات
    flags = _merge_flags(meta_a.get("review_flags"))
    if not isl_a and not suspect and dyn < 8.0 \
            and (collapsed or not isl5):
        state, islands, bursts = "no_speech", [], bur_a
        warning = ("لا كلام مكتشف فوق أرضية الضجيج (جزر متكيفة "
                   "صفر، مدى ديناميكي ضيق): حالة no_speech "
                   "صريحة، لا جزر v5 منهارة ولا اقتراح قص")
        needs_review = False
    elif not collapsed and floor_frac < 0.25 and isl5:
        state, bursts = "v5", bur_a
        islands = [dict(z, source="v5") for z in isl5]
        # همس متكيف في فجوة v5: جزيرة محمية مضافة لا تُؤكل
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
        warning = ("v5 منهار/جزئي الانهيار تحت ضجيج: جزر "
                   "المتكيف التالي بأرضية سريعة التتبع")
        needs_review = False
    else:
        state, islands, bursts = "review", isl_a, bur_a
        warning = ("v5 غير موثوق والمتكيف غير معقول التغطية أو "
                   "قليل الجزر: حالة review صريحة، جزر متكيفة "
                   "كأفضل جهد وبلا اقتراحات قص دون مراجعة بشرية")
        needs_review = True
    return {
        "state": state, "mode": state,
        "islands": islands, "bursts": bursts,
        "review_flags": flags,
        "needs_review": needs_review, "warning": warning,
        "v5_islands": len(isl5), "v5_coverage": round(cov5, 3),
        "v5_collapsed": bool(collapsed),
        "v5_floor_level_frac": round(floor_frac, 3),
        "adaptive_islands": len(isl_a),
        "adaptive_coverage": round(cov_a, 3),
        "adaptive_plausible": bool(adaptive_ok),
        "floor": meta_a.get("floor"),
        "kinds": meta_a.get("kinds"),
        "auto_delete": False, "auto_apply": False,
        "needs_human_approval": True, "proposals_only": True,
    }


def propose_silence_cuts_next(samples, sr=SR, min_silence=0.9,
                              keep=0.25, sel=None):
    """قص صمت مقترح بحسب الحالة؛ review/no_speech = لا اقتراح."""
    sel = sel or select_vad_next(samples, sr)
    total = len(samples) / sr
    if sel["state"] in ("review", "no_speech"):
        return [], {**sel, "silence_proposals_blocked": sel["state"]}
    protected = sorted(
        [{"start": z["start"], "end": z["end"]}
         for z in sel["islands"]]
        + [{"start": z["start"], "end": z["end"]}
           for z in sel["bursts"]],
        key=lambda z: z["start"])
    bounds = []
    if protected:
        bounds.append((0.0, protected[0]["start"]))
        bounds += [(a["end"], b["start"])
                   for a, b in zip(protected, protected[1:])]
        bounds.append((protected[-1]["end"], total))
    else:
        bounds = [(0.0, total)]
    spans = []
    for a, b in bounds:
        if b - a >= min_silence:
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
                "note": "وقفة فوق أرضية سريعة التتبع بلا جزيرة/"
                        "نَفَس/همس مشتبه محمي: اعتماد صريح قبل "
                        "القص"})
    return spans, sel


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        base = _basemod()
        x, sr = base.read_wav(argv[1])
        sel = select_vad_next(x, sr)
        print(json.dumps(sel, ensure_ascii=False, indent=1))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _basemod()
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_next(x, sr)
        print(json.dumps({"state": sel["state"], "spans": spans,
                          "review_flags": sel["review_flags"]},
                         ensure_ascii=False, indent=1))
        return 0
    print("استعمال: اختيار <wav> | صمت <wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
