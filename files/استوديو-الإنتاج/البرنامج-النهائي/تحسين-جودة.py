#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تحسين-جودة.py — عامل ب (جولة مميزات تحسين): تصحيح Q1/Q2/Q7 دون تعديل
جودة-Q1-Q7.py ولا إصلاح-Q6-Q7.py ولا برنامج.py. وحدة لفّ (wrapper):
تأخذ تقرير Q الأصلي + فريمات، وترجع نسخة مصححة (الأصل لا يُمسّ).

ثلاثة إصلاحات، بمبدأ إصلاح Q6/Q7 نفسه: البوابة تحاكم القصد المعلن
+ الضرر الواثق، لا غياب/حضور عنصر مشروع:

1) Q1/Q2 على الداكن قصدًا (رعب داكن مشروع):
   الأصل يعاقب: black_frame_ratio>0.35 (فريم >92% بكسل <16)، حدة
   لابلاسيان <80، تشبع <2.5، حواف (تدرج>25) <0.008، تغيّر حواف
   <0.002، تباين std<18. مشهد رعب داكن حيّ يسقط فيها كلها تقريبًا
   رغم وجود موضوع/إضاءة/حركة. التصحيح يقيس «داكن لكن حيّ»:
   إبرازات p99 ونطاق p5..p95 وبنية حواف بتدرج تكيفي (>10 لا >25)
   وحركة/تغيّر حواف في المشهد (خارج منطقة الكابشن) عبر الزمن.
   - حيوية قوية: تُصحَّح البنود حتى بلا إعلان (الدليل البكسلي كافٍ).
   - حيوية متوسطة: تُصحَّح فقط إن أُعلن القصد dark_horror=True.
   - سواد حقيقي (أغلب الفريمات >98.5% بكسل <10 وstd<3 وp99<20)
     أو جرافيك ميت (حركة وتغيّر حواف وتذبذب إضاءة شبه صفر،
     بحدود ضجيج الترميز) لا يُنقَذ أبدًا، حتى مع إعلان الداكن. الإعلان
     ليس تصريح مرور.
   البنود المصححة تُستبدل بمقاييس مصححة معلنة (true_black_frame_ratio
   بدل black_frame_ratio إلخ) والقيم الأصلية تبقى في proof.
   بند تغيّر حواف Q2 يُقاس وسيطًا على المشهد فوق منطقة الكابشن لا
   الإطار كله ولا بالمتوسط: كابشن متفرق يظهر/يختفي يرفع متوسط
   الإطار الكامل فوق العتبة ومشهده ثابت تمامًا (نهائي تدريب 82ث:
   متوسط كامل 0.004، وسيط مشهد 0.00006، و0022 الحقيقي 0.12)،
   فالمتوسط/الإطار الكامل يخفيان جرافيك ميتًا. إصلاحه دفع كاميرا
   بطيء على المشهد نفسه رفع وسيط المشهد إلى 0.0019. توزيع التغيّر
   (متوسط/p75/حصة أزواج نشطة) في dark_analysis للبرهان.

2) تسرّب كابشن دائم بلا نطاق معلن (Q7):
   إصلاح Q6/Q7 السابق يرصد التسرّب المتقطع فقط (انتقالات >=2) أو
   نزول الكابشن كله للهامش؛ كابشن محروق دائمًا في الهامش السفلي
   (95%..100%) يفلت لأنه ثابت. الكشف الجديد: ضربات نص رفيعة ساطعة
   في الهامش حاضرة >=80% من الفريمات، وقناعها النصي ثابت عبر الزمن
   (Dice بين فريمات متباعدة >=0.80 وبكسلات ثابتة >=60% من الاتحاد)
   بينما المشهد خارج الهامش/منطقة الكابشن يتغير فعلًا. ثبات النص
   مع تغيّر المشهد = نص محروق عالق، لا محتوى مشهدي (المحتوى يتحرك
   مع المشهد). إن كان المشهد كله ثابتًا فالحالة غامضة (بطاقة عنوان
   محتملة): تُعلَّم suspect ولا تُفشِل. ويُرصد أيضًا كابشن عالق
   داخل منطقته: قناع نصي متطابق >=90% حضورًا وDice>=0.90 عبر
   >=8 ثوانٍ والمشهد فوق المنطقة يتغير (يُستثنى بإعلان static).

3) كابشن متفرق معلن (Q7):
   حضور <0.5 لا يفشل إن أُعلن قصدًا (caption_mode="sparse" أو
   declared_sparse=True، ويفضل مع expected_caption_present_ratio
   أو caption_intervals بالثواني). عندها تُقاس جودة الكابشن على
   فريمات حضوره فقط (لا وسيط كل الفريمات)، ويُحاكم الحضور مقابل
   المعلن: لا صفر/شبه صفر (>=0.04 و>=3 فريمات حاضرة و>=45% من
   المتوقع إن أُعلن)، وتغطية الفترات المعلنة >=0.55 إن أُعطيت.
   بلا إعلان يبقى الحكم الأصلي: حضور <0.5 فشل. وإعلان المتفرق
   لا يعفي من تسرّب/علق الكابشن.

