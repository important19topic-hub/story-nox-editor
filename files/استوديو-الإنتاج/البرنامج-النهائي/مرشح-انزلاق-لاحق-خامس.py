#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق خامس — فائض مدة وحدّ داخلي واستكمال خانات.

فشل الرابع في بوابته المكشوفة (15/19): صامتان ~1.6-1.8ث
ليستا انزلاق خطوة (كاملة 6/6 أقصى 1.636، وجزئية 5/6 أقصى
1.777) وشامل 4/12 لأن أغلب الشاملة جزئية موضوعة <10/12
رغم MAE جيد. تشخيص المكشوفة: (أ) مرساة مدمجة الرأس بزائفة
سابقة تبدأ مبكرًا ~1-1.8ث ومدتها فائضة، لكن المتوقع
الشبكي/المحلي ملوث بها وبجارتها فلا يبدو رأسها مبكرًا ولا
يُبحث عن حدّ داخلي؛ (ب) مرساة مقصوصة الرأس بالحجب تبدأ
متأخرة ~1.6ث ومدتها ناقصة وبقيتها ~0.74 تحت عتبة متضخمة
بـMAD فتمر؛ (ج) سطور شاملة مفقودة لها مراسي قوية غير
مستخدمة عند خاناتها (بعضها مدمج الرأس) لا يستكملها أي
مرشح؛ (د) تعيين سابق قمامة لا يولّد أي بديل من الصفر.

مبادئ عامة (لا حفظ حالة ولا ضبط على محتجزة):
1) فائض المدة وحده يفتح بحث حدّ داخلي: مرساة أطول من
   متوقعها (مدة/كلمة × كلمات السطر، أو وسيط الأقران) بـ
   >=0.45ث تُفحص عن انقطاع بنية داخلي (f0/طاقة/توافقية/
   مجهورة) داخل فائضها، بلا اشتراط بقية شبكية. قص الرأس
   فقط إن كان الحد قويًا وبقي جسم بمدة متوقعة؛ سليمة طويلة
   متصلة البنية لا تُقص (مبدأ الثالث محفوظ).
2) اتساق مدة-موضع: مرساة ناقصة المدة (<0.78×أقران) ومنحرفة
   موضعًا >=0.65ث، أو فائضة >1.35×متوقع بلا قص، مشتبهة:
   نقطة صلبة فتُسقط/تُستبدل/تُرفض بمراجعة معلنة، لا مرور
   صامت تحت عتبة بقية متضخمة.
3) استكمال الخانات: سطر غير موضوع يُملأ من مرساة غير
   مستخدمة قوية عند خانته الشبكية (بدايتها أو بدايتها
   المستنتجة من نهايتها ناقص المتوقع إن فائضة) ضمن 0.85ث،
   ثم يخضع الكل لقص الحد الداخلي والتدقيق الكامل؛ زائفة
   قصيرة لا تملأ. لا إدراج بلا تدقيق ناجح.
4) تعيين من الصفر كمرشح إضافي: DP على كل المراسي بفرضيات
   فاصل من مدة التسجيل/عدد السطور، ينافس بنفس التدقيق
   والنقاط؛ ينقذ تعيينًا سابقًا قمامة ولا يتجاوز رفض
   السابق أصلًا (ضجيج/همس وحدهما يبقيان مرفوضين).
5) بقية آلية الرابع كما هي (غموض إزاحة خطوة، قص بنية
   داخلية، إصلاح DP، حذف شاذ، بادئة). همس unplaced بلا
   ادعاء كشف، اقتراحات فقط auto_delete/auto_apply=False،
   لا حذف آلي ولا B-roll ولا نشر ولا مدفوع ولا ثري دي،
   ولا فرض افتراضي ولا opt-in من هنا.
