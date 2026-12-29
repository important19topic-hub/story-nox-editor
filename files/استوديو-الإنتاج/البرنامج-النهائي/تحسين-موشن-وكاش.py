#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تحسين موشن وكاش — وحدة ج (جولة أعلى التحسينات)
================================================
ثلاثة أجزاء، كلها محلية مجانية، بعيدًا عن متصفح المستخدم، بلا ثري دي
وبلا نشر وبلا مدفوع. لا تعدّل برنامج.py من هنا؛ الدمج عند الأب.

1) كي فريمات وانتقالات بستايل واحد فقط: كاميرا وثائقية بطيئة
   2.5D parallax (دفع بطيء + انجراف خفيف، بلا دمج ستايلات):
   - منحنيات easing (الافتراضي smootherstep = ease-in-out ناعم
     بمشتقة صفر عند الطرفين) لموضع x/y وحجم scale وشفافية opacity.
   - sample/graph: قيم وسرعة لكل خاصية (بيانات Graph بسيطة للواجهة).
   - smoothness: قياس اهتزاز/تسارع تحليلي (قفزة سرعة عند وصلات
     الكي فريم، RMS jerk، أقصى تسارع) — قبل (خطي) وبعد (easing).
   - render_motion: رندر فعلي بـffmpeg (scale/crop بتعبيرات زمنية
     eval=frame + supersample×2 يقلل خطوة التكميم من 1px إلى 0.5px).
   - render_parallax: طبقات بعمق depth (0 بعيد..1 قريب) تتحرك
     بنسب مختلفة من نفس حركة الكاميرا — 2.5D بلا ثري دي.
   - render_motion_transition: انتقال مرتبط بالحركة (match-move
     dissolve): الكاميرا تستمر بنفس الاتجاه والسرعة عبر القطع
     بينما تذوب الصورة الثانية فوق الأولى، بدل قطع يقفز بالموضع.

2) كاش مقاطع ببصمة مدخلات (SegmentCache):
   بصمة = sha256 لمحتوى ملفات الإدخال + كل معاملات الرندر + نسخة
   ffmpeg + نسخة الوحدة. إصابة الكاش تتحقق بـffprobe قبل الاستخدام،
   والكتابة ذرّية (tmp+rename)، وmanifest JSON، وإخلاء LRU اختياري
   بسقف بايتات. تغيير أي معامل أو بايت في الإدخال = بصمة جديدة.

3) تدقيق واجهة آلي بلا متصفح (audit_ui + patch_ui_html):
   استخراج HTML/JS وفحص node --check وفحوص ثابتة لعيوب وجدتها
   محاكاة DOM (في مجلد الجولة): Ctrl+Z أثناء الكتابة في حقل نصي
   كان يطلق undo للمشروع، وsplit خارج الكليب المحدد، وتحرير نص
   كابشن على كليب غير نصي، وإضافة كليب على مسار كابشن — كلها كانت
   تُرسل للخادم بلا حارس في الواجهة. patch_ui_html يصلحها الأربعة
   (idempotent) بنفس نمط patch_html القائم في مميزات-تحرير.py.

سطر الدمج المقترح بالضبط في برنامج.py (بعد سطر 814 الحالي
`HTML, _HTML_PATCH_REPORT = edit_features_mod().patch_html(HTML)`):
    HTML = _load("final_motion_cache", os.path.join(HERE, "تحسين-موشن-وكاش.py")).patch_ui_html(HTML)[0]
واختياريًا لاحقًا: خيار تصدير --motion-cache DIR يستدعي
render_cached_motion(...) لكل مقطع موشن قبل الدمج النهائي.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_sibling(name, filename):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# Q4: افتراضيات الموشن (easing/مدد/preset) من motion-config.json الواحد،
# مطابقة للقائم سابقًا؛ linear الصريح في بيانات قائمة طلب صريح لا يُكسر،
# وأي مبرر مرفق قصير يُرفض.
_motion_cfg_mod = _load_sibling("motion_config_q4", "إعدادات-موشن-Q4.py")
MOTION_CONFIG = _motion_cfg_mod.load_motion_config()
_KF_EL = MOTION_CONFIG["elements"]["keyframe_camera"]
_DOC_EL = MOTION_CONFIG["elements"]["documentary_preset"]
_GRAPH_FPS = MOTION_CONFIG["elements"]["graph_series"]["fps"]
_RENDER_FPS = MOTION_CONFIG["elements"]["motion_render"]["fps"]  # Q4

