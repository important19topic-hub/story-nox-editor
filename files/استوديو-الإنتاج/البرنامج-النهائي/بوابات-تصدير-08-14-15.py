#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بوابات تصدير آلية 08/14/15 — تعمل بعد كل تصدير قانوني
========================================================
المصدر: مكتبة البرومبتات الأصلية Prompt 08/14/15 + تدقيق Q و01–16:
- 08: قياس LUFS بعد الرندر ضد هدف المشروع (رفض/تحذير صريح) + كشف
  جرافيك بلا keyframes متحركة. كانت منفذة في تحسين-مكتبة/ب/بوابة-جودة.py
  لكن لا تُفرض تلقائيًا على كل تصدير؛ هنا تُربط بمسار التصدير القانوني.
- 14: فجوة LUFS حوار/مؤثرات مقاسة من كليبات المسارات الفعلية (لا مقارنة
  ثوابت بثوابت كما كان feedback_sfx_too_low(target, ceiling))، واقتراح رفع
  مؤثر خافت لأرضية مسموعة بسقف لا يحجب الحوار. اقتراح/تقرير فقط:
  لا تطبيق صامت ولا تعديل مكس — applied=False دائمًا وبانتظار اعتماد.
- 15: ظلمة مقاسة (mean luma) تحجب الاعتماد حتى إصلاح الإضاءة/اللون
  والجرافيك معًا كبند look-pass واحد لا ينقسم: نصف إصلاح = محجوب.

الثوابت المسماة أدناه مقترحات معلنة بانتظار تأكيد المستخدم (Prompt 14
يطلب أرقامًا مقترحة موسومة للتأكيد لا تركها فارغة)، ما عدا ما هو قائم
أصلًا في audio.py/proof.py/feedback_dark فيُعاد استخدامه بنفس قيمته.
تجاوز المشروع ممكن من audio/house_spec ويُسجَّل مصدر كل ثابت في التقرير.

غياب البيانات خطأ صريح في التقرير والحكم (blocked) لا صمت ولا افتراض،
لكن الوحدة لا ترفع استثناءً يهدم التصدير: الناتج يبقى مسودة مراجعة
والحجب يظهر في ok/delivery_blocked عند المستدعي.
لا ثري دي، لا نشر، لا مدفوع، لا حذف آلي، لا فرض من مركّب.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys

# ------------------------------------------------------------------ ثوابت
# 08 — هدف افتراضي قائم (audio.TARGET_LUFS / proof lufs_target)؛ هدف
# المشروع audio.target_lufs يتقدم عليه. نطاق التحذير/الفشل نسبي للهدف
# ويعيد إنتاج حدود proof/بوابة-جودة حرفيًا عند الهدف -16:
# تحذير خارج [-19,-13]، فشل فوق -9، صمت تحت -50، ذروة فوق -1 dBTP.
LUFS_TARGET_DEFAULT = -16.0
LUFS_WARN_BELOW_TARGET_DB = 3.0
LUFS_WARN_ABOVE_TARGET_DB = 3.0
LUFS_FAIL_ABOVE_TARGET_DB = 7.0
LUFS_SILENT_BELOW = -50.0
TRUE_PEAK_FAIL_DBTP = -1.0
# جرافيك ثابت: عتبتا بوابة-جودة القائمتان (>3ث قوي، 1.5–3ث تحذير).
STATIC_GRAPHIC_STRONG_S = 3.0
STATIC_GRAPHIC_WARN_S = 1.5

# 14 — سقف/هامش قائمان في audio.py (SFX_CEILING_LUFS/SFX_BELOW_VOICE_DB)
# وفجوة feedback_sfx_too_low القائمة (18) وحد رفع sfx_gain_db القائم (+6).
# الأرضية المسموعة وحدها رقم جديد مقترح بانتظار تأكيد المستخدم.
SFX_CEILING_LUFS = -28.0            # قائم: سقف مطلق للمؤثر قبل المكس
SFX_BELOW_DIALOGUE_DB = 12.0        # قائم: المؤثر أخفض من الحوار بهذا على الأقل
SFX_MAX_GAP_DB = 18.0               # قائم: فجوة أكبر = خافت (feedback 14)
SFX_MAX_RAISE_DB = 6.0              # قائم: أقصى رفع مقترح دفعة واحدة
SFX_AUDIBLE_FLOOR_LUFS = -38.0      # مقترح جديد — بانتظار تأكيد المستخدم

# 15 — عتبة feedback_dark القائمة.
DARK_LUMA_THRESHOLD = 0.18

REPORT_NAME = "تقرير-بوابات-تصدير-08-14-15.txt"

GRAPHIC_TYPES = {"graphic", "graphics", "title", "card", "callout",
                 "checklist", "schedule", "figure", "door", "overlay",
                 "lower-third", "image"}
_SFX_HINTS = ("sfx", "مؤثر", "مؤثرات", "fx", "sound-effect", "sound_effect")
_DIALOGUE_HINTS = ("dialogue", "voice", "حوار", "راو", "سرد", "تعليق",
                   "narration", "speech")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


