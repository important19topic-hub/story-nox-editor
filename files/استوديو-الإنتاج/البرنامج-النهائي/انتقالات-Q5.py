#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
انتقالات Q5 — قاعدة قرار صريحة + conform fps + انعكاس حركة + قفل إيقاع
======================================================================
المصدر: مكتبة البرومبتات Prompt Q5 + تدقيق Q و01–16 (قسم Q5):
«لا قاعدة قرار صريحة "match cut عند X وhard cut عند Y" مطبقة آليًا،
ولا conform fps منهجي للكليبات مختلطة المعدل، ولا قفل إيقاع beat،
وكشف انعكاس اتجاه حركة عبر القطع غير مقاس من الفريمات.»

القائم الذي لا تكرره هذه الوحدة: xfade وانتقال حركي في وحدات الرندر،
بوابة Q5 قديمة (سواد/وميض عند القطع)، continuity_check في
senior_motion (اتجاه شاشة معلن يمين/يسار وسرعات معلنة، لا قياس فريمات).
الجديد هنا: قرار آلي مسجل بسببه لكل قطع، خطة conform لكل كليب مخالف،
قياس متجه حركة من فريمات فعلية (قوائم رمادية أو فيديو عبر ffmpeg)،
وقفل على شبكة إيقاع معلنة فقط.

قاعدة القرار (مرتبة، أول قاعدة منطبقة تحسم، وكل قرار بسببه):
 R1 صدمة/كشف معلن            -> hard_cut   (الضربة لا تُذاب)
 R2 نفس موضوع + فعل متصل + قرب موضع + اتجاه حركة متوافق -> match_cut
 R3 قفزة زمن/مكان بلا حوار متصل وبلا صدمة -> dissolve بمدة مسماة
 R4 حوار متصل عبر تغيير مشهد -> hard_cut   (الحوار يحمل الربط)
 R5 افتراضي                   -> hard_cut   (انتقالات قصيرة، قاعدة منزل)

حدود صادقة: سمات القطع (نفس موضوع/فعل/صدمة) معلنة من المستدعي لا
استنتاج دلالي؛ قياس الحركة بفروق فريمات يصلح لحركة غالبة واحدة ولا
يفصل حركات متعددة/كاميرا عن موضوع؛ لا مشاهدة بشرية ولا فحص هاتف.
الوحدة تخطط وتحجب فقط: لا ترندر ولا تنشر ولا تحذف شيئًا.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from dataclasses import asdict, dataclass

# ------------------------------------------------------------------ ثوابت
# كل عتبة مسماة قابلة للإعداد عبر Q5Config؛ المصدر/التبرير بجانبها.
MATCH_SUBJECT_MAX_DIST = 0.15      # مقترح Q5: قرب موضع الموضوع (كسر إطار) لقطع مطابق
MATCH_MOTION_COS_MIN = 0.7         # مقترح Q5: توافق اتجاه حركة قبل/بعد القطع
REVERSAL_COS_MAX = -0.5            # مقترح Q5: cos دونها = انعكاس اتجاه عبر القطع
MIN_MOTION_MAG_PX = 1.0            # مقترح Q5: دونها الحركة غير محسوسة فلا حكم انعكاس
TIME_JUMP_DISSOLVE_MIN_S = 60.0    # مقترح Q5: قفزة زمن دقيقة+ تبرر إذابة (لا ثوانٍ)
DISSOLVE_DURATION_S = 0.4          # مقترح Q5: إذابة قصيرة (قاعدة منزل: لا تسرق القصة)
MAX_RETIME_PCT = 5.0               # مقترح Q5: retime سرعة حتى 5% (24->25 = 4.17%)
BEAT_SNAP_MAX_SHIFT_S = 0.12       # مقترح Q5: أقصى إزاحة صامتة نحو نبضة؛ فوقها حجب
MOTION_FRAME_WIDTH = 160           # مقاس فك الفريمات لقياس الحركة (سرعة/ثبات)
MOTION_FRAME_HEIGHT = 90
MOTION_DIFF_THRESHOLD = 24         # عتبة فرق رمادي (0-255) لعدّ بكسل متحركًا


