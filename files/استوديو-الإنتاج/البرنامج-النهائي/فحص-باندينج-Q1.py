#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
فحص banding ومقارنة مصدر/تصدير Q1 — فريم بفريم
==================================================
المصدر: مكتبة البرومبتات Prompt Q1 + تدقيق Q و01–16 (بند Q1):
«باقٍ: … فحص banding» ومعيار القبول «shows no banding/artifacts
from re-encoding» وتوجيه ذاتي «side-by-side frame comparison between
source and export; flag any visible quality loss and propose the
pipeline fix».

القياس: ملف إضاءة (median كل عمود وكل صف) — التدرج الأملس 8-bit
هضابه قصيرة (2–3px) وخطواته صغيرة، والمكمَّم banding هضابه طويلة
وخطواته كبيرة؛ التمييز بطول الهضبة × حجم الخطوة معًا حتى لا يُعاقَب
تدرج سليم ولا سطح مستوٍ (not_applicable معلن) ولا نسيج صاخب
(هضاب شبه معدومة). المقارنة: PSNR/متوسط فرق/أقصى فرق + اختلاف
مقاس (upscale مرفوض) + دلتا banding، واقتراح إصلاح applied=False.

حد صادق: قياس فريمات/صور ثابتة معلنة، لا حكم بصري بشري ولا فحص
هاتف؛ عتبات الهضبة/الخطوة مقترحة معلنة بانتظار معايرة على خام
حقيقي، والفيديو يُفحص بفريم مستخرج منه لا بتشغيله كاملًا هنا.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image

# عتبات مقترحة معلنة (لا ثوابت مؤكدة من المستخدم)
MIN_GRADIENT_RANGE = 20.0     # دونها سطح مستوٍ: لا حكم banding
PLATEAU_MEAN_MIN_PX = 8.0     # متوسط هضبة أطول من هذا مشبوه
STEP_MEAN_MIN = 4.0           # وخطوة متوسطة أكبر من هذا = تكميم خشن
PSNR_WARN_DB = 40.0           # دونها خسارة مرئية محتملة تُعلَّم
FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_apply", "auto_delete", "self_approve", "اعتماد_ذاتي",
                  "command", "shell")


def _profile_stats(profile):
    p = np.asarray(profile, dtype=float)
    rng = float(p.max() - p.min()) if p.size else 0.0
    if p.size < 16 or rng < MIN_GRADIENT_RANGE:
        return {"applicable": False, "range": round(rng, 3),
                "reason": "مدى تدرج ضيق/سطح مستوٍ — لا حكم banding"}
    diffs = np.diff(p)
    # أطوال الهضاب: مقاطع diff==0 متصلة (+1 للبكسل الأول)
    runs, cur = [], 1
    for d in diffs:
        if d == 0:
            cur += 1
        else:
            runs.append(cur)
            cur = 1
    runs.append(cur)
    steps = np.abs(diffs[diffs != 0])
    plateau_mean = float(np.mean(runs)) if runs else 0.0
    plateau_max = int(max(runs)) if runs else 0
    step_mean = float(np.mean(steps)) if steps.size else 0.0
    banded = plateau_mean >= PLATEAU_MEAN_MIN_PX and step_mean >= STEP_MEAN_MIN
    return {"applicable": True, "range": round(rng, 3),
            "unique_levels": int(len(np.unique(np.round(p)))),
            "plateau_mean_px": round(plateau_mean, 3),
            "plateau_max_px": plateau_max,
            "step_mean": round(step_mean, 3),
            "banded": bool(banded)}