# ------------------------------------------------------------------ قياس
def measure_lufs(path, start=None, duration=None):
    """LUFS متكامل + ذروة حقيقية عبر loudnorm print؛ None إن تعذر/صمت تام.

    start/duration لقص مقطع كليب من مصدره قبل القياس."""
    if not path or not os.path.isfile(path):
        return None
    cmd = ["ffmpeg", "-v", "info"]
    if start is not None:
        cmd += ["-ss", f"{float(start):.6f}"]
    if duration is not None:
        cmd += ["-t", f"{float(duration):.6f}"]
    cmd += ["-i", path, "-vn", "-af", "loudnorm=print_format=json",
            "-f", "null", "-"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    try:
        j = json.loads(m.group(0))
        f = lambda v: None if float(v) == float("-inf") else round(float(v), 2)
        return {"lufs": f(j["input_i"]), "true_peak_dbtp": f(j["input_tp"])}
    except (ValueError, KeyError, TypeError):
        return None


def measure_mean_luma(path):
    """متوسط إضاءة 0..1 عبر signalstats (نفس طريقة مشغّل-موحد._mean_luma)."""
    if not path or not os.path.isfile(path):
        return None
    try:
        r = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", path, "-an", "-vf",
             "fps=2,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
             "-f", "null", "-"], capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired):
        return None
    vals = [float(x) for x in re.findall(r"YAVG=([\d.]+)", r.stderr)]
    return round(sum(vals) / len(vals) / 255.0, 4) if vals else None


# ------------------------------------------------------------------ 08 صوت
def evaluate_loudness(measured, target_lufs):
    """حكم LUFS الناتج ضد الهدف: pass/warn/fail صريح بأسبابه."""
    if not _num(target_lufs):
        return {"verdict": "blocked", "measured_lufs": None,
                "target_lufs": target_lufs,
                "errors": [f"هدف LUFS غير صالح: {target_lufs!r} — لا افتراض صامت"],
                "fails": [], "warns": []}
    lo = target_lufs - LUFS_WARN_BELOW_TARGET_DB
    hi = target_lufs + LUFS_WARN_ABOVE_TARGET_DB
    fail_above = target_lufs + LUFS_FAIL_ABOVE_TARGET_DB
    out = {"target_lufs": float(target_lufs), "warn_range_lufs": [lo, hi],
           "fail_above_lufs": fail_above, "silent_below_lufs": LUFS_SILENT_BELOW,
           "true_peak_fail_dbtp": TRUE_PEAK_FAIL_DBTP,
           "measured_lufs": None, "true_peak_dbtp": None,
           "deviation_db": None, "fails": [], "warns": [], "errors": []}
    if not measured or measured.get("lufs") is None:
        out["errors"].append("LUFS الناتج غير قابل للقياس (صمت تام أو بلا مسار صوت "
                             "أو ملف تالف) — خطأ صريح لا نجاح ضمني")
        out["verdict"] = "blocked"
        return out
    lufs = float(measured["lufs"])
    peak = measured.get("true_peak_dbtp")
    out["measured_lufs"] = lufs
    out["true_peak_dbtp"] = peak
    out["deviation_db"] = round(lufs - float(target_lufs), 2)
    if lufs < LUFS_SILENT_BELOW:
        out["fails"].append(f"الصوت صامت عمليًا: {lufs} LUFS تحت {LUFS_SILENT_BELOW}")
    elif lufs > fail_above:
        out["fails"].append(f"علو مفرط مرفوض: {lufs} LUFS فوق حد الرفض {fail_above} "
                            f"(الهدف {target_lufs})")
    elif not lo <= lufs <= hi:
        out["warns"].append(f"LUFS {lufs} خارج نطاق التحذير [{lo}, {hi}] "
                            f"(الهدف {target_lufs}، انحراف {out['deviation_db']:+}dB)")
    if peak is not None and peak > TRUE_PEAK_FAIL_DBTP:
        out["fails"].append(f"ذروة حقيقية مرفوضة: {peak} dBTP فوق {TRUE_PEAK_FAIL_DBTP}")
    out["verdict"] = "fail" if out["fails"] else "warn" if out["warns"] else "pass"
    return out


# ------------------------------------------------------------------ 08 جرافيك
def _curve_keyframes(curve):
    """نقاط منحنى graph_curves بأشكاله المعروفة: {keyframes:[{t,value}]}
    أو قائمة نقاط مباشرة. يعيد [(t, value)] الصالحة فقط."""
    pts = []
    raw = curve.get("keyframes") if isinstance(curve, dict) else curve
    if not isinstance(raw, list):
        return pts
    for p in raw:
        if isinstance(p, dict) and _num(p.get("value")):
            pts.append((float(p.get("t", 0.0)) if _num(p.get("t")) else 0.0,
                        float(p["value"])))
        elif isinstance(p, (list, tuple)) and len(p) >= 2 and _num(p[1]):
            pts.append((float(p[0]) if _num(p[0]) else 0.0, float(p[1])))
    return pts


