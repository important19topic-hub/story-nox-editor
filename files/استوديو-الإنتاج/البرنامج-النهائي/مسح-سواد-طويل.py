#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مسح-سواد-طويل.py — مسح سواد هرمي/تكيفي للفيديو الطويل لا يفوت القصير جدًا.

المشكلة الموثقة (حالة البناء 20 ديسمبر 2026): مسح معالجة-تجميد-سواد.py
الخشن 4fps بسقف 2400 فريم في الذاكرة، ففوق 10 دقائق تنخفض كثافته:
15 دقيقة -> 2.67fps (فجوة عيّنة 0.375ث) و24:30 -> 1.63fps (0.61ث)،
فيفوت سوادًا قصيرًا جدًا 0.3-1ث إن وقع بين عيّنتين. لا تنقية حدود تنقذ
مرشحًا لم يُرَ أصلًا.

الحل هنا هرمي التحليل بتمريرة فك واحدة (قياس الجولة: تمريرتان كاملتان
أبطأ من القديم، فدُمجتا):
  أ) عيّنات ذكية بكثافة تكيفية من أقصر سواد مطلوب رصده min_short_s
     (افتراضي 0.3ث): فجوة العيّنة = min_short/2 (0.15ث، 6.67fps) على
     فريمات رمادية 48px، مقاطع زمنية متوازية (ffmpeg لكل مقطع ببحث -ss،
     fps قبل scale فلا يُصغَّر إلا المُعيَّن)، ولا يُحتفظ إلا بأزمنة
     العيّنات الداكنة. الذاكرة محكومة بالمقطع لا بالمدة. أي فترة داكنة
     >= min_short تحتوي عيّنة واحدة على الأقل رياضيًا (فجوة أصغر من
     طولها) وغالبًا اثنتين، مهما طال الفيديو — الكثافة لا تنخفض مع المدة.
  ب) تحليل خشن للطويل من العيّنات نفسها: تجميع الداكن بثوانٍ كاملة
     يرشّح الفترات الطويلة وتنبيهات التجميد غير الأسود (~1fps)، وتحليل
     قصير من كل العيّنات يرشّح القصير جدًا؛ يندمج المرشحان.
  ج) تنقية حدود وتصنيف واقتراح: لكل مرشح فريمات بفريم المصدر (حتى
     60fps، 160px) بالتوازي، وتصنيف واقتراحات بنفس دوال وعتبات
     معالجة-تجميد-سواد.py حرفيًا (تُستورد، لا تُنسخ عتباتها).
     ملاحظة صدق: fps filter يفك ترميز المصدر لاختيار العيّنات (لا مفر
     من فك الترميز لرصد 0.3ث في أي موضع)، لكن التصغير بعد إسقاط
     الفريمات، والفريمات صغيرة، والمقاطع متوازية. بديل blackdetect قيس
     في تقرير الجولة: أسرع على العينة لكنه يرصد الصرف فقط (لا شبه/جزئي/
     داكن حي) ولا يصنّف ولا يقترح، فلم يُعتمد محركًا وحده.

السلامة: اقتراحات فقط بحالة «بانتظار-اعتماد»، لا دالة تطبيق/حذف في هذه
الوحدة إطلاقًا، ولا تعديل للمصدر. سواد درامي قصير (<1ث) وداكن حي
لا يُقترح قصّهما، كما في الوحدة القائمة.

حدود معلنة:
  - الضمان لفترة تحقق عتبات فئة داكنة (صرف/شبه/جزئي) عند 48px؛ سواد
    رفعه الترميز فوق عتبة البكسل الأسود أو فيد تدريجي طويل قد يفلت من
    (ب) ويلتقطه (أ)/التنقية إن كان طويلًا.
  - إن كان fps المصدر أخفض من الكثافة المطلوبة، الضمان ينحصر في
    2/source_fps ويُعلَن في النتيجة (guarantee_min_short_s).
  - أزمنة العيّنات تقريبية ±فجوة؛ الحدود النهائية من التنقية بفريم المصدر.

استعمال:
  python3 مسح-سواد-طويل.py مسح فيديو.mp4 [--min-short 0.3] [-o اقتراحات.json]
دالة الدمج المقترحة للمنسق: scan_long_black() — انظر آخر الملف.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

try:
    import numpy as np
