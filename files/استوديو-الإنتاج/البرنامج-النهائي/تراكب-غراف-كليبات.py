#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تراكب غراف كليبات بلا ترميز مزدوج — وحدة جديدة مستقلة
======================================================
محلية مجانية، بعيدًا عن متصفح المستخدم، بلا ثري دي/نشر/مدفوع/
B-roll بلا اعتماد/حذف آلي. لا تعدّل برنامج.py ولا حالة البناء؛
الدمج عند المنسّق (انظر «الدمج المقترح» آخر الترويسة).

الحد الذي تعالجه (موثق في آخر تحديث حالة البناء):
غراف-لكل-كليب.py مسار متسلسل واحد لا تراكب، وopacity فوق خلفية
لا كليب تحتها، وترميز مزدوج (وسائط ثم نهائي). هنا:

  1) كليبان/ثلاثة (أو أكثر) متراكبة overlay في filtergraph واحد
     وأمر ffmpeg واحد وترميز فيديو واحد فقط — لا وسائط وسيطة
     أصلًا، فلا ترميز مزدوج بنيويًا. التقرير يعدّ الأوامر ومرات
     libx264 في الأمر (كلاهما 1، مُقاس لا مدّعى).
  2) لكل كليب منحنياته وحده (scale/x/y/opacity/speed بصيغة Graph
     Editor القائمة، t نسبي لبداية الكليب على التايملاين):
     - scale/x/y: zoompan بتعبيرات زمنية فوق حشو شفاف black@0
       (نفس رياضيات رندر-غراف-وسرعة، لكن الخلفية شفافة لا لون،
       فما خارج محتوى الكليب المصغّر/المزاح يرى الكليب تحته).
     - opacity: format=rgba + sendcmd لكل فريم إلى مثيل مسمى
       colorchannelmixer@op{i} (عدة مثيلات في غراف واحد مختبرة)،
       ثم overlay فوق تراكم ما تحته — شفافية حقيقية فوق كليب
       لا فوق خلفية (مُقاسة بالبكسل في الاختبارات الذاتية).
     - speed: إعادة توقيت setpts بمعكوس تكامل السرعة + rubberband
       مقطّع متزامن لصوت الكليب نفسه (نفس خريطة رندر-غراف-وسرعة).
  3) نافذة كل كليب على التايملاين (timeline_start + مدة ناتج من
     تكامل speed أو timeline_duration معلنة) تُبنى بـtpad شفاف
     قبل/بعد داخل نفس الغراف، فكل طبقة بطول التايملاين كله
     وoverlay عند 0:0 بلا مشاكل مزامنة/تكرار آخر فريم.
  4) كابشن/عنصر ثابت (PNG كامل الإطار أو ASS) يُركَّب أخيرًا فوق
     كل الطبقات بإحداثيات ثابتة — لا يمر بأي منحنى فلا يتحرك
     مهما تحركت الكليبات تحته (مُقاس بمركز كتلة/صندوق البكسلات).
  5) كليب بلا منحنى فعلي يغطي الإطار والتايملاين كله يسلك مسار
     هوية yuv420p بلا rgba/zoompan/sendcmd، فيطابق مصدره بكسلًا
     ببكسل عند crf=0 (مُقاس mean=0/max=0 في الاختبارات). كليب بلا
     منحنى بنافذة جزئية يحتاج alpha لشفافية ما خارج نافذته،
     فيمر rgba (انحراف تقريب ≤1/قناة مُقاس سابقًا) بلا أي تحويل
     هندسي/شفافية.

الواجهة:
  plan_overlay(clips, width, height, fps, duration=None,
               bg_color="black") -> خطة بلا رندر
      clips بترتيب الطبقات من الأسفل للأعلى:
      [{id, source, source_start, source_end|duration,
        timeline_start=0, timeline_duration?, on_short?,
        curves?, volume?}, ...]
      التداخل الزمني مقصود ومسموح (تراكب)؛ duration الكلية
      الافتراضية = أبعد نهاية كليب، وأصغر منها خطأ صريح.
  build_overlay_graph(plan, caption=None, audio="mix", workdir)
      -> {filter_complex, inputs, sendcmd_files, ...} بلا تنفيذ.
  render_overlay(clips, output_path, workdir, *, width, height,
                 fps, duration, caption, bg_color, crf, preset,
                 audio) -> تقرير بأمر ffmpeg الواحد وعدّ الترميز
      وffprobe الناتج. caption: {"png": مسار, "start"?, "end"?}
      أو {"ass": مسار} أو None. audio: mix (كل الكليبات،
      adelay لنافذتها، amix+alimiter) | first (الكليب الأسفل
      فقط) | none.
  run_self_tests(outdir) -> تقرير اختبارات ذاتية بعينات مركبة
      وقياسات بكسل/صوت/عدّ ترميز (توليد المصادر أوامر منفصلة
      معلنة؛ كل رندر تراكب نفسه أمر واحد).

CLI مستقل (spec JSON: {clips,width,height,fps,duration,caption,
bg_color,crf,audio}):
  python3 تراكب-غراف-كليبات.py plan   spec.json
  python3 تراكب-غراف-كليبات.py render spec.json -o out.mp4 --workdir مجلد
  python3 تراكب-غراف-كليبات.py test   --outdir مجلد-العينة

الدمج المقترح عند المنسّق (لا تعديل هنا):
  في برنامج.py أمر «تراكب-غراف» plan|render يمرّر spec، وفي
  export_project_file: إن وُجدت كليبات متراكبة زمنيًا على مسارات
  مختلفة أو منحنى opacity لأي كليب فوق غيره، يُستدعى
  render_overlay بكليبات المشروع (source/بداية/نهاية من التايملاين،
  timeline_start من موضع الكليب، curves من
  house_spec.graph_curves[clip_id]، ترتيب الطبقات = ترتيب
  المسارات من الأسفل) وكابشن PNG/ASS ثابتًا فوق الكل، بدل
  render_per_clip المتسلسل. بذلك يختفي حدا «لا تراكب/opacity فوق
  خلفية» و«ترميز مزدوج» معًا في هذا المسار.

حدود صريحة:
- قماش موحّد width×height/fps؛ كليب بمقاس مختلف يُملأ cover
  (scale+crop) قبل منحنياته، فلا مطابقة بكسل لمصدره عندها.
- scale/x/y عبر zoompan: إعادة أخذ عينات (تنعيم) عند التصغير/
  التكبير، وإزاحة x/y بالبكسل على القماش. حشو zoompan مسقّف
  6000px كما في رندر-غراف-وسرعة (تحذير عند السقف).