def _graphic_animation(clip_id, clip, curves_by):
    """هل للجرافيك حركة keyframes فعلية؟ نقطتان بقيمة واحدة = ثابت،
    ونقطة واحدة = لا حركة، وmotion معلن متحرك يُحسب حركة."""
    curves = curves_by.get(clip_id) if isinstance(curves_by, dict) else None
    n_kf, animated_curves = 0, []
    if isinstance(curves, dict):
        for name, curve in curves.items():
            pts = _curve_keyframes(curve)
            n_kf += len(pts)
            if len(pts) >= 2 and max(v for _, v in pts) - min(v for _, v in pts) > 1e-9:
                animated_curves.append(name)
    raw_kf = clip.get("keyframes") or clip.get("كي_فريم") or []
    if isinstance(raw_kf, list) and raw_kf:
        pts = _curve_keyframes(raw_kf)
        n_kf += len(pts) or len(raw_kf)
        if len(pts) >= 2 and max(v for _, v in pts) - min(v for _, v in pts) > 1e-9:
            animated_curves.append("keyframes")
    motion = str(clip.get("motion", "")).strip().lower()
    motion_animated = motion not in ("", "none", "static", "ثابت")
    staggered = any(isinstance(clip.get(k), list) and len(clip[k]) >= 2
                    for k in ("items", "rows"))
    return {"keyframes": n_kf, "animated_curves": animated_curves,
            "motion": motion or None,
            "animated": bool(animated_curves or motion_animated or staggered)}


def _clip_duration(clip):
    if _num(clip.get("duration")):
        return float(clip["duration"])
    if _num(clip.get("source_out")):
        return float(clip["source_out"]) - float(clip.get("source_in") or 0.0)
    if _num(clip.get("start")) and _num(clip.get("end")):
        return float(clip["end"]) - float(clip["start"])
    return None


def scan_graphics(project):
    """كل جرافيك ظاهر في المشروع الموحّد: صورة/نص غير كابشن على مسار
    فيديو + عناصر جرافيك معلنة في house_spec. الكابشن وحده لا يُحسب
    (ثباته مقصود) والمخفي لا يُرندر فيُستبعد معلنًا لا صامتًا."""
    house = project.get("house_spec") or {}
    curves_by = house.get("graph_curves") or {}
    intentional = set(house.get("static_graphics_intentional") or [])
    items, excluded_hidden = [], 0
    tracks = ((project.get("timeline") or {}).get("tracks") or [])
    for tr in tracks:
        if not isinstance(tr, dict):
            continue
        for clip in tr.get("clips") or []:
            if not isinstance(clip, dict):
                continue
            is_graphic = (tr.get("kind") == "video"
                          and clip.get("kind") in ("image", "text"))
            if not is_graphic:
                continue
            if tr.get("hidden"):
                excluded_hidden += 1
                continue
            items.append(_graphic_item(clip.get("id", "?"), clip, curves_by,
                                       intentional, f"مسار {tr.get('id')}"))
    # عناصر جرافيك معلنة خارج التايملاين (house_spec.graphics وأخواتها)
    for key in ("graphics", "graphic_layers", "overlays"):
        for i, el in enumerate(house.get(key) or []):
            if isinstance(el, dict) and str(el.get("type", "graphic")).lower() \
                    in GRAPHIC_TYPES:
                items.append(_graphic_item(el.get("id", f"{key}[{i}]"), el,
                                           curves_by, intentional, f"house_spec.{key}"))
    return {"items": items, "excluded_hidden": excluded_hidden,
            "static_strong": [g for g in items if g["verdict"] == "static_strong"],
            "static_warn": [g for g in items if g["verdict"] == "static_warn"]}


def _graphic_item(gid, clip, curves_by, intentional, where):
    anim = _graphic_animation(gid, clip, curves_by)
    dur = _clip_duration(clip)
    if anim["animated"]:
        verdict = "animated"
    elif gid in intentional:
        verdict = "static_intentional_declared"
    elif dur is None:
        verdict = "static_unknown_duration"
    elif dur > STATIC_GRAPHIC_STRONG_S:
        verdict = "static_strong"
    elif dur > STATIC_GRAPHIC_WARN_S or anim["keyframes"] == 1:
        verdict = "static_warn"
    else:
        verdict = "static_short_ok"
    return {"id": gid, "where": where, "duration_s": dur,
            "keyframes": anim["keyframes"],
            "animated_curves": anim["animated_curves"],
            "motion": anim["motion"], "verdict": verdict}


def evaluate_graphics(project):
    scan = scan_graphics(project)
    warns, errors = [], []
    for g in scan["items"]:
        msg = (f"جرافيك «{g['id']}» ({g['where']}) مدة={g['duration_s']}ث "
               f"كي_فريم={g['keyframes']}")
        if g["verdict"] == "static_strong":
            warns.append("تحذير صريح 08: جرافيك ثابت بلا keyframes متحركة "
                         f"أطول من {STATIC_GRAPHIC_STRONG_S}ث — {msg}؛ يحتاج حركة "
                         "أو تصريح ثبات مقصود في house_spec.static_graphics_intentional")
        elif g["verdict"] == "static_warn":
            warns.append(f"تحذير 08: جرافيك شبه ثابت — {msg}")
        elif g["verdict"] == "static_unknown_duration":
            errors.append(f"جرافيك ثابت بمدة غير محسومة — {msg}؛ لا حكم صامت")
        elif g["verdict"] == "static_intentional_declared":
            warns.append(f"جرافيك ثابت بتصريح مقصود مسجل — {msg}")
    verdict = "blocked" if errors else "warn" if warns else "pass"
    return {"verdict": verdict, "items": scan["items"],
            "excluded_hidden": scan["excluded_hidden"],
            "static_strong_count": len(scan["static_strong"]),
            "static_warn_count": len(scan["static_warn"]),
            "warns": warns, "errors": errors, "fails": []}