واجهة الدمج (API):
  measure_quality_improved(path, expect_caption=True, expect_zoom=None,
      caption_band=None, intent=None, dark_horror=None,
      caption_mode=None, expected_caption_present_ratio=None,
      caption_intervals=None) -> تقرير Q كامل مصحح
      (يشغّل الأصل ثم يصحح؛ intent قاموس اختياري بمفاتيح:
       dark_horror, caption_mode/declared_sparse,
       expected_caption_present_ratio, caption_intervals, caption_band)
  correct_report(report, rgb_frames=None, gray_frames=None, fps=None,
      intent=None, **نفس خيارات القصد) -> نسخة مصححة من تقرير جاهز
  analyze_dark(rgb_frames=|gray_frames=, vertical=True) -> قياسات+حكم
  detect_permanent_caption_leak(gray_frames, vertical=True, fps=None)
  caption_presence_metrics(gray_frames, vertical=True, fps=None)
التقرير المصحح يضيف improvements{before,after,dark_analysis,
permanent_caption_leak,caption_presence,intent_declared} ويعيد حساب
passed/failed/overall_pass. بنية كل بوابة كما الأصل حرفيًا.

تشغيل: python3 تحسين-جودة.py فيديو.mp4 [--dark-horror]
       [--caption-mode sparse] [--expected-caption-ratio 0.3]
       [--caption-band 0.7,0.9] [--no-caption] [--json تقرير.json]
لا اعتماد إلا numpy (+الأصل عند قياس ملف). الدوال على المصفوفات نقية.
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
QUALITY_PATH = os.path.join(HERE, "..", "دمج-موحد", "ب", "جودة-Q1-Q7.py")

__all__ = ["analyze_dark", "detect_permanent_caption_leak",
           "caption_presence_metrics", "correct_q1_q2", "correct_q7",
           "correct_report", "measure_quality_improved", "summary_text"]

# --- عتبات معلنة: داكن حيّ مقابل سواد حقيقي/جرافيك ميت ---
DARK_MEAN_MAX = 50.0          # وسيط إضاءة تحته = عينة داكنة
BLACK_PIXEL = 16              # كما الروبريك الأصل
TRUE_BLACK_PIXEL = 10
TRUE_BLACK_RATIO = 0.985      # فريم سواد حقيقي: شبه كله <10...
TRUE_BLACK_STD = 3.0          # ...وبلا تباين...
TRUE_BLACK_P99 = 20           # ...وبلا أي إبراز
TRUE_BLACK_GATE_MAX = 0.35    # نفس سقف الأصل لكن على السواد الحقيقي
EDGE_GRAD_ORIG = 25.0         # تدرج الأصل (يفوّت حواف الداكن)
EDGE_GRAD_DARK = 10.0         # تدرج تكيفي للداكن
STRONG_P99, STRONG_RANGE, STRONG_STD, STRONG_EDGE = 70, 35, 5.0, 0.004
MOD_P99, MOD_RANGE, MOD_STD, MOD_EDGE = 45, 25, 3.5, 0.002
SCENE_MOTION_MIN = 0.0004     # حركة مشهد (خارج الكابشن) = حياة
SCENE_EDGE_CHANGE_MIN = 0.0008
SCENE_LUMA_STD_MIN = 0.4
EDGE_DARK_MIN, EDGE_DARK_MAX = 0.004, 0.35
EDGE_CHANGE_DARK_MIN = 0.0005

# --- عتبات معلنة: تسرّب دائم / كابشن عالق / متفرق ---
CAPTION_ZONE_VERTICAL = (0.62, 0.90)
CAPTION_ZONE_HORIZONTAL = (0.72, 0.94)
BOTTOM_MARGIN = (0.95, 1.0)
TEXT_BRIGHT, TEXT_DARK = 180, 100
TEXT_STROKE_REACH = 5  # أصل Q6/Q7 كان 3: يفوّت كابشن عريضًا بمقياس العينة
SPILL_RATIO_MIN = 0.008       # كما إصلاح Q6/Q7
SPILL_BRIGHT_MAX = 0.40
LEAK_PRESENT_MIN = 0.80       # حضور ضربات النص في الهامش
LEAK_DICE_MIN = 0.80          # ثبات قناع النص بين فريمات متباعدة
LEAK_STABLE_MIN = 0.60        # بكسلات نص ثابتة / اتحادها
SCENE_DIFF_MIN = 1.0          # تغيّر مشهد حقيقي (متوسط فرق مطلق)
STUCK_PRESENT_MIN = 0.90
STUCK_DICE_MIN = 0.90
STUCK_STABLE_MIN = 0.75
STUCK_MIN_SECONDS = 8.0
CAPTION_EDGE_MIN = 0.004      # كما الأصل لحضور الكابشن
CAPTION_SCORE_MIN = 6.0
SPARSE_PRESENT_FLOOR = 0.04
SPARSE_MIN_FRAMES = 3
SPARSE_EXPECTED_FRACTION = 0.45
SPARSE_INTERVAL_COVERAGE_MIN = 0.55


# ---------------------------------------------------------------- أدوات
def _recompute(gate):
    acc = gate["acceptance"]
    passed = sum(1 for a in acc if a["pass"])
    gate["pass"] = passed == len(acc) if acc else False
    gate["score"] = round(10 * passed / len(acc), 2) if acc else 0
    return gate


def _check(metric, value, threshold, passed):
    return {"metric": metric, "value": value, "threshold": threshold,
            "pass": bool(passed)}


def _replace(gate, old_metrics, new_check):
    """يستبدل بندًا/بنودًا ببند مصحح في موضع أولها؛ يرجع البنود الأصلية."""
    acc, out, done, replaced = gate["acceptance"], [], False, []
    for a in acc:
        if a["metric"] in old_metrics:
            replaced.append(a)
            if not done:
                out.append(new_check)
                done = True
        else:
            out.append(a)
    if not done:
        out.append(new_check)
    gate["acceptance"] = out
    return replaced