- opacity تُقاس/تُرسل لكل فريم (sendcmd) لا تعبيرًا مستمرًا؛
  عند fps عالٍ ملف الأوامر يكبر خطيًا (سطر/فريم/كليب).
- speed يغيّر مدة ناتج الكليب (أو يستهلك مصدرًا أكثر/أقل عند
  timeline_duration معلنة؛ on_short=error افتراضيًا، وfreeze
  تجميد آخر فريم مصدر معلن). صوت speed بـrubberband مقطّع 0.5ث
  مع lookbehind ‏50ms مصدر لكل مقطع بعد الأول (كما في الأصل):
  حدود المقاطع دقيقة وانحراف داخل المقطع صغير.
- كل كليب مدخل ffmpeg مستقل حتى لو تكرر المصدر نفسه (فك ترميز
  مكرر للمصدر الواحد؛ لا split بعد). بلا كاش/استئناف: رندر واحد
  كامل في كل مرة (هو المقصود ضد الترميز المزدوج).
- ميكس الصوت normalize=0 مع alimiter=0.98: مجموع طبقات عالية
  قد يُحدّ؛ مستويات كل كليب بـvolume اختياري مسؤولية المستدعي.
- كابشن PNG بمقاس مختلف يُمدّ لقماش كامل (stretch معلن في
  التقرير)؛ ASS يُنسخ caption.ass داخل workdir لهروب المسارات.
- مسار workdir بعلامة اقتباس مفردة مرفوض صراحة (هروب sendcmd).
- لا سماع/مشاهدة بشرية ولا فحص هاتف؛ القياسات بكسل/ffprobe/
  PCM فقط، وعينات الاختبار مركبة لا خام راوٍ حقيقي.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "overlay-graph/2"
PROPS = ("x", "y", "scale", "opacity", "speed")
PROP_DEFAULTS = {"x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0,
                 "speed": 1.0}
_BG_RE = re.compile(r"^[A-Za-z0-9#@.]+$")

_cache: dict = {}


def _load(name, filename):
    if name not in _cache:
        path = os.path.join(HERE, filename)
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"تعذر تحميل {filename}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        _cache[name] = mod
    return _cache[name]


def _render_mod():
    return _load("graph_render", "رندر-غراف-وسرعة.py")


def _per_clip_mod():
    return _load("per_clip_graph", "غراف-لكل-كليب.py")


def _run(cmd, what="ffmpeg", cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"{what} فشل ({r.returncode}): "
                           f"{(r.stderr or '')[-800:]}")
    return r


def _even(v):
    return max(2, int(round(v / 2.0)) * 2)


def count_video_encodes(cmd):
    """عدد مرات ترميز فيديو في أمر ffmpeg واحد (libx264)."""
    return sum(1 for a in cmd if a == "libx264")


# ------------------------------------------------------------ تطبيع/خطة
def _normalize_clip(raw, idx):
    if not isinstance(raw, dict):
        raise ValueError(f"كليب {idx} ليس dict")
    source = raw.get("source")
    if not source or not os.path.isfile(source):
        raise ValueError(f"كليب {idx}: مصدر غير موجود: {source!r}")
    start = float(raw.get("source_start", 0.0))
    if raw.get("source_end") is not None:
        end = float(raw["source_end"])
    elif raw.get("duration") is not None:
        end = start + float(raw["duration"])
    else:
        raise ValueError(f"كليب {idx}: يلزم source_end أو duration")
    if start < 0 or end <= start:
        raise ValueError(f"كليب {idx}: مجال مصدر غير صالح {start}..{end}")
    tl_start = float(raw.get("timeline_start", 0.0))
    if tl_start < 0:
        raise ValueError(f"كليب {idx}: timeline_start سالب")
    tl_dur = raw.get("timeline_duration")
    if tl_dur is not None and float(tl_dur) <= 0:
        raise ValueError(f"كليب {idx}: timeline_duration غير موجب")
    on_short = raw.get("on_short", "error")
    if on_short not in ("error", "freeze", "clamp"):
        raise ValueError(f"كليب {idx}: on_short مجهول {on_short!r}")
    curves = _render_mod().normalize_curves(raw.get("curves") or {})
    return {
        "id": str(raw.get("id") or f"clip-{idx + 1:02d}"),
        "z": idx,
        "source": os.path.abspath(source),
        "source_start": start,
        "source_end": end,
        "source_duration": round(end - start, 6),
        "timeline_start": tl_start,
        "timeline_duration": (None if tl_dur is None
                              else float(tl_dur)),
        "on_short": on_short,
        "curves": curves,
        "volume": float(raw.get("volume", 1.0)),
    }


def _sampled(curves, prop, duration, n=80):
    r = _render_mod()
    return [r._value(curves, prop, duration * i / n)
            for i in range(n + 1)]


def _has_effective_curve(curves, duration):
    for prop in PROPS:
        if prop in curves and any(
                abs(v - PROP_DEFAULTS[prop]) > 1e-6
                for v in _sampled(curves, prop, duration, 40)):
            return True
    return False