# ------------------------------------------------------------------ 14 مؤثرات
def sfx_constants(audio_cfg):
    """ثوابت 14 من المشروع إن صُرّح بها وإلا المقترحات المسماة، مع مصدر كل ثابت."""
    cfg = audio_cfg or {}
    spec = [("sfx_audible_floor_lufs", "sfx_floor_lufs", SFX_AUDIBLE_FLOOR_LUFS),
            ("sfx_ceiling_lufs", "sfx_ceiling_lufs", SFX_CEILING_LUFS),
            ("sfx_below_dialogue_db", "below_voice_db", SFX_BELOW_DIALOGUE_DB),
            ("sfx_max_gap_db", "sfx_max_gap_db", SFX_MAX_GAP_DB),
            ("sfx_max_raise_db", "sfx_max_raise_db", SFX_MAX_RAISE_DB)]
    out, errors = {}, []
    for name, key, default in spec:
        if key in cfg and cfg[key] is not None:
            if _num(cfg[key]):
                out[name] = {"value": float(cfg[key]),
                             "source": f"audio.{key} (مشروع أو افتراضي مدمج)"}
            else:
                errors.append(f"ثابت 14 غير صالح audio.{key}={cfg[key]!r} — لا افتراض صامت")
                out[name] = {"value": None, "source": f"مشروع audio.{key} (فاسد)"}
        else:
            out[name] = {"value": default,
                         "source": "مقترح معلن بانتظار تأكيد المستخدم"}
    return out, errors


def sfx_suggestion(dialogue_lufs, sfx_lufs, consts):
    """اقتراح رفع مؤثر خافت لأرضية مسموعة بسقف لا يحجب الحوار.

    لا تطبيق هنا أبدًا: applied=False وpending_review=True؛ الرقم المقترح
    كسب dB يضعه الإنسان/اعتماد صريح في gain_db ثم يعيد التصدير والقياس."""
    floor = consts["sfx_audible_floor_lufs"]["value"]
    ceiling_abs = consts["sfx_ceiling_lufs"]["value"]
    below = consts["sfx_below_dialogue_db"]["value"]
    max_gap = consts["sfx_max_gap_db"]["value"]
    max_raise = consts["sfx_max_raise_db"]["value"]
    ceiling = min(ceiling_abs, dialogue_lufs - below)
    eff_floor = min(floor, ceiling)
    gap = round(dialogue_lufs - sfx_lufs, 2)
    out = {"dialogue_lufs": dialogue_lufs, "sfx_lufs": sfx_lufs, "gap_db": gap,
           "audible_floor_lufs": floor, "effective_floor_lufs": round(eff_floor, 2),
           "ceiling_lufs": round(ceiling, 2),
           "floor_capped_by_ceiling": eff_floor < floor,
           "applied": False, "pending_review": True}
    if sfx_lufs > ceiling:
        out.update(status="too_loud_masks_dialogue_risk",
                   suggested_gain_db=round(ceiling - sfx_lufs, 2),
                   note="المؤثر فوق سقف حجب الحوار — اقتراح خفض فقط، لا تطبيق آلي")
    elif sfx_lufs < eff_floor or gap > max_gap:
        need = eff_floor - sfx_lufs
        gain = min(need, max_raise)
        out.update(status="too_quiet",
                   suggested_gain_db=round(gain, 2),
                   reaches_floor=bool(gain >= need - 1e-9),
                   shortfall_db=round(max(0.0, need - gain), 2),
                   note=("رفع مقترح لأرضية مسموعة دون سقف الحجب — بانتظار اعتماد، "
                         "لا تطبيق صامت" if gain >= need - 1e-9 else
                         f"حد الرفع الواحد +{max_raise}dB لا يبلغ الأرضية؛ النقص "
                         "يبقى معلنًا ويحتاج اعتمادًا/مصدرًا أعلى لا رفعًا أعمى"))
    else:
        out.update(status="audible_within_ceiling", suggested_gain_db=0.0,
                   reaches_floor=True, shortfall_db=0.0,
                   note="المؤثر مسموع وتحت سقف الحجب")
    out["resulting_lufs_if_applied"] = round(sfx_lufs + out["suggested_gain_db"], 2)
    return out


def classify_audio_tracks(project):
    """تصنيف مسارات الصوت حوار/مؤثرات: تصريح house_spec.audio_roles أولًا
    ثم تلميح اسم المسار. غير المصنف يُعلن لا يُخمَّن."""
    roles = (project.get("house_spec") or {}).get("audio_roles") or {}
    dialogue, sfx, unclassified = [], [], []
    for tr in ((project.get("timeline") or {}).get("tracks") or []):
        if not isinstance(tr, dict) or tr.get("kind") != "audio" or tr.get("muted"):
            continue
        declared = str(roles.get(tr.get("id"), "")).strip().lower()
        tid = str(tr.get("id", "")).lower()
        # نفس قيم stems-حوار-سرير المعلنة حرفيًا: دور يقبله stems
        # (fx/narration/سرد…) لا يجوز أن يختفي هنا فيخرج 14 بـNA نظيف
        if declared in ("sfx", "fx", "مؤثر", "مؤثرات",
                        "sound-effect", "sound_effect"):
            sfx.append(tr)
        elif declared in ("dialogue", "voice", "narration", "speech",
                          "حوار", "راوٍ", "راوي", "سرد", "تعليق",
                          "تعليق-صوتي"):
            dialogue.append(tr)
        elif any(h in tid for h in _SFX_HINTS):
            sfx.append(tr)
        elif any(h in tid for h in _DIALOGUE_HINTS):
            dialogue.append(tr)
        else:
            unclassified.append(tr)
    return dialogue, sfx, unclassified