def _as_gray(rgb_frames=None, gray_frames=None):
    if gray_frames is not None:
        g = np.asarray(gray_frames)
    elif rgb_frames is not None:
        g = np.asarray(rgb_frames).mean(axis=3)
    else:
        raise ValueError("لا فريمات: مرّر rgb_frames أو gray_frames")
    if g.ndim != 3 or len(g) == 0:
        raise ValueError("فريمات غير صالحة: المتوقع N×H×W")
    return g.astype(np.float32)


def _edge_map(g, grad):
    gx = np.abs(np.diff(g, axis=1)) > grad
    return gx


def _edge_density(g, grad):
    if min(g.shape) < 2:
        return 0.0
    gx = (np.abs(np.diff(g, axis=1)) > grad).mean()
    gy = (np.abs(np.diff(g, axis=0)) > grad).mean()
    return float(max(gx, gy))


def _band(x, lo, hi, peak_lo, peak_hi):
    if peak_lo <= x <= peak_hi:
        return 10.0
    if x < peak_lo:
        return 0.0 if x <= lo else 10.0 * (x - lo) / (peak_lo - lo)
    return 0.0 if x >= hi else 10.0 * (hi - x) / (hi - peak_hi)


def _sample_idx(n, cap=24):
    if n <= cap:
        return list(range(n))
    return sorted(set(int(round(i * (n - 1) / (cap - 1))) for i in range(cap)))


