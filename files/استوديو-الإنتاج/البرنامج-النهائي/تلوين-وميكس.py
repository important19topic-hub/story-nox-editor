#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تلوين وميكس — وحدة مستقلة لبرنامج مونتاج Story Nox
====================================================
تلوين: منحنيات Curves (نقاط تحكم ← LUT أحادي 256 + فلتر ffmpeg curves
       + تصدير .cube ثلاثي)، HSL ثانوي بنطاق لون (huesaturation)،
       تحميل/فحص/تطبيق LUT ‏.cube (lut3d)، سكوبس رقمية (histogram +
       waveform ملخّصان JSON من فريم مفكوك فعليًا).
ميكس:  EQ بارامتري متعدد النطاقات (peaking/shelf/highpass/lowpass)،
       Compressor، De-esser، بوابة صوت (agate)، قياس LUFS/ذروة حقيقية
       قبل/بعد (loudnorm تحليلي + volumedetect)، تطبيع اختياري بمرورين،
       وبوابة جودة ترفض/تحذّر من القصّ والانحراف.
كلها فلاتر ffmpeg محلية، بلا ثري دي، بلا نشر، بلا مدفوع. مكتبة قياسية فقط.

الاستخدام كمكتبة (نفس نمط برنامج.py: تحميل بالمسار عبر importlib):
    mod = _load("color_mix", os.path.join(HERE, "تلوين-وميكس.py"))
    mod.apply_curves("in.mp4", "out.mp4", {"master": [[0,0],[0.5,0.62],[1,1]]})
    # عقد تصدير opt-in (مرآة عجلات-تلوين-تصدير.py): غائب/هوية
    # بلا ملفات، قديم عالمي حرفيًا بتحذير، أو clips[] لكل كليب:
    plan = mod.color_curves_plan(spec)   # None|{y/r/g/b|master/...}
                                         # |{"clips":[{clip,start,
                                         #   end,state},…]}|JSON نص
    rep = mod.apply_color_curves_file(path, spec)  # في مكانه ذريًا
    rep = mod.apply_color_curves(src, dst, spec)   # لملف آخر ذريًا
    mod.apply_hsl_secondary("in.mp4", "out.mp4", "reds", saturation=-0.4)
    mod.apply_lut("in.mp4", "out.mp4", "look.cube")
    mod.scopes("in.mp4", at=1.0)
    mod.mix_audio("in.wav", "out.wav", eq=[{"freq":3000,"q":1,"gain":3}],
                  compressor={"threshold_db":-18,"ratio":3},
                  deesser={"intensity":0.4}, target_lufs=-14)

CLI:
    python3 تلوين-وميكس.py --self-test
    python3 تلوين-وميكس.py منحنيات in.mp4 out.mp4 --points "0,0 0.5,0.62 1,1" [--channel master]
    python3 تلوين-وميكس.py hsl in.mp4 out.mp4 --range reds --saturation -0.4 [--hue 10]
    python3 تلوين-وميكس.py lut in.mp4 out.mp4 look.cube
    python3 تلوين-وميكس.py سكوبس in.mp4 [--at 1.0]
    python3 تلوين-وميكس.py ميكس in.wav out.wav --config mix.json
    python3 تلوين-وميكس.py قياس in.wav
رمز الخروج: 0 نجاح، 1 فشل بوابة/اختبار، 2 خطأ إدخال.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"


class Reject(ValueError):
    """إعداد ضار/غير صالح — يُرفض قبل أي رندر."""


def _run(cmd, timeout=600):
    p = subprocess.run(cmd, capture_output=True, timeout=timeout)
    if p.returncode != 0:
        tail = p.stderr.decode("utf-8", "replace")[-1500:]
        raise RuntimeError(f"ffmpeg فشل ({p.returncode}): {tail}")
    return p


def _esc_filter_path(path: str) -> str:
    """تهريب مسار داخل قيمة فلتر ffmpeg (lut3d=file=...)."""
    return (path.replace("\\", "\\\\").replace(":", "\\:")
                .replace("'", "\\'").replace("[", "\\[").replace("]", "\\]")
                .replace(",", "\\,").replace(";", "\\;"))


def _is_video(path: str) -> bool:
    return os.path.splitext(path)[1].lower() not in (
        ".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff", ".ppm")


def _apply_vf(src, dst, vf, crf=16, preset="medium"):
    """تطبيق سلسلة فلاتر فيديو على صورة أو فيديو (الصوت يُنسخ كما هو)."""
    if not os.path.isfile(src):
        raise Reject(f"ملف إدخال غير موجود: {src}")
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    if _is_video(src):
        cmd = [FFMPEG, "-y", "-v", "error", "-i", src, "-vf", vf,
               "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
               "-pix_fmt", "yuv420p", "-c:a", "copy", dst]
    else:
        cmd = [FFMPEG, "-y", "-v", "error", "-i", src, "-vf", vf,
               "-frames:v", "1", dst]
    _run(cmd)
    return dst


# ============================================================ 1) المنحنيات
CURVE_CHANNELS = ("master", "red", "green", "blue", "all")


def validate_curve_points(points, channel="master"):
    """فحص نقاط تحكم [[x,y],...] في [0,1]. يرجع (نقاط منظّفة, تحذيرات).
    يرفض: أقل من نقطتين، خارج النطاق، x غير متزايد/مكرر، قيم غير منتهية."""
    warns = []
    if channel not in CURVE_CHANNELS:
        raise Reject(f"قناة منحنى غير معروفة: {channel} (المسموح {CURVE_CHANNELS})")
    if not points or len(points) < 2:
        raise Reject("المنحنى يحتاج نقطتين على الأقل")
    pts = []
    for p in points:
        try:
            x, y = float(p[0]), float(p[1])
        except (TypeError, ValueError, IndexError):
            raise Reject(f"نقطة منحنى غير صالحة: {p!r}")
        if not (math.isfinite(x) and math.isfinite(y)):
            raise Reject(f"نقطة منحنى غير منتهية: {p!r}")
        if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
            raise Reject(f"نقطة منحنى خارج [0,1]: {p!r} — تُرفض لا تُقصّ بصمت")
        pts.append((x, y))
    for (x0, _), (x1, _) in zip(pts, pts[1:]):
        if x1 <= x0:
            raise Reject(f"x يجب أن يتزايد تمامًا (تكرار/تراجع عند {x1})")
    if pts[0][0] > 0.0:
        warns.append("لا نقطة عند x=0 — أُضيفت (0,0) ضمنيًا")
        pts.insert(0, (0.0, 0.0))
    if pts[-1][0] < 1.0:
        warns.append("لا نقطة عند x=1 — أُضيفت (1,1) ضمنيًا")
        pts.append((1.0, 1.0))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        slope = (y1 - y0) / (x1 - x0)
        if slope < 0:
            warns.append(f"ميل سالب بين {x0} و{x1} — انعكاس جزئي، غالبًا خطأ")
        elif slope > 4.0:
            warns.append(f"ميل حاد {slope:.1f} بين {x0} و{x1} — خطر banding/قصّ")
        elif slope < 0.05 and (x1 - x0) > 0.2:
            warns.append(f"منطقة مسطّحة واسعة {x0}–{x1} — فقدان تفاصيل")
    if pts[0][1] > 0.15:
        warns.append("رفع الأسود فوق 0.15 — سواد مغسول (مقصود للرعب أحيانًا)")
    if pts[-1][1] < 0.85:
        warns.append("خفض الأبيض تحت 0.85 — صورة باهتة/مطفأة")
    return pts, warns


