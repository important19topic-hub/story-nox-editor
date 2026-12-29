#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Benchmark بند 15 «ظلمة + جرافيك معًا» — مشاهد مظلمة مولّدة موسومة
================================================================
الحد الباقي في التدقيق: بوابة look-pass في بوابات-تصدير-08-14-15.py
تحجب الاعتماد حتى إصلاحي الظلمة والجرافيك معًا، لكن «إنجاز
look-pass تصريح مسجل لا تحقق بشري/بصري». هذه الوحدة تضيف القياس
الناقص قبل أي تصريح: مشاهد مظلمة مولّدة معلومة المعلمات (مستوى
خلفية/تدرج/تكميم/رقعة ساطعة/موضوع معلوم القناع) وفوقها جرافيك/
كابشن معلوم القناع (شريط تعتيم scrim + قضبان غليف بمساحة معروفة)،
وتقيس أربعة أبعاد معًا كما يطلب البند لا منفصلة:

1. مقروئية النص: نسبة تباين WCAG بين لمعان النص والخلفية المحلية
   داخل شريط الكابشن (وسيط، وأسوأ حالة عند مئوي 95/5 للخلفية).
2. الحجب: كسر الإطار المغطى بالجرافيك، وكسر «الموضوع» المعلوم
   القناع المغطى به.
3. إضاءة الخلفية: رفع متوسط luma داخل الشريط وفي الإطار كله
   قبل/بعد تركيب الجرافيك (جرافيك ساطع قد «يصلح» المقروئية
   ويفسد الظلمة المقصودة).
4. banding: بمحلل Q1 القائم (فحص-باندينج-Q1.py) على صفوف
   الخلفية خارج شريط الجرافيك، بلا إعادة اختراع قياسه.

العتبات معلنة أدناه قبل أي تشغيل (THRESHOLDS) ومصادرها مذكورة؛
الأوسمة المتوقعة مشتقة من معلمات البناء المعلومة لا من القياس،
وحالة تباينها قرب العتبة موسومة منطقة رمادية (None) تُستبعد من
الحكم كما في معايرة Q1. النتيجة اقتراح فقط: applied=False دائمًا،
لا فرض افتراضي، لا تغيير سلوك قائم، لا ربط بمسار التصدير هنا.

حدود صادقة: غليفات قضبان معلومة القناع لا خط عربي حقيقي ولا
تشكيل/اتجاه RTL، ومشاهد مولّدة لا خام راوٍ حقيقي، ولا حكم بصري
بشري ولا فحص هاتف؛ عتبات الحجب/الرفع مقترحة معلنة بانتظار خام
حقيقي وتأكيد المستخدم، وتباين WCAG معيار ويب مستعار لا معايرة
على جمهور القناة. إغلاق البند نهائيًا ما يزال يحتاج خامًا حقيقيًا
ومراجعة بشرية (P1/R7).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------
# عتبات معلنة قبل التشغيل — لا تُضبط على النتائج بعد رؤيتها.
# ------------------------------------------------------------------
CONTRAST_NORMAL_MIN = 4.5    # WCAG 2.x AA للنص العادي
CONTRAST_LARGE_MIN = 3.0     # WCAG 2.x AA للنص الكبير
CONTRAST_GREY_MARGIN = 0.35  # قرب العتبة بهذا القدر: منطقة رمادية
DARK_LUMA_THRESHOLD = 0.18   # قيمة feedback_dark القائمة في
                             # بوابات-تصدير-08-14-15.py — إعادة استخدام
                             # بنفس القيمة لا عتبة جديدة