# ------------------------------------------------- 1) داكن حيّ أم ميت؟
def analyze_dark(rgb_frames=None, gray_frames=None, vertical=True):
    """قياسات الداكن وحكمه من الفريمات نفسها. لا يعرف القصد المعلن."""
    gray = _as_gray(rgb_frames, gray_frames)
    rgb = np.asarray(rgb_frames) if rgb_frames is not None else None
    n, h, _w = gray.shape
    zone_top = (CAPTION_ZONE_VERTICAL if vertical
                else CAPTION_ZONE_HORIZONTAL)[0]
    scene = gray[:, :max(2, int(h * zone_top))]  # المشهد فوق الكابشن

    means, stds, p5s, p95s, p99s = [], [], [], [], []
    black_pix, true_black, highlight60 = [], [], []
    edge25, edge10, sats, lap_vars, grad_p99 = [], [], [], [], []
    for i in _sample_idx(n, 48):
        g = gray[i]
        means.append(float(g.mean())); stds.append(float(g.std()))
        p5, p95, p99 = (float(np.percentile(g, q)) for q in (5, 95, 99))
        p5s.append(p5); p95s.append(p95); p99s.append(p99)
        bp = float((g < BLACK_PIXEL).mean()); black_pix.append(bp)
        true_black.append(float((g < TRUE_BLACK_PIXEL).mean()) >= TRUE_BLACK_RATIO
                          and stds[-1] < TRUE_BLACK_STD and p99 < TRUE_BLACK_P99)
        highlight60.append(float((g > 60).mean()))
        edge25.append(_edge_density(g, EDGE_GRAD_ORIG))
        edge10.append(_edge_density(g, EDGE_GRAD_DARK))
        if rgb is not None:
            f = rgb[i].astype(np.float32)
            sats.append(float((f.max(axis=2) - f.min(axis=2)).mean()))
        if min(g.shape) > 2:
            lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1]
                   + g[1:-1, :-2] + g[1:-1, 2:])
            lap_vars.append(float(lap.var()))
            grad_p99.append(float(np.percentile(
                np.abs(np.diff(g, axis=1)), 99)))
    med = lambda xs: float(np.median(xs)) if xs else 0.0

    # زمنيًا: حركة وتغيّر حواف، للمشهد وحده وللكل (الكابشن وحده لا
    # يثبت حياة المشهد، لكنه ينفي «ميت تمامًا»)
    def temporal(frames):
        if len(frames) < 2:
            return 0.0, 0.0, 0.0, {"mean": 0.0, "p75": 0.0,
                                    "active_share": 0.0, "pairs": 0}
        diffs = [float(np.abs(frames[i] - frames[i - 1]).mean() / 255)
                 for i in range(1, len(frames))]
        maps = [_edge_map(frames[i], EDGE_GRAD_DARK)
                for i in _sample_idx(len(frames), 24)]
        changes = np.array([float(np.abs(maps[i].astype(float)
                                         - maps[i - 1].astype(float)).mean())
                            for i in range(1, len(maps))])
        luma_std = float(np.std([f.mean() for f in frames]))
        # توزيع تغيّر الحواف للبرهان: الوسيط هو الحكم (متوسط يقفز
        # بظهور كابشن/قطع واحد فيخفي مشهدًا ميتًا)، والتوزيع يبيّن
        # إن كان التغيّر مستمرًا أم قفزات معزولة.
        dist = {"mean": round(float(changes.mean()), 5),
                "p75": round(float(np.percentile(changes, 75)), 5),
                "active_share": round(float(
                    (changes >= EDGE_CHANGE_DARK_MIN).mean()), 3),
                "pairs": int(len(changes))}
        return med(diffs), med(list(changes)), luma_std, dist

    s_motion, s_edge_ch, s_luma_std, s_edge_dist = temporal(scene)
    f_motion, f_edge_ch, f_luma_std, f_edge_dist = temporal(gray)
    # تغيّر الحواف بالتدرج الأصلي أيضًا (للمقارنة قبل/بعد)
    maps25 = [_edge_map(gray[i], EDGE_GRAD_ORIG) for i in _sample_idx(n, 24)]
    edge_ch25 = med([float(np.abs(maps25[i].astype(float)
                                   - maps25[i - 1].astype(float)).mean())
                     for i in range(1, len(maps25))]) if len(maps25) > 1 else 0.0

    m = {
        "frames": n,
        "median_mean_luma": round(med(means), 2),
        "median_contrast_std": round(med(stds), 2),
        "median_range_p5_p95": round(med(p95s) - med(p5s), 2),
        "median_p99_luma": round(med(p99s), 2),
        "median_black_pixel_ratio": round(med(black_pix), 4),
        "black_frame_ratio": round(float(np.mean(
            [b > 0.92 for b in black_pix])), 4),
        "true_black_frame_ratio": round(float(np.mean(true_black)), 4),
        "median_highlight60_ratio": round(med(highlight60), 4),
        "edge_density_grad25": round(med(edge25), 4),
        "edge_density_adaptive": round(med(edge10), 4),
        "edge_map_change_grad25": round(edge_ch25, 4),
        "edge_map_change_adaptive": round(f_edge_ch, 5),
        "saturation_median": round(med(sats), 2) if sats else None,
        "sharpness_lap_var_median": round(med(lap_vars), 2),
        "grad_p99_median": round(med(grad_p99), 2),
        "scene_motion_median": round(s_motion, 5),
        "scene_edge_change_adaptive": round(s_edge_ch, 5),
        "scene_edge_change_dist": s_edge_dist,
        "full_edge_change_dist": f_edge_dist,
        "scene_luma_temporal_std": round(s_luma_std, 3),
        "full_motion_median": round(f_motion, 5),
        "full_luma_temporal_std": round(f_luma_std, 3),
    }
    m["is_dark"] = bool(m["median_mean_luma"] <= DARK_MEAN_MAX
                        or m["black_frame_ratio"] >= 0.35
                        or m["median_black_pixel_ratio"] >= 0.6)
    m["is_true_black"] = bool(m["true_black_frame_ratio"] > TRUE_BLACK_GATE_MAX)
    # شبه صفر لا صفر حرفي: ضجيج الترميز يحرّك جرافيك ميتًا بمقدار تافه
    m["is_dead"] = bool(f_motion < 5e-5 and f_edge_ch < 2e-4
                        and f_luma_std < 0.05)
    scene_alive = (s_motion >= SCENE_MOTION_MIN
                   or s_edge_ch >= SCENE_EDGE_CHANGE_MIN
                   or s_luma_std >= SCENE_LUMA_STD_MIN)
    full_alive = (f_motion >= SCENE_MOTION_MIN
                  or f_edge_ch >= SCENE_EDGE_CHANGE_MIN
                  or f_luma_std >= SCENE_LUMA_STD_MIN)
    m["scene_alive"] = bool(scene_alive)
    structure_strong = (m["median_p99_luma"] >= STRONG_P99
                        or m["median_range_p5_p95"] >= STRONG_RANGE)
    structure_mod = (m["median_p99_luma"] >= MOD_P99
                     or m["median_range_p5_p95"] >= MOD_RANGE)
    m["alive_strong"] = bool(
        not m["is_true_black"] and not m["is_dead"] and scene_alive
        and structure_strong and m["median_contrast_std"] >= STRONG_STD
        and m["edge_density_adaptive"] >= STRONG_EDGE)
    m["alive_moderate"] = bool(
        not m["is_true_black"] and not m["is_dead"] and full_alive
        and structure_mod and m["median_contrast_std"] >= MOD_STD
        and m["edge_density_adaptive"] >= MOD_EDGE)
    if m["is_true_black"]:
        verdict = "true_black"
    elif m["is_dead"]:
        verdict = "dead_graphic"
    elif m["is_dark"] and m["alive_strong"]:
        verdict = "dark_alive_strong"
    elif m["is_dark"] and m["alive_moderate"]:
        verdict = "dark_alive_moderate"
    elif m["is_dark"]:
        verdict = "dark_not_proven_alive"
    else:
        verdict = "not_dark"
    m["verdict"] = verdict
    return m