def _pchip_slopes(pts):
    """ميول Fritsch–Carlson: استيفاء مكعّب رتيب لا يتجاوز النقاط."""
    n = len(pts)
    h = [pts[i + 1][0] - pts[i][0] for i in range(n - 1)]
    d = [(pts[i + 1][1] - pts[i][1]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    return m


def curve_lut(points, size=256):
    """نقاط تحكم ← جدول LUT أحادي (قائمة size قيمة 0..255) باستيفاء pchip
    مطابق لخيار interp=pchip في فلتر ffmpeg curves."""
    pts, _ = validate_curve_points(points)
    m = _pchip_slopes(pts)
    lut = []
    j = 0
    for i in range(size):
        x = i / (size - 1)
        while j < len(pts) - 2 and x > pts[j + 1][0]:
            j += 1
        (x0, y0), (x1, y1) = pts[j], pts[j + 1]
        h = x1 - x0
        t = (x - x0) / h
        t2, t3 = t * t, t * t * t
        y = ((2 * t3 - 3 * t2 + 1) * y0 + (t3 - 2 * t2 + t) * h * m[j]
             + (-2 * t3 + 3 * t2) * y1 + (t3 - t2) * h * m[j + 1])
        lut.append(max(0, min(255, round(y * 255))))
    return lut


def curves_filter(curves: dict):
    """{'master':pts,'red':pts,...} ← سلسلة فلتر ffmpeg + تحذيرات.
    الهوية الكاملة ترجع فلترًا فارغًا (لا رندر عبثي)."""
    parts, warns = [], []
    for ch, points in (curves or {}).items():
        pts, w = validate_curve_points(points, ch)
        warns += [f"{ch}: {x}" for x in w]
        if all(abs(x - y) < 1e-9 for x, y in pts):
            continue                      # هوية — تخطَّ القناة
        spec = " ".join(f"{x:.4f}/{y:.4f}" for x, y in pts)
        parts.append(f"{ch}='{spec}'")
    if not parts:
        return "", warns
    return "curves=" + ":".join(parts) + ":interp=pchip", warns


def apply_curves(src, dst, curves: dict, **kw):
    vf, warns = curves_filter(curves)
    if vf:
        _apply_vf(src, dst, vf, **kw)
    elif os.path.abspath(src) != os.path.abspath(dst):
        shutil.copyfile(src, dst)
    return {"filter": vf or "(هوية)", "warnings": warns, "output": dst}


def curves_to_cube(curves: dict, path, size=33, title="Story Nox curves"):
    """تصدير منحنيات القنوات إلى LUT ‏.cube ثلاثي (master يُركَّب فوق كل قناة)."""
    if size < 2 or size > 64:
        raise Reject(f"حجم LUT خارج 2..64: {size}")
    luts = {}
    for ch in ("red", "green", "blue"):
        pts = (curves or {}).get(ch) or (curves or {}).get("all")
        luts[ch] = curve_lut(pts) if pts else list(range(256))
    if (curves or {}).get("master"):
        ml = curve_lut(curves["master"])
        luts = {ch: [ml[v] for v in lut] for ch, lut in luts.items()}
    lines = [f'TITLE "{title}"', f"LUT_3D_SIZE {size}",
             "DOMAIN_MIN 0.0 0.0 0.0", "DOMAIN_MAX 1.0 1.0 1.0"]
    for b in range(size):                 # ترتيب .cube: الأحمر أسرع تغيّرًا
        for g in range(size):
            for r in range(size):
                lines.append(
                    f"{luts['red'][round(r*255/(size-1))]/255:.6f} "
                    f"{luts['green'][round(g*255/(size-1))]/255:.6f} "
                    f"{luts['blue'][round(b*255/(size-1))]/255:.6f}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


# ------------------------------------------ عقد منحنيات التصدير opt-in
# مرآة عجلات-تلوين-تصدير.py/photo-develop: الصيغة القديمة قنوات
# {y/r/g/b أو master/red/green/blue/all} على البرنامج كاملًا
# بسلوكها الحرفي (legacy=True) مع تحذير معلن، والصيغة الجديدة
# {"clips":[{"clip","start","end","state"}]} منحنيات كل كليب في
# نافذته الزمنية فقط وخارج النوافذ هوية. التنفيذ تقسيم
# [0,المدة] عند حدود النوافذ بحدود إطارات round(t*fps)
# (split+trim+setpts) وفلتر curves القائم لكل مقطع مفعّل ثم
# concat فيديو فقط والصوت copy من الأصل؛ حد غير مصطف يُقرّب
# بتحذير إن الانزياح >1ms، وend متجاوز المدة يُقص بتحذير
# مسمّى. رفض مسمّى قبل أي رندر وصفر ناتج: خلط clips مع
# قنوات الصيغة القديمة، مفاتيح/قنوات مجهولة، قناة مكررة
# بالاسمين (y+master)، نقاط فاسدة النوع/العدد/النطاق،
# start>=end/غير منتهٍ/سالب، نوافذ متداخلة (التجاور مسموح)،
# معرف مكرر، أكثر من 64 كليبًا، حالة كليب فاسدة/متداخلة
# clips باسم الكليب، start عند/بعد مدة البرنامج، نافذة أضيق
# من إطار بعد تقريب حدودها، تداخل إطاري بعد التقريب. الكل
# محايد (كل الحالات هوية/غائبة أو clips فارغة) =
# applied=False بلا ملفات. حدود صادقة: تمريرة إعادة ترميز
# مستقلة، تُحفظ أول قناة فيديو وكل قنوات الصوت والبيانات/
# الفصول، ترجمة/مرفقات لا تُنقل، الناتج yuv420p ‏8-بت،
# مقاطع الهوية تُعاد ترميزها ضمن التمريرة بلا تغيير لون من
# السلسلة، حدود النوافذ قطع صلب افتراضيًا وcrossfade_ms
# opt-in بجانب clips فقط (0..500؛ غائب/صفر = الغراف القائم
# حرفيًا، وفاسد/خارج النطاق أو بلا clips/مع صيغة قديمة رفض
# مسمّى بصفر ناتج) يمزج كل مقطع مفعّل مع نسخته الهوية
# بمنحنى smoothstep عند حدّيه داخل النافذة (لا يمدّها ولا
# يغيّر المدة/الإطارات؛ متجاوران يمران بالهوية عند الحد
# المشترك ما لم يُفعَّل crossfade_adjacent opt-in بجانب
# clips فقط (bool صريح، غائب/False = الخطة والغراف والتقرير
# القائمة حرفيًا بلا مفتاح جديد، وغير bool رفض مسمّى)
# فيحوّل الحد المشترك بين نافذتين متجاورتين (نهاية واحدة =
# بداية التالية ضمن 1e-6) إلى مزج smoothstep مباشر واحد
# بين منحنيي الكليبين حول الحد بلا مرور بالهوية؛ يشترط
# crossfade_ms>0 وزوجًا متجاورًا واحدًا على الأقل وإلا رفض
# مسمّى صفر ناتج، والطرفان الخارجيان والحدود غير
# المتجاورة منحدر هوية كما كانت، وسلسلة متجاورة كل حد
# على حدة، وكليب هوية داخل زوج يشارك بفرع الهوية،
# والمنحدر يُكمَّم لإطارات كاملة
# round(crossfade_ms/1000*fps) بحد أدنى إطار واحد وبحد أقصى
# نصف طول المقطع، ومقطع الإطار الواحد يبقى قطعًا صلبًا؛
# المزج alpha فوق الهوية في yuv420p بعيّنة مركز الإطار،
# وفلتر curves على إطارات النافذة فقط)، والحدود نسبية
# لبداية قناة الفيديو (إطار صفر) لا لpts الحاوية.
CURVE_ALIASES = {"y": "master", "r": "red", "g": "green",
                 "b": "blue", "master": "master", "red": "red",
                 "green": "green", "blue": "blue", "all": "all"}
MAX_CLIPS = 64
MAX_CURVE_POINTS = 256
_CURVE_PRESETS = ("ultrafast", "superfast", "veryfast", "faster",
                  "fast", "medium", "slow", "slower", "veryslow",
                  "placebo")


def _curves_reject(msg: str):
    raise Reject(f"color_curves مرفوضة: {msg}")


def _parse_curves_json(spec) -> dict:
    """نص JSON مع كشف مفاتيح مكررة في أي مستوى ورفض NaN/Infinity."""
    def no_dup(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                _curves_reject(f"مفتاح مكرر في JSON: {k!r}")
            obj[k] = v
        return obj

    def no_const(name):
        _curves_reject(f"ثابت غير منتهٍ في JSON: {name}")

    try:
        text = spec.decode("utf-8") if isinstance(spec, bytes) else spec
        parsed = json.loads(text, object_pairs_hook=no_dup,
                            parse_constant=no_const)
    except Reject:
        raise
    except (ValueError, UnicodeDecodeError) as e:
        _curves_reject(f"نص JSON غير صالح: {e}")
    if not isinstance(parsed, dict):
        _curves_reject("JSON ليس كائن قنوات منحنيات/clips")
    return parsed


def _strict_curve_points(points, channel: str) -> list:
    """نقاط قناة صارمة النوع لعقد التصدير: قائمة 2..256 زوجًا
    [x,y] عدديين منتهيين (bool/نص/زوج ناقص أو زائد رفض مسمّى
    بدل تحويل float الصامت في validate_curve_points القائمة،
    التي تبقى حرفيًا ل apply_curves/curve_lut). النطاق/التزايد
    يفحصهما curves_filter القائم بعدها."""
    if not isinstance(points, (list, tuple)):
        _curves_reject(f"نقاط قناة {channel} ليست قائمة: {points!r}")
    if not 2 <= len(points) <= MAX_CURVE_POINTS:
        _curves_reject(
            f"نقاط قناة {channel} عددها {len(points)} خارج "
            f"[2,{MAX_CURVE_POINTS}]")
    out = []
    for p in points:
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            _curves_reject(
                f"نقطة منحنى {channel} ليست زوج [x,y]: {p!r}")
        xy = []
        for v in p:
            if isinstance(v, bool) \
                    or not isinstance(v, (int, float)):
                _curves_reject(
                    f"إحداثي منحنى {channel} ليس عددًا: {v!r}")
            if not math.isfinite(v):
                _curves_reject(
                    f"إحداثي منحنى {channel} غير منتهٍ: {v!r}")
            xy.append(float(v))
        out.append(xy)
    return out


def _legacy_curves_plan(spec, warn_global=True) -> dict:
    """خطة الصيغة القديمة حرفيًا: قنوات واحدة على البرنامج
    كاملًا (عقد _color_curves_plan القائم في برنامج.py).
    None/هوية ← applied=False؛ فاسد ← Reject مسمّى.
    warn_global يضيف تحذير «على البرنامج كاملًا» المعلن
    (يُطفأ لحالة كليب داخل نافذته في صيغة clips[])."""
    if spec is None:
        return {"applied": False, "identity": True, "legacy": False,
                "clips": [], "summary": {"windows": [], "clips": 0,
                                         "applied_clips": 0},
                "channels": [], "curves": {}, "filter": "",
                "warnings": [], "spec_format": "none",
                "standalone_reencode": False}
    fmt = "channels"
    if isinstance(spec, (str, bytes)):
        spec, fmt = _parse_curves_json(spec), "json"
    if not isinstance(spec, dict) or not spec:
        _curves_reject("ليست قاموس قنوات غير فارغ "
                       "(الهوية الصريحة هي None أو منحنيات هوية)")
    curves = {}
    for ch, pts in spec.items():
        if ch not in CURVE_ALIASES:
            _curves_reject(f"قناة غير معروفة {ch!r} (المسموح "
                           "y/r/g/b أو master/red/green/blue/all)")
        if CURVE_ALIASES[ch] in curves:
            _curves_reject(f"قناة مكررة {CURVE_ALIASES[ch]}")
        curves[CURVE_ALIASES[ch]] = _strict_curve_points(
            pts, CURVE_ALIASES[ch])
    try:
        vf, warns = curves_filter(curves)
    except Reject as e:
        _curves_reject(f"قبل الرندر: {e}")
    warnings = list(warns)
    if vf and warn_global:
        warnings.append(
            "منحنيات واحدة تُطبق على البرنامج كاملًا — "
            "الصيغة الجديدة clips[] لكل كليب في نافذته")
    return {"applied": bool(vf), "identity": not vf,
            "legacy": True, "clips": [],
            "summary": {"windows": [], "clips": 0,
                        "applied_clips": 0},
            "channels": sorted(curves), "curves": curves,
            "filter": vf, "warnings": warnings,
            "spec_format": fmt, "standalone_reencode": bool(vf)}


def _curves_window_num(v, name: str) -> float:
    """حد نافذة: رقم منتهٍ في [0,86400] (مرآة Photo/Fairlight)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _curves_reject(f"{name} ليست رقمًا: {v!r}")
    v = float(v)
    if not math.isfinite(v):
        _curves_reject(f"{name} غير منتهية: {v!r}")
    if v < 0 or v > 86400:
        _curves_reject(f"{name}={v} خارج [0,86400]")
    return v


def _clips_curves_plan(spec: dict) -> dict:
    """صيغة clips[]: منحنيات كل كليب في نافذته فقط.

    رفض مسمّى قبل أي رندر: خلط مع قنوات قديمة/مجهول/مكرر/>64/
    start>=end/غير منتهٍ/سالب/متداخل (التجاور مسموح)/حالة
    كليب فاسدة أو clips متداخلة باسم الكليب. الكل محايد ←
    applied=False. مفاتيح الخطة العليا applied/identity/
    warnings كما القديمة، وsummary بالنوافذ المعلنة (الفعلية
    إطاريًا في تقرير التطبيق بعد قياس المدة/fps). لا
    curves/channels/filter عالميين (None/[]/""): منحنيات كل
    كليب وقنواته وفلتره في clips[] نفسها.
    crossfade_adjacent opt-in بجانب clips فقط (bool صريح،
    غائب/False = الخطة القائمة حرفيًا بلا مفتاح جديد) يمزج
    الحد المشترك بين متجاورين مباشرة بين منحنييهما بلا
    هوية؛ يشترط crossfade_ms>0 وزوجًا متجاورًا واحدًا على
    الأقل وإلا رفض مسمّى صفر ناتج."""
    mixed = set(spec) & set(CURVE_ALIASES)
    if mixed:
        _curves_reject(f"خلط clips مع مفاتيح الصيغة القديمة "
                       f"{sorted(mixed)} مرفوض — صيغة واحدة فقط")
    extra = set(spec) - {"clips", "crossfade_ms",
                         "crossfade_adjacent"}
    if extra:
        _curves_reject(f"مفاتيح مجهولة بجانب clips: {sorted(extra)}")
    xf_ms = spec.get("crossfade_ms", 0)
    if isinstance(xf_ms, bool) \
            or not isinstance(xf_ms, (int, float)):
        _curves_reject(f"crossfade_ms ليست رقمًا: {xf_ms!r}")
    xf_ms = float(xf_ms)
    if not math.isfinite(xf_ms) or xf_ms < 0 or xf_ms > 500:
        _curves_reject(f"crossfade_ms={xf_ms} خارج [0,500] مرفوضة")
    xf_adj = spec.get("crossfade_adjacent", False)
    if not isinstance(xf_adj, bool):
        _curves_reject(f"crossfade_adjacent ليست bool: "
                       f"{xf_adj!r} مرفوضة — True/False صريحان فقط")
    if xf_adj and xf_ms <= 0:
        _curves_reject("crossfade_adjacent=True بلا "
                       "crossfade_ms>0 مرفوضة — طول المنحدر من "
                       "crossfade_ms ولا طول افتراضي مفروض")
    clips_in = spec["clips"]
    if not isinstance(clips_in, list):
        _curves_reject(f"clips ليست قائمة: {clips_in!r}")
    if len(clips_in) > MAX_CLIPS:
        _curves_reject(f"{len(clips_in)} كليبًا فوق حد "
                       f"{MAX_CLIPS} مرفوض")
    entries, seen, warnings = [], set(), []
    for i, c in enumerate(clips_in):
        if not isinstance(c, dict):
            _curves_reject(f"clips[{i}] ليس كائنًا: {c!r}")
        cid = c.get("clip")
        extra = set(c) - {"clip", "start", "end", "state"}
        if extra:
            _curves_reject(
                f"{cid or i}: مفاتيح كليب مجهولة {sorted(extra)}")
        if not isinstance(cid, str) or not cid.strip():
            _curves_reject(
                f"clips[{i}].clip معرف غائب/غير نصي: {cid!r}")
        if cid in seen:
            _curves_reject(f"{cid}: معرف كليب مكرر مرفوض")
        seen.add(cid)
        if "start" not in c or "end" not in c:
            _curves_reject(f"{cid}: نافذة start/end غائبة")
        start = _curves_window_num(c["start"], f"{cid}.start")
        end = _curves_window_num(c["end"], f"{cid}.end")
        if start >= end:
            _curves_reject(f"{cid}: نافذة فارغة start={start} "
                           f">= end={end} مرفوضة")
        raw_state = c.get("state")
        if isinstance(raw_state, dict) and "clips" in raw_state:
            _curves_reject(f"{cid}: حالة كليب بصيغة clips متداخلة "
                           "مرفوضة — state قنوات منحنيات قديمة فقط")
        try:
            sub = _legacy_curves_plan(raw_state, warn_global=False)
        except Reject as e:
            _curves_reject(f"{cid}: " + str(e).removeprefix(
                "color_curves مرفوضة: "))
        entry_warnings = [f"{cid}: {w}" for w in sub["warnings"]]
        entries.append({
            "clip": cid, "start": start, "end": end,
            "curves": sub["curves"], "channels": sub["channels"],
            "state_format": sub["spec_format"],
            "applied": sub["applied"], "identity": sub["identity"],
            "filter": sub["filter"], "warnings": entry_warnings})
        warnings += entry_warnings
    entries.sort(key=lambda e: e["start"])
    for a, b in zip(entries, entries[1:]):
        if b["start"] < a["end"] - 1e-6:
            _curves_reject(f"نوافذ متداخلة {a['clip']} "
                           f"[{a['start']},{a['end']}] و{b['clip']} "
                           f"[{b['start']},{b['end']}] مرفوضة "
                           "(التجاور مسموح)")
    adj_pairs = [[a["clip"], b["clip"]]
                 for a, b in zip(entries, entries[1:])
                 if abs(b["start"] - a["end"]) <= 1e-6]
    if xf_adj and not adj_pairs:
        _curves_reject("crossfade_adjacent=True بلا زوج نوافذ "
                       "متجاور (نهاية كليب = بداية التالي) "
                       "مرفوضة — لا حد مشترك يُمزج مباشرة")
    applied = any(e["applied"] for e in entries)
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": e["start"], "end": e["end"],
                     "applied": e["applied"],
                     "channels": e["channels"]}
                    for e in entries],
        "clips": len(entries),
        "crossfade_ms": xf_ms,
        "applied_clips": sum(e["applied"] for e in entries)}
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms,
            "clips": entries, "curves": None, "channels": [],
            "filter": "", "warnings": warnings,
            "summary": summary,
            "standalone_reencode": applied}
    if xf_adj:
        # غائب/False: لا مفتاح جديد — الخطة القائمة حرفيًا
        plan["crossfade_adjacent"] = True
        plan["adjacent_pairs"] = adj_pairs
        summary["crossfade_adjacent"] = True
        summary["adjacent_pairs"] = adj_pairs
    return plan


def color_curves_plan(spec) -> dict:
    """تحقق opt-in بلا رندر ولا ملفات (عقد _color_curves_plan
    القائم في برنامج.py موسّعًا): None/هوية ← applied=False؛
    فاسد ← Reject مسمّى؛ غير ذلك خطة فيها القنوات المنظّفة
    وفلتر curves القائم. صيغة clips[] لكل كليب في نافذته، أو
    قديمة على البرنامج كاملًا بسلوكها الحرفي (legacy=True)
    وتحذير معلن؛ الخلط رفض مسمّى."""
    parsed = _parse_curves_json(spec) \
        if isinstance(spec, (str, bytes)) else spec
    if isinstance(parsed, dict) and "clips" in parsed:
        return _clips_curves_plan(parsed)
    if isinstance(parsed, dict) and ("crossfade_ms" in parsed
                                     or "crossfade_adjacent"
                                     in parsed):
        _bad = ("crossfade_ms" if "crossfade_ms" in parsed
                else "crossfade_adjacent")
        _curves_reject(f"{_bad} بلا clips مرفوضة — حدود "
                       "نوافذ صيغة clips[] فقط، والصيغة القديمة "
                       "العالمية بسلوكها الحرفي بلا crossfade")
    return _legacy_curves_plan(spec)


def _probe_curves_video(path: str) -> dict:
    p = subprocess.run(
        [FFPROBE, "-v", "error", "-show_streams", "-show_format",
         "-of", "json", path], capture_output=True, timeout=120)
    if p.returncode != 0:
        _curves_reject(
            f"إدخال غير قابل للفحص (ffprobe): {path} — "
            f"{p.stderr.decode('utf-8', 'replace')[-300:]}")
    try:
        return json.loads(p.stdout.decode("utf-8", "replace"))
    except ValueError:
        _curves_reject(f"مخرجات ffprobe غير صالحة لملف: {path}")


def _curves_fps_of(stream: dict) -> float:
    """fps من r_frame_rate ثم avg_frame_rate؛ صفر/فاسد ← Reject."""
    for key in ("r_frame_rate", "avg_frame_rate"):
        num, _, den = str(stream.get(key) or "").partition("/")
        try:
            fps = float(num) / float(den or 1)
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if math.isfinite(fps) and fps > 0:
            return fps
    _curves_reject("fps المصدر غير قابل للقياس لنوافذ clips "
                   f"(r_frame_rate={stream.get('r_frame_rate')!r})")


def _clips_curves_graph(plan: dict, fps: float,
                        duration, frames) -> tuple:
    """تقسيم [0,المدة] عند حدود النوافذ إطاريًا + غراف مقاطع.

    كل مقطع trim بحدود round(t*fps) وsetpts لصفره؛ مقطع
    الكليب المفعّل فلتر curves القائم، والفجوة/المحايد هوية
    passthrough، ثم concat فيديو فقط والصوت copy من الأصل.
    يرجع (graph, warnings, segments) ويكتب في كل entry
    effective_end وحدّيه الإطاريين. رفض مسمّى قبل الرندر:
    start عند/بعد المدة، نافذة أضيق من إطار، تداخل إطاري."""
    if duration is None or not math.isfinite(duration) \
            or duration <= 0:
        _curves_reject(f"مدة برنامج غير قابلة للقياس لنوافذ "
                       f"clips: {duration!r}")
    total = frames if frames and frames > 0 \
        else int(round(duration * fps))
    if total <= 0:
        _curves_reject("مدة/إطارات برنامج صفرية لنوافذ clips")
    warnings, entries = [], plan["clips"]
    for e in entries:
        cid = e["clip"]
        if e["start"] >= duration:
            _curves_reject(f"{cid}: start={e['start']} عند/بعد "
                           f"مدة البرنامج {round(duration, 3)} "
                           "مرفوض")
        eff_end = min(e["end"], duration)
        if e["end"] > duration + 1e-9:
            warnings.append(
                f"{cid}: end={e['end']} يتجاوز مدة البرنامج "
                f"{round(duration, 3)} قُص إلى "
                f"{round(eff_end, 3)}")
        e["effective_end"] = eff_end
        e["_f0"] = min(total, max(0, int(round(e["start"] * fps))))
        e["_f1"] = min(total, max(0, int(round(eff_end * fps))))
        if e["_f0"] >= total:
            _curves_reject(f"{cid}: start={e['start']} بعد آخر "
                           "إطار في البرنامج مرفوض")
        if e["_f1"] <= e["_f0"]:
            _curves_reject(f"{cid}: نافذة [{e['start']},"
                           f"{e['end']}] أضيق من إطار بعد تقريب "
                           f"حدودها عند fps={fps:g} مرفوضة")
        for name, t, f in (("start", e["start"], e["_f0"]),
                           ("end", eff_end, e["_f1"])):
            if name == "end" and e["end"] > duration + 1e-9:
                continue  # القص محذّر أعلاه، لا تحذير محاذاة ثانٍ
            shift_ms = abs(f / fps - t) * 1000
            if shift_ms > 1:
                warnings.append(
                    f"{cid}: حد {name}={t} غير مصطف على إطار "
                    f"(fps={fps:g}) قُرّب إلى "
                    f"{round(f / fps, 3)} بانزياح "
                    f"{round(shift_ms, 1)}ms")
    for a, b in zip(entries, entries[1:]):
        if b["_f0"] < a["_f1"]:
            _curves_reject(f"نوافذ {a['clip']} و{b['clip']} "
                           "تتداخل إطاريًا بعد تقريب الحدود "
                           "مرفوضة")
    bounds = sorted({0, total}
                    | {e["_f0"] for e in entries}
                    | {e["_f1"] for e in entries})
    segments = []
    for f0, f1 in zip(bounds, bounds[1:]):
        if f1 <= f0:
            continue
        entry = next((e for e in entries
                      if e["_f0"] <= f0 < e["_f1"]), None)
        segments.append({"f0": f0, "f1": f1, "entry": entry,
                         "rendered": bool(entry
                                          and entry["applied"])})
    xf_ms = plan.get("crossfade_ms", 0)
    adj_on = plan.get("crossfade_adjacent") is True

    def _ramp_frames(sg):
        # طول منحدر المقطع إطاريًا بلا شرط rendered: زوج
        # متجاور يرندر طرفيه قسرًا ولو هوية أحدهما
        seg_frames = sg["f1"] - sg["f0"]
        if xf_ms > 0 and seg_frames >= 2:
            return min(max(1, int(round(xf_ms / 1000 * fps))),
                       seg_frames // 2)
        return 0

    left_direct = [False] * len(segments)
    right_direct = [False] * len(segments)
    if adj_on:
        _pairs = 0
        for i in range(len(segments) - 1):
            a, b = segments[i], segments[i + 1]
            if a["entry"] is not None and b["entry"] is not None \
                    and a["f1"] == b["f0"] \
                    and abs(b["entry"]["start"]
                            - a["entry"]["end"]) <= 1e-6:
                if _ramp_frames(a) + _ramp_frames(b) == 0:
                    _curves_reject(
                        f"زوج متجاور {a['entry']['clip']}"
                        f"/{b['entry']['clip']} مقطعاه إطار واحد "
                        "لكل منهما — لا إطارات منحدر للمزج "
                        "المباشر المطلوب صراحة مرفوض صفر ناتج")
                _pairs += 1
                right_direct[i] = left_direct[i + 1] = True
        if not _pairs:
            _curves_reject("crossfade_adjacent=True بلا حد "
                           "مشترك إطاري بين نافذتين متجاورتين "
                           "مرفوضة صفر ناتج")
        for i, sg in enumerate(segments):
            if left_direct[i] or right_direct[i]:
                sg["rendered"] = True
    report = [{"start": round(sg["f0"] / fps, 3),
               "end": round(sg["f1"] / fps, 3),
               "clip": sg["entry"]["clip"] if sg["entry"] else None,
               "rendered": sg["rendered"]} for sg in segments]
    if adj_on:
        for i, rep_seg in enumerate(report):
            rep_seg["adjacent_direct"] = bool(
                left_direct[i] or right_direct[i])
    parts = [f"[0:v]split={len(segments)}"
             + "".join(f"[sp{i}]" for i in range(len(segments)))]

    def _grade_parts(entry, in_label, out_label):
        # فرع مزج: منحنيات الكليب كاملة أو هوية passthrough
        if entry is not None and entry["applied"]:
            return [f"{in_label}{entry['filter']},"
                    f"format=yuv420p,setsar=1,settb=AVTB"
                    f"{out_label}"]
        return [f"{in_label}fps={fps:g},format=yuv420p,setsar=1,"
                f"settb=AVTB{out_label}"]

    for i, sg in enumerate(segments):
        trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                f":end_frame={sg['f1']},setpts=PTS-STARTPTS")
        if adj_on and sg["entry"] is not None \
                and (left_direct[i] or right_direct[i]):
            # مزج مباشر حول الحد المشترك: أساس منحنيات الطرف
            # السابق (أو المنحنيات نفسها) وفوقه منحنيات التالي
            # بـalpha smoothstep واحد ممتد بمنحدرَي الطرفين
            # بلا مرور بالهوية عند الحد المشترك؛ منحدر
            # الهوية عند الطرف الخارجي فقط كما كان، وكليب
            # هوية يشارك بفرع الهوية نفسه
            seg_frames = sg["f1"] - sg["f0"]
            seg_dur = seg_frames / fps
            half = 0.5 / fps
            r_cur = _ramp_frames(sg)
            r_prev = (_ramp_frames(segments[i - 1])
                      if left_direct[i] else 0)
            r_next = (_ramp_frames(segments[i + 1])
                      if right_direct[i] else 0)
            # (entry, منحدرات alpha [(نوع,بدء,مدة)], إزاحة PTS)
            layers = []
            if left_direct[i]:
                layers.append((segments[i - 1]["entry"], None, 0))
                layers.append((sg["entry"],
                               [("in", 0.0,
                                 (r_prev + r_cur) / fps)],
                               half + r_prev / fps))
            else:
                layers.append((sg["entry"], None, 0))
            if right_direct[i]:
                layers.append((segments[i + 1]["entry"],
                               [("in", (seg_frames - r_cur) / fps,
                                 (r_cur + r_next) / fps)],
                               half))
            need_in = not left_direct[i]
            need_out = not right_direct[i]
            gap_needed = r_cur > 0 and (need_in or need_out)
            n_in = len(layers) + (1 if gap_needed else 0)
            parts.append(trim + f"[adj{i}t]")
            parts.append(f"[adj{i}t]split={n_in}" + "".join(
                f"[adj{i}in{j}]" for j in range(n_in)))
            for j, (entry, _fades, _shift) in enumerate(layers):
                parts += _grade_parts(
                    entry, f"[adj{i}in{j}]", f"[adj{i}b{j}]")
            cur = f"[adj{i}b0]"
            for j in range(1, len(layers)):
                _entry, fades, shift = layers[j]
                fade_s = ",".join(
                    f"fade=t={t}:st={st:.6f}:d={d:.6f}:alpha=1"
                    for t, st, d in fades)
                parts.append(
                    f"[adj{i}b{j}]format=yuva420p,settb=AVTB,"
                    f"setpts='PTS+{shift:.6f}/TB',{fade_s},"
                    "lutyuv=a='clip(val*val*(765-2*val)/65025"
                    "\\,0\\,255)',"
                    f"setpts='PTS-{shift:.6f}/TB',setsar=1"
                    f"[adj{i}a{j}]")
                nxt = (f"[st{i}]" if j == len(layers) - 1
                       and not gap_needed else f"[adj{i}o{j}]")
                parts.append(
                    f"{cur}[adj{i}a{j}]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB{nxt}")
                cur = nxt
            if gap_needed:
                ramp = r_cur / fps
                fades = []
                if need_in:
                    fades.append(f"fade=t=in:st=0:d={ramp:.6f}"
                                 ":alpha=1")
                if need_out:
                    fades.append(
                        f"fade=t=out:st={seg_dur - ramp:.6f}"
                        f":d={ramp:.6f}:alpha=1")
                parts.append(
                    f"{cur}format=yuva420p,settb=AVTB,"
                    f"setpts='PTS+{half:.6f}/TB',"
                    + ",".join(fades) + ","
                    "lutyuv=a='clip(val*val*(765-2*val)/65025"
                    "\\,0\\,255)',"
                    f"setpts='PTS-{half:.6f}/TB',setsar=1"
                    f"[adj{i}ga]")
                parts += _grade_parts(
                    None, f"[adj{i}in{len(layers)}]",
                    f"[adj{i}go]")
                parts.append(
                    f"[adj{i}go][adj{i}ga]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB[st{i}]")
            continue
        seg_frames = sg["f1"] - sg["f0"]
        ramp_f = min(max(1, int(round(xf_ms / 1000 * fps))),
                     seg_frames // 2) \
            if xf_ms > 0 and seg_frames >= 2 else 0
        if sg["rendered"] and ramp_f:
            # مزج smoothstep مع الهوية عند الحدين داخل
            # النافذة: alpha خطي fade بعيّنة مركز الإطار
            # (إزاحة نصف إطار) ثم lutyuv على الألفا يحوّله
            # smoothstep، وoverlay فوق الهوية؛ المدة/عدد
            # الإطارات بلا تغيير وفلتر curves على إطارات
            # النافذة فقط كما القطع الصلب. format=yuva420p
            # داخل سلسلة fade بعد فلتر curves وإلا سقطت
            # الألفا قبل المزج
            ramp = ramp_f / fps
            seg_dur = seg_frames / fps
            half = 0.5 / fps
            fade = (f"format=yuva420p,settb=AVTB,"
                    f"setpts='PTS+{half:.6f}/TB',"
                    f"fade=t=in:st=0:d={ramp:.6f}:alpha=1,"
                    f"fade=t=out:st={seg_dur - ramp:.6f}"
                    f":d={ramp:.6f}:alpha=1,"
                    "lutyuv=a='clip(val*val*(765-2*val)/65025"
                    "\\,0\\,255)',"
                    f"setpts='PTS-{half:.6f}/TB',setsar=1")
            parts.append(trim + f",split=2[xfp{i}][xfi{i}]")
            parts.append(f"[xfp{i}]{sg['entry']['filter']},"
                         f"{fade}[xfpo{i}]")
            parts.append(
                f"[xfi{i}]fps={fps:g},format=yuv420p,setsar=1,"
                f"settb=AVTB[xfio{i}]")
            parts.append(
                f"[xfio{i}][xfpo{i}]overlay=0:0:format=yuv420,"
                f"setsar=1,settb=AVTB[st{i}]")
        elif sg["rendered"]:
            parts.append(trim + f",{sg['entry']['filter']}"
                         ",format=yuv420p,setsar=1,settb=AVTB"
                         f"[st{i}]")
        else:
            parts.append(trim + f",fps={fps:g},format=yuv420p"
                         f",setsar=1,settb=AVTB[st{i}]")
    parts.append("".join(f"[st{i}]" for i in range(len(segments)))
                 + f"concat=n={len(segments)}:v=1:a=0[vout]")
    return ";".join(parts), warnings, report


def _clips_curves_summary(plan: dict, fps: float,
                          segments: list) -> dict:
    """summary بالنوافذ الفعلية إطاريًا بعد قياس المدة/fps."""
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": round(e["_f0"] / fps, 3),
                     "end": round(e["_f1"] / fps, 3),
                     "declared_start": e["start"],
                     "declared_end": e["end"],
                     "effective_end": round(e["effective_end"], 3),
                     "applied": e["applied"],
                     "channels": e["channels"]}
                    for e in plan["clips"]],
        "segments": segments,
        "clips": len(plan["clips"]),
        "crossfade_ms": plan.get("crossfade_ms", 0),
        "applied_clips": sum(e["applied"] for e in plan["clips"])}
    if plan.get("crossfade_adjacent"):
        summary["crossfade_adjacent"] = True
        summary["adjacent_pairs"] = plan["adjacent_pairs"]
    return summary


def _validate_curves_encode(crf, preset, timeout) -> None:
    if isinstance(crf, bool) or not isinstance(crf, int) \
            or not 0 <= crf <= 51:
        _curves_reject(f"crf خارج عدد صحيح 0..51: {crf!r}")
    if preset not in _CURVE_PRESETS:
        _curves_reject(f"preset ترميز غير معروف: {preset!r}")
    if isinstance(timeout, bool) \
            or not isinstance(timeout, (int, float)) \
            or not math.isfinite(timeout) or timeout <= 0:
        _curves_reject(f"timeout غير صالح: {timeout!r}")


def apply_color_curves(src, dst, spec, crf=16, preset="medium",
                       timeout=1800) -> dict:
    """تطبيق منحنيات التصدير من src إلى dst ذريًا (tmp بجانب
    dst ثم replace؛ مرآة apply_color_wheels). هوية ←
    applied=False بلا إنشاء/لمس أي ملف. فاسد/مصدر تالف ←
    Reject قبل الرندر وبصفر ناتج، وأي فشل ffmpeg يترك src
    وdst القائم كما هما بلا tmp متبقٍّ. الصوت منسوخ copy.
    (apply_curves القديمة تبقى حرفيًا لاستخداماتها القائمة.)"""
    plan = color_curves_plan(spec)
    _validate_curves_encode(crf, preset, timeout)
    if not plan["applied"]:
        return {**plan, "output": None, "audio": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not src or not os.path.isfile(src):
        _curves_reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _curves_reject(f"مسار إخراج غير صالح: {dst!r}")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_color_curves_file(src, spec, crf=crf,
                                       preset=preset,
                                       timeout=timeout)
    info = _probe_curves_video(src)
    streams = info.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if not vids:
        _curves_reject(f"لا قناة فيديو في الإدخال: {src}")
    v = vids[0]
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = None
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        pass
    seg_warns, segments, summary, graph = [], [], None, None
    if plan["legacy"]:
        chain = plan["filter"]
    else:
        fps = _curves_fps_of(v)
        frames = v.get("nb_frames")
        frames = int(frames) if str(frames).isdigit() else None
        graph, seg_warns, segments = _clips_curves_graph(
            plan, fps, duration, frames)
        summary = _clips_curves_summary(plan, fps, segments)
        chain = graph
    dst_dir = os.path.dirname(os.path.abspath(dst))
    os.makedirs(dst_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".منحنيات-تلوين-",
                               suffix=".mp4", dir=dst_dir)
    os.close(fd)
    try:
        vmap = (["-filter_complex", graph, "-map", "[vout]"]
                if graph is not None
                else ["-map", "0:v:0", "-vf", chain])
        cmd = [FFMPEG, "-y", "-v", "error", "-i", src,
               *vmap, "-map", "0:a?",
               "-map_metadata", "0", "-map_chapters", "0",
               "-c:v", "libx264", "-crf", str(crf),
               "-preset", preset, "-pix_fmt", "yuv420p",
               "-c:a", "copy", tmp]
        try:
            p = subprocess.run(cmd, capture_output=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(
                f"ffmpeg تجاوز المهلة ({timeout}ث) — لا ناتج")
        if p.returncode != 0:
            raise RuntimeError(
                f"ffmpeg فشل ({p.returncode}): "
                f"{p.stderr.decode('utf-8', 'replace')[-1200:]}")
        out_info = _probe_curves_video(tmp)
        if not any(s.get("codec_type") == "video"
                   for s in out_info.get("streams") or []) \
                or os.path.getsize(tmp) == 0:
            raise RuntimeError("ناتج ffmpeg بلا قناة فيديو/فارغ — "
                               "لم يُستبدل شيء")
        with open(tmp, "rb") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp, dst)
        tmp = None
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
    note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ "
            "الناتج yuv420p ‏8-بت")
    if not plan["legacy"]:
        note += ("؛ منحنيات كل كليب في نافذته فقط وخارج النوافذ "
                 "هوية، بتقسيم إطاري round(t*fps) وconcat")
        if plan.get("crossfade_adjacent"):
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep: الحد المشترك بين المتجاورين "
                     "مزج مباشر بين منحنيي الكليبين بلا مرور "
                     "بالهوية، والطرفان الخارجيان والحدود غير "
                     "المتجاورة منحدر هوية، بلا تغيير "
                     "مدة/إطارات")
        elif plan.get("crossfade_ms", 0) > 0:
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep مع الهوية عند حدود النوافذ "
                     "داخلها بلا تغيير مدة/إطارات")
    return {**plan, "filter": chain,
            **({"core_filter": plan["filter"]}
               if plan["legacy"] else
               {"summary": summary, "segments": segments}),
            "output": dst, "audio": "copy" if has_audio else "none",
            "duration_s": duration,
            "warnings": plan["warnings"] + seg_warns,
            "note": note}


def apply_color_curves_file(path, spec, crf=16, preset="medium",
                            timeout=1800) -> dict:
    """تطبيق في مكان الملف نفسه ذريًا (عقد
    _apply_color_curves_file القائم في برنامج.py لكن بتحقق/
    فحص قبل أي كتابة): هوية ← بلا لمس؛ فشل ← الأصل سليم."""
    plan = color_curves_plan(spec)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    fd, staging = tempfile.mkstemp(
        prefix=".منحنيات-تلوين-", suffix=".mp4",
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)               # اسم فريد فقط؛ الكتابة ذرية هناك
    try:
        rep = apply_color_curves(path, staging, spec, crf=crf,
                                 preset=preset, timeout=timeout)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


# ============================================================ 2) HSL ثانوي
HSL_RANGES = {   # اسم ← (أعلام huesaturation, مركز hue بالدرجات)
    "reds": ("r", 0), "yellows": ("y", 60), "greens": ("g", 120),
    "cyans": ("c", 180), "blues": ("b", 240), "magentas": ("m", 300),
    "all": ("a", None),
    "أحمر": ("r", 0), "أصفر": ("y", 60), "أخضر": ("g", 120),
    "سماوي": ("c", 180), "أزرق": ("b", 240), "أرجواني": ("m", 300),
    "الكل": ("a", None),
}


def hsl_filter(color_range="reds", hue_shift=0.0, saturation=0.0,
               intensity=0.0, strength=1.0, center_deg=None, width_deg=None):
    """HSL ثانوي: تعديل نطاق لون واحد دون بقية الصورة.
    color_range اسم نطاق، أو center_deg+width_deg بالدرجات فيُختار النطاقان
    المتداخلان مع تحذير (huesaturation قطاعاته 60° ثابتة — حدّ معلن).
    saturation/intensity في [-1,1]، hue_shift في [-180,180]."""
    warns = []
    if center_deg is not None:
        width = 60.0 if width_deg is None else float(width_deg)
        if not (10 <= width <= 360):
            raise Reject(f"عرض نطاق hue خارج 10..360: {width}")
        lo, hi = center_deg - width / 2, center_deg + width / 2
        flags = ""
        for name, (fl, c) in list(HSL_RANGES.items())[:6]:
            # قطاع اللون [c-30, c+30] يتقاطع مع النطاق المطلوب (دائريًا)
            for shift in (-360, 0, 360):
                if c - 30 + shift < hi and c + 30 + shift > lo:
                    flags += fl
                    break
        if not flags:
            raise Reject("نطاق hue لا يطابق أي قطاع")
        if width != 60 or center_deg % 60 != 0:
            warns.append("نطاق hue الحر يُقرَّب لقطاعات huesaturation (60°): "
                         f"{flags} — التدرّج الناعم عند الحواف تقريبي")
        color_range = flags
    elif color_range in HSL_RANGES:
        flags = HSL_RANGES[color_range][0]
    elif color_range and all(c in "rygcbma" for c in color_range):
        flags = color_range
    else:
        raise Reject(f"نطاق لون غير معروف: {color_range!r}")
    for name, v, lo, hi in (("hue_shift", hue_shift, -180, 180),
                            ("saturation", saturation, -1, 1),
                            ("intensity", intensity, -1, 1),
                            ("strength", strength, 0, 100)):
        if not math.isfinite(v) or not (lo <= v <= hi):
            raise Reject(f"{name} خارج [{lo},{hi}]: {v}")
    if saturation <= -0.99 and flags != "a":
        warns.append("تشبّع -1 على نطاق: إطفاء اللون كليًا (تأثير مقصود؟)")
    if abs(hue_shift) > 60:
        warns.append(f"إزاحة hue كبيرة {hue_shift}° — ألوان غير طبيعية غالبًا")
    if abs(intensity) > 0.5:
        warns.append(f"intensity {intensity} قوية — خطر قصّ إضاءة النطاق")
    if hue_shift == saturation == intensity == 0:
        return "", warns
    vf = (f"huesaturation=hue={hue_shift}:saturation={saturation}"
          f":intensity={intensity}:colors={flags}:strength={strength}")
    return vf, warns


def apply_hsl_secondary(src, dst, color_range="reds", **kw):
    vf, warns = hsl_filter(color_range, **kw)
    if vf:
        _apply_vf(src, dst, vf)
    elif os.path.abspath(src) != os.path.abspath(dst):
        shutil.copyfile(src, dst)
    return {"filter": vf or "(هوية)", "warnings": warns, "output": dst}


# ============================================================ 3) LUT .cube
def load_cube(path):
    """قراءة وفحص .cube: يرجع dict {size,title,domain_min/max,entries,
    warnings}. يرفض: ملف مفقود/ليس .cube، بلا LUT_3D_SIZE، عدد مدخلات
    لا يساوي size³، قيم غير رقمية/غير منتهية، size خارج 2..64."""
    if not os.path.isfile(path):
        raise Reject(f"ملف LUT غير موجود: {path}")
    if os.path.splitext(path)[1].lower() != ".cube":
        raise Reject(f"ليس ملف .cube: {path}")
    with open(path, encoding="utf-8", errors="replace") as f:
        info = _parse_cube_lines(f, path)
    info["path"] = path
    return info


def _parse_cube_lines(lines, source="LUT"):
    """نفس فحص load_cube على أسطر نص (ملف خارجي من الواجهة):
    بلا كتابة أي ملف، والرفض مسمّى بسطر المشكلة."""
    size, title, dmin, dmax, entries, warns = None, "", [0, 0, 0], [1, 1, 1], [], []
    if True:
        for ln, raw in enumerate(lines, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            up = line.upper()
            if up.startswith("TITLE"):
                title = line[5:].strip().strip('"')
            elif up.startswith("LUT_3D_SIZE"):
                try:
                    size = int(line.split()[-1])
                except ValueError:
                    raise Reject(f"LUT_3D_SIZE غير رقمي (سطر {ln})")
            elif up.startswith("LUT_1D_SIZE"):
                raise Reject("LUT أحادي (1D) غير مدعوم هنا — حوّله إلى 3D")
            elif up.startswith("DOMAIN_MIN"):
                dmin = [float(v) for v in line.split()[1:4]]
            elif up.startswith("DOMAIN_MAX"):
                dmax = [float(v) for v in line.split()[1:4]]
            elif up.startswith(("LUT_3D_INPUT_RANGE", "LUT_1D_INPUT_RANGE")):
                warns.append(f"سطر {ln}: INPUT_RANGE مهمل (ffmpeg lut3d لا يقرأه)")
            else:
                parts = line.split()
                if len(parts) != 3:
                    raise Reject(f"مدخل LUT ليس 3 قيم (سطر {ln}): {line!r}")
                try:
                    rgb = [float(v) for v in parts]
                except ValueError:
                    raise Reject(f"مدخل LUT غير رقمي (سطر {ln}): {line!r}")
                if not all(math.isfinite(v) for v in rgb):
                    raise Reject(f"مدخل LUT غير منتهٍ (سطر {ln})")
                entries.append(rgb)
    if size is None:
        raise Reject("لا LUT_3D_SIZE في الملف — ليس .cube ثلاثيًا صالحًا")
    if not (2 <= size <= 64):
        raise Reject(f"LUT_3D_SIZE خارج 2..64: {size}")
    if len(entries) != size ** 3:
        raise Reject(f"عدد مدخلات LUT {len(entries)} ≠ {size}³={size**3} — ملف ناقص/تالف")
    if any(hi <= lo for lo, hi in zip(dmin, dmax)):
        raise Reject(f"DOMAIN غير صالح: {dmin}..{dmax}")
    flat = [v for e in entries for v in e]
    lo_v, hi_v = min(flat), max(flat)
    if lo_v < -0.05 or hi_v > 1.05:
        warns.append(f"قيم LUT خارج [0,1] بوضوح ({lo_v:.3f}..{hi_v:.3f}) — قصّ محتمل")
    ident = all(abs(entries[(b*size+g)*size+r][0] - r/(size-1)) < 1e-4 and
                abs(entries[(b*size+g)*size+r][1] - g/(size-1)) < 1e-4 and
                abs(entries[(b*size+g)*size+r][2] - b/(size-1)) < 1e-4
                for r in (0, size-1) for g in (0, size-1) for b in (0, size-1))
    if ident and size <= 33:
        full = all(abs(e[0] - (i % size)/(size-1)) < 1e-4 and
                   abs(e[1] - ((i//size) % size)/(size-1)) < 1e-4 and
                   abs(e[2] - (i//size**2)/(size-1)) < 1e-4
                   for i, e in enumerate(entries))
        if full:
            warns.append("LUT هوية — لا أثر له")
    return {"path": source, "size": size, "title": title,
            "domain_min": dmin, "domain_max": dmax,
            "entries": len(entries), "value_range": [round(lo_v, 4), round(hi_v, 4)],
            "identity": any("LUT هوية" in w for w in warns),
            "warnings": warns}


# LUT خارجي .cube من الواجهة (opt-in): نص الجدول نفسه يصل في
# حمولة التصدير بعد اختيار المستخدم ملفه وفحصه في المتصفح،
# ويُعاد فحصه خادميًا هنا قبل أي رندر. غائب/هوية = applied=False
# بلا ملفات والمسار القائم حرفيًا؛ فاسد/مجهول/ضخم رفض مسمّى
# بصفر ناتج. حد النص/الحجم لحمولة واجهة معقولة (33³ ≈ 1MB نصًا).
MAX_EXTERNAL_LUT_CHARS = 2_500_000
MAX_EXTERNAL_LUT_SIZE = 33


def _lut_reject(msg):
    raise Reject(f"external_lut مرفوض: {msg}")


def _legacy_external_lut_plan(spec) -> dict:
    """خطة LUT خارجي بلا رندر ولا ملفات: None/هوية ←
    applied=False؛ {name?,cube,strength?} صالح ← applied=True
    بمعلومات الجدول (بلا نصه في الخطة المعلنة)."""
    if spec is None:
        return {"applied": False, "identity": True, "name": None,
                "size": None, "strength": 1.0, "warnings": []}
    if not isinstance(spec, dict) or not spec:
        _lut_reject("ليس كائن {name,cube,strength} غير فارغ "
                    "(الغياب هو None)")
    extra = set(spec) - {"name", "cube", "strength"}
    if extra:
        _lut_reject(f"مفاتيح مجهولة {sorted(extra)}")
    name = spec.get("name")
    if name is not None and (not isinstance(name, str)
                             or len(name) > 120
                             or not name.lower().endswith(".cube")):
        _lut_reject(f"اسم ملف LUT غير صالح: {name!r}")
    cube = spec.get("cube")
    if not isinstance(cube, str) or not cube.strip():
        _lut_reject("نص .cube غائب/غير نصي")
    if len(cube) > MAX_EXTERNAL_LUT_CHARS:
        _lut_reject(f"نص .cube طوله {len(cube)} فوق حد "
                    f"{MAX_EXTERNAL_LUT_CHARS} حرفًا لحمولة الواجهة")
    strength = spec.get("strength", 1.0)
    if isinstance(strength, bool) \
            or not isinstance(strength, (int, float)) \
            or not math.isfinite(strength) \
            or not 0 < strength <= 1:
        _lut_reject(f"strength={strength!r} خارج (0,1]")
    try:
        info = _parse_cube_lines(cube.splitlines(),
                                 name or "external.cube")
    except Reject as e:
        _lut_reject(str(e))
    if info["size"] > MAX_EXTERNAL_LUT_SIZE:
        _lut_reject(f"LUT_3D_SIZE={info['size']} فوق حد الواجهة "
                    f"{MAX_EXTERNAL_LUT_SIZE} — صغّر الجدول")
    if info["domain_min"] != [0, 0, 0] \
            or info["domain_max"] != [1, 1, 1]:
        _lut_reject("DOMAIN غير [0,0,0]..[1,1,1] غير مدعوم هنا "
                    "حتى لا يُطبَّق الجدول بصمت على نطاق خاطئ")
    identity = bool(info.get("identity"))
    return {"applied": not identity, "identity": identity,
            "name": name, "size": info["size"],
            "title": info["title"], "entries": info["entries"],
            "strength": float(strength),
            "value_range": info["value_range"],
            "warnings": list(info["warnings"])}


def _clips_external_lut_plan(spec: dict) -> dict:
    """صيغة clips[]: LUT خارجي لكل كليب في نافذته فقط.

    رفض مسمّى قبل أي رندر: خلط مع مفاتيح العالمية/مجهول/
    مكرر/>64/start>=end/متداخل (التجاور مسموح)/جدول كليب
    فاسد باسم الكليب. crossfade_ms opt-in ‏(0..500) يمزج
    smoothstep مع الهوية عند حدي النافذة داخلها.
    crossfade_adjacent opt-in بجانب clips فقط (bool صريح،
    غائب/False = الخطة والغراف والتقرير القائمة حرفيًا بلا
    مفتاح جديد، وغير bool رفض مسمّى) يحوّل الحد المشترك بين
    نافذتين متجاورتين (نهاية واحدة = بداية التالية ضمن 1e-6)
    إلى مزج smoothstep مباشر بين درجتي LUT الكليبين بقوتيهما
    حول الحد بلا مرور بالهوية؛ يشترط crossfade_ms>0 وزوجًا
    متجاورًا واحدًا على الأقل وإلا رفض مسمّى صفر ناتج،
    والطرفان الخارجيان منحدر هوية كما كانا، وسلسلة متجاورة
    كل حد على حدة، وكليب هوية داخل زوج يُرندر قسرًا
    ليشارك، وحدود غير متجاورة كما كانت. الكل هوية
    ← applied=False بلا ملفات. نصوص الجداول لا تدخل الخطة
    المعلنة (تبقى في spec عند التطبيق)."""
    mixed = set(spec) & {"name", "cube", "strength"}
    if mixed:
        _lut_reject(f"خلط clips مع مفاتيح الصيغة العالمية "
                    f"{sorted(mixed)} مرفوض — صيغة واحدة فقط")
    extra = set(spec) - {"clips", "crossfade_ms",
                         "crossfade_adjacent"}
    if extra:
        _lut_reject(f"مفاتيح مجهولة بجانب clips: {sorted(extra)}")
    xf_ms = spec.get("crossfade_ms", 0)
    if isinstance(xf_ms, bool) \
            or not isinstance(xf_ms, (int, float)):
        _lut_reject(f"crossfade_ms ليست رقمًا: {xf_ms!r}")
    xf_ms = float(xf_ms)
    if not math.isfinite(xf_ms) or xf_ms < 0 or xf_ms > 500:
        _lut_reject(f"crossfade_ms={xf_ms} خارج [0,500] مرفوضة")
    xf_adj = spec.get("crossfade_adjacent", False)
    if not isinstance(xf_adj, bool):
        _lut_reject(f"crossfade_adjacent ليست bool: "
                    f"{xf_adj!r} مرفوضة — True/False صريحان فقط")
    if xf_adj and xf_ms <= 0:
        _lut_reject("crossfade_adjacent=True بلا "
                    "crossfade_ms>0 مرفوضة — طول المنحدر من "
                    "crossfade_ms ولا طول افتراضي مفروض")
    clips_in = spec["clips"]
    if not isinstance(clips_in, list) or not clips_in:
        _lut_reject(f"clips ليست قائمة غير فارغة: {clips_in!r}")
    if len(clips_in) > MAX_CLIPS:
        _lut_reject(f"{len(clips_in)} كليبًا فوق حد "
                    f"{MAX_CLIPS} مرفوض")
    entries, seen, warnings, total_chars = [], set(), [], 0
    for i, c in enumerate(clips_in):
        if not isinstance(c, dict):
            _lut_reject(f"clips[{i}] ليس كائنًا: {c!r}")
        cid = c.get("clip")
        extra = set(c) - {"clip", "start", "end", "name",
                          "cube", "strength"}
        if extra:
            _lut_reject(f"{cid or i}: مفاتيح كليب مجهولة "
                        f"{sorted(extra)}")
        if not isinstance(cid, str) or not cid.strip() \
                or len(cid) > 120:
            _lut_reject(f"clips[{i}].clip معرف غائب/غير صالح: "
                        f"{cid!r}")
        if cid in seen:
            _lut_reject(f"{cid}: معرف كليب مكرر مرفوض")
        seen.add(cid)
        if "start" not in c or "end" not in c:
            _lut_reject(f"{cid}: نافذة start/end غائبة")
        try:
            start = _curves_window_num(c["start"], f"{cid}.start")
            end = _curves_window_num(c["end"], f"{cid}.end")
        except Reject as e:
            _lut_reject(str(e).removeprefix(
                "color_curves مرفوضة: "))
        if start >= end:
            _lut_reject(f"{cid}: نافذة فارغة start={start} "
                        f">= end={end} مرفوضة")
        sub_spec = {k: c[k] for k in ("name", "cube", "strength")
                    if k in c}
        if isinstance(sub_spec.get("cube"), str):
            total_chars += len(sub_spec["cube"])
        try:
            sub = _legacy_external_lut_plan(sub_spec)
        except Reject as e:
            _lut_reject(f"{cid}: " + str(e).removeprefix(
                "external_lut مرفوض: "))
        entry_warnings = [f"{cid}: {w}" for w in sub["warnings"]]
        entries.append({
            "clip": cid, "start": start, "end": end,
            "applied": sub["applied"], "identity": sub["identity"],
            "name": sub["name"], "size": sub["size"],
            "title": sub.get("title"), "entries": sub.get("entries"),
            "strength": sub["strength"],
            "value_range": sub.get("value_range"),
            "warnings": entry_warnings})
        warnings += entry_warnings
    if total_chars > 4 * MAX_EXTERNAL_LUT_CHARS:
        _lut_reject(f"مجموع نصوص .cube {total_chars} حرفًا فوق "
                    f"حد {4 * MAX_EXTERNAL_LUT_CHARS} لحمولة الواجهة")
    entries.sort(key=lambda e: e["start"])
    for a, b in zip(entries, entries[1:]):
        if b["start"] < a["end"] - 1e-6:
            _lut_reject(f"نوافذ متداخلة {a['clip']} "
                        f"[{a['start']},{a['end']}] و{b['clip']} "
                        f"[{b['start']},{b['end']}] مرفوضة "
                        "(التجاور مسموح)")
    adj_pairs = [[a["clip"], b["clip"]]
                 for a, b in zip(entries, entries[1:])
                 if abs(b["start"] - a["end"]) <= 1e-6]
    if xf_adj and not adj_pairs:
        _lut_reject("crossfade_adjacent=True بلا زوج نوافذ "
                    "متجاور (نهاية كليب = بداية التالي) مرفوضة "
                    "— لا حد مشترك يُمزج مباشرة")
    applied = any(e["applied"] for e in entries)
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": e["start"], "end": e["end"],
                     "applied": e["applied"],
                     "name": e["name"],
                     "strength": e["strength"]}
                    for e in entries],
        "clips": len(entries),
        "crossfade_ms": xf_ms,
        "applied_clips": sum(e["applied"] for e in entries)}
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms, "clips": entries,
            "name": None, "size": None, "title": None,
            "entries": None, "strength": None,
            "value_range": None, "warnings": warnings,
            "summary": summary,
            "standalone_reencode": applied}
    if xf_adj:
        # غائب/False: لا مفتاح جديد — الخطة القائمة حرفيًا
        plan["crossfade_adjacent"] = True
        plan["adjacent_pairs"] = adj_pairs
        summary["crossfade_adjacent"] = True
        summary["adjacent_pairs"] = adj_pairs
    return plan


def external_lut_plan(spec) -> dict:
    """خطة LUT خارجي: عالمية قديمة بسلوكها الحرفي
    (legacy=True)، أو clips[] لكل كليب في نافذته فقط.
    crossfade_ms/crossfade_adjacent بلا clips رفض مسمّى
    لا تجاهل صامت."""
    if isinstance(spec, dict) and "clips" in spec:
        return _clips_external_lut_plan(spec)
    if isinstance(spec, dict) and ("crossfade_ms" in spec
                                   or "crossfade_adjacent"
                                   in spec):
        _bad = ("crossfade_ms" if "crossfade_ms" in spec
                else "crossfade_adjacent")
        _lut_reject(f"{_bad} بلا clips مرفوضة — حدود "
                    "نوافذ صيغة clips[] فقط، والصيغة العالمية "
                    "بسلوكها الحرفي بلا crossfade")
    plan = _legacy_external_lut_plan(spec)
    return {**plan, "legacy": True, "spec_format": "legacy",
            "crossfade_ms": 0, "clips": [],
            "summary": {"windows": [], "clips": 0,
                        "crossfade_ms": 0, "applied_clips": 0},
            "standalone_reencode": plan["applied"]}


def _clips_lut_graph(plan, spec, fps, duration, frames,
                     cube_files) -> tuple:
    """غراف مقاطع LUT لكل كليب: تقسيم إطاري عند حدود النوافذ،
    مقطع الكليب المفعّل lut3d بقوته (ألفا overlay فوق الهوية
    عند قوة<1 أو crossfade smoothstep)، والفجوة/الهوية
    passthrough، ثم concat والصوت copy. حدود/رفض مرآة
    _clips_curves_graph."""
    if duration is None or not math.isfinite(duration) \
            or duration <= 0:
        _lut_reject(f"مدة برنامج غير قابلة للقياس لنوافذ "
                    f"clips: {duration!r}")
    total = frames if frames and frames > 0 \
        else int(round(duration * fps))
    if total <= 0:
        _lut_reject("مدة/إطارات برنامج صفرية لنوافذ clips")
    warnings, entries = [], plan["clips"]
    for e in entries:
        cid = e["clip"]
        if e["start"] >= duration:
            _lut_reject(f"{cid}: start={e['start']} عند/بعد "
                        f"مدة البرنامج {round(duration, 3)} مرفوض")
        eff_end = min(e["end"], duration)
        if e["end"] > duration + 1e-9:
            warnings.append(
                f"{cid}: end={e['end']} يتجاوز مدة البرنامج "
                f"{round(duration, 3)} قُص إلى "
                f"{round(eff_end, 3)}")
        e["effective_end"] = eff_end
        e["_f0"] = min(total, max(0, int(round(e["start"] * fps))))
        e["_f1"] = min(total, max(0, int(round(eff_end * fps))))
        if e["_f0"] >= total:
            _lut_reject(f"{cid}: start={e['start']} بعد آخر "
                        "إطار في البرنامج مرفوض")
        if e["_f1"] <= e["_f0"]:
            _lut_reject(f"{cid}: نافذة [{e['start']},"
                        f"{e['end']}] أضيق من إطار بعد تقريب "
                        f"حدودها عند fps={fps:g} مرفوضة")
        for name, t, f in (("start", e["start"], e["_f0"]),
                           ("end", eff_end, e["_f1"])):
            if name == "end" and e["end"] > duration + 1e-9:
                continue
            shift_ms = abs(f / fps - t) * 1000
            if shift_ms > 1:
                warnings.append(
                    f"{cid}: حد {name}={t} غير مصطف على إطار "
                    f"(fps={fps:g}) قُرّب إلى "
                    f"{round(f / fps, 3)} بانزياح "
                    f"{round(shift_ms, 1)}ms")
    for a, b in zip(entries, entries[1:]):
        if b["_f0"] < a["_f1"]:
            _lut_reject(f"نوافذ {a['clip']} و{b['clip']} "
                        "تتداخل إطاريًا بعد تقريب الحدود مرفوضة")
    bounds = sorted({0, total}
                    | {e["_f0"] for e in entries}
                    | {e["_f1"] for e in entries})
    segments = []
    for f0, f1 in zip(bounds, bounds[1:]):
        if f1 <= f0:
            continue
        entry = next((e for e in entries
                      if e["_f0"] <= f0 < e["_f1"]), None)
        segments.append({"f0": f0, "f1": f1, "entry": entry,
                         "rendered": bool(entry
                                          and entry["applied"])})
    xf_ms = plan.get("crossfade_ms", 0)
    adj_on = plan.get("crossfade_adjacent") is True

    def _ramp_frames(sg):
        # طول منحدر المقطع إطاريًا بلا شرط rendered: زوج
        # متجاور يرندر طرفيه قسرًا ولو هوية أحدهما
        seg_frames = sg["f1"] - sg["f0"]
        if xf_ms > 0 and seg_frames >= 2:
            return min(max(1, int(round(xf_ms / 1000 * fps))),
                       seg_frames // 2)
        return 0

    left_direct = [False] * len(segments)
    right_direct = [False] * len(segments)
    adj_pairs = []
    if adj_on:
        for i in range(len(segments) - 1):
            a, b = segments[i], segments[i + 1]
            if a["entry"] is not None and b["entry"] is not None \
                    and a["f1"] == b["f0"] \
                    and abs(b["entry"]["start"]
                            - a["entry"]["end"]) <= 1e-6:
                if _ramp_frames(a) + _ramp_frames(b) == 0:
                    _lut_reject(
                        f"زوج متجاور {a['entry']['clip']}"
                        f"/{b['entry']['clip']} مقطعاه إطار واحد "
                        "لكل منهما — لا إطارات منحدر للمزج "
                        "المباشر المطلوب صراحة مرفوض صفر ناتج")
                adj_pairs.append([a["entry"]["clip"],
                                  b["entry"]["clip"]])
                right_direct[i] = left_direct[i + 1] = True
        if not adj_pairs:
            _lut_reject("crossfade_adjacent=True بلا حد مشترك "
                        "إطاري بين نافذتين متجاورتين مرفوضة "
                        "صفر ناتج")
        for i, sg in enumerate(segments):
            if left_direct[i] or right_direct[i]:
                sg["rendered"] = True
    report = [{"start": round(sg["f0"] / fps, 3),
               "end": round(sg["f1"] / fps, 3),
               "clip": sg["entry"]["clip"] if sg["entry"] else None,
               "rendered": sg["rendered"]} for sg in segments]
    if adj_on:
        for i, rep_seg in enumerate(report):
            rep_seg["adjacent_direct"] = bool(
                left_direct[i] or right_direct[i])
    parts = [f"[0:v]split={len(segments)}"
             + "".join(f"[sp{i}]" for i in range(len(segments)))]

    def _grade_parts(in_label, entry, prefix, out_label):
        # درجة الكليب كاملة معتمة: lut3d بقوته فوق الهوية
        if entry["clip"] not in cube_files:
            _lut_reject(f"{entry['clip']}: جدول .cube غائب "
                        "للمزج المباشر المتجاور مرفوض صفر ناتج")
        lut = (f"lut3d=file='{_esc_filter_path(cube_files[entry['clip']])}'"
               ":interp=tetrahedral")
        if entry["strength"] >= 1.0:
            return [f"{in_label}{lut},format=yuv420p,setsar=1"
                    f",settb=AVTB{out_label}"]
        return [f"{in_label}split=2[{prefix}a][{prefix}b]",
                f"[{prefix}b]{lut}[{prefix}l]",
                f"[{prefix}a][{prefix}l]blend=all_mode=normal"
                f":all_opacity={entry['strength']:g},"
                f"format=yuv420p,setsar=1,settb=AVTB{out_label}"]

    for i, sg in enumerate(segments):
        trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                f":end_frame={sg['f1']},setpts=PTS-STARTPTS")
        if adj_on and sg["entry"] is not None \
                and (left_direct[i] or right_direct[i]):
            # مزج مباشر حول الحد المشترك: أساس درجة الطرف
            # السابق (أو الدرجة نفسها) وفوقه درجة التالي
            # بـalpha smoothstep بعيّنة مركز الإطار، بلا هوية
            # عند الحد المشترك؛ منحدر الهوية عند الطرف
            # الخارجي فقط كما كان
            seg_frames = sg["f1"] - sg["f0"]
            seg_dur = seg_frames / fps
            half = 0.5 / fps
            r_cur = _ramp_frames(sg)
            r_prev = (_ramp_frames(segments[i - 1])
                      if left_direct[i] else 0)
            r_next = (_ramp_frames(segments[i + 1])
                      if right_direct[i] else 0)
            # (درجة, منحدرات alpha [(نوع,بدء,مدة)], إزاحة PTS)
            layers = []
            if left_direct[i]:
                layers.append((segments[i - 1]["entry"], None, 0))
                layers.append((sg["entry"],
                               [("in", 0.0,
                                 (r_prev + r_cur) / fps)],
                               half + r_prev / fps))
            else:
                layers.append((sg["entry"], None, 0))
            if right_direct[i]:
                layers.append((segments[i + 1]["entry"],
                               [("in", (seg_frames - r_cur) / fps,
                                 (r_cur + r_next) / fps)],
                               half))
            need_in = not left_direct[i]
            need_out = not right_direct[i]
            gap_needed = r_cur > 0 and (need_in or need_out)
            n_in = len(layers) + (1 if gap_needed else 0)
            parts.append(trim + f"[spT{i}]")
            parts.append(f"[spT{i}]split={n_in}" + "".join(
                f"[d{i}in{j}]" for j in range(n_in)))
            for j, (grade, _fades, _shift) in enumerate(layers):
                parts += _grade_parts(f"[d{i}in{j}]", grade,
                                      f"d{i}g{j}", f"[d{i}b{j}]")
            cur = f"[d{i}b0]"
            for j in range(1, len(layers)):
                _grade, fades, shift = layers[j]
                fade_s = ",".join(
                    f"fade=t={t}:st={st:.6f}:d={d:.6f}:alpha=1"
                    for t, st, d in fades)
                parts.append(
                    f"[d{i}b{j}]format=yuva420p,settb=AVTB,"
                    f"setpts='PTS+{shift:.6f}/TB',{fade_s},"
                    "lutyuv=a='clip(val*val*(765-2*val)/65025"
                    "\\,0\\,255)',"
                    f"setpts='PTS-{shift:.6f}/TB',setsar=1"
                    f"[d{i}a{j}]")
                nxt = (f"[st{i}]" if j == len(layers) - 1
                       and not gap_needed else f"[d{i}o{j}]")
                parts.append(
                    f"{cur}[d{i}a{j}]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB{nxt}")
                cur = nxt
            if gap_needed:
                ramp = r_cur / fps
                fades = []
                if need_in:
                    fades.append(f"fade=t=in:st=0:d={ramp:.6f}"
                                 ":alpha=1")
                if need_out:
                    fades.append(
                        f"fade=t=out:st={seg_dur - ramp:.6f}"
                        f":d={ramp:.6f}:alpha=1")
                parts.append(
                    f"{cur}format=yuva420p,settb=AVTB,"
                    f"setpts='PTS+{half:.6f}/TB',"
                    + ",".join(fades) + ","
                    "lutyuv=a='clip(val*val*(765-2*val)/65025"
                    "\\,0\\,255)',"
                    f"setpts='PTS-{half:.6f}/TB',setsar=1"
                    f"[d{i}ga]")
                parts.append(
                    f"[d{i}in{len(layers)}]fps={fps:g},"
                    f"format=yuv420p,setsar=1,settb=AVTB[d{i}go]")
                parts.append(
                    f"[d{i}go][d{i}ga]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB[st{i}]")
            continue
        if not sg["rendered"]:
            parts.append(trim + f",fps={fps:g},format=yuv420p"
                         f",setsar=1,settb=AVTB[st{i}]")
            continue
        e = sg["entry"]
        lut = (f"lut3d=file='{_esc_filter_path(cube_files[e['clip']])}'"
               ":interp=tetrahedral")
        seg_frames = sg["f1"] - sg["f0"]
        ramp_f = min(max(1, int(round(xf_ms / 1000 * fps))),
                     seg_frames // 2) \
            if xf_ms > 0 and seg_frames >= 2 else 0
        strength = e["strength"]
        if not ramp_f and strength >= 1.0:
            parts.append(trim + f",{lut},format=yuv420p,setsar=1"
                         f",settb=AVTB[st{i}]")
            continue
        # ألفا overlay فوق الهوية: قوة ثابتة و/أو منحدر
        # smoothstep عند الحدين داخل النافذة (مرآة منحنيات)
        alpha = []
        if ramp_f:
            ramp = ramp_f / fps
            seg_dur = seg_frames / fps
            half = 0.5 / fps
            alpha.append(
                f"settb=AVTB,setpts='PTS+{half:.6f}/TB',"
                f"fade=t=in:st=0:d={ramp:.6f}:alpha=1,"
                f"fade=t=out:st={seg_dur - ramp:.6f}"
                f":d={ramp:.6f}:alpha=1,"
                "lutyuv=a='clip(val*val*(765-2*val)/65025"
                "\\,0\\,255)',"
                f"setpts='PTS-{half:.6f}/TB'")
        if strength < 1.0:
            alpha.append(
                f"lutyuv=a='clip(val*{strength:g}\\,0\\,255)'")
        parts.append(trim + f",split=2[xfp{i}][xfi{i}]")
        parts.append(f"[xfp{i}]{lut},format=yuva420p,"
                     + ",".join(alpha) + f",setsar=1[xfpo{i}]")
        parts.append(f"[xfi{i}]fps={fps:g},format=yuv420p,"
                     f"setsar=1,settb=AVTB[xfio{i}]")
        parts.append(f"[xfio{i}][xfpo{i}]overlay=0:0:"
                     f"format=yuv420,setsar=1,settb=AVTB[st{i}]")
    parts.append("".join(f"[st{i}]" for i in range(len(segments)))
                 + f"concat=n={len(segments)}:v=1:a=0[vout]")
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": round(e["_f0"] / fps, 3),
                     "end": round(e["_f1"] / fps, 3),
                     "declared_start": e["start"],
                     "declared_end": e["end"],
                     "effective_end": round(e["effective_end"], 3),
                     "applied": e["applied"], "name": e["name"],
                     "strength": e["strength"]}
                    for e in entries],
        "segments": report, "clips": len(entries),
        "crossfade_ms": xf_ms,
        "applied_clips": sum(e["applied"] for e in entries)}
    if adj_on:
        summary["crossfade_adjacent"] = True
        summary["adjacent_pairs"] = adj_pairs
    return ";".join(parts), warnings, report, summary



def apply_external_lut_file(path, spec, crf=16, preset="medium",
                            timeout=1800) -> dict:
    """تطبيق LUT الخارجي على ملف في مكانه ذريًا: هوية/غياب ←
    بلا لمس؛ فاسد ← رفض قبل الرندر وصفر ناتج؛ الصوت copy
    والبيانات/الفصول محفوظة، ونص الجدول ملف مؤقت يُحذف."""
    plan = external_lut_plan(spec)
    _validate_curves_encode(crf, preset, timeout)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    if not isinstance(path, str) or not os.path.isfile(path):
        _lut_reject(f"ملف إدخال غير موجود: {path!r}")
    info = _probe_curves_video(path)
    streams = info.get("streams") or []
    if not any(s.get("codec_type") == "video" for s in streams):
        _lut_reject(f"لا قناة فيديو في الإدخال: {path}")
    has_audio = any(s.get("codec_type") == "audio"
                    for s in streams)
    dst_dir = os.path.dirname(os.path.abspath(path))
    cube_tmps = []
    fd2, tmp = tempfile.mkstemp(prefix=".lut-خارجي-",
                                suffix=".mp4", dir=dst_dir)
    os.close(fd2)
    seg_warns, segments, summary = [], [], None
    try:
        def _cube_tmp(text):
            fd, cp = tempfile.mkstemp(prefix=".lut-خارجي-",
                                      suffix=".cube", dir=dst_dir)
            cube_tmps.append(cp)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(text)
            return cp
        if plan["legacy"]:
            cube_tmp = _cube_tmp(spec["cube"])
            lut = (f"lut3d=file='{_esc_filter_path(cube_tmp)}'"
                   ":interp=tetrahedral")
            if plan["strength"] >= 1.0:
                vf = lut
            else:
                vf = (f"split[a][b];[b]{lut}[l];"
                      "[a][l]blend=all_mode=normal"
                      f":all_opacity={plan['strength']:g}")
            graph = f"[0:v]{vf}[vout]"
        else:
            vids = [x for x in streams
                    if x.get("codec_type") == "video"]
            fps = _curves_fps_of(vids[0])
            try:
                duration = float(
                    (info.get("format") or {}).get("duration"))
            except (TypeError, ValueError):
                duration = None
            frames = vids[0].get("nb_frames")
            frames = int(frames) if str(frames).isdigit() else None
            by_id = {c["clip"]: c for c in spec["clips"]}
            _adj_ids = {cid for pair in
                        plan.get("adjacent_pairs", [])
                        for cid in pair}
            cube_files = {
                e["clip"]: _cube_tmp(by_id[e["clip"]]["cube"])
                for e in plan["clips"]
                if e["applied"] or e["clip"] in _adj_ids}
            graph, seg_warns, segments, summary = \
                _clips_lut_graph(plan, spec, fps, duration,
                                 frames, cube_files)
        cmd = [FFMPEG, "-y", "-v", "error", "-i", path,
               "-filter_complex", graph,
               "-map", "[vout]", "-map", "0:a?",
               "-map_metadata", "0", "-map_chapters", "0",
               "-c:v", "libx264", "-crf", str(crf),
               "-preset", preset, "-pix_fmt", "yuv420p",
               "-c:a", "copy", tmp]
        try:
            pr = subprocess.run(cmd, capture_output=True,
                                timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(
                f"ffmpeg تجاوز المهلة ({timeout}ث) — لا ناتج")
        if pr.returncode != 0:
            raise RuntimeError(
                f"ffmpeg فشل ({pr.returncode}): "
                f"{pr.stderr.decode('utf-8', 'replace')[-1200:]}")
        if os.path.getsize(tmp) == 0:
            raise RuntimeError("ناتج ffmpeg فارغ — لم يُستبدل شيء")
        with open(tmp, "rb") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        tmp = None
    finally:
        for leftover in [tmp] + cube_tmps:
            if leftover and os.path.exists(leftover):
                os.unlink(leftover)
    note = ("تمريرة LUT خارجي معلنة؛ الصوت منسوخ؛ "
            "الناتج yuv420p ‏8-بت")
    if not plan["legacy"]:
        note += ("؛ LUT كل كليب في نافذته فقط وخارج النوافذ "
                 "هوية، بتقسيم إطاري round(t*fps) وconcat")
        if plan.get("crossfade_adjacent"):
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep: الحد المشترك بين المتجاورين "
                     "مزج مباشر بين درجتي LUT بقوتيهما بلا "
                     "مرور بالهوية، والطرفان الخارجيان والحدود "
                     "غير المتجاورة منحدر هوية، بلا تغيير "
                     "مدة/إطارات")
        elif plan.get("crossfade_ms", 0) > 0:
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep مع الهوية عند حدود النوافذ "
                     "داخلها بلا تغيير مدة/إطارات")
    return {**plan, "path": path, "output": path,
            "audio": "copy" if has_audio else "none",
            "filter": "lut3d=tetrahedral" + (
                "" if plan["legacy"] and plan["strength"] >= 1.0
                else f"+blend{plan['strength']:g}"
                if plan["legacy"] else "+clips-windows"),
            **({"summary": summary, "segments": segments}
               if summary is not None else {}),
            "warnings": plan["warnings"] + seg_warns,
            "note": note}


def apply_lut(src, dst, cube_path, interp="tetrahedral", strength=1.0):
    """تطبيق .cube عبر lut3d. strength<1 يمزج مع الأصل (split+blend)."""
    info = load_cube(cube_path)          # فحص قبل الرندر — الضار يُرفض هنا
    if interp not in ("nearest", "trilinear", "tetrahedral", "pyramid", "prism"):
        raise Reject(f"interp غير معروف: {interp}")
    if not (0.0 < strength <= 1.0):
        raise Reject(f"strength خارج (0,1]: {strength}")
    lut = f"lut3d=file='{_esc_filter_path(os.path.abspath(cube_path))}':interp={interp}"
    if strength >= 1.0:
        vf = lut
    else:
        vf = (f"split[a][b];[b]{lut}[l];"
              f"[a][l]blend=all_mode=normal:all_opacity={strength}")
    _apply_vf(src, dst, vf)
    return {"filter": vf, "lut": {k: v for k, v in info.items()},
            "warnings": info["warnings"], "output": dst}


def write_cube(path, fn, size=17, title="Story Nox LUT"):
    """كتابة .cube من دالة fn(r,g,b)->(r,g,b) في [0,1] (للمعايرات/الاختبار)."""
    if not (2 <= size <= 64):
        raise Reject(f"حجم LUT خارج 2..64: {size}")
    lines = [f'TITLE "{title}"', f"LUT_3D_SIZE {size}"]
    for b in range(size):
        for g in range(size):
            for r in range(size):
                out = fn(r/(size-1), g/(size-1), b/(size-1))
                lines.append(" ".join(f"{max(0.0, min(1.0, float(v))):.6f}"
                                      for v in out))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


# ============================================================ 4) السكوبس
def _decode_frame(src, at=0.0, vf=None, max_w=640):
    """فك فريم واحد RGB24 خامًا. يرجع (bytes, w, h)."""
    if not os.path.isfile(src):
        raise Reject(f"ملف غير موجود: {src}")
    probe = _run([FFPROBE, "-v", "error", "-select_streams", "v:0",
                  "-show_entries", "stream=width,height", "-of", "csv=p=0", src])
    try:
        w, h = (int(v) for v in probe.stdout.decode().strip().split(",")[:2])
    except ValueError:
        raise Reject(f"لا مسار فيديو/صورة في: {src}")
    scale = ""
    if w > max_w:
        h = max(2, round(h * max_w / w / 2) * 2)
        w = max_w
        scale = f"scale={w}:{h}"
    chain = ",".join(x for x in (vf, scale) if x)
    cmd = [FFMPEG, "-v", "error"]
    if _is_video(src) and at:
        cmd += ["-ss", str(at)]
    cmd += ["-i", src]
    if chain:
        cmd += ["-vf", chain]
    cmd += ["-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = _run(cmd).stdout
    if len(raw) < w * h * 3:
        raise RuntimeError(f"فك الفريم ناقص: {len(raw)} بايت لمقاس {w}x{h}")
    return raw[:w * h * 3], w, h


def _pct(sorted_vals, q):
    if not sorted_vals:
        return 0.0
    i = min(len(sorted_vals) - 1, max(0, round(q * (len(sorted_vals) - 1))))
    return sorted_vals[i]


def scopes(src, at=0.0, vf=None, columns=64):
    """سكوبس رقمية ملخّصة من فريم فعلي: histogram لكل قناة (16 خانة +
    متوسط/وسيط/نسب قصّ أسود وأبيض) وwaveform (لكل عمود مختصر: min/max/
    mean للإضاءة Rec.601) + ملخص إضاءة وملاحظات تعريض. JSON-قابل."""
    raw, w, h = _decode_frame(src, at=at, vf=vf)
    n = w * h
    chans = {"r": raw[0::3], "g": raw[1::3], "b": raw[2::3]}
    hist = {}
    for name, data in chans.items():
        bins = [0] * 16
        for v in data:
            bins[v >> 4] += 1
        s = sorted(data)
        hist[name] = {
            "bins16_pct": [round(100 * c / n, 2) for c in bins],
            "mean": round(sum(data) / n, 2), "median": _pct(s, 0.5),
            "p5": _pct(s, 0.05), "p95": _pct(s, 0.95),
            "clip_black_pct": round(100 * sum(1 for v in data if v <= 2) / n, 2),
            "clip_white_pct": round(100 * sum(1 for v in data if v >= 253) / n, 2),
        }
    luma = [0.299 * raw[i] + 0.587 * raw[i + 1] + 0.114 * raw[i + 2]
            for i in range(0, len(raw), 3)]
    ls = sorted(luma)
    col_w = max(1, w // columns)
    wave = []
    for c in range(columns):
        x0, x1 = c * col_w, min(w, (c + 1) * col_w) if c < columns - 1 else w
        vals = [luma[y * w + x] for y in range(h) for x in range(x0, x1)]
        if vals:
            wave.append({"min": round(min(vals), 1), "max": round(max(vals), 1),
                         "mean": round(sum(vals) / len(vals), 1)})
    clip_b = round(100 * sum(1 for v in luma if v <= 2) / n, 2)
    clip_w = round(100 * sum(1 for v in luma if v >= 253) / n, 2)
    notes = []
    if clip_b > 20:
        notes.append(f"قصّ أسود {clip_b}% — ظلال مسحوقة (رعب مقصود؟ تحقق)")
    if clip_w > 5:
        notes.append(f"قصّ أبيض {clip_w}% — إضاءات محروقة")
    if _pct(ls, 0.95) - _pct(ls, 0.05) < 40:
        notes.append("مدى إضاءة ضيّق p5–p95 <40 — صورة مسطّحة/ضبابية")
    return {"source": src, "at": at, "size": [w, h],
            "histogram": hist,
            "luma": {"mean": round(sum(luma) / n, 2), "median": round(_pct(ls, 0.5), 1),
                     "p5": round(_pct(ls, 0.05), 1), "p95": round(_pct(ls, 0.95), 1),
                     "clip_black_pct": clip_b, "clip_white_pct": clip_w},
            "waveform_columns": wave, "notes": notes}


# ============================================================ 5) الميكسر
def _db_to_lin(db):
    return 10 ** (db / 20.0)


def eq_filter(bands):
    """EQ بارامتري: [{'freq':Hz,'q':Q,'gain':dB,'type':'peaking'|
    'lowshelf'|'highshelf'|'highpass'|'lowpass'}]. يرفض freq خارج
    20..20000، gain خارج ±18dB، Q خارج 0.3..18؛ يحذّر gain>±12."""
    parts, warns = [], []
    for i, b in enumerate(bands or []):
        typ = b.get("type", "peaking")
        freq, q, gain = float(b["freq"]), float(b.get("q", 1.0)), float(b.get("gain", 0.0))
        if not (20 <= freq <= 20000):
            raise Reject(f"نطاق EQ#{i}: freq خارج 20..20000Hz: {freq}")
        if typ in ("highpass", "lowpass"):
            parts.append(f"{typ}=f={freq}")
            continue
        if not (0.3 <= q <= 18):
            raise Reject(f"نطاق EQ#{i}: Q خارج 0.3..18: {q}")
        if not (-18 <= gain <= 18):
            raise Reject(f"نطاق EQ#{i}: gain خارج ±18dB: {gain} — ضار، يُرفض")
        if abs(gain) > 12:
            warns.append(f"EQ#{i} gain {gain}dB عند {freq}Hz — متطرف، خطر قصّ/رنين")
        if gain == 0:
            continue
        if typ == "peaking":
            parts.append(f"equalizer=f={freq}:width_type=q:width={q}:gain={gain}")
        elif typ in ("lowshelf", "highshelf"):
            parts.append(f"{typ}=f={freq}:width_type=q:width={q}:gain={gain}")
        else:
            raise Reject(f"نطاق EQ#{i}: نوع غير معروف {typ!r}")
    return parts, warns


def compressor_filter(cfg):
    """{'threshold_db','ratio','attack_ms','release_ms','makeup_db','knee'}"""
    if not cfg:
        return [], []
    warns = []
    th = float(cfg.get("threshold_db", -18))
    ratio = float(cfg.get("ratio", 3))
    atk = float(cfg.get("attack_ms", 10))
    rel = float(cfg.get("release_ms", 200))
    makeup = float(cfg.get("makeup_db", 0))
    knee = float(cfg.get("knee", 2.83))
    if not (-60 <= th <= 0):
        raise Reject(f"compressor threshold خارج -60..0dB: {th}")
    if not (1 <= ratio <= 20):
        raise Reject(f"compressor ratio خارج 1..20: {ratio} — ضار، يُرفض")
    if ratio > 10:
        warns.append(f"ratio {ratio}:1 ضغط ساحق — صوت مخنوق غالبًا")
    if not (0.01 <= atk <= 2000 and 0.01 <= rel <= 9000):
        raise Reject(f"attack/release خارج نطاق ffmpeg: {atk}/{rel}ms")
    if not (0 <= makeup <= 24):
        raise Reject(f"makeup خارج 0..24dB: {makeup}")
    if makeup > 12:
        warns.append(f"makeup {makeup}dB كبير — بوابة الذروة ستفحص القصّ بعدًا")
    if atk < 1:
        warns.append("attack <1ms — تشويه على الترددات المنخفضة محتمل")
    f = (f"acompressor=threshold={_db_to_lin(th):.6f}:ratio={ratio}"
         f":attack={atk}:release={rel}:makeup={_db_to_lin(makeup):.4f}"
         f":knee={knee}:detection=rms")
    return [f], warns


def deesser_filter(cfg):
    """{'intensity':0..1,'max':0..1,'freq':0..1} — f موقع نطاق السين."""
    if not cfg:
        return [], []
    inten = float(cfg.get("intensity", 0.4))
    mx = float(cfg.get("max", 0.5))
    freq = float(cfg.get("freq", 0.5))
    for name, v in (("intensity", inten), ("max", mx), ("freq", freq)):
        if not (0 <= v <= 1):
            raise Reject(f"de-esser {name} خارج 0..1: {v}")
    warns = []
    if inten > 0.8:
        warns.append(f"de-esser intensity {inten} — لثغة/صفير ميت محتمل")
    if inten == 0:
        return [], warns
    return [f"deesser=i={inten}:m={mx}:f={freq}"], warns


def gate_filter(cfg):
    """بوابة صوت: {'threshold_db','ratio','attack_ms','release_ms','range_db'}"""
    if not cfg:
        return [], []
    th = float(cfg.get("threshold_db", -45))
    ratio = float(cfg.get("ratio", 4))
    atk = float(cfg.get("attack_ms", 5))
    rel = float(cfg.get("release_ms", 200))
    rng = float(cfg.get("range_db", -24))     # أقصى خفض تحت العتبة
    if not (-80 <= th <= 0):
        raise Reject(f"gate threshold خارج -80..0dB: {th}")
    if not (1 <= ratio <= 100):
        raise Reject(f"gate ratio خارج 1..100: {ratio}")
    if not (-60 <= rng <= 0):
        raise Reject(f"gate range خارج -60..0dB: {rng}")
    warns = []
    if th > -25:
        warns.append(f"gate threshold {th}dB عالٍ — قد يقطع بدايات الكلمات الهادئة")
    f = (f"agate=threshold={_db_to_lin(th):.6f}:ratio={ratio}:attack={atk}"
         f":release={rel}:range={_db_to_lin(rng):.6f}:detection=rms")
    return [f], warns


def measure_audio(path):
    """قياس LUFS متكامل + ذروة حقيقية (loudnorm تحليلي) + ذروة عيّنة
    (volumedetect). صمت كامل يرجع None بدل رقم مضلّل."""
    if not os.path.isfile(path):
        raise Reject(f"ملف صوت غير موجود: {path}")
    p = _run([FFMPEG, "-v", "info", "-i", path, "-vn",
              "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    err = p.stderr.decode("utf-8", "replace")
    m = re.search(r"\{\s*\"input_i\".*?\}", err, re.S)
    if not m:
        raise RuntimeError("تعذر قراءة قياس loudnorm")
    d = json.loads(m.group(0))
    lufs = float(d["input_i"])
    tp = float(d["input_tp"])
    p2 = _run([FFMPEG, "-v", "info", "-i", path, "-vn",
               "-af", "volumedetect", "-f", "null", "-"])
    mv = re.search(r"max_volume:\s*(-?[\d.]+) dB",
                   p2.stderr.decode("utf-8", "replace"))
    silent = lufs <= -70
    return {"lufs": None if silent else round(lufs, 2),
            "true_peak_dbtp": None if silent else round(tp, 2),
            "lra": round(float(d["input_lra"]), 2),
            "sample_peak_db": float(mv.group(1)) if mv else None,
            "silent": silent}


def audio_gate(before, after, target_lufs=None, max_tp=-1.0, lufs_tol=1.5):
    """بوابة جودة بعد الميكس: ترجع (ناجح؟, ملاحظات). القصّ فشل صريح."""
    notes, ok = [], True
    if after["silent"]:
        return False, ["الناتج صامت — فشل بوابة"]
    if after["true_peak_dbtp"] is not None and after["true_peak_dbtp"] > max_tp:
        ok = False
        notes.append(f"ذروة حقيقية {after['true_peak_dbtp']}dBTP فوق الحد "
                     f"{max_tp} — قصّ/تشويه عند الترميز")
    if after["sample_peak_db"] is not None and after["sample_peak_db"] >= 0:
        ok = False
        notes.append(f"ذروة عيّنة {after['sample_peak_db']}dB — قصّ رقمي")
    if target_lufs is not None and after["lufs"] is not None:
        dev = after["lufs"] - target_lufs
        if abs(dev) > lufs_tol:
            ok = False
            notes.append(f"LUFS {after['lufs']} بعيد عن الهدف {target_lufs} "
                         f"بـ{dev:+.2f} (سماح ±{lufs_tol})")
    if before["lufs"] is not None and after["lufs"] is not None:
        notes.append(f"LUFS {before['lufs']} ← {after['lufs']} "
                     f"({after['lufs']-before['lufs']:+.2f})، ذروة "
                     f"{before['true_peak_dbtp']} ← {after['true_peak_dbtp']}dBTP")
    return ok, notes


def build_mix_chain(eq=None, compressor=None, deesser=None, gate=None,
                    limiter_db=None):
    """ترتيب السلسلة: gate ← EQ ← de-esser ← compressor ← limiter.
    يرجع (سلسلة فلتر, تحذيرات)."""
    parts, warns = [], []
    for fn, cfg in ((gate_filter, gate), (eq_filter, eq),
                    (deesser_filter, deesser), (compressor_filter, compressor)):
        p, w = fn(cfg)
        parts += p
        warns += w
    if limiter_db is not None:
        if not (-12 <= limiter_db <= 0):
            raise Reject(f"limiter خارج -12..0dB: {limiter_db}")
        parts.append(f"alimiter=limit={_db_to_lin(limiter_db):.4f}")
    return ",".join(parts), warns


def mix_audio(src, dst, eq=None, compressor=None, deesser=None, gate=None,
              target_lufs=None, max_tp=-1.0, limiter_db=None):
    """ميكس كامل مع قياس قبل/بعد وبوابة. target_lufs يضيف loudnorm
    بمرورين (قياس ثم تطبيق خطي) بعد السلسلة. الناتج يُكتب دائمًا،
    وgate_ok يعلن الحكم — لا إخفاء للفشل."""
    chain, warns = build_mix_chain(eq, compressor, deesser, gate, limiter_db)
    before = measure_audio(src)
    if before["silent"]:
        raise Reject("الإدخال صامت — لا ميكس على صمت")
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    tmp = None
    try:
        if target_lufs is not None:
            if not (-40 <= target_lufs <= -5):
                raise Reject(f"target_lufs خارج -40..-5: {target_lufs}")
            fd, tmp = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            _run([FFMPEG, "-y", "-v", "error", "-i", src, "-vn"]
                 + (["-af", chain] if chain else [])
                 + ["-c:a", "pcm_s16le", tmp])
            mid = measure_audio(tmp)
            ln = (f"loudnorm=I={target_lufs}:TP={max_tp}:LRA=11"
                  f":measured_I={mid['lufs']}:measured_TP={mid['true_peak_dbtp']}"
                  f":measured_LRA={mid['lra']}:linear=true")
            _run([FFMPEG, "-y", "-v", "error", "-i", tmp, "-vn", "-af", ln,
                  "-ar", "48000", dst])
        else:
            _run([FFMPEG, "-y", "-v", "error", "-i", src, "-vn"]
                 + (["-af", chain] if chain else [])
                 + (["-c:a", "pcm_s16le"] if dst.lower().endswith(".wav") else [])
                 + [dst])
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
    after = measure_audio(dst)
    ok, notes = audio_gate(before, after, target_lufs, max_tp)
    return {"chain": chain or "(بلا معالجة)", "warnings": warns,
            "before": before, "after": after,
            "gate_ok": ok, "gate_notes": notes, "output": dst}


# ============================================================ اختبار ذاتي
def _write_ppm(path, w, h, fn):
    with open(path, "wb") as f:
        f.write(f"P6\n{w} {h}\n255\n".encode())
        f.write(bytes(v for y in range(h) for x in range(w) for v in fn(x, y)))


def _region_mean(path, x0, x1):
    raw, w, h = _decode_frame(path)
    vals = [[], [], []]
    for y in range(h):
        for x in range(x0, x1):
            i = (y * w + x) * 3
            for c in range(3):
                vals[c].append(raw[i + c])
    return [sum(v) / len(v) for v in vals]


def _write_wav(path, fn, dur=2.0, sr=48000):
    import wave as wavemod
    with wavemod.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(
            struct.pack("<h", max(-32767, min(32767, int(32767 * fn(i / sr)))))
            for i in range(int(sr * dur))))


def _read_wav(path):
    import wave as wavemod
    with wavemod.open(path) as w:
        n, sr = w.getnframes(), w.getframerate()
        data = struct.unpack("<%dh" % n, w.readframes(n))
    return [v / 32768 for v in data], sr


def _goertzel(x, freq, sr=48000):
    w = 2 * math.pi * freq / sr
    c = 2 * math.cos(w)
    s0 = s1 = s2 = 0.0
    for v in x:
        s0 = v + c * s1 - s2
        s2, s1 = s1, s0
    return math.sqrt(max(0.0, s1 * s1 + s2 * s2 - c * s1 * s2)) / len(x) * 2


def _rms_db(x):
    return 20 * math.log10(math.sqrt(sum(v * v for v in x) / len(x)) + 1e-12)


def self_test(verbose=True):
    """عينات مركّبة تثبت أثر كل أداة رقميًا ورفض/تحذير الضار."""
    results = []

    def check(name, ok, detail):
        results.append({"test": name, "ok": bool(ok), "detail": detail})
        if verbose:
            print(f"{'✓' if ok else '✗'} {name}: {detail}")

    def rejects(name, fn):
        try:
            fn()
            check(name, False, "لم يُرفض!")
        except Reject as e:
            check(name, True, f"رُفض: {e}")

    with tempfile.TemporaryDirectory(prefix="color-mix-test-") as td:
        J = lambda n: os.path.join(td, n)
        # صورة: رمادي | أحمر | أخضر
        _write_ppm(J("patches.ppm"), 120, 40,
                   lambda x, y: (128, 128, 128) if x < 40 else
                                (200, 30, 30) if x < 80 else (30, 200, 30))
        # 1) منحنى: LUT + تطبيق فعلي
        lut = curve_lut([[0, 0], [0.5, 0.75], [1, 1]])
        check("curves LUT", abs(lut[128] - 191) <= 3 and lut[0] == 0 and lut[255] == 255,
              f"LUT[128]={lut[128]} (متوقع ~191)")
        apply_curves(J("patches.ppm"), J("curved.png"),
                     {"master": [[0, 0], [0.5, 0.75], [1, 1]]})
        g0 = _region_mean(J("patches.ppm"), 5, 35)[0]
        g1 = _region_mean(J("curved.png"), 5, 35)[0]
        check("curves تطبيق", g1 - g0 > 40, f"رمادي {g0:.0f} ← {g1:.0f}")
        ident = curve_lut([[0, 0], [1, 1]])
        check("curves هوية", ident == list(range(256)), "LUT هوية تام")
        rejects("curves x مكرر يُرفض",
                lambda: validate_curve_points([[0, 0], [0.5, 0.5], [0.5, 0.6], [1, 1]]))
        rejects("curves خارج [0,1] يُرفض",
                lambda: validate_curve_points([[0, 0], [1, 1.4]]))
        _, w_steep = validate_curve_points([[0, 0], [0.45, 0.1], [0.55, 0.9], [1, 1]])
        check("curves ميل حاد يُحذَّر", any("حاد" in x for x in w_steep), str(w_steep))
        # 2) HSL ثانوي: إطفاء الأحمر فقط
        apply_hsl_secondary(J("patches.ppm"), J("hsl.png"), "reds", saturation=-1.0)
        r_before = _region_mean(J("patches.ppm"), 45, 75)
        r_after = _region_mean(J("hsl.png"), 45, 75)
        gr_before = _region_mean(J("patches.ppm"), 85, 115)
        gr_after = _region_mean(J("hsl.png"), 85, 115)
        drop = (r_before[0] - r_before[1]) - (r_after[0] - r_after[1])
        green_shift = abs((gr_after[1] - gr_after[0]) - (gr_before[1] - gr_before[0]))
        check("HSL ثانوي أحمر", drop > 80 and green_shift < 20,
              f"تشبّع أحمر انخفض {drop:.0f}، أخضر تغيّر {green_shift:.0f} فقط")
        vf_hsl, w_hsl = hsl_filter(center_deg=15, width_deg=90, saturation=-0.5)
        check("HSL نطاق حر يُقرَّب بتحذير", "colors=ry" in vf_hsl and bool(w_hsl),
              f"{vf_hsl} | {w_hsl}")
        rejects("HSL saturation خارج يُرفض",
                lambda: hsl_filter("reds", saturation=-2))
        # 3) LUT .cube: تبديل R↔B + فحص + رفض التالف
        write_cube(J("swap.cube"), lambda r, g, b: (b, g, r), size=17)
        info = load_cube(J("swap.cube"))
        apply_lut(J("patches.ppm"), J("lut.png"), J("swap.cube"))
        red_now = _region_mean(J("lut.png"), 45, 75)
        check("LUT .cube تطبيق", info["size"] == 17 and red_now[2] > red_now[0] + 80,
              f"أحمر(200,30,30) ← ({red_now[0]:.0f},{red_now[1]:.0f},{red_now[2]:.0f})")
        with open(J("bad.cube"), "w") as f:
            f.write("LUT_3D_SIZE 4\n0 0 0\n1 1 1\n")
        rejects("LUT ناقص المدخلات يُرفض", lambda: load_cube(J("bad.cube")))
        with open(J("nan.cube"), "w") as f:
            f.write("LUT_3D_SIZE 2\n" + "nan 0 0\n" * 8)
        rejects("LUT NaN يُرفض", lambda: load_cube(J("nan.cube")))
        curves_to_cube({"master": [[0, 0], [0.5, 0.75], [1, 1]]}, J("c.cube"), size=17)
        check("curves ← .cube", load_cube(J("c.cube"))["entries"] == 4913,
              "17³=4913 مدخلًا صالحًا")
        # 4) سكوبس: نصف أسود نصف أبيض
        _write_ppm(J("bw.ppm"), 64, 64,
                   lambda x, y: (0, 0, 0) if x < 32 else (255, 255, 255))
        sc = scopes(J("bw.ppm"))
        check("scopes histogram/waveform",
              abs(sc["luma"]["mean"] - 127.5) < 2
              and abs(sc["luma"]["clip_black_pct"] - 50) < 1
              and abs(sc["luma"]["clip_white_pct"] - 50) < 1
              and sc["waveform_columns"][0]["mean"] < 2
              and sc["waveform_columns"][-1]["mean"] > 253,
              f"mean={sc['luma']['mean']} قصّ أسود/أبيض "
              f"{sc['luma']['clip_black_pct']}%/{sc['luma']['clip_white_pct']}% "
              f"wave أول/آخر {sc['waveform_columns'][0]['mean']}/"
              f"{sc['waveform_columns'][-1]['mean']}")
        # 5) EQ: رفع 3kHz نسبةً إلى 100Hz
        _write_wav(J("eq.wav"),
                   lambda t: 0.3 * math.sin(2 * math.pi * 100 * t)
                             + 0.3 * math.sin(2 * math.pi * 3000 * t), dur=1.0)
        mix_audio(J("eq.wav"), J("eq_o.wav"),
                  eq=[{"freq": 3000, "q": 1.0, "gain": 12}])
        a, _ = _read_wav(J("eq.wav")); b, _ = _read_wav(J("eq_o.wav"))
        ratio0 = _goertzel(a, 3000) / _goertzel(a, 100)
        ratio1 = _goertzel(b, 3000) / _goertzel(b, 100)
        check("EQ بارامتري", ratio1 > ratio0 * 2.5,
              f"نسبة 3k/100Hz {ratio0:.2f} ← {ratio1:.2f}")
        rejects("EQ gain +40 يُرفض", lambda: eq_filter([{"freq": 1000, "gain": 40}]))
        rejects("EQ freq 5Hz يُرفض", lambda: eq_filter([{"freq": 5, "gain": 3}]))
        # 6) Compressor: تقليص المدى الديناميكي
        _write_wav(J("comp.wav"),
                   lambda t: (0.9 if t < 1 else 0.05) * math.sin(2 * math.pi * 440 * t))
        mix_audio(J("comp.wav"), J("comp_o.wav"),
                  compressor={"threshold_db": -20, "ratio": 10,
                              "attack_ms": 5, "release_ms": 100, "makeup_db": 6})
        dyn = []
        for p in (J("comp.wav"), J("comp_o.wav")):
            x, _ = _read_wav(p)
            dyn.append(_rms_db(x[4800:48000]) - _rms_db(x[52800:96000]))
        check("compressor", dyn[0] - dyn[1] > 6,
              f"مدى ديناميكي {dyn[0]:.1f}dB ← {dyn[1]:.1f}dB")
        rejects("compressor ratio 100 يُرفض",
                lambda: compressor_filter({"ratio": 100}))
        # 7) De-esser: خفض HF نسبةً إلى LF
        _write_wav(J("de.wav"),
                   lambda t: 0.3 * math.sin(2 * math.pi * 300 * t)
                             + (0.35 * math.sin(2 * math.pi * 7000 * t)
                                if (t % 0.5) < 0.25 else 0))
        mix_audio(J("de.wav"), J("de_o.wav"),
                  deesser={"intensity": 0.7, "max": 0.5, "freq": 0.5})
        a, _ = _read_wav(J("de.wav")); b, _ = _read_wav(J("de_o.wav"))
        hf0 = _goertzel(a, 7000) / _goertzel(a, 300)
        hf1 = _goertzel(b, 7000) / _goertzel(b, 300)
        check("de-esser", hf1 < hf0 * 0.5, f"HF/LF {hf0:.3f} ← {hf1:.3f}")
        _, w_de = deesser_filter({"intensity": 0.95})
        check("de-esser متطرف يُحذَّر", bool(w_de), str(w_de))
        # 8) بوابة صوت: خفض الهدوء تحت العتبة
        _write_wav(J("gate.wav"),
                   lambda t: (0.5 if t < 1 else 0.005) * math.sin(2 * math.pi * 440 * t))
        mix_audio(J("gate.wav"), J("gate_o.wav"),
                  gate={"threshold_db": -34, "ratio": 4, "range_db": -40})
        a, _ = _read_wav(J("gate.wav")); b, _ = _read_wav(J("gate_o.wav"))
        check("gate صوت", _rms_db(b[52800:96000]) < _rms_db(a[52800:96000]) - 6
              and abs(_rms_db(b[4800:48000]) - _rms_db(a[4800:48000])) < 2,
              f"هدوء {_rms_db(a[52800:96000]):.1f} ← {_rms_db(b[52800:96000]):.1f}dB، "
              f"عالٍ {_rms_db(a[4800:48000]):.1f} ← {_rms_db(b[4800:48000]):.1f}dB")
        # 9) LUFS/ذروة قبل/بعد + تطبيع + بوابة جودة
        _write_wav(J("voice.wav"),
                   lambda t: 0.2 * math.sin(2 * math.pi * 220 * t)
                             * (0.7 + 0.3 * math.sin(2 * math.pi * 2 * t)), dur=3.0)
        res = mix_audio(J("voice.wav"), J("voice_o.wav"), target_lufs=-14.0)
        check("LUFS قبل/بعد + بوابة",
              res["gate_ok"] and abs(res["after"]["lufs"] + 14) <= 1.5
              and res["after"]["true_peak_dbtp"] <= -1.0,
              f"{res['before']['lufs']} ← {res['after']['lufs']} LUFS، "
              f"ذروة {res['after']['true_peak_dbtp']}dBTP، بوابة={res['gate_ok']}")
        loud = mix_audio(J("voice.wav"), J("loud.wav"),
                         eq=[{"freq": 220, "q": 0.5, "gain": 18}],
                         compressor={"threshold_db": -30, "ratio": 4,
                                     "makeup_db": 24})
        check("بوابة ترفض القصّ", not loud["gate_ok"],
              f"ذروة {loud['after']['true_peak_dbtp']}dBTP — {loud['gate_notes']}")
        _write_wav(J("silence.wav"), lambda t: 0.0, dur=1.0)
        rejects("ميكس صمت يُرفض", lambda: mix_audio(J("silence.wav"), J("s_o.wav")))
    passed = sum(1 for r in results if r["ok"])
    if verbose:
        print(f"\n{passed}/{len(results)} اختبارًا ناجحًا")
    return {"passed": passed, "total": len(results), "results": results}


# ============================================================ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="تلوين وميكس Story Nox")
    ap.add_argument("--self-test", action="store_true", help="اختبارات ذاتية رقمية")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("منحنيات", aliases=["curves"])
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--points", required=True, help='"0,0 0.5,0.62 1,1"')
    p.add_argument("--channel", default="master", choices=CURVE_CHANNELS)
    p = sub.add_parser("hsl")
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--range", default="reds")
    p.add_argument("--hue", type=float, default=0.0)
    p.add_argument("--saturation", type=float, default=0.0)
    p.add_argument("--intensity", type=float, default=0.0)
    p = sub.add_parser("lut")
    p.add_argument("src"); p.add_argument("dst"); p.add_argument("cube")
    p.add_argument("--strength", type=float, default=1.0)
    p = sub.add_parser("سكوبس", aliases=["scopes"])
    p.add_argument("src"); p.add_argument("--at", type=float, default=0.0)
    p = sub.add_parser("ميكس", aliases=["mix"])
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--config", required=True,
                   help='JSON: {"eq":[...],"compressor":{...},"deesser":{...},'
                        '"gate":{...},"target_lufs":-14}')
    p = sub.add_parser("قياس", aliases=["measure"])
    p.add_argument("src")
    args = ap.parse_args(argv)
    try:
        if args.self_test:
            r = self_test()
            return 0 if r["passed"] == r["total"] else 1
        if args.cmd in ("منحنيات", "curves"):
            pts = [[float(v) for v in tok.split(",")]
                   for tok in args.points.split()]
            out = apply_curves(args.src, args.dst, {args.channel: pts})
        elif args.cmd == "hsl":
            out = apply_hsl_secondary(args.src, args.dst, args.range,
                                      hue_shift=args.hue,
                                      saturation=args.saturation,
                                      intensity=args.intensity)
        elif args.cmd == "lut":
            out = apply_lut(args.src, args.dst, args.cube, strength=args.strength)
        elif args.cmd in ("سكوبس", "scopes"):
            out = scopes(args.src, at=args.at)
        elif args.cmd in ("ميكس", "mix"):
            with open(args.config, encoding="utf-8") as f:
                cfg = json.load(f)
            out = mix_audio(args.src, args.dst, **cfg)
            print(json.dumps(out, ensure_ascii=False, indent=1))
            return 0 if out["gate_ok"] else 1
        elif args.cmd in ("قياس", "measure"):
            out = measure_audio(args.src)
        else:
            ap.print_help()
            return 2
    except Reject as e:
        print(f"مرفوض: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        r = self_test()
        sys.exit(0 if r["passed"] == r["total"] else 1)
    sys.exit(main())
