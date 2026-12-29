#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح ذروة ضجيج وهمس — فوق مرشح ثمن الحماية، اقتراحات فقط.

المشكلة المكشوفة (بذرة التدريب 20320517): أبيض/أزرق متغير
حتى +2dB نسبة لمرجع الكلام مع قفزات، وهمس -36.5..-40:
الهمس 0/5 كشفًا والمحاذاة منهارة MAE 7.87ث في الحالتين.
قياس تطويري على بذور مكشوفة الأسلوب 5519xxx: أرضية
الاحتكاك الوسيطة في ذروة الضجيج -10.8..-14.2dB نسبة
لمرجع الكلام، أي الهمس -36..-40 أخفت منها بـ22-29dB:
كشفه أو حمايته موضعيًا ادعاء كاذب فيزيائيًا. والجمل
العادية تفقد جزرها أحيانًا (تغطية 0 لبعضها) لأن درجة
الجزر تخلط النطاقات فيغمرها احتكاك الضجيج، فتُسند الجمل
لجزر خاطئة وتنهار المحاذاة.

المبادئ العامة (لا حفظ حالات):
1) كاشف نظام ذروة صادق: أرضية احتكاك (3200-5200Hz)
   وسيطة من نوافذ 1ث (p20 داخل النافذة) نسبة لمرجع كلام
   الملف >= -22dB تعني أن همس -36 أخفت من أرضية الاحتكاك
   بـ14dB على الأقل. عندها: state=review معلن،
   whisper_detection_claim=False صراحة، علم
   peak_noise_whisper_review على الملف كله محمي من القص،
   واقتراحات قص الصمت صفر قسرًا (حماية شاملة بلا ادعاء
   موضع: أكل كلام/همس صفر بالسياسة لا بالكشف).
2) مراسي مقاومة برفض النمط المشترك: درجة
   low(100-900) - fric(3200-5200) بالديسيبل؛ ارتفاع
   الضجيج الأبيض/الأزرق المتغير وقفزاته نمط مشترك يرفع
   النطاقين معًا فيُلغى في الفرق، بينما الكلام المجهور
   منخفض النطاق مهيمن فيرفع الفرق 10-30dB حتى عند ذروة
   +2 (مقاس تطويريًا: بدايات ضمن ~0.1ث). نواة >=6dB فوق
   خط أساس p20 للملف، توسيع هستيريسيس >=2.5dB، دمج فجوات
   <0.55ث، حد أدنى 0.35ث. هذه مراسي جمل عادية فقط؛
   الهمس الاحتكاكي لا يصنعها ولا يُدَّعى بها.
3) محاذاة بالمراسي أو رفض معلن: في نظام الذروة تُسند
   سطور الكلام العادي للمراسي بترتيبها (DP اختيار مجموعة
   جزئية بأدلة ذروة/مدة/تباعد) وتُوزع كلماتها تناسبيًا
   داخل المرساة بثقة معلنة منخفضة-متوسطة، وسطور الهمس
   unplaced_review بلا أي توقيت مختلق. إن نقصت المراسي
   أو ضعفت أدلتها أو اختل عددها: alignment_rejected
   معلن بلا كلمات موقوتة، بدل MAE منهارة صامتة.
   خارج الذروة: سلوك مرشح ثمن الحماية كما هو، والمحاذاة
   للمتكيف القائم.
4) اقتراحات فقط دائمًا auto_delete/auto_apply=False
   وباعتماد بشري، ولا فرض افتراضيًا حتى لو نجحت بوابته؛
   الدمج لاحقًا --opt-in صريح فقط بمسار الدمج.
