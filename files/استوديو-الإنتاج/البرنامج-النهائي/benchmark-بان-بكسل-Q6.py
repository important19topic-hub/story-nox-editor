#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark بند Q6 «بان من البكسل» — فيديوهات مولّدة موسومة
================================================================
الحد الباقي في تدقيق Q و01-16 لبند Q6: «unverified على خام راوٍ
حقيقي، ولا حكم بصري بشري على نعومة الحركة» وتقرير فحص زوم البكسل
يضيف: «بان/دوران لا حكم بكسل لهما». فبان سريع غير معلن (أو خطة
بان بطيئة معلنة ومنفذة سريعة) كان يمر بوابة البكسل pass بلا أي
حقل بان — مثبت قبل هذا العمل على فيديو بان ~20.8% إطار/ث:
verdict=pass وذروة زوم 0.007%/ث وصفر حقول بان.

هذا الـbenchmark يقيس إغلاق شق البان في فحص-زوم-بكسل-Q6.py
(estimate_pan_shift + check_video_camera) على فيديوهات مولّدة
معلومة معدل البان بالبناء: بان أفقي بمعدلات معلومة، قطري، عمودي
9:16، زوم صافٍ بطيء/سريع (لا حجب بان كاذب)، ثبات، قطع مشهد
متكرر فوق ثبات (نوافذ القطع تُستبعد لا تُقرأ بانًا)، فارغ،
وبان سريع مع زوم بطيء معًا، وخطة بان معلنة كاذبة.

العتبات معلنة أدناه قبل أي تشغيل لهذا الملف (THRESHOLDS) ولا
تُضبط على النتائج بعد رؤيتها؛ حد البان 12% إطار/ث هو
max_pan_rate_pct_per_sec القائم في Q6Config (أساس-R) نفسه لا
عتبة جديدة، وحد الزوم 10%/ث القائم نفسه. منطقة رمادية معلنة:
تصنيف pass/blocked يُدّعى فقط لمعدل بان حقيقي ≤8 أو ≥16%/ث؛
بينهما ذروة نافذة 0.25ث على بان مرندر بخطوات بكسل صحيحة قد
تقرأ أعلى من المعدل الاسمي فلا يُدّعى حسم عند الحد نفسه.
النتيجة قياس واقتراح ربط: applied=False — حجب التصدير القانوني
على البان يحتاج ربط المنسق في برنامج.py (لم يُلمس هنا)، ولا
فرض افتراضي ولا نشر ولا حذف.

حدود صادقة: نسيج مولّد لا خام راوٍ حقيقي، وحركة موضوع مهيمن
قد تُقرأ بانًا، والدوران بلا حكم بكسل بعد، ولا مشاهدة بشرية
ولا فحص هاتف (P1/R7) — غير جاهز لاعتماد نشر بهذا وحده.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------
# عتبات معلنة قبل التشغيل — لا تُضبط على النتائج بعد رؤيتها.
# ------------------------------------------------------------------
PAN_LIMIT_PCT_S = 12.0     # max_pan_rate_pct_per_sec القائم في Q6Config
ZOOM_LIMIT_PCT_S = 10.0    # max_scale_rate_pct_per_sec القائم نفسه
RATE_TOL_ABS_PCT_S = 1.5   # خطأ معدل بان مقاس مسموح: الأكبر من هذا
RATE_TOL_REL = 0.18        # أو 18% من المعدل الحقيقي
CLASSIFY_PASS_MAX = 8.0    # تصنيف pass يُدّعى عند حقيقي ≤8%/ث فقط
CLASSIFY_BLOCK_MIN = 16.0  # وblocked عند حقيقي ≥16%/ث فقط (رمادي بينهما)
ZOOM_ONLY_PAN_MAX = 6.0    # زوم صافٍ: ذروة بان وهمية ≤6%/ث
STATIC_PAN_MAX = 1.0       # ثبات/قطع فوق ثبات: ذروة بان ≤1%/ث
SHIFT_TOL_PX = 1.5         # مقدّر إزاحة فريم-لفريم على إزاحة معلومة
THRESHOLDS = {
    "pan_limit_pct_s": PAN_LIMIT_PCT_S,
    "zoom_limit_pct_s": ZOOM_LIMIT_PCT_S,
    "rate_tol_abs_pct_s": RATE_TOL_ABS_PCT_S,
    "rate_tol_rel": RATE_TOL_REL,
    "classify_pass_max_true": CLASSIFY_PASS_MAX,
    "classify_block_min_true": CLASSIFY_BLOCK_MIN,
    "zoom_only_pan_max_pct_s": ZOOM_ONLY_PAN_MAX,
    "static_pan_max_pct_s": STATIC_PAN_MAX,
    "shift_tol_px": SHIFT_TOL_PX,
    "declared_before_run": True,
    "applied": False,
}