def correct_q1_q2(gates, rgb_frames=None, gray_frames=None,
                  vertical=True, dark_horror=None):
    """يرجع (بوابات مصححة جديدة، تحليل الداكن). لا يمسّ المدخل."""
    gates = copy.deepcopy(gates)
    dark = analyze_dark(rgb_frames, gray_frames, vertical=vertical)
    rescue = bool(dark["is_dark"] and (dark["alive_strong"]
                  or (dark_horror and dark["alive_moderate"])))
    for gate in gates:
        if gate["id"] not in ("Q1", "Q2"):
            continue
        gate.setdefault("measured", {})["dark_analysis"] = dark
        gate.setdefault("proof", {})["dark_rescue"] = {
            "applied": rescue, "declared_dark_horror": bool(dark_horror),
            "verdict": dark["verdict"]}
        if not rescue:
            continue
        orig = []
        if gate["id"] == "Q1":
            orig += _replace(gate, {"black_frame_ratio"}, _check(
                "true_black_frame_ratio", dark["true_black_frame_ratio"],
                f"<={TRUE_BLACK_GATE_MAX} (سواد حقيقي؛ أسود ظاهري "
                f"{dark['black_frame_ratio']} رعب داكن حيّ لا يُعاقب)",
                dark["true_black_frame_ratio"] <= TRUE_BLACK_GATE_MAX))
            sharp_ok = (dark["sharpness_lap_var_median"] >= 80
                        or (dark["edge_density_adaptive"] >= STRONG_EDGE
                            and dark["grad_p99_median"] >= 25)
                        or (dark["edge_density_adaptive"] >= MOD_EDGE
                            and dark["sharpness_lap_var_median"] >= 5))
            orig += _replace(gate, {"sharpness_lap_var_median"}, _check(
                "sharpness_dark_adjusted", dark["sharpness_lap_var_median"],
                ">=80 أو بنية داكنة: حواف تكيفية>=0.004 وتدرج p99>=25، "
                "أو حواف>=0.002 ولابلاسيان>=5 "
                f"(حواف={dark['edge_density_adaptive']}، "
                f"p99={dark['grad_p99_median']})", sharp_ok))
        else:  # Q2
            sat = dark["saturation_median"]
            if sat is not None:
                orig += _replace(gate, {"saturation_median"}, _check(
                    "saturation_dark_adjusted", sat,
                    "حيوية داكنة مثبتة بالبنية/الحركة (أحادي رعب مشروع؛ "
                    "الرمادي الميت/السواد لا يُنقذ أصلًا)", True))
            orig += _replace(gate, {"edge_density"}, _check(
                "edge_density_adaptive", dark["edge_density_adaptive"],
                f"{EDGE_DARK_MIN}..{EDGE_DARK_MAX} بتدرج>{EDGE_GRAD_DARK:g} "
                f"(الأصل >25: {dark['edge_density_grad25']})",
                EDGE_DARK_MIN <= dark["edge_density_adaptive"] <= EDGE_DARK_MAX))
            # تغيّر الحواف يُقاس على المشهد فوق منطقة الكابشن لا
            # الإطار كله: ظهور/اختفاء كابشن متفرق يرفع متوسط الإطار
            # الكامل (قيس 0.004 على نهائي تدريب مشهده ثابت) فيخفي
            # جرافيك ميتًا. العتبة نفسها 0.0005 وسيطًا؛ قيمة الإطار
            # الكامل معلومة في النص فقط.
            orig += _replace(gate, {"edge_map_change"}, _check(
                "edge_map_change_scene_adaptive",
                dark["scene_edge_change_adaptive"],
                f">={EDGE_CHANGE_DARK_MIN} وسيط تغيّر حواف المشهد فوق "
                f"الكابشن بتدرج تكيفي (إطار كامل="
                f"{dark['edge_map_change_adaptive']}، توزيع مشهد="
                f"{dark['scene_edge_change_dist']}، الأصل متوسط="
                f"{dark['edge_map_change_grad25']})",
                dark["scene_edge_change_adaptive"]
                >= EDGE_CHANGE_DARK_MIN))
            contrast_ok = (dark["median_contrast_std"] >= MOD_STD
                           and (dark["median_range_p5_p95"] >= 15
                                or dark["median_p99_luma"] >= MOD_P99))
            orig += _replace(gate, {"contrast_std_median"}, _check(
                "contrast_std_dark_adjusted", dark["median_contrast_std"],
                f">={MOD_STD} مع نطاق p5..p95>=15 أو "
                f"p99>={MOD_P99} (نطاق={dark['median_range_p5_p95']}، "
                f"p99={dark['median_p99_luma']})", contrast_ok))
        gate["proof"]["original_acceptance_replaced"] = orig
        _recompute(gate)
    return gates, dark


# --------------------------------------- 2) تسرّب دائم / كابشن عالق
def _thin_text_mask(band):
    """بكسلات ضربات نص رفيعة ساطعة: >180 وداكن <100 ضمن 5px يمينًا
    ويسارًا (نفس تعريف إصلاح Q6/Q7). منطقة ساطعة واسعة داخلها لا يُعدّ."""
    band = np.asarray(band)
    if band.size == 0:
        return np.zeros(band.shape, dtype=bool)
    bright, dark = band > TEXT_BRIGHT, band < TEXT_DARK
    if not bright.any():
        return np.zeros(band.shape, dtype=bool)
    dark_l, dark_r = np.zeros_like(dark), np.zeros_like(dark)
    for d in range(1, TEXT_STROKE_REACH + 1):
        dark_l[:, d:] |= dark[:, :-d]
        dark_r[:, :-d] |= dark[:, d:]
    return bright & dark_l & dark_r


def _mask_stability(masks):
    """(وسيط Dice بين أزواج متباعدة، بكسلات ثابتة>=90%/الاتحاد)."""
    present = [m for m in masks if m.any()]
    if len(present) < 2:
        return 0.0, 0.0
    idx = _sample_idx(len(present), 9)
    dices = []
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            ma, mb = present[idx[a]], present[idx[b]]
            denom = ma.sum() + mb.sum()
            dices.append(2.0 * (ma & mb).sum() / denom if denom else 0.0)
    stack = np.stack(masks)
    union = stack.any(axis=0).sum()
    stable = (stack.mean(axis=0) >= 0.9).sum()
    return (round(float(np.median(dices)), 3) if dices else 0.0,
            round(float(stable / union), 3) if union else 0.0)


