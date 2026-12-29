#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
روبريك-موشن-09.py — Prompt 09: روبريك موشن موثق بمراجع مهنية مسماة.

يسد فجوة التدقيق (تدقيق-Q-و01-16، بند 09): الروبريك القائم في
تحسين-مكتبة/ج/senior_motion.py بلا مراجع مهنية مسماة بجانبه.
هذه وحدة معزولة لا تعدّل senior_motion ولا برنامج.py؛ تستورد قياساته
القائمة (easing_audit / validate_camera_move / continuity_check /
RUBRIC) وتربط الدرجة بها قدر الإمكان.

صدق المراجع: الأسماء أدناه مراجع مهنية معروفة معلنة كمعيار مقارنة
من المعرفة العامة بالمجال. لم يُشاهد أو يُحلَّل أي عمل بعينه في هذه
الجولة، ولا يُدَّعى اطلاع حدث؛ كل مرجع مربوط بسمة قابلة للملاحظة
تُقارن بها اللقطة عند المراجعة البشرية، لا بحكم آلي على ذوق المرجع.

الدرجة 1–10 لكل لقطة. تحت 6 = حجب آلي: إعادة، لا شحن (ship_blocked).
معايير بشرية (تكوين/نص/صوت/ستايل) لا تُخترع: غيابها = درجة مؤقتة
من المقاس فقط + حجب شحن لعدم الاكتمال، لا ادعاء سلامة.

أدلة موشن مقاسة (إكمال بند 09): measure_motion_evidence يقيس فعليًا من
مشروع قائم (كليبات/بطاقات/مشاهد/حركات/كي فريمات) و/أو تصدير قائم
(فك ترميز ffmpeg لعينات رمادية): معدل قطع/تغير بصري، سرعات زوم،
توقيت دخول نص/كابشن، مدد انتقالات. تُغذّي score_shot عبر
shot["motion_evidence"] كأدلة رقمية معلنة المصدر لكل مقياس، بخصومات
معلنة العتبات على المعيارين المقاسين فقط (حركة_وكاميرا/استمرارية).
ليست حكمًا بصريًا بشريًا، ولا تملأ أي معيار بشري، ولا ترفع حجب
غياب المعايير البشرية الأربعة، ولا تلغي حجب تحت 6. مدخل أدلة
فاسد/ناقص/غير متسق = ValueError صريح، لا تجاهل ولا رقم مخترع:
المقياس غير القابل للقياس من المصدر المعطى يبقى null معلنًا.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
SENIOR_PATH = os.path.join(STUDIO, "تحسين-مكتبة", "ج", "senior_motion.py")

REFERENCES_DISCLAIMER = (
    "مراجع معلنة كمعيار مقارنة من المعرفة العامة بالمجال؛ "
    "لم يُشاهد أو يُحلَّل عمل بعينه في هذه الجولة ولا يُدَّعى اطلاع.")

# مرجع: (الاسم، النوع، المعيار الذي يرسّخه، سمة قابلة للملاحظة للمقارنة)
PROFESSIONAL_REFERENCES = [
    {"name": "Saul Bass", "type": "مصمم عناوين أفلام",
     "criterion": "نص_وقراءة",
     "compare": "عنوان يقرأ من نظرة واحدة ويخدم القصة لا يزخرفها"},
    {"name": "Kyle Cooper / Prologue (عناوين Se7en)", "type": "مصمم/استوديو عناوين",
     "criterion": "وحدة_ستايل",
     "compare": "هوية بصرية واحدة متماسكة من أول فريم لآخره"},
    {"name": "Imaginary Forces", "type": "استوديو موشن/عناوين",
     "criterion": "تكوين",
     "compare": "تكوين يوجّه العين لعنصر واحد واضح بلا فراغ ميت"},
    {"name": "Elastic / Patrick Clair (عناوين Westworld)", "type": "استوديو/مصمم عناوين",
     "criterion": "حركة_وكاميرا",
     "compare": "حركة بطيئة مدروسة بقمة سرعة واحدة ودافع سردي واضح"},
    {"name": "Buck", "type": "استوديو موشن جرافيك",
     "criterion": "حركة_وكاميرا",
     "compare": "easing غير خطي محسوس: تسارع وتباطؤ مقصودان لا حركة آلية"},
    {"name": "Giant Ant", "type": "استوديو موشن جرافيك",
     "criterion": "استمرارية",
     "compare": "انتقالات تربط المشاهد بحركة متصلة لا قفزات مفاجئة"},
    {"name": "Oddfellows", "type": "استوديو موشن جرافيك",
     "criterion": "استمرارية",
     "compare": "اتجاه حركة وضوء ثابتان عبر القطع بين المشاهد"},
    {"name": "Man vs Machine", "type": "استوديو موشن/هوية",
     "criterion": "صوت_ومزامنة",
     "compare": "ضربات بصرية متزامنة مع الصوت في الوقفات لا فوق الكلام"},
]

SHIP_MIN = 6.0
HUMAN_CRITERIA = ("تكوين", "نص_وقراءة", "صوت_ومزامنة", "وحدة_ستايل")
MEASURED_CRITERIA = ("حركة_وكاميرا", "استمرارية")

# ---- أدلة موشن مقاسة: ثوابت معلنة (تظهر في method كل دليل) ----
EVIDENCE_KIND = "measured_motion_evidence"
EVIDENCE_VERSION = 1
EVIDENCE_DISCLAIMER = (
    "أدلة رقمية مقاسة آليًا من مصدر معلن؛ ليست حكمًا بصريًا بشريًا، "
    "ولا تملأ معيارًا بشريًا، ولا ترفع حجب غياب المعايير البشرية.")
