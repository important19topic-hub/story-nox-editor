#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح محاذاة شاملة وهمس أخفت — فوق ذروة احتفاظ آمن، اقتراحات فقط.

يعالج انهيار بذرة التدريب المكشوفة 20551837 (بالقائم فقط):
همس -43..-48 تغطيته الشكلية 1.0 خداعَ جزر زائفة 145.246ث،
ومحاذاة MAE ‏8.6716ث انهيارًا شاملًا. لا ادعاء كشف همس أخفت
إطلاقًا؛ الأمان review/unplaced وحظر قص عند عدم اليقين،
والقياس الصادق للمحاذاة والزائفة وأكل الكلام.

المبادئ:
1) تدقيق خداع الجزر: إن غطّت جزر القائم >55% من الملف أو
   فاقت تغطيتها تغطية المراسي المقاومة المصنفة بـ>35 نقطة،
   فتغطية الهمس غير قابلة للقياس (whisper_coverage_measurable
   =False) وwhisper_detection_claim=False وعلم مراجعة؛ لا
   تُقرأ التغطية الشكلية نجاحًا أبدًا.
2) حرس قص للهمس الأخفت: عتبة خلية احتكاك -50dB (هامش 2dB
   تحت -48 كما حرس -38 همس -40 سابقًا): خلية أرضيتها >=-50
   قد يختفي تحتها همس -43..-48 فلا قص فيها؛ القص الكامل
   الخلايا الآمنة يبقى، والمقلّم جزئيًا بهوامش الاحتفاظ
   الآمن نفسها. ثمنه اقتراحات أقل في الضجيج المتوسط معلن.
3) محاذاة شاملة لا جزرية: DP ترتيبي على مراسي مقاومة
   مصنفة غير مشتبهة فقط (لا جزر VAD الزائفة)، بدرجة ذروة/
   متوسط مسقوفة وتوافقية ومدة متوقعة من كلمات السطر وأولوية
   موضع ضعيفة (السطر i من n يُتوقع قرب كسره من مدى
   المراسي) فلا تنهار المحاذاة لبداية الملف عند كثرة
   المراسي الزائفة. هامش غموض <2.5 أو مراسي < سطور =
   alignment_rejected معلن بلا توقيت مختلق. سطور الهمس
   unplaced_review دائمًا بلا ادعاء كشف ولا توقيت.
4) اقتراحات فقط auto_delete/auto_apply=False وباعتماد بشري،
   review/no_speech بلا قص، ولا فرض افتراضي أبدًا من بيانات
   مركبة؛ إن آمن فـ--opt-in صريح فقط بمسار الدمج.