@dataclass
class Q5Config:
    match_subject_max_dist: float = MATCH_SUBJECT_MAX_DIST
    match_motion_cos_min: float = MATCH_MOTION_COS_MIN
    reversal_cos_max: float = REVERSAL_COS_MAX
    min_motion_mag_px: float = MIN_MOTION_MAG_PX
    time_jump_dissolve_min_s: float = TIME_JUMP_DISSOLVE_MIN_S
    dissolve_duration_s: float = DISSOLVE_DURATION_S
    max_retime_pct: float = MAX_RETIME_PCT
    beat_snap_max_shift_s: float = BEAT_SNAP_MAX_SHIFT_S

    def validate(self):
        ranges = {
            "match_subject_max_dist": (0.01, 1.0),
            "match_motion_cos_min": (-1.0, 1.0),
            "reversal_cos_max": (-1.0, 1.0),
            "min_motion_mag_px": (0.0, 100.0),
            "time_jump_dissolve_min_s": (0.0, 86400.0),
            "dissolve_duration_s": (0.05, 2.0),
            "max_retime_pct": (0.0, 25.0),
            "beat_snap_max_shift_s": (0.0, 1.0),
        }
        for name, (lo, hi) in ranges.items():
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or not math.isfinite(v) or not lo <= v <= hi:
                raise ValueError(f"إعداد Q5 {name} خارج النطاق الآمن [{lo}, {hi}]: {v!r}")
        if self.reversal_cos_max >= self.match_motion_cos_min:
            raise ValueError("عتبة الانعكاس يجب أن تكون دون عتبة توافق المطابقة")
        return self


# ---------------------------------------------------------- قياس حركة فريمات
def _diff_centroids(a, b, threshold=MOTION_DIFF_THRESHOLD):
    """مركزا كتلة البكسلات الظاهرة/المختفية بين فريمين رماديين (قوائم صفوف).

    متجه الحركة = مركز الظهور − مركز الاختفاء: جسم يتحرك يمينًا يظهر
    يمينًا ويختفي يسارًا. يعيد None إن لا حركة فوق العتبة."""
    if len(a) != len(b) or not a or len(a[0]) != len(b[0]):
        raise ValueError("فريمان بمقاسين مختلفين أو فارغان — لا قياس صامت")
    pos = [0.0, 0.0, 0]
    neg = [0.0, 0.0, 0]
    for y, (row_a, row_b) in enumerate(zip(a, b)):
        for x, (va, vb) in enumerate(zip(row_a, row_b)):
            d = vb - va
            if d > threshold:
                pos[0] += x; pos[1] += y; pos[2] += 1
            elif d < -threshold:
                neg[0] += x; neg[1] += y; neg[2] += 1
    if pos[2] == 0 or neg[2] == 0:
        return None
    return (pos[0] / pos[2] - neg[0] / neg[2],
            pos[1] / pos[2] - neg[1] / neg[2])


def measure_motion_vector(frames, threshold=MOTION_DIFF_THRESHOLD):
    """متجه حركة غالب مقاس من سلسلة فريمات رمادية (قوائم صفوف أعداد).

    متوسط متجهات الأزواج المتتالية القابلة للقياس (المقدار فصلُ مركزي
    الظهور/الاختفاء لا سرعة px/فريم — الاتجاه هو الحكم)؛ يعيد dict بالمتجه
    والمقدار والاتجاه وعدد الأزواج، أو vector=None معلن إن لا حركة."""
    if not frames or len(frames) < 2:
        raise ValueError("قياس الحركة يحتاج فريمين على الأقل")
    vecs = []
    for a, b in zip(frames, frames[1:]):
        v = _diff_centroids(a, b, threshold)
        if v is not None:
            vecs.append(v)
    if not vecs:
        return {"vector": None, "magnitude_px": 0.0, "pairs_measured": 0,
                "reason": "لا حركة فوق عتبة الفرق في أي زوج فريمات"}
    vx = sum(v[0] for v in vecs) / len(vecs)
    vy = sum(v[1] for v in vecs) / len(vecs)
    return {"vector": [round(vx, 3), round(vy, 3)],
            "magnitude_px": round(math.hypot(vx, vy), 3),
            "pairs_measured": len(vecs),
            "reason": f"متوسط {len(vecs)} زوج فريمات بفروق ظهور/اختفاء"}


