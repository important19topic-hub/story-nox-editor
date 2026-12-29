#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح محاذاة مرساة زائدة — لاحق لمحاذاة شاملة وهمس أخفت.

تشخيص البوابة المكشوفة السابقة (فشل 15/16، نجاح شامل 2/6):
المراسي الزائدة (كلام قصير بصوت آخر في الفجوات) ظهرت بصورتين:
(أ) نقية: مدة 1.3-1.9ث ونسبة حدة f0 إلى وسيط المجموعة
1.24-1.42، بينما الحقيقية ~3ث ونسبتها 0.83-1.12؛
(ب) مدمجة مع جملة حقيقية: مدة 4.5-6.2ث وقوة تعديل سعة
am_strength منخفضة 0.09-0.25 مقابل 0.34-0.48 للحقيقية النقية.
الـDP السابق عاقب المدمجة الطويلة بتماثل مع القصيرة
(18*|log|) فاختار الزائدة النقية أحيانًا أو تقاربت البدائل
فهامش غموض 0.46-0.72 ورفض آمن في 4/6 شاملة.

المبادئ العامة هنا (لا ضبط على بوابة محتجزة):
1) تصنيف مرساة زائدة: قصيرة بوضوح عن وسيط مدد المجموعة وعن
   المدة المتوقعة من كلمات السطور معًا، وحدتها منحرفة عن
   وسيط المجموعة (نسبة خارج 0.85-1.18) معًا — شرطان لا واحد،
   فجملة حقيقية قصيرة بنفس صوت الراوي لا تُستبعد.
2) استبعاد الزائدة من مجموعة الـDP فقط إن بقيت مراسي كافية
   للسطور ولم تكن الزائدة أغلبية (وإلا الوسيط غير موثوق):
   عندها عقوبة شديدة في الدرجة بدل الاستبعاد، ورفض الغموض
   الآمن بهامش 2.5 نفسه باقٍ كما هو.
3) مدة غير متماثلة: القصيرة عن المتوقع عقوبتها كاملة،
   والطويلة أخف (ذيل مدمج/وقفة لا ينفي بداية الجملة)،
   والمدمجة المشتبة (طويلة + am منخفض) يُسقف ذيلها في
   الدرجة وفي توزيع الكلمات عند بداية+متوقع تقريبًا.
4) عقوبة انحراف حدة متدرجة لأي مرساة، فالزائدة الأطول أو
   بنفس الحدة لا تفوز بسهولة ولا تُدعى حقيقية.
باقي الأمان موروث حرفيًا من المرشح السابق: تدقيق خداع
الجزر، حرس قص -50dB، همس أخفت unplaced بلا ادعاء كشف
إطلاقًا، اقتراحات فقط auto_delete/auto_apply=False،
review/no_speech بلا قص، ولا فرض افتراضي أبدًا من بيانات
مركبة؛ --opt-in صريح فقط بمسار الدمج.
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

WORDS_SEC = 0.55
PEAK_CAP_DB = 14.0
HARM_BONUS = 6.0
POSITION_PEN_WEIGHT = 4.0
AMBIGUITY_MARGIN = 2.5
SHORT_MEDIAN_FRAC = 0.62
SHORT_EXPECTED_FRAC = 0.70
F0_RATIO_LO = 0.85
F0_RATIO_HI = 1.18
MERGED_MEDIAN_FRAC = 1.38
MERGED_EXPECTED_FRAC = 1.30
MERGED_AM_MAX = 0.30
EXTRA_PENALTY = 16.0
F0_PEN_WEIGHT = 12.0
F0_PEN_FREE_LOG2 = 0.10
DUR_SHORT_PEN = 18.0
DUR_LONG_PEN = 5.0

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
        _prev = _load("extra_anchor_prev_global",
                      "مرشح-محاذاة-شاملة-وهمس-أخفت.py")
    return _prev


def _expected(words):
    return min(8.0, max(0.8, WORDS_SEC * words))