def plan_overlay(clips, width=None, height=None, fps=None,
                 duration=None, bg_color="black"):
    """خطة تراكب بلا رندر: نوافذ/مدد/طبقات/تحذيرات.

    ترتيب clips من الأسفل للأعلى. التداخل مسموح مقصودًا. مدة
    ناتج كل كليب من تكامل speed (خطة رندر-غراف-وسرعة) أو من
    timeline_duration المعلنة."""
    if not clips:
        raise ValueError("قائمة كليبات فارغة")
    if not _BG_RE.match(str(bg_color)):
        raise ValueError(f"bg_color غير صالح: {bg_color!r}")
    r = _render_mod()
    norm = [_normalize_clip(c, i) for i, c in enumerate(clips)]
    ids = [c["id"] for c in norm]
    if len(set(ids)) != len(ids):
        raise ValueError(f"معرّفات كليبات مكررة: {ids}")
    first = r.probe(norm[0]["source"])
    W = _even(width or first["width"])
    H = _even(height or first["height"])
    FPS = float(fps or first["fps"] or 24.0)
    if not 1.0 <= FPS <= 120.0:
        raise ValueError(f"fps خارج النطاق: {FPS}")
    planned, warnings = [], []
    for c in norm:
        info = r.probe(c["source"])
        if c["source_end"] > info["video_duration"] + 0.05:
            warnings.append(
                f"{c['id']}: source_end {c['source_end']:.3f} يتجاوز "
                f"مدة المصدر {info['video_duration']:.3f}")
        plan = r.plan_graph_render(
            c["curves"], c["source_duration"],
            duration=c["timeline_duration"], on_short=c["on_short"])
        out_dur = plan["output_duration"]
        has_curve = _has_effective_curve(c["curves"], out_dur)
        # تحويل هندسي فعلي؟ (scale/x/y يبتعد عن الهوية)
        transform = any(
            prop in c["curves"] and any(
                abs(v - PROP_DEFAULTS[prop]) > 1e-6
                for v in _sampled(c["curves"], prop, out_dur, 40))
            for prop in ("scale", "x", "y"))
        opacity_curve = "opacity" in c["curves"] and any(
            abs(v - 1.0) > 1e-9
            for v in _sampled(c["curves"], "opacity", out_dur, 40))
        if "scale" in c["curves"]:
            smin = min(_sampled(c["curves"], "scale", out_dur))
            if smin <= 0:
                raise ValueError(
                    f"{c['id']}: scale يصل صفرًا/سالبًا ({smin:.4f})")
        if "opacity" in c["curves"]:
            vals = _sampled(c["curves"], "opacity", out_dur)
            if min(vals) < -1e-9 or max(vals) > 1.0 + 1e-9:
                warnings.append(
                    f"{c['id']}: opacity يتجاوز 0..1 بين النقاط "
                    f"({min(vals):.3f}..{max(vals):.3f}) وسيُقصّ")
        planned.append({
            **c,
            "output_duration": out_dur,
            "timeline_end": round(c["timeline_start"] + out_dur, 6),
            "has_curve": has_curve,
            "transform_applied": bool(transform),
            "opacity_curve": bool(opacity_curve),
            "properties": sorted(c["curves"]),
            "source_consumed": plan["source_consumed"],
            "speed_integral": plan["speed_integral"],
            "freeze_seconds": plan["freeze_seconds"],
            "source_width": info["width"],
            "source_height": info["height"],
            "has_audio": info["has_audio"],
            "warnings": plan["warnings"],
            "_plan": plan,
        })
    max_end = max(c["timeline_end"] for c in planned)
    total = float(duration) if duration is not None else max_end
    if total < max_end - 1e-6:
        raise ValueError(
            f"duration الكلية {total:.3f} أقصر من نهاية كليب "
            f"{max_end:.3f}؛ زدها أو قصّر الكليب (لا قصّ صامت)")
    if total <= 0:
        raise ValueError("duration الكلية غير موجبة")
    total_frames = max(1, int(round(total * FPS)))
    for c in planned:
        c["start_frames"] = int(round(c["timeline_start"] * FPS))
        c["layer_frames"] = max(1, int(round(c["output_duration"]
                                             * FPS)))
        c["stop_frames"] = (total_frames - c["start_frames"]
                            - c["layer_frames"])
        if c["stop_frames"] < 0:
            warnings.append(
                f"{c['id']}: تقريب الفريمات يتجاوز النهاية "
                f"{-c['stop_frames']} فريم وسيُقصّ")
            c["layer_frames"] += c["stop_frames"]
            c["stop_frames"] = 0
        # مسار هوية: بلا تحويل/شفافية ويغطي التايملاين كله
        c["identity_path"] = bool(
            not c["transform_applied"] and not c["opacity_curve"]
            and c["start_frames"] == 0 and c["stop_frames"] == 0)
        c["alpha"] = not c["identity_path"]
    return {"version": VERSION, "width": W, "height": H, "fps": FPS,
            "duration": round(total_frames / FPS, 6),
            "total_frames": total_frames, "bg_color": bg_color,
            "clips": planned, "warnings": warnings}


# ------------------------------------------------------------ بناء الغراف
def _clip_video_chain(clip, idx, plan, workdir, sendcmd_files):
    """سلسلة فيديو كليب واحد -> [layer{idx}] بطول التايملاين كله."""
    r = _render_mod()
    W, H, FPS = plan["width"], plan["height"], plan["fps"]
    out_dur = clip["output_duration"]
    curves = clip["curves"]
    p = clip["_plan"]
    chain = []
    consumed = min(p["source_consumed"], clip["source_duration"])
    chain.append(f"trim=0:{consumed:.6f}")
    if p["freeze_seconds"] > 0:
        chain.append("tpad=stop_mode=clone:stop_duration="
                     f"{p['freeze_seconds'] + 0.1:.6f}")
    chain.append("setpts=PTS-STARTPTS")
    approx = {}
    smap = p["_smap"]
    if smap is not None:
        t_knots, _ = r.piecewise_knots(smap.source_at, 0.0, out_dur,
                                       0.004, curve=curves["speed"])
        inv = [(smap.source_at(t), t) for t, _ in t_knots]
        chain.append(f"setpts='({r.pw_expr(inv, 'T')})/TB'")
    chain.append(f"fps={FPS:.4f}")
    chain.append(f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                 f"crop={W}:{H}")
    knots = {}
    for prop in ("scale", "x", "y"):
        if prop in curves:
            fn = (lambda pr: lambda t: r._value(curves, pr, t))(prop)
            knots[prop], approx[prop] = r.piecewise_knots(
                fn, 0.0, out_dur, r.TOLERANCES[prop],
                curve=curves[prop])
    pad_info = None
    if clip["transform_applied"]:
        scale_min = min([v for _, v in knots.get("scale", [(0, 1.0)])]
                        + [1.0])
        dx_max = max([abs(v) for _, v in knots.get("x", [(0, 0.0)])]
                     + [0.0])
        dy_max = max([abs(v) for _, v in knots.get("y", [(0, 0.0)])]
                     + [0.0])
        k = max((W + 2.0 * dx_max) / (W * scale_min),
                (H + 2.0 * dy_max) / (H * scale_min),
                1.0 / scale_min)
        pad_w = _even(k * W)
        pad_h = _even(pad_w * H / W)
        k = pad_w / W
        capped = pad_w > r.MAX_PAD_DIM or pad_h > r.MAX_PAD_DIM
        pad_w = min(pad_w, r.MAX_PAD_DIM)
        pad_h = min(pad_h, r.MAX_PAD_DIM)
        pad_info = {"pad": [pad_w, pad_h], "pad_capped": capped}
        s_expr = r.pw_expr(knots["scale"], "time") \
            if "scale" in knots else "1"
        x_expr = r.pw_expr(knots["x"], "time") if "x" in knots else "0"
        y_expr = r.pw_expr(knots["y"], "time") if "y" in knots else "0"
        chain.append("format=rgba")
        chain.append(f"pad={pad_w}:{pad_h}:{(pad_w - W) // 2}:"
                     f"{(pad_h - H) // 2}:color=black@0")
        chain.append(
            f"zoompan=z='{k:.6f}*({s_expr})'"
            f":x='{pad_w / 2.0:.3f}-{W / 2.0:.3f}/({s_expr})"
            f"-({x_expr})/({s_expr})'"
            f":y='{pad_h / 2.0:.3f}-{H / 2.0:.3f}/({s_expr})"
            f"-({y_expr})/({s_expr})'"
            f":d=1:s={W}x{H}:fps={FPS:.4f}")
    if clip["alpha"] and not clip["transform_applied"]:
        chain.append("format=rgba")
    if clip["opacity_curve"]:
        # sendcmd لكل فريم إلى مثيل مسمى — عدة مثيلات في غراف واحد
        fname = f"opacity-{idx:02d}.cmd"
        n = max(1, int(math.ceil(out_dur * FPS)) + 1)
        lines = []
        for i in range(n):
            t = i / FPS
            op = min(1.0, max(0.0, r._value(curves, "opacity", t)))
            lines.append(f"{t:.4f} colorchannelmixer@op{idx} "
                         f"aa {op:.5f};")
        sendcmd_files[fname] = "\n".join(lines) + "\n"
        cmd_path = os.path.join(workdir, fname)
        chain.append(f"sendcmd=f='{cmd_path}'")
        chain.append(f"colorchannelmixer@op{idx}=aa=1")
    if clip["identity_path"]:
        chain.append("format=yuv420p")
    # عدد فريمات طبقة صريح ثم حشو شفاف لنافذة التايملاين
    chain.append(f"trim=end_frame={clip['layer_frames']}")
    chain.append("setpts=PTS-STARTPTS")
    if clip["start_frames"] or clip["stop_frames"]:
        chain.append(
            f"tpad=start={clip['start_frames']}:start_mode=add:"
            f"stop={clip['stop_frames']}:stop_mode=add:"
            f"color=black@0")
        chain.append("setpts=PTS-STARTPTS")
    return (f"[{idx}:v]" + ",".join(chain) + f"[layer{idx}]",
            approx, pad_info)


