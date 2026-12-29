#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Transform/Crop/Keyframe للتصدير (opt-in، مطفأ افتراضيًا).

يطابق رياضيات المعاينة القائمة حرفيًا:
- Edit Inspector: translate(posX%,posY%) rotate(rotation+gfxRot)
  scale(zoomX/100*gfxScale/100*flipH, zoomY/100*gfxScale/100*flipV)
  بأصل Anchor، وclip-path inset(cropT% cropR% cropB% cropL%).
- Keyframes: scale/rotation/opacity تكتب منزلقات الجرافيك،
  وscaleX/scaleY (10-400، افتراضي 100) تكتبان Zoom X/Y في
  (المتغير منهما إعادة عيّنة geq على قماش ثابت المقاس لأن
  scale eval=frame الأنيسوتروبي يغيّر DAR فيعيد ffmpeg تهيئة
  الغراف ويسقط إطارات — مقاس 10←7؛ geq بطيء وأقرب جار معلن،
  والثابت scale عادي)
  Inspector فتحلّان محل الثابت وتُضربان في scale scalar القديم
  (توافق خلفي بلا فقد: scale وحده كما كان حرفيًا، ومعهما
  الفعّال X=scaleX×scale/100 وY=scaleY×scale/100 فلا يضيع
  تباين X/Y)، وpositionX/Y وcropL/R/T/B وanchorX/Y تكتب حقول Inspector
  (فلا تُجمع مرتين؛ المسار يحل محل القيمة الثابتة)،
  والاستيفاء linear/hold/easeIn/easeOut/easeInOut كما في
  KeyframeEditorLogic.valueAt، والزمن نسبي للكليب + clip_start.
  حدود المسارات الجديدة كحقولها: crop ‏[0,45] افتراضي 0،
  وanchor ‏[0,100] افتراضي 50، وscaleX/Y ‏[10,400] افتراضي 100.
  Bypass يتجاهل scaleX/Y كحقول Zoom نفسها بتحذير معلن.
- Inspector مطفأ (Bypass): pos/zoom/rotation/crop/anchor تُتجاهل
  كما في transformOf (ومسارات position/crop/anchor معها، بتحذير
  معلن)، وتبقى gfx/keyframe scale/rotation/opacity فقط.

التنفيذ: crop محلي ثم scale(eval=frame) ثم rotate ثم overlay على
خلفية سوداء بمقاس البرنامج نفسه، x/y بتعبير لكل فريم يحمل حساب
المركز حول Anchor (المتحرك أيضًا). Crop المتحرك فعليًا (قيم غير
ثابتة) قناع alpha بـgeq على قماش كامل المقاس لأن crop في ffmpeg
لا يعيد تقييم تعبيره لكل فريم (بطيء كالشفافية المتحركة، معلن،
وتقريبه بكسل واحد عند الحافة)؛ ومسار Crop ثابت القيمة يبقى
crop فيزيائيًا كالثابت. الشفافية الثابتة colorchannelmixer،
والمتحركة geq (بطيء، معلن). محايد/مطفأ = بلا ملفات
والمسار القائم حرفيًا. رفض مسمّى قبل أي رندر وصفر ناتج، وإحلال
ذري بلا كتابة فوق قائم، والصوت منسوخ.

Composite Blend Mode (opt-in): الأوضاع الستة عشر التي تعرضها
الواجهة حرفيًا (EditInspectorLogic.MODES في برنامج.py) لا غيرها،
والمجهول مرفوض مسمّى صفر ناتج. المزج ضد خلفية سوداء معلنة —
خلفية Program في المعاينة وخلفية overlay هنا — لا ضد طبقة أسفل
(لا طبقات في تمريرة برنامج كامل)، فالناتج بصيغة W3C
Compositing ‏co=αs·B(0,Cs) حيث αs شفافية العنصر بعد
Transform/Crop/Opacity وCs لونه sRGB. ضد أسود تنهار صيغ CSS
mix-blend-mode رياضيًا بلا تقريب صيغة: screen/lighten/
difference/exclusion هوية B=Cs (فلا مرحلة مزج أصلًا، وoverlay
الألفا القائم هو الناتج حرفيًا)، وmultiply/overlay/soft-light/
darken/color-dodge/color-burn/hue/saturation/color أسود B=0،
وhard-light ‏B=max(0,2Cs-1) لكل قناة، وluminosity رمادي
B=Lum(Cs)=0.3R+0.59G+0.11B بمعاملات W3C. الأوضاع غير الهوية
تُنفَّذ geq على RGBA كامل المدى (تحويل بمصفوفة/مدى المصدر
الموسومين، وغيابهما افتراض bt709/tv بتحذير مسمّى في التقرير،
والألفا محفوظة بلا premultiply فتضربها overlay بعد المزج كما
الصيغة) ثم عودة yuva420p محدود المدى موسوم. حدود معلنة: geq
بطيء (تعبير لكل بكسل)، والتقريب الوحيد تكميم 8-بت وتحويل
YUV↔RGB وx264، وأوليات اللون (primaries) لا تُحوَّل gamut —
المصفوفة فقط كالوحدات الشقيقة — وHDR ‏(PQ/HLG) مرفوض مسمّى في
مسار المزج لأن صيغة المعاينة sRGB، وBypass يتجاهل Mode كما
blendOf في المعاينة بتحذير معلن. normal+بقية محايدة هوية بلا
ملفات والمسار القائم حرفيًا؛ وضع غير normal وحده مطبق (إعادة
ترميز) ولو كان هوية/أسود ضد الأسود.

