#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark Q5: جودة/كلفة minterpolate الاختياري بفريمات محتجزة معلومة.

حد Q5 المعلن في التدقيق: «minterpolate اختياري» بلا قياس جودة/كلفة،
والمشاهدة البشرية على خام حقيقي (P1) حد باقٍ لا يغلقه هذا الملف.
هنا مشاهد مولّدة موسومة (synthetic_labeled) عند 24fps معلومة
الفريمات: تُحذف الفريمات الفردية (مدخل 12fps) وتُعاد بناؤها بأربع
طرق — تكرار fps (الافتراضي القائم)، مزج framerate، minterpolate
بمعاملات الإنتاج وحدها، وسلسلة الإنتاج الحالية بعد إصلاح الذيل
(tpad clone + minterpolate + trim لعدد الفريمات المتوقع، عبر
conform_filter نفسه لا نسخة منه) — وتُقارن الفريمات الفردية
المستعادة بالمحتجزة الأصلية PSNR/SSIM، مع عدد فريمات الناتج
وزمن CPU لكل طريقة.

عتبات معلنة قبل التشغيل (ثوابت أدناه، لا تُعدّل بعد رؤية النتائج):
كسب PSNR الوسيط على مشاهد الحركة >= 5dB مقابل التكرار، وكل مشهد
حركة >= 3dB، والمشهد الساكن PSNR >= 40 ولا أسوأ من التكرار بأكثر
من 1dB، وعدد فريمات سلسلة الإنتاج = المتوقع بالضبط في كل مشهد،
وكسب SSIM الوسيط > 0، وكلفة CPU الوسيطة <= 20x التكرار.
النتيجة اقتراح فقط: applied=False دائمًا، الافتراضي يبقى fps
filter، ولا فرض من بيانات مولّدة (P2) ولا نشر ولا حذف.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, N, GT_FPS, IN_FPS = 320, 180, 25, 24, 12
EXPECTED_FRAMES = round((N - 1) / GT_FPS * GT_FPS) + 1  # 25 فريمًا معلومًا
# مدخل 13 فريمًا عند 12fps مدته 13/12ث؛ الناتج المتوقع عند 24 = 26
EXPECTED_OUT = round(13 / IN_FPS * GT_FPS)
THRESHOLDS = {
    "median_motion_psnr_gain_db_min": 5.0,
    "each_motion_psnr_gain_db_min": 3.0,
    "static_psnr_min": 40.0,
    "static_worse_than_dup_db_max": 1.0,
    "median_ssim_gain_min_exclusive": 0.0,
    "median_cpu_ratio_max": 20.0,
}
MOTION_SCENES = ("translate", "diagonal", "accelerate", "occlusion",
                 "zoom", "pan_texture")
ALL_SCENES = MOTION_SCENES + ("static",)


