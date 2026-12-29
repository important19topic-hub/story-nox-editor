#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ربط انتقالات Q5 بالمشروع والرندر — إكمال الباقي المعلن في التدقيق
==================================================================
التدقيق (أساس-R/تدقيق-Q-و01-16.txt، تحديث ربط 09/11/13/16 وQ3/Q5):
«Q5 منفذ معزول: انتقالات-Q5.py قواعد R1-R5 بأسباب مسجلة وconform fps
منهجي وانعكاس حركة مقاس من فريمات/فيديو وقفل إيقاع على شبكة معلنة
فقط، 24/24. باقٍ بناء القطع من المشروع وتطبيق conform في الرندر.»

هذه الوحدة هي ذلك الباقي فقط، بلا تعديل برنامج.py ولا انتقالات-Q5.py:
 1) build_cuts_from_project: قائمة قطع/انتقالات من مشروع موحّد
    (story-nox-unified/2 dict أو كائن UnifiedProject) — كليبات مسار
    الفيديو الرئيسي مرتبة زمنيًا، قرار R1-R5 لكل قطع بسببه المسجل
    ومدخلاته، وسمات معلنة من house_spec.q5.cuts["A->B"].
 2) conform_plan_for_project + conform_filter: خطة conform لكل كليب
    فيديو ظاهر بمعدل مصدر مقاس ffprobe، وفلتر ffmpeg فعلي لكل طريقة
    (fps / setpts+rubberband للـretime / minterpolate اختياري).
 3) render_conformed_clip / render_project_conform_preview: رندر حقيقي
    يطبق الفلاتر والقرارات (concat للحاد/المطابق، xfade للإذابة)
    ويقيس fps الناتج ومدته بـffprobe؛ اختلاف عن معدل الخط = خطأ صريح.
 4) q5_gate_for_project: بوابة بنمط q6_gate_for_project القائم، تكتب
    سجل-انتقالات-Q5.json بجانب الناتج وترفع Q5Rejected عند الحجب.

قواعد بناء القطع (كلها مسجلة السبب في التقرير):
 - المسار الرئيسي = أخفض z_order بين مسارات الفيديو الظاهرة الحاملة
   كليبات فيديو؛ بقية مسارات الفيديو تراكب لا قطع متسلسل، وتُستبعد
   بسبب مسجل لكل كليب. الكابشن/الصوت/الصور لا تصنع قطعًا.
 - كليبان متجاوران من نفس المصدر ومتواصلان مصدريًا (source_out للأول
   = source_in للثاني ضمن فريم) = none_continuation بقاعدة R0-project:
   قصّ split داخل لقطة واحدة لا انتقال فيه أصلًا.
 - تداخل زمني داخل المسار الرئيسي = blocked صريح (ليس قطعًا متسلسلًا).
 - فجوة زمنية تُسجل gap_s ولا تُفسَّر دلاليًا من نفسها.
 - السمات الدلالية (shock/scene_change/...) معلنة فقط من
   house_spec.q5.cuts؛ غيابها = افتراضي R5 بسببه، لا استنتاج مخترع.
 - قياس انعكاس الحركة من الفيديو اختياري measure_motion=True
   (ذيل الكليب الأول ورأس الثاني بمقياس انتقالات-Q5 القائم).

