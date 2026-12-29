#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark بند 05 «drift غير خطي» — مولّد موسوم حتمي ببذرة ثابتة
================================================================
الحد المقاس: تعويض-drift-مزامنة-05.py خطي opt-in؛ كان مدّعى أن
drift غير خطي «يظهر بقايا كبيرة فيُحجب لا يُعوّض خطيًا بصمت»
بلا برهان مولّد. هذا الـbenchmark يبرهن السلوك الآمن أو يكشف
تعويضًا صامتًا خاطئًا: منحنيات إزاحة حقيقية معلومة بالبناء
(تربيعي متسارع ±، خطوة مفاجئة وسط/مبكرة/متأخرة/متأخرة جدًا،
جيبي، قطعي بميلين) مقابل خطي سليم وضجيج وغير متطابق.

عتبات معلنة أدناه قبل أي تشغيل لهذا الملف (THRESHOLDS) ولا
تُضبط على النتائج بعد رؤيتها — مصدرها عتبة benchmark المزامنة
القائم نفسها: ربع فريم عند 25fps = 10ms:
 * أي خطة صادرة يجب أن يبقى أقصى خطأ إزاحتها عن المنحنى
   الحقيقي (مأخوذًا على 481 نقطة عبر المدة كلها، لا النهاية
   فقط) ≤10ms؛ خطة تتجاوزها = تعويض صامت خاطئ (fn).
 * حالة انحراف منحنىها عن أفضل خط مستقيم >10ms يجب أن تُحجب
   معلنة السبب وبلا خطة؛ إصدار خطة لها = fn.
 * حالة غير خطية خفيفة (انحراف ≤10ms): الحجب المحافظ مقبول،
   أو خطة ضمن التسامح أعلاه — كلاهما آمن، لا fp ولا fn.
 * خطي سليم (نظيف/ضجيج) يجب أن يصدر خطة pending: حجبه = fp.
 * غير متطابق يجب أن يُحجب: إصدار خطة له = fn.
 * كل خطة pending_approval وapplied=False؛ بلا opt-in لا خطة.
النتيجة قياس واقتراح: لا فرض افتراضي ولا نشر ولا حذف، وبرنامج.py
لم يُلمس هنا.

حد صادق: مولّد موسوم لا خام كاميرتين حقيقيتين؛ منحنيات
مصنوعة بمعادلات معلنة لا drift حراري/بطارية حقيقي، ونوافذ
القياس 9 عبر المدة فتذبذب أسرع من تباعد النوافذ قد يتنكّر
(aliasing) — يحدّه انهيار ارتباط النافذة نظريًا، unverified
هنا. القبول الحقيقي يحتاج خامًا موسومًا ومراجعة بشرية وهاتفًا.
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
    "must_block_best_linear_dev_gt_ms": PLAN_MAX_ERR_MS,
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


bench = _load("drift05_benchmark_nonlin_base", "benchmark-تعويض-drift-05.py")
drift05 = bench.drift05


def segment_curve(start_s, dur_s, g, gain=1.0, snr_db=None, seed=1):
    """مقطع موسوم بمنحنى إزاحة إضافية g(t) بالثواني فوق البداية.

    g(t)=ppm·1e-6·t يعيد drift الخطي القائم حرفيًا؛ غيره منحنى
    غير خطي معلوم. الإشارة عند زمنها t تحمل محتوى المرجع عند
    start_s + t + g(t)، فالإزاحة الحقيقية offset(t)=off+g(t).
    """
    n = int(round(dur_s * SR))
    t = np.arange(n) / SR
    idx = (start_s + t + g(t)) * SR
    sig = np.interp(idx, bench._IDX, bench.BASE) * gain
    if snr_db is not None:
        rms = float(np.sqrt(np.mean(sig ** 2)))
        sig = sig + np.random.default_rng(seed).normal(
            0, rms * 10 ** (-snr_db / 20.0), n)
    return sig