def _load_link():
    spec = importlib.util.spec_from_file_location(
        "q5_link_bench", os.path.join(HERE, "ربط-انتقالات-Q5.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["q5_link_bench"] = mod
    spec.loader.exec_module(mod)
    return mod


def scene_frame(kind, i):
    """فريم معلوم البناء؛ حتمي بلا عشوائية."""
    f = np.full((H, W, 3), 30, dtype=np.uint8)
    f[::16, :, :] = 45
    f[:, ::16, :] = 45
    if kind == "translate":
        x = 10 + i * 10
        f[60:120, x:x + 60] = (220, 180, 60)
    elif kind == "diagonal":
        x, y = 10 + i * 9, 10 + i * 5
        f[y:y + 50, x:x + 50] = (80, 200, 220)
    elif kind == "accelerate":
        x = int(5 + 0.55 * i * i)
        f[70:130, x:x + 55] = (230, 90, 90)
    elif kind == "occlusion":
        x = 10 + i * 10
        f[50:130, x:x + 70] = (200, 200, 200)
        f[40:140, 150:175] = (20, 20, 120)
    elif kind == "zoom":
        s = int(20 + i * 3)
        f[90 - s // 2:90 + s // 2, 160 - s // 2:160 + s // 2] = \
            (180, 120, 240)
    elif kind == "pan_texture":
        # نسيج شطرنجي ينزلق: أصعب على الاستيفاء من جسم مصمت
        yy, xx = np.mgrid[0:H, 0:W]
        board = ((xx + i * 6) // 12 + yy // 12) % 2
        f[40:140, 20:300] = np.where(
            board[40:140, 20:300, None] > 0,
            np.array([210, 210, 210], dtype=np.uint8),
            np.array([40, 40, 90], dtype=np.uint8))
    elif kind == "static":
        f[60:120, 100:180] = (220, 180, 60)
    else:
        raise ValueError(f"مشهد benchmark مجهول: {kind!r}")
    return f


def psnr(a, b):
    mse = float(np.mean((a.astype(float) - b.astype(float)) ** 2))
    return 99.0 if mse == 0 else 10.0 * math.log10(255.0 ** 2 / mse)


def ssim_global(a, b):
    """SSIM عالمي لكل قناة (متوسط) — مقياس مقارنة لا حكم بشري."""
    x, y = a.astype(float), b.astype(float)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    vals = []
    for ch in range(3):
        mx, my = x[:, :, ch].mean(), y[:, :, ch].mean()
        vx, vy = x[:, :, ch].var(), y[:, :, ch].var()
        cov = float(np.mean((x[:, :, ch] - mx) * (y[:, :, ch] - my)))
        vals.append(((2 * mx * my + c1) * (2 * cov + c2)) /
                    ((mx ** 2 + my ** 2 + c1) * (vx + vy + c2)))
    return float(np.mean(vals))


def _ffmpeg(args, what):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y"] + args,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{what}: ffmpeg فشل: {r.stderr.strip()[:300]}")
    return r


def _write_video(frames, path, fps):
    raw = b"".join(f.tobytes() for f in frames)
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv420p", path],
        input=raw, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"كتابة مدخل benchmark فشلت: "
                           f"{r.stderr.decode(errors='ignore')[:300]}")


def _read_frames(path):
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"قراءة ناتج benchmark فشلت: {path}")
    n = len(r.stdout) // (W * H * 3)
    return np.frombuffer(r.stdout[:n * W * H * 3], dtype=np.uint8) \
        .reshape(n, H, W, 3)


def production_entry():
    """entry خطة conform كما يبنيه plan_fps_conform لرفع 12->24."""
    return {"clip_id": "bench", "source_fps": float(IN_FPS),
            "timeline_fps": float(GT_FPS), "method": "fps_filter",
            "speed_factor": 1.0, "source_frames": 13,
            "output_frames": EXPECTED_OUT}


def methods(link):
    entry = production_entry()
    return {
        "dup_default": f"fps={GT_FPS}:round=near",
        "blend": f"framerate=fps={GT_FPS}",
        "minterpolate_raw": (
            f"minterpolate=fps={GT_FPS}:mi_mode=mci:mc_mode=aobmc:"
            "me_mode=bidir:vsbmc=1"),
        # سلسلة الإنتاج الحالية نفسها من conform_filter (opt-in)
        "minterpolate_production": link.conform_filter(entry, True),
    }


def run_benchmark(scenes=ALL_SCENES):
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg غائب — benchmark Q5 محجوب صراحة")
    link = _load_link()
    filters = methods(link)
    rows = []
    with tempfile.TemporaryDirectory(prefix="q5-mint-bench-") as tmp:
        for kind in scenes:
            gt = [scene_frame(kind, i) for i in range(N)]
            src = os.path.join(tmp, f"{kind}-in.mp4")
            _write_video(gt[::2], src, IN_FPS)
            row = {"scene": kind, "motion": kind in MOTION_SCENES,
                   "methods": {}}
            for name, vf in filters.items():
                out = os.path.join(tmp, f"{kind}-{name}.mp4")
                t0 = time.perf_counter()
                _ffmpeg(["-i", src, "-vf", vf, "-c:v", "libx264",
                         "-qp", "0", "-pix_fmt", "yuv420p", out],
                        f"{kind}/{name}")
                cpu_s = time.perf_counter() - t0
                rec = _read_frames(out)
                odd = [i for i in range(1, min(N, len(rec)), 2)]
                row["methods"][name] = {
                    "frames_out": int(len(rec)),
                    "expected_frames": EXPECTED_OUT,
                    "frame_delta": int(len(rec)) - EXPECTED_OUT,
                    "held_out_psnr_median": round(float(np.median(
                        [psnr(rec[i], gt[i]) for i in odd])), 3),
                    "held_out_ssim_median": round(float(np.median(
                        [ssim_global(rec[i], gt[i]) for i in odd])), 5),
                    "cpu_s": round(cpu_s, 4),
                }
            dup = row["methods"]["dup_default"]
            prod = row["methods"]["minterpolate_production"]
            row["psnr_gain_vs_dup_db"] = round(
                prod["held_out_psnr_median"]
                - dup["held_out_psnr_median"], 3)
            row["ssim_gain_vs_dup"] = round(
                prod["held_out_ssim_median"]
                - dup["held_out_ssim_median"], 5)
            row["cpu_ratio_vs_dup"] = round(
                prod["cpu_s"] / max(dup["cpu_s"], 1e-6), 3)
            rows.append(row)
    motion = [r for r in rows if r["motion"]]
    static = [r for r in rows if not r["motion"]]
    summary = {
        "median_motion_psnr_gain_db": round(float(np.median(
            [r["psnr_gain_vs_dup_db"] for r in motion])), 3),
        "min_motion_psnr_gain_db": min(
            r["psnr_gain_vs_dup_db"] for r in motion),
        "median_motion_ssim_gain": round(float(np.median(
            [r["ssim_gain_vs_dup"] for r in motion])), 5),
        "median_cpu_ratio_vs_dup": round(float(np.median(
            [r["cpu_ratio_vs_dup"] for r in rows])), 3),
        "production_frame_delta_all": [
            r["methods"]["minterpolate_production"]["frame_delta"]
            for r in rows],
        "raw_minterpolate_frame_delta_all": [
            r["methods"]["minterpolate_raw"]["frame_delta"] for r in rows],
        "static_psnr": static[0]["methods"]["minterpolate_production"]
        ["held_out_psnr_median"] if static else None,
        "static_gain_vs_dup_db": static[0]["psnr_gain_vs_dup_db"]
        if static else None,
    }
    th = THRESHOLDS
    checks = {
        "median_motion_psnr_gain": summary["median_motion_psnr_gain_db"]
        >= th["median_motion_psnr_gain_db_min"],
        "each_motion_psnr_gain": summary["min_motion_psnr_gain_db"]
        >= th["each_motion_psnr_gain_db_min"],
        "static_quality": bool(static) and summary["static_psnr"]
        >= th["static_psnr_min"] and summary["static_gain_vs_dup_db"]
        >= -th["static_worse_than_dup_db_max"],
        "production_frames_exact": all(
            d == 0 for d in summary["production_frame_delta_all"]),
        "median_ssim_gain": summary["median_motion_ssim_gain"]
        > th["median_ssim_gain_min_exclusive"],
        "cpu_cost_bounded": summary["median_cpu_ratio_vs_dup"]
        <= th["median_cpu_ratio_max"],
    }
    return {
        "benchmark": "Q5 minterpolate held-out-frame",
        "data_kind": "synthetic_labeled",
        "seed": None,
        "deterministic_scenes": True,
        "gt_fps": GT_FPS, "input_fps": IN_FPS,
        "thresholds_declared_before_run": th,
        "scenes": rows,
        "summary": summary,
        "checks": checks,
        "passed": all(checks.values()),
        "applied": False,
        "default_unchanged": "fps filter (dup)؛ minterpolate opt-in صريح",
        "recommendation": (
            "pending_human_approval: إبقاء minterpolate opt-in؛ "
            "لا فرض افتراضي من مشاهد مولّدة (P2)"),
        "limits": [
            "مشاهد مولّدة مصمتة/شطرنجية لا خام راوٍ حقيقي (P1)",
            "PSNR/SSIM عالميان لا حكم سلاسة بشري ولا فحص هاتف",
            "كلفة CPU على 320x180 فقط؛ 720x1280 أغلى ولم تُقس هنا",
            "رفع 12->24 فقط؛ نسب أخرى (24->30/60) خارج هذا القياس",
        ],
    }


def main(argv=None):
    report = run_benchmark()
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
