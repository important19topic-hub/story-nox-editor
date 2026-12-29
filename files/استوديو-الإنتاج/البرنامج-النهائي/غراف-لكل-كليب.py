#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
غراف لكل كليب قبل التركيب — وحدة جديدة مستقلة
================================================
محلية مجانية، بعيدًا عن متصفح المستخدم، بلا ثري دي/نشر/مدفوع/B-roll.
لا تعدّل برنامج.py؛ الدمج عند المنسّق (انظر «الدمج المقترح» آخر الترويسة).

المشكلة التي تحلّها:
رندر-غراف-وسرعة.apply_graph_curves_to_final يطبّق المنحنى على نافذة
النهائي المركّب كاملة، فكابشن/بطاقة محروقة داخل النافذة تتحرك معه
(حد موثق في حالته). هنا الترتيب معكوس ومعزول بنيويًا:

  1) كل كليب يُستخرج من مصدره (source_start..source_end) وحده.
  2) منحنيات الكليب (scale/x/y/opacity/speed) تُرندر على مقطعه الوسيط
     وحده عبر رندر-غراف-وسرعة.render_clip_graph — لا يرى كليبًا آخر
     ولا كابشنًا أصلًا، فلا يمكن أن يحرّكهما.
  3) كليب بلا منحنى (أو منحنى هوية) يمرّ استخراجًا فقط بلا أي تحويل؛
     بـintermediate_crf=0 يكون وسيطه مطابقًا بكسلًا لبكسل للمصدر
     (مُقاس في اختبارات الجولة، لا مدّعى).
  4) المقاطع الوسيطة تُوصل (concat) بترتيب التايملاين، والفجوات
     المعلنة تُملأ سوادًا+صمتًا.
  5) الكابشن (ASS أو PNG شفاف كامل الإطار) يُركَّب أخيرًا فوق الناتج
     الموصول بإحداثيات ثابتة — لا يمرّ بأي منحنى، فلا يتحرك مهما
     تحركت الكليبات تحته (مُقاس بمركز كتلة/صندوق بكسلات الكابشن).

الواجهة:
  plan_per_clip(clips, width, height, fps) -> خطة بلا رندر
      clips: [{id, source, source_start, source_end, curves?,
               timeline_start?, bg_color?}, ...]
      (source_end أو duration؛ curves بصيغة Graph Editor القائمة
       {scale/x/y/opacity/speed: {property, points:[{t,value,...}]}}،
       وt نسبي لبداية الكليب على التايملاين.)
      يرجع لكل كليب: مدة مصدر/ناتج (تكامل speed)، موضعه على
      التايملاين، هل له منحنى فعلي، وتحذيرات. تداخل مواضع معلنة
      خطأ صريح؛ فجوة تُسجَّل وتُملأ عند الرندر.
  render_per_clip(clips, output_path, workdir, *, width, height, fps,
                  caption=None, intermediate_crf=12, crf=18,
                  preset="veryfast", final_preset="medium",
                  keep_intermediates=True) -> تقرير
      caption: {"ass": مسار} أو {"png": مسار, "start":, "end":} أو None.
      يرجع تقريرًا: خطة + مسارات الوسائط + أوامر ffmpeg المنفذة +
      ffprobe الناتج. الوسائط تبقى في workdir للفحص/الكاش.
  compose_caption(base_path, caption, output_path, ...) -> تركيب كابشن
      ثابت فوق قاعدة جاهزة (نفس خطوة 5 منفردة).
  segmented_push_clips(source, duration, segments=8, scale_from=1.0,
                       scale_to=1.10, ...) -> قائمة كليبات دفع كاميرا
      مستمر مقسّم: كل مقطع كليب بمنحنى scale يكمل سابقه بلا قفزة
      عند الحدود (نهاية مقطع = بداية التالي قيمةً)، فيغطي الدفع
      المدة كاملة بمنحنيات لكل كليب لا بتحويل نهائي واحد.
  compare_region / bright_mask_stats: قياس بكسل (فرق منطقة، مركز
      كتلة وصندوق البكسلات الساطعة) لإثبات ثبات الكابشن/الكليب.

CLI مستقل (spec JSON: {clips, width, height, fps, caption, ...}):
  python3 غراف-لكل-كليب.py plan   spec.json
  python3 غراف-لكل-كليب.py render spec.json -o out.mp4 --workdir مجلد

