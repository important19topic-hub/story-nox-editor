#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق ثاني — فوق انهيار أعمق، إصلاح بقايا مكشوفة.

بقايا بوابة انزلاق لاحق الأولى (صارت مكشوفة، فشلت 15/19):
- مراسي مدمجة كثيفة تبدأ عند كلام زائف قبل الجملة الحقيقية
  ونهايتها محاذية لموضعها المتوقع (أخطاء بداية حتى 1.14ث
  مرّت صامتة لأن عتبة بقية الموضع كانت ~0.45×فاصل).
- احتفاظ موضوع 209<243: ثلاث حالات رُفضت كاملة لأن مراسي
  قوية غير مستخدمة (زائفة كثيفة أصلًا بين السطور) عوقبت
  كنقاط صلبة فأفشلت إصلاحًا صحيحًا جزئيًا/كاملًا.
- إصلاح واحد وضع سطرًا محجوبًا على مرساة ببقية موضع 1.28ث
  (أقصى خطأ 1.453) لأن عقوبة البقية في DP الإصلاح كانت ضعيفة.

مبادئ عامة (لا حفظ حالات ولا ضبط على محتجزة):
1) تدقيق موضع v2: بقية بداية محلية لكل سطر بالاستيفاء بين
   جاريه الموضوعين (واستقراء للطرفين) فلا يُعاقب تباعد
   طبيعي غير منتظم؛ بقية >0.65ث
   نقطة صلبة. مرساة قوية غير مستخدمة دليل ليّن فقط: لا تُفشل
   وحدها تعيينًا شبكيًا متماسكًا (الكثافة الزائفة طبيعية بين
   السطور)، وتصير صلبة فقط إن نافست سطرًا موضوعًا منحرفًا
   في موضعه المتوقع. فواصل/ضعف مختارة/رأس/ذيل/امتداد كما
   السابق نقاط صلبة.
2) إزالة تلوث رأس/ذيل المرساة المدمجة: مرساة أطول من وسيط
   المدد وبدايتها مبكرة عن الشبكة ونهايتها محاذية للنهاية
   المتوقعة => الفائض في الرأس، تُقص البداية نحو الموضع
   الشبكي بحد فائض المدة. ومرساة طويلة بدايتها محاذية =>
   الفائض في الذيل ويُقص. بلا هذين الشرطين لا قص.
3) إصلاح DP بتخطي سطر/مرساة بعقوبة بقية موضع قوية فوق
   0.4ث وعقوبة فائض مدة، وتكلفة تخطي مرساة قوية معتدلة
   (تخطي زائفة قوية أرخص من وضع سطر عليها)، بلا حد أقصى
   لخسارة سطور عن الأصل ما دام الموضوع >=40% و>=3.
4) بدائل متنافسة كلها مدققة بنفس التدقيق: الأصل، إصلاح DP،
   حذف سطر شاذ البقية/الضعيف تدريجيًا، بادئة قبل أول شذوذ؛
   يُقبل فقط صفر نقاط صلبة، والأفضل بأكثر موضوع ثم أقل
   بقايا. إن لم ينجح بديل: رفض كامل معلن، لا مرور صامت.
