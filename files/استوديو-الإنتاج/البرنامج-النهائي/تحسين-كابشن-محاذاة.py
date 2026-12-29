#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تحسين-كابشن-محاذاة.py — عامل أ (جولة أعلى التحسينات): إصلاح Q7 الهامشية
+ محاذاة كابشن أدق. وحدة جديدة فقط؛ لا تعدّل برنامج.py ولا تحسين-جودة.py
ولا إصلاح-صوت-وكابشن.py (تلفّ عليهما وتعيد استخدام قياساتهما).

=====================================================================
1) تشخيص Q7 = 5.96 < 6 على عينة-نهائية-مميزات.mp4 (4ث، 16 فريمًا)
=====================================================================
السبب الحقيقي: موضع + قياس، لا حضور ولا جودة نص:
- الحضور سليم: present_ratio=0.812 (13/16)، والتسرّب صفر.
- الكابشن حدثان مختلفان: الأول مركزه y=1169/1280=0.913 (نصّه في
  الصفوف 0.901..0.930) لأن حلّال الكابشن الطبقي أزاحه لتجنّب عائق،
  أي **تحت** منطقة القياس الثابتة في Q7 (0.62..0.90) بالكامل؛
  والثاني مركزه 0.794 داخل المنطقة (حواف 0.043، سطوع 0.0152).
- Q7 يقيس داخل المنطقة الثابتة فقط ثم يأخذ **وسيط** فريمات الحضور:
  7 فريمات للحدث الأول (حواف داخل المنطقة 0.0068، سطوع 0.0 لأن
  النص الأبيض تحت المنطقة) مقابل 6 للثاني، فيقع الوسيط على الحدث
  الأول: 0.7*band(0.0068)+0.3*band(0)=5.96. عينة صغيرة بحدثين
  غير متجانسين تجعل الوسيط حكمًا على حدث واحد لا على الكابشن.

الإصلاح بلا تخفيف معيار أعمى (العتبة تبقى 6.0 حرفيًا):
أ) يُقاس كل حدث كابشن (تشغيلة حضور متصلة) في **نطاقه الفعلي**
   المكشوف من قناع ضربات النص الرفيعة، لا في المنطقة المفترضة فقط،
   مع تطبيع الكثافات على مساحة المنطقة الأصلية نفسها (عدد بكسلات
   الحواف/السطوع لكل مساحة منطقة) حتى تبقى العتبات قابلة للمقارنة
   ولا يُضخَّم حدث صغير النطاق.
ب) الدرجة = متوسط درجات الأحداث مرجّحًا بمدتها (لا وسيط فريمات
   يخلط أحداثًا مختلفة)، مع حارس أسوأ حدث: حدث يشكّل >=20% من
   فريمات الحضور ودرجته <4.0 يُفشِل مهما كان المتوسط (لا إخفاء
   كابشن غير مقروء وسط أحداث جيدة).
ج) شرط موضع صريح مطوي في بند الدرجة: قاع النطاق الفعلي لا يتجاوز
   0.95 من الارتفاع؛ النص في الهامش السفلي 0.95..1.0 يبقى فاشلًا
   ببنود التسرّب القائمة نفسها (متقطع + دائم) التي لا تُمسّ.
د) الحضور كما هو من تحسين-جودة.py حرفيًا: كابشن متفرق **غير معلن**
   بحضور <0.5 يبقى فاشلًا، والمعلن يُحاكم مقابل إعلانه، وإعلان
   المتفرق لا يعفي من التسرّب/العلق. إن لم يُكشف نطاق نصي فلا
   إنقاذ: تبقى درجة Q7 الأصلية كما هي.

=====================================================================
2) محاذاة كابشن أدق من طاقة/صمت الحالية
=====================================================================
لا أداة محاذاة قسرية محلية على الجهاز (فحص: لا whisper/faster-whisper/
whisperx/aeneas/vosk/torch/librosa) ولا تنزيل/مدفوع، فالتحسين خوارزمي:
- علّة مقاسة في الحالية على 0022 الحقيقي (80 كلمة، مرجع ASR مباشر
  72 كلمة): MAE بداية 0.601ث. سببها أن المدة المتوقعة للكلمة =
  مجموع التصويت/عدد الكلمات = 0.295ث بينما مدة الكلمة الفعلية
  (شاملة صوامت غير مصوّتة وفجوات صغيرة) 0.40ث، فيتراكم انحراف
  منهجي. هنا المدة المتوقعة من **امتداد الكلام** (أول..آخر تصويت
  قوي)/عدد الكلمات، مع أولوية طول خفيفة جدًا (أس 0.6 على عدد
  الحروف، مقصوصة 0.7..1.4) كأولوية فونيمية لا تناسب مقنّع: الصوت
  هو الحاكم في DP، والأس صفر يعيد سلوك «لا طول إطلاقًا».
- حدّ الكلمة لا يُحاكم بوادي طاقة فقط: تدفق طيفي (spectral flux)
  على 24 نطاق ميل يرصد بدء مقطع جديد حتى بلا صمت بين الكلمات،
  فيدخل كلفة الحدّ مكافأةً بقدر قوة الـonset.
- شبكة DP بخطوة 10ms (كانت 20ms) وبصياغة متجهة numpy (أسرع بكثير
  من حلقات الحالية على 80 كلمة)، ثم تنقيح دون-فريم لبداية كل كلمة:
  بحث ±40ms عن ذروة onset+صعود طاقة واستيفاء قطع مكافئ لموضعها.