def classify_extra_anchors(pool, words_count):
    """تصنيف كل مرساة: extra_suspect / merged_suspect / عادية.

    يرجع (مراسي موسومة بنسخ، تدقيق). لا يعدّل الأصل."""
    if not pool:
        return [], {"pool_count": 0, "extra_suspect_count": 0,
                    "merged_suspect_count": 0,
                    "median_dur_s": None,
                    "median_expected_s": None}
    durs = [float(z["end"]) - float(z["start"]) for z in pool]
    median_dur = float(statistics.median(durs))
    median_expected = float(statistics.median(
        [_expected(w) for w in words_count])) if words_count \
        else median_dur
    out = []
    for z, d in zip(pool, durs):
        feats = z.get("features") or {}
        ratio = feats.get("f0_ratio_to_median")
        ratio = float(ratio) if ratio else 1.0
        am = feats.get("am_strength")
        am = float(am) if am is not None else 0.40
        short = (d < SHORT_MEDIAN_FRAC * median_dur
                 and d < SHORT_EXPECTED_FRAC * median_expected)
        pitch_off = ratio > F0_RATIO_HI or ratio < F0_RATIO_LO
        extra = bool(short and pitch_off)
        merged = bool(d > MERGED_MEDIAN_FRAC * median_dur
                      and d > MERGED_EXPECTED_FRAC
                      * median_expected
                      and am < MERGED_AM_MAX)
        zz = dict(z)
        zz["extra_anchor"] = {
            "dur_s": round(d, 3),
            "f0_ratio_to_median": round(ratio, 3),
            "am_strength": round(am, 3),
            "short_vs_pool": bool(short),
            "pitch_off_pool": bool(pitch_off),
            "extra_suspect": extra,
            "merged_suspect": merged,
            "label": ("extra_suspect" if extra else
                      "merged_suspect" if merged else "normal"),
        }
        out.append(zz)
    audit = {
        "pool_count": len(pool),
        "extra_suspect_count": sum(
            z["extra_anchor"]["extra_suspect"] for z in out),
        "merged_suspect_count": sum(
            z["extra_anchor"]["merged_suspect"] for z in out),
        "median_dur_s": round(median_dur, 3),
        "median_expected_s": round(median_expected, 3),
        "thresholds": {
            "short_median_frac": SHORT_MEDIAN_FRAC,
            "short_expected_frac": SHORT_EXPECTED_FRAC,
            "f0_ratio_range": [F0_RATIO_LO, F0_RATIO_HI],
            "merged_median_frac": MERGED_MEDIAN_FRAC,
            "merged_expected_frac": MERGED_EXPECTED_FRAC,
            "merged_am_max": MERGED_AM_MAX},
    }
    return out, audit


def _dp_pool_selection(annotated, n_lines):
    """استبعاد الزائدة فقط إن بقيت مراسي كافية وليست أغلبية."""
    extras = [z for z in annotated
              if z["extra_anchor"]["extra_suspect"]]
    if (extras and len(annotated) - len(extras) >= n_lines
            and len(extras) * 2 <= len(annotated)):
        kept = [z for z in annotated
                if not z["extra_anchor"]["extra_suspect"]]
        return kept, extras
    return list(annotated), []


def _score(i, z, words_count, span_lo, span, n):
    if z["peak_excess_db"] < 8.0:
        return None
    ea = z.get("extra_anchor") or {}
    d = float(z["end"]) - float(z["start"])
    expected = _expected(words_count[i])
    d_eff = min(d, MERGED_EXPECTED_FRAC * expected) \
        if ea.get("merged_suspect") else d
    if d_eff < expected:
        dur_pen = DUR_SHORT_PEN * math.log(expected / d_eff)
    else:
        dur_pen = DUR_LONG_PEN * math.log(d_eff / expected)
    ratio = ea.get("f0_ratio_to_median") or 1.0
    f0_pen = min(8.0, F0_PEN_WEIGHT * max(
        0.0, abs(math.log2(max(ratio, 1e-6)))
        - F0_PEN_FREE_LOG2))
    harm = (z.get("features") or {}).get("harmonicity", 0.5)
    frac = (float(z["start"]) - span_lo) / span
    want = i / max(n - 1, 1) if n > 1 else 0.5
    return (min(z["peak_excess_db"], PEAK_CAP_DB)
            + 0.3 * min(z["mean_excess_db"], PEAK_CAP_DB)
            + HARM_BONUS * max(0.0, harm - 0.5)
            - dur_pen - f0_pen
            - (EXTRA_PENALTY if ea.get("extra_suspect") else 0.0)
            - POSITION_PEN_WEIGHT * abs(frac - want))


