#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VAD متكيف مع أرضية ضجيج مستمرة — مسار أ (اقتراحات فقط).

المشكلة المقاسة (تدريب أقسى، بذرة 20271207): أرضية ضجيج عريضة
مستمرة (مروحة -21dB + همهمة -27 + درون -24) أسقطت جزر v5:
زائفة 23.188ث، محاذاة MAE ‏5.834ث، صمت v5 صفر اقتراحات.
السبب: عتبات v5 نسبة لأرضية dB عالمية (p10) وبصمة همس عريضة
(تسطّح عالٍ + طاقة فوق الأرضية بـ0.5dB) يطابقها الضجيج نفسه،
فتلتحم الجزر عبر الوقفات.

الحل هنا — قياس نسبة الإشارة إلى الأرضية طيفيًا لا طاقة مطلقة:
1) تقدير أرضية ضجيج متدحرج لكل خانة تردد: نافذة 24ث بخطوة 4ث،
   أخفت 15% إطارات (بقدرة 100-5000Hz) داخل النافذة = إطارات
   وقفة غالبًا، ومتوسط PSD لها أرضية غير منحازة تقريبًا،
   واستيفاء لوغاريتمي بين مراكز النوافذ (يتتبع انجراف الأرضية).
2) درجة VAD = أعلى فائض قدرة فوق الأرضية في ثلاث نطاقات
   (منخفض 100-900 بهامش -3dB لأن تقلب المروحة/الدرون فيه أعلى،
   متوسط 900-2500 وعالٍ 2500-5000 بهامش -1dB)، ممهّدة 0.13ث.
   الهمس -33dB يظهر في المتوسط/العالي (+1.6..+2.7dB فوق
   الأرضية مقاسًا) رغم أنه تحت المروحة في المنخفض، والوقفة
   حول -1.5dB، والكلام العادي +18..+20dB.
3) هستيريسيس (نواة >=0.7، امتداد >=0.2)، دمج فجوات <0.18ث،
   شقّ وديان (درجة قصيرة التمهيد تحت 30% من ذروة الجزيرة
   >=0.22ث = وقفة بين جملتين لحمها الصدى)، وقصّ حواف بعتبة
   نسبية: خفيفة للجزر خافتة الذروة (حماية بداية/نهاية الهمس)
   وأشد للعالية (رفض ذيل الصدى).
4) إزالة ضجيج طيفية (كسب وينر من نفس الأرضية) لإشارة التحليل
   فقط: تصنيف ضحك/بكاء بقواعد v5 نفسها على المنظّفة، وعلم
   تداخل بتسطّح نافذة، وتدفق طيفي لحدود كلمات المحاذاة.
   لا تخرج المنظّفة كصوت نشر ولا تُطبَّق على الأصل.
5) حماية: نَفَس قصير عريض (متوسط-منخفض >8dB ومدة <1.05ث)
   دفقة مراجعة لا جزيرة كلام؛ همس/ضحك/بكاء/نَفَس محمية من
   قص الصمت المقترح؛ صراخ مقصوص يُصنَّف بهضبة القص/المستوى.
   كل النواتج اقتراحات: auto_delete/auto_apply = False دائمًا.

