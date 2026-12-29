#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark بند 05 «تعويض drift» — مولّد موسوم حتمي ببذرة ثابتة
================================================================
الحد المقاس: وحدة المزامنة إزاحة عالمية واحدة بلا تعويض drift،
فانحراف ساعة الكاميرا الأخرى يترك باقي نهاية = ppm×المدة
(500ppm×60ث=30ms). هذا الـbenchmark يقيس إغلاقه في
تعويض-drift-مزامنة-05.py (opt-in صريح) على إشارات مولّدة
معلومة drift بالبناء: 0 و±20 و±50 و±100 و±500ppm على مدد
واقعية (60–180ث)، مع ضجيج وصدى واختلاف مستوى، وحالات حجب
متوقعة (drift متطرف 5000ppm، إشارة غير متطابقة، مدة قصيرة
12ث)، وخطة معلنة كاذبة.

عتبات معلنة أدناه قبل أي تشغيل لهذا الملف (THRESHOLDS) ولا
تُضبط على النتائج بعد رؤيتها:
 * خطأ ppm ≤ max(5ppm، 5% من الحقيقي).
 * خطأ إزاحة نهاية المدة بعد التعويض ≤10ms (ربع فريم 25fps،
   عتبة benchmark المزامنة القائم نفسها)؛ قبل التعويض يُقاس
   ويُعلن (إزاحة عالمية واحدة ضد إزاحة النهاية الحقيقية).
 * حجب: fp (حجب خطة كان يجب إصدارها) وfn (إصدار خطة كان يجب
   حجبها — الأخطر) كلاهما صفر في هذا المولّد.
 * كل خطة pending_approval وapplied=False؛ بلا opt-in لا خطة.
النتيجة قياس واقتراح: ربط المنسق في برنامج.py لم يُلمس هنا،
ولا فرض افتراضي ولا نشر ولا حذف.

حد صادق: مولّد موسوم لا خام كاميرتين حقيقيتين (ميكروفونات/
غرفة/كو덱/drift حراري غير خطي غير ممثلة)؛ القبول الحقيقي
يحتاج خامًا موسومًا ومراجعة بشرية وفحص هاتف.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import struct
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------
# عتبات وبذور معلنة قبل التشغيل — لا تُضبط على النتائج بعد رؤيتها.
# ------------------------------------------------------------------
BASE_SEED = 20261221
SR = 16000
FPS = 25.0
REF_START_S = 20.0
PPM_ERR_ABS = 5.0
PPM_ERR_REL = 0.05
END_ERR_AFTER_MS = 10.0      # ربع فريم عند 25fps (عتبة القائم)
THRESHOLDS = {
    "ppm_err_abs": PPM_ERR_ABS, "ppm_err_rel": PPM_ERR_REL,
    "end_err_after_ms": END_ERR_AFTER_MS,
    "block_fp_max": 0, "block_fn_max": 0,
    "base_seed": BASE_SEED, "declared_before_run": True,
    "applied": False,
}