OCCLUSION_FRAME_MAX = 0.25   # مقترحة: ربع الإطار كحد للجرافيك
SUBJECT_OCCLUSION_MAX = 0.10  # مقترحة: عُشر الموضوع كحد للحجب
BAND_LIFT_MAX = 0.15         # مقترحة: رفع luma الشريط (0..1)
FRAME_LIFT_MAX = 0.05        # مقترحة: رفع luma الإطار كله
THRESHOLDS = {
    "contrast_normal_min": CONTRAST_NORMAL_MIN,
    "contrast_large_min": CONTRAST_LARGE_MIN,
    "contrast_grey_margin": CONTRAST_GREY_MARGIN,
    "dark_luma_threshold": DARK_LUMA_THRESHOLD,
    "occlusion_frame_max": OCCLUSION_FRAME_MAX,
    "subject_occlusion_max": SUBJECT_OCCLUSION_MAX,
    "band_lift_max": BAND_LIFT_MAX,
    "frame_lift_max": FRAME_LIFT_MAX,
    "declared_before_run": True,
    "applied": False,
}
FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_apply", "auto_delete", "self_approve",
                  "اعتماد_ذاتي", "command", "shell")
WIDTH, HEIGHT = 320, 180


def _load_banding():
    spec = importlib.util.spec_from_file_location(
        "banding_q1_for_15", os.path.join(HERE, "فحص-باندينج-Q1.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


banding_q1 = _load_banding()


# ------------------------------------------------------------------ قياس
def _rel_luminance(rgb):
    """لمعان نسبي WCAG لمصفوفة RGB بقيم 0..255."""
    c = np.asarray(rgb, dtype=float) / 255.0
    lin = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def _luma(rgb):
    a = np.asarray(rgb, dtype=float)
    return (a[..., 0] * 0.2126 + a[..., 1] * 0.7152
            + a[..., 2] * 0.0722) / 255.0


def _contrast(lum_a, lum_b):
    hi, lo = max(lum_a, lum_b), min(lum_a, lum_b)
    return (hi + 0.05) / (lo + 0.05)


def measure(scene, composite, text_mask, overlay_mask, band, subject_mask=None):
    """قياس الأبعاد الأربعة لفريم واحد معلوم الأقنعة. لا يعدّل شيئًا."""
    scene = np.asarray(scene, dtype=float)
    composite = np.asarray(composite, dtype=float)
    if scene.shape != composite.shape or scene.ndim != 3 \
            or scene.shape[2] != 3:
        raise ValueError("المشهد والمركّب يجب أن يكونا H×W×3 بنفس الشكل")
    if not (np.all(np.isfinite(scene)) and np.all(np.isfinite(composite))):
        raise ValueError("قيم غير منتهية (NaN/Inf) — لا قياس")
    text_mask = np.asarray(text_mask, dtype=bool)
    overlay_mask = np.asarray(overlay_mask, dtype=bool)
    if text_mask.shape != scene.shape[:2] \
            or overlay_mask.shape != scene.shape[:2]:
        raise ValueError("قناع النص/الجرافيك لا يطابق شكل الفريم")
    if not text_mask.any():
        raise ValueError("قناع نص فارغ — لا مقروئية تُقاس")
    x0, y0, x1, y1 = band
    if not (0 <= x0 < x1 <= scene.shape[1]
            and 0 <= y0 < y1 <= scene.shape[0]):
        raise ValueError(f"شريط كابشن خارج الفريم: {band}")
    band_mask = np.zeros(scene.shape[:2], dtype=bool)
    band_mask[y0:y1, x0:x1] = True
    if not np.all(band_mask[text_mask]):
        raise ValueError("نص خارج شريط الكابشن المعلن")

    lum = _rel_luminance(composite)
    text_lum = float(np.median(lum[text_mask]))
    bg_lum = lum[band_mask & ~text_mask]
    bg_median = float(np.median(bg_lum))
    # أسوأ خلفية: الأقرب لمعانًا إلى النص (ساطعة إن كان النص فاتحًا)
    worst_bg = float(np.percentile(
        bg_lum, 95 if text_lum >= bg_median else 5))
    contrast_median = _contrast(text_lum, bg_median)
    contrast_worst = _contrast(text_lum, worst_bg)

    subject_occ = 0.0
    if subject_mask is not None:
        subject_mask = np.asarray(subject_mask, dtype=bool)
        if subject_mask.shape != scene.shape[:2]:
            raise ValueError("قناع الموضوع لا يطابق شكل الفريم")
        if subject_mask.any():
            subject_occ = float((overlay_mask & subject_mask).sum()
                                / subject_mask.sum())
    frame_occ = float(overlay_mask.mean())

    scene_luma, comp_luma = _luma(scene), _luma(composite)
    band_lift = float(comp_luma[band_mask].mean()
                      - scene_luma[band_mask].mean())
    frame_lift = float(comp_luma.mean() - scene_luma.mean())
    mean_luma_scene = float(scene_luma.mean())

    # banding على صفوف الخلفية خارج الشريط (الجرافيك لا يُحسب تدرجًا)
    strip = np.vstack([composite[:y0], composite[y1:]]) \
        if (y0 > 0 or y1 < scene.shape[0]) else composite[:0]
    if strip.shape[0] >= 32:
        banding = banding_q1.analyze_array(strip)
    else:
        banding = {"applicable": False, "banded": False,
                   "verdict": "not_applicable",
                   "reason": "شريط خلفية خارج الجرافيك أقصر من 32 صفًا"}

    readable_normal = contrast_worst >= CONTRAST_NORMAL_MIN
    readable_large = contrast_worst >= CONTRAST_LARGE_MIN
    occlusion_ok = (frame_occ <= OCCLUSION_FRAME_MAX
                    and subject_occ <= SUBJECT_OCCLUSION_MAX)
    lift_ok = band_lift <= BAND_LIFT_MAX and frame_lift <= FRAME_LIFT_MAX
    banding_ok = not banding["banded"]
    dark = mean_luma_scene < DARK_LUMA_THRESHOLD
    return {
        "dark": bool(dark),
        "mean_luma_scene": round(mean_luma_scene, 4),
        "mean_luma_composite": round(float(comp_luma.mean()), 4),
        "contrast_median": round(contrast_median, 3),
        "contrast_worst": round(contrast_worst, 3),
        "readable_normal": bool(readable_normal),
        "readable_large": bool(readable_large),
        "occlusion_frame": round(frame_occ, 4),
        "occlusion_subject": round(subject_occ, 4),
        "occlusion_ok": bool(occlusion_ok),
        "band_lift": round(band_lift, 4),
        "frame_lift": round(frame_lift, 4),
        "lift_ok": bool(lift_ok),
        "banding_verdict": banding["verdict"],
        "banding_ok": bool(banding_ok),
        # look-pass واحد لا ينقسم: الكل معًا أو لا اعتماد مقترح
        "look_pass_candidate": bool(readable_normal and occlusion_ok
                                    and lift_ok and banding_ok),
        "applied": False,
    }


# ------------------------------------------------------------------ توليد
def _glyph_mask(band):
    """قضبان غليف معلومة المساحة داخل الشريط (بديل قناع نص لا خط)."""
    x0, y0, x1, y1 = band
    mask = np.zeros((HEIGHT, WIDTH), dtype=bool)
    # سطران، ارتفاع قضيب 5، ملء أفقي ~35% بمقاطع كلمات معلومة
    segments = [(0.04, 0.16), (0.20, 0.27), (0.31, 0.46),
                (0.50, 0.58), (0.62, 0.74), (0.78, 0.86)]
    for line, frac in enumerate((0.22, 0.58)):
        gy = y0 + int((y1 - y0) * frac)
        for a, b in segments:
            gx0 = x0 + int((x1 - x0) * a)
            gx1 = x0 + int((x1 - x0) * (b - 0.06 * line))
            mask[gy:gy + 5, gx0:gx1] = True
    return mask


def _subject_mask(cx=160, cy=150, rx=60, ry=26):
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


def _scene(kind, rng, band):
    """مشهد معلوم المعلمات؛ يعيد (rgb float، قناع موضوع أو None)."""
    yy = np.linspace(0, 1, HEIGHT)[:, None]
    subject = None
    if kind == "gradient_smooth":
        base = np.repeat(6 + 60 * yy, WIDTH, axis=1)
    elif kind == "gradient_quantized":
        levels = 6
        base = np.repeat(6 + np.round(yy * (levels - 1))
                         * (60 / (levels - 1)), WIDTH, axis=1)
    elif kind == "gradient_dithered":
        base = np.repeat(6 + 60 * yy, WIDTH, axis=1) \
            + rng.uniform(-6.0, 6.0, (HEIGHT, WIDTH))
    elif kind == "flat_near_black":
        base = np.full((HEIGHT, WIDTH), 6.0)
    elif kind == "flat_dark":
        base = np.full((HEIGHT, WIDTH), 18.0)
    elif kind == "flat_mid_grey":
        base = np.full((HEIGHT, WIDTH), 110.0)
    elif kind == "flat_grey_zone":
        base = np.full((HEIGHT, WIDTH), 118.0)
    elif kind == "noisy_dark":
        base = 14 + rng.normal(0, 6, (HEIGHT, WIDTH))
    elif kind == "bright_patch_in_band":
        base = np.repeat(6 + 30 * yy, WIDTH, axis=1)
        x0, y0, x1, y1 = band
        # لافتة ساطعة أضيق من الشريط: الإطار كله يبقى مظلمًا بمتوسطه
        base[y0:y1, x0 + 44:x1 - 44] = 170.0
    elif kind == "subject_dark":
        base = np.repeat(6 + 40 * yy, WIDTH, axis=1)
        subject = _subject_mask()
        base = np.where(subject, 70.0, base)  # موضوع أفتح من الخلفية
    else:
        raise ValueError(f"نوع مشهد مجهول: {kind}")
    rgb = np.stack([base, base * 0.97, base * 0.94], axis=2)
    return np.clip(rgb, 0, 255), subject


def _composite(scene, band, text_color, scrim_color=None, scrim_alpha=0.0,
               scrim_rect=None):
    if not 0.0 <= scrim_alpha <= 1.0:
        raise ValueError("scrim_alpha يجب أن يكون بين 0 و1")
    out = np.array(scene, dtype=float)
    overlay = np.zeros(scene.shape[:2], dtype=bool)
    if scrim_alpha > 0:
        x0, y0, x1, y1 = scrim_rect or band
        out[y0:y1, x0:x1] = (out[y0:y1, x0:x1] * (1 - scrim_alpha)
                             + np.asarray(scrim_color, dtype=float)
                             * scrim_alpha)
        overlay[y0:y1, x0:x1] = True
    text_mask = _glyph_mask(band)
    out[text_mask] = np.asarray(text_color, dtype=float)
    overlay |= text_mask
    # تركيب 8-bit واقعي: تقريب لقيم صحيحة قبل القياس
    return np.round(np.clip(out, 0, 255)), text_mask, overlay


# أوسمة متوقعة من معلمات البناء؛ None = منطقة رمادية/غير مطلوب.
# (الاسم، المشهد، شريط، لون نص، scrim(لون،ألفا،مستطيل)، المتوقع)
_BAND = (16, 132, 304, 168)        # أسفل: 18% من الإطار عند التعتيم
_BAND_TOP = (16, 8, 304, 44)
CASES = [
    ("تدرج-أملس-نص-أبيض-تعتيم", "gradient_smooth", _BAND,
     (255, 255, 255), ((0, 0, 0), 0.55, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": True}),
    ("تدرج-مكمم-باندينج", "gradient_quantized", _BAND,
     (255, 255, 255), ((0, 0, 0), 0.55, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": False, "look_pass_candidate": False}),
    ("تدرج-مكمم-مذبذب-dither", "gradient_dithered", _BAND,
     (255, 255, 255), ((0, 0, 0), 0.55, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": True}),
    ("سواد-شبه-تام-بلا-تعتيم", "flat_near_black", _BAND,
     (255, 255, 255), (None, 0.0, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": True}),
    ("نص-رمادي-داكن-على-داكن", "flat_dark", _BAND,
     (45, 45, 45), (None, 0.0, None),
     {"dark": True, "readable_normal": False, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": False}),
    ("رقعة-ساطعة-خلف-الكابشن-بلا-تعتيم", "bright_patch_in_band", _BAND,
     (255, 255, 255), (None, 0.0, None),
     {"dark": True, "readable_normal": False, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": False}),
    ("رقعة-ساطعة-مع-تعتيم-قوي", "bright_patch_in_band", _BAND,
     (255, 255, 255), ((0, 0, 0), 0.75, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": True}),
    ("تعتيم-ضخم-يحجب-الإطار", "gradient_smooth", _BAND,
     (255, 255, 255), ((0, 0, 0), 0.6, (0, 72, WIDTH, HEIGHT)),
     {"dark": True, "readable_normal": True, "occlusion_ok": False,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": False}),
    ("كابشن-فوق-الموضوع", "subject_dark", _BAND,
     (255, 255, 255), ((0, 0, 0), 0.55, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": False,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": False}),
    ("كابشن-بعيد-عن-الموضوع", "subject_dark", _BAND_TOP,
     (255, 255, 255), ((0, 0, 0), 0.55, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": True}),
    ("تعتيم-فاتح-يرفع-الظلمة", "flat_dark", _BAND,
     (0, 0, 0), ((255, 255, 255), 0.5, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": False, "banding_ok": True, "look_pass_candidate": False}),
    ("نص-أحمر-متوهج-على-داكن", "flat_near_black", _BAND,
     (205, 32, 32), (None, 0.0, None),
     {"dark": True, "readable_normal": False, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": False}),
    ("ضجيج-حساس-داكن", "noisy_dark", _BAND,
     (255, 255, 255), ((0, 0, 0), 0.4, None),
     {"dark": True, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": True}),
    ("خلفية-متوسطة-ليست-مظلمة", "flat_mid_grey", _BAND,
     (255, 255, 255), (None, 0.0, None),
     {"dark": False, "readable_normal": True, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": None}),
    ("تباين-منطقة-رمادية", "flat_grey_zone", _BAND,
     (255, 255, 255), (None, 0.0, None),
     {"dark": False, "readable_normal": None, "occlusion_ok": True,
      "lift_ok": True, "banding_ok": True, "look_pass_candidate": None}),
]

_FIXES = {
    "readable_normal": "ارفع تباين النص أو أضف/قوِّ تعتيمًا خلف الكابشن",
    "occlusion_ok": "صغّر شريط الجرافيك أو انقله بعيدًا عن الموضوع",
    "lift_ok": "خفّض سطوع/ألفا الجرافيك حتى لا يرفع ظلمة المشهد",
    "banding_ok": "dither عند التحويل ل8-bit أو مسار 10-bit (Q1)",
}


def run_benchmark():
    """يشغّل الحالات الموسومة ويحاسب العتبات المعلنة على الأوسمة."""
    rows = []
    for i, (name, kind, band, text, scrim, expected) in enumerate(CASES):
        rng = np.random.default_rng(1500 + i)   # بذرة ثابتة معلنة
        scene, subject = _scene(kind, rng, band)
        composite, text_mask, overlay = _composite(
            scene, band, text, scrim[0], scrim[1], scrim[2])
        got = measure(scene, composite, text_mask, overlay, band, subject)
        fixes = [{"dimension": d, "fix": _FIXES[d], "applied": False}
                 for d in _FIXES if got[d] is False]
        rows.append({"case": name, "scene": kind, "expected": expected,
                     "measured": got, "proposed_fixes": fixes,
                     "applied": False})
    dims = ("dark", "readable_normal", "occlusion_ok", "lift_ok",
            "banding_ok", "look_pass_candidate")
    scores = {}
    for d in dims:
        judged = [r for r in rows if r["expected"][d] is not None]
        tp = sum(r["expected"][d] and r["measured"][d] for r in judged)
        fp = sum(not r["expected"][d] and r["measured"][d] for r in judged)
        fn = sum(r["expected"][d] and not r["measured"][d] for r in judged)
        tn = len(judged) - tp - fp - fn
        scores[d] = {"judged": len(judged),
                     "excluded_grey_or_na": len(rows) - len(judged),
                     "tp": tp, "fp": fp, "fn": fn, "tn": tn}
    ok = all(s["fp"] == 0 and s["fn"] == 0 for s in scores.values())
    return {
        "ok": ok,
        "item": "15 ظلمة + جرافيك معًا — benchmark مولّد موسوم",
        "thresholds_declared_before_run": THRESHOLDS,
        "cases": rows,
        "scores": scores,
        "proposed_fixes_applied": False,
        "applied": False,
        "publish": False,
        "limit": "مشاهد وغليفات مولّدة معلومة الأقنعة، لا خام راوٍ "
                 "حقيقي ولا خط عربي حقيقي ولا حكم بصري بشري/هاتف؛ "
                 "عتبات الحجب/الرفع مقترحة بانتظار خام حقيقي وتأكيد "
                 "المستخدم، ولا يُفرض أي إصلاح افتراضيًا",
    }


def handle_request(payload):
    if not isinstance(payload, dict):
        return {"ok": False, "status": 400, "error": "الحمولة كائن JSON"}
    bad = sorted(k for k in FORBIDDEN_KEYS if payload.get(k))
    if bad:
        return {"ok": False, "status": 400, "error": f"مفاتيح محظورة: {bad}"}
    if payload.get("action") != "benchmark":
        return {"ok": False, "status": 400,
                "error": "action الوحيدة: benchmark (قياس واقتراح فقط)"}
    res = run_benchmark()
    return {**res, "status": 200 if res["ok"] else 400}


def _summary_text(res):
    lines = ["benchmark بند 15 — ظلمة + جرافيك معًا (مولّد موسوم)",
             f"العتبات المعلنة قبل التشغيل: "
             f"{json.dumps(THRESHOLDS, ensure_ascii=False)}"]
    for r in res["cases"]:
        m = r["measured"]
        lines.append(
            f"- {r['case']}: dark={m['dark']} luma={m['mean_luma_scene']} "
            f"تباين_أسوأ={m['contrast_worst']} مقروء={m['readable_normal']} "
            f"حجب_إطار={m['occlusion_frame']} حجب_موضوع="
            f"{m['occlusion_subject']} رفع_شريط={m['band_lift']} "
            f"رفع_إطار={m['frame_lift']} banding={m['banding_verdict']} "
            f"look_pass={m['look_pass_candidate']} applied=False")
    for d, s in res["scores"].items():
        lines.append(f"حساب {d}: judged={s['judged']} tp={s['tp']} "
                     f"fp={s['fp']} fn={s['fn']} tn={s['tn']} "
                     f"مستبعد={s['excluded_grey_or_na']}")
    lines.append(f"ok={res['ok']} applied=False publish=False")
    lines.append(f"حد: {res['limit']}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="benchmark بند 15 ظلمة+جرافيك (قياس واقتراح فقط)")
    ap.add_argument("--benchmark", action="store_true",
                    help="تشغيل الحالات المولّدة الموسومة")
    ap.add_argument("--write", action="store_true",
                    help="كتابة النتائج JSON/TXT بجانب الوحدة")
    args = ap.parse_args(argv)
    if not args.benchmark:
        ap.error("--benchmark مطلوب")
    res = run_benchmark()
    if args.write:
        with open(os.path.join(HERE, "benchmark-ظلمة-جرافيك-15.json"),
                  "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        with open(os.path.join(HERE, "benchmark-ظلمة-جرافيك-15.txt"),
                  "w", encoding="utf-8") as f:
            f.write(_summary_text(res))
    print(_summary_text(res), end="")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