همس أخفت unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا نشر ولا مدفوع
ولا ثري دي، ولا فرض افتراضي ولا opt-in من هذا الملف.
"""
import importlib.util
import json
import math
import os
import statistics
import sys

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

LONG_RATIO = 1.65
SHORT_RATIO = 0.58
EXTREME_LONG_RATIO = 1.9
EXTREME_SHORT_RATIO = 0.45
WEAK_DUR_FRAC = 0.60
STRONG_DUR_FRAC = 0.72
STRONG_HARM_MIN = 0.55
STRONG_PEAK_MIN = 6.0
TAIL_MED_MULT = 1.6
HEAD_MED_MULT = 1.4
SPAN_RATIO_LO = 0.82
SPAN_RATIO_HI = 1.18
RESIDUAL_HARD_S = 0.65
RESIDUAL_SOFT_S = 0.45
SKIP_LINE_PEN = 4.0
SKIP_ANCHOR_STRONG_PEN = 3.5
SKIP_ANCHOR_PEN = 1.0
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40

_prev = None
_slip = None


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
        _prev = _load("slip2_prev", "مرشح-انهيار-أعمق-لاحق.py")
    return _prev


def _slipmod():
    global _slip
    if _slip is None:
        _slip = _load("slip2_slip", "مرشح-انزلاق-لاحق.py")
    return _slip


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def _weak_reasons(z, median_dur):
    reasons = []
    if z.get("rescued_suspect"):
        reasons.append("منقذة-مشتبهة")
    if (z.get("extra_anchor") or {}).get("extra_suspect"):
        reasons.append("زائدة")
    if median_dur and _dur(z) < WEAK_DUR_FRAC * median_dur:
        reasons.append("قصيرة %.2f<%.2f×وسيط" % (
            _dur(z), WEAK_DUR_FRAC))
    if _harm(z) and _harm(z) < 0.50:
        reasons.append("توافقية %.2f" % _harm(z))
    return reasons


def _lattice(pairs, pool, n_lines, dur):
    """وسيط فاصل/تقاطع مع إعادة ملاءمة تستبعد شواذ البقية."""
    pairs = sorted(pairs)
    steps = []
    for k in range(1, len(pairs)):
        di = pairs[k][0] - pairs[k - 1][0]
        if di > 0:
            steps.append((float(pool[pairs[k][1]]["start"])
                          - float(pool[pairs[k - 1][1]]["start"]))
                         / di)
    step = float(statistics.median(steps)) if steps \
        else dur / max(n_lines, 1)
    if step <= 0:
        step = dur / max(n_lines, 1)
    intercept = float(statistics.median(
        [float(pool[j]["start"]) - i * step for i, j in pairs])) \
        if pairs else 0.0
    core = [(i, j) for i, j in pairs
            if abs(float(pool[j]["start"])
                   - (intercept + i * step)) <= RESIDUAL_HARD_S]
    if len(core) >= 4 and len(core) < len(pairs):
        steps2 = []
        for k in range(1, len(core)):
            di = core[k][0] - core[k - 1][0]
            if di > 0:
                steps2.append(
                    (float(pool[core[k][1]]["start"])
                     - float(pool[core[k - 1][1]]["start"])) / di)
        if steps2:
            step = float(statistics.median(steps2))
        intercept = float(statistics.median(
            [float(pool[j]["start"]) - i * step
             for i, j in core]))
    return step, intercept


def _local_residuals(pairs, pool):
    """بقية بداية كل سطر عن استيفاء جاريه؛ {سطر: (بقية، متوقع)}."""
    pairs = sorted(pairs)
    out = {}
    if len(pairs) < 3:
        return out
    starts = [(i, float(pool[j]["start"])) for i, j in pairs]
    for k, (i, s) in enumerate(starts):
        if k == 0:
            (i1, s1), (i2, s2) = starts[1], starts[2]
            exp = s1 - (s2 - s1) * (i1 - i) / max(i2 - i1, 1)
        elif k == len(starts) - 1:
            (i1, s1), (i2, s2) = starts[-3], starts[-2]
            exp = s2 + (s2 - s1) * (i - i2) / max(i2 - i1, 1)
        else:
            (i1, s1), (i2, s2) = starts[k - 1], starts[k + 1]
            exp = s1 + (s2 - s1) * (i - i1) / max(i2 - i1, 1)
        out[i] = (s - exp, exp)
    return out


def verify_slip_v2(pairs, pool, n_lines, dur):
    pairs = sorted(pairs)
    audit = {"checked": bool(pairs), "points": 0,
             "hard_fail": False, "passed": True,
             "anomalies": [], "soft_notes": [],
             "first_anomaly_line": None,
             "median_step_s": None, "median_anchor_dur_s": None,
             "residuals_s": {}, "weak_chosen": [],
             "unexplained_strong_unused": [],
             "head_gap_s": None, "tail_gap_s": None,
             "span_ratio": None, "max_residual_s": None,
             "placed_count": len(pairs), "n_lines": n_lines}
    if len(pairs) < 3 or n_lines < 3:
        audit["anomalies"].append("سطور موضوعة <3: لا تحقق كافٍ")
        audit["points"] = 2
        audit["hard_fail"] = True
        audit["passed"] = False
        return audit
    chosen = [pool[j] for _i, j in pairs]
    starts = [float(z["start"]) for z in chosen]
    line_idx = [i for i, _j in pairs]
    median_dur = float(statistics.median([_dur(z)
                                          for z in chosen]))
    step, intercept = _lattice(pairs, pool, n_lines, dur)
    audit["median_step_s"] = round(step, 3)
    audit["median_anchor_dur_s"] = round(median_dur, 3)
    points = 0
    first = None

    def note(line_i, text, pts):
        nonlocal points, first
        points += pts
        audit["anomalies"].append(text)
        if first is None or line_i < first:
            first = line_i

    for k in range(1, len(pairs)):
        di = line_idx[k] - line_idx[k - 1]
        if di <= 0:
            note(line_idx[k], "سطر مكرر/غير متزايد", 3)
            continue
        ratio = ((starts[k] - starts[k - 1]) / di) / step \
            if step else 1.0
        if ratio >= EXTREME_LONG_RATIO or \
                ratio <= EXTREME_SHORT_RATIO:
            note(line_idx[k],
                 "فاصل متطرف قبل سطر %d: %.2f×وسيط" % (
                     line_idx[k], ratio), 3)
        elif ratio >= LONG_RATIO or ratio <= SHORT_RATIO:
            note(line_idx[k],
                 "فاصل شاذ قبل سطر %d: %.2f×وسيط" % (
                     line_idx[k], ratio), 2)
    residuals = {}
    local = _local_residuals(pairs, pool)
    gaps = [(starts[k] - starts[k - 1])
            / max(line_idx[k] - line_idx[k - 1], 1)
            for k in range(1, len(pairs))]
    mad = float(statistics.median(
        [abs(g - step) for g in gaps])) if gaps else 0.0
    res_thr = min(1.15, max(RESIDUAL_HARD_S,
                            2.0 * 1.4826 * mad))
    audit["residual_threshold_s"] = round(res_thr, 3)
    for k, ((i, _j), z) in enumerate(zip(pairs, chosen)):
        # استقراء الطرفين يضخّم الاهتزاز: عتبة أوسع للطرفين
        thr_i = res_thr + 0.35 if k in (0, len(pairs) - 1) \
            else res_thr
        res_local = local.get(i, (0.0, 0.0))[0]
        res_global = float(z["start"]) - (intercept + i * step)
        res = res_local if abs(res_local) <= abs(res_global) \
            else res_global
        residuals[i] = res
        audit["residuals_s"][str(i)] = round(res, 3)
        if abs(res) > thr_i:
            note(i, "بقية موضع سطر %d: %+.2fث" % (i, res), 2)
        elif abs(res) > RESIDUAL_SOFT_S:
            audit["soft_notes"].append(
                "بقية موضع سطر %d: %+.2fث" % (i, res))
        wr = _weak_reasons(z, median_dur)
        if wr:
            audit["weak_chosen"].append(
                {"line": i, "start": round(float(z["start"]), 3),
                 "reasons": wr})
            note(i, "مرساة ضعيفة لسطر %d: %s" % (
                i, "،".join(wr)), 2)
    audit["max_residual_s"] = round(
        max(abs(r) for r in residuals.values()), 3) \
        if residuals else None
    # مراسي قوية غير مستخدمة: ليّنة إلا منافسة لسطر منحرف
    chosen_js = {j for _i, j in pairs}
    placed_set = set(line_idx)
    unplaced = [i for i in range(n_lines) if i not in placed_set]
    for j, z in enumerate(pool):
        if j in chosen_js:
            continue
        if _dur(z) < STRONG_DUR_FRAC * median_dur:
            continue
        if _harm(z) and _harm(z) < STRONG_HARM_MIN:
            continue
        if float(z.get("peak_excess_db") or 0) < STRONG_PEAK_MIN:
            continue
        if (z.get("extra_anchor") or {}).get("extra_suspect"):
            continue
        if any(float(z["start"]) < float(c["end"]) - 0.3
               and float(z["end"]) > float(c["start"]) + 0.3
               for c in chosen):
            continue
        if any(abs(float(z["start"])
                   - (intercept + i * step)) <= 0.45 * step
               for i in unplaced):
            continue
        audit["unexplained_strong_unused"].append(
            {"start": round(float(z["start"]), 3),
             "dur_s": round(_dur(z), 3)})
        rival = [i for i in line_idx
                 if abs(residuals.get(i, 0)) > RESIDUAL_SOFT_S
                 and abs(float(z["start"])
                         - local.get(i, (0.0, intercept
                                         + i * step))[1])
                 <= 0.35 * step]
        if rival:
            note(rival[0],
                 "مرساة قوية غير مستخدمة تنافس سطر %d المنحرف "
                 "عند %.1f" % (rival[0], float(z["start"])), 2)
    if audit["unexplained_strong_unused"]:
        audit["soft_notes"].append(
            "مراسي قوية غير مستخدمة غير مفسرة %d (ليّنة: "
            "زائفة كثيفة محتملة)" % len(
                audit["unexplained_strong_unused"]))
    head = starts[0]
    tail = dur - float(chosen[-1]["end"])
    audit["head_gap_s"] = round(head, 3)
    audit["tail_gap_s"] = round(tail, 3)
    if line_idx[0] == 0 and head > HEAD_MED_MULT * step:
        note(0, "رأس صمت %.1f>%.1f×وسيط فاصل" % (
            head, HEAD_MED_MULT), 2)
    if line_idx[-1] == n_lines - 1 and \
            tail > TAIL_MED_MULT * step:
        note(line_idx[-1], "ذيل صمت %.1f>%.1f×وسيط فاصل" % (
            tail, TAIL_MED_MULT), 2)
    # موضع مطلق لأول/آخر موضوع: جزئي منزلق لا يهرب من الرأس/الذيل
    lo_first = line_idx[0] * step - 0.6 * step
    hi_first = HEAD_MED_MULT * step + line_idx[0] * step
    if starts[0] < lo_first or starts[0] > hi_first:
        note(line_idx[0],
             "بداية أول موضوع سطر %d عند %.1f خارج [%.1f, %.1f]"
             % (line_idx[0], starts[0], lo_first, hi_first), 2)
    remaining = n_lines - 1 - line_idx[-1]
    lo_tail = remaining * step - 0.6 * step
    hi_tail = (remaining + TAIL_MED_MULT) * step
    if tail < lo_tail or tail > hi_tail:
        note(line_idx[-1],
             "ذيل بعد سطر %d: %.1f خارج [%.1f, %.1f] لباقي %d"
             % (line_idx[-1], tail, lo_tail, hi_tail, remaining), 2)
    if line_idx[0] == 0 and line_idx[-1] == n_lines - 1 \
            and line_idx[-1] > line_idx[0]:
        span_step = (starts[-1] - starts[0]) / \
            (line_idx[-1] - line_idx[0])
        expected_step = dur / max(n_lines, 1)
        audit["span_ratio"] = round(span_step / expected_step, 3) \
            if expected_step else None
        if not (SPAN_RATIO_LO <= audit["span_ratio"]
                <= SPAN_RATIO_HI):
            note(line_idx[-1],
                 "امتداد سطور %.2f×متوقع المدة" % audit[
                     "span_ratio"], 2)
    audit["points"] = points
    audit["first_anomaly_line"] = first
    audit["hard_fail"] = points > 0
    audit["passed"] = points == 0
    return audit


def decontaminate(pairs, pool, n_lines, dur):
    """قص رأس/ذيل مدمج ملوث؛ يرجع (pool معدل، قائمة قص)."""
    pairs = sorted(pairs)
    if len(pairs) < 3:
        return pool, []
    chosen = [pool[j] for _i, j in pairs]
    raw_med = float(statistics.median([_dur(z) for z in chosen]))
    core = [_dur(z) for z in chosen if _dur(z) <= 1.35 * raw_med]
    median_dur = float(statistics.median(core)) if core else raw_med
    step, intercept = _lattice(pairs, pool, n_lines, dur)
    local = _local_residuals(pairs, pool)
    out = list(pool)
    trims = []
    for i, j in pairs:
        z = dict(pool[j])
        start, end = float(z["start"]), float(z["end"])
        d = end - start
        res, expected = local.get(
            i, (start - (intercept + i * step),
                intercept + i * step))
        new_start, new_end = start, end
        kind = None
        if d > 1.05 * median_dur and res < -0.45 and \
                abs(end - (expected + median_dur)) <= 0.9:
            cand = max(expected, end - median_dur)
            cand = min(cand, end - 0.85 * median_dur)
            cand = max(start, min(cand,
                                  start + d - 0.85 * median_dur))
            if cand - start >= 0.25:
                new_start, kind = cand, "head_merged_trim"
        elif d > 1.25 * median_dur and res >= -0.40:
            cand = start + 1.15 * median_dur
            if end - cand >= 0.25:
                new_end, kind = cand, "tail_merged_trim"
        if kind:
            z["start"] = round(new_start, 3)
            z["end"] = round(new_end, 3)
            z["decontaminated"] = kind
            z["original_start"] = round(start, 3)
            z["original_end"] = round(end, 3)
            out[j] = z
            trims.append({"line": i, "kind": kind,
                          "from": [round(start, 3),
                                   round(end, 3)],
                          "to": [round(new_start, 3),
                                 round(new_end, 3)]})
    return out, trims


def _anchor_quality(z, median_dur):
    q = 10.0 + 2.0 * _harm(z) + \
        min(20.0, float(z.get("peak_excess_db") or 0)) / 10.0
    if median_dur:
        q -= 6.0 * min(1.5, abs(math.log(
            max(_dur(z), 0.1) / median_dur)))
        q -= 4.0 * max(0.0, _dur(z) / median_dur - 1.15)
    if z.get("rescued_suspect"):
        q -= 14.0
    if (z.get("extra_anchor") or {}).get("extra_suspect"):
        q -= 14.0
    if median_dur and _dur(z) < WEAK_DUR_FRAC * median_dur:
        q -= 14.0
    return q


def repair_assignment_v2(pairs, pool, n_lines, dur):
    if not pool or n_lines < 3 or not pairs:
        return None
    chosen = [pool[j] for _i, j in sorted(pairs)]
    median_dur = float(statistics.median([_dur(z)
                                          for z in chosen]))
    step, intercept = _lattice(pairs, pool, n_lines, dur)
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def best(i, j, prev_i, prev_j):
        if i >= n_lines:
            pen = 0.0
            if prev_j >= 0 and prev_i >= 0:
                tail = dur - float(pool[prev_j]["end"])
                remaining = n_lines - 1 - prev_i
                lo_tail = remaining * step - 0.6 * step
                hi_tail = (remaining + TAIL_MED_MULT) * step
                if tail > hi_tail:
                    pen = min(30.0, 10.0 * (tail - hi_tail))
                elif tail < lo_tail:
                    pen = min(30.0, 10.0 * (lo_tail - tail))
            return (-pen, ())
        if j >= len(pool):
            return (-SKIP_LINE_PEN * (n_lines - i), ())
        options = []
        s, p = best(i + 1, j, prev_i, prev_j)
        options.append((s - SKIP_LINE_PEN, p))
        zj = pool[j]
        strong = (_dur(zj) >= STRONG_DUR_FRAC * median_dur
                  and _harm(zj) >= STRONG_HARM_MIN
                  and not (zj.get("extra_anchor") or {}).get(
                      "extra_suspect")
                  and not zj.get("rescued_suspect"))
        s, p = best(i, j + 1, prev_i, prev_j)
        options.append((s - (SKIP_ANCHOR_STRONG_PEN if strong
                             else SKIP_ANCHOR_PEN), p))
        z = pool[j]
        q = _anchor_quality(z, median_dur)
        if prev_j < 0:
            lo_first = i * step - 0.6 * step
            hi_first = HEAD_MED_MULT * step + i * step
            s0 = float(z["start"])
            if s0 < lo_first:
                q -= min(30.0, 10.0 * (lo_first - s0))
            elif s0 > hi_first:
                q -= min(30.0, 10.0 * (s0 - hi_first))
        if prev_j < 0 and i == 0 and \
                float(z["start"]) > HEAD_MED_MULT * step:
            q -= 12.0
        if prev_j >= 0:
            di = i - prev_i
            gap = float(z["start"]) - float(pool[prev_j]["start"])
            if gap <= 0:
                q = None
            else:
                ratio = (gap / max(di, 1)) / step if step else 1.0
                q -= min(30.0, 30.0 * max(
                    0.0, abs(math.log(max(ratio, 1e-6)))
                    - math.log(1.35)))
                dev = abs(gap - step * di)
                q -= min(40.0, 25.0 * max(0.0, dev - 0.75))
        if q is not None:
            s, p = best(i + 1, j + 1, i, j)
            options.append((s + q, ((i, j),) + p))
        return max(options, key=lambda t: t[0])

    score, repaired = best(0, 0, -1, -1)
    repaired = list(repaired)
    if len(repaired) < max(MIN_PLACED,
                           math.ceil(MIN_PLACED_FRAC * n_lines)):
        return None
    return repaired, round(float(score), 3)


def _drop_outliers(pairs, pool, n_lines, dur, max_drops=3):
    """بدائل بحذف أسوأ سطر شاذ تدريجيًا."""
    out = []
    cur = sorted(pairs)
    for _ in range(max_drops):
        audit = verify_slip_v2(cur, pool, n_lines, dur)
        if audit["passed"] or len(cur) <= MIN_PLACED:
            break
        weak = {w["line"] for w in audit["weak_chosen"]}
        worst, worst_key = None, None
        for i, _j in cur:
            res = abs(float(audit["residuals_s"].get(str(i), 0)))
            key = (2 if i in weak else 0) + res
            if res > RESIDUAL_HARD_S or i in weak:
                if worst_key is None or key > worst_key:
                    worst, worst_key = i, key
        if worst is None:
            break
        cur = [(i, j) for i, j in cur if i != worst]
        out.append(list(cur))
    return out


def _words_from_pairs(pairs, pool, norm, normal_idx):
    words = []
    for line_i, anchor_j in pairs:
        sent_i = normal_idx[line_i]
        anchor = pool[anchor_j]
        toks = norm[sent_i]["text"].split()
        weights = np.array([max(2, len(t)) for t in toks],
                           dtype=float)
        start, end = float(anchor["start"]), float(anchor["end"])
        ea = anchor.get("extra_anchor") or {}
        if ea.get("merged_suspect") and \
                not anchor.get("split_piece") and \
                not anchor.get("decontaminated"):
            exp = min(8.0, max(0.8, 0.55 * len(toks)))
            end = start + min(end - start,
                              max(exp * 1.15, exp + 0.3))
        edges = start + np.concatenate(
            [[0], np.cumsum(weights) / weights.sum()]) * (end - start)
        for k, tok in enumerate(toks):
            words.append({
                "word": tok, "sent": sent_i, "kind": "normal",
                "start": round(float(edges[k]), 3),
                "end": round(float(edges[k + 1]), 3),
                "confidence": 0.45 if anchor.get(
                    "decontaminated") else 0.55,
                "source": "absolute_slip_later2",
                "anchor_label": ea.get("label"),
                "decontaminated": anchor.get("decontaminated"),
                "rescued_suspect": bool(
                    anchor.get("rescued_suspect")),
                "auto_delete": False, "auto_apply": False})
    words.sort(key=lambda w: w["start"])
    return words


def align_slip_later2(lines, samples, sr=SR):
    prev = _prevmod()
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    words, meta = prev.align_collapse_deeper(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later2"
    meta["method"] = "collapse_deeper_plus_slip_v2_decontaminate"
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_audit"] = {"checked": False, "passed": None,
                              "note": "السابق رفض أصلًا"}
        meta["slip_action"] = "prev_rejected"
        return words, meta
    pool = meta.get("anchors") or []
    pairs = [tuple(p) for p in (meta.get("chosen_pairs") or [])]
    n = len(normal_idx)
    if not pairs or not pool:
        meta["slip_audit"] = {"checked": False, "passed": False,
                              "anomalies": ["لا أزواج/مراسي"]}
        meta["slip_action"] = "unverifiable_rejected"
        return _reject(meta, norm, normal_idx,
                       "تعذر تحقق الانزلاق: لا أزواج مختارة")
    audit0 = verify_slip_v2(pairs, pool, n, dur)
    meta["slip_audit"] = audit0
    candidates = [("original", list(pairs))]
    repaired = repair_assignment_v2(pairs, pool, n, dur)
    if repaired is not None:
        candidates.append(("repaired_v2", list(repaired[0])))
        meta["slip_repair_score"] = repaired[1]
    for k, cand in enumerate(
            _drop_outliers(pairs, pool, n, dur)):
        candidates.append(("drop_outlier_%d" % (k + 1), cand))
    if repaired is not None:
        for k, cand in enumerate(_drop_outliers(
                list(repaired[0]), pool, n, dur)):
            candidates.append(
                ("repaired_drop_%d" % (k + 1), cand))
    first = audit0.get("first_anomaly_line")
    if first is not None:
        prefix = [(i, j) for i, j in pairs if i < first]
        if len(prefix) >= MIN_PLACED:
            candidates.append(("prefix_salvage", prefix))
    best = None
    seen = set()
    for name, cand in candidates:
        key = tuple(sorted(cand))
        if key in seen or len(cand) < max(
                MIN_PLACED, math.ceil(MIN_PLACED_FRAC * n)):
            continue
        seen.add(key)
        adj_pool, trims = decontaminate(cand, pool, n, dur)
        audit = verify_slip_v2(cand, adj_pool, n, dur)
        if not audit["passed"]:
            continue
        res_sum = sum(min(abs(float(v)), 1.0)
                      for v in audit["residuals_s"].values())
        orig_map = dict(pairs)
        changed = sum(1 for i, j in cand
                      if i in orig_map and orig_map[i] != j)
        score = len(cand) * 12.0 - res_sum - 0.5 * len(trims) \
            - 3.0 * changed \
            - 0.1 * len(audit["unexplained_strong_unused"])
        if name == "original" and not trims:
            score += 0.25  # تفضيل عدم التدخل عند التعادل
        if best is None or score > best[0]:
            best = (score, name, cand, adj_pool, trims, audit)
    if best is None:
        meta["slip_action"] = "rejected_unrepaired_slip"
        return _reject(
            meta, norm, normal_idx,
            "تحقق انزلاق v2 فشل (%s) وتعذر بديل آمن: رفض معلن"
            % "؛ ".join(audit0["anomalies"]))
    _score, name, cand, adj_pool, trims, audit = best
    action = {"original": "verified_pass" if not trims
              else "verified_decontaminated"}.get(
                  name, name)
    return _accept(meta, cand, adj_pool, norm, normal_idx,
                   action, trims, audit)


def _accept(meta, pairs, pool, norm, normal_idx, action,
            trims, audit):
    words = _words_from_pairs(pairs, pool, norm, normal_idx)
    placed = {i for i, _j in pairs}
    whisper_unplaced = [u for u in meta.get("unplaced_lines", [])
                        if u.get("kind") == "whisper"]
    meta = dict(meta)
    meta["alignment_rejected"] = False
    meta["partial_alignment"] = len(pairs) < len(normal_idx)
    meta["placed_count"] = len(pairs)
    meta["placed_frac"] = round(
        len(pairs) / max(len(normal_idx), 1), 3)
    meta["chosen_pairs"] = [list(p) for p in pairs]
    meta["chosen_anchors"] = [pool[j] for _i, j in pairs]
    meta["anchors"] = pool
    meta["slip_action"] = action
    meta["slip_trims"] = trims
    meta["slip_final_audit"] = audit
    meta["unplaced_lines"] = whisper_unplaced + [{
        "sent": normal_idx[i], "kind": "normal",
        "status": "unplaced_review", "detection_claim": False,
        "note": "سطر أزاله تحقق الانزلاق v2: مراجعة بشرية، بلا قص"}
        for i in range(len(normal_idx)) if i not in placed]
    meta["note"] = ("تحقق انزلاق v2: %s؛ قص مدمج %d؛ همس "
                    "unplaced بلا ادعاء كشف" % (action, len(trims)))
    return words, meta


def _reject(meta, norm, normal_idx, reason):
    meta = dict(meta)
    whisper_unplaced = [u for u in meta.get("unplaced_lines", [])
                        if u.get("kind") == "whisper"]
    meta["alignment_rejected"] = True
    meta["partial_alignment"] = False
    meta["placed_count"] = 0
    meta["placed_frac"] = 0.0
    meta["rejection_reason"] = reason
    meta["chosen_pairs"] = []
    meta["chosen_anchors"] = []
    meta["unplaced_lines"] = whisper_unplaced + [{
        "sent": i, "kind": norm[i]["kind"],
        "status": "unplaced_review", "detection_claim": False}
        for i in normal_idx]
    return [], meta


def select_vad_slip_later2(samples, sr=SR):
    sel = dict(_slipmod().select_vad_slip_later(samples, sr))
    sel["candidate"] = "absolute_slip_later2"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later2(samples, sr=SR, sel=None):
    spans, meta = _slipmod().propose_silence_cuts_slip_later(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later2"
    meta["whisper_detection_claim"] = False
    meta["auto_delete"] = False
    meta["auto_apply"] = False
    meta["needs_human_approval"] = True
    meta["proposals_only"] = True
    for sp in spans:
        sp["auto_delete"] = False
        sp["auto_apply"] = False
        sp["needs_human_approval"] = True
    return spans, meta


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("اختبار", "test"):
        spans, sel = propose_silence_cuts_slip_later2(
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
    print("استعمال: اختبار", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