def _region_diff(frames):
    """وسيط متوسط الفرق المطلق بين فريمات متباعدة (تغيّر مشهد)."""
    if len(frames) < 2:
        return 0.0
    idx = _sample_idx(len(frames), 9)
    diffs = [float(np.abs(frames[idx[i]].astype(float)
                           - frames[idx[i - 1]].astype(float)).mean())
             for i in range(1, len(idx))]
    return round(float(np.median(diffs)), 3) if diffs else 0.0


def detect_permanent_caption_leak(gray_frames, vertical=True, fps=None,
                                  declared_static_caption=False):
    """كشف تسرّب دائم بلا نطاق معلن + كابشن عالق داخل منطقته.

    الحكم بالثبات: قناع نص الهامش ثابت بينما المشهد يتغير. محتوى
    مشهدي في الهامش يتحرك مع المشهد فلا يثبت قناعه؛ ومشهد كله ثابت
    غامض (بطاقة) فيُعلَّم suspect بلا إفشال."""
    gray = _as_gray(gray_frames=gray_frames)
    n, h, _w = gray.shape
    za, zb = (CAPTION_ZONE_VERTICAL if vertical else CAPTION_ZONE_HORIZONTAL)
    zone = gray[:, int(h * za):int(h * zb)]
    bottom = gray[:, int(h * BOTTOM_MARGIN[0]):]
    above_zone = gray[:, :max(2, int(h * za))]
    outside_margin = gray[:, :int(h * BOTTOM_MARGIN[0])]

    b_masks = [_thin_text_mask(bottom[i]) for i in range(n)]
    b_ratios = [float(m.mean()) for m in b_masks]
    b_bright = [float((bottom[i] > TEXT_BRIGHT).mean()) for i in range(n)]
    b_present = float(np.mean([r > SPILL_RATIO_MIN for r in b_ratios]))
    b_dice, b_stable = _mask_stability(b_masks)
    scene_diff = _region_diff(outside_margin)
    zone_diff = _region_diff(zone)
    spill_bright = [b for b, r in zip(b_bright, b_ratios)
                    if r > SPILL_RATIO_MIN]
    text_like = bool(b_present >= LEAK_PRESENT_MIN
                     and float(np.median(b_ratios)) > SPILL_RATIO_MIN
                     and (not spill_bright
                          or float(np.median(spill_bright)) <= SPILL_BRIGHT_MAX)
                     and b_dice >= LEAK_DICE_MIN
                     and b_stable >= LEAK_STABLE_MIN)
    scene_changes = scene_diff >= SCENE_DIFF_MIN or zone_diff >= SCENE_DIFF_MIN
    margin_leak = bool(text_like and scene_changes)
    suspect = bool(text_like and not scene_changes)

    z_masks = [_thin_text_mask(zone[i]) for i in range(n)]
    z_ratios = [float(m.mean()) for m in z_masks]
    z_present = float(np.mean([r > SPILL_RATIO_MIN for r in z_ratios]))
    z_dice, z_stable = _mask_stability(z_masks)
    above_diff = _region_diff(above_zone)
    duration = (n / fps) if fps else None
    long_enough = (duration >= STUCK_MIN_SECONDS) if duration is not None \
        else (n >= 24)
    stuck = bool(not declared_static_caption and long_enough
                 and z_present >= STUCK_PRESENT_MIN
                 and float(np.median(z_ratios)) > SPILL_RATIO_MIN
                 and z_dice >= STUCK_DICE_MIN
                 and z_stable >= STUCK_STABLE_MIN
                 and above_diff >= SCENE_DIFF_MIN)
    return {
        "margin_text_present_ratio": round(b_present, 3),
        "margin_text_ratio_median": round(float(np.median(b_ratios)), 4),
        "margin_text_dice_median": b_dice,
        "margin_text_stable_ratio": b_stable,
        "margin_bright_median": round(float(np.median(b_bright)), 4),
        "scene_diff_outside_margin": scene_diff,
        "caption_zone_diff": zone_diff,
        "permanent_margin_leak": margin_leak,
        "suspect_static_margin_text": suspect,
        "zone_text_present_ratio": round(z_present, 3),
        "zone_text_dice_median": z_dice,
        "zone_text_stable_ratio": z_stable,
        "scene_diff_above_zone": above_diff,
        "stuck_caption_in_zone": stuck,
        "leak": bool(margin_leak or stuck),
        "frames": n, "duration_s": round(duration, 2) if duration else None,
    }