def _measure_track_clips(tracks, base_dir):
    """قياس كل كليب صوت من مصدره بمقطعه وكسبه، ومتوسط طاقة مرجح بالمدة."""
    clips, errors = [], []
    for tr in tracks:
        for clip in tr.get("clips") or []:
            if not isinstance(clip, dict) or clip.get("kind") != "audio":
                continue
            src = clip.get("source") or ""
            path = src if os.path.isabs(src) else os.path.join(base_dir or "", src)
            dur = _clip_duration(clip)
            meas = measure_lufs(path, start=float(clip.get("source_in") or 0.0),
                                duration=dur)
            if not meas or meas.get("lufs") is None:
                errors.append(f"كليب صوت «{clip.get('id')}» على مسار «{tr.get('id')}» "
                              f"غير قابل لقياس LUFS من مصدره {src!r} — خطأ صريح")
                continue
            gain = float(clip.get("gain_db") or 0.0)
            clips.append({"id": clip.get("id"), "track_id": tr.get("id"),
                          "source": src, "duration_s": dur, "gain_db": gain,
                          "measured_lufs": meas["lufs"],
                          "effective_lufs": round(meas["lufs"] + gain, 2)})
    combined = None
    if clips:
        weights = [c["duration_s"] if _num(c["duration_s"]) and c["duration_s"] > 0
                   else 1.0 for c in clips]
        energy = sum(w * 10 ** (c["effective_lufs"] / 10.0)
                     for c, w in zip(clips, weights))
        combined = round(10 * math.log10(energy / sum(weights)), 2)
    return clips, combined, errors


def _stem_summary(stems, consts):
    """ملخص قياسات stems مستخرجة (stems-حوار-سرير.py) لقسم 14:
    LUFS كل جانب مرندر على التايملاين وفجوتا حوار−سرير/حوار−مؤثرات،
    واقتراح stem-level بنفس ثوابت 14 وسقفه — applied=False دائمًا.
    الاقتراح العامل للتحذير يبقى per-clip (أرضية مسموعة لكل مؤثر
    بذاته؛ stem متكامل على تايملاين طويل يعاقب التباعد لا الخفوت)،
    وقياس الـstem هو فحص المرآة الحرفي لبرومبت 14 بين مسارين."""
    if not isinstance(stems, dict):
        return None
    sides = stems.get("sides") or {}

    def _lufs(side):
        m = (sides.get(side) or {}).get("measured") or {}
        return m.get("integrated_lufs")

    dlg, bed, sfx = _lufs("dialogue"), _lufs("bed"), _lufs("sfx")
    summary = {
        "dialogue_stem_lufs": dlg, "bed_stem_lufs": bed,
        "sfx_stem_lufs": sfx,
        "dialogue_to_bed_db": round(dlg - bed, 2)
        if _num(dlg) and _num(bed) else None,
        "dialogue_to_sfx_db": round(dlg - sfx, 2)
        if _num(dlg) and _num(sfx) else None,
        "stem_paths": {s: (sides.get(s) or {}).get("path")
                       for s in ("dialogue", "bed", "sfx")},
        "stem_status": {s: (sides.get(s) or {}).get("status")
                        for s in ("dialogue", "bed", "sfx")},
        "absent_declared": stems.get("absent_declared"),
        "complete": stems.get("complete"),
        "errors": stems.get("errors") or [],
        "applied": False,
    }
    if _num(dlg) and _num(sfx) and all(
            c["value"] is not None for c in consts.values()):
        summary["stem_suggestion"] = dict(
            sfx_suggestion(dlg, sfx, consts),
            basis="stem_integrated_full_timeline",
            note="اقتراح على فجوة مسارين مرندرين — بانتظار اعتماد، "
                 "لم يُطبق؛ التحذير العامل per-clip كما كان")
    return summary


