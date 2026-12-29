#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح ذروة احتفاظ آمن — فوق مرشح ذروة ضجيج لاحق، اقتراحات فقط.

يصلح فشل بوابة اللاحق المكشوفة الوحيد (29/30): احتفاظ النظام
الآمن 0.60<0.80 (اقتراحات 30←18) رغم أكل صفر ومحاذاة كاملة.

تشخيص المكشوفة (9931): الاقتراحات الآمنة المفقودة لم تُحظر
لاحتكاك خطر (خلايا نظيف ~-60 وفان ~-53..-39 ووردي ~-41) بل
لأن حرس اللاحق فرض GUARD_MIN_SAFE_RUN_S=0.9ث على كل مقطع
آمن، فأسقط اقتراحات قصيرة كاملة الأمان (0.31-0.87ث) مرّت
كل خلاياها تحت عتبة الاحتكاك وبلا مرساة. أي أن الحرس خلط
سياسة مدة بسياسة أمان، والقائم أصلًا طبّق حد مدته/كلفته قبل
الحرس. وخلية مرساة/حافة كلام كانت تحظر خطوة 0.5ث كاملة بدل
تقليم الحافة بدقة.

المبدأ (حرس أمان لا حرس مدة):
1) عتبة الاحتكاك نفسها -38dB بلا تغيير: خلية أرضية احتكاكها
   >=-38 تعني همس -36..-40 قد يختفي تحتها فلا قص فيها،
   وبذلك يبقى حرس المتوسط/المستقر/الذروة كما هو (صفر قص
   ذروة ومتوسط، وهمس بلا ادعاء كشف إطلاقًا).
2) قص كامل الخلايا آمنة وبلا تداخل مرساة يُبقى كاملًا مهما
   قصُر (حد أدنى 0.20ث فقط ضد شظايا)، لأن أمانه مثبت خلية
   بخلية ومدة القص قرار القائم لا الحرس.
3) تداخل مرساة مجهورة/حدث يُقلَّم بدقة عند حافة المرساة
   ±0.10ث (لا حظر خطوة 0.5ث)، والباقي الآمن الاحتكاك يُبقى
   إن بلغ 0.35ث؛ حافة الخطر الاحتكاكي تُقلَّم بهامش 0.15ث.
   هكذا تُميَّز حافة كلام/مرساة عن خلية همس محتمل: الأولى
   حد معلوم يُقص عنده، والثانية منطقة مجهولة لا تُقص.
4) خطوات فحص 0.05ث داخل خلايا الاحتكاك 0.5ث فلا تتسرب
   حافة خطرة جزئية، وسقف قص 65% من الملف حظر شامل ومراجعة
   كما السابق، ولا قياس احتكاك = حظر احترازي.
5) اختيار/محاذاة/تصنيف مراسي مفوَّضة حرفيًا للاحق: لا جزر
   جديدة ولا تغيير محاذاة ولا ادعاء همس. اقتراحات فقط
   auto_delete/auto_apply=False وباعتماد بشري، وreview/
   no_speech بلا قص، ولا فرض افتراضي أبدًا من بيانات مركبة؛
   إن نجح فـ--opt-in صريح فقط بمسار الدمج.
