#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح ذروة ضجيج لاحق — فوق مرشح ذروة ضجيج وهمس، اقتراحات فقط.

يصلح تحديدًا فشلَي بوابة السابق المكشوفة (22/25):
1) أكل الكلي 0.460ث: همس -36 تحت أبيض متوسط -22 خارج الذروة
   (أرضية احتكاك -30dB) أكله قص ثمن الحماية الموروث. الإصلاح
   حرس أكل همس متوسط محلي: كل قص مقترح يُفحص بخلايا 0.5ث؛
   خلية أرضية احتكاكها >= عتبة الحرس تعني أن همس -36 أخفت
   منها أو قريبها فلا قص آمنًا مثبتًا فيها، فتُحذف من القص
   وتُبقى المقاطع الآمنة فقط (لا حظر شامل خارج الذروة: نظيف/
   مستقر منخفض الاحتكاك يحتفظ باقتراحاته). ويُمنع أي قص
   يتداخل مرساة مجهورة، ويُحظر قص يتجاوز 65% من الملف
   (لا يقص كل الكلام). في الذروة صفر قص كما السابق.
2) خداع الأحداث: مراسي ضحك/بكاء/تداخل خدعت DP السابق
   (MAE 0.826/3.687) لأنه كافأ ذروة الحدث العالية بلا عقوبة
   مدة حقيقية. الإصلاح ثلاثي بمبادئ عامة:
   أ) تصنيف مراسي: توافقية ارتباط ذاتي منخفضة (<0.52:
      ضحك/بكاء/رياح/نَفَس غير مجهور الشكل)، أو f0 شاذ عن
      وسيط مراسي الملف (>1.45x أو <0.68x: بكاء/صوت آخر)،
      أو تعديل سعة ضحك >=5.4Hz قوي، أو انتفاخ طقس بطيء
      <=1.2Hz ضعيف التوافقية => مرساة حدث/طقس/غير كلامي
      مشتبهة تُستبعد من مراسي المحاذاة وتُعلَّم مراجعة،
      لا تُستخدم مرساة جملة أبدًا.
   ب) DP بمدة متوقعة من عدد كلمات السطر (0.55ث/كلمة):
      حدث 1.3-1.7ث مقابل سطر متوقع ~2.8ث يُعاقَب بلوغاريتم
      النسبة، وذروة الأدلة مسقوفة فلا يفوز حدث صاخب على
      جملة ضعيفة الذروة.
   ج) هامش غموض: أفضل إسناد مقابل أفضل إسناد مختلف؛
      هامش <2.5 أو نقص مراسي بعد الاستبعاد =>
      alignment_rejected معلن بدل اختيار خاطئ صامت.
   خارج الذروة: محاذاة المتكيف القائمة، إلا إن ظهرت مراسي
   أحداث مشتبهة أو مراسي زائدة فمحاذاة مراسي مصنفة أو رفض.
3) اقتراحات فقط auto_delete/auto_apply=False وباعتماد بشري،
   لا فرض افتراضيًا أبدًا من بيانات مركبة؛ إن نجح فـ--opt-in
   صريح فقط بمسار الدمج، وهمس الذروة غير مكشوف (review
   وحظر قص فقط) كما السابق بلا ادعاء.
