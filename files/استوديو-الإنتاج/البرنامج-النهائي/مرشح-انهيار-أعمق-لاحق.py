#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انهيار أعمق لاحق — فوق مرشح انهيار قائم لاحق (20/20).

حدود مكشوفة للسابق (بوابته صارت مكشوفة):
- peak_fan: مراسي 5<6 سطور فرفض الكل رغم 5 مراسي نظيفة
  منتظمة؛ الرفض الآمن صحيح ضد الاختلاق لكنه يهدر الجزء
  السليم القابل للإثبات.
- glob_dense: MAE 0.2642 لأن مراسي مدمجة تبدأ عند كلام
  زائف قصير قبل الجملة الحقيقية (أخطاء 1.13/0.66/0.71ث)؛
  تقسيم السابق للمدمجة كان عند الندرة فقط وبطول >=5.5ث.
- خداع الجزر: تغطية جزر ~0.46-0.57 حتى في حالات ذروة
  نظيفة نسبيًا، وعلم الخداع السابق أُطلق في 2/32 فقط فبقيت
  تغطية الهمس «قابلة للقياس» شكليًا في حالات ذروة.

مبادئ عامة أعمق (لا ضبط على بوابة محتجزة):
1) تقسيم مرساة مدمجة عند وادٍ طاقي عميق في كل مستويات
   الندرة: مرساة أطول بوضوح من المتوقع وam منخفض (أو
   طويلة جدًا) تُستبدل بقطعتيها إن كان وادي RMS بين
   25-75% منها أعمق من 0.55× أصغر ذروتي الجانبين وكل
   قطعة >=0.9ث؛ الـDP يختار القطعة بحجم الجملة سواء
   بدأت الحقيقية أولًا (زائف في الذيل) أو ثانيًا (زائف
   في الرأس). بلا وادٍ عميق تبقى المرساة كما هي.
2) إنقاذ جزئي آمن بدل رفض الكل: إن فشلت المحاذاة الكاملة
   (ندرة/هامش غموض 2.5/تحقق انهيار) يُشغَّل DP بتخطي
   سطر (عقوبة تخطٍّ وحد أدنى لدرجة وضع) فيضع فقط السطور
   ذات الأدلة، ثم تقليم غموض لكل سطر موضوع (منع مرساته:
   إن وضع البديل نفس السطر بعيدًا >0.75ث بهامش <2.5
   يُنقل السطر إلى unplaced_review ويُعاد الفحص)، وتحقق
   صارم (مشتبهة/زائدة/توافقية/فواصل لكل خطوة سطر).
   حد أدنى: >=3 سطور و>=40% من العادية وإلا رفض كامل
   معلن كما السابق. ضجيج/همس وحده: لا مراسي فلا وضع.
3) تدقيق خداع جزر v2 بدرجة مركبة قابلة للقياس: تغطية
   جزر وفجوة جزر/مراسي ونسبة مراسي/سطور ونسبة مشتبهة
   وأرضية احتكاك ومراسي متقاربة جدًا وعلم خداع السابق.
   درجة >=3 => تغطية همس غير قابلة للقياس معلنة؛
   درجة >=6 مع أرضية احتكاك >=-22dB أو انهيار شديد
   سابق => قص صمت صفر وحالة review. همس أخفت
   unplaced بلا ادعاء كشف إطلاقًا في كل الحالات.
اقتراحات فقط auto_delete/auto_apply=False، review/
no_speech بلا قص، ولا فرض افتراضي أبدًا من بيانات مركبة؛
--opt-in صريح فقط بمسار الدمج إن لزم (اسم مقترح:
انهيار-أعمق-لاحق).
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
SKIP_PEN = 5.0
TIMING_PEN_WEIGHT = 5.0  # لكل فاصل متوقع انحرافًا عن موضع السطر
MIN_PLACE_SCORE = 7.0
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40
SPLIT_PEN = 2.0
VALLEY_DEPTH_RATIO = 0.55
DECEPTION_UNMEASURABLE_SCORE = 3
DECEPTION_CUT_BLOCK_SCORE = 6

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
        _prev = _load("collapse_deeper_prev",
                      "مرشح-انهيار-قائم-لاحق.py")
    return _prev


