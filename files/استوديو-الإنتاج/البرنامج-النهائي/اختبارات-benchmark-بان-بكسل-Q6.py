#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark بند Q6 «بان من البكسل» على مولّد موسوم.

تتحقق أن العتبات معلنة قبل التشغيل وحد البان 12%/ث هو قيمة
Q6Config القائمة نفسها، وأن مقدّر الإزاحة دقيق على إزاحات
معلومة ونافذة القطع غير قابلة للقياس، وأن الـbenchmark يفرّق
البان الملتزم من السريع (أفقي/قطري/عمودي/مع زوم/CRF32) بلا حجب
بان كاذب على زوم صافٍ أو ثبات أو قطع، وأن خطة بان معلنة كاذبة
تُكشف، وأن CLI يحجب البان السريع و--zoom-only يبقي السلوك
القديم، وأن check_video_zoom بقي حكمه زومًا فقط توافقًا مع
القانوني مع حقول بان مرفقة (ربط التصدير عند المنسق).
التشغيل: python3 اختبارات-benchmark-بان-بكسل-Q6.py"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bench = load("q6_pan_benchmark", "benchmark-بان-بكسل-Q6.py")
q6px = bench.q6px

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


# ------------------------------------------------ عتبات معلنة قبل التشغيل
plan_src = open(os.path.join(HERE, "أساس-R", "زوم-وكاميرا-Q6.py"),
                encoding="utf-8").read()
m = re.search(r"max_pan_rate_pct_per_sec=([0-9.]+)", plan_src)
check("حد البان نفس قيمة Q6Config القائمة لا عتبة جديدة",
      m is not None and float(m.group(1)) == bench.PAN_LIMIT_PCT_S
      == q6px.DEFAULT_MAX_PAN_RATE_PCT_S == 12.0,
      m.group(0) if m else "غير موجود")
check("THRESHOLDS معلنة قبل التشغيل وapplied=False",
      bench.THRESHOLDS["declared_before_run"] is True
      and bench.THRESHOLDS["applied"] is False)


# ------------------------------------------------ مقدّر إزاحة معلومة
def texture(seed, size=1000):
    rng = np.random.default_rng(seed)
    img = Image.new("L", (size, size), 40)
    d = ImageDraw.Draw(img)
    for i in range(500):
        x, y = rng.integers(0, size - 20, 2)
        w, h = rng.integers(8, 90, 2)
        (d.rectangle if i % 3 else d.ellipse)(
            [x, y, x + w, y + h], fill=int(rng.integers(60, 255)))
    return np.array(img)


src, src2 = texture(11), texture(99)


def crop(img, x, y, w=320, h=180):
    return np.array(Image.fromarray(img[y:y + h, x:x + w]), dtype=float)


base = crop(src, 340, 410)
for dxs, dys in ((10, 0), (-20, 5), (0, -30), (24, 18)):
    est = q6px.estimate_pan_shift(base, crop(src, 340 + dxs, 410 + dys))
    true_pct = float(np.hypot(dxs / 320, dys / 180) * 100)
    check(f"إزاحة معلومة ({dxs},{dys}) مقاسة بدقة واصطلاح إشارة موثق",
          abs(est["dx_px"] - dxs) <= bench.SHIFT_TOL_PX
          and abs(est["dy_px"] - dys) <= bench.SHIFT_TOL_PX
          and abs(est["pan_pct_frame"] - true_pct) <= 0.6
          and est["confidence"] >= q6px.DEFAULT_MIN_PAN_CONFIDENCE
          and est["peak"] >= q6px.DEFAULT_MIN_PAN_PEAK,
          str(est))
blank = q6px.estimate_pan_shift(np.full((180, 320), 128.0),
                                np.full((180, 320), 128.0))
check("فريم فارغ بان ثقة وقمة صفر", blank["confidence"] == 0.0
      and blank["peak"] == 0.0, str(blank))
cut = q6px.estimate_pan_shift(base, crop(src2, 340, 410))
check("نافذة قطع مشهد غير قابلة لقياس البان لا بان كاذب",
      cut["confidence"] < q6px.DEFAULT_MIN_PAN_CONFIDENCE
      or cut["peak"] < q6px.DEFAULT_MIN_PAN_PEAK, str(cut))


# ------------------------------------------------ الـbenchmark الموسوم
res = bench.run_benchmark()
print("SCORES:", json.dumps(res["scores"], ensure_ascii=False))
by_name = {c["case"]: c for c in res["cases"]}
check("benchmark كامل ok وapplied=False",
      res["ok"] and res["applied"] is False
      and res["scores"]["cases_ok"] == res["scores"]["cases"] == 12,
      json.dumps(res["scores"], ensure_ascii=False))
