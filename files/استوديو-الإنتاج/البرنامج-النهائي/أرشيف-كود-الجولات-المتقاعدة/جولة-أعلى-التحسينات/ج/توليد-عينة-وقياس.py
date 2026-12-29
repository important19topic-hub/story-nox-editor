#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة وقياس قبل/بعد لوحدة تحسين-موشن-وكاش:
- طبقات parallax مرسومة محليًا (باب داكن) بستايل كاميرا وثائقية واحد.
- سلاسة: نفس الكي فريم خطيًا (قبل) مقابل ease-in-out (بعد) + رندران.
- كاش: بلا كاش مقابل بارد مقابل دافئ على نفس العينة والمعاملات.
النواتج بجانب هذا الملف: عينة/ + قياسات.json + تقرير-القياس.txt"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.abspath(os.path.join(HERE, "..", "..", "البرنامج-النهائي"))
OUT = os.path.join(HERE, "عينة")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


M = load("motion_cache_sample", os.path.join(FINAL, "تحسين-موشن-وكاش.py"))
W, H = 720, 1280


def draw_layers():
    from PIL import Image, ImageDraw, ImageFilter
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(7)
    # خلفية: جدار داكن متدرج + باب مغلق وشق ضوء
    bg = Image.new("RGB", (W, H), (18, 14, 12))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        v = int(74 - 34 * y / H)
        d.line([(0, y), (W, y)], fill=(v, int(v * 0.8), int(v * 0.6)))
    d.rectangle([230, 240, 490, 1080], fill=(122, 88, 56), outline=(170, 128, 80), width=6)
    for x in (285, 360, 435):
        d.line([(x, 250), (x, 1070)], fill=(88, 62, 38), width=4)
    d.rectangle([484, 240, 494, 1080], fill=(255, 190, 90))     # شق ضوء
    d.ellipse([448, 640, 472, 664], fill=(150, 120, 70))       # مقبض
    bg = bg.filter(ImageFilter.GaussianBlur(1.2))
    bg.save(os.path.join(OUT, "طبقة-خلفية.png"))
    # وسطى شفافة: إطار باب أقرب (عمودان وعتبة)
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(mid)
    d.rectangle([120, 120, 185, H], fill=(58, 40, 26, 255))
    d.rectangle([535, 120, 600, H], fill=(58, 40, 26, 255))
    d.rectangle([120, 120, 600, 190], fill=(66, 46, 30, 255))
    d.rectangle([185, 120, 192, H], fill=(70, 50, 30, 160))
    d.rectangle([528, 120, 535, H], fill=(70, 50, 30, 160))
    mid.save(os.path.join(OUT, "طبقة-وسطى.png"))
    # أمامية شفافة: ظلال حواف وغبار (أقرب طبقة)
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    d.rectangle([0, 0, 55, H], fill=(10, 8, 6, 200))
    d.rectangle([W - 55, 0, W, H], fill=(10, 8, 6, 200))
    d.rectangle([0, H - 90, W, H], fill=(10, 8, 6, 180))
    for _ in range(160):
        x, y = rng.uniform(60, W - 60), rng.uniform(80, H - 120)
        r = rng.uniform(1, 3)
        d.ellipse([x, y, x + r, y + r], fill=(220, 200, 160, rng.randint(25, 90)))
    fg.save(os.path.join(OUT, "طبقة-أمامية.png"))
    # نسخة ثانية للانتقال: الباب مفتوح أكثر وضوء أقوى
    bg2 = bg.copy()
    d = ImageDraw.Draw(bg2)
    d.polygon([(490, 240), (560, 300), (560, 1020), (490, 1080)],
              fill=(255, 205, 120))
    d.rectangle([486, 240, 496, 1080], fill=(255, 230, 170))
    bg2.save(os.path.join(OUT, "طبقة-خلفية-مفتوح.png"))
    return [os.path.join(OUT, n) for n in
            ("طبقة-خلفية.png", "طبقة-وسطى.png", "طبقة-أمامية.png",
             "طبقة-خلفية-مفتوح.png")]