def evaluate_sfx(project, base_dir, audio_cfg, stems=None):
    consts, const_errors = sfx_constants(audio_cfg)
    out = {"constants": consts,
           "constants_pending_user_confirmation": any(
               c["source"].startswith("مقترح") for c in consts.values()),
           "applied": False, "warns": [], "errors": list(const_errors),
           "fails": []}
    stem_summary = _stem_summary(stems, consts)
    if stem_summary is not None:
        out["stems"] = stem_summary
    if const_errors:
        out["verdict"] = "blocked"
        return out
    dialogue_tr, sfx_tr, unclassified = classify_audio_tracks(project)
    out["dialogue_tracks"] = [t.get("id") for t in dialogue_tr]
    out["sfx_tracks"] = [t.get("id") for t in sfx_tr]
    out["unclassified_audio_tracks"] = [t.get("id") for t in unclassified]
    if isinstance(stems, dict):
        # تصنيف stems أوسع (موسيقى/سرير معروفان): مسار موسيقى ليس
        # «غير مصنف» في 14، وغير المصنف الحقيقي وحده يبقى معلنًا.
        cls = stems.get("classification") or {}
        if "unclassified_audio_tracks" in cls:
            out["unclassified_audio_tracks"] = list(
                cls["unclassified_audio_tracks"])
        if cls.get("bed_music_tracks"):
            out["bed_music_tracks"] = list(cls["bed_music_tracks"])
    if not sfx_tr:
        out.update(verdict="not_applicable",
                   note="لا مسار مؤثرات مصنف في المشروع — 14 لا ينطبق صراحة، "
                        "لا ادعاء فحص مؤثرات مدمجة في الخام")
        if out["unclassified_audio_tracks"]:
            out["warns"].append("مسارات صوت غير مصنفة حوار/مؤثرات: "
                                f"{out['unclassified_audio_tracks']} — صرّح بها في "
                                "house_spec.audio_roles إن كانت مؤثرات")
            out["verdict"] = "warn"
        return out
    if not dialogue_tr:
        out["errors"].append("مسار مؤثرات بلا مسار حوار مصنف — فجوة LUFS غير "
                             "قابلة للحساب؛ صرّح بالأدوار في house_spec.audio_roles")
        out["verdict"] = "blocked"
        return out
    d_clips, d_lufs, d_err = _measure_track_clips(dialogue_tr, base_dir)
    s_clips, s_lufs, s_err = _measure_track_clips(sfx_tr, base_dir)
    out["dialogue_clips"], out["sfx_clips"] = d_clips, s_clips
    out["errors"] += d_err + s_err
    if d_lufs is None or s_lufs is None:
        out["errors"].append("تعذر قياس LUFS الحوار أو المؤثرات من المصادر — "
                             "لا اقتراح بلا قياس")
        out["verdict"] = "blocked"
        return out
    out["dialogue_lufs"], out["sfx_lufs"] = d_lufs, s_lufs
    out["gap_db"] = round(d_lufs - s_lufs, 2)
    out["combined"] = sfx_suggestion(d_lufs, s_lufs, consts)
    out["per_clip"] = [dict(clip_id=c["id"],
                            **sfx_suggestion(d_lufs, c["effective_lufs"], consts))
                       for c in s_clips]
    for s in [out["combined"]] + out["per_clip"]:
        if s["status"] == "too_quiet":
            out["warns"].append(
                f"تحذير 14: مؤثر خافت (فجوة {s['gap_db']}dB تحت الحوار، "
                f"{s['sfx_lufs']} LUFS) — اقتراح رفع +{s['suggested_gain_db']}dB "
                f"نحو أرضية {s['effective_floor_lufs']} بسقف {s['ceiling_lufs']}؛ "
                "اقتراح بانتظار اعتماد، لم يُطبق")
        elif s["status"] == "too_loud_masks_dialogue_risk":
            out["warns"].append(
                f"تحذير 14/08: مؤثر فوق سقف حجب الحوار ({s['sfx_lufs']} > "
                f"{s['ceiling_lufs']} LUFS) — اقتراح خفض {s['suggested_gain_db']}dB، "
                "لم يُطبق")
    out["warns"] = list(dict.fromkeys(out["warns"]))  # مجمع/كليب واحد لا يكرر
    out["verdict"] = "blocked" if out["errors"] else \
        "warn" if out["warns"] else "pass"
    return out