def analyze_array(rgb):
    """rgb: مصفوفة H×W أو H×W×1/3/4 (ألفا تُتجاهل). يفحص المحورين."""
    a = np.asarray(rgb, dtype=float)
    if a.ndim == 3 and a.shape[2] == 1:
        luma = a[..., 0]
    elif a.ndim == 3 and a.shape[2] in (3, 4):
        luma = a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722
    elif a.ndim == 2:
        luma = a
    else:
        raise ValueError("المصفوفة يجب أن تكون H×W أو H×W×1/3/4")
    if luma.size == 0:
        raise ValueError("فريم فارغ")
    if not np.all(np.isfinite(luma)):
        # NaN/Inf كان يمر «clean» صامتًا: لا قياس بلا قيم منتهية
        raise ValueError("فريم بقيم غير منتهية (NaN/Inf) — لا حكم banding")
    col = _profile_stats(np.median(luma, axis=0))
    row = _profile_stats(np.median(luma, axis=1))
    axes = {"columns": col, "rows": row}
    applicable = [s for s in axes.values() if s["applicable"]]
    banded = any(s["banded"] for s in applicable)
    return {"width": int(luma.shape[1]), "height": int(luma.shape[0]),
            "applicable": bool(applicable), "banded": bool(banded),
            "axes": axes,
            "verdict": ("banding" if banded else
                        "clean" if applicable else "not_applicable")}


def _load(path):
    if not isinstance(path, str) or not path or not os.path.isfile(path):
        raise FileNotFoundError(f"ملف فريم غير موجود: {path}")
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=float)


def compare_arrays(source, export):
    s, e = np.asarray(source, dtype=float), np.asarray(export, dtype=float)
    # تحقق الشكل/الانتهاء أولًا: شكل مشوّه أو NaN خطأ صريح لا انهيار/«clean»
    src_b, exp_b = analyze_array(s), analyze_array(e)
    findings, fixes = [], []
    same_size = s.shape == e.shape
    if not same_size:
        findings.append(f"مقاس مختلف: مصدر {s.shape[1]}×{s.shape[0]} "
                        f"وتصدير {e.shape[1]}×{e.shape[0]}")
        if e.shape[1] > s.shape[1] or e.shape[0] > s.shape[0]:
            findings.append("upscale: التصدير أكبر من المصدر — محظور Q1")
            fixes.append("صدّر بمقاس المصدر؛ لا تكبير يُسمى حدة")
    psnr = mean_abs = max_abs = None
    if same_size:
        diff = s - e
        mse = float(np.mean(diff ** 2))
        psnr = float("inf") if mse == 0 else 10 * math.log10(255.0 ** 2 / mse)
        mean_abs = float(np.mean(np.abs(diff)))
        max_abs = float(np.max(np.abs(diff)))
        if psnr < PSNR_WARN_DB:
            findings.append(f"خسارة إعادة ترميز محتملة: PSNR {psnr:.2f}dB "
                            f"< {PSNR_WARN_DB}")
            fixes.append("وسيط mezzanine داخلي وترميز نهائي واحد، "
                         "أو CRF أخفض/بت ريت أعلى ضمن سلم المنصة")
    if exp_b["banded"] and not src_b["banded"]:
        findings.append("banding ظهر في التصدير ولم يكن في المصدر")
        fixes.append("dither عند التحويل ل8-bit أو مسار 10-bit، "
                     "وتجنّب إعادة ترميز متكررة")
    elif exp_b["banded"]:
        findings.append("banding في التصدير (موجود أصلًا في المصدر أيضًا)")
        fixes.append("معالجة من المصدر: dither/10-bit قبل التصدير")
    return {"ok": not findings, "same_size": same_size,
            "psnr_db": (None if psnr is None else
                        "inf" if math.isinf(psnr) else round(psnr, 3)),
            "mean_abs_diff": None if mean_abs is None else round(mean_abs, 4),
            "max_abs_diff": max_abs,
            "source_banding": src_b, "export_banding": exp_b,
            "findings": findings,
            "proposed_fixes": [{"fix": f, "applied": False} for f in fixes],
            "applied": False, "publish": False}


def _gradient(levels, width=512, height=64, lo=16.0, hi=240.0):
    """تدرج أفقي معلوم التكميم: levels مستوى لوني فقط."""
    if levels < 2:
        raise ValueError("levels يجب أن يكون >= 2")
    x = np.linspace(lo, hi, width)
    step = (hi - lo) / (levels - 1)
    q = lo + np.round((x - lo) / step) * step
    return np.repeat(q[None, :], height, axis=0)