# ------------------------------------------------- 3) كابشن متفرق معلن
def caption_presence_metrics(gray_frames, vertical=True, fps=None,
                             caption_intervals=None):
    """حضور الكابشن وجودته على فريمات حضوره فقط + تغطية فترات معلنة."""
    gray = _as_gray(gray_frames=gray_frames)
    n, h, _w = gray.shape
    za, zb = (CAPTION_ZONE_VERTICAL if vertical else CAPTION_ZONE_HORIZONTAL)
    zone = gray[:, int(h * za):int(h * zb)]
    edges = [_edge_density(zone[i], 25.0) for i in range(n)]
    brights = [float((zone[i] > TEXT_BRIGHT).mean()) for i in range(n)]
    present = [e > CAPTION_EDGE_MIN for e in edges]
    p_edges = [e for e, p in zip(edges, present) if p]
    p_brights = [b for b, p in zip(brights, present) if p]
    med = lambda xs: float(np.median(xs)) if xs else 0.0
    score_present = round(max(0.0, min(10.0,
        0.7 * _band(med(p_edges), 0.0, 0.35, 0.008, 0.12)
        + 0.3 * _band(med(p_brights), 0.0, 0.6, 0.002, 0.25))), 2)
    out = {
        "frames": n,
        "present_ratio": round(float(np.mean(present)), 3),
        "present_frames": int(sum(present)),
        "median_edge_all": round(med(edges), 4),
        "median_edge_present_only": round(med(p_edges), 4),
        "median_bright_present_only": round(med(p_brights), 4),
        "caption_score_present_only": score_present,
    }
    if caption_intervals and fps:
        inside = [any(float(s) <= i / fps <= float(e)
                      for s, e in caption_intervals) for i in range(n)]
        n_in = sum(inside)
        out["declared_intervals"] = [[float(s), float(e)]
                                     for s, e in caption_intervals]
        out["interval_frames"] = int(n_in)
        out["interval_coverage"] = round(
            float(np.mean([p for p, ins in zip(present, inside) if ins])), 3) \
            if n_in else 0.0
        out["present_outside_intervals_ratio"] = round(
            float(np.mean([p for p, ins in zip(present, inside) if not ins])), 3) \
            if n - n_in else 0.0
    return out


def correct_q7(gate, gray_frames, vertical=True, fps=None,
               caption_mode=None, declared_sparse=False,
               expected_caption_present_ratio=None, caption_intervals=None,
               declared_static_caption=False, expect_caption=True):
    """يرجع (بوابة Q7 مصححة جديدة، كشف التسرّب، قياسات الحضور).
    لا يمسّ المدخل. بلا إعلان متفرق يبقى حكم الأصل + بند التسرّب الدائم."""
    gate = copy.deepcopy(gate)
    if not expect_caption:
        return gate, None, None
    leak = detect_permanent_caption_leak(
        gray_frames, vertical=vertical, fps=fps,
        declared_static_caption=declared_static_caption)
    presence = caption_presence_metrics(
        gray_frames, vertical=vertical, fps=fps,
        caption_intervals=caption_intervals)
    sparse = bool(declared_sparse or caption_mode in
                  ("sparse", "declared_sparse", "متفرق"))
    gate.setdefault("measured", {}).update({
        "permanent_caption_leak": leak,
        "caption_presence": presence,
        "caption_mode_declared": "sparse" if sparse else (caption_mode or "normal"),
    })
    gate.setdefault("proof", {})["original_acceptance"] = \
        copy.deepcopy(gate["acceptance"])

    if sparse:
        orig = []
        orig += _replace(gate, {"caption_score"}, _check(
            "caption_score_present_only",
            presence["caption_score_present_only"],
            f">={CAPTION_SCORE_MIN} على فريمات الحضور فقط "
            f"(حافة وسيط حاضرة={presence['median_edge_present_only']})",
            presence["caption_score_present_only"] >= CAPTION_SCORE_MIN))
        floor = SPARSE_PRESENT_FLOOR
        if expected_caption_present_ratio is not None:
            floor = max(floor, float(expected_caption_present_ratio)
                        * SPARSE_EXPECTED_FRACTION)
        present_ok = (presence["present_ratio"] >= floor
                      and presence["present_frames"] >= SPARSE_MIN_FRAMES)
        note = f"متفرق معلن: حضور >={floor:.3f} و>={SPARSE_MIN_FRAMES} فريمات"
        if expected_caption_present_ratio is not None:
            note += f" (متوقع معلن {expected_caption_present_ratio})"
        if "interval_coverage" in presence:
            cov_ok = (presence["interval_frames"] < SPARSE_MIN_FRAMES
                      or presence["interval_coverage"]
                      >= SPARSE_INTERVAL_COVERAGE_MIN)
            present_ok = present_ok and cov_ok
            note += (f" وتغطية فترات معلنة >={SPARSE_INTERVAL_COVERAGE_MIN} "
                     f"(مقاسة {presence['interval_coverage']})")
        orig += _replace(gate, {"caption_present_ratio"}, _check(
            "caption_present_ratio_declared_sparse",
            presence["present_ratio"], note, present_ok))
        gate["proof"]["original_acceptance_replaced"] = orig
    # بند التسرّب الدائم يضاف دائمًا (حتى مع إعلان المتفرق/النطاق)
    gate["acceptance"].append(_check(
        "permanent_caption_leak", leak["leak"],
        "false (نص هامش ثابت القناع والمشهد يتغير، أو كابشن عالق "
        f"بالمنطقة؛ هامش: حضور={leak['margin_text_present_ratio']} "
        f"Dice={leak['margin_text_dice_median']} "
        f"ثبات={leak['margin_text_stable_ratio']} "
        f"تغيّر مشهد={leak['scene_diff_outside_margin']}"
        + ("؛ suspect ثابت غامض لا يُفشِل"
           if leak["suspect_static_margin_text"] else "") + ")",
        not leak["leak"]))
    _recompute(gate)
    return gate, leak, presence


# ------------------------------------------------------------- اللفّ
def _intent(opts, intent):
    merged = dict(intent or {})
    for k, v in opts.items():
        if v is not None:
            merged[k] = v
    return merged