def deception_audit_v2(island_audit, pool, suspect_count,
                       n_lines):
    """درجة خداع جزر مركبة من قياسات فقط؛ لا ادعاء همس."""
    prev = _prevmod()
    ca = prev.collapse_audit(
        island_audit, len(pool), suspect_count, n_lines)
    isl = ca["island_coverage_frac"]
    gap = ca["island_anchor_gap"]
    fric = ca["fric_floor_p50_db"]
    extra_ratio = (len(pool) / n_lines) if n_lines else None
    starts = sorted(float(z["start"]) for z in pool
                    if isinstance(z, dict) and "start" in z)
    near_dup = sum(1 for a, b in zip(starts, starts[1:])
                   if b - a < 1.0)
    score, reasons = 0, []
    if isl > 0.55:
        score += 2; reasons.append("تغطية جزر %.2f>0.55" % isl)
    elif isl > 0.45:
        score += 1; reasons.append("تغطية جزر %.2f>0.45" % isl)
    if gap > 0.35:
        score += 2; reasons.append("فجوة جزر/مراسي %.2f" % gap)
    elif gap > 0.20:
        score += 1; reasons.append("فجوة جزر/مراسي %.2f" % gap)
    if extra_ratio is not None and extra_ratio > 1.5:
        score += 2
        reasons.append("مراسي/سطور %.2f>1.5" % extra_ratio)
    elif extra_ratio is not None and extra_ratio > 1.25:
        score += 1
        reasons.append("مراسي/سطور %.2f>1.25" % extra_ratio)
    if ca["suspect_frac"] > 0.5:
        score += 2
        reasons.append("مشتبهة %.2f" % ca["suspect_frac"])
    elif ca["suspect_frac"] > 0.3:
        score += 1
        reasons.append("مشتبهة %.2f" % ca["suspect_frac"])
    if fric is not None and fric >= -14.0:
        score += 2
        reasons.append("أرضية احتكاك %.1fdB>=-14" % fric)
    elif fric is not None and fric >= -22.0:
        score += 1
        reasons.append("أرضية احتكاك %.1fdB>=-22" % fric)
    if near_dup >= 2:
        score += 1
        reasons.append("مراسي متقاربة %d" % near_dup)
    if ca["coverage_deception_risk"]:
        score += 2; reasons.append("علم خداع سابق")
    if ca["collapse_severe"]:
        score += 2; reasons.append("انهيار شديد سابق")
    measurable = score < DECEPTION_UNMEASURABLE_SCORE
    cut_block = bool(ca["collapse_severe"] or (
        score >= DECEPTION_CUT_BLOCK_SCORE
        and fric is not None and fric >= -22.0))
    out = dict(ca)
    out.update({
        "deception_score_v2": score,
        "deception_reasons_v2": reasons,
        "extra_anchor_ratio": round(extra_ratio, 3)
        if extra_ratio is not None else None,
        "near_duplicate_anchors": near_dup,
        "whisper_coverage_measurable": measurable,
        "whisper_detection_claim": False,
        "deception_cut_block": cut_block,
        "collapse_risk": bool(ca["collapse_risk"] or score >= 3),
    })
    return out