EXPORT_SAMPLE_FPS = 8          # عينات فريم/ثانية من التصدير
EXPORT_SAMPLE_WIDTH = 72       # عرض العينة الرمادية بالبكسل
CUT_DIFF_THRESHOLD = 0.04      # متوسط فرق مطلق معيّر 0..1 بين عينتين
STILL_DIFF_THRESHOLD = 0.001   # دونها العينة «ساكنة» مقاسة
ZOOM_PAIR_GAP_S = 1.0          # فاصل زوجي تقدير زوم التصدير
ZOOM_MATCH_MAX_ERR = 12.0      # متوسط خطأ مطابقة قالب 0..255 لقبول الزوج
EXPORT_MAX_FRAMES = 20000      # فوقها رفض صريح لا قياس ناقص صامت
# عتبات خصم معلنة على المعيارين المقاسين فقط (لا خصم على بشري أبدًا)
EVIDENCE_PENALTY_THRESHOLDS = {
    "zoom_max_peak_pct_s": [(25.0, 2.0), (15.0, 1.0), (10.0, 0.5)],
    "visual_change_p95": [(0.25, 1.0)],
    "still_ratio_min_duration_s": 4.0,
    "still_ratio": [(0.90, 1.0)],
    "cut_rate_per_min": [(40.0, 1.5), (25.0, 0.75)],
    "transition_max_duration_s": [(1.5, 1.0), (1.0, 0.5)],
    "penalty_cap_per_criterion": 3.0,
    "evidence_only_base_cap": 8.0,  # سقف درجة من أدلة بلا حركات/مشاهد معلنة
}
EVIDENCE_METRIC_KEYS = (
    "duration_s", "cuts_count", "cut_rate_per_min", "mean_shot_s",
    "visual_change_mean", "visual_change_median", "visual_change_p95",
    "still_ratio", "zoom_samples", "zoom_mean_abs_pct_s",
    "zoom_max_peak_pct_s", "caption_entries", "caption_first_entry_s",
    "caption_mean_duration_s", "caption_max_chars_per_sec",
    "transition_count", "transition_mean_duration_s",
    "transition_max_duration_s")
_EVIDENCE_NULLABLE = frozenset({
    "mean_shot_s", "visual_change_mean", "visual_change_median",
    "visual_change_p95", "still_ratio", "zoom_mean_abs_pct_s",
    "zoom_max_peak_pct_s", "caption_first_entry_s",
    "caption_mean_duration_s", "caption_max_chars_per_sec",
    "transition_mean_duration_s", "transition_max_duration_s"})