الدمج المقترح عند المنسّق (لا تعديل هنا):
  في برنامج.py أمر «غراف-كليب» جديد يمرّر spec، وفي export_project_file
  يُستبدل apply_graph_curves_to_final على النهائي بـrender_per_clip على
  كليبات المشروع (مصدر/بداية/نهاية من التايملاين وcurves من
  house_spec.graph_curves[clip_id]) قبل تركيب الكابشن، فيختفي حد
  «كابشن داخل النافذة يتحرك». speed لكل كليب يغيّر مدته فيزيح ما بعده
  على التايملاين — الخطة تُبلّغ المواضع الجديدة، وتوقيت كابشن لاحق
  مسؤولية المستدعي (يُركَّب بعدها بإحداثيات/أزمنة نهائية).

حدود صريحة:
- مسار رئيسي متسلسل واحد: لا تراكب كليبات فوق بعضها (overlay طبقات
  خارج النطاق؛ opacity تُركَّب فوق bg_color الكليب لا فوق كليب تحته).
- قماش موحّد width×height/fps لكل الوسائط؛ كليب بمقاس مختلف يُمدّ/
  يُقصّ cover داخل render_clip_graph، وبلا منحنى يُقاس scale/crop
  cover هنا — عندها لا مطابقة بكسل للمصدر (المطابقة عند نفس المقاس).
- ترميز وسيط افتراضي crf12 (خسارة صغيرة) ثم نهائي crf18: إعادة
  ترميز مزدوجة؛ intermediate_crf=0 للا خسارة بحجم/زمن أكبر.
- حدود مقاطع الدفع المقسّم: القيمة مستمرة لكن مشتقة zoompan قد
  تُظهر التحامًا خفيفًا عند حد مقطع إن اختلف الترميز الوسيط.
- لا سماع/مشاهدة بشرية ولا فحص هاتف؛ القياسات بكسل/ffprobe فقط.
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

HERE = os.path.dirname(os.path.abspath(__file__))
def _load_q24(name, filename):
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(name, os.path.join(HERE, filename))
    _mod = _ilu.module_from_spec(_spec)
    import sys as _sys
    _sys.modules[name] = _mod
    _spec.loader.exec_module(_mod)
    return _mod


_motion_q4 = _load_q24("motion_config_q4", "إعدادات-موشن-Q4.py")
MOTION_CONFIG = _motion_q4.load_motion_config()
VERSION = "per-clip-graph/1"
PROPS = ("x", "y", "scale", "opacity", "speed")
PROP_DEFAULTS = {"x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0,
                 "speed": 1.0}

_cache: dict = {}