def _valley_split(z, samples, sr, median_expected=3.0):
    """قطعتا مرساة مدمجة عند وادٍ عميق، أو None."""
    start, end = float(z["start"]), float(z["end"])
    dur = end - start
    x = np.asarray(samples, dtype=np.float64)
    hop = max(1, int(0.05 * sr))
    seg = x[int(start * sr):int(end * sr)]
    frames = [float(np.sqrt(np.mean(seg[i:i + hop] ** 2)))
              for i in range(0, max(1, len(seg) - hop), hop)]
    if len(frames) < 16:
        return None
    env = np.convolve(np.array(frames), np.ones(5) / 5,
                      mode="same")
    lo = int(0.25 * len(env)); hi = int(0.75 * len(env))
    vi = lo + int(np.argmin(env[lo:hi]))
    left_peak = float(np.max(env[:vi])) if vi else 0.0
    right_peak = float(np.max(env[vi:])) if vi < len(env) else 0.0
    if min(left_peak, right_peak) <= 0:
        return None
    if env[vi] > VALLEY_DEPTH_RATIO * min(left_peak,
                                          right_peak):
        return None
    cut = start + vi * 0.05
    if cut - start < 0.9 or end - cut < 0.9:
        return None
    piece_durs = sorted([cut - start, end - cut])
    # شكل واضح فقط: قطعة زائدة قصيرة + قطعة بحجم جملة؛
    # غير ذلك قد يكون وقفة داخل جملة حقيقية فلا تقسيم
    if not (piece_durs[0] < 0.60 * median_expected
            and 0.70 * median_expected <= piece_durs[1]
            <= 1.35 * median_expected):
        return None
    pieces = []
    for a, b in ((start, cut), (cut, end)):
        p = dict(z)
        p["start"] = round(a, 3); p["end"] = round(b, 3)
        p["split_piece"] = True
        p["valley_split"] = True
        p["split_of"] = [round(start, 3), round(end, 3)]
        ea = dict(p.get("extra_anchor") or {})
        ea["dur_s"] = round(b - a, 3)
        # القطعة لم تعد مدمجة بذاتها؛ لا إرث لوسم الدمج
        if ea.get("merged_suspect"):
            ea["merged_suspect"] = False
            ea["label"] = "valley_split_piece"
        p["extra_anchor"] = ea
        pieces.append(p)
    return pieces


def build_pool_deeper(classified, words_count, samples, sr=SR):
    prev = _prevmod()
    pool, audit = prev.build_dp_pool(
        classified, words_count, samples, sr)
    median_expected = (audit.get("extra_anchor_audit") or {}) \
        .get("median_expected_s") or 3.0
    out, valley_splits = [], 0
    for z in pool:
        dur = float(z["end"]) - float(z["start"])
        ea = z.get("extra_anchor") or {}
        am = float(ea.get("am_strength") or 0.4)
        candidate = (
            not z.get("split_piece")
            and dur >= 3.8
            and dur > 1.45 * median_expected
            and (am < 0.28
                 or dur > 1.8 * median_expected))
        pieces = _valley_split(z, samples, sr,
                                   median_expected) \
            if candidate else None
        if pieces:
            valley_splits += 1
            out.extend(pieces)
        else:
            out.append(z)
    out.sort(key=lambda z: float(z["start"]))
    audit = dict(audit)
    audit["valley_split_count"] = valley_splits
    audit["dp_pool_count"] = len(out)
    return out, audit