"""
import importlib.util
import json
import os
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

GUARD_FRIC_DB = -38.0       # نفس عتبة اللاحق، لا تخفيف
STEP_S = 0.05               # خطوة فحص داخل خلية الاحتكاك
WHOLE_MIN_S = 0.20          # حد شظايا للقص الكامل الأمان فقط
PARTIAL_MIN_S = 0.35        # حد نواة مقلّمة جزئيًا
ANCHOR_MARGIN_S = 0.10      # هامش حافة مرساة معلومة
DANGER_MARGIN_S = 0.15      # هامش حافة خلية احتكاك خطرة
MAX_CUT_FRACTION = 0.65

_later = None


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _latermod():
    global _later
    if _later is None:
        _later = _load("vad_peak_safe_retention_later",
                       "مرشح-ذروة-ضجيج-لاحق.py")
    return _later


def _subtract_intervals(a, b, blocked):
    """[a,b] ناقص فترات محظورة (مراسي±هامش) -> مقاطع باقية."""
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


def guard_silence_spans_safe(samples, spans, anchors, sr=SR):
    """حرس احتفاظ آمن: أمان خلية/مرساة بلا سياسة مدة 0.9ث.

    يرجع (spans_guarded, guard_meta). لا يخترع قصًا خارج
    المقترح الأصلي، ولا يخفف عتبة الاحتكاك، ولا يقص خلية
    همس محتمل ولا داخل مرساة±هامشها.
    """
    later = _latermod()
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
        # 1) تقليم حافات مرساة بدقة بدل حظر خطوة كاملة
        segs = _subtract_intervals(a, b, anchor_blocked)
        anchor_trimmed = not (len(segs) == 1
                              and abs(segs[0][0] - a) < 1e-9
                              and abs(segs[0][1] - b) < 1e-9)
        made = 0
        for sa, sb in segs:
            # 2) مقاطع آمنة الاحتكاك بخطوات دقيقة
            runs, run_start = [], None
            t = sa
            while t < sb - 1e-9:
                t2 = min(sb, t + STEP_S)
                ci = min(len(cells) - 1, int(t / cell_s))
                safe = float(cells[ci]) < GUARD_FRIC_DB
                if safe and run_start is None:
                    run_start = t
                if not safe and run_start is not None:
                    runs.append((run_start, t))
                    run_start = None
                t = t2
            if run_start is not None:
                runs.append((run_start, sb))
            for ra, rb in runs:
                whole = (not anchor_trimmed
                         and ra <= a + 1e-9 and rb >= b - 1e-9)
                if whole:
                    if rb - ra < WHOLE_MIN_S:
                        continue
                    kept.append({
                        **sp, "guard": "passed_whole_safe_cells",
                        "guard_fric_threshold_db": GUARD_FRIC_DB,
                        "note": (sp.get("note", "")
                                 + " | حرس احتفاظ آمن: كل الخلايا "
                                   "تحت عتبة الاحتكاك وبلا مرساة، "
                                   "أُبقي كاملًا ولو قصيرًا")})
                    made += 1
                    continue
                # نواة جزئية: هامش عند حافة خطر/مرساة فقط،
                # لا عند حافة القص الأصلية (حد القائم الآمن)
                na = ra if ra <= a + 1e-9 else ra + (
                    ANCHOR_MARGIN_S if sa > a + 1e-9
                    and abs(ra - sa) < 1e-9 else DANGER_MARGIN_S)
                nb = rb if rb >= b - 1e-9 else rb - (
                    ANCHOR_MARGIN_S if sb < b - 1e-9
                    and abs(rb - sb) < 1e-9 else DANGER_MARGIN_S)
                if nb - na < PARTIAL_MIN_S:
                    continue
                kept.append({
                    **sp,
                    "tier": sp.get("tier", "safe") + "+guarded",
                    "proposed_cut": {"start": round(na, 3),
                                     "end": round(nb, 3)},
                    "guard": "trimmed_anchor_edge_or_safe_cells",
                    "guard_fric_threshold_db": GUARD_FRIC_DB,
                    "note": (sp.get("note", "")
                             + " | حرس احتفاظ آمن: قُلّم عند حافة "
                               "مرساة معلومة/خلية احتكاك خطرة "
                               "وأُبقيت النواة الآمنة فقط")})
                made += 1
        if made == 0:
            blocked.append({
                **sp, "guard_block_reason":
                    "لا نواة آمنة >=%.2fث: خلايا احتكاكها "
                    ">=%.0fdB (همس قد يختفي) أو مرساة، لا قص "
                    "مثبت الأمان" % (PARTIAL_MIN_S,
                                      GUARD_FRIC_DB)})
    total_cut = sum(z["proposed_cut"]["end"]
                    - z["proposed_cut"]["start"] for z in kept)
    meta = {"guard_fric_threshold_db": GUARD_FRIC_DB,
            "guard_policy": "safety_cells_no_duration_floor_0.9",
            "spans_in": len(spans), "spans_kept": len(kept),
            "spans_blocked": len(blocked),
            "blocked_spans": blocked,
            "total_cut_s": round(total_cut, 3),
            "cut_fraction": round(total_cut / max(dur, 1e-9), 3)}
    if dur > 0 and total_cut / dur > MAX_CUT_FRACTION:
        meta["blocked_all_reason"] = (
            "قص مقترح %.0f%% من الملف >%.0f%%: حظر شامل "
            "ومراجعة (لا يقص كل الكلام)"
            % (100 * total_cut / dur, 100 * MAX_CUT_FRACTION))
        meta["spans_blocked"] += len(kept)
        meta["spans_kept"] = 0
        return [], meta
    return kept, meta


def select_vad_peak_safe_retention(samples, sr=SR):
    later = _latermod()
    sel = dict(later.select_vad_peak_later(samples, sr))
    sel["candidate"] = "vad_peak_safe_retention"
    sel["safe_retention_guard"] = {
        "fric_threshold_db": GUARD_FRIC_DB,
        "policy": "whole_safe_span_kept_regardless_of_shortness",
        "whisper_detection_claim": False}
    return sel


def propose_silence_cuts_peak_safe_retention(samples, sr=SR,
                                             sel=None):
    later = _latermod()
    prev = later._prevmod()
    x = np.asarray(samples, dtype=np.float64)
    sel = sel or select_vad_peak_safe_retention(x, sr)
    if sel["peak_analysis"]["peak_regime"] \
            or sel["state"] in ("review", "no_speech"):
        return [], {**sel,
                    "silence_proposals_blocked":
                        sel["state"] if sel["state"] in
                        ("review", "no_speech")
                        else "peak_noise_review",
                    "silence_block_reason":
                        sel["peak_analysis"]["reason"],
                    "silence_guard": {"spans_in": 0,
                                      "spans_kept": 0,
                                      "spans_blocked": 0}}
    spans, _sel2 = prev._costmod().propose_silence_cuts_cost(
        x, sr, sel=sel)
    anchors, _ameta = prev.resistant_anchors(x, sr)
    kept, gmeta = guard_silence_spans_safe(x, spans, anchors, sr)
    return kept, {**sel, "silence_guard": gmeta,
                  "candidate": "vad_peak_safe_retention"}


def align_peak_safe_retention(lines, samples, sr=SR):
    """محاذاة اللاحق حرفيًا: لا تغيير ولا ادعاء همس جديد."""
    words, meta = _latermod().align_peak_later(lines, samples, sr)
    return words, {**meta, "candidate": "vad_peak_safe_retention"}


def classify_anchors(samples, anchors, sr=SR):
    return _latermod().classify_anchors(samples, anchors, sr)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    base = _latermod()._prevmod()._adaptivemod()
    if argv and argv[0] in ("اختيار", "select") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        print(json.dumps(select_vad_peak_safe_retention(x, sr),
                         ensure_ascii=False, indent=1, default=str))
        return 0
    if argv and argv[0] in ("صمت", "silence") and len(argv) >= 2:
        x, sr = base.read_wav(argv[1])
        spans, sel = propose_silence_cuts_peak_safe_retention(x, sr)
        print(json.dumps({"state": sel["state"], "spans": spans,
                          "peak_analysis": sel["peak_analysis"],
                          "medium_whisper_risk":
                              sel.get("medium_whisper_risk"),
                          "silence_guard": sel.get("silence_guard"),
                          "whisper_detection_claim":
                              sel.get("whisper_detection_claim"),
                          "auto_delete": False,
                          "auto_apply": False},
                         ensure_ascii=False, indent=1, default=str))
        return 0
    print("استعمال: اختيار <wav> | صمت <wav>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