def _render_mod():
    """رندر-غراف-وسرعة القائم: منحنيات كليب واحد + probe + خطة سرعة."""
    if "r" not in _cache:
        path = os.path.join(HERE, "رندر-غراف-وسرعة.py")
        spec = importlib.util.spec_from_file_location("graph_render", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"تعذر تحميل رندر الغراف: {path}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["graph_render"] = mod
        spec.loader.exec_module(mod)
        _cache["r"] = mod
    return _cache["r"]


def _run(cmd, what="ffmpeg", cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"{what} فشل ({r.returncode}): "
                           f"{(r.stderr or '')[-600:]}")
    return r


def _even(v):
    return max(2, int(round(v / 2.0)) * 2)


# ------------------------------------------------------------ تطبيع كليب
def _normalize_clip(raw, idx):
    if not isinstance(raw, dict):
        raise ValueError(f"كليب {idx} ليس dict")
    source = raw.get("source")
    if not source or not os.path.isfile(source):
        raise ValueError(f"كليب {idx}: مصدر غير موجود: {source!r}")
    start = float(raw.get("source_start", raw.get("start", 0.0)))
    if raw.get("source_end") is not None:
        end = float(raw["source_end"])
    elif raw.get("end") is not None and raw.get("timeline_start") is None \
            and "duration" not in raw:
        end = float(raw["end"])
    elif raw.get("duration") is not None:
        end = start + float(raw["duration"])
    else:
        raise ValueError(f"كليب {idx}: يلزم source_end أو duration")
    if start < 0 or end <= start:
        raise ValueError(f"كليب {idx}: مجال مصدر غير صالح {start}..{end}")
    curves = _render_mod().normalize_curves(raw.get("curves") or {})
    return {
        "id": str(raw.get("id") or f"clip-{idx + 1:02d}"),
        "source": os.path.abspath(source),
        "source_start": start,
        "source_end": end,
        "source_duration": round(end - start, 6),
        "timeline_start": (None if raw.get("timeline_start") is None
                           else float(raw["timeline_start"])),
        "curves": curves,
        "bg_color": raw.get("bg_color", "black"),
    }


def _has_effective_curve(curves, duration):
    """منحنى فعلي = خاصية تبتعد عن افتراضيها في أي عينة من المدة."""
    r = _render_mod()
    for prop in PROPS:
        if prop not in curves:
            continue
        for i in range(41):
            v = r._value(curves, prop, duration * i / 40.0)
            if abs(v - PROP_DEFAULTS[prop]) > 1e-6:
                return True
    return False


def plan_per_clip(clips, width=None, height=None, fps=None):
    """خطة بلا رندر: مدة ناتج كل كليب وموضعه وتحذيراته.

    بلا timeline_start: تسلسل متصل من 0. معه: فجوة مسجلة (تُملأ
    سوادًا) وتداخل خطأ. مدة الناتج من تكامل speed (خطة الرندر
    القائمة) لا من مدة المصدر."""
    if not clips:
        raise ValueError("قائمة كليبات فارغة")
    r = _render_mod()
    norm = [_normalize_clip(c, i) for i, c in enumerate(clips)]
    ids = [c["id"] for c in norm]
    if len(set(ids)) != len(ids):
        raise ValueError(f"معرّفات كليبات مكررة: {ids}")
    first = r.probe(norm[0]["source"])
    W = _even(width or first["width"])
    H = _even(height or first["height"])
    FPS = float(fps or first["fps"] or 24.0)
    planned, cursor, warnings = [], 0.0, []
    for c in norm:
        info = r.probe(c["source"])
        if c["source_end"] > info["video_duration"] + 0.05:
            warnings.append(
                f"{c['id']}: source_end {c['source_end']:.3f} يتجاوز "
                f"مدة المصدر {info['video_duration']:.3f}")
        plan = r.plan_graph_render(c["curves"], c["source_duration"])
        out_dur = plan["output_duration"]
        start = cursor if c["timeline_start"] is None \
            else c["timeline_start"]
        if start < cursor - 1e-6:
            raise ValueError(
                f"{c['id']}: timeline_start {start:.3f} يتداخل مع "
                f"السابق المنتهي {cursor:.3f} (مسار متسلسل واحد)")
        gap = round(start - cursor, 6)
        planned.append({
            **c, "curves": c["curves"],
            "output_duration": out_dur,
            "timeline_start": round(start, 6),
            "timeline_end": round(start + out_dur, 6),
            "gap_before": gap,
            "has_curve": _has_effective_curve(c["curves"], out_dur),
            "properties": sorted(c["curves"]),
            "source_consumed": plan["source_consumed"],
            "speed_integral": plan["speed_integral"],
            "source_width": info["width"],
            "source_height": info["height"],
            "has_audio": info["has_audio"],
            "warnings": plan["warnings"],
        })
        cursor = start + out_dur
    return {"version": VERSION, "width": W, "height": H, "fps": FPS,
            "total_duration": round(cursor, 6), "clips": planned,
            "warnings": warnings}


# ------------------------------------------------------------ استخراج/رندر
def _extract_segment(clip, dst, W, H, FPS, crf, preset):
    """استخراج كليب وحده من مصدره (بلا أي منحنى). صمت إن لا صوت."""
    dur = clip["source_duration"]
    # عدد فريمات صريح: بلا هذا يُكمَّم كل مقطع لأقرب فريم أدنى
    # فيتراكم انحراف مدة عبر المقاطع (قيس 0.375ث في 8 مقاطع)
    frames = max(1, int(round(dur * FPS)))
    cover = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
             f"crop={W}:{H},fps={FPS:g},format=yuv420p,setsar=1")
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-ss", f"{clip['source_start']:.6f}", "-i", clip["source"]]
    if clip["has_audio"]:
        cmd += ["-frames:v", str(frames), "-vf", cover,
                "-af", (f"aresample=48000,atrim=0:{dur:.6f},"
                        f"asetpts=PTS-STARTPTS,"
                        f"apad=whole_dur={dur:.6f}")]
    else:
        cmd += ["-f", "lavfi", "-t", f"{dur:.6f}",
                "-i", "anullsrc=r=48000:cl=stereo",
                "-frames:v", str(frames), "-vf", cover,
                "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-crf", str(crf), "-preset", preset,
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            dst]
    _run(cmd, f"استخراج {clip['id']}")
    return cmd