def _partial_dp(words_count, pool, dur, forbidden=None):
    """DP تخطي سطر: يرجع ([(سطر, مرساة)], درجة)."""
    prev = _prevmod()
    n, m = len(words_count), len(pool)
    if n == 0 or m == 0:
        return [], float("-inf")
    span_lo = float(pool[0]["start"])
    span = max(float(pool[-1]["end"]) - span_lo, 1e-9)
    expected_interval = max(dur / max(n, 1), 1.0)
    ams = [float((z.get("features") or {}).get("am_strength")
                 or 0.4) for z in pool
           if not (z.get("extra_anchor") or {}).get(
               "merged_suspect")]
    am_median = float(statistics.median(ams)) if ams else None
    scores = []
    for i in range(n):
        row = []
        expected_start = dur * (i + 0.5) / max(n, 1)
        for j in range(m):
            sc = prev._score(i, pool[j], words_count, span_lo,
                             span, n, am_median)
            if sc is not None:
                # هوية السطر زمنيًا: بلا هذه الأولوية قد
                # ينزلق الإسناد الجزئي سطرًا كاملًا
                sc -= min(15.0, TIMING_PEN_WEIGHT * abs(
                    float(pool[j]["start"]) - expected_start)
                    / expected_interval)
            row.append(sc)
        scores.append(row)
    NEG = float("-inf")
    # dp[i][j]: آخر موضوع هو السطر i بالمرساة j
    dp = [[NEG] * m for _ in range(n)]
    bt = [[None] * m for _ in range(n)]
    for i in range(n):
        for j in range(m):
            if j == forbidden or scores[i][j] is None \
                    or scores[i][j] < MIN_PLACE_SCORE:
                continue
            best = scores[i][j] - SKIP_PEN * i
            best_bt = None
            for pi in range(i):
                for pj in range(j):
                    if dp[pi][pj] == NEG:
                        continue
                    gap = float(pool[j]["start"]) - float(
                        pool[pj]["start"])
                    if gap <= 0:
                        continue
                    steps = i - pi
                    pen = prev.GAP_PEN_WEIGHT * min(
                        prev.GAP_PEN_CAP,
                        max(0.0, abs(math.log(
                            gap / (expected_interval * steps)))
                            - prev.GAP_FREE_LOG))
                    val = (dp[pi][pj]
                           - SKIP_PEN * (steps - 1)
                           - pen + scores[i][j])
                    if val > best:
                        best, best_bt = val, (pi, pj)
            dp[i][j], bt[i][j] = best, best_bt
    best_total, best_state = -SKIP_PEN * n, None
    for i in range(n):
        for j in range(m):
            if dp[i][j] == NEG:
                continue
            total = dp[i][j] - SKIP_PEN * (n - 1 - i)
            if total > best_total:
                best_total, best_state = total, (i, j)
    if best_state is None:
        return [], best_total
    pairs, state = [], best_state
    while state is not None:
        i, j = state
        pairs.append((i, j))
        state = bt[i][j]
    pairs.reverse()
    return pairs, best_total


def verify_partial(pairs, pool, dur, n_lines):
    prev = _prevmod()
    chosen = [pool[j] for _i, j in pairs]
    reasons = []
    if len(pairs) < min(MIN_PLACED, n_lines):
        reasons.append("موضوع %d<حد أدنى" % len(pairs))
    if n_lines and len(pairs) / n_lines < MIN_PLACED_FRAC:
        reasons.append("نسبة موضوع %.2f<%.2f"
                       % (len(pairs) / n_lines,
                          MIN_PLACED_FRAC))
    suspect_frac = (sum(1 for z in chosen
                        if z.get("rescued_suspect"))
                    / len(chosen)) if chosen else 0
    extra_count = sum(1 for z in chosen
                      if (z.get("extra_anchor") or {}).get(
                          "extra_suspect"))
    harms = [float((z.get("features") or {}).get(
        "harmonicity") or 0.0) for z in chosen]
    mean_harm = float(np.mean(harms)) if harms else 0.0
    norm_intervals = []
    for (i1, j1), (i2, j2) in zip(pairs, pairs[1:]):
        norm_intervals.append(
            (float(pool[j2]["start"])
             - float(pool[j1]["start"])) / max(i2 - i1, 1))
    cv = med = None
    if len(norm_intervals) >= 3 \
            and np.mean(norm_intervals) > 0:
        cv = float(np.std(norm_intervals)
                   / np.mean(norm_intervals))
        med = float(np.median(norm_intervals))
    expected_interval = dur / max(n_lines, 1)
    if suspect_frac > prev.MAX_CHOSEN_SUSPECT_FRAC:
        reasons.append("مشتبهة مختارة %.2f" % suspect_frac)
    if extra_count >= 2:
        reasons.append("زائدة مختارة %d>=2" % extra_count)
    if len(chosen) >= 4 \
            and mean_harm < prev.MIN_CHOSEN_MEAN_HARM:
        reasons.append("توافقية متوسطة %.2f" % mean_harm)
    if cv is not None and cv > prev.MAX_INTERVAL_CV:
        reasons.append("تشتت فواصل CV %.2f" % cv)
    if med is not None and not (
            0.40 * expected_interval <= med
            <= 2.4 * expected_interval):
        reasons.append("وسيط فاصل/خطوة %.1f خارج متوقع %.1f"
                       % (med, expected_interval))
    return (not reasons), reasons, {
        "placed_count": len(pairs),
        "placed_frac": round(len(pairs) / n_lines, 3)
        if n_lines else 0,
        "chosen_suspect_frac": round(suspect_frac, 3),
        "chosen_extra_count": extra_count,
        "chosen_mean_harmonicity": round(mean_harm, 3),
        "interval_cv": round(cv, 3) if cv is not None else None,
        "median_interval_per_step_s":
            round(med, 3) if med is not None else None,
        "expected_interval_s": round(expected_interval, 3)}