"""
import importlib.util
import json
import os
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

PEAK_FRIC_FLOOR_DB = -22.0     # أرضية احتكاك وسيطة نسبة للمرجع
ANCHOR_CORE_DB = 6.0
ANCHOR_EDGE_DB = 2.5
ANCHOR_MIN_PEAK_DB = 8.0
ANCHOR_MIN_DUR = 0.35
ANCHOR_MERGE_GAP = 0.55

_cost = None
_adaptive = None


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _costmod():
    global _cost
    if _cost is None:
        _cost = _load("vad_peak_cost", "مرشح-vad-ثمن-حماية.py")
    return _cost


def _adaptivemod():
    global _adaptive
    if _adaptive is None:
        _adaptive = _load("vad_peak_adaptive", "vad-متكيف-ضجيج.py")
    return _adaptive


def _band_powers(samples, sr=SR):
    """قدرات نطاقات بإطارات 1024/قفزة 160 (10ms عند 16k)."""
    x = np.asarray(samples, dtype=np.float64)
    win = np.hanning(1024)
    hop = max(1, int(sr * 0.01))
    frames = [np.abs(np.fft.rfft(x[i:i + 1024] * win)) ** 2
              for i in range(0, max(0, len(x) - 1024), hop)]
    if not frames:
        return None
    P = np.array(frames)
    f = np.fft.rfftfreq(1024, 1 / sr)
    def band(lo, hi):
        return P[:, (f >= lo) & (f < hi)].sum(axis=1)
    return {"low": band(100, 900), "mid": band(900, 3200),
            "fric": band(3200, 5200),
            "total": band(100, 5200), "hop_s": hop / sr}


def analyze_peak(samples, sr=SR):
    """مقاييس نظام الذروة: أرضية احتكاك نسبة لمرجع الكلام."""
    bp = _band_powers(samples, sr)
    if bp is None:
        return {"peak_regime": False, "reason": "صوت قصير جدًا",
                "fric_floor_p50_db": None}
    tot, fric = bp["total"], bp["fric"]
    ref = float(np.median(tot[tot >= np.percentile(tot, 90)]))
    if not np.isfinite(ref) or ref <= 0:
        return {"peak_regime": False, "reason": "لا مرجع طاقة",
                "fric_floor_p50_db": None}
    w = max(10, int(1.0 / bp["hop_s"]))
    fric_floor, tot_floor = [], []
    for i in range(0, max(1, len(tot) - w), w):
        fric_floor.append(10 * np.log10(
            max(np.percentile(fric[i:i + w], 20), 1e-12) / ref))
        tot_floor.append(10 * np.log10(
            max(np.percentile(tot[i:i + w], 20), 1e-12) / ref))
    fric_floor = np.array(fric_floor)
    tot_floor = np.array(tot_floor)
    fric_p50 = float(np.median(fric_floor))
    peak = fric_p50 >= PEAK_FRIC_FLOOR_DB
    return {
        "peak_regime": bool(peak),
        "fric_floor_p50_db": round(fric_p50, 2),
        "fric_floor_p90_db": round(
            float(np.percentile(fric_floor, 90)), 2),
        "total_floor_p50_db": round(float(np.median(tot_floor)), 2),
        "total_floor_var_db": round(float(
            np.percentile(tot_floor, 90)
            - np.percentile(tot_floor, 10)), 2),
        "total_floor_jump_db": round(float(
            np.max(np.abs(np.diff(tot_floor))))
            if len(tot_floor) > 1 else 0.0, 2),
        "threshold_db": PEAK_FRIC_FLOOR_DB,
        "whisper_minus36_below_fric_floor_db": round(
            fric_p50 - (-36.0), 2),
        "reason": ("أرضية احتكاك وسيطة %.2fdB >= %.0f: همس "
                   "-36..-40 أخفت منها بـ%.1f..%.1fdB، كشفه "
                   "غير صادق فيزيائيًا"
                   % (fric_p50, PEAK_FRIC_FLOOR_DB,
                      fric_p50 + 36.0, fric_p50 + 40.0))
        if peak else ("أرضية احتكاك وسيطة %.2fdB < %.0f: "
                      "ليس نظام ذروة" % (fric_p50,
                                          PEAK_FRIC_FLOOR_DB)),
    }


def resistant_anchors(samples, sr=SR):
    """مراسي جمل عادية برفض النمط المشترك low-fric.

    ترجع (anchors, meta). كل مرساة بدليلها الرقمي؛ لا همس
    فيها ولا ادعاء به.
    """
    bp = _band_powers(samples, sr)
    if bp is None:
        return [], {"error": "صوت قصير جدًا"}
    score = (10 * np.log10(bp["low"] + 1e-12)
             - 10 * np.log10(bp["fric"] + 1e-12))
    k = 11
    ss = np.convolve(np.pad(score, k // 2, mode="edge"),
                     np.ones(k) / k, mode="valid")
    base = float(np.percentile(ss, 20))
    exc = ss - base
    hop_s = bp["hop_s"]
    core = exc >= ANCHOR_CORE_DB
    runs, i = [], 0
    while i < len(core):
        if core[i]:
            j = i
            while j < len(core) and core[j]:
                j += 1
            # توسيع هستيريسيس للحواف
            a = i
            while a > 0 and exc[a - 1] >= ANCHOR_EDGE_DB:
                a -= 1
            b = j
            while b < len(core) and exc[b] >= ANCHOR_EDGE_DB:
                b += 1
            if (b - a) * hop_s >= ANCHOR_MIN_DUR:
                runs.append([a, b])
            i = j
        else:
            i += 1
    merged = []
    for a, b in runs:
        if merged and (a - merged[-1][1]) * hop_s < ANCHOR_MERGE_GAP:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    anchors = []
    for a, b in merged:
        anchors.append({
            "start": round(a * hop_s, 3),
            "end": round(b * hop_s, 3),
            "kind": "anchor_normal",
            "peak_excess_db": round(
                float(np.percentile(exc[a:b], 95)), 2),
            "mean_excess_db": round(float(np.mean(exc[a:b])), 2),
            "detection_claim": True,
            "claim_scope": "جملة عادية مجهورة فقط، لا همس",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
        })
    return anchors, {"base_low_minus_fric_db": round(base, 2),
                     "core_db": ANCHOR_CORE_DB,
                     "edge_db": ANCHOR_EDGE_DB,
                     "method": "common_mode_rejection_low_minus_fric"}


def select_vad_peak(samples, sr=SR):
    """اختيار VAD: ذروة = review معلن بلا ادعاء همس، وإلا القائم."""
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    peak = analyze_peak(x, sr)
    sel = dict(_costmod().select_vad_cost(x, sr))
    sel["candidate"] = "vad_peak_noise_whisper"
    sel["peak_analysis"] = peak
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    if not peak["peak_regime"]:
        sel["whisper_detection_claim"] = None  # كما القائم
        sel["anchors"] = []
        return sel
    anchors, ameta = resistant_anchors(x, sr)
    sel["state_before_peak"] = sel["state"]
    sel["state"] = "review"
    sel["islands_before_peak"] = sel["islands"]
    sel["islands"] = anchors
    sel["islands_source"] = "resistant_anchors_cm_rejection"
    sel["anchors"] = anchors
    sel["anchor_meta"] = ameta
    sel["whisper_detection_claim"] = False
    sel["whisper_status"] = "undetectable_below_peak_noise_review"
    sel["review_flags"] = list(sel.get("review_flags", [])) + [{
        "type": "peak_noise_whisper_review",
        "start": 0.0, "end": round(dur, 3),
        "action": "propose_review",
        "auto_delete": False, "auto_apply": False,
        "needs_human_approval": True,
        "protected_from_silence_cut": True,
        "detection_claim": False,
        "evidence": peak,
        "note": "نظام ذروة ضجيج: همس -36..-40 تحت أرضية "
                "الاحتكاك فلا كشف ولا حماية موضعية مدعاة؛ "
                "حماية شاملة بحظر قص الصمت ومراجعة بشرية"}]
    return sel


def propose_silence_cuts_peak(samples, sr=SR, sel=None):
    """قص صمت مقترح: صفر قسرًا في الذروة (أكل صفر بالسياسة)."""
    x = np.asarray(samples, dtype=np.float64)
    sel = sel or select_vad_peak(x, sr)
    if sel["peak_analysis"]["peak_regime"]:
        return [], {**sel,
                    "silence_proposals_blocked": "peak_noise_review",
                    "silence_block_reason":
                        sel["peak_analysis"]["reason"]}
    spans, sel2 = _costmod().propose_silence_cuts_cost(x, sr)
    return spans, {**sel2, "peak_analysis": sel["peak_analysis"],
                   "candidate": "vad_peak_noise_whisper"}


def _match_anchors(normal_lines, anchors):
    """DP: إسناد سطور عادية لمراسي بترتيبها أو None للرفض."""
    n, m = len(normal_lines), len(anchors)
    if n == 0 or m < n:
        return None, "مراسي %d < سطور عادية %d" % (m, n)
    if m > n + 3:
        return None, "مراسي زائدة %d مقابل %d سطرًا: غموض" % (m, n)
    # درجة مرساة: ذروة ومدة معقولة (0.8-7ث مثالية)
    def score(z):
        d = z["end"] - z["start"]
        if z["peak_excess_db"] < ANCHOR_MIN_PEAK_DB:
            return -1e9
        dur_pen = 0.0
        if d < 0.8:
            dur_pen = (0.8 - d) * 20
        elif d > 7.0:
            dur_pen = (d - 7.0) * 10
        return z["peak_excess_db"] - dur_pen
    # dp[i][j]: أفضل درجة لإسناد أول i سطور ضمن أول j مراسي
    NEG = -1e18
    dp = [[NEG] * (m + 1) for _ in range(n + 1)]
    bt = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0] = [0.0] * (m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if dp[i][j - 1] > dp[i][j]:
                dp[i][j] = dp[i][j - 1]
                bt[i][j] = ("skip", j - 1)
            s = score(anchors[j - 1])
            if s > -1e8 and dp[i - 1][j - 1] + s > dp[i][j]:
                dp[i][j] = dp[i - 1][j - 1] + s
                bt[i][j] = ("take", j - 1)
    if dp[n][m] <= NEG / 2:
        return None, "لا إسناد مراسي بأدلة كافية (ذروة>=%.0fdB)" \
            % ANCHOR_MIN_PEAK_DB
    chosen, i, j = [], n, m
    while i > 0:
        act, pj = bt[i][j]
        if act == "take":
            chosen.append(anchors[pj])
            i -= 1
        j = pj
    chosen.reverse()
    return chosen, "إسناد DP بدرجة %.1f" % dp[n][m]


def align_peak(lines, samples, sr=SR):
    """محاذاة سطور [{text,kind}] أو نصوص (kind=normal افتراضًا).

    ذروة: عادي بالمراسي أو رفض معلن، وهمس unplaced_review
    بلا توقيت. خارج الذروة: محاذاة المتكيف القائمة.
    يرجع (words, meta)؛ words فيها sent/kind/confidence.
    """
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    x = np.asarray(samples, dtype=np.float64)
    peak = analyze_peak(x, sr)
    if not peak["peak_regime"]:
        script = "\n".join(z["text"] for z in norm)
        words, meta = _adaptivemod().align_adaptive(script, x, sr)
        for w in words:
            w["kind"] = norm[w["sent"]]["kind"] \
                if w["sent"] < len(norm) else "normal"
        return words, {**{k: v for k, v in meta.items()
                          if k != "vad"},
                       "method": "adaptive_existing_non_peak",
                       "peak_analysis": peak,
                       "alignment_rejected": False,
                       "unplaced_lines": [],
                       "auto_delete": False, "auto_apply": False,
                       "proposals_only": True}
    anchors, ameta = resistant_anchors(x, sr)
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    whisper_idx = [i for i, z in enumerate(norm)
                   if z["kind"] == "whisper"]
    unplaced = [{"sent": i, "kind": "whisper",
                 "status": "unplaced_review",
                 "detection_claim": False,
                 "note": "سطر همس في ذروة ضجيج: لا توقيت "
                         "مختلق، مراجعة بشرية"}
                for i in whisper_idx]
    chosen, why = _match_anchors(
        [norm[i] for i in normal_idx], anchors)
    if chosen is None:
        return [], {
            "method": "alignment_rejected_peak_noise",
            "alignment_rejected": True,
            "rejection_reason": why,
            "peak_analysis": peak, "anchors": anchors,
            "anchor_meta": ameta,
            "unplaced_lines": unplaced + [
                {"sent": i, "kind": norm[i]["kind"],
                 "status": "unplaced_review",
                 "detection_claim": False} for i in normal_idx],
            "whisper_detection_claim": False,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "proposals_only": True,
            "note": "رفض محاذاة معلن بدل انهيار صامت: "
                    "مراجعة بشرية أو إعادة تسجيل"}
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
                "source": "resistant_anchor_cm_rejection",
                "anchor_peak_excess_db":
                    anchor["peak_excess_db"]})
    words.sort(key=lambda w: w["start"])
    return words, {
        "method": "resistant_anchor_alignment_peak",
        "alignment_rejected": False,
        "match_note": why,
        "peak_analysis": peak, "anchors": anchors,
        "chosen_anchors": chosen, "anchor_meta": ameta,
        "unplaced_lines": unplaced,
        "whisper_detection_claim": False,
        "auto_delete": False, "auto_apply": False,
        "needs_human_approval": True,
        "proposals_only": True,
        "note": "كلمات عادية داخل مراسي مقاومة بثقة 0.55 "
                "معلنة؛ همس بلا توقيت ولا ادعاء كشف"}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    base = _adaptivemod()
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_peak(x, sr),
                         ensure_ascii=False, indent=1, default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_peak(x, sr)
        print(json.dumps({"state": sel["state"], "spans": spans,
                          "peak_analysis": sel["peak_analysis"],
                          "whisper_detection_claim":
                              sel.get("whisper_detection_claim")},
                         ensure_ascii=False, indent=1, default=str))
        return 0
    print("استعمال: اختيار <wav> | صمت <wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