حدود صادقة: المعاينة ترندر المسار الرئيسي ومسارات التراكب الظاهرة
فوقه كاملة الإطار بترتيب z_order (بلا صوت تراكب/كابشن/تلوين Q1)
فهي برهان conform+انتقال لا بديل مسار التصدير القانوني؛ minterpolate
مكلف CPU فاختياري صريح والافتراضي fps filter مع judder مسجل في الخطة؛
لا مشاهدة بشرية ولا فحص هاتف، ولا نشر/حذف/مدفوع.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_q5():
    spec = importlib.util.spec_from_file_location(
        "q5_transitions", os.path.join(HERE, "انتقالات-Q5.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["q5_transitions"] = mod
    spec.loader.exec_module(mod)
    return mod


q5 = _load_q5()

# عتبات مسماة: فجوة/تداخل دونها ضجيج تقريب لا حدث تحريري
ADJACENCY_EPS_S = 0.04
# سماح قياس fps الناتج عن معدل الخط (ffprobe يكتب كسرًا مقربًا)
FPS_MEASURE_TOL = 0.02
DURATION_MEASURE_TOL_S = 0.2


class Q5Rejected(RuntimeError):
    """حجب Q5 قبل الرندر/التسليم؛ التقرير الكامل في .report."""

    def __init__(self, report):
        self.report = report
        reasons = [d["reason"] for d in report.get("decisions", [])
                   if d.get("blocks")]
        reasons += (report.get("fps_conform") or {}).get("errors", [])
        reasons += report.get("errors", [])
        super().__init__("Q5 محجوب: " + "؛ ".join(reasons or ["سبب غير مسجل"]))


# ---------------------------------------------------------- تطبيع المشروع
def _get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def project_clips(project, base_dir=None):
    """تطبيع مشروع موحّد (dict أو كائن) إلى قائمة كليبات مسطحة.

    يعيد dict: timeline {width,height,fps} وhouse_spec وclips بكل
    كليب {id,kind,track_id,track_kind,z_order,hidden,source(مطلق),
    timeline_start,duration,source_in,source_out,text}."""
    timeline = _get(project, "timeline")
    if timeline is None:
        raise ValueError("مشروع بلا timeline — لا بناء قطع صامت")
    tracks = _get(timeline, "tracks")
    if tracks is None and hasattr(timeline, "sorted_tracks"):
        tracks = timeline.sorted_tracks()
    if tracks is None:
        raise ValueError("timeline بلا tracks")
    base = os.path.abspath(base_dir) if base_dir else os.getcwd()
    clips = []
    for tr in tracks:
        for c in _get(tr, "clips") or []:
            src = _get(c, "source") or ""
            duration = _get(c, "duration")
            if duration is None:
                duration = _get(c, "length")
            clips.append({
                "id": _get(c, "id"), "kind": _get(c, "kind"),
                "track_id": _get(tr, "id"), "track_kind": _get(tr, "kind"),
                "z_order": _get(tr, "z_order", 0) or 0,
                "hidden": bool(_get(tr, "hidden", False)),
                "source": (os.path.abspath(src) if os.path.isabs(src)
                           else os.path.abspath(os.path.join(base, src)))
                          if src else "",
                "timeline_start": float(_get(c, "timeline_start", 0) or 0),
                "duration": float(duration) if duration is not None else None,
                "source_in": float(_get(c, "source_in", 0) or 0),
                "source_out": _get(c, "source_out"),
                "text": _get(c, "text") or "",
            })
    house = _get(project, "house_spec") or {}
    return {
        "timeline": {"width": _get(timeline, "width"),
                     "height": _get(timeline, "height"),
                     "fps": _get(timeline, "fps")},
        "house_spec": house if isinstance(house, dict) else {},
        "clips": clips,
    }


def _q5_spec(norm):
    spec = (norm["house_spec"].get("q5") or {})
    return spec if isinstance(spec, dict) else {}


def _config_from(spec):
    raw = spec.get("config") or {}
    allowed = set(q5.Q5Config().__dict__)
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"house_spec.q5.config بمفاتيح مجهولة: {sorted(unknown)}")
    return q5.Q5Config(**raw).validate()


def _main_track_clips(norm):
    """كليبات الفيديو الظاهرة على المسار الرئيسي + المستبعدة بأسبابها."""
    video = [c for c in norm["clips"]
             if c["kind"] == "video" and not c["hidden"]
             and c["track_kind"] == "video"]
    video_ids = {id(c) for c in video}
    excluded = [{"clip_id": c["id"],
                 "reason": (f"مسار {c['track_kind']}/{c['kind']}"
                            + (" مخفي" if c["hidden"] else "")
                            + ": لا يصنع قطعًا متسلسلًا")}
                for c in norm["clips"] if id(c) not in video_ids]
    if not video:
        return None, [], excluded
    main_z = min(c["z_order"] for c in video)
    main = sorted([c for c in video if c["z_order"] == main_z],
                  key=lambda c: (c["timeline_start"], str(c["id"])))
    for c in video:
        if c["z_order"] != main_z:
            excluded.append({
                "clip_id": c["id"],
                "reason": (f"مسار فيديو تراكب z_order={c['z_order']} فوق "
                           f"الرئيسي z_order={main_z}: طبقة لا قطع متسلسل")})
    return main[0]["track_id"], main, excluded


# ---------------------------------------------------------- قياس مصدر
def probe_media(path):
    """ffprobe فعلي: fps فيديو (avg ثم r)، مدة، صوت؟ خطأ صريح عند التعذر."""
    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"مصدر Q5 غير موجود: {path}")
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,avg_frame_rate,r_frame_rate,width,height,"
         "nb_frames,duration", "-show_entries", "format=duration",
         "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"ffprobe فشل على {path}: {r.stderr.strip()[:200]}")
    data = json.loads(r.stdout)
    streams = data.get("streams") or []
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    if v is None:
        raise ValueError(f"لا مسار فيديو في {path}")

    def _rate(s):
        try:
            num, den = str(s).split("/")
            return float(num) / float(den) if float(den) else 0.0
        except (ValueError, ZeroDivisionError):
            return 0.0

    fps = _rate(v.get("avg_frame_rate")) or _rate(v.get("r_frame_rate"))
    if fps <= 0:
        raise ValueError(f"fps مصدر غير قابل للقياس في {path}")
    duration = float((data.get("format") or {}).get("duration")
                     or v.get("duration") or 0)
    return {"path": os.path.abspath(path), "fps": round(fps, 5),
            "width": v.get("width"), "height": v.get("height"),
            "duration_s": round(duration, 4),
            "has_audio": any(s.get("codec_type") == "audio" for s in streams)}