def _load_senior():
    if not os.path.isfile(SENIOR_PATH):
        raise FileNotFoundError(
            f"senior_motion القائم مفقود: {SENIOR_PATH} — لا روبريك بلا قياساته")
    spec = importlib.util.spec_from_file_location("senior_motion_09", SENIOR_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["senior_motion_09"] = mod
    spec.loader.exec_module(mod)
    return mod


sm = _load_senior()
RUBRIC = sm.RUBRIC  # الأوزان والمراسي من القائم، لا نسخة منافسة


def references_for(criterion: str) -> list:
    return [r for r in PROFESSIONAL_REFERENCES if r["criterion"] == criterion]


def rubric_document() -> dict:
    """الروبريك كاملًا: وزن ومراسٍ ومرجع مهني مسمى لكل معيار."""
    out = {}
    for crit, (weight, a10, a6, a3) in RUBRIC.items():
        refs = references_for(crit)
        if not refs:
            raise ValueError(f"معيار بلا مرجع مهني مسمى: {crit}")
        out[crit] = {"weight": weight, "anchor_10": a10, "anchor_6": a6,
                     "anchor_3": a3, "references": refs,
                     "source": "مقاس آليًا" if crit in MEASURED_CRITERIA
                               else "حكم بشري مطلوب"}
    return {"criteria": out, "ship_min": SHIP_MIN, "scale": "1-10",
            "references_disclaimer": REFERENCES_DISCLAIMER,
            "references_total": len(PROFESSIONAL_REFERENCES),
            "measured_evidence": {
                "kind": EVIDENCE_KIND, "version": EVIDENCE_VERSION,
                "metrics": list(EVIDENCE_METRIC_KEYS),
                "penalty_thresholds": EVIDENCE_PENALTY_THRESHOLDS,
                "feeds_criteria": list(MEASURED_CRITERIA),
                "human_criteria_untouched": list(HUMAN_CRITERIA),
                "human_block_unchanged": True,
                "disclaimer": EVIDENCE_DISCLAIMER}}


def _clamp10(v: float) -> float:
    return round(min(10.0, max(1.0, v)), 2)


def _easing_smoothness(easing_name: str) -> float:
    """نعومة منحنى easing من عينات فعلية: قمة سرعة واحدة وبلا قفزة مشتقة.
    يعيد 0..1 (1 = أنعم). linear يعطي سرعة ثابتة (لا قمة) فيُعاقب لاحقًا
    بقاعدة الحظر، لا هنا."""
    fn = sm.EASING[easing_name]
    n = 40
    vals = [fn(i / n) for i in range(n + 1)]
    vel = [(vals[i + 1] - vals[i]) * n for i in range(n)]
    jerk = max(abs(vel[i + 1] - vel[i]) for i in range(n - 1)) if n > 1 else 0.0
    # jerk نموذجي للمنحنيات الناعمة < ~0.6؛ القفزات تقترب من أضعافه
    return max(0.0, 1.0 - jerk / 2.0)


def measured_motion_score(moves: list) -> tuple:
    """درجة حركة_وكاميرا من قياسات قائمة: easing_audit + validate_camera_move
    + نعومة المنحنى. بلا حركات معلنة = 1 (غير مقاس لا يُكافأ)."""
    if not moves:
        return 1.0, ["لا حركات معلنة — حركة غير مقاسة"]
    audit = sm.easing_audit(moves)
    problems = []
    for m in moves:
        problems += sm.validate_camera_move(m)
    score = 10.0
    score -= 4.0 * audit["خطي_بلا_مبرر"]          # linear بلا مبرر: مخالفة صريحة
    score -= 1.5 * len(problems)                   # كل مشكلة كاميرا مقاسة
    smooth = [_easing_smoothness(m["easing"]) for m in moves
              if m.get("easing") in sm.EASING]
    if smooth:
        score -= 2.0 * (1.0 - sum(smooth) / len(smooth))
    notes = ([f"linear بلا مبرر ×{audit['خطي_بلا_مبرر']}"]
             if audit["خطي_بلا_مبرر"] else []) + problems
    return _clamp10(score), notes


def measured_continuity_score(scenes: list) -> tuple:
    """درجة استمرارية من continuity_check القائم. أقل من مشهدين = 1."""
    if not scenes or len(scenes) < 2:
        return 1.0, ["أقل من مشهدين — استمرارية غير مقاسة"]
    res = sm.continuity_check(scenes)
    score = 10.0
    notes = []
    for issue in res["مشاكل"]:
        score -= 3.0 if issue["شدة"] == "عالية" else 1.5
        notes.append(issue["عيب"])
    return _clamp10(score), notes


# ---------- قياس موشن فعلي من مشروع/تصدير قائم ----------
def _strict_num(v, field, *, min_v=None, exclusive_min=False, max_v=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(float(v)):
        raise ValueError(f"أدلة موشن: {field} يجب رقمًا منتهيًا: {v!r}")
    v = float(v)
    if min_v is not None and (v <= min_v if exclusive_min else v < min_v):
        raise ValueError(f"أدلة موشن: {field}={v} خارج الحد الأدنى {min_v}")
    if max_v is not None and v > max_v:
        raise ValueError(f"أدلة موشن: {field}={v} فوق الحد الأقصى {max_v}")
    return v


def _r4(v):
    return None if v is None else round(float(v), 4)


def _easing_peak_factor(name):
    """ذروة مشتقة منحنى easing من عينات فعلية؛ مجهول = None معلن."""
    fn = sm.EASING.get(name)
    if fn is None:
        return None
    n = 100
    return max(abs(fn((i + 1) / n) - fn(i / n)) * n for i in range(n))


def _section(project, key):
    v = project.get(key)
    if v is None:
        return []
    if not isinstance(v, list) or not all(isinstance(x, dict) for x in v):
        raise ValueError(f"مشروع فاسد: {key} يجب قائمة كائنات")
    return v


def measure_project_motion(project: dict) -> dict:
    """قياس من بيانات مشروع قائم كما هي (لا رندر ولا اختراع):
    clips/cards|captions/scenes/moves/keyframes. أي حقل زمني فاسد أو
    ناقص في عنصر معلن = ValueError؛ مقياس بلا مصدر في المشروع = null."""
    if not isinstance(project, dict) or not project:
        raise ValueError("مشروع قياس فاسد: يجب كائنًا غير فارغ")
    clips = _section(project, "clips")
    cards = _section(project, "cards") + _section(project, "captions")
    scenes = _section(project, "scenes")
    moves = _section(project, "moves")
    kfs = _section(project, "keyframes")
    if not (clips or cards or scenes or moves or kfs):
        raise ValueError(
            "مشروع بلا clips/cards/captions/scenes/moves/keyframes — "
            "لا شيء يُقاس، رفض بدل أرقام مخترعة")

    clip_durs, clip_spans, transitions = [], [], []
    for i, c in enumerate(clips):
        start = c.get("timeline_start", c.get("start"))
        end = c.get("end")
        if c.get("duration_s") is not None or c.get("duration") is not None:
            dur = _strict_num(c.get("duration_s", c.get("duration")),
                              f"clips[{i}].duration", min_v=0,
                              exclusive_min=True)
        elif start is not None and end is not None:
            dur = _strict_num(end, f"clips[{i}].end") \
                - _strict_num(start, f"clips[{i}].start", min_v=0)
            if dur <= 0:
                raise ValueError(f"مشروع فاسد: clips[{i}] end<=start")
        else:
            raise ValueError(
                f"مشروع ناقص: clips[{i}] بلا duration ولا start/end")
        clip_durs.append(dur)
        if start is not None:
            s = _strict_num(start, f"clips[{i}].start", min_v=0)
            clip_spans.append((s, s + dur))
        tname, tdur = c.get("transition"), c.get(
            "transition_duration_s", c.get("transition_duration"))
        if tdur is not None:
            td = _strict_num(tdur, f"clips[{i}].transition_duration",
                             min_v=0, exclusive_min=True)
            if td > dur:
                raise ValueError(
                    f"مشروع فاسد: انتقال clips[{i}] ({td}ث) أطول من الكليب")
            transitions.append({"clip": i, "type": tname, "duration_s": td})
        elif tname:
            transitions.append({"clip": i, "type": tname,
                                "duration_s": None})  # معلن بلا مدة: لا اختراع

    scene_durs, text_delays = [], []
    for i, s in enumerate(scenes):
        if s.get("duration") is None and s.get("duration_s") is None:
            raise ValueError(f"مشروع ناقص: scenes[{i}] بلا duration")
        d = _strict_num(s.get("duration", s.get("duration_s")),
                        f"scenes[{i}].duration", min_v=0, exclusive_min=True)
        scene_durs.append(d)
        if s.get("text_delay") is not None:
            td = _strict_num(s["text_delay"], f"scenes[{i}].text_delay",
                             min_v=0)
            if td > d:
                raise ValueError(
                    f"مشروع فاسد: text_delay scenes[{i}] بعد نهاية المشهد")
            text_delays.append(td)

    entries = []
    for i, c in enumerate(cards):
        if c.get("start") is None or c.get("end") is None:
            raise ValueError(f"مشروع ناقص: cards[{i}] بلا start/end")
        st = _strict_num(c["start"], f"cards[{i}].start", min_v=0)
        en = _strict_num(c["end"], f"cards[{i}].end", min_v=0)
        if en <= st:
            raise ValueError(f"مشروع فاسد: cards[{i}] end<=start")
        text = c.get("caption", c.get("text"))
        if text is not None and not isinstance(text, str):
            raise ValueError(f"مشروع فاسد: cards[{i}] نص غير نصي")
        entries.append({"start_s": st, "end_s": en,
                        "duration_s": en - st,
                        "chars": len(text) if text else None,
                        "chars_per_sec": (len(text) / (en - st)
                                          if text else None)})
    entries.sort(key=lambda e: e["start_s"])

    zoom_samples = []
    for i, m in enumerate(moves):
        kind = str(m.get("kind") or "")
        dur_raw = m.get("duration_s", m.get("duration"))
        if m.get("scale_from") is not None or m.get("scale_to") is not None:
            if m.get("scale_from") is None or m.get("scale_to") is None \
                    or dur_raw is None:
                raise ValueError(
                    f"مشروع ناقص: moves[{i}] زوم بلا scale_from/scale_to/duration")
            sf = _strict_num(m["scale_from"], f"moves[{i}].scale_from",
                             min_v=0, exclusive_min=True)
            st_ = _strict_num(m["scale_to"], f"moves[{i}].scale_to",
                              min_v=0, exclusive_min=True)
            dur = _strict_num(dur_raw, f"moves[{i}].duration", min_v=0,
                              exclusive_min=True)
            mean = abs(math.log(st_ / sf)) * 100.0 / dur
        elif m.get("amplitude") is not None:
            if dur_raw is None:
                raise ValueError(f"مشروع ناقص: moves[{i}] amplitude بلا duration")
            amp = _strict_num(m["amplitude"], f"moves[{i}].amplitude",
                              min_v=0)
            dur = _strict_num(dur_raw, f"moves[{i}].duration", min_v=0,
                              exclusive_min=True)
            mean = amp * 100.0 / dur
        elif kind in ("zoom", "push_in", "pull_out", "ken_burns", "zoom_pan"):
            raise ValueError(
                f"مشروع ناقص: moves[{i}] ({kind}) بلا amplitude ولا scale")
        else:
            continue  # بان/ثبات: ليست عينة زوم، لا رقم مخترع لها
        factor = _easing_peak_factor(m.get("easing"))
        zoom_samples.append({
            "source": f"moves[{i}]", "mean_pct_s": _r4(mean),
            "peak_pct_s": _r4(mean * factor) if factor else None,
            "easing": m.get("easing")})
    kf_pts = []
    for i, k in enumerate(kfs):
        if k.get("t") is None:
            raise ValueError(f"مشروع ناقص: keyframes[{i}] بلا t")
        kf_pts.append((_strict_num(k["t"], f"keyframes[{i}].t", min_v=0),
                       _strict_num(k.get("scale", 1.0),
                                   f"keyframes[{i}].scale", min_v=0,
                                   exclusive_min=True)))
    kf_pts.sort()
    for (t0, s0), (t1, s1) in zip(kf_pts, kf_pts[1:]):
        if t1 - t0 < 1e-9:
            raise ValueError("مشروع فاسد: كي فريمان عند نفس الزمن")
        if abs(s1 - s0) > 1e-12:
            mean = abs(math.log(s1 / s0)) * 100.0 / (t1 - t0)
            zoom_samples.append({"source": f"keyframes@{t0:g}-{t1:g}",
                                 "mean_pct_s": _r4(mean),
                                 "peak_pct_s": _r4(mean), "easing": None})

    # المدة الكلية: امتداد تايملاين متسلسل، وإلا مجموع مدد (start/end قصّ مصدر)
    if clips:
        ordered = sorted(clip_spans)
        sequential = len(ordered) == len(clips) and all(
            ordered[i + 1][0] >= ordered[i][1] - 1e-9
            for i in range(len(ordered) - 1))
        duration = (ordered[-1][1] - ordered[0][0]) if sequential \
            else sum(clip_durs)
        duration_method = ("امتداد تايملاين الكليبات" if sequential
                           else "مجموع مدد الكليبات (start/end قصّ مصدر)")
    elif scenes:
        duration, duration_method = sum(scene_durs), "مجموع مدد المشاهد"
    elif entries:
        duration = max(e["end_s"] for e in entries)
        duration_method = "آخر نهاية بطاقة/كابشن"
    elif kf_pts:
        duration = kf_pts[-1][0] - kf_pts[0][0]
        duration_method = "امتداد الكي فريمات"
    else:
        duration = sum(_strict_num(m.get("duration_s", m.get("duration")),
                                   "moves.duration", min_v=0,
                                   exclusive_min=True) for m in moves)
        duration_method = "مجموع مدد الحركات"
    if duration <= 0:
        raise ValueError("مشروع فاسد: مدة كلية صفرية — لا معدل يُقاس")

    cuts = max(0, len(clips) - 1) if clips else max(0, len(scenes) - 1)
    shots = len(clips) or len(scenes)
    tdurs = [t["duration_s"] for t in transitions
             if t["duration_s"] is not None]
    cps = [e["chars_per_sec"] for e in entries
           if e["chars_per_sec"] is not None]
    peaks = [z["peak_pct_s"] for z in zoom_samples
             if z["peak_pct_s"] is not None]
    return {
        "duration_s": _r4(duration), "duration_method": duration_method,
        "clips": len(clips), "scenes": len(scenes),
        "cuts_count": cuts,
        "cut_rate_per_min": _r4(cuts / duration * 60.0),
        "mean_shot_s": _r4(duration / shots) if shots else None,
        "min_shot_s": _r4(min(clip_durs or scene_durs))
                      if (clip_durs or scene_durs) else None,
        "zoom_samples": zoom_samples,
        "zoom_mean_abs_pct_s": _r4(statistics.mean(
            z["mean_pct_s"] for z in zoom_samples)) if zoom_samples else None,
        "zoom_max_peak_pct_s": _r4(max(peaks)) if peaks else None,
        "caption_entries": entries,
        "caption_first_entry_s": _r4(entries[0]["start_s"]) if entries else None,
        "caption_mean_duration_s": _r4(statistics.mean(
            e["duration_s"] for e in entries)) if entries else None,
        "caption_max_chars_per_sec": _r4(max(cps)) if cps else None,
        "caption_entry_gaps_s": [_r4(b["start_s"] - a["start_s"])
                                 for a, b in zip(entries, entries[1:])],
        "scene_text_delays_s": [_r4(d) for d in text_delays],
        "transitions": transitions,
        "transition_count": len(transitions),
        "transition_declared_without_duration":
            sum(1 for t in transitions if t["duration_s"] is None),
        "transition_mean_duration_s":
            _r4(statistics.mean(tdurs)) if tdurs else None,
        "transition_max_duration_s": _r4(max(tdurs)) if tdurs else None,
    }


def _zoom_estimate_pair(a, b, w, h):
    """أفضل مقياس b نسبة إلى a بمطابقة قالب مركزي؛ (scale, متوسط خطأ)."""
    best = None
    for si in range(-20, 21):
        s = 1.0 + si * 0.01
        err = n = 0
        for yy in range(h // 4, 3 * h // 4, 3):
            ay = min(h - 1, max(0, int(h / 2 + (yy - h / 2) / s)))
            for xx in range(w // 4, 3 * w // 4, 3):
                ax = min(w - 1, max(0, int(w / 2 + (xx - w / 2) / s)))
                err += abs(a[ay * w + ax] - b[yy * w + xx])
                n += 1
        err /= max(1, n)
        if best is None or err < best[1]:
            best = (s, err)
    return best


def measure_export_motion(path: str) -> dict:
    """قياس فعلي من ملف تصدير قائم: ffprobe + فك عينات رمادية ffmpeg.
    ملف مفقود/بلا فيديو/أقصر من عينتين/أطول من سقف العينات = رفض صريح."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError("تصدير قياس فاسد: مسار نصي غير فارغ مطلوب")
    if not os.path.isfile(path):
        raise ValueError(f"ملف تصدير القياس مفقود: {path}")
    try:
        probe = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height",
             "-show_entries", "format=duration", "-of", "json", path],
            capture_output=True, text=True, timeout=60,
            check=True).stdout)
        stream = probe["streams"][0]
        width, height = int(stream["width"]), int(stream["height"])
        duration = float(probe["format"]["duration"])
    except (subprocess.SubprocessError, KeyError, IndexError,
            TypeError, ValueError) as e:
        raise ValueError(f"تصدير لا يُقرأ بـffprobe: {path}: {e}") from e
    if width <= 0 or height <= 0 or not math.isfinite(duration) \
            or duration <= 0:
        raise ValueError(f"تصدير فاسد الأبعاد/المدة: {width}x{height} {duration}")
    if duration * EXPORT_SAMPLE_FPS > EXPORT_MAX_FRAMES:
        raise ValueError(
            f"تصدير أطول من سقف القياس ({EXPORT_MAX_FRAMES} عينة عند "
            f"{EXPORT_SAMPLE_FPS}fps): {duration:.1f}ث — قِس مقطعًا منه صراحة")
    w = EXPORT_SAMPLE_WIDTH
    h = max(2, int(w * height / width) // 2 * 2)
    try:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", path, "-vf",
             f"fps={EXPORT_SAMPLE_FPS},scale={w}:{h},format=gray",
             "-f", "rawvideo", "-"],
            capture_output=True, timeout=300, check=True).stdout
    except subprocess.SubprocessError as e:
        raise ValueError(f"فك ترميز تصدير القياس فشل: {path}: {e}") from e
    frame_bytes = w * h
    n_frames = len(raw) // frame_bytes
    if n_frames < 2:
        raise ValueError(f"تصدير أقصر من عينتين قابلتين للقياس: {path}")
    frames = [raw[i * frame_bytes:(i + 1) * frame_bytes]
              for i in range(n_frames)]
    diffs = [sum(abs(x - y) for x, y in zip(frames[i], frames[i + 1]))
             / (frame_bytes * 255.0) for i in range(n_frames - 1)]
    ordered = sorted(diffs)
    p95 = ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]
    # أحداث قطع/انتقال: سلاسل متصلة فوق العتبة تُدمج حدثًا واحدًا بمدته
    events, i = [], 0
    while i < len(diffs):
        if diffs[i] >= CUT_DIFF_THRESHOLD:
            j = i
            while j + 1 < len(diffs) and diffs[j + 1] >= CUT_DIFF_THRESHOLD:
                j += 1
            events.append({"start_s": _r4(i / EXPORT_SAMPLE_FPS),
                           "duration_s": _r4((j - i + 1) / EXPORT_SAMPLE_FPS),
                           "peak_diff": _r4(max(diffs[i:j + 1]))})
            i = j + 1
        else:
            i += 1
    # تقدير زوم من البكسل: أزواج بفاصل ثانية، تُرفض عند حدث أو خطأ مطابقة عالٍ
    gap = int(ZOOM_PAIR_GAP_S * EXPORT_SAMPLE_FPS)
    zoom_rates, zoom_rejected = [], 0
    for i in range(0, n_frames - gap, gap):
        if any(d >= CUT_DIFF_THRESHOLD for d in diffs[i:i + gap]):
            zoom_rejected += 1
            continue
        scale, err = _zoom_estimate_pair(frames[i], frames[i + gap], w, h)
        if err > ZOOM_MATCH_MAX_ERR:
            zoom_rejected += 1
            continue
        zoom_rates.append((scale - 1.0) * 100.0 / ZOOM_PAIR_GAP_S)
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    edurs = [e["duration_s"] for e in events]
    return {
        "path_basename": os.path.basename(path),
        "sha256": digest.hexdigest(),
        "width": width, "height": height,
        "duration_s": _r4(duration),
        "sample_fps": EXPORT_SAMPLE_FPS, "sample_size": [w, h],
        "sampled_frames": n_frames,
        "visual_change_mean": _r4(statistics.mean(diffs)),
        "visual_change_median": _r4(statistics.median(diffs)),
        "visual_change_p95": _r4(p95),
        "visual_change_max": _r4(max(diffs)),
        "still_ratio": _r4(sum(1 for d in diffs
                                if d < STILL_DIFF_THRESHOLD) / len(diffs)),
        "cut_events": events, "cuts_count": len(events),
        "cut_rate_per_min": _r4(len(events) / duration * 60.0),
        "mean_shot_s": _r4(duration / (len(events) + 1)),
        "transition_count": len(events),
        "transition_mean_duration_s":
            _r4(statistics.mean(edurs)) if edurs else None,
        "transition_max_duration_s": _r4(max(edurs)) if edurs else None,
        "zoom_estimate": {
            "method": "مطابقة قالب مركزي بين عينتين بفاصل "
                      f"{ZOOM_PAIR_GAP_S:g}ث، قبول بخطأ <={ZOOM_MATCH_MAX_ERR:g}",
            "accepted_pairs": len(zoom_rates),
            "rejected_pairs": zoom_rejected,
            "median_signed_pct_s": _r4(statistics.median(zoom_rates))
                                   if zoom_rates else None,
            "median_abs_pct_s": _r4(statistics.median(
                abs(z) for z in zoom_rates)) if zoom_rates else None,
            "max_abs_pct_s": _r4(max(abs(z) for z in zoom_rates))
                             if zoom_rates else None},
    }


def measure_motion_evidence(project=None, export_path=None,
                            source_label=None) -> dict:
    """يجمع قياس مشروع و/أو تصدير في دليل واحد معلن المصدر لكل مقياس.
    بلا أي مصدر = رفض. التصدير يتقدم في القطع/التغير البصري (المقاس
    فعليًا من البكسل)، والمشروع في الزوم/الكابشن/الانتقالات المعلنة."""
    if project is None and export_path is None:
        raise ValueError("لا مشروع ولا تصدير — لا أدلة موشن تُقاس من فراغ")
    proj = measure_project_motion(project) if project is not None else None
    expo = measure_export_motion(export_path) \
        if export_path is not None else None
    label = (source_label or (project or {}).get("name")
             or (expo or {}).get("path_basename") or "")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("مصدر أدلة الموشن بلا اسم معلن — مرّر source_label")
    metrics, source_of = {}, {}

    def put(key, value, src):
        metrics[key] = value
        source_of[key] = src if value is not None else "غير مقاس من المصدر"

    put("duration_s", (expo or proj)["duration_s"],
        "export" if expo else "project")
    put("cuts_count", (expo or proj)["cuts_count"],
        "export" if expo else "project")
    put("cut_rate_per_min", (expo or proj)["cut_rate_per_min"],
        "export" if expo else "project")
    put("mean_shot_s", (expo or proj)["mean_shot_s"],
        "export" if expo else "project")
    for k in ("visual_change_mean", "visual_change_median",
              "visual_change_p95", "still_ratio"):
        put(k, expo[k] if expo else None, "export")
    if proj and proj["zoom_samples"]:
        put("zoom_samples", len(proj["zoom_samples"]), "project")
        put("zoom_mean_abs_pct_s", proj["zoom_mean_abs_pct_s"], "project")
        put("zoom_max_peak_pct_s", proj["zoom_max_peak_pct_s"], "project")
    elif expo and expo["zoom_estimate"]["accepted_pairs"]:
        ze = expo["zoom_estimate"]
        put("zoom_samples", ze["accepted_pairs"], "export")
        put("zoom_mean_abs_pct_s", ze["median_abs_pct_s"], "export")
        put("zoom_max_peak_pct_s", ze["max_abs_pct_s"], "export")
    else:
        put("zoom_samples", 0, "project" if proj else "export")
        put("zoom_mean_abs_pct_s", None, "project")
        put("zoom_max_peak_pct_s", None, "project")
    put("caption_entries", len(proj["caption_entries"]) if proj else 0,
        "project")
    put("caption_first_entry_s",
        proj["caption_first_entry_s"] if proj else None, "project")
    put("caption_mean_duration_s",
        proj["caption_mean_duration_s"] if proj else None, "project")
    put("caption_max_chars_per_sec",
        proj["caption_max_chars_per_sec"] if proj else None, "project")
    if proj and proj["transition_count"]:
        put("transition_count", proj["transition_count"], "project")
        put("transition_mean_duration_s",
            proj["transition_mean_duration_s"], "project")
        put("transition_max_duration_s",
            proj["transition_max_duration_s"], "project")
    elif expo:
        put("transition_count", expo["transition_count"], "export")
        put("transition_mean_duration_s",
            expo["transition_mean_duration_s"], "export")
        put("transition_max_duration_s",
            expo["transition_max_duration_s"], "export")
    else:
        put("transition_count", 0, "project")
        put("transition_mean_duration_s", None, "project")
        put("transition_max_duration_s", None, "project")
    notes = []
    if proj and expo and abs(proj["duration_s"] - expo["duration_s"]) \
            > max(1.0, 0.25 * expo["duration_s"]):
        notes.append(
            f"مدة المشروع {proj['duration_s']}ث تختلف عن التصدير "
            f"{expo['duration_s']}ث — كل مقياس منسوب لمصدره في metrics_source")
    if proj and proj["transition_declared_without_duration"]:
        notes.append(
            f"{proj['transition_declared_without_duration']} انتقال معلن "
            "بلا مدة في المشروع — مدته null لا مخترعة")
    evidence = {
        "kind": EVIDENCE_KIND, "version": EVIDENCE_VERSION,
        "source": {"label": label.strip(),
                   "project": proj is not None,
                   "export_basename": expo["path_basename"] if expo else None,
                   "export_sha256": expo["sha256"] if expo else None},
        "method": {
            "export_sample_fps": EXPORT_SAMPLE_FPS,
            "export_sample_width": EXPORT_SAMPLE_WIDTH,
            "cut_diff_threshold": CUT_DIFF_THRESHOLD,
            "still_diff_threshold": STILL_DIFF_THRESHOLD,
            "zoom_pair_gap_s": ZOOM_PAIR_GAP_S,
            "zoom_match_max_err": ZOOM_MATCH_MAX_ERR,
            "penalty_thresholds": EVIDENCE_PENALTY_THRESHOLDS},
        "metrics": metrics, "metrics_source": source_of,
        "detail": {"project": proj, "export": expo},
        "notes": notes,
        "human_judgment": False,
        "disclaimer": EVIDENCE_DISCLAIMER}
    return validate_motion_evidence(evidence)


def validate_motion_evidence(evidence) -> dict:
    """تحقق صارم قبل تغذية الروبريك: ناقص/فاسد/غير متسق/مدّعٍ حكمًا
    بشريًا = ValueError صريح. يعيد الدليل نفسه بعد التحقق."""
    if not isinstance(evidence, dict):
        raise ValueError("أدلة موشن فاسدة: يجب كائنًا")
    for forbidden in ("human_scores", "verdict", "ship_blocked",
                      "score_1_10", "final_approval", "publish"):
        if forbidden in evidence:
            raise ValueError(
                f"أدلة موشن مدّعية حكمًا/اعتمادًا ({forbidden}) — مرفوضة؛ "
                "الأدلة أرقام مقاسة فقط والحكم بشري")
    if evidence.get("kind") != EVIDENCE_KIND \
            or evidence.get("version") != EVIDENCE_VERSION:
        raise ValueError(
            f"أدلة موشن مجهولة النوع/الإصدار: kind={evidence.get('kind')!r} "
            f"version={evidence.get('version')!r}")
    if evidence.get("human_judgment") is not False:
        raise ValueError("أدلة موشن بلا إعلان human_judgment=false — مرفوضة")
    source = evidence.get("source")
    if not isinstance(source, dict) \
            or not isinstance(source.get("label"), str) \
            or not source["label"].strip():
        raise ValueError("أدلة موشن بلا مصدر معلن (source.label)")
    if not isinstance(evidence.get("method"), dict) \
            or not evidence["method"]:
        raise ValueError("أدلة موشن بلا طريقة قياس معلنة (method)")
    m = evidence.get("metrics")
    if not isinstance(m, dict):
        raise ValueError("أدلة موشن بلا metrics")
    missing = [k for k in EVIDENCE_METRIC_KEYS if k not in m]
    unknown = sorted(set(m) - set(EVIDENCE_METRIC_KEYS))
    if missing or unknown:
        raise ValueError(
            f"أدلة موشن ناقصة/فاسدة المقاييس: ناقص={missing} مجهول={unknown}")
    for k in ("cuts_count", "zoom_samples", "caption_entries",
               "transition_count"):
        if isinstance(m[k], bool) or not isinstance(m[k], int) or m[k] < 0:
            raise ValueError(f"أدلة موشن فاسدة: {k} يجب عددًا صحيحًا >=0")
    _strict_num(m["duration_s"], "duration_s", min_v=0, exclusive_min=True)
    _strict_num(m["cut_rate_per_min"], "cut_rate_per_min", min_v=0)
    for k in EVIDENCE_METRIC_KEYS:
        if k in ("duration_s", "cut_rate_per_min", "cuts_count",
                  "zoom_samples", "caption_entries", "transition_count"):
            continue
        if m[k] is None:
            if k not in _EVIDENCE_NULLABLE:
                raise ValueError(f"أدلة موشن ناقصة: {k}=null غير مسموح")
            continue
        _strict_num(m[k], k, min_v=0,
                    max_v=1.0 if k.startswith("visual_change")
                    or k == "still_ratio" else None)
    expected_rate = m["cuts_count"] / m["duration_s"] * 60.0
    if abs(m["cut_rate_per_min"] - expected_rate) \
            > max(1.0, 0.2 * expected_rate):
        raise ValueError(
            f"أدلة موشن غير متسقة: cut_rate_per_min={m['cut_rate_per_min']} "
            f"لا يطابق cuts/duration ({expected_rate:.2f})")
    if m["caption_entries"] == 0 and m["caption_first_entry_s"] is not None:
        raise ValueError("أدلة موشن غير متسقة: توقيت كابشن بلا دخولات")
    if m["caption_entries"] > 0 and m["caption_first_entry_s"] is None:
        raise ValueError("أدلة موشن ناقصة: دخولات كابشن بلا أول توقيت")
    if m["transition_count"] == 0 and (
            m["transition_mean_duration_s"] is not None
            or m["transition_max_duration_s"] is not None):
        raise ValueError("أدلة موشن غير متسقة: مدد انتقال بلا انتقالات")
    if m["transition_mean_duration_s"] is not None \
            and m["transition_max_duration_s"] is not None \
            and m["transition_mean_duration_s"] \
            > m["transition_max_duration_s"] + 1e-9:
        raise ValueError("أدلة موشن غير متسقة: متوسط انتقال فوق أقصاه")
    if m["zoom_samples"] == 0 and m["zoom_max_peak_pct_s"] is not None:
        raise ValueError("أدلة موشن غير متسقة: سرعة زوم بلا عينات")
    return evidence


def evidence_penalties(evidence) -> dict:
    """خصومات معلنة العتبات على المعيارين المقاسين فقط + ملاحظات رقمية.
    الكابشن/النص ملاحظة للمراجع البشري بلا خصم (معيار بشري لا يُمس)."""
    m = validate_motion_evidence(evidence)["metrics"]
    th = EVIDENCE_PENALTY_THRESHOLDS
    motion_p = cont_p = 0.0
    notes = []

    def apply(value, table, label, target):
        nonlocal motion_p, cont_p
        if value is None:
            return
        for limit, penalty in table:
            if value > limit:
                notes.append(f"{label}={value} فوق عتبة {limit} — خصم {penalty}")
                if target == "motion":
                    motion_p += penalty
                else:
                    cont_p += penalty
                return

    apply(m["zoom_max_peak_pct_s"], th["zoom_max_peak_pct_s"],
          "ذروة سرعة زوم مقاسة %/ث", "motion")
    apply(m["visual_change_p95"], th["visual_change_p95"],
          "تغير بصري p95 مقاس", "motion")
    if m["duration_s"] >= th["still_ratio_min_duration_s"]:
        apply(m["still_ratio"], th["still_ratio"],
              "نسبة سكون مقاسة", "motion")
    apply(m["cut_rate_per_min"], th["cut_rate_per_min"],
          "معدل قطع مقاس/دقيقة", "continuity")
    apply(m["transition_max_duration_s"], th["transition_max_duration_s"],
          "أطول انتقال مقاس ث", "continuity")
    cap = th["penalty_cap_per_criterion"]
    if m["caption_max_chars_per_sec"] is not None:
        notes.append(
            f"كابشن مقاس: {m['caption_entries']} دخول، أوله عند "
            f"{m['caption_first_entry_s']}ث، أقصى حمل قراءة "
            f"{m['caption_max_chars_per_sec']} حرف/ث — للمراجع البشري، بلا خصم آلي")
    return {"motion_penalty": round(min(cap, motion_p), 2),
            "continuity_penalty": round(min(cap, cont_p), 2),
            "notes": notes}


def score_shot(shot: dict) -> dict:
    """shot: {name, moves:[...], scenes:[...], human_scores:{معيار:1-10},
    motion_evidence?: دليل measure_motion_evidence}
    يعيد بطاقة: درجة 1-10، تفصيل، حجب شحن آلي تحت 6 أو عند نقص بشري.
    الأدلة المقاسة تخصم من المعيارين المقاسين بعتبات معلنة، وقد تؤسس
    درجتهما بسقف 8 عند غياب حركات/مشاهد معلنة؛ لا تمس معيارًا بشريًا
    ولا ترفع حجب غيابه أبدًا. دليل فاسد/ناقص = ValueError صريح."""
    name = shot.get("name")
    if not name:
        raise ValueError("لقطة بلا اسم — لا درجة مجهولة")
    human = shot.get("human_scores") or {}
    for k, v in human.items():
        if k not in RUBRIC:
            raise ValueError(f"معيار مجهول في الدرجات البشرية: {k}")
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not (1 <= v <= 10):
            raise ValueError(f"درجة بشرية خارج 1-10: {k}={v!r}")
    motion, motion_notes = measured_motion_score(shot.get("moves") or [])
    cont, cont_notes = measured_continuity_score(shot.get("scenes") or [])
    evidence = shot.get("motion_evidence")
    penalties = None
    if evidence is not None:
        penalties = evidence_penalties(evidence)  # يتحقق صراحة ويرفض الفاسد
        m = evidence["metrics"]
        cap = EVIDENCE_PENALTY_THRESHOLDS["evidence_only_base_cap"]
        if not shot.get("moves") and (m["zoom_samples"]
                                      or m["visual_change_mean"] is not None):
            motion = cap
            motion_notes = [
                f"حركة من أدلة مقاسة فقط (مصدر: {evidence['source']['label']}) "
                f"بسقف {cap:g} — easing/المبرر السردي غير مقاسين من الأدلة"]
        if len(shot.get("scenes") or []) < 2 and (
                m["transition_count"] or m["cuts_count"]):
            cont = cap
            cont_notes = [
                f"استمرارية من أدلة مقاسة فقط (مصدر: "
                f"{evidence['source']['label']}) بسقف {cap:g} — اتجاه/ضوء/"
                "ستايل غير مقاسة من الأدلة"]
        motion = _clamp10(motion - penalties["motion_penalty"])
        cont = _clamp10(cont - penalties["continuity_penalty"])
        motion_notes += penalties["notes"]
    detail = {"حركة_وكاميرا": motion, "استمرارية": cont}
    missing_human = [c for c in HUMAN_CRITERIA if c not in human]
    for c in HUMAN_CRITERIA:
        if c in human:
            detail[c] = _clamp10(float(human[c]))
    weight_sum = sum(RUBRIC[c][0] for c in detail)
    total = _clamp10(sum(detail[c] * RUBRIC[c][0] for c in detail) / weight_sum)
    provisional = bool(missing_human)
    blocked = total < SHIP_MIN or provisional
    reasons = []
    if total < SHIP_MIN:
        reasons.append(f"درجة {total} تحت {SHIP_MIN:g} — إعادة، لا شحن")
    if provisional:
        reasons.append(f"معايير بشرية ناقصة {missing_human} — درجة مؤقتة من المقاس فقط")
    weakest = min(detail, key=lambda c: detail[c])
    return {"shot": name, "score_1_10": total, "detail": detail,
            "provisional": provisional, "missing_human": missing_human,
            "ship_blocked": blocked, "block_reasons": reasons,
            "verdict": "إعادة" if total < SHIP_MIN else
                       "مؤقت_بانتظار_حكم_بشري" if provisional else
                       "تحسين_قبل_الاعتماد" if total < 8 else "قابل_للاعتماد_البشري",
            "weakest": weakest,
            "weakest_references": references_for(weakest),
            "measurement_notes": motion_notes + cont_notes,
            "motion_evidence": evidence,
            "evidence_penalties": penalties,
            "evidence_disclaimer": EVIDENCE_DISCLAIMER if evidence else None,
            "references_disclaimer": REFERENCES_DISCLAIMER}


def gate_shots(shots: list) -> dict:
    """بوابة شحن: أي لقطة تحت 6 (أو مؤقتة) تحجب الشحن كله آليًا."""
    if not shots:
        raise ValueError("لا لقطات — بوابة فارغة لا تُشحن")
    cards = [score_shot(s) for s in shots]
    redo = [c["shot"] for c in cards if c["score_1_10"] < SHIP_MIN]
    blocked = [c["shot"] for c in cards if c["ship_blocked"]]
    return {"cards": cards, "redo": redo, "ship_blocked_shots": blocked,
            "ship_allowed": not blocked,
            "note": "تحت 6 إعادة لا شحن؛ الاعتماد النهائي بشري دائمًا"}


if __name__ == "__main__":
    import json
    print(json.dumps(rubric_document(), ensure_ascii=False, indent=1))