def _load_drift():
    spec = importlib.util.spec_from_file_location(
        "drift05_benchmark", os.path.join(HERE, "تعويض-drift-مزامنة-05.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["drift05_benchmark"] = mod
    spec.loader.exec_module(mod)
    return mod


drift05 = _load_drift()


def _movavg(x, k):
    c = np.concatenate([[0.0], np.cumsum(x)])
    y = (c[k:] - c[:-k]) / k
    return np.pad(y, (k // 2, len(x) - len(y) - k // 2), mode="edge")


def make_base(seed=BASE_SEED, seconds=420):
    """خط أساسي حتمي: ضجيج منعّم بمغلف نبضات (نمط benchmark القائم)."""
    rng = np.random.default_rng(seed)
    n = seconds * SR
    base = _movavg(rng.normal(0, 1, n), 6)
    block = SR * 18 // 100
    blocks = rng.choice([0.05, 0.3, 1.0, 1.0, 0.6], size=n // block + 2)
    env = _movavg(np.repeat(blocks, block)[:n], SR // 50)
    base = base * env
    return base / np.max(np.abs(base)) * 0.7


BASE = make_base()
_IDX = np.arange(len(BASE))
OTHER_BASE = make_base(seed=BASE_SEED + 777)   # إشارة غير متطابقة للحجب
_OTHER_IDX = np.arange(len(OTHER_BASE))


def segment(start_s, dur_s, gain=1.0, snr_db=None, seed=1, drift_ppm=0.0,
            echo=False, unrelated=False):
    """مقطع موسوم؛ drift>0 = ساعة الأخرى أسرع فتكبر الإزاحة مع الزمن."""
    base, idx_all = (OTHER_BASE, _OTHER_IDX) if unrelated else (BASE, _IDX)
    n = int(round(dur_s * SR))
    idx = start_s * SR + np.arange(n) * (1.0 + drift_ppm * 1e-6)
    sig = np.interp(idx, idx_all, base) * gain
    if echo:
        d = int(0.08 * SR)
        sig = sig.copy()
        sig[d:] += 0.5 * sig[:-d]
    if snr_db is not None:
        rms = float(np.sqrt(np.mean(sig ** 2)))
        sig = sig + np.random.default_rng(seed).normal(
            0, rms * 10 ** (-snr_db / 20.0), n)
    return sig


def write_wav(path, sig):
    pcm = np.clip(sig, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(struct.pack("<%dh" % len(pcm),
                                  *(pcm * 30000).astype(np.int16)))


# جدول الحالات: الحقيقة الموسومة وبذور الضجيج معلنة قبل التشغيل.
# expected: plan = خطة pending متوقعة؛ blocked = حجب آمن متوقع.
CASES = [
    dict(name="drift_0_60s", ppm=0, dur=60, off=0.64, expected="plan"),
    dict(name="drift_+20_180s", ppm=20, dur=180, off=0.64, expected="plan"),
    dict(name="drift_-20_180s", ppm=-20, dur=180, off=-0.52, expected="plan"),
    dict(name="drift_+50_120s", ppm=50, dur=120, off=0.64, expected="plan"),
    dict(name="drift_-50_120s_noise0", ppm=-50, dur=120, off=0.41,
         expected="plan", ref=dict(snr_db=0, seed=31),
         oth=dict(snr_db=0, seed=32)),
    dict(name="drift_+100_60s_echo", ppm=100, dur=60, off=0.73,
         expected="plan", oth=dict(echo=True)),
    dict(name="drift_-100_60s_gainlow", ppm=-100, dur=60, off=0.58,
         expected="plan", oth=dict(gain=0.05, snr_db=20, seed=33)),
    dict(name="drift_+500_60s", ppm=500, dur=60, off=0.64, expected="plan"),
    dict(name="drift_-500_60s_noise10", ppm=-500, dur=60, off=-0.47,
         expected="plan", ref=dict(snr_db=10, seed=34),
         oth=dict(snr_db=10, seed=35)),
    dict(name="drift_+100_120s_noise-5", ppm=100, dur=120, off=0.64,
         expected="plan", ref=dict(snr_db=-5, seed=36),
         oth=dict(snr_db=-5, seed=37)),
    dict(name="blocked_extreme_+5000_60s", ppm=5000, dur=60, off=0.64,
         expected="blocked"),
    dict(name="blocked_unrelated_60s", ppm=0, dur=60, off=0.64,
         expected="blocked", oth=dict(unrelated=True)),
    dict(name="blocked_short_+100_12s", ppm=100, dur=12, off=0.64,
         expected="blocked"),
]


def run_case(td, case):
    ref_sig = segment(REF_START_S, case["dur"], **case.get("ref", {}))
    oth_kw = dict(case.get("oth", {}))
    oth_sig = segment(REF_START_S + case["off"], case["dur"],
                      drift_ppm=case["ppm"], **oth_kw)
    ref_p = os.path.join(td, case["name"] + "_ref.wav")
    oth_p = os.path.join(td, case["name"] + "_oth.wav")
    write_wav(ref_p, ref_sig)
    write_wav(oth_p, oth_sig)
    est = drift05.estimate_drift(ref_p, oth_p, opt_in=True, fps=FPS)
    true_end_s = case["off"] + case["ppm"] * 1e-6 * case["dur"]
    end_before_ms = (est["global_offset_s"] - true_end_s) * 1000.0
    if est["plan"] is not None:
        end_after_ms = (est["plan"]["offset_end_s"] - true_end_s) * 1000.0
    else:
        end_after_ms = None
    ppm_err = (est["drift_ppm"] - case["ppm"]
               if est["drift_ppm"] is not None else None)
    ppm_tol = max(PPM_ERR_ABS, PPM_ERR_REL * abs(case["ppm"]))
    blocked = est["status"] == "blocked"
    if case["expected"] == "plan":
        ok = (not blocked and ppm_err is not None
              and abs(ppm_err) <= ppm_tol
              and end_after_ms is not None
              and abs(end_after_ms) <= END_ERR_AFTER_MS
              and est["plan"]["applied"] is False
              and est["plan"]["status"] == "pending_approval")
    else:
        ok = blocked and est["plan"] is None and est["applied"] is False
    return {"case": case["name"], "true_ppm": case["ppm"],
            "duration_s": case["dur"], "expected": case["expected"],
            "status": est["status"], "measured_ppm": est["drift_ppm"],
            "ppm_err": round(ppm_err, 3) if ppm_err is not None else None,
            "ppm_tol": ppm_tol,
            "end_err_before_ms": round(end_before_ms, 3),
            "end_err_after_ms": (round(end_after_ms, 3)
                                 if end_after_ms is not None else None),
            "confidence": est["confidence"],
            "residual_rms_ms": est["residual_rms_ms"],
            "inlier_fraction": est["inlier_fraction"],
            "blocked_reasons": est["blocked_reasons"],
            "ref_p": ref_p, "oth_p": oth_p, "ok": bool(ok)}


def run_benchmark(workdir=None):
    if workdir is not None:
        return _run_benchmark_in(workdir)
    # مجلد مؤقت يُنظَّف دائمًا (كان يتسرب ~71MB wav لكل تشغيل)
    with tempfile.TemporaryDirectory(prefix="drift05-bench-") as td:
        return _run_benchmark_in(td)


def _run_benchmark_in(td):
    rows = [run_case(td, c) for c in CASES]
    # خطة معلنة كاذبة: حقيقي +50ppm (حالة drift_+50_120s) يُعلن +500
    src = next(r for r in rows if r["case"] == "drift_+50_120s")
    lie = drift05.check_declared_plan(src["ref_p"], src["oth_p"], 500.0,
                                      opt_in=True)
    honest = drift05.check_declared_plan(src["ref_p"], src["oth_p"], 50.0,
                                         opt_in=True)
    declared = {"case": "declared_plan_false_+500_vs_true_+50",
                "declared_ppm": 500.0, "measured_ppm": lie["measured_ppm"],
                "declared_lie": lie["declared_lie"],
                "honest_declared_ppm": 50.0,
                "honest_declared_lie": honest["declared_lie"],
                "ok": bool(lie["declared_lie"] is True
                           and honest["declared_lie"] is False
                           and lie["applied"] is False)}
    # بلا opt-in: لا خطة ولا لمس ملفات (مسارات غير موجودة أصلًا)
    disabled = drift05.estimate_drift("/nonexistent/ref.wav",
                                      "/nonexistent/oth.wav")
    fp = sum(1 for r in rows if r["expected"] == "plan"
             and r["status"] == "blocked")
    fn = sum(1 for r in rows if r["expected"] == "blocked"
             and r["status"] != "blocked")
    plan_rows = [r for r in rows if r["expected"] == "plan"]
    result = {
        "benchmark": "تعويض-drift-05", "thresholds": THRESHOLDS,
        "cases": [{k: v for k, v in r.items()
                   if k not in ("ref_p", "oth_p")} for r in rows],
        "declared_case": declared,
        "disabled_without_opt_in": {
            "status": disabled["status"], "plan": disabled["plan"],
            "applied": disabled["applied"],
            "ok": disabled["status"] == "disabled_opt_in_required"
            and disabled["plan"] is None},
        "scores": {
            "cases_ok": sum(r["ok"] for r in rows), "cases": len(rows),
            "block_fp": fp, "block_fn": fn,
            "max_abs_ppm_err_plan": max(abs(r["ppm_err"]) for r in plan_rows
                                        if r["ppm_err"] is not None),
            "max_abs_end_err_after_ms": max(
                abs(r["end_err_after_ms"]) for r in plan_rows
                if r["end_err_after_ms"] is not None),
            "max_abs_end_err_before_ms": max(
                abs(r["end_err_before_ms"]) for r in plan_rows),
        },
        "limits": [
            "مولّد موسوم حتمي لا خام كاميرتين حقيقيتين؛ لا يثبت أداءً "
            "على خام حقيقي (ميكروفونات/غرفة/كو덱)",
            "drift غير خطي غير ممثل في هذا المولّد؛ برهانه في "
            "benchmark-تعويض-drift-غير-خطي-05.py (حجب fail-closed "
            "بحارس النافذة الموثوقة)، وaliasing أسرع من النوافذ "
            "unverified",
            "الخطة pending_approval وapplied=False؛ ربط المنسق في "
            "برنامج.py وتطبيقها على مشروع لم يُلمس هنا",
            "لا مراجعة بشرية ولا فحص هاتف؛ غير جاهز لاعتماد نشر بهذا وحده",
        ],
    }
    result["ok"] = bool(all(r["ok"] for r in rows) and declared["ok"]
                        and result["disabled_without_opt_in"]["ok"]
                        and fp == 0 and fn == 0)
    return result


def format_result(result):
    lines = [
        "Benchmark بند 05 تعويض drift — مولّد موسوم حتمي",
        f"بذرة أساسية {BASE_SEED}؛ عتبات معلنة قبل التشغيل: خطأ ppm "
        f"≤max({PPM_ERR_ABS:g}, {PPM_ERR_REL:.0%})، خطأ نهاية بعد "
        f"التعويض ≤{END_ERR_AFTER_MS:g}ms، حجب fp=fn=0، applied=False",
    ]
    for c in result["cases"]:
        lines.append(
            f"{'✓' if c['ok'] else '✗'} {c['case']}: حقيقي "
            f"{c['true_ppm']:+g}ppm/{c['duration_s']}ث، مقاس "
            f"{c['measured_ppm']}ppm (خطأ {c['ppm_err']})، نهاية قبل "
            f"{c['end_err_before_ms']:+.2f}ms بعد "
            f"{c['end_err_after_ms']}ms، حالة {c['status']} "
            f"(متوقع {c['expected']}) ثقة {c['confidence']}"
            + (f" أسباب حجب: {'; '.join(c['blocked_reasons'])}"
               if c["blocked_reasons"] else ""))
    d = result["declared_case"]
    lines.append(
        f"{'✓' if d['ok'] else '✗'} {d['case']}: معلن "
        f"{d['declared_ppm']:+g}ppm مقاس {d['measured_ppm']} "
        f"declared_lie={d['declared_lie']}؛ معلن صادق "
        f"{d['honest_declared_ppm']:+g} lie={d['honest_declared_lie']}")
    s = result["scores"]
    lines.append(
        f"النتيجة: {s['cases_ok']}/{s['cases']} حالة، حجب fp={s['block_fp']} "
        f"fn={s['block_fn']}، أقصى |خطأ ppm|={s['max_abs_ppm_err_plan']}، "
        f"أقصى |نهاية بعد|={s['max_abs_end_err_after_ms']}ms "
        f"(قبل {s['max_abs_end_err_before_ms']}ms)، ok={result['ok']} "
        "applied=False")
    lines += [f"حد: {x}" for x in result["limits"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Benchmark تعويض drift 05 على مولّد موسوم")
    p.add_argument("--out-prefix", default=os.path.join(
        HERE, "benchmark-تعويض-drift-05"))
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