حدود معلنة: كلام متصل بلا وقفات داخل نافذة 24ث يلوّث الأرضية
(تحذير في meta عند ضيق المدى الديناميكي)؛ همس أخفت من أن يرفع
المتوسط/العالي فوق الأرضية بـ~1dB لا يُلتقط؛ التصنيف هيورستك
على مركّب فورمانت لا راوٍ بشري موسوم. لا يُفرض افتراضيًا قبل
بوابة تعميم محتجزة جديدة وقرار المنسق.
"""
import importlib.util
import json
import math
import os
import sys
import wave

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
NFFT, HOP = 512, 160                    # 32ms نافذة، 10ms خطوة
BANDS = {"low": (100, 900), "mid": (900, 2500), "high": (2500, 5000)}
BAND_OFFSET = {"low": 3.0, "mid": 1.0, "high": 1.0}
CORE_THR, EXT_THR = 0.7, 0.2


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_v5 = None


def _v5mod():
    global _v5
    if _v5 is None:
        _v5 = _load("vad_adaptive_v5", "تدريب-ديناميكية-أوسع.py")
    return _v5


def _smooth(a, k):
    if k <= 1 or len(a) == 0:
        return a.astype(np.float64)
    ker = np.ones(k) / k
    return np.convolve(np.pad(a, k // 2, mode="edge"), ker,
                       mode="valid")[:len(a)]


def _stft(x, sr=SR):
    """(spec[frame,bin], freqs) بنافذة هانينغ؛ يبطّن القصير."""
    x = np.asarray(x, dtype=np.float64)
    if len(x) < NFFT:
        x = np.pad(x, (0, NFFT - len(x)))
    win = np.hanning(NFFT)
    frames = np.lib.stride_tricks.sliding_window_view(x, NFFT)[::HOP]
    spec = np.fft.rfft(frames * win[None, :], axis=1)
    return spec, np.fft.rfftfreq(NFFT, 1.0 / sr)


def estimate_noise_floor(samples, sr=SR, window_s=24.0, step_s=4.0,
                         low_frac=0.15):
    """أرضية PSD متدحرجة (frames x bins) + meta ثقة.

    أخفت low_frac من الإطارات داخل كل نافذة: إن وُجدت وقفات
    فهي إطارات ضجيج فقط ومتوسطها تقدير غير منحاز؛ وإن كان
    الكلام متصلًا بلا وقفة تلوّثت الأرضية — يُكشف ذلك بضيق
    المدى بين قدرة p90 والأرضية ويُعلن تحذيرًا لا يُخفى.
    """
    x = np.asarray(samples, dtype=np.float64)
    spec, freqs = _stft(x, sr)
    power = np.abs(spec) ** 2
    nf = len(power)
    t = np.arange(nf) * HOP / sr
    dur = len(x) / sr
    band = (freqs >= 100) & (freqs < 5000)
    bp = power[:, band].sum(axis=1)
    if dur > window_s:
        starts = np.arange(0.0, dur - window_s + 0.1, step_s)
    else:
        starts = np.array([0.0])
    centers, floors = [], []
    for a in starts:
        sel_win = (t >= a) & (t < a + window_s)
        if sel_win.sum() < 50:
            sel_win = np.ones(nf, bool)
        thr = np.percentile(bp[sel_win], low_frac * 100)
        sel = np.where(sel_win & (bp <= thr))[0]
        if len(sel) == 0:
            sel = np.argsort(bp[sel_win])[:max(1, int(sel_win.sum()
                                                       * low_frac))]
            sel = np.where(sel_win)[0][sel]
        centers.append(float(t[sel].mean()))
        floors.append(power[sel].mean(axis=0))
    centers = np.array(centers)
    floors = np.maximum(np.array(floors), 1e-12)
    if len(centers) == 1:
        floor_psd = np.repeat(floors, nf, axis=0)
    else:
        logf = np.log(floors)
        floor_psd = np.exp(np.array(
            [np.interp(t, centers, logf[:, j])
             for j in range(power.shape[1])]).T)
    floor_bp = floor_psd[:, band].sum(axis=1)
    dyn_db = float(10 * np.log10(
        (np.percentile(bp, 90) + 1e-12)
        / (np.median(floor_bp) + 1e-12)))
    warnings = []
    if dyn_db < 8.0:
        warnings.append(
            "مدى ديناميكي ضيق (%.1fdB): أرضية قد تكون ملوثة "
            "بكلام متصل بلا وقفات أو لا كلام أصلًا — ثقة أقل" % dyn_db)
    meta = {
        "method": "rolling_lowest_frames_psd",
        "window_s": window_s, "step_s": step_s, "low_frac": low_frac,
        "windows": int(len(centers)),
        "floor_broadband_db_median": round(
            float(10 * np.log10(np.median(floor_bp) + 1e-12)), 2),
        "dynamic_range_db": round(dyn_db, 2),
        "warnings": warnings,
    }
    return {"spec": spec, "power": power, "freqs": freqs, "t": t,
            "floor_psd": floor_psd, "meta": meta}


def _band_ratios(power, floor_psd, freqs, smooth_frames):
    ratios = {}
    for name, (lo, hi) in BANDS.items():
        m = (freqs >= lo) & (freqs < hi)
        ratios[name] = 10 * np.log10(
            _smooth(power[:, m].sum(axis=1), smooth_frames)
            / np.maximum(_smooth(floor_psd[:, m].sum(axis=1),
                                 smooth_frames), 1e-12))
    return ratios


def _score(ratios):
    return np.maximum(
        np.maximum(ratios["low"] - BAND_OFFSET["low"],
                   ratios["mid"] - BAND_OFFSET["mid"]),
        ratios["high"] - BAND_OFFSET["high"])


def denoise_adaptive(samples, sr=SR, alpha=1.3, gain_floor=0.08,
                     _est=None):
    """إزالة ضجيج طيفية من الأرضية المتدحرجة — لتحليل فقط.

    كسب وينر sqrt(max(P-alpha*N,0)/P) بأرضية gain_floor وتمهيد
    زمني؛ الهمس في خانات يتفوق فيها على الأرضية يبقى، والمروحة
    المستقرة تُكبت. لا تُستخدم كصوت نهائي/نشر.
    """
    x = np.asarray(samples, dtype=np.float64)
    est = _est or estimate_noise_floor(x, sr)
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
    y = (out / np.maximum(norm, 1e-8))[:len(x)]
    meta = {"method": "wiener_gain_from_rolling_floor_analysis_only",
            "alpha": alpha, "gain_floor": gain_floor,
            "floor": est["meta"]}
    return y, meta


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


def _extract_islands(score, score_fast, t, sr=SR):
    """هستيريسيس + دمج فجوات قصيرة + شقّ وديان + قصّ حواف نسبي."""
    hop_s = HOP / sr
    core, ext = score >= CORE_THR, score >= EXT_THR
    raw_runs = [[a, b] for a, b in _runs(ext) if core[a:b + 1].any()]
    merged = []
    for a, b in raw_runs:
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
        # عتبة حافة: 0.35*peak للخافت (حماية همس) وتشتد للعالي
        # (رفض ذيل صدى) بصيغة متصلة عند peak=6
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


def speech_islands_adaptive(samples, sr=SR):
    """جزر مصنفة + دفقات مراجعة + meta (فيه _denoised للتحليل).

    kind: normal/whisper/shout/laugh/cry؛ النَفَس العريض القصير
    والقصير المعزول دفقات في bursts لا جزر. أعلام تداخل في
    meta['review_flags']. اقتراحات فقط، لا حذف آلي.
    """
    x = np.asarray(samples, dtype=np.float64)
    if len(x) < int(0.2 * sr) or not np.any(x):
        return [], [], {"error": "صوت قصير/صامت جدًا",
                        "review_flags": []}
    est = estimate_noise_floor(x, sr)
    power, floor_psd, freqs, t = (est["power"], est["floor_psd"],
                                  est["freqs"], est["t"])
    ratios = _band_ratios(power, floor_psd, freqs, 13)
    ratios_fast = _band_ratios(power, floor_psd, freqs, 5)
    score, score_fast = _score(ratios), _score(ratios_fast)
    cand = _extract_islands(score, score_fast, t, sr)
    denoised, den_meta = denoise_adaptive(x, sr, _est=est)
    v5 = _v5mod()
    hard = v5._harder()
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
        isl["per_median"] = round(float(np.median(
            feats["periodicity"][i0:i1])), 2) if i1 > i0 else 0.0
        isl["flat_median"] = round(float(np.median(
            feats["flatness"][i0:i1])), 4) if i1 > i0 else 0.0
        seg_db = feats["db"][i0:i1]
        isl["duty"] = round(float(np.mean(
            seg_db >= np.percentile(seg_db, 90) - 12)), 2) \
            if len(seg_db) else 1.0
        # أقصى تسطّح نافذة 0.6ث بعد 0.4ث من البداية (علم تداخل)
        win = int(0.6 / hop20)
        best_flat, best_i = 0.0, None
        for i in range(i0 + int(0.4 / hop20), max(i0, i1 - win)):
            fm = float(np.median(feats["flatness"][i:i + win]))
            if fm > best_flat:
                best_flat, best_i = fm, i
        isl["_flat_window_max"] = best_flat
        isl["_flat_window_at"] = (best_i * hop20
                                  if best_i is not None else None)

    loud_rms = [z["_rms"] for z in cand if z["peak_score_db"] >= 10]
    med_rms = float(np.median(loud_rms)) if loud_rms else 1e-9
    islands, bursts, review_flags = [], [], []
    for isl in cand:
        dur = isl["end"] - isl["start"]
        rel_db = 20 * math.log10(max(isl["_rms"], 1e-12)
                                 / max(med_rms, 1e-12))
        isl["rms_db_rel_median"] = round(rel_db, 2)
        breath_like = (dur < 1.05
                       and isl["mid_ratio_db"] - isl["low_ratio_db"] > 8.0
                       and isl["low_ratio_db"] < 6.0)
        # تقلب ضجيج مستقر يصنع جزرًا خافتة قصيرة (ذروة <~1.6dB
        # مقاسًا على ضجيج وحده)؛ همس حقيقي مستدام أطول وأعلى
        # متوسطًا. الخافت القصير/الضعيف لا جزيرة: دفقة إن علت
        # ذروته وإلا يُهمل كتقلب أرضية.
        weak_low = (isl["peak_score_db"] < 6.0
                    and (dur < 0.65 or isl["score_mean_db"] < 0.55))
        if weak_low and isl["peak_score_db"] < 3.0 and not breath_like:
            continue
        if breath_like or dur < 0.30 or weak_low:
            bursts.append({
                "start": isl["start"], "end": isl["end"],
                "type": "breath_or_burst_review",
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "protected_from_silence_cut": True,
                "low_ratio_db": isl["low_ratio_db"],
                "mid_ratio_db": isl["mid_ratio_db"],
                "note": "نَفَس/دفقة عريضة قصيرة محتملة: حماية من "
                        "قص الصمت ومراجعة، لا جزيرة كلام ولا قص"})
            continue
        if isl["f0_median"] >= 165 and isl["per_median"] >= 0.62 \
                and isl["flat_median"] <= 0.012 and dur >= 0.8:
            kind = "cry"
        elif isl["duty"] <= 0.62 and dur >= 0.8 \
                and isl["f0_median"] >= 140:
            kind = "laugh"
        elif isl["peak_score_db"] < 6.0 and isl["low_ratio_db"] < 6.0:
            kind = "whisper"
        elif rel_db >= 7.0 or isl["clip_plateau90"] >= 0.005:
            kind = "shout"
        else:
            kind = "normal"
        isl["kind"] = kind
        isl["protected_from_silence_cut"] = kind in (
            "whisper", "laugh", "cry")
        if kind in ("laugh", "cry"):
            review_flags.append({
                "type": "nonverbal_review", "kind": kind,
                "start": isl["start"], "end": isl["end"],
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "note": "حدث غير كلامي محتمل (%s): حماية ومراجعة، "
                        "لا حذف آلي" % kind})
        # تداخل: تسطّح نافذة على المنظّفة؛ كلام مفرد مقاس
        # <=0.038 ومتداخل 0.062 في بذرة التدريب الأقسى
        if kind == "normal" and dur >= 1.2 \
                and isl["_flat_window_max"] >= 0.045:
            review_flags.append({
                "type": "overlap_review",
                "start": round(float(isl["_flat_window_at"]), 3),
                "end": isl["end"],
                "flat_median_window": round(isl["_flat_window_max"], 4),
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "note": "تسطّح طيفي عالٍ مستدام بعد إزالة الضجيج: "
                        "تداخل صوتين محتمل، ثقة محاذاة أقل "
                        "ومراجعة سماعية، لا قص آلي"})
        islands.append(isl)
    # حماية همس أخفت من عتبة الجزيرة: ارتفاع مستدام للدرجة في
    # فجوة بين جزر عالية (وقفة حقيقية مقاسة حول -1.3dB، وهمس
    # فائت جزئيًا/كليًا يرفع نافذة 0.8ث فوق -0.4) يُعلَّم دفقة
    # مراجعة محمية فلا يأكله قص صمت مقترح، دون ادعاء جزيرة.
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
            for ra, rb in _runs(score31[i0:i1] >= 0.0):
                if (rb - ra + 1) * HOP / sr >= 0.35:
                    bursts.append({
                        "start": round(float(t[i0 + ra]), 3),
                        "end": round(float(t[i0 + rb] + HOP / sr), 3),
                        "type": "suspect_quiet_review",
                        "action": "propose_review",
                        "auto_delete": False,
                        "needs_human_approval": True,
                        "protected_from_silence_cut": True,
                        "note": "ارتفاع مستدام فوق أرضية الضجيج في "
                                "وقفة: همس خافت محتمل، حماية من "
                                "قص الصمت ومراجعة سماعية"})
        bursts.sort(key=lambda z: z["start"])
    # بلا جزيرة عالية ومدى ديناميكي ضيق لا يمكن تمييز همس من
    # تقلب أرضية مستقرة: تُخفَّض الجزر الخافتة لمراجعة محمية
    # بدل ادعاء كلام (ضجيج وحده لا ينتج جزرًا).
    if islands and est["meta"]["dynamic_range_db"] < 8.0 and \
            max(z["peak_score_db"] for z in islands) < 6.0:
        for isl in islands:
            bursts.append({
                "start": isl["start"], "end": isl["end"],
                "type": "low_confidence_review",
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "protected_from_silence_cut": True,
                "note": "مدى ديناميكي ضيق بلا مرجع عالٍ: همس أو "
                        "تقلب أرضية، مراجعة محمية لا جزيرة مؤكدة"})
        islands = []
        bursts.sort(key=lambda z: z["start"])
    for isl in islands:
        for k in ("i0", "i1", "_rms", "_flat_window_max",
                  "_flat_window_at"):
            isl.pop(k, None)
    meta = {
        "method": "rolling_floor_band_excess_hysteresis_valley_split",
        "floor": est["meta"], "denoise": den_meta["method"],
        "islands": len(islands), "bursts": len(bursts),
        "kinds": {k: sum(1 for z in islands if z["kind"] == k)
                  for k in ("normal", "whisper", "shout", "laugh",
                            "cry")},
        "review_flags": review_flags,
        "auto_delete": False, "proposals_only": True,
        "_denoised": denoised,
    }
    return islands, bursts, meta


def propose_silence_cuts_adaptive(samples, sr=SR, min_silence=0.9,
                                  keep=0.25):
    """قص صمت مقترح بين كل المحميات (جزر + نَفَس/دفقات).

    النَفَس داخل وقفة طويلة يشقّ الاقتراح حوله فلا يُؤكل،
    والهمس/الضحك/البكاء جزر محمية أصلًا. اقتراح فقط باعتماد.
    """
    islands, bursts, meta = speech_islands_adaptive(samples, sr)
    meta = {k: v for k, v in meta.items() if k != "_denoised"}
    total = len(samples) / sr
    protected = sorted(
        [{"start": z["start"], "end": z["end"]} for z in islands]
        + [{"start": z["start"], "end": z["end"]} for z in bursts],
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
                "note": "وقفة فوق أرضية ضجيج مقدّرة متدحرجًا، "
                        "بلا جزيرة/نَفَس محمي داخلها: اعتماد "
                        "صريح قبل القص"})
    return spans, {**meta, "islands_list": islands,
                   "bursts_list": bursts}


def align_adaptive(script_text, samples, sr=SR):
    """محاذاة كلمات بجزر متكيفة + إسناد DP القائم + تدفق منظّفة.

    ضحك/بكاء دفقات تخطٍّ رخيص في DP (لا تسرق جملة)، همس جزيرة
    مسندة، نَفَس دفقة. بلا نموذج فونيمي.
    """
    v5 = _v5mod()
    hard = v5._harder()
    sentences = [ln.strip() for ln in str(script_text).splitlines()
                 if ln.strip()] or [str(script_text)]
    islands, bursts, meta = speech_islands_adaptive(samples, sr)
    denoised = meta.pop("_denoised", np.asarray(samples, float))
    speech_isl = [z for z in islands
                  if z["kind"] not in ("laugh", "cry")]
    nonverbal = [{"start": z["start"], "end": z["end"]}
                 for z in islands if z["kind"] in ("laugh", "cry")]
    chunks = hard._assign_sentences(sentences, speech_isl,
                                    bursts + nonverbal)
    if not chunks:
        return [], {"method": "failed_no_islands", "vad": meta}
    flux, hop_s = hard._spectral_flux(denoised, sr)
    words, per_sent = [], []
    for chunk in chunks:
        toks = []
        for si in chunk["sentences"]:
            toks += [(si, w) for w in sentences[si].split()]
        edges = v5._word_bounds_v5([w for _si, w in toks],
                                   chunk["start"], chunk["end"],
                                   flux, hop_s)
        for idx, (si, w) in enumerate(toks):
            words.append({"word": w, "start": round(edges[idx], 3),
                          "end": round(edges[idx + 1], 3), "sent": si,
                          "confidence": 0.8,
                          "source": "island_adaptive_floor_flux"})
        per_sent += [{"sent": si,
                      "window": [chunk["start"], chunk["end"]]}
                     for si in chunk["sentences"]]
    words.sort(key=lambda w: w["start"])
    for a_w, b_w in zip(words, words[1:]):
        if b_w["start"] - a_w["end"] < 0.02 \
                and a_w["end"] - a_w["start"] > 0.12:
            a_w["end"] = round(b_w["start"] - 0.02, 3)
    return words, {"method": "adaptive_floor_islands_denoised_flux",
                   "vad": meta, "islands": islands, "bursts": bursts,
                   "chunks": chunks, "per_sentence": per_sent,
                   "note": "بلا نموذج فونيمي؛ ضحك/بكاء/نَفَس لا "
                           "تسرق جملة"}


def select_vad_mode(samples, sr=SR):
    """اختيار v5 أو المتكيف: المتكيف إنقاذ عند انهيار v5 فقط.

    انهيار v5 مقاس بتغطية جزر >=0.88 من المدة (أقسى: 0.98،
    جزر ملتحمة عبر الوقفات) بينما المتكيف يعطي جزرًا معقولة
    (تغطية <=0.85 و>=6 جزر). على موسيقى/خام أخف v5 أفضل
    مقاسًا (زائفة 0.28-0.38 مقابل 2.6-3.3 للمتكيف على خطتي
    v5 الأوسع) فيبقى هو الافتراضي؛ لا فرض للمتكيف عمومًا.
    """
    x = np.asarray(samples, dtype=np.float64)
    dur = max(len(x) / sr, 1e-9)
    v5 = _v5mod()
    isl5, _b5, _m5 = v5.speech_islands_v5(x, sr)
    isl_a, _ba, meta_a = speech_islands_adaptive(x, sr)
    cov5 = sum(z["end"] - z["start"] for z in isl5) / dur
    cov_a = sum(z["end"] - z["start"] for z in isl_a) / dur
    collapsed = cov5 >= 0.88
    adaptive_ok = cov_a <= 0.85 and len(isl_a) >= 6
    mode = "adaptive" if (collapsed and adaptive_ok) else "v5"
    return {"mode": mode, "v5_islands": len(isl5),
            "v5_coverage": round(cov5, 3),
            "adaptive_islands": len(isl_a),
            "adaptive_coverage": round(cov_a, 3),
            "v5_collapsed": bool(collapsed),
            "adaptive_plausible": bool(adaptive_ok),
            "floor": meta_a.get("floor"),
            "note": "متكيف فقط عند انهيار v5 تحت ضجيج مستمر؛ "
                    "غير ذلك v5 القائم"}


def align_selected(script_text, samples, sr=SR):
    """محاذاة بالوضع المختار (v5 افتراضي، متكيف عند الانهيار)."""
    sel = select_vad_mode(samples, sr)
    if sel["mode"] == "adaptive":
        words, meta = align_adaptive(script_text, samples, sr)
    else:
        words, meta = _v5mod().align_wider(script_text, samples, sr)
        meta = {k: v for k, v in meta.items() if k != "_clean"}
    return words, {**meta, "vad_selection": sel}


def propose_silence_cuts_selected(samples, sr=SR, min_silence=0.9,
                                  keep=0.25):
    """قص صمت مقترح بالوضع المختار؛ اقتراح فقط دائمًا."""
    sel = select_vad_mode(samples, sr)
    if sel["mode"] == "adaptive":
        spans, meta = propose_silence_cuts_adaptive(
            samples, sr, min_silence, keep)
    else:
        spans, meta = _v5mod().propose_silence_cuts_v5(
            samples, sr, min_silence, keep)
        meta = {k: v for k, v in meta.items() if k != "_clean"}
    return spans, {**meta, "vad_selection": sel}


# ------------------------------------------------------------------
# قراءة/كتابة WAV بسيطة للواجهة (16-bit، إعادة عيّنة خطية لـ16k)
# ------------------------------------------------------------------
def read_wav(path):
    with wave.open(path, "rb") as wf:
        sr, nch, sw, n = (wf.getframerate(), wf.getnchannels(),
                          wf.getsampwidth(), wf.getnframes())
        raw = wf.readframes(n)
    if sw != 2:
        raise ValueError("يدعم WAV ‏16-bit فقط، العرض=%d" % sw)
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if nch > 1:
        x = x.reshape(-1, nch).mean(axis=1)
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR,
                      np.arange(len(x)), x)
        sr = SR
    return x, sr


def write_wav(path, samples, sr=SR):
    x = np.clip(np.asarray(samples, float), -1.0, 1.0)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((x * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------
# اختبارات ذاتية مركبة (بلا بيانات التدريب الأقسى)
# ------------------------------------------------------------------
def _band_noise(n, rng, lo, hi, sr=SR):
    white = rng.normal(0, 1, n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    shape = np.exp(-0.5 * (np.log(np.maximum(freqs, 20.0) / 1200.0)
                           / 0.85) ** 2)
    shape[(freqs < lo) | (freqs > hi)] *= 0.15
    x = np.fft.irfft(spec * shape, n)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def _tone_speech(n, rng, sr=SR, f0=115.0):
    t = np.arange(n) / sr
    env = 0.35 + 0.65 * np.abs(np.sin(2 * np.pi * 2.2 * t)) ** 0.7
    y = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 25))
    return y * env / (np.sqrt(np.mean((y * env) ** 2)) + 1e-12)


def run_tests():
    checks = []

    def check(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)})

    rng = np.random.default_rng(20271220)
    # 1) ضجيج مستمر وحده: لا جزر كلام
    noise = _band_noise(20 * SR, rng, 120, 900) * 0.09
    isl, bur, meta = speech_islands_adaptive(noise)
    check("noise_only_no_islands", len(isl) == 0,
          "islands=%d" % len(isl))
    # 2) كلام عادي + همس عريض خافت + نَفَس تحت مروحة مستمرة
    dur = 30.0
    x = _band_noise(int(dur * SR), rng, 120, 900) * 10 ** (-21 / 20)
    ref = 1.0
    speech = _tone_speech(int(3 * SR), rng) * ref
    x[int(2 * SR):int(5 * SR)] += speech
    # همس: ضجيج عريض م modulated مقطعيًا عند -33dB من مرجع الكلام
    seg = _band_noise(int(2 * SR), rng, 400, 4200)
    t = np.arange(len(seg)) / SR
    env = 0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 1.8 * t)) ** 0.8
    whisper = seg * env
    whisper *= ref * 10 ** (-33 / 20) / np.sqrt(np.mean(whisper ** 2))
    x[int(10 * SR):int(12 * SR)] += whisper
    breath = _band_noise(int(0.55 * SR), rng, 500, 3000) \
        * ref * 10 ** (-14 / 20)
    x[int(16 * SR):int(16.55 * SR)] += breath
    speech2 = _tone_speech(int(3 * SR), rng, f0=105.0) * ref
    x[int(22 * SR):int(25 * SR)] += speech2
    x = x / max(np.abs(x).max(), 1e-9) * 0.9
    isl, bur, meta = speech_islands_adaptive(x)

    def cov(a, b):
        return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
                   for z in isl) / (b - a)
    check("normal_speech_found", cov(2, 5) > 0.85 and cov(22, 25) > 0.85,
          "cov=%.2f/%.2f" % (cov(2, 5), cov(22, 25)))
    check("whisper_minus33_found", cov(10, 12) > 0.6,
          "cov=%.2f kinds=%s" % (cov(10, 12),
                                 [z["kind"] for z in isl]))
    check("breath_is_burst_not_island",
          cov(16, 16.55) < 0.2 and any(
              z["start"] < 16.55 and z["end"] > 16 for z in bur),
          "bursts=%s" % [(z["start"], z["end"]) for z in bur])
    false_s = sum(max(0.0, (z["end"] - z["start"]) - sum(
        max(0.0, min(z["end"], b) - max(z["start"], a))
        for a, b in [(2, 5), (10, 12), (22, 25)])) for z in isl)
    check("false_islands_small", false_s < 1.5, "false=%.2fs" % false_s)
    spans, smeta = propose_silence_cuts_adaptive(x)
    eaten = sum(max(0.0, min(p["proposed_cut"]["end"], b)
                    - max(p["proposed_cut"]["start"], a))
                for p in spans for a, b in [(2, 5), (10, 12), (22, 25)])
    breath_eaten = sum(max(0.0, min(p["proposed_cut"]["end"], 16.55)
                           - max(p["proposed_cut"]["start"], 16.0))
                       for p in spans)
    check("silence_proposals_no_eat",
          len(spans) >= 2 and eaten == 0 and breath_eaten == 0,
          "spans=%d eaten=%.3f breath=%.3f"
          % (len(spans), eaten, breath_eaten))
    check("proposals_only",
          all(not p["auto_delete"] and not p["auto_apply"]
              and p["needs_human_approval"] for p in spans)
          and meta["auto_delete"] is False)
    # 3) أرضية منجرفة صعودًا 12dB: الكلام الأخير ما يزال يُوجد
    drift = _band_noise(int(dur * SR), rng, 120, 900) \
        * np.linspace(10 ** (-27 / 20), 10 ** (-15 / 20), int(dur * SR))
    y = drift.copy()
    y[int(3 * SR):int(6 * SR)] += _tone_speech(int(3 * SR), rng)
    y[int(24 * SR):int(27 * SR)] += _tone_speech(int(3 * SR), rng,
                                                 f0=108.0)
    y = y / max(np.abs(y).max(), 1e-9) * 0.9
    isl2, _b2, _m2 = speech_islands_adaptive(y)

    def cov2(a, b):
        return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
                   for z in isl2) / (b - a)
    check("drifting_floor_tracked", cov2(3, 6) > 0.8 and cov2(24, 27) > 0.8,
          "cov=%.2f/%.2f" % (cov2(3, 6), cov2(24, 27)))
    # 4) صراخ مقصوص يُصنَّف shout ولا ينهار
    z = _band_noise(int(20 * SR), rng, 120, 900) * 10 ** (-21 / 20)
    z[int(2 * SR):int(5 * SR)] += _tone_speech(int(3 * SR), rng) * 0.5
    shout = np.clip(_tone_speech(int(2 * SR), rng) * 0.5
                    * 10 ** (16 / 20), -0.98, 0.98)
    z[int(10 * SR):int(12 * SR)] += shout
    z[int(16 * SR):int(19 * SR)] += _tone_speech(int(3 * SR), rng) * 0.5
    isl3, _b3, _m3 = speech_islands_adaptive(z)
    check("clipped_shout_classified",
          any(q["kind"] == "shout" and q["start"] < 12
              and q["end"] > 10 for q in isl3),
          "kinds=%s" % [(q["start"], q["kind"]) for q in isl3])
    # 5) محاذاة جملتين تحت ضجيج: بدايات قريبة
    words, ameta = align_adaptive("قال الحارس افتح الباب\n"
                                  "لا تفتح الباب الحين", x)
    check("align_two_sentences",
          len(words) == 8 and abs(words[0]["start"] - 2) < 0.6,
          "words=%d first=%s" % (len(words),
                                 words[0]["start"] if words else None))
    # 6) قصير/صامت لا ينهار
    isl4, bur4, meta4 = speech_islands_adaptive(np.zeros(100))
    check("short_silent_safe", isl4 == [] and "error" in meta4)
    # 7) إزالة ضجيج تخفض طاقة الوقفة ولا تمحو الكلام
    den, _dm = denoise_adaptive(x)
    pause_before = np.sqrt(np.mean(x[int(6 * SR):int(9 * SR)] ** 2))
    pause_after = np.sqrt(np.mean(den[int(6 * SR):int(9 * SR)] ** 2))
    speech_after = np.sqrt(np.mean(den[int(2.5 * SR):int(4.5 * SR)] ** 2))
    speech_before = np.sqrt(np.mean(x[int(2.5 * SR):int(4.5 * SR)] ** 2))
    check("denoise_pause_down_speech_kept",
          pause_after < 0.5 * pause_before
          and speech_after > 0.6 * speech_before,
          "pause %.3f->%.3f speech %.3f->%.3f"
          % (pause_before, pause_after, speech_before, speech_after))
    passed = sum(1 for c in checks if c["pass"])
    return {"passed": passed, "total": len(checks), "checks": checks}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "tests"):
        res = run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["passed"] == res["total"] else 1
    cmd = argv[0]
    if cmd in ("جزر", "islands") and len(argv) >= 2:
        x, sr = read_wav(argv[1])
        isl, bur, meta = speech_islands_adaptive(x, sr)
        meta = {k: v for k, v in meta.items() if k != "_denoised"}
        print(json.dumps({"islands": isl, "bursts": bur, "meta": meta},
                         ensure_ascii=False, indent=1))
        return 0
    if cmd in ("صمت", "silence") and len(argv) >= 2:
        x, sr = read_wav(argv[1])
        spans, meta = propose_silence_cuts_adaptive(x, sr)
        print(json.dumps({"proposals": spans, "meta": meta},
                         ensure_ascii=False, indent=1))
        return 0
    if cmd in ("تنظيف-تحليل", "denoise") and len(argv) >= 3:
        x, sr = read_wav(argv[1])
        y, meta = denoise_adaptive(x, sr)
        write_wav(argv[2], y, sr)
        print(json.dumps(meta, ensure_ascii=False, indent=1))
        return 0
    if cmd in ("اختيار", "select") and len(argv) >= 2:
        x, sr = read_wav(argv[1])
        print(json.dumps(select_vad_mode(x, sr),
                         ensure_ascii=False, indent=1))
        return 0
    print("استعمال: اختبار | اختيار <wav> | جزر <wav> | صمت <wav> | "
          "تنظيف-تحليل <wav> <out.wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