def _prune_ambiguous(pairs, words_count, pool, dur):
    """تقليم سطر موضوع غامض واحدًا واحدًا حتى الثبات."""
    pruned = []
    pairs = list(pairs)
    # حد زمني: تقليم لكل سطر فقط عند حجم معقول
    if len(words_count) * len(pool) > 900:
        return pairs, pruned
    while len(pairs) > 1:
        _best_pairs, best = _partial_dp(words_count, pool, dur)
        worst = None  # (هامش, سطر)
        placed = dict(pairs)
        for i, j in pairs:
            alt_pairs, alt = _partial_dp(
                words_count, pool, dur, forbidden=j)
            alt_placed = dict(alt_pairs)
            if i not in alt_placed:
                continue
            shift = abs(float(pool[alt_placed[i]]["start"])
                        - float(pool[j]["start"]))
            if shift <= 0.75:
                continue
            margin = best - alt
            if margin < AMBIGUITY_MARGIN and (
                    worst is None or margin < worst[0]):
                worst = (margin, i)
        if worst is None:
            break
        pruned.append({"line_index": worst[1],
                       "ambiguity_margin": round(worst[0], 3),
                       "status": "unplaced_review",
                       "detection_claim": False})
        pairs = [(i, j) for i, j in pairs if i != worst[1]]
        # إعادة وضع الباقي بلا السطر المقلم: إبقاء مراسيه
        # كما هي (لا إعادة إسناد قد تنقل سطرًا سليمًا)
        if not pairs:
            break
    return pairs, pruned