except ImportError:
    raise SystemExit("numpy مطلوب لمسح-سواد-طويل.py")

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_base():
    """وحدة معالجة-تجميد-سواد القائمة: نفس العتبات والتصنيف والاقتراح."""
    path = os.path.join(HERE, "معالجة-تجميد-سواد.py")
    spec = importlib.util.spec_from_file_location("black_freeze_base", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["black_freeze_base"] = mod
    spec.loader.exec_module(mod)
    return mod


BASE = _load_base()

COARSE_FPS = 1.0          # خشن للطويل فقط؛ القصير مهمة المرحلة ب
COARSE_WIDTH = 64
SHORT_WIDTH = 48          # فريمات بحث القصير: صغيرة، العدد كبير
CHUNK_TARGET_S = 90.0    # مقطع زمني لكل عملية ffmpeg (ذاكرة محكومة)
MERGE_GAP_S = 0.6         # دمج مرشحين متقاربين (حدود مقاطع/عيّنات)


# ------------------------------------------------------------------ تخطيط
def required_sample_fps(min_short_s: float, source_fps: float) -> dict:
    """كثافة بحث القصير: فجوة = min_short/2، بسقف fps المصدر.

    فجوة أصغر من طول الفترة تضمن عيّنة داخلها أينما وقعت؛ النصف يعطي
    عيّنتين غالبًا فيصمد الرصد أمام عيّنة حدودية مختلطة (فيد/ترميز)."""
    if min_short_s <= 0:
        raise ValueError("min_short_s يجب أن يكون موجبًا")
    want = 2.0 / min_short_s
    fps = min(want, source_fps) if source_fps > 0 else want
    return {"sample_fps": fps, "sample_gap_s": 1.0 / fps,
            "guarantee_min_short_s": 2.0 / fps,
            "capped_by_source_fps": fps < want - 1e-9}


def plan_chunks(duration: float, sample_fps: float,
                target_s: float = CHUNK_TARGET_S) -> list:
    """مقاطع [start,end) تغطي المدة بلا فجوة ولا تداخل، حدودها على شبكة
    العيّنات حتى لا تتكرر عيّنة حدّية ولا تسقط."""
    if duration <= 0:
        return []
    n = max(1, math.ceil(duration / target_s))
    raw = duration / n
    step = max(1, round(raw * sample_fps)) / sample_fps
    chunks, t = [], 0.0
    while t < duration - 1e-9:
        end = min(duration, t + step)
        chunks.append((round(t, 6), round(end, 6)))
        t = end
    return chunks


def merge_candidates(cands: list, gap_s: float = MERGE_GAP_S) -> list:
    """دمج فترات مرشحة متداخلة/متقاربة؛ يحتفظ بمصادر كل مرشح."""
    out = []
    for c in sorted(cands, key=lambda x: x[0]):
        if out and c[0] <= out[-1][1] + gap_s:
            out[-1][1] = max(out[-1][1], c[1])
            out[-1][2].add(c[2])
        else:
            out.append([c[0], c[1], {c[2]}])
    return [(a, b, sorted(s)) for a, b, s in out]


# ------------------------------------------------------------------ عيّنات
def _dark_category(black_ratio, mean_luma, p95):
    """فئة داكنة بنفس عتبات الوحدة القائمة، على مصفوفات عيّنات."""
    cat = np.full(len(mean_luma), "live", dtype=object)
    near = (mean_luma <= BASE.NEAR_MEAN_MAX) & (p95 <= BASE.NEAR_P95_MAX)
    partial = (black_ratio >= BASE.PARTIAL_BLACK_RATIO) \
        & (mean_luma <= BASE.PARTIAL_MEAN_MAX)
    cat[near] = "near"
    cat[partial] = "partial"
    cat[black_ratio > BASE.BLACK_FRAME] = "pure"
    return cat


def _sample_chunk(args):
    """عيّنات مقطع واحد: يرجع أزمنة/فئات الداكن + أزمنة تجميد غير أسود.

    fps قبل scale: تُسقَط الفريمات قبل التصغير فلا يُصغَّر إلا المُعيَّن."""
    path, start, end, fps, width, info = args
    h = max(2, int(round(width * info["height"] / info["width"] / 2)) * 2)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path,
         "-t", f"{end - start:.3f}", "-an", "-vf",
         f"fps={fps:.6f},scale={width}:{h},format=gray",
         "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return {"dark": [], "frozen": [], "samples": 0,
                "error": (r.stderr or b"").decode("utf-8", "replace")[:160]}
    n = len(r.stdout) // (width * h)
    frames = np.frombuffer(r.stdout[:n * width * h],
                           dtype=np.uint8).reshape(n, h, width)
    flat = frames.reshape(n, -1)
    black_ratio = (flat < BASE.BLACK_PIXEL).mean(axis=1)
    mean_luma = flat.mean(axis=1)
    p95 = np.percentile(flat, 95, axis=1)
    cat = _dark_category(black_ratio, mean_luma, p95)
    dark = [(start + i / fps, str(cat[i]))
            for i in range(n) if cat[i] != "live"]
    frozen = []
    step = max(1, round(fps / COARSE_FPS))  # مقارنة ~1fps لتنبيه التجميد
    if n > step:
        motion = np.abs(frames[step:].astype(np.float32)
                        - frames[:-step].astype(np.float32)) \
            .mean(axis=(1, 2)) / 255.0
        frozen = [start + (i + step) / fps for i in range(n - step)
                  if motion[i] < BASE.FREEZE_DIFF and cat[i + step] == "live"]
    return {"dark": dark, "frozen": frozen, "samples": n, "error": None}