# ---------------------------------------------------------- بناء القطع
def build_cuts_from_project(project, base_dir=None, measure_motion=False):
    """قائمة قطع/انتقالات من المشروع، قرار وسبب مسجل لكل قطع.

    السمات المعلنة من house_spec.q5.cuts بمفتاح "from_id->to_id"
    (shock/scene_change/time_jump_s/dialogue_continuous/same_subject/
    action_continuous/subject_pos_a/subject_pos_b/reversal_justification)
    وhouse_spec.q5.beat_grid وhouse_spec.q5.config. measure_motion يقيس
    انعكاس الحركة من ذيل/رأس الكليبين فعليًا بدل إعلانه."""
    norm = project_clips(project, base_dir)
    spec = _q5_spec(norm)
    cfg = _config_from(spec)
    declared_cuts = spec.get("cuts") or {}
    track_id, main, excluded = _main_track_clips(norm)
    errors, decisions = [], []
    if not main:
        errors.append("لا كليبات فيديو ظاهرة على مسار فيديو — لا قطع تُبنى")
    for c in main:
        if c["duration"] is None or c["duration"] <= 0:
            errors.append(f"كليب {c['id']}: مدة مفقودة/غير صالحة ({c['duration']!r})")
    for a, b in zip(main, main[1:]):
        if a["duration"] is None or b["duration"] is None:
            continue
        a_end = a["timeline_start"] + a["duration"]
        gap = round(b["timeline_start"] - a_end, 4)
        cut_id = f"{a['id']}->{b['id']}"
        declared = dict(declared_cuts.get(cut_id) or {})
        base_rec = {"cut_id": cut_id, "from_clip": a["id"], "to_clip": b["id"],
                    "track_id": track_id,
                    "cut_time_s": round(b["timeline_start"], 4),
                    "gap_s": gap,
                    "declared_attributes": sorted(declared),
                    "declared_source": ("house_spec.q5.cuts" if declared
                                        else "none — افتراضي بسببه")}
        if gap < -ADJACENCY_EPS_S:
            errors.append(f"قطع {cut_id}: تداخل {-gap}ث داخل المسار الرئيسي "
                          "— ليس قطعًا متسلسلًا، محجوب")
            decisions.append({**base_rec, "transition": "blocked_overlap",
                              "rule": "R0-project", "duration_s": 0.0,
                              "blocks": True,
                              "reason": f"تداخل زمني {-gap}ث على نفس المسار"})
            continue
        a_out = a["source_out"] if a["source_out"] is not None \
            else a["source_in"] + a["duration"]
        contiguous = (a["source"] and a["source"] == b["source"]
                      and abs(float(a_out) - b["source_in"]) <= ADJACENCY_EPS_S
                      and abs(gap) <= ADJACENCY_EPS_S)
        if contiguous and not declared:
            decisions.append({**base_rec, "transition": "none_continuation",
                              "rule": "R0-project", "duration_s": 0.0,
                              "blocks": False,
                              "reason": ("نفس المصدر ومتواصل مصدريًا "
                                         f"(out={float(a_out):.3f} = in="
                                         f"{b['source_in']:.3f}): قصّ داخل "
                                         "لقطة واحدة، لا انتقال")})
            continue
        cut = {"id": cut_id, "cut_time_s": b["timeline_start"],
               "beat_grid": spec.get("beat_grid"), **declared}
        if measure_motion:
            tail = max(0.0, float(a_out) - 0.5)
            cut["motion_before"] = q5.measure_motion_from_video(
                a["source"], start_s=tail, duration_s=0.5)
            cut["motion_after"] = q5.measure_motion_from_video(
                b["source"], start_s=b["source_in"], duration_s=0.5)
        decision = q5.decide_transition(cut, cfg)
        if gap > ADJACENCY_EPS_S:
            decision["reason"] += f"؛ فجوة زمنية {gap}ث مسجلة بلا تفسير دلالي"
        decisions.append({**base_rec, **decision})
    blocked = bool(errors) or any(d["blocks"] for d in decisions)
    return {"gate": "Q5-project-cuts",
            "verdict": "blocked" if blocked else "pass",
            "blocks_delivery": blocked,
            "main_track_id": track_id,
            "main_clips": [c["id"] for c in main],
            "decisions": decisions, "excluded_clips": excluded,
            "errors": errors,
            "limits": ["سمات دلالية معلنة من house_spec.q5 فقط",
                       "مسار رئيسي واحد يصنع القطع؛ التراكب مستبعد بسببه",
                       "لا مشاهدة بشرية ولا فحص هاتف"]}