def _dp_extra(words_count, pool, dur, forbidden=None):
    n, m = len(words_count), len(pool)
    if n == 0 or m < n:
        return None, float("-inf")
    span_lo = float(pool[0]["start"])
    span = max(float(pool[-1]["end"]) - span_lo, 1e-9)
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
            s = _score(i - 1, pool[j - 1], words_count,
                       span_lo, span, n)
            if s is not None and dp[i - 1][j - 1] + s > dp[i][j]:
                dp[i][j] = dp[i - 1][j - 1] + s
                bt[i][j] = ("take", j - 1)
    if dp[n][m] == NEG:
        return None, NEG
    chosen, i, j = [], n, m
    while i > 0:
        act, pj = bt[i][j]
        if act == "take":
            chosen.append(pj)
            i -= 1
        j = pj
    chosen.reverse()
    return chosen, dp[n][m]


def align_extra_anchor(lines, samples, sr=SR):
    """محاذاة شاملة بتمييز مرساة زائدة؛ همس unplaced بلا ادعاء."""
    prev = _prevmod()
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    audit = prev.audit_islands(x, sr)
    classified = audit.pop("classified_anchors")
    pool = [z for z in classified if not z["event_suspect"]]
    suspects = [z for z in classified if z["event_suspect"]]
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    whisper_idx = [i for i, z in enumerate(norm)
                   if z["kind"] == "whisper"]
    unplaced = [{"sent": i, "kind": "whisper",
                 "status": "unplaced_review",
                 "detection_claim": False,
                 "note": "همس أخفت: لا توقيت مختلق ولا ادعاء "
                         "كشف، مراجعة بشرية"}
                for i in whisper_idx]
    words_count = [max(1, len(norm[i]["text"].split()))
                   for i in normal_idx]
    annotated, ea_audit = classify_extra_anchors(
        pool, words_count)
    dp_pool, excluded = _dp_pool_selection(
        annotated, len(normal_idx))
    ea_audit["excluded_extra_anchors"] = [
        {"start": z["start"], "end": z["end"],
         **z["extra_anchor"]} for z in excluded]
    ea_audit["excluded_count"] = len(excluded)
    ea_audit["dp_pool_count"] = len(dp_pool)
    base = {"method": "global_extra_anchor_dp",
            "candidate": "global_alignment_extra_anchor",
            "island_audit": audit,
            "extra_anchor_audit": ea_audit,
            "anchors": annotated,
            "event_suspect_anchors": suspects,
            "whisper_detection_claim": False,
            "whisper_coverage_measurable":
                audit["whisper_coverage_measurable"],
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "proposals_only": True}

    def rejected(reason, margin):
        return [], {**base, "alignment_rejected": True,
                    "rejection_reason": reason,
                    "ambiguity_margin": margin,
                    "unplaced_lines": unplaced + [
                        {"sent": i, "kind": norm[i]["kind"],
                         "status": "unplaced_review",
                         "detection_claim": False}
                        for i in normal_idx]}

    chosen_idx, best = _dp_extra(words_count, dp_pool, dur)
    if chosen_idx is None:
        return rejected(
            "مراسي بعد استبعاد الزائدة %d < سطور عادية %d أو "
            "أدلة غير كافية" % (len(dp_pool), len(normal_idx)),
            None)
    second = float("-inf")
    for idx in chosen_idx:
        _a, alt = _dp_extra(words_count, dp_pool, dur,
                            forbidden=idx)
        second = max(second, alt)
    margin = best - second if second != float("-inf") else None
    if margin is not None and margin < AMBIGUITY_MARGIN:
        return rejected(
            "هامش غموض %.2f<%.2f: بدائل مراسي متقاربة رغم "
            "تمييز الزائدة، رفض آمن بدل انهيار صامت"
            % (margin, AMBIGUITY_MARGIN),
            round(margin, 3))
    chosen = [dp_pool[i] for i in chosen_idx]
    words = []
    for sent_i, anchor in zip(normal_idx, chosen):
        toks = norm[sent_i]["text"].split()
        weights = np.array([max(2, len(t)) for t in toks],
                           dtype=float)
        start = float(anchor["start"])
        end = float(anchor["end"])
        if anchor["extra_anchor"]["merged_suspect"]:
            # ذيل مدمج: الكلمات في الجزء المتوقع من البداية
            end = start + min(
                end - start,
                max(_expected(len(toks)) * 1.15,
                    _expected(len(toks)) + 0.3))
        edges = start + np.concatenate(
            [[0], np.cumsum(weights) / weights.sum()]) \
            * (end - start)
        for k, tok in enumerate(toks):
            words.append({
                "word": tok, "sent": sent_i, "kind": "normal",
                "start": round(float(edges[k]), 3),
                "end": round(float(edges[k + 1]), 3),
                "confidence": 0.55,
                "source": "global_extra_anchor_dp",
                "anchor_label":
                    anchor["extra_anchor"]["label"],
                "anchor_peak_excess_db":
                    anchor["peak_excess_db"],
                "auto_delete": False, "auto_apply": False})
    words.sort(key=lambda w: w["start"])
    return words, {**base, "alignment_rejected": False,
                   "ambiguity_margin":
                       round(margin, 3) if margin is not None
                       else None,
                   "chosen_anchors": chosen,
                   "unplaced_lines": unplaced,
                   "note": "محاذاة شاملة بتمييز مرساة زائدة "
                           "(قصيرة+حدة منحرفة) ومدمجة (طويلة+"
                           "am منخفض)؛ همس أخفت unplaced بلا "
                           "ادعاء كشف"}