def _scan_spans(path, spans, fps, width, info, workers):
    """مسح أجزاء زمنية بمقاطع متوازية؛ يرجع (عيّنات داكنة، تجميد، عدد، أخطاء)."""
    jobs = []
    for a, b in spans:
        for cs, ce in plan_chunks(b - a, fps):
            jobs.append((path, a + cs, a + ce, fps, width, info))
    dark, frozen, samples, errors = [], [], 0, []
    if not jobs:
        return dark, frozen, samples, errors
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for res in ex.map(_sample_chunk, jobs):
            dark.extend(res["dark"])
            frozen.extend(res["frozen"])
            samples += res["samples"]
            if res["error"]:
                errors.append(res["error"])
    dark.sort()
    frozen.sort()
    return dark, frozen, samples, errors


def _runs_from_samples(samples, gap_s, pad_s):
    """فترات من عيّنات داكنة متصلة (فجوة <= gap_s) مع توسعة pad_s للتنقية."""
    runs = []
    for t, _cat in samples:
        if runs and t - runs[-1][1] <= gap_s:
            runs[-1][1] = t
        else:
            runs.append([t, t])
    return [(max(0.0, a - pad_s), b + pad_s) for a, b in runs]


# ------------------------------------------------------------------ تنقية
def _refine_candidate(path, cs, ce, info, min_duration_s, title):
    """تنقية مرشح واحد بفريم المصدر + تصنيف/اقتراح بدوال الوحدة القائمة.

    منطق الحلقات/المؤهل يطابق detect_black_freeze في الوحدة القائمة:
    حلقة داكنة واحدة، مؤهل صرف/شبه مجمّد يخرج فترة مستقلة وسياقه
    (فيد/داكن حي) فترة أخرى، فلا يبتلع سياقٌ سوادًا ولا العكس."""
    refine_fps = min(info["fps"], BASE.REFINE_MAX_FPS) or 24.0
    pad = BASE.REFINE_PAD_S
    seg_start = max(0.0, math.floor((cs - pad) * refine_fps) / refine_fps)
    seg_end = min(info["duration"], ce + pad)
    seg = BASE._segment_frames(path, seg_start, seg_end - seg_start,
                               refine_fps, BASE.DETECT_WIDTH, info)
    if seg is None:
        return [], refine_fps
    feats = BASE._frame_features(seg, refine_fps)
    runs = BASE._dark_runs(feats["category"], refine_fps)
    episodes = []
    for run in runs:
        if episodes and run[0] - episodes[-1][-1][1] <= 3:
            episodes[-1].append(run)
        else:
            episodes.append([run])
    raw = []  # (start, end, cat, feats, slice, fade_context)
    for ep in episodes:
        qualifying = []
        for a, b, cat in ep:
            dur_r = (b - a + 1) / refine_fps
            froz_r, live_r = BASE._run_stats(feats, a, b)
            if (cat in ("pure", "near") and dur_r >= min_duration_s
                    and live_r < BASE.LIVE_EVIDENCE_MIN and froz_r >= 0.5):
                qualifying.append((a, b, cat))
        if not qualifying:
            a0, b0 = ep[0][0], ep[-1][1]
            dom = max(ep, key=lambda r: r[1] - r[0])[2]
            raw.append((seg_start + a0 / refine_fps,
                        min(seg_start + (b0 + 1) / refine_fps,
                            info["duration"]),
                        dom, feats, slice(a0, b0 + 1), False))
            continue
        rest = [r for r in ep if r not in set(qualifying)]
        for a, b, cat in qualifying:
            raw.append((seg_start + a / refine_fps,
                        min(seg_start + (b + 1) / refine_fps,
                            info["duration"]),
                        cat, feats, slice(a, b + 1), bool(rest)))
        if rest:
            raw.append((seg_start + rest[0][0] / refine_fps,
                        min(seg_start + (rest[-1][1] + 1) / refine_fps,
                            info["duration"]),
                        max(rest, key=lambda r: r[1] - r[0])[2],
                        feats, slice(rest[0][0], rest[-1][1] + 1), False))
    return raw, refine_fps


