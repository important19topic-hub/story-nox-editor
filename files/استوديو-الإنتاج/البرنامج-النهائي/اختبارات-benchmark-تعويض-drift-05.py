#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark بند 05 «تعويض drift» على مولّد موسوم.

تتحقق أن العتبات معلنة قبل التشغيل، وأن القدرة opt-in صريحة
(بلا opt-in لا خطة ولا لمس ملفات، وauto_apply مرفوض)، وأن سلوك
مزامنة-كاميرات-05.py الافتراضي بلا مفتاح drift حرفيًا، وأن
الانحدار القوي يرفض شاذًا، وأن رياضيات خطة atempo/setpts صحيحة
الإشارة، وأن الـbenchmark كاملًا 13/13 بحجب fp=fn=0 وخطة معلنة
كاذبة مكشوفة، وأن الوحدتين الجديدتين مسجلتان في REGISTRY
المذكرة المعمارية (غير مصنفة = صفر لهما).
التشغيل: python3 اختبارات-benchmark-تعويض-drift-05.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


bench = load("drift05_benchmark_tests", "benchmark-تعويض-drift-05.py")
drift05 = bench.drift05
sync05 = load("sync05_drift_tests", "مزامنة-كاميرات-05.py")
arch01 = load("arch01_drift_tests", "مذكرة-معمارية-01.py")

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
check("عتبات benchmark معلنة قبل التشغيل وapplied=False",
      bench.THRESHOLDS["declared_before_run"] is True
      and bench.THRESHOLDS["applied"] is False
      and bench.PPM_ERR_ABS == 5.0 and bench.PPM_ERR_REL == 0.05
      and bench.END_ERR_AFTER_MS == 10.0
      and bench.BASE_SEED == 20261221)
check("حالات drift المعلنة تغطي 0 و±20 و±50 و±100 و±500",
      {0, 20, -20, 50, -50, 100, -100, 500, -500}
      <= {c["ppm"] for c in bench.CASES if c["expected"] == "plan"})

# ------------------------------------------------ opt-in صريح فقط
dis = drift05.estimate_drift("/nonexistent/ref.wav", "/nonexistent/oth.wav")
check("بلا opt-in: معطّلة بلا خطة وبلا لمس ملفات (مسارات غير موجودة)",
      dis["status"] == "disabled_opt_in_required" and dis["plan"] is None
      and dis["applied"] is False and dis["enabled"] is False)
dis2 = drift05.estimate_drift("/nonexistent/a.wav", "/nonexistent/b.wav",
                              opt_in="yes")
check("opt-in غير True حرفيًا لا يفعّل (لا فرض ضمني)",
      dis2["status"] == "disabled_opt_in_required")
hr = drift05.handle_request({"reference": "x", "other": "y",
                             "drift_compensation": True, "auto_apply": True})
check("auto_apply مرفوض صراحة في تعويض drift", hr["status"] == 400,
      hr.get("error", ""))
hr2 = drift05.handle_request({"reference": "/nonexistent/a.wav",
                              "other": "/nonexistent/b.wav"})
check("handle_request بلا drift_compensation يعيد معطّلة لا خطأ ملف",
      hr2["status"] == 200
      and hr2["report"]["status"] == "disabled_opt_in_required")
cli = subprocess.run([sys.executable,
                      os.path.join(HERE, "تعويض-drift-مزامنة-05.py"),
                      "/nonexistent/a.wav", "/nonexistent/b.wav"],
                     capture_output=True, text=True)
check("CLI بلا --opt-in معطّلة وخروج 1 بلا لمس ملفات",
      cli.returncode == 1
      and json.loads(cli.stdout)["status"] == "disabled_opt_in_required",
      cli.stdout + cli.stderr)

# ------------------------------------------------ انحدار قوي ورفض شاذات
pts = [{"t_s": float(t), "offset_s": 0.64 + 100e-6 * t,
        "confidence": 0.9, "nc_center": 0.9} for t in range(0, 61, 10)]
pts[3]["offset_s"] += 0.080     # شاذ 80ms (صدى/قمة خاطئة)
fit = drift05._robust_fit(pts)
check("انحدار قوي يرفض شاذ 80ms ويستعيد 100ppm",
      fit is not None and abs(fit["ppm"] - 100.0) <= 5.0
      and not fit["inlier"][3] and fit["inlier"].sum() == 6,
      f"ppm={fit['ppm'] if fit else None}")

# ------------------------------------------------ رياضيات الخطة وإشارتها
plan = drift05.compensation_plan(500.0, 0.64, 60.0)
check("خطة +500ppm: atempo يبطئ وsetpts يمدد ونهاية 0.67ث",
      abs(plan["audio_atempo"] - 1 / 1.0005) < 1e-8
      and abs(plan["video_setpts_factor"] - 1.0005) < 1e-8
      and abs(plan["offset_end_s"] - 0.67) < 1e-9
      and plan["status"] == "pending_approval"
      and plan["applied"] is False
      and plan["requires_human_approval"] is True
      and len(plan["variable_offset_table"]) == 5)
