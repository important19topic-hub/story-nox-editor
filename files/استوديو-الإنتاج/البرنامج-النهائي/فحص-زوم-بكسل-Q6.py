#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
فحص-زوم-بكسل-Q6.py — Q6 من البكسل لا من الخطة المعلنة.

الفجوة القائمة (أساس-R/زوم-وكاميرا-Q6.py): الفحص على خطة الحركة
المعلنة قبل الرندر؛ حدودها المعلنة حرفيًا «لا قياس بكسل بعد الرندر؛
حركة تُدخل من مسار لا يمر بالبوابة لا تُكشف هنا». خطة كاذبة (معلنة
بطيئة ومنفذة سريعة) تمرّ تلك البوابة.

هذه الوحدة المعزولة تقيس معدل تغير المقياس فعليًا من فريمات الفيديو
المرندر نفسه، بلا لمس برنامج.py ولا وحدة Q6 القائمة:

الطريقة (Fourier-Mellin / log-polar phase correlation، numpy فقط):
  طيف مقدار كل فريم ثابت تحت الإزاحة (بان لا يُقرأ زومًا)، ويتحول
  تغير المقياس فيه إلى إزاحة على محور log(radius) بمقدار ln(ratio).
  إعادة عينة الطيف على شبكة log-polar ثم phase correlation تعطي
  الإزاحة، ومنها ratio = exp(shift × Δlog r) بدقة subpixel (قطع مكافئ).
  لا OpenCV في الجهاز (فحص فعلي) فالتنفيذ numpy + ffmpeg لفك الفريمات.
الفك متدفق بذاكرة محدودة وخطوة عينات تكيفية معلنة للفيديو الطويل
(لا سقف فريمات يحوّل نهائيًا طويلًا ملتزمًا إلى error).

القياس على نوافذ منزلقة (افتراضي 0.5ث و0.25ث، خطوة 0.125ث):
  معدل النافذة = |ln(ratio)| / مدة النافذة × 100 (%/ث)، والذروة هي
  أقصى معدل نافذة. نافذة 0.5ث عند حد 10%/ث تعني نسبة مقياس 5.13%
  وهي في منطقة دقة المقدّر المثبتة (نسبة ≥2.5% بخطأ ≤0.13% على
  مركّب معروف النسبة؛ تحت ~1% منطقة ميتة تُقلّل القراءة ولا ترفعها،
  فلا حجب كاذب منها، لكن زومًا بطيئًا جدًا يُقرأ أقل من حقيقته).

الحجب: assert_video_zoom يرفع Q6PixelRejected إذا تجاوزت ذروة
المعدل المقاسة من البكسل الحد (افتراضي 10%/ث، نفس سقف Q6 القائم)
أو تعذّر التحقق (ثقة منخفضة في أغلب النوافذ = فشل مغلق لا قبول
صامت). compare_declared_vs_pixel يقارن حكم الخطة المعلنة (بوابة
Q6 القائمة نفسها) بحكم البكسل ويعلّم «خطة كاذبة» صراحة.

البان من البكسل (إغلاق حد «بان/دوران لا حكم بكسل لهما» في شق
البان): phase correlation إزاحية بين فريمي النافذة نفسها (نافذة
Hann، بحث |dx|≤W/4 و|dy|≤H/4، دقة subpixel بقطع مكافئ) تعطي
إزاحة نافذة العرض بالبكسل المفكوك، وتُحوَّل بنفس تعريف بوابة
الخطة حرفيًا: hypot(dx/W, dy/H)×100 % إطار في النافذة، والمعدل
قسمتها على مدة النافذة، والذروة أقصى معدل نافذة، والحد الافتراضي
12%/ث هو max_pan_rate_pct_per_sec القائم في Q6Config نفسه لا
عتبة جديدة. عينة بان قابلة للقياس فقط بثقة ≥20 وقمة ارتباط
≥0.08 (معايرة مركّبة: بان مرندر حتى CRF40 ثقة ≥157 وقمة ≥0.50،
ونافذة تعبر قطع مشهد ثقة ≈8.6 وقمة ≈0.036 فتُستبعد لا تُقرأ
بانًا كاذبًا، وزوم صافٍ قمة ≤0.39 وإزاحة وهمية صغيرة لا تبلغ
حد البان). check_video_camera يجمع حكمي الزوم والبان من قياس
واحد (blocked إن حجب أيٌّ منهما، unverifiable إن تعذر أيٌّ ولم
يُحجب شيء)، وCLI الافتراضي صار حكم الكاميرا الكامل (--zoom-only
للسلوك القديم). توافقًا مع القانوني برنامج.py الذي يستدعي
check_video_zoom وينسخ حقول الزوم فقط، بقي حكم check_video_zoom
زومًا فقط كما هو وحقول البان تُقاس وتُرفق في تقريره؛ حجب
التصدير القانوني على البان يحتاج ربط المنسق لحقول البان في
run_q6_pixel_export_gate (لم يُلمس برنامج.py هنا).

الدوران من البكسل (إغلاق الحد الباقي المعلن «الدوران بلا حكم
بكسل بعد»): نفس log-polar phase correlation لكن بقصّ مربع مركزي
ونافذة Hann دائرية — النافذة المستطيلة طيفها محوري ثابت لا يدور
مع المحتوى فيهيمن ويُخفي إزاحة الزاوية (مثبت تجريبيًا: دوران
5° قرأ 9° بقمة 0.016 بالنافذة المستطيلة، وقرأ 5.00° بقمة 0.119
بالدائرية والمربع المركزي). إزاحة محور الزاوية (720 خانة =
0.5°/خانة، subpixel بقطع مكافئ، بحث ±45° في النافذة) هي دوران
المحتوى: rotation_deg موجب = المحتوى يدور عكس عقارب الساعة على
الشاشة = لفّ الكاميرا مع عقاربها، والمعدل |rotation_deg|/مدة
النافذة °/ث وذروته أقصى نافذة كما في الزوم والبان. عينة دوران
قابلة للقياس فقط بثقة ≥15 وقمة ≥0.03 (معايرة مركّبة: دوران
حقيقي 0.75–15° ثقة 47–61 وقمة 0.10–0.13، نافذة قطع ثقة 6.6
وقمة 0.014 فتُستبعد لا تُقرأ دورانًا كاذبًا، ضجيج σ=8 ثقة 20.7
وقمة 0.045، وزوم/بان صافيان إزاحة زاوية 0.00° بثقة عالية فلا
حجب دوران كاذب منهما). لا حد دوران قائم في Q6Config ولا في
خطة الحركة (فحص فعلي: لا حقل دوران أصلًا)، فالحد هنا مقترح
محافظ بانتظار تأكيد لا مفروض صامتًا: 5°/ث، لأن إزاحة مماسية
عند ركن إطار 16:9 بهذا المعدل ≈5% إطار/ث (أقل من نصف حد
البان القائم 12%/ث)، ولأن 2.5° في نافذة 0.5ث فوق منطقة
المقدّر الدقيقة (≥0.75° بخطأ ≤0.14° مركّبًا؛ تحت ~0.5°/نافذة
منطقة ميتة تُقلّل القراءة ولا ترفعها). لذلك check_video_camera
يقيس الدوران ويرفق rotation_verdict وحالة الحد
rotation_limit_status="proposed_awaiting_confirmation" ولا
يُدخله في الحكم الكلي إلا بـenforce_rotation=True صريح (أو
check_video_rotation/assert_video_rotation كحكم موازٍ بنفس
العقد)؛ ربط بوابة التصدير القانونية وفرض الحد قرار المنسق
والمستخدم (لم يُلمس برنامج.py هنا).

