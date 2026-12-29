#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق سادس — رأس قبل ذيل وشظايا مؤيدة وشطر مدمجة.

فشل الخامس في بوابته المكشوفة (16/19): صامتة ذروة واحدة
1.882ث (peak_many_pink) وشامل 7/12 دون عتبة 8. تشخيص
المكشوفة: (أ) مرساة مدمجة الرأس بزائفة سابقة (بداية مبكرة
1.882ث، مدة 4.87) قصّ v3 ذيلها أولًا فتقلّص الفائض
المحسوب وضاق نطاق بحث الحدّ الداخلي عن الحد الحقيقي، ثم
أعفى علم decontaminated العام المرساة من مشتبه الطول رغم
أن القص ذيلي لا يعالج الرأس؛ (ب) شامل جزئي لأن مراسي
شظايا قصيرة بدايةُها صحيحة ومحاذية شبكيًا تُحجب كلها
بضعف المرساة، ومراسي مدمجة لا تُشطر لقطع قابلة للوضع،
وشظايا متجاورة لا تُدمج، ورفض السابق الكلي يهدر مراسي
قوية موجودة فعلًا في الحوض.

مبادئ عامة (لا حفظ حالة ولا ضبط على محتجزة):
1) قص الرأس على المرساة الأصلية قبل أي قص ذيل: فائض
   المدة يُحسب من الأصلية ويُبحث حدّ داخلي قوي في كامل
   نطاق الفائض؛ قص الذيل بعدها فقط. إعفاء مشتبه الطول
   مشروط بقص رأس فعلي وبقاء مدة قريبة من المتوقع، فقص
   ذيلي وحده لا يعفي رأسًا مدمجًا.
2) شطر المدمجة في الحوض: مرساة طويلة بحدّ داخلي قوي
   تُضاف قطعتاها (رأس/جسم) كمراسي بديلة مرتبة زمنيًا،
   فيختار DP/الاستكمال الجسم بحجم الجملة إن بدأت
   الحقيقية ثانيًا أو الرأس إن بدأت أولًا.
3) دمج شظايا متجاورة: قطعتان قصيرتان متجاورتان بفجوة
   قصيرة وامتداد كلي بحجم المتوقع تُضاف مرساة مدمجة
   بديلة؛ لا تُفرض، تنافس بالتدقيق نفسه.
4) شظية مؤيدة شبكيًا: مرساة قصيرة/منقذة بدايتها محاذية
   للشبكة (بقية <=0.45ث) وتوافقيتها وذروتها قويتان
   وليست زائدة-مشتبهة لا تُحجب بضعفها وحده؛ تُعلَّم
   corroborated_fragment بثقة أقل وسقف عدد، وأي انحراف
   موضع أو منافس قوي يبقي الحجب. الاستكمال يقبل شظية
   عند خانة شبكية بتسامح أضيق من القوية وبشرط نواة
   قوية >=4 وخطوة شبكية معقولة نسبة لمدة/سطور. وDP من
   الصفر بنسخة شظايا: عقوبة قصر/إنقاذ أخف للشظية القوية
   التوافقية/الذروة، والزائدة-المشتبهة محجوبة كما هي.
5) إنقاذ رفض السابق المشروط: إن رفض السابق لكن الحوض
   فيه مراسي قوية كافية (>=40% سطور و>=4) تُجرَّب
   تعيينات من الصفر+استكمال وتُقبل فقط بتدقيق ناجح
   ووضع >=50%؛ حوض فارغ/ضعيف (ضجيج/همس وحدهما) يبقى
   مرفوضًا كما هو.