def _periods_and_proposals(path, raw_periods, info, refine_fps,
                           min_duration_s, title):
    """فترات واقتراحات بانتظار اعتماد — نفس حقول/منطق الوحدة القائمة."""
    raw_periods.sort(key=lambda r: r[0])
    merged = []
    for r in raw_periods:
        if merged and r[2] == merged[-1][2] and r[0] <= merged[-1][1] + 0.05:
            if r[1] > merged[-1][1]:
                merged[-1] = r
        else:
            merged.append(r)
    with ThreadPoolExecutor(max_workers=min(4, len(merged) or 1)) as ex:
        audios = list(ex.map(
            lambda r: BASE._audio_segment(path, r[0], r[1],
                                          info["has_audio"]), merged))
    periods, proposals, next_id = [], [], 1
    for idx, ((start, end, cat, feats, sl, fade), audio) in enumerate(
            zip(merged, audios), 1):
        dur = round(end - start, 3)
        frozen_frac, live_evidence = BASE._run_stats(
            feats, sl.start, sl.stop - 1)
        cls = BASE.classify_period(
            dur, frozen_frac, audio["narration_likely"], min_duration_s,
            live_evidence=live_evidence, category=cat, fade_context=fade)
        position = ("بداية" if start < 0.5 else
                    "نهاية" if end > info["duration"] - 0.5 else "وسط")
        period = {
            "id": idx, "start_s": round(start, 3), "end_s": round(end, 3),
            "duration_s": dur, "position": position, "category": cat,
            "black_ratio_mean": round(float(feats["black_ratio"][sl].mean()), 4),
            "mean_luma": round(float(feats["mean_luma"][sl].mean()), 2),
            "frozen_fraction": round(frozen_frac, 3),
            "live_evidence": round(live_evidence, 3),
            "fade_context": bool(fade),
            "boundary_precision_s": round(1.0 / refine_fps, 4),
            **audio, "kind": cls["kind"], "confidence": cls["confidence"],
            "actionable": cls["actionable"], "reason": cls["reason"],
        }
        periods.append(period)
        if not cls["actionable"]:
            continue
        preserve = audio["audio_preserve_likely"]
        recommended = BASE._recommended_type(dur, preserve)
        for ptype in ("cut", "title_card", "freeze_last", "push_last"):
            warnings = []
            if ptype == "cut" and preserve:
                warnings.append("صوت حاضر فوق الفترة: القص يحذفه مع الصورة")
            if ptype == "cut" and position == "وسط":
                warnings.append("قص وسطي: تحقق من استمرارية الجملة حول القطع")
            if ptype == "freeze_last" and dur > BASE.Q4_FREEZE_ALLOW_S:
                warnings.append(
                    f"تغطية مجمّدة {dur:.2f}ث تتجاوز حد Q4: تُخفي السواد "
                    "لكن أطول تجميد يبقى — الدفع أو البطاقة يصلحانه")
            if ptype == "title_card" and not title:
                warnings.append("لم يُمرَّر عنوان: بطاقة بعنوان افتراضي "
                                "يجب استبداله قبل أي اعتماد نشر")
            proposals.append({
                "id": next_id, "period_id": idx, "type": ptype,
                "label": BASE.PROPOSAL_LABELS[ptype],
                "start_s": period["start_s"], "end_s": period["end_s"],
                "duration_s": dur, "status": BASE.STATUS_PENDING,
                "confidence": BASE._proposal_confidence(
                    ptype, cls["confidence"], preserve, dur,
                    narration=audio["narration_likely"]),
                "recommended": ptype == recommended,
                "preserves_duration": ptype != "cut",
                "preserves_audio": ptype != "cut",
                "title": title if ptype == "title_card" else "",
                "warnings": warnings,
            })
            next_id += 1
    return periods, proposals