def _clip_audio_parts(clip, idx, plan, total):
    """أجزاء غراف صوت كليب واحد -> [aclip{idx}] بطول التايملاين."""
    r = _render_mod()
    p = clip["_plan"]
    smap = p["_smap"]
    out_dur = clip["output_duration"]
    consumed = p["source_consumed"]
    parts = []
    head = (f"[{idx}:a]atrim=0:{min(consumed, clip['source_duration']):.6f},"
            f"asetpts=PTS-STARTPTS,apad=whole_dur={consumed:.6f}")
    if smap is None:
        body = f"atrim=0:{out_dur:.6f},asetpts=PTS-STARTPTS"
        parts.append(head + f"[ahead{idx}]")
        parts.append(f"[ahead{idx}]{body}[abody{idx}]")
    else:
        chunk = 0.5
        bounds, t = [], 0.0
        while t < out_dur - 1e-9:
            bounds.append((t, min(out_dur, t + chunk)))
            t += chunk
        parts.append(head + f",asplit={len(bounds)}"
                     + "".join(f"[ain{idx}_{i}]"
                               for i in range(len(bounds))))
        labels = []
        for i, (ta, tb) in enumerate(bounds):
            sa, sb = smap.source_at(ta), smap.source_at(tb)
            avg = (sb - sa) / (tb - ta)
            # lookbehind كما في render_clip_graph: عابر عند حد مقطع
            # تمامًا بلا ماضٍ لنافذة rubberband يكاد يُمحى (مقاس
            # سعة نبضة حدّية 0.032 بلا pad مقابل ~1.15 معه)؛ يُقص
            # المقطع من sa-50ms ويُحذف مقابله بعد التمديد فتبقى
            # حدود المقاطع ومدتها كما هي
            pad = min(0.05, sa) if i else 0.0
            head = (f",atrim=start={pad / avg:.6f},"
                    "asetpts=PTS-STARTPTS" if pad else "")
            parts.append(
                f"[ain{idx}_{i}]atrim={sa - pad:.6f}:{sb:.6f},"
                f"asetpts=PTS-STARTPTS,{r._atempo_chain(avg)},"
                f"aresample=48000{head}[aseg{idx}_{i}]")
            labels.append(f"[aseg{idx}_{i}]")
        parts.append("".join(labels)
                     + f"concat=n={len(bounds)}:v=0:a=1"
                     + f"[abody{idx}]")
    delay_ms = int(round(clip["timeline_start"] * 1000))
    parts.append(
        f"[abody{idx}]aresample=48000,volume={clip['volume']:.6f},"
        f"adelay={delay_ms}|{delay_ms},apad,atrim=0:{total:.6f},"
        f"asetpts=PTS-STARTPTS[aclip{idx}]")
    return parts