def calibrate_thresholds(levels=(8, 16, 24, 32, 64, 128, 256)):
    """معايرة مقاسة على تدرجات معلومة: <=32 مستوى banding متوقع،
    >=128 نظيف متوقع، وما بينهما منطقة رمادية معلنة لا تدخل الحكم.
    الاقتراح لا يُفرض: applied=False حتى خام حقيقي وتأكيد المستخدم."""
    rows = []
    for lv in levels:
        stats = _profile_stats(np.median(_gradient(lv), axis=0))
        expected = True if lv <= 32 else False if lv >= 128 else None
        rows.append({"levels": lv, "expected_banded": expected,
                     "plateau_mean_px": stats.get("plateau_mean_px"),
                     "step_mean": stats.get("step_mean"),
                     "current_banded": stats.get("banded")})
    judged = [r for r in rows if r["expected_banded"] is not None]
    def score(pm, sm):
        tp = sum(r["expected_banded"] and r["plateau_mean_px"] >= pm
                 and r["step_mean"] >= sm for r in judged)
        fp = sum(not r["expected_banded"] and r["plateau_mean_px"] >= pm
                 and r["step_mean"] >= sm for r in judged)
        fn = sum(r["expected_banded"] and not (
            r["plateau_mean_px"] >= pm and r["step_mean"] >= sm)
            for r in judged)
        tn = len(judged) - tp - fp - fn
        f1 = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0
        return {"plateau_mean_min_px": pm, "step_mean_min": sm,
                "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                "f1": round(f1, 4)}
    sweep = [score(pm, sm) for pm in (2, 4, 6, 8, 10, 12, 16)
             for sm in (1, 2, 3, 4, 6, 8)]
    best = max(sweep, key=lambda r: (
        r["f1"], -r["fp"], -r["fn"],
        -abs(r["plateau_mean_min_px"] - PLATEAU_MEAN_MIN_PX)
        - abs(r["step_mean_min"] - STEP_MEAN_MIN)))
    current = score(PLATEAU_MEAN_MIN_PX, STEP_MEAN_MIN)
    return {"ok": current["fp"] == 0 and current["fn"] == 0,
            "rows": rows, "current_thresholds": current,
            "proposed_thresholds": best,
            "grey_zone_levels": [r["levels"] for r in rows
                                 if r["expected_banded"] is None],
            "applied": False, "publish": False,
            "limit": "معايرة تدرجات مولدة معلومة التكميم، لا خام "
                     "راوٍ حقيقي ولا حكم بصري بشري؛ العتبة المقترحة "
                     "لا تُفرض قبل تأكيد المستخدم وخام حقيقي"}


def analyze_file(export_path, source_path=None):
    export = _load(export_path)
    if source_path:
        return {"export_path": export_path, "source_path": source_path,
                **compare_arrays(_load(source_path), export)}
    res = analyze_array(export)
    return {"export_path": export_path, "ok": not res["banded"], **res,
            "applied": False, "publish": False}


def handle_request(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "status": 400, "error": "الحمولة كائن JSON"}
    bad = sorted(k for k in FORBIDDEN_KEYS if payload.get(k))
    if bad:
        return {"ok": False, "status": 400,
                "error": f"مفاتيح محظورة: {bad}"}
    try:
        res = analyze_file(payload.get("export_path"),
                           payload.get("source_path"))
    except (FileNotFoundError, ValueError, OSError) as e:
        return {"ok": False, "status": 400, "error": str(e)}
    return {**res, "status": 200 if res.get("ok") else 400}


def main(argv=None):
    ap = argparse.ArgumentParser(description="فحص banding Q1")
    ap.add_argument("export", nargs="?", help="فريم/صورة التصدير")
    ap.add_argument("--calibrate", action="store_true",
                    help="معايرة عتبات على تدرجات معلومة التكميم")
    ap.add_argument("--source", default=None, help="فريم المصدر للمقارنة")
    args = ap.parse_args(argv)
    if args.calibrate:
        res = calibrate_thresholds()
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1
    if not args.export:
        ap.error("export مطلوب ما لم يُطلب --calibrate")
    try:
        res = analyze_file(args.export, args.source)
    except (FileNotFoundError, ValueError, OSError) as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
