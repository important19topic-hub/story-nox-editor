#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق — تحقق انزلاق/موضع مطلق للمحاذاة الكاملة.

المشكلة المكشوفة (بوابة انهيار أعمق لاحق، صارت مكشوفة):
انزلاق شامل عند سطر محجوب يمر صامتًا أحيانًا: MAE حتى 8.96ث
و5.47ث وأقصى خطأ 15.46ث مع alignment_rejected=False. صورته:
سطر محجوب (-20dB) لا مرساة له فيُسند السطر لمرساة السطر
التالي ويتزحزح الباقي، أو تُدخل قطعة مدمجة/زائفة قصيرة
فتتزحزح السطور للخلف وينتهي آخر سطر قبل نهاية الملف بكثير.

هذا المرشح طبقة تحقق مستقلة فوق مرشح انهيار أعمق لاحق:
1) فحص موضع مطلق للتعيين المختار (كاملًا أو جزئيًا) لا يعتمد
   على درجة الـDP نفسها: فواصل بين بدايات السطور لكل خطوة
   سطر مقابل وسيطها (طويلة >=1.65× أو مضغوطة <=0.58×)،
   مراسي قوية غير مستخدمة لا يفسرها سطر غير موضوع في موضعها
   المتوقع، مراسي مختارة ضعيفة (منقذة مشتبهة/زائدة/قصيرة
   بوضوح/توافقية منخفضة)، طرفا الملف (رأس/ذيل صمت مقابل
   وسيط الفاصل وامتداد السطور مقابل مدة الملف/عددها)، وبقايا
   البدايات عن خط موضع قوي (وسيط فاصل + وسيط تقاطع).
   سطر غير موضوع معلن يفسر فاصلًا طويلًا ومرساة قوية في
   موضعه، فلا يُعاقب الإنقاذ الجزئي الصحيح.
2) عند فشل الفحص لا مرور صامت: إصلاح DP مقيد على مجموعة
   المراسي نفسها بتخطي سطر (محجوب: يتزحزح الباقي +1) أو
   تخطي مرساة (زائفة مدخلة: يتزحزح الباقي -1) أو تخطيهما،
   بعقوبات فاصل شاذ وجودة مرساة وتخطٍّ، ويُقبل الإصلاح فقط
   إن اجتاز الفحص نفسه بنقاط صفر وبقي >=40% و>=3 سطور ولم يفقد أكثر
   من 3 سطور عن الأصل.
3) إن تعذر الإصلاح: إنقاذ بادئة قبل أول شذوذ إن اجتازت
   الفحص وكفت، وإلا رفض كامل معلن وكل السطور unplaced_review.
همس أخفت unplaced بلا ادعاء كشف إطلاقًا كما السابق، اقتراحات
فقط auto_delete/auto_apply=False، لا حذف آلي ولا نشر ولا
مدفوع ولا ثري دي، ولا فرض افتراضي أبدًا من بيانات مركبة؛
--opt-in صريح فقط بمسار الدمج إن نجح (اسم مقترح: انزلاق-لاحق).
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
FAIL_POINTS = 2
SKIP_LINE_PEN = 4.0
SKIP_ANCHOR_PEN = 1.5
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40
MAX_LOST_LINES = 3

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
        _prev = _load("slip_later_prev",
                      "مرشح-انهيار-أعمق-لاحق.py")
    return _prev


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def _label(z):
    return (z.get("extra_anchor") or {}).get("label")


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