حدود صريحة:
- المعدل متوسط نافذة لا لحظي: ذروة أقصر من النافذة تُخفف؛ نافذة
  0.25ث تخفف هذا ولا تلغيه. قفزة مقياس لحظية (snap) داخل نافذة
  تظهر كمعدل عالٍ فيُحجب، لكن توقيتها الدقيق غير محدد.
- يفترض أن تغير المقياس هو الحركة الغالبة في النافذة؛ قطع مشهد
  (cut) داخل النافذة يفسد عينتها (ثقة منخفضة عادة) ولا يُحسب زومًا
  إن استُبعدت، لكن قطعًا متكررًا قد يجعل الفيديو «غير قابل للتحقق».
- قياس الدوران من المربع المركزي وحده (min(H,W)² من الفريم
  المفكوك): دوران يظهر في الأطراف فقط خارج المربع لا يُقاس،
  وحركة موضوع مهيمن داخل المربع قد تُقرأ دورانًا كما في البان؛
  دوران >45° في نافذة واحدة خارج بحث المقدّر (عند حد 5°/ث
  ونافذة 0.5ث الدوران 2.5°، فالبحث هامش واسع فوق الحد)، وطيف
  المقدار متناظر π فالدوران يُقاس modulo 180° لا اتجاه مطلق.
  حد 5°/ث مقترح بانتظار تأكيد لا قائم في Q6Config، ولا يُفرض
  في check_video_camera إلا بـenforce_rotation=True صريح.
- قياس البان إزاحة غالبة في النافذة: حركة موضوع كبير مهيمن على
  الإطار قد تُقرأ بانًا، وزوم خارج المركز (reframe) يولّد إزاحة
  ظاهرية تُحسب بانًا كما تُحسب في خطة الحركة؛ على خام راوٍ حقيقي
  هذا غير مُتحقق منه بعد (P1).
- فريمات شبه خالية من الملمس (سواد/ضباب) = ثقة منخفضة = unverifiable.
- لا حكم بصري بشري؛ هذا قياس آلي على مركّب/مرندر.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

import numpy as np

VERSION = "q6-pixel-camera/3"
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MAX_RATE_PCT_S = 10.0     # نفس سقف Q6Config القائم
DEFAULT_MAX_PAN_RATE_PCT_S = 12.0  # max_pan_rate_pct_per_sec القائم نفسه
DEFAULT_MIN_CONFIDENCE = 8.0      # مركّب ملموس ≈50، فارغ =0 (معايرة بالاختبار)
DEFAULT_MIN_PAN_CONFIDENCE = 20.0  # بان مرندر ≥157، نافذة قطع ≈8.6
DEFAULT_MIN_PAN_PEAK = 0.08       # بان مرندر ≥0.50، نافذة قطع ≈0.036
# تحقق warp: إزاحة مقدرة قادرة على الحجب (معدلها فوق حد البان
# 12%/ث) يجب أن تفسّر الفريم التالي فعلًا —
# إزاحة الفريم الأول بها تخفض بقايا الفرق ≥30% أو تترك بقايا
# مطلقة ≤2.0 مستوى رمادي. اختفاء كابشن على خلفية مسطحة أعطى
# إزاحة زائفة 6.05% إطار بثقة 26.7 وقمة 0.091 (فوق العتبتين)
# وبقايا warp 2.43 بنسبة 1.0 (لا تحسن) فتُستبعد كنافذة قطع،
# بينما بان حقيقي ملموس بقاياه ~0 بنسبة ~0. معدل ≤12%/ث لا
# يستطيع الحجب أصلًا فلا يحتاج تحققًا — زوم سريع صافٍ يولّد
# إزاحة ظاهرية بمعدل صغير وبقايا warp عالية (المقياس تغيّر لا
# الإزاحة) واستبعاد نوافذه جعل البان unverifiable رغم حجبه
# بالزوم؛ التحقق بوابة على دليل الحجب وحده.
PAN_WARP_MAX_RESIDUAL_RATIO = 0.7
PAN_WARP_MAX_RESIDUAL_ABS = 2.0
PAN_WARP_EXEMPT_PCT = 0.5
# لا حد دوران في Q6Config ولا حقل دوران في خطة الحركة (فحص فعلي):
# 5°/ث مقترح محافظ بانتظار تأكيد — إزاحة مماسية عند ركن 16:9
# ≈5% إطار/ث (أقل من نصف حد البان 12%/ث)، و2.5°/نافذة 0.5ث في
# منطقة المقدّر الدقيقة. لا يُفرض إلا بـenforce_rotation=True.
PROPOSED_MAX_ROTATION_RATE_DEG_S = 5.0
ROTATION_LIMIT_STATUS = "proposed_awaiting_confirmation"
DEFAULT_MIN_ROTATION_CONFIDENCE = 15.0  # دوران حقيقي 47–61، قطع ≈6.6
DEFAULT_MIN_ROTATION_PEAK = 0.03        # دوران حقيقي 0.10–0.13، قطع ≈0.014
_MAX_LOG_RATIO = 0.35             # أقصى |ln ratio| مقبول في نافذة واحدة
_MAX_ROTATION_DEG_WINDOW = 45.0   # أقصى |دوران| يُبحث عنه في نافذة واحدة


class Q6PixelRejected(ValueError):
    """حجب من البكسل: يحمل التقرير كاملًا في .report."""

    def __init__(self, report):
        self.report = report
        pan = ""
        if report.get("peak_pan_rate_pct_s") is not None:
            pan = (f"، ذروة معدل بان مقاسة "
                   f"{report['peak_pan_rate_pct_s']}%/ث مقابل حد "
                   f"{report.get('max_pan_rate_pct_s')}%/ث")
        rotation = ""
        if report.get("rotation_enforced") \
                and report.get("peak_rotation_rate_deg_s") is not None:
            rotation = (f"، ذروة معدل دوران مقاسة "
                        f"{report['peak_rotation_rate_deg_s']}°/ث مقابل "
                        f"حد {report.get('max_rotation_rate_deg_s')}°/ث "
                        f"({report.get('rotation_limit_status')})")
        super().__init__(
            f"Q6 بكسل حجب ({report['verdict']}): ذروة معدل مقياس مقاسة "
            f"{report.get('peak_rate_pct_s')}%/ث مقابل حد "
            f"{report.get('max_rate_pct_s')}%/ث{pan}{rotation} — "
            f"{report.get('reason', '')}")


# ------------------------------------------------------------ مقدّر المقياس
_LP_CACHE: dict = {}