def measure_motion_from_video(path, start_s=0.0, duration_s=1.0):
    """قياس حركة من مقطع فيديو فعلي: فك رمادي صغير عبر ffmpeg ثم نفس
    قياس الفريمات. خطأ صريح إن تعذّر الفك أو قلّت الفريمات عن اثنين."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"فيديو قياس الحركة غير موجود: {path}")
    w, h = MOTION_FRAME_WIDTH, MOTION_FRAME_HEIGHT
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start_s),
         "-i", path, "-t", str(duration_s), "-an",
         "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
        capture_output=True)
    frame_bytes = w * h
    n = len(r.stdout) // frame_bytes
    if r.returncode != 0 or n < 2:
        raise ValueError(f"تعذّر فك فريمات كافية من {path} (فريمات={n})")
    frames = []
    for i in range(n):
        raw = r.stdout[i * frame_bytes:(i + 1) * frame_bytes]
        frames.append([list(raw[y * w:(y + 1) * w]) for y in range(h)])
    out = measure_motion_vector(frames)
    out["frames_decoded"] = n
    out["source"] = os.path.abspath(path)
    return out


def motion_cosine(vec_a, vec_b):
    """cos زاوية متجهي حركة؛ None إن أحدهما صفر/غائب (لا حكم مخترع)."""
    if not vec_a or not vec_b:
        return None
    ma, mb = math.hypot(*vec_a), math.hypot(*vec_b)
    if ma == 0 or mb == 0:
        return None
    return round((vec_a[0] * vec_b[0] + vec_a[1] * vec_b[1]) / (ma * mb), 4)


def detect_motion_reversal(before, after, config=None, justification=None):
    """كشف انعكاس اتجاه حركة عبر قطع من قياسين (dict من measure_*).

    انعكاس = cos <= عتبة ومقدارا الحركتين محسوسان. بلا تبرير معلن
    يحجب؛ بتبرير مسجل يمرّ مع بقاء العلم ظاهرًا في السجل."""
    cfg = (config or Q5Config()).validate()
    va, vb = before.get("vector"), after.get("vector")
    cos = motion_cosine(va, vb)
    mags = [before.get("magnitude_px", 0.0), after.get("magnitude_px", 0.0)]
    if cos is None or min(mags) < cfg.min_motion_mag_px:
        return {"reversal": False, "cosine": cos, "magnitudes_px": mags,
                "blocks": False,
                "reason": "حركة غير محسوسة أو غائبة في طرف — لا حكم انعكاس"}
    reversal = cos <= cfg.reversal_cos_max
    return {"reversal": reversal, "cosine": cos, "magnitudes_px": mags,
            "blocks": bool(reversal and not justification),
            "justification": justification,
            "reason": (f"cos={cos} <= {cfg.reversal_cos_max}: اتجاه انعكس عبر القطع"
                       + (" بتبرير مسجل" if justification else " بلا تبرير — محجوب")
                       if reversal else
                       f"cos={cos} > {cfg.reversal_cos_max}: لا انعكاس")}


# ---------------------------------------------------------- conform fps
def plan_fps_conform(clips, timeline_fps, config=None, conform=True):
    """خطة conform منهجية: كل كليب مخالف لمعدل الخط الزمني له خطوة معلنة.

    clips: [{id, fps, duration_s}]. الطرق: none مطابق، retime_speed إن
    فرق المعدل ضمن حد السرعة (يحفظ كل فريم، يغيّر المدة/النغمة بنسبة
    مسجلة)، drop_frames لنسبة صحيحة (60->30)، fps_filter لغيرها
    (حذف/تكرار بنمط، تحذير judder مسجل). conform=False مع مخالف =
    blocked صريح لا مرور صامت."""
    cfg = (config or Q5Config()).validate()
    if isinstance(timeline_fps, bool) or not isinstance(timeline_fps, (int, float)) \
            or not math.isfinite(timeline_fps) or timeline_fps <= 0:
        raise ValueError(f"fps خط زمني غير صالح: {timeline_fps!r}")
    plans, errors = [], []
    for clip in clips:
        cid, fps, dur = clip.get("id"), clip.get("fps"), clip.get("duration_s")
        if isinstance(fps, bool) or not isinstance(fps, (int, float)) \
                or not math.isfinite(fps) or fps <= 0:
            errors.append(f"كليب {cid}: fps مفقود/غير صالح ({fps!r}) — لا افتراض")
            continue
        if isinstance(dur, bool) or not isinstance(dur, (int, float)) \
                or not math.isfinite(dur) or dur <= 0:
            errors.append(f"كليب {cid}: مدة مفقودة/غير صالحة ({dur!r})")
            continue
        src_frames = round(dur * fps)
        out_frames = round(dur * timeline_fps)
        if abs(fps - timeline_fps) < 1e-9:
            method, reason = "none", "مطابق لمعدل الخط الزمني"
            speed = 1.0
        elif not conform:
            method, speed = "unconformed", 1.0
            reason = "مخالف بلا conform معلن — محجوب"
            errors.append(f"كليب {cid}: {fps}fps على خط {timeline_fps}fps بلا conform")
        elif abs(fps - timeline_fps) / timeline_fps * 100.0 <= cfg.max_retime_pct:
            method = "retime_speed"
            speed = timeline_fps / fps
            out_frames = src_frames
            reason = (f"فرق {abs(fps - timeline_fps) / timeline_fps * 100:.2f}% ضمن "
                      f"حد {cfg.max_retime_pct}%: سرعة ×{speed:.4f} تحفظ كل فريم")
        elif fps > timeline_fps and abs(fps / timeline_fps
                                         - round(fps / timeline_fps)) < 1e-9:
            method, speed = "drop_frames", 1.0
            reason = f"نسبة صحيحة {fps / timeline_fps:.0f}:1: حذف منتظم بلا judder"
        else:
            method, speed = "fps_filter", 1.0
            reason = ("نسبة غير صحيحة: fps filter حذف/تكرار بنمط — "
                      "judder محتمل مسجل للمراجعة")
        plans.append({"clip_id": cid, "source_fps": fps,
                      "timeline_fps": timeline_fps, "method": method,
                      "speed_factor": round(speed, 4),
                      "source_frames": src_frames, "output_frames": out_frames,
                      "frames_delta": out_frames - src_frames,
                      "reason": reason})
    return {"timeline_fps": timeline_fps, "plans": plans, "errors": errors,
            "verdict": "blocked" if errors else "pass"}


# ---------------------------------------------------------- قفل إيقاع
def snap_to_beat(cut_time_s, beat_grid=None, config=None):
    """قفل زمن قطع على شبكة إيقاع معلنة فقط.

    beat_grid: {bpm, offset_s} أو {beat_times_s:[...]}. بلا شبكة:
    not_applicable معلن بلا إزاحة. إزاحة ضمن الحد تُطبق وتُسجل؛ فوقه
    لا تُفرض صامتًا — blocked يطلب قرارًا."""
    cfg = (config or Q5Config()).validate()
    if isinstance(cut_time_s, bool) or not isinstance(cut_time_s, (int, float)) \
            or not math.isfinite(cut_time_s) or cut_time_s < 0:
        raise ValueError(f"زمن قطع غير صالح: {cut_time_s!r}")
    if not beat_grid:
        return {"applied": False, "cut_time_s": cut_time_s,
                "snapped_time_s": cut_time_s, "shift_s": 0.0, "blocks": False,
                "reason": "not_applicable معلن: لا شبكة إيقاع معلنة"}
    if beat_grid.get("beat_times_s"):
        beats = sorted(float(b) for b in beat_grid["beat_times_s"])
        if not beats or any(not math.isfinite(b) or b < 0 for b in beats):
            raise ValueError("beat_times_s غير صالحة")
        nearest = min(beats, key=lambda b: abs(b - cut_time_s))
    else:
        bpm, offset = beat_grid.get("bpm"), beat_grid.get("offset_s", 0.0)
        if isinstance(bpm, bool) or not isinstance(bpm, (int, float)) \
                or not math.isfinite(bpm) or bpm <= 0:
            raise ValueError(f"bpm شبكة إيقاع غير صالح: {bpm!r}")
        period = 60.0 / bpm
        k = round((cut_time_s - offset) / period)
        nearest = offset + k * period
        if nearest < 0:
            nearest += period
    shift = round(nearest - cut_time_s, 4)
    if abs(shift) <= cfg.beat_snap_max_shift_s:
        return {"applied": True, "cut_time_s": cut_time_s,
                "snapped_time_s": round(nearest, 4), "shift_s": shift,
                "blocks": False,
                "reason": f"قُفل على نبضة {nearest:.4f}ث بإزاحة {shift}ث "
                          f"ضمن حد {cfg.beat_snap_max_shift_s}ث"}
    return {"applied": False, "cut_time_s": cut_time_s,
            "snapped_time_s": cut_time_s, "shift_s": shift, "blocks": True,
            "reason": f"أقرب نبضة على بعد {abs(shift)}ث فوق حد الإزاحة "
                      f"{cfg.beat_snap_max_shift_s}ث — لا فرض صامت، قرار مطلوب"}


# ---------------------------------------------------------- قاعدة القرار
def decide_transition(cut, config=None):
    """قرار انتقال واحد بقاعدة صريحة مرتبة، مسجل بسببه ومدخلاته.

    cut سمات معلنة: id, same_subject, action_continuous, subject_pos_a/b
    (x,y كسر إطار), motion_before/motion_after (قياسا measure_* أو
    متجهان), shock, scene_change, time_jump_s, dialogue_continuous,
    cut_time_s, beat_grid, reversal_justification."""
    cfg = (config or Q5Config()).validate()
    pos_a, pos_b = cut.get("subject_pos_a"), cut.get("subject_pos_b")
    dist = math.dist(pos_a, pos_b) if pos_a and pos_b else None
    before = cut.get("motion_before") or {}
    after = cut.get("motion_after") or {}
    if isinstance(before, (list, tuple)):
        before = {"vector": list(before), "magnitude_px": math.hypot(*before)}
    if isinstance(after, (list, tuple)):
        after = {"vector": list(after), "magnitude_px": math.hypot(*after)}
    cos = motion_cosine(before.get("vector"), after.get("vector"))
    reversal = detect_motion_reversal(
        before, after, cfg, cut.get("reversal_justification")) \
        if before and after else {
            "reversal": False, "cosine": None, "blocks": False,
            "reason": "لا قياس حركة معلن — فحص الانعكاس not_applicable معلن"}

    if cut.get("shock"):
        transition, rule = "hard_cut", "R1"
        reason = "صدمة/كشف معلن: قطع حاد، الإذابة تسرق الضربة"
    elif cut.get("same_subject") and cut.get("action_continuous") \
            and dist is not None and dist <= cfg.match_subject_max_dist \
            and (cos is None or cos >= cfg.match_motion_cos_min) \
            and not reversal["reversal"]:
        transition, rule = "match_cut", "R2"
        reason = (f"نفس موضوع وفعل متصل ومسافة موضع {dist:.3f} <= "
                  f"{cfg.match_subject_max_dist} وcos حركة {cos} متوافق")
    elif (cut.get("scene_change")
          or (cut.get("time_jump_s") or 0) >= cfg.time_jump_dissolve_min_s) \
            and not cut.get("dialogue_continuous"):
        transition, rule = "dissolve", "R3"
        reason = (f"تغيير مشهد/قفزة زمن {cut.get('time_jump_s')}ث بلا حوار "
                  f"متصل: إذابة {cfg.dissolve_duration_s}ث تعلن الانتقال")
    elif cut.get("dialogue_continuous"):
        transition, rule = "hard_cut", "R4"
        reason = "حوار متصل عبر القطع: قطع حاد والحوار يحمل الربط"
    else:
        transition, rule = "hard_cut", "R5"
        reason = "افتراضي: قطع حاد قصير لا يسرق وقت القصة"

    beat = snap_to_beat(cut["cut_time_s"], cut.get("beat_grid"), cfg) \
        if cut.get("cut_time_s") is not None else {
            "applied": False, "blocks": False,
            "reason": "لا زمن قطع معلن — قفل الإيقاع not_applicable معلن"}
    blocks = bool(reversal["blocks"] or beat["blocks"])
    return {"cut_id": cut.get("id"), "transition": transition, "rule": rule,
            "reason": reason,
            "duration_s": cfg.dissolve_duration_s if transition == "dissolve" else 0.0,
            "subject_distance": round(dist, 4) if dist is not None else None,
            "motion_cosine": cos, "motion_reversal": reversal,
            "beat_lock": beat, "blocks": blocks}


def plan_transitions(cuts, clips=None, timeline_fps=None, config=None,
                     conform=True):
    """خطة كاملة: قرار لكل قطع + conform اختياري، حكم واحد وسجل أسباب."""
    cfg = (config or Q5Config()).validate()
    decisions = [decide_transition(c, cfg) for c in cuts]
    conform_plan = plan_fps_conform(clips, timeline_fps, cfg, conform) \
        if clips is not None else None
    blocked = any(d["blocks"] for d in decisions) or \
        bool(conform_plan and conform_plan["verdict"] == "blocked")
    return {"gate": "Q5-transitions",
            "verdict": "blocked" if blocked else "pass",
            "blocks_delivery": blocked,
            "config_used": asdict(cfg),
            "decisions": decisions, "fps_conform": conform_plan,
            "limits": ["سمات القطع معلنة لا استنتاج دلالي",
                       "قياس حركة غالبة بفروق فريمات لا فصل كاميرا/موضوع، والمقدار فصل مركزي ظهور/اختفاء لا سرعة",
                       "لا مشاهدة بشرية ولا فحص هاتف"]}


def main(argv=None):
    p = argparse.ArgumentParser(description="خطة انتقالات Q5 من JSON")
    p.add_argument("plan_json", help='{"cuts":[...],"clips":[...],"timeline_fps":30}')
    a = p.parse_args(argv)
    with open(a.plan_json, encoding="utf-8") as f:
        spec = json.load(f)
    rep = plan_transitions(spec.get("cuts", []), spec.get("clips"),
                           spec.get("timeline_fps"))
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["verdict"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
