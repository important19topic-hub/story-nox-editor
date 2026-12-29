#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تعويض drift مزامنة 05 — قدرة opt-in صريحة فوق إزاحة عالمية واحدة
================================================================
الحد المغلق هنا (بند 05 جزئي): «الوحدة إزاحة عالمية واحدة بلا
تعويض drift» — انحراف ساعة/معدل عينة بين كاميرتين يجعل الإزاحة
تتغير عبر الزمن، فمحاذاة البداية وحدها تنحرف عند النهاية
(500ppm × 60ث = 30ms ≈ ثلاثة أرباع فريم عند 25fps).

العقد نفسه بلا تغيير: applied=False دائمًا، اعتماد بشري صريح قبل
أي تطبيق، auto_apply ورفاقه مرفوضة، ولا فرض افتراضي — بلا
opt_in=True صريح تعيد الوحدة تقرير «معطّلة» دون لمس أي ملف،
وسلوك مزامنة-كاميرات-05.py القائم حرفيًا كما هو عند غياب opt-in
(لا مفتاح drift أصلًا في التقرير).

الطريقة عند opt-in:
 1) إزاحة عالمية أولية GCC-PHAT من وحدة المزامنة القائمة نفسها
    (تحسين-مكتبة/ب/مزامنة-صوتية.py) مركزًا لبحث النوافذ.
 2) نوافذ ارتباط متعددة عبر الزمن (9 نوافذ، بحث ±1.5ث حول المركز،
    استيفاء قطعي مكافئ لقمة PHAT تحت العينة) -> إزاحة لكل نافذة
    بثقتها (ارتباط مطبّع + قمة PHAT + تميّز القمة الثانية).
 3) انحدار خطي قوي: ميل Theil-Sen ابتدائي، رفض شاذات بـMAD، ثم
    مربعات صغرى موزونة بالثقة على الداخلين، مع خطأ معياري للميل.
    الميل = drift بـppm، والمقطع = إزاحة t=0.
 4) خطة تعويض معلنة pending_approval: atempo للصوت وsetpts
    للفيديو (أو asetrate/aresample، أو جدول إزاحة متغيرة) —
    اقتراح فقط بذاتها؛ تطبيقها على مشروع (apply_plan_to_project)
    مسار منفصل يشترط opt-in صريحًا + خطة مربوطة ببصمة بالكليب/
    المشروع المستهدف (bind_plan_to_project) + اسم مراجع بشري،
    فينتج نسخة مشروع جديدة بمنحنى speed القائم في النموذج
    (house_spec.graph_curves أو graph_curves على الكليب) وسجل
    تدقيق داخلها، بلا لمس الأصل وبلا كتابة ملف من هذه الوحدة.
    أي شرط ناقص = رفض مسمّى السبب وصفر تعديل. الإزاحة الابتدائية
    intercept تُسجَّل في التدقيق ولا تُعاد على موضع الكليب:
    الموضع مسؤولية خطة المزامنة العالمية، وهنا تعويض المعدل فقط.
 5) حجب آمن معلن السبب عند: مدة/امتداد نوافذ غير كافٍ، نوافذ
    صالحة قليلة، ثقة منخفضة، بقايا انحدار كبيرة، عدم يقين ميل
    يهدد نهاية المدة، أو |drift| متطرف (>1000ppm = ليست ساعة
    كاميرا بل خطأ معدل/ملف غالبًا). المحجوب لا خطة له أبدًا.
 6) حارس لاخطية fail-closed: بقايا RMS تُحسب على الداخلين فقط،
    فخطوة مفاجئة قرب الطرف كانت تُرفض نوافذها شاذاتٍ ويصدر
    تعويض خطي صامت خاطئ (برهان قبل الإصلاح: خطوة 25ms مبكرة/
    متأخرة -> خطة بخطأ أقصى 25ms). لذلك أي نافذة موثوقة —
    ارتباط شريحتها المركزية عند إزاحتها المقاسة هي نفسها
    nc_center_own ≥ عتبة الثقة القائمة 0.10 — بقاياها عن الخط
    > ربع فريم (1000/(4·fps) ms) تحجب معلنة السبب ولو رفضها
    الانحدار شاذة؛ نافذة زائفة بارتباط ذاتي منخفض لا تحجب
    وحدها (يبقى رفض الشاذات لها). بلا opt-in غير خطي إضافي
    الحجب هو السلوك الآمن، والاعتماد البشري يقرر بعدها.
 7) تعويض غير خطي قدرة opt-in ثانية صريحة فقط
    (estimate_nonlinear_drift بـopt_in=True، أو
    estimate_drift بـopt_in=True وnonlinear_opt_in=True معًا):
    نوافذ كثيفة (تباعد مستهدف 2.5ث، نافذة 3ث،
    ارتباط مركزي معوّض بالميل المحلي) -> منحنى إزاحة
    قطعي خطي بعقد كل نافذتين (~5ث) بمربعات صغرى موزونة على
    النوافذ الموثوقة -> خطة speed curve بمقاطع atempo/
    rubberband وsetpts لكل مقطع، pending_approval و
    applied=False دائمًا. حجب معلن السبب عند: قفزة إزاحة بين
    نافذتين موثوقتين متجاورتين > ربع فريم بميل لحظي فوق سقف
    ميل المقطع (خطوة مفاجئة لا
    تُعوَّض بمنحنى سلس)، ثقة منخفضة، بقايا منحنى RMS >2ms
    أو أقصى بقايا موثوقة > ربع فريم، ميل مقطع متطرف
    (>3000ppm)، امتداد/نوافذ موثوقة غير كافية. خطة معلنة
    كاذبة تُكشف بمقارنة منحنىها بالمقاس
    (check_declared_nonlinear_plan). بلا هذا الـopt-in الثاني
    السلوك القائم حرفيًا بلا أي تغيير (مثبت بمقارنة JSON
    قبل/بعد في اختبارات التعويض القطعي).
 8) ربط/تطبيق الخطة القطعية على مشروع بنفس عقد البند 4 حرفيًا
    (bind/apply_plan_to_project): بصمة على جوهر الخطة كاملًا +
    لقطة الكليب، مراجع بشري مسمّى، ورفض مسمّى وصفر تعديل عند
    أي نقص. التطبيق يحوّل عقد الإزاحة (زمن مصدر) إلى منحنى
    speed بزمن التايملاين T=t+offset(t)-offset(0) وقيمة
    atempo لكل مقطع (hold)، ومدة الكليب تصير T(duration)؛
    تركيبه فوق منحنى speed قائم دقيق فقط إن كان hold كله،
    وغيره يُرفض معلنًا لا يُقرَّب صامتًا. الرندر الفعلي بمسار
    render_clip_graph القائم (rubberband أولًا) مختبر
    end-to-end على مولّد موسوم في اختبارات الربط.

تعريف الإشارة: drift_ppm موجب = ساعة الأخرى أسرع؛ محتواها عند
زمنها t يقابل المرجع عند offset(t) = intercept + ppm*1e-6*t،
فيُبطأ تشغيلها بـatempo=1/(1+ppm*1e-6) ويُمدد فيديوها
بـsetpts=(1+ppm*1e-6)*PTS لتصطف على خط المرجع.

حد صادق: البرهان مولّد موسوم حتمي (benchmark-تعويض-drift-05.py
وbenchmark-تعويض-drift-غير-خطي-05.py وbenchmark-تعويض-drift-
قطعي-05.py: تربيعي/خطوة/جيبي/قطعي مقابل خطي وضجيج وغير
متطابق) لا خام كاميرتين حقيقيتين؛ drift غير خطي (حرارة/
بطارية) بلا opt-in ثانٍ يُحجب بالبقايا وحارس النافذة الموثوقة
لا يُعوّض خطيًا بصمت، وبـopt-in ثانٍ يُقترح منحنى قطعي
pending لا يُرندر ولا يُطبق إلا باعتماد مسمّى على نسخة مشروع
(برهان رندره على مولّد موسوم في اختبارات الربط)، وتذبذب أسرع من تباعد النوافذ
الكثيفة (2.5ث) قد يتنكّر (aliasing) unverified، وقفزة أصغر من
ربع فريم بين نافذتين قد تمر ضمن التسامح المعلن لا تُكشف خطوةً.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
CORE_PATH = os.path.join(STUDIO, "تحسين-مكتبة", "ب", "مزامنة-صوتية.py")

# ثوابت معلنة بمصدرها — عتبات حجب لا تُضبط على نتائج benchmark
WINDOW_COUNT = 9
WINDOW_MIN_S = 3.0
WINDOW_MAX_S = 8.0
SEARCH_RADIUS_S = 1.5        # بحث نافذة حول الإزاحة العالمية
MIN_SPAN_S = 24.0            # امتداد مراكز النوافذ الأدنى لتقدير ميل
MIN_USABLE_WINDOWS = 5
MIN_INLIER_FRACTION = 0.6
MIN_MEAN_NC = 0.10           # متوسط nc شريحة مركزية 1ث للنوافذ الداخلة؛
                             # غير المتطابق ~0.01، و0.10 دلالة قوية على
                             # آلاف العينات وتقابل SNR≈-9.5dB في الطرفين
MAX_RESIDUAL_RMS_MS = 2.0    # بقايا انحدار؛ أكبر = drift غير خطي/ضجيج
TRUSTED_WINDOW_MIN_NC_OWN = MIN_MEAN_NC  # نافذة موثوقة لحارس اللاخطية:
                             # ارتباطها عند إزاحتها هي ≥ عتبة الثقة القائمة؛
                             # زائفة الارتباط المنخفض لا تحجب وحدها
# تسامح بقايا النافذة الموثوقة = ربع فريم 1000/(4·fps) ms (10ms عند
# 25fps، عتبة benchmark المزامنة القائم) — يُحسب في estimate_drift
MAX_END_UNCERTAINTY_MS = 5.0  # خطأ معياري للميل × الامتداد (ثمن فريم)
MAX_ABS_PPM = 1000.0         # أبعد من ساعة كاميرا واقعية: حجب لا تعويض
OUTLIER_FLOOR_MS = 1.5       # أرضية رفض الشاذات فوق 3×MAD
REFINE_ABOVE_PPM = 150.0     # فوقه نافذة أقصر (انحراف داخل النافذة)
# ثوابت التعويض غير الخطي (opt-in ثانٍ) — معلنة بمصدرها، لا ضبط
# على نتائج benchmark: عتبات الثقة/البقايا/ربع الفريم هي القائمة
# نفسها أعلاه؛ الجديد تباعد النوافذ وسقف ميل المقطع فقط
NONLINEAR_WINDOW_S = WINDOW_MIN_S   # أقصر نافذة قائمة: توطين زمني
                                    # للمنحنى على حساب ارتباط أضعف
NONLINEAR_TARGET_SPACING_S = 2.5    # تباعد مراكز مستهدف؛ تذبذب
                                    # أسرع منه aliasing unverified
NONLINEAR_KNOT_EVERY = 2            # عقدة كل نافذتين (~5ث): بقايا
                                    # النوافذ بين العقد قياس حقيقي
                                    # لا صفرًا تافهًا بالاستيفاء
NONLINEAR_MIN_TRUSTED_WINDOWS = 6   # 3 عقد على الأقل لمنحنى قطعي
NONLINEAR_MAX_EDGE_GAP_S = 10.0     # أقصى طرف بلا نافذة موثوقة؛
                                    # استقراء أطول من تباعد عقدتين
                                    # غير مقاس فيُحجب لا يُخمّن
