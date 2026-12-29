#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
روبريك فريمات أدق — مسار ب. يقيس من الفيديو نفسه (فك ترميز محلي ffmpeg):
حدة (تباين لابلاسيان)، تباين (p95-p5)، سواد/احتراق أبيض، حركة (MAD بين
فريمات)، تجميد (أطول سلسلة شبه ثابتة ونسبتها)، منطقة كابشن (ازدحام حواف
وإضاءة في شريط الكابشن الآمن)، زوم (معدل تغير المقياس ببحث مطابقة مباشر
مع تعويض إزاحة + اهتزاز اتجاهه). كل بُعد درجة 0..10 بعتبات معايرة من عينات
موسومة (calibration.json) لا أرقام مخترعة؛ بدون ملف معايرة تُستخدم قيم
احتياطية معلنة. فشل صلب عند انهيار بُعد حرج مهما كان المتوسط.
"""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import argparse, json, math, os, subprocess, sys
import numpy as np

CAPTION_ZONE = (0.70, 0.90, 0.08, 0.92)   # y0,y1,x0,x1 نسبيًا — فوق واجهة المنصة
DEFAULT_CAL = {   # احتياطي معلن؛ المعايرة الفعلية في calibration.json
    "sharpness_min": 60.0, "contrast_min": 70.0, "black_ratio_max": 0.35,
    "freeze_ratio_max": 0.25, "motion_min": 0.6, "motion_max": 22.0,
    "caption_edge_max": 0.16, "caption_luma_max": 95.0,
    "zoom_rate_max": 0.22, "zoom_jitter_max": 0.10,
}
WEIGHTS = {"sharpness": .16, "contrast": .12, "black": .14, "motion": .12,
           "freeze": .16, "caption_zone": .16, "zoom": .14}


def probe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,r_frame_rate,duration",
                        "-of", "json", path], capture_output=True, text=True)
    s = json.loads(p.stdout)["streams"][0]
    num, den = (s.get("r_frame_rate") or "24/1").split("/")
    return int(s["width"]), int(s["height"]), float(num) / max(float(den), 1), \
        float(s.get("duration") or 0)


def decode_frames(path, width=270, fps=6.0):
    """فريمات رمادية مصغرة بمعدل ثابت — قياس قابل للتكرار ورخيص."""
    w0, h0, _, dur = probe(path)
    height = max(2, int(round(width * h0 / w0)) // 2 * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vf",
           f"fps={fps},scale={width}:{height}", "-f", "rawvideo",
           "-pix_fmt", "gray", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0 or len(p.stdout) < width * height:
        raise ValueError(f"تعذر فك فريمات {path}: {p.stderr.decode(errors='replace')[:200]}")
    n = len(p.stdout) // (width * height)
    return np.frombuffer(p.stdout[:n * width * height], dtype=np.uint8) \
        .reshape(n, height, width).astype(np.float64), fps, dur


def _lap_var(f):
    lap = (-4 * f[1:-1, 1:-1] + f[:-2, 1:-1] + f[2:, 1:-1]
           + f[1:-1, :-2] + f[1:-1, 2:])
    return float(lap.var())


def _sample(f, xs, ys):
    """أخذ عينات ثنائي الخطية عند إحداثيات كسرية."""
    h, w = f.shape
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 2)
    dx = np.clip(xs - x0, 0, 1); dy = np.clip(ys - y0, 0, 1)
    return (f[y0, x0] * (1 - dx) * (1 - dy) + f[y0, x0 + 1] * dx * (1 - dy)
            + f[y0 + 1, x0] * (1 - dx) * dy + f[y0 + 1, x0 + 1] * dx * dy)


def zoom_series(frames):
    """
    log-scale لكل خطوة ببحث مباشر: أي مقياس يجعل الفريم التالي يطابق الحالي
    في منطقة علوية/وسطى (بعيدًا عن الكابشن)؟ إزاحة الكاميرا (بان/اهتزاز)
    تُقدَّر أولًا عند مقياس صفر وتُعوَّض حتى لا تتنكر في صورة زوم.
    تحسين قطعي مكافئ حول الأفضل لدقة دون خطوة البحث (0.01).
    """
    h, w = frames.shape[1:]
    gy, gx = np.mgrid[int(h * 0.08):int(h * 0.62):3, int(w * 0.15):int(w * 0.85):3]
    gx, gy = gx.astype(float), gy.astype(float)
    cx, cy = w / 2, h * 0.35
    cand = np.arange(-0.30, 0.301, 0.01)
    out = []
    for a, b in zip(frames[:-1], frames[1:]):
        ref = _sample(a, gx, gy)
        # 1) إزاحة عند مقياس صفر
        best_shift, best_cost = (0, 0), 1e18
        for sx in range(-12, 13, 3):
            for sy in range(-12, 13, 3):
                c = float(np.mean(np.abs(_sample(b, gx + sx, gy + sy) - ref)))
                if c < best_cost:
                    best_cost, best_shift = c, (sx, sy)
        sx, sy = best_shift
        # 2) مقياس مع تعويض الإزاحة
        costs = np.array([np.mean(np.abs(
            _sample(b, cx + (gx - cx) * math.exp(ls) + sx,
                    cy + (gy - cy) * math.exp(ls) + sy) - ref)) for ls in cand])
        i = int(np.argmin(costs)); delta = 0.0
        if 0 < i < len(cand) - 1:
            den = costs[i - 1] - 2 * costs[i] + costs[i + 1]
            if den > 0:
                delta = float(np.clip(0.5 * (costs[i - 1] - costs[i + 1]) / den, -1, 1))
        out.append(float(cand[i] + delta * 0.01))
    return np.array(out)


def metrics(path):
    frames, fps, dur = decode_frames(path)
    n = len(frames)
    sharp = np.array([_lap_var(f) for f in frames])
    p5 = np.percentile(frames, 5, axis=(1, 2)); p95 = np.percentile(frames, 95, axis=(1, 2))
    contrast = p95 - p5
    black = (frames < 16).mean(axis=(1, 2))
    white = (frames > 245).mean(axis=(1, 2))
    mad = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2)) if n > 1 else np.array([0.0])
    # تجميد: خطوات MAD شبه صفرية متتالية
    frozen = mad < 0.15
    longest = cur = 0
    for v in frozen:
        cur = cur + 1 if v else 0; longest = max(longest, cur)
    y0, y1, x0, x1 = CAPTION_ZONE
    h, w = frames.shape[1:]
    zone = frames[:, int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    gx = np.abs(np.diff(zone, axis=2)); gy = np.abs(np.diff(zone, axis=1))
    edge_density = float(((gx[:, :, :] > 28).mean() + (gy > 28).mean()) / 2)
    zoom = zoom_series(frames)
    zoom_rate = float(np.mean(np.abs(zoom)) * fps) if len(zoom) else 0.0
    # اهتزاز: انحراف الخطوات عن اتجاهها الوسيط + انعكاسات إشارة
    zoom_jitter = float(np.std(zoom) * fps) if len(zoom) > 2 else 0.0
    return {
        "frames_sampled": n, "sample_fps": fps, "duration": round(dur, 3),
        "sharpness_median": round(float(np.median(sharp)), 2),
        "sharpness_p10": round(float(np.percentile(sharp, 10)), 2),
        "contrast_median": round(float(np.median(contrast)), 2),
        "black_ratio_mean": round(float(black.mean()), 4),
        "black_ratio_p90": round(float(np.percentile(black, 90)), 4),
        "white_clip_mean": round(float(white.mean()), 4),
        "luma_mean": round(float(frames.mean()), 2),
        "motion_mad_median": round(float(np.median(mad)), 3),
        "motion_mad_p90": round(float(np.percentile(mad, 90)), 3),
        "freeze_ratio": round(float(frozen.mean()) if len(frozen) else 0, 4),
        "freeze_longest_s": round(longest / fps, 3),
        "caption_edge_density": round(edge_density, 4),
        "caption_luma_mean": round(float(zone.mean()), 2),
        "caption_luma_std": round(float(zone.std()), 2),
        "zoom_log_per_s_mean_abs": round(zoom_rate, 4),
        "zoom_jitter_per_s": round(zoom_jitter, 4),
        "zoom_total_log": round(float(zoom.sum()), 4) if len(zoom) else 0.0,
    }


def _score_high(value, threshold, softness=0.55):
    """10 عند ضعف العتبة، 5 عندها، يقترب 0 تحتها (مقياس لوغاريتمي)."""
    if value <= 0:
        return 0.0
    return float(np.clip(5 + 5 * math.tanh(math.log(value / max(threshold, 1e-6)) / softness), 0, 10))


def _score_low(value, threshold, softness=0.55):
    if value <= 0:
        return 10.0
    return float(np.clip(5 - 5 * math.tanh(math.log(value / max(threshold, 1e-6)) / softness), 0, 10))


def evaluate(path, calibration=None):
    cal = dict(DEFAULT_CAL); cal.update(calibration or {})
    m = metrics(path)
    motion = m["motion_mad_median"]
    motion_score = min(_score_high(motion, cal["motion_min"]),
                       _score_low(motion, cal["motion_max"]))
    scores = {
        "sharpness": _score_high(m["sharpness_median"], cal["sharpness_min"]),
        "contrast": _score_high(m["contrast_median"], cal["contrast_min"]),
        "black": _score_low(max(m["black_ratio_mean"], 1e-4), cal["black_ratio_max"]),
        "motion": motion_score,
        "freeze": _score_low(max(m["freeze_ratio"], 1e-4), cal["freeze_ratio_max"]),
        "caption_zone": min(
            _score_low(max(m["caption_edge_density"], 1e-4), cal["caption_edge_max"]),
            _score_low(max(m["caption_luma_mean"], 1e-4), cal["caption_luma_max"])),
        "zoom": min(_score_low(max(m["zoom_log_per_s_mean_abs"], 1e-4), cal["zoom_rate_max"]),
                    _score_low(max(m["zoom_jitter_per_s"], 1e-4), cal["zoom_jitter_max"])),
    }
    scores = {k: round(v, 2) for k, v in scores.items()}
    overall = round(sum(scores[k] * WEIGHTS[k] for k in WEIGHTS), 2)
    # انهيار بُعد واحد (اهتزاز/زوم/حدة...) لا يعوّضه متوسط عالٍ
    hard = [k for k, v in scores.items() if v < 2.5]
    verdict = ("fail" if hard or overall < 5.0 else
               "pass" if overall >= 7.0 and min(scores.values()) >= 4.5 else "warn")
    return {"file": os.path.basename(path), "metrics": m, "scores": scores,
            "overall": overall, "hard_fail_dimensions": hard, "verdict": verdict,
            "calibration_used": cal}


def main(argv=None):
    ap = argparse.ArgumentParser(description="روبريك فريمات معاير")
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--calibration", help="calibration.json من عينات موسومة")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    cal = None
    if a.calibration and os.path.isfile(a.calibration):
        cal = read_json(a.calibration)["thresholds"]
    results = [evaluate(v, cal) for v in a.videos]
    text = json.dumps(results, ensure_ascii=False, indent=1)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