- كلمات موقوتة من تفريغ محلي تُحترم كما هي (تفويض للحالية)؛
  المحاذاة الصوتية للنص الخام فقط، ومصدر كل كلمة معلَّم.

واجهة الدمج (API) — بدائل مباشرة لنفس توقيعات القائم:
  measure_quality_improved_v2(path, expect_caption=True,
      expect_zoom=None, caption_band=None, intent=None, **opts)
      -> تقرير Q1-Q7 كامل (تحسين-جودة + Q7 v2)؛ opts كما تحسين-جودة:
         dark_horror, caption_mode, declared_sparse,
         expected_caption_present_ratio, caption_intervals,
         declared_static_caption
  correct_report_q7_v2(report, rgb_frames=|gray_frames=, fps=None,
      intent=None, **opts) -> نسخة مصححة (المدخل لا يُمسّ)
  correct_q7_v2(gate, gray_frames=|rgb_frames=, vertical=True,
      fps=None, caption_mode=None, declared_sparse=False, ...)
      -> (بوابة Q7 جديدة، تشخيص)
  diagnose_q7_caption(gray_frames=|rgb_frames=, vertical=True) -> dict
  align_caption_words_v2(audio_path=None, script_text=None,
      timed_words_path=None) -> (words, meta)  # نفس عقد إصلاح-صوت-وكابشن
  align_words_spectral_dp(words, samples, sample_rate=16000) -> words
  spectral_flux_onset(samples, sample_rate=16000) -> onset لكل 10ms
  alignment_errors(predicted, reference) -> MAE/وسيط/p90 بداية ونهاية

سطر الدمج المقترح بالضبط في برنامج.py (استبدال سطر واحد في موضعي
الجودة: أمر «جودة» وPOST /api/quality):
  quality_improved_mod().measure_quality_improved(...)
  ← caption_align_mod().measure_quality_improved_v2(...)
مع إضافة محمّل بنفس نمط القائم:
  def caption_align_mod():
      return _load("final_caption_align",
                   os.path.join(HERE, "تحسين-كابشن-محاذاة.py"))
وللمحاذاة في مسار --align-script: استبدال
  fix_audio_caption_mod().align_caption_words_acoustically(...)
بـ caption_align_mod().align_caption_words_v2(...) (نفس العقد).

تشغيل: python3 تحسين-كابشن-محاذاة.py جودة فيديو.mp4 [--caption-mode sparse]
       python3 تحسين-كابشن-محاذاة.py محاذاة صوت.mp4 سكربت.txt
الاعتماد: numpy + ffmpeg (عبر الوحدتين القائمتين). لا شبكة.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
QUALITY_IMPROVED_PATH = os.path.join(HERE, "تحسين-جودة.py")
FIX_AUDIO_CAPTION_PATH = os.path.join(HERE, "إصلاح-صوت-وكابشن.py")

__all__ = ["diagnose_q7_caption", "correct_q7_v2", "correct_report_q7_v2",
           "measure_quality_improved_v2", "spectral_flux_onset",
           "align_words_spectral_dp", "align_caption_words_v2",
           "alignment_errors", "summary_text_v2"]

# --- عتبات Q7 v2 المعلنة (درجة القبول نفسها 6.0 لم تتغير) ---
CAPTION_SCORE_MIN = 6.0
WORST_RUN_SCORE_MIN = 4.0        # حدث كبير غير مقروء لا يُخفى بالمتوسط
WORST_RUN_SHARE_MIN = 0.20
BAND_SEARCH_VERTICAL = (0.50, 0.97)    # بحث النطاق الفعلي (عمودي)
BAND_SEARCH_HORIZONTAL = (0.55, 0.97)
BAND_BOTTOM_MAX = 0.95           # قاع الكابشن فوق هامش التسرّب 0.95..1.0
BAND_MIN_HEIGHT = 0.008          # كسر ارتفاع: خط رفيع/حافة بطاقة لا كابشن
BAND_MAX_HEIGHT = 0.14
BAND_MIN_THIN_RATIO = 0.012      # ضربات نص داخل صفوف النطاق
BAND_ROW_GAP = 3                 # فجوة صفوف مسموحة داخل النطاق (بكسل عينة)
ZONE_VERTICAL = (0.62, 0.90)     # كما تحسين-جودة/Q7 الأصل
ZONE_HORIZONTAL = (0.72, 0.94)

# --- ثوابت المحاذاة ---
SAMPLE_RATE = 16000
HOP_SECONDS = 0.010
WINDOW_SECONDS = 0.025
MEL_BANDS = 24
FLUX_REWARD = 3.0                # مكافأة حدّ عند onset قوي (لكل جهة نصفها)
LENGTH_PRIOR_POWER = 0.6   # ضبط على مركّب متعدد + 0022 ASR (لا عينة واحدة)
DURATION_PRIOR_WEIGHT = 3.2

_cache = {}


def _load(key, path):
    if key not in _cache:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _cache[key] = mod
    return _cache[key]


def _quality_improved():
    return _load("caption_align_quality_improved", QUALITY_IMPROVED_PATH)


def _fix_audio_caption():
    return _load("caption_align_fix_audio_caption", FIX_AUDIO_CAPTION_PATH)


