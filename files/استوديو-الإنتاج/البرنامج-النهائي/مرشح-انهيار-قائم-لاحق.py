#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انهيار قائم لاحق — فوق مرشح محاذاة مرساة زائدة.

المشكلة المكشوفة (بذرة أقسى 20773189، القائم الافتراضي):
جزر زائفة 157.5ث، محاذاة MAE ‏8.17ث انهيار شامل، همس
-47..-53 تغطية شكلية 1.0 بخداع جزر فبعده صفر، بطاقة 1.59/10.
قياس مكشوف للمرشح السابق على نفس الخام: رفض آمن معلن
(مراسي غير مشتبهة 8 فقط مقابل 46 سطرًا عاديًا، خداع جزر
مُعلَّم، قص صفر وحالة review) — آمن لكنه لا يحاذي شيئًا،
ونجاحه الشامل 7/8 (رفض غموض واحد).

مبادئ عامة هنا (لا ضبط على بوابة محتجزة):
1) تدقيق انهيار صريح: تغطية جزر، فجوة جزر/مراسي، أرضية
   احتكاك، ندرة مراسي مقابل السطور، نسبة مشتبهة. عند
   الخداع/الانهيار: تغطية همس غير قابلة للقياس معلنة،
   همس -47..-53 unplaced بلا ادعاء كشف إطلاقًا، وقص
   الصمت صفر بحالة review عند الانهيار الشديد.
2) إنقاذ مراسي بالأدلة الناعمة بدل الإقصاء الصلب عند
   الندرة فقط: مراسي مشتبهة (حدث/طقس) تدخل الـDP بعقوبة
   متدرجة حسب أسباب الاشتباه إن كانت المراسي النظيفة
   أقل من عدد السطور؛ ومرساة مدمجة طويلة جدًا تُقسَّم
   عند وديان طاقة إلى قطع بحجم جملة بعقوبة تقسيم. إن
   كفت المراسي النظيفة يبقى الإقصاء الصلب كما السابق.
3) DP بانتقالات: عقوبة فجوة بدء-إلى-بدء بمنطقة حرة
   (ضمن ×2.2 من الفاصل المتوقع بلا عقوبة) تمنع تكدّس
   الاختيار في ذروة ضجيج أو انزلاقه الشامل دون تقليص
   هوامش الحالات العادية، مع عقوبات السابق زائدة/مدمجة/
   حدة/مدة غير متماثلة، وذروة ضعيفة (<8dB) تُعاقَب لا
   تُقصى، وam نسبي لوسيط المجموعة لغير المدمجة، وإعادة
   وسم مدمجة جزئية (طويلة عن المتوقع+am منخفض)، وهامش
   غموض ضد بدائل مختلفة ماديًا فقط (بدايات >0.75ث).
4) تحقق ما بعد الـDP من الانهيار: هامش غموض 2.5 نفسه
   (رفض آمن باقٍ)، ونسبة مراسي مشتبهة/زائدة مختارة،
   وتوافقية متوسطة، وانتظام فواصل؛ فشل أيٍّ => رفض
   معلن unplaced_review بدل محاذاة منهارة صامتة.