def verify_absolute_slip(pairs, pool, n_lines, dur):
    """فحص موضع مطلق لتعيين [(سطر, مرساة)]؛ يرجع تدقيقًا.

    لا يستخدم الحقيقة ولا درجة الـDP: فواصل/أطراف/مراسي غير
    مستخدمة/ضعف مختارة/بقايا خطية فقط."""
    pairs = sorted(pairs)
    audit = {"checked": bool(pairs), "points": 0,
             "hard_fail": False, "passed": True,
             "anomalies": [], "first_anomaly_line": None,
             "median_step_s": None, "median_anchor_dur_s": None,
             "interval_ratios": [], "weak_chosen": [],
             "unexplained_strong_unused": [],
             "head_gap_s": None, "tail_gap_s": None,
             "span_ratio": None, "max_residual_s": None,
             "placed_count": len(pairs), "n_lines": n_lines}
    if len(pairs) < 3 or n_lines < 3:
        audit["anomalies"].append("سطور موضوعة <3: لا تحقق كافٍ")
        audit["points"] = FAIL_POINTS
        audit["passed"] = False
        return audit
    chosen = [pool[j] for _i, j in pairs]
    starts = [float(z["start"]) for z in chosen]
    line_idx = [i for i, _j in pairs]
    median_dur = float(statistics.median([_dur(z)
                                          for z in chosen]))
    steps = []
    ratios_raw = []
    for k in range(1, len(pairs)):
        di = line_idx[k] - line_idx[k - 1]
        if di > 0:
            steps.append((starts[k] - starts[k - 1]) / di)
            ratios_raw.append((k, di, starts[k] - starts[k - 1]))
    median_step = float(statistics.median(steps)) if steps \
        else (dur / max(n_lines, 1))
    audit["median_step_s"] = round(median_step, 3)
    audit["median_anchor_dur_s"] = round(median_dur, 3)
    points = 0
    first_anomaly = None

    def note(line_i, text, pts, track=True):
        nonlocal points, first_anomaly
        points += pts
        audit["anomalies"].append(text)
        if track and (first_anomaly is None
                      or line_i < first_anomaly):
            first_anomaly = line_i

    # فواصل شاذة لكل خطوة سطر
    for k, di, gap in ratios_raw:
        ratio = (gap / di) / median_step if median_step else 1.0
        audit["interval_ratios"].append(round(ratio, 3))
        if ratio >= EXTREME_LONG_RATIO or \
                ratio <= EXTREME_SHORT_RATIO:
            note(line_idx[k],
                 "فاصل متطرف قبل سطر %d: %.2f×وسيط" % (
                     line_idx[k], ratio), 3)
        elif ratio >= LONG_RATIO or ratio <= SHORT_RATIO:
            note(line_idx[k],
                 "فاصل شاذ قبل سطر %d: %.2f×وسيط" % (
                     line_idx[k], ratio), 2)
    # مراسي مختارة ضعيفة
    for (i, _j), z in zip(pairs, chosen):
        wr = _weak_reasons(z, median_dur)
        if wr:
            audit["weak_chosen"].append(
                {"line": i, "start": round(float(z["start"]), 3),
                 "reasons": wr})
            note(i, "مرساة ضعيفة لسطر %d: %s" % (
                i, "،".join(wr)), 2)
    # خط موضع قوي وبقايا
    intercept = float(statistics.median(
        [s - i * median_step for s, i in zip(starts, line_idx)]))
    residuals = [abs(s - (intercept + i * median_step))
                 for s, i in zip(starts, line_idx)]
    audit["max_residual_s"] = round(max(residuals), 3) \
        if residuals else None
    big = [line_idx[k] for k, r in enumerate(residuals)
           if r > max(2.0, 0.45 * median_step)]
    if len(big) >= 2:
        note(big[0], "بقايا موضع كبيرة لسطور %s" % big, 2,
             track=False)
    elif residuals and max(residuals) > 0.8 * median_step:
        note(line_idx[int(np.argmax(residuals))],
             "بقية موضع متطرفة %.2fث" % max(residuals), 2,
             track=False)
    # مراسي قوية غير مستخدمة غير مفسرة بسطر غير موضوع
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
            continue  # تتداخل مختارة: قطعة/بديل لا سطر مفقود
        expected_unplaced = [intercept + i * median_step
                             for i in unplaced]
        if any(abs(float(z["start"]) - e) <= 0.45 * median_step
               for e in expected_unplaced):
            continue  # تفسرها سطور غير موضوعة معلنة
        audit["unexplained_strong_unused"].append(
            {"start": round(float(z["start"]), 3),
             "dur_s": round(_dur(z), 3),
             "label": _label(z)})
    n_unused = len(audit["unexplained_strong_unused"])
    if n_unused >= 2:
        note(line_idx[0],
             "مراسي قوية غير مستخدمة غير مفسرة %d" % n_unused, 3)
    elif n_unused == 1:
        # موضعها يحدد أول سطر مشتبه: أول موضوع بعدها
        u_start = audit["unexplained_strong_unused"][0]["start"]
        after = [i for i, s in zip(line_idx, starts)
                 if s > u_start]
        note(after[0] if after else line_idx[-1],
             "مرساة قوية غير مستخدمة غير مفسرة عند %.1f" % u_start,
             2)
    # أطراف مطلقة (عند وضع أول/آخر سطر)
    head = starts[0]
    tail = dur - float(chosen[-1]["end"])
    audit["head_gap_s"] = round(head, 3)
    audit["tail_gap_s"] = round(tail, 3)
    if line_idx[0] == 0 and head > HEAD_MED_MULT * median_step:
        note(0, "رأس صمت %.1f>%.1f×وسيط فاصل" % (
            head, HEAD_MED_MULT), 2)
    if line_idx[-1] == n_lines - 1 and \
            tail > TAIL_MED_MULT * median_step:
        note(line_idx[-1], "ذيل صمت %.1f>%.1f×وسيط فاصل" % (
            tail, TAIL_MED_MULT), 2)
    if line_idx[-1] > line_idx[0]:
        span_step = (starts[-1] - starts[0]) / \
            (line_idx[-1] - line_idx[0])
        expected_step = dur / max(n_lines, 1)
        audit["span_ratio"] = round(span_step / expected_step, 3) \
            if expected_step else None
        if line_idx[0] == 0 and line_idx[-1] == n_lines - 1 and \
                not (SPAN_RATIO_LO <= audit["span_ratio"]
                     <= SPAN_RATIO_HI):
            note(line_idx[-1],
                 "امتداد سطور %.2f×متوقع المدة" % audit[
                     "span_ratio"], 2)
    audit["points"] = points
    audit["first_anomaly_line"] = first_anomaly
    audit["hard_fail"] = points >= FAIL_POINTS
    audit["passed"] = not audit["hard_fail"]
    return audit


