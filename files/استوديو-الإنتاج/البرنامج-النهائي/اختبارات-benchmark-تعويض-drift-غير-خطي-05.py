#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark بند 05 «drift غير خطي» وحارس اللاخطية.

تتحقق أن العتبات معلنة قبل التشغيل (ربع فريم 10ms، fp=fn=0)،
وأن benchmark-تعويض-drift-غير-خطي-05.py كاملًا 19/19: تربيعي/
خطوة/جيبي/قطعي قوي يُحجب معلن السبب بلا خطة، وخفيف حجب محافظ
أو خطة ضمن التسامح، وخطي سليم/ضجيج يصدر خطة pending، وغير
متطابق يُحجب — بلا تعويض صامت خاطئ واحد. وتتحقق أن حارس
النافذة الموثوقة هو سبب حجب الخطوات الطرفية (التي كانت تصدر
خطة بخطأ 25ms قبل الإصلاح)، وأنه لا يحجب خطيًا سليمًا فيه
نافذة زائفة بارتباط ذاتي منخفض، وأنه يحجب خطوة مع ضجيج، وأن
بلا opt-in لا خطة ولا لمس ملفات وapplied=False دائمًا.
التشغيل: python3 اختبارات-benchmark-تعويض-drift-غير-خطي-05.py"""
import importlib.util
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bench = load("drift05_nonlin_benchmark_tests",
             "benchmark-تعويض-drift-غير-خطي-05.py")
drift05 = bench.drift05
base = bench.bench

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
check("عتبات غير الخطي معلنة قبل التشغيل: ربع فريم 10ms وfp=fn=0",
      bench.THRESHOLDS["declared_before_run"] is True
      and bench.THRESHOLDS["applied"] is False
      and bench.PLAN_MAX_ERR_MS == 10.0
      and bench.THRESHOLDS["block_fp_max"] == 0
      and bench.THRESHOLDS["block_fn_max"] == 0
      and bench.BASE_SEED == 20261221)
names = {c["name"] for c in bench.CASES}
check("الحالات تغطي تربيعي/خطوة/جيبي/قطعي مقابل خطي وضجيج وغير متطابق",
      any(n.startswith("quad_accel") for n in names)
      and any(n.startswith("step_+") for n in names)
      and any(n.startswith("sine_") for n in names)
      and any(n.startswith("piecewise_") for n in names)
      and any("noise" in n for n in names)
      and "blocked_unrelated_120s" in names
      and len(bench.CASES) == 19)
check("كل حالة حجب واجب انحرافها عن أفضل خط >10ms بالبناء",
      all(bench._best_linear_dev_ms(c) > bench.PLAN_MAX_ERR_MS
          for c in bench.CASES
          if c["expected"] == "blocked" and "unrelated" not in c["name"]))
check("كل حالة خفيفة انحرافها عن أفضل خط ≤10ms بالبناء",
      all(bench._best_linear_dev_ms(c) <= bench.PLAN_MAX_ERR_MS
          for c in bench.CASES if c["expected"] == "safe_either"))
check("عتبة موثوقية النافذة هي عتبة الثقة القائمة نفسها لا ضبط جديد",
      drift05.TRUSTED_WINDOW_MIN_NC_OWN == drift05.MIN_MEAN_NC == 0.10)

# ------------------------------------------------ opt-in صريح فقط
dis = drift05.estimate_drift("/nonexistent/ref.wav", "/nonexistent/oth.wav")
check("بلا opt-in: معطّلة بلا خطة وبلا لمس ملفات",
      dis["status"] == "disabled_opt_in_required" and dis["plan"] is None
      and dis["applied"] is False and dis["enabled"] is False)

# ------------------------------------------------ benchmark كاملًا
result = bench.run_benchmark()
s = result["scores"]
by_name = {c["case"]: c for c in result["cases"]}
check("benchmark drift غير خطي كامل ناجح 19/19",
      result["ok"] is True and s["cases_ok"] == s["cases"] == 19,
      f"{s['cases_ok']}/{s['cases']}")
check("حجب fp=fn=0 وصفر خطط صامتة خاطئة",
      s["block_fp"] == 0 and s["block_fn"] == 0
      and s["silent_wrong_plans"] == 0, str(s))
check("أقصى خطأ خطة صادرة داخل ربع فريم (خطوة صغيرة 8ms ضمن التسامح)",
      s["max_abs_plan_err_ms"] <= bench.PLAN_MAX_ERR_MS, str(s))
check("الخطي السليم/الضجيج صدرت خططه pending بأخطاء دون 1ms",
      all(by_name[n]["status"] == "pending_approval"
          and by_name[n]["plan_max_err_ms"] <= 1.0
          for n in ("linear_0_120s", "linear_+100ppm_120s",
                    "linear_+100ppm_noise-5_120s",
                    "linear_-100ppm_noise0_120s")))
for step in ("step_+25ms_late100_120s", "step_-25ms_early20_120s",
             "step_+25ms_verylate110_120s"):
    c = by_name[step]
    check(f"{step}: محجوبة بحارس النافذة الموثوقة لا بقايا RMS",
          c["status"] == "blocked" and c["plan_max_err_ms"] is None
          and c["max_trusted_residual_ms"] >= 25.0
          and c["residual_rms_ms"] <= drift05.MAX_RESIDUAL_RMS_MS
          and any("نافذة موثوقة" in r for r in c["blocked_reasons"]),
          str(c))
check("القوي كله محجوب معلن السبب والخفيف آمن (حجب أو ضمن التسامح)",
      all(c["status"] == "blocked" and c["blocked_reasons"]
          for c in result["cases"] if c["expected"] == "blocked")
      and all(c["ok"] for c in result["cases"]
              if c["expected"] == "safe_either"))

# --------------------------------------- حارس: زائفة لا تحجب، خطوة+ضجيج تحجب
with tempfile.TemporaryDirectory(prefix="drift05-nonlin-tests-") as td:
    ref_p = os.path.join(td, "ref.wav")
    oth_p = os.path.join(td, "oth.wav")
    # خطي +100ppm لكن مقطع 55–65ث في الأخرى غير متطابق: نافذة زائفة
    # واحدة بارتباط ذاتي منخفض يجب ألا تحجب الخطة السليمة (لا fp)
    base.write_wav(ref_p, bench.segment_curve(
        base.REF_START_S, 120, lambda t: np.zeros_like(t)))
    oth = bench.segment_curve(base.REF_START_S + 0.64, 120,
                              lambda t: 100e-6 * t)
    oth[55 * bench.SR:65 * bench.SR] = base.segment(
        base.REF_START_S, 10, unrelated=True)
    base.write_wav(oth_p, oth)
    est = drift05.estimate_drift(ref_p, oth_p, opt_in=True)
    check("نافذة زائفة منخفضة الارتباط الذاتي لا تحجب خطيًا سليمًا",
          est["status"] == "pending_approval"
          and est["plan"]["applied"] is False
          and est["nonlinearity_guard"]["blocked_by_guard"] is False
          and abs(est["drift_ppm"] - 100.0) <= 10.0,
          f"status={est['status']} ppm={est['drift_ppm']} "
          f"reasons={est['blocked_reasons']}")
    # خطوة 25ms متأخرة مع ضجيج SNR 0dB في الطرفين: الحارس يحجب
    base.write_wav(ref_p, bench.segment_curve(
        base.REF_START_S, 120, lambda t: np.zeros_like(t),
        snr_db=0, seed=51))
    base.write_wav(oth_p, bench.segment_curve(
        base.REF_START_S + 0.64, 120,
        lambda t: np.where(t >= 100, 0.025, 0.0), snr_db=0, seed=52))
    est2 = drift05.estimate_drift(ref_p, oth_p, opt_in=True)
    check("خطوة 25ms متأخرة مع ضجيج 0dB محجوبة بحارس النافذة الموثوقة",
          est2["status"] == "blocked" and est2["plan"] is None
          and est2["applied"] is False
          and est2["nonlinearity_guard"]["blocked_by_guard"] is True
          and est2["max_trusted_residual_ms"] > 10.0,
          f"status={est2['status']} "
          f"max_trusted={est2['max_trusted_residual_ms']} "
          f"reasons={est2['blocked_reasons']}")

print(f"\nbenchmark-تعويض-drift-غير-خطي-05: {passed} ناجح، {failed} فاشل")
sys.exit(0 if failed == 0 else 1)