# ---------------------------------------------------------- conform
def conform_plan_for_project(project, base_dir=None, conform=None):
    """خطة conform لكل كليب فيديو ظاهر بمعدل مصدر مقاس ffprobe.

    conform الافتراضي من house_spec.q5.conform وإلا True؛ False مع
    مخالف = blocked صريح من خطة Q5 القائمة. مصدر مفقود = خطأ مسجل."""
    norm = project_clips(project, base_dir)
    spec = _q5_spec(norm)
    cfg = _config_from(spec)
    if conform is None:
        conform = spec.get("conform", True)
    timeline_fps = norm["timeline"]["fps"]
    visible = [c for c in norm["clips"]
               if c["kind"] == "video" and not c["hidden"]]
    probes, clips_in, errors = {}, [], []
    for c in visible:
        if c["source"] not in probes:
            try:
                probes[c["source"]] = probe_media(c["source"])
            except (FileNotFoundError, ValueError) as e:
                probes[c["source"]] = None
                errors.append(f"كليب {c['id']}: {e}")
        p = probes[c["source"]]
        if p is not None:
            clips_in.append({"id": c["id"], "fps": p["fps"],
                             "duration_s": c["duration"]})
    plan = q5.plan_fps_conform(clips_in, timeline_fps, cfg, conform)
    by_id = {c["id"]: c for c in visible}
    for entry in plan["plans"]:
        c = by_id[entry["clip_id"]]
        entry["source"] = c["source"]
        entry["track_id"] = c["track_id"]
        # unconformed يُسجل بلا فلتر ليحجب التقرير كاملًا لا ينهار
        entry["video_filter"] = None if entry["method"] == "unconformed" \
            else conform_filter(entry)
        entry["audio_filter"] = None if entry["method"] == "unconformed" \
            else conform_audio_filter(entry)
        entry["effective_duration_s"] = round(
            c["duration"] / entry["speed_factor"], 4) \
            if entry["method"] == "retime_speed" else c["duration"]
    plan["errors"] = errors + plan["errors"]
    plan["verdict"] = "blocked" if plan["errors"] else "pass"
    plan["conform_declared"] = bool(conform)
    return plan


def _fps_str(fps):
    return f"{float(fps):.6g}"


def conform_filter(entry, use_minterpolate=False, segment_duration_s=None):
    """فلتر ffmpeg فعلي لخطة conform كليب واحد.

    none/drop/fps_filter: fps=<خط>:round=near (قفل CFR وحذف/تكرار
    منتظم). retime: setpts بسرعة الخطة ثم قفل fps. رفع معدل غير صحيح
    النسبة مع use_minterpolate=True: minterpolate حركي (مكلف CPU،
    اختياري صريح، الافتراضي fps filter كما هو). minterpolate وحده
    يفقد فريمات الذيل (مقاس benchmark-minterpolate-Q5: 23 بدل 26
    فريمًا عند 12->24) فيُحشى الذيل clone قبل الاستيفاء ويُقص الناتج
    لعدد الفريمات المتوقع بالضبط (مدة المقطع المرندر إن أعطيت وإلا
    output_frames من الخطة)؛ غياب الاثنين خطأ صريح لا فقد صامت.
    unconformed: خطأ صريح لا فلتر صامت."""
    method, tl = entry["method"], entry["timeline_fps"]
    if method == "unconformed":
        raise ValueError(f"كليب {entry.get('clip_id')}: مخالف بلا conform "
                         "— لا فلتر، محجوب")
    if method == "retime_speed":
        return (f"setpts=PTS/{entry['speed_factor']:.6g},"
                f"fps={_fps_str(tl)}:round=near")
    if method == "fps_filter" and use_minterpolate \
            and entry["source_fps"] < tl:
        if segment_duration_s is not None:
            if isinstance(segment_duration_s, bool) or not isinstance(
                    segment_duration_s, (int, float)) or not math.isfinite(
                    segment_duration_s) or segment_duration_s <= 0:
                raise ValueError(
                    f"كليب {entry.get('clip_id')}: مدة مقطع minterpolate "
                    f"غير صالحة ({segment_duration_s!r}) — لا افتراض")
            expected = round(segment_duration_s * tl)
        else:
            expected = entry.get("output_frames")
            if isinstance(expected, bool) or not isinstance(expected, int) \
                    or expected <= 0:
                raise ValueError(
                    f"كليب {entry.get('clip_id')}: minterpolate بلا "
                    "output_frames/مدة مقطع — عدد فريمات الذيل غير "
                    "مضمون، محجوب لا فقد صامت")
        pad_s = 2.0 / float(entry["source_fps"])
        return (f"tpad=stop_mode=clone:stop_duration={pad_s:.6g},"
                f"minterpolate=fps={_fps_str(tl)}:mi_mode=mci:"
                "mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
                f"trim=end_frame={expected},setpts=N/{_fps_str(tl)}/TB")
    return f"fps={_fps_str(tl)}:round=near"