"""
import hashlib
import importlib.util
import json
import math
import os
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

ISLAND_COV_DECEIVE = 0.55
ISLAND_ANCHOR_GAP_DECEIVE = 0.35
FAINTEST_GUARD_FRIC_DB = -50.0
STEP_S = 0.05
WHOLE_MIN_S = 0.20
PARTIAL_MIN_S = 0.35
ANCHOR_MARGIN_S = 0.10
DANGER_MARGIN_S = 0.15
MAX_CUT_FRACTION = 0.65
WORDS_SEC = 0.55
DUR_PEN_WEIGHT = 18.0
PEAK_CAP_DB = 14.0
HARM_BONUS = 6.0
POSITION_PEN_WEIGHT = 4.0
AMBIGUITY_MARGIN = 2.5

_safe = None
_cache = {}


def _key(x, sr):
    return (len(x), sr, hashlib.sha256(
        np.asarray(x, dtype=np.float64).tobytes()).hexdigest())


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _safemod():
    global _safe
    if _safe is None:
        _safe = _load("global_whisper_safe",
                      "مرشح-ذروة-احتفاظ-آمن.py")
    return _safe


def _cov_frac(spans, dur):
    if dur <= 0:
        return 0.0
    iv = sorted((float(z["start"]), float(z["end"]))
                for z in spans)
    tot, ca, cb = 0.0, None, None
    for a, b in iv:
        if ca is None:
            ca, cb = a, b
        elif a <= cb:
            cb = max(cb, b)
        else:
            tot += cb - ca
            ca, cb = a, b
    if ca is not None:
        tot += cb - ca
    return tot / dur


def audit_islands(samples, sr=SR, sel=None):
    """تدقيق خداع الجزر: تغطية جزر القائم مقابل مراسي مقاومة."""
    safe = _safemod()
    later = safe._latermod()
    prev = later._prevmod()
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    ck = ("audit",) + _key(x, sr)
    if sel is None and ck in _cache:
        return _cache[ck]
    if sel is None:
        sk = ("sel",) + _key(x, sr)
        if sk not in _cache:
            _cache[sk] = safe.select_vad_peak_safe_retention(x, sr)
        sel = _cache[sk]
    islands = sel.get("islands") or []
    anchors_raw, _ = prev.resistant_anchors(x, sr)
    classified, cmeta = later.classify_anchors(x, anchors_raw, sr)
    pool = [z for z in classified if not z["event_suspect"]]
    isl_cov = _cov_frac(islands, dur)
    anc_cov = _cov_frac(pool, dur)
    deceive = bool(isl_cov > ISLAND_COV_DECEIVE
                   or isl_cov - anc_cov
                   > ISLAND_ANCHOR_GAP_DECEIVE)
    fric = sel.get("peak_analysis", {}).get("fric_floor_p50_db")
    faintest_risk = bool(fric is not None
                         and fric >= FAINTEST_GUARD_FRIC_DB)
    result = {
        "duration_s": round(dur, 3),
        "islands_count": len(islands),
        "island_coverage_frac": round(isl_cov, 4),
        "anchor_pool_count": len(pool),
        "anchor_coverage_frac": round(anc_cov, 4),
        "suspect_anchor_count": cmeta["suspect_count"],
        "coverage_deception_risk": deceive,
        "fric_floor_p50_db": fric,
        "faintest_whisper_risk": faintest_risk,
        "whisper_coverage_measurable": not deceive,
        "whisper_detection_claim": False,
        "classified_anchors": classified,
    }
    if len(_cache) > 64:
        _cache.clear()
        try:
            _cache[sk] = sel
        except NameError:
            pass
    _cache[ck] = result
    return result


def select_vad_global_whisper(samples, sr=SR):
    safe = _safemod()
    x = np.asarray(samples, dtype=np.float64)
    audit = audit_islands(x, sr)
    sel = dict(_cache[("sel",) + _key(x, sr)])
    sel["candidate"] = "global_alignment_faintest_whisper"
    sel["island_audit"] = {k: v for k, v in audit.items()
                           if k != "classified_anchors"}
    # همس أخفت: لا ادعاء كشف أبدًا في هذا المرشح
    sel["whisper_detection_claim"] = False
    sel["whisper_coverage_measurable"] = \
        audit["whisper_coverage_measurable"]
    if audit["coverage_deception_risk"] \
            or audit["faintest_whisper_risk"]:
        sel["whisper_status"] = \
            "faintest_whisper_undetectable_review_cut_guard"
        sel["review_flags"] = list(sel.get("review_flags", [])) + [{
            "type": "faintest_whisper_island_deception_review",
            "start": 0.0, "end": audit["duration_s"],
            "action": "propose_review",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "protected_from_silence_cut": True,
            "detection_claim": False,
            "evidence": sel["island_audit"],
            "note": "جزر زائفة قد تخدع تغطية الهمس أو أرضية "
                    "احتكاك تخفي همس -43..-48: لا كشف مدعى، "
                    "تغطية غير قابلة للقياس عند الخداع، قص "
                    "محروس خلية بخلية عند -50dB ومراجعة"}]
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def _subtract(a, b, blocked):
    segs = [(a, b)]
    for ba, bb in blocked:
        out = []
        for sa, sb in segs:
            if bb <= sa or ba >= sb:
                out.append((sa, sb))
                continue
            if ba > sa:
                out.append((sa, ba))
            if bb < sb:
                out.append((bb, sb))
        segs = out
    return [(sa, sb) for sa, sb in segs if sb - sa > 1e-9]


def guard_silence_spans_faintest(samples, spans, anchors, sr=SR):
    """حرس -50dB: لا قص في خلية قد تخفي همس -43..-48."""
    later = _safemod()._latermod()
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    cells, cell_s = later._fric_cells(x, sr)
    anchor_blocked = [(z["start"] - ANCHOR_MARGIN_S,
                       z["end"] + ANCHOR_MARGIN_S)
                      for z in anchors]
    kept, blocked = [], []
    for sp in spans:
        cut = sp["proposed_cut"]
        a, b = float(cut["start"]), float(cut["end"])
        if cells is None:
            blocked.append({**sp, "guard_block_reason":
                            "لا قياس احتكاك: حظر احترازي"})
            continue
        segs = _subtract(a, b, anchor_blocked)
        made = 0
        for sa, sb in segs:
            # مقاطع آمنة الاحتكاك داخل المقطع بخطوة دقيقة
            runs, run_start, t = [], None, sa
            while t < sb - 1e-9:
                t2 = min(sb, t + STEP_S)
                ci = min(len(cells) - 1, int(t / cell_s))
                safe_cell = float(cells[ci]) \
                    < FAINTEST_GUARD_FRIC_DB
                if safe_cell and run_start is None:
                    run_start = t
                if not safe_cell and run_start is not None:
                    runs.append((run_start, t))
                    run_start = None
                t = t2
            if run_start is not None:
                runs.append((run_start, sb))
            for ra, rb in runs:
                whole = (ra <= a + 1e-9 and rb >= b - 1e-9)
                if whole and rb - ra >= WHOLE_MIN_S:
                    kept.append({**sp, "guard":
                                 "passed_whole_faintest",
                                 "guard_fric_threshold_db":
                                     FAINTEST_GUARD_FRIC_DB})
                    made += 1
                elif not whole:
                    na = ra if ra <= sa + 1e-9 else \
                        ra + DANGER_MARGIN_S
                    nb = rb if rb >= sb - 1e-9 else \
                        rb - DANGER_MARGIN_S
                    if nb - na >= PARTIAL_MIN_S:
                        kept.append({
                            **sp,
                            "tier": sp.get("tier", "safe")
                            + "+faintest_guarded",
                            "proposed_cut": {
                                "start": round(na, 3),
                                "end": round(nb, 3)},
                            "guard": "trimmed_faintest_cells",
                            "guard_fric_threshold_db":
                                FAINTEST_GUARD_FRIC_DB,
                            "note": (sp.get("note", "")
                                     + " | حرس همس أخفت: "
                                     "خلايا احتكاك <-50dB "
                                     "بلا مرساة فقط")})
                        made += 1
        if made == 0:
            blocked.append({
                **sp, "guard_block_reason":
                    "لا خلية احتكاكها <-50dB بلا مرساة: همس "
                    "-43..-48 قد يكون مخفيًا، لا قص مثبت"})
    total = sum(z["proposed_cut"]["end"]
                - z["proposed_cut"]["start"] for z in kept)
    meta = {"guard_fric_threshold_db": FAINTEST_GUARD_FRIC_DB,
            "spans_in": len(spans), "spans_kept": len(kept),
            "spans_blocked": len(blocked),
            "blocked_spans": blocked,
            "total_cut_s": round(total, 3),
            "cut_fraction": round(total / max(dur, 1e-9), 3)}
    if dur > 0 and total / dur > MAX_CUT_FRACTION:
        meta["blocked_all_reason"] = (
            "قص %.0f%% >%.0f%%: حظر شامل ومراجعة"
            % (100 * total / dur, 100 * MAX_CUT_FRACTION))
        meta["spans_blocked"] += len(kept)
        meta["spans_kept"] = 0
        return [], meta
    return kept, meta


def propose_silence_cuts_global_whisper(samples, sr=SR, sel=None):
    safe = _safemod()
    later = safe._latermod()
    prev = later._prevmod()
    x = np.asarray(samples, dtype=np.float64)
    sel = sel or select_vad_global_whisper(x, sr)
    if sel["peak_analysis"]["peak_regime"] \
            or sel["state"] in ("review", "no_speech"):
        return [], {**sel,
                    "silence_proposals_blocked":
                        sel["state"] if sel["state"] in
                        ("review", "no_speech")
                        else "peak_noise_review",
                    "silence_guard": {"spans_in": 0,
                                      "spans_kept": 0,
                                      "spans_blocked": 0}}
    spans, _ = prev._costmod().propose_silence_cuts_cost(
        x, sr, sel=sel)
    anchors, _ = prev.resistant_anchors(x, sr)
    kept, gmeta = guard_silence_spans_faintest(
        x, spans, anchors, sr)
    for sp in kept:
        sp["auto_delete"] = False
        sp["auto_apply"] = False
        sp["needs_human_approval"] = True
    return kept, {**sel, "silence_guard": gmeta,
                  "candidate":
                      "global_alignment_faintest_whisper"}


def _dp_global(lines_words, pool, dur, forbidden=None):
    n, m = len(lines_words), len(pool)
    if n == 0 or m < n:
        return None, float("-inf")
    span_lo = pool[0]["start"]
    span_hi = pool[-1]["end"]
    span = max(span_hi - span_lo, 1e-9)

    def score(i, z):
        if z["peak_excess_db"] < 8.0:
            return None
        d = z["end"] - z["start"]
        expected = min(8.0, max(0.8, WORDS_SEC
                                * lines_words[i]))
        harm = z.get("features", {}).get("harmonicity", 0.5)
        frac = (z["start"] - span_lo) / span
        want = i / max(n - 1, 1) if n > 1 else 0.5
        return (min(z["peak_excess_db"], PEAK_CAP_DB)
                + 0.3 * min(z["mean_excess_db"], PEAK_CAP_DB)
                + HARM_BONUS * max(0.0, harm - 0.5)
                - DUR_PEN_WEIGHT * abs(math.log(d / expected))
                - POSITION_PEN_WEIGHT * abs(frac - want))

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
            s = score(i - 1, pool[j - 1])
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


def align_global_whisper(lines, samples, sr=SR):
    """محاذاة شاملة بمراسي مصنفة؛ همس unplaced بلا ادعاء."""
    safe = _safemod()
    later = safe._latermod()
    prev = later._prevmod()
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    audit = audit_islands(x, sr)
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
                 "note": "همس أخفت -43..-48: لا توقيت مختلق "
                         "ولا ادعاء كشف، مراجعة بشرية"}
                for i in whisper_idx]
    base = {"method": "global_classified_anchor_dp",
            "island_audit": audit,
            "anchors": classified,
            "event_suspect_anchors": suspects,
            "whisper_detection_claim": False,
            "whisper_coverage_measurable":
                audit["whisper_coverage_measurable"],
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "proposals_only": True}
    words_count = [max(1, len(norm[i]["text"].split()))
                   for i in normal_idx]
    chosen_idx, best = _dp_global(words_count, pool, dur)
    if chosen_idx is None:
        return [], {**base, "alignment_rejected": True,
                    "rejection_reason":
                        "مراسي مجهورة %d < سطور عادية %d أو "
                        "أدلة غير كافية" % (len(pool),
                                            len(normal_idx)),
                    "ambiguity_margin": None,
                    "unplaced_lines": unplaced + [
                        {"sent": i, "kind": norm[i]["kind"],
                         "status": "unplaced_review",
                         "detection_claim": False}
                        for i in normal_idx]}
    second = float("-inf")
    for idx in chosen_idx:
        _a, alt = _dp_global(words_count, pool, dur,
                             forbidden=idx)
        second = max(second, alt)
    margin = best - second if second != float("-inf") else None
    if margin is not None and margin < AMBIGUITY_MARGIN:
        return [], {**base, "alignment_rejected": True,
                    "rejection_reason":
                        "هامش غموض %.2f<%.2f: بدائل مراسي "
                        "متقاربة، رفض بدل انهيار صامت"
                        % (margin, AMBIGUITY_MARGIN),
                    "ambiguity_margin": round(margin, 3),
                    "unplaced_lines": unplaced + [
                        {"sent": i, "kind": norm[i]["kind"],
                         "status": "unplaced_review",
                         "detection_claim": False}
                        for i in normal_idx]}
    chosen = [pool[i] for i in chosen_idx]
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
                "source": "global_classified_anchor_dp",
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
                   "note": "محاذاة مراسي شاملة بلا جزر؛ همس "
                           "أخفت unplaced بلا ادعاء كشف"}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    base = _safemod()._latermod()._prevmod()._adaptivemod()
    if argv and argv[0] in ("اختبار", "test"):
        spans, sel = propose_silence_cuts_global_whisper(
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
        print(json.dumps(select_vad_global_whisper(x, sr),
                         ensure_ascii=False, indent=1,
                         default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_global_whisper(x, sr)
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