VERSION = "motion-cache/1"
PROPS = ("x", "y", "scale", "opacity")
_DEFAULTS = {"x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0}

# ============================================================ 1) easing
# كل منحنى: دالة بايثون + مشتقتها + قالب تعبير ffmpeg في المتغير u.
def _smoother(u): return u * u * u * (u * (u * 6 - 15) + 10)
def _smoother_d(u): return 30 * u * u * (u - 1) * (u - 1)

EASINGS = {
    "linear":       (lambda u: u, lambda u: 1.0, "({u})"),
    "ease_in_out":  (_smoother, _smoother_d,
                     "(({u})*({u})*({u})*(({u})*(({u})*6-15)+10))"),
    "ease_out":     (lambda u: 1 - (1 - u) ** 3,
                     lambda u: 3 * (1 - u) ** 2, "(1-pow(1-({u}),3))"),
    "ease_in":      (lambda u: u ** 3, lambda u: 3 * u * u, "pow({u},3)"),
    "hold":         (lambda u: 0.0, lambda u: 0.0, "0"),
}
DEFAULT_EASE = _KF_EL["easing"]  # من motion-config؛ ستايل واحد وثائقي بطيء


def validate_keyframes(kfs) -> list[dict]:
    """يتحقق ويطبّع كي فريمات: [{t,x,y,scale,opacity,ease}] مرتبة زمنيًا.

    ease في الكي فريم يحكم المقطع الذي يبدأ عنده. قيم ناقصة تأخذ
    الافتراضي (موضع 0، حجم 1، شفافية 1). أخطاء صريحة لا صامتة.
    """
    if not kfs:
        raise ValueError("كي فريمات فارغة")
    out = []
    for i, k in enumerate(kfs):
        if not isinstance(k, dict) or "t" not in k:
            raise ValueError(f"كي فريم {i} بلا t")
        ease = k.get("ease", DEFAULT_EASE)
        if ease not in EASINGS:
            raise ValueError(f"easing مجهول: {ease} (المتاح: {sorted(EASINGS)})")
        row = {"t": float(k["t"]), "ease": ease}
        if "linear_justification" in k:
            # مبرر موثق مرفق: قصير/فارغ يُرفض (Q4)؛ غيابه مع linear
            # صريح في بيانات قائمة يبقى طلبًا صريحًا كما كان.
            row["linear_justification"] = \
                _motion_cfg_mod.require_linear_justification(
                    k["linear_justification"],
                    MOTION_CONFIG["policy"]["min_justification_chars"],
                    f"كي فريم {i} linear")
        for p in PROPS:
            row[p] = float(k.get(p, _DEFAULTS[p]))
        if row["scale"] <= 0:
            raise ValueError(f"scale يجب أن يكون موجبًا (كي فريم {i})")
        if not 0.0 <= row["opacity"] <= 1.0:
            raise ValueError(f"opacity خارج 0..1 (كي فريم {i})")
        out.append(row)
    out.sort(key=lambda r: r["t"])
    for a, b in zip(out, out[1:]):
        if b["t"] - a["t"] < 1e-6:
            raise ValueError(f"كي فريمان عند نفس الزمن تقريبًا: {a['t']}")
    return out


def _segment(kfs, t):
    """(فهرس المقطع، u داخل المقطع) أو (None, قيمة طرفية) خارج النطاق."""
    if t <= kfs[0]["t"]:
        return None, 0
    if t >= kfs[-1]["t"]:
        return None, len(kfs) - 1
    for i in range(len(kfs) - 1):
        if kfs[i]["t"] <= t < kfs[i + 1]["t"]:
            span = kfs[i + 1]["t"] - kfs[i]["t"]
            return i, (t - kfs[i]["t"]) / span
    return None, len(kfs) - 1


def sample_keyframes(kfs, t: float) -> dict:
    """قيم الخصائص الأربع عند زمن t (تثبيت عند الطرفين خارج النطاق)."""
    kfs = validate_keyframes(kfs)
    i, u = _segment(kfs, float(t))
    if i is None:
        return {p: kfs[u][p] for p in PROPS}
    e = EASINGS[kfs[i]["ease"]][0](u)
    return {p: kfs[i][p] + (kfs[i + 1][p] - kfs[i][p]) * e for p in PROPS}


def velocity_at(kfs, t: float) -> dict:
    """السرعة التحليلية (وحدة/ثانية) لكل خاصية عند t."""
    kfs = validate_keyframes(kfs)
    i, u = _segment(kfs, float(t))
    if i is None:
        return {p: 0.0 for p in PROPS}
    span = kfs[i + 1]["t"] - kfs[i]["t"]
    d = EASINGS[kfs[i]["ease"]][1](u) / span
    return {p: (kfs[i + 1][p] - kfs[i][p]) * d for p in PROPS}


def graph_series(kfs, fps: float = _GRAPH_FPS, duration: float | None = None) -> dict:
    """بيانات Graph بسيطة: زمن + قيمة وسرعة كل خاصية، جاهزة JSON للواجهة."""
    kfs = validate_keyframes(kfs)
    # Q4: مدة المستدعي أولًا، وإلا motion-config (null=آخر كي فريم)
    dur = float(_motion_cfg_mod.resolve_duration(
        MOTION_CONFIG, "keyframe_camera", duration) or kfs[-1]["t"])
    n = max(2, int(round(dur * fps)) + 1)
    ts = [dur * i / (n - 1) for i in range(n)]
    series = {"t": [round(t, 4) for t in ts], "fps": fps, "duration": dur}
    for p in PROPS:
        series[p] = [round(sample_keyframes(kfs, t)[p], 5) for t in ts]
        series[p + "_vel"] = [round(velocity_at(kfs, t)[p], 5) for t in ts]
    return series


def smoothness(kfs, fps: float = _GRAPH_FPS, duration: float | None = None) -> dict:
    """قياس سلاسة: قفزة سرعة عند الوصلات + تسارع وjerk من عينات كثيفة.

    jerk عالٍ = اهتزاز محسوس (تغيّر مفاجئ في التسارع). المقارنة
    العادلة: نفس قيم الكي فريم، ease خطي (قبل) مقابل ease_in_out (بعد).
    """
    kfs = validate_keyframes(kfs)
    # Q4: مدة المستدعي أولًا، وإلا motion-config (null=آخر كي فريم)
    dur = float(_motion_cfg_mod.resolve_duration(
        MOTION_CONFIG, "keyframe_camera", duration) or kfs[-1]["t"])
    # قفزة السرعة التحليلية عند كل وصلة داخلية
    jumps = {}
    for p in PROPS:
        worst = 0.0
        for i in range(1, len(kfs) - 1):
            span_l = kfs[i]["t"] - kfs[i - 1]["t"]
            span_r = kfs[i + 1]["t"] - kfs[i]["t"]
            v_left = (kfs[i][p] - kfs[i - 1][p]) * \
                EASINGS[kfs[i - 1]["ease"]][1](1.0) / span_l
            v_right = (kfs[i + 1][p] - kfs[i][p]) * \
                EASINGS[kfs[i]["ease"]][1](0.0) / span_r
            worst = max(worst, abs(v_right - v_left))
        jumps[p] = round(worst, 4)
    # عينات 4×fps لتسارع/jerk عددي
    rate = fps * 4
    n = max(8, int(round(dur * rate)) + 1)
    dt = dur / (n - 1)
    metrics = {}
    for p in PROPS:
        pos = [sample_keyframes(kfs, dur * i / (n - 1))[p] for i in range(n)]
        vel = [(pos[i + 1] - pos[i]) / dt for i in range(n - 1)]
        acc = [(vel[i + 1] - vel[i]) / dt for i in range(n - 2)]
        jerk = [(acc[i + 1] - acc[i]) / dt for i in range(n - 3)]
        metrics[p] = {
            "max_abs_velocity": round(max(abs(v) for v in vel), 4),
            "max_abs_accel": round(max(abs(a) for a in acc), 3),
            "rms_jerk": round(math.sqrt(sum(j * j for j in jerk) / len(jerk)), 2),
            "max_abs_jerk": round(max(abs(j) for j in jerk), 2),
            "velocity_jump_at_joins": jumps[p],
        }
    return {"duration": dur, "sample_rate": rate, "props": metrics}


def documentary_preset(duration: float, push: float = _DOC_EL["push"],
                       drift_x: float = _DOC_EL["drift_x_px"],
                       drift_y: float = _DOC_EL["drift_y_px"],
                       fade_in: float = _DOC_EL["fade_in_s"],
                       fade_out: float = _DOC_EL["fade_out_s"]) -> list[dict]:
    """ستايل واحد معتمد: دفع وثائقي بطيء + انجراف خفيف، ease-in-out.

    ثلاث نقاط (بداية/منتصف/نهاية) حتى يتباطأ المنتصف قليلًا ككاميرا
    بشرية، لا سرعة ثابتة آلية. fade اختياري بالشفافية عند الطرفين.
    """
    d = float(duration)
    kfs = [
        {"t": 0.0, "x": -drift_x / 2, "y": -drift_y / 2, "scale": 1.0,
         "opacity": 0.0 if fade_in > 0 else 1.0},
        {"t": d / 2, "x": -drift_x * 0.15, "y": -drift_y * 0.15,
         "scale": 1.0 + push * 0.55, "opacity": 1.0},
        {"t": d, "x": drift_x / 2, "y": drift_y / 2, "scale": 1.0 + push,
         "opacity": 0.0 if fade_out > 0 else 1.0},
    ]
    if fade_in > 0:
        kfs.insert(1, {"t": min(fade_in, d / 2), "x": -drift_x / 2 + 2,
                       "y": -drift_y / 2, "scale": 1.005, "opacity": 1.0})
    if fade_out > 0:
        kfs.insert(-1, {"t": max(d - fade_out, d / 2), "x": drift_x / 2 - 2,
                        "y": drift_y / 2, "scale": 1.0 + push - 0.005,
                        "opacity": 1.0})
    return validate_keyframes(kfs)


# ------------------------------------------------- تعبيرات ffmpeg الزمنية
def _num(v: float) -> str:
    return f"{float(v):.6g}"


def ffmpeg_expr(kfs, prop: str, t_var: str = "t",
                t_offset: float = 0.0) -> str:
    """تعبير ffmpeg لقيمة خاصية بدلالة الزمن (قطعي بين الكي فريم).

    t_offset يزيح الزمن (لانتقال يستمر فيه منحنى الكاميرا عبر القطع).
    الفواصل غير مهربّة هنا؛ تُهرّب عند التضمين في filtergraph.
    """
    kfs = validate_keyframes(kfs)
    tv = t_var if not t_offset else f"({t_var}+{_num(t_offset)})"
    expr = _num(kfs[-1][prop])
    for i in range(len(kfs) - 2, -1, -1):
        a, b = kfs[i], kfs[i + 1]
        span = b["t"] - a["t"]
        u = f"(({tv}-{_num(a['t'])})/{_num(span)})"
        eased = EASINGS[a["ease"]][2].format(u=u)
        seg = f"({_num(a[prop])}+({_num(b[prop] - a[prop])})*{eased})"
        expr = f"if(lt({tv},{_num(b['t'])}),{seg},{expr})"
    first = kfs[0]
    expr = f"if(lt({tv},{_num(first['t'])}),{_num(first[prop])},{expr})"
    return expr


def _esc(expr: str) -> str:
    """تهريب فواصل/نقطتين داخل filtergraph."""
    return expr.replace(",", "\\,").replace(":", "\\:")


def _overscan(kfs, w: int, h: int) -> float:
    """تكبير أساسي يضمن هامش قصّ يكفي أقصى إزاحة وحجم أصغر من 1."""
    max_x = max(abs(k["x"]) for k in kfs)
    max_y = max(abs(k["y"]) for k in kfs)
    min_scale = min(k["scale"] for k in kfs)
    need = max(1.0 + 2 * max_x / w, 1.0 + 2 * max_y / h, 1.02)
    return need / max(min_scale, 0.2)


def _motion_chain(kfs, w: int, h: int, fps: float, supersample: int = 2,
                  depth: float = 1.0, t_offset: float = 0.0) -> str:
    """سلسلة فلاتر لطبقة واحدة: scale/crop زمني ثم تصغير من supersample.

    depth يخفف الإزاحة والدفع للطبقات البعيدة (parallax). الشفافية
    الثابتة هنا؛ المتغيرة تُبنى في filtergraph بقناة ألفا (أدناه).
    """
    kfs = validate_keyframes(kfs)
    if depth != 1.0:
        kfs = [dict(k, x=k["x"] * depth, y=k["y"] * depth,
                    scale=1.0 + (k["scale"] - 1.0) * depth) for k in kfs]
    ss = max(1, int(supersample))
    W, H = w * ss, h * ss
    over = _overscan(kfs, w, h)
    scale_e = ffmpeg_expr(kfs, "scale", t_offset=t_offset)
    x_e = ffmpeg_expr(kfs, "x", t_offset=t_offset)
    y_e = ffmpeg_expr(kfs, "y", t_offset=t_offset)
    # format=yuva420p أولًا: بلا ذلك يفقد scale ألفا الطبقات الشفافة
    # فتصبح مناطقها الشفافة سوداء معتمة تغطي ما تحتها (عيب مقاس)
    chain = (
        f"format=yuva420p,"
        f"scale=w='trunc({W}*{_num(over)}*({_esc(scale_e)})/2)*2'"
        f":h='trunc({H}*{_num(over)}*({_esc(scale_e)})/2)*2'"
        f":eval=frame:flags=bicubic,"
        f"crop={W}:{H}:x='(in_w-{W})/2+({ss})*({_esc(x_e)})'"
        f":y='(in_h-{H})/2+({ss})*({_esc(y_e)})',"
        f"fps={_num(fps)},setsar=1"
    )
    if ss > 1:
        chain += f",scale={w}:{h}:flags=bicubic"
    opacities = {round(k["opacity"], 4) for k in kfs}
    if len(opacities) == 1 and opacities != {1.0}:
        chain += (f",format=yuva420p,"
                  f"colorchannelmixer=aa={_num(next(iter(opacities)))}")
    return chain


def _opacity_graph(in_label: str, chain: str, kfs, w: int, h: int,
                   out_label: str, t_offset: float = 0.0) -> str:
    """يطبّق شفافية متغيرة بضرب ألفا المصدر الأصلية في منحنى الشفافية
    (لا استبدالها — الاستبدال يمحو شفافية طبقات PNG فتغطي ما تحتها
    بسواد معتم، عيب مقاس). قناة ألفا مصغّرة ×4 ثم alphamerge."""
    op_e = ffmpeg_expr(kfs, "opacity", t_var="T", t_offset=t_offset)
    qw, qh = max(2, w // 4 // 2 * 2), max(2, h // 4 // 2 * 2)
    return (
        f"[{in_label}]{chain},format=yuva420p,split[__a{out_label}][__b{out_label}];"
        f"[__b{out_label}]alphaextract,scale={qw}:{qh},"
        f"geq=lum='lum(X\\,Y)*clip({_esc(op_e)}\\,0\\,1)',"
        f"scale={w}:{h}:flags=bilinear[__al{out_label}];"
        f"[__a{out_label}][__al{out_label}]alphamerge[{out_label}]"
    )


def _has_varying_opacity(kfs) -> bool:
    return len({round(k["opacity"], 4) for k in validate_keyframes(kfs)}) > 1


def probe(path: str) -> dict:
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames",
         "-of", "json", path], capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise RuntimeError(f"ffprobe فشل على {path}: {p.stderr.strip()[:200]}")
    return json.loads(p.stdout)


def _is_image(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in (
        ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")


def _input_args(src: str, duration: float, fps: float) -> list[str]:
    if _is_image(src):
        return ["-loop", "1", "-framerate", _num(fps), "-t", _num(duration),
                "-i", src]
    return ["-i", src]


def _run_ffmpeg(args: list[str]) -> None:
    p = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args,
                       capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg فشل: {p.stderr.strip()[-500:]}")


def render_motion(src: str, out: str, kfs, width: int = 720, height: int = 1280,
                  fps: float = _RENDER_FPS, duration: float | None = None,
                  supersample: int = 2, preset: str = "veryfast",
                  crf: int = 18, keep_audio: bool = True) -> dict:
    """يرندر مقطع موشن واحد (صورة أو فيديو) بكي فريمات الستايل الواحد.

    الصوت إن وجد يُمرَّر مقصوصًا/مبطّنًا لطول المقطع دون معالجة.
    """
    kfs = validate_keyframes(kfs)
    # Q4: مدة المستدعي أولًا، وإلا motion-config (null=آخر كي فريم)
    dur = float(_motion_cfg_mod.resolve_duration(
        MOTION_CONFIG, "keyframe_camera", duration) or kfs[-1]["t"])
    if dur <= 0:
        raise ValueError("مدة الموشن يجب أن تكون موجبة")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    chain = _motion_chain(kfs, width, height, fps, supersample)
    pre = (f"[0:v]trim=duration={_num(dur)},"
           f"tpad=stop_mode=clone:stop_duration={_num(dur)},"
           f"setpts=PTS-STARTPTS,")
    if _has_varying_opacity(kfs):
        graph = (f"[0:v]trim=duration={_num(dur)},"
                 f"tpad=stop_mode=clone:stop_duration={_num(dur)},"
                 f"setpts=PTS-STARTPTS[__in];"
                 + _opacity_graph("__in", chain, kfs, width, height, "vout")
                 + ";[vout]format=yuv420p[vfin]")
        vlabel = "vfin"
    else:
        graph = pre + chain + ",format=yuv420p[vfin]"
        vlabel = "vfin"
    args = _input_args(src, dur, fps) + ["-filter_complex", graph,
                                         "-map", f"[{vlabel}]"]
    has_audio = False
    if keep_audio and not _is_image(src):
        try:
            has_audio = any(s.get("codec_type") == "audio"
                            for s in probe(src).get("streams", []))
        except Exception:
            has_audio = False
    if has_audio:
        args += ["-map", "0:a", "-af",
                 f"atrim=duration={_num(dur)},apad,atrim=duration={_num(dur)}",
                 "-c:a", "aac", "-b:a", "160k"]
    args += ["-t", _num(dur), "-c:v", "libx264", "-preset", preset,
             "-crf", str(crf), "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", out]
    t0 = time.perf_counter()
    _run_ffmpeg(args)
    info = probe(out)
    return {"out": out, "duration": float(info["format"]["duration"]),
            "seconds": round(time.perf_counter() - t0, 3),
            "bytes": os.path.getsize(out), "has_audio": has_audio,
            "smoothness": smoothness(kfs, fps, dur)}


def render_parallax(layers: list[dict], out: str, kfs,
                    width: int = 720, height: int = 1280, fps: float = _RENDER_FPS,
                    duration: float | None = None, bg: str = "black",
                    supersample: int = 2, preset: str = "veryfast",
                    crf: int = 18) -> dict:
    """2.5D parallax: طبقات [{src, depth 0..1, opacity?}] من كاميرا واحدة.

    depth=0 أبعد طبقة (حركة شبه معدومة)، 1 أقربها (حركة كاملة).
    الطبقات الشفافة (PNG بألفا) تعمل؛ المعتمة تغطي ما تحتها.
    بلا صوت (مقطع B-roll/بطاقة؛ الصوت يُدمج في الخط الرئيسي).
    """
    if not layers:
        raise ValueError("طبقات parallax فارغة")
    kfs = validate_keyframes(kfs)
    # Q4: مدة المستدعي أولًا، وإلا motion-config (null=آخر كي فريم)
    dur = float(_motion_cfg_mod.resolve_duration(
        MOTION_CONFIG, "keyframe_camera", duration) or kfs[-1]["t"])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    args: list[str] = []
    parts = [f"color=c={bg}:size={width}x{height}:rate={_num(fps)}"
             f":duration={_num(dur)}[bg0]"]
    cur = "bg0"
    for i, layer in enumerate(layers):
        src = layer["src"]
        depth = float(layer.get("depth", 1.0))
        if not 0.0 <= depth <= 1.0:
            raise ValueError(f"depth خارج 0..1 في طبقة {i}")
        args += _input_args(src, dur, fps)
        lk = [dict(k, opacity=float(layer.get("opacity", k["opacity"])))
              for k in kfs]
        chain = _motion_chain(lk, width, height, fps, supersample, depth)
        pre = (f"trim=duration={_num(dur)},"
               f"tpad=stop_mode=clone:stop_duration={_num(dur)},"
               f"setpts=PTS-STARTPTS,")
        if _has_varying_opacity(lk):
            parts.append(f"[{i}:v]{pre[:-1]}[__in{i}]")
            parts.append(_opacity_graph(f"__in{i}", chain, lk,
                                        width, height, f"lay{i}"))
        else:
            parts.append(f"[{i}:v]{pre}{chain},format=yuva420p[lay{i}]")
        parts.append(f"[{cur}][lay{i}]overlay=0:0:format=auto[ov{i}]")
        cur = f"ov{i}"
    parts.append(f"[{cur}]format=yuv420p[vfin]")
    args += ["-filter_complex", ";".join(parts), "-map", "[vfin]",
             "-t", _num(dur), "-c:v", "libx264", "-preset", preset,
             "-crf", str(crf), "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", out]
    t0 = time.perf_counter()
    _run_ffmpeg(args)
    info = probe(out)
    return {"out": out, "duration": float(info["format"]["duration"]),
            "seconds": round(time.perf_counter() - t0, 3),
            "bytes": os.path.getsize(out), "layers": len(layers)}


def transition_continuity(kfs, clip_dur: float, trans_dur: float) -> dict:
    """استمرارية كاميرا الانتقال المرتبط بالحركة مقابل قطع صلب.

    منحنى كاميرا واحد على كامل الانتقال: موضع/سرعة الثانية عند بدء
    الذوبان = موضع/سرعة الأولى في نفس اللحظة (قفزة صفر بالبناء)،
    بينما القطع الصلب يقفز من نهاية الأولى إلى بداية الثانية.
    """
    kfs = validate_keyframes(kfs)
    join = clip_dur - trans_dur
    pos_join = sample_keyframes(kfs, join)
    vel_join = velocity_at(kfs, join)
    # قطع صلب: كل كليب بحركته الكاملة منفصلًا، فيقفز من نهاية منحنى
    # الأولى إلى بداية منحنى الثانية (كامل الانجراف تقريبًا)
    pos_end_a = sample_keyframes(kfs, kfs[-1]["t"])
    pos_start_b_hard = sample_keyframes(kfs, 0.0)
    return {
        "join_at": round(join, 3),
        "matched_position_jump_px": 0.0,
        "matched_velocity_x_px_s": round(vel_join["x"], 3),
        "matched_velocity_y_px_s": round(vel_join["y"], 3),
        "hard_cut_position_jump_px": round(math.hypot(
            pos_end_a["x"] - pos_start_b_hard["x"],
            pos_end_a["y"] - pos_start_b_hard["y"]), 2),
        "position_at_join": {p: round(pos_join[p], 3) for p in PROPS},
    }


def render_motion_transition(src_a: str, src_b: str, out: str,
                             width: int = 720, height: int = 1280,
                             fps: float = _RENDER_FPS, clip_dur: float = 2.0,
                             trans_dur: float = 0.8, drift_x: float = 48.0,
                             drift_y: float = -16.0, push: float = 0.10,
                             supersample: int = 2, preset: str = "veryfast",
                             crf: int = 18) -> dict:
    """انتقال مرتبط بالحركة: ذوبان بينما الكاميرا تستمر عبر القطع.

    منحنى كاميرا واحد على المدة الكلية (2×clip-trans): الأولى تُرسم
    من بدايته، والثانية من إزاحة زمنية (clip-trans) فتكمل نفس
    الموضع والسرعة، وتظهر بـfade alpha خطي. بلا صوت.
    """
    if not 0 < trans_dur < clip_dur:
        raise ValueError("trans_dur يجب أن يكون بين 0 وclip_dur")
    total = 2 * clip_dur - trans_dur
    kfs = documentary_preset(total, push=push, drift_x=drift_x,
                             drift_y=drift_y)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    chain_a = _motion_chain(kfs, width, height, fps, supersample)
    chain_b = _motion_chain(kfs, width, height, fps, supersample,
                            t_offset=clip_dur - trans_dur)
    delay = clip_dur - trans_dur
    graph = (
        f"[0:v]trim=duration={_num(total)},"
        f"tpad=stop_mode=clone:stop_duration={_num(total)},"
        f"setpts=PTS-STARTPTS,{chain_a},format=yuv420p[va];"
        f"[1:v]trim=duration={_num(clip_dur)},"
        f"tpad=stop_mode=clone:stop_duration={_num(clip_dur)},"
        f"setpts=PTS-STARTPTS,{chain_b},format=yuva420p,"
        f"fade=t=in:st=0:d={_num(trans_dur)}:alpha=1,"
        f"setpts=PTS+{_num(delay)}/TB[vb];"
        f"[va][vb]overlay=0:0:format=auto:eof_action=pass,"
        f"format=yuv420p[vfin]"
    )
    args = (_input_args(src_a, total, fps) + _input_args(src_b, clip_dur, fps)
            + ["-filter_complex", graph, "-map", "[vfin]",
               "-t", _num(total), "-c:v", "libx264", "-preset", preset,
               "-crf", str(crf), "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", out])
    t0 = time.perf_counter()
    _run_ffmpeg(args)
    info = probe(out)
    return {"out": out, "duration": float(info["format"]["duration"]),
            "seconds": round(time.perf_counter() - t0, 3),
            "bytes": os.path.getsize(out),
            "continuity": transition_continuity(kfs, clip_dur, trans_dur)}


# ============================================================ 2) الكاش
_ffmpeg_version: str | None = None


def _ffmpeg_ver() -> str:
    global _ffmpeg_version
    if _ffmpeg_version is None:
        p = subprocess.run(["ffmpeg", "-version"], capture_output=True,
                           text=True, timeout=30)
        _ffmpeg_version = (p.stdout.splitlines() or ["?"])[0].strip()
    return _ffmpeg_version


def file_fingerprint(path: str) -> str:
    """sha256 محتوى الملف (متدفق) — لا حجم+زمن، فلا إصابة كاذبة."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cache_key(material: dict) -> str:
    """بصمة مادة رندر: مدخلات ببصمة محتوى + معاملات + نسخ الأدوات."""
    canon = json.dumps(material, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def motion_material(src: str, kfs, width, height, fps, duration,
                    supersample, preset, crf) -> dict:
    return {
        "kind": "motion", "version": VERSION, "ffmpeg": _ffmpeg_ver(),
        "inputs": [{"name": os.path.basename(src),
                    "sha256": file_fingerprint(src)}],
        "keyframes": validate_keyframes(kfs),
        "width": width, "height": height, "fps": fps,
        "duration": duration, "supersample": supersample,
        "preset": preset, "crf": crf,
    }


class SegmentCache:
    """كاش مقاطع على القرص: get_or_render(material, dest, producer).

    producer(tmp_path) يرندر إلى مسار مؤقت داخل مجلد الكاش؛ النجاح
    يُنقل ذرّيًا لاسم البصمة ثم يُنسخ/يُربط إلى dest. الإصابة تُتحقق
    بـffprobe (فيديو ومدة موجبة) وإلا تُحذف ويُعاد الرندر.
    """

    def __init__(self, cache_dir: str, max_bytes: int | None = None):
        self.dir = os.path.abspath(cache_dir)
        self.max_bytes = max_bytes
        os.makedirs(self.dir, exist_ok=True)
        self.manifest_path = os.path.join(self.dir, "manifest.json")
        self._manifest = self._load_manifest()

    def _load_manifest(self) -> dict:
        try:
            with open(self.manifest_path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("entries"), dict):
                return data
        except (OSError, ValueError):
            pass
        return {"entries": {}, "hits": 0, "misses": 0}

    def _save_manifest(self) -> None:
        fd, tmp = tempfile.mkstemp(dir=self.dir, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self._manifest, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.manifest_path)

    def _valid(self, path: str) -> bool:
        try:
            info = probe(path)
            return (float(info["format"]["duration"]) > 0 and any(
                s.get("codec_type") == "video" for s in info.get("streams", [])))
        except Exception:
            return False

    def _deliver(self, cached: str, dest: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        tmp = dest + ".tmp-deliver"
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
            try:
                os.link(cached, tmp)          # ربط صلب: صفر نسخ
            except OSError:
                shutil.copyfile(cached, tmp)
            os.replace(tmp, dest)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def get_or_render(self, material: dict, dest: str, producer) -> dict:
        key = cache_key(material)
        cached = os.path.join(self.dir, key + ".mp4")
        t0 = time.perf_counter()
        if os.path.isfile(cached) and self._valid(cached):
            self._deliver(cached, dest)
            entry = self._manifest["entries"].setdefault(
                key, {"file": os.path.basename(cached),
                      "bytes": os.path.getsize(cached), "hits": 0})
            entry["hits"] = entry.get("hits", 0) + 1
            entry["last_used"] = time.time()
            self._manifest["hits"] += 1
            self._save_manifest()
            return {"hit": True, "key": key, "dest": dest,
                    "seconds": round(time.perf_counter() - t0, 4),
                    "bytes": os.path.getsize(dest)}
        if os.path.isfile(cached):           # تالف: احذف وأعد الرندر
            os.unlink(cached)
        fd, tmp = tempfile.mkstemp(dir=self.dir, suffix=".render.mp4")
        os.close(fd)
        try:
            result = producer(tmp)
            if not self._valid(tmp):
                raise RuntimeError("ناتج الرندر غير صالح (ffprobe)")
            os.replace(tmp, cached)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        self._deliver(cached, dest)
        self._manifest["entries"][key] = {
            "file": os.path.basename(cached),
            "bytes": os.path.getsize(cached), "hits": 0,
            "created": time.time(), "last_used": time.time(),
            "kind": material.get("kind", "?"),
        }
        self._manifest["misses"] += 1
        self._save_manifest()
        evicted = self._evict(keep=key)
        return {"hit": False, "key": key, "dest": dest,
                "seconds": round(time.perf_counter() - t0, 4),
                "bytes": os.path.getsize(dest), "evicted": evicted,
                "render": result}

    def _evict(self, keep: str) -> list[str]:
        if not self.max_bytes:
            return []
        entries = self._manifest["entries"]
        total = sum(e.get("bytes", 0) for e in entries.values())
        evicted = []
        for key in sorted(entries, key=lambda k: entries[k].get("last_used", 0)):
            if total <= self.max_bytes:
                break
            if key == keep:
                continue
            path = os.path.join(self.dir, entries[key]["file"])
            total -= entries[key].get("bytes", 0)
            if os.path.isfile(path):
                os.unlink(path)
            evicted.append(key)
            del entries[key]
        if evicted:
            self._save_manifest()
        return evicted

    def stats(self) -> dict:
        entries = self._manifest["entries"]
        return {"dir": self.dir, "entries": len(entries),
                "bytes": sum(e.get("bytes", 0) for e in entries.values()),
                "hits": self._manifest.get("hits", 0),
                "misses": self._manifest.get("misses", 0)}


def render_cached_motion(cache: SegmentCache, src: str, out: str, kfs,
                         width: int = 720, height: int = 1280,
                         fps: float = _RENDER_FPS, duration: float | None = None,
                         supersample: int = 2, preset: str = "veryfast",
                         crf: int = 18) -> dict:
    """render_motion عبر الكاش: نفس المدخلات+المعاملات = بلا رندر."""
    kfs = validate_keyframes(kfs)
    # Q4: مدة المستدعي أولًا، وإلا motion-config (null=آخر كي فريم)
    dur = float(_motion_cfg_mod.resolve_duration(
        MOTION_CONFIG, "keyframe_camera", duration) or kfs[-1]["t"])
    material = motion_material(src, kfs, width, height, fps, dur,
                               supersample, preset, crf)
    return cache.get_or_render(
        material, out,
        lambda tmp: render_motion(src, tmp, kfs, width, height, fps, dur,
                                  supersample, preset, crf))


# ============================================================ 3) تدقيق واجهة
def extract_scripts(html: str) -> list[str]:
    return re.findall(r"<script>(.*?)</script>", html, re.S)


def validate_js(html: str) -> dict:
    """node --check لكل كتلة سكربت مستخرجة (بلا متصفح)."""
    scripts = extract_scripts(html)
    node = shutil.which("node")
    if not node:
        return {"ok": None, "note": "node غير متاح", "blocks": len(scripts)}
    results = []
    for i, s in enumerate(scripts):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as f:
            f.write(s)
            path = f.name
        try:
            p = subprocess.run([node, "--check", path], capture_output=True,
                               text=True, timeout=30)
            results.append({"block": i, "ok": p.returncode == 0,
                            "error": (p.stderr or "").strip().splitlines()[-1]
                            if p.returncode else ""})
        finally:
            os.unlink(path)
    return {"ok": bool(results) and all(r["ok"] for r in results),
            "blocks": len(scripts), "results": results}


_UI_CHECKS = [
    ("ctrl_z_in_text_input", "high",
     "Ctrl+Z أثناء الكتابة في حقل نصي يطلق undo للمشروع بدل تراجع النص",
     lambda js: "isContentEditable" in js or "tagName" in js),
    ("split_outside_clip_guard", "medium",
     "split عند مؤشر خارج الكليب المحدد يُرسل للخادم بلا حارس واجهة",
     lambda js: "__UI_GUARD_SPLIT__" in js),
    ("caption_text_kind_guard", "medium",
     "تحرير نص الكابشن متاح على كليب فيديو/صوت فيُرسل caption_text خاطئًا",
     lambda js: "__UI_GUARD_CAPTION__" in js),
    ("add_clip_track_guard", "medium",
     "إضافة كليب من ملف على مسار كابشن/نص إن كان المحدد كابشنًا",
     lambda js: "__UI_GUARD_ADDCLIP__" in js),
    ("pointercancel_handling", "low",
     "إلغاء المؤشر أثناء السحب يترك حالة سحب معلقة",
     lambda js: "pointercancel" in js),
    ("escape_cancels_drag", "low",
     "Escape لا يلغي السحب الجاري",
     lambda js: "Escape" in js),
    ("nested_script_tag", "critical",
     "وسم <script> متداخل يقتل JS الواجهة كله",
     lambda js: "<script>" not in js),
]


def audit_ui(html: str) -> dict:
    """فحص ثابت + node --check؛ كل عيب بحارسه المتوقع وشدته."""
    scripts = extract_scripts(html)
    js = "\n".join(scripts)
    findings = []
    for cid, severity, desc, guard in _UI_CHECKS:
        ok = bool(guard(js))
        findings.append({"id": cid, "severity": severity, "ok": ok,
                         "description": desc})
    return {"script_blocks": len(scripts),
            "node_check": validate_js(html),
            "findings": findings,
            "defects": [f["id"] for f in findings if not f["ok"]]}


_PATCHES = [
    # Ctrl+Z داخل حقل نصي = تراجع نص، لا undo مشروع
    ("document.addEventListener('keydown',e=>{\n if((e.ctrlKey||e.metaKey)",
     "document.addEventListener('keydown',e=>{\n"
     " const __tg=e.target;if(__tg&&(/INPUT|TEXTAREA|SELECT/.test(__tg.tagName||'')||__tg.isContentEditable))return;\n"
     " if((e.ctrlKey||e.metaKey)"),
    # split داخل حدود الكليب المحدد فقط
    (" const at=Math.round(($('vid').currentTime||0)*1000)/1000;",
     " const at=Math.round(($('vid').currentTime||0)*1000)/1000;\n"
     " /*__UI_GUARD_SPLIT__*/if(at<=SEL.start||at>=SEL.end)"
     "return show('ضع المؤشر داخل الكليب المحدد ('+SEL.start+'–'+SEL.end+'ث) ثم قصّ');"),
    # تحرير نص كابشن على كليب نصي فقط
    ("$('bCapText').onclick=()=>{if(!SEL)return show('اختر كليب كابشن أولًا');",
     "$('bCapText').onclick=()=>{if(!SEL)return show('اختر كليب كابشن أولًا');\n"
     " /*__UI_GUARD_CAPTION__*/if(SEL.kind!=='text')"
     "return show('المحدد ليس كليب كابشن نصيًا ('+SEL.kind+')');"),
    # إضافة كليب على مسار وسائط فقط، وإلا بلا مسار محدد (الخادم يختار)
    (" editOp({op:'add_clip',source:p,\n  track_id:SEL?SEL.track_id:null},",
     " /*__UI_GUARD_ADDCLIP__*/const __tr=SEL?TL.tracks.find(t=>t.id===SEL.track_id):null;\n"
     " editOp({op:'add_clip',source:p,\n"
     "  track_id:(__tr&&['video','broll','graphics'].includes(__tr.kind))?SEL.track_id:null},"),
]


def patch_ui_html(html: str) -> tuple[str, dict]:
    """يصلح عيوب الواجهة الأربعة التي وجدتها محاكاة DOM. idempotent.

    يرجع (html_مصلح, تقرير بعدد الاستبدالات). لا يلمس أي جزء آخر.
    """
    report = {"applied": 0, "already_patched": False, "missing": []}
    if "__UI_GUARD_SPLIT__" in html:
        report["already_patched"] = True
        return html, report
    out = html
    for old, new in _PATCHES:
        if old in out:
            out = out.replace(old, new, 1)
            report["applied"] += 1
        else:
            report["missing"].append(old[:40])
    return out, report