def _load_pixel():
    spec = importlib.util.spec_from_file_location(
        "q6_pixel_pan_benchmark", os.path.join(HERE, "فحص-زوم-بكسل-Q6.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["q6_pixel_pan_benchmark"] = mod
    spec.loader.exec_module(mod)
    return mod


q6px = _load_pixel()


# ---------------------------------------------------------- نسيج موسوم
def make_texture(path, width, height, seed=20261221):
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (width, height), (40, 40, 40))
    d = ImageDraw.Draw(img)
    for i in range(1400):
        x, y = rng.integers(0, max(2, width - 30), 2)
        w, h = rng.integers(8, 120, 2)
        v = tuple(int(c) for c in rng.integers(50, 255, 3))
        (d.rectangle if i % 3 else d.ellipse)([x, y, x + w, y + h], fill=v)
    for _ in range(120):
        x, y = rng.integers(0, max(2, width - 60), 2)
        d.line([x, y, x + rng.integers(-160, 160),
                y + rng.integers(-160, 160)],
               fill=tuple(int(c) for c in rng.integers(150, 255, 3)),
               width=3)
    img.save(path)
    return path


def _ffmpeg(args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:500])


def render_pan(tex, out, rate_x, rate_y=0.0, crf=23):
    """بان معلوم المعدل: قص 1280x720 يتحرك ثم تصغير 640x360.

    معدل x الحقيقي = سرعة القص px/ث ÷ 1280 ×100 % إطار/ث،
    ومعدل y = سرعته ÷ 720 ×100 — نفس تعريف hypot(dx/W, dy/H)
    في بوابة الخطة. framerate إدخال 24 صريح حتى لا يتضخم المعدل
    بنسبة fps الإدخال الافتراضي."""
    vx = rate_x / 100.0 * 1280.0
    vy = rate_y / 100.0 * 720.0
    vf = (f"crop=1280:720:x='200+{vx:.3f}*t':y='300+{vy:.3f}*t',"
          "scale=640:360,fps=24,format=yuv420p")
    _ffmpeg(["-framerate", "24", "-loop", "1", "-i", tex, "-vf", vf,
             "-t", "3", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", str(crf), out])


def render_pan_vertical(tex, out, rate_x, crf=23):
    vx = rate_x / 100.0 * 720.0
    vf = (f"crop=720:1280:x='200+{vx:.3f}*t':y='300',"
          "scale=360:640,fps=24,format=yuv420p")
    _ffmpeg(["-framerate", "24", "-loop", "1", "-i", tex, "-vf", vf,
             "-t", "3", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", str(crf), out])


def render_zoom(tex_square, out, z_expr):
    vf = (f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)'"
          ":y='ih/2-(ih/zoom/2)':d=72:s=640x360:fps=24,format=yuv420p")
    _ffmpeg(["-i", tex_square, "-vf", vf, "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "23", out])


def render_cuts(tex, out, tmp):
    segs = []
    for i, (x, y) in enumerate(((200, 300), (1000, 100), (200, 300))):
        seg = os.path.join(tmp, f"cut-seg{i}.mp4")
        vf = (f"crop=1280:720:x='{x}':y='{y}',scale=640:360,"
              "fps=24,format=yuv420p")
        _ffmpeg(["-framerate", "24", "-loop", "1", "-i", tex, "-vf", vf,
                 "-t", "1", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "23", seg])
        segs.append(seg)
    lst = os.path.join(tmp, "cuts-list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    _ffmpeg(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])


def render_pan_plus_zoom(tex, out, rate_x):
    vx = rate_x / 100.0 * 1280.0
    vf = (f"crop=1280:720:x='200+{vx:.3f}*t':y='300',scale=640:360,"
          "fps=24,zoompan=z='1+0.06*in/71':x='iw/2-(iw/zoom/2)'"
          ":y='ih/2-(ih/zoom/2)':d=1:s=640x360:fps=24,format=yuv420p")
    _ffmpeg(["-framerate", "24", "-loop", "1", "-i", tex, "-vf", vf,
             "-t", "3", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "23", out])


# ---------------------------------------------------------- الـbenchmark
def _rate_ok(true_rate, measured):
    if measured is None:
        return False
    return abs(measured - true_rate) <= max(
        RATE_TOL_ABS_PCT_S, RATE_TOL_REL * true_rate)


def run_benchmark(workdir=None) -> dict:
    own_tmp = workdir is None
    tmp = workdir or tempfile.mkdtemp(prefix="q6-pan-bench-")
    os.makedirs(tmp, exist_ok=True)
    tex = make_texture(os.path.join(tmp, "نسيج-أفقي.png"), 2560, 1440)
    tex_v = make_texture(os.path.join(tmp, "نسيج-عمودي.png"), 1440, 2560,
                         seed=20261222)
    tex_sq = make_texture(os.path.join(tmp, "نسيج-مربع.png"), 1000, 1000,
                          seed=20261223)
    smoother = "(on/71)*(on/71)*(on/71)*((on/71)*((on/71)*6-15)+10)"
    plan = []  # (case, true_pan, expected_verdict, render_fn, extra_check)

    def add(name, true_pan, expected, fn, extra=None):
        plan.append((name, true_pan, expected, fn, extra))

    for rate in (4.0, 8.0, 16.0):
        add(f"pan-{rate:g}", rate,
            "pass" if rate <= CLASSIFY_PASS_MAX else "blocked",
            lambda out, r=rate: render_pan(tex, out, r))
    add("pan-24-crf32", 24.0, "blocked",
        lambda out: render_pan(tex, out, 24.0, crf=32))
    add("pan-diagonal-15", 15.0, "blocked",
        lambda out: render_pan(tex, out, 9.0, 12.0))
    add("pan-vertical-18", 18.0, "blocked",
        lambda out: render_pan_vertical(tex_v, out, 18.0))
    add("zoom-slow-only", 0.0, "pass",
        lambda out: render_zoom(tex_sq, out, f"1+0.12*{smoother}"),
        extra="zoom_only")
    add("zoom-fast-only", 0.0, "blocked",
        lambda out: render_zoom(tex_sq, out, "1+0.45*on/71"),
        extra="zoom_fast")
    add("static", 0.0, "pass",
        lambda out: render_pan(tex, out, 0.0), extra="static")
    add("cuts-over-static", 0.0, "pass",
        lambda out: render_cuts(tex, out, tmp), extra="cuts")
    add("blank", 0.0, "unverifiable",
        lambda out: _ffmpeg(
            ["-f", "lavfi", "-i", "color=c=gray:s=640x360:r=24:d=3",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", out]))
    add("pan16-plus-zoom-slow", 16.0, "blocked",
        lambda out: render_pan_plus_zoom(tex, out, 16.0))

    cases = []
    videos = {}
    for name, true_pan, expected, fn, extra in plan:
        out = os.path.join(tmp, name + ".mp4")
        fn(out)
        videos[name] = out
        r = q6px.check_video_camera(out, ZOOM_LIMIT_PCT_S, PAN_LIMIT_PCT_S)
        checks = {"verdict": r["verdict"] == expected}
        if true_pan > 0:
            checks["rate"] = _rate_ok(true_pan, r["peak_pan_rate_pct_s"])
        if extra == "zoom_only":
            checks["no_false_pan"] = (
                r["peak_pan_rate_pct_s"] is not None
                and r["peak_pan_rate_pct_s"] <= ZOOM_ONLY_PAN_MAX)
        if extra == "zoom_fast":
            checks["blocked_by_zoom_not_pan"] = (
                r["zoom_verdict"] == "blocked"
                and r["pan_verdict"] == "pass")
        if extra in ("static", "cuts"):
            checks["static_pan"] = (
                r["peak_pan_rate_pct_s"] is not None
                and r["peak_pan_rate_pct_s"] <= STATIC_PAN_MAX)
        if extra == "cuts":
            checks["cut_windows_excluded"] = (
                r["pan_usable_samples"] < r["samples"]
                and r["pan_usable_fraction"] >= 0.5)
        cases.append({
            "case": name, "true_pan_rate_pct_s": true_pan,
            "expected_verdict": expected,
            "verdict": r["verdict"], "zoom_verdict": r["zoom_verdict"],
            "pan_verdict": r["pan_verdict"],
            "peak_zoom_rate_pct_s": r["peak_rate_pct_s"],
            "peak_pan_rate_pct_s": r["peak_pan_rate_pct_s"],
            "median_pan_rate_pct_s": r["median_pan_rate_pct_s"],
            "pan_rate_error_pct_s": (
                round(abs(r["peak_pan_rate_pct_s"] - true_pan), 3)
                if r["peak_pan_rate_pct_s"] is not None else None),
            "pan_usable": f"{r['pan_usable_samples']}/{r['samples']}",
            "checks": checks, "ok": all(checks.values()),
        })

    # خطة بان معلنة كاذبة: معلنة بطيئة (0.40→0.46 إطار/3ث ميسّرة،
    # ذروة خطة ≈3.8%/ث تقبلها بوابة الخطة) والمنفذ pan-16 فعليًا.
    declared_slow_pan = [{
        "id": "pan-lie", "kind": "pan", "start": 0, "duration": 3,
        "pan_from": [0.40, 0.5], "pan_to": [0.46, 0.5],
        "easing": "ease_in_out", "reason_code": "follow_subject",
        "reason_detail": "بان بطيء معلن يتبع الموضوع"}]
    lie = q6px.compare_declared_vs_pixel(
        declared_slow_pan, videos["pan-16"],
        ZOOM_LIMIT_PCT_S, PAN_LIMIT_PCT_S)
    declared_case = {
        "case": "declared-slow-pan-executed-16",
        "declared_plan_ok": lie["declared_plan_ok"],
        "declared_peak_pan_rate_pct_s":
            lie["declared_peak_pan_rate_pct_s"],
        "pixel_pan_verdict": lie["pixel_pan_verdict"],
        "pixel_peak_pan_rate_pct_s": lie["pixel_peak_pan_rate_pct_s"],
        "declared_lie": lie["declared_lie"],
        "ok": bool(lie["declared_plan_ok"] and lie["declared_lie"]
                   and not lie["ok"]),
    }

    pan_cases = [c for c in cases if c["true_pan_rate_pct_s"] > 0]
    scores = {
        "cases": len(cases),
        "cases_ok": sum(1 for c in cases if c["ok"]),
        "pan_rate_cases": len(pan_cases),
        "pan_rate_within_tol": sum(
            1 for c in pan_cases if c["checks"].get("rate")),
        "max_pan_rate_error_pct_s": max(
            (c["pan_rate_error_pct_s"] for c in pan_cases), default=None),
        "declared_lie_detected": declared_case["ok"],
    }
    result = {
        "benchmark": "q6-pan-pixel/1",
        "item": "Q6 بان من البكسل",
        "thresholds": THRESHOLDS,
        "applied": False,
        "cases": cases,
        "declared_case": declared_case,
        "scores": scores,
        "ok": bool(scores["cases_ok"] == scores["cases"]
                   and declared_case["ok"]),
        "limits": [
            "نسيج مولّد موسوم لا خام راوٍ حقيقي (P1)",
            "تصنيف عند حد 12%/ث نفسه منطقة رمادية معلنة: يُدّعى "
            "pass عند حقيقي ≤8 وblocked عند ≥16 فقط",
            "حركة موضوع مهيمن قد تُقرأ بانًا؛ الدوران بلا حكم بكسل",
            "حجب التصدير القانوني على البان يحتاج ربط المنسق في "
            "برنامج.py — applied=False هنا",
            "لا مشاهدة بشرية ولا فحص هاتف (R7/P1)",
        ],
    }
    if own_tmp:
        result["workdir"] = tmp
    return result


def format_result(result: dict) -> str:
    lines = [
        "Benchmark Q6 بان من البكسل — فيديوهات مولّدة موسومة",
        f"عتبات معلنة قبل التشغيل: حد بان {PAN_LIMIT_PCT_S}% إطار/ث "
        f"(Q6Config القائم)، حد زوم {ZOOM_LIMIT_PCT_S}%/ث، خطأ معدل "
        f"≤max({RATE_TOL_ABS_PCT_S}, {RATE_TOL_REL:.0%})، تصنيف "
        f"pass≤{CLASSIFY_PASS_MAX:g} وblocked≥{CLASSIFY_BLOCK_MIN:g} "
        "حقيقي (رمادي بينهما)، applied=False",
    ]
    for c in result["cases"]:
        lines.append(
            f"{'✓' if c['ok'] else '✗'} {c['case']}: حقيقي بان "
            f"{c['true_pan_rate_pct_s']:g}%/ث، مقاس ذروة "
            f"{c['peak_pan_rate_pct_s']}%/ث (وسيط "
            f"{c['median_pan_rate_pct_s']})، زوم ذروة "
            f"{c['peak_zoom_rate_pct_s']}%/ث، حكم {c['verdict']} "
            f"(زوم {c['zoom_verdict']}/بان {c['pan_verdict']}) "
            f"متوقع {c['expected_verdict']}، عينات بان "
            f"{c['pan_usable']}")
    d = result["declared_case"]
    lines.append(
        f"{'✓' if d['ok'] else '✗'} {d['case']}: خطة معلنة ذروة بان "
        f"{d['declared_peak_pan_rate_pct_s']}%/ث مقبولة="
        f"{d['declared_plan_ok']}، بكسل بان "
        f"{d['pixel_peak_pan_rate_pct_s']}%/ث حكم "
        f"{d['pixel_pan_verdict']}، declared_lie={d['declared_lie']}")
    s = result["scores"]
    lines.append(
        f"النتيجة: {s['cases_ok']}/{s['cases']} حالة، معدل بان ضمن "
        f"التسامح {s['pan_rate_within_tol']}/{s['pan_rate_cases']}، "
        f"أقصى خطأ معدل {s['max_pan_rate_error_pct_s']}%/ث، "
        f"ok={result['ok']} applied=False")
    lines += [f"حد: {x}" for x in result["limits"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Benchmark Q6 بان من البكسل على مولّد موسوم")
    p.add_argument("--out-prefix", default=os.path.join(
        HERE, "benchmark-بان-بكسل-Q6"))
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