# ------------------------------------------------------------------ مسح
def scan_long_black(path: str, min_short_s: float = 0.3,
                    min_duration_s: float = BASE.DRAMATIC_MAX_S,
                    title: str = "", workers: int = 0) -> dict:
    """مسح هرمي كامل: خشن للطويل + بحث قصير مضمون الكثافة + تنقية حدود.

    يرجع مستند اقتراحات بنفس روح black-freeze-proposals/2 مضافًا إليه
    قياس المراحل والضمان. لا يعدّل الملف، ولا حذف آلي، ولا تطبيق هنا."""
    if not os.path.isfile(path):
        raise ValueError(f"ملف غير موجود: {path}")
    t0 = time.perf_counter()
    info = BASE.probe(path)
    duration = info["duration"]
    workers = workers or min(4, os.cpu_count() or 1)
    dens = required_sample_fps(min_short_s, info["fps"])

    # أ) تمريرة عيّنات واحدة بكثافة القصير المضمونة، مقاطع متوازية
    ta = time.perf_counter()
    dark, coarse_frozen, samples_n, errors = _scan_spans(
        path, [(0.0, duration)], dens["sample_fps"], SHORT_WIDTH,
        info, workers)
    t_sample = time.perf_counter() - ta

    # ب) تحليل خشن للطويل (ثوانٍ كاملة) + قصير (كل عيّنة) من البيانات نفسها
    coarse_secs = sorted({int(t) for t, _c in dark})
    coarse_runs, run = [], []
    for s in coarse_secs + [None]:
        if s is not None and (not run or s - run[-1] <= 1):
            run.append(s)
            continue
        if len(run) >= 2:  # داكن في ثانيتين متتاليتين فأكثر = مرشح طويل
            coarse_runs.append((float(run[0]),
                                min(float(run[-1] + 1), duration)))
        run = [s] if s is not None else []
    coarse_cands = [(a, b, "coarse-long") for a, b in coarse_runs]
    short_cands = [(a, min(b, duration), "short") for a, b in
                   _runs_from_samples(dark, 2.5 * dens["sample_gap_s"],
                                      dens["sample_gap_s"])]

    # ج) دمج وتنقية حدود متوازية وتصنيف واقتراح
    tc = time.perf_counter()
    candidates = merge_candidates(coarse_cands + short_cands)
    refine_fps = min(info["fps"], BASE.REFINE_MAX_FPS) or 24.0
    raw = []
    if candidates:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for got, rf in ex.map(
                    lambda c: _refine_candidate(
                        path, c[0], c[1], info, min_duration_s, title),
                    candidates):
                raw.extend(got)
                refine_fps = rf
    periods, proposals = _periods_and_proposals(
        path, raw, info, refine_fps, min_duration_s, title)
    t_refine = time.perf_counter() - tc

    # تنبيه تجميد غير أسود طويل من المقارنة الخشنة (تقرير فقط، لا اقتراح)
    step_gap = max(1, round(dens["sample_fps"] / COARSE_FPS)) \
        / dens["sample_fps"]
    freeze_alerts, run = [], []
    for t in coarse_frozen + [None]:
        if t is not None and (not run or t - run[-1] <= 1.6 * step_gap):
            run.append(t)
            continue
        if run and run[-1] - run[0] + step_gap > BASE.Q4_FREEZE_ALLOW_S:
            freeze_alerts.append({
                "start_s": round(run[0] - step_gap, 3),
                "end_s": round(run[-1], 3),
                "duration_s": round(run[-1] - run[0] + step_gap, 3),
                "note": "تجميد غير أسود أطول من حد Q4 — تنبيه فقط"})
        run = [t] if t is not None else []

    total = time.perf_counter() - t0
    return {
        "schema": "black-freeze-proposals-long/1",
        "source": os.path.abspath(path),
        "source_sha256": BASE.sha256_file(path),
        "duration_s": round(duration, 3),
        "width": info["width"], "height": info["height"], "fps": info["fps"],
        "has_audio": info["has_audio"],
        "min_short_s": min_short_s,
        "sample_fps": round(dens["sample_fps"], 4),
        "sample_gap_s": round(dens["sample_gap_s"], 4),
        "guarantee_min_short_s": round(dens["guarantee_min_short_s"], 4),
        "capped_by_source_fps": dens["capped_by_source_fps"],
        "guarantee": ("أي فترة داكنة (صرف/شبه/جزئي بعتبات الوحدة القائمة) "
                      f">= {dens['guarantee_min_short_s']:.2f}ث تحتوي عيّنة "
                      "بحث واحدة على الأقل مهما طال الفيديو"),
        "workers": workers,
        "stages": {
            "sample_pass": {"fps": round(dens["sample_fps"], 4),
                            "width": SHORT_WIDTH, "samples": samples_n,
                            "dark_samples": len(dark),
                            "seconds": round(t_sample, 3)},
            "coarse_long": {"bucket_s": 1.0,
                            "candidates": len(coarse_cands)},
            "short": {"candidates": len(short_cands)},
            "refine": {"fps": refine_fps, "width": BASE.DETECT_WIDTH,
                       "candidates": len(candidates),
                       "seconds": round(t_refine, 3)},
            "total_seconds": round(total, 3),
            "scan_speed_x_realtime": round(duration / total, 2) if total else None,
        },
        "candidates": [{"start_s": round(a, 3), "end_s": round(b, 3),
                        "sources": s} for a, b, s in candidates],
        "periods": periods,
        "proposals": proposals,
        "freeze_only_alerts": freeze_alerts,
        "errors": errors,
        "auto_delete": False,
        "note": "كل الاقتراحات بانتظار اعتماد صريح برقمها؛ لا حذف آلي "
                "ولا تطبيق في هذه الوحدة",
    }


