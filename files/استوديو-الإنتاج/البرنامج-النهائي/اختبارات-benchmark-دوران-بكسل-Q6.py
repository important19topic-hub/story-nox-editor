#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات benchmark بند Q6 «دوران من البكسل» على مولّد موسوم.

تتحقق أن العتبات معلنة قبل التشغيل وأن حد الدوران 5°/ث مقترح
بانتظار تأكيد لا حد Q6Config قائم (لا حقل دوران في Q6Config
أصلًا)، وأن مقدّر الزاوية دقيق على زوايا معلومة بإشارة موثقة
ونافذة القطع غير قابلة للقياس وزوم/بان صافيان يقرآن صفرًا،
وأن الـbenchmark يفرّق الدوران الملتزم من السريع (موجب/سالب/
عمودي/مع زوم/CRF32) بلا حجب دوران كاذب على زوم أو بان صافٍ
أو ثبات أو قطع، وأن خطة معلنة كاذبة تُكشف عند فرض الحد صراحة
وتُعلن declared_lie_rotation بلا فرض، وأن CLI لا يفرض الحد
المقترح افتراضيًا (--enforce-rotation/--rotation-only صراحة)،
وأن check_video_zoom بقي حكمه زومًا فقط توافقًا مع القانوني مع
حقول دوران مرفقة (ربط التصدير عند المنسق).
التشغيل: python3 اختبارات-benchmark-دوران-بكسل-Q6.py"""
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


bench = load("q6_rotation_benchmark", "benchmark-دوران-بكسل-Q6.py")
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
check("لا حد/حقل دوران في Q6Config القائم — الحد مقترح لا قائم",
      not re.search(r"rotat|دوران", plan_src)
      and bench.ROT_LIMIT_DEG_S
      == q6px.PROPOSED_MAX_ROTATION_RATE_DEG_S == 5.0
      and bench.ROT_LIMIT_STATUS
      == q6px.ROTATION_LIMIT_STATUS
      == "proposed_awaiting_confirmation")
check("THRESHOLDS معلنة قبل التشغيل وapplied=False",
      bench.THRESHOLDS["declared_before_run"] is True
      and bench.THRESHOLDS["applied"] is False)


# ------------------------------------------------ مقدّر زاوية معلومة
def texture(seed, size=1600):
    rng = np.random.default_rng(seed)
    img = Image.new("L", (size, size), 40)
    d = ImageDraw.Draw(img)
    for i in range(1400):
        x, y = rng.integers(0, size - 30, 2)
        w, h = rng.integers(8, 120, 2)
        (d.rectangle if i % 3 else d.ellipse)(
            [x, y, x + w, y + h], fill=int(rng.integers(50, 255)))
    for _ in range(150):
        x, y = rng.integers(0, size - 60, 2)
        d.line([x, y, x + rng.integers(-200, 200),
                y + rng.integers(-200, 200)],
               fill=int(rng.integers(150, 255)), width=3)
    return img


src, src2 = texture(7), texture(99)


def frame(angle_pil_ccw, scale=1.0, cx=800, cy=800):
    """PIL rotate موجب = محتوى عكس عقارب الساعة = rotation_deg موجب."""
    im = src.rotate(angle_pil_ccw, resample=Image.BILINEAR,
                    center=(800, 800))
    w, h = int(320 / scale), int(180 / scale)
    return np.array(
        im.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w,
                 cy - h // 2 + h)).resize((320, 180)), dtype=float)


base = frame(0)
for ang in (2.5, -3.0, 5.0, -7.5, 10.0):
    est = q6px.estimate_rotation(base, frame(ang))
    check(f"زاوية معلومة {ang:+}° مقاسة بدقة واصطلاح إشارة موثق",
          abs(est["rotation_deg"] - ang) <= bench.ANGLE_TOL_DEG
          and est["confidence"] >= q6px.DEFAULT_MIN_ROTATION_CONFIDENCE
          and est["peak"] >= q6px.DEFAULT_MIN_ROTATION_PEAK,
          str(est))
zoom_only = q6px.estimate_rotation(base, frame(0, scale=1.05))
check("زوم صافٍ لا يُقرأ دورانًا",
      abs(zoom_only["rotation_deg"]) <= bench.ANGLE_TOL_DEG
      and zoom_only["confidence"]
      >= q6px.DEFAULT_MIN_ROTATION_CONFIDENCE, str(zoom_only))
pan_only = q6px.estimate_rotation(base, frame(0, cx=830, cy=790))
check("بان صافٍ لا يُقرأ دورانًا",
      abs(pan_only["rotation_deg"]) <= bench.ANGLE_TOL_DEG
      and pan_only["confidence"]
      >= q6px.DEFAULT_MIN_ROTATION_CONFIDENCE, str(pan_only))
blank = q6px.estimate_rotation(np.full((180, 320), 128.0),
                               np.full((180, 320), 128.0))
check("فريم فارغ دوران ثقة وقمة صفر", blank["confidence"] == 0.0
      and blank["peak"] == 0.0, str(blank))
cut = q6px.estimate_rotation(
    base, np.array(src2.crop((640, 710, 960, 890)), dtype=float))
check("نافذة قطع مشهد غير قابلة لقياس الدوران لا دوران كاذب",
      cut["confidence"] < q6px.DEFAULT_MIN_ROTATION_CONFIDENCE
      or cut["peak"] < q6px.DEFAULT_MIN_ROTATION_PEAK, str(cut))


# ------------------------------------------------ الـbenchmark الموسوم
res = bench.run_benchmark()
print("SCORES:", json.dumps(res["scores"], ensure_ascii=False))
by_name = {c["case"]: c for c in res["cases"]}
check("benchmark كامل ok وapplied=False",
      res["ok"] and res["applied"] is False
      and res["scores"]["cases_ok"] == res["scores"]["cases"] == 13,
      json.dumps(res["scores"], ensure_ascii=False))
check("معدل دوران ضمن التسامح المعلن في كل حالات الدوران",
      res["scores"]["rotation_rate_within_tol"]
      == res["scores"]["rotation_rate_cases"] == 7,
      json.dumps(res["scores"], ensure_ascii=False))
check("fp=0 وfn=0 على مناطق التصنيف المعلنة",
      res["scores"]["false_positives"] == 0
      and res["scores"]["false_negatives"] == 0,
      json.dumps(res["scores"], ensure_ascii=False))
for name, verdict in (("rot+2", "pass"), ("rot+3", "pass"),
                      ("rot-8", "blocked"), ("rot+10", "blocked"),
                      ("rot+16-crf32", "blocked"),
                      ("rot-vertical+10", "blocked"),
                      ("rot8-plus-zoom-slow", "blocked"),
                      ("zoom-slow-only", "pass"),
                      ("static", "pass"),
                      ("cuts-over-static", "pass"),
                      ("blank", "unverifiable")):
    c = by_name[name]
    check(f"حالة {name}: حكم دوران {verdict} بمعدل مقاس "
          f"{c['peak_rotation_rate_deg_s']}°/ث",
          c["rotation_verdict"] == verdict and c["ok"], str(c))
check("إشارة الدوران عكس اتجاه ffmpeg الموثق (موجب ffmpeg = سالب هنا)",
      by_name["rot+10"]["signed_peak_rotation_deg"] < 0
      and by_name["rot-8"]["signed_peak_rotation_deg"] > 0,
      f"rot+10={by_name['rot+10']['signed_peak_rotation_deg']} "
      f"rot-8={by_name['rot-8']['signed_peak_rotation_deg']}")
check("زوم سريع صافٍ يُحجب بالزوم لا بدوران كاذب",
      by_name["zoom-fast-only"]["zoom_verdict"] == "blocked"
      and by_name["zoom-fast-only"]["rotation_verdict"] == "pass"
      and by_name["zoom-fast-only"]["peak_rotation_rate_deg_s"]
      <= bench.NO_ROT_MAX_DEG_S, str(by_name["zoom-fast-only"]))
check("بان سريع صافٍ يُحجب بالبان لا بدوران كاذب",
      by_name["pan-fast-only"]["pan_verdict"] == "blocked"
      and by_name["pan-fast-only"]["rotation_verdict"] == "pass"
      and by_name["pan-fast-only"]["peak_rotation_rate_deg_s"]
      <= bench.NO_ROT_MAX_DEG_S, str(by_name["pan-fast-only"]))
check("نوافذ القطع مستبعدة من قياس الدوران لا مقروءة دورانًا",
      by_name["cuts-over-static"]["checks"]["cut_windows_excluded"]
      and by_name["cuts-over-static"]["peak_rotation_rate_deg_s"]
      <= bench.NO_ROT_MAX_DEG_S, str(by_name["cuts-over-static"]))
d = res["declared_case"]
check("خطة بان بطيئة معلنة ومنفذة دوران 8°/ث: declared_lie "
      "مكشوفة عند الفرض ومعلنة بلا فرض",
      d["ok"] and d["declared_plan_ok"]
      and d["declared_lie_rotation"] and d["declared_lie_enforced"]
      and d["declared_lie_rotation_unenforced"]
      and d["rotation_limit_status"]
      == "proposed_awaiting_confirmation", str(d))

# ------------------------------------------------ CLI وبوابة وتوافق قانوني
workdir = res["workdir"]
try:
    cli = [sys.executable, os.path.join(HERE, "فحص-زوم-بكسل-Q6.py")]
    fast = os.path.join(workdir, "rot-8.mp4")
    slow = os.path.join(workdir, "rot+2.mp4")
    r_default = subprocess.run(cli + [fast], capture_output=True,
                               text=True)
    r_enforced = subprocess.run(cli + [fast, "--enforce-rotation"],
                                capture_output=True, text=True)
    r_rot_only = subprocess.run(cli + [fast, "--rotation-only"],
                                capture_output=True, text=True)
    r_slow = subprocess.run(
        cli + [slow, "--enforce-rotation"], capture_output=True,
        text=True)
    check("CLI دوران سريع: افتراضي بلا فرض صامت للحد المقترح، "
          "--enforce-rotation و--rotation-only خروج 2، بطيء خروج 0",
          r_enforced.returncode == 2
          and "blocked" in r_enforced.stdout
          and "دوران" in r_enforced.stdout
          and "proposed_awaiting_confirmation" in r_default.stdout
          and "غير مفروض" in r_default.stdout
          and r_rot_only.returncode == 2
          and r_slow.returncode == 0,
          f"default={r_default.returncode} "
          f"enforced={r_enforced.returncode} "
          f"rot_only={r_rot_only.returncode} slow={r_slow.returncode}")
    try:
        q6px.assert_video_rotation(fast)
        check("assert_video_rotation يرفع عند دوران سريع", False)
    except q6px.Q6PixelRejected as e:
        check("assert_video_rotation يرفع عند دوران سريع",
              e.report["rotation_verdict"] == "blocked"
              and e.report["peak_rotation_rate_deg_s"] > 5.0
              and e.report["rotation_limit_status"]
              == "proposed_awaiting_confirmation")
    check("assert_video_rotation يمر بدوران ملتزم",
          q6px.assert_video_rotation(slow)["verdict"] == "pass")
    camera_default = q6px.check_video_camera(fast)
    check("check_video_camera افتراضيًا يقيس الدوران ويعلن حكمه "
          "وحالة الحد بلا إدخاله الحكم الكلي",
          camera_default["rotation_verdict"] == "blocked"
          and camera_default["rotation_enforced"] is False
          and camera_default["rotation_limit_status"]
          == "proposed_awaiting_confirmation"
          and camera_default["verdict"]
          == by_name["rot-8"]["verdict_no_enforce"],
          f"verdict={camera_default['verdict']} "
          f"rotation={camera_default['rotation_verdict']}")
    zoom_only = q6px.check_video_zoom(fast)
    check("توافق قانوني: check_video_zoom حكمه زوم فقط وحقول "
          "الدوران مرفقة مقاسة (ربط التصدير عند المنسق)",
          zoom_only["peak_rotation_rate_deg_s"] > 5.0
          and zoom_only["rotation_usable_samples"] > 0
          and zoom_only["verdict"] == zoom_only.get(
              "verdict") and "rotation_verdict" not in zoom_only,
          f"verdict={zoom_only['verdict']} "
          f"rotation={zoom_only['peak_rotation_rate_deg_s']}")
finally:
    shutil.rmtree(workdir, ignore_errors=True)

print(f"\n{passed}/{passed + failed} ناجح")
sys.exit(0 if failed == 0 else 1)
