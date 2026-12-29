#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark بند 05 «تعويض drift غير خطي قطعي».

تتحقق أن العتبات معلنة قبل التشغيل (ربع فريم 10ms، fp=fn=0)،
وأن benchmark-تعويض-drift-قطعي-05.py كاملًا 16/16: تربيعي/
قطعي/جيبي خفيف/خطي يصدر خطة منحنى pending بخطأ بعد ≤10ms
مقابل خطأ قبل مقاس رقميًا، وخطوة 25ms تبقى محجوبة معلنة
السبب، وغير متطابق محجوب — بلا تعويض صامت خاطئ واحد. وأن
بلا opt-in الثاني السلوك القائم حرفيًا (الخطي يحجب التربيعي،
ومفاتيح تقريره كما هي)، وأن خطة معلنة كاذبة تُكشف (منحنى
مزاح/atempo غير متسق) والصادقة تمر والناقصة التغطية
unverified، وأن مقاطع الخطة متسقة رياضيًا (atempo/setpts/
منحنى speed)، وapplied=False دائمًا.
التشغيل: python3 اختبارات-benchmark-تعويض-drift-قطعي-05.py"""
import copy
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


bench = load("drift05_piecewise_benchmark_tests",
             "benchmark-تعويض-drift-قطعي-05.py")
drift05 = bench.drift05
nonlin = bench.nonlin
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
check("عتبات القطعي معلنة قبل التشغيل: ربع فريم 10ms وfp=fn=0",
      bench.THRESHOLDS["declared_before_run"] is True
      and bench.THRESHOLDS["applied"] is False
      and bench.PLAN_MAX_ERR_MS == 10.0
      and bench.THRESHOLDS["block_fp_max"] == 0
      and bench.THRESHOLDS["block_fn_max"] == 0
      and bench.BASE_SEED == 20261221)
names = {c["name"] for c in bench.CASES}
check("الحالات تغطي تربيعي/قطعي/جيبي خفيف/خطوة/خطي/غير متطابق",
      any(n.startswith("quad_accel") for n in names)
      and any(n.startswith("piecewise_") for n in names)
      and "sine_mild_8ms_p40_120s" in names
      and any(n.startswith("step_+25ms") for n in names)
      and any(n.startswith("linear_") for n in names)
      and "blocked_unrelated_120s" in names
      and len(bench.CASES) == 16)
check("ثوابت الحجب القطعي هي عتبات القائم نفسها لا ضبط جديد",
      drift05.MAX_RESIDUAL_RMS_MS == 2.0
      and drift05.TRUSTED_WINDOW_MIN_NC_OWN == drift05.MIN_MEAN_NC == 0.10
      and drift05.NONLINEAR_MAX_ABS_SEGMENT_PPM == 3000.0)
arch01 = load("drift05_piecewise_arch", "مذكرة-معمارية-01.py")
check("benchmark القطعي مسجل في REGISTRY المعمارية",
      "benchmark-تعويض-drift-قطعي-05.py" in arch01.REGISTRY)

# ------------------------------------------------ opt-in صريح فقط
dis = drift05.estimate_nonlinear_drift("/nonexistent/ref.wav",
                                       "/nonexistent/oth.wav")
check("بلا opt-in: معطّلة بلا خطة وبلا لمس ملفات",
      dis["status"] == "disabled_opt_in_required" and dis["plan"] is None
      and dis["applied"] is False and dis["enabled"] is False)
alone = drift05.estimate_drift("/nonexistent/ref.wav",
                               "/nonexistent/oth.wav",
                               nonlinear_opt_in=True)
check("nonlinear_opt_in وحده دون opt_in: معطّلة أيضًا",
      alone["status"] == "disabled_opt_in_required"
      and alone["plan"] is None)
handle_off = drift05.handle_request({"reference": "x", "other": "y",
                                     "nonlinear_drift_compensation": True})
check("handle_request بلا drift_compensation: معطّلة كما قبل",
      handle_off["report"]["status"] == "disabled_opt_in_required")

# ------------------------------------------------ benchmark كاملًا
result = bench.run_benchmark()
s = result["scores"]
by_name = {c["case"]: c for c in result["cases"]}
check("benchmark تعويض drift قطعي كامل ناجح 16/16",
      result["ok"] is True and s["cases_ok"] == s["cases"] == 16,
      f"{s['cases_ok']}/{s['cases']}")
check("حجب fp=fn=0 وصفر خطط صامتة خاطئة",
      s["block_fp"] == 0 and s["block_fn"] == 0
      and s["silent_wrong_plans"] == 0, str(s))
check("أقصى خطأ بعد الخطة داخل ربع فريم وأقل بكثير من قبل",
      s["max_err_after_plan_ms"] <= bench.PLAN_MAX_ERR_MS
      and s["max_err_before_global_ms"] >= 70.0, str(s))
for case in ("quad_accel_+72ms_180s", "piecewise_0_to_+800ppm_120s",
             "sine_mild_8ms_p40_120s", "linear_+100ppm_120s"):
    c = by_name[case]
    check(f"{case}: خطة pending وخطأ بعد < قبل (عالمية وأفضل خط)",
          c["status"] == "pending_approval"
          and c["err_after_plan_ms"] <= bench.PLAN_MAX_ERR_MS
          and c["err_after_plan_ms"] < c["err_before_global_ms"]
          and c["segments"] >= 10, str(c))
for step in ("step_+25ms_mid60_120s", "step_+25ms_late100_120s",
             "step_-25ms_early20_120s"):
    c = by_name[step]
    check(f"{step}: خطوة تبقى محجوبة بسبب قفزة معلن وبلا خطة",
          c["status"] == "blocked" and c["err_after_plan_ms"] is None
          and any("قفزة" in r for r in c["blocked_reasons"]), str(c))
check("غير المتطابق محجوب بثقة منخفضة معلنة",
      by_name["blocked_unrelated_120s"]["status"] == "blocked"
      and any("ثقة منخفضة" in r
              for r in by_name["blocked_unrelated_120s"]["blocked_reasons"]))

# --------------------------- افتراضي قائم حرفيًا + خطة معلنة كاذبة/صادقة
with tempfile.TemporaryDirectory(prefix="drift05-piecewise-tests-") as td:
    ref_p = os.path.join(td, "ref.wav")
    oth_p = os.path.join(td, "oth.wav")
    base.write_wav(ref_p, nonlin.segment_curve(
        base.REF_START_S, 180, lambda t: np.zeros_like(t)))
    base.write_wav(oth_p, nonlin.segment_curve(
        base.REF_START_S + 0.64, 180,
        lambda t: 0.072 * (t / 180.0) ** 2))
    linear = drift05.estimate_drift(ref_p, oth_p, opt_in=True)
    check("بلا opt-in ثانٍ: الخطي القائم يحجب التربيعي كما قبل حرفيًا",
          linear["status"] == "blocked" and linear["plan"] is None
          and linear["applied"] is False
          and "model" not in linear
          and set(linear) == {
              "enabled", "applied", "status", "requires_human_approval",
              "reference", "other", "global_offset_s",
              "global_confidence", "window_s", "window_span_s",
              "windows", "drift_ppm", "intercept_offset_s",
              "slope_se_ppm", "residual_rms_ms",
              "max_trusted_residual_ms", "trusted_windows",
              "nonlinearity_guard", "inlier_fraction",
              "mean_window_nc", "end_uncertainty_ms", "confidence",
              "blocked_reasons", "plan", "limits"},
          str(sorted(linear)))
    est = drift05.estimate_drift(ref_p, oth_p, opt_in=True,
                                 nonlinear_opt_in=True)
    plan = est["plan"]
    check("بـopt-in الثاني: خطة قطعية pending وapplied=False",
          est["status"] == "pending_approval" and plan is not None
          and plan["status"] == "pending_approval"
          and plan["applied"] is False and est["applied"] is False
          and plan["model"] == "piecewise_linear_offset")
    segs = plan["segments"]
    check("مقاطع الخطة متصلة وتغطي المدة وatempo/setpts متسقان",
          segs[0]["t_start_s"] == 0.0
          and abs(segs[-1]["t_end_s"] - plan["duration_s"]) < 0.01
          and all(abs(b["t_start_s"] - a["t_end_s"]) < 1e-9
                  for a, b in zip(segs, segs[1:]))
          and all(abs(seg["audio_atempo"]
                      * seg["video_setpts_factor"] - 1.0) < 1e-6
                  and abs(seg["drift_ppm"]
                          - (seg["video_setpts_factor"] - 1.0) * 1e6) < 0.01
                  and seg["ffmpeg_audio_filter"].startswith("atempo=")
                  and seg["ffmpeg_audio_rubberband_filter"].startswith(
                      "rubberband=tempo=")
                  for seg in segs))
    check("منحنى speed بنقاط hold بقيم atempo المقاطع",
          plan["speed_curve"]["property"] == "speed"
          and len(plan["speed_curve"]["points"]) == len(segs) + 1
          and all(pt["value"] == seg["audio_atempo"]
                  for pt, seg in zip(plan["speed_curve"]["points"], segs)))
    honest = drift05.check_declared_nonlinear_plan(ref_p, oth_p, plan,
                                                   opt_in=True)
    check("خطة معلنة صادقة (المقاسة نفسها): لا كذب",
          honest["declared_lie"] is False
          and honest["max_curve_diff_ms"] <= honest["tolerance_ms"],
          str(honest))
    tampered = copy.deepcopy(plan)
    for k in tampered["offset_knots"]:
        k["offset_s"] += 0.030
    lie = drift05.check_declared_nonlinear_plan(ref_p, oth_p, tampered,
                                                opt_in=True)
    check("خطة معلنة مزاحة +30ms: كذب مكشوف رقميًا",
          lie["declared_lie"] is True
          and lie["max_curve_diff_ms"] > lie["tolerance_ms"], str(lie))
    inconsistent = copy.deepcopy(plan)
    inconsistent["segments"][3]["audio_atempo"] *= 1.01
    lie2 = drift05.check_declared_nonlinear_plan(ref_p, oth_p,
                                                 inconsistent, opt_in=True)
    check("atempo مقطع معلن غير متسق مع ميله: كذب مكشوف",
          lie2["declared_lie"] is True
          and 3 in lie2["inconsistent_segment_indexes"], str(lie2))
    partial = {"offset_knots": plan["offset_knots"][:5]}
    unver = drift05.check_declared_nonlinear_plan(ref_p, oth_p, partial,
                                                  opt_in=True)
    check("تغطية معلنة ناقصة: unverified لا صدق ولا كذب مدّعى",
          unver["declared_lie"] is None
          and unver["status"] == "unverified_incomplete_coverage",
          str(unver))
    try:
        drift05.check_declared_nonlinear_plan(
            ref_p, oth_p, {"offset_knots": plan["offset_knots"],
                           "auto_apply": True}, opt_in=True)
        forbidden_ok = False
    except ValueError:
        forbidden_ok = True
    check("مفتاح auto_apply في خطة معلنة مرفوض صراحة", forbidden_ok)
    # خطوة: قياس محجوب فالمعلن unverified لا يُصدَّق ولا يُكذَّب
    base.write_wav(ref_p, nonlin.segment_curve(
        base.REF_START_S, 120, lambda t: np.zeros_like(t)))
    base.write_wav(oth_p, nonlin.segment_curve(
        base.REF_START_S + 0.64, 120,
        lambda t: np.where(t >= 100, 0.025, 0.0)))
    step_declared = drift05.check_declared_nonlinear_plan(
        ref_p, oth_p, plan, opt_in=True)
    check("قياس خطوة محجوب: معلن unverified_blocked",
          step_declared["declared_lie"] is None
          and step_declared["status"] == "unverified_blocked",
          str(step_declared))
    handle = drift05.handle_request({
        "reference": ref_p, "other": oth_p,
        "drift_compensation": True,
        "nonlinear_drift_compensation": True})
    check("handle_request بـopt-in الثاني: تقرير قطعي محجوب للخطوة",
          handle["report"]["status"] == "blocked"
          and handle["report"]["model"] == "piecewise_linear_offset"
          and handle["status"] == 422)

print(f"\nbenchmark-تعويض-drift-قطعي-05: {passed} ناجح، {failed} فاشل")
sys.exit(0 if failed == 0 else 1)
