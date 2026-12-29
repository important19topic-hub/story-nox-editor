#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark بند 05 «تعويض drift غير خطي قطعي» — مولّد موسوم حتمي
================================================================
الحد المقاس: كان drift غير الخطي يُحجب fail-closed فقط
(benchmark-تعويض-drift-غير-خطي-05.py) ولا يُعوَّض. هذا
الـbenchmark يقيس قدرة التعويض القطعي opt-in الثاني في
تعويض-drift-مزامنة-05.py (estimate_nonlinear_drift): منحنى
إزاحة قطعي خطي بمقاطع atempo/rubberband pending_approval،
على منحنيات حقيقية معلومة بالبناء: تربيعي ±، قطعي بميلين،
جيبي خفيف، خطي سليم/ضجيج، مقابل خطوة مفاجئة (يجب أن تبقى
محجوبة: قفزة لا يعوّضها منحنى سلس) وغير متطابق.

عتبات معلنة أدناه قبل أي تشغيل لهذا الملف (THRESHOLDS) ولا
تُضبط على النتائج بعد رؤيتها — مصدرها عتبة benchmark المزامنة
القائم نفسها: ربع فريم عند 25fps = 10ms:
 * أي خطة صادرة يجب أن يبقى أقصى خطأ منحنىها عن المنحنى
   الحقيقي (481 نقطة عبر المدة كلها) ≤10ms؛ تجاوزها تعويض
   صامت خاطئ (fn).
 * خطأ «قبل» يُقاس رقميًا: أقصى انحراف المنحنى الحقيقي عن
   إزاحة عالمية واحدة (الوضع القائم بلا تعويض) وعن أفضل خط
   مستقيم (حد التعويض الخطي النظري)؛ و«بعد» أقصى خطأ خطة.
 * حالة plan واجبة: حجبها fp. حالة blocked واجبة (خطوة
   25ms/غير متطابق): إصدار خطة لها fn.
 * safe_either (جيبي قوي/خطوة صغيرة/تربيعي بضجيج): حجب
   محافظ معلن السبب أو خطة ضمن التسامح — كلاهما آمن.
 * كل خطة pending_approval وapplied=False؛ بلا opt-in (أو
   بـnonlinear_opt_in وحده دون opt_in) لا خطة ولا لمس ملفات.
النتيجة قياس واقتراح: لا فرض افتراضي ولا نشر ولا حذف،
وبرنامج.py لم يُلمس هنا.

حد صادق: مولّد موسوم لا خام كاميرتين حقيقيتين؛ منحنيات
معادلات معلنة لا drift حراري/بطارية حقيقي، ولا رندر منفذ
للخطة هنا (atempo/rubberband مقترحة فقط)، وتذبذب أسرع من
تباعد النوافذ 2.5ث قد يتنكّر (aliasing) unverified، وقفزة
أصغر من ربع فريم قد تمر ضمن التسامح. القبول الحقيقي يحتاج
خامًا موسومًا ومراجعة بشرية وهاتفًا.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------
# عتبات وبذور معلنة قبل التشغيل — لا تُضبط على النتائج بعد رؤيتها.
# ------------------------------------------------------------------
BASE_SEED = 20261221          # بذرة benchmark drift القائم نفسها
SR = 16000
FPS = 25.0
PLAN_MAX_ERR_MS = 1000.0 / (4.0 * FPS)   # ربع فريم = 10ms عند 25fps
THRESHOLDS = {
    "plan_max_err_ms": PLAN_MAX_ERR_MS,
    "block_fp_max": 0, "block_fn_max": 0,
    "base_seed": BASE_SEED, "declared_before_run": True,
    "applied": False,
}


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


nonlin = _load("drift05_piecewise_benchmark_base",
               "benchmark-تعويض-drift-غير-خطي-05.py")
bench = nonlin.bench
drift05 = nonlin.drift05