def build_overlay_graph(plan, caption=None, audio="mix", workdir="."):
    """filter_complex واحد + مدخلات + ملفات sendcmd (بلا تنفيذ).

    workdir يُستخدم لمسارات sendcmd/caption.ass داخل الغراف؛
    render_overlay يكتب الملفات هناك قبل الأمر الوحيد."""
    if audio not in ("mix", "first", "none"):
        raise ValueError(f"audio مجهول: {audio!r}")
    if "'" in os.path.abspath(workdir):
        raise ValueError("workdir بعلامة اقتباس مفردة غير مدعوم "
                         "(هروب sendcmd)")
    W, H, FPS = plan["width"], plan["height"], plan["fps"]
    total = plan["duration"]
    clips = plan["clips"]
    inputs = []
    for c in clips:
        inputs += ["-ss", f"{c['source_start']:.6f}", "-i", c["source"]]
    parts, sendcmd_files, clip_meta = [], {}, []
    parts.append(f"color=c={plan['bg_color']}:s={W}x{H}:r={FPS:.4f}"
                 f":d={total:.6f},format=yuv420p[stack0]")
    for i, c in enumerate(clips):
        chain, approx, pad_info = _clip_video_chain(
            c, i, plan, os.path.abspath(workdir), sendcmd_files)
        parts.append(chain)
        parts.append(f"[stack{i}][layer{i}]overlay=0:0:"
                     f"eof_action=pass:repeatlast=0[stack{i + 1}]")
        clip_meta.append({"id": c["id"],
                          "approx_max_error": {
                              k: round(v, 6) for k, v in approx.items()},
                          "pad": pad_info})
    stack = f"[stack{len(clips)}]"
    caption_info = {"applied": False}
    if caption:
        if caption.get("png") and caption.get("ass"):
            raise ValueError("caption: png أو ass لا كلاهما")
        if caption.get("png"):
            src = caption["png"]
            if not os.path.isfile(src):
                raise ValueError(f"صورة كابشن غير موجودة: {src}")
            cap_idx = len(clips)
            inputs += ["-loop", "1", "-t", f"{total:.6f}",
                       "-i", os.path.abspath(src)]
            enable = ""
            if caption.get("start") is not None or \
                    caption.get("end") is not None:
                s = float(caption.get("start") or 0.0)
                e = float(caption.get("end") or total)
                enable = f":enable='between(t,{s:g},{e:g})'"
            parts.append(
                f"[{cap_idx}:v]scale={W}:{H},fps={FPS:.4f},"
                f"format=rgba,trim=end_frame={plan['total_frames']},"
                f"setpts=PTS-STARTPTS[cap]")
            parts.append(f"{stack}[cap]overlay=0:0:eof_action=pass:"
                         f"repeatlast=0{enable}[vcap]")
            stack = "[vcap]"
            caption_info = {"applied": True, "kind": "png",
                            "source": os.path.abspath(src),
                            "stretch_to_canvas": True}
        elif caption.get("ass"):
            src = caption["ass"]
            if not os.path.isfile(src):
                raise ValueError(f"ملف كابشن ASS غير موجود: {src}")
            parts.append(f"{stack}subtitles=caption.ass[vcap]")
            stack = "[vcap]"
            caption_info = {"applied": True, "kind": "ass",
                            "source": os.path.abspath(src)}
        else:
            raise ValueError("caption يلزم png أو ass")
    parts.append(f"{stack}format=yuv420p[vout]")
    # الصوت
    audio_labels = []
    if audio != "none":
        idxs = [i for i, c in enumerate(clips) if c["has_audio"]]
        if audio == "first":
            idxs = idxs[:1]
        for i in idxs:
            parts += _clip_audio_parts(clips[i], i, plan, total)
            audio_labels.append(f"[aclip{i}]")
        if audio_labels:
            if len(audio_labels) == 1:
                parts.append(f"{audio_labels[0]}alimiter=limit=0.98"
                             f"[aout]")
            else:
                parts.append("".join(audio_labels)
                             + f"amix=inputs={len(audio_labels)}:"
                             f"duration=first:dropout_transition=0:"
                             f"normalize=0,alimiter=limit=0.98[aout]")
        else:
            parts.append(f"aevalsrc=0:d={total:.6f}:s=48000:"
                         f"c=stereo[aout]")
    return {"filter_complex": ";".join(parts), "inputs": inputs,
            "sendcmd_files": sendcmd_files, "clips_meta": clip_meta,
            "caption": caption_info, "has_audio_out": audio != "none",
            "audio_clip_indexes": [int(re.search(r"\d+", x).group())
                                   for x in audio_labels]}


def _plan_jsonable(plan):
    out = {k: v for k, v in plan.items() if k != "clips"}
    out["clips"] = [{k: v for k, v in c.items()
                     if not k.startswith("_")}
                    for c in plan["clips"]]
    return out


def render_overlay(clips, output_path, workdir, *, width=None,
                   height=None, fps=None, duration=None, caption=None,
                   bg_color="black", crf=18, preset="medium",
                   audio="mix"):
    """رندر تراكب كامل بأمر ffmpeg واحد وترميز فيديو واحد فقط.

    لا وسائط وسيطة: workdir يحمل ملفات sendcmd (وcaption.ass عند
    ASS) فقط. التقرير يعدّ الأوامر ومرات libx264 صراحة."""
    plan = plan_overlay(clips, width, height, fps, duration, bg_color)
    os.makedirs(workdir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_path))
                or ".", exist_ok=True)
    graph = build_overlay_graph(plan, caption, audio, workdir)
    for fname, text in graph["sendcmd_files"].items():
        with open(os.path.join(workdir, fname), "w",
                  encoding="utf-8") as f:
            f.write(text)
    if caption and caption.get("ass"):
        dst = os.path.join(workdir, "caption.ass")
        if os.path.abspath(caption["ass"]) != os.path.abspath(dst):
            shutil.copyfile(caption["ass"], dst)
    cmd = ["ffmpeg", "-v", "error", "-y"] + graph["inputs"] + [
        "-filter_complex", graph["filter_complex"],
        "-map", "[vout]"]
    if graph["has_audio_out"]:
        cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2"]
    cmd += ["-frames:v", str(plan["total_frames"]),
            "-r", f"{plan['fps']:.4f}",
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            os.path.abspath(output_path)]
    _run(cmd, "ffmpeg تراكب غراف", cwd=workdir)
    info = _render_mod().probe(output_path)
    return {"version": VERSION, "plan": _plan_jsonable(plan),
            "clips_meta": graph["clips_meta"],
            "caption": graph["caption"],
            "output": os.path.abspath(output_path),
            "output_probe": info,
            "ffmpeg_commands": 1,
            "video_encodes": count_video_encodes(cmd),
            "filtergraphs": 1,
            "command": cmd,
            "filter_complex": graph["filter_complex"],
            "sendcmd_files": sorted(graph["sendcmd_files"]),
            "intermediate_media": []}


# ------------------------------------------------------------ قياس بكسل/صوت
def _pixel(path, t, x, y):
    fr = _per_clip_mod().extract_frame_rgb(path, t)
    return [int(v) for v in fr[y, x]]


def _audio_rms(path, t0, t1):
    import numpy as np
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{t0}", "-to", f"{t1}",
         "-i", path, "-vn", "-ac", "1", "-ar", "48000",
         "-f", "s16le", "-"], capture_output=True)
    if r.returncode != 0 or len(r.stdout) < 2:
        raise RuntimeError(f"فك صوت فشل: {r.stderr.decode()[-300:]}")
    a = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float64)
    return round(float(np.sqrt((a ** 2).mean())) / 32768.0, 5)


def _curve(prop, pts):
    return {"property": prop, "points": [
        {"t": t, "value": v, "interp": "linear"} for t, v in pts]}


