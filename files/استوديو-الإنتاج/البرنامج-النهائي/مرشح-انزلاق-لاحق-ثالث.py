#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق ثالث — تمييز المدمجة الكثيفة من السليمة الطويلة.

فشل الثاني في بوابته المكشوفة (17/19): قصّ رأس مرساة سليمة
طويلة فرفع أقصى خطأ من 0.083 إلى 1.408ث (peak_blue)، وقصّ
رؤوسًا سليمة في حالات نظيفة (0.42/0.53). تشخيص الحالات
المكشوفة: إزالة تلوث الثاني تنسب فائض المدة كله للرأس
(cand=max(expected, end-median)) بلا أي دليل داخلي، بينما
الفائض في السليمة الطويلة ذيلٌ (ضجيج/زائفة بعد نهاية الجملة)
وجسمها متصل من بدايتها. أما رأس المدمجة الحقيقية فمقطع داخلي
مختلف البنية عن جسم الجملة: f0 مختلف بوضوح، أو طاقة أخفض
بخطوة حادة عند حدّ الجملة (زائفة كثيفة بنفس f0 لكن أهدأ)،
أو كثافة إطارات مجهورة/توافقية أضعف.

مبدأ عام (لا حفظ حالات ولا ضبط على محتجزة):
1) لا قص رأس/ذيل بالطول والبقية وحدهما أبدًا. القص مشروط
   بدليل بنية داخلية من الصوت نفسه: مقارنة مقطع الرأس
   المشتبه بجسم الجملة المتوقع (وسيط f0 للإطارات المجهورة،
   وسيط طاقة dB، توافقية، كثافة مجهورة). سليمة طويلة =
   اتصال في كلها فلا قص؛ مدمجة كثيفة = انقطاع في واحد
   منها على الأقل بخطوة عند الحد.
2) موضع القص لا يتجاوز الموضع الشبكي المتوقع إلا لحدّ
   انقطاع داخلي قوي مكتشف قرب المتوقع (بحث نقطة تحول
   f0/طاقة)، فلا يُنسب فائض ذيل للرأس.
3) مرساة طويلة مبكرة جدًا (بقية <-0.8ث) بلا دليل داخلي
   حاسم = غامضة: نقطة صلبة في التدقيق فتُسقط/تُرفض
   بمراجعة معلنة بدل قص صامت أو مرور صامت.
4) بقية آلية الثاني كما هي: تدقيق v2، إصلاح DP، حذف
   شاذ، بادئة؛ بدائل بلا قص وبقص مدققة معًا ويُقبل صفر
   نقاط فقط. همس unplaced بلا ادعاء كشف، اقتراحات فقط
   auto_delete/auto_apply=False، لا حذف آلي ولا نشر ولا
   مدفوع ولا ثري دي، ولا فرض افتراضي ولا opt-in من هنا.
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

FRAME_S = 0.08
HOP_S = 0.05
F0_DEV_MIN = 0.28        # |log2(f0_head/f0_body)| ~ نسبة 1.21
RMS_STEP_MIN_DB = 2.2
RMS_STEP_SOFT_DB = 1.4
HARM_DIFF_MIN = 0.15
VOICED_DIFF_MIN = 0.25
HEAD_RES_MIN = -0.35
HEAD_TRIM_MIN_S = 0.30
AMBIG_RES_S = -0.80
TAIL_EXCESS_MIN_S = 0.35
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40

_c2 = None