قياسات تطويرية مكشوفة الأسلوب (8851xxx + 55192xx): جمل
عادية توافقية 0.76-0.88 (تداخل مدمج 0.55-0.64) ومدة
~3ث وf0 ‏98-130؛ بكاء توافقية 0.42-0.48 وf0 ‏215-222؛
ضحك 0.35 وتعديل 5.6Hz؛ رياح 0.32 وتعديل 0.9Hz؛ مطر
لا يصنع مرساة أصلًا (احتكاكي).
"""
import importlib.util
import json
import math
import os
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

GUARD_FRIC_DB = -38.0       # خلية قص أرضية احتكاكها >= هذا: لا قص
# مسح تطويري 5519210+: أكل القائم وقع عند أرضية احتكاك
# >=-36.1 (همس -39 تحت أبيض -28) وصفر عند <=-37.9؛
# العتبة -38 تحرس همسًا حتى -40 بثمن اقتراحات أقل معلن
GUARD_CELL_S = 0.5
GUARD_MIN_SAFE_RUN_S = 0.9
MAX_CUT_FRACTION = 0.65
HARM_SUSPECT = 0.52
F0_RATIO_HI = 1.45
F0_RATIO_LO = 0.68
AM_LAUGH_HZ = 5.4
AM_LAUGH_STR = 0.42
AM_WEATHER_HZ = 1.2
WORDS_SEC = 0.55
DUR_PEN_WEIGHT = 18.0
PEAK_CAP_DB = 14.0
AMBIGUITY_MARGIN = 2.5

_prev = None


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _prevmod():
    global _prev
    if _prev is None:
        _prev = _load("vad_peak_later_prev",
                      "مرشح-ذروة-ضجيج-وهمس.py")
    return _prev


def _bandpass(x, lo, hi, sr=SR):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, len(x))


def _f0_harm(seg, sr=SR):
    y = _bandpass(seg, 70, 450, sr)
    y = y - y.mean()
    if len(y) < int(0.08 * sr) or np.sqrt(np.mean(y ** 2)) < 1e-6:
        return None, 0.0
    f0s, harms = [], []
    win, hop = int(0.06 * sr), int(0.03 * sr)
    for i in range(0, max(1, len(y) - win), hop):
        fr = y[i:i + win] * np.hanning(win)
        ac = np.correlate(fr, fr, "full")[len(fr) - 1:]
        if ac[0] <= 0:
            continue
        lo_lag, hi_lag = int(sr / 400), int(sr / 70)
        seg_ac = ac[lo_lag:hi_lag] / ac[0]
        k = int(np.argmax(seg_ac))
        harms.append(float(seg_ac[k]))
        if seg_ac[k] > 0.35:
            f0s.append(sr / (lo_lag + k))
    return (float(np.median(f0s)) if f0s else None,
            float(np.median(harms)) if harms else 0.0)


def _am_peak(seg, sr=SR):
    y = _bandpass(seg, 80, 1200, sr)
    hop = max(1, int(sr * 0.01))
    env = np.array([np.sqrt(np.mean(y[i:i + hop] ** 2))
                    for i in range(0, len(y) - hop, hop)])
    if len(env) < 32 or env.mean() <= 0:
        return None, 0.0
    env = env / env.mean() - 1.0
    sp = np.abs(np.fft.rfft(env * np.hanning(len(env))))
    fr = np.fft.rfftfreq(len(env), hop / sr)
    m = (fr >= 0.8) & (fr <= 8.0)
    if not m.any():
        return None, 0.0
    k = int(np.argmax(sp[m]))
    return float(fr[m][k]), float(sp[m][k] / (np.sum(sp[m]) + 1e-9))


def classify_anchors(samples, anchors, sr=SR):
    """تصنيف مراسي: جملة مجهورة محتملة أو حدث/طقس مشتبه.

    يرجع نسخًا مضافًا لها features وevent_suspect وأسبابها.
    المشتبهة لا تُستخدم مراسي محاذاة أبدًا وتُعلَّم مراجعة.
    """
    x = np.asarray(samples, dtype=np.float64)
    out = []
    for z in anchors:
        a, b = int(z["start"] * sr), int(z["end"] * sr)
        seg = x[a:b]
        f0, harm = _f0_harm(seg, sr)
        amf, ams = _am_peak(seg, sr)
        zz = dict(z)
        zz["features"] = {
            "dur_s": round(z["end"] - z["start"], 3),
            "f0_median_hz": round(f0, 1) if f0 else None,
            "harmonicity": round(harm, 3),
            "am_peak_hz": round(amf, 2) if amf else None,
            "am_strength": round(ams, 3),
        }
        out.append(zz)
    voiced_f0 = [z["features"]["f0_median_hz"] for z in out
                 if z["features"]["f0_median_hz"]
                 and z["features"]["harmonicity"] >= HARM_SUSPECT]
    med_f0 = float(np.median(voiced_f0)) if voiced_f0 else None
    for z in out:
        ft = z["features"]
        reasons = []
        if ft["harmonicity"] < HARM_SUSPECT:
            reasons.append(
                "توافقية %.2f<%.2f: غير مجهور الشكل "
                "(حدث/طقس/نَفَس)" % (ft["harmonicity"],
                                       HARM_SUSPECT))
        if med_f0 and ft["f0_median_hz"]:
            ratio = ft["f0_median_hz"] / med_f0
            ft["f0_ratio_to_median"] = round(ratio, 2)
            if ratio > F0_RATIO_HI or ratio < F0_RATIO_LO:
                reasons.append(
                    "f0 شاذ %.0f مقابل وسيط %.0f (x%.2f): "
                    "صوت/حدث آخر لا راوٍ" % (
                        ft["f0_median_hz"], med_f0, ratio))
        if ft["am_peak_hz"] and ft["am_peak_hz"] >= AM_LAUGH_HZ \
                and ft["am_strength"] >= AM_LAUGH_STR:
            reasons.append(
                "تعديل سعة %.1fHz قوي %.2f: دفعات ضحك"
                % (ft["am_peak_hz"], ft["am_strength"]))
        if ft["am_peak_hz"] and ft["am_peak_hz"] <= AM_WEATHER_HZ \
                and ft["harmonicity"] < 0.65:
            reasons.append(
                "انتفاخ بطيء %.1fHz ضعيف التوافقية: طقس/رياح"
                % ft["am_peak_hz"])
        if ft["dur_s"] < 1.0:
            reasons.append("مدة %.2fث قصيرة جدًا لمرساة جملة"
                           % ft["dur_s"])
        z["event_suspect"] = bool(reasons)
        z["suspect_reasons"] = reasons
        z["anchor_class"] = ("event_weather_nonspeech_suspect"
                             if reasons else "voiced_sentence_like")
    return out, {"median_voiced_f0_hz": round(med_f0, 1)
                 if med_f0 else None,
                 "suspect_count": sum(z["event_suspect"]
                                      for z in out)}


def _dp_assign(lines_words, anchors, forbidden=None):
    """أفضل إسناد ترتيبي سطور->مراسي أو (None, -inf)."""
    n, m = len(lines_words), len(anchors)
    if n == 0 or m < n:
        return None, float("-inf")

    def score(words, z):
        if z["peak_excess_db"] < 8.0:
            return None
        dur = z["end"] - z["start"]
        expected = min(8.0, max(0.8, WORDS_SEC * words))
        return (min(z["peak_excess_db"], PEAK_CAP_DB)
                + 0.3 * min(z["mean_excess_db"], PEAK_CAP_DB)
                - DUR_PEN_WEIGHT * abs(math.log(dur / expected)))

    NEG = float("-inf")
    dp = [[NEG] * (m + 1) for _ in range(n + 1)]
    bt = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0] = [0.0] * (m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if dp[i][j - 1] > dp[i][j]:
                dp[i][j] = dp[i][j - 1]
                bt[i][j] = ("skip", j - 1)
            if forbidden is not None and (j - 1) == forbidden:
                continue
            s = score(lines_words[i - 1], anchors[j - 1])
            if s is not None and dp[i - 1][j - 1] + s > dp[i][j]:
                dp[i][j] = dp[i - 1][j - 1] + s
                bt[i][j] = ("take", j - 1)
    if dp[n][m] == NEG:
        return None, NEG
    chosen_idx, i, j = [], n, m
    while i > 0:
        act, pj = bt[i][j]
        if act == "take":
            chosen_idx.append(pj)
            i -= 1
        j = pj
    chosen_idx.reverse()
    return chosen_idx, dp[n][m]


def _match_classified(normal_lines, classified):
    """إسناد بمراسي غير مشتبهة فقط + هامش غموض أو رفض معلن."""
    pool = [z for z in classified if not z["event_suspect"]]
    suspects = [z for z in classified if z["event_suspect"]]
    n = len(normal_lines)
    words = [max(1, len(z["text"].split())) for z in normal_lines]
    if n == 0:
        return None, "لا سطور عادية", pool, suspects, None
    if len(pool) < n:
        return None, ("مراسي مجهورة %d < سطور عادية %d بعد "
                      "استبعاد %d مرساة حدث/طقس مشتبهة"
                      % (len(pool), n, len(suspects))), \
            pool, suspects, None
    if len(pool) > n + 2:
        return None, ("مراسي مجهورة زائدة %d مقابل %d سطرًا: "
                      "غموض أحداث لا يُحسم" % (len(pool), n)), \
            pool, suspects, None
    chosen_idx, best = _dp_assign(words, pool)
    if chosen_idx is None:
        return None, "لا إسناد مراسي بأدلة كافية", pool, suspects, None
    second = float("-inf")
    for idx in chosen_idx:
        _alt, alt_score = _dp_assign(words, pool, forbidden=idx)
        second = max(second, alt_score)
    margin = best - second if second != float("-inf") else None
    if margin is not None and margin < AMBIGUITY_MARGIN:
        return None, ("هامش غموض إسناد %.2f<%.2f: مراسي أحداث/"
                      "بدائل متقاربة، رفض بدل اختيار خاطئ"
                      % (margin, AMBIGUITY_MARGIN)), \
            pool, suspects, margin
    return [pool[i] for i in chosen_idx], \
        "إسناد مصنف درجة %.1f هامش %s" % (
            best, "لا بديل" if margin is None
            else "%.2f" % margin), pool, suspects, margin


def _fric_cells(samples, sr=SR):
    """أرضية احتكاك لكل خلية 0.5ث نسبة لمرجع كلام الملف."""
    prev = _prevmod()
    bp = prev._band_powers(samples, sr)
    if bp is None:
        return None, None
    tot, fric = bp["total"], bp["fric"]
    ref = float(np.median(tot[tot >= np.percentile(tot, 90)]))
    if not np.isfinite(ref) or ref <= 0:
        return None, None
    w = max(10, int(GUARD_CELL_S / bp["hop_s"]))
    cells = []
    for i in range(0, len(tot), w):
        cells.append(10 * np.log10(
            max(np.percentile(fric[i:i + w], 20), 1e-12) / ref))
    return np.array(cells), bp["hop_s"] * w


def guard_silence_spans(samples, spans, anchors, sr=SR):
    """حرس أكل: حذف خلايا قص خطرة الاحتكاك/مرساة، إبقاء الآمن.

    يرجع (spans_guarded, guard_meta). لا يخترع قصًا جديدًا خارج
    المقترح الأصلي، ولا يحظر الكل إن وُجدت مقاطع آمنة مثبتة.
    """
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    cells, cell_s = _fric_cells(x, sr)
    kept, blocked = [], []
    for sp in spans:
        cut = sp["proposed_cut"]
        a, b = cut["start"], cut["end"]
        if cells is None:
            blocked.append({**sp, "guard_block_reason":
                            "لا قياس احتكاك: حظر احترازي"})
            continue
        # خلايا آمنة داخل القص: احتكاك منخفض ولا مرساة مجهورة
        safe_runs, run_start = [], None
        t = a
        while t < b - 1e-9:
            t2 = min(b, t + GUARD_CELL_S)
            ci = min(len(cells) - 1, int(t / cell_s))
            fric_db = float(cells[ci])
            anchor_hit = any(
                min(t2, z["end"] + 0.10) - max(t, z["start"] - 0.10)
                > 0 for z in anchors)
            safe = fric_db < GUARD_FRIC_DB and not anchor_hit
            if safe and run_start is None:
                run_start = t
            if not safe and run_start is not None:
                safe_runs.append((run_start, t))
                run_start = None
            t = t2
        if run_start is not None:
            safe_runs.append((run_start, b))
        made = 0
        for ra, rb in safe_runs:
            if rb - ra < GUARD_MIN_SAFE_RUN_S:
                continue
            if ra <= a + 1e-9 and rb >= b - 1e-9:
                kept.append({**sp, "guard": "passed_whole",
                             "guard_fric_threshold_db":
                                 GUARD_FRIC_DB})
            else:
                na, nb = ra + 0.15, rb - 0.15
                if nb - na < 0.5:
                    continue
                kept.append({
                    **sp, "tier": sp.get("tier", "safe") + "+guarded",
                    "proposed_cut": {"start": round(na, 3),
                                     "end": round(nb, 3)},
                    "guard": "trimmed_to_safe_cells",
                    "guard_fric_threshold_db": GUARD_FRIC_DB,
                    "note": (sp.get("note", "") + " | حرس همس "
                             "متوسط: قُلّم لخلايا احتكاك منخفض "
                             "بلا مرساة فقط")})
            made += 1
        if made == 0:
            blocked.append({
                **sp, "guard_block_reason":
                    "كل خلايا القص أرضية احتكاكها >=%.0fdB أو "
                    "فيها مرساة: همس -36 قد يكون مخفيًا، "
                    "لا قص مثبت الأمان" % GUARD_FRIC_DB})
    total_cut = sum(z["proposed_cut"]["end"]
                    - z["proposed_cut"]["start"] for z in kept)
    meta = {"guard_fric_threshold_db": GUARD_FRIC_DB,
            "spans_in": len(spans), "spans_kept": len(kept),
            "spans_blocked": len(blocked),
            "blocked_spans": blocked,
            "total_cut_s": round(total_cut, 3),
            "cut_fraction": round(total_cut / max(dur, 1e-9), 3)}
    if dur > 0 and total_cut / dur > MAX_CUT_FRACTION:
        meta["blocked_all_reason"] = (
            "قص مقترح %.0f%% من الملف >%.0f%%: حظر شامل "
            "ومراجعة (لا يقص كل الكلام)"
            % (100 * total_cut / dur, 100 * MAX_CUT_FRACTION))
        meta["spans_blocked"] += len(kept)
        meta["spans_kept"] = 0
        return [], meta
    return kept, meta


def select_vad_peak_later(samples, sr=SR):
    prev = _prevmod()
    x = np.asarray(samples, dtype=np.float64)
    sel = dict(prev.select_vad_peak(x, sr))
    sel["candidate"] = "vad_peak_noise_later"
    peak = sel["peak_analysis"]
    fric = peak.get("fric_floor_p50_db")
    medium_risk = bool(not peak["peak_regime"] and fric is not None
                       and fric >= GUARD_FRIC_DB)
    sel["medium_whisper_risk"] = medium_risk
    sel["guard_fric_threshold_db"] = GUARD_FRIC_DB
    if medium_risk:
        sel["whisper_detection_claim"] = False
        sel["whisper_status"] = \
            "whisper_minus36_undetectable_medium_fric_guard"
        sel["review_flags"] = list(sel.get("review_flags", [])) + [{
            "type": "medium_whisper_cut_guard",
            "start": 0.0, "end": round(len(x) / sr, 3),
            "action": "propose_review",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "protected_from_silence_cut": True,
            "detection_claim": False,
            "evidence": {"fric_floor_p50_db": fric,
                         "threshold_db": GUARD_FRIC_DB},
            "note": "أرضية احتكاك متوسطة: همس -36 قد يختفي "
                    "تحتها، قص الصمت محروس خلية بخلية ولا "
                    "ادعاء كشف همس -36"}]
    return sel


def propose_silence_cuts_peak_later(samples, sr=SR, sel=None):
    prev = _prevmod()
    x = np.asarray(samples, dtype=np.float64)
    sel = sel or select_vad_peak_later(x, sr)
    if sel["peak_analysis"]["peak_regime"]:
        return [], {**sel,
                    "silence_proposals_blocked": "peak_noise_review",
                    "silence_block_reason":
                        sel["peak_analysis"]["reason"],
                    "silence_guard": {"spans_in": 0,
                                      "spans_kept": 0,
                                      "spans_blocked": 0}}
    spans, _sel2 = prev._costmod().propose_silence_cuts_cost(
        x, sr, sel=sel)
    anchors, _ameta = prev.resistant_anchors(x, sr)
    kept, gmeta = guard_silence_spans(x, spans, anchors, sr)
    return kept, {**sel, "silence_guard": gmeta,
                  "candidate": "vad_peak_noise_later"}


def align_peak_later(lines, samples, sr=SR):
    prev = _prevmod()
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    x = np.asarray(samples, dtype=np.float64)
    peak = prev.analyze_peak(x, sr)
    anchors_raw, ameta = prev.resistant_anchors(x, sr)
    classified, cmeta = classify_anchors(x, anchors_raw, sr)
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    whisper_idx = [i for i, z in enumerate(norm)
                   if z["kind"] == "whisper"]
    suspects = [z for z in classified if z["event_suspect"]]
    medium_risk = bool(not peak["peak_regime"]
                       and peak.get("fric_floor_p50_db") is not None
                       and peak["fric_floor_p50_db"] >= GUARD_FRIC_DB)
    use_anchor = peak["peak_regime"] or medium_risk or bool(suspects) \
        or len(classified) > len(normal_idx) + 1
    if not use_anchor:
        script = "\n".join(z["text"] for z in norm)
        words, meta = prev._adaptivemod().align_adaptive(
            script, x, sr)
        for w in words:
            w["kind"] = norm[w["sent"]]["kind"] \
                if w["sent"] < len(norm) else "normal"
        return words, {**{k: v for k, v in meta.items()
                          if k != "vad"},
                       "method": "adaptive_existing_no_events",
                       "peak_analysis": peak,
                       "classified_anchors": classified,
                       "classify_meta": cmeta,
                       "alignment_rejected": False,
                       "unplaced_lines": [],
                       "auto_delete": False, "auto_apply": False,
                       "proposals_only": True}
    # محاذاة مراسي مصنفة: همس ذروة unplaced، وخارج الذروة همس
    # أيضًا unplaced إن استُخدمت المراسي بسبب أحداث (لا تختلق)
    unplaced = [{"sent": i, "kind": "whisper",
                 "status": "unplaced_review",
                 "detection_claim": False,
                 "note": "سطر همس بمحاذاة مراسي أحداث/ذروة: "
                         "لا توقيت مختلق، مراجعة بشرية"}
                for i in whisper_idx]
    chosen, why, pool, susp, margin = _match_classified(
        [norm[i] for i in normal_idx], classified)
    base_meta = {
        "peak_analysis": peak, "anchors": classified,
        "anchor_meta": ameta, "classify_meta": cmeta,
        "event_suspect_anchors": susp,
        "ambiguity_margin": margin,
        "whisper_detection_claim":
            False if peak["peak_regime"] else None,
        "auto_delete": False, "auto_apply": False,
        "needs_human_approval": True, "proposals_only": True}
    if chosen is None:
        return [], {**base_meta,
                    "method": "alignment_rejected_event_ambiguity",
                    "alignment_rejected": True,
                    "rejection_reason": why,
                    "unplaced_lines": unplaced + [
                        {"sent": i, "kind": norm[i]["kind"],
                         "status": "unplaced_review",
                         "detection_claim": False}
                        for i in normal_idx],
                    "note": "رفض محاذاة معلن: غموض مراسي "
                            "أحداث/طقس/غير كلامي لا يُحسم "
                            "بتخمين، مراجعة بشرية"}
    words = []
    for sent_i, anchor in zip(normal_idx, chosen):
        toks = norm[sent_i]["text"].split()
        weights = np.array([max(2, len(t)) for t in toks],
                           dtype=float)
        edges = anchor["start"] + np.concatenate(
            [[0], np.cumsum(weights) / weights.sum()]) \
            * (anchor["end"] - anchor["start"])
        for k, tok in enumerate(toks):
            words.append({
                "word": tok, "sent": sent_i, "kind": "normal",
                "start": round(float(edges[k]), 3),
                "end": round(float(edges[k + 1]), 3),
                "confidence": 0.55,
                "source": "classified_anchor_event_rejection",
                "anchor_peak_excess_db":
                    anchor["peak_excess_db"]})
    words.sort(key=lambda w: w["start"])
    return words, {**base_meta,
                   "method": "classified_anchor_alignment",
                   "alignment_rejected": False,
                   "match_note": why,
                   "chosen_anchors": chosen,
                   "unplaced_lines": unplaced,
                   "note": "مراسي أحداث/طقس مستبعدة ومُعلَّمة؛ "
                           "كلمات عادية بثقة 0.55 معلنة؛ همس "
                           "بلا توقيت ولا ادعاء كشف"}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    base = _prevmod()._adaptivemod()
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_peak_later(x, sr),
                         ensure_ascii=False, indent=1, default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_peak_later(x, sr)
        print(json.dumps({"state": sel["state"], "spans": spans,
                          "peak_analysis": sel["peak_analysis"],
                          "medium_whisper_risk":
                              sel.get("medium_whisper_risk"),
                          "silence_guard": sel.get("silence_guard"),
                          "whisper_detection_claim":
                              sel.get("whisper_detection_claim")},
                         ensure_ascii=False, indent=1, default=str))
        return 0
    print("استعمال: اختيار <wav> | صمت <wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