# ------------------------------------------------------------------ 15 ظلمة+جرافيك
def evaluate_look_pass(mean_luma, project, graphics):
    """بند look-pass واحد لا ينقسم: ظلمة مقاسة تحجب الاعتماد حتى
    lighting_fix_done وgraphics_fix_done معًا في house_spec.look_pass_15.
    تصريح جرافيك منجز مع جرافيك ثابت قوي باقٍ = تناقض محجوب."""
    house = project.get("house_spec") or {}
    decl = house.get("look_pass_15") or {}
    threshold = decl.get("luma_threshold", DARK_LUMA_THRESHOLD) \
        if isinstance(decl, dict) else DARK_LUMA_THRESHOLD
    out = {"mean_luma": mean_luma, "dark_threshold": threshold,
           "look_pass_item": "look_pass_15 (إضاءة/لون + جرافيك معًا — بند واحد)",
           "warns": [], "errors": [], "fails": []}
    if not _num(threshold):
        out["errors"].append(f"عتبة ظلمة غير صالحة: {threshold!r} — لا افتراض صامت")
        out["verdict"] = "blocked"
        out["sign_off_blocked"] = True
        return out
    if mean_luma is None:
        out["errors"].append("متوسط إضاءة الناتج غير قابل للقياس — بوابة 15 "
                             "محجوبة صراحة لا ناجحة ضمنيًا")
        out["verdict"] = "blocked"
        out["sign_off_blocked"] = True
        return out
    dark = mean_luma < float(threshold)
    out["dark"] = dark
    if not dark:
        out.update(verdict="pass", sign_off_blocked=False,
                   note=f"إضاءة مقاسة {mean_luma} فوق عتبة الظلمة {threshold} — "
                        "look-pass غير مطلوب")
        return out
    lighting = bool(isinstance(decl, dict) and decl.get("lighting_fix_done"))
    graphics_done = bool(isinstance(decl, dict) and decl.get("graphics_fix_done"))
    out["lighting_fix_done"], out["graphics_fix_done"] = lighting, graphics_done
    out["declaration_note"] = decl.get("note") if isinstance(decl, dict) else None
    static_strong = (graphics or {}).get("static_strong_count", 0)
    if lighting and graphics_done and static_strong:
        out["fails"].append(
            f"تناقض 15: look-pass معلن منجزًا لكن {static_strong} جرافيك ثابتًا "
            "قويًا بلا keyframes باقٍ — الاعتماد محجوب حتى إصلاح الجرافيك فعلًا")
    elif lighting and graphics_done:
        out.update(verdict="pass_declared", sign_off_blocked=False,
                   note="ظلمة مقاسة باقية بعد إصلاحين معلنين معًا في بند look-pass "
                        "واحد (تصريح مسجل، لا تحقق بصري بشري) — الاعتماد غير محجوب")
        return out
    else:
        missing = [n for n, done in (("إضاءة/لون", lighting),
                                     ("جرافيك", graphics_done)) if not done]
        out["fails"].append(
            f"بوابة 15: صورة مظلمة مقاسة (luma {mean_luma} < {threshold}) "
            f"وlook-pass ناقص ({' + '.join(missing)}) — الاعتماد محجوب حتى "
            "إصلاح الظلمة والجرافيك معًا كبند واحد لا ينقسم؛ صرّح بالإنجازين "
            "في house_spec.look_pass_15 بعد تنفيذهما فعلًا")
    out["verdict"] = "blocked"
    out["sign_off_blocked"] = True
    return out


# ------------------------------------------------------------------ تجميع+تقرير
def run_gates(final_path, project, base_dir=None, audio_cfg=None,
              report_dirs=None, stems=None):
    """تشغيل 08/14/15 على ناتج فعلي + مشروع موحّد dict، وكتابة تقرير
    بجانب الناتج. لا يرفع استثناءً لبيانات ناقصة: errors + blocked صريح.
    stems اختيارية من stems-حوار-سرير.extract_stems: تُغذّي قسم 14
    بقياسات مسارين مرندرين وتصنيف أوسع (موسيقى/سرير)، وغيابها يبقي
    السلوك القائم حرفيًا."""
    errors = []
    if not isinstance(project, dict) or not isinstance(
            project.get("timeline"), dict):
        errors.append("بيانات مشروع ناقصة/غير موحّدة — بوابات الجرافيك/المؤثرات/"
                      "look-pass بلا مرجع؛ خطأ صريح لا تخطي صامت")
        project = project if isinstance(project, dict) else {}
    if not final_path or not os.path.isfile(final_path):
        errors.append(f"ناتج التصدير غير موجود للقياس: {final_path!r}")
    cfg = audio_cfg if isinstance(audio_cfg, dict) else {}
    target = cfg.get("target_lufs", LUFS_TARGET_DEFAULT)

    loud = evaluate_loudness(measure_lufs(final_path), target) \
        if final_path and os.path.isfile(final_path) else \
        evaluate_loudness(None, target)
    graphics = evaluate_graphics(project)
    sfx = evaluate_sfx(project, base_dir, cfg, stems=stems)
    look = evaluate_look_pass(measure_mean_luma(final_path), project, graphics)

    all_errors = errors + loud["errors"] + graphics["errors"] \
        + sfx["errors"] + look["errors"]
    fails = loud["fails"] + look["fails"]
    warns = loud["warns"] + graphics["warns"] + sfx["warns"] + look["warns"]
    # حجب ok/الاعتماد: فشل LUFS (كحدود proof القائمة) + حجب 15 + خطأ بيانات.
    # تحذيرات 08 جرافيك/14 اقتراح صريحة في التقرير ولا تقلب ok وحدها
    # (Prompt 08: fails OR warns؛ والحجب الصريح منصوص في 15).
    blocks_ok = bool(all_errors or loud["verdict"] == "fail"
                     or look.get("sign_off_blocked"))
    verdict = "blocked" if all_errors or look["verdict"] == "blocked" else \
        "fail" if fails else "warn" if warns else "pass"
    report = {
        "schema": "story-nox-export-gates-08-14-15/1",
        "final": os.path.abspath(final_path) if final_path else None,
        "verdict": verdict,
        "sign_off_blocked": bool(blocks_ok),
        "blocks_ok": blocks_ok,
        "prompt08_loudness": loud,
        "prompt08_graphics": graphics,
        "prompt14_sfx": sfx,
        "prompt15_look_pass": look,
        "errors": all_errors, "fails": fails, "warns": warns,
        "delivery_blocked": (fails + all_errors) if blocks_ok else [],
        "applied_changes": [],
        "note": "14 اقتراح فقط لم يُطبق؛ لا تعديل مكس/ناتج من هذه البوابات",
    }
    dirs = report_dirs or ([os.path.dirname(os.path.abspath(final_path))]
                           if final_path else [])
    paths = []
    for d in dirs:
        if not d:
            continue
        try:
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, REPORT_NAME)
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(render_report(report))
            os.replace(tmp, p)
            paths.append(p)
        except OSError as e:
            report["errors"].append(f"تعذرت كتابة تقرير البوابات في {d}: {e}")
            report["verdict"] = "blocked"
            report["sign_off_blocked"] = report["blocks_ok"] = True
            report["delivery_blocked"] = report["fails"] + report["errors"]
    report["report_paths"] = paths
    report["report_path"] = paths[0] if paths else None
    return report