def _anchor_quality(z, median_dur):
    q = 10.0 + 2.0 * _harm(z) + \
        min(20.0, float(z.get("peak_excess_db") or 0)) / 10.0
    if median_dur:
        q -= 6.0 * min(1.5, abs(math.log(
            max(_dur(z), 0.1) / median_dur)))
    if z.get("rescued_suspect"):
        q -= 14.0
    if (z.get("extra_anchor") or {}).get("extra_suspect"):
        q -= 14.0
    if (z.get("extra_anchor") or {}).get("merged_suspect"):
        q -= 2.0
    if median_dur and _dur(z) < WEAK_DUR_FRAC * median_dur:
        q -= 14.0  # قصيرة بوضوح: لا تملأ سطرًا محجوبًا
    return q


def repair_assignment(pairs, pool, n_lines, dur):
    """DP إصلاح بتخطي سطر/مرساة؛ يرجع (أزواج، درجة) أو None."""
    if not pool or n_lines < 3:
        return None
    chosen = [pool[j] for _i, j in sorted(pairs)] or pool
    median_dur = float(statistics.median([_dur(z)
                                          for z in chosen]))
    steps = []
    sp = sorted(pairs)
    for k in range(1, len(sp)):
        di = sp[k][0] - sp[k - 1][0]
        if di > 0:
            steps.append((float(pool[sp[k][1]]["start"])
                          - float(pool[sp[k - 1][1]]["start"])) / di)
    median_step = float(statistics.median(steps)) if steps \
        else dur / max(n_lines, 1)
    intercept = float(statistics.median(
        [float(pool[j]["start"]) - i * median_step
         for i, j in sp])) if sp else 0.0
    from functools import lru_cache

    # حالة: سطر i، مرساة j، آخر موضوع (سطر، مرساة) أو -1
    @lru_cache(maxsize=None)
    def best(i, j, prev_i, prev_j):
        if i >= n_lines:
            # عقوبة ذيل إن وُضع آخر سطر وبقي صمت طويل
            pen = 0.0
            if prev_i == n_lines - 1 and prev_j >= 0:
                tail = dur - float(pool[prev_j]["end"])
                if tail > TAIL_MED_MULT * median_step:
                    pen = 12.0
            return (-pen, ())
        if j >= len(pool):
            # بقية السطور غير موضوعة
            return (-SKIP_LINE_PEN * (n_lines - i), ())
        options = []
        # تخطي سطر (محجوب)
        s, p = best(i + 1, j, prev_i, prev_j)
        options.append((s - SKIP_LINE_PEN, p))
        # تخطي مرساة: القوية غالية (سطر حقيقي محتمل)،
        # الضعيفة/الزائفة رخيصة
        zj = pool[j]
        strong = (_dur(zj) >= STRONG_DUR_FRAC * median_dur
                  and _harm(zj) >= STRONG_HARM_MIN
                  and not (zj.get("extra_anchor") or {}).get(
                      "extra_suspect")
                  and not zj.get("rescued_suspect"))
        s, p = best(i, j + 1, prev_i, prev_j)
        options.append((s - (8.0 if strong
                             else SKIP_ANCHOR_PEN), p))
        # إسناد
        z = pool[j]
        q = _anchor_quality(z, median_dur)
        expected = intercept + i * median_step
        q -= min(3.0, 0.15 * abs(float(z["start"]) - expected))
        if prev_j < 0 and i == 0 and \
                float(z["start"]) > HEAD_MED_MULT * median_step:
            q -= 12.0  # رأس صمت مطلق: انزلاق شامل محتمل
        if prev_j >= 0:
            di = i - prev_i
            gap = float(z["start"]) - float(pool[prev_j]["start"])
            if gap <= 0:
                q = None
            else:
                ratio = (gap / max(di, 1)) / median_step
                q -= min(30.0, 30.0 * max(
                    0.0, abs(math.log(max(ratio, 1e-6)))
                    - math.log(1.35)))
        if q is not None:
            s, p = best(i + 1, j + 1, i, j)
            options.append((s + q, ((i, j),) + p))
        return max(options, key=lambda t: t[0])

    score, repaired = best(0, 0, -1, -1)
    repaired = list(repaired)
    if len(repaired) < max(MIN_PLACED,
                           math.ceil(MIN_PLACED_FRAC * n_lines)):
        return None
    if len(repaired) < len(pairs) - MAX_LOST_LINES:
        return None
    return repaired, round(float(score), 3)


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
                not anchor.get("split_piece"):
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
                "confidence": 0.55,
                "source": "absolute_slip_later_repair",
                "anchor_label": ea.get("label"),
                "rescued_suspect": bool(
                    anchor.get("rescued_suspect")),
                "auto_delete": False, "auto_apply": False})
    words.sort(key=lambda w: w["start"])
    return words