def align_collapse_deeper(lines, samples, sr=SR):
    prev = _prevmod()
    gprev = prev._prevmod()._prevmod()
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
        "note": "همس أخفت: لا توقيت مختلق ولا ادعاء كشف، "
                "مراجعة بشرية"} for i in whisper_idx]
    words_count = [max(1, len(norm[i]["text"].split()))
                   for i in normal_idx]
    pool, pool_audit = build_pool_deeper(
        classified, words_count, x, sr)
    daudit = deception_audit_v2(
        audit, pool, pool_audit["suspect_count"],
        len(normal_idx))
    base = {"method": "global_collapse_deeper_partial",
            "candidate": "standing_collapse_deeper_later",
            "island_audit": audit,
            "collapse_audit": daudit,
            "deception_audit_v2": daudit,
            "pool_audit": {k: v for k, v in pool_audit.items()
                           if k != "extra_anchor_audit"},
            "extra_anchor_audit":
                pool_audit["extra_anchor_audit"],
            "anchors": pool,
            "event_suspect_anchors": [
                z for z in classified if z["event_suspect"]],
            "whisper_detection_claim": False,
            "whisper_coverage_measurable":
                daudit["whisper_coverage_measurable"],
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "proposals_only": True}

    def rejected(reason, margin=None, verify=None,
                 pruned=None):
        return [], {**base, "alignment_rejected": True,
                    "partial_alignment": False,
                    "placed_count": 0,
                    "placed_frac": 0.0,
                    "rejection_reason": reason,
                    "ambiguity_margin": margin,
                    "verify": verify,
                    "pruned_ambiguous": pruned or [],
                    "unplaced_lines": unplaced_whisper + [{
                        "sent": i, "kind": norm[i]["kind"],
                        "status": "unplaced_review",
                        "detection_claim": False}
                        for i in normal_idx]}

    if not normal_idx:
        return rejected("لا سطور عادية: همس/ضجيج وحده، "
                        "رفض آمن")
    # 1) محاولة كاملة كما السابق (مع تقسيم الوادي)
    full_pairs, full_margin, full_reason = None, None, None
    chosen_idx, best = prev._dp_gap(words_count, pool, dur)
    if chosen_idx is None:
        full_reason = ("مراسي %d < سطور %d أو أدلة غير كافية"
                       % (len(pool), len(normal_idx)))
    else:
        second = float("-inf")
        chosen_starts = [float(pool[i]["start"])
                         for i in chosen_idx]
        for idx in chosen_idx:
            alt_idx, alt = prev._dp_gap(
                words_count, pool, dur, forbidden=idx)
            if alt_idx is None:
                continue
            if max(abs(float(pool[a]["start"]) - b)
                   for a, b in zip(alt_idx,
                                   chosen_starts)) <= 0.75:
                continue
            second = max(second, alt)
        full_margin = best - second \
            if second != float("-inf") else None
        if full_margin is not None \
                and full_margin < AMBIGUITY_MARGIN:
            full_reason = ("هامش غموض %.2f<%.2f"
                           % (full_margin, AMBIGUITY_MARGIN))
        else:
            chosen = [pool[i] for i in chosen_idx]
            ok, vreasons, _v = prev.verify_chosen(chosen, dur)
            if not ok:
                full_reason = ("تحقق انهيار فشل: "
                               + "؛ ".join(vreasons))
            else:
                full_pairs = list(enumerate(chosen_idx))
    pruned = []
    if full_pairs is not None:
        pairs, partial = full_pairs, False
        margin = full_margin
    else:
        # 2) إنقاذ جزئي آمن
        pairs, _score_total = _partial_dp(
            words_count, pool, dur)
        pairs, pruned = _prune_ambiguous(
            pairs, words_count, pool, dur)
        ok, vreasons, verify = verify_partial(
            pairs, pool, dur, len(normal_idx))
        if not ok:
            return rejected(
                "كاملة فشلت (%s) وجزئية رُفضت: %s"
                % (full_reason, "؛ ".join(vreasons)),
                round(full_margin, 3)
                if full_margin is not None else None,
                verify, pruned)
        partial = len(pairs) < len(normal_idx)
        margin = full_margin
    ok, vreasons, verify = verify_partial(
        pairs, pool, dur, len(normal_idx))
    if not ok:
        return rejected("تحقق نهائي فشل: "
                        + "؛ ".join(vreasons),
                        None, verify, pruned)
    placed_lines = {i for i, _j in pairs}
    words = []
    for line_i, anchor_j in pairs:
        sent_i = normal_idx[line_i]
        anchor = pool[anchor_j]
        toks = norm[sent_i]["text"].split()
        weights = np.array([max(2, len(t)) for t in toks],
                           dtype=float)
        start = float(anchor["start"])
        end = float(anchor["end"])
        ea = anchor.get("extra_anchor") or {}
        if ea.get("merged_suspect") \
                and not anchor.get("split_piece"):
            exp = prev._prevmod()._expected(len(toks))
            end = start + min(end - start,
                              max(exp * 1.15, exp + 0.3))
        edges = start + np.concatenate(
            [[0], np.cumsum(weights) / weights.sum()]) \
            * (end - start)
        for k, tok in enumerate(toks):
            words.append({
                "word": tok, "sent": sent_i, "kind": "normal",
                "start": round(float(edges[k]), 3),
                "end": round(float(edges[k + 1]), 3),
                "confidence": 0.55,
                "source": "global_collapse_deeper_partial",
                "anchor_label": ea.get("label"),
                "rescued_suspect": bool(
                    anchor.get("rescued_suspect")),
                "auto_delete": False, "auto_apply": False})
    words.sort(key=lambda w: w["start"])
    unplaced_normal = [{
        "sent": normal_idx[i], "kind": "normal",
        "status": "unplaced_review",
        "detection_claim": False,
        "note": "سطر لم يثبت موضعه بأمان: مراجعة بشرية، "
                "بلا قص"}
        for i in range(len(normal_idx))
        if i not in placed_lines]
    return words, {**base, "alignment_rejected": False,
                   "partial_alignment": bool(partial),
                   "placed_count": len(pairs),
                   "placed_frac": verify["placed_frac"],
                   "ambiguity_margin":
                       round(margin, 3) if margin is not None
                       else None,
                   "full_rejection_reason": full_reason,
                   "chosen_anchors": [pool[j] for _i, j in pairs],
                   "chosen_pairs": pairs,
                   "pruned_ambiguous": pruned,
                   "verify": verify,
                   "unplaced_lines":
                       unplaced_whisper + unplaced_normal,
                   "note": "محاذاة أعمق: تقسيم مدمجة بوادٍ "
                           "وإنقاذ جزئي آمن عند فشل الكاملة؛ "
                           "همس أخفت unplaced بلا ادعاء كشف"}