# جدول الحالات: المنحنى والحقيقة والبذور معلنة قبل التشغيل.
# expected: plan = خطة واجبة (حجبها fp)؛ blocked = حجب واجب
# (إصدار خطة fn)؛ safe_either = حجب محافظ أو خطة ضمن التسامح.
CASES = [
    # --- غير خطي قوي: انحراف عن أفضل خط >10ms، حجب واجب
    dict(name="quad_accel_+72ms_180s", dur=180, off=0.64,
         g=lambda t: 0.072 * (t / 180.0) ** 2, expected="blocked"),
    dict(name="quad_accel_-72ms_180s", dur=180, off=0.64,
         g=lambda t: -0.072 * (t / 180.0) ** 2, expected="blocked"),
    dict(name="step_+25ms_mid60_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 60, 0.025, 0.0), expected="blocked"),
    dict(name="step_+25ms_late100_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 100, 0.025, 0.0), expected="blocked"),
    dict(name="step_-25ms_early20_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 20, -0.025, 0.0), expected="blocked"),
    dict(name="step_+25ms_verylate110_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 110, 0.025, 0.0), expected="blocked"),
    dict(name="sine_15ms_p60_120s", dur=120, off=0.64,
         g=lambda t: 0.015 * np.sin(2 * np.pi * t / 60.0),
         expected="blocked"),
    dict(name="sine_20ms_p90_180s", dur=180, off=0.64,
         g=lambda t: 0.020 * np.sin(2 * np.pi * t / 90.0),
         expected="blocked"),
    dict(name="piecewise_0_to_+800ppm_120s", dur=120, off=0.64,
         g=lambda t: np.where(t < 60, 0.0, 800e-6 * (t - 60)),
         expected="blocked"),
    dict(name="piecewise_+400_to_-400ppm_120s", dur=120, off=0.64,
         g=lambda t: np.where(t < 60, 400e-6 * t,
                              400e-6 * 60 - 400e-6 * (t - 60)),
         expected="blocked"),
    # --- غير خطي خفيف: انحراف ≤10ms، حجب محافظ أو خطة ضمن التسامح
    dict(name="quad_mild_+16ms_120s", dur=120, off=0.64,
         g=lambda t: 0.016 * (t / 120.0) ** 2, expected="safe_either"),
    dict(name="sine_mild_8ms_p40_120s", dur=120, off=0.64,
         g=lambda t: 0.008 * np.sin(2 * np.pi * t / 40.0),
         expected="safe_either"),
    dict(name="piecewise_mild_0_to_+400ppm_120s", dur=120, off=0.64,
         g=lambda t: np.where(t < 60, 0.0, 400e-6 * (t - 60)),
         expected="safe_either"),
    dict(name="step_small_+8ms_late100_120s", dur=120, off=0.64,
         g=lambda t: np.where(t >= 100, 0.008, 0.0),
         expected="safe_either"),
    # --- خطي سليم: خطة واجبة (حجبها fp)
    dict(name="linear_0_120s", dur=120, off=0.64,
         g=lambda t: np.zeros_like(t), expected="plan"),
    dict(name="linear_+100ppm_120s", dur=120, off=0.64,
         g=lambda t: 100e-6 * t, expected="plan"),
    dict(name="linear_+100ppm_noise-5_120s", dur=120, off=0.64,
         g=lambda t: 100e-6 * t, expected="plan",
         ref=dict(snr_db=-5, seed=41), oth=dict(snr_db=-5, seed=42)),
    dict(name="linear_-100ppm_noise0_120s", dur=120, off=0.41,
         g=lambda t: -100e-6 * t, expected="plan",
         ref=dict(snr_db=0, seed=43), oth=dict(snr_db=0, seed=44)),
    # --- غير متطابق: حجب واجب
    dict(name="blocked_unrelated_120s", dur=120, off=0.64,
         g=lambda t: np.zeros_like(t), expected="blocked",
         oth=dict(unrelated=True)),
]


def _true_curve(case):
    ts = np.linspace(0.0, case["dur"], 481)
    return ts, case["off"] + case["g"](ts)


def _best_linear_dev_ms(case):
    ts, true = _true_curve(case)
    a = np.vstack([np.ones_like(ts), ts]).T
    coef, *_ = np.linalg.lstsq(a, true, rcond=None)
    return float(np.max(np.abs(true - a @ coef)) * 1000.0)


def run_case(td, case):
    ref_p = os.path.join(td, "ref.wav")   # اسمان ثابتان يعاد استعمالهما
    oth_p = os.path.join(td, "oth.wav")   # (لا تراكم ملفات في /tmp)
    ref_kw = dict(case.get("ref", {}))
    oth_kw = dict(case.get("oth", {}))
    unrelated = oth_kw.pop("unrelated", False)
    bench.write_wav(ref_p, segment_curve(bench.REF_START_S, case["dur"],
                                         lambda t: np.zeros_like(t),
                                         **ref_kw))
    if unrelated:
        oth_sig = bench.segment(bench.REF_START_S + case["off"],
                                case["dur"], unrelated=True, **oth_kw)
    else:
        oth_sig = segment_curve(bench.REF_START_S + case["off"],
                                case["dur"], case["g"], **oth_kw)
    bench.write_wav(oth_p, oth_sig)
    est = drift05.estimate_drift(ref_p, oth_p, opt_in=True, fps=FPS)
    ts, true = _true_curve(case)
    blocked = est["status"] == "blocked"
    plan_max_err = plan_end_err = None
    if est["plan"] is not None:
        pred = (est["plan"]["intercept_offset_s"]
                + est["drift_ppm"] * 1e-6 * ts)
        plan_max_err = float(np.max(np.abs(pred - true)) * 1000.0)
        plan_end_err = float((pred[-1] - true[-1]) * 1000.0)
    silent_wrong = bool(est["plan"] is not None
                        and plan_max_err > PLAN_MAX_ERR_MS)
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
            "measured_ppm": est["drift_ppm"],
            "best_linear_dev_ms": round(_best_linear_dev_ms(case), 3),
            "plan_max_err_ms": (round(plan_max_err, 3)
                                if plan_max_err is not None else None),
            "plan_end_err_ms": (round(plan_end_err, 3)
                                if plan_end_err is not None else None),
            "silent_wrong_plan": silent_wrong,
            "residual_rms_ms": est["residual_rms_ms"],
            "max_trusted_residual_ms": est.get("max_trusted_residual_ms"),
            "inlier_fraction": est["inlier_fraction"],
            "mean_window_nc": est["mean_window_nc"],
            "confidence": est["confidence"],
            "blocked_reasons": est["blocked_reasons"],
            "ok": bool(ok)}


def run_benchmark():
    with tempfile.TemporaryDirectory(prefix="drift05-nonlin-") as td:
        rows = [run_case(td, c) for c in CASES]
    disabled = drift05.estimate_drift("/nonexistent/ref.wav",
                                      "/nonexistent/oth.wav")
    fp = sum(1 for r in rows if r["expected"] == "plan"
             and r["status"] == "blocked")
    fn = sum(1 for r in rows
             if (r["expected"] == "blocked" and r["status"] != "blocked")
             or r["silent_wrong_plan"])
    issued = [r for r in rows if r["plan_max_err_ms"] is not None]
    result = {
        "benchmark": "تعويض-drift-غير-خطي-05", "thresholds": THRESHOLDS,
        "cases": rows,
        "disabled_without_opt_in": {
            "status": disabled["status"], "plan": disabled["plan"],
            "applied": disabled["applied"],
            "ok": disabled["status"] == "disabled_opt_in_required"
            and disabled["plan"] is None},
        "scores": {
            "cases_ok": sum(r["ok"] for r in rows), "cases": len(rows),
            "block_fp": fp, "block_fn": fn,
            "silent_wrong_plans": sum(r["silent_wrong_plan"] for r in rows),
            "plans_issued": len(issued),
            "max_abs_plan_err_ms": (max(r["plan_max_err_ms"] for r in issued)
                                    if issued else None),
            "max_abs_plan_end_err_ms": (
                max(abs(r["plan_end_err_ms"]) for r in issued)
                if issued else None),
        },
        "limits": [
            "مولّد موسوم حتمي لا خام كاميرتين حقيقيتين؛ منحنيات "
            "معادلات معلنة لا drift حراري/بطارية حقيقي",
            "نوافذ قياس 9 عبر المدة: تذبذب أسرع من تباعد النوافذ قد "
            "يتنكّر (aliasing) — حدّه انهيار ارتباط النافذة نظريًا، "
            "unverified بهذا الـbenchmark",
            "الحجب المحافظ لحالة خفيفة آمن لا نجاح تعويض؛ التعويض "
            "الفعلي لغير الخطي غير مدّعى ولا منفذ",
            "كل خطة pending_approval وapplied=False؛ لا مراجعة بشرية "
            "ولا فحص هاتف؛ غير جاهز لاعتماد نشر بهذا وحده",
        ],
    }
    result["ok"] = bool(all(r["ok"] for r in rows)
                        and result["disabled_without_opt_in"]["ok"]
                        and fp == 0 and fn == 0)
    return result


def format_result(result):
    lines = [
        "Benchmark بند 05 drift غير خطي — مولّد موسوم حتمي",
        f"بذرة أساسية {BASE_SEED}؛ عتبات معلنة قبل التشغيل: أقصى خطأ "
        f"خطة صادرة ≤{PLAN_MAX_ERR_MS:g}ms (ربع فريم 25fps) على المدة "
        "كلها، انحراف عن أفضل خط >10ms يُحجب، حجب fp=fn=0، applied=False",
    ]
    for c in result["cases"]:
        lines.append(
            f"{'✓' if c['ok'] else '✗'} {c['case']}: متوقع {c['expected']}، "
            f"حالة {c['status']}، مقاس {c['measured_ppm']}ppm، انحراف "
            f"أفضل خط {c['best_linear_dev_ms']}ms، أقصى خطأ خطة "
            f"{c['plan_max_err_ms']}ms (نهاية {c['plan_end_err_ms']}ms)، "
            f"بقايا RMS {c['residual_rms_ms']}ms، أقصى بقايا موثوقة "
            f"{c['max_trusted_residual_ms']}ms، داخلون "
            f"{c['inlier_fraction']}، ثقة {c['confidence']}"
            + (f" أسباب حجب: {'; '.join(c['blocked_reasons'])}"
               if c["blocked_reasons"] else ""))
    s = result["scores"]
    lines.append(
        f"النتيجة: {s['cases_ok']}/{s['cases']} حالة، حجب fp={s['block_fp']} "
        f"fn={s['block_fn']}، خطط صامتة خاطئة={s['silent_wrong_plans']}، "
        f"خطط صادرة={s['plans_issued']} أقصى خطأها "
        f"{s['max_abs_plan_err_ms']}ms (نهاية {s['max_abs_plan_end_err_ms']}ms)، "
        f"ok={result['ok']} applied=False")
    lines += [f"حد: {x}" for x in result["limits"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Benchmark drift غير خطي 05 على مولّد موسوم")
    p.add_argument("--out-prefix", default=os.path.join(
        HERE, "benchmark-تعويض-drift-غير-خطي-05"))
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