def align_slip_later(lines, samples, sr=SR):
    """محاذاة السابق + تحقق انزلاق مطلق وإصلاح/رفض معلن."""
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
    meta["candidate"] = "absolute_slip_later"
    meta["method"] = "collapse_deeper_plus_absolute_slip_verify"
    if meta.get("alignment_rejected") or not words:
        meta["slip_audit"] = {"checked": False,
                              "passed": None,
                              "note": "السابق رفض أصلًا: لا انزلاق "
                                      "صامت ممكن"}
        meta["slip_action"] = "prev_rejected"
        return words, meta
    pool = meta.get("anchors") or []
    pairs = [tuple(p) for p in (meta.get("chosen_pairs") or [])]
    if not pairs or not pool:
        meta["slip_audit"] = {"checked": False, "passed": False,
                              "anomalies": ["لا أزواج/مراسي للتحقق"]}
        meta["slip_action"] = "unverifiable_rejected"
        return _reject(meta, norm, normal_idx,
                       "تعذر تحقق الانزلاق: لا أزواج مختارة")
    audit = verify_absolute_slip(pairs, pool, len(normal_idx), dur)
    meta["slip_audit"] = audit
    if audit["passed"]:
        meta["slip_action"] = "verified_pass"
        return words, meta
    # إصلاح DP بتخطي سطر/مرساة
    repaired = repair_assignment(pairs, pool, len(normal_idx), dur)
    if repaired is not None:
        rpairs, rscore = repaired
        raudit = verify_absolute_slip(
            rpairs, pool, len(normal_idx), dur)
        meta["slip_repair_audit"] = raudit
        meta["slip_repair_score"] = rscore
        if raudit["passed"] and raudit["points"] == 0 \
                and rpairs != pairs:
            return _accept_repaired(
                meta, rpairs, pool, norm, normal_idx,
                "repaired_skip_line_or_anchor")
    # إنقاذ بادئة قبل أول شذوذ
    first = audit.get("first_anomaly_line")
    if first is not None:
        prefix = [(i, j) for i, j in pairs if i < first]
        if len(prefix) >= max(MIN_PLACED, math.ceil(
                MIN_PLACED_FRAC * len(normal_idx))):
            paudit = verify_absolute_slip(
                prefix, pool, len(normal_idx), dur)
            meta["slip_prefix_audit"] = paudit
            if paudit["passed"] and paudit["points"] == 0:
                return _accept_repaired(
                    meta, prefix, pool, norm, normal_idx,
                    "prefix_salvage_before_slip")
    meta["slip_action"] = "rejected_unrepaired_slip"
    return _reject(
        meta, norm, normal_idx,
        "تحقق انزلاق مطلق فشل (%s) وتعذر إصلاح آمن: رفض معلن "
        "بدل محاذاة منزلقة صامتة" % "؛ ".join(audit["anomalies"]))