"""
import importlib.util
import json
import math
import os
import statistics
import sys
from functools import lru_cache

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

SUSPECT_RES_MIN = 0.65
SHORT_RATIO = 0.78
LONG_RATIO_SUSPECT = 1.35
EXCESS_TRIM_MIN_S = 0.45
EXCESS_TRIM_RATIO = 1.15
BOUNDARY_SCORE_MIN = 4.5
FILL_SLOT_TOL_S = 0.85
FILL_MIN_DUR_FRAC = 0.65
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40
MAX_FULL_EVALS = 24

_c4 = None


def _c4mod():
    global _c4
    if _c4 is None:
        spec = importlib.util.spec_from_file_location(
            "slip5_c4", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-رابع.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip5_c4"] = m
        spec.loader.exec_module(m)
        _c4 = m
    return _c4


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def _expected_dur(i, pairs, pool, dur_expect):
    if dur_expect and dur_expect.get(i):
        return float(dur_expect[i])
    others = [_dur(pool[j]) for k, j in pairs if k != i]
    if not others:
        return _dur(pool[dict(pairs)[i]])
    raw = float(statistics.median(others))
    core = [d for d in others if d <= 1.35 * raw]
    return float(statistics.median(core)) if core else raw


def suspect_lines(pairs, pool, residuals, dur_expect=None):
    """سطور لا تتسق مدتها مع موضعها (مبدأ 2)."""
    out = []
    for i, j in sorted(pairs):
        z = pool[j]
        exp = _expected_dur(i, pairs, pool, dur_expect)
        if exp <= 0:
            continue
        ratio = _dur(z) / exp
        # قصير مقابل الأقران أيضًا: توقع الكلمات وحده قد
        # يخفف مقصوصة الرأس إن كان سطرها أقل كلمات
        peer = _expected_dur(i, pairs, pool, None)
        peer_ratio = _dur(z) / peer if peer > 0 else ratio
        res = residuals.get(str(i), residuals.get(i))
        if peer_ratio < SHORT_RATIO and ratio < 0.92 \
                and res is not None \
                and abs(float(res)) >= SUSPECT_RES_MIN:
            out.append({"line": i, "kind": "short_deviant",
                        "dur_ratio": round(ratio, 3),
                        "residual_s": round(float(res), 3)})
        elif ratio > LONG_RATIO_SUSPECT \
                and not z.get("decontaminated"):
            out.append({"line": i, "kind": "long_untrimmed",
                        "dur_ratio": round(ratio, 3),
                        "residual_s": None if res is None
                        else round(float(res), 3)})
    return out


def verify_slip_v5(pairs, pool, n_lines, dur,
                   samples=None, sr=SR, dur_expect=None):
    """تدقيق v4 + اتساق مدة-موضع."""
    c4 = _c4mod()
    audit = dict(c4.verify_slip_v4(
        pairs, pool, n_lines, dur, samples, sr))
    audit["anomalies"] = list(audit.get("anomalies") or [])
    suspects = suspect_lines(
        pairs, pool, audit.get("residuals_s") or {},
        dur_expect) if len(pairs) >= 3 else []
    audit["suspect_lines"] = suspects
    for s in suspects:
        audit["anomalies"].append(
            "مرساة مشتبهة مدة/موضع سطر %d: %s نسبة مدة %.2f "
            "بقية %s: إسقاط/استبدال/مراجعة لا مرور صامت" % (
                s["line"], s["kind"], s["dur_ratio"],
                s["residual_s"]))
        audit["points"] = audit.get("points", 0) + 2
        if audit.get("first_anomaly_line") is None \
                or s["line"] < audit["first_anomaly_line"]:
            audit["first_anomaly_line"] = s["line"]
    audit["hard_fail"] = audit.get("points", 0) > 0
    audit["passed"] = audit.get("points", 0) == 0
    return audit


def _seg_stats_v5(frames):
    """إحصاء مقطع بعتبة توافقية أخفض لتقدير f0.

    في ضجيج عالٍ تنخفض توافقية الإطارات المجهورة تحت عتبة
    الثالث (0.25) فيضيع f0 كله رغم وضوح انزياحه؛ وسيط f0
    لإطارات harm>=0.12 يبقى مستقرًا داخل صوت واحد وينزاح
    عند حدّ صوت غريب.
    """
    if not frames:
        return None
    voiced = [f[2] for f in frames if f[3] >= 0.12 and f[2] > 0]
    strong = [f for f in frames if f[3] >= 0.25]
    return {
        "n": len(frames),
        "rms_db": float(statistics.median(
            [f[1] for f in frames])),
        "f0": float(statistics.median(voiced))
        if len(voiced) >= 3 else None,
        "harm": float(statistics.median(
            [f[3] for f in frames])),
        "voiced_frac": len(strong) / len(frames),
    }


def _boundary_cached(c3, samples, sr, start, end, lo, hi):
    """أقوى حدّ داخلي في [lo,hi] بإطارات محسوبة مرة واحدة."""
    frames = c3.frame_features(samples, sr, start, end)
    best = None
    t = lo
    while t <= hi:
        before = _seg_stats_v5(
            [f for f in frames if t - 0.5 <= f[0] < t - 0.02])
        after = _seg_stats_v5(
            [f for f in frames if t + 0.02 <= f[0] < t + 0.5])
        if before and after and before["n"] >= 5 \
                and after["n"] >= 5:
            c = c3._contrast(before, after)
            if best is None or c["score"] > best[1]["score"]:
                best = (round(t, 3), c)
        t += c3.HOP_S
    return best


def decontaminate_v5(pairs, pool, n_lines, dur,
                     samples, sr=SR, dur_expect=None):
    """قص v3 + قص رأس بفائض مدة وحدّ داخلي (مبدأ 1)."""
    c4 = _c4mod()
    c3 = c4._c3mod()
    adj, trims = c3.decontaminate_v3(
        pairs, pool, n_lines, dur, samples, sr)
    if samples is None or len(pairs) < 3:
        return adj, trims
    out = list(adj)
    extra = []
    for i, j in sorted(pairs):
        z = dict(out[j])
        start, end = float(z["start"]), float(z["end"])
        exp = _expected_dur(i, pairs, adj, dur_expect)
        if "head" in str(z.get("decontaminated") or ""):
            # قص رأس سابق ترك جسمًا أقصر بكثير من المتوقع:
            # تجاوز الحد الحقيقي إلى خانة شبكية ملوثة، فيُعاد
            # اشتقاقه من الحد الداخلي في المرساة الأصلية
            if end - start >= 0.72 * exp \
                    or not z.get("original_start"):
                continue
            start = float(z["original_start"])
            z["decontaminated"] = str(
                z["decontaminated"]).replace(
                "head_merged_trim_v3", "head_overtrim_v3")
        excess = (end - start) - exp
        if excess < EXCESS_TRIM_MIN_S:
            continue
        lo = start + 0.25
        hi = min(end - 0.75 * exp, start + excess + 0.75)
        if hi <= lo:
            continue
        bnd = _boundary_cached(c3, samples, sr, start, end,
                               lo, hi)
        if not bnd or not bnd[1]["evidence"] \
                or bnd[1]["score"] < BOUNDARY_SCORE_MIN:
            continue
        t = bnd[0]
        remaining = end - t
        if not (0.72 * exp <= remaining <= 1.35 * exp):
            continue
        if t - start < 0.25:
            continue
        z["start"] = round(t, 3)
        z["decontaminated"] = (
            (str(z["decontaminated"]) + "+")
            if z.get("decontaminated") else "") \
            + "head_boundary_trim_v5"
        z.setdefault("original_start", round(start, 3))
        z.setdefault("original_end", round(end, 3))
        out[j] = z
        extra.append({"line": i, "kind": "head_boundary_trim_v5",
                      "from": [round(start, 3), round(end, 3)],
                      "to": [round(t, 3), round(end, 3)],
                      "evidence": {"boundary_t": t,
                                   "boundary": bnd[1],
                                   "expected_dur_s": round(exp, 3),
                                   "excess_s": round(excess, 3)}})
    return out, trims + extra


def complete_assignment(pairs, pool, n_lines, dur,
                        dur_expect=None):
    """استكمال سطور مفقودة من مراسي عند خاناتها (مبدأ 3)."""
    c2 = _c4mod()._c3mod()._c2mod()
    cur = sorted(pairs)
    if len(cur) < 3:
        return None
    changed_any = False
    for _round in range(3):
        step, intercept = c2._lattice(cur, pool, n_lines, dur)
        placed = {i for i, _j in cur}
        used = {j for _i, j in cur}
        cands = []
        for i in range(n_lines):
            if i in placed:
                continue
            slot = intercept + i * step
            exp = _expected_dur(i, cur, pool, dur_expect)
            for j, z in enumerate(pool):
                if j in used:
                    continue
                if z.get("rescued_suspect") or (
                        z.get("extra_anchor") or {}).get(
                        "extra_suspect"):
                    continue
                if _harm(z) and _harm(z) < 0.45:
                    continue
                if float(z.get("peak_excess_db") or 0) < 6.0:
                    continue
                if _dur(z) < FILL_MIN_DUR_FRAC * exp:
                    continue
                dist = abs(float(z["start"]) - slot)
                if _dur(z) - exp >= EXCESS_TRIM_MIN_S:
                    dist = min(dist, abs(
                        float(z["end"]) - exp - slot))
                if dist <= FILL_SLOT_TOL_S:
                    cands.append((dist, i, j))
        added = False
        for _dist, i, j in sorted(cands):
            if i in {k for k, _ in cur} \
                    or j in {m for _, m in cur}:
                continue
            prev_js = [m for k, m in cur if k < i]
            next_js = [m for k, m in cur if k > i]
            if prev_js and j <= max(prev_js):
                continue
            if next_js and j >= min(next_js):
                continue
            cur = sorted(cur + [(i, j)])
            added = changed_any = True
        if not added:
            break
    return cur if changed_any else None


def fresh_assignments(pool, n_lines, dur):
    """تعيينات DP من الصفر بفرضيات فاصل (مبدأ 4)."""
    c2 = _c4mod()._c3mod()._c2mod()
    strong = [_dur(z) for z in pool
              if _dur(z) >= 1.6
              and not z.get("rescued_suspect")
              and not (z.get("extra_anchor") or {}).get(
                  "extra_suspect")]
    if not strong or n_lines < 3:
        return []
    median_dur = float(statistics.median(strong))
    out = []
    seen = set()
    for frac in (0.88, 0.95, 1.02):
        step = frac * dur / n_lines

        @lru_cache(maxsize=None)
        def best(i, j, prev_i, prev_j, step=step):
            if i >= n_lines:
                pen = 0.0
                if prev_j >= 0 and prev_i >= 0:
                    tail = dur - float(pool[prev_j]["end"])
                    remaining = n_lines - 1 - prev_i
                    lo_tail = remaining * step - 0.6 * step
                    hi_tail = (remaining + c2.TAIL_MED_MULT) * step
                    if tail > hi_tail:
                        pen = min(30.0, 10.0 * (tail - hi_tail))
                    elif tail < lo_tail:
                        pen = min(30.0, 10.0 * (lo_tail - tail))
                return (-pen, ())
            if j >= len(pool):
                return (-c2.SKIP_LINE_PEN * (n_lines - i), ())
            options = []
            s, p = best(i + 1, j, prev_i, prev_j)
            options.append((s - c2.SKIP_LINE_PEN, p))
            zj = pool[j]
            is_strong = (
                _dur(zj) >= c2.STRONG_DUR_FRAC * median_dur
                and _harm(zj) >= c2.STRONG_HARM_MIN
                and not (zj.get("extra_anchor") or {}).get(
                    "extra_suspect")
                and not zj.get("rescued_suspect"))
            s, p = best(i, j + 1, prev_i, prev_j)
            options.append((s - (c2.SKIP_ANCHOR_STRONG_PEN
                                 if is_strong
                                 else c2.SKIP_ANCHOR_PEN), p))
            z = pool[j]
            q = c2._anchor_quality(z, median_dur)
            if prev_j < 0:
                lo_first = i * step - 0.6 * step
                hi_first = c2.HEAD_MED_MULT * step + i * step
                s0 = float(z["start"])
                if s0 < lo_first:
                    q -= min(30.0, 10.0 * (lo_first - s0))
                elif s0 > hi_first:
                    q -= min(30.0, 10.0 * (s0 - hi_first))
            if prev_j >= 0:
                di = i - prev_i
                gap = float(z["start"]) \
                    - float(pool[prev_j]["start"])
                if gap <= 0:
                    q = None
                else:
                    ratio = (gap / max(di, 1)) / step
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
        if len(repaired) < max(
                MIN_PLACED, math.ceil(MIN_PLACED_FRAC * n_lines)):
            continue
        key = tuple(repaired)
        if key in seen:
            continue
        seen.add(key)
        out.append(("fresh_dp_%.2f" % frac, repaired,
                    round(float(score), 3)))
    return out


def _drop_suspects(pairs, pool, n_lines, dur, dur_expect):
    """حذف تدريجي لأسوأ مشتبه مدة/موضع (بقية v2 الرخيصة)."""
    c2 = _c4mod()._c3mod()._c2mod()
    out = []
    cur = sorted(pairs)
    for _ in range(3):
        if len(cur) <= MIN_PLACED:
            break
        audit = c2.verify_slip_v2(cur, pool, n_lines, dur)
        suspects = suspect_lines(
            cur, pool, audit.get("residuals_s") or {},
            dur_expect)
        if not suspects:
            break
        worst = max(suspects, key=lambda s: abs(
            math.log(max(s["dur_ratio"], 0.05))))
        cur = [(i, j) for i, j in cur if i != worst["line"]]
        out.append(list(cur))
    return out


def align_slip_later5(lines, samples, sr=SR):
    c4 = _c4mod()
    c3 = c4._c3mod()
    c2 = c3._c2mod()
    prev = c2._prevmod()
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
    meta["candidate"] = "absolute_slip_later5"
    meta["method"] = ("collapse_deeper_plus_slip_v5_"
                      "excess_boundary_completion_fresh_dp")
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
    # متوقع مدة لكل سطر من مدة/كلمة للأقران المختارين
    word_counts = [max(1, len(norm[normal_idx[i]]["text"].split()))
                   for i in range(n)]
    chosen_durs = [_dur(pool[j]) for _i, j in pairs]
    med_dur = float(statistics.median(chosen_durs))
    med_words = float(statistics.median(
        [word_counts[i] for i, _j in pairs])) or 1.0
    dur_expect = {
        i: min(1.4 * med_dur, max(
            0.7 * med_dur, med_dur * word_counts[i] / med_words))
        for i in range(n)}
    audit0 = verify_slip_v5(pairs, pool, n, dur, x, sr,
                            dur_expect)
    meta["slip_audit"] = audit0
    candidates = [("original", list(pairs))]
    repaired = c2.repair_assignment_v2(pairs, pool, n, dur)
    if repaired is not None:
        candidates.append(("repaired_v2", list(repaired[0])))
        meta["slip_repair_score"] = repaired[1]
    for k, cand in enumerate(
            c2._drop_outliers(pairs, pool, n, dur)):
        candidates.append(("drop_outlier_%d" % (k + 1), cand))
    if repaired is not None:
        for k, cand in enumerate(c2._drop_outliers(
                list(repaired[0]), pool, n, dur)):
            candidates.append(
                ("repaired_drop_%d" % (k + 1), cand))
    ambig = [a["line"] for a in
             audit0.get("ambiguous_long_early") or []]
    if ambig:
        cand = [(i, j) for i, j in pairs if i not in ambig]
        if len(cand) >= MIN_PLACED:
            candidates.append(("drop_ambiguous", cand))
    first = audit0.get("first_anomaly_line")
    if first is not None:
        prefix = [(i, j) for i, j in pairs if i < first]
        if len(prefix) >= MIN_PLACED:
            candidates.append(("prefix_salvage", prefix))
    shifted = []
    for name, cand in list(candidates):
        if len(cand) >= n:
            continue
        src_exp = c4.explain(cand, pool, n, dur)
        for alt_name, alt in c4.shift_alternatives(
                cand, n, whole_only=True):
            alt_exp = c4.explain(alt, pool, n, dur)
            gain = alt_exp["score"] - src_exp["score"]
            if gain >= c4.SHIFT_GAIN_MIN and len(
                    alt_exp["unexplained_strong"]) < len(
                    src_exp["unexplained_strong"]):
                shifted.append(
                    ("%s+%s" % (name, alt_name), alt))
    candidates.extend(shifted)
    meta["shift_rescue_candidates"] = [
        name for name, _c in shifted]
    fresh = fresh_assignments(pool, n, dur)
    meta["fresh_dp_candidates"] = [
        {"name": nm, "placed": len(cd), "score": sc}
        for nm, cd, sc in fresh]
    candidates.extend((nm, cd) for nm, cd, _sc in fresh)
    # توسعات: استكمال خانات وحذف مشتبه ثم استكمال
    expanded = []
    for name, cand in list(candidates):
        filled = complete_assignment(
            cand, pool, n, dur, dur_expect)
        if filled is not None:
            expanded.append((name + "+completed", filled))
        for k, dropped in enumerate(_drop_suspects(
                cand, pool, n, dur, dur_expect)):
            expanded.append(
                ("%s+drop_suspect_%d" % (name, k + 1), dropped))
            refilled = complete_assignment(
                dropped, pool, n, dur, dur_expect)
            if refilled is not None:
                expanded.append(
                    ("%s+drop_suspect_%d+completed"
                     % (name, k + 1), refilled))
    candidates.extend(expanded)
    # ترتيب تقييم: موضوع أكثر أولًا ثم أولوية الإنشاء، بسقف
    indexed = list(enumerate(candidates))
    indexed.sort(key=lambda t: (-len(t[1][1]), t[0]))
    best = None
    seen = set()
    evaluated = 0
    decon_cache = {}
    for _prio, (name, cand) in indexed:
        key = tuple(sorted(cand))
        if key in seen or len(cand) < max(
                MIN_PLACED, math.ceil(MIN_PLACED_FRAC * n)):
            continue
        seen.add(key)
        if evaluated >= MAX_FULL_EVALS:
            break
        evaluated += 1
        if key not in decon_cache:
            decon_cache[key] = decontaminate_v5(
                cand, pool, n, dur, x, sr, dur_expect)
        adj_pool, trims = decon_cache[key]
        variants = [(pool, [])]
        if trims:
            variants.append((adj_pool, trims))
        for var_pool, var_trims in variants:
            audit = verify_slip_v5(
                cand, var_pool, n, dur, x, sr, dur_expect)
            if not audit["passed"]:
                continue
            res_sum = sum(min(abs(float(v)), 2.0)
                          for v in audit["residuals_s"].values())
            orig_map = dict(pairs)
            changed = sum(1 for i, j in cand
                          if i in orig_map and orig_map[i] != j)
            score = len(cand) * 12.0 - res_sum \
                - 0.1 * len(var_trims) - 3.0 * changed \
                + audit["explain"]["score"]
            if name == "original" and not var_trims:
                score += 0.25
            if best is None or score > best[0]:
                best = (score, name, cand, var_pool, var_trims,
                        audit)
    meta["candidates_evaluated"] = evaluated
    if best is None:
        meta["slip_action"] = "rejected_unrepaired_slip"
        return _reject(
            meta, norm, normal_idx,
            "تحقق انزلاق v5 فشل (%s) وتعذر بديل آمن: رفض معلن"
            % "؛ ".join(audit0["anomalies"]))
    _score, name, cand, adj_pool, trims, audit = best
    action = {"original": "verified_pass" if not trims
              else "verified_decontaminated"}.get(name, name)
    return _accept(meta, cand, adj_pool, norm, normal_idx,
                   action, trims, audit)


def _accept(meta, pairs, pool, norm, normal_idx, action,
            trims, audit):
    c2 = _c4mod()._c3mod()._c2mod()
    words, meta = c2._accept(meta, pairs, pool, norm, normal_idx,
                             action, trims, audit)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later5"
    meta["whisper_detection_claim"] = False
    for w in words:
        w["source"] = "absolute_slip_later5"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta["note"] = ("تحقق انزلاق v5 فائض/استكمال/من-الصفر: %s؛ "
                    "قص مشروط بدليل %d؛ همس unplaced بلا ادعاء كشف"
                    % (action, len(trims)))
    return words, meta


def _reject(meta, norm, normal_idx, reason):
    c2 = _c4mod()._c3mod()._c2mod()
    words, meta = c2._reject(meta, norm, normal_idx, reason)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later5"
    meta["whisper_detection_claim"] = False
    return words, meta


def select_vad_slip_later5(samples, sr=SR):
    sel = dict(_c4mod().select_vad_slip_later4(samples, sr))
    sel["candidate"] = "absolute_slip_later5"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later5(samples, sr=SR, sel=None):
    spans, meta = _c4mod().propose_silence_cuts_slip_later4(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later5"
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
        spans, sel = propose_silence_cuts_slip_later5(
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
