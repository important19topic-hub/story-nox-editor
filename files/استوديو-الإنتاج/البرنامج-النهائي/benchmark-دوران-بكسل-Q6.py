#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark بند Q6 «دوران من البكسل» — فيديوهات مولّدة موسومة
================================================================
الحد الباقي المعلن حرفيًا بعد جولة البان: «الدوران بلا حكم بكسل
بعد». فدوران سريع غير معلن كان يمر بوابة البكسل بلا أي حقل
دوران، وخطة الحركة لا حقل دوران فيها أصلًا فلا إعلان يقارن به.

هذا الـbenchmark يقيس إغلاق شق الدوران في فحص-زوم-بكسل-Q6.py
(estimate_rotation + check_video_rotation + enforce_rotation في
check_video_camera) على فيديوهات مولّدة معلومة معدل الدوران
بالبناء: دوران موجب/سالب بمعدلات متدرجة، عمودي 9:16، CRF32،
زوم صافٍ بطيء/سريع وبان سريع صافٍ (لا حجب دوران كاذب)، ثبات،
قطع مشهد متكرر فوق ثبات (نوافذ القطع تُستبعد لا تُقرأ دورانًا)،
فارغ، دوران سريع مع زوم بطيء معًا، وخطة معلنة كاذبة (معلنة
بانًا بطيئًا ومنفذة دورانًا سريعًا).

العتبات معلنة أدناه قبل أي تشغيل لهذا الملف (THRESHOLDS) ولا
تُضبط على النتائج بعد رؤيتها. لا حد دوران قائم في Q6Config ولا
في خطة الحركة (فحص فعلي)، فحد 5°/ث مقترح محافظ بانتظار تأكيد
(rotation_limit_status="proposed_awaiting_confirmation"):
إزاحة مماسية عند ركن 16:9 بهذا المعدل ≈5% إطار/ث، أقل من نصف
حد البان القائم 12%/ث، و2.5° في نافذة 0.5ث فوق منطقة المقدّر
الدقيقة. منطقة رمادية معلنة: تصنيف pass/blocked للدوران يُدّعى
فقط لمعدل حقيقي ≤3 أو ≥8°/ث؛ بينهما ذروة نافذة 0.25ث قد
تقرأ أعلى من الاسمي فلا يُدّعى حسم عند الحد نفسه. النتيجة
قياس واقتراح ربط: applied=False — فرض الحد في بوابة التصدير
القانونية يحتاج تأكيد الحد وربط المنسق في برنامج.py (لم
يُلمس هنا)، ولا فرض افتراضي ولا نشر ولا حذف.

حدود صادقة: نسيج مولّد موسوم لا خام راوٍ حقيقي، وحركة موضوع
مهيمن داخل المربع المركزي قد تُقرأ دورانًا، ودوران سريع يتسرب
جزئيًا إلى مقدّر الزوم القائم (ذروة زوم وهمية قد تبلغ حد الزوم
عند دوران ~10°/ث فأعلى — يُسجَّل في الحالات لا يُخفى)، ولا
مشاهدة بشرية ولا فحص هاتف (P1/R7) — غير جاهز لاعتماد نشر
بهذا وحده.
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
ROT_LIMIT_DEG_S = 5.0      # مقترح بانتظار تأكيد، لا حد Q6Config قائم
ROT_LIMIT_STATUS = "proposed_awaiting_confirmation"
PAN_LIMIT_PCT_S = 12.0     # max_pan_rate_pct_per_sec القائم في Q6Config
ZOOM_LIMIT_PCT_S = 10.0    # max_scale_rate_pct_per_sec القائم نفسه
RATE_TOL_ABS_DEG_S = 0.8   # خطأ معدل دوران مقاس مسموح: الأكبر من هذا
RATE_TOL_REL = 0.18        # أو 18% من المعدل الحقيقي
CLASSIFY_PASS_MAX = 3.0    # تصنيف pass يُدّعى عند حقيقي ≤3°/ث فقط
CLASSIFY_BLOCK_MIN = 8.0   # وblocked عند حقيقي ≥8°/ث فقط (رمادي بينهما)
NO_ROT_MAX_DEG_S = 2.0     # زوم/بان صافٍ أو ثبات/قطع: ذروة دوران ≤2°/ث
ANGLE_TOL_DEG = 0.5        # مقدّر زاوية فريم-لفريم على زاوية معلومة
THRESHOLDS = {
    "rotation_limit_deg_s": ROT_LIMIT_DEG_S,
    "rotation_limit_status": ROT_LIMIT_STATUS,
    "pan_limit_pct_s": PAN_LIMIT_PCT_S,
    "zoom_limit_pct_s": ZOOM_LIMIT_PCT_S,
    "rate_tol_abs_deg_s": RATE_TOL_ABS_DEG_S,
    "rate_tol_rel": RATE_TOL_REL,
    "classify_pass_max_true": CLASSIFY_PASS_MAX,
    "classify_block_min_true": CLASSIFY_BLOCK_MIN,
    "no_rotation_max_deg_s": NO_ROT_MAX_DEG_S,
    "angle_tol_deg": ANGLE_TOL_DEG,
    "declared_before_run": True,
    "applied": False,
}