def _accept_repaired(meta, pairs, pool, norm, normal_idx, action):
    words = _words_from_pairs(pairs, pool, norm, normal_idx)
    placed = {i for i, _j in pairs}
    whisper_unplaced = [u for u in meta.get("unplaced_lines", [])
                        if u.get("kind") == "whisper"]
    meta = dict(meta)
    meta["alignment_rejected"] = False
    meta["partial_alignment"] = len(pairs) < len(normal_idx)
    meta["placed_count"] = len(pairs)
    meta["placed_frac"] = round(len(pairs) / max(len(normal_idx), 1), 3)
    meta["chosen_pairs"] = [list(p) for p in pairs]
    meta["chosen_anchors"] = [pool[j] for _i, j in pairs]
    meta["slip_action"] = action
    meta["unplaced_lines"] = whisper_unplaced + [{
        "sent": normal_idx[i], "kind": "normal",
        "status": "unplaced_review", "detection_claim": False,
        "note": "سطر أزاله تحقق الانزلاق/الإصلاح: مراجعة بشرية، "
                "بلا قص"}
        for i in range(len(normal_idx)) if i not in placed]
    meta["note"] = ("تحقق انزلاق مطلق: %s؛ همس أخفت unplaced "
                    "بلا ادعاء كشف" % action)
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


def select_vad_slip_later(samples, sr=SR):
    sel = dict(_prevmod().select_vad_collapse_deeper(samples, sr))
    sel["candidate"] = "absolute_slip_later"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later(samples, sr=SR, sel=None):
    spans, meta = _prevmod().propose_silence_cuts_collapse_deeper(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later"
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
        spans, sel = propose_silence_cuts_slip_later(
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