# =====================================================================
# 1) Q7 v2: قياس الكابشن في نطاقه الفعلي، حدثًا حدثًا
# =====================================================================
def _as_gray(rgb_frames=None, gray_frames=None):
    if gray_frames is not None:
        g = np.asarray(gray_frames, dtype=np.float32)
    elif rgb_frames is not None:
        g = np.asarray(rgb_frames, dtype=np.float32).mean(axis=3)
    else:
        raise ValueError("لا فريمات: مرّر rgb_frames أو gray_frames")
    if g.ndim != 3 or len(g) == 0:
        raise ValueError("فريمات غير صالحة: المتوقع N×H×W")
    return g


def _text_mask(frame_gray, frame_rgb=None):
    """ضربات نص: ساطع رفيع (كما تحسين-جودة) أو ملوّن مشبع ساطع
    (كلمة صدمة حمراء: متوسط رماديها منخفض فلا تراها عتبة >180).
    الرفع/التشبع وحدهما لا يكفيان: يُشترط داكن قريب يمينًا ويسارًا."""
    qi = _quality_improved()
    mask = qi._thin_text_mask(frame_gray)
    if frame_rgb is not None:
        rgb = np.asarray(frame_rgb, dtype=np.float32)
        mx, mn = rgb.max(axis=2), rgb.min(axis=2)
        saturated = (mx > 170) & ((mx - mn) > 80)
        if saturated.any():
            dark = frame_gray < qi.TEXT_DARK
            dark_l, dark_r = np.zeros_like(dark), np.zeros_like(dark)
            for d in range(1, qi.TEXT_STROKE_REACH + 1):
                dark_l[:, d:] |= dark[:, :-d]
                dark_r[:, :-d] |= dark[:, d:]
            mask = mask | (saturated & dark_l & dark_r)
    return mask


def _frame_bands(mask, vertical=True):
    """عناقيد صفوف ضربات النص داخل منطقة البحث، مرشحة كأنطقة كابشن."""
    h = mask.shape[0]
    lo, hi = BAND_SEARCH_VERTICAL if vertical else BAND_SEARCH_HORIZONTAL
    rows = np.where(mask[int(h * lo):int(h * hi)].any(axis=1))[0] \
        + int(h * lo)
    if len(rows) == 0:
        return []
    clusters, start, prev = [], rows[0], rows[0]
    for r in rows[1:]:
        if r - prev > BAND_ROW_GAP:
            clusters.append((start, prev)); start = r
        prev = r
    clusters.append((start, prev))
    out = []
    for a, b in clusters:
        height = (b - a + 1) / h
        thin = float(mask[a:b + 1].mean())
        if BAND_MIN_HEIGHT <= height <= BAND_MAX_HEIGHT \
                and thin >= BAND_MIN_THIN_RATIO:
            out.append({"top": round(a / h, 4), "bottom": round((b + 1) / h, 4),
                        "thin_ratio": round(thin, 4)})
    return out


def _band(x, lo, hi, peak_lo, peak_hi):
    """نفس دالة الدرجة الأصلية حرفيًا (لا تخفيف)."""
    if peak_lo <= x <= peak_hi:
        return 10.0
    if x < peak_lo:
        return 0.0 if x <= lo else 10.0 * (x - lo) / (peak_lo - lo)
    return 0.0 if x >= hi else 10.0 * (hi - x) / (hi - peak_hi)