def select_vad_collapse_deeper(samples, sr=SR):
    prev = _prevmod()
    sel = dict(prev.select_vad_collapse_later(samples, sr))
    audit = sel.get("island_audit") or {}
    pool_count = int(audit.get("anchor_pool_count") or 0)
    # pool تقريبي للتدقيق: عدد فقط بلا مراسي مفصلة هنا
    daudit = deception_audit_v2(
        audit, [{}] * pool_count,
        int(audit.get("suspect_anchor_count") or 0), 0)
    sel["candidate"] = "standing_collapse_deeper_later"
    sel["collapse_audit"] = daudit
    sel["deception_audit_v2"] = daudit
    sel["whisper_detection_claim"] = False
    sel["whisper_coverage_measurable"] = \
        daudit["whisper_coverage_measurable"]
    if daudit["deception_score_v2"] >= \
            DECEPTION_UNMEASURABLE_SCORE:
        sel["review_flags"] = list(
            sel.get("review_flags", [])) + [{
                "type": "false_island_deception_v2_review",
                "start": 0.0, "end": audit.get("duration_s"),
                "action": "propose_review",
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True,
                "protected_from_silence_cut": True,
                "detection_claim": False,
                "evidence": daudit,
                "note": "خداع جزر زائفة محتمل بدرجة مركبة: "
                        "تغطية همس غير قابلة للقياس، لا "
                        "ادعاء كشف همس أخفت، مراجعة بشرية"}]
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_collapse_deeper(samples, sr=SR,
                                         sel=None):
    prev = _prevmod()
    spans, meta = prev.propose_silence_cuts_collapse_later(
        samples, sr)
    meta = dict(meta)
    audit = meta.get("island_audit") or {}
    pool_count = int(audit.get("anchor_pool_count") or 0)
    daudit = deception_audit_v2(
        audit, [{}] * pool_count,
        int(audit.get("suspect_anchor_count") or 0), 0)
    meta["candidate"] = "standing_collapse_deeper_later"
    meta["collapse_audit"] = daudit
    meta["deception_audit_v2"] = daudit
    meta["whisper_detection_claim"] = False
    meta["whisper_coverage_measurable"] = \
        daudit["whisper_coverage_measurable"]
    meta["auto_delete"] = False
    meta["auto_apply"] = False
    meta["needs_human_approval"] = True
    meta["proposals_only"] = True
    if meta.get("state") in ("review", "no_speech") \
            or daudit["deception_cut_block"]:
        if daudit["deception_cut_block"]:
            meta["state"] = "review"
            meta["deception_cut_blocked"] = True
        spans = []
    for sp in spans:
        sp["auto_delete"] = False
        sp["auto_apply"] = False
        sp["needs_human_approval"] = True
    return spans, meta


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    prev = _prevmod()
    base = prev._prevmod()._prevmod()._safemod() \
        ._latermod()._prevmod()._adaptivemod()
    if argv and argv[0] in ("اختبار", "test"):
        spans, sel = propose_silence_cuts_collapse_deeper(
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
    if argv and argv[0] in ("اختيار", "select") \
            and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_collapse_deeper(x, sr),
                         ensure_ascii=False, indent=1,
                         default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") \
            and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_collapse_deeper(
            x, sr)
        print(json.dumps(
            {"state": sel["state"], "spans": spans,
             "deception_audit_v2":
                 sel.get("deception_audit_v2"),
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