def correct_report(report, rgb_frames=None, gray_frames=None, fps=None,
                   intent=None, dark_horror=None, caption_mode=None,
                   declared_sparse=False,
                   expected_caption_present_ratio=None,
                   caption_intervals=None, declared_static_caption=False,
                   expect_caption=True, vertical=None):
    """نسخة مصححة من تقرير Q جاهز. المدخل لا يُمسّ."""
    it = _intent({
        "dark_horror": dark_horror, "caption_mode": caption_mode,
        "declared_sparse": declared_sparse or None,
        "expected_caption_present_ratio": expected_caption_present_ratio,
        "caption_intervals": caption_intervals,
        "declared_static_caption": declared_static_caption or None,
    }, intent)
    rep = copy.deepcopy(report)
    if vertical is None:
        vertical = rep.get("height", 1) >= rep.get("width", 0)
    if gray_frames is None and rgb_frames is not None:
        gray_frames = np.asarray(rgb_frames).mean(axis=3)
    before = {g["id"]: {"pass": g["pass"], "score": g["score"]}
              for g in rep["gates"]}
    gates, dark = correct_q1_q2(
        rep["gates"], rgb_frames=rgb_frames, gray_frames=gray_frames,
        vertical=vertical, dark_horror=it.get("dark_horror"))
    leak = presence = None
    for i, g in enumerate(gates):
        if g["id"] == "Q7":
            gates[i], leak, presence = correct_q7(
                g, gray_frames, vertical=vertical, fps=fps,
                caption_mode=it.get("caption_mode"),
                declared_sparse=bool(it.get("declared_sparse")),
                expected_caption_present_ratio=it.get(
                    "expected_caption_present_ratio"),
                caption_intervals=it.get("caption_intervals"),
                declared_static_caption=bool(
                    it.get("declared_static_caption")),
                expect_caption=expect_caption)
    rep["gates"] = gates
    rep["passed"] = [g["id"] for g in gates if g["pass"]]
    rep["failed"] = [g["id"] for g in gates if not g["pass"]]
    rep["overall_pass"] = all(g["pass"] for g in gates)
    rep["improvements"] = {
        "before": before,
        "after": {g["id"]: {"pass": g["pass"], "score": g["score"]}
                  for g in gates},
        "dark_analysis": dark,
        "permanent_caption_leak": leak,
        "caption_presence": presence,
        "intent_declared": {k: v for k, v in it.items() if v is not None},
        "module": "تحسين-جودة.py (لفّ، الأصل لم يُعدَّل)",
    }
    return rep


def _load_quality(path=None):
    p = os.path.normpath(path or QUALITY_PATH)
    spec = importlib.util.spec_from_file_location("جودة_Q_أصل_للف", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def measure_quality_improved(path, expect_caption=True, expect_zoom=None,
                             caption_band=None, intent=None,
                             quality_module_path=None, **opts):
    """يشغّل جودة-Q1-Q7 الأصلية على ملف ثم يصحح Q1/Q2/Q7.
    opts/intent: dark_horror, caption_mode, declared_sparse,
    expected_caption_present_ratio, caption_intervals,
    declared_static_caption."""
    it = _intent(opts, intent)
    if caption_band is None:
        caption_band = it.get("caption_band")
    quality = _load_quality(quality_module_path)
    report = quality.measure_quality(
        path, expect_caption=expect_caption, expect_zoom=expect_zoom,
        caption_band=tuple(caption_band) if caption_band else None)
    rgb, fps = quality.extract_rgb(path, report["duration"])
    return correct_report(
        report, rgb_frames=rgb, fps=fps, intent=it,
        expect_caption=expect_caption)


def summary_text(rep):
    imp = rep.get("improvements", {})
    lines = [f"جودة Q1-Q7 محسّنة: {rep['file']} — "
             f"{'ناجح كليًا' if rep['overall_pass'] else 'فشل: ' + ','.join(rep['failed'])}"]
    for g in rep["gates"]:
        b = imp.get("before", {}).get(g["id"], {})
        delta = (f" (قبل: {'✓' if b.get('pass') else '✗'} {b.get('score')})"
                 if b and (b.get("pass") != g["pass"]
                           or b.get("score") != g["score"]) else "")
        lines.append(f"  {g['id']} {g['name']}: "
                     f"{'✓' if g['pass'] else '✗'} {g['score']}/10{delta}")
        for a in g["acceptance"]:
            if not a["pass"]:
                lines.append(f"      ✗ {a['metric']}={a['value']} "
                             f"(القبول {a['threshold']})")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Q1-Q7 مع تحسين الداكن/التسرّب الدائم/المتفرق")
    ap.add_argument("video")
    ap.add_argument("--json")
    ap.add_argument("--no-caption", action="store_true")
    ap.add_argument("--expect-zoom", action="store_true")
    ap.add_argument("--caption-band", help="top,bottom كسور ارتفاع معلنة")
    ap.add_argument("--dark-horror", action="store_true",
                    help="إعلان قصد: رعب داكن مشروع")
    ap.add_argument("--caption-mode", choices=["normal", "sparse"])
    ap.add_argument("--expected-caption-ratio", type=float)
    a = ap.parse_args()
    try:
        band = (tuple(float(x) for x in a.caption_band.split(","))
                if a.caption_band else None)
        rep = measure_quality_improved(
            a.video, expect_caption=not a.no_caption,
            expect_zoom=True if a.expect_zoom else None,
            caption_band=band, dark_horror=True if a.dark_horror else None,
            caption_mode=a.caption_mode,
            expected_caption_present_ratio=a.expected_caption_ratio)
    except ValueError as e:
        print("خطأ:", e, file=sys.stderr)
        sys.exit(2)
    print(summary_text(rep))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
        print("كُتب:", a.json)
    sys.exit(0 if rep["overall_pass"] else 1)