def main():
    bg, mid, fg, bg2 = draw_layers()
    dur, fps = 3.0, 24
    kfs = M.documentary_preset(dur, push=0.10, drift_x=48, drift_y=-16,
                               fade_in=0.4)
    kfs_linear = [dict(k, ease="linear") for k in kfs]
    results = {"keyframes": kfs,
               "smoothness_before_linear": M.smoothness(kfs_linear, fps),
               "smoothness_after_eased": M.smoothness(kfs, fps),
               "graph": M.graph_series(kfs, fps)}

    # رندرا قبل/بعد على نفس الخلفية والمقاس
    results["render_before"] = M.render_motion(
        bg, os.path.join(OUT, "قبل-خطي.mp4"), kfs_linear,
        width=540, height=960, fps=fps)
    results["render_after"] = M.render_motion(
        bg, os.path.join(OUT, "بعد-easing.mp4"), kfs,
        width=540, height=960, fps=fps)

    # parallax ثلاث طبقات بالستايل نفسه
    results["parallax"] = M.render_parallax(
        [{"src": bg, "depth": 0.15}, {"src": mid, "depth": 0.55},
         {"src": fg, "depth": 1.0}],
        os.path.join(OUT, "عينة-parallax.mp4"), kfs,
        width=540, height=960, fps=fps)

    # انتقال مرتبط بالحركة: باب مغلق -> مفتوح
    results["transition"] = M.render_motion_transition(
        bg, bg2, os.path.join(OUT, "عينة-انتقال-حركي.mp4"),
        width=540, height=960, fps=fps, clip_dur=2.0, trans_dur=0.8)

    # كاش: بلا كاش (مرتان، وسيط) مقابل بارد مقابل دافئ (ثلاث مرات، وسيط)
    bench_kfs = M.documentary_preset(dur, push=0.10, drift_x=48, drift_y=-16)
    no_cache = []
    for i in range(2):
        t0 = time.perf_counter()
        M.render_motion(bg, os.path.join(OUT, f"قياس-بلا-كاش-{i}.mp4"),
                        bench_kfs, width=540, height=960, fps=fps)
        no_cache.append(time.perf_counter() - t0)
    cache = M.SegmentCache(os.path.join(OUT, "كاش-مقاطع"))
    cold = M.render_cached_motion(cache, bg, os.path.join(OUT, "قياس-كاش.mp4"),
                                  bench_kfs, 540, 960, fps)
    warm_times = []
    for _ in range(3):
        w = M.render_cached_motion(cache, bg, os.path.join(OUT, "قياس-كاش.mp4"),
                                   bench_kfs, 540, 960, fps)
        assert w["hit"], "إعادة الرندر الدافئة لم تصب الكاش"
        warm_times.append(w["seconds"])
    results["cache_benchmark"] = {
        "no_cache_s_runs": [round(t, 3) for t in no_cache],
        "no_cache_s_median": round(statistics.median(no_cache), 3),
        "cold_s": cold["seconds"], "cold_hit": cold["hit"],
        "warm_s_runs": warm_times,
        "warm_s_median": round(statistics.median(warm_times), 4),
        "speedup_warm_vs_no_cache": round(
            statistics.median(no_cache) / max(statistics.median(warm_times), 1e-4), 1),
        "cache_stats": cache.stats(),
    }

    # كونتاكت من parallax + انتقال
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-i", os.path.join(OUT, "عينة-parallax.mp4"),
         "-vf", "select='eq(n\\,12)+eq(n\\,36)+eq(n\\,60)',scale=180:320,tile=3x1", "-frames:v", "1",
         os.path.join(OUT, "كونتاكت-parallax.jpg")], check=True)

    with open(os.path.join(HERE, "قياسات.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)

    sb = results["smoothness_before_linear"]["props"]
    sa = results["smoothness_after_eased"]["props"]
    cb = results["cache_benchmark"]
    lines = [
        "تقرير قياس موشن وكاش — ستايل واحد: كاميرا وثائقية بطيئة 2.5D parallax",
        f"العينة: {dur}ث، 540×960، {fps}fps، دفع 10% وانجراف 48px أفقيًا",
        "",
        "سلاسة قبل (خطي) / بعد (ease-in-out) — خاصية x:",
        f"  قفزة سرعة عند الوصلات: {sb['x']['velocity_jump_at_joins']} -> "
        f"{sa['x']['velocity_jump_at_joins']} px/s",
        f"  RMS jerk: {sb['x']['rms_jerk']} -> {sa['x']['rms_jerk']} px/s³",
        f"  أقصى تسارع: {sb['x']['max_abs_accel']} -> {sa['x']['max_abs_accel']} px/s²",
        "سلاسة scale:",
        f"  قفزة سرعة: {sb['scale']['velocity_jump_at_joins']} -> "
        f"{sa['scale']['velocity_jump_at_joins']} /s",
        f"  RMS jerk: {sb['scale']['rms_jerk']} -> {sa['scale']['rms_jerk']}",
        "",
        "كاش على نفس العينة والمعاملات:",
        f"  بلا كاش (وسيط مرتين): {cb['no_cache_s_median']}ث",
        f"  كاش بارد (أول مرة): {cb['cold_s']}ث",
        f"  كاش دافئ (وسيط 3): {cb['warm_s_median']}ث",
        f"  تسريع الدافئ مقابل بلا كاش: ×{cb['speedup_warm_vs_no_cache']}",
        "",
        "انتقال مرتبط بالحركة:",
        f"  قفزة موضع عند الذوبان: "
        f"{results['transition']['continuity']['matched_position_jump_px']}px "
        f"مقابل قطع صلب "
        f"{results['transition']['continuity']['hard_cut_position_jump_px']}px",
        f"  مدة الناتج: {results['transition']['duration']}ث",
    ]
    with open(os.path.join(HERE, "تقرير-القياس.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