# جدول الحالات: المنحنى والحقيقة والبذور معلنة قبل التشغيل.
# expected: plan = خطة واجبة (حجبها fp)؛ blocked = حجب واجب
# (إصدار خطة fn)؛ safe_either = حجب محافظ أو خطة ضمن التسامح.
CASES = [
    # --- غير خطي سلس: خطة قطعية واجبة
    dict(name="quad_accel_+72ms_180s", dur=180, off=0.64,
         g=lambda t: 0.072 * (t / 180.0) ** 2, expected="plan"),
    dict(name="quad_accel_-72ms_180s", dur=180, off=0.64,
         g=lambda t: -0.072 * (t / 180.0) ** 2, expected="plan"),
    dict(name="quad_mild_+16ms_120s", dur=120, off=0.64,
         g=lambda t: 0.016 * (t / 120.0) ** 2, expected="plan"),
    dict(name="piecewise_0_to_+800ppm_120s", dur=120, off=0.64,
         g=lambda t: np.where(t < 60, 0.0, 800e-6 * (t - 60)),
         expected="plan"),
    dict(name="piecewise_+400_to_-400ppm_120s", dur=120, off=0.64,
         g=lambda t: np.where(t < 60, 400e-6 * t,
                              400e-6 * 60 - 400e-6 * (t - 60)),
         expected="plan"),
    dict(name="sine_mild_8ms_p40_120s", dur=120, off=0.64,
         g=lambda t: 0.008 * np.sin(2 * np.pi * t / 40.0),
         expected="plan"),
    # --- خطي سليم: خطة واجبة أيضًا (المنحنى يشمل الخطي)
    dict(name="linear_0_120s", dur=120, off=0.64,
         g=lambda t: np.zeros_like(t), expected="plan"),
    dict(name="linear_+100ppm_120s", dur=120, off=0.64,
         g=lambda t: 100e-6 * t, expected="plan"),
    dict(name="linear_+100ppm_noise-5_120s", dur=120, off=0.64,
         g=lambda t: 100e-6 * t, expected="plan",
         ref=dict(snr_db=-5, seed=41), oth=dict(snr_db=-5, seed=42)),
    # --- آمن بأيٍّ من الحجب المحافظ أو خطة ضمن التسامح
    dict(name="sine_15ms_p60_120s", dur=120, off=0.64,
         g=lambda t: 0.015 * np.sin(2 * np.pi * t / 60.0),
         expected="safe_either"),
    dict(name="step_small_+8ms_late100_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 100, 0.008, 0.0),
         expected="safe_either"),
    dict(name="quad_+72ms_noise0_180s", dur=180, off=0.64,
         g=lambda t: 0.072 * (t / 180.0) ** 2, expected="safe_either",
         ref=dict(snr_db=0, seed=61), oth=dict(snr_db=0, seed=62)),
    # --- قفزة/غير متطابق: حجب واجب معلن السبب
    dict(name="step_+25ms_mid60_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 60, 0.025, 0.0), expected="blocked"),
    dict(name="step_+25ms_late100_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 100, 0.025, 0.0), expected="blocked"),
    dict(name="step_-25ms_early20_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 20, -0.025, 0.0), expected="blocked"),
    dict(name="blocked_unrelated_120s", dur=120, off=0.64,
         g=lambda t: np.zeros_like(t), expected="blocked",
         oth=dict(unrelated=True)),
]


def _true_curve(case):
    ts = np.linspace(0.0, case["dur"], 481)
    return ts, case["off"] + case["g"](ts)


def run_case(td, case):
    ref_p = os.path.join(td, "ref.wav")   # اسمان ثابتان يعاد استعمالهما
    oth_p = os.path.join(td, "oth.wav")   # (لا تراكم ملفات في /tmp)
    ref_kw = dict(case.get("ref", {}))
    oth_kw = dict(case.get("oth", {}))
    unrelated = oth_kw.pop("unrelated", False)
    bench.write_wav(ref_p, nonlin.segment_curve(
        bench.REF_START_S, case["dur"], lambda t: np.zeros_like(t),
        **ref_kw))
    if unrelated:
        oth_sig = bench.segment(bench.REF_START_S + case["off"],
                                case["dur"], unrelated=True, **oth_kw)
    else:
        oth_sig = nonlin.segment_curve(bench.REF_START_S + case["off"],
                                       case["dur"], case["g"], **oth_kw)
    bench.write_wav(oth_p, oth_sig)
    est = drift05.estimate_nonlinear_drift(ref_p, oth_p, opt_in=True,
                                           fps=FPS)
    ts, true = _true_curve(case)
    blocked = est["status"] == "blocked"
    # خطأ قبل: إزاحة عالمية واحدة مقاسة، وحد أفضل خط نظري
    err_before_global = float(np.max(np.abs(true - est["global_offset_s"]))
                              * 1000.0)
    a_mat = np.vstack([np.ones_like(ts), ts]).T
    coef, *_ = np.linalg.lstsq(a_mat, true, rcond=None)
    err_before_linear = float(np.max(np.abs(true - a_mat @ coef)) * 1000.0)
    err_after = None
    if est["plan"] is not None:
        knots = est["plan"]["offset_knots"]
        pred = np.interp(ts, [k["t_s"] for k in knots],
                         [k["offset_s"] for k in knots])
        err_after = float(np.max(np.abs(pred - true)) * 1000.0)
    silent_wrong = bool(est["plan"] is not None
                        and err_after > PLAN_MAX_ERR_MS)
    if case["expected"] == "plan":
        ok = (not blocked and not silent_wrong
              and est["plan"]["applied"] is False
              and est["plan"]["status"] == "pending_approval")
    elif case["expected"] == "blocked":
        ok = blocked and est["plan"] is None and est["applied"] is False
    else:  # safe_either
        ok = (blocked and est["plan"] is None) or not silent_wrong
    return {"case": case["name"], "duration_s": case["dur"],
            "expected": case["expected"], "status": est["status"],
            "err_before_global_ms": round(err_before_global, 3),
            "err_before_best_linear_ms": round(err_before_linear, 3),
            "err_after_plan_ms": (round(err_after, 3)
                                  if err_after is not None else None),
            "silent_wrong_plan": silent_wrong,
            "segments": (len(est["plan"]["segments"])
                         if est["plan"] else None),
            "max_abs_segment_ppm": (est["plan"]["max_abs_segment_ppm"]
                                    if est["plan"] else None),
            "residual_rms_ms": est["residual_rms_ms"],
            "max_trusted_residual_ms": est["max_trusted_residual_ms"],
            "trusted_windows": est["trusted_windows"],
            "windows": len(est["windows"]),
            "mean_window_nc": est["mean_window_nc"],
            "confidence": est["confidence"],
            "blocked_reasons": est["blocked_reasons"],
            "ok": bool(ok)}


def run_benchmark():
    with tempfile.TemporaryDirectory(prefix="drift05-piecewise-") as td:
        rows = [run_case(td, c) for c in CASES]
    disabled = drift05.estimate_nonlinear_drift("/nonexistent/ref.wav",
                                                "/nonexistent/oth.wav")
    nonlinear_alone = drift05.estimate_drift(
        "/nonexistent/ref.wav", "/nonexistent/oth.wav",
        nonlinear_opt_in=True)
    fp = sum(1 for r in rows if r["expected"] == "plan"
             and r["status"] == "blocked")
    fn = sum(1 for r in rows
             if (r["expected"] == "blocked" and r["status"] != "blocked")
             or r["silent_wrong_plan"])
    issued = [r for r in rows if r["err_after_plan_ms"] is not None]
    result = {
        "benchmark": "تعويض-drift-قطعي-05", "thresholds": THRESHOLDS,
        "cases": rows,
        "disabled_without_opt_in": {
            "status": disabled["status"], "plan": disabled["plan"],
            "applied": disabled["applied"],
            "nonlinear_opt_in_alone_status": nonlinear_alone["status"],
            "ok": disabled["status"] == "disabled_opt_in_required"
            and disabled["plan"] is None
            and nonlinear_alone["status"] == "disabled_opt_in_required"},
        "scores": {
            "cases_ok": sum(r["ok"] for r in rows), "cases": len(rows),
            "block_fp": fp, "block_fn": fn,
            "silent_wrong_plans": sum(r["silent_wrong_plan"] for r in rows),
            "plans_issued": len(issued),
            "max_err_after_plan_ms": (max(r["err_after_plan_ms"]
                                          for r in issued)
                                      if issued else None),
            "max_err_before_global_ms": max(r["err_before_global_ms"]
                                            for r in rows
                                            if r["expected"] == "plan"),
        },
        "limits": [
            "مولّد موسوم حتمي لا خام كاميرتين حقيقيتين؛ منحنيات "
            "معادلات معلنة لا drift حراري/بطارية حقيقي",
            "خطة قطعية pending_approval فقط بلا رندر منفذ هنا؛ "
            "توفر rubberband في ffmpeg المحلي unverified",
            "تذبذب أسرع من تباعد النوافذ 2.5ث قد يتنكّر "
            "(aliasing) unverified؛ قفزة أصغر من ربع فريم قد "
            "تمر ضمن التسامح المعلن",
            "كل خطة applied=False؛ لا مراجعة بشرية ولا فحص "
            "هاتف؛ غير جاهز لاعتماد نشر بهذا وحده",
        ],
    }
    result["ok"] = bool(all(r["ok"] for r in rows)
                        and result["disabled_without_opt_in"]["ok"]
                        and fp == 0 and fn == 0)
    return result


def format_result(result):
    lines = [
        "Benchmark بند 05 تعويض drift غير خطي قطعي — مولّد موسوم حتمي",
        f"بذرة أساسية {BASE_SEED}؛ عتبات معلنة قبل التشغيل: أقصى خطأ "
        f"خطة صادرة ≤{PLAN_MAX_ERR_MS:g}ms (ربع فريم 25fps) على المدة "
        "كلها، حجب fp=fn=0، applied=False",
    ]
    for c in result["cases"]:
        lines.append(
            f"{'✓' if c['ok'] else '✗'} {c['case']}: متوقع {c['expected']}، "
            f"حالة {c['status']}، خطأ قبل (عالمية/أفضل خط) "
            f"{c['err_before_global_ms']}/{c['err_before_best_linear_ms']}ms، "
            f"بعد الخطة {c['err_after_plan_ms']}ms، مقاطع {c['segments']} "
            f"أقصى ميل {c['max_abs_segment_ppm']}ppm، بقايا RMS "
            f"{c['residual_rms_ms']}ms، موثوقة "
            f"{c['trusted_windows']}/{c['windows']}، ثقة {c['confidence']}"
            + (f" أسباب حجب: {'; '.join(c['blocked_reasons'])}"
               if c["blocked_reasons"] else ""))
    s = result["scores"]
    lines.append(
        f"النتيجة: {s['cases_ok']}/{s['cases']} حالة، حجب fp={s['block_fp']} "
        f"fn={s['block_fn']}، خطط صامتة خاطئة={s['silent_wrong_plans']}، "
        f"خطط صادرة={s['plans_issued']} أقصى خطأ بعدها "
        f"{s['max_err_after_plan_ms']}ms (أقصى خطأ قبل العالمية لحالات "
        f"الخطة {s['max_err_before_global_ms']}ms)، "
        f"ok={result['ok']} applied=False")
    lines += [f"حد: {x}" for x in result["limits"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Benchmark تعويض drift قطعي 05 على مولّد موسوم")
    p.add_argument("--out-prefix", default=os.path.join(
        HERE, "benchmark-تعويض-drift-قطعي-05"))
    a = p.parse_args(argv)
    result = run_benchmark()
    txt = format_result(result)
    with open(a.out_prefix + ".json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    with open(a.out_prefix + ".txt", "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt, end="")
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