# ------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="مسح سواد هرمي للفيديو الطويل — اقتراحات بانتظار اعتماد فقط")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("مسح", aliases=["scan"])
    p.add_argument("input")
    p.add_argument("--min-short", type=float, default=0.3,
                   help="أقصر سواد يجب ألا يفوت (افتراضي 0.3ث)")
    p.add_argument("--min-duration", type=float, default=BASE.DRAMATIC_MAX_S,
                   help="أقصر سواد يُقترح معالجته (افتراضي 1.0ث حماية للدرامي)")
    p.add_argument("--title", default="")
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("-o", "--output", default="")
    args = ap.parse_args(argv)
    doc = scan_long_black(args.input, min_short_s=args.min_short,
                          min_duration_s=args.min_duration,
                          title=args.title, workers=args.workers)
    st = doc["stages"]
    print(f"المصدر: {doc['source']} ({doc['duration_s']}ث "
          f"{doc['width']}x{doc['height']}@{doc['fps']})")
    print(f"ضمان: سواد >= {doc['guarantee_min_short_s']}ث لا يفوت "
          f"(عيّنة كل {doc['sample_gap_s']}ث) — مسح كلي "
          f"{st['total_seconds']}ث ({st['scan_speed_x_realtime']}x الزمن الحقيقي): "
          f"عيّنات {st['sample_pass']['seconds']}ث، "
          f"تنقية {st['refine']['seconds']}ث")
    for per in doc["periods"]:
        print(f"فترة {per['id']}: {per['start_s']:.2f}-{per['end_s']:.2f}ث "
              f"({per['duration_s']:.2f}ث) {per['kind']} "
              f"ثقة {per['confidence']} قابل={per['actionable']} — {per['reason']}")
    for pr in doc["proposals"]:
        rec = " ★ موصى به" if pr["recommended"] else ""
        print(f"  اقتراح {pr['id']}: {pr['label']} للفترة {pr['period_id']} "
              f"[{pr['status']}] ثقة {pr['confidence']}{rec}")
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        print(f"حُفظت الاقتراحات: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