همس unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا B-roll ولا
نشر ولا مدفوع ولا ثري دي، ولا فرض افتراضي؛ إن نجحت
بوابته فـ --opt-in صريح فقط بقرار المنسق، وإن فشلت
يُوثَّق مكشوفًا ولا يُوصى به حتى opt-in.
"""
import copy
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

EXCESS_MIN_S = 0.45
BOUNDARY_SCORE_MIN = 4.5
FRAG_MIN_DUR_S = 0.70
FRAG_MIN_FRAC = 0.28
FRAG_HARM_MIN = 0.55
FRAG_PEAK_MIN = 6.0
FRAG_RESID_MAX = 0.45
FRAG_SLOT_TOL_S = 0.60
STRONG_SLOT_TOL_S = 0.85
FRAG_FORGIVE_CAP = 4
LONG_RATIO_SUSPECT = 1.30
LONG_RATIO_EARLY = 1.22
EARLY_RESID = -0.50
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40
MAX_FULL_EVALS = 24

_c5 = None


def _c5mod():
    global _c5
    if _c5 is None:
        spec = importlib.util.spec_from_file_location(
            "slip6_c5", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-خامس.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip6_c5"] = m
        spec.loader.exec_module(m)
        _c5 = m
    return _c5


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def _peak(z):
    return float(z.get("peak_excess_db") or 0.0)


def _extra_suspect(z):
    return bool((z.get("extra_anchor") or {}).get(
        "extra_suspect"))


def _head_trimmed(z):
    d = str(z.get("decontaminated") or "")
    return "head" in d or bool(z.get("split_body"))


def suspect_lines_v6(pairs, pool, residuals, dur_expect=None):
    """مشتبه الخامس + طول بلا قص رأس (قص ذيلي لا يعفي)."""
    c5 = _c5mod()
    out = list(c5.suspect_lines(pairs, pool, residuals,
                                dur_expect))
    have = {s["line"] for s in out}
    for i, j in sorted(pairs):
        if i in have:
            continue
        z = pool[j]
        exp = c5._expected_dur(i, pairs, pool, dur_expect)
        if exp <= 0 or _head_trimmed(z):
            continue
        ratio = _dur(z) / exp
        res = residuals.get(str(i), residuals.get(i))
        res_f = None if res is None else float(res)
        if ratio > LONG_RATIO_SUSPECT or (
                ratio > LONG_RATIO_EARLY
                and res_f is not None and res_f <= EARLY_RESID):
            out.append({"line": i,
                        "kind": "long_no_head_trim",
                        "dur_ratio": round(ratio, 3),
                        "residual_s": None if res_f is None
                        else round(res_f, 3)})
    return out


def verify_slip_v6(pairs, pool, n_lines, dur,
                   samples=None, sr=SR, dur_expect=None):
    """تدقيق v5 + مشتبه رأس + شظايا مؤيدة شبكيًا."""
    c5 = _c5mod()
    audit = dict(c5.verify_slip_v5(
        pairs, pool, n_lines, dur, samples, sr, dur_expect))
    audit["anomalies"] = list(audit.get("anomalies") or [])
    residuals = audit.get("residuals_s") or {}
    # إزالة مشتبهي v5 الطوال المعفيين بقص رأس فعلي؟ v5 يعفي
    # أي decontaminated؛ نضيف فقط ما فاته (طول بلا قص رأس)
    extra = [s for s in suspect_lines_v6(
        pairs, pool, residuals, dur_expect)
        if s["kind"] == "long_no_head_trim"]
    audit["suspect_lines"] = list(
        audit.get("suspect_lines") or []) + extra
    for s in extra:
        audit["anomalies"].append(
            "مرساة طويلة بلا قص رأس سطر %d: نسبة مدة %.2f "
            "بقية %s: قص ذيلي لا يعفي رأسًا مدمجًا" % (
                s["line"], s["dur_ratio"], s["residual_s"]))
        audit["points"] = audit.get("points", 0) + 2
        if audit.get("first_anomaly_line") is None \
                or s["line"] < audit["first_anomaly_line"]:
            audit["first_anomaly_line"] = s["line"]
    # شظايا مؤيدة: رفع حجب الضعف وحده بشروط صارمة وسقف
    pair_map = dict(pairs)
    forgiven = []
    weak = list(audit.get("weak_chosen") or [])
    for w in weak:
        if len(forgiven) >= FRAG_FORGIVE_CAP:
            break
        i = w["line"]
        if i not in pair_map:
            continue
        z = pool[pair_map[i]]
        reasons = "،".join(w.get("reasons") or [])
        if "زائدة" in reasons or "توافقية" in reasons:
            continue
        res = residuals.get(str(i), residuals.get(i))
        if res is None or abs(float(res)) > FRAG_RESID_MAX:
            continue
        if _dur(z) < FRAG_MIN_DUR_S or _harm(z) < FRAG_HARM_MIN \
                or _peak(z) < FRAG_PEAK_MIN \
                or _extra_suspect(z):
            continue
        # منافس قوي غير مستخدم قرب الخانة يبقي الحجب
        step = audit.get("median_step_s") or (dur / max(n_lines, 1))
        slot = float(z["start"]) - float(res)
        used = {j for _i, j in pairs}
        rival = any(
            jj not in used and _dur(zz) >= 0.8 * _dur(z) + 0.8
            and _harm(zz) >= FRAG_HARM_MIN
            and abs(float(zz["start"]) - slot) <= 0.35 * step
            and abs(float(zz["start"]) - float(z["start"])) > 0.75
            for jj, zz in enumerate(pool))
        if rival:
            continue
        forgiven.append(i)
    if forgiven:
        audit["corroborated_fragments"] = forgiven
        audit["anomalies"] = [
            a for a in audit["anomalies"]
            if not any(a.startswith("مرساة ضعيفة لسطر %d:" % i)
                       for i in forgiven)]
        audit["points"] = max(
            0, audit.get("points", 0) - 2 * len(forgiven))
        audit.setdefault("soft_notes", []).append(
            "شظايا مؤيدة شبكيًا %s: بداية محاذية وتوافقية/ذروة "
            "قويتان، ثقة أقل ومراجعة" % forgiven)
        if audit["points"] == 0:
            audit["first_anomaly_line"] = None
    else:
        audit["corroborated_fragments"] = []
    audit["hard_fail"] = audit.get("points", 0) > 0
    audit["passed"] = audit.get("points", 0) == 0
    return audit


def _boundary(c5, samples, sr, start, end, lo, hi):
    c3 = c5._c4mod()._c3mod()
    return c5._boundary_cached(c3, samples, sr, start, end,
                               lo, hi)


def _head_trim_one(c5, z, exp, samples, sr):
    """قص رأس مرساة أصلية فائضة بحدّ داخلي قوي أو None."""
    start, end = float(z["start"]), float(z["end"])
    excess = (end - start) - exp
    if excess < EXCESS_MIN_S or samples is None:
        return None
    lo = start + 0.25
    hi = min(end - 0.72 * exp, start + excess + 0.90)
    if hi <= lo:
        return None
    bnd = _boundary(c5, samples, sr, start, end, lo, hi)
    if not bnd or not bnd[1]["evidence"] \
            or bnd[1]["score"] < BOUNDARY_SCORE_MIN:
        return None
    t = bnd[0]
    remaining = end - t
    if not (0.72 * exp <= remaining <= 1.35 * exp):
        return None
    if t - start < 0.25:
        return None
    return t, bnd[1], excess


def decontaminate_v6(pairs, pool, n_lines, dur,
                     samples, sr=SR, dur_expect=None):
    """قص رأس على الأصلية أولًا ثم آلية الخامس (ذيل وغيره)."""
    c5 = _c5mod()
    if samples is None or len(pairs) < 3:
        return c5.decontaminate_v5(
            pairs, pool, n_lines, dur, samples, sr, dur_expect)
    work = [dict(z) for z in pool]
    head_trims = []
    for i, j in sorted(pairs):
        z = work[j]
        if _head_trimmed(z):
            continue
        exp = c5._expected_dur(i, pairs, pool, dur_expect)
        got = _head_trim_one(c5, z, exp, samples, sr)
        if not got:
            continue
        t, evidence, excess = got
        start, end = float(z["start"]), float(z["end"])
        z["start"] = round(t, 3)
        z["decontaminated"] = (
            (str(z["decontaminated"]) + "+")
            if z.get("decontaminated") else "") \
            + "head_boundary_trim_v6"
        z.setdefault("original_start", round(start, 3))
        z.setdefault("original_end", round(end, 3))
        work[j] = z
        head_trims.append({
            "line": i, "kind": "head_boundary_trim_v6",
            "from": [round(start, 3), round(end, 3)],
            "to": [round(t, 3), round(end, 3)],
            "evidence": {"boundary_t": t, "boundary": evidence,
                         "expected_dur_s": round(exp, 3),
                         "excess_s": round(excess, 3)}})
    adj, trims = c5.decontaminate_v5(
        pairs, work, n_lines, dur, samples, sr, dur_expect)
    # v5 قد يعيد بناء مراسي من work؛ ضمان بقاء علم قص الرأس
    adj = [dict(z) for z in adj]
    for tr in head_trims:
        j = dict(pairs)[tr["line"]]
        if float(adj[j]["start"]) > tr["to"][0] + 0.35:
            # قص لاحق تجاوز الحد: إعادة للحد المثبت
            adj[j]["start"] = tr["to"][0]
        d = str(adj[j].get("decontaminated") or "")
        if "head_boundary_trim_v6" not in d:
            adj[j]["decontaminated"] = (
                d + "+" if d else "") + "head_boundary_trim_v6"
    return adj, head_trims + list(trims)


def expand_pool(pool, pairs, samples, sr=SR):
    """شطر مدمجة + دمج شظايا؛ يرجع (pool مرتب، أزواج معاد فهرستها)."""
    c5 = _c5mod()
    if not pool:
        return list(pool), list(pairs)
    strong_durs = [_dur(z) for z in pool
                   if _dur(z) >= 1.6 and not _extra_suspect(z)]
    exp = float(statistics.median(strong_durs)) \
        if strong_durs else 3.0
    entries = [(float(z["start"]), k, dict(z))
               for k, z in enumerate(pool)]
    nxt = len(pool)
    if samples is not None:
        for z in pool:
            if _dur(z) - exp < EXCESS_MIN_S:
                continue
            got = _head_trim_one(c5, z, exp, samples, sr)
            if not got:
                continue
            t, evidence, _ex = got
            body = dict(z)
            body["start"] = round(t, 3)
            body["split_piece"] = True
            body["split_body"] = True
            body["decontaminated"] = (
                (str(z["decontaminated"]) + "+")
                if z.get("decontaminated") else "") \
                + "head_boundary_trim_v6"
            body.setdefault("original_start",
                            round(float(z["start"]), 3))
            body.setdefault("original_end",
                            round(float(z["end"]), 3))
            entries.append((float(body["start"]), nxt, body))
            nxt += 1
            head = dict(z)
            head["end"] = round(t, 3)
            head["split_piece"] = True
            entries.append((float(head["start"]), nxt, head))
            nxt += 1
    # دمج شظايا متجاورة قصيرة
    ordered = sorted(pool, key=lambda z: float(z["start"]))
    for a, b in zip(ordered, ordered[1:]):
        gap = float(b["start"]) - float(a["end"])
        span = float(b["end"]) - float(a["start"])
        if gap < -0.2 or gap > 1.6:
            continue
        if _dur(a) >= 0.75 * exp or _dur(b) >= 0.75 * exp:
            continue
        if not (0.65 * exp <= span <= 1.40 * exp):
            continue
        if _harm(a) < 0.45 or _harm(b) < 0.45:
            continue
        if _extra_suspect(a) and _extra_suspect(b):
            continue
        merged = dict(a)
        merged["end"] = float(b["end"])
        merged["fragment_merged"] = True
        merged["peak_excess_db"] = max(_peak(a), _peak(b))
        ea = dict(merged.get("extra_anchor") or {})
        ea["extra_suspect"] = False
        merged["extra_anchor"] = ea
        merged["rescued_suspect"] = bool(
            a.get("rescued_suspect") and b.get("rescued_suspect"))
        entries.append((float(merged["start"]), nxt, merged))
        nxt += 1
    entries.sort(key=lambda e: (e[0], e[1]))
    new_pool = [z for _s, _k, z in entries]
    remap = {old: new for new, (_s, old, _z)
             in enumerate(entries) if old < len(pool)}
    new_pairs = [(i, remap[j]) for i, j in pairs if j in remap]
    return new_pool, new_pairs


def complete_assignment_v6(pairs, pool, n_lines, dur,
                           dur_expect=None):
    """استكمال الخامس + شظايا مؤيدة بتسامح أضيق ونواة قوية."""
    c5 = _c5mod()
    c2 = c5._c4mod()._c3mod()._c2mod()
    cur = sorted(pairs)
    if len(cur) < 3:
        return None
    changed_any = False
    for _round in range(3):
        step, intercept = c2._lattice(cur, pool, n_lines, dur)
        core = sum(1 for i, j in cur
                   if _dur(pool[j]) >= 0.65 * c5._expected_dur(
                       i, cur, pool, dur_expect))
        step_ok = 0.70 <= step / max(dur / max(n_lines, 1), 1e-9) \
            <= 1.30
        placed = {i for i, _j in cur}
        used = {j for _i, j in cur}
        cands = []
        for i in range(n_lines):
            if i in placed:
                continue
            slot = intercept + i * step
            exp = c5._expected_dur(i, cur, pool, dur_expect)
            for j, z in enumerate(pool):
                if j in used or _extra_suspect(z):
                    continue
                if _peak(z) < FRAG_PEAK_MIN:
                    continue
                strong = _dur(z) >= c5.FILL_MIN_DUR_FRAC * exp \
                    and _harm(z) >= 0.45 \
                    and not z.get("rescued_suspect")
                frag = core >= 4 and step_ok \
                    and _dur(z) >= max(FRAG_MIN_DUR_S,
                                       FRAG_MIN_FRAC * exp) \
                    and _harm(z) >= FRAG_HARM_MIN
                if not (strong or frag):
                    continue
                dist = abs(float(z["start"]) - slot)
                if _dur(z) - exp >= EXCESS_MIN_S:
                    dist = min(dist, abs(
                        float(z["end"]) - exp - slot))
                tol = STRONG_SLOT_TOL_S if strong \
                    else FRAG_SLOT_TOL_S
                if dist <= tol:
                    # قوية تُفضَّل على شظية عند نفس الخانة
                    cands.append((0 if strong else 1, dist, i, j))
        added = False
        for _cls, _dist, i, j in sorted(cands):
            if i in {k for k, _ in cur} \
                    or j in {m for _, m in cur}:
                continue
            prev_js = [m for k, m in cur if k < i]
            next_js = [m for k, m in cur if k > i]
            if prev_js and j <= max(prev_js):
                continue
            if next_js and j >= min(next_js):
                continue
            # تداخل زمني مع موضوع يمنع الإضافة
            z = pool[j]
            if any(float(z["start"]) < float(pool[m]["end"]) - 0.3
                   and float(z["end"]) > float(pool[m]["start"]) + 0.3
                   for _k, m in cur):
                continue
            cur = sorted(cur + [(i, j)])
            added = changed_any = True
        if not added:
            break
    return cur if changed_any else None


def _anchor_quality_v6(z, median_dur):
    c2 = _c5mod()._c4mod()._c3mod()._c2mod()
    q = c2._anchor_quality(z, median_dur)
    strong_frag = _harm(z) >= FRAG_HARM_MIN \
        and _peak(z) >= FRAG_PEAK_MIN \
        and _dur(z) >= FRAG_MIN_DUR_S \
        and not _extra_suspect(z)
    if strong_frag:
        # استرجاع جزء من عقوبتي القصر/الإنقاذ: بداية الشظية
        # القوية دليل موضع، والتدقيق الشبكي هو الحارس
        if median_dur and _dur(z) < c2.WEAK_DUR_FRAC * median_dur:
            q += 9.0
        if z.get("rescued_suspect"):
            q += 8.0
    return q


def fresh_assignments_v6(pool, n_lines, dur):
    """DP من الصفر بجودة شظايا (مبدأ 4)؛ فرضيات فاصل كالخامس."""
    from functools import lru_cache
    c5 = _c5mod()
    c2 = c5._c4mod()._c3mod()._c2mod()
    strong = [_dur(z) for z in pool
              if _dur(z) >= 1.6 and not _extra_suspect(z)]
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
            s_, p_ = best(i + 1, j, prev_i, prev_j)
            options.append((s_ - c2.SKIP_LINE_PEN, p_))
            zj = pool[j]
            is_strong = (
                _dur(zj) >= c2.STRONG_DUR_FRAC * median_dur
                and _harm(zj) >= c2.STRONG_HARM_MIN
                and not _extra_suspect(zj)
                and not zj.get("rescued_suspect"))
            s_, p_ = best(i, j + 1, prev_i, prev_j)
            options.append((s_ - (c2.SKIP_ANCHOR_STRONG_PEN
                                  if is_strong
                                  else c2.SKIP_ANCHOR_PEN), p_))
            if not _extra_suspect(zj):
                q = _anchor_quality_v6(zj, median_dur)
                if prev_j < 0:
                    lo_first = i * step - 0.6 * step
                    hi_first = c2.HEAD_MED_MULT * step + i * step
                    s0 = float(zj["start"])
                    if s0 < lo_first:
                        q -= min(30.0, 10.0 * (lo_first - s0))
                    elif s0 > hi_first:
                        q -= min(30.0, 10.0 * (s0 - hi_first))
                if prev_j >= 0:
                    di = i - prev_i
                    gap = float(zj["start"]) \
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
                    s_, p_ = best(i + 1, j + 1, i, j)
                    options.append((s_ + q, ((i, j),) + p_))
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
        out.append(("fresh_frag_dp_%.2f" % frac, repaired,
                    round(float(score), 3)))
    return out


def _drop_suspects_v6(pairs, pool, n_lines, dur, dur_expect):
    c5 = _c5mod()
    c2 = c5._c4mod()._c3mod()._c2mod()
    out = []
    cur = sorted(pairs)
    for _ in range(3):
        if len(cur) <= MIN_PLACED:
            break
        audit = c2.verify_slip_v2(cur, pool, n_lines, dur)
        suspects = suspect_lines_v6(
            cur, pool, audit.get("residuals_s") or {},
            dur_expect)
        if not suspects:
            break
        worst = max(suspects, key=lambda s: abs(
            math.log(max(s["dur_ratio"], 0.05))))
        cur = [(i, j) for i, j in cur if i != worst["line"]]
        out.append(list(cur))
    return out


def align_slip_later6(lines, samples, sr=SR):
    c5 = _c5mod()
    c4 = c5._c4mod()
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
    meta["candidate"] = "absolute_slip_later6"
    meta["method"] = ("collapse_deeper_plus_slip_v6_"
                      "head_before_tail_split_fragment")
    meta["whisper_detection_claim"] = False
    pool0 = meta.get("anchors") or []
    pairs0 = [tuple(p) for p in (meta.get("chosen_pairs") or [])]
    n = len(normal_idx)
    prev_rejected = bool(meta.get("alignment_rejected")) \
        or not words
    if prev_rejected:
        strong = [z for z in pool0 if _dur(z) >= 1.6
                  and _harm(z) >= 0.45 and _peak(z) >= 6.0
                  and not _extra_suspect(z)]
        if len(strong) < max(4, math.ceil(0.40 * n)) or n < 3:
            meta["slip_audit"] = {"checked": False,
                                  "passed": None,
                                  "note": "السابق رفض وحوض ضعيف"}
            meta["slip_action"] = "prev_rejected"
            return words, meta
        pairs0 = []
    if not pool0 or n < 3:
        meta["slip_audit"] = {"checked": False, "passed": False,
                              "anomalies": ["لا مراسي"]}
        meta["slip_action"] = "unverifiable_rejected"
        return _reject(meta, norm, normal_idx,
                       "تعذر تحقق الانزلاق: لا مراسي")
    pool, pairs = expand_pool(pool0, pairs0, x, sr)
    meta["expanded_pool_size"] = len(pool)
    meta["original_pool_size"] = len(pool0)
    # متوقع مدة لكل سطر
    word_counts = [max(1, len(norm[normal_idx[i]]["text"].split()))
                   for i in range(n)]
    ref_pairs = pairs if pairs else [
        (min(n - 1, k), j) for k, j in enumerate(
            sorted(range(len(pool)),
                   key=lambda j: float(pool[j]["start"]))[:n])]
    chosen_durs = [_dur(pool[j]) for _i, j in pairs] or \
        [_dur(z) for z in pool if _dur(z) >= 1.6] or [3.0]
    med_dur = float(statistics.median(chosen_durs))
    med_words = float(statistics.median(
        [word_counts[i] for i, _j in ref_pairs])) or 1.0
    dur_expect = {
        i: min(1.4 * med_dur, max(
            0.7 * med_dur, med_dur * word_counts[i] / med_words))
        for i in range(n)}
    audit0 = verify_slip_v6(pairs, pool, n, dur, x, sr,
                            dur_expect) if pairs else {
        "passed": False, "points": 2, "anomalies": ["رفض سابق"],
        "residuals_s": {}, "ambiguous_long_early": [],
        "first_anomaly_line": None}
    meta["slip_audit"] = audit0
    candidates = []
    if pairs:
        candidates.append(("original", list(pairs)))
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
    fresh = c5.fresh_assignments(pool, n, dur) \
        + fresh_assignments_v6(pool, n, dur)
    meta["fresh_dp_candidates"] = [
        {"name": nm, "placed": len(cd), "score": sc}
        for nm, cd, sc in fresh]
    prefix = "prev_rejected_rescued+" if prev_rejected else ""
    candidates.extend((prefix + nm, cd) for nm, cd, _sc in fresh)
    expanded = []
    for name, cand in list(candidates):
        filled = complete_assignment_v6(
            cand, pool, n, dur, dur_expect)
        if filled is not None:
            expanded.append((name + "+completed", filled))
        for k, dropped in enumerate(_drop_suspects_v6(
                cand, pool, n, dur, dur_expect)):
            expanded.append(
                ("%s+drop_suspect_%d" % (name, k + 1), dropped))
            refilled = complete_assignment_v6(
                dropped, pool, n, dur, dur_expect)
            if refilled is not None:
                expanded.append(
                    ("%s+drop_suspect_%d+completed"
                     % (name, k + 1), refilled))
    candidates.extend(expanded)
    min_placed = max(MIN_PLACED, math.ceil(MIN_PLACED_FRAC * n))
    if prev_rejected:
        min_placed = max(min_placed, math.ceil(0.50 * n))
    indexed = list(enumerate(candidates))
    indexed.sort(key=lambda t: (-len(t[1][1]), t[0]))
    best = None
    seen = set()
    evaluated = 0
    decon_cache = {}
    for _prio, (name, cand) in indexed:
        cand = sorted(cand)
        key = tuple(cand)
        if key in seen or len(cand) < min_placed:
            continue
        seen.add(key)
        if evaluated >= MAX_FULL_EVALS:
            break
        evaluated += 1
        if key not in decon_cache:
            decon_cache[key] = decontaminate_v6(
                cand, pool, n, dur, x, sr, dur_expect)
        adj_pool, trims = decon_cache[key]
        variants = [(pool, [])]
        if trims:
            variants.append((adj_pool, trims))
        for var_pool, var_trims in variants:
            audit = verify_slip_v6(
                cand, var_pool, n, dur, x, sr, dur_expect)
            if not audit["passed"]:
                continue
            res_sum = sum(min(abs(float(v)), 2.0)
                          for v in audit["residuals_s"].values())
            orig_map = dict(pairs)
            changed = sum(1 for i, j in cand
                          if i in orig_map and orig_map[i] != j)
            frags = len(audit.get("corroborated_fragments") or [])
            score = len(cand) * 12.0 - res_sum \
                - 0.1 * len(var_trims) - 3.0 * changed \
                - 2.0 * frags + audit["explain"]["score"]
            if name == "original" and not var_trims:
                score += 0.25
            if best is None or score > best[0]:
                best = (score, name, cand, var_pool, var_trims,
                        audit)
    meta["candidates_evaluated"] = evaluated
    if best is None:
        if prev_rejected:
            meta["slip_action"] = "prev_rejected"
            meta["slip_audit"] = {"checked": True,
                                  "passed": False,
                                  "note": "إنقاذ رفض سابق فشل "
                                          "التدقيق: رفض معلن"}
            return _reject(meta, norm, normal_idx,
                           "رفض السابق وإنقاذ الحوض فشل "
                           "تدقيق v6: رفض معلن")
        meta["slip_action"] = "rejected_unrepaired_slip"
        return _reject(
            meta, norm, normal_idx,
            "تحقق انزلاق v6 فشل (%s) وتعذر بديل آمن: رفض معلن"
            % "؛ ".join(audit0.get("anomalies") or []))
    _score, name, cand, adj_pool, trims, audit = best
    action = {"original": "verified_pass" if not trims
              else "verified_decontaminated"}.get(name, name)
    return _accept(meta, cand, adj_pool, norm, normal_idx,
                   action, trims, audit)


def _accept(meta, pairs, pool, norm, normal_idx, action,
            trims, audit):
    c2 = _c5mod()._c4mod()._c3mod()._c2mod()
    words, meta = c2._accept(meta, pairs, pool, norm, normal_idx,
                             action, trims, audit)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later6"
    meta["whisper_detection_claim"] = False
    for w in words:
        w["source"] = "absolute_slip_later6"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta["note"] = ("تحقق انزلاق v6 رأس-قبل-ذيل/شطر/شظية: %s؛ "
                    "قص مشروط بدليل %d؛ همس unplaced بلا ادعاء كشف"
                    % (action, len(trims)))
    return words, meta


def _reject(meta, norm, normal_idx, reason):
    c2 = _c5mod()._c4mod()._c3mod()._c2mod()
    words, meta = c2._reject(meta, norm, normal_idx, reason)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later6"
    meta["whisper_detection_claim"] = False
    return words, meta


def select_vad_slip_later6(samples, sr=SR):
    sel = dict(_c5mod().select_vad_slip_later5(samples, sr))
    sel["candidate"] = "absolute_slip_later6"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later6(samples, sr=SR, sel=None):
    spans, meta = _c5mod().propose_silence_cuts_slip_later5(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later6"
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
        spans, sel = propose_silence_cuts_slip_later6(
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