def diagnose_q7_caption(gray_frames=None, rgb_frames=None, vertical=True):
    """تشخيص Q7: أحداث الكابشن ونطاق كل حدث ودرجته في نطاقه الفعلي.

    الحضور يُعرَّف كما الأصل (حواف المنطقة الثابتة >0.004) أو نطاق
    نصي مكشوف؛ لكن درجة الجودة تُقاس في النطاق الفعلي مطبّعة على
    مساحة المنطقة الأصلية. حدث بلا نطاق مكشوف درجته None (لا إنقاذ).
    """
    gray = _as_gray(rgb_frames, gray_frames)
    rgb = np.asarray(rgb_frames) if rgb_frames is not None else None
    n, h, _w = gray.shape
    za, zb = ZONE_VERTICAL if vertical else ZONE_HORIZONTAL
    zone_h = zb - za
    qi = _quality_improved()

    per_frame = []
    for i in range(n):
        zone = gray[i, int(h * za):int(h * zb)]
        zone_edge = qi._edge_density(zone, 25.0)
        mask = _text_mask(gray[i], rgb[i] if rgb is not None else None)
        bands = _frame_bands(mask, vertical=vertical)
        # النطاق المرشح الأقوى (أعلى ضربات نص) هو كابشن الفريم
        band = max(bands, key=lambda b: b["thin_ratio"]) if bands else None
        edge_n = bright_n = None
        if band is not None:
            a = max(0, int(h * (band["top"] - 0.015)))
            b = min(h, int(h * (band["bottom"] + 0.015)))
            strip = gray[i, a:b]
            # تطبيع على مساحة المنطقة الأصلية: نفس مقياس العتبات
            scale = (b - a) / h / zone_h
            edge_n = qi._edge_density(strip, 25.0) * scale
            bright_n = float((strip > qi.TEXT_BRIGHT).mean()) * scale
            if rgb is not None:
                # سطوع ملوّن (أحمر صدمة) يُحسب بسطوع أقصى قناة
                strip_rgb = np.asarray(rgb[i][a:b], dtype=np.float32)
                bright_n = max(bright_n, float(
                    (strip_rgb.max(axis=2) > qi.TEXT_BRIGHT).mean()) * scale)
        per_frame.append({
            "present": bool(zone_edge > qi.CAPTION_EDGE_MIN or band),
            "zone_edge": round(zone_edge, 4),
            "band": band,
            "edge_norm": round(edge_n, 4) if edge_n is not None else None,
            "bright_norm": round(bright_n, 4) if bright_n is not None else None,
        })

    # تشغيلات حضور متصلة = أحداث كابشن؛ يفصلها غياب فريم أو قفزة
    # موضع النطاق >6% ارتفاع (حدث جديد بموضع حلّال مختلف ولو بلا فجوة
    # عند أخذ عينات 4fps، كما حدثا العينة الهامشية: 0.91 ثم 0.79)
    runs, cur, cur_center = [], [], None
    for i, pf in enumerate(per_frame):
        if not pf["present"]:
            if cur:
                runs.append(cur); cur = []; cur_center = None
            continue
        center = ((pf["band"]["top"] + pf["band"]["bottom"]) / 2
                  if pf["band"] else None)
        if cur and center is not None and cur_center is not None \
                and abs(center - cur_center) > 0.06:
            runs.append(cur); cur = []
        cur.append(i)
        if center is not None:
            cur_center = center
    if cur:
        runs.append(cur)

    med = lambda xs: float(np.median(xs)) if xs else None
    events, present_frames = [], 0
    for run in runs:
        present_frames += len(run)
        banded = [per_frame[i] for i in run if per_frame[i]["band"]]
        if banded:
            top = med([p["band"]["top"] for p in banded])
            bottom = med([p["band"]["bottom"] for p in banded])
            edge = med([p["edge_norm"] for p in banded])
            bright = med([p["bright_norm"] for p in banded])
            score = round(max(0.0, min(10.0,
                0.7 * _band(edge, 0.0, 0.35, 0.008, 0.12)
                + 0.3 * _band(bright, 0.0, 0.6, 0.002, 0.25))), 2)
            in_zone = bool(top >= za - 0.02 and bottom <= zb + 0.02)
        else:
            top = bottom = edge = bright = score = None
            in_zone = None
        events.append({
            "frames": [run[0], run[-1]], "n_frames": len(run),
            "band_top": round(top, 4) if top is not None else None,
            "band_bottom": round(bottom, 4) if bottom is not None else None,
            "band_inside_assumed_zone": in_zone,
            "edge_norm_median": round(edge, 4) if edge is not None else None,
            "bright_norm_median": round(bright, 4)
                if bright is not None else None,
            "score": score,
        })

    scored = [e for e in events if e["score"] is not None]
    weighted = None
    if scored and present_frames:
        weighted = round(sum(e["score"] * e["n_frames"] for e in scored)
                         / sum(e["n_frames"] for e in scored), 2)
    worst = min(scored, key=lambda e: e["score"]) if scored else None
    bottoms = [e["band_bottom"] for e in scored]
    cause = []
    if any(e["band_inside_assumed_zone"] is False for e in scored):
        cause.append("موضع: حدث كابشن خارج منطقة قياس Q7 الثابتة "
                     f"{za}..{zb} (حلّال طبقي أزاحه) فقيست حوافه/سطوعه "
                     "في مكان خالٍ")
    if len(scored) >= 2 and len({e["score"] for e in scored}) > 1:
        cause.append("قياس: وسيط فريمات الحضور يخلط أحداثًا غير "
                     "متجانسة في عينة صغيرة فيحكم حدث واحد على الكل")
    return {
        "frames": n,
        "assumed_zone": [za, zb],
        "present_ratio_band_or_zone": round(
            float(np.mean([p["present"] for p in per_frame])), 3),
        "events": events,
        "caption_score_events_weighted": weighted,
        "worst_event_score": worst["score"] if worst else None,
        "worst_event_share": round(worst["n_frames"] / present_frames, 3)
            if worst and present_frames else None,
        "max_band_bottom": max(bottoms) if bottoms else None,
        "diagnosed_cause": cause or ["لا انحراف موضع/خلط أحداث مكشوف"],
        "per_frame": per_frame,
    }


def _recompute(gate):
    acc = gate["acceptance"]
    passed = sum(1 for a in acc if a["pass"])
    gate["pass"] = passed == len(acc) if acc else False
    gate["score"] = round(10 * passed / len(acc), 2) if acc else 0
    return gate