_RUBBERBAND_CACHE = None


def _has_rubberband():
    """rubberband متاح في ffmpeg المحلي؟ (مخبأ؛ فشل الفحص = لا)."""
    global _RUBBERBAND_CACHE
    if _RUBBERBAND_CACHE is None:
        try:
            r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                               capture_output=True, text=True, timeout=30)
            _RUBBERBAND_CACHE = any(
                line.split()[1:2] == ["rubberband"]
                for line in r.stdout.splitlines()
                if len(line.split()) > 1)
        except Exception:
            _RUBBERBAND_CACHE = False
    return _RUBBERBAND_CACHE


def conform_audio_filter(entry):
    """فلتر صوت مصاحب بسرعة retime فقط، وإلا None.

    rubberband أولًا: atempo يقدّم المحتوى ~21ms (priming WSOLA
    مقاس 21 ديسمبر 2026) فيكسر مزامنة الصوت مع setpts؛ عند غياب
    rubberband يبقى atempo بحد priming المعلن."""
    if entry["method"] == "retime_speed":
        if _has_rubberband():
            return f"rubberband=tempo={entry['speed_factor']:.6g}"
        return f"atempo={entry['speed_factor']:.6g}"
    if entry["method"] == "unconformed":
        raise ValueError(f"كليب {entry.get('clip_id')}: مخالف بلا conform")
    return None


# ---------------------------------------------------------- رندر فعلي
def _run_ffmpeg(args, what):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"ffmpeg فشل في {what}: {r.stderr.strip()[:400]}")


def render_conformed_clip(source, out_path, entry, source_in=0.0,
                          duration_s=None, width=None, height=None,
                          use_minterpolate=False, preset="veryfast",
                          crf=18):
    """رندر مقطع كليب واحد بفلتر conform فعلي وقياس الناتج ffprobe.

    يعيد {output, filter, measured{fps,duration_s,has_audio},
    expected_fps, fps_ok} ويرفع خطأ إن خرج fps عن سماح القياس."""
    probe = probe_media(source)
    vf = [f"trim=start={source_in:.4f}"
          + (f":duration={duration_s:.4f}" if duration_s else ""),
          "setpts=PTS-STARTPTS",
          conform_filter(entry, use_minterpolate, duration_s)]
    if width and height:
        vf += [f"scale={int(width)}:{int(height)}:"
               "force_original_aspect_ratio=decrease",
               f"pad={int(width)}:{int(height)}:(ow-iw)/2:(oh-ih)/2",
               "setsar=1"]
    vf.append("format=yuv420p")
    af = [f"atrim=start={source_in:.4f}"
          + (f":duration={duration_s:.4f}" if duration_s else ""),
          "asetpts=PTS-STARTPTS"]
    audio_f = conform_audio_filter(entry)
    if audio_f:
        af.append(audio_f)
    af.append("aresample=48000")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if probe["has_audio"]:
        args = ["-i", source, "-vf", ",".join(vf), "-af", ",".join(af)]
    else:
        # صمت معلن بدل غياب مسار يكسر concat لاحقًا
        args = ["-i", source, "-f", "lavfi", "-i",
                "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-filter_complex",
                f"[0:v]{','.join(vf)}[v];[1:a]{','.join(af)}[a]",
                "-map", "[v]", "-map", "[a]"]
    _run_ffmpeg(args + ["-c:v", "libx264", "-preset", preset,
                        "-crf", str(crf), "-r", _fps_str(entry["timeline_fps"]),
                        "-c:a", "aac", "-ar", "48000", out_path],
                f"رندر conform كليب {entry.get('clip_id')}")
    measured = probe_media(out_path)
    fps_ok = abs(measured["fps"] - entry["timeline_fps"]) <= FPS_MEASURE_TOL
    if not fps_ok:
        raise ValueError(f"fps ناتج conform مقاس {measured['fps']} != خط "
                         f"{entry['timeline_fps']} (كليب {entry.get('clip_id')})")
    return {"output": os.path.abspath(out_path),
            "filter": conform_filter(entry, use_minterpolate, duration_s),
            "audio_filter": audio_f, "source_probe": probe,
            "measured": measured, "expected_fps": entry["timeline_fps"],
            "fps_ok": fps_ok}