اقتراحات فقط auto_delete/auto_apply=False، review/
no_speech بلا قص، ولا فرض افتراضي أبدًا من بيانات مركبة؛
--opt-in صريح فقط بمسار الدمج إن لزم.
"""
import importlib.util
import json
import math
import os
import statistics
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

AMBIGUITY_MARGIN = 2.5
SCARCITY_RATIO = 1.0  # إنقاذ فقط إن عجزت النظيفة عن السطور
SUSPECT_BASE_PEN = 5.0
SPLIT_PEN = 2.0
SPLIT_MIN_DUR_S = 5.5
SPLIT_EXPECTED_MULT = 2.0
GAP_PEN_WEIGHT = 4.0
GAP_FREE_LOG = 0.79  # فجوات ضمن x2.2 من المتوقع بلا عقوبة
GAP_PEN_CAP = 3.0
WEAK_PEAK_DB = 8.0
WEAK_PEAK_PEN_PER_DB = 1.5
MAX_CHOSEN_SUSPECT_FRAC = 0.5
MIN_CHOSEN_MEAN_HARM = 0.42
MAX_INTERVAL_CV = 1.15
AM_REL_WEIGHT = 8.0  # am نسبي لوسيط المجموعة (غير المدمجة)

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
        _prev = _load("collapse_later_prev",
                      "مرشح-محاذاة-مرساة-زائدة.py")
    return _prev


def collapse_audit(island_audit, pool_count, suspect_count,
                   n_lines):
    """تدقيق انهيار/خداع جزر من أرقام قابلة للقياس فقط."""
    isl = float(island_audit.get("island_coverage_frac") or 0.0)
    anc = float(island_audit.get("anchor_coverage_frac") or 0.0)
    fric = island_audit.get("fric_floor_p50_db")
    total = pool_count + suspect_count
    pool_ratio = (pool_count / n_lines) if n_lines else None
    suspect_frac = (suspect_count / total) if total else 0.0
    deception = bool(island_audit.get("coverage_deception_risk"))
    reasons = []
    if isl > 0.55:
        reasons.append("تغطية جزر %.2f>0.55" % isl)
    if isl - anc > 0.35:
        reasons.append("فجوة جزر/مراسي %.2f>0.35" % (isl - anc))
    if pool_ratio is not None and pool_ratio < 1.0:
        reasons.append("مراسي نظيفة %.2f× السطور: ندرة" % pool_ratio)
    if suspect_frac > 0.5 and total >= 6:
        reasons.append("مشتبهة %.2f من المراسي" % suspect_frac)
    if fric is not None and fric >= -22.0:
        reasons.append("أرضية احتكاك p50 %.1fdB: ذروة ضجيج" % fric)
    severe = bool(deception and pool_ratio is not None
                  and pool_ratio < 1.0) or isl >= 0.75
    risk = bool(deception or reasons)
    return {
        "island_coverage_frac": round(isl, 4),
        "anchor_coverage_frac": round(anc, 4),
        "island_anchor_gap": round(isl - anc, 4),
        "fric_floor_p50_db": fric,
        "clean_pool_count": pool_count,
        "suspect_count": suspect_count,
        "pool_per_line": round(pool_ratio, 3)
        if pool_ratio is not None else None,
        "suspect_frac": round(suspect_frac, 3),
        "coverage_deception_risk": deception,
        "collapse_risk": risk,
        "collapse_severe": severe,
        "collapse_reasons": reasons,
        "whisper_coverage_measurable": not (deception or severe),
        "whisper_detection_claim": False,
        "whisper_status": ("faintest_whisper_undetectable_review"
                           if risk else
                           "whisper_unplaced_no_claim"),
    }


def _suspect_penalty(z):
    feats = z.get("features") or {}
    harm = float(feats.get("harmonicity") or 0.0)
    pen = SUSPECT_BASE_PEN + 10.0 * max(0.0, 0.52 - harm)
    ratio = feats.get("f0_ratio_to_median")
    if ratio:
        pen += min(6.0, 8.0 * max(
            0.0, abs(math.log2(max(float(ratio), 1e-6))) - 0.54))
    dur = float(z["end"]) - float(z["start"])
    if dur < 1.0:
        pen += 4.0
    return round(min(pen, 22.0), 3)


def _split_long_anchor(z, samples, sr, median_expected):
    """تقسيم مرساة مدمجة طويلة عند وديان طاقة RMS."""
    start, end = float(z["start"]), float(z["end"])
    dur = end - start
    k = int(round(dur / max(median_expected, 0.8)))
    if k < 2:
        return [z]
    x = np.asarray(samples, dtype=np.float64)
    hop = max(1, int(0.05 * sr))
    a, b = int(start * sr), int(end * sr)
    seg = x[a:b]
    frames = [float(np.sqrt(np.mean(seg[i:i + hop] ** 2)))
              for i in range(0, max(1, len(seg) - hop), hop)]
    if len(frames) < 8:
        return [z]
    env = np.convolve(np.array(frames), np.ones(5) / 5,
                      mode="same")
    cuts = []
    for i in range(1, k):
        ideal = dur * i / k
        lo = max(0, int((ideal - 0.25 * dur / k) / 0.05))
        hi = min(len(env), int((ideal + 0.25 * dur / k) / 0.05))
        if hi <= lo:
            cuts.append(start + ideal)
        else:
            cuts.append(start + (lo + int(np.argmin(
                env[lo:hi]))) * 0.05)
    bounds = [start] + sorted(cuts) + [end]
    pieces = []
    for i in range(len(bounds) - 1):
        if bounds[i + 1] - bounds[i] < 0.6:
            continue
        p = dict(z)
        p["start"] = round(bounds[i], 3)
        p["end"] = round(bounds[i + 1], 3)
        p["split_piece"] = True
        p["split_of"] = [round(start, 3), round(end, 3)]
        pieces.append(p)
    return pieces if len(pieces) >= 2 else [z]


def build_dp_pool(classified, words_count, samples, sr=SR):
    """مجموعة DP: نظيفة، وإنقاذ ناعم عند الندرة فقط."""
    prev = _prevmod()
    n = len(words_count)
    clean = [z for z in classified if not z["event_suspect"]]
    suspects = [z for z in classified if z["event_suspect"]]
    annotated, ea_audit = prev.classify_extra_anchors(
        clean, words_count)
    dp_pool, excluded = prev._dp_pool_selection(annotated, n)
    median_expected = ea_audit.get("median_expected_s") or 3.0
    # إعادة وسم مدمجة أخف: طويلة عن المتوقع وam منخفض معًا
    # (عتبة السابق 1.38× وسيط المدد تفوّت مدمجة جزئية)
    median_dur = ea_audit.get("median_dur_s") or median_expected
    for z in dp_pool:
        ea = z.get("extra_anchor") or {}
        dur_z = float(z["end"]) - float(z["start"])
        if (not ea.get("merged_suspect")
                and not ea.get("extra_suspect")
                and dur_z > 1.30 * median_expected
                and dur_z > 1.25 * median_dur
                and float(ea.get("am_strength") or 0.4) < 0.30):
            ea["merged_suspect"] = True
            ea["label"] = "merged_suspect"
            ea["relabelled_merged"] = True
    scarcity = len(dp_pool) < SCARCITY_RATIO * max(n, 1)
    rescued, split_count = [], 0
    pool = list(dp_pool)
    if scarcity:
        # تقسيم المدمجة الطويلة جدًا (نظيفة ومشتبهة)
        expanded = []
        for z in pool:
            dur = float(z["end"]) - float(z["start"])
            if (dur >= SPLIT_MIN_DUR_S
                    and dur > SPLIT_EXPECTED_MULT
                    * median_expected):
                pieces = _split_long_anchor(
                    z, samples, sr, median_expected)
                split_count += max(0, len(pieces) - 1)
                expanded.extend(pieces)
            else:
                expanded.append(z)
        pool = expanded
        for z in suspects:
            dur = float(z["end"]) - float(z["start"])
            feats = z.get("features") or {}
            if dur < 0.6 or float(z.get("peak_excess_db")
                                  or 0) < 2.0:
                continue
            zz = dict(z)
            zz["rescued_suspect"] = True
            zz["suspect_penalty"] = _suspect_penalty(z)
            zz["extra_anchor"] = {
                "dur_s": round(dur, 3),
                "f0_ratio_to_median": feats.get(
                    "f0_ratio_to_median") or 1.0,
                "am_strength": feats.get("am_strength") or 0.4,
                "extra_suspect": False,
                "merged_suspect": bool(
                    dur > 1.38 * (ea_audit.get("median_dur_s")
                                  or dur)),
                "label": "rescued_suspect"}
            if (dur >= SPLIT_MIN_DUR_S
                    and dur > SPLIT_EXPECTED_MULT
                    * median_expected):
                pieces = _split_long_anchor(
                    zz, samples, sr, median_expected)
                split_count += max(0, len(pieces) - 1)
                rescued.extend(pieces)
            else:
                rescued.append(zz)
        pool = sorted(pool + rescued,
                      key=lambda z: float(z["start"]))
    audit = {
        "clean_pool_count": len(clean),
        "suspect_count": len(suspects),
        "excluded_extra_count": len(excluded),
        "scarcity": bool(scarcity),
        "rescued_suspect_count": len(rescued),
        "split_extra_pieces": split_count,
        "dp_pool_count": len(pool),
        "extra_anchor_audit": ea_audit,
    }
    return pool, audit


def _score(i, z, words_count, span_lo, span, n,
           am_median=None):
    prev = _prevmod()
    peak = float(z.get("peak_excess_db") or 0.0)
    if peak < 2.0:
        return None
    zz = dict(z)
    if peak < WEAK_PEAK_DB:
        zz["peak_excess_db"] = WEAK_PEAK_DB
    s = prev._score(i, zz, words_count, span_lo, span, n)
    if s is None:
        return None
    if peak < WEAK_PEAK_DB:
        s -= WEAK_PEAK_PEN_PER_DB * (WEAK_PEAK_DB - peak)
    ea = z.get("extra_anchor") or {}
    if am_median is not None and not ea.get("merged_suspect"):
        am = float((z.get("features") or {}).get(
            "am_strength") or 0.4)
        s -= max(-2.0, min(2.5, AM_REL_WEIGHT
                           * (am_median - am)))
    s -= float(z.get("suspect_penalty") or 0.0)
    if z.get("split_piece"):
        s -= SPLIT_PEN
    return s


def _dp_gap(words_count, pool, dur, forbidden=None):
    """DP ترتيبي بعقوبة فجوة انتقالية ضعيفة."""
    n, m = len(words_count), len(pool)
    if n == 0 or m < n:
        return None, float("-inf")
    span_lo = float(pool[0]["start"])
    span = max(float(pool[-1]["end"]) - span_lo, 1e-9)
    expected_interval = max(dur / max(n, 1), 1.0)
    ams = [float((z.get("features") or {}).get("am_strength")
                 or 0.4) for z in pool
           if not (z.get("extra_anchor") or {}).get(
               "merged_suspect")]
    am_median = float(statistics.median(ams)) if ams else None
    scores = [[_score(i, pool[j], words_count, span_lo, span, n,
                       am_median)
               for j in range(m)] for i in range(n)]
    NEG = float("-inf")
    # dp[i][j]: أول i سطرًا وآخر مختارة هي j (للسطر i-1)
    dp = [[NEG] * m for _ in range(n)]
    bt = [[None] * m for _ in range(n)]
    for j in range(m):
        if j == forbidden or scores[0][j] is None:
            continue
        if m - j >= n:  # يبقى ما يكفي لبقية السطور
            dp[0][j] = scores[0][j]
    for i in range(1, n):
        best_prev_val, best_prev_j = NEG, None
        # انتقال مع عقوبة فجوة: فحص كل سابق (m صغير عمليًا)
        for j in range(m):
            if j == forbidden or scores[i][j] is None:
                continue
            if m - j < n - i:
                continue
            for pj in range(j):
                if dp[i - 1][pj] == NEG:
                    continue
                gap = float(pool[j]["start"]) - float(
                    pool[pj]["start"])
                if gap <= 0:
                    continue
                pen = GAP_PEN_WEIGHT * min(
                    GAP_PEN_CAP,
                    max(0.0, abs(math.log(
                        gap / expected_interval))
                        - GAP_FREE_LOG))
                val = dp[i - 1][pj] - pen + scores[i][j]
                if val > dp[i][j]:
                    dp[i][j] = val
                    bt[i][j] = pj
    last = max(range(m), key=lambda j: dp[n - 1][j])
    if dp[n - 1][last] == NEG:
        return None, NEG
    chosen, j = [], last
    for i in range(n - 1, -1, -1):
        chosen.append(j)
        j = bt[i][j]
    chosen.reverse()
    return chosen, dp[n - 1][last]


def verify_chosen(chosen, dur):
    """تحقق انهيار ما بعد الـDP؛ يرجع (سليم، أسباب، قياسات)."""
    n = len(chosen)
    reasons = []
    suspect_frac = (sum(1 for z in chosen
                        if z.get("rescued_suspect")) / n) if n else 0
    extra_count = sum(1 for z in chosen
                      if (z.get("extra_anchor") or {}).get(
                          "extra_suspect"))
    harms = [float((z.get("features") or {}).get(
        "harmonicity") or 0.0) for z in chosen]
    mean_harm = float(np.mean(harms)) if harms else 0.0
    starts = [float(z["start"]) for z in chosen]
    intervals = [starts[i + 1] - starts[i]
                 for i in range(len(starts) - 1)]
    cv = None
    med_interval = None
    if len(intervals) >= 3 and np.mean(intervals) > 0:
        cv = float(np.std(intervals) / np.mean(intervals))
        med_interval = float(np.median(intervals))
    expected_interval = dur / max(n, 1)
    if suspect_frac > MAX_CHOSEN_SUSPECT_FRAC:
        reasons.append("مشتبهة مختارة %.2f>%.2f"
                       % (suspect_frac, MAX_CHOSEN_SUSPECT_FRAC))
    if extra_count >= 2:
        reasons.append("زائدة مختارة %d>=2" % extra_count)
    if n >= 4 and mean_harm < MIN_CHOSEN_MEAN_HARM:
        reasons.append("توافقية متوسطة %.2f<%.2f"
                       % (mean_harm, MIN_CHOSEN_MEAN_HARM))
    if cv is not None and cv > MAX_INTERVAL_CV:
        reasons.append("تشتت فواصل CV %.2f>%.2f"
                       % (cv, MAX_INTERVAL_CV))
    if med_interval is not None and not (
            0.40 * expected_interval <= med_interval
            <= 2.4 * expected_interval):
        reasons.append("وسيط فاصل %.1f خارج نطاق متوقع %.1f"
                       % (med_interval, expected_interval))
    return (not reasons), reasons, {
        "chosen_suspect_frac": round(suspect_frac, 3),
        "chosen_extra_count": extra_count,
        "chosen_mean_harmonicity": round(mean_harm, 3),
        "interval_cv": round(cv, 3) if cv is not None else None,
        "median_interval_s": round(med_interval, 3)
        if med_interval is not None else None,
        "expected_interval_s": round(expected_interval, 3)}


def align_collapse_later(lines, samples, sr=SR):
    """محاذاة بإنقاذ ندرة وDP فجوات وتدقيق انهيار؛ همس بلا ادعاء."""
    prev = _prevmod()
    gprev = prev._prevmod()
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    audit = dict(gprev.audit_islands(x, sr))
    classified = audit.pop("classified_anchors")
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    whisper_idx = [i for i, z in enumerate(norm)
                   if z["kind"] == "whisper"]
    unplaced_whisper = [{
        "sent": i, "kind": "whisper",
        "status": "unplaced_review", "detection_claim": False,
        "note": "همس أخفت -47..-53: لا توقيت مختلق ولا ادعاء "
                "كشف، مراجعة بشرية"} for i in whisper_idx]
    words_count = [max(1, len(norm[i]["text"].split()))
                   for i in normal_idx]
    pool, pool_audit = build_dp_pool(
        classified, words_count, x, sr)
    clean_count = pool_audit["clean_pool_count"]
    caudit = collapse_audit(
        audit, clean_count, pool_audit["suspect_count"],
        len(normal_idx))
    base = {"method": "global_collapse_rescue_gap_dp",
            "candidate": "standing_collapse_later",
            "island_audit": audit,
            "collapse_audit": caudit,
            "pool_audit": {k: v for k, v in pool_audit.items()
                           if k != "extra_anchor_audit"},
            "extra_anchor_audit":
                pool_audit["extra_anchor_audit"],
            "anchors": pool,
            "event_suspect_anchors": [
                z for z in classified if z["event_suspect"]],
            "whisper_detection_claim": False,
            "whisper_coverage_measurable":
                caudit["whisper_coverage_measurable"],
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "proposals_only": True}

    def rejected(reason, margin, verify=None):
        return [], {**base, "alignment_rejected": True,
                    "rejection_reason": reason,
                    "ambiguity_margin": margin,
                    "verify": verify,
                    "unplaced_lines": unplaced_whisper + [{
                        "sent": i, "kind": norm[i]["kind"],
                        "status": "unplaced_review",
                        "detection_claim": False}
                        for i in normal_idx]}

    if not normal_idx:
        return rejected("لا سطور عادية: همس/ضجيج وحده، رفض آمن",
                        None)
    chosen_idx, best = _dp_gap(words_count, pool, dur)
    if chosen_idx is None:
        return rejected(
            "مراسي بعد الإنقاذ %d < سطور عادية %d أو أدلة "
            "غير كافية: رفض انهيار معلن بدل محاذاة مختلقة"
            % (len(pool), len(normal_idx)), None)
    second = float("-inf")
    chosen_starts = [float(pool[i]["start"]) for i in chosen_idx]
    for idx in chosen_idx:
        alt_idx, alt = _dp_gap(words_count, pool, dur,
                               forbidden=idx)
        if alt_idx is None:
            continue
        # بديل شبه مكرر (بدايات ضمن 0.75ث) ليس غموضًا ماديًا
        if max(abs(float(pool[a]["start"]) - b)
               for a, b in zip(alt_idx, chosen_starts)) <= 0.75:
            continue
        second = max(second, alt)
    margin = best - second if second != float("-inf") else None
    if margin is not None and margin < AMBIGUITY_MARGIN:
        return rejected(
            "هامش غموض %.2f<%.2f: بدائل متقاربة، رفض آمن "
            "باقٍ بدل انهيار صامت" % (margin, AMBIGUITY_MARGIN),
            round(margin, 3))
    chosen = [pool[i] for i in chosen_idx]
    ok, vreasons, verify = verify_chosen(chosen, dur)
    if not ok:
        return rejected(
            "تحقق انهيار فشل: " + "؛ ".join(vreasons),
            round(margin, 3) if margin is not None else None,
            verify)
    words = []
    for sent_i, anchor in zip(normal_idx, chosen):
        toks = norm[sent_i]["text"].split()
        weights = np.array([max(2, len(t)) for t in toks],
                           dtype=float)
        start = float(anchor["start"])
        end = float(anchor["end"])
        ea = anchor.get("extra_anchor") or {}
        if ea.get("merged_suspect") and not anchor.get(
                "split_piece"):
            end = start + min(
                end - start,
                max(prev._expected(len(toks)) * 1.15,
                    prev._expected(len(toks)) + 0.3))
        edges = start + np.concatenate(
            [[0], np.cumsum(weights) / weights.sum()]) \
            * (end - start)
        for k, tok in enumerate(toks):
            words.append({
                "word": tok, "sent": sent_i, "kind": "normal",
                "start": round(float(edges[k]), 3),
                "end": round(float(edges[k + 1]), 3),
                "confidence": 0.55,
                "source": "global_collapse_rescue_gap_dp",
                "anchor_label": ea.get("label"),
                "rescued_suspect": bool(
                    anchor.get("rescued_suspect")),
                "auto_delete": False, "auto_apply": False})
    words.sort(key=lambda w: w["start"])
    return words, {**base, "alignment_rejected": False,
                   "ambiguity_margin":
                       round(margin, 3) if margin is not None
                       else None,
                   "chosen_anchors": chosen,
                   "verify": verify,
                   "unplaced_lines": unplaced_whisper,
                   "note": "محاذاة بإنقاذ مراسي عند الندرة وDP "
                           "فجوات وتدقيق انهيار؛ همس أخفت "
                           "unplaced بلا ادعاء كشف"}


def select_vad_collapse_later(samples, sr=SR):
    prev = _prevmod()
    sel = dict(prev.select_vad_extra_anchor(samples, sr))
    audit = sel.get("island_audit") or {}
    caudit = collapse_audit(
        audit, int(audit.get("anchor_pool_count") or 0),
        int(audit.get("suspect_anchor_count") or 0), 0)
    sel["candidate"] = "standing_collapse_later"
    sel["collapse_audit"] = caudit
    sel["whisper_detection_claim"] = False
    sel["whisper_coverage_measurable"] = \
        caudit["whisper_coverage_measurable"]
    if caudit["collapse_risk"]:
        sel["whisper_status"] = caudit["whisper_status"]
        sel["review_flags"] = list(sel.get("review_flags", [])) + [{
            "type": "standing_collapse_false_islands_review",
            "start": 0.0, "end": audit.get("duration_s"),
            "action": "propose_review",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "protected_from_silence_cut": True,
            "detection_claim": False,
            "evidence": caudit,
            "note": "جزر زائفة/انهيار قائم محتمل: تغطية همس "
                    "غير قابلة للقياس عند الخداع، لا ادعاء "
                    "كشف همس -47..-53، مراجعة بشرية"}]
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_collapse_later(samples, sr=SR, sel=None):
    prev = _prevmod()
    spans, meta = prev.propose_silence_cuts_extra_anchor(
        samples, sr)
    meta = dict(meta)
    audit = meta.get("island_audit") or {}
    caudit = collapse_audit(
        audit, int(audit.get("anchor_pool_count") or 0),
        int(audit.get("suspect_anchor_count") or 0), 0)
    meta["candidate"] = "standing_collapse_later"
    meta["collapse_audit"] = caudit
    meta["whisper_detection_claim"] = False
    meta["whisper_coverage_measurable"] = \
        caudit["whisper_coverage_measurable"]
    meta["auto_delete"] = False
    meta["auto_apply"] = False
    meta["needs_human_approval"] = True
    meta["proposals_only"] = True
    if meta.get("state") in ("review", "no_speech") \
            or caudit["collapse_severe"]:
        if caudit["collapse_severe"]:
            meta["state"] = "review"
            meta["collapse_cut_blocked"] = True
        spans = []
    for sp in spans:
        sp["auto_delete"] = False
        sp["auto_apply"] = False
        sp["needs_human_approval"] = True
    return spans, meta


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    prev = _prevmod()
    base = prev._prevmod()._safemod()._latermod()._prevmod() \
        ._adaptivemod()
    if argv and argv[0] in ("اختبار", "test"):
        spans, sel = propose_silence_cuts_collapse_later(
            np.zeros(48000), SR)
        checks = {"no_speech_no_cuts": spans == [],
                  "whisper_claim_false":
                      sel["whisper_detection_claim"] is False,
                  "proposals_only": sel["auto_delete"] is False
                  and sel["auto_apply"] is False}
        print(json.dumps({"checks": checks,
                          "passed": sum(checks.values()),
                          "total": len(checks)},
                         ensure_ascii=False))
        return 0 if all(checks.values()) else 1
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_collapse_later(x, sr),
                         ensure_ascii=False, indent=1,
                         default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_collapse_later(x, sr)
        print(json.dumps(
            {"state": sel["state"], "spans": spans,
             "collapse_audit": sel.get("collapse_audit"),
             "whisper_detection_claim": False,
             "whisper_coverage_measurable":
                 sel.get("whisper_coverage_measurable"),
             "auto_delete": False, "auto_apply": False},
            ensure_ascii=False, indent=1, default=str))
        return 0
    print("استعمال: اختبار | اختيار <wav> | صمت <wav>",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