plan_neg = drift05.compensation_plan(-500.0, 0.64, 60.0)
check("خطة -500ppm معكوسة الإشارة",
      plan_neg["audio_atempo"] > 1.0
      and plan_neg["video_setpts_factor"] < 1.0
      and abs(plan_neg["offset_end_s"] - 0.61) < 1e-9)

# --------------------------------------- سلوك المزامنة القائم بلا opt-in
with tempfile.TemporaryDirectory() as td:
    ref_p = os.path.join(td, "ref.wav")
    oth_p = os.path.join(td, "oth.wav")
    bench.write_wav(ref_p, bench.segment(bench.REF_START_S, 60))
    bench.write_wav(oth_p, bench.segment(bench.REF_START_S + 0.64, 60,
                                         drift_ppm=100))
    rep_default = sync05.sync_cameras(ref_p, [oth_p], fps=25.0)
    rep_explicit_off = sync05.sync_cameras(ref_p, [oth_p], fps=25.0,
                                           drift_compensation=False)
    check("مزامنة افتراضية بلا مفتاح drift والتقرير مطابق لصريح الإيقاف",
          "تعويض_drift" not in rep_default["نتائج"][0]
          and rep_default == rep_explicit_off
          and rep_default["خطة_وضع"]["applied"] is False)
    rep_on = sync05.sync_cameras(ref_p, [oth_p], fps=25.0,
                                 drift_compensation=True)
    d = rep_on["نتائج"][0]["تعويض_drift"]
    check("opt-in في المزامنة: خطة drift pending قرب +100ppm",
          d["status"] == "pending_approval" and d["applied"] is False
          and abs(d["drift_ppm"] - 100.0) <= max(5.0, 5.0)
          and d["plan"]["applied"] is False
          and rep_on["خطة_وضع"]["applied"] is False,
          f"ppm={d['drift_ppm']} status={d['status']}")
    hr3 = sync05.handle_request({"reference": ref_p, "others": [oth_p],
                                 "auto_apply": True,
                                 "drift_compensation": True})
    check("auto_apply مرفوض في المزامنة حتى مع opt-in drift",
          hr3["status"] == 400, hr3.get("error", ""))

# ------------------------------------------------ benchmark كاملًا
result = bench.run_benchmark()
s = result["scores"]
check("benchmark تعويض drift كامل ناجح",
      result["ok"] is True and s["cases_ok"] == s["cases"] == 13,
      f"{s['cases_ok']}/{s['cases']}")
check("حجب fp=fn=0 في المولّد الموسوم",
      s["block_fp"] == 0 and s["block_fn"] == 0, str(s))
check("أقصى خطأ نهاية بعد التعويض داخل ربع فريم وقبل أكبر منه",
      s["max_abs_end_err_after_ms"] <= bench.END_ERR_AFTER_MS
      and s["max_abs_end_err_before_ms"] > s["max_abs_end_err_after_ms"],
      str(s))
check("خطة معلنة كاذبة مكشوفة والصادقة مقبولة",
      result["declared_case"]["ok"] is True
      and result["declared_case"]["declared_lie"] is True
      and result["declared_case"]["honest_declared_lie"] is False)
check("كل حالات الخطة pending وapplied=False والمحجوبة بلا خطة",
      all(c["status"] == "pending_approval"
          for c in result["cases"] if c["expected"] == "plan")
      and all(c["status"] == "blocked" and c["blocked_reasons"]
              for c in result["cases"] if c["expected"] == "blocked"))

# ------------------------------------------------ تسجيل معماري
check("الوحدتان الجديدتان في REGISTRY المذكرة",
      "تعويض-drift-مزامنة-05.py" in arch01.REGISTRY
      and "benchmark-تعويض-drift-05.py" in arch01.REGISTRY)
scan = arch01.scan()
ours = [m for m in scan["modules"]
        if m["module"] in ("تعويض-drift-مزامنة-05.py",
                           "benchmark-تعويض-drift-05.py")]
check("مسح المذكرة: الوحدتان مصنفتان ومقترنتان باختبار",
      len(ours) == 2
      and all(m["layer"] != "غير مصنفة" for m in ours)
      and all(m["paired_tests"] for m in ours),
      str([(m["module"], m["layer"], m["paired_tests"]) for m in ours]))
print(f"غير مصنفة إجمالًا وقت الاختبار: {scan['unclassified']}")

print(f"\nbenchmark-تعويض-drift-05: {passed} ناجح، {failed} فاشل")
sys.exit(0 if failed == 0 else 1)