def _overlay_clips(norm, main):
    """كليبات تراكب الفيديو الظاهرة فوق الرئيسي بترتيب z ثم الزمن.

    التراكب كامل الإطار 0:0 كالتركيب القانوني؛ كليب بلا مدة/بداية
    صالحة أو بمعرّف مكرر بين كليبات الفيديو الظاهرة = خطأ صريح
    (خطة conform تُفهرس بالمعرّف فالتكرار يخلط الفلاتر صامتًا)."""
    main_ids = {id(c) for c in main}
    visible = [c for c in norm["clips"] if c["kind"] == "video"
               and not c["hidden"] and c["track_kind"] == "video"]
    seen, dup = set(), []
    for c in visible:
        if c["id"] in seen:
            dup.append(c["id"])
        seen.add(c["id"])
    if dup:
        raise ValueError("معرّفات كليبات فيديو ظاهرة مكررة تخلط خطة "
                         f"conform: {sorted(map(str, set(dup)))}")
    overlays = [c for c in visible if id(c) not in main_ids]
    for c in visible:
        if c["duration"] is None or not math.isfinite(c["duration"]) \
                or c["duration"] <= 0 \
                or not math.isfinite(c["timeline_start"]) \
                or c["timeline_start"] < 0:
            raise ValueError(
                f"كليب {c['id']}: مدة/بداية غير صالحة للمعاينة "
                f"(duration={c['duration']!r}، "
                f"timeline_start={c['timeline_start']!r}) — لا افتراض")
    return sorted(overlays, key=lambda c: (c["z_order"],
                                           c["timeline_start"],
                                           str(c["id"])))