def _c2mod():
    global _c2
    if _c2 is None:
        spec = importlib.util.spec_from_file_location(
            "slip3_c2", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-ثاني.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip3_c2"] = m
        spec.loader.exec_module(m)
        _c2 = m
    return _c2


def _dur(z):
    return float(z["end"]) - float(z["start"])


def frame_features(samples, sr, a, b):
    """إطارات (t, rms_db, f0, harm) داخل [a,b]."""
    x = np.asarray(samples, dtype=np.float64)
    win = int(FRAME_S * sr)
    hop = int(HOP_S * sr)
    out = []
    start_i = max(0, int(a * sr))
    end_i = min(len(x), int(b * sr))
    lo_lag = int(sr / 260.0)
    hi_lag = int(sr / 70.0)
    nfft = 1
    while nfft < 2 * win:
        nfft *= 2
    i = start_i
    while i + win <= end_i:
        seg = x[i:i + win]
        seg = seg - seg.mean()
        rms = float(np.sqrt(np.mean(seg ** 2))) + 1e-12
        spec = np.fft.rfft(seg * np.hanning(win), nfft)
        ac = np.fft.irfft(spec * np.conj(spec), nfft)[:hi_lag + 1]
        if ac[0] > 1e-12:
            lag = lo_lag + int(np.argmax(ac[lo_lag:hi_lag + 1]))
            harm = float(ac[lag] / ac[0])
            f0 = sr / lag
        else:
            harm, f0 = 0.0, 0.0
        out.append((i / sr, 20.0 * math.log10(rms), f0, harm))
        i += hop
    return out


def _seg_stats(frames):
    if not frames:
        return None
    voiced = [f[2] for f in frames if f[3] >= 0.25 and f[2] > 0]
    return {
        "n": len(frames),
        "rms_db": float(statistics.median([f[1] for f in frames])),
        "f0": float(statistics.median(voiced)) if len(voiced) >= 3
        else None,
        "harm": float(statistics.median([f[3] for f in frames])),
        "voiced_frac": len(voiced) / len(frames),
    }


def _contrast(seg, body):
    """تباين مقطع مشتبه ضد جسم الجملة؛ دليل انقطاع داخلي؟"""
    if seg is None or body is None:
        return {"evidence": False, "f0_dev": None,
                "rms_step_db": None, "harm_diff": None,
                "voiced_diff": None, "score": 0.0}
    f0_dev = None
    if seg["f0"] and body["f0"]:
        f0_dev = abs(math.log2(seg["f0"] / body["f0"]))
    rms_step = body["rms_db"] - seg["rms_db"]
    harm_diff = body["harm"] - seg["harm"]
    voiced_diff = body["voiced_frac"] - seg["voiced_frac"]
    signals = sum([
        f0_dev is not None and f0_dev >= 0.15,
        rms_step >= RMS_STEP_SOFT_DB,
        harm_diff >= 0.10,
        voiced_diff >= 0.15])
    evidence = (
        (f0_dev is not None and f0_dev >= F0_DEV_MIN)
        or rms_step >= RMS_STEP_MIN_DB
        or (rms_step >= RMS_STEP_SOFT_DB
            and (harm_diff >= HARM_DIFF_MIN
                 or voiced_diff >= VOICED_DIFF_MIN))
        or signals >= 3)
    score = (6.0 * (f0_dev or 0.0) + max(0.0, rms_step)
             + 4.0 * max(0.0, harm_diff)
             + 4.0 * max(0.0, voiced_diff))
    return {"evidence": bool(evidence),
            "f0_dev": None if f0_dev is None else round(f0_dev, 3),
            "rms_step_db": round(rms_step, 2),
            "harm_diff": round(harm_diff, 3),
            "voiced_diff": round(voiced_diff, 3),
            "score": round(score, 3)}


def _boundary(samples, sr, lo, hi, direction, seg_lo, seg_hi):
    """أقوى نقطة تحول داخلية في [lo,hi]؛ (t, قوة) أو None.

    direction='head': بعد الحد جسم أعلى/مختلف؛ 'tail': قبل
    الحد جسم وبعده مقطع مختلف/أهدأ. القوة بمقياس _contrast.
    نافذتا المقارنة داخل المرساة [seg_lo,seg_hi] حصرًا فلا
    يُحتسب صمت خارجها حدًّا داخليًا.
    """
    best = None
    t = lo
    while t <= hi:
        before = _seg_stats(frame_features(
            samples, sr, max(seg_lo, t - 0.5), t - 0.02))
        after = _seg_stats(frame_features(
            samples, sr, t + 0.02, min(seg_hi, t + 0.5)))
        if before and after and before["n"] >= 5 and after["n"] >= 5:
            c = _contrast(before, after) if direction == "head" \
                else _contrast(after, before)
            if best is None or c["score"] > best[1]["score"]:
                best = (round(t, 3), c)
        t += HOP_S
    return best


def _median_core_dur(chosen):
    raw = float(statistics.median([_dur(z) for z in chosen]))
    core = [_dur(z) for z in chosen if _dur(z) <= 1.35 * raw]
    return float(statistics.median(core)) if core else raw


def head_evidence(samples, sr, start, expected, end):
    """دليل أن [start,expected] مقطع غريب لا بداية الجملة.

    مقارنة مقطع كاملة، وإن خفّفها اختلاط جسم المقارنة بذيل
    المقطع الغريب (متوقع قبل الحد الحقيقي) فحدّ انقطاع داخلي
    قوي قرب المتوقع دليل مستقل.
    """
    head = _seg_stats(frame_features(
        samples, sr, start + 0.05, expected - 0.05))
    body = _seg_stats(frame_features(
        samples, sr, expected + 0.10,
        min(end, expected + 1.7)))
    if head is None or body is None or head["n"] < 4 \
            or body["n"] < 6:
        return {"evidence": False, "score": 0.0,
                "note": "إطارات غير كافية"}
    ev = _contrast(head, body)
    bnd = _boundary(
        samples, sr, max(start + 0.25, expected - 0.30),
        min(end - 0.8, expected + 0.70), "head", start, end)
    if bnd and bnd[1]["evidence"] and bnd[1]["score"] >= 4.5 \
            and bnd[1]["score"] >= ev["score"] + 0.5:
        ev = dict(ev)
        ev["evidence"] = True
        ev["boundary_t"] = bnd[0]
        ev["boundary"] = bnd[1]
    return ev


def _expected_start(c2, pairs, pool, n_lines, dur, i, start):
    """متوقع بداية: استيفاء محلي للوسط، شبكي للطرفين.

    الشبكي وحده يتلوث بانزلاق التعيين نفسه فيبدو المدمج
    محاذيًا؛ والمحلي وحده يضخّم استقراء الطرفين ويتشوه
    بجار خاطئ واحد، فعندها الشبكي إن كان أمام البداية.
    """
    step, intercept = c2._lattice(pairs, pool, n_lines, dur)
    glob = intercept + i * step
    placed = [p[0] for p in sorted(pairs)]
    local = c2._local_residuals(pairs, pool)
    if i in (placed[0], placed[-1]) or i not in local:
        expected = glob
    elif local[i][1] > start:
        expected = local[i][1]
    else:
        expected = glob
    return expected, start - expected


def _expected_candidates(c2, pairs, pool, n_lines, dur, i):
    step, intercept = c2._lattice(pairs, pool, n_lines, dur)
    cands = [intercept + i * step]
    local = c2._local_residuals(pairs, pool)
    if i in local:
        cands.append(local[i][1])
    return cands


def _best_head_evidence(c2, pairs, pool, n_lines, dur, i,
                        start, end, samples, sr):
    """أقوى دليل رأس عبر متوقعي المحلي والشبكي.

    أحدهما قد يتلوث بانزلاق الجيران والآخر لا؛ الدليل
    الداخلي نفسه هو الحكم لا المتوقع وحده.
    """
    best = None
    for expected in _expected_candidates(
            c2, pairs, pool, n_lines, dur, i):
        if expected - start < HEAD_TRIM_MIN_S:
            continue
        ev = head_evidence(samples, sr, start, expected, end)
        ev = dict(ev)
        ev["expected"] = round(expected, 3)
        if best is None or (ev["evidence"], ev.get("score", 0)) \
                > (best["evidence"], best.get("score", 0)):
            best = ev
    return best


def _decontaminate_pass(pairs, pool, n_lines, dur, samples, sr=SR):
    """مرور قص واحد مشروط بدليل بنية داخلية فقط."""
    c2 = _c2mod()
    pairs = sorted(pairs)
    if len(pairs) < 3 or samples is None:
        return pool, []
    chosen = [pool[j] for _i, j in pairs]
    median_dur = _median_core_dur(chosen)
    out = list(pool)
    trims = []
    for i, j in pairs:
        z = dict(pool[j])
        start, end = float(z["start"]), float(z["end"])
        d = end - start
        expected, res = _expected_start(
            c2, pairs, pool, n_lines, dur, i, start)
        new_start, new_end = start, end
        kinds = []
        evidence = {}
        # رأس: مبكر عن الشبكة + انقطاع داخلي (لا طول وحده:
        # مدمجة قد لا تطول إن قُص ذيلها، وسليمة طويلة متصلة)
        if d > 0.65 * median_dur:
            ev = _best_head_evidence(
                c2, pairs, pool, n_lines, dur, i, start, end,
                samples, sr)
            if ev is not None:
                evidence["head"] = ev
                expected = ev["expected"]
                res = start - expected
            if ev is not None and ev["evidence"] \
                    and res < HEAD_RES_MIN:
                cand = ev.get("boundary_t", expected)
                cand = min(cand, expected + 0.75,
                           end - max(1.0, 0.40 * median_dur))
                if cand - start >= 0.25:
                    new_start = cand
                    kinds.append("head_merged_trim_v3")
        # ذيل: فائض بعد جسم متوقع + مقطع ذيل مختلف البنية
        tail_from = new_start + 1.15 * median_dur
        if end - new_start > 1.20 * median_dur \
                and end - tail_from >= TAIL_EXCESS_MIN_S:
            body = _seg_stats(frame_features(
                samples, sr, new_start + 0.10,
                min(end, new_start + 1.7)))
            tail = _seg_stats(frame_features(
                samples, sr, tail_from + 0.05, end))
            if body and tail and tail["n"] >= 4:
                ev = _contrast(tail, body)
                # وادٍ صامت داخل الذيل دليل حدّ فاصل أيضًا
                frames = frame_features(
                    samples, sr, tail_from, end)
                valley = (sum(1 for f in frames
                              if f[1] < body["rms_db"] - 12.0)
                          / max(len(frames), 1))
                ev["valley_frac"] = round(valley, 3)
                if valley >= 0.15:
                    ev["evidence"] = True
                evidence["tail"] = ev
                if ev["evidence"]:
                    cand = tail_from
                    bnd = _boundary(
                        samples, sr,
                        new_start + 0.80 * median_dur,
                        end - 0.20, "tail",
                        new_start, end)
                    if bnd and bnd[1]["evidence"] \
                            and bnd[1]["score"] >= ev["score"] + 1.0 \
                            and bnd[0] - new_start \
                            >= 0.80 * median_dur:
                        cand = bnd[0]
                        evidence["tail_boundary"] = {
                            "t": bnd[0], **bnd[1]}
                    if end - cand >= 0.25:
                        new_end = cand
                        kinds.append("tail_merged_trim_v3")
        if kinds:
            z["start"] = round(new_start, 3)
            z["end"] = round(new_end, 3)
            z["decontaminated"] = "+".join(kinds)
            z["original_start"] = round(start, 3)
            z["original_end"] = round(end, 3)
            z["internal_evidence"] = evidence
            out[j] = z
            trims.append({"line": i, "kind": "+".join(kinds),
                          "from": [round(start, 3),
                                   round(end, 3)],
                          "to": [round(new_start, 3),
                                 round(new_end, 3)],
                          "evidence": evidence})
    return out, trims



def decontaminate_v3(pairs, pool, n_lines, dur, samples, sr=SR):
    """قص مشروط بدليل داخلي، بمرورين: قص رأس مدمج يصحح
    متوقع جاره التالي الذي كان منحرفًا بسببه فيُكشف قصه."""
    adj, trims = _decontaminate_pass(
        pairs, pool, n_lines, dur, samples, sr)
    adj2, trims2 = _decontaminate_pass(
        pairs, adj, n_lines, dur, samples, sr)
    if trims2:
        by_line = {t["line"]: t for t in trims}
        for t in trims2:
            if t["line"] in by_line:
                by_line[t["line"]]["to"] = t["to"]
                by_line[t["line"]]["kind"] += "+" + t["kind"]
            else:
                trims.append(t)
        return adj2, trims
    return adj, trims


def verify_slip_v3(pairs, pool, n_lines, dur, samples=None, sr=SR):
    """تدقيق v2 + غموض مرساة طويلة مبكرة بلا دليل داخلي."""
    c2 = _c2mod()
    audit = c2.verify_slip_v2(pairs, pool, n_lines, dur)
    audit = dict(audit)
    audit["anomalies"] = list(audit.get("anomalies") or [])
    audit["ambiguous_long_early"] = []
    if samples is None or len(pairs) < 3:
        return audit
    pairs = sorted(pairs)
    chosen = [pool[j] for _i, j in pairs]
    median_dur = _median_core_dur(chosen)
    for i, j in pairs:
        z = pool[j]
        if z.get("decontaminated"):
            continue
        start, end = float(z["start"]), float(z["end"])
        expected, res = _expected_start(
            c2, pairs, pool, n_lines, dur, i, start)
        ev = _best_head_evidence(
            c2, pairs, pool, n_lines, dur, i, start, end,
            samples, sr)
        if ev is not None and start - ev["expected"] < -0.65:
            res = start - ev["expected"]
            if ev["evidence"]:
                audit["ambiguous_long_early"].append(
                    {"line": i, "residual_s": round(res, 3),
                     "evidence": ev, "detected_untrimmed": True})
                audit["anomalies"].append(
                    "رأس مدمج مكتشف بدليل داخلي غير مقصوص سطر "
                    "%d بقية %+.2fث" % (i, res))
                audit["points"] = audit.get("points", 0) + 2
                if audit.get("first_anomaly_line") is None \
                        or i < audit["first_anomaly_line"]:
                    audit["first_anomaly_line"] = i
            elif res < AMBIG_RES_S and \
                    _dur(z) > 1.15 * median_dur:
                audit["ambiguous_long_early"].append(
                    {"line": i, "residual_s": round(res, 3),
                     "evidence": ev})
                audit["anomalies"].append(
                    "مرساة طويلة مبكرة غامضة سطر %d بقية %+.2fث "
                    "بلا انقطاع داخلي: مراجعة لا قص صامت"
                    % (i, res))
                audit["points"] = audit.get("points", 0) + 2
                if audit.get("first_anomaly_line") is None \
                        or i < audit["first_anomaly_line"]:
                    audit["first_anomaly_line"] = i
    audit["hard_fail"] = audit.get("points", 0) > 0
    audit["passed"] = audit.get("points", 0) == 0
    return audit


def align_slip_later3(lines, samples, sr=SR):
    c2 = _c2mod()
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
    meta["candidate"] = "absolute_slip_later3"
    meta["method"] = ("collapse_deeper_plus_slip_v3_"
                      "internal_structure_decontaminate")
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
    audit0 = verify_slip_v3(pairs, pool, n, dur, x, sr)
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
    # حذف سطر غامض طويل مبكر بديل صريح (مراجعة لا قص)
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
    best = None
    seen = set()
    for name, cand in candidates:
        key = tuple(sorted(cand))
        if key in seen or len(cand) < max(
                MIN_PLACED, math.ceil(MIN_PLACED_FRAC * n)):
            continue
        seen.add(key)
        adj_pool, trims = decontaminate_v3(
            cand, pool, n, dur, x, sr)
        variants = [(pool, [])]
        if trims:
            variants.append((adj_pool, trims))
        for var_pool, var_trims in variants:
            audit = verify_slip_v3(cand, var_pool, n, dur, x, sr)
            if not audit["passed"]:
                continue
            res_sum = sum(min(abs(float(v)), 2.0)
                          for v in audit["residuals_s"].values())
            orig_map = dict(pairs)
            changed = sum(1 for i, j in cand
                          if i in orig_map and orig_map[i] != j)
            score = len(cand) * 12.0 - res_sum \
                - 0.1 * len(var_trims) - 3.0 * changed \
                - 0.1 * len(audit["unexplained_strong_unused"])
            if name == "original" and not var_trims:
                score += 0.25  # تفضيل عدم التدخل عند التعادل
            if best is None or score > best[0]:
                best = (score, name, cand, var_pool, var_trims,
                        audit)
    if best is None:
        meta["slip_action"] = "rejected_unrepaired_slip"
        return _reject(
            meta, norm, normal_idx,
            "تحقق انزلاق v3 فشل (%s) وتعذر بديل آمن: رفض معلن"
            % "؛ ".join(audit0["anomalies"]))
    _score, name, cand, adj_pool, trims, audit = best
    action = {"original": "verified_pass" if not trims
              else "verified_decontaminated"}.get(name, name)
    return _accept(meta, cand, adj_pool, norm, normal_idx,
                   action, trims, audit)


def _accept(meta, pairs, pool, norm, normal_idx, action,
            trims, audit):
    c2 = _c2mod()
    words, meta = c2._accept(meta, pairs, pool, norm, normal_idx,
                             action, trims, audit)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later3"
    meta["whisper_detection_claim"] = False
    for w in words:
        w["source"] = "absolute_slip_later3"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta["note"] = ("تحقق انزلاق v3 ببنية داخلية: %s؛ قص "
                    "مشروط بدليل %d؛ همس unplaced بلا ادعاء كشف"
                    % (action, len(trims)))
    return words, meta


def _reject(meta, norm, normal_idx, reason):
    c2 = _c2mod()
    words, meta = c2._reject(meta, norm, normal_idx, reason)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later3"
    meta["whisper_detection_claim"] = False
    return words, meta


def select_vad_slip_later3(samples, sr=SR):
    sel = dict(_c2mod().select_vad_slip_later2(samples, sr))
    sel["candidate"] = "absolute_slip_later3"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later3(samples, sr=SR, sel=None):
    spans, meta = _c2mod().propose_silence_cuts_slip_later2(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later3"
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
        spans, sel = propose_silence_cuts_slip_later3(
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