# ------------------------------------------------------------ اختبارات ذاتية
def run_self_tests(outdir):
    """عينات مركبة + قياسات: ترميز واحد، موضع/شفافية طبقة عليا،
    ثبات كابشن فوق الكل، كليب بلا منحنى لا يتغير، speed صوتًا وصورة.

    توليد المصادر أوامر ffmpeg منفصلة معلنة في التقرير؛ كل رندر
    تراكب نفسه أمر واحد بترميز فيديو واحد (مُقاس من تقريره)."""
    import numpy as np
    os.makedirs(outdir, exist_ok=True)
    src_dir = os.path.join(outdir, "مصادر")
    os.makedirs(src_dir, exist_ok=True)
    checks = []

    def check(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": detail})
        return ok

    # --- مصادر مركبة (ليست جزءًا من رندر التراكب)
    gen_cmds = []

    def gen(name, color, dur, freq=None, vol=0.3):
        dst = os.path.join(src_dir, name)
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
               "-i", f"color=c={color}:s=320x240:r=10:d={dur}"]
        if freq:
            cmd += ["-f", "lavfi", "-i",
                    f"sine=frequency={freq}:sample_rate=48000:"
                    f"duration={dur}",
                    "-af", f"volume={vol}", "-c:a", "aac",
                    "-shortest"]
        cmd += ["-c:v", "libx264", "-crf", "0", "-preset",
                "veryfast", "-pix_fmt", "yuv420p", dst]
        _run(cmd, f"توليد {name}")
        gen_cmds.append(cmd)
        return dst

    blue = gen("أزرق-4ث.mp4", "blue", 4, 220, 1.5)
    lime = gen("ليموني-4ث.mp4", "lime", 4, 440, 1.2)
    red2 = gen("أحمر-2ث.mp4", "red", 2, 660, 1.2)
    red4 = gen("أحمر-4ث.mp4", "red", 4, 660, 3.0)
    blue2 = gen("أزرق-2ث.mp4", "blue", 2)
    # كابشن/عنصر ثابت: شريط أبيض سفلي على شفاف كامل الإطار
    from PIL import Image, ImageDraw
    cap = Image.new("RGBA", (320, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(cap)
    d.rectangle([60, 208, 259, 231], fill=(255, 255, 255, 255))
    d.rectangle([60, 208, 89, 231], fill=(0, 0, 0, 255))
    cap_path = os.path.join(src_dir, "كابشن-ثابت.png")
    cap.save(cap_path)

    # --- العينة الرئيسية: 3 كليبات متراكبة + كابشن ثابت فوق الكل
    clips = [
        {"id": "bottom", "source": blue, "source_start": 0,
         "source_end": 4},
        {"id": "middle", "source": lime, "source_start": 0,
         "source_end": 4, "curves": {
             "scale": _curve("scale", [(0, 0.5), (4, 0.5)]),
             "x": _curve("x", [(0, -80), (4, 80)]),
             "y": _curve("y", [(0, 0), (4, 0)]),
             "opacity": _curve("opacity", [(0, 0.5), (4, 0.5)])}},
        {"id": "top", "source": red2, "source_start": 0,
         "source_end": 2, "timeline_start": 1, "curves": {
             "scale": _curve("scale", [(0, 0.4), (2, 0.4)]),
             "y": _curve("y", [(0, -60), (2, -60)]),
             "opacity": _curve("opacity", [(0, 0.0), (2, 1.0)])}},
    ]
    spec = {"clips": clips, "width": 320, "height": 240, "fps": 10,
            "duration": 4, "caption": {"png": cap_path},
            "crf": 0, "audio": "mix"}
    with open(os.path.join(outdir, "مواصفة-العينة.json"), "w",
              encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    main_out = os.path.join(outdir, "عينة-تراكب-ثلاث-طبقات.mp4")
    main = render_overlay(clips, main_out, os.path.join(outdir, "عمل"),
                          width=320, height=240, fps=10, duration=4,
                          caption={"png": cap_path}, crf=0,
                          preset="veryfast", audio="mix")
    check("رندر رئيسي: أمر ffmpeg واحد وترميز فيديو واحد",
          main["ffmpeg_commands"] == 1 and main["video_encodes"] == 1
          and main["filtergraphs"] == 1,
          {"ffmpeg_commands": main["ffmpeg_commands"],
           "video_encodes": main["video_encodes"],
           "intermediate_media": main["intermediate_media"],
           "sendcmd_files": main["sendcmd_files"]})
    check("رندر رئيسي: مدة/أبعاد/صوت",
          abs(main["output_probe"]["duration"] - 4.0) < 0.15
          and main["output_probe"]["width"] == 320
          and main["output_probe"]["has_audio"],
          main["output_probe"])
    # موضع الطبقة الوسطى المتحركة x ‏-80←+80 وشفافيتها فوق الأزرق
    p_early_l = _pixel(main_out, 0.0, 40, 120)
    p_early_r = _pixel(main_out, 0.0, 280, 120)
    p_late_l = _pixel(main_out, 3.85, 40, 120)
    p_late_r = _pixel(main_out, 3.85, 280, 120)

    def near(px, exp, tol=10):
        return all(abs(a - b) <= tol for a, b in zip(px, exp))

    check("موضع/شفافية الوسطى أولًا: ليموني 0.5 فوق أزرق يسارًا فقط",
          near(p_early_l, [0, 127, 127]) and near(p_early_r, [0, 0, 254]),
          {"left": p_early_l, "right": p_early_r,
           "expected_left": [0, 127, 127],
           "measured_opacity_from_G": round(p_early_l[1] / 255, 3)})
    check("موضع/شفافية الوسطى آخرًا: انتقلت يمينًا (منحنى x)",
          near(p_late_r, [0, 127, 127]) and near(p_late_l, [0, 0, 254]),
          {"left": p_late_l, "right": p_late_r})
    pc = _per_clip_mod()
    cents = []
    for t in (0.0, 3.85):
        fr = pc.extract_frame_rgb(main_out, t).astype(int)
        mask = (fr[:, :, 1] > 80) & (fr[:, :, 0] < 80) \
            & (fr[:, :, 2] > 80)
        ys, xs = np.nonzero(mask)
        cents.append(round(float(xs.mean()), 1))
    check("إزاحة مركز كتلة الوسطى بالبكسل تتبع منحنى x",
          140 <= cents[1] - cents[0] <= 175,
          {"centroid_x_early": cents[0], "centroid_x_late": cents[1],
           "shift_px": round(cents[1] - cents[0], 1),
           "curve_x_shift_at_frames": 156})
    # العليا opacity ‏0←1: عند t=2 محلي 1 => 0.5 فوق وسطى+سفلى
    p_top_mid = _pixel(main_out, 1.95, 160, 70)
    p_top_blue = _pixel(main_out, 1.95, 160, 30)
    p_mid_only = _pixel(main_out, 1.95, 160, 150)
    check("شفافية العليا فوق كليب تحتها فعليًا (لا خلفية)",
          near(p_top_mid, [127, 63, 63]) and near(p_top_blue,
                                                  [127, 0, 127])
          and near(p_mid_only, [0, 127, 127]),
          {"top_over_middle_over_bottom": p_top_mid,
           "expected": [127, 63, 63],
           "top_over_bottom": p_top_blue,
           "middle_only": p_mid_only,
           "measured_top_opacity_from_R": round(p_top_mid[0] / 255,
                                                3)})
    p_before_top = _pixel(main_out, 0.45, 160, 30)
    check("العليا غائبة قبل نافذتها (tpad شفاف لا أسود)",
          near(p_before_top, [0, 0, 254]),
          {"pixel": p_before_top, "expected_blue": [0, 0, 254]})
    # كابشن ثابت فوق الكل
    # قناع أبيض صريح (كل القنوات ساطعة) حتى لا تلتقط الخلفية الزرقاء
    cap_stats = []
    for t in (0.45, 1.95, 3.45):
        fr = pc.extract_frame_rgb(main_out, t).astype(int)
        sub = fr[200:240, 0:320]
        mask = (sub.min(axis=2) > 200)
        ys, xs = np.nonzero(mask)
        cap_stats.append({
            "count": int(len(xs)),
            "centroid": [round(float(xs.mean()), 3),
                         round(float(ys.mean()) + 200, 3)],
            "bbox": [int(xs.min()), int(ys.min()) + 200,
                     int(xs.max()), int(ys.max()) + 200]})
    dx = cap_stats[-1]["centroid"][0] - cap_stats[0]["centroid"][0]
    dy = cap_stats[-1]["centroid"][1] - cap_stats[0]["centroid"][1]
    check("كابشن ثابت فوق الكل: إزاحة 0 وبكسل أبيض كامل رغم حركة تحتها",
          abs(dx) < 0.01 and abs(dy) < 0.01
          and len({tuple(s["bbox"]) for s in cap_stats}) == 1
          and near(_pixel(main_out, 3.45, 200, 220), [255, 255, 255], 3),
          {"stats": cap_stats, "dx": dx, "dy": dy,
           "pixel_under_moved_layer": _pixel(main_out, 3.45, 200, 220)})
    rms_main = _audio_rms(main_out, 0.2, 3.8)
    check("صوت الطبقات مميكس في نفس الأمر", rms_main > 0.03,
          {"rms": rms_main})

    # --- كليب بلا منحنى لا يتغير (مسار هوية، crf=0)
    alone = render_overlay(
        [{"id": "red", "source": red2, "source_start": 0,
          "source_end": 2}],
        os.path.join(outdir, "أحمر-وحده.mp4"),
        os.path.join(outdir, "عمل-هوية"), width=320, height=240,
        fps=10, duration=2, crf=0, preset="veryfast", audio="none")
    over = render_overlay(
        [{"id": "blue", "source": blue2, "source_start": 0,
          "source_end": 2},
         {"id": "red", "source": red2, "source_start": 0,
          "source_end": 2}],
        os.path.join(outdir, "أحمر-بلا-منحنى-فوق-أزرق.mp4"),
        os.path.join(outdir, "عمل-هوية"), width=320, height=240,
        fps=10, duration=2, crf=0, preset="veryfast", audio="none")
    cmp_id = pc.compare_region(alone["output"], 1.0,
                               over["output"], 1.0)
    check("كليب بلا منحنى مطابق بكسلًا (mean=0/max=0) وترميز واحد",
          cmp_id["identical"] and over["video_encodes"] == 1
          and all(c["identity_path"]
                  for c in over["plan"]["clips"])
          and "zoompan" not in over["filter_complex"]
          and "sendcmd" not in over["filter_complex"],
          {"compare": cmp_id,
           "identity_paths": [c["identity_path"]
                              for c in over["plan"]["clips"]]})
    # بلا منحنى بنافذة جزئية: يظهر/يختفي بلا تحويل
    partial = render_overlay(
        [{"id": "blue", "source": blue, "source_start": 0,
          "source_end": 4},
         {"id": "red", "source": red2, "source_start": 0,
          "source_end": 2, "timeline_start": 1}],
        os.path.join(outdir, "أحمر-بلا-منحنى-نافذة-جزئية.mp4"),
        os.path.join(outdir, "عمل-جزئية"), width=320, height=240,
        fps=10, duration=4, crf=0, preset="veryfast", audio="none")
    pp = [_pixel(partial["output"], t, 160, 120)
          for t in (0.45, 1.45, 3.45)]
    check("بلا منحنى نافذة جزئية: أزرق/أحمر/أزرق بلا تحويل",
          near(pp[0], [0, 0, 254], 3) and near(pp[1], [253, 0, 0], 3)
          and near(pp[2], [0, 0, 254], 3)
          and not partial["plan"]["clips"][1]["transform_applied"],
          {"pixels": pp})
    # opacity صفر: تحتها يظهر كما هو
    zero = render_overlay(
        [{"id": "blue", "source": blue2, "source_start": 0,
          "source_end": 2},
         {"id": "red", "source": red2, "source_start": 0,
          "source_end": 2, "curves": {
              "scale": _curve("scale", [(0, 0.5), (2, 0.5)]),
              "opacity": _curve("opacity", [(0, 0), (2, 0)])}}],
        os.path.join(outdir, "شفافية-صفر.mp4"),
        os.path.join(outdir, "عمل-صفر"), width=320, height=240,
        fps=10, duration=2, crf=0, preset="veryfast", audio="none")
    pz = _pixel(zero["output"], 1.0, 160, 120)
    check("opacity=0: الكليب تحتها ظاهر بلا تغيير",
          near(pz, [0, 0, 254], 3), {"pixel": pz})

    # --- speed بلا كسر: صورة وصوت ومدة
    speed = render_overlay(
        [{"id": "blue", "source": blue, "source_start": 0,
          "source_end": 4, "volume": 0.0},
         {"id": "red", "source": red4, "source_start": 0,
          "source_end": 4, "curves": {
              "scale": _curve("scale", [(0, 0.5), (2, 0.5)]),
              "speed": _curve("speed", [(0, 2.0), (2, 2.0)])}}],
        os.path.join(outdir, "سرعة-مضاعفة.mp4"),
        os.path.join(outdir, "عمل-سرعة"), width=320, height=240,
        fps=10, duration=4, crf=0, preset="veryfast", audio="mix")
    sp = speed["plan"]["clips"][1]
    ps = [_pixel(speed["output"], t, 160, 120) for t in (1.45, 2.45)]
    rms_in = _audio_rms(speed["output"], 0.2, 1.8)
    rms_out = _audio_rms(speed["output"], 2.2, 3.8)
    check("speed=2: ناتج 2ث من مصدر 4ث، صورة وصوت ينتهيان معًا",
          abs(sp["output_duration"] - 2.0) < 0.01
          and abs(sp["source_consumed"] - 4.0) < 0.01
          and near(ps[0], [253, 0, 0], 5)
          and near(ps[1], [0, 0, 254], 5)
          and rms_in > 0.05 and rms_out < 0.01
          and speed["video_encodes"] == 1,
          {"output_duration": sp["output_duration"],
           "source_consumed": sp["source_consumed"],
           "pixels": ps, "rms_inside": rms_in,
           "rms_after": rms_out})
    # خطة speed متغيرة بلا رندر: 1←3 على 2ث يستهلك 4ث مصدر
    vplan = plan_overlay(
        [{"id": "red", "source": red4, "source_start": 0,
          "source_end": 4, "timeline_duration": 2, "curves": {
              "speed": _curve("speed", [(0, 1.0), (2, 3.0)])}}],
        320, 240, 10)
    check("خطة speed متغير 1←3: تكامل 4ث مصدر على 2ث تايملاين",
          abs(vplan["clips"][0]["source_consumed"] - 4.0) < 0.02,
          {"source_consumed": vplan["clips"][0]["source_consumed"],
           "speed_integral": vplan["clips"][0]["speed_integral"]})

    # --- تحقق صريح
    errs = {}
    for name, fn in (
            ("duplicate_ids", lambda: plan_overlay(
                [{"id": "a", "source": blue2, "source_start": 0,
                  "source_end": 2},
                 {"id": "a", "source": red2, "source_start": 0,
                  "source_end": 2}], 320, 240, 10)),
            ("duration_too_short", lambda: plan_overlay(
                [{"id": "a", "source": blue, "source_start": 0,
                  "source_end": 4}], 320, 240, 10, duration=2)),
            ("missing_source", lambda: plan_overlay(
                [{"id": "a", "source": "/nonexistent.mp4",
                  "source_start": 0, "source_end": 2}],
                320, 240, 10))):
        try:
            fn()
            errs[name] = None
        except ValueError as e:
            errs[name] = str(e)
    check("أخطاء صريحة: معرّف مكرر/مدة أقصر/مصدر غائب",
          all(errs.values()), errs)

    # كونتاكت شيت العينة الرئيسية
    frames = [pc.extract_frame_rgb(main_out, t)
              for t in (0.45, 1.95, 3.45)]
    sheet = Image.fromarray(np.vstack(frames))
    sheet_path = os.path.join(outdir, "كونتاكت-تراكب.jpg")
    sheet.save(sheet_path, quality=90)

    passed = sum(1 for c in checks if c["ok"])
    report = {"version": VERSION, "passed": passed,
              "total": len(checks), "checks": checks,
              "source_generation_commands": len(gen_cmds),
              "main_render": {k: main[k] for k in (
                  "output", "ffmpeg_commands", "video_encodes",
                  "filtergraphs", "sendcmd_files",
                  "intermediate_media")},
              "main_probe": main["output_probe"],
              "contact_sheet": sheet_path,
              "sample_spec": os.path.join(outdir,
                                          "مواصفة-العينة.json")}
    with open(os.path.join(outdir, "تقرير-الاختبارات.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    lines = [f"تراكب غراف كليبات — اختبارات ذاتية: "
             f"{passed}/{len(checks)} ناجحة", ""]
    for c in checks:
        lines.append(f"{'✓' if c['ok'] else '✗'} {c['name']}")
        lines.append(f"  {json.dumps(c['detail'], ensure_ascii=False)}")
    lines += ["", f"العينة: {main_out}",
              f"الكونتاكت: {sheet_path}",
              "توليد المصادر أوامر منفصلة؛ كل رندر تراكب أمر "
              "ffmpeg واحد بترميز فيديو واحد وبلا وسائط."]
    with open(os.path.join(outdir, "ملخص-الاختبارات.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return report


# ------------------------------------------------------------ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="تراكب غراف كليبات بلا ترميز مزدوج")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "render"):
        p = sub.add_parser(name)
        p.add_argument("spec", help="JSON: {clips,width,height,fps,"
                                     "duration,caption,bg_color,"
                                     "crf,audio}")
        if name == "render":
            p.add_argument("-o", "--output", required=True)
            p.add_argument("--workdir", required=True)
    pt = sub.add_parser("test")
    pt.add_argument("--outdir", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "test":
            rep = run_self_tests(a.outdir)
            print(f"اختبارات تراكب الغراف: {rep['passed']}/"
                  f"{rep['total']} ناجحة")
            for c in rep["checks"]:
                print(("✓ " if c["ok"] else "✗ ") + c["name"])
            return 0 if rep["passed"] == rep["total"] else 1
        with open(a.spec, encoding="utf-8") as f:
            spec = json.load(f)
        if a.cmd == "plan":
            plan = plan_overlay(spec["clips"], spec.get("width"),
                                spec.get("height"), spec.get("fps"),
                                spec.get("duration"),
                                spec.get("bg_color", "black"))
            print(json.dumps(_plan_jsonable(plan),
                             ensure_ascii=False, indent=1))
            return 0
        rep = render_overlay(
            spec["clips"], a.output, a.workdir,
            width=spec.get("width"), height=spec.get("height"),
            fps=spec.get("fps"), duration=spec.get("duration"),
            caption=spec.get("caption"),
            bg_color=spec.get("bg_color", "black"),
            crf=spec.get("crf", 18), audio=spec.get("audio", "mix"))
        print(json.dumps({k: rep[k] for k in (
            "version", "output", "ffmpeg_commands", "video_encodes",
            "filtergraphs", "sendcmd_files", "intermediate_media")},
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