def render_project_conform_preview(project, out_path, base_dir=None,
                                   measure_motion=False,
                                   use_minterpolate=False,
                                   preset="veryfast", crf=23):
    """رندر تجريبي حقيقي صغير: مسار رئيسي كاملًا بـconform لكل كليب
    وقرارات انتقال مطبقة (concat حاد/مطابق/استمرار، xfade+acrossfade
    للإذابة بمدتها المسجلة)، ومسارات تراكب الفيديو الظاهرة فوقه
    كاملة الإطار بترتيب z_order ونافذة timeline_start..+duration
    بـconform لكل كليب تراكب أيضًا، ثم قياس fps/مدة الناتج بـffprobe.

    محجوب (Q5Rejected) قبل أي رندر إن حجب قرار أو conform. المعاينة
    برهان Q5 فقط: بلا صوت تراكب/كابشن/تلوين، لا بديل التصدير القانوني.
    نافذة التراكب منسوبة لبداية أول كليب رئيسي؛ إذابة/فجوة في
    الرئيسي تضغط زمن المعاينة عن زمن المشروع فيُعلن ذلك في limits."""
    norm = project_clips(project, base_dir)
    cuts = build_cuts_from_project(project, base_dir, measure_motion)
    _track, main, _excluded = _main_track_clips(norm)
    try:
        # قبل خطة conform: مدة فاسدة/معرّف مكرر رفض صريح لا انهيار
        # داخل plan_fps_conform ولا خلط فلاتر صامت
        overlays = _overlay_clips(norm, main)
    except ValueError as e:
        raise Q5Rejected({"gate": "Q5-conform-preview",
                          "decisions": cuts["decisions"],
                          "errors": cuts["errors"] + [str(e)]}) from e
    conform = conform_plan_for_project(project, base_dir)
    report = {"gate": "Q5-conform-preview", "decisions": cuts["decisions"],
              "fps_conform": conform, "errors": cuts["errors"]}
    if cuts["verdict"] == "blocked" or conform["verdict"] == "blocked":
        raise Q5Rejected(report)
    plan_by_id = {e["clip_id"]: e for e in conform["plans"]}
    width, height = norm["timeline"]["width"], norm["timeline"]["height"]
    tmp = tempfile.mkdtemp(prefix="q5-conform-")
    try:
        segments, eff_durations = [], []
        for i, c in enumerate(main):
            seg = os.path.join(tmp, f"seg{i}.mp4")
            rendered = render_conformed_clip(
                c["source"], seg, plan_by_id[c["id"]],
                source_in=c["source_in"], duration_s=c["duration"],
                width=width, height=height,
                use_minterpolate=use_minterpolate, preset=preset)
            segments.append(seg)
            eff_durations.append(rendered["measured"]["duration_s"])
        expected = eff_durations[0]
        main_out = os.path.join(tmp, "main.mp4")
        if len(segments) == 1:
            shutil.copyfile(segments[0], main_out)
        else:
            inputs, filters = [], []
            for i, seg in enumerate(segments):
                inputs += ["-i", seg]
                # xfade يشترط timebase واحدًا؛ concat يغيّره (مقاس فعليًا)
                filters.append(f"[{i}:v]fps="
                               f"{_fps_str(norm['timeline']['fps'])},"
                               f"settb=AVTB[sv{i}]")
            cur_v, cur_a, cur_dur = "sv0", "0:a", eff_durations[0]
            for i, decision in enumerate(cuts["decisions"], start=1):
                out_v, out_a = f"v{i}", f"a{i}"
                if decision["transition"] == "dissolve":
                    d = float(decision["duration_s"])
                    filters.append(
                        f"[{cur_v}][sv{i}]xfade=transition=fade:"
                        f"duration={d:.4f}:offset={cur_dur - d:.4f}[{out_v}]")
                    filters.append(
                        f"[{cur_a}][{i}:a]acrossfade=d={d:.4f}[{out_a}]")
                    cur_dur += eff_durations[i] - d
                else:  # hard_cut / match_cut / none_continuation
                    filters.append(
                        f"[{cur_v}][{cur_a}][sv{i}][{i}:a]"
                        f"concat=n=2:v=1:a=1[{out_v}raw][{out_a}]")
                    # concat يخرج tb=1/1000000 وxfade يشترط تطابقًا
                    filters.append(f"[{out_v}raw]settb=AVTB[{out_v}]")
                    cur_dur += eff_durations[i]
                cur_v, cur_a = out_v, out_a
            expected = cur_dur
            os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                        exist_ok=True)
            _run_ffmpeg(inputs + ["-filter_complex", ";".join(filters),
                                  "-map", f"[{cur_v}]", "-map", f"[{cur_a}]",
                                  "-c:v", "libx264", "-preset", preset,
                                  "-crf", str(crf),
                                  "-r", _fps_str(norm["timeline"]["fps"]),
                                  "-c:a", "aac", "-ar", "48000", main_out],
                        "تجميع معاينة conform Q5")
        os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                    exist_ok=True)
        if not overlays:
            shutil.copyfile(main_out, out_path)
        else:
            # تراكب كامل الإطار بترتيب z: كل كليب يُرندر بـconform
            # خطته ثم يُزاح PTS لبدايته (منسوبة لأول رئيسي) ويُركَّب
            # بنافذة enable صريحة؛ صوت الرئيسي نسخ بلا إعادة ترميز
            origin = main[0]["timeline_start"]
            inputs, filters = ["-i", main_out], [
                f"[0:v]fps={_fps_str(norm['timeline']['fps'])},"
                "settb=AVTB[base]"]
            cur = "base"
            for i, c in enumerate(overlays, start=1):
                seg = os.path.join(tmp, f"ov{i}.mp4")
                entry = plan_by_id[c["id"]]
                start = c["timeline_start"] - origin
                end = start + entry["effective_duration_s"]
                if end <= 0:
                    raise ValueError(
                        f"كليب تراكب {c['id']}: نافذته تنتهي قبل بداية "
                        "المعاينة — لا تراكب غير مرئي يُدّعى")
                # بدأ قبل أول رئيسي: يُقصّ من مصدره ما فات المعاينة
                # (بمقياس سرعة conform) فلا يظهر من أوله خطأً
                pre = max(-start, 0.0)
                render_conformed_clip(
                    c["source"], seg, entry,
                    source_in=c["source_in"] + pre * entry["speed_factor"],
                    duration_s=c["duration"] - pre * entry["speed_factor"],
                    width=width, height=height,
                    use_minterpolate=use_minterpolate, preset=preset)
                inputs += ["-i", seg]
                filters.append(
                    f"[{i}:v]format=yuva420p,settb=AVTB,"
                    f"setpts=PTS-STARTPTS+{max(start, 0.0):.4f}/TB[ov{i}]")
                filters.append(
                    f"[{cur}][ov{i}]overlay=0:0:eof_action=pass:"
                    f"enable='between(t,{max(start, 0.0):.4f},"
                    f"{end:.4f})'[stack{i}]")
                cur = f"stack{i}"
            _run_ffmpeg(inputs + ["-filter_complex", ";".join(filters),
                                  "-map", f"[{cur}]", "-map", "0:a",
                                  "-c:v", "libx264", "-preset", preset,
                                  "-crf", str(crf),
                                  "-r", _fps_str(norm["timeline"]["fps"]),
                                  "-c:a", "copy", out_path],
                        "تركيب تراكب معاينة conform Q5")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    measured = probe_media(out_path)
    fps_ok = abs(measured["fps"] - norm["timeline"]["fps"]) <= FPS_MEASURE_TOL
    dur_ok = abs(measured["duration_s"] - expected) <= DURATION_MEASURE_TOL_S
    if not fps_ok or not dur_ok:
        raise ValueError(f"معاينة Q5 مقاسة fps={measured['fps']} "
                         f"مدة={measured['duration_s']}، متوقع "
                         f"fps={norm['timeline']['fps']} مدة≈{expected:.3f}")
    limits = ["معاينة رئيسي+تراكب كامل الإطار بلا صوت تراكب/كابشن/"
              "تلوين Q1",
              "minterpolate اختياري؛ الافتراضي fps filter",
              "لا مشاهدة بشرية ولا فحص هاتف"]
    if overlays and (any(d["transition"] == "dissolve"
                         for d in cuts["decisions"])
                     or any(abs(d["gap_s"]) > ADJACENCY_EPS_S
                            for d in cuts["decisions"])):
        limits.append("إذابة/فجوة رئيسية تضغط زمن المعاينة عن زمن "
                      "المشروع؛ نافذة التراكب منسوبة لأول رئيسي")
    return {**report, "verdict": "pass", "output": os.path.abspath(out_path),
            "main_clips": [c["id"] for c in main],
            "overlay_clips": [
                {"clip_id": c["id"], "track_id": c["track_id"],
                 "z_order": c["z_order"],
                 "timeline_start": c["timeline_start"],
                 "duration_s": c["duration"],
                 "conform_method": plan_by_id[c["id"]]["method"]}
                for c in overlays],
            "measured": measured, "expected_duration_s": round(expected, 4),
            "fps_ok": fps_ok, "duration_ok": dur_ok,
            "limits": limits}


