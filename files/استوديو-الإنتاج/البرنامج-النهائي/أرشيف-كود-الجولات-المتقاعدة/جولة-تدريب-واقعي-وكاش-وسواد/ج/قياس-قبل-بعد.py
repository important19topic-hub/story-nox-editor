#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة طويلة مولّدة >10دقائق وقياس قبل/بعد لمسح السواد.

900ث (15دقيقة) 320x180@10fps: حي متحرك، سواد صرف قصير جدًا
0.3x4 (اثنان بطور عدائي لشبكة الخشن القديم: بداية ثانية صحيحة تقع بين عيّنتين) و0.5x2 و0.8، فيد درامي بقاع صرف 0.6ث، داكن حي شمعة 8ث،
شبه سواد مجمّد 4ث، سواد طويل 6ث و4ث. قبل = detect_black_freeze
القائمة (خشن مسقوف 2400 فريم)، بعد = scan_long_black الهرمي،
ومقارنة blackdetect كامل للمرجع. اقتراحات فقط، لا حذف."""
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
SAMPLE = os.path.join(HERE, "عينة-طويلة-15-دقيقة.mp4")
W, H, FPS, DUR = 320, 180, 10, 900

TRUTH = [  # (start, end, label, expect_actionable)
    (124.0, 124.3, "سواد-قصير-0.3-طور-عدائي", False),
    (237.1, 237.4, "سواد-قصير-0.3", False),
    (352.0, 352.3, "سواد-قصير-0.3-طور-عدائي", False),
    (466.3, 466.6, "سواد-قصير-0.3", False),
    (540.2, 540.7, "سواد-قصير-0.5", False),
    (612.6, 613.1, "سواد-قصير-0.5", False),
    (688.4, 689.2, "سواد-قصير-0.8", False),
    (720.5, 721.1, "قاع-فيد-درامي-0.6", False),
    (760.0, 768.0, "داكن-حي-شمعة-8", False),
    (800.0, 804.0, "شبه-سواد-مجمّد-4", True),
    (840.0, 846.0, "سواد-طويل-6", True),
    (885.0, 889.0, "سواد-طويل-4", True),
]
FADE = (720.0, 720.5, 721.1, 721.6)  # out, hold-start, hold-end, in-end


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(FINAL, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _base_frame(k):
    x = np.linspace(70, 170, W)[None, :].repeat(H, 0)
    y = np.linspace(0, 30, H)[:, None].repeat(W, 1)
    f = x + y
    bx = int((k * 7) % (W - 60))
    f[40:100, bx:bx + 60] = 225
    dx = int((k * 5 + 120) % (W - 50))
    f[120:165, dx:dx + 50] = 42
    return np.clip(f, 0, 255).astype(np.uint8)


def _candle_frame(k):
    f = np.full((H, W), 18, dtype=np.float64)
    cx = W / 2 + 55 * math.sin(k * 0.55)
    cy = H / 2 + 22 * math.cos(k * 0.4)
    r = 7 + 2.5 * math.sin(k * 1.7)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    f += 205 * np.exp(-(d ** 2) / (2 * r ** 2))
    return np.clip(f, 0, 255).astype(np.uint8)


def generate(path=SAMPLE):
    base = [_base_frame(k).tobytes() for k in range(40)]
    candle = [_candle_frame(k).tobytes() for k in range(40)]
    black = np.zeros((H, W), np.uint8).tobytes()
    near = np.clip(np.linspace(24, 32, W)[None, :].repeat(H, 0),
                   0, 255).astype(np.uint8).tobytes()
    pure = [(a, b) for a, b, lab, _ in TRUTH
            if lab.startswith("سواد") or lab.startswith("قاع")]
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
           "-t", str(DUR), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "18", "-g", "50", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-shortest", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(DUR * FPS):
        t = i / FPS
        if any(a <= t < b for a, b in pure):
            frame = black
        elif 760.0 <= t < 768.0:
            frame = candle[i % 40]
        elif 800.0 <= t < 804.0:
            frame = near
        elif FADE[0] <= t < FADE[1] or FADE[2] <= t < FADE[3]:
            frac = (t - FADE[0]) / 0.5 if t < FADE[1] \
                else 1 - (t - FADE[2]) / 0.5
            src = np.frombuffer(base[i % 40], np.uint8).astype(np.float64)
            frame = np.clip(src * (1 - frac), 0, 255).astype(np.uint8).tobytes()
        else:
            frame = base[i % 40]
        p.stdin.write(frame)
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("توليد العينة فشل")
    return path


def match(periods):
    """مطابقة فترات مكتشفة بالحقيقة: تداخل >=50% من مدة الحقيقة."""
    rows = []
    for a, b, lab, exp_act in TRUTH:
        best = None
        for per in periods:
            ov = max(0.0, min(b, per["end_s"]) - max(a, per["start_s"]))
            if ov >= 0.5 * (b - a) and (best is None or ov > best[0]):
                best = (ov, per)
        if best is None:
            rows.append({"label": lab, "truth": [a, b], "found": False})
        else:
            per = best[1]
            rows.append({
                "label": lab, "truth": [a, b], "found": True,
                "detected": [per["start_s"], per["end_s"]],
                "start_err_s": round(abs(per["start_s"] - a), 3),
                "end_err_s": round(abs(per["end_s"] - b), 3),
                "kind": per["kind"], "actionable": per["actionable"],
                "expect_actionable": exp_act,
                "actionable_ok": per["actionable"] == exp_act})
    return rows


def summarize(rows, seconds, periods, proposals):
    found = [r for r in rows if r["found"]]
    return {
        "seconds": round(seconds, 3),
        "found": f"{len(found)}/{len(rows)}",
        "missed": [f"{r['label']}@{r['truth'][0]}" for r in rows
                   if not r["found"]],
        "short_0_3_found": f"{sum(1 for r in rows if r['found'] and '0.3' in r['label'])}/4",
        "boundary_mae_start_s": round(
            sum(r["start_err_s"] for r in found) / len(found), 4) if found else None,
        "boundary_mae_end_s": round(
            sum(r["end_err_s"] for r in found) / len(found), 4) if found else None,
        "boundary_max_err_s": max(
            [max(r["start_err_s"], r["end_err_s"]) for r in found],
            default=None),
        "actionable_ok": f"{sum(1 for r in found if r['actionable_ok'])}/{len(found)}",
        "periods": len(periods), "proposals": len(proposals),
        "rows": rows,
    }


def blackdetect_bench(path):
    t0 = time.perf_counter()
    r = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", path, "-an", "-vf",
         "scale=64:-2,blackdetect=d=0.05:pic_th=0.92:pix_th=0.063",
         "-f", "null", "-"], capture_output=True, text=True)
    secs = time.perf_counter() - t0
    spans = [(float(a), float(b)) for a, b in re.findall(
        r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]
    fake = [{"start_s": a, "end_s": b, "kind": "blackdetect",
             "actionable": False} for a, b in spans]
    rows = match(fake)
    return {"seconds": round(secs, 3), "spans": len(spans),
            "found": f"{sum(1 for r in rows if r['found'])}/{len(rows)}",
            "missed": [r["label"] for r in rows if not r["found"]],
            "note": "صرف فقط: لا شبه/جزئي/داكن حي ولا تصنيف/اقتراح"}


def main():
    if not os.path.isfile(SAMPLE) or "--force" in sys.argv:
        t0 = time.perf_counter()
        generate()
        print(f"وُلّدت العينة في {time.perf_counter()-t0:.1f}ث: {SAMPLE}")
    base = _load("bench_base", "معالجة-تجميد-سواد.py")
    long_mod = _load("bench_long", "مسح-سواد-طويل.py")

    t0 = time.perf_counter()
    old = base.detect_black_freeze(SAMPLE)
    old_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    new = long_mod.scan_long_black(SAMPLE, min_short_s=0.3)
    new_s = time.perf_counter() - t0
    t0 = time.perf_counter()  # تشغيل ثانٍ دافئ لزمن المسح وحده
    new2 = long_mod.scan_long_black(SAMPLE, min_short_s=0.3)
    new2_s = time.perf_counter() - t0

    out = {
        "sample": {"path": SAMPLE, "duration_s": DUR, "size": f"{W}x{H}",
                   "fps": FPS, "bytes": os.path.getsize(SAMPLE),
                   "truth": TRUTH},
        "before_old_coarse": {
            "detect_sample_fps": old["detect_sample_fps"],
            **summarize(match(old["periods"]), old_s,
                        old["periods"], old["proposals"])},
        "after_hierarchical": {
            "sample_fps": new["sample_fps"],
            "sample_gap_s": new["sample_gap_s"],
            "guarantee_min_short_s": new["guarantee_min_short_s"],
            "stages": new["stages"],
            "warm_second_run_seconds": round(new2_s, 3),
            "warm_stages": new2["stages"],
            **summarize(match(new["periods"]), new_s,
                        new["periods"], new["proposals"])},
        "blackdetect_reference": blackdetect_bench(SAMPLE),
        "new_periods": new["periods"],
        "new_proposals": new["proposals"],
        "auto_delete": new["auto_delete"],
    }
    with open(os.path.join(HERE, "نتائج-قبل-بعد.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    for name in ("before_old_coarse", "after_hierarchical"):
        s = out[name]
        print(f"{name}: وجد {s['found']} (0.3ث: {s['short_0_3_found']}) "
              f"فات {s['missed']} خطأ حدود MAE بداية/نهاية "
              f"{s['boundary_mae_start_s']}/{s['boundary_mae_end_s']}ث "
              f"أقصى {s['boundary_max_err_s']}ث زمن {s['seconds']}ث "
              f"فترات {s['periods']} اقتراحات {s['proposals']}")
    print("blackdetect:", out["blackdetect_reference"])
    print("مراحل الجديد:", json.dumps(new["stages"], ensure_ascii=False))


if __name__ == "__main__":
    main()