def select_vad_extra_anchor(samples, sr=SR):
    sel = dict(_prevmod().select_vad_global_whisper(samples, sr))
    sel["candidate"] = "global_alignment_extra_anchor"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_extra_anchor(samples, sr=SR, sel=None):
    spans, meta = _prevmod().propose_silence_cuts_global_whisper(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "global_alignment_extra_anchor"
    meta["whisper_detection_claim"] = False
    meta["auto_delete"] = False
    meta["auto_apply"] = False
    meta["needs_human_approval"] = True
    meta["proposals_only"] = True
    if meta.get("state") in ("review", "no_speech"):
        spans = []
    for sp in spans:
        sp["auto_delete"] = False
        sp["auto_apply"] = False
        sp["needs_human_approval"] = True
    return spans, meta


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    prev = _prevmod()
    base = prev._safemod()._latermod()._prevmod()._adaptivemod()
    if argv and argv[0] in ("اختبار", "test"):
        spans, sel = propose_silence_cuts_extra_anchor(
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
        print(json.dumps(select_vad_extra_anchor(x, sr),
                         ensure_ascii=False, indent=1,
                         default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_extra_anchor(x, sr)
        print(json.dumps(
            {"state": sel["state"], "spans": spans,
             "island_audit": sel.get("island_audit"),
             "whisper_detection_claim": False,
             "whisper_coverage_measurable":
                 sel.get("whisper_coverage_measurable"),
             "silence_guard": sel.get("silence_guard"),
             "auto_delete": False, "auto_apply": False},
            ensure_ascii=False, indent=1, default=str))
        return 0
    print("استعمال: اختبار | اختيار <wav> | صمت <wav>",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