def q5_gate_for_project(project, base_dir=None, out_dir=None,
                        measure_motion=False):
    """بوابة Q5 قبل الرندر بنمط q6_gate_for_project: بناء قطع + خطة
    conform، سجل JSON بجانب الناتج إن أُعطي out_dir، وQ5Rejected عند
    أي حجب. يعيد التقرير عند النجاح (المنسق يمرره لنتيجة التصدير)."""
    cuts = build_cuts_from_project(project, base_dir, measure_motion)
    conform = conform_plan_for_project(project, base_dir)
    report = {"gate": "Q5-transitions-conform",
              "verdict": "blocked" if (cuts["verdict"] == "blocked"
                                       or conform["verdict"] == "blocked")
                         else "pass",
              "main_track_id": cuts["main_track_id"],
              "decisions": cuts["decisions"],
              "excluded_clips": cuts["excluded_clips"],
              "fps_conform": conform, "errors": cuts["errors"],
              "limits": cuts["limits"]}
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        log = os.path.join(out_dir, "سجل-انتقالات-Q5.json")
        with open(log, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        report["log"] = log
    if report["verdict"] == "blocked":
        raise Q5Rejected(report)
    return report


def main(argv=None):
    p = argparse.ArgumentParser(
        description="Q5: قطع من مشروع + conform fps + معاينة رندر مقاسة")
    p.add_argument("project_json")
    p.add_argument("--base-dir")
    p.add_argument("--out-dir", help="يكتب سجل-انتقالات-Q5.json هنا")
    p.add_argument("--preview", help="مسار رندر معاينة conform حقيقي")
    p.add_argument("--measure-motion", action="store_true")
    p.add_argument("--minterpolate", action="store_true")
    a = p.parse_args(argv)
    with open(a.project_json, encoding="utf-8") as f:
        project = json.load(f)
    base = a.base_dir or os.path.dirname(os.path.abspath(a.project_json))
    try:
        if a.preview:
            rep = render_project_conform_preview(
                project, a.preview, base, a.measure_motion, a.minterpolate)
            if a.out_dir:
                os.makedirs(a.out_dir, exist_ok=True)
                with open(os.path.join(a.out_dir, "سجل-انتقالات-Q5.json"),
                          "w", encoding="utf-8") as f:
                    json.dump(rep, f, ensure_ascii=False, indent=2)
        else:
            rep = q5_gate_for_project(project, base, a.out_dir,
                                      a.measure_motion)
    except Q5Rejected as e:
        print(json.dumps(e.report, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