def _load_pixel():
    spec = importlib.util.spec_from_file_location(
        "q6_pixel_rotation_benchmark",
        os.path.join(HERE, "فحص-زوم-بكسل-Q6.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["q6_pixel_rotation_benchmark"] = mod
    spec.loader.exec_module(mod)
    return mod


q6px = _load_pixel()


# ---------------------------------------------------------- نسيج موسوم
def make_texture(path, width, height, seed=20261221):
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (width, height), (40, 40, 40))
    d = ImageDraw.Draw(img)
    for i in range(1600):
        x, y = rng.integers(0, max(2, width - 30), 2)
        w, h = rng.integers(8, 120, 2)
        v = tuple(int(c) for c in rng.integers(50, 255, 3))
        (d.rectangle if i % 3 else d.ellipse)([x, y, x + w, y + h], fill=v)
    for _ in range(150):
        x, y = rng.integers(0, max(2, width - 60), 2)
        d.line([x, y, x + rng.integers(-200, 200),
                y + rng.integers(-200, 200)],
               fill=tuple(int(c) for c in rng.integers(150, 255, 3)),
               width=3)
    img.save(path)
    return path


def _ffmpeg(args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[:500])


def render_rotation(tex_square, out, rate_deg_s, crf=23,
                    crop="1280:720", scale="640:360"):
    """دوران معلوم المعدل: نسيج مربع 1600² يُدوَّر ثم قص مركزي.

    ffmpeg rotate موجب = المحتوى يدور مع عقارب الساعة، فيقرأ
    estimate_rotation إشارة سالبة باصطلاحه الموثق (موجب = عكس
    عقاربها) — المعدل الحقيقي هنا مقدار، والإشارة تُفحص عكسًا.
    نصف قطر القص المحيط ≤734px < نصف ضلع النسيج 800 فلا سواد
    أركان يدخل الإطار. framerate إدخال 24 صريح."""
    vf = (f"rotate=a='{rate_deg_s}*PI/180*t':ow=1600:oh=1600:c=black,"
          f"crop={crop},scale={scale},fps=24,format=yuv420p")
    _ffmpeg(["-framerate", "24", "-loop", "1", "-i", tex_square,
             "-vf", vf, "-t", "3", "-c:v", "libx264",
             "-preset", "veryfast", "-crf", str(crf), out])


def render_pan(tex, out, rate_x, crf=23):
    vx = rate_x / 100.0 * 1280.0
    vf = (f"crop=1280:720:x='200+{vx:.3f}*t':y='300',"
          "scale=640:360,fps=24,format=yuv420p")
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


def render_rotation_plus_zoom(tex_square, out, rate_deg_s):
    vf = (f"rotate=a='{rate_deg_s}*PI/180*t':ow=1600:oh=1600:c=black,"
          "crop=1280:720,scale=640:360,fps=24,"
          "zoompan=z='1+0.06*in/71':x='iw/2-(iw/zoom/2)'"
          ":y='ih/2-(ih/zoom/2)':d=1:s=640x360:fps=24,format=yuv420p")
    _ffmpeg(["-framerate", "24", "-loop", "1", "-i", tex_square,
             "-vf", vf, "-t", "3", "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "23", out])


# ---------------------------------------------------------- الـbenchmark
def _rate_ok(true_rate, measured):
    if measured is None:
        return False
    return abs(measured - true_rate) <= max(
        RATE_TOL_ABS_DEG_S, RATE_TOL_REL * true_rate)


def run_benchmark(workdir=None) -> dict:
    own_tmp = workdir is None
    tmp = workdir or tempfile.mkdtemp(prefix="q6-rotation-bench-")
    os.makedirs(tmp, exist_ok=True)
    tex_sq = make_texture(os.path.join(tmp, "نسيج-مربع.png"), 1600, 1600)
    tex = make_texture(os.path.join(tmp, "نسيج-أفقي.png"), 2560, 1440,
                       seed=20261222)
    tex_zoom = make_texture(os.path.join(tmp, "نسيج-زوم.png"), 1000, 1000,
                            seed=20261223)
    smoother = "(on/71)*(on/71)*(on/71)*((on/71)*((on/71)*6-15)+10)"
    plan = []  # (case, true_rot_deg_s, expected_rotation_verdict, fn, extra)

    def add(name, true_rot, expected, fn, extra=None):
        plan.append((name, true_rot, expected, fn, extra))

    add("rot+2", 2.0, "pass", lambda out: render_rotation(tex_sq, out, 2))
    add("rot+3", 3.0, "pass", lambda out: render_rotation(tex_sq, out, 3))
    add("rot-8", 8.0, "blocked",
        lambda out: render_rotation(tex_sq, out, -8))
    add("rot+10", 10.0, "blocked",
        lambda out: render_rotation(tex_sq, out, 10))
    add("rot+16-crf32", 16.0, "blocked",
        lambda out: render_rotation(tex_sq, out, 16, crf=32))
    add("rot-vertical+10", 10.0, "blocked",
        lambda out: render_rotation(tex_sq, out, 10, crop="720:1280",
                                     scale="360:640"))
    add("zoom-slow-only", 0.0, "pass",
        lambda out: render_zoom(tex_zoom, out, f"1+0.12*{smoother}"),
        extra="no_rotation")
    add("zoom-fast-only", 0.0, "pass",
        lambda out: render_zoom(tex_zoom, out, "1+0.45*on/71"),
        extra="zoom_fast")
    add("pan-fast-only", 0.0, "pass",
        lambda out: render_pan(tex, out, 16.0), extra="pan_fast")
    add("static", 0.0, "pass", lambda out: render_pan(tex, out, 0.0),
        extra="no_rotation")
    add("cuts-over-static", 0.0, "pass",
        lambda out: render_cuts(tex, out, tmp), extra="cuts")
    add("blank", 0.0, "unverifiable",
        lambda out: _ffmpeg(
            ["-f", "lavfi", "-i", "color=c=gray:s=640x360:r=24:d=3",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", out]))
    add("rot8-plus-zoom-slow", 8.0, "blocked",
        lambda out: render_rotation_plus_zoom(tex_sq, out, 8))

    cases = []
    videos = {}
    for name, true_rot, expected, fn, extra in plan:
        out = os.path.join(tmp, name + ".mp4")
        fn(out)
        videos[name] = out
        r = q6px.check_video_camera(
            out, ZOOM_LIMIT_PCT_S, PAN_LIMIT_PCT_S, ROT_LIMIT_DEG_S,
            enforce_rotation=True)
        # الحكم الكلي بلا فرض دوران مشتق من حكمي الزوم والبان في
        # القياس نفسه (نفس عقد check_video_camera الافتراضي)
        if "blocked" in (r["zoom_verdict"], r["pan_verdict"]):
            verdict_no_enforce = "blocked"
        elif "unverifiable" in (r["zoom_verdict"], r["pan_verdict"]):
            verdict_no_enforce = "unverifiable"
        else:
            verdict_no_enforce = "pass"
        checks = {"rotation_verdict": r["rotation_verdict"] == expected}
        if true_rot > 0:
            checks["rate"] = _rate_ok(
                true_rot, r["peak_rotation_rate_deg_s"])
        if extra in ("no_rotation", "zoom_fast", "pan_fast", "cuts"):
            checks["no_false_rotation"] = (
                r["peak_rotation_rate_deg_s"] is not None
                and r["peak_rotation_rate_deg_s"] <= NO_ROT_MAX_DEG_S)
        if extra == "zoom_fast":
            checks["blocked_by_zoom_not_rotation"] = (
                r["zoom_verdict"] == "blocked"
                and r["rotation_verdict"] == "pass")
        if extra == "pan_fast":
            checks["blocked_by_pan_not_rotation"] = (
                r["pan_verdict"] == "blocked"
                and r["rotation_verdict"] == "pass")
        if extra == "cuts":
            checks["cut_windows_excluded"] = (
                r["rotation_usable_samples"] < r["samples"]
                and r["rotation_usable_fraction"] >= 0.5)
        peak_sample = r["peak_rotation_sample"] or {}
        cases.append({
            "case": name, "true_rotation_rate_deg_s": true_rot,
            "expected_rotation_verdict": expected,
            "rotation_verdict": r["rotation_verdict"],
            "verdict_enforced": r["verdict"],
            "verdict_no_enforce": verdict_no_enforce,
            "zoom_verdict": r["zoom_verdict"],
            "pan_verdict": r["pan_verdict"],
            "peak_zoom_rate_pct_s": r["peak_rate_pct_s"],
            "peak_pan_rate_pct_s": r["peak_pan_rate_pct_s"],
            "peak_rotation_rate_deg_s": r["peak_rotation_rate_deg_s"],
            "median_rotation_rate_deg_s":
                r["median_rotation_rate_deg_s"],
            "signed_peak_rotation_deg": peak_sample.get("rotation_deg"),
            "rotation_rate_error_deg_s": (
                round(abs(r["peak_rotation_rate_deg_s"] - true_rot), 3)
                if r["peak_rotation_rate_deg_s"] is not None else None),
            "rotation_usable":
                f"{r['rotation_usable_samples']}/{r['samples']}",
            "checks": checks, "ok": all(checks.values()),
        })

    # خطة معلنة كاذبة: معلنة بانًا بطيئًا (0.40→0.46 إطار/3ث
    # ميسّرة، ذروة خطة ≈3.8%/ث تقبلها بوابة الخطة) والمنفذ
    # دوران 8°/ث — وخطة الحركة لا حقل دوران فيها أصلًا.
    declared_slow_pan = [{
        "id": "rotation-lie", "kind": "pan", "start": 0, "duration": 3,
        "pan_from": [0.40, 0.5], "pan_to": [0.46, 0.5],
        "easing": "ease_in_out", "reason_code": "follow_subject",
        "reason_detail": "بان بطيء معلن يتبع الموضوع"}]
    lie = q6px.compare_declared_vs_pixel(
        declared_slow_pan, videos["rot-8"],
        ZOOM_LIMIT_PCT_S, PAN_LIMIT_PCT_S, ROT_LIMIT_DEG_S,
        enforce_rotation=True)
    lie_unenforced = q6px.compare_declared_vs_pixel(
        declared_slow_pan, videos["rot-8"],
        ZOOM_LIMIT_PCT_S, PAN_LIMIT_PCT_S, ROT_LIMIT_DEG_S,
        enforce_rotation=False)
    declared_case = {
        "case": "declared-slow-pan-executed-rotation-8",
        "declared_plan_ok": lie["declared_plan_ok"],
        "declared_peak_pan_rate_pct_s":
            lie["declared_peak_pan_rate_pct_s"],
        "pixel_rotation_verdict": lie["pixel_rotation_verdict"],
        "pixel_peak_rotation_rate_deg_s":
            lie["pixel_peak_rotation_rate_deg_s"],
        "declared_lie_rotation": lie["declared_lie_rotation"],
        "declared_lie_enforced": lie["declared_lie"],
        "declared_lie_unenforced": lie_unenforced["declared_lie"],
        "declared_lie_rotation_unenforced":
            lie_unenforced["declared_lie_rotation"],
        "rotation_limit_status": lie["rotation_limit_status"],
        "ok": bool(lie["declared_plan_ok"]
                   and lie["declared_lie_rotation"]
                   and lie["declared_lie"] and not lie["ok"]
                   and lie_unenforced["declared_lie_rotation"]),
    }

    rot_cases = [c for c in cases if c["true_rotation_rate_deg_s"] > 0]
    positives = [c for c in cases
                 if c["true_rotation_rate_deg_s"] >= CLASSIFY_BLOCK_MIN]
    negatives = [c for c in cases
                 if c["true_rotation_rate_deg_s"] <= CLASSIFY_PASS_MAX
                 and c["expected_rotation_verdict"] == "pass"]
    scores = {
        "cases": len(cases),
        "cases_ok": sum(1 for c in cases if c["ok"]),
        "rotation_rate_cases": len(rot_cases),
        "rotation_rate_within_tol": sum(
            1 for c in rot_cases if c["checks"].get("rate")),
        "max_rotation_rate_error_deg_s": max(
            (c["rotation_rate_error_deg_s"] for c in rot_cases),
            default=None),
        "positives_true_ge_block_min": len(positives),
        "false_negatives": sum(
            1 for c in positives
            if c["rotation_verdict"] != "blocked"),
        "negatives_true_le_pass_max": len(negatives),
        "false_positives": sum(
            1 for c in negatives
            if c["rotation_verdict"] == "blocked"),
        "declared_lie_detected": declared_case["ok"],
    }
    result = {
        "benchmark": "q6-rotation-pixel/1",
        "item": "Q6 دوران من البكسل",
        "thresholds": THRESHOLDS,
        "applied": False,
        "cases": cases,
        "declared_case": declared_case,
        "scores": scores,
        "ok": bool(scores["cases_ok"] == scores["cases"]
                   and declared_case["ok"]),
        "limits": [
            "نسيج مولّد موسوم لا خام راوٍ حقيقي (P1)",
            "حد 5°/ث مقترح بانتظار تأكيد لا حد Q6Config قائم؛ "
            "تصنيف عند الحد نفسه منطقة رمادية معلنة: يُدّعى pass "
            "عند حقيقي ≤3 وblocked عند ≥8°/ث فقط",
            "حركة موضوع مهيمن داخل المربع المركزي قد تُقرأ دورانًا؛ "
            "القياس من المربع المركزي وحده",
            "دوران سريع يتسرب جزئيًا إلى مقدّر الزوم القائم (ذروة "
            "زوم وهمية في الحالات) — حد قائم يُسجَّل لا يُخفى",
            "فرض الحد في بوابة التصدير القانونية يحتاج تأكيد الحد "
            "وربط المنسق في برنامج.py — applied=False هنا",
            "لا مشاهدة بشرية ولا فحص هاتف (R7/P1)",
        ],
    }
    if own_tmp:
        result["workdir"] = tmp
    return result


def format_result(result: dict) -> str:
    lines = [
        "Benchmark Q6 دوران من البكسل — فيديوهات مولّدة موسومة",
        f"عتبات معلنة قبل التشغيل: حد دوران مقترح {ROT_LIMIT_DEG_S}°/ث "
        f"({ROT_LIMIT_STATUS}، لا حد Q6Config قائم)، حد زوم "
        f"{ZOOM_LIMIT_PCT_S}%/ث وحد بان {PAN_LIMIT_PCT_S}%/ث "
        f"القائمان، خطأ معدل ≤max({RATE_TOL_ABS_DEG_S}°/ث, "
        f"{RATE_TOL_REL:.0%})، تصنيف pass≤{CLASSIFY_PASS_MAX:g} "
        f"وblocked≥{CLASSIFY_BLOCK_MIN:g} حقيقي (رمادي بينهما)، "
        "applied=False",
    ]
    for c in result["cases"]:
        lines.append(
            f"{'✓' if c['ok'] else '✗'} {c['case']}: حقيقي دوران "
            f"{c['true_rotation_rate_deg_s']:g}°/ث، مقاس ذروة "
            f"{c['peak_rotation_rate_deg_s']}°/ث (وسيط "
            f"{c['median_rotation_rate_deg_s']})، زوم ذروة "
            f"{c['peak_zoom_rate_pct_s']}%/ث، بان ذروة "
            f"{c['peak_pan_rate_pct_s']}%/ث، حكم دوران "
            f"{c['rotation_verdict']} متوقع "
            f"{c['expected_rotation_verdict']}، كلي مفروض "
            f"{c['verdict_enforced']} وبلا فرض "
            f"{c['verdict_no_enforce']}، عينات دوران "
            f"{c['rotation_usable']}")
    d = result["declared_case"]
    lines.append(
        f"{'✓' if d['ok'] else '✗'} {d['case']}: خطة معلنة ذروة بان "
        f"{d['declared_peak_pan_rate_pct_s']}%/ث مقبولة="
        f"{d['declared_plan_ok']}، بكسل دوران "
        f"{d['pixel_peak_rotation_rate_deg_s']}°/ث حكم "
        f"{d['pixel_rotation_verdict']}، "
        f"declared_lie_rotation={d['declared_lie_rotation']}، "
        f"declared_lie مفروض={d['declared_lie_enforced']} "
        f"وبلا فرض={d['declared_lie_unenforced']}")
    s = result["scores"]
    lines.append(
        f"النتيجة: {s['cases_ok']}/{s['cases']} حالة، معدل دوران "
        f"ضمن التسامح {s['rotation_rate_within_tol']}/"
        f"{s['rotation_rate_cases']}، أقصى خطأ معدل "
        f"{s['max_rotation_rate_error_deg_s']}°/ث، "
        f"fp={s['false_positives']}/{s['negatives_true_le_pass_max']} "
        f"fn={s['false_negatives']}/"
        f"{s['positives_true_ge_block_min']}، "
        f"ok={result['ok']} applied=False")
    lines += [f"حد: {x}" for x in result["limits"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Benchmark Q6 دوران من البكسل على مولّد موسوم")
    p.add_argument("--out-prefix", default=os.path.join(
        HERE, "benchmark-دوران-بكسل-Q6"))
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
