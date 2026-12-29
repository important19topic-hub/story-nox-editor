#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات تحسين-جودة.py (عامل ب): ناجح/فاشل مقصود لكل إصلاح + عينات
فيديو مولدة بالكود تُقاس بالأصل ثم بالمحسّن (قبل/بعد).
تشغيل: python3 اختبارات-تحسين-جودة.py [--no-video]
يكتب تقرير-قبل-بعد.json/.txt بجانبه والعينات في عينات/.
الكابشن في العينات ضربات بيضاء تحاكي ضربات النص (Q بلا OCR أصلًا).
"""
from __future__ import annotations

import copy
import importlib.util
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.normpath(os.path.join(HERE, "..", ".."))
SAMPLES = os.path.join(HERE, "عينات")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


imp = _load("تحسين_جودة_اختبار",
            os.path.join(STUDIO, "البرنامج-النهائي", "تحسين-جودة.py"))

PASS = FAIL = 0
RESULTS = []


def check(name, cond, detail=""):
    global PASS, FAIL
    ok = bool(cond)
    PASS, FAIL = PASS + ok, FAIL + (not ok)
    RESULTS.append({"test": name, "pass": ok, "detail": str(detail)})
    print(f"{'✓' if ok else '✗ FAIL'} {name} {detail if not ok else ''}")
    return ok


def gate(qid, checks):
    acc = [{"metric": m, "value": v, "threshold": t, "pass": bool(p)}
           for m, v, t, p in checks]
    passed = sum(a["pass"] for a in acc)
    return {"id": qid, "name": qid, "pass": passed == len(acc),
            "score": round(10 * passed / len(acc), 2),
            "acceptance": acc, "measured": {}, "proof": {}}


def failing_q1_q2():
    return [
        gate("Q1", [("width", 720, ">=720", True),
                    ("height", 1280, ">=1280", True),
                    ("fps", 30, "23..61", True),
                    ("bitrate_kbps", 900, ">=166", True),
                    ("sharpness_lap_var_median", 22.0, ">=80", False),
                    ("black_frame_ratio", 0.9, "<=0.35", False)]),
        gate("Q2", [("saturation_median", 1.8, ">=2.5", False),
                    ("edge_density", 0.003, "0.008..0.30", False),
                    ("edge_map_change", 0.0004, ">=0.002", False),
                    ("contrast_std_median", 11.0, ">=18", False)]),
    ]


def passing_q7():
    return gate("Q7", [("caption_score", 9.0, ">=6", True),
                       ("caption_present_ratio", 1.0, ">=0.5", True),
                       ("caption_spill_bottom_margin", 0.001, "لا تسرّب", True)])


# ------------------------------------------------------- فريمات صناعية
W, H = 216, 384  # مقاس عينة الأصل نفسه


def bars(img, y, n=9, x0=40, w=7, gap=7, hgt=16, val=235):
    for i in range(n):
        x = x0 + i * (w + gap)
        img[y:y + hgt, x:x + w] = val


def dark_alive_rgb(n=24):
    frames = []
    for i in range(n):
        g = np.tile(np.linspace(6, 13, H, dtype=np.float32)[:, None], (1, W))
        rgb = np.stack([g, g + 1, g + 2], axis=2)  # تشبع ~2
        # قمر شاحب يتحرك + شخصية بإضاءة حافة (داخلها داكن)
        cx, cy = 50 + i * 3, 60
        yy, xx = np.mgrid[0:H, 0:W]
        rgb[(xx - cx) ** 2 + (yy - cy) ** 2 < 18 ** 2] = (150, 155, 160)
        sway = int(4 * math.sin(i / 3))
        rgb[120:250, 78 + sway:138 + sway] = (11, 12, 14)      # جسد داكن
        rgb[120:250, 78 + sway:82 + sway] = (85, 30, 30)       # حافة حمراء
        rgb[120:124, 78 + sway:138 + sway] = (90, 95, 100)     # حافة علوية
        rgb[150 + (i % 5):153 + (i % 5), 20:196] = (24, 26, 30)  # ضباب يتحرك
        fr = rgb.astype(np.uint8)
        for c in range(3):
            bars(fr[:, :, c], 285, n=6 + (i // 6))  # كابشن يتغير
        frames.append(fr)
    return np.stack(frames)


def true_black_rgb(n=24):
    rng = np.random.default_rng(7)
    return np.clip(4 + rng.normal(0, 1, (n, H, W, 3)), 0, 255).astype(np.uint8)


def dead_graphic_rgb(n=24):
    g = np.full((H, W), 16, dtype=np.uint8)
    g[60:180, 40:176] = 42
    g[80:95, 60:156] = 150
    bars(g, 285, n=9)
    rgb = np.stack([g, g, g + 6], axis=2)
    return np.stack([rgb.copy() for _ in range(n)])


def dark_moderate_rgb(n=24):
    frames = []
    for i in range(n):
        g = np.tile(np.linspace(14, 22, H, dtype=np.float32)[:, None], (1, W))
        rgb = np.stack([g, g + 1, g + 1], axis=2)
        cx = 60 + i * 2
        yy, xx = np.mgrid[0:H, 0:W]
        rgb[(xx - cx) ** 2 + (yy - 70) ** 2 < 24 ** 2] = (58, 60, 62)
        rgb[140:240, 90 + (i % 3):140 + (i % 3)] = (34, 35, 36)
        rgb[110 + (i % 4):114 + (i % 4), 20:196] = (38, 39, 40)  # ضباب
        rgb[170:205, 155:190] = (50, 34, 34)  # نافذة خافتة
        frames.append(rgb.astype(np.uint8))
    return np.stack(frames)


def scene_gray(n=24, caption="changing", margin="clean",
               caption_frames=None):
    frames = []
    for i in range(n):
        g = np.tile(np.linspace(70, 115, H, dtype=np.float32)[:, None], (1, W))
        g[40:110, 20 + i * 4:80 + i * 4] = 150       # عنصر مشهد يتحرك
        g[150:210, 120 - i * 2:190 - i * 2] = 55
        fr = g.astype(np.uint8)
        fr[int(H * 0.95):] = 28                       # شريط هامش داكن
        show = (caption == "changing" or
                (caption_frames is not None and i in caption_frames) or
                caption == "stuck")
        if show:
            fr[280:306, 25:195] = 30  # خلفية/حد كابشن داكن
            n_bars = 9 if caption == "stuck" else 5 + (i // 6)
            bars(fr, 285, n=n_bars, x0=35 if caption == "stuck" else 40)
        if margin == "leak":                          # نص دائم متطابق
            bars(fr, int(H * 0.96), n=10, x0=30, w=5, gap=6, hgt=11)
        elif margin == "table":                       # محتوى مشهدي واسع يتحرك
            fr[int(H * 0.96):, :] = 170
            fr[int(H * 0.96):, (i * 6) % W:(i * 6) % W + 40] = 90
        frames.append(fr)
    return np.stack(frames)


# ------------------------------------------------------------- وحدات
def unit_tests():
    # 1) داكن حيّ قوي: Q1/Q2 من فشل إلى نجاح حتى بلا إعلان
    frames = dark_alive_rgb()
    dark = imp.analyze_dark(rgb_frames=frames)
    print("  داكن حيّ:", {k: dark[k] for k in
          ("verdict", "median_mean_luma", "black_frame_ratio",
           "true_black_frame_ratio", "median_contrast_std",
           "edge_density_adaptive", "scene_motion_median")})
    check("داكن حيّ يُصنف dark_alive_strong",
          dark["verdict"] == "dark_alive_strong", dark["verdict"])
    gates, _ = imp.correct_q1_q2(failing_q1_q2(), rgb_frames=frames)
    check("Q1 داكن حيّ: فشل→نجاح", gates[0]["pass"], gates[0]["acceptance"])
    check("Q2 داكن حيّ: فشل→نجاح", gates[1]["pass"], gates[1]["acceptance"])
    check("القيم الأصلية محفوظة في proof",
          len(gates[0]["proof"]["original_acceptance_replaced"]) == 2)

    # 2) سواد حقيقي: يبقى فاشلًا حتى مع إعلان dark_horror
    frames = true_black_rgb()
    dark = imp.analyze_dark(rgb_frames=frames)
    gates, _ = imp.correct_q1_q2(failing_q1_q2(), rgb_frames=frames,
                                 dark_horror=True)
    check("سواد حقيقي يُصنف true_black", dark["verdict"] == "true_black",
          dark)
    check("Q1/Q2 سواد حقيقي يبقيان فاشلين رغم الإعلان",
          not gates[0]["pass"] and not gates[1]["pass"])

    # 3) جرافيك ميت ثابت: يبقى فاشلًا حتى مع الإعلان
    frames = dead_graphic_rgb()
    dark = imp.analyze_dark(rgb_frames=frames)
    gates, _ = imp.correct_q1_q2(failing_q1_q2(), rgb_frames=frames,
                                 dark_horror=True)
    check("جرافيك ميت يُصنف dead_graphic",
          dark["verdict"] == "dead_graphic", dark["verdict"])
    check("Q2 جرافيك ميت يبقى فاشلًا رغم الإعلان", not gates[1]["pass"])

    # 4) داكن متوسط: بلا إعلان لا إنقاذ، مع إعلان يُنقذ
    frames = dark_moderate_rgb()
    dark = imp.analyze_dark(rgb_frames=frames)
    print("  داكن متوسط:", {k: dark[k] for k in
          ("verdict", "alive_strong", "alive_moderate",
           "median_p99_luma", "median_contrast_std")})
    g_no, _ = imp.correct_q1_q2(failing_q1_q2(), rgb_frames=frames)
    g_yes, _ = imp.correct_q1_q2(failing_q1_q2(), rgb_frames=frames,
                                 dark_horror=True)
    check("داكن متوسط بلا إعلان: لا إنقاذ Q2", not g_no[1]["pass"])
    check("داكن متوسط مع إعلان: Q1/Q2 ينجحان",
          g_yes[0]["pass"] and g_yes[1]["pass"],
          [g["acceptance"] for g in g_yes])

    # 5) تسرّب دائم: Q7 ناجح أصلًا (متقطع فقط) → فاشل بعد الكشف
    frames = scene_gray(margin="leak")
    leak = imp.detect_permanent_caption_leak(frames, fps=4)
    print("  تسرّب دائم:", {k: leak[k] for k in
          ("margin_text_present_ratio", "margin_text_dice_median",
           "margin_text_stable_ratio", "scene_diff_outside_margin", "leak")})
    q7, _, _ = imp.correct_q7(passing_q7(), frames, fps=4)
    check("تسرّب دائم يُكشف", leak["permanent_margin_leak"])
    check("Q7 تسرّب دائم: نجاح→فشل", not q7["pass"])

    # 6) محتوى هامش مشهدي متحرك: لا إنذار كاذب
    frames = scene_gray(margin="table")
    leak = imp.detect_permanent_caption_leak(frames, fps=4)
    q7, _, _ = imp.correct_q7(passing_q7(), frames, fps=4)
    check("محتوى هامش مشهدي لا يُعدّ تسرّبًا", not leak["leak"], leak)
    check("Q7 محتوى هامش يبقى ناجحًا", q7["pass"], q7["acceptance"])

    # 7) كل شيء ثابت + نص هامش: غامض suspect بلا إفشال (حد موثق)
    frames = scene_gray(margin="leak")
    frames[:] = frames[0]
    leak = imp.detect_permanent_caption_leak(frames, fps=4)
    check("ثابت كليًا: suspect لا leak",
          leak["suspect_static_margin_text"] and not leak["leak"], leak)

    # 8) كابشن عالق داخل منطقته >=8ث والمشهد يتغير → فشل؛
    #    وبإعلان static يمر
    frames = scene_gray(caption="stuck")
    leak = imp.detect_permanent_caption_leak(frames, fps=2)  # 12 ثانية
    q7, _, _ = imp.correct_q7(passing_q7(), frames, fps=2)
    q7s, _, _ = imp.correct_q7(passing_q7(), frames, fps=2,
                               declared_static_caption=True)
    check("كابشن عالق بالمنطقة يُكشف", leak["stuck_caption_in_zone"], leak)
    check("Q7 كابشن عالق يفشل، وبإعلان static ينجح",
          not q7["pass"] and q7s["pass"])

    # 9) متفرق معلن: حضور 0.25 ينجح؛ بلا إعلان يفشل
    sparse_gate = gate("Q7", [("caption_score", 2.0, ">=6", False),
                              ("caption_present_ratio", 0.25, ">=0.5", False),
                              ("caption_spill_bottom_margin", 0.001,
                               "لا تسرّب", True)])
    frames = scene_gray(caption="none", caption_frames=set(range(6)))
    q7, _, pres = imp.correct_q7(
        sparse_gate, frames, fps=4, caption_mode="sparse",
        expected_caption_present_ratio=0.25)
    print("  متفرق:", pres)
    check("Q7 متفرق معلن 0.25: فشل→نجاح", q7["pass"], q7["acceptance"])
    q7n, _, _ = imp.correct_q7(sparse_gate, frames, fps=4)
    check("Q7 متفرق بلا إعلان يبقى فاشلًا", not q7n["pass"])

    # 10) متفرق معلن لكن بلا كابشن أصلًا / أقل من المعلن بكثير → فشل
    frames0 = scene_gray(caption="none", caption_frames=set())
    q7z, _, _ = imp.correct_q7(sparse_gate, frames0, fps=4,
                               caption_mode="sparse",
                               expected_caption_present_ratio=0.25)
    check("متفرق معلن بلا أي كابشن يفشل", not q7z["pass"])
    q7e, _, _ = imp.correct_q7(
        sparse_gate, scene_gray(caption="none",
                                caption_frames=set(range(6))),
        fps=4, caption_mode="sparse", expected_caption_present_ratio=0.8)
    check("حضور 0.25 مقابل متوقع معلن 0.8 يفشل", not q7e["pass"])

    # 11) فترات معلنة: تغطية صحيحة تنجح، فترة خاطئة تفشل
    frames = scene_gray(caption="none", caption_frames=set(range(6)))
    q7i, _, _ = imp.correct_q7(sparse_gate, frames, fps=2,
                               caption_mode="sparse",
                               caption_intervals=[(0.0, 2.9)])
    q7w, _, _ = imp.correct_q7(sparse_gate, frames, fps=2,
                               caption_mode="sparse",
                               caption_intervals=[(9.0, 11.9)])
    check("فترات معلنة مطابقة تنجح وخاطئة تفشل",
          q7i["pass"] and not q7w["pass"],
          (q7i["acceptance"], q7w["acceptance"]))

    # 12) إعلان متفرق لا يعفي من تسرّب دائم
    frames = scene_gray(caption="none", caption_frames=set(range(6)),
                       margin="leak")
    q7l, _, _ = imp.correct_q7(sparse_gate, frames, fps=4,
                               caption_mode="sparse",
                               expected_caption_present_ratio=0.25)
    check("متفرق معلن + تسرّب دائم يفشل", not q7l["pass"])

    # 13) correct_report لا يمسّ التقرير الأصلي
    report = {"file": "x.mp4", "duration": 6, "width": 720, "height": 1280,
              "gates": failing_q1_q2() + [passing_q7()],
              "passed": ["Q7"], "failed": ["Q1", "Q2"],
              "overall_pass": False, "rubric_overall": 5.0}
    snapshot = copy.deepcopy(report)
    out = imp.correct_report(report, rgb_frames=dark_alive_rgb(), fps=4)
    check("correct_report لا يعدّل المدخل", report == snapshot)
    check("correct_report يعيد حساب passed/failed",
          out["passed"] == ["Q1", "Q2", "Q7"] and out["overall_pass"],
          out["passed"])


# ---------------------------------------------------------- عينات فيديو
VW, VH, VFPS, VSEC = 720, 1280, 24, 5


def draw_bars(d, y, n, x0=130, w=22, gap=20, hgt=52, fill=(240, 240, 240)):
    for i in range(n):
        x = x0 + i * (w + gap)
        d.rectangle([x - 4, y - 4, x + w + 4, y + hgt + 4], fill=(12, 12, 12))
        d.rectangle([x, y, x + w, y + hgt], fill=fill)


def make_frame(kind, i):
    t = i / VFPS
    if kind == "dark_alive":
        base = np.tile(np.linspace(7, 13, VH)[:, None], (1, VW))
        img = np.stack([base, base + 1, base + 2], axis=2).astype(np.uint8)
        im = Image.fromarray(img)
        d = ImageDraw.Draw(im)
        cx = 150 + int(90 * t)
        d.ellipse([cx - 40, 145, cx + 40, 225], fill=(105, 108, 112))
        sway = int(10 * math.sin(t * 2))
        d.rectangle([250 + sway, 400, 470 + sway, 900], fill=(11, 12, 14))
        d.ellipse([300 + sway, 300, 420 + sway, 430], fill=(12, 13, 15))
        d.rectangle([250 + sway, 400, 258 + sway, 900], fill=(70, 26, 26))
        d.rectangle([250 + sway, 400, 470 + sway, 408], fill=(70, 74, 78))
        fy = 520 + int(60 * math.sin(t * 1.3))
        d.rectangle([40, fy, 680, fy + 22], fill=(22, 24, 27))
        draw_bars(d, 950, 4 + int(t) % 3, w=18, gap=16, hgt=44,
                  fill=(215, 215, 215))
        return im
    if kind == "true_black":
        rng = np.random.default_rng(i)
        return Image.fromarray(
            np.clip(4 + rng.normal(0, 1, (VH, VW, 3)), 0, 255).astype(np.uint8))
    if kind == "dead_graphic":
        im = Image.new("RGB", (VW, VH), (16, 16, 22))
        d = ImageDraw.Draw(im)
        d.rectangle([120, 200, 600, 620], fill=(42, 42, 50))
        d.rectangle([180, 280, 540, 330], fill=(150, 40, 40))
        draw_bars(d, 950, 9)
        return im
    # مشاهد مضيئة متحركة لبقية العينات
    base = np.tile(np.linspace(70, 115, VH)[:, None], (1, VW))
    img = np.stack([base, base + 4, base + 9], axis=2).astype(np.uint8)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.rectangle([60 + int(70 * t), 140, 280 + int(70 * t), 380],
                fill=(155, 150, 140))
    d.rectangle([430 - int(35 * t), 500, 660 - int(35 * t), 700],
                fill=(55, 58, 66))
    for r in range(6):
        for c in range(8):
            v = 60 + ((r * 8 + c) * 37) % 90
            x = 30 + c * 84 + int(6 * math.sin(t + r))
            d.rectangle([x, 60 + r * 62, x + 46, 60 + r * 62 + 34],
                        fill=(v, v + 5, v + 12))
    d.rectangle([0, int(VH * 0.95), VW, VH], fill=(28, 28, 30))
    if kind == "permanent_leak":
        draw_bars(d, 950, 6 + int(t) % 4)
        draw_bars(d, int(VH * 0.963), 10, x0=100, w=16, gap=18, hgt=34)
    elif kind == "sparse_caption":
        if t < 1.25:
            draw_bars(d, 950, 9)
    elif kind == "margin_table":
        draw_bars(d, 950, 6 + int(t) % 4)
        d.rectangle([0, int(VH * 0.96), VW, VH], fill=(175, 168, 155))
        x = int((t * 140) % VW)
        d.rectangle([x, int(VH * 0.96), x + 130, VH], fill=(95, 90, 82))
    return im


def make_audio(path):
    rate, n = 22050, 22050 * VSEC
    t = np.arange(n) / rate
    env = 0.25 + 0.75 * ((t % 1.0) < 0.62).astype(float)
    env = np.convolve(env, np.ones(400) / 400, mode="same")
    sig = 0.30 * env * np.sin(2 * np.pi * (170 + 40 * np.sin(2 * np.pi * t)) * t)
    pcm = (sig * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def make_video(kind, out):
    wav = os.path.join(SAMPLES, "_صوت.wav")
    make_audio(wav)
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{VW}x{VH}", "-r", str(VFPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "veryfast",
           "-b:v", "1500k", "-maxrate", "1800k", "-bufsize", "3600k",
           "-pix_fmt", "yuv420p", "-c:a", "aac",
           "-shortest", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(VFPS * VSEC):
        p.stdin.write(np.asarray(make_frame(kind, i)).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg فشل: {kind}")


def video_tests():
    os.makedirs(SAMPLES, exist_ok=True)
    cases = [
        # (نوع, ملف, خيارات قياس, توقعات {بوابة:(قبل,بعد)})
        ("dark_alive", "رعب-داكن-حي.mp4", {}, {"Q1": (False, True),
                                               "Q2": (False, True)}),
        ("true_black", "سواد-حقيقي.mp4", {"expect_caption": False},
         {"Q1": (False, False), "Q2": (False, False)}),
        ("dead_graphic", "جرافيك-ميت.mp4", {"dark_horror": True},
         {"Q2": (False, False)}),
        ("permanent_leak", "تسرّب-كابشن-دائم.mp4", {},
         {"Q7": (True, False)}),
        ("sparse_caption", "كابشن-متفرق.mp4",
         {"caption_mode": "sparse", "expected_caption_present_ratio": 0.25},
         {"Q7": (False, True)}),
        ("margin_table", "محتوى-هامش-مشهدي.mp4", {}, {"Q7": (True, True)}),
    ]
    report = {}
    for kind, fn, opts, expect in cases:
        path = os.path.join(SAMPLES, fn)
        make_video(kind, path)
        rep = imp.measure_quality_improved(path, **opts)
        before, after = rep["improvements"]["before"], rep["improvements"]["after"]
        report[fn] = {"options": {k: str(v) for k, v in opts.items()},
                      "before": before, "after": after,
                      "dark_verdict": rep["improvements"]["dark_analysis"]["verdict"],
                      "leak": rep["improvements"]["permanent_caption_leak"],
                      "presence": rep["improvements"]["caption_presence"]}
        print(f"  {fn}: " + " ".join(
            f"{q} {'✓' if before[q]['pass'] else '✗'}{before[q]['score']}"
            f"→{'✓' if after[q]['pass'] else '✗'}{after[q]['score']}"
            for q in ("Q1", "Q2", "Q7")))
        for q, (b, a) in expect.items():
            check(f"عينة {fn} {q} قبل={b} بعد={a}",
                  before[q]["pass"] == b and after[q]["pass"] == a,
                  (before[q], after[q]))
    # المتفرق نفسه بلا إعلان يبقى فاشلًا على الفيديو الحقيقي
    rep = imp.measure_quality_improved(
        os.path.join(SAMPLES, "كابشن-متفرق.mp4"))
    check("عينة متفرق بلا إعلان Q7 يبقى فاشلًا",
          not rep["improvements"]["after"]["Q7"]["pass"])
    return report


def main():
    unit_tests()
    report = {}
    if "--no-video" not in sys.argv:
        report = video_tests()
    out = {"unit_and_video": RESULTS, "samples_before_after": report,
           "passed": PASS, "failed": FAIL}
    with open(os.path.join(HERE, "تقرير-قبل-بعد.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    lines = [f"تحسين جودة Q1/Q2/Q7 — اختبارات: {PASS} ناجح، {FAIL} فاشل", ""]
    for fn, r in report.items():
        lines.append(fn + ": " + " ".join(
            f"{q} {'ناجح' if r['before'][q]['pass'] else 'فاشل'}"
            f"({r['before'][q]['score']})→"
            f"{'ناجح' if r['after'][q]['pass'] else 'فاشل'}"
            f"({r['after'][q]['score']})" for q in ("Q1", "Q2", "Q7"))
            + f" | داكن={r['dark_verdict']}")
    with open(os.path.join(HERE, "تقرير-قبل-بعد.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nالمجموع: {PASS} ناجح، {FAIL} فاشل")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