NONLINEAR_MAX_ABS_SEGMENT_PPM = 3000.0  # ميل مقطع >0.3% سرعة:
                                    # ليست ساعة كاميرا بل قفزة/عدم
                                    # تطابق غالبًا؛ يُحجب لا يُعوّض
FORBIDDEN_KEYS = ("publish", "نشر", "delete", "حذف", "paid", "مدفوع",
                  "auto_apply", "auto_delete", "self_approve", "اعتماد_ذاتي")


def _load_core():
    if not os.path.isfile(CORE_PATH):
        raise FileNotFoundError(f"وحدة المزامنة القائمة مفقودة: {CORE_PATH}")
    spec = importlib.util.spec_from_file_location("drift05_core", CORE_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["drift05_core"] = mod
    spec.loader.exec_module(mod)
    return mod


def _check_forbidden(payload):
    if isinstance(payload, dict):
        for k in payload:
            if str(k).strip().lower() in FORBIDDEN_KEYS:
                raise ValueError(f"مفتاح مرفوض صراحة في طلب تعويض drift: {k!r} "
                                 "— لا نشر/حذف/مدفوع/اعتماد ذاتي")


def _disabled():
    return {"enabled": False, "applied": False,
            "status": "disabled_opt_in_required",
            "requires_human_approval": True, "plan": None,
            "note": "تعويض drift قدرة opt-in صريحة؛ بلا opt_in=True "
                    "لا تقدير ولا خطة ولا لمس ملفات"}


def _window_points(core, a, b, offset0, window_s, count=WINDOW_COUNT):
    """إزاحة كل نافذة عبر الزمن؛ مراكز داخل تداخل الإشارتين فعلًا."""
    sr = core.SR
    dur_a, dur_b = len(a) / sr, len(b) / sr
    r = SEARCH_RADIUS_S
    lo = max(window_s / 2, window_s / 2 + r - offset0) + 0.25
    hi = min(dur_b - window_s / 2, dur_a - window_s / 2 - r - offset0) - 0.25
    if hi <= lo:
        return [], 0.0
    centers = np.linspace(lo, hi, count)
    points = []
    for tc in centers:
        seg_b = b[int((tc - window_s / 2) * sr):int((tc + window_s / 2) * sr)]
        a_start = tc + offset0 - window_s / 2 - r
        seg_a = a[int(a_start * sr):int((tc + offset0 + window_s / 2 + r) * sr)]
        if len(seg_b) < sr or len(seg_a) <= len(seg_b):
            continue
        lags, vals = core._gcc_phat(seg_a, seg_b, 0, int(2 * r * sr))
        i = int(np.argmax(vals))
        lag, peak = int(lags[i]), float(vals[i])
        frac = 0.0
        if 0 < i < len(vals) - 1:
            y0, y1, y2 = float(vals[i - 1]), peak, float(vals[i + 1])
            den = y0 - 2 * y1 + y2
            if den:
                frac = float(np.clip(0.5 * (y0 - y2) / den, -1.0, 1.0))
        mask = np.abs(lags - lag) > sr // 10
        second = float(vals[mask].max()) if mask.any() else 0.0
        nc, _ = core._norm_corr_at(seg_a, seg_b, lag)
        # nc على شريحة مركزية 1ث: drift داخل النافذة الطويلة يخفض
        # ارتباط النافذة كاملة رغم دقة القمة، فلا يصلح بوابة ثقة
        half = sr // 2
        c_b = len(seg_b) // 2
        xb = seg_b[c_b - half:c_b + half]
        xa = seg_a[lag + c_b - half:lag + c_b + half]
        m = min(len(xa), len(xb))
        if m >= sr // 4:
            xa = xa[:m] - xa[:m].mean()
            xb = xb[:m] - xb[:m].mean()
            den = float(np.sqrt((xa @ xa) * (xb @ xb)))
            nc_center = float(xa @ xb / den) if den else 0.0
        else:
            nc_center = 0.0
        offset = a_start + (lag + frac) / sr - (tc - window_s / 2)
        conf = round(max(0.0, min(1.0,
                     0.55 * max(0.0, nc_center)
                     + 0.25 * min(1.0, max(0.0, peak * 20))
                     + 0.20 * (max(0.0, 1 - second / peak) if peak > 0 else 0.0))), 3)
        points.append({"_a_start_s": float(a_start),
                       "t_s": round(float(tc), 3),
                       "offset_s": round(float(offset), 6),
                       "nc": round(float(nc), 4),
                       "nc_center": round(float(nc_center), 4),
                       # ارتباط عند إزاحة النافذة المقاسة نفسها؛ يبقى
                       # بعد إعادة حساب nc_center عند إزاحة الانحدار،
                       # وهو دليل موثوقية النافذة لحارس اللاخطية
                       "nc_center_own": round(float(nc_center), 4),
                       "confidence": conf})
    return points, float(centers[-1] - centers[0]) if len(centers) > 1 else 0.0


def _robust_fit(points):
    """Theil-Sen + رفض MAD + WLS موزون بالثقة؛ يعيد fit أو None."""
    t = np.array([p["t_s"] for p in points], dtype=float)
    o = np.array([p["offset_s"] for p in points], dtype=float)
    w = np.array([max(p["confidence"], 0.05) for p in points], dtype=float)
    slopes = [(o[j] - o[i]) / (t[j] - t[i])
              for i in range(len(t)) for j in range(i + 1, len(t))
              if t[j] > t[i]]
    if not slopes:
        return None
    slope0 = float(np.median(slopes))
    inter0 = float(np.median(o - slope0 * t))
    resid = o - (inter0 + slope0 * t)
    mad = float(np.median(np.abs(resid - np.median(resid)))) * 1.4826
    thresh = max(3.0 * mad, OUTLIER_FLOOR_MS / 1000.0)
    inlier = np.abs(resid) <= thresh
    if inlier.sum() < 3:
        inlier = np.abs(resid) <= np.sort(np.abs(resid))[2]
    for _ in range(2):  # WLS ثم إعادة رفض مرة واحدة على بقاياه
        ti, oi, wi = t[inlier], o[inlier], w[inlier]
        sw = wi.sum()
        t_bar = float((wi * ti).sum() / sw)
        o_bar = float((wi * oi).sum() / sw)
        s_tt = float((wi * (ti - t_bar) ** 2).sum())
        if s_tt <= 0:
            return None
        slope = float((wi * (ti - t_bar) * (oi - o_bar)).sum() / s_tt)
        inter = o_bar - slope * t_bar
        resid = o - (inter + slope * t)
        mad = float(np.median(np.abs(resid[inlier]
                                     - np.median(resid[inlier])))) * 1.4826
        new_inlier = np.abs(resid) <= max(3.0 * mad, OUTLIER_FLOOR_MS / 1000.0)
        if new_inlier.sum() < 3 or (new_inlier == inlier).all():
            break
        inlier = new_inlier
    ti, oi, wi = t[inlier], o[inlier], w[inlier]
    resid_i = oi - (inter + slope * ti)
    rms_ms = float(np.sqrt(np.mean(resid_i ** 2)) * 1000.0)
    # خطأ معياري للميل من بقايا الداخلين (غير موزون، محافظ)
    if len(ti) > 2 and float(((ti - ti.mean()) ** 2).sum()) > 0:
        s2 = float((resid_i ** 2).sum() / (len(ti) - 2))
        slope_se = math.sqrt(s2 / float(((ti - ti.mean()) ** 2).sum()))
    else:
        slope_se = float("inf")
    return {"intercept_s": inter, "slope": slope, "ppm": slope * 1e6,
            "slope_se_ppm": slope_se * 1e6, "residual_rms_ms": rms_ms,
            "inlier": inlier, "resid_ms": resid * 1000.0}


def _recompute_nc_center(core, a, b, points, fit):
    """nc شريحة مركزية عند إزاحة الانحدار المتوقعة لمركز كل نافذة.

    قبل الانحدار تنحرف إزاحة المركز داخل النافذة بمقدار drift×نصفها
    (500ppm×1.5ث=0.75ms) فينهار الارتباط رغم صحة القمة؛ بعده تُقاس
    الشريحة مصطفة فعلًا فتصلح بوابة ثقة."""
    sr = core.SR
    half = sr // 2
    for p in points:
        tc = p["t_s"]
        pred_offset = fit["intercept_s"] + fit["slope"] * tc
        c_b = int(tc * sr)
        c_a = int((tc + pred_offset) * sr)
        xb = b[c_b - half:c_b + half]
        xa = a[c_a - half:c_a + half]
        m = min(len(xa), len(xb))
        if m >= sr // 4:
            xa = xa[:m] - xa[:m].mean()
            xb = xb[:m] - xb[:m].mean()
            den = float(np.sqrt((xa @ xa) * (xb @ xb)))
            p["nc_center"] = round(float(xa @ xb / den) if den else 0.0, 4)
        p.pop("_a_start_s", None)


def compensation_plan(ppm, intercept_s, duration_s, fps=25.0):
    """خطة تعويض معلنة فقط — لا تنفيذ. atempo/setpts متكاملان."""
    factor = 1.0 + ppm * 1e-6
    table = [{"t_s": round(duration_s * f, 3),
              "offset_s": round(intercept_s + ppm * 1e-6 * duration_s * f, 6)}
             for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
    return {
        "status": "pending_approval", "applied": False,
        "requires_human_approval": True,
        "drift_ppm": round(ppm, 3), "intercept_offset_s": round(intercept_s, 6),
        "offset_end_s": round(intercept_s + ppm * 1e-6 * duration_s, 6),
        "duration_s": round(duration_s, 3), "fps": float(fps),
        "audio_atempo": round(1.0 / factor, 8),
        "video_setpts_factor": round(factor, 8),
        "ffmpeg_audio_filter": f"atempo={1.0 / factor:.8f}",
        # asetrate بقسمة لا ضرب: إعادة تفسير العينات بمعدل أخفض
        # تمدد المدة بمعامل factor نفسه كـatempo/setpts (بالضرب
        # تقصر المدة فيتضاعف drift بدل تعويضه — مقاس بالرندر)
        "ffmpeg_audio_resample_filter":
            f"aresample=48000,asetrate=48000/{factor:.8f},aresample=48000",
        "ffmpeg_video_filter": f"setpts={factor:.8f}*PTS",
        "variable_offset_table": table,
        "note": "اقتراح تعويض فقط؛ الاعتماد البشري الصريح قبل أي "
                "رندر، ولا تطبيق صامت ولا فرض افتراضي",
    }


def estimate_drift(reference, other, *, opt_in=False, fps=25.0,
                   nonlinear_opt_in=False):
    """تقدّر drift بين كاميرتين عند opt-in صريح فقط.

    يعيد تقريرًا دائمًا (لا يرفع لثقة منخفضة: تُحجب معلنة السبب)؛
    يرفع ValueError لمدخلات فاسدة/ملف بلا صوت عند opt-in.
    التعويض غير الخطي يحتاج opt_in وnonlinear_opt_in معًا
    صراحة؛ غياب أيٍّ منهما = السلوك الخطي/المعطّل القائم حرفيًا.
    """
    if opt_in is not True:
        return _disabled()
    if nonlinear_opt_in is True:
        return estimate_nonlinear_drift(reference, other, opt_in=True,
                                        fps=fps)
    if not reference or not isinstance(reference, str) \
            or not other or not isinstance(other, str):
        raise ValueError("تعويض drift يحتاج مسارَي مرجع وأخرى")
    for p in (reference, other):
        if not os.path.isfile(p):
            raise ValueError(f"ملف غير موجود: {p}")
    if reference == other:
        raise ValueError("المرجع والأخرى الملف نفسه — مرفوض بلا تخمين")
    core = _load_core()
    a, b = core.decode_mono(reference), core.decode_mono(other)
    dur_b = len(b) / core.SR
    global_rep = core.sync(reference, other, fps=float(fps))
    offset0 = float(global_rep["إزاحة_ثانية"])

    window_s = float(np.clip(min(len(a), len(b)) / core.SR / 10.0,
                             WINDOW_MIN_S, WINDOW_MAX_S))
    points, span = _window_points(core, a, b, offset0, window_s)
    fit = _robust_fit(points) if len(points) >= 3 else None
    if fit is not None and abs(fit["ppm"]) > REFINE_ABOVE_PPM \
            and window_s > WINDOW_MIN_S:
        # انحراف داخل النافذة الطويلة يضعف الارتباط: جولة ثانية أقصر
        points2, span2 = _window_points(core, a, b, offset0, WINDOW_MIN_S)
        fit2 = _robust_fit(points2) if len(points2) >= 3 else None
        if fit2 is not None:
            points, span, fit, window_s = points2, span2, fit2, WINDOW_MIN_S

    if fit is not None:
        _recompute_nc_center(core, a, b, points, fit)
    else:
        for p in points:
            p.pop("_a_start_s", None)
    reasons = []
    if span < MIN_SPAN_S:
        reasons.append(f"امتداد نوافذ {span:.1f}ث < {MIN_SPAN_S:g}ث: "
                       "ميل drift غير قابل للقياس بثقة على هذه المدة")
    if len(points) < MIN_USABLE_WINDOWS:
        reasons.append(f"نوافذ صالحة {len(points)} < {MIN_USABLE_WINDOWS}")
    mean_nc = inlier_fraction = end_uncertainty_ms = None
    max_trusted_residual_ms = worst_trusted_t_s = None
    trusted_windows = 0
    fps_f = float(fps)
    guard_tol_ms = (1000.0 / (4.0 * fps_f)
                    if math.isfinite(fps_f) and fps_f > 0 else 10.0)
    guard_blocked = False
    if fit is None:
        reasons.append("انحدار النوافذ تعذّر")
    else:
        inlier_fraction = float(fit["inlier"].mean())
        mean_nc = float(np.mean([p["nc_center"] for p, k
                                 in zip(points, fit["inlier"]) if k]))
        end_uncertainty_ms = fit["slope_se_ppm"] * 1e-6 * span * 1000.0
        if inlier_fraction < MIN_INLIER_FRACTION:
            reasons.append(f"نسبة نوافذ داخلة {inlier_fraction:.2f} "
                           f"< {MIN_INLIER_FRACTION}")
        if mean_nc < MIN_MEAN_NC:
            reasons.append(f"متوسط ارتباط النوافذ {mean_nc:.3f} "
                           f"< {MIN_MEAN_NC}: ثقة منخفضة")
        if fit["residual_rms_ms"] > MAX_RESIDUAL_RMS_MS:
            reasons.append(f"بقايا انحدار RMS {fit['residual_rms_ms']:.2f}ms "
                           f"> {MAX_RESIDUAL_RMS_MS:g}ms: drift غير خطي "
                           "أو إشارة غير متطابقة")
        if end_uncertainty_ms > MAX_END_UNCERTAINTY_MS:
            reasons.append(f"عدم يقين نهاية {end_uncertainty_ms:.2f}ms "
                           f"> {MAX_END_UNCERTAINTY_MS:g}ms")
        if abs(fit["ppm"]) > MAX_ABS_PPM:
            reasons.append(f"|drift| {abs(fit['ppm']):.0f}ppm "
                           f"> {MAX_ABS_PPM:g}ppm متطرف: يُحجب لا يُعوّض")
        # حارس لاخطية fail-closed: نافذة موثوقة (ارتباط ذاتي كافٍ)
        # بعيدة عن الخط أكثر من ربع فريم تعني أن الخط خاطئ عندها
        # فعلًا — ولو رفضها الانحدار شاذة فلا تختفي من الحساب
        trusted = [(abs(float(r)), p["t_s"]) for p, r
                   in zip(points, fit["resid_ms"])
                   if p.get("nc_center_own", 0.0)
                   >= TRUSTED_WINDOW_MIN_NC_OWN]
        trusted_windows = len(trusted)
        if trusted:
            max_trusted_residual_ms, worst_trusted_t_s = max(trusted)
            if max_trusted_residual_ms > guard_tol_ms:
                guard_blocked = True
                reasons.append(
                    f"بقايا نافذة موثوقة {max_trusted_residual_ms:.2f}ms "
                    f"عند t={worst_trusted_t_s:g}ث > {guard_tol_ms:g}ms "
                    "(ربع فريم): drift غير خطي/خطوة مفاجئة لا يعوَّض "
                    "خطيًا — حجب fail-closed ولو رفضها الانحدار شاذة")
    blocked = bool(reasons)
    for p, k, r in zip(points,
                       fit["inlier"] if fit else [False] * len(points),
                       fit["resid_ms"] if fit else [None] * len(points)):
        p["inlier"] = bool(k)
        p["residual_ms"] = round(float(r), 3) if r is not None else None
    confidence = None
    if fit is not None and not blocked:
        confidence = round(max(0.0, min(1.0,
                           0.4 * inlier_fraction
                           + 0.35 * min(1.0, max(0.0, mean_nc))
                           + 0.25 * max(0.0, 1.0 - fit["residual_rms_ms"]
                                        / MAX_RESIDUAL_RMS_MS))), 3)
    return {
        "enabled": True, "applied": False,
        "status": "blocked" if blocked else "pending_approval",
        "requires_human_approval": True,
        "reference": reference, "other": other,
        "global_offset_s": offset0,
        "global_confidence": global_rep["ثقة"],
        "window_s": window_s, "window_span_s": round(span, 3),
        "windows": points,
        "drift_ppm": round(fit["ppm"], 3) if fit else None,
        "intercept_offset_s": round(fit["intercept_s"], 6) if fit else None,
        "slope_se_ppm": (round(fit["slope_se_ppm"], 3)
                         if fit and math.isfinite(fit["slope_se_ppm"]) else None),
        "residual_rms_ms": round(fit["residual_rms_ms"], 3) if fit else None,
        "max_trusted_residual_ms": (round(max_trusted_residual_ms, 3)
                                    if max_trusted_residual_ms is not None
                                    else None),
        "trusted_windows": trusted_windows,
        "nonlinearity_guard": {
            "tolerance_ms": guard_tol_ms,
            "trusted_min_nc_own": TRUSTED_WINDOW_MIN_NC_OWN,
            "worst_window_t_s": worst_trusted_t_s,
            "blocked_by_guard": guard_blocked},
        "inlier_fraction": (round(inlier_fraction, 3)
                            if inlier_fraction is not None else None),
        "mean_window_nc": round(mean_nc, 4) if mean_nc is not None else None,
        "end_uncertainty_ms": (round(end_uncertainty_ms, 3)
                               if end_uncertainty_ms is not None else None),
        "confidence": confidence,
        "blocked_reasons": reasons,
        "plan": (None if blocked else compensation_plan(
            fit["ppm"], fit["intercept_s"], dur_b, fps=fps)),
        "limits": ["مولّد موسوم في البرهان لا خام كاميرتين حقيقيتين",
                   "drift غير خطي يُحجب بالبقايا وحارس النافذة الموثوقة "
                   "لا يُعوّض خطيًا؛ تذبذب أسرع من تباعد النوافذ "
                   "(aliasing) unverified"],
    }


# -------------------------------------- تعويض غير خطي (opt-in ثانٍ)
def _piecewise_fit(trusted):
    """منحنى إزاحة قطعي خطي: عقد كل نافذتين، WLS بقاعدة hat.

    يعيد (knot_t, knot_offset, resid_ms على trusted) أو None.
    البقايا على كل النوافذ الموثوقة (بين العقد أيضًا) قياس صدق
    المنحنى؛ استيفاء كل نقطة كان سيجعلها صفرًا تافهًا.
    """
    t = np.array([p["t_s"] for p in trusted], dtype=float)
    o = np.array([p["offset_s"] for p in trusted], dtype=float)
    w = np.array([max(p["confidence"], 0.05) for p in trusted], dtype=float)
    idx = list(range(0, len(t), NONLINEAR_KNOT_EVERY))
    if idx[-1] != len(t) - 1:
        idx.append(len(t) - 1)
    if len(idx) < 3:
        return None
    kt = t[idx]
    # قاعدة hat: كل نقطة تركيب خطي من عقدتيها المجاورتين
    seg = np.clip(np.searchsorted(kt, t) - 1, 0, len(kt) - 2)
    frac = (t - kt[seg]) / (kt[seg + 1] - kt[seg])
    a_mat = np.zeros((len(t), len(kt)))
    a_mat[np.arange(len(t)), seg] += 1.0 - frac
    a_mat[np.arange(len(t)), seg + 1] += frac
    sw = np.sqrt(w)
    coef, *_ = np.linalg.lstsq(a_mat * sw[:, None], o * sw, rcond=None)
    resid_ms = (o - a_mat @ coef) * 1000.0
    return kt, coef, resid_ms


def _eval_knots(knots, ts):
    return np.interp(ts, [k["t_s"] for k in knots],
                     [k["offset_s"] for k in knots])


def nonlinear_compensation_plan(knot_t, knot_offset, duration_s, fps=25.0,
                                start_slope=None, end_slope=None):
    """خطة منحنى قطعي معلنة فقط — لا تنفيذ ولا رندر.

    العقد المقاسة تُمدد إلى 0 وduration بميل محلي من نوافذ
    الطرفين إن أُعطي (متوسط ميل مقطع عقدة ~10ث يخطئ عند طرف
    جيبي بأكثر من ربع فريم)، وإلا بميل أول/آخر مقطع؛ كل مقطع
    سرعته ثابتة: atempo=1/(1+slope) وsetpts=(1+slope) بتعريف
    الإشارة نفسه في رأس الوحدة، وrubberband بديل معلن (مسار
    الرندر القائم يفضّله على atempo، مثبت بقياس نبضة).
    إحداثيات العقد/المقاطع t_s بزمن المصدر (الأخرى)، أما نقاط
    speed_curve فبزمن التايملاين بعد التعويض
    T=t+offset(t)-offset(0) كما يقرؤها نموذج graph_curves
    القائم (تكاملها = زمن المصدر)؛ خلط الإحداثيين كان يزيح
    حدود المقاطع بمقدار تغير الإزاحة نفسه.
    """
    kt = [float(x) for x in knot_t]
    ko = [float(x) for x in knot_offset]
    slopes = [(ko[i + 1] - ko[i]) / (kt[i + 1] - kt[i])
              for i in range(len(kt) - 1)]
    s0 = slopes[0] if start_slope is None else float(start_slope)
    s1 = slopes[-1] if end_slope is None else float(end_slope)
    full_t = [0.0] + kt + [float(duration_s)]
    full_o = [ko[0] - s0 * kt[0]] + ko + \
        [ko[-1] + s1 * (float(duration_s) - kt[-1])]
    knots = [{"t_s": round(t, 3), "offset_s": round(o, 6)}
             for t, o in zip(full_t, full_o)]
    segments = []
    for i in range(len(knots) - 1):
        t0, t1 = knots[i]["t_s"], knots[i + 1]["t_s"]
        o0, o1 = knots[i]["offset_s"], knots[i + 1]["offset_s"]
        slope = (o1 - o0) / (t1 - t0)
        factor = 1.0 + slope
        segments.append({
            "index": i, "t_start_s": t0, "t_end_s": t1,
            "timeline_start_s": round((t0 + o0) - (knots[0]["t_s"]
                                                   + knots[0]["offset_s"]), 6),
            "timeline_end_s": round((t1 + o1) - (knots[0]["t_s"]
                                                 + knots[0]["offset_s"]), 6),
            "offset_start_s": o0, "offset_end_s": o1,
            "drift_ppm": round(slope * 1e6, 3),
            "audio_atempo": round(1.0 / factor, 8),
            "video_setpts_factor": round(factor, 8),
            "ffmpeg_audio_filter": f"atempo={1.0 / factor:.8f}",
            "ffmpeg_audio_rubberband_filter":
                f"rubberband=tempo={1.0 / factor:.8f}",
            "ffmpeg_video_filter": f"setpts={factor:.8f}*PTS",
        })
    speed_points = [{"t": s["timeline_start_s"],
                     "value": s["audio_atempo"],
                     "interp": "hold", "in": None, "out": None}
                    for s in segments]
    speed_points.append({"t": segments[-1]["timeline_end_s"],
                         "value": segments[-1]["audio_atempo"],
                         "interp": "hold", "in": None, "out": None})
    return {
        "status": "pending_approval", "applied": False,
        "requires_human_approval": True,
        "model": "piecewise_linear_offset",
        "duration_s": round(float(duration_s), 3), "fps": float(fps),
        "offset_knots": knots,
        "variable_offset_table": knots,
        "segments": segments,
        "speed_curve": {"property": "speed", "points": speed_points},
        "mean_drift_ppm": round((knots[-1]["offset_s"]
                                 - knots[0]["offset_s"])
                                / float(duration_s) * 1e6, 3),
        "max_abs_segment_ppm": round(max(abs(s["drift_ppm"])
                                         for s in segments), 3),
        "note": "اقتراح تعويض قطعي فقط؛ الاعتماد البشري الصريح قبل "
                "أي رندر (atempo/rubberband لكل مقطع أو منحنى speed "
                "بزمن التايملاين)، ولا تطبيق صامت ولا فرض افتراضي",
    }


def _recompute_nc_compensated(core, a, b, points):
    """ارتباط شريحة مركزية 1ث معوّضًا بالميل المحلي لكل نافذة.

    nc الخام ينهار عند ميل محلي عالٍ (1257ppm جيبي خفيف =
    ±0.63ms عبر الشريحة) رغم دقة الإزاحة المقاسة، فلا يصلح
    بوابة ثقة للمنحنى. هنا تُعاد محاذاة الشريحة بفرضيات ميل
    من الجيران (صفر/يسار/يمين/وسيط، مقصوصة بسقف ميل المقطع)
    ويُؤخذ أفضل ارتباط؛ نافذة زائفة الإزاحة لا ينقذها أي ميل.
    """
    sr = core.SR
    half = sr // 2
    tau = np.arange(-half, half) / sr
    cap = NONLINEAR_MAX_ABS_SEGMENT_PPM * 1e-6
    for i, p in enumerate(points):
        slopes = [0.0]
        for j in (i - 2, i - 1, i + 1, i + 2):
            if 0 <= j < len(points) and points[j]["t_s"] != p["t_s"]:
                slopes.append((points[j]["offset_s"] - p["offset_s"])
                              / (points[j]["t_s"] - p["t_s"]))
        if len(slopes) > 1:
            slopes.append(float(np.median(slopes[1:])))
        tc = p["t_s"]
        xb = b[int(tc * sr) - half:int(tc * sr) + half]
        best = p["nc_center_own"]
        if len(xb) == len(tau):
            xb = xb - xb.mean()
            den_b = float(np.sqrt(xb @ xb))
            center_a = tc + p["offset_s"]
            lo = max(0, int((center_a - 1.0) * sr))
            seg_a = a[lo:int((center_a + 1.0) * sr) + 1]
            # بحث lag ±1.5ms: خطأ إزاحة دون ملي ثانية يدمر
            # الارتباط عند lag صفر رغم تطابق المحتوى فعلًا؛
            # البوابة على وجود التطابق لا على دقة دون-العينة
            lags = np.linspace(-0.0015, 0.0015, 25)
            for slope in {round(float(np.clip(s, -cap, cap)), 9)
                          for s in slopes}:
                idx = (center_a + (1.0 + slope) * tau[None, :]
                       + lags[:, None]) * sr - lo
                if idx.min() < 0 or idx.max() > len(seg_a) - 1:
                    continue
                xa = np.interp(idx.ravel(), np.arange(len(seg_a)),
                               seg_a).reshape(idx.shape)
                xa = xa - xa.mean(axis=1, keepdims=True)
                den = den_b * np.sqrt((xa ** 2).sum(axis=1))
                if (den > 0).any():
                    best = max(best, float(np.max((xa @ xb)
                                                  / np.where(den > 0,
                                                             den, np.inf))))
        p["nc_center_comp"] = round(float(best), 4)


def _robust_prelim_curve(points):
    """منحنى أولي قوي من كل النوافذ لتنقية القياس؛ أو None.

    رفض شاذات بـMAD (أرضية OUTLIER_FLOOR_MS القائمة) ثلاث
    جولات: نافذة زائفة بعيدة لا تسحب المنحنى، ونقاط خطوة
    مفاجئة تُرفض من الأولي لكن تنقيتها لاحقًا ببحث حول
    المتوقع تكشف القفزة في القياس النهائي لا تخفيها.
    """
    keep = list(points)
    fit = None
    for _ in range(3):
        if len(keep) < NONLINEAR_MIN_TRUSTED_WINDOWS:
            return None
        fit = _piecewise_fit(keep)
        if fit is None:
            return None
        resid = fit[2]
        mad = float(np.median(np.abs(resid - np.median(resid)))) * 1.4826
        thresh = max(3.0 * mad, OUTLIER_FLOOR_MS)
        new_keep = [p for p, r in zip(keep, resid) if abs(r) <= thresh]
        if len(new_keep) == len(keep) or \
                len(new_keep) < NONLINEAR_MIN_TRUSTED_WINDOWS:
            break
        keep = new_keep
    return fit[0], fit[1]


def _refine_points(core, a, b, points, knot_t, knot_offset):
    """إعادة قياس إزاحة كل نافذة بعد warp بميل المنحنى الأولي.

    قمة GCC داخل نافذة بميل 800–1600ppm ممسوحة فتخطئ الإزاحة
    ~1ms وينهار الارتباط المركزي؛ بعد إزالة الميل المحلي من
    مقطع الأخرى تصير القمة حادة والقياس دقيقًا. بحث ضيق
    ±30ms حول متوقع المنحنى الأولي: خطوة 25ms تبقى داخل
    البحث فتظهر قفزةً في النقاط المنقاة لا تُسوّى صامتة.
    """
    sr = core.SR
    window_s = NONLINEAR_WINDOW_S
    radius = 0.030
    n = int(window_s * sr)
    tau = (np.arange(n) - n / 2) / sr
    knots = [{"t_s": float(t), "offset_s": float(o)}
             for t, o in zip(knot_t, knot_offset)]
    seg_slopes = [(knot_offset[i + 1] - knot_offset[i])
                  / (knot_t[i + 1] - knot_t[i])
                  for i in range(len(knot_t) - 1)]
    for p in points:
        tc = p["t_s"]
        off_pred = float(_eval_knots(knots, [tc])[0])
        seg_i = int(np.clip(np.searchsorted(knot_t, tc) - 1,
                            0, len(seg_slopes) - 1))
        slope = float(np.clip(seg_slopes[seg_i],
                              -NONLINEAR_MAX_ABS_SEGMENT_PPM * 1e-6,
                              NONLINEAR_MAX_ABS_SEGMENT_PPM * 1e-6))
        lo_b = max(0, int((tc - window_s) * sr))
        seg_b_raw = b[lo_b:int((tc + window_s) * sr) + 1]
        idx_b = (tc + tau / (1.0 + slope)) * sr - lo_b
        if idx_b[0] < 0 or idx_b[-1] > len(seg_b_raw) - 1:
            continue
        seg_b = np.interp(idx_b, np.arange(len(seg_b_raw)), seg_b_raw)
        a_start = tc + off_pred - window_s / 2 - radius
        seg_a = a[int(a_start * sr):
                  int((tc + off_pred + window_s / 2 + radius) * sr)]
        if len(seg_a) <= len(seg_b) or a_start < 0:
            continue
        lags, vals = core._gcc_phat(seg_a, seg_b, 0, int(2 * radius * sr))
        i = int(np.argmax(vals))
        lag, peak = int(lags[i]), float(vals[i])
        frac = 0.0
        if 0 < i < len(vals) - 1:
            y0, y1, y2 = float(vals[i - 1]), peak, float(vals[i + 1])
            den = y0 - 2 * y1 + y2
            if den:
                frac = float(np.clip(0.5 * (y0 - y2) / den, -1.0, 1.0))
        p["offset_pass1_s"] = p["offset_s"]
        p["offset_s"] = round(float(a_start + (lag + frac) / sr
                                    - (tc - window_s / 2)), 6)


def estimate_nonlinear_drift(reference, other, *, opt_in=False, fps=25.0):
    """تقدّر منحنى drift غير خطي عند opt-in صريح فقط.

    عقد الحجب نفسه: تقرير دائمًا، خطة pending_approval و
    applied=False عند القبول، وblocked معلن السبب وبلا خطة
    عند قفزة/ثقة منخفضة/بقايا فوق العتبة/ميل مقطع متطرف.
    """
    if opt_in is not True:
        return _disabled()
    if not reference or not isinstance(reference, str) \
            or not other or not isinstance(other, str):
        raise ValueError("تعويض drift غير الخطي يحتاج مسارَي مرجع وأخرى")
    for p in (reference, other):
        if not os.path.isfile(p):
            raise ValueError(f"ملف غير موجود: {p}")
    if reference == other:
        raise ValueError("المرجع والأخرى الملف نفسه — مرفوض بلا تخمين")
    core = _load_core()
    a, b = core.decode_mono(reference), core.decode_mono(other)
    dur_b = len(b) / core.SR
    global_rep = core.sync(reference, other, fps=float(fps))
    offset0 = float(global_rep["إزاحة_ثانية"])

    # عدد نوافذ بتباعد مستهدف معلن؛ الامتداد الفعلي بعد قص الحواف
    count = int(max(WINDOW_COUNT,
                    round(dur_b / NONLINEAR_TARGET_SPACING_S) + 1))
    points, span = _window_points(core, a, b, offset0,
                                  NONLINEAR_WINDOW_S, count=count)
    for p in points:
        p.pop("_a_start_s", None)
    # جولتا تنقية: الثانية بميل منحنى أدق خصوصًا عند الطرفين
    for _ in range(2):
        prelim = _robust_prelim_curve(points) if points else None
        if prelim is None:
            break
        _refine_points(core, a, b, points, prelim[0], prelim[1])
    _recompute_nc_compensated(core, a, b, points)
    fps_f = float(fps)
    guard_tol_ms = (1000.0 / (4.0 * fps_f)
                    if math.isfinite(fps_f) and fps_f > 0 else 10.0)
    trusted = [p for p in points
               if p.get("nc_center_comp", 0.0) >= TRUSTED_WINDOW_MIN_NC_OWN]
    reasons = []
    if span < MIN_SPAN_S:
        reasons.append(f"امتداد نوافذ {span:.1f}ث < {MIN_SPAN_S:g}ث: "
                       "منحنى drift غير قابل للقياس بثقة على هذه المدة")
    if len(trusted) < NONLINEAR_MIN_TRUSTED_WINDOWS:
        reasons.append(f"نوافذ موثوقة {len(trusted)} "
                       f"< {NONLINEAR_MIN_TRUSTED_WINDOWS}")
    if trusted and (trusted[0]["t_s"] > NONLINEAR_MAX_EDGE_GAP_S
                    or dur_b - trusted[-1]["t_s"]
                    > NONLINEAR_MAX_EDGE_GAP_S):
        reasons.append(
            f"تغطية طرفية ناقصة: أول نافذة موثوقة "
            f"t={trusted[0]['t_s']:g}ث وآخرها t={trusted[-1]['t_s']:g}ث "
            f"من مدة {dur_b:.1f}ث (فجوة طرف > "
            f"{NONLINEAR_MAX_EDGE_GAP_S:g}ث): استقراء غير مقاس يُحجب")
    trusted_fraction = len(trusted) / len(points) if points else 0.0
    if points and trusted_fraction < MIN_INLIER_FRACTION:
        reasons.append(f"نسبة نوافذ موثوقة {trusted_fraction:.2f} "
                       f"< {MIN_INLIER_FRACTION}: ثقة منخفضة")
    mean_nc = (float(np.mean([p["nc_center_comp"] for p in trusted]))
               if trusted else None)
    if mean_nc is not None and mean_nc < MIN_MEAN_NC:
        reasons.append(f"متوسط ارتباط النوافذ الموثوقة {mean_nc:.3f} "
                       f"< {MIN_MEAN_NC}: ثقة منخفضة")
    # قفزة: دلتا إزاحة > ربع فريم بين نافذتين موثوقتين متجاورتين
    # بميل لحظي فوق سقف ميل المقطع — خطوة مفاجئة سيخطئ حولها
    # منحنى سلس بأكثر من التسامح فتُحجب ولا تُعوَّض؛ دلتا سلسة
    # متراكمة عبر فجوة نوافذ غير موثوقة ميلها دون السقف فتمر
    max_jump_ms = worst_jump_t_s = None
    for p, q in zip(trusted, trusted[1:]):
        jump_ms = abs(q["offset_s"] - p["offset_s"]) * 1000.0
        slope_ppm = jump_ms / 1000.0 / (q["t_s"] - p["t_s"]) * 1e6
        if jump_ms > guard_tol_ms \
                and slope_ppm > NONLINEAR_MAX_ABS_SEGMENT_PPM \
                and (max_jump_ms is None or jump_ms > max_jump_ms):
            max_jump_ms, worst_jump_t_s = jump_ms, q["t_s"]
    if max_jump_ms is not None:
        reasons.append(
            f"قفزة إزاحة {max_jump_ms:.2f}ms بين نافذتين موثوقتين "
            f"متجاورتين عند t={worst_jump_t_s:g}ث > {guard_tol_ms:g}ms "
            f"(ربع فريم) بميل لحظي > {NONLINEAR_MAX_ABS_SEGMENT_PPM:g}ppm: "
            "خطوة مفاجئة لا يعوّضها منحنى قطعي سلس — حجب fail-closed")
    fit = _piecewise_fit(trusted) \
        if len(trusted) >= NONLINEAR_MIN_TRUSTED_WINDOWS else None
    residual_rms_ms = max_trusted_residual_ms = None
    plan = None
    if fit is None:
        if len(trusted) >= NONLINEAR_MIN_TRUSTED_WINDOWS:
            reasons.append("ملاءمة المنحنى القطعي تعذّرت")
    else:
        knot_t, knot_offset, resid_ms = fit
        residual_rms_ms = float(np.sqrt(np.mean(resid_ms ** 2)))
        max_trusted_residual_ms = float(np.max(np.abs(resid_ms)))
        if residual_rms_ms > MAX_RESIDUAL_RMS_MS:
            reasons.append(f"بقايا منحنى RMS {residual_rms_ms:.2f}ms "
                           f"> {MAX_RESIDUAL_RMS_MS:g}ms: منحنى قطعي "
                           "لا يصف الإزاحة أو إشارة غير متطابقة")
        if max_trusted_residual_ms > guard_tol_ms:
            reasons.append(f"أقصى بقايا نافذة موثوقة عن المنحنى "
                           f"{max_trusted_residual_ms:.2f}ms "
                           f"> {guard_tol_ms:g}ms (ربع فريم)")
        def _local_slope(edge_t):
            near = [p for p in trusted if abs(p["t_s"] - edge_t) <= 5.0]
            if len(near) < 2:
                return None
            tt = np.array([p["t_s"] for p in near])
            oo = np.array([p["offset_s"] for p in near])
            if float(((tt - tt.mean()) ** 2).sum()) <= 0:
                return None
            slope = float(((tt - tt.mean()) * (oo - oo.mean())).sum()
                          / ((tt - tt.mean()) ** 2).sum())
            cap = NONLINEAR_MAX_ABS_SEGMENT_PPM * 1e-6
            return float(np.clip(slope, -cap, cap))

        candidate = nonlinear_compensation_plan(
            knot_t, knot_offset, dur_b, fps=fps,
            start_slope=_local_slope(trusted[0]["t_s"]),
            end_slope=_local_slope(trusted[-1]["t_s"]))
        if candidate["max_abs_segment_ppm"] \
                > NONLINEAR_MAX_ABS_SEGMENT_PPM:
            reasons.append(
                f"|ميل مقطع| أقصى {candidate['max_abs_segment_ppm']:.0f}ppm "
                f"> {NONLINEAR_MAX_ABS_SEGMENT_PPM:g}ppm متطرف: "
                "يُحجب لا يُعوّض")
        if not reasons:
            plan = candidate
        # بقايا كل نافذة عن المنحنى للعرض؛ الحجب بالموثوقة فقط
        curve = _eval_knots(candidate["offset_knots"],
                            [p["t_s"] for p in points]) if points else []
        for p, pred in zip(points, curve):
            p["residual_ms"] = round((p["offset_s"] - float(pred)) * 1000.0, 3)
            p["trusted"] = p in trusted
    if fit is None:
        for p in points:
            p["residual_ms"] = None
            p["trusted"] = p in trusted
    blocked = bool(reasons)
    confidence = None
    if not blocked and residual_rms_ms is not None:
        confidence = round(max(0.0, min(1.0,
                           0.4 * trusted_fraction
                           + 0.35 * min(1.0, max(0.0, mean_nc or 0.0))
                           + 0.25 * max(0.0, 1.0 - residual_rms_ms
                                        / MAX_RESIDUAL_RMS_MS))), 3)
    return {
        "enabled": True, "applied": False,
        "status": "blocked" if blocked else "pending_approval",
        "requires_human_approval": True,
        "model": "piecewise_linear_offset",
        "reference": reference, "other": other,
        "global_offset_s": offset0,
        "global_confidence": global_rep["ثقة"],
        "window_s": NONLINEAR_WINDOW_S, "window_span_s": round(span, 3),
        "windows": points,
        "trusted_windows": len(trusted),
        "trusted_fraction": round(trusted_fraction, 3),
        "mean_window_nc": round(mean_nc, 4) if mean_nc is not None else None,
        "residual_rms_ms": (round(residual_rms_ms, 3)
                            if residual_rms_ms is not None else None),
        "max_trusted_residual_ms": (round(max_trusted_residual_ms, 3)
                                    if max_trusted_residual_ms is not None
                                    else None),
        "max_adjacent_jump_ms": (round(max_jump_ms, 3)
                                 if max_jump_ms is not None else None),
        "nonlinearity_guard": {
            "tolerance_ms": guard_tol_ms,
            "trusted_min_nc_own": TRUSTED_WINDOW_MIN_NC_OWN,
            "worst_jump_t_s": worst_jump_t_s,
            "max_abs_segment_ppm": NONLINEAR_MAX_ABS_SEGMENT_PPM},
        "mean_drift_ppm": plan["mean_drift_ppm"] if plan else None,
        "confidence": confidence,
        "blocked_reasons": reasons,
        "plan": plan,
        "limits": ["مولّد موسوم في البرهان لا خام كاميرتين حقيقيتين",
                   "خطة قطعية pending لا تُطبق/تُرندر إلا باعتماد "
                   "مسمّى على نسخة مشروع؛ قفزة "
                   "> ربع فريم بين نافذتين تُحجب، وتذبذب أسرع من "
                   "تباعد النوافذ 2.5ث (aliasing) unverified"],
    }


def _declared_knots(declared):
    """عقد منحنى معلن من خطة/قائمة نقاط؛ ValueError لشكل فاسد."""
    if isinstance(declared, dict):
        _check_forbidden(declared)
        if declared.get("applied") is True:
            raise ValueError("خطة معلنة applied=True — مرفوضة بلا فحص")
        raw = declared.get("offset_knots") \
            or declared.get("variable_offset_table")
        if raw is None and isinstance(declared.get("segments"), list) \
                and declared["segments"]:
            raw = [{"t_s": s.get("t_start_s"),
                    "offset_s": s.get("offset_start_s")}
                   for s in declared["segments"] if isinstance(s, dict)]
            last = declared["segments"][-1]
            if isinstance(last, dict):
                raw.append({"t_s": last.get("t_end_s"),
                            "offset_s": last.get("offset_end_s")})
    else:
        raw = declared
    if not isinstance(raw, list) or len(raw) < 2:
        raise ValueError("منحنى معلن يحتاج عقدتين على الأقل "
                         "(offset_knots أو segments أو قائمة نقاط)")
    knots = []
    for k in raw:
        if not isinstance(k, dict) or not _is_num(k.get("t_s")) \
                or not _is_num(k.get("offset_s")):
            raise ValueError(f"عقدة منحنى معلن فاسدة: {k!r}")
        knots.append({"t_s": float(k["t_s"]),
                      "offset_s": float(k["offset_s"])})
    if any(b["t_s"] <= a["t_s"] for a, b in zip(knots, knots[1:])):
        raise ValueError("أزمنة عقد المنحنى المعلن غير متزايدة صراحة")
    return knots


def check_declared_nonlinear_plan(reference, other, declared, *,
                                  opt_in=False, fps=25.0):
    """خطة منحنى معلنة كاذبة تُكشف بمقارنتها بالمقاس؛ المحجوب unverified.

    كاذبة = أقصى فرق منحنىها عن المقاس > ربع فريم، أو مقاطعها
    atempo لا تطابق ميل إزاحتها. تغطية زمنية ناقصة = unverified
    لا كذب مدّعى ولا صدق مدّعى.
    """
    if opt_in is not True:
        return {**_disabled(), "declared_lie": None}
    knots = _declared_knots(declared)
    est = estimate_nonlinear_drift(reference, other, opt_in=True, fps=fps)
    tol_ms = est["nonlinearity_guard"]["tolerance_ms"]
    if est["status"] == "blocked":
        return {"applied": False, "declared_lie": None,
                "status": "unverified_blocked", "tolerance_ms": tol_ms,
                "blocked_reasons": est["blocked_reasons"]}
    duration_s = est["plan"]["duration_s"]
    if knots[0]["t_s"] > 0.0 or knots[-1]["t_s"] < duration_s:
        return {"applied": False, "declared_lie": None,
                "status": "unverified_incomplete_coverage",
                "tolerance_ms": tol_ms,
                "declared_range_s": [knots[0]["t_s"], knots[-1]["t_s"]],
                "duration_s": duration_s}
    grid = np.unique(np.concatenate([
        np.linspace(0.0, duration_s, 49),
        [k["t_s"] for k in knots if 0.0 <= k["t_s"] <= duration_s],
        [k["t_s"] for k in est["plan"]["offset_knots"]]]))
    diff_ms = np.abs(_eval_knots(knots, grid)
                     - _eval_knots(est["plan"]["offset_knots"], grid)) * 1000.0
    max_diff_ms = float(diff_ms.max())
    inconsistent = []
    if isinstance(declared, dict) \
            and isinstance(declared.get("segments"), list):
        for s in declared["segments"]:
            if not isinstance(s, dict) or not _is_num(s.get("audio_atempo")):
                continue
            slope = (float(s["offset_end_s"]) - float(s["offset_start_s"])) \
                / (float(s["t_end_s"]) - float(s["t_start_s"]))
            if abs(float(s["audio_atempo"]) - 1.0 / (1.0 + slope)) > 1e-6:
                inconsistent.append(s.get("index"))
    lie = bool(max_diff_ms > tol_ms or inconsistent)
    return {"applied": False, "declared_lie": lie,
            "status": "pending_approval", "tolerance_ms": tol_ms,
            "max_curve_diff_ms": round(max_diff_ms, 3),
            "worst_t_s": round(float(grid[int(diff_ms.argmax())]), 3),
            "inconsistent_segment_indexes": inconsistent}


def check_declared_plan(reference, other, declared_ppm, *, opt_in=False):
    """خطة drift معلنة كاذبة تُكشف بمقارنتها بالمقاس؛ المحجوب unverified."""
    if opt_in is not True:
        return {**_disabled(), "declared_ppm": declared_ppm,
                "declared_lie": None}
    if isinstance(declared_ppm, bool) \
            or not isinstance(declared_ppm, (int, float)) \
            or not math.isfinite(declared_ppm):
        raise ValueError(f"declared_ppm غير صالح: {declared_ppm!r}")
    est = estimate_drift(reference, other, opt_in=True)
    tol = max(10.0, 0.2 * abs(declared_ppm))
    if est["status"] == "blocked":
        return {"applied": False, "declared_ppm": float(declared_ppm),
                "measured_ppm": est["drift_ppm"], "tolerance_ppm": tol,
                "declared_lie": None, "status": "unverified_blocked",
                "blocked_reasons": est["blocked_reasons"]}
    diff = abs(est["drift_ppm"] - float(declared_ppm))
    return {"applied": False, "declared_ppm": float(declared_ppm),
            "measured_ppm": est["drift_ppm"], "diff_ppm": round(diff, 3),
            "tolerance_ppm": tol, "declared_lie": diff > tol,
            "status": "pending_approval"}


# -------------------------------------- تطبيق خطة معتمدة على مشروع
# عقد المشروع القائم (story-nox-unified/2): timeline.tracks[].clips[]
# بحقول id/kind/source/timeline_start/source_in/source_out/duration،
# وآلية السرعة القائمة منحنى graph_curves.speed (قيمة = سرعة تشغيل؛
# زمن المصدر = تكاملها على زمن التايملاين، فسرعة atempo تمدد المدة
# بمعامل setpts نفسه) في house_spec.graph_curves[clip_id] أو على
# الكليب نفسه (الكليب يتقدم لكل خاصية كما في برنامج.py). لا مخطط موازٍ.
AUDIT_KEY = "drift_compensation_audit"   # داخل house_spec القائمة
APPLY_TOLERANCE_S = 2e-6  # تسامح مدة/نهاية معلن: تقريب duration لـ6 منازل
# مدة الخطة القطعية مقربة لـ3 منازل في nonlinear_compensation_plan،
# فمطابقتها لمدة الكليب بتسامح 2ms معلن؛ أبعد من ذلك خطة لكليب آخر
PIECEWISE_DURATION_TOL_S = 0.002


def _is_num(v):
    return not isinstance(v, bool) and isinstance(v, (int, float)) \
        and math.isfinite(float(v))


def _find_clip(project, clip_id):
    """(track, clip) من عقد المشروع القائم أو (None, None)."""
    if not isinstance(project, dict):
        return None, None
    tracks = ((project.get("timeline") or {}).get("tracks")
              if isinstance(project.get("timeline"), dict) else None)
    if not isinstance(tracks, list):
        return None, None
    for tr in tracks:
        if not isinstance(tr, dict) or not isinstance(tr.get("clips"), list):
            continue
        for c in tr["clips"]:
            if isinstance(c, dict) and c.get("id") == clip_id:
                return tr, c
    return None, None


def _is_piecewise(plan):
    return isinstance(plan, dict) \
        and plan.get("model") == "piecewise_linear_offset"


def _plan_core(plan):
    if _is_piecewise(plan):
        # جوهر الخطة القطعية كاملًا عدا الربط نفسه: أي تعديل عقدة/
        # مقطع/سرعة بعد الربط يكسر البصمة فيُرفض عند التطبيق
        return {k: v for k, v in plan.items()
                if k not in ("target", "plan_fingerprint")}
    return {k: plan.get(k) for k in
            ("drift_ppm", "intercept_offset_s", "offset_end_s",
             "duration_s", "audio_atempo", "video_setpts_factor")}


def _target_snapshot(project, track, clip):
    return {"schema": project.get("schema"), "project_name": project.get("name"),
            "track_id": track.get("id"), "clip_id": clip.get("id"),
            "kind": clip.get("kind"), "source": clip.get("source"),
            "timeline_start": clip.get("timeline_start"),
            "source_in": clip.get("source_in"),
            "source_out": clip.get("source_out"),
            "duration": clip.get("duration")}


def _fingerprint(plan, target):
    raw = json.dumps({"plan": _plan_core(plan), "target": target},
                     ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _validate_piecewise_plan(plan):
    """سبب رفض مسمّى أو None لخطة قطعية: عقد/مقاطع/speed متسقة رياضيًا.

    الاتساق نفسه الذي يكشف خطة معلنة كاذبة: atempo/setpts/ppm كل
    مقطع من ميل إزاحته، حدود المقاطع هي العقد، ونقاط speed_curve
    بزمن التايملاين T=t+offset(t)-offset(0) لا زمن المصدر.
    """
    dur = plan.get("duration_s")
    if not _is_num(dur) or float(dur) <= 0:
        return "duration_s غير صالحة في الخطة القطعية"
    dur = float(dur)
    knots = plan.get("offset_knots")
    if not isinstance(knots, list) or len(knots) < 2:
        return "offset_knots في الخطة القطعية تحتاج عقدتين على الأقل"
    for k in knots:
        if not isinstance(k, dict) or not _is_num(k.get("t_s")) \
                or not _is_num(k.get("offset_s")):
            return f"عقدة إزاحة فاسدة في الخطة القطعية: {k!r}"
    if abs(float(knots[0]["t_s"])) > PIECEWISE_DURATION_TOL_S \
            or abs(float(knots[-1]["t_s"]) - dur) \
            > PIECEWISE_DURATION_TOL_S:
        return ("عقد الخطة القطعية لا تغطي [0, duration_s] كاملة "
                f"({knots[0]['t_s']}..{knots[-1]['t_s']} مقابل {dur})")
    if any(float(b["t_s"]) <= float(a["t_s"])
           for a, b in zip(knots, knots[1:])):
        return "أزمنة عقد الخطة القطعية غير متزايدة صراحة"
    segs = plan.get("segments")
    if not isinstance(segs, list) or len(segs) != len(knots) - 1:
        return "segments الخطة القطعية لا تطابق عدد العقد-1"
    o0 = float(knots[0]["offset_s"])
    for i, (s, a, b) in enumerate(zip(segs, knots, knots[1:])):
        if not isinstance(s, dict):
            return f"مقطع قطعي فاسد عند {i}"
        t0, t1 = float(a["t_s"]), float(b["t_s"])
        oa, ob = float(a["offset_s"]), float(b["offset_s"])
        for key, expected in (("t_start_s", t0), ("t_end_s", t1),
                              ("offset_start_s", oa),
                              ("offset_end_s", ob),
                              ("timeline_start_s", t0 + oa - o0),
                              ("timeline_end_s", t1 + ob - o0)):
            if not _is_num(s.get(key)) \
                    or abs(float(s[key]) - expected) > 1e-6:
                return (f"{key} في المقطع القطعي {i} لا يطابق العقد "
                        "(خطة فاسدة/معدّلة)")
        slope = (ob - oa) / (t1 - t0)
        if abs(slope * 1e6) > NONLINEAR_MAX_ABS_SEGMENT_PPM + 0.01:
            return (f"|ميل مقطع| قطعي {i} {abs(slope * 1e6):.0f}ppm "
                    f"> {NONLINEAR_MAX_ABS_SEGMENT_PPM:g}ppm متطرف")
        for key, expected, tol in (
                ("drift_ppm", slope * 1e6, 0.01),
                ("audio_atempo", 1.0 / (1.0 + slope), 1e-7),
                ("video_setpts_factor", 1.0 + slope, 1e-7)):
            if not _is_num(s.get(key)) \
                    or abs(float(s[key]) - expected) > tol:
                return (f"{key} في المقطع القطعي {i} لا يطابق ميل "
                        "إزاحته (خطة معلنة كاذبة/معدّلة)")
    mean_ppm = (float(knots[-1]["offset_s"]) - o0) / dur * 1e6
    if not _is_num(plan.get("mean_drift_ppm")) \
            or abs(float(plan["mean_drift_ppm"]) - mean_ppm) > 0.01:
        return "mean_drift_ppm لا يطابق عقد الخطة القطعية"
    max_ppm = max(abs(float(s["drift_ppm"])) for s in segs)
    if not _is_num(plan.get("max_abs_segment_ppm")) \
            or abs(float(plan["max_abs_segment_ppm"]) - max_ppm) > 0.01:
        return "max_abs_segment_ppm لا يطابق مقاطع الخطة القطعية"
    curve = plan.get("speed_curve")
    if curve is not None:
        pts = curve.get("points") if isinstance(curve, dict) else None
        if not isinstance(curve, dict) \
                or curve.get("property") != "speed" \
                or not isinstance(pts, list) \
                or len(pts) != len(segs) + 1:
            return "speed_curve في الخطة القطعية فاسدة الشكل"
        for pt, s in zip(pts, segs):
            if not isinstance(pt, dict) or not _is_num(pt.get("t")) \
                    or not _is_num(pt.get("value")) \
                    or abs(float(pt["t"])
                           - float(s["timeline_start_s"])) > 1e-6 \
                    or abs(float(pt["value"])
                           - float(s["audio_atempo"])) > 1e-9:
                return ("نقطة speed_curve لا تطابق بداية مقطعها بزمن "
                        "التايملاين (إحداثيات مصدر/خطة معدّلة)")
        last = pts[-1]
        if abs(float(last["t"]) - float(segs[-1]["timeline_end_s"])) > 1e-6 \
                or abs(float(last["value"])
                       - float(segs[-1]["audio_atempo"])) > 1e-9:
            return "نقطة speed_curve الأخيرة لا تطابق نهاية الخطة القطعية"
    if dur + float(knots[-1]["offset_s"]) - o0 <= 0:
        return "مدة الخطة القطعية بعد التعويض غير موجبة"
    return None


def _validate_plan(plan):
    """سبب رفض مسمّى أو None؛ خطة صالحة = pending غير مطبقة متسقة رياضيًا."""
    if not isinstance(plan, dict):
        return "الخطة ليست كائن JSON"
    try:
        _check_forbidden(plan)
    except ValueError as e:
        return str(e)
    if plan.get("status") == "blocked":
        return "خطة محجوبة لا تُطبق أبدًا"
    if plan.get("status") != "pending_approval":
        return f"حالة الخطة ليست pending_approval: {plan.get('status')!r}"
    if plan.get("applied") is not False:
        return "خطة applied ليست False صراحة — مرفوضة بلا تخمين"
    if plan.get("requires_human_approval") is not True:
        return "خطة بلا requires_human_approval=True — مرفوضة"
    if _is_piecewise(plan):
        return _validate_piecewise_plan(plan)
    if plan.get("model") is not None:
        return f"نموذج خطة drift مجهول: {plan.get('model')!r} — مرفوض"
    ppm, dur = plan.get("drift_ppm"), plan.get("duration_s")
    if not _is_num(ppm) or not _is_num(dur) or float(dur) <= 0:
        return "drift_ppm/duration_s غير صالحة في الخطة"
    if abs(float(ppm)) > MAX_ABS_PPM:
        return f"|drift| {abs(float(ppm)):.0f}ppm متطرف > {MAX_ABS_PPM:g}ppm"
    factor = 1.0 + float(ppm) * 1e-6
    for key, expected in (("audio_atempo", 1.0 / factor),
                          ("video_setpts_factor", factor)):
        if not _is_num(plan.get(key)) \
                or abs(float(plan[key]) - expected) > 1e-7:
            return f"{key} لا يطابق drift_ppm (خطة فاسدة/معدّلة)"
    if not _is_num(plan.get("intercept_offset_s")):
        return "intercept_offset_s مفقودة/غير صالحة في الخطة"
    return None


def _unwrap_plan(plan_or_report):
    """يقبل خطة أو تقرير تقدير (خطي/قطعي)؛ يعيد (plan, سبب_رفض)."""
    if isinstance(plan_or_report, dict) and "plan" in plan_or_report \
            and ("drift_ppm" in plan_or_report
                 or "mean_drift_ppm" in plan_or_report
                 or plan_or_report.get("status")
                 == "disabled_opt_in_required") \
            and "audio_atempo" not in plan_or_report \
            and "segments" not in plan_or_report:
        if plan_or_report.get("status") != "pending_approval" \
                or plan_or_report.get("plan") is None:
            reasons = plan_or_report.get("blocked_reasons") or []
            return None, ("تقرير بلا خطة قابلة للتطبيق "
                          f"({plan_or_report.get('status')!r})"
                          + (": " + "؛ ".join(map(str, reasons)) if reasons
                             else ""))
        return plan_or_report["plan"], None
    return plan_or_report, None


def bind_plan_to_project(plan_or_report, project, clip_id, *, opt_in=False):
    """يربط خطة pending بكليب/مشروع ببصمة؛ نسخة جديدة، الأصل بلا لمس.

    يرفع ValueError مسمّى السبب عند أي نقص. البصمة على جوهر الخطة +
    لقطة الكليب/المشروع، فأي تغيير لاحق في الكليب أو الخطة يكشفها
    عند التطبيق. الربط وحده لا يطبق شيئًا: applied تبقى False.
    """
    if opt_in is not True:
        raise ValueError("ربط خطة drift يحتاج opt_in=True صريحًا")
    plan, err = _unwrap_plan(plan_or_report)
    err = err or _validate_plan(plan)
    if err:
        raise ValueError(err)
    track, clip = _find_clip(project, clip_id)
    if clip is None:
        raise ValueError(f"كليب غير موجود في المشروع: {clip_id!r}")
    bound = copy.deepcopy(plan)
    bound["target"] = _target_snapshot(project, track, clip)
    bound["plan_fingerprint"] = _fingerprint(bound, bound["target"])
    return bound


def _speed_curve_holder(project, clip):
    """موضع منحنى speed القائم: (حاوية_قابلة_للكتابة, مفتاح) أو إنشاء house.

    أولوية الكليب على house_spec كما في عقد النموذج القائم؛ صيغة
    graph_curves على الكليب dict أو list كلتاهما قائمة.
    """
    curves = clip.get("graph_curves")
    if isinstance(curves, list):
        for i, x in enumerate(curves):
            if isinstance(x, dict) and x.get("property") == "speed":
                return curves, i, "clip.graph_curves speed"
    elif isinstance(curves, dict) and "speed" in curves:
        return curves, "speed", "clip.graph_curves speed"
    house = project.get("house_spec")
    if not isinstance(house, dict):
        house = {}
        project["house_spec"] = house
    by_clip = house.get("graph_curves")
    if not isinstance(by_clip, dict):
        by_clip = {}
        house["graph_curves"] = by_clip
    entry = by_clip.get(clip["id"])
    if not isinstance(entry, dict):
        entry = {}
        by_clip[clip["id"]] = entry
    return entry, "speed", "house_spec.graph_curves speed"


def _compose_speed_curve(existing, atempo, factor, new_duration):
    """منحنى speed مركّبًا مع atempo؛ ValueError عند منحنى قائم فاسد."""
    if existing is None:
        return {"property": "speed", "points": [
            {"t": 0.0, "value": round(atempo, 10), "interp": "hold",
             "in": None, "out": None},
            {"t": round(new_duration, 6), "value": round(atempo, 10),
             "interp": "hold", "in": None, "out": None}]}
    if not isinstance(existing, dict) \
            or existing.get("property") != "speed" \
            or not isinstance(existing.get("points"), list) \
            or len(existing["points"]) < 2:
        raise ValueError("منحنى speed قائم على الكليب فاسد — رفض بلا لمس")
    points = []
    for p in existing["points"]:
        if not isinstance(p, dict) or not _is_num(p.get("t")) \
                or not _is_num(p.get("value")) or float(p["value"]) <= 0:
            raise ValueError("نقطة منحنى speed قائم فاسدة — رفض بلا لمس")
        row = copy.deepcopy(p)
        row["t"] = round(float(p["t"]) * factor, 6)
        row["value"] = round(float(p["value"]) * atempo, 10)
        for side in ("in", "out"):
            h = p.get(side)
            if h is not None:
                if not isinstance(h, (list, tuple)) or len(h) != 2 \
                        or not all(_is_num(x) for x in h):
                    raise ValueError("مقبض منحنى speed قائم فاسد — رفض بلا لمس")
                row[side] = [float(h[0]) * factor, float(h[1]) * atempo]
        points.append(row)
    return {**copy.deepcopy(existing), "points": points}


def _compose_piecewise_speed_curve(existing, plan):
    """منحنى speed للخطة القطعية بزمن التايملاين، مركّبًا فوق قائم.

    بلا قائم: نقطة hold عند بداية كل مقطع T=t+offset(t)-offset(0)
    بقيمة atempo المقطع + نقطة نهاية؛ تكاملها = مدة المصدر.
    فوق قائم hold كله: نقاط الاتحاد (حدود مقاطع ∪ نقاط قائمة)
    بقيمة v_old(t)×atempo(مقطع t) — دقيق لأن كليهما ثابت قطعًا.
    قائم بغير hold (linear/bezier) يُرفض معلنًا: قفزة atempo عند
    حد مقطع لا تُمثَّل بنقاط منحنى متصلة دون تقريب صامت.
    """
    knots, segs = plan["offset_knots"], plan["segments"]
    o0 = float(knots[0]["offset_s"])
    dur = float(plan["duration_s"])

    def timeline(t):
        # offset(t) استيفاء خطي بين العقد (المقاطع نفسها)
        for a, b in zip(knots, knots[1:]):
            if float(a["t_s"]) <= t <= float(b["t_s"]):
                f = (t - float(a["t_s"])) \
                    / (float(b["t_s"]) - float(a["t_s"]))
                off = float(a["offset_s"]) + f * (
                    float(b["offset_s"]) - float(a["offset_s"]))
                return t + off - o0
        return t + float(knots[-1]["offset_s"]) - o0

    def atempo_at(t):
        for s in segs:
            if float(s["t_start_s"]) <= t < float(s["t_end_s"]):
                return float(s["audio_atempo"])
        return float(segs[-1]["audio_atempo"])

    if existing is None:
        points = [{"t": round(float(s["timeline_start_s"]), 6),
                   "value": round(float(s["audio_atempo"]), 10),
                   "interp": "hold", "in": None, "out": None}
                  for s in segs]
        points.append({"t": round(float(segs[-1]["timeline_end_s"]), 6),
                       "value": round(float(segs[-1]["audio_atempo"]), 10),
                       "interp": "hold", "in": None, "out": None})
        return {"property": "speed", "points": points}
    if not isinstance(existing, dict) \
            or existing.get("property") != "speed" \
            or not isinstance(existing.get("points"), list) \
            or len(existing["points"]) < 2:
        raise ValueError("منحنى speed قائم على الكليب فاسد — رفض بلا لمس")
    old = []
    for p in existing["points"]:
        if not isinstance(p, dict) or not _is_num(p.get("t")) \
                or not _is_num(p.get("value")) or float(p["value"]) <= 0:
            raise ValueError("نقطة منحنى speed قائم فاسدة — رفض بلا لمس")
        if p.get("interp", "hold") != "hold":
            raise ValueError(
                "منحنى speed قائم بغير hold لا يُركَّب فوقه تعويض "
                "قطعي بدقة — رفض معلن بلا تقريب صامت وبلا لمس")
        if not -PIECEWISE_DURATION_TOL_S <= float(p["t"]) \
                <= dur + PIECEWISE_DURATION_TOL_S:
            raise ValueError(
                "نقطة منحنى speed قائم خارج مدة الخطة القطعية — "
                "رفض بلا لمس")
        old.append((min(max(float(p["t"]), 0.0), dur), float(p["value"])))
    if any(b[0] <= a[0] for a, b in zip(old, old[1:])):
        raise ValueError("أزمنة منحنى speed القائم غير متزايدة — رفض بلا لمس")

    def old_value(t):
        v = old[0][1]
        for pt, pv in old:
            if pt <= t:
                v = pv
        return v

    union = sorted({0.0, dur}
                   | {float(k["t_s"]) for k in knots}
                   | {t for t, _ in old})
    # نقاط أقرب من 2µs ترفضها validate_curve القائمة؛ دمجها خطؤه
    # دون ذلك في التكامل، والأخيرة (النهاية/الحد الأحدث) تبقى
    merged = []
    for t in union:
        if merged and t - merged[-1] < 2e-6:
            merged[-1] = t
        else:
            merged.append(t)
    union = merged
    points = [{"t": round(timeline(t), 6),
               "value": round(old_value(t) * atempo_at(t), 10),
               "interp": "hold", "in": None, "out": None}
              for t in union]
    return {**copy.deepcopy(existing), "points": points}


def apply_plan_to_project(project, plan_or_report, *, clip_id=None,
                          reviewer=None, opt_in=False, approved_at=None):
    """يطبق خطة drift معتمدة على نسخة مشروع جديدة؛ الأصل لا يُلمس أبدًا.

    الشروط كلها إلزامية: opt_in=True حرفيًا، خطة pending_approval
    صالحة مربوطة ببصمة بهذا الكليب/المشروع كما هو الآن، واسم مراجع
    بشري غير فارغ. أي نقص = {applied: False, status: "rejected",
    reason: مسمّى, project: None} وصفر تعديل على المدخل.
    عند الاعتماد الكامل: duration الكليب المستهدف ×(1+ppm·1e-6)
    ومنحنى speed مركّب بـatempo، وبقية الكليبات حرفيًا كما هي،
    وسجل تدقيق house_spec.drift_compensation_audit فيه applied=True
    بعد التطبيق الفعلي فقط. تطبيق نفس البصمة مرتين مرفوض صراحة.
    الخطة القطعية بنفس العقد: مدة الكليب يجب أن تطابق مدة الخطة
    ضمن PIECEWISE_DURATION_TOL_S، وduration تصير
    duration+offset_end-offset_start ومنحنى speed hold بمقاطع
    atempo بزمن التايملاين.
    """
    def reject(reason):
        return {"applied": False, "status": "rejected", "reason": reason,
                "project": None, "clip_id": clip_id}

    if opt_in is not True:
        return reject("بلا opt_in=True صريح لا تطبيق (لا فرض افتراضي)")
    if not isinstance(reviewer, str) or not reviewer.strip():
        return reject("اعتماد بشري مسمّى إلزامي: اسم مراجع غير فارغ")
    if approved_at is not None and (not isinstance(approved_at, str)
                                    or not approved_at.strip()):
        return reject("approved_at إن أُعطي يجب أن يكون نص وقت غير فارغ")
    plan, err = _unwrap_plan(plan_or_report)
    err = err or _validate_plan(plan)
    if err:
        return reject(err)
    target, fingerprint = plan.get("target"), plan.get("plan_fingerprint")
    if not isinstance(target, dict) or not isinstance(fingerprint, str) \
            or not fingerprint:
        return reject("خطة بلا ربط/بصمة بالكليب المستهدف — اربطها أولًا "
                      "بـbind_plan_to_project؛ لا تطبيق على عمى")
    bound_clip = target.get("clip_id")
    if clip_id is not None and clip_id != bound_clip:
        return reject(f"clip_id المطلوب {clip_id!r} لا يطابق كليب الخطة "
                      f"المربوط {bound_clip!r}")
    clip_id = bound_clip
    track, clip = _find_clip(project, clip_id)
    if clip is None:
        return reject(f"كليب غير موجود في المشروع: {clip_id!r}")
    house = project.get("house_spec") \
        if isinstance(project.get("house_spec"), dict) else {}
    audit = house.get(AUDIT_KEY) or []
    if not isinstance(audit, list):
        return reject(f"سجل {AUDIT_KEY} القائم فاسد — رفض بلا لمس")
    if any(isinstance(a, dict) and a.get("plan_fingerprint") == fingerprint
           and a.get("applied") is True for a in audit):
        return reject("الخطة نفسها مطبقة سلفًا على هذا المشروع "
                      "(نفس البصمة) — لا مضاعفة تعويض")

    if _fingerprint(plan, _target_snapshot(project, track, clip)) \
            != fingerprint:
        return reject("بصمة الخطة لا تطابق الكليب/المشروع الحالي "
                      "(خطة لكليب/مشروع آخر أو تغيّر الكليب بعد الربط)")
    if clip.get("kind") not in ("video", "audio") \
            or not isinstance(clip.get("source"), str) \
            or not clip["source"].strip():
        return reject(f"كليب {clip_id!r} ليس فيديو/صوتًا بمصدر — "
                      "تعويض drift لا ينطبق")
    if not _is_num(clip.get("duration")) or float(clip["duration"]) <= 0 \
            or not _is_num(clip.get("timeline_start")):
        return reject(f"مدة/بداية الكليب {clip_id!r} غير صالحة")
    old_duration = float(clip["duration"])
    piecewise = _is_piecewise(plan)
    if piecewise:
        if abs(old_duration - float(plan["duration_s"])) \
                > PIECEWISE_DURATION_TOL_S:
            return reject(
                f"مدة الكليب {old_duration:g}ث لا تطابق مدة الخطة "
                f"القطعية {float(plan['duration_s']):g}ث ضمن "
                f"{PIECEWISE_DURATION_TOL_S:g}ث — عقدها بزمن مطلق "
                "فلا تُمدد/تُقاس على كليب آخر")
        knots = plan["offset_knots"]
        new_duration = round(old_duration
                             + float(knots[-1]["offset_s"])
                             - float(knots[0]["offset_s"]), 6)
    else:
        ppm = float(plan["drift_ppm"])
        factor = 1.0 + ppm * 1e-6
        atempo = float(plan["audio_atempo"])
        new_duration = round(old_duration * factor, 6)

    new_project = copy.deepcopy(project)
    _, new_clip = _find_clip(new_project, clip_id)
    holder, key, mechanism = _speed_curve_holder(new_project, new_clip)
    try:
        existing = holder.get(key) if isinstance(holder, dict) else holder[key]
        holder[key] = (_compose_piecewise_speed_curve(existing, plan)
                       if piecewise else
                       _compose_speed_curve(existing, atempo, factor,
                                            new_duration))
    except ValueError as e:
        return reject(str(e))
    new_clip["duration"] = new_duration
    record = {
        "applied": True, "clip_id": clip_id, "reviewer": reviewer.strip(),
        "approved_at": approved_at.strip() if approved_at else
        datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "plan_fingerprint": fingerprint,
        "duration_before_s": old_duration, "duration_after_s": new_duration,
        "timeline_start_s": float(clip["timeline_start"]),
        "end_before_s": round(float(clip["timeline_start"]) + old_duration, 6),
        "end_after_s": round(float(clip["timeline_start"]) + new_duration, 6),
        "note": "تعويض معدل فقط؛ intercept مسجلة لا مُعادة على الموضع "
                "(الموضع لخطة المزامنة العالمية)",
    }
    if piecewise:
        record.update({
            "model": "piecewise_linear_offset",
            "drift_ppm": None,
            "mean_drift_ppm": float(plan["mean_drift_ppm"]),
            "max_abs_segment_ppm": float(plan["max_abs_segment_ppm"]),
            "segments": len(plan["segments"]),
            "offset_knots": copy.deepcopy(plan["offset_knots"]),
            "intercept_offset_s": float(knots[0]["offset_s"]),
            "offset_end_s": float(knots[-1]["offset_s"]),
            "audio_atempo": None, "video_setpts_factor": None,
            "mechanism": mechanism + " (atempo مقاطع hold بزمن "
                                     "التايملاين) + duration+Δoffset",
        })
    else:
        record.update({
            "drift_ppm": ppm,
            "intercept_offset_s": float(plan["intercept_offset_s"]),
            "offset_end_s": plan.get("offset_end_s"),
            "audio_atempo": atempo, "video_setpts_factor": factor,
            "mechanism": mechanism + " (atempo) + duration×setpts",
        })
    new_house = new_project.get("house_spec")
    if not isinstance(new_house, dict):
        new_house = {}
        new_project["house_spec"] = new_house
    new_house[AUDIT_KEY] = list(new_house.get(AUDIT_KEY) or []) + [record]
    return {"applied": True, "status": "applied", "reason": None,
            "project": new_project, "clip_id": clip_id, "audit": record,
            "tolerance_s": APPLY_TOLERANCE_S}


def handle_request(payload):
    """واجهة HTTP بسطر ربط واحد: POST /api/prompt05/drift."""
    try:
        if not isinstance(payload, dict):
            raise ValueError("طلب تعويض drift يجب أن يكون كائن JSON")
        _check_forbidden(payload)
        if payload.get("drift_compensation") is not True:
            return {"ok": True, "status": 200, "report": _disabled()}
        if "declared_nonlinear_plan" in payload:
            # كشف خطة منحنى معلنة يحتاج opt-in غير الخطي صراحة أيضًا
            if payload.get("nonlinear_drift_compensation") is not True:
                return {"ok": True, "status": 200,
                        "report": {**_disabled(), "declared_lie": None}}
            rep = check_declared_nonlinear_plan(
                payload.get("reference"), payload.get("other"),
                payload.get("declared_nonlinear_plan"), opt_in=True,
                fps=payload.get("fps", 25.0))
            return {"ok": rep["status"] == "pending_approval"
                    and rep["declared_lie"] is not True,
                    "status": 200 if rep["status"] == "pending_approval"
                    else 422, "report": rep}
        if "declared_ppm" in payload:
            rep = check_declared_plan(payload.get("reference"),
                                      payload.get("other"),
                                      payload.get("declared_ppm"),
                                      opt_in=True)
        else:
            rep = estimate_drift(
                payload.get("reference"), payload.get("other"),
                opt_in=True, fps=payload.get("fps", 25.0),
                nonlinear_opt_in=payload.get(
                    "nonlinear_drift_compensation") is True)
        return {"ok": rep["status"] != "blocked",
                "status": 200 if rep["status"] != "blocked" else 422,
                "report": rep}
    except (ValueError, FileNotFoundError) as e:
        return {"ok": False, "status": 400, "error": str(e)}


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="تعويض drift مزامنة 05 (opt-in صريح، خطة pending فقط)")
    ap.add_argument("reference")
    ap.add_argument("other")
    ap.add_argument("--opt-in", action="store_true",
                    help="تفعيل صريح؛ بدونه تقرير معطّلة بلا لمس ملفات")
    ap.add_argument("--fps", type=float, default=25.0)
    ap.add_argument("--nonlinear-opt-in", action="store_true",
                    help="opt-in ثانٍ صريح للتعويض القطعي؛ يحتاج "
                         "--opt-in معه وإلا تقرير معطّلة")
    ap.add_argument("--declared-ppm", type=float, default=None)
    a = ap.parse_args(argv)
    try:
        if a.declared_ppm is not None:
            rep = check_declared_plan(a.reference, a.other, a.declared_ppm,
                                      opt_in=a.opt_in)
        else:
            rep = estimate_drift(a.reference, a.other, opt_in=a.opt_in,
                                 fps=a.fps,
                                 nonlinear_opt_in=a.nonlinear_opt_in)
    except (ValueError, FileNotFoundError) as e:
        print(json.dumps({"ok": False, "خطأ": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0 if rep["status"] in ("pending_approval",) else 1


if __name__ == "__main__":
    sys.exit(main())
