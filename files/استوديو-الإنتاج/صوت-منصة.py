#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صوت المنصة — بنود القسم (أ) من حزمة مهارات المونتاج:

1) loudnorm بتمريرتين: قياس (measure_loudnorm) ثم تطبيق measured_*
   وبعده aresample=48000 (المرشح يرفع المعدل داخليًا إلى 192kHz).
2) amix بـ normalize=0 دائمًا، المستويات تُضبط يدويًا قبل المزج،
   وبعده limiter (الافتراضي يخفض المداخل تلقائيًا ~6dB مع صامت).
3) أهداف العلو إعداد حسب المنصة: يوتيوب/ريلز/شورتس/تيك-توك
   -14 LUFS / -1 dBTP، والافتراضي يبقى -16 / -1.5 بلا فرض -14.
"""
import json
import math
import re
import subprocess
import sys

# {منصة: (I LUFS, TP dBTP, LRA)}
PLATFORM_TARGETS = {
    "default": (-16.0, -1.5, 11.0),
    "افتراضي": (-16.0, -1.5, 11.0),
    "youtube": (-14.0, -1.0, 11.0),
    "يوتيوب": (-14.0, -1.0, 11.0),
    "reels": (-14.0, -1.0, 11.0),
    "ريلز": (-14.0, -1.0, 11.0),
    "shorts": (-14.0, -1.0, 11.0),
    "شورتس": (-14.0, -1.0, 11.0),
    "tiktok": (-14.0, -1.0, 11.0),
    "تيك-توك": (-14.0, -1.0, 11.0),
}


def loudness_target(platform=None):
    """(I, TP, LRA) للمنصة؛ None = الافتراضي -16/-1.5.
    منصة مجهولة تُرفض صراحة بدل تخمين هدف."""
    key = "default" if platform is None else str(platform).strip().lower()
    if key not in PLATFORM_TARGETS:
        raise ValueError(
            f"منصة علو مجهولة: {platform!r} — المعروف: "
            + "، ".join(sorted(PLATFORM_TARGETS)))
    return PLATFORM_TARGETS[key]


def parse_loudnorm_json(stderr):
    """يستخرج كتلة JSON من مخرجات loudnorm=print_format=json."""
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr or "", re.S)
    if not m:
        raise RuntimeError("تعذر قراءة قياس loudnorm من مخرجات ffmpeg")
    return json.loads(m.group(0))


def measure_loudnorm(input_args, platform=None, pre_filter=None, runner=None):
    """التمريرة الأولى: يقيس الصوت كما سيصل loudnorm فعلًا.
    input_args: وسائط إدخال ffmpeg قبل -af (مثل ['-i', path] أو
    ['-ss', '2', '-i', path]). pre_filter: سلسلة تسبق loudnorm في
    التطبيق (تنظيف/مكساج) فتدخل القياس نفسه. يعيد قاموس measured_*."""
    i, tp, lra = loudness_target(platform)
    chain = (pre_filter + "," if pre_filter else "") + \
        f"loudnorm=I={i:g}:TP={tp:g}:LRA={lra:g}:print_format=json"
    cmd = ["ffmpeg", "-v", "info", *input_args, "-af", chain, "-f", "null", "-"]
    r = (runner or subprocess.run)(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"فشل قياس loudnorm: {(r.stderr or '')[-800:]}")
    return parse_loudnorm_json(r.stderr)


def loudnorm_filter(platform=None, measured=None):
    """التمريرة الثانية: سلسلة loudnorm بـ measured_* ثم aresample=48000.
    بلا قياس تُرفض — التمريرة الواحدة هي العيب الذي نصلحه."""
    if not measured:
        raise ValueError("loudnorm بلا قياس measured_* مرفوض: قِس أولًا "
                         "بـ measure_loudnorm")
    if is_silent_measured(measured):
        raise ValueError("صوت صامت تمامًا (قياس -inf): تخطَّ loudnorm "
                         "عبر loudnorm_chain بدل تمرير measured_I=-inf")
    i, tp, lra = loudness_target(platform)
    return (
        f"loudnorm=I={i:g}:TP={tp:g}:LRA={lra:g}"
        f":measured_I={measured['input_i']}"
        f":measured_TP={measured['input_tp']}"
        f":measured_LRA={measured['input_lra']}"
        f":measured_thresh={measured['input_thresh']}"
        f":offset={measured['target_offset']}:linear=true"
        ",aresample=48000")


def is_silent_measured(measured):
    """صوت صامت تمامًا: قياس input_i ‏-inf (أو دون حد measured_I
    الأدنى -99 فيرفضه ffmpeg بـ Numerical result out of range)."""
    try:
        v = float((measured or {}).get("input_i"))
    except (TypeError, ValueError):
        return True
    return not math.isfinite(v) or v < -99.0


def loudnorm_chain(input_args, platform=None, pre_filter=None, runner=None):
    """قياس ثم سلسلة تطبيق، أو None إن كان الصوت صامتًا تمامًا:
    يُتخطّى loudnorm ويُبلَّغ المستخدم صراحة بدل تمرير measured_I=-inf
    فيفشل ffmpeg. المستدعي عند None يصدّر بلا loudnorm (مع بقية
    فلاتره إن وجدت). غياب مسار الصوت أصلًا مسؤولية المستدعي قبل
    القياس (لا قياس يُقرأ منه)."""
    measured = measure_loudnorm(input_args, platform=platform,
                                pre_filter=pre_filter, runner=runner)
    if is_silent_measured(measured):
        print("تنبيه: الصوت صامت تمامًا (قياس loudnorm ‏-inf) — "
              "تُخطّي loudnorm ويُصدَّر الصوت كما هو", file=sys.stderr)
        return None
    return loudnorm_filter(platform, measured)


def amix_filter(inputs, duration="first", weights=None, limiter=0.89):
    """amix بـ normalize=0 (المستويات يدوية قبل المزج) ثم limiter."""
    f = f"amix=inputs={int(inputs)}:duration={duration}:normalize=0"
    if weights:
        f += f":weights={weights}"
    if limiter:
        f += f",alimiter=limit={limiter}:level=false"
    return f
