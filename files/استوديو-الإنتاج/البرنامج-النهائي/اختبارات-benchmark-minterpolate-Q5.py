#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark Q5 minterpolate بفريمات محتجزة + إصلاح ذيل opt-in.

تتحقق: عتبات معلنة قبل التشغيل، سلسلة الإنتاج من conform_filter
نفسه بعدد فريمات دقيق (الخام وحده يفقد 3)، كسب PSNR/SSIM على
المحتجزة، ساكن بلا تدهور، الافتراضي fps كما هو، غياب عدد الفريمات
المتوقع خطأ صريح، وapplied=False بلا فرض افتراضي.
التشغيل: python3 اختبارات-benchmark-minterpolate-Q5.py"""
import importlib.util
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PASS = FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        print(f"FAIL {name} {detail}")


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bench = load("q5_mint_bench", "benchmark-minterpolate-Q5.py")
link = load("q5_link_tests", "ربط-انتقالات-Q5.py")

# --- وحدات قياس ---
a = bench.scene_frame("translate", 3)
check("مشهد حتمي متطابق", np.array_equal(a, bench.scene_frame("translate", 3)))
check("PSNR متطابق=99", bench.psnr(a, a) == 99.0)
check("SSIM متطابق=1", abs(bench.ssim_global(a, a) - 1.0) < 1e-9)
check("PSNR مختلف أقل", bench.psnr(a, bench.scene_frame("translate", 4)) < 40)
try:
    bench.scene_frame("nope", 0)
    check("مشهد مجهول خطأ صريح", False)
except ValueError:
    check("مشهد مجهول خطأ صريح", True)

# --- سلسلة الإنتاج والافتراضي ---
entry = bench.production_entry()
default_f = link.conform_filter(entry)
check("الافتراضي fps filter بلا minterpolate",
      default_f == "fps=24:round=near", default_f)
prod_f = link.conform_filter(entry, True)
check("opt-in: tpad قبل minterpolate وtrim للمتوقع",
      prod_f.startswith("tpad=stop_mode=clone")
      and "minterpolate=fps=24:mi_mode=mci" in prod_f
      and "trim=end_frame=26" in prod_f, prod_f)
seg_f = link.conform_filter(entry, True, segment_duration_s=0.5)
check("مدة مقطع تحسم الفريمات (0.5ث@24=12)",
      "trim=end_frame=12" in seg_f, seg_f)
for bad in (0, -1, float("nan"), True, "0.5"):
    try:
        link.conform_filter(entry, True, segment_duration_s=bad)
        check(f"مدة مقطع فاسدة {bad!r} مرفوضة", False)
    except ValueError:
        check(f"مدة مقطع فاسدة {bad!r} مرفوضة", True)
no_frames = dict(entry)
del no_frames["output_frames"]
try:
    link.conform_filter(no_frames, True)
    check("minterpolate بلا output_frames محجوب", False)
except ValueError as e:
    check("minterpolate بلا output_frames محجوب", "محجوب" in str(e))
check("بلا opt-in لا يلزم output_frames",
      link.conform_filter(no_frames) == "fps=24:round=near")
down = dict(entry, source_fps=30.0)
check("خفض معدل لا يستخدم minterpolate حتى opt-in",
      "minterpolate" not in link.conform_filter(down, True))

# --- benchmark كامل ---
rep = bench.run_benchmark()
print("Q5-MINT-BENCH:", json.dumps(rep["summary"], ensure_ascii=False))
check("benchmark ناجح بعتباته المعلنة", rep["passed"], str(rep["checks"]))
check("كل الفحوص الستة ناجحة",
      len(rep["checks"]) == 6 and all(rep["checks"].values()))
check("7 مشاهد (6 حركة + ساكن)", len(rep["scenes"]) == 7)
check("applied=False وpending اعتماد",
      rep["applied"] is False
      and "pending_human_approval" in rep["recommendation"])
check("بيانات مولّدة موسومة", rep["data_kind"] == "synthetic_labeled")
s = rep["summary"]
check("كسب وسيط حركة >=5dB مقاس",
      s["median_motion_psnr_gain_db"] >= 5.0, str(s))
check("أدنى كسب حركة >=3dB مقاس",
      s["min_motion_psnr_gain_db"] >= 3.0, str(s))
check("سلسلة إنتاج فريمات دقيقة كل المشاهد",
      s["production_frame_delta_all"] == [0] * 7, str(s))
check("minterpolate خام يفقد 3 فريمات ذيل (عيب موثق)",
      s["raw_minterpolate_frame_delta_all"] == [-3] * 7, str(s))
check("ساكن PSNR>=40 بلا تدهور",
      s["static_psnr"] >= 40.0 and s["static_gain_vs_dup_db"] >= -1.0)
check("كلفة CPU وسيطة <=20x ومقاسة >1x",
      1.0 < s["median_cpu_ratio_vs_dup"] <= 20.0, str(s))
for row in rep["scenes"]:
    m = row["methods"]
    check(f"{row['scene']}: إنتاج 26 فريمًا",
          m["minterpolate_production"]["frames_out"] == 26)
    if row["motion"]:
        check(f"{row['scene']}: كسب PSNR>=3 وSSIM>0",
              row["psnr_gain_vs_dup_db"] >= 3.0
              and row["ssim_gain_vs_dup"] > 0,
              f"{row['psnr_gain_vs_dup_db']} {row['ssim_gain_vs_dup']}")
check("حدود صادقة معلنة (P1/هاتف/كلفة/نسبة)",
      len(rep["limits"]) == 4 and any("P1" in x for x in rep["limits"]))

print(f"المجموع: {PASS} ناجح، {FAIL} فاشل")
sys.exit(1 if FAIL else 0)