def render_report(r):
    lines = ["تقرير بوابات تصدير 08/14/15 — Story Nox",
             "=" * 52,
             f"الناتج: {r.get('final')}",
             f"الحكم: {r['verdict']} | الاعتماد محجوب: "
             f"{'نعم' if r['sign_off_blocked'] else 'لا'}",
             ""]
    loud, gfx, sfx, look = (r["prompt08_loudness"], r["prompt08_graphics"],
                            r["prompt14_sfx"], r["prompt15_look_pass"])
    lines += ["[08] علو الصوت بعد الرندر",
              f"  مقاس: {loud.get('measured_lufs')} LUFS | هدف: "
              f"{loud.get('target_lufs')} | انحراف: {loud.get('deviation_db')}dB | "
              f"ذروة: {loud.get('true_peak_dbtp')} dBTP | حكم: {loud['verdict']}",
              "[08] جرافيك بلا keyframes",
              f"  عناصر: {len(gfx['items'])} | ثابت قوي: "
              f"{gfx['static_strong_count']} | شبه ثابت: {gfx['static_warn_count']} "
              f"| مخفي مستبعد معلن: {gfx['excluded_hidden']} | حكم: {gfx['verdict']}"]
    for g in gfx["items"]:
        lines.append(f"  - {g['id']} ({g['where']}) مدة={g['duration_s']}ث "
                     f"كي_فريم={g['keyframes']} حكم={g['verdict']}")
    lines += ["[14] مؤثرات خافتة (اقتراح فقط — لم يُطبق شيء)",
              f"  حكم: {sfx['verdict']} | حوار: {sfx.get('dialogue_lufs')} LUFS | "
              f"مؤثرات: {sfx.get('sfx_lufs')} LUFS | فجوة: {sfx.get('gap_db')}dB"]
    if sfx.get("note"):
        lines.append(f"  {sfx['note']}")
    for name, c in (sfx.get("constants") or {}).items():
        lines.append(f"  ثابت {name} = {c['value']} ({c['source']})")
    stem = sfx.get("stems")
    if stem:
        lines.append(
            f"  stems مرندرة: حوار {stem.get('dialogue_stem_lufs')} LUFS | "
            f"سرير {stem.get('bed_stem_lufs')} LUFS | مؤثرات "
            f"{stem.get('sfx_stem_lufs')} LUFS | فجوة حوار−سرير "
            f"{stem.get('dialogue_to_bed_db')}dB | فجوة حوار−مؤثرات "
            f"{stem.get('dialogue_to_sfx_db')}dB | اكتمال "
            f"{stem.get('complete')}")
        sugg = stem.get("stem_suggestion")
        if sugg:
            lines.append(
                f"  اقتراح stem-level: {sugg['status']} كسب مقترح "
                f"{sugg['suggested_gain_db']:+}dB — بانتظار اعتماد، "
                "لم يُطبق")
    comb = sfx.get("combined")
    if comb:
        lines.append(f"  اقتراح مجمع: {comb['status']} كسب مقترح "
                     f"{comb['suggested_gain_db']:+}dB نحو "
                     f"{comb['resulting_lufs_if_applied']} LUFS "
                     f"(أرضية {comb['effective_floor_lufs']}، سقف "
                     f"{comb['ceiling_lufs']}) — بانتظار اعتماد")
    lines += ["[15] ظلمة + جرافيك — look-pass واحد لا ينقسم",
              f"  luma مقاس: {look.get('mean_luma')} | عتبة: "
              f"{look.get('dark_threshold')} | مظلم: {look.get('dark')} | "
              f"حكم: {look['verdict']}"]
    if look.get("note"):
        lines.append(f"  {look['note']}")
    for title, key in (("أخطاء صريحة", "errors"), ("رفض/حجب", "fails"),
                       ("تحذيرات صريحة", "warns")):
        if r[key]:
            lines += ["", title + ":"]
            lines += [f"  - {x}" for x in r[key]]
    lines += ["", "JSON:", json.dumps(r, ensure_ascii=False, indent=1, default=str)]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="بوابات تصدير 08/14/15 على ناتج + مشروع موحّد")
    ap.add_argument("--video", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--base")
    ap.add_argument("--out-dir")
    a = ap.parse_args(argv)
    with open(a.project, encoding="utf-8") as f:
        project = json.load(f)
    base = a.base or os.path.dirname(os.path.abspath(a.project))
    audio_cfg = {"target_lufs": LUFS_TARGET_DEFAULT,
                 **(project.get("audio") or {})}
    rep = run_gates(a.video, project, base_dir=base, audio_cfg=audio_cfg,
                    report_dirs=[a.out_dir] if a.out_dir else None)
    print(render_report(rep))
    return 1 if rep["blocks_ok"] else 0


if __name__ == "__main__":
    sys.exit(main())