def _gap_segment(dst, dur, W, H, FPS, crf, preset):
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "lavfi", "-t", f"{dur:.6f}",
           "-i", f"color=c=black:s={W}x{H}:r={FPS:g}",
           "-f", "lavfi", "-t", f"{dur:.6f}",
           "-i", "anullsrc=r=48000:cl=stereo",
           "-vf", "format=yuv420p,setsar=1",
           "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-shortest", dst]
    _run(cmd, "مقطع فجوة")
    return cmd


def _caption_filter(caption, workdir):
    """(مدخلات إضافية, فلتر فيديو) لكابشن ثابت؛ ASS يُنسخ باسم ASCII
    داخل workdir حتى لا تكسر مسارات عربية/مسافات هروب subtitles."""
    if not caption:
        return [], None
    if caption.get("ass"):
        src = caption["ass"]
        if not os.path.isfile(src):
            raise ValueError(f"ملف كابشن ASS غير موجود: {src}")
        dst = os.path.join(workdir, "caption.ass")
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copyfile(src, dst)
        return [], "subtitles=caption.ass"
    if caption.get("png"):
        src = caption["png"]
        if not os.path.isfile(src):
            raise ValueError(f"صورة كابشن غير موجودة: {src}")
        enable = ""
        if caption.get("start") is not None or caption.get("end") is not None:
            s = float(caption.get("start") or 0.0)
            e = float(caption.get("end") or 1e9)
            enable = f":enable='between(t,{s:g},{e:g})'"
        # {CAP} تُستبدل برقم مدخل الصورة عند بناء الأمر
        return [src], f"overlay=0:0:eof_action=endall{enable}"
    raise ValueError("caption يلزم ass أو png")


def compose_caption(base_path, caption, output_path, *, workdir=None,
                    crf=18, preset="medium"):
    """تركيب كابشن ثابت فوق قاعدة جاهزة — بلا أي تحويل للقاعدة."""
    workdir = workdir or os.path.dirname(os.path.abspath(output_path))
    os.makedirs(workdir, exist_ok=True)
    extra, vf = _caption_filter(caption, workdir)
    if vf is None:
        shutil.copyfile(base_path, output_path)
        return {"applied": False, "output": os.path.abspath(output_path)}
    if extra:  # PNG overlay
        fc = f"[0:v][1:v]{vf}[v]"
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", base_path,
               "-loop", "1", "-i", extra[0],
               "-filter_complex", fc, "-map", "[v]", "-map", "0:a?",
               "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
               "-c:a", "copy", "-shortest", output_path]
    else:      # ASS subtitles (cwd=workdir لاسم caption.ass)
        cmd = ["ffmpeg", "-v", "error", "-y", "-i",
               os.path.abspath(base_path), "-vf", vf,
               "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
               "-c:a", "copy", os.path.abspath(output_path)]
    _run(cmd, "تركيب كابشن", cwd=workdir)
    return {"applied": True, "output": os.path.abspath(output_path),
            "command": cmd}