check("معدل بان ضمن التسامح المعلن في كل حالات البان",
      res["scores"]["pan_rate_within_tol"]
      == res["scores"]["pan_rate_cases"] == 7,
      json.dumps(res["scores"], ensure_ascii=False))
for name, verdict in (("pan-4", "pass"), ("pan-8", "pass"),
                      ("pan-16", "blocked"), ("pan-24-crf32", "blocked"),
                      ("pan-diagonal-15", "blocked"),
                      ("pan-vertical-18", "blocked"),
                      ("pan16-plus-zoom-slow", "blocked"),
                      ("zoom-slow-only", "pass"), ("static", "pass"),
                      ("cuts-over-static", "pass"),
                      ("blank", "unverifiable")):
    c = by_name[name]
    check(f"حالة {name}: حكم {verdict} بمعدل بان مقاس "
          f"{c['peak_pan_rate_pct_s']}%/ث",
          c["verdict"] == verdict and c["ok"], str(c))
check("زوم سريع صافٍ يُحجب بالزوم لا ببان كاذب",
      by_name["zoom-fast-only"]["zoom_verdict"] == "blocked"
      and by_name["zoom-fast-only"]["pan_verdict"] == "pass"
      and by_name["zoom-fast-only"]["peak_pan_rate_pct_s"]
      <= bench.ZOOM_ONLY_PAN_MAX, str(by_name["zoom-fast-only"]))
check("نوافذ القطع مستبعدة من قياس البان لا مقروءة بانًا",
      by_name["cuts-over-static"]["checks"]["cut_windows_excluded"]
      and by_name["cuts-over-static"]["peak_pan_rate_pct_s"]
      <= bench.STATIC_PAN_MAX, str(by_name["cuts-over-static"]))
d = res["declared_case"]
check("خطة بان بطيئة معلنة ومنفذة 16%/ث: declared_lie مكشوفة",
      d["ok"] and d["declared_plan_ok"] and d["declared_lie"]
      and d["pixel_pan_verdict"] == "blocked", str(d))

# ------------------------------------------------ CLI وبوابة وتوافق قانوني
workdir = res["workdir"]
try:
    cli = [sys.executable, os.path.join(HERE, "فحص-زوم-بكسل-Q6.py")]
    fast = os.path.join(workdir, "pan-16.mp4")
    slow = os.path.join(workdir, "pan-4.mp4")
    r_fast = subprocess.run(cli + [fast], capture_output=True, text=True)
    r_zoom_only = subprocess.run(cli + [fast, "--zoom-only"],
                                 capture_output=True, text=True)
    r_slow = subprocess.run(cli + [slow], capture_output=True, text=True)
    check("CLI بان سريع خروج 2 و--zoom-only خروج 0 وبان بطيء خروج 0",
          r_fast.returncode == 2 and "blocked" in r_fast.stdout
          and "بان" in r_fast.stdout
          and r_zoom_only.returncode == 0
          and r_slow.returncode == 0,
          f"fast={r_fast.returncode} zoom_only={r_zoom_only.returncode} "
          f"slow={r_slow.returncode}")
    try:
        q6px.assert_video_camera(fast)
        check("assert_video_camera يرفع عند بان سريع", False)
    except q6px.Q6PixelRejected as e:
        check("assert_video_camera يرفع عند بان سريع",
              e.report["pan_verdict"] == "blocked"
              and e.report["peak_pan_rate_pct_s"] > 12.0)
    check("assert_video_camera يمر ببان ملتزم",
          q6px.assert_video_camera(slow)["verdict"] == "pass")
    zoom_only = q6px.check_video_zoom(fast)
    check("توافق قانوني: check_video_zoom حكمه زوم فقط وحقول البان "
          "مرفقة مقاسة (ربط التصدير عند المنسق)",
          zoom_only["verdict"] == "pass"
          and zoom_only["peak_pan_rate_pct_s"] > 12.0
          and zoom_only["pan_usable_samples"] > 0,
          f"verdict={zoom_only['verdict']} "
          f"pan={zoom_only['peak_pan_rate_pct_s']}")
finally:
    shutil.rmtree(workdir, ignore_errors=True)

print(f"\n{passed}/{passed + failed} ناجح")
sys.exit(0 if failed == 0 else 1)