def _logpolar_spectrum(img: np.ndarray, na: int = 360, nr: int = 512,
                       rmin: float = 4.0):
    """طيف مقدار الفريم على شبكة log-polar + خطوة Δlog r."""
    h, w = img.shape
    key = (h, w, na, nr, rmin)
    if key not in _LP_CACHE:
        rmax = min(h, w) / 2.0 - 2.0
        if rmax <= rmin + 1:
            raise ValueError(f"فريم أصغر من أن يُقاس: {w}x{h}")
        angs = np.linspace(0, 2 * np.pi, na, endpoint=False)
        logr = np.linspace(np.log(rmin), np.log(rmax), nr)
        r = np.exp(logr)
        xs = w / 2.0 + np.outer(np.cos(angs), r)
        ys = h / 2.0 + np.outer(np.sin(angs), r)
        x0f, y0f = np.floor(xs), np.floor(ys)
        _LP_CACHE[key] = (
            np.clip(x0f.astype(int), 0, w - 2),
            np.clip(y0f.astype(int), 0, h - 2),
            xs - x0f, ys - y0f, float(logr[1] - logr[0]),
            np.outer(np.hanning(h), np.hanning(w)))
    x0, y0, fx, fy, dl, win = _LP_CACHE[key]
    spec = np.fft.fftshift(np.fft.fft2((img - img.mean()) * win))
    mag = np.log1p(np.abs(spec))
    lp = (mag[y0, x0] * (1 - fx) * (1 - fy) + mag[y0, x0 + 1] * fx * (1 - fy)
          + mag[y0 + 1, x0] * (1 - fx) * fy + mag[y0 + 1, x0 + 1] * fx * fy)
    # تمرير عالٍ على محور log r: طرح متوسط متحرك يزيل هيمنة الترددات الواطية
    k = 31
    pad = np.pad(lp, ((0, 0), (k // 2, k // 2)), mode="edge")
    cs = np.concatenate([np.zeros((lp.shape[0], 1)),
                         np.cumsum(pad, axis=1)], axis=1)
    return lp - (cs[:, k:] - cs[:, :-k]) / k, dl


def estimate_scale_ratio(frame_a, frame_b) -> dict:
    """نسبة مقياس frame_b إلى frame_a من البكسل وحده.

    ratio > 1 = اقتراب (zoom in)، < 1 = ابتعاد. confidence = قمة
    الارتباط مقسومة على متوسط |الارتباط| في منطقة البحث؛ فريم فارغ
    يعطي 0. لا يُستخدم أي إعلان خارجي هنا."""
    a = np.asarray(frame_a, dtype=float)
    b = np.asarray(frame_b, dtype=float)
    if a.shape != b.shape or a.ndim != 2:
        raise ValueError(f"فريمان رماديان بنفس الشكل مطلوبان: "
                         f"{a.shape} مقابل {b.shape}")
    if a.std() < 1e-6 or b.std() < 1e-6:
        return {"ratio": 1.0, "log_ratio": 0.0, "confidence": 0.0,
                "peak": 0.0, "note": "فريم بلا تباين — لا ملمس يُقاس"}
    la, dl = _logpolar_spectrum(a)
    lb, _ = _logpolar_spectrum(b)
    return _estimate_from_logpolar(la, lb, dl)


def _estimate_from_logpolar(la, lb, dl) -> dict:
    fa = np.fft.fft2(la - la.mean())
    fb = np.fft.fft2(lb - lb.mean())
    cross = fa * np.conj(fb)
    cross /= (np.abs(cross) + 1e-9)
    corr = np.fft.ifft2(cross).real
    nr = corr.shape[1]
    lim = int(_MAX_LOG_RATIO / dl)
    mask = np.zeros_like(corr, bool)
    mask[:, :lim + 1] = True
    mask[:, -lim:] = True
    searched = np.where(mask, corr, -1e9)
    iy, ix = np.unravel_index(int(np.argmax(searched)), searched.shape)
    shift = ix if ix <= nr // 2 else ix - nr
    peak = float(searched[iy, ix])
    ym, yp = float(corr[iy, (ix - 1) % nr]), float(corr[iy, (ix + 1) % nr])
    den = ym - 2.0 * peak + yp
    sub = max(-1.0, min(1.0, 0.5 * (ym - yp) / den)) if den else 0.0
    log_ratio = float((shift + sub) * dl)
    confidence = peak / (float(np.abs(searched[mask]).mean()) + 1e-12)
    return {"ratio": float(math.exp(log_ratio)), "log_ratio": log_ratio,
            "confidence": round(float(confidence), 2),
            "peak": round(peak, 5)}


# ------------------------------------------------------------ مقدّر البان
_HANN_CACHE: dict = {}


def estimate_pan_shift(frame_a, frame_b) -> dict:
    """إزاحة نافذة العرض بين فريمين من البكسل وحده (phase correlation).

    dx_px/dy_px موجبان = نافذة العرض تحركت يمينًا/أسفل (المحتوى
    ينزاح عكسها بصريًا) — اصطلاح موثق بمحصول معلوم الإزاحة في
    الاختبارات. pan_pct_frame بنفس تعريف بوابة الخطة حرفيًا:
    hypot(dx/W, dy/H)×100. البحث محدود بربع الإطار في كل اتجاه:
    إزاحة أكبر في نافذة واحدة لا تُقاس هنا (عند حد 12%/ث ونافذة
    0.5ث الإزاحة 6% إطار، فالربع هامش واسع فوق الحد). confidence
    قمة الارتباط على متوسط |الارتباط| في منطقة البحث، وpeak قمة
    الارتباط نفسها؛ نافذة تعبر قطع مشهد تعطي الاثنين منخفضين
    فتُستبعد بعتبتي DEFAULT_MIN_PAN_* لا تُقرأ بانًا كاذبًا."""
    a = np.asarray(frame_a, dtype=float)
    b = np.asarray(frame_b, dtype=float)
    if a.shape != b.shape or a.ndim != 2:
        raise ValueError(f"فريمان رماديان بنفس الشكل مطلوبان: "
                         f"{a.shape} مقابل {b.shape}")
    h, w = a.shape
    blank = {"dx_px": 0.0, "dy_px": 0.0, "dx_pct_frame": 0.0,
             "dy_pct_frame": 0.0, "pan_pct_frame": 0.0,
             "confidence": 0.0, "peak": 0.0,
             "warp_residual": None, "warp_residual_ratio": None,
             "warp_verified": False}
    if a.std() < 1e-6 or b.std() < 1e-6:
        return {**blank, "note": "فريم بلا تباين — لا ملمس يُقاس"}
    if (h, w) not in _HANN_CACHE:
        _HANN_CACHE[(h, w)] = np.outer(np.hanning(h), np.hanning(w))
    win = _HANN_CACHE[(h, w)]
    fa = np.fft.fft2((a - a.mean()) * win)
    fb = np.fft.fft2((b - b.mean()) * win)
    cross = fa * np.conj(fb)
    cross /= (np.abs(cross) + 1e-9)
    corr = np.fft.ifft2(cross).real
    mask = np.zeros_like(corr, bool)
    mask[:h // 4 + 1, :w // 4 + 1] = True
    mask[:h // 4 + 1, -w // 4:] = True
    mask[-h // 4:, :w // 4 + 1] = True
    mask[-h // 4:, -w // 4:] = True
    searched = np.where(mask, corr, -1e9)
    iy, ix = np.unravel_index(int(np.argmax(searched)), searched.shape)
    dy = iy if iy <= h // 2 else iy - h
    dx = ix if ix <= w // 2 else ix - w
    peak = float(searched[iy, ix])

    def _sub(ym, yp):
        den = ym - 2.0 * peak + yp
        return max(-1.0, min(1.0, 0.5 * (ym - yp) / den)) if den else 0.0

    dx_px = float(dx + _sub(float(corr[iy, (ix - 1) % w]),
                            float(corr[iy, (ix + 1) % w])))
    dy_px = float(dy + _sub(float(corr[(iy - 1) % h, ix]),
                            float(corr[(iy + 1) % h, ix])))
    confidence = peak / (float(np.abs(searched[mask]).mean()) + 1e-12)
    # تحقق warp بالإزاحة الصحيحة: B[y,x] ≈ A[y+dy, x+dx]
    idx, idy = int(round(dx_px)), int(round(dy_px))
    y0, y1 = max(0, -idy), min(h, h - idy)
    x0, x1 = max(0, -idx), min(w, w - idx)
    if y1 > y0 and x1 > x0:
        warp_res = float(np.abs(
            b[y0:y1, x0:x1] - a[y0 + idy:y1 + idy, x0 + idx:x1 + idx]
        ).mean())
        unshifted = float(np.abs(
            b[y0:y1, x0:x1] - a[y0:y1, x0:x1]).mean())
        warp_ratio = warp_res / (unshifted + 1e-9)
    else:
        warp_res, warp_ratio = None, None
    pan_pct = math.hypot(dx_px / w, dy_px / h) * 100.0
    warp_verified = bool(
        pan_pct <= PAN_WARP_EXEMPT_PCT
        or (warp_res is not None
            and (warp_ratio <= PAN_WARP_MAX_RESIDUAL_RATIO
                 or warp_res <= PAN_WARP_MAX_RESIDUAL_ABS)))
    return {"dx_px": round(dx_px, 3), "dy_px": round(dy_px, 3),
            "dx_pct_frame": round(dx_px / w * 100.0, 4),
            "dy_pct_frame": round(dy_px / h * 100.0, 4),
            "pan_pct_frame": round(pan_pct, 4),
            "confidence": round(float(confidence), 2),
            "peak": round(peak, 5),
            "warp_residual": (round(warp_res, 3)
                              if warp_res is not None else None),
            "warp_residual_ratio": (round(warp_ratio, 3)
                                    if warp_ratio is not None
                                    else None),
            "warp_verified": warp_verified}


# ------------------------------------------------------------ مقدّر الدوران
_ROT_LP_CACHE: dict = {}
_ROT_NA = 720   # خانات زاوية: 0.5°/خانة
_ROT_NR = 256   # خانات log r


def _logpolar_spectrum_rotation(img: np.ndarray):
    """طيف مقدار المربع المركزي بنافذة دائرية على شبكة log-polar.

    النافذة المستطيلة في _logpolar_spectrum طيفها محوري ثابت
    الاتجاه فيهمن على إزاحة الزاوية؛ القصّ المربع المركزي +
    Hann دائرية يجعلان النافذة متناحية فتدور إزاحة الزاوية مع
    المحتوى وحده (مثبت مركّبًا في رأس الوحدة)."""
    h, w = img.shape
    s = min(h, w)
    if s < 32:
        raise ValueError(f"فريم أصغر من أن يُقاس دورانه: {w}x{h}")
    if s not in _ROT_LP_CACHE:
        yy, xx = np.mgrid[0:s, 0:s]
        rr = np.hypot(xx - s / 2.0, yy - s / 2.0) / (s / 2.0)
        win = np.where(rr < 1.0,
                       0.5 * (1.0 + np.cos(np.pi * np.clip(rr, 0, 1))),
                       0.0)
        rmin, rmax = 4.0, s / 2.0 - 2.0
        angs = np.linspace(0, 2 * np.pi, _ROT_NA, endpoint=False)
        logr = np.linspace(np.log(rmin), np.log(rmax), _ROT_NR)
        r = np.exp(logr)
        xs = s / 2.0 + np.outer(np.cos(angs), r)
        ys = s / 2.0 + np.outer(np.sin(angs), r)
        x0f, y0f = np.floor(xs), np.floor(ys)
        _ROT_LP_CACHE[s] = (
            np.clip(x0f.astype(int), 0, s - 2),
            np.clip(y0f.astype(int), 0, s - 2),
            xs - x0f, ys - y0f, float(logr[1] - logr[0]), win)
    x0, y0, fx, fy, dl, win = _ROT_LP_CACHE[s]
    y0c, x0c = (h - s) // 2, (w - s) // 2
    sq = img[y0c:y0c + s, x0c:x0c + s]
    spec = np.fft.fftshift(np.fft.fft2((sq - sq.mean()) * win))
    mag = np.log1p(np.abs(spec))
    lp = (mag[y0, x0] * (1 - fx) * (1 - fy) + mag[y0, x0 + 1] * fx * (1 - fy)
          + mag[y0 + 1, x0] * (1 - fx) * fy + mag[y0 + 1, x0 + 1] * fx * fy)
    k = 31
    pad = np.pad(lp, ((0, 0), (k // 2, k // 2)), mode="edge")
    cs = np.concatenate([np.zeros((lp.shape[0], 1)),
                         np.cumsum(pad, axis=1)], axis=1)
    return lp - (cs[:, k:] - cs[:, :-k]) / k, dl


def _estimate_rotation_from_logpolar(la, lb, dl) -> dict:
    fa = np.fft.fft2(la - la.mean())
    fb = np.fft.fft2(lb - lb.mean())
    cross = fa * np.conj(fb)
    cross /= (np.abs(cross) + 1e-9)
    corr = np.fft.ifft2(cross).real
    na, nr = corr.shape
    deg_per_bin = 360.0 / na
    amax = int(_MAX_ROTATION_DEG_WINDOW / deg_per_bin)
    lim = int(_MAX_LOG_RATIO / dl)
    mask = np.zeros_like(corr, bool)
    rows = list(range(0, amax + 1)) + list(range(na - amax, na))
    cols = list(range(0, lim + 1)) + list(range(nr - lim, nr))
    mask[np.ix_(rows, cols)] = True
    searched = np.where(mask, corr, -1e9)
    iy, ix = np.unravel_index(int(np.argmax(searched)), searched.shape)
    shift = iy if iy <= na // 2 else iy - na
    peak = float(searched[iy, ix])
    ym = float(corr[(iy - 1) % na, ix])
    yp = float(corr[(iy + 1) % na, ix])
    den = ym - 2.0 * peak + yp
    sub = max(-1.0, min(1.0, 0.5 * (ym - yp) / den)) if den else 0.0
    rotation_deg = float((shift + sub) * deg_per_bin)
    confidence = peak / (float(np.abs(searched[mask]).mean()) + 1e-12)
    return {"rotation_deg": round(rotation_deg, 3),
            "abs_rotation_deg": round(abs(rotation_deg), 3),
            "confidence": round(float(confidence), 2),
            "peak": round(peak, 5)}


def estimate_rotation(frame_a, frame_b) -> dict:
    """دوران المحتوى بين فريمين من البكسل وحده (log-polar).

    rotation_deg موجب = المحتوى دار عكس عقارب الساعة على الشاشة
    (لفّ كاميرا مع عقاربها) — اصطلاح موثق بمحصول معلوم الدوران
    في الاختبارات. البحث ±45° في النافذة و|ln ratio|≤0.35 معًا
    فزوم مصاحب لا يفسد قياس الزاوية، وطيف المقدار ثابت تحت
    البان فبان صافٍ يقرأ 0°. confidence قمة الارتباط على متوسط
    |الارتباط| في منطقة البحث، وpeak القمة نفسها؛ نافذة تعبر
    قطع مشهد تعطي الاثنين منخفضين فتُستبعد بعتبتي
    DEFAULT_MIN_ROTATION_* لا تُقرأ دورانًا كاذبًا."""
    a = np.asarray(frame_a, dtype=float)
    b = np.asarray(frame_b, dtype=float)
    if a.shape != b.shape or a.ndim != 2:
        raise ValueError(f"فريمان رماديان بنفس الشكل مطلوبان: "
                         f"{a.shape} مقابل {b.shape}")
    blank = {"rotation_deg": 0.0, "abs_rotation_deg": 0.0,
             "confidence": 0.0, "peak": 0.0}
    if a.std() < 1e-6 or b.std() < 1e-6:
        return {**blank, "note": "فريم بلا تباين — لا ملمس يُقاس"}
    la, dl = _logpolar_spectrum_rotation(a)
    lb, _ = _logpolar_spectrum_rotation(b)
    return _estimate_rotation_from_logpolar(la, lb, dl)


# ------------------------------------------------------------ فك الفريمات
def probe_video(path: str) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,avg_frame_rate,r_frame_rate",
         "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise ValueError(f"ffprobe فشل على {path}: {out.stderr.strip()[:300]}")
    data = json.loads(out.stdout)
    st = data["streams"][0]
    fps = 0.0
    for key in ("avg_frame_rate", "r_frame_rate"):
        num, _, den = str(st.get(key, "0/1")).partition("/")
        if float(den or 1) > 0 and float(num) > 0:
            fps = float(num) / float(den)
            break
    if fps <= 0:
        raise ValueError(f"fps غير محسوم من ffprobe: {st}")
    return {"width": int(st["width"]), "height": int(st["height"]),
            "fps": fps, "duration": float(data["format"]["duration"])}


def decode_gray_frames(path: str, width: int = 320,
                       max_fps: float = 30.0, max_frames: int = 3600):
    """فريمات رمادية مصغرة عبر ffmpeg pipe. يرجع (frames, fps_فعلي).

    التصغير لعرض 320 يكفي لطيف المقياس ويبقي الذاكرة محدودة؛
    max_frames سقف صريح (3600 = دقيقتان عند 30fps) لا ابتلاع صامت:
    تجاوزه خطأ يطلب تقصير المقطع أو رفع السقف صراحة."""
    info = probe_video(path)
    fps = min(info["fps"], max_fps)
    height = max(2, int(round(width * info["height"] / info["width"] / 2)) * 2)
    vf = f"fps={fps:.3f},scale={width}:{height},format=gray"
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", vf,
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, timeout=600)
    if proc.returncode != 0:
        raise ValueError(f"ffmpeg فك فريمات فشل: "
                         f"{proc.stderr.decode(errors='replace')[:300]}")
    frame_bytes = width * height
    n = len(proc.stdout) // frame_bytes
    if n > max_frames:
        raise ValueError(f"{n} فريمًا يتجاوز سقف {max_frames} — قصّر المقطع "
                         "أو ارفع max_frames صراحة")
    if n < 2:
        raise ValueError(f"فريمات غير كافية للقياس: {n}")
    frames = np.frombuffer(proc.stdout[:n * frame_bytes],
                           dtype=np.uint8).reshape(n, height, width)
    return frames, fps, info


# ------------------------------------------------------------ قياس الفيديو
MAX_STARTS_PER_WINDOW = 300   # سقف عينات لكل نافذة: خطوة تكيفية معلنة للطويل


def measure_video(path: str, windows_s=(0.5, 0.25), step_s: float = 0.125,
                  min_confidence: float = DEFAULT_MIN_CONFIDENCE,
                  min_pan_confidence: float = DEFAULT_MIN_PAN_CONFIDENCE,
                  min_pan_peak: float = DEFAULT_MIN_PAN_PEAK,
                  min_rotation_confidence: float =
                  DEFAULT_MIN_ROTATION_CONFIDENCE,
                  min_rotation_peak: float = DEFAULT_MIN_ROTATION_PEAK,
                  max_frames: int | None = None) -> dict:
    """ذروة معدل تغير المقياس من بكسل الفيديو المرندر، بنوافذ منزلقة.

    فكّ متدفق (ffmpeg pipe فريمًا فريمًا) وlog-polar فقط للفريمات
    اللازمة كبداية/نهاية نافذة، وبدايات معلّقة تُحذف بعد آخر نافذة
    لها: ذاكرة محدودة مهما طال النهائي، فلا سقف 3600 فريم يحوّل
    فيديو قصة طويلًا ملتزمًا إلى error حاجب. للطويل تتسع خطوة
    العينات تكيفيًا (سقف MAX_STARTS_PER_WINDOW بداية لكل نافذة)
    وتُعلن في step_s/adaptive_step: ذروة أقصر من الخطوة التكيفية
    قد تقع بين عينتين فلا تُقاس — حدّ معلن لا تغطية مخترعة.
    max_frames الصريح وحده يفرض سقفًا (توافق مستدعٍ يطلبه)."""
    info = probe_video(path)
    fps = min(info["fps"], 30.0)
    width = 320
    height = max(2, int(round(width * info["height"] / info["width"] / 2)) * 2)
    duration = float(info["duration"])
    step_eff = float(step_s)
    if duration > 0 and duration / step_eff > MAX_STARTS_PER_WINDOW:
        step_eff = duration / MAX_STARTS_PER_WINDOW
    ks = [max(1, int(round(w * fps))) for w in windows_s]
    step = max(1, int(round(step_eff * fps)))
    # جدول: فهرس نهاية -> [(بداية، k)] وآخر نهاية لكل بداية للحذف
    ends: dict[int, list[tuple[int, int]]] = {}
    last_end: dict[int, int] = {}
    est_frames = int(duration * fps) + int(fps) + 2  # هامش تقريب مدة الحاوية؛ عينات بعد النهاية الفعلية لا تُقيَّم
    for k in ks:
        for i in range(0, max(0, est_frames - k), step):
            ends.setdefault(i + k, []).append((i, k))
            last_end[i] = max(last_end.get(i, 0), i + k)
    needed = set(last_end) | set(ends)
    vf = f"fps={fps:.3f},scale={width}:{height},format=gray"
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", vf,
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    frame_bytes = width * height
    pending: dict[int, object] = {}
    samples = []
    n = 0
    try:
        while True:
            buf = proc.stdout.read(frame_bytes)
            if len(buf) < frame_bytes:
                break
            i = n
            n += 1
            if max_frames is not None and n > max_frames:
                raise ValueError(
                    f"{n} فريمًا يتجاوز سقف {max_frames} الصريح — "
                    "قصّر المقطع أو ارفع max_frames صراحة")
            if i not in needed:
                continue
            frame = np.frombuffer(buf, dtype=np.uint8).reshape(height, width)
            lp = None if float(frame.std()) < 1e-6 else \
                _logpolar_spectrum(frame.astype(float))
            rot_lp = None if lp is None else \
                _logpolar_spectrum_rotation(frame.astype(float))
            if i in last_end:
                # الفريم نفسه بجانب طيفه: البان يُقاس من الفريمين
                # الخامين للنافذة نفسها، ويُحذف مع بدايته بعد آخر
                # نافذة لها فتبقى الذاكرة محدودة كما كانت.
                pending[i] = (lp, frame, rot_lp)
            for start, k in ends.get(i, []):
                a_lp, a_frame, a_rot_lp = pending.get(
                    start, (None, None, None))
                if a_lp is None or lp is None:
                    est = {"ratio": 1.0, "log_ratio": 0.0, "confidence": 0.0}
                else:
                    est = _estimate_from_logpolar(a_lp[0], lp[0], a_lp[1])
                if a_frame is None:
                    pan = {"dx_px": 0.0, "dy_px": 0.0,
                           "pan_pct_frame": 0.0,
                           "confidence": 0.0, "peak": 0.0,
                           "warp_residual": None,
                           "warp_residual_ratio": None,
                           "warp_verified": False}
                else:
                    pan = estimate_pan_shift(a_frame, frame)
                if a_rot_lp is None or rot_lp is None:
                    rot = {"rotation_deg": 0.0,
                           "confidence": 0.0, "peak": 0.0}
                else:
                    rot = _estimate_rotation_from_logpolar(
                        a_rot_lp[0], rot_lp[0], a_rot_lp[1])
                dt = k / fps
                samples.append({
                    "t": round(start / fps, 3), "window_s": round(dt, 3),
                    "ratio": round(est["ratio"], 5),
                    "rate_pct_s": round(abs(est["log_ratio"]) / dt * 100.0, 3),
                    "signed_rate_pct_s": round(
                        est["log_ratio"] / dt * 100.0, 3),
                    "confidence": est["confidence"],
                    "usable": est["confidence"] >= min_confidence,
                    "pan_dx_px": pan["dx_px"], "pan_dy_px": pan["dy_px"],
                    "pan_rate_pct_s": round(pan["pan_pct_frame"] / dt, 3),
                    "pan_confidence": pan["confidence"],
                    "pan_peak": pan["peak"],
                    "pan_warp_residual": pan.get("warp_residual"),
                    "pan_warp_residual_ratio": pan.get(
                        "warp_residual_ratio"),
                    "pan_warp_verified": bool(
                        pan.get("warp_verified")),
                    "pan_usable": bool(
                        pan["confidence"] >= min_pan_confidence
                        and pan["peak"] >= min_pan_peak
                        and (pan["pan_pct_frame"] / dt
                             <= DEFAULT_MAX_PAN_RATE_PCT_S
                             or pan.get("warp_verified"))),
                    "rotation_deg": rot["rotation_deg"],
                    "rotation_rate_deg_s": round(
                        abs(rot["rotation_deg"]) / dt, 3),
                    "signed_rotation_rate_deg_s": round(
                        rot["rotation_deg"] / dt, 3),
                    "rotation_confidence": rot["confidence"],
                    "rotation_peak": rot["peak"],
                    "rotation_usable": bool(
                        rot["confidence"] >= min_rotation_confidence
                        and rot["peak"] >= min_rotation_peak)})
            # حذف بدايات اكتملت نوافذها (ذاكرة محدودة)
            for start in [s0 for s0 in pending if last_end.get(s0, -1) <= i]:
                del pending[start]
    finally:
        if proc.poll() is None:
            proc.kill()
        err = proc.stderr.read().decode(errors="replace") if proc.stderr else ""
        proc.wait()
    if proc.returncode not in (0, -9) and n < 2:
        raise ValueError(f"ffmpeg فك فريمات فشل: {err[:300]}")
    if n < 2:
        raise ValueError(f"فريمات غير كافية للقياس: {n}")
    samples.sort(key=lambda s: (s["t"], -s["window_s"]))
    usable = [s for s in samples if s["usable"]]
    peak = max(usable, key=lambda s: s["rate_pct_s"], default=None)
    pan_usable = [s for s in samples if s["pan_usable"]]
    pan_peak = max(pan_usable, key=lambda s: s["pan_rate_pct_s"],
                   default=None)
    rot_usable = [s for s in samples if s["rotation_usable"]]
    rot_peak = max(rot_usable, key=lambda s: s["rotation_rate_deg_s"],
                   default=None)
    return {
        "version": VERSION, "path": os.path.abspath(path),
        "source": info, "decoded_fps": round(fps, 3),
        "decoded_frames": int(n),
        "windows_s": list(windows_s), "step_s": round(step_eff, 4),
        "step_s_requested": step_s,
        "adaptive_step": bool(step_eff > float(step_s) + 1e-12),
        "min_confidence": min_confidence,
        "samples": len(samples), "usable_samples": len(usable),
        "usable_fraction": round(len(usable) / len(samples), 3)
        if samples else 0.0,
        "peak_rate_pct_s": peak["rate_pct_s"] if peak else None,
        "peak_sample": peak,
        "median_rate_pct_s": round(float(np.median(
            [s["rate_pct_s"] for s in usable])), 3) if usable else None,
        "min_pan_confidence": min_pan_confidence,
        "min_pan_peak": min_pan_peak,
        "pan_usable_samples": len(pan_usable),
        "pan_usable_fraction": round(len(pan_usable) / len(samples), 3)
        if samples else 0.0,
        "peak_pan_rate_pct_s": pan_peak["pan_rate_pct_s"]
        if pan_peak else None,
        "peak_pan_sample": pan_peak,
        "median_pan_rate_pct_s": round(float(np.median(
            [s["pan_rate_pct_s"] for s in pan_usable])), 3)
        if pan_usable else None,
        "min_rotation_confidence": min_rotation_confidence,
        "min_rotation_peak": min_rotation_peak,
        "rotation_usable_samples": len(rot_usable),
        "rotation_usable_fraction": round(
            len(rot_usable) / len(samples), 3) if samples else 0.0,
        "peak_rotation_rate_deg_s": rot_peak["rotation_rate_deg_s"]
        if rot_peak else None,
        "peak_rotation_sample": rot_peak,
        "median_rotation_rate_deg_s": round(float(np.median(
            [s["rotation_rate_deg_s"] for s in rot_usable])), 3)
        if rot_usable else None,
        "samples_detail": samples,
    }


def _zoom_verdict(m: dict, max_rate_pct_s: float):
    if m["usable_fraction"] < 0.5 or m["peak_rate_pct_s"] is None:
        return "unverifiable", (
            f"عينات زوم قابلة للقياس {m['usable_samples']}/{m['samples']} "
            f"(ثقة ≥{m['min_confidence']}) — لا قبول صامت بلا ملمس")
    if m["peak_rate_pct_s"] > max_rate_pct_s:
        return "blocked", (
            f"ذروة زوم {m['peak_rate_pct_s']}%/ث عند t="
            f"{m['peak_sample']['t']}ث (نافذة "
            f"{m['peak_sample']['window_s']}ث، نسبة مقياس "
            f"{m['peak_sample']['ratio']}) تتجاوز {max_rate_pct_s}%/ث")
    return "pass", (
        f"ذروة زوم مقاسة {m['peak_rate_pct_s']}%/ث ≤ {max_rate_pct_s}%/ث")


def _pan_verdict(m: dict, max_pan_rate_pct_s: float):
    if m["pan_usable_fraction"] < 0.5 or m["peak_pan_rate_pct_s"] is None:
        return "unverifiable", (
            f"عينات بان قابلة للقياس "
            f"{m['pan_usable_samples']}/{m['samples']} "
            f"(ثقة ≥{m['min_pan_confidence']} وقمة "
            f"≥{m['min_pan_peak']}) — لا قبول صامت بلا ملمس")
    if m["peak_pan_rate_pct_s"] > max_pan_rate_pct_s:
        s = m["peak_pan_sample"]
        return "blocked", (
            f"ذروة بان {m['peak_pan_rate_pct_s']}% إطار/ث عند t="
            f"{s['t']}ث (نافذة {s['window_s']}ث، إزاحة "
            f"dx={s['pan_dx_px']}px dy={s['pan_dy_px']}px) تتجاوز "
            f"{max_pan_rate_pct_s}%/ث")
    return "pass", (
        f"ذروة بان مقاسة {m['peak_pan_rate_pct_s']}% إطار/ث ≤ "
        f"{max_pan_rate_pct_s}%/ث")


def _rotation_verdict(m: dict, max_rotation_rate_deg_s: float):
    if m["rotation_usable_fraction"] < 0.5 \
            or m["peak_rotation_rate_deg_s"] is None:
        return "unverifiable", (
            f"عينات دوران قابلة للقياس "
            f"{m['rotation_usable_samples']}/{m['samples']} "
            f"(ثقة ≥{m['min_rotation_confidence']} وقمة "
            f"≥{m['min_rotation_peak']}) — لا قبول صامت بلا ملمس")
    if m["peak_rotation_rate_deg_s"] > max_rotation_rate_deg_s:
        s = m["peak_rotation_sample"]
        return "blocked", (
            f"ذروة دوران {m['peak_rotation_rate_deg_s']}°/ث عند t="
            f"{s['t']}ث (نافذة {s['window_s']}ث، دوران "
            f"{s['rotation_deg']}°) تتجاوز "
            f"{max_rotation_rate_deg_s}°/ث")
    return "pass", (
        f"ذروة دوران مقاسة {m['peak_rotation_rate_deg_s']}°/ث ≤ "
        f"{max_rotation_rate_deg_s}°/ث")


def check_video_zoom(path: str,
                     max_rate_pct_s: float = DEFAULT_MAX_RATE_PCT_S,
                     **kw) -> dict:
    """حكم زوم البكسل: pass / blocked / unverifiable (فشل مغلق).

    الحكم زوم فقط توافقًا مع القانوني برنامج.py الذي يستدعي هذه
    الدالة وينسخ حقول الزوم؛ حقول البان مقاسة ومرفقة في التقرير
    نفسه، وحكم الكاميرا الكامل في check_video_camera."""
    m = measure_video(path, **kw)
    verdict, reason = _zoom_verdict(m, max_rate_pct_s)
    return {**m, "max_rate_pct_s": max_rate_pct_s,
            "verdict": verdict, "reason": reason,
            "ok": verdict == "pass"}


def check_video_pan(path: str,
                    max_pan_rate_pct_s: float =
                    DEFAULT_MAX_PAN_RATE_PCT_S,
                    **kw) -> dict:
    """حكم بان البكسل وحده: pass / blocked / unverifiable."""
    m = measure_video(path, **kw)
    verdict, reason = _pan_verdict(m, max_pan_rate_pct_s)
    return {**m, "max_pan_rate_pct_s": max_pan_rate_pct_s,
            "verdict": verdict, "reason": reason,
            "ok": verdict == "pass"}


def check_video_rotation(path: str,
                         max_rotation_rate_deg_s: float =
                         PROPOSED_MAX_ROTATION_RATE_DEG_S,
                         **kw) -> dict:
    """حكم دوران البكسل وحده: pass / blocked / unverifiable.

    استدعاؤها صراحة هو الفرض؛ حدها الافتراضي مقترح بانتظار تأكيد
    (rotation_limit_status في التقرير) لا حد Q6Config قائم."""
    m = measure_video(path, **kw)
    verdict, reason = _rotation_verdict(m, max_rotation_rate_deg_s)
    return {**m, "max_rotation_rate_deg_s": max_rotation_rate_deg_s,
            "rotation_limit_status": ROTATION_LIMIT_STATUS,
            "rotation_enforced": True,
            "rotation_verdict": verdict,
            "verdict": verdict,
            "reason": f"دوران: {reason} (حد "
                      f"{max_rotation_rate_deg_s}°/ث "
                      f"{ROTATION_LIMIT_STATUS})",
            "ok": verdict == "pass"}


def check_video_camera(path: str,
                       max_rate_pct_s: float = DEFAULT_MAX_RATE_PCT_S,
                       max_pan_rate_pct_s: float =
                       DEFAULT_MAX_PAN_RATE_PCT_S,
                       max_rotation_rate_deg_s: float =
                       PROPOSED_MAX_ROTATION_RATE_DEG_S,
                       enforce_rotation: bool = False,
                       **kw) -> dict:
    """حكم كاميرا كامل من قياس واحد: زوم وبان، ودوران مقاس مرفق.

    blocked إن حجب الزوم أو البان (والسبب يسمي المحجوب)،
    unverifiable إن تعذر التحقق من أيٍّ منهما ولم يُحجب شيء
    (فشل مغلق)، pass إن مرّا بقياس فعلي. الدوران يُقاس دائمًا
    وrotation_verdict في التقرير، لكن حده مقترح بانتظار تأكيد
    فلا يدخل الحكم الكلي إلا بـenforce_rotation=True صريح —
    عندها blocked/unverifiable منه يحجبان كالزوم والبان."""
    m = measure_video(path, **kw)
    zoom_verdict, zoom_reason = _zoom_verdict(m, max_rate_pct_s)
    pan_verdict, pan_reason = _pan_verdict(m, max_pan_rate_pct_s)
    rotation_verdict, rotation_reason = _rotation_verdict(
        m, max_rotation_rate_deg_s)
    parts = [zoom_verdict, pan_verdict]
    if enforce_rotation:
        parts.append(rotation_verdict)
    if "blocked" in parts:
        verdict = "blocked"
    elif "unverifiable" in parts:
        verdict = "unverifiable"
    else:
        verdict = "pass"
    rotation_note = "" if enforce_rotation else \
        " [مقاس فقط، حد مقترح بانتظار تأكيد، غير مفروض في الحكم]"
    return {**m, "max_rate_pct_s": max_rate_pct_s,
            "max_pan_rate_pct_s": max_pan_rate_pct_s,
            "max_rotation_rate_deg_s": max_rotation_rate_deg_s,
            "rotation_limit_status": ROTATION_LIMIT_STATUS,
            "rotation_enforced": bool(enforce_rotation),
            "zoom_verdict": zoom_verdict, "pan_verdict": pan_verdict,
            "rotation_verdict": rotation_verdict,
            "verdict": verdict,
            "reason": f"زوم: {zoom_reason}؛ بان: {pan_reason}؛ "
                      f"دوران: {rotation_reason}{rotation_note}",
            "ok": verdict == "pass"}


def assert_video_zoom(path: str,
                      max_rate_pct_s: float = DEFAULT_MAX_RATE_PCT_S,
                      **kw) -> dict:
    """بوابة بعد الرندر: ترفع Q6PixelRejected عند التجاوز أو تعذر التحقق."""
    report = check_video_zoom(path, max_rate_pct_s, **kw)
    if not report["ok"]:
        raise Q6PixelRejected(report)
    return report


def assert_video_rotation(path: str,
                          max_rotation_rate_deg_s: float =
                          PROPOSED_MAX_ROTATION_RATE_DEG_S,
                          **kw) -> dict:
    """بوابة دوران بعد الرندر: ترفع عند التجاوز أو تعذر التحقق."""
    report = check_video_rotation(path, max_rotation_rate_deg_s, **kw)
    if not report["ok"]:
        raise Q6PixelRejected(report)
    return report


def assert_video_camera(path: str,
                        max_rate_pct_s: float = DEFAULT_MAX_RATE_PCT_S,
                        max_pan_rate_pct_s: float =
                        DEFAULT_MAX_PAN_RATE_PCT_S,
                        max_rotation_rate_deg_s: float =
                        PROPOSED_MAX_ROTATION_RATE_DEG_S,
                        enforce_rotation: bool = False,
                        **kw) -> dict:
    """بوابة كاميرا بعد الرندر: ترفع عند حجب زوم أو بان أو تعذر
    أيٍّ، وعند حجب/تعذر الدوران إن فُرض صراحة بـenforce_rotation."""
    report = check_video_camera(path, max_rate_pct_s,
                                max_pan_rate_pct_s,
                                max_rotation_rate_deg_s,
                                enforce_rotation, **kw)
    if not report["ok"]:
        raise Q6PixelRejected(report)
    return report


# ------------------------------------------------------------ خطة معلنة مقابل بكسل
def _load_q6_plan_module():
    import importlib.util
    path = os.path.join(HERE, "أساس-R", "زوم-وكاميرا-Q6.py")
    spec = importlib.util.spec_from_file_location("q6_plan_pixel_check", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["q6_plan_pixel_check"] = mod
    spec.loader.exec_module(mod)
    return mod


def compare_declared_vs_pixel(declared_moves, video_path: str,
                              max_rate_pct_s: float =
                              DEFAULT_MAX_RATE_PCT_S,
                              max_pan_rate_pct_s: float =
                              DEFAULT_MAX_PAN_RATE_PCT_S,
                              max_rotation_rate_deg_s: float =
                              PROPOSED_MAX_ROTATION_RATE_DEG_S,
                              enforce_rotation: bool = False) -> dict:
    """حكم الخطة المعلنة (بوابة Q6 القائمة) مقابل حكم بكسل الكاميرا.

    declared_lie = الخطة مقبولة معلنةً والبكسل يحجب (زومًا أو
    بانًا، ودورانًا إن فُرض صراحة): هذا بالضبط ما لا تكشفه بوابة
    الخطة وحدها — وخطة الحركة لا حقل دوران فيها أصلًا، فدوران
    سريع منفذ بلا إعلان يظهر في declared_lie_rotation دائمًا
    (قياس معلن) ولا يقلب declared_lie/ok إلا بـenforce_rotation
    لأن حد الدوران مقترح بانتظار تأكيد."""
    q6 = _load_q6_plan_module()
    plan = q6.check_moves(declared_moves,
                          q6.Q6Config(max_scale_rate_pct_per_sec=
                                      max_rate_pct_s,
                                      max_pan_rate_pct_per_sec=
                                      max_pan_rate_pct_s))
    pixel = check_video_camera(video_path, max_rate_pct_s,
                               max_pan_rate_pct_s,
                               max_rotation_rate_deg_s,
                               enforce_rotation)
    plan_peak = max((mv["peak_scale_rate_pct_s"] or 0
                     for mv in plan["moves"]), default=0.0)
    plan_pan_peak = max((mv["peak_pan_rate_pct_s"] or 0
                         for mv in plan["moves"]), default=0.0)
    return {
        "declared_plan_ok": plan["ok"],
        "declared_peak_rate_pct_s": plan_peak,
        "declared_peak_pan_rate_pct_s": plan_pan_peak,
        "declared_violations": [v["code"] for v in plan["violations"]],
        "pixel_verdict": pixel["verdict"],
        "pixel_zoom_verdict": pixel["zoom_verdict"],
        "pixel_pan_verdict": pixel["pan_verdict"],
        "pixel_peak_rate_pct_s": pixel["peak_rate_pct_s"],
        "pixel_peak_sample": pixel["peak_sample"],
        "pixel_peak_pan_rate_pct_s": pixel["peak_pan_rate_pct_s"],
        "pixel_peak_pan_sample": pixel["peak_pan_sample"],
        "pixel_rotation_verdict": pixel["rotation_verdict"],
        "pixel_peak_rotation_rate_deg_s":
            pixel["peak_rotation_rate_deg_s"],
        "pixel_peak_rotation_sample": pixel["peak_rotation_sample"],
        "rotation_limit_status": ROTATION_LIMIT_STATUS,
        "rotation_enforced": bool(enforce_rotation),
        "declared_lie_rotation": bool(
            plan["ok"] and pixel["rotation_verdict"] == "blocked"),
        "declared_lie": bool(plan["ok"] and pixel["verdict"] == "blocked"),
        "ok": bool(plan["ok"] and pixel["ok"]),
        "pixel_report": {k: v for k, v in pixel.items()
                         if k != "samples_detail"},
    }


def format_report(report: dict) -> str:
    lines = [
        "فحص زوم Q6 من البكسل (لا من الخطة المعلنة)",
        f"الملف: {report['path']}",
        f"المصدر: {report['source']['width']}x{report['source']['height']} "
        f"@{report['source']['fps']:.2f}fps، مدة "
        f"{report['source']['duration']:.2f}ث؛ فُكّ "
        f"{report['decoded_frames']} فريمًا عند {report['decoded_fps']}fps",
        f"نوافذ {report['windows_s']}ث خطوة {report['step_s']}ث؛ عينات "
        f"قابلة {report['usable_samples']}/{report['samples']}",
        f"ذروة معدل مقياس مقاسة: {report['peak_rate_pct_s']}%/ث "
        f"(وسيط {report['median_rate_pct_s']}%/ث) مقابل حد "
        f"{report.get('max_rate_pct_s', DEFAULT_MAX_RATE_PCT_S)}%/ث",
    ]
    if report.get("peak_pan_rate_pct_s") is not None \
            or "pan_usable_samples" in report:
        lines.append(
            f"ذروة معدل بان مقاسة: {report.get('peak_pan_rate_pct_s')}"
            f"% إطار/ث (وسيط {report.get('median_pan_rate_pct_s')}%/ث، "
            f"عينات بان قابلة {report.get('pan_usable_samples')}/"
            f"{report['samples']}) مقابل حد "
            f"{report.get('max_pan_rate_pct_s',
                          DEFAULT_MAX_PAN_RATE_PCT_S)}%/ث")
    if "rotation_usable_samples" in report:
        lines.append(
            f"ذروة معدل دوران مقاسة: "
            f"{report.get('peak_rotation_rate_deg_s')}°/ث (وسيط "
            f"{report.get('median_rotation_rate_deg_s')}°/ث، عينات "
            f"دوران قابلة {report.get('rotation_usable_samples')}/"
            f"{report['samples']}) مقابل حد مقترح "
            f"{report.get('max_rotation_rate_deg_s',
                          PROPOSED_MAX_ROTATION_RATE_DEG_S)}°/ث "
            f"({report.get('rotation_limit_status',
                           ROTATION_LIMIT_STATUS)}، "
            f"مفروض={bool(report.get('rotation_enforced'))})")
    lines.append(f"الحكم: {report['verdict']} — {report['reason']}")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    """CLI قابل للربط من القانوني برنامج.py (نفس سلوك __main__ حرفيًا)."""
    import argparse
    p = argparse.ArgumentParser(
        description="Q6 من البكسل: قياس معدل زوم وبان ودوران فيديو "
                    "مرندر وحجب >الحد (الدوران مقاس فقط افتراضيًا: "
                    "حده مقترح بانتظار تأكيد، --enforce-rotation "
                    "لفرضه صراحة)")
    p.add_argument("video")
    p.add_argument("--max-rate", type=float,
                   default=DEFAULT_MAX_RATE_PCT_S)
    p.add_argument("--max-pan-rate", type=float,
                   default=DEFAULT_MAX_PAN_RATE_PCT_S)
    p.add_argument("--max-rotation-rate", type=float,
                   default=PROPOSED_MAX_ROTATION_RATE_DEG_S,
                   help="حد دوران °/ث مقترح بانتظار تأكيد")
    p.add_argument("--enforce-rotation", action="store_true",
                   help="فرض حد الدوران المقترح في الحكم الكلي صراحة")
    p.add_argument("--zoom-only", action="store_true",
                   help="حكم الزوم وحده (السلوك القديم) بلا حجب بان")
    p.add_argument("--rotation-only", action="store_true",
                   help="حكم الدوران وحده بحدّه المقترح المعلن")
    p.add_argument("--declared-json", default=None,
                   help="JSON حركات معلنة للمقارنة وكشف خطة كاذبة")
    a = p.parse_args(argv)
    if a.declared_json:
        with open(a.declared_json, encoding="utf-8") as f:
            moves = json.load(f)
        if isinstance(moves, dict):
            moves = moves["moves"]
        cmp_report = compare_declared_vs_pixel(
            moves, a.video, a.max_rate, a.max_pan_rate,
            a.max_rotation_rate, a.enforce_rotation)
        print(json.dumps(cmp_report, ensure_ascii=False, indent=1))
        return 0 if cmp_report["ok"] else 2
    if a.zoom_only:
        report = check_video_zoom(a.video, a.max_rate)
    elif a.rotation_only:
        report = check_video_rotation(a.video, a.max_rotation_rate)
    else:
        report = check_video_camera(a.video, a.max_rate, a.max_pan_rate,
                                    a.max_rotation_rate,
                                    a.enforce_rotation)
    print(format_report(report), end="")
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