def correct_q7_v2(gate, gray_frames=None, rgb_frames=None, vertical=True,
                  fps=None, caption_mode=None, declared_sparse=False,
                  expected_caption_present_ratio=None,
                  caption_intervals=None, declared_static_caption=False,
                  expect_caption=True):
    """Q7 مصححة v2: تحسين-جودة أولًا (حضور/تسرّب/متفرق كما هي حرفيًا)
    ثم استبدال بند درجة الكابشن بدرجة الأحداث في نطاقها الفعلي وبند
    موضع صريح. يرجع (بوابة جديدة، تشخيص). المدخل لا يُمسّ."""
    qi = _quality_improved()
    gray = _as_gray(rgb_frames, gray_frames)
    gate2, leak, presence = qi.correct_q7(
        gate, gray, vertical=vertical, fps=fps, caption_mode=caption_mode,
        declared_sparse=declared_sparse,
        expected_caption_present_ratio=expected_caption_present_ratio,
        caption_intervals=caption_intervals,
        declared_static_caption=declared_static_caption,
        expect_caption=expect_caption)
    if not expect_caption:
        return gate2, None
    diag = diagnose_q7_caption(gray_frames=gray, rgb_frames=rgb_frames,
                               vertical=vertical)
    gate2 = copy.deepcopy(gate2)
    gate2.setdefault("measured", {})["q7_v2_diagnosis"] = {
        k: v for k, v in diag.items() if k != "per_frame"}
    weighted = diag["caption_score_events_weighted"]
    if weighted is not None:
        worst_ok = not (diag["worst_event_share"] is not None
                        and diag["worst_event_share"] >= WORST_RUN_SHARE_MIN
                        and diag["worst_event_score"] < WORST_RUN_SCORE_MIN)
        # الموضع مطوي في بند الدرجة نفسه حتى لا يتضخم مقام درجة
        # البوابة ببند إضافي فيبدو الفاشل أعلى درجة من قبل
        bottom = diag["max_band_bottom"]
        position_ok = bool(bottom is not None and bottom <= BAND_BOTTOM_MAX)
        score_ok = bool(weighted >= CAPTION_SCORE_MIN and worst_ok
                        and position_ok)
        new_check = {
            "metric": "caption_score_events_in_actual_band",
            "value": weighted,
            "threshold": f">={CAPTION_SCORE_MIN} متوسط أحداث مرجّح بالمدة "
                         f"مقاسًا في نطاق كل حدث الفعلي مطبّعًا على مساحة "
                         f"المنطقة الأصلية، وأسوأ حدث كبير (>="
                         f"{WORST_RUN_SHARE_MIN:.0%} حضور) >="
                         f"{WORST_RUN_SCORE_MIN} (أسوأ="
                         f"{diag['worst_event_score']} بحصة "
                         f"{diag['worst_event_share']}) وقاع النطاق الفعلي "
                         f"{bottom} <={BAND_BOTTOM_MAX} (هامش "
                         f"{BAND_BOTTOM_MAX}..1.0 تسرّب)",
            "pass": score_ok}
        replaced, out, done = [], [], False
        for a in gate2["acceptance"]:
            if a["metric"] in ("caption_score", "caption_score_present_only"):
                replaced.append(a)
                if not done:
                    out.append(new_check); done = True
            else:
                out.append(a)
        if not done:
            out.insert(0, new_check)
        gate2["acceptance"] = out
        gate2.setdefault("proof", {})["q7_v2_replaced_score_check"] = replaced
    _recompute(gate2)
    return gate2, diag


def correct_report_q7_v2(report, rgb_frames=None, gray_frames=None,
                         fps=None, intent=None, **opts):
    """تقرير Q كامل: تحسين-جودة (Q1/Q2/Q7) ثم Q7 v2. المدخل لا يُمسّ."""
    qi = _quality_improved()
    rep = qi.correct_report(report, rgb_frames=rgb_frames,
                            gray_frames=gray_frames, fps=fps,
                            intent=intent, **opts)
    it = dict(intent or {})
    for k, v in opts.items():
        if v is not None:
            it[k] = v
    vertical = rep.get("height", 1) >= rep.get("width", 0)
    gray = _as_gray(rgb_frames, gray_frames)
    diag = None
    for i, g in enumerate(rep["gates"]):
        if g["id"] == "Q7":
            # نبدأ من بوابة ما قبل تحسين-جودة حتى لا تتضاعف بنود التسرّب
            orig_gate = next(og for og in report["gates"]
                             if og["id"] == "Q7")
            rep["gates"][i], diag = correct_q7_v2(
                orig_gate, gray_frames=gray, rgb_frames=rgb_frames,
                vertical=vertical, fps=fps,
                caption_mode=it.get("caption_mode"),
                declared_sparse=bool(it.get("declared_sparse")),
                expected_caption_present_ratio=it.get(
                    "expected_caption_present_ratio"),
                caption_intervals=it.get("caption_intervals"),
                declared_static_caption=bool(
                    it.get("declared_static_caption")),
                expect_caption=opts.get("expect_caption", True))
    rep["passed"] = [g["id"] for g in rep["gates"] if g["pass"]]
    rep["failed"] = [g["id"] for g in rep["gates"] if not g["pass"]]
    rep["overall_pass"] = all(g["pass"] for g in rep["gates"])
    rep.setdefault("improvements", {})["q7_v2"] = {
        k: v for k, v in (diag or {}).items() if k != "per_frame"}
    rep["improvements"]["after"] = {
        g["id"]: {"pass": g["pass"], "score": g["score"]}
        for g in rep["gates"]}
    return rep