def render_per_clip(clips, output_path, workdir, *, width=None,
                    height=None, fps=None, caption=None,
                    intermediate_crf=12, crf=18, preset="veryfast",
                    final_preset="medium"):
    """رندر كامل: منحنى كل كليب على وسيطه وحده، وصل، كابشن ثابت أخيرًا."""
    r = _render_mod()
    plan = plan_per_clip(clips, width, height, fps)
    W, H, FPS = plan["width"], plan["height"], plan["fps"]
    os.makedirs(workdir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)),
                exist_ok=True)
    segments, commands, clip_reports = [], [], []
    for i, c in enumerate(plan["clips"]):
        if c["gap_before"] > 1e-6:
            gap = os.path.join(workdir, f"gap-{i:02d}.mp4")
            commands.append(_gap_segment(gap, c["gap_before"], W, H, FPS,
                                         intermediate_crf, preset))
            segments.append(gap)
        raw = os.path.join(workdir, f"{i:02d}-{c['id']}-raw.mp4")
        seg = os.path.join(workdir, f"{i:02d}-{c['id']}.mp4")
        commands.append(_extract_segment(c, raw, W, H, FPS,
                                         intermediate_crf, preset))
        if c["has_curve"]:
            rep = r.render_clip_graph(
                raw, seg, c["curves"], width=W, height=H, fps=FPS,
                bg_color=c["bg_color"], crf=intermediate_crf,
                preset=preset)
            clip_reports.append({"id": c["id"], "has_curve": True,
                                 "segment": seg, "graph_report": {
                                     k: rep.get(k) for k in (
                                         "output_duration",
                                         "source_consumed",
                                         "approx_max_error",
                                         "freeze_seconds", "warnings")}})
        else:
            # بلا منحنى: الوسيط هو الاستخراج نفسه، صفر تحويل إضافي
            os.replace(raw, seg)
            clip_reports.append({"id": c["id"], "has_curve": False,
                                 "segment": seg, "graph_report": None})
        segments.append(seg)

    extra, cap_vf = _caption_filter(caption, workdir)
    inputs, labels = [], []
    for i, seg in enumerate(segments):
        inputs += ["-i", os.path.abspath(seg)]
        labels.append(f"[{i}:v][{i}:a]")
    fc = "".join(labels) + f"concat=n={len(segments)}:v=1:a=1[v0][a]"
    if cap_vf and not extra:
        fc += f";[v0]{cap_vf}[v]"
        vlabel = "[v]"
    elif cap_vf and extra:
        inputs += ["-loop", "1", "-t",
                       f"{plan['total_duration']:.6f}", "-i",
                       os.path.abspath(extra[0])]
        fc += f";[v0][{len(segments)}:v]{cap_vf}[v]"
        vlabel = "[v]"
    else:
        vlabel = "[v0]"
    cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + [
        "-filter_complex", fc, "-map", vlabel, "-map", "[a]",
        "-c:v", "libx264", "-crf", str(crf), "-preset", final_preset,
        "-pix_fmt", "yuv420p", "-r", f"{FPS:g}",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        os.path.abspath(output_path)]
    _run(cmd, "وصل وكابشن", cwd=workdir)
    commands.append(cmd)
    info = r.probe(output_path)
    return {"version": VERSION, "plan": _plan_jsonable(plan),
            "clips": clip_reports, "segments": segments,
            "caption_applied": bool(caption),
            "output": os.path.abspath(output_path),
            "output_probe": info, "commands": commands}


def _plan_jsonable(plan):
    out = {k: v for k, v in plan.items() if k != "clips"}
    out["clips"] = [{k: v for k, v in c.items()} for c in plan["clips"]]
    return out


# ------------------------------------------------------------ دفع مقسّم
def segmented_push_clips(source, duration, segments=8, scale_from=1.0,
                         scale_to=1.10, prefix="push",
                         fps=float(MOTION_CONFIG["elements"]
                                   ["motion_render"]["fps"])):
    """كليبات دفع كاميرا مستمر على مدة كاملة، مقطعًا مقطعًا.

    scale خطي من scale_from إلى scale_to عبر المدة كلها، لكن كل مقطع
    كليب مستقل بمنحنى طرفاه محسوبان من الدالة الكلية، فنهاية مقطع =
    بداية التالي (لا قفزة) والدفع يغطي المدة كاملة لا أولها فقط.
    الدفع حول مركز الإطار؛ ارتكاز غير مركزي يكون بمنحنى y مصاحب
    يضيفه المستدعي لكل مقطع."""
    if segments < 1 or duration <= 0:
        raise ValueError("segments/duration غير صالحة")
    clips = []
    # حدود على شبكة الفريمات حتى لا يتراكم تكميم مدة كل مقطع
    bounds = [round(i * duration / segments * fps) / fps
              for i in range(segments)] + [duration]
    for i in range(segments):
        t0, t1 = bounds[i], bounds[i + 1]
        seg = t1 - t0
        s0 = scale_from + (scale_to - scale_from) * t0 / duration
        s1 = scale_from + (scale_to - scale_from) * t1 / duration
        curves = {"scale": {"property": "scale", "points": [
            {"t": 0, "value": round(s0, 6), "interp": "linear"},
            {"t": round(seg, 6), "value": round(s1, 6),
             "interp": "linear"}]}}
        clips.append({"id": f"{prefix}-{i + 1:02d}", "source": source,
                      "source_start": round(t0, 6),
                      "source_end": round(t1, 6), "curves": curves})
    return clips