لكل كليب في نافذته (الصيغة الجديدة): ‏{clips:[{clip,start,end,
inspector,keyframes}],gfx:{scale,rot,opacity}} — ‏inspector
وكي فريم كل كليب داخل [start,end] فقط (زمن الكي فريم نسبي
لبدايته)، وgfx عالمي كما المعاينة، وخارج النوافذ gfx وحده أو
هوية، وBlend ضد الأسود المعلن نفسه، وBypass لكل كليب بتحذير
مسبوق بمعرفه. التنفيذ تقسيم [0,المدة] عند حدود النوافذ بحدود
إطارات round(t*fps) ‏(trim+setpts) وغراف كل مقطع ثم concat
فيديو فقط والصوت copy من الأصل؛ حد غير مصطف يُقرّب بتحذير إن
الانزياح >1ms، وend متجاوز المدة يُقص بتحذير مسمّى. حدود
النوافذ قطع صلب افتراضيًا؛ crossfade_ms اختياري بجانب clips
فقط (0..500، غائب/صفر = الغراف القديم حرفيًا، وبغير clips
رفض مسمّى) يمزج كل مقطع كليب مرندر مع نسخته بلا كليب (gfx
العالمي وحده، أو الهوية إن كان محايدًا) بمنحنى smoothstep عند
حدّيه داخل النافذة (لا يمدّها ولا يغيّر المدة/الإطارات؛
متجاوران يمران بنسخة الفجوة عند الحد المشترك لا مزجًا مباشرًا
بين حالتيهما افتراضيًا، والمنحدر يُكمَّم لإطارات كاملة
round(crossfade_ms/1000*fps) بحد أدنى إطار واحد وبحد أقصى
نصف طول المقطع، ومقطع الإطار الواحد يبقى قطعًا صلبًا؛ المزج
alpha فوق نسخة الفجوة في yuv420p بعيّنة مركز الإطار، ومقاطع
الفجوة نفسها بلا منحدر لأنها الأساس المستمر).
crossfade_adjacent اختياري بجانب clips فقط (bool صريح، غائب/
False = الغراف والحمولة القائمان حرفيًا بلا مفتاح جديد في
الخطة/التقرير، وغير bool مرفوض مسمّى) يحوّل الحد المشترك بين
نافذتين متجاورتين (نهاية واحدة = بداية التالية) إلى مزج
smoothstep مباشر بين درجتي الكليبين حول الحد بلا مرور بنسخة
الفجوة/الهوية: منطقة المزج منحدرا الطرفين معًا
(‏ramp كل طرف كما أعلاه، فالمجموع حول الحد) وعيّنة مركز
الإطار، ودرجة الجار تُرندر على مقطع الطرف الآخر بكي فريم
مثبّت عند أول/آخر قيمة خارج نافذته (كما valueAt)، والطرفان
الخارجيان يبقيان منحدر نسخة الفجوة كما كانا، وسلسلة متجاورة
تمزج كل حد على حدة بتركيب متتابع بلا هوية، وكليب هويته
مطلقة داخل زوج متجاور يُرندر قسرًا ليشارك في المزج. يشترط
crossfade_ms>0 ووجود زوج متجاور واحد على الأقل وإلا رفض
مسمّى صفر ناتج، وزوج مقطعاه إطار واحد لكل منهما (لا إطارات
منحدر) رفض مسمّى صفر ناتج؛ حدود غير متجاورة تبقى منحدر
فجوة كما كانت. المدة/عدد الإطارات بلا تغيير، والإحلال ذري
والصوت copy كما المسار القائم، والتقرير عند التفعيل فقط
يحمل crossfade_adjacent وadjacent_pairs. رفض مسمّى
قبل أي رندر وصفر ناتج: خلط clips مع مفاتيح الصيغة القديمة،
مفاتيح مجهولة، start>=end/غير منتهٍ/سالب، نوافذ متداخلة
(التجاور مسموح)، معرف مكرر، أكثر من 64 كليبًا، start بعد مدة
البرنامج، HDR مع Blend فعال. الصيغة القديمة {clip,inspector,
keyframes,gfx,clip_start} تبقى مقبولة بسلوكها الحرفي (حالة
الكليب المحدد على البرنامج كاملًا) مع تحذير معلن. الكل محايد
= applied=False بلا ملفات والمفتاح مطفأ = null والمسار القائم
حرفيًا.
"""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json

import json
import math
import os
import subprocess
import sys
import tempfile

RANGES = {"posX": (-100, 100, 0), "posY": (-100, 100, 0),
          "zoomX": (10, 400, 100), "zoomY": (10, 400, 100),
          "rotation": (-180, 180, 0), "anchorX": (0, 100, 50),
          "anchorY": (0, 100, 50), "cropL": (0, 45, 0),
          "cropR": (0, 45, 0), "cropT": (0, 45, 0),
          "cropB": (0, 45, 0), "opacity": (0, 100, 100)}
KF_RANGES = {"scale": (50, 200, 100), "scaleX": (10, 400, 100),
             "scaleY": (10, 400, 100), "rotation": (-45, 45, 0),
             "opacity": (0, 100, 100), "positionX": (-100, 100, 0),
             "positionY": (-100, 100, 0),
             "cropL": (0, 45, 0), "cropR": (0, 45, 0),
             "cropT": (0, 45, 0), "cropB": (0, 45, 0),
             "anchorX": (0, 100, 50), "anchorY": (0, 100, 50)}
CROP_SIDES = ("cropL", "cropR", "cropT", "cropB")
INTERPS = ("linear", "hold", "easeIn", "easeOut", "easeInOut")
MAX_KF = 200
# أوضاع Composite كما تعرضها الواجهة حرفيًا
# (EditInspectorLogic.MODES في برنامج.py) — لا أوضاع مخترعة
MODES = ("normal", "screen", "multiply", "overlay", "soft-light",
         "hard-light", "lighten", "darken", "difference",
         "exclusion", "color-dodge", "color-burn", "hue",
         "saturation", "color", "luminosity")
# ضد خلفية سوداء Cb=0 تنهار صيغ W3C mix-blend-mode إلى:
_BLEND_IDENTITY = ("screen", "lighten", "difference", "exclusion")
_BLEND_BLACK = ("multiply", "overlay", "soft-light", "darken",
                "color-dodge", "color-burn", "hue", "saturation",
                "color")
_BLEND_FORMULA = {
    "normal": "B=Cs (بلا مزج)",
    "screen": "1-(1-0)(1-Cs)=Cs هوية ضد أسود",
    "multiply": "0·Cs=0 أسود",
    "overlay": "Cb≤.5 ← 2·0·Cs=0 أسود",
    "soft-light": "Cb=0 ← 0 أسود بصيغة W3C",
    "hard-light": "max(0,2Cs-1) لكل قناة",
    "lighten": "max(0,Cs)=Cs هوية ضد أسود",
    "darken": "min(0,Cs)=0 أسود",
    "difference": "|0-Cs|=Cs هوية ضد أسود",
    "exclusion": "0+Cs-0=Cs هوية ضد أسود",
    "color-dodge": "Cb=0 ← 0 أسود بصيغة W3C",
    "color-burn": "1-min(1,1/Cs)=0 أسود",
    "hue": "SetLum(SetSat(Cs,0),0)=0 أسود",
    "saturation": "SetLum(SetSat(0,Sat(Cs)),0)=0 أسود",
    "color": "SetLum(Cs,0)+ClipColor=0 أسود",
    "luminosity": "رمادي Lum(Cs)=0.3R+0.59G+0.11B",
}
_MATRIX = {"bt709": "bt709", "bt470bg": "bt601",
           "smpte170m": "bt601", "bt601": "bt601",
           "smpte240m": "smpte240", "fcc": "fcc",
           "bt2020nc": "bt2020", "bt2020c": "bt2020"}
_HDR_TRC = ("smpte2084", "arib-std-b67")


def blend_over_black(mode, r, g, b):
    """B(0,Cs) بصيغة W3C mix-blend-mode — مدخل/مخرج 0..1.

    الناتج النهائي co=αs·B(0,Cs) (خلفية سوداء معتمة αb=1)؛
    ضرب αs تتولاه overlay الألفا بعد مرحلة المزج.
    """
    if mode not in MODES:
        raise ValueError(f"transform: Composite Mode مجهول {mode!r}")
    if mode == "normal" or mode in _BLEND_IDENTITY:
        return (r, g, b)
    if mode in _BLEND_BLACK:
        return (0.0, 0.0, 0.0)
    if mode == "hard-light":
        return tuple(max(0.0, 2 * c - 1) for c in (r, g, b))
    lum = 0.3 * r + 0.59 * g + 0.11 * b  # luminosity
    return (lum, lum, lum)


def _blend_stage(mode, color):
    """مرحلة geq RGBA للمزج ضد أسود، أو None للهوية/normal.

    تحويل YUV→RGBA كامل المدى بمصفوفة/مدى المصدر، geq بصيغة
    B(0,Cs) مع حفظ الألفا، ثم عودة yuva420p محدود المدى.
    """
    if mode == "normal" or mode in _BLEND_IDENTITY:
        return None
    if mode in _BLEND_BLACK:
        exprs = ("0", "0", "0")
    elif mode == "hard-light":
        exprs = tuple(f"max(0,2*{c}(X,Y)-255)" for c in "rgb")
    else:  # luminosity
        lum = "(0.3*r(X,Y)+0.59*g(X,Y)+0.11*b(X,Y))"
        exprs = (lum, lum, lum)
    geq = ("geq=" + ":".join(f"{c}='{e}'"
                             for c, e in zip("rgb", exprs))
           + ":a='alpha(X,Y)'").replace(",", r"\,")
    flags = "flags=accurate_rnd+full_chroma_int"
    return (f"scale=in_color_matrix={color['matrix']}"
            f":in_range={color['range']}"
            f":out_color_matrix={color['matrix']}"
            f":out_range=pc:{flags},format=rgba,{geq},"
            f"scale=in_range=pc:out_range=tv"
            f":out_color_matrix={color['matrix']}:{flags},"
            "format=yuva420p")


def _num(v, name, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"transform: {name} ليست رقمًا ({v!r})")
    v = float(v)
    if not math.isfinite(v):
        raise ValueError(f"transform: {name} غير منتهية")
    if v < lo or v > hi:
        raise ValueError(f"transform: {name}={v} خارج [{lo},{hi}]")
    return v


def _track(prop, arr):
    if arr is None:
        return []
    if not isinstance(arr, list):
        raise ValueError(f"transform: مسار {prop} ليس قائمة")
    if len(arr) > MAX_KF:
        raise ValueError(f"transform: مسار {prop} فوق {MAX_KF} كي فريم")
    lo, hi, _ = KF_RANGES[prop]
    out, seen = [], {}
    for k in arr:
        if not isinstance(k, dict):
            raise ValueError(f"transform: كي فريم {prop} ليس كائنًا")
        extra = set(k) - {"t", "v", "interp"}
        if extra:
            raise ValueError(
                f"transform: كي فريم {prop} مفاتيح مجهولة {sorted(extra)}")
        t = _num(k.get("t"), f"{prop}.t", 0, 3600)
        v = _num(k.get("v"), f"{prop}.v", lo, hi)
        interp = k.get("interp", "linear")
        if interp not in INTERPS:
            raise ValueError(f"transform: interp مجهول {interp!r}")
        kf = {"t": round(t, 3), "v": round(v, 3), "interp": interp}
        if kf["t"] in seen:
            out[seen[kf["t"]]] = kf
        else:
            seen[kf["t"]] = len(out)
            out.append(kf)
    out.sort(key=lambda k: k["t"])
    return out


def _ease_expr(name, u):
    if name == "hold":
        return f"if(gte({u},1),1,0)"
    if name == "easeIn":
        return f"pow({u},3)"
    if name == "easeOut":
        return f"(1-pow(1-{u},3))"
    if name == "easeInOut":
        return (f"if(lt({u},0.5),4*pow({u},3),"
                f"1-pow(-2*{u}+2,3)/2)")
    return u


def track_expr(track, offset, default, var='t'):
    """تعبير ffmpeg لقيمة المسار عند t (ثوانٍ برنامج)، أو ثابت."""
    if not track:
        return _f(default)
    if len(track) == 1:
        return _f(track[0]["v"])
    expr = _f(track[-1]["v"])
    for a, b in reversed(list(zip(track, track[1:]))):
        ta, tb = a["t"] + offset, b["t"] + offset
        u = f"(({var}-{_f(ta)})/{_f(max(tb - ta, 1e-6))})"
        seg = (f"({_f(a['v'])}+({_f(b['v'])}-{_f(a['v'])})*"
               f"{_ease_expr(a['interp'], u)})")
        expr = f"if(lt({var},{_f(tb)}),{seg},{expr})"
    return f"if(lt({var},{_f(track[0]['t'] + offset)}),{_f(track[0]['v'])},{expr})"


def track_value(track, t, default):
    """نفس valueAt في JS — للهوية والاختبار."""
    if not track:
        return default
    if t <= track[0]["t"]:
        return track[0]["v"]
    if t >= track[-1]["t"]:
        return track[-1]["v"]
    for a, b in zip(track, track[1:]):
        if a["t"] <= t <= b["t"]:
            u = (t - a["t"]) / max(b["t"] - a["t"], 1e-6)
            if a["interp"] == "hold":
                e = 1.0 if u >= 1 else 0.0
            elif a["interp"] == "easeIn":
                e = u ** 3
            elif a["interp"] == "easeOut":
                e = 1 - (1 - u) ** 3
            elif a["interp"] == "easeInOut":
                e = 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
            else:
                e = u
            return round(a["v"] + (b["v"] - a["v"]) * e, 3)
    return track[-1]["v"]


def _const(track):
    """قيمة المسار إن كانت ثابتة عبر كل كي فريماته، وإلا None."""
    if track and all(k["v"] == track[0]["v"] for k in track):
        return track[0]["v"]
    return None


def _f(v):
    s = f"{float(v):.6f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


MAX_CLIPS = 64


def _parse_gfx(gfx):
    gfx = gfx or {}
    if not isinstance(gfx, dict) or set(gfx) - {"scale", "rot",
                                                "rotation", "opacity"}:
        raise ValueError("transform: gfx مفاتيح مجهولة")
    return {"scale": _num(gfx.get("scale", 100), "gfx.scale", 50, 200),
            "rot": _num(gfx.get("rot", gfx.get("rotation", 0)),
                        "gfx.rot", -45, 45),
            "opacity": _num(gfx.get("opacity", 100), "gfx.opacity",
                            0, 100)}


def _single_plan(inspector, keyframes, gfx, clip_start,
                 warn_prefix=""):
    """قلب الخطة لحالة واحدة (كليب أو برنامج قديم) بلا تغيير سلوك."""
    ins = inspector or {}
    if not isinstance(ins, dict):
        raise ValueError("transform: inspector ليست كائنًا")
    extra = set(ins) - set(RANGES) - {"enabled", "flipH", "flipV",
                                      "linkZoom", "mode"}
    if extra:
        raise ValueError(f"transform: inspector مفاتيح {sorted(extra)}")
    mode = ins.get("mode", "normal")
    if mode not in MODES:
        raise ValueError(
            f"transform: Composite Mode={mode!r} مجهول مرفوض "
            f"للتصدير — الأوضاع المعروضة في الواجهة فقط: "
            f"{', '.join(MODES)}")
    st = {k: _num(ins.get(k, d), k, lo, hi)
          for k, (lo, hi, d) in RANGES.items()}
    st["mode"] = mode
    st["enabled"] = ins.get("enabled", True) is not False
    st["flipH"] = bool(ins.get("flipH"))
    st["flipV"] = bool(ins.get("flipV"))
    g = _parse_gfx(gfx)
    kf = keyframes or {}
    if not isinstance(kf, dict) or set(kf) - {"enabled", "tracks"}:
        raise ValueError("transform: keyframes مفاتيح مجهولة")
    tracks_in = kf.get("tracks") or {}
    if not isinstance(tracks_in, dict) \
            or set(tracks_in) - set(KF_RANGES):
        raise ValueError("transform: tracks مفاتيح مجهولة")
    kf_on = kf.get("enabled", True) is not False
    tracks = {p: (_track(p, tracks_in.get(p)) if kf_on else [])
              for p in KF_RANGES}
    offset = _num(clip_start, "clip_start", 0, 86400)
    warnings = []
    if not st["enabled"] and mode != "normal":
        warnings.append(
            f"{warn_prefix}Inspector Bypass: Composite Mode={mode} لا يمزج "
            "المعاينة ولا التصدير (كما blendOf)")
    if not st["enabled"] and (tracks["positionX"]
                              or tracks["positionY"]):
        warnings.append(f"{warn_prefix}Inspector Bypass: "
                        "مسارا Position لا يحرّكان "
                        "المعاينة ولا التصدير (كما transformOf)")
    if not st["enabled"] and (tracks["scaleX"] or tracks["scaleY"]):
        warnings.append(f"{warn_prefix}Inspector Bypass: "
                        "مسارا Scale X/Y لا "
                        "يحرّكان المعاينة ولا التصدير (كحقول Zoom)")
    if not st["enabled"] and any(tracks[p] for p in
                                 CROP_SIDES + ("anchorX", "anchorY")):
        warnings.append(f"{warn_prefix}Inspector Bypass: "
                        "مسارات Crop/Anchor لا "
                        "تؤثر في المعاينة ولا التصدير "
                        "(كما transformOf)")
    # هوية؟
    ins_id = (not st["enabled"]) or (
        mode == "normal"
        and st["posX"] == 0 and st["posY"] == 0 and st["zoomX"] == 100
        and st["zoomY"] == 100 and st["rotation"] == 0
        and not st["flipH"] and not st["flipV"]
        and st["cropL"] == st["cropR"] == st["cropT"] == st["cropB"] == 0
        and st["opacity"] == 100)
    kf_id = all(all(k["v"] == KF_RANGES[p][2] for k in tracks[p])
                for p in tracks)
    gfx_id = g["scale"] == 100 and g["rot"] == 0 and g["opacity"] == 100
    # منزلق gfx يُستبدل بمساره إن وُجد، فهويته لا تهم عندها
    gfx_id = (gfx_id or bool(tracks["scale"] or tracks["rotation"]
                             or tracks["opacity"]))
    applied = not (ins_id and kf_id and gfx_id)
    blend_on = st["enabled"] and mode != "normal"
    return {"applied": applied, "identity": not applied,
            "inspector": st, "gfx": g, "tracks": tracks,
            "clip_start": offset, "warnings": warnings,
            "composite": {
                "mode": mode, "effective": blend_on,
                "backdrop": "black — خلفية سوداء معلنة (خلفية "
                            "Program/overlay)، لا طبقة أسفل",
                "formula": _BLEND_FORMULA[mode],
                "stage": ("geq-rgba" if blend_on
                          and mode not in _BLEND_IDENTITY
                          else "none-identity-over-black"
                          if blend_on else "none")},
            "standalone_reencode": True}


def transform_plan(spec):
    """خطة صارمة: غائب/مطفأ/محايد applied=False بلا ملفات.

    صيغة clips[] لكل كليب في نافذته، أو قديمة على البرنامج
    كاملًا بسلوكها الحرفي وتحذير معلن؛ الخلط رفض مسمّى.
    """
    if spec is None:
        return {"applied": False, "identity": True, "warnings": [],
                "clips": [], "legacy": False}
    if not isinstance(spec, dict):
        raise ValueError("transform: spec ليست كائنًا")
    if "clips" in spec:
        mixed = set(spec) & {"inspector", "keyframes",
                             "clip_start", "clip"}
        if mixed:
            raise ValueError(
                f"transform: خلط clips مع مفاتيح الصيغة القديمة "
                f"{sorted(mixed)} مرفوض — صيغة واحدة فقط")
        extra = set(spec) - {"clips", "gfx", "crossfade_ms",
                             "crossfade_adjacent"}
        if extra:
            raise ValueError(
                f"transform: مفاتيح مجهولة {sorted(extra)}")
        xf_ms = spec.get("crossfade_ms", 0)
        if isinstance(xf_ms, bool) \
                or not isinstance(xf_ms, (int, float)):
            raise ValueError(
                f"transform: crossfade_ms ليست رقمًا: {xf_ms!r}")
        xf_ms = float(xf_ms)
        if not math.isfinite(xf_ms) or xf_ms < 0 or xf_ms > 500:
            raise ValueError(
                f"transform: crossfade_ms={xf_ms} خارج [0,500] "
                "مرفوضة")
        xf_adj = spec.get("crossfade_adjacent", False)
        if not isinstance(xf_adj, bool):
            raise ValueError(
                f"transform: crossfade_adjacent ليست bool: "
                f"{xf_adj!r} مرفوضة — True/False صريحان فقط")
        if xf_adj and xf_ms <= 0:
            raise ValueError(
                "transform: crossfade_adjacent=True بلا "
                "crossfade_ms>0 مرفوضة — طول المنحدر من "
                "crossfade_ms ولا طول افتراضي مفروض")
        clips_in = spec["clips"]
        if not isinstance(clips_in, list):
            raise ValueError("transform: clips ليست قائمة")
        if len(clips_in) > MAX_CLIPS:
            raise ValueError(
                f"transform: {len(clips_in)} كليبًا فوق حد "
                f"{MAX_CLIPS} مرفوض")
        g = _parse_gfx(spec.get("gfx"))
        entries, seen, warnings = [], set(), []
        for i, c in enumerate(clips_in):
            if not isinstance(c, dict):
                raise ValueError(f"transform: clips[{i}] ليس كائنًا")
            cid = c.get("clip")
            extra = set(c) - {"clip", "start", "end", "inspector",
                              "keyframes"}
            if extra:
                raise ValueError(
                    f"transform: {cid or i}: مفاتيح كليب مجهولة "
                    f"{sorted(extra)}")
            if not isinstance(cid, str) or not cid.strip():
                raise ValueError(
                    f"transform: clips[{i}].clip معرف غائب/غير نصي")
            if cid in seen:
                raise ValueError(
                    f"transform: {cid}: معرف كليب مكرر مرفوض")
            seen.add(cid)
            if "start" not in c or "end" not in c:
                raise ValueError(
                    f"transform: {cid}: نافذة start/end غائبة")
            start = _num(c["start"], f"{cid}.start", 0, 86400)
            end = _num(c["end"], f"{cid}.end", 0, 86400)
            if start >= end:
                raise ValueError(
                    f"transform: {cid}: نافذة فارغة start={start} "
                    f">= end={end} مرفوضة")
            plan = _single_plan(c.get("inspector"),
                                c.get("keyframes"),
                                spec.get("gfx"), start,
                                warn_prefix=f"{cid}: ")
            entries.append({**plan, "clip": cid, "start": start,
                            "end": end})
            warnings += plan["warnings"]
        entries.sort(key=lambda e: e["start"])
        for a, b in zip(entries, entries[1:]):
            if b["start"] < a["end"] - 1e-6:
                raise ValueError(
                    f"transform: نوافذ متداخلة {a['clip']} "
                    f"[{a['start']},{a['end']}] و{b['clip']} "
                    f"[{b['start']},{b['end']}] مرفوضة "
                    "(التجاور مسموح)")
        adj_pairs = [[a["clip"], b["clip"]]
                     for a, b in zip(entries, entries[1:])
                     if abs(b["start"] - a["end"]) <= 1e-6]
        if xf_adj and not adj_pairs:
            raise ValueError(
                "transform: crossfade_adjacent=True بلا زوج "
                "نوافذ متجاور (نهاية كليب = بداية التالي) "
                "مرفوضة — لا حد مشترك يُمزج مباشرة")
        gap = _single_plan(None, None, spec.get("gfx"), 0)
        applied = gap["applied"] or any(e["applied"]
                                         for e in entries)
        modes = [e["composite"]["mode"] for e in entries
                 if e["composite"]["effective"]]
        composite = {
            "mode": (modes[0] if len(set(modes)) == 1
                     else "per-clip" if modes else "normal"),
            "modes": modes, "effective": bool(modes),
            "backdrop": "black — خلفية سوداء معلنة لكل كليب في "
                        "نافذته (خلفية Program/overlay)، "
                        "لا طبقة أسفل",
            "formula": "; ".join(
                f"{e['clip']}: {e['composite']['formula']}"
                for e in entries if e["composite"]["effective"])
            or _BLEND_FORMULA["normal"],
            "stage": ("geq-rgba" if any(
                e["composite"]["stage"] == "geq-rgba"
                for e in entries)
                else "none-identity-over-black" if modes
                else "none")}
        plan = {"applied": applied, "identity": not applied,
                "legacy": False, "clips": entries, "gfx": g,
                "crossfade_ms": xf_ms,
                "gap": gap, "warnings": warnings,
                "composite": composite,
                "standalone_reencode": True}
        if xf_adj:
            # غائب/False: لا مفتاح جديد — الحمولة القائمة حرفيًا
            plan["crossfade_adjacent"] = True
            plan["adjacent_pairs"] = adj_pairs
        return plan
    if "crossfade_ms" in spec or "crossfade_adjacent" in spec:
        _bad = ("crossfade_ms" if "crossfade_ms" in spec
                else "crossfade_adjacent")
        raise ValueError(
            f"transform: {_bad} بلا clips مرفوضة — حدود "
            "نوافذ per-clip فقط")
    extra = set(spec) - {"inspector", "keyframes", "gfx",
                         "clip_start", "clip"}
    if extra:
        raise ValueError(f"transform: مفاتيح مجهولة {sorted(extra)}")
    plan = _single_plan(spec.get("inspector"),
                        spec.get("keyframes"), spec.get("gfx"),
                        spec.get("clip_start", 0))
    plan["warnings"] = [
        "صيغة Transform قديمة مقبولة بسلوكها الحرفي: حالة "
        "الكليب المحدد على البرنامج كاملًا بزمن clip_start لا "
        "في نافذته — الصيغة الجديدة clips[] لكل كليب في نافذته"
    ] + plan["warnings"]
    plan["legacy"] = True
    plan["clips"] = []
    plan["clip"] = spec.get("clip")
    return plan


def filter_graph(plan, width, height, fps, duration, color=None,
                 in_label="[0:v]", out_label="[vout]",
                 overlay_shortest=False):
    """filter_complex: in_label -> out_label بمقاس البرنامج نفسه.

    الافتراضي [0:v]->[vout] ناتجه القديم حرفيًا؛ in/out لمقاطع
    نوافذ الكليبات، وoverlay_shortest يقص المقطع على إطاراته.
    color (مصفوفة/مدى المصدر) لمرحلة مزج Composite فقط؛ غيابه
    افتراض bt709/tv (apply_transform_file يمرر المقاس ويحذّر).
    """
    st, g, tr, off = (plan["inspector"], plan["gfx"],
                      plan["tracks"], plan["clip_start"])
    W, H = int(width), int(height)
    on = st["enabled"]
    # تعبيرات القيم الفعّالة عند t
    kf_scale = track_expr(tr["scale"], off, g["scale"])
    kf_rot = track_expr(tr["rotation"], off, g["rot"])
    kf_op = track_expr(tr["opacity"], off, g["opacity"])
    # Crop/Anchor الفعّالان: المسار يحل محل الثابت؛ الثابت القيمة
    # منهما قيمة ثابتة، والمتغير تعبير (crop بمتغير geq ‏T، وanchor
    # بمتغير overlay ‏t). Bypass يتجاهلهما كليًا.
    crop_eff, crop_expr = {}, {}
    anchor_eff, anchor_expr = {}, {}
    if on:
        posx = track_expr(tr["positionX"], off, st["posX"])
        posy = track_expr(tr["positionY"], off, st["posY"])
        # scaleX/Y يحلّان محل Zoom الثابت ويُضربان في scale
        # scalar أدناه؛ الثابت القيمة رقم، والمتغير تعبير
        _cx, _cy = _const(tr["scaleX"]), _const(tr["scaleY"])
        zoomx = _cx if tr["scaleX"] and _cx is not None \
            else st["zoomX"]
        zoomy = _cy if tr["scaleY"] and _cy is not None \
            else st["zoomY"]
        zoomx_expr = (track_expr(tr["scaleX"], off, st["zoomX"])
                      if tr["scaleX"] and _cx is None
                      else _f(zoomx))
        zoomy_expr = (track_expr(tr["scaleY"], off, st["zoomY"])
                      if tr["scaleY"] and _cy is None
                      else _f(zoomy))
        zoomx_expr_T = (track_expr(tr["scaleX"], off, st["zoomX"],
                                   var="T")
                        if tr["scaleX"] and _cx is None
                        else _f(zoomx))
        zoomy_expr_T = (track_expr(tr["scaleY"], off, st["zoomY"],
                                   var="T")
                        if tr["scaleY"] and _cy is None
                        else _f(zoomy))
        animated_zoom = bool(
            (tr["scaleX"] and _cx is None)
            or (tr["scaleY"] and _cy is None))
        zoomx_max = max([zoomx] + [k["v"] for k in tr["scaleX"]])
        zoomy_max = max([zoomy] + [k["v"] for k in tr["scaleY"]])
        rot = f"({_f(st['rotation'])}+({kf_rot}))"
        for side in CROP_SIDES:
            c = _const(tr[side])
            if tr[side] and c is None:
                crop_eff[side] = None
                crop_expr[side] = track_expr(tr[side], off,
                                             st[side], var="T")
            else:
                crop_eff[side] = c if tr[side] else st[side]
        for axis in ("anchorX", "anchorY"):
            c = _const(tr[axis])
            if tr[axis] and c is None:
                anchor_eff[axis] = None
                anchor_expr[axis] = track_expr(tr[axis], off,
                                               st[axis])
            else:
                anchor_eff[axis] = c if tr[axis] else st[axis]
        opacity = f"({_f(st['opacity'] / 100)}*({kf_op})/100)"
        flip_h, flip_v = st["flipH"], st["flipV"]
    else:
        posx = posy = "0"
        zoomx = zoomy = 100.0
        zoomx_expr = zoomy_expr = "100"
        zoomx_expr_T = zoomy_expr_T = "100"
        animated_zoom = False
        zoomx_max = zoomy_max = 100.0
        rot = f"({kf_rot})"
        crop_eff = {side: 0 for side in CROP_SIDES}
        anchor_eff = {"anchorX": 50, "anchorY": 50}
        opacity = f"(({kf_op})/100)"
        flip_h = flip_v = False
    animated_crop = any(v is None for v in crop_eff.values())
    # عند Crop متحرك القماش كامل والقص قناع، فلا مركز مقصوص ثابت
    crop = tuple(crop_eff[s] or 0 for s in CROP_SIDES)
    anchor = (anchor_eff["anchorX"], anchor_eff["anchorY"])
    sx = f"(({zoomx_expr})/100*({kf_scale})/100)"
    sy = f"(({zoomy_expr})/100*({kf_scale})/100)"
    ang = f"(({rot})*PI/180)"
    steps = []
    if flip_h:
        steps.append("hflip")
    if flip_v:
        steps.append("vflip")
    cl, cr, ct, cb = crop
    if flip_h:
        cl, cr = cr, cl
    if flip_v:
        ct, cb = cb, ct
    if animated_crop:
        # قماش كامل المقاس؛ القص قناع alpha أدناه بعد scale
        cw, ch = W, H
    else:
        cw = max(2, int(round(W * (1 - (cl + cr) / 100))) // 2 * 2)
        ch = max(2, int(round(H * (1 - (ct + cb) / 100))) // 2 * 2)
        cx0 = int(round(W * cl / 100))
        cy0 = int(round(H * ct / 100))
        if cl or cr or ct or cb:
            steps.append(f"crop={cw}:{ch}:{cx0}:{cy0}")
    # مقاس Inspector قبل rotate: ثابت scale رقمًا، وscaleX/Y
    # متغيران إعادة عيّنة geq على قماش ثابت (أعلاه) قبل rotate
    # فالأنيسوتروبي قبل الدوران كCSS R*S حرفيًا، ومقاس الكي
    # فريم الموحّد Scalar بعد rotate لأنه يتبادل معه
    sw = max(2, int(round(cw * zoomx_max / 100)) // 2 * 2)
    sh = max(2, int(round(ch * zoomy_max / 100)) // 2 * 2)
    pw = ph = None
    if animated_zoom:
        pw, ph = max(cw, sw), max(ch, sh)
        steps.append("format=yuva420p")
        if pw != cw or ph != ch:
            steps.append(
                f"pad=w={pw}:h={ph}:x={(pw - cw) // 2}"
                f":y={(ph - ch) // 2}:color=black@0")
        # حدود المحتوى المقصوص داخل القماش (W/H مقاس المستوى
        # في geq فتصح للكروما أيضًا)؛ قص فيزيائي سابق = صفر هنا
        def _side(side):
            if not animated_crop:
                return "0"
            return (f"({crop_expr[side]})" if side in crop_expr
                    else _f(crop_eff[side] or 0))
        ls = "cropR" if flip_h else "cropL"
        rs = "cropL" if flip_h else "cropR"
        ts = "cropB" if flip_v else "cropT"
        bs = "cropT" if flip_v else "cropB"
        hw = f"(W/2*{_f(cw / pw)}*({zoomx_expr_T})/100)"
        hh = f"(H/2*{_f(ch / ph)}*({zoomy_expr_T})/100)"
        xs = f"(W/2+(X-W/2)/(({zoomx_expr_T})/100))"
        ys = f"(H/2+(Y-H/2)/(({zoomy_expr_T})/100))"
        xc = f"min(max({xs},0),W-1)"
        yc = f"min(max({ys},0),H-1)"
        inside = (
            f"if(gte(X,W/2-{hw}+({_side(ls)})/100*2*{hw})"
            f"*lt(X,W/2+{hw}-({_side(rs)})/100*2*{hw})"
            f"*gte(Y,H/2-{hh}+({_side(ts)})/100*2*{hh})"
            f"*lt(Y,H/2+{hh}-({_side(bs)})/100*2*{hh}),1,0)")
        geq = (f"geq=lum='p({xc},{yc})':cb='p({xc},{yc})'"
               f":cr='p({xc},{yc})'"
               f":a='alpha({xc},{yc})*{inside}'")
        steps.append(geq.replace(",", r"\,"))
    elif sw != cw or sh != ch:
        steps.append(f"scale={sw}:{sh}")
        steps.append("format=yuva420p")
    else:
        steps.append("format=yuva420p")
    animated_op = bool(tr["opacity"])
    if animated_op or (animated_crop and not animated_zoom):
        # geq واحد: قناع Crop المتحرك (حدود % من مقاس ما بعد zoom،
        # والجوانب منقولة مع flip كما crop الثابت) × عامل opacity
        factors = ["alpha(X,Y)"]
        if animated_crop and not animated_zoom:
            def _pct(side):
                return (f"({crop_expr[side]})" if side in crop_expr
                        else _f(crop_eff[side]))
            ls = "cropR" if flip_h else "cropL"
            rs = "cropL" if flip_h else "cropR"
            ts = "cropB" if flip_v else "cropT"
            bs = "cropT" if flip_v else "cropB"
            factors.append(
                f"if(gte(X,{_pct(ls)}/100*W)"
                f"*lt(X,W-{_pct(rs)}/100*W)"
                f"*gte(Y,{_pct(ts)}/100*H)"
                f"*lt(Y,H-{_pct(bs)}/100*H),1,0)")
        if animated_op:
            op_t = track_expr(tr["opacity"], off, g["opacity"],
                              var="T")
            factors.append(f"({_f(st['opacity'] / 100 if on else 1)}"
                           f"*({op_t})/100)")
        elif on and st["opacity"] < 100 or g["opacity"] < 100:
            factors.append(_f(min(
                1.0, (st["opacity"] if on else 100) / 100
                * g["opacity"] / 100)))
        alpha_expr = "*".join(factors).replace(",", r"\,")
        steps.append(
            "geq=lum='p(X,Y)':cb='p(X,Y)':cr='p(X,Y)'"
            f":a='{alpha_expr}'")
    elif on and st["opacity"] < 100 or g["opacity"] < 100:
        steps.append(f"colorchannelmixer=aa={_f(min(1.0, (st['opacity'] if on else 100) / 100 * g['opacity'] / 100))}")
    # rotate لا يقبل تغيّر مقاس الفريم من scale متحرك: دوران صفري
    # ثابت يُتخطى، وغيره ow/oh ثابتة بقطر أقصى مقاس فعّال في الخطة
    rot_const = (not tr["rotation"]
                 and (st["rotation"] if on else 0) + g["rot"] == 0)
    if not rot_const:
        p = int(math.ceil(math.hypot(pw or sw, ph or sh)))
        p = max(2, p + p % 2)
        steps.append(
            f"rotate=a='{ang}':ow={p}:oh={p}:c=black@0")
    if tr["scale"] or g["scale"] != 100:
        steps.append(
            f"scale=w='max(2,trunc(in_w*({kf_scale})/100/2)*2)'"
            f":h='max(2,trunc(in_h*({kf_scale})/100/2)*2)':eval=frame")
    # مركز الصورة المقصوصة بعد التحويل حول Anchor + translate
    # متجه محلي من Anchor لمركز المقصوص (قبل flip بصريًا: الإشارة
    # تنعكس مع flip لأن scale سالب في CSS)
    # Anchor ثابت رقمًا كما قبل، ومتحرك تعبيرًا عند t
    ax_e = (f"({W}*({anchor_expr['anchorX']})/100)"
            if "anchorX" in anchor_expr
            else _f(W * anchor[0] / 100))
    ay_e = (f"({H}*({anchor_expr['anchorY']})/100)"
            if "anchorY" in anchor_expr
            else _f(H * anchor[1] / 100))
    # مركز المقصوص بإحداثيات الصورة الأصلية (قبل flip)؛ عند Crop
    # متحرك القماش كامل فمركزه مركز الصورة والقص قناع داخله
    if animated_crop:
        ccx, ccy = W / 2, H / 2
    else:
        ccx = W * (crop[0] + (100 - crop[0] - crop[1]) / 2) / 100
        ccy = H * (crop[2] + (100 - crop[2] - crop[3]) / 2) / 100
    fx = -1 if flip_h else 1
    fy = -1 if flip_v else 1
    vx_e = (f"({_f(fx)}*({_f(ccx)}-{ax_e}))"
            if "anchorX" in anchor_expr
            else _f(fx * (ccx - W * anchor[0] / 100)))
    vy_e = (f"({_f(fy)}*({_f(ccy)}-{ay_e}))"
            if "anchorY" in anchor_expr
            else _f(fy * (ccy - H * anchor[1] / 100)))
    # R * S * v حيث S موقّعة بالflip
    rx = (f"(cos({ang})*({sx})*{vx_e}"
          f"-sin({ang})*({sy})*{vy_e})")
    ry = (f"(sin({ang})*({sx})*{vx_e}"
          f"+cos({ang})*({sy})*{vy_e})")
    center_x = f"({ax_e}+({posx})/100*{W}+{rx})"
    center_y = f"({ay_e}+({posy})/100*{H}+{ry})"
    # مزج Composite آخر مرحلة fg: العنصر مرسومًا بتحويله وقصه
    # وشفافيته (ألفا محفوظة) ثم B(0,Cs)، وoverlay على الأسود
    # يضرب αs — co=αs·B(0,Cs) بصيغة W3C حرفيًا
    comp = plan.get("composite") or {}
    if comp.get("effective"):
        stage = _blend_stage(
            comp["mode"],
            color or {"matrix": "bt709", "range": "tv"})
        if stage:
            steps.append(stage)
    fg = ",".join(steps)
    base = out_label.strip("[]")
    fg_label = "[fg]" if base == "vout" else f"[{base}fg]"
    bg_label = "[bg]" if base == "vout" else f"[{base}bg]"
    shortest = ":shortest=1" if overlay_shortest else ""
    graph = (f"{in_label}{fg}{fg_label};"
             f"color=black:s={W}x{H}:r={_f(fps)}:d={_f(duration)}"
             f"{bg_label};"
             f"{bg_label}{fg_label}overlay=x='{center_x}-overlay_w/2'"
             f":y='{center_y}-overlay_h/2':eval=frame{shortest}"
             f":format=yuv420,format=yuv420p{out_label}")
    return graph


def _probe(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries",
         "stream=width,height,r_frame_rate,nb_frames,color_space,"
         "color_range,color_transfer,color_primaries",
         "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise ValueError(f"transform: ffprobe فشل على {path}")
    d = json.loads(r.stdout)
    s = (d.get("streams") or [{}])[0]
    num, _, den = str(s.get("r_frame_rate", "30/1")).partition("/")
    fps = float(num) / float(den or 1)
    # لون المصدر لمرحلة المزج فقط؛ المسار بلا مزج لا يقرأه
    warns = []
    space = s.get("color_space") or ""
    matrix = _MATRIX.get(space)
    if matrix is None:
        matrix = "bt709"
        warns.append(f"مصفوفة لون المصدر غير موسومة/غير معروفة "
                     f"({space or 'غائبة'}) — افتُرضت bt709 للمزج")
    rng = s.get("color_range") or ""
    if rng not in ("tv", "pc"):
        warns.append(f"مدى لون المصدر غير موسوم ({rng or 'غائب'}) "
                     "— افتُرض tv (محدود) للمزج")
        rng = "tv"
    color = {"matrix": matrix, "range": rng,
             "color_space": space or None,
             "primaries": s.get("color_primaries") or "bt709",
             "transfer": s.get("color_transfer") or "bt709",
             "assumed": bool(warns)}
    frames = s.get("nb_frames")
    frames = int(frames) if str(frames).isdigit() else None
    return (int(s["width"]), int(s["height"]), fps,
            float(d["format"]["duration"]), color, warns, frames)


def _clips_report(plan):
    """ملخص نوافذ الكليبات للتقرير (بلا مسارات/حقول ثقيلة)."""
    return [{"clip": e["clip"], "start": e["start"],
             "end": e.get("effective_end", e["end"]),
             "applied": e["applied"], "identity": e["identity"],
             "composite": e["composite"],
             "warnings": e["warnings"]}
            for e in plan.get("clips") or []]


def _blend_tag(plan, color, color_warns, warnings, hdr_check):
    """HDR+Blend رفض مسمّى، ووسم لون عند مرحلة geq-rgba."""
    entries = plan.get("clips") or [plan]
    for e in entries:
        comp = e["composite"]
        if comp["effective"] and hdr_check:
            who = (f"{e['clip']}: " if plan.get("clips")
                   else "")
            raise ValueError(
                f"transform: {who}مصدر HDR ({hdr_check}) "
                f"مرفوض مع Composite Mode={comp['mode']} — "
                "صيغة مزج المعاينة sRGB ولا تُطبق على PQ/HLG "
                "بصمت؛ أعد Mode إلى normal")
    if any(e["composite"]["stage"] == "geq-rgba" for e in entries):
        warnings += color_warns
        return ["-colorspace", color["color_space"] or "bt709",
                "-color_primaries", color["primaries"],
                "-color_trc", color["transfer"],
                "-color_range", "tv"]
    return []


def _clips_graph(plan, w, h, fps, dur, frames, color):
    """تقسيم [0,المدة] عند حدود النوافذ إطاريًا + غراف مقاطع.

    كل مقطع trim بحدود round(t*fps) وsetpts لصفره، وكي فريم
    الكليب يُزاح clip_start ببداية مقطعه فيبقى نسبيًا لبداية
    الكليب؛ خارج النوافذ gfx وحده أو هوية passthrough، ثم
    concat فيديو فقط. يرجع (graph, warnings, segments).
    """
    total = frames if frames and frames > 0 else int(round(dur * fps))
    if total <= 0:
        raise ValueError("transform: مدة/إطارات برنامج صفرية")
    warnings, entries = [], plan["clips"]
    for e in entries:
        cid = e["clip"]
        if e["start"] >= dur:
            raise ValueError(
                f"transform: {cid}: start={e['start']} عند/بعد "
                f"مدة البرنامج {round(dur, 3)} مرفوض")
        eff_end = min(e["end"], dur)
        if e["end"] > dur + 1e-9:
            warnings.append(
                f"{cid}: end={e['end']} يتجاوز مدة البرنامج "
                f"{round(dur, 3)} قُص إلى {round(eff_end, 3)}")
        e["effective_end"] = eff_end
        e["_f0"] = min(total, max(0, int(round(e["start"] * fps))))
        e["_f1"] = min(total, max(0, int(round(eff_end * fps))))
        if e["_f0"] >= total:
            raise ValueError(
                f"transform: {cid}: start={e['start']} بعد آخر "
                f"إطار في البرنامج مرفوض")
        if e["_f1"] <= e["_f0"]:
            raise ValueError(
                f"transform: {cid}: نافذة [{e['start']},"
                f"{e['end']}] أضيق من إطار بعد تقريب حدودها "
                f"عند fps={_f(fps)} مرفوضة")
        for name, t, f in (("start", e["start"], e["_f0"]),
                           ("end", eff_end, e["_f1"])):
            if name == "end" and e["end"] > dur + 1e-9:
                continue  # القص محذّر أعلاه، لا تحذير محاذاة ثانٍ
            shift_ms = abs(f / fps - t) * 1000
            if shift_ms > 1:
                warnings.append(
                    f"{cid}: حد {name}={t} غير مصطف على إطار "
                    f"(fps={_f(fps)}) قُرّب إلى "
                    f"{round(f / fps, 3)} بانزياح "
                    f"{round(shift_ms, 1)}ms")
    for a, b in zip(entries, entries[1:]):
        if b["_f0"] < a["_f1"]:
            raise ValueError(
                f"transform: نوافذ {a['clip']} و{b['clip']} "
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
        seg_plan = entry if entry is not None else plan["gap"]
        # كليب هويته مطلقة (كي فريم افتراضي يحل محل gfx) يُرندر
        # بغرافه إن gfx عالمي فعال، وإلا هوية passthrough حرفية
        rendered = seg_plan["applied"] or (
            entry is not None and plan["gap"]["applied"])
        segments.append({"f0": f0, "f1": f1, "entry": entry,
                         "plan": seg_plan, "rendered": rendered})
    report = [{"start": round(sg["f0"] / fps, 3),
               "end": round(sg["f1"] / fps, 3),
               "clip": sg["entry"]["clip"] if sg["entry"] else None,
               "rendered": sg["rendered"]} for sg in segments]
    xf_ms = plan.get("crossfade_ms", 0)

    def _ramp_f(sg):
        seg_frames = sg["f1"] - sg["f0"]
        if xf_ms > 0 and sg["entry"] is not None \
                and sg["rendered"] and seg_frames >= 2:
            return min(max(1, int(round(xf_ms / 1000 * fps))),
                       seg_frames // 2)
        return 0

    adj_on = plan.get("crossfade_adjacent") is True

    def _ramp_frames(sg):
        # طول منحدر المقطع إطاريًا بلا شرط rendered: زوج متجاور
        # يرندر طرفيه قسرًا ولو هوية أحدهما مطلقة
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
                    raise ValueError(
                        f"transform: زوج متجاور {a['entry']['clip']}"
                        f"/{b['entry']['clip']} مقطعاه إطار واحد "
                        "لكل منهما — لا إطارات منحدر للمزج المباشر "
                        "المطلوب صراحة مرفوض صفر ناتج")
                _pairs += 1
                right_direct[i] = left_direct[i + 1] = True
        if not _pairs:
            raise ValueError(
                "transform: crossfade_adjacent=True بلا حد "
                "مشترك إطاري بين نافذتين متجاورتين مرفوضة "
                "صفر ناتج")
        for i, rep_seg in enumerate(report):
            rep_seg["adjacent_direct"] = bool(
                left_direct[i] or right_direct[i])
    if len(segments) == 1 and not adj_on \
            and not _ramp_f(segments[0]):
        sg = segments[0]
        adj = dict(sg["plan"])
        adj["clip_start"] = ((sg["entry"]["start"]
                              if sg["entry"] else 0)
                             - sg["f0"] / fps)
        return (filter_graph(adj, w, h, fps, dur + 1, color=color),
                warnings, report)
    parts = [f"[0:v]split={len(segments)}"
             + "".join(f"[sp{i}]" for i in range(len(segments)))]
    for i, sg in enumerate(segments):
        trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                f":end_frame={sg['f1']},setpts=PTS-STARTPTS")
        if adj_on and sg["entry"] is not None \
                and (left_direct[i] or right_direct[i]):
            # مزج مباشر حول الحد المشترك: أساس درجة الطرف
            # السابق (أو الدرجة نفسها) وفوقه درجة التالي بـalpha
            # smoothstep بعيّنة مركز الإطار، بلا نسخة فجوة عند
            # الحد المشترك؛ منحدر الفجوة عند الطرف الخارجي فقط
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
                adj = dict(grade)
                adj["clip_start"] = grade["start"] - sg["f0"] / fps
                parts.append(filter_graph(
                    adj, w, h, fps, seg_dur + 1, color=color,
                    in_label=f"[d{i}in{j}]",
                    out_label=f"[d{i}r{j}]",
                    overlay_shortest=True))
                parts.append(f"[d{i}r{j}]setsar=1,settb=AVTB"
                             f"[d{i}b{j}]")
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
                gap_in = f"[d{i}in{len(layers)}]"
                if plan["gap"]["applied"]:
                    gap_adj = dict(plan["gap"])
                    gap_adj["clip_start"] = -sg["f0"] / fps
                    parts.append(filter_graph(
                        gap_adj, w, h, fps, seg_dur + 1,
                        color=color, in_label=gap_in,
                        out_label=f"[d{i}gb]",
                        overlay_shortest=True))
                    parts.append(f"[d{i}gb]setsar=1,settb=AVTB"
                                 f"[d{i}go]")
                else:
                    parts.append(
                        f"{gap_in}fps={_f(fps)},format=yuv420p,"
                        f"setsar=1,settb=AVTB[d{i}go]")
                parts.append(
                    f"[d{i}go][d{i}ga]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB[st{i}]")
            continue
        if sg["rendered"]:
            adj = dict(sg["plan"])
            adj["clip_start"] = ((sg["entry"]["start"]
                                  if sg["entry"] else 0)
                                 - sg["f0"] / fps)
            ramp_f = _ramp_f(sg)
            if ramp_f:
                # مزج smoothstep مع نسخة الفجوة (gfx وحده أو
                # هوية) عند الحدين داخل النافذة: alpha خطي fade
                # بعيّنة مركز الإطار (إزاحة نصف إطار) ثم lutyuv
                # على الألفا يحوّله smoothstep، وoverlay فوق
                # نسخة الفجوة؛ المدة/عدد الإطارات بلا تغيير
                ramp = ramp_f / fps
                seg_dur = (sg["f1"] - sg["f0"]) / fps
                half = 0.5 / fps
                parts.append(trim + f"[spT{i}]")
                parts.append(f"[spT{i}]split=2[in{i}][xfi{i}]")
                parts.append(filter_graph(
                    adj, w, h, fps,
                    (sg["f1"] - sg["f0"]) / fps + 1,
                    color=color, in_label=f"[in{i}]",
                    out_label=f"[s{i}]", overlay_shortest=True))
                parts.append(
                    f"[s{i}]format=yuva420p,settb=AVTB,"
                    f"setpts='PTS+{half:.6f}/TB',"
                    f"fade=t=in:st=0:d={ramp:.6f}:alpha=1,"
                    f"fade=t=out:st={seg_dur - ramp:.6f}"
                    f":d={ramp:.6f}:alpha=1,"
                    "lutyuv=a='clip(val*val*(765-2*val)/65025"
                    "\\,0\\,255)',"
                    f"setpts='PTS-{half:.6f}/TB',setsar=1"
                    f"[xfpo{i}]")
                if plan["gap"]["applied"]:
                    gap_adj = dict(plan["gap"])
                    gap_adj["clip_start"] = -sg["f0"] / fps
                    parts.append(filter_graph(
                        gap_adj, w, h, fps,
                        (sg["f1"] - sg["f0"]) / fps + 1,
                        color=color, in_label=f"[xfi{i}]",
                        out_label=f"[xfb{i}]",
                        overlay_shortest=True))
                    parts.append(f"[xfb{i}]setsar=1,settb=AVTB"
                                 f"[xfio{i}]")
                else:
                    parts.append(
                        f"[xfi{i}]fps={_f(fps)},format=yuv420p,"
                        f"setsar=1,settb=AVTB[xfio{i}]")
                parts.append(
                    f"[xfio{i}][xfpo{i}]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB[st{i}]")
                continue
            parts.append(trim + f"[in{i}]")
            parts.append(filter_graph(
                adj, w, h, fps, (sg["f1"] - sg["f0"]) / fps + 1,
                color=color, in_label=f"[in{i}]",
                out_label=f"[s{i}]", overlay_shortest=True))
            parts.append(f"[s{i}]setsar=1,settb=AVTB[st{i}]")
        else:
            parts.append(trim + f",fps={_f(fps)},format=yuv420p"
                         f",setsar=1,settb=AVTB[st{i}]")
    parts.append("".join(f"[st{i}]" for i in range(len(segments)))
                 + f"concat=n={len(segments)}:v=1:a=0[vout]")
    return ";".join(parts), warnings, report


def apply_transform_file(path, spec, out=None):
    """تمريرة ذرية: بلا كتابة فوق قائم، صوت منسوخ، مقاس ثابت."""
    plan = transform_plan(spec)
    if not plan["applied"]:
        rep = {"applied": False, "identity": True, "path": path,
               "warnings": plan["warnings"],
               "crossfade_ms": plan.get("crossfade_ms", 0),
               "clips": _clips_report(plan), "segments": []}
        if plan.get("crossfade_adjacent"):
            rep["crossfade_adjacent"] = True
            rep["adjacent_pairs"] = plan["adjacent_pairs"]
        return rep
    if not os.path.isfile(path):
        raise ValueError(f"transform: ملف غائب {path}")
    dst = out or path
    if out and os.path.exists(out):
        raise ValueError(f"transform: الناتج قائم لا يُكتب فوقه {out}")
    w, h, fps, dur, color, color_warns, frames = _probe(path)
    comp = plan["composite"]
    warnings = list(plan["warnings"])
    hdr = color["transfer"] if color["transfer"] in _HDR_TRC \
        else None
    tag = _blend_tag(plan, color, color_warns, warnings, hdr)
    if plan["legacy"]:
        graph = filter_graph(plan, w, h, fps, dur + 1, color=color)
        segments = [{"start": 0, "end": round(dur, 3),
                     "clip": plan.get("clip"), "legacy": True,
                     "rendered": True}]
    else:
        graph, seg_warns, segments = _clips_graph(
            plan, w, h, fps, dur, frames, color)
        warnings += seg_warns
    fd, tmp = tempfile.mkstemp(suffix=".mp4",
                               dir=os.path.dirname(
                                   os.path.abspath(dst)))
    os.close(fd)
    try:
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", path,
             "-filter_complex", graph, "-map", "[vout]",
             "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "18", "-pix_fmt", "yuv420p", *tag,
             "-c:a", "copy",
             # -t بالمدة المقاسة لا -shortest: الأخير أسقط إطارات
             # أخيرة مع geq (مقاس 10←7) لتأخير المشفّر
             "-t", _f(dur), tmp],
            capture_output=True, text=True, timeout=3600)
        if r.returncode != 0 or not os.path.getsize(tmp):
            raise ValueError(
                f"transform: ffmpeg فشل: {r.stderr[-400:]}")
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    rep = {"applied": True, "identity": False, "path": dst,
           "warnings": warnings,
           "crossfade_ms": plan.get("crossfade_ms", 0),
           "clips": _clips_report(plan), "segments": segments,
           "composite": {**comp,
                         "color_assumed": bool(color_warns)
                         if comp["stage"] == "geq-rgba"
                         else False},
           "standalone_reencode": True,
           "filter": graph[:400]}
    if plan.get("crossfade_adjacent"):
        rep["crossfade_adjacent"] = True
        rep["adjacent_pairs"] = plan["adjacent_pairs"]
    return rep


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "خطة":
        spec = read_json(sys.argv[2]) \
            if len(sys.argv) > 2 else None
        print(json.dumps(transform_plan(spec), ensure_ascii=False))
    else:
        print(__doc__)