def measure_quality_improved_v2(path, expect_caption=True, expect_zoom=None,
                                caption_band=None, intent=None, **opts):
    """بديل مباشر لـ measure_quality_improved في تحسين-جودة.py بنفس
    التوقيع، مع Q7 v2. يشغّل الأصل ثم يصحح؛ لا يعدّل أي ملف قائم."""
    qi = _quality_improved()
    it = dict(intent or {})
    for k, v in opts.items():
        if v is not None:
            it[k] = v
    if caption_band is None:
        caption_band = it.get("caption_band")
    quality = qi._load_quality()
    report = quality.measure_quality(
        path, expect_caption=expect_caption, expect_zoom=expect_zoom,
        caption_band=tuple(caption_band) if caption_band else None)
    rgb, fps = quality.extract_rgb(path, report["duration"])
    return correct_report_q7_v2(report, rgb_frames=rgb, fps=fps, intent=it,
                                expect_caption=expect_caption)


def summary_text_v2(rep):
    qi = _quality_improved()
    return qi.summary_text(rep)


# =====================================================================
# 2) محاذاة: تدفق طيفي + DP 10ms + تنقيح onset دون-فريم
# =====================================================================
def _mel_filterbank(sr, n_fft, n_bands=MEL_BANDS, fmin=80.0, fmax=7500.0):
    def hz2mel(f):
        return 2595.0 * math.log10(1.0 + f / 700.0)

    def mel2hz(m):
        return 700.0 * (10.0 ** (m / 2595.0) - 1.0)

    pts = [mel2hz(m) for m in np.linspace(hz2mel(fmin), hz2mel(fmax),
                                          n_bands + 2)]
    bins = [int(math.floor((n_fft + 1) * f / sr)) for f in pts]
    fb = np.zeros((n_bands, n_fft // 2 + 1))
    for i in range(n_bands):
        a, b, c = bins[i], bins[i + 1], bins[i + 2]
        for j in range(a, b):
            if b > a:
                fb[i, j] = (j - a) / (b - a)
        for j in range(b, c):
            if c > b:
                fb[i, j] = (c - j) / (c - b)
    return fb


def spectral_flux_onset(samples, sample_rate=SAMPLE_RATE):
    """قوة onset لكل فريم 10ms: مجموع الزيادات الموجبة في log-mel
    مطبّعة روبستيًا 0..1. يرصد بدء مقطع/كلمة حتى بلا صمت قبلها."""
    hop = int(sample_rate * HOP_SECONDS)
    win = int(sample_rate * WINDOW_SECONDS)
    n_fft = 512
    samples = np.asarray(samples, dtype=np.float64)
    n = max(1, (len(samples) - win) // hop + 1)
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    frames = samples[np.minimum(idx, len(samples) - 1)] \
        * np.hanning(win)[None, :]
    spec = np.abs(np.fft.rfft(frames, n=n_fft, axis=1)) ** 2
    mel = spec @ _mel_filterbank(sample_rate, n_fft).T
    logmel = np.log(mel + 1e-10)
    # تطبيع كل نطاق بوسيطه حتى لا يهيمن نطاق طاقة واحد
    logmel = logmel - np.median(logmel, axis=0, keepdims=True)
    flux = np.zeros(n)
    if n > 1:
        flux[1:] = np.maximum(np.diff(logmel, axis=0), 0.0).sum(axis=1)
    scale = float(np.percentile(flux, 95)) if n else 0.0
    if scale <= 0:
        return np.zeros(n)
    return np.clip(flux / scale, 0.0, 1.0)


def _expected_durations(words, voiced, length_prior_power=LENGTH_PRIOR_POWER):
    """مدة متوقعة لكل كلمة من امتداد الكلام لا مجموع التصويت:
    span/عدد الكلمات (الكلمة تشمل صوامت غير مصوّتة وفجوة صغيرة)،
    بأولوية طول خفيفة أسّية مقصوصة ومطبّعة ليبقى المتوسط = span/w."""
    strong = np.where(voiced > 0.5)[0]
    if len(strong) == 0:
        raise ValueError("لا كلام قوي في الصوت — أوقف بدل اختراع توقيت")
    span = float(strong[-1] - strong[0] + 1)
    base = max(7.0, span / len(words))
    lens = np.array([max(1, len(w.strip("*"))) for w in words], dtype=float)
    factors = np.clip((lens / lens.mean()) ** length_prior_power, 0.7, 1.4)
    factors = factors / factors.mean()
    return base * factors, base, span


def align_words_spectral_dp(words, samples, sample_rate=SAMPLE_RATE,
                            flux_reward=FLUX_REWARD,
                            duration_prior_weight=DURATION_PRIOR_WEIGHT,
                            length_prior_power=LENGTH_PRIOR_POWER,
                            coverage_reward=1.15, silence_penalty=0.55,
                            boundary_energy_weight=2.4, refine_onset=True,
                            long_silence_penalty=6.0):
    """محاذاة قسرية DP بخطوة 10ms: كلفة مدة حول المتوقع من امتداد
    الكلام + وادي طاقة عند الحدّين − مكافأة onset طيفي عند الحدّين
    − مكافأة تغطية تصويت + عقوبة صمت داخل الكلمة وتخطي كلام بينها.
    ثم تنقيح بداية كل كلمة دون-فريم بذروة onset/صعود الطاقة."""
    fix = _fix_audio_caption()
    words = [w for w in words if w.strip()]
    if not words:
        raise ValueError("لا كلمات للمحاذاة")
    db, voiced, _vad = fix.compute_energy_and_voiced_probability(
        np.asarray(samples, dtype=np.float32))
    onset = spectral_flux_onset(samples, sample_rate)
    n = min(len(voiced), len(onset))
    voiced, onset, db = voiced[:n], onset[:n], db[:n]
    if float(voiced.sum()) < len(words) * 3:
        raise ValueError(f"كلام غير كافٍ للمحاذاة: {voiced.sum() * HOP_SECONDS:.2f}s "
                         f"مُصوِّتة لـ{len(words)} كلمة — أوقف بدل اختراع توقيت")
    expected, base, _span = _expected_durations(words, voiced, length_prior_power)
    lo, hi = float(np.percentile(db, 15)) + 4.0, float(np.percentile(db, 97))
    boundary = np.clip((db - lo) / max(hi - lo, 1.0), 0, 1)
    # كلفة حدّ عند فريم t: طاقة عالية تعاقب، onset قوي يكافئ
    edge_cost = boundary_energy_weight * boundary - flux_reward * onset
    prefix = np.concatenate([[0.0], np.cumsum(voiced)])
    # صمت طويل (>0.3ث) داخل كلمة واحدة = حدّ جملة غالبًا لا داخل كلمة
    unvoiced = (voiced < 0.2).astype(float)
    sil_win = 30
    sil_prefix = np.concatenate([[0.0], np.cumsum(unvoiced)])
    long_sil = np.zeros(n + 1)
    if n > sil_win:
        long_sil[:n - sil_win + 1] = (
            sil_prefix[sil_win:n + 1] - sil_prefix[:n - sil_win + 1]
            >= sil_win).astype(float)
    long_sil_prefix = np.concatenate([[0.0], np.cumsum(long_sil)])
    gap_weight = 2.2
    durations = np.arange(6, 161)          # 60ms..1.6s بخطوة 10ms
    INF = 1e18
    dp_prev = np.full(n + 1, INF); dp_prev[0] = 0.0
    backs = []
    for wi in range(len(words)):
        # أفضل وصول لبداية s مع عقوبة تخطي كلام قبلها (running min متجه)
        run = dp_prev - gap_weight * prefix
        run_min = np.minimum.accumulate(run)
        is_new_min = np.empty(n + 1, dtype=bool)
        is_new_min[0] = True
        is_new_min[1:] = run[1:] < run_min[:-1]
        run_arg = np.maximum.accumulate(
            np.where(is_new_min, np.arange(n + 1), 0))
        best_val = run_min + gap_weight * prefix
        start_cost = best_val.copy()
        if wi > 0:
            start_cost[:n] += edge_cost
        exp_i = expected[wi]
        dp_cur = np.full(n + 1, INF)
        bk = np.full(n + 1, -1, dtype=int)
        for d in durations:
            if d > n:
                break
            starts = np.arange(0, n + 1 - d)
            ends = starts + d
            inside = prefix[ends] - prefix[starts]
            dur_pen = duration_prior_weight \
                * (math.log(d / exp_i) ** 2) * base / 10.0
            cost = (start_cost[starts] + dur_pen
                    + silence_penalty * (d - inside)
                    - coverage_reward * inside)
            if long_silence_penalty and d > sil_win:
                has_long = (long_sil_prefix[np.maximum(ends - sil_win, 0)]
                            - long_sil_prefix[starts]) > 0
                cost = cost + long_silence_penalty * has_long
            if wi < len(words) - 1:
                cost = cost + edge_cost[np.minimum(ends, n - 1)]
            better = cost < dp_cur[ends]
            if better.any():
                dp_cur[ends[better]] = cost[better]
                bk[ends[better]] = starts[better]
        bk_prev = np.where(bk >= 0, run_arg[np.maximum(bk, 0)], -1)
        backs.append((bk, bk_prev))
        dp_prev = dp_cur
    finals = dp_prev + gap_weight * (prefix[n] - prefix)
    ei = int(np.argmin(finals))
    if not np.isfinite(finals[ei]) or backs[-1][0][ei] < 0:
        raise ValueError("فشلت المحاذاة: لا مسار صالح — الصوت أقصر من الكلمات")
    spans = []
    for wi in range(len(words) - 1, -1, -1):
        s = int(backs[wi][0][ei])
        spans.append([s, ei])
        ei = int(backs[wi][1][ei])
    spans.reverse()

    # تنقيح دون-فريم: بداية كل كلمة (عدا الأولى إن بدأت عند 0) تُزاح
    # لذروة onset+صعود طاقة ضمن ±40ms مع استيفاء مكافئ، بلا كسر رتابة
    rise = np.zeros(n)
    if n > 2:
        rise[1:-1] = np.clip((db[2:] - db[:-2]) / 12.0, 0, 1)
    onset_score = onset + 0.7 * rise
    refined = [[s * HOP_SECONDS, e * HOP_SECONDS] for s, e in spans]
    for wi in range(1, len(words)) if refine_onset else []:
        s = spans[wi][0]
        lo_i = max(spans[wi - 1][0] + 5, s - 4)
        hi_i = min(spans[wi][1] - 5, s + 4, n - 2)
        if hi_i <= lo_i:
            continue
        seg = onset_score[lo_i:hi_i + 1]
        peak = int(np.argmax(seg)) + lo_i
        if onset_score[peak] < 0.25:
            continue                      # لا onset واثق: أبقِ حدّ DP
        y0, y1, y2 = (onset_score[peak - 1], onset_score[peak],
                      onset_score[peak + 1])
        denom = (y0 - 2 * y1 + y2)
        offset = 0.5 * (y0 - y2) / denom if denom != 0 else 0.0
        offset = float(np.clip(offset, -1.0, 1.0))
        t = (peak + offset) * HOP_SECONDS
        # الفجوة بين الكلمتين: نهاية السابقة تبقى كما DP إن وُجدت فجوة،
        # وإن تلاصقتا يتحرك الحدّ المشترك معًا
        if spans[wi][0] - spans[wi - 1][1] <= 1:
            refined[wi - 1][1] = round(t, 3)
        refined[wi][0] = round(t, 3)

    out = []
    for word, (s, e), (fs, fe) in zip(words, refined, spans):
        inside = voiced[fs:fe]
        conf = float(np.clip(inside.mean() if len(inside) else 0, 0, 1))
        out.append({"word": word, "start": round(float(s), 3),
                    "end": round(max(float(e), float(s) + 0.05), 3),
                    "confidence": round(conf, 3),
                    "source": "spectral_flux_dp_v2"})
    return out


def align_caption_words_v2(audio_path=None, script_text=None,
                           timed_words_path=None):
    """نفس عقد align_caption_words_acoustically في إصلاح-صوت-وكابشن:
    كلمات موقوتة من تفريغ تُحترم كما هي، وإلا محاذاة طيفية على النص.
    يرجع (words, meta) والمصدر معلَّم في كل كلمة."""
    fix = _fix_audio_caption()
    if timed_words_path:
        return fix.align_caption_words_acoustically(
            audio_path=audio_path, timed_words_path=timed_words_path)
    if not audio_path or not script_text:
        raise ValueError("يلزم إما timed_words_path أو (audio_path + script_text)")
    samples = fix.decode_audio_mono_16k(audio_path)
    _db, voiced, vad = fix.compute_energy_and_voiced_probability(samples)
    words = align_words_spectral_dp(script_text.split(), samples)
    meta = {"method": "spectral_flux_dp_v2", "vad": vad,
            "audio_duration": round(len(samples) / SAMPLE_RATE, 3),
            "speech_segments": fix.detect_speech_segments(voiced),
            "forced_aligner_available": False,
            "note": "لا أداة محاذاة قسرية محلية على الجهاز؛ تحسين خوارزمي "
                    "(تدفق طيفي + امتداد كلام + تنقيح onset)"}
    return words, meta


def alignment_errors(predicted, reference):
    """أخطاء بداية/نهاية مقابل مرجع معلوم التوقيت (نفس عدد الكلمات)."""
    if len(predicted) != len(reference):
        raise ValueError("عدد كلمات مختلف بين المتوقع والمرجع")
    es = np.array([abs(p["start"] - r["start"])
                   for p, r in zip(predicted, reference)], dtype=float)
    ee = np.array([abs(p["end"] - r["end"])
                   for p, r in zip(predicted, reference)], dtype=float)
    return {
        "n": len(es),
        "start_mae": round(float(es.mean()), 4),
        "start_median": round(float(np.median(es)), 4),
        "start_p90": round(float(np.percentile(es, 90)), 4),
        "start_max": round(float(es.max()), 4),
        "start_within_50ms": round(float((es <= 0.05).mean()), 3),
        "start_within_100ms": round(float((es <= 0.10).mean()), 3),
        "end_mae": round(float(ee.mean()), 4),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description="Q7 v2 (نطاق فعلي) + محاذاة كابشن طيفية")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("جودة", aliases=["quality"])
    p.add_argument("video"); p.add_argument("--json")
    p.add_argument("--dark-horror", action="store_true")
    p.add_argument("--caption-mode", choices=["normal", "sparse"])
    p.add_argument("--expected-caption-ratio", type=float)
    p.add_argument("--no-caption", action="store_true")
    p = sub.add_parser("محاذاة", aliases=["align"])
    p.add_argument("audio"); p.add_argument("script")
    p.add_argument("--json")
    a = ap.parse_args()
    try:
        if a.cmd in ("جودة", "quality"):
            rep = measure_quality_improved_v2(
                a.video, expect_caption=not a.no_caption,
                dark_horror=True if a.dark_horror else None,
                caption_mode=a.caption_mode,
                expected_caption_present_ratio=a.expected_caption_ratio)
            print(summary_text_v2(rep))
            diag = rep.get("improvements", {}).get("q7_v2", {})
            print("تشخيص Q7 v2:", json.dumps(
                {k: diag.get(k) for k in
                 ("caption_score_events_weighted", "worst_event_score",
                  "max_band_bottom", "diagnosed_cause", "events")},
                ensure_ascii=False))
            if a.json:
                with open(a.json, "w", encoding="utf-8") as f:
                    json.dump(rep, f, ensure_ascii=False, indent=1)
            sys.exit(0 if rep["overall_pass"] else 1)
        with open(a.script, encoding="utf-8") as f:
            script = f.read()
        words, meta = align_caption_words_v2(audio_path=a.audio,
                                             script_text=script)
        print(json.dumps({"words": words, "meta": meta},
                         ensure_ascii=False, indent=1))
        if a.json:
            with open(a.json, "w", encoding="utf-8") as f:
                json.dump({"words": words, "meta": meta}, f,
                          ensure_ascii=False, indent=1)
    except ValueError as e:
        print("خطأ:", e, file=sys.stderr)
        sys.exit(2)