# ------------------------------------------------------------ قياس بكسل
def extract_frame_rgb(path, t, width=None, height=None):
    """فريم RGB numpy عند زمن t (أقرب فريم بعد فك ترميز دقيق)."""
    import numpy as np
    info = _render_mod().probe(path)
    W, H = width or info["width"], height or info["height"]
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t:.6f}", "-i", path,
           "-frames:v", "1", "-vf", f"scale={W}:{H},format=rgb24",
           "-f", "rawvideo", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or len(r.stdout) < W * H * 3:
        raise RuntimeError(f"استخراج فريم فشل عند {t}: "
                           f"{r.stderr.decode()[-300:]}")
    return np.frombuffer(r.stdout[:W * H * 3],
                         dtype=np.uint8).reshape(H, W, 3).copy()


def compare_region(path_a, t_a, path_b, t_b, region=None):
    """فرق بكسل منطقة (x0,y0,x1,y1) أو الإطار كله بين فريمين."""
    import numpy as np
    a = extract_frame_rgb(path_a, t_a).astype(np.int16)
    b = extract_frame_rgb(path_b, t_b).astype(np.int16)
    if a.shape != b.shape:
        raise ValueError(f"أبعاد مختلفة {a.shape} مقابل {b.shape}")
    if region:
        x0, y0, x1, y1 = region
        a, b = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
    d = np.abs(a - b)
    return {"mean_abs_diff": round(float(d.mean()), 4),
            "max_abs_diff": int(d.max()),
            "pct_pixels_diff_gt12": round(
                float((d.max(axis=2) > 12).mean() * 100), 4),
            "identical": bool(d.max() == 0)}


def bright_mask_stats(path, t, region, threshold=180):
    """مركز كتلة وصندوق البكسلات الساطعة داخل منطقة (بكسلات كابشن).

    إثبات عدم تحرك كابشن: نفس الإحصاء قبل/بعد تحويل الكليبات؛
    إزاحة مركز/صندوق ~0 تعني الكابشن لم يتحرك ولو تحرك المشهد."""
    import numpy as np
    fr = extract_frame_rgb(path, t).astype(np.float32)
    x0, y0, x1, y1 = region
    sub = fr[y0:y1, x0:x1]
    mask = sub.max(axis=2) >= threshold
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return {"count": 0, "centroid": None, "bbox": None}
    return {"count": int(len(xs)),
            "centroid": [round(float(xs.mean() + x0), 3),
                         round(float(ys.mean() + y0), 3)],
            "bbox": [int(xs.min() + x0), int(ys.min() + y0),
                     int(xs.max() + x0), int(ys.max() + y0)]}


# ------------------------------------------------------------ CLI
def _load_spec(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="غراف لكل كليب قبل التركيب (كابشن ثابت أخيرًا)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "render"):
        p = sub.add_parser(name)
        p.add_argument("spec", help="JSON: {clips,width,height,fps,"
                                     "caption,intermediate_crf,crf}")
        if name == "render":
            p.add_argument("-o", "--output", required=True)
            p.add_argument("--workdir", required=True)
    a = ap.parse_args(argv)
    spec = _load_spec(a.spec)
    try:
        if a.cmd == "plan":
            plan = plan_per_clip(spec["clips"], spec.get("width"),
                                 spec.get("height"), spec.get("fps"))
            print(json.dumps(_plan_jsonable(plan), ensure_ascii=False,
                             indent=1))
            return 0
        rep = render_per_clip(
            spec["clips"], a.output, a.workdir,
            width=spec.get("width"), height=spec.get("height"),
            fps=spec.get("fps"), caption=spec.get("caption"),
            intermediate_crf=spec.get("intermediate_crf", 12),
            crf=spec.get("crf", 18))
        print(json.dumps({k: rep[k] for k in (
            "version", "output", "caption_applied", "segments")},
            ensure_ascii=False, indent=1))
        print(f"المدة: {rep['output_probe']['duration']:.3f}ث "
              f"{rep['output_probe']['width']}x"
              f"{rep['output_probe']['height']}")
        return 0
    except (ValueError, RuntimeError) as e:
        print("خطأ:", e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
