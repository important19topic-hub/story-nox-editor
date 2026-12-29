#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Color Node Graph للتصدير — عقد Serial لبرنامج مونتاج Story Nox:
وحدة backend مستقلة تطبّق سلسلة عقد التلوين في واجهة برنامج.py
(ColorNodeGraphLogic) على ملف فيديو فعليًا عبر ffmpeg، opt-in صريح.
كانت آخر حد معلن «Node Graph معاينة فقط» بعد TINY7/TINY8.

صيغة spec المقبولة (مطابقة لحالة الواجهة وJSON المصدّر منها):
  1) None ← هوية، بلا أي ملف/تغيير.
  2) حالة الغراف مباشرة:
       {"nodes": [{"id": "n1", "enabled": true,
                   "grade": {"bright": 100, "contrast": 100,
                             "sat": 100, "hue": 0,
                             "wheels": {"lift": {"x":0,"y":0,
                                                 "master":0}, ...},
                             "curves": {"y": [[0,0],[1,1]],
                                        "r": ..., "g": ..., "b": ...}}}],
        "activeId": "n1", "seq": 1}
     grade جزئية مسموحة (الغائب محايد)، لكن عجلة حاضرة يجب أن
     تكون كاملة x/y/master: JS يحوّل محورًا غائبًا إلى ‎-0.7071
     صامتًا، والتصدير يرفض هذا الفخ بدل مطابقته.
  3) payload زر «تصدير JSON» في بطاقة العقد حرفيًا:
       {"kind": "storynox-color-node-graph", "version": 1,
        "previewOnly": true, "activeId": ..., "activeLabel": "01",
        "order": ["01", ...],
        "nodes": [{"id": ..., "label": "01", "type": "serial",
                   "enabled": ..., "grade": {...}}], "note": "..."}
     يُتحقق من تطابق kind/version/order/labels/activeLabel مع
     العقد؛ اختلافها رفض (payload متناقض/معدّل). previewOnly في
     الملف لا يمنع التطبيق: التطبيق هنا opt-in صريح من المستدعي.
  4) نص/بايتات JSON لأيٍّ من (2)/(3) — بهذا الشكل وحده تُكشف
     المفاتيح المكررة.
  5) لكل كليب في نافذته الزمنية فقط (الصيغة الجديدة، مرآة
     photo-develop-تصدير.py وtransform-تصدير.py):
       {"clips": [{"clip": "a", "start": 0, "end": 12.5,
                   "state": {…حالة (2) أو payload (3) أو None…}},
                  …],
        "crossfade_ms": 50, "crossfade_adjacent": true}
       ← اختياريان opt-in
     crossfade_ms اختياري بجانب clips فقط (0..500؛ غائب/صفر
     قطع صلب بالغراف القائم حرفيًا) يمزج كل مقطع مفعّل مع
     نسخته الهوية بمنحنى smoothstep عند حدّيه داخل النافذة
     (alpha fade + lutyuv + overlay فوق الهوية) بلا تغيير
     مدة/إطارات؛ متجاوران يمران بالهوية عند الحد المشترك.
     crossfade_adjacent اختياري بجانب clips فقط (bool صريح،
     غائب/False الخطة والغراف والتقرير حرفيًا بلا مفتاح جديد)
     مع crossfade_ms>0 وزوج نوافذ متجاورة على الأقل: مزج
     smoothstep مباشر واحد بين سلسلتي عقدتي المتجاورين حول
     الحد المشترك بمنحدرَي الطرفين بلا مرور بالهوية عنده،
     والأطراف الخارجية منحدر هوية كما crossfade القائم،
     وسلسلة متجاورة كل حد على حدة وكليب هوية داخل زوج يشارك
     بفرع identity. غير bool/True بلا ms/بلا زوج/بلا clips
     رفض مسمّى صفر ناتج، والتفعيل فقط يحمل
     crossfade_adjacent وadjacent_pairs.
     سلسلة عقد كل كليب داخل [start,end] فقط وخارج النوافذ
     هوية. التنفيذ تقسيم [0,المدة] عند حدود النوافذ بحدود
     إطارات round(t*fps) ‏(trim+setpts) وسلسلة كل مقطع ثم
     concat فيديو فقط والصوت copy من الأصل؛ حد غير مصطف
     يُقرّب بتحذير إن الانزياح >1ms، وend متجاوز المدة يُقص
     بتحذير مسمّى. رفض مسمّى قبل أي رندر وصفر ناتج: خلط
     clips مع مفاتيح الصيغ القديمة، مفاتيح مجهولة،
     start>=end/غير منتهٍ/سالب، نوافذ متداخلة (التجاور
     مسموح)، معرف مكرر، أكثر من 64 كليبًا، حالة كليب فاسدة
     (باسم الكليب)، start عند/بعد مدة البرنامج، نافذة أضيق
     من إطار بعد تقريب حدودها، تداخل إطاري بعد التقريب.
     الصيغتان (2)/(3) تبقيان مقبولتين بسلوكهما الحرفي
     (سلسلة واحدة على البرنامج كاملًا، legacy=True في
     الخطة). الكل محايد (كل الحالات None/Bypass/محايدة) =
     applied=False بلا ملفات.

الهوية (None أو لا عقدة مفعّلة غير محايدة: الكل Bypass أو درجات
محايدة) ترجع applied=False بلا إنشاء ملفات وبلا لمس القائم. أي
فساد (مفتاح مجهول/مكرر، عقد 0 أو >12، id مكرر/فارغ، enabled غير
bool، منزلق خارج نطاق الواجهة أو غير صحيح، عجلة خارج القرص،
منحنى بلا طرفين x=0/1 أو x غير متزايد أو نقاط أقرب من 0.01 أو
أكثر من 12 نقطة) رفض مسمّى السبب قبل أي رندر وبصفر ناتج: لا
تقصيص/دمج/إصلاح صامت خلافًا لتلجيم الواجهة التفاعلي.

الرياضيات مطابقة لمعاينة SVG في برنامج.py حرفيًا
(ColorNodeGraphLogic.svgInner + helpers العجلات/المنحنيات)، لكل
عقدة مفعّلة بالترتيب، مع لجم [0,1] بعد كل مرحلة SVG:
  1) منزلقات: خطي slope=(bright/100)(contrast/100)
     intercept=(1-contrast/100)/2 لكل قناة، ثم feColorMatrix
     saturate(sat/100) ثم hueRotate(hue) بمصفوفتي SVG القياسيتين.
  2) عجلات Lift/Gamma/Gain/Offset بنفس رياضيات
     عجلات-تلوين-تصدير.py (اتجاهات القرص وr4 وثلاث مراحل).
  3) منحنيات: جدول 17 قيمة لكل قناة (منحنى Y أولًا ثم منحنى
     القناة، PCHIP بتقريب r4 كما في ColorCurvesLogic.channelLuts)
     واستيفاء خطي بين قيم الجدول كما في feFunc type=table.

اختيار الفلاتر: lutrgb للمراحل أحادية القناة (خطي/عجلات/جدول
المنحنيات بتعبير قطعي خطي مطابق)، وcolorchannelmixer لمصفوفتي
التشبع والصبغة (معاملات ضمن [-2,2] في نطاقات الواجهة). السلسلة:
scale (مصفوفة/مدى المصدر المفحوصين ← RGB كامل المدى) ثم
format=rgb24 ثم مراحل العقد ثم scale عكسي إلى yuv420p بوسوم لون
المصدر. الصوت منسوخ copy بلا إعادة ترميز.

حدود صادقة:
  - تمريرة إعادة ترميز فيديو مستقلة (standalone) مثل بقية مراحل
    التلوين، لا مدمجة في غراف التصدير؛ الناتج yuv420p ‏8-بت.
  - الصيغة القديمة سلسلة عالمية على البرنامج كله (كما في
    المعاينة)؛ صيغة clips[] لكل كليب في نافذته فقط وخارجها
    هوية (مقاطع الهوية تُعاد ترميزها ضمن التمريرة نفسها
    format=yuv420p بلا سلسلة لون، وsetsar=1 لمقاطع النوافذ
    كما Photo/Transform). حالة الواجهة نفسها ما تزال عالمية
    في برنامج.py؛ تجميع clips[] من كليبات التايملاين توصيل
    منسق لاحق، لا تدّعيه هذه الوحدة.
  - تُحفظ أول قناة فيديو وكل قنوات الصوت فقط؛ ترجمة/بيانات لا
    تُنقل. HDR ‏(PQ/HLG) مرفوض صراحة: صيغة المعاينة sRGB.
  - مصفوفة/مدى غير موسومين يُفترضان bt709/tv مع تحذير مسمّى.
  - لا كتابة فوق ناتج قائم: dst موجود (غير src نفسه) رفض مسمّى،
    والإحلال ذري برابط صلب/استبدال واحد.
  - التطابق مع المعاينة رياضي في RGB؛ تكميم YUV محدود المدى قد
    يزيح البكسل النهائي بضع درجات (مقاس في الاختبارات).

الاستخدام كمكتبة (نمط تحميل برنامج.py بالمسار عبر importlib):
    mod = _load("color_node_graph",
                os.path.join(HERE, "color-node-graph-تصدير.py"))
    plan = mod.color_node_graph_plan(spec)     # تحقق بلا رندر
    rep = mod.apply_color_node_graph_file(path, spec)  # مكانه ذريًا
    rep = mod.apply_color_node_graph(src, dst, spec)   # لملف جديد
CLI:
    python3 color-node-graph-تصدير.py خطة --spec-file غراف.json
    python3 color-node-graph-تصدير.py تطبيق in.mp4 [out.mp4] \
        --spec-file غراف.json
رمز الخروج: 0 نجاح/هوية، 2 رفض spec/إدخال، 1 فشل ffmpeg.
مكتبة قياسية فقط + ffmpeg/ffprobe محليان.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"

MAX_NODES = 12
MAX_CLIPS = 64
WHEELS = ("lift", "gamma", "gain", "offset")
WHEEL_KEYS = ("x", "y", "master")
CHANNELS = ("r", "g", "b")
CURVE_CHANNELS = ("y", "r", "g", "b")
DIRS = {"r": (0.0, 1.0), "g": (0.866, -0.5), "b": (-0.866, -0.5)}
KIND = "storynox-color-node-graph"
SLIDERS = {"bright": (100, 50, 150), "contrast": (100, 50, 150),
           "sat": (100, 0, 200), "hue": (0, -60, 60)}
_DISC_TOL = 1.001
_PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast",
            "medium", "slow", "slower", "veryslow", "placebo")
_MATRIX = {"bt709": "bt709", "bt470bg": "bt601", "smpte170m": "bt601",
           "bt601": "bt601", "smpte240m": "smpte240", "fcc": "fcc",
           "bt2020nc": "bt2020", "bt2020c": "bt2020"}
_HDR_TRC = ("smpte2084", "arib-std-b67")


class Reject(ValueError):
    """spec/إدخال فاسد — رفض مسمّى السبب قبل أي رندر وبصفر ناتج."""


def _reject(msg: str):
    raise Reject(f"color_node_graph مرفوضة: {msg}")


# ------------------------------------------------------------ رياضيات نقية
def _r4(v: float) -> float:
    """تقريب الواجهة: Math.round(v*10000)/10000 (نحو +∞ عند النصف)."""
    return math.floor(v * 10000 + 0.5) / 10000


def _clamp(v: float, lo: float, hi: float) -> float:
    return min(hi, max(lo, v))


def _wheel_channels(wheel: dict) -> dict:
    return {ch: _r4(wheel["x"] * DIRS[ch][0] + wheel["y"] * DIRS[ch][1])
            for ch in CHANNELS}


def grade_from_wheels(wheels: dict) -> dict:
    """نفس ColorWheelsLogic.grade / عجلات-تلوين-تصدير.py حرفيًا."""
    lc = _wheel_channels(wheels["lift"])
    gc = _wheel_channels(wheels["gamma"])
    nc = _wheel_channels(wheels["gain"])
    oc = _wheel_channels(wheels["offset"])
    out = {"lift": {}, "gammaExp": {}, "gain": {}, "offset": {}}
    for ch in CHANNELS:
        out["lift"][ch] = _r4(_clamp(
            0.18 * lc[ch] + 0.12 * wheels["lift"]["master"] / 100,
            -0.35, 0.35))
        out["gammaExp"][ch] = _r4(_clamp(
            1 / (1 + 0.45 * gc[ch]
                 + 0.35 * wheels["gamma"]["master"] / 100), 0.45, 2.2))
        out["gain"][ch] = _r4(_clamp(
            1 + 0.45 * nc[ch] + 0.4 * wheels["gain"]["master"] / 100,
            0.2, 2))
        out["offset"][ch] = _r4(_clamp(
            0.18 * oc[ch] + 0.15 * wheels["offset"]["master"] / 100,
            -0.35, 0.35))
    return out


def _eval_curve(pts, x: float) -> float:
    """ColorCurvesLogic.evalCurve: PCHIP ثم r4(clamp(y,0,1))."""
    x = _clamp(x, 0.0, 1.0)
    n = len(pts)
    h = [pts[i + 1][0] - pts[i][0] for i in range(n - 1)]
    d = [(pts[i + 1][1] - pts[i][1]) / h[i] for i in range(n - 1)]
    m = [d[0]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0:
            m.append(0.0)
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m.append((w1 + w2) / (w1 / d[i - 1] + w2 / d[i]))
    m.append(d[n - 2])
    k = 0
    while k < n - 2 and x > pts[k + 1][0]:
        k += 1
    t = (x - pts[k][0]) / h[k]
    t2, t3 = t * t, t * t * t
    y = ((2 * t3 - 3 * t2 + 1) * pts[k][1]
         + (t3 - 2 * t2 + t) * h[k] * m[k]
         + (-2 * t3 + 3 * t2) * pts[k + 1][1]
         + (t3 - t2) * h[k] * m[k + 1])
    return _r4(_clamp(y, 0.0, 1.0))


def channel_luts(curves: dict, size: int = 17) -> dict:
    """ColorCurvesLogic.channelLuts: منحنى Y أولًا ثم منحنى القناة."""
    out = {}
    for c in CHANNELS:
        out[c] = [_eval_curve(curves[c],
                              _eval_curve(curves["y"], i / (size - 1)))
                  for i in range(size)]
    return out


def _saturate_matrix(s: float):
    return ((0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s),
            (0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s),
            (0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s))


def _hue_matrix(deg: float):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return ((0.213 + c * 0.787 - s * 0.213,
             0.715 - c * 0.715 - s * 0.715,
             0.072 - c * 0.072 + s * 0.928),
            (0.213 - c * 0.213 + s * 0.143,
             0.715 + c * 0.285 + s * 0.140,
             0.072 - c * 0.072 - s * 0.283),
            (0.213 - c * 0.213 - s * 0.787,
             0.715 - c * 0.715 + s * 0.715,
             0.072 + c * 0.928 + s * 0.072))


def _apply_matrix(rgb, mat):
    return tuple(_clamp(sum(mat[i][j] * rgb[j] for j in range(3)),
                         0.0, 1.0) for i in range(3))


def _table_value(lut, v: float) -> float:
    """feFunc type=table: استيفاء خطي بين قيم الجدول الـ17."""
    pos = _clamp(v, 0.0, 1.0) * (len(lut) - 1)
    i = min(int(pos), len(lut) - 2)
    frac = pos - i
    return _clamp(lut[i] + (lut[i + 1] - lut[i]) * frac, 0.0, 1.0)


def _wheels_neutral(wheels: dict) -> bool:
    return all(not wheels[w]["x"] and not wheels[w]["y"]
               and not wheels[w]["master"] for w in WHEELS)


def _curves_neutral(curves: dict) -> bool:
    return all(len(curves[c]) == 2 and curves[c][0][1] == 0
               and curves[c][1][1] == 1 for c in CURVE_CHANNELS)


def _grade_neutral(grade: dict) -> bool:
    return (grade["bright"] == 100 and grade["contrast"] == 100
            and grade["sat"] == 100 and grade["hue"] == 0
            and _wheels_neutral(grade["wheels"])
            and _curves_neutral(grade["curves"]))


def transform_rgb(rgb, nodes) -> tuple:
    """(r,g,b) في 0..255 ← بعد سلسلة العقد المفعّلة (برهان بكسلي).

    nodes هي عقد الخطة المنظّفة (plan["nodes"]) أو spec خام يُتحقق
    منه أولًا إن لم تكن قائمة عقد منظّفة."""
    if not isinstance(nodes, list):
        nodes = color_node_graph_plan(nodes)["nodes"]
    v = tuple(_clamp(float(c) / 255.0, 0.0, 1.0) for c in rgb)
    for node in nodes:
        if not node["enabled"]:
            continue
        g = node["grade"]
        if _grade_neutral(g):
            continue
        b, c = g["bright"] / 100.0, g["contrast"] / 100.0
        if b != 1 or c != 1:
            slope, intercept = b * c, (1 - c) / 2
            v = tuple(_clamp(slope * x + intercept, 0.0, 1.0)
                      for x in v)
        if g["sat"] != 100:
            v = _apply_matrix(v, _saturate_matrix(g["sat"] / 100.0))
        if g["hue"] != 0:
            v = _apply_matrix(v, _hue_matrix(g["hue"]))
        if not _wheels_neutral(g["wheels"]):
            gr = grade_from_wheels(g["wheels"])
            out = []
            for i, ch in enumerate(CHANNELS):
                lift = gr["lift"][ch]
                x = _clamp((1 - lift) * v[i] + lift, 0.0, 1.0)
                x = _clamp(x ** gr["gammaExp"][ch], 0.0, 1.0)
                x = _clamp(gr["gain"][ch] * x + gr["offset"][ch],
                           0.0, 1.0)
                out.append(x)
            v = tuple(out)
        if not _curves_neutral(g["curves"]):
            luts = channel_luts(g["curves"])
            v = tuple(_table_value(luts[ch], v[i])
                      for i, ch in enumerate(CHANNELS))
    return tuple(x * 255.0 for x in v)


# ------------------------------------------------------------ تحقق صارم
def _parse_json_spec(spec) -> dict:
    def no_dup(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                _reject(f"مفتاح مكرر في JSON: {k!r}")
            obj[k] = v
        return obj

    def no_const(name):
        _reject(f"ثابت غير منتهٍ في JSON: {name}")

    try:
        text = spec.decode("utf-8") if isinstance(spec, bytes) else spec
        parsed = json.loads(text, object_pairs_hook=no_dup,
                            parse_constant=no_const)
    except Reject:
        raise
    except (ValueError, UnicodeDecodeError) as e:
        _reject(f"نص JSON غير صالح: {e}")
    if not isinstance(parsed, dict):
        _reject("JSON ليس كائن حالة عقد/payload")
    return parsed


def _num(value, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _reject(f"{where} ليست عددًا: {value!r}")
    v = float(value)
    if not math.isfinite(v):
        _reject(f"{where} غير منتهية: {value!r}")
    return v


def _int_in(value, where: str, lo: int, hi: int) -> int:
    v = _num(value, where)
    if v != int(v):
        _reject(f"{where} ليس عددًا صحيحًا (منزلق بخطوة 1): {value!r}")
    if not lo <= int(v) <= hi:
        _reject(f"{where} خارج [{lo},{hi}]: {int(v)}")
    return int(v)


def _normalize_wheel(name: str, raw, where: str) -> dict:
    if not isinstance(raw, dict):
        _reject(f"{where}.{name} ليست قاموس x/y/master: {raw!r}")
    for k in raw:
        if k not in WHEEL_KEYS:
            _reject(f"مفتاح مجهول في {where}.{name}: {k!r} "
                    f"(المسموح x/y/master)")
    missing = [k for k in WHEEL_KEYS if k not in raw]
    if missing:
        _reject(f"{where}.{name} عجلة جزئية غائب منها {missing} — "
                f"الواجهة تصدر x/y/master كاملة، وJS يحوّل المحور "
                f"الغائب إلى ‎-0.7071 صامتًا فلا يُطابَق")
    x = _num(raw["x"], f"{where}.{name}.x")
    y = _num(raw["y"], f"{where}.{name}.y")
    for axis, v in (("x", x), ("y", y)):
        if not -1.0 <= v <= 1.0:
            _reject(f"{where}.{name}.{axis} خارج [-1,1]: {v}")
    mag = math.hypot(x, y)
    if mag > _DISC_TOL:
        _reject(f"موضع عجلة {where}.{name} خارج قرص الوحدة: "
                f"sqrt(x²+y²)={mag:.4f} > 1 (الواجهة تلجمه، "
                f"والتصدير يرفض بدل التقصيص الصامت)")
    if mag > 1.0:
        x, y = x / mag, y / mag
    master = _int_in(raw["master"],
                     f"{where}.{name}.master", -100, 100)
    return {"x": _r4(x), "y": _r4(y), "master": master}


def _normalize_curve(raw, where: str):
    if not isinstance(raw, list):
        _reject(f"{where} ليست قائمة نقاط: {raw!r}")
    if not 2 <= len(raw) <= 12:
        _reject(f"{where} عدد نقاطها {len(raw)} خارج [2,12] "
                f"(سقف محرر المنحنيات في الواجهة)")
    pts = []
    for i, p in enumerate(raw):
        if not isinstance(p, (list, tuple)) or len(p) != 2:
            _reject(f"{where}[{i}] ليست نقطة [x,y]: {p!r}")
        x = _num(p[0], f"{where}[{i}].x")
        y = _num(p[1], f"{where}[{i}].y")
        if not 0.0 <= x <= 1.0 or not 0.0 <= y <= 1.0:
            _reject(f"{where}[{i}] خارج [0,1]: {p!r} — تُرفض لا تُقصّ")
        pts.append([_r4(x), _r4(y)])
    if pts[0][0] != 0.0 or pts[-1][0] != 1.0:
        _reject(f"{where} طرفاها يجب أن يكونا x=0 وx=1 كما تصدرهما "
                f"الواجهة: أول x={pts[0][0]} وآخر x={pts[-1][0]}")
    for (x0, _), (x1, _) in zip(pts, pts[1:]):
        if x1 - x0 < 0.01:
            _reject(f"{where} نقطتان أقرب من 0.01 في x ({x0}، {x1}) — "
                    f"محرر الواجهة يدمجهما، والتصدير يرفض بدل الدمج "
                    f"الصامت")
    return pts


def _neutral_grade() -> dict:
    return {"bright": 100, "contrast": 100, "sat": 100, "hue": 0,
            "wheels": {w: {"x": 0.0, "y": 0.0, "master": 0}
                       for w in WHEELS},
            "curves": {c: [[0.0, 0.0], [1.0, 1.0]]
                       for c in CURVE_CHANNELS}}


def _normalize_grade(raw, where: str) -> dict:
    if raw is None:
        return _neutral_grade()
    if not isinstance(raw, dict):
        _reject(f"{where}.grade ليست قاموسًا: {raw!r}")
    for k in raw:
        if k not in (*SLIDERS, "wheels", "curves"):
            _reject(f"مفتاح مجهول في {where}.grade: {k!r} (المسموح "
                    f"bright/contrast/sat/hue/wheels/curves)")
    grade = _neutral_grade()
    for name, (_default, lo, hi) in SLIDERS.items():
        if name in raw:
            grade[name] = _int_in(raw[name], f"{where}.grade.{name}",
                                  lo, hi)
    wheels = raw.get("wheels")
    if wheels is not None:
        if not isinstance(wheels, dict):
            _reject(f"{where}.grade.wheels ليست قاموس عجلات: {wheels!r}")
        for k in wheels:
            if k not in WHEELS:
                _reject(f"عجلة مجهولة في {where}.grade.wheels: {k!r}")
        for w in WHEELS:
            if w in wheels:
                grade["wheels"][w] = _normalize_wheel(
                    w, wheels[w], f"{where}.grade.wheels")
    curves = raw.get("curves")
    if curves is not None:
        if not isinstance(curves, dict):
            _reject(f"{where}.grade.curves ليست قاموس قنوات: {curves!r}")
        for k in curves:
            if k not in CURVE_CHANNELS:
                _reject(f"قناة منحنى مجهولة في {where}.grade.curves: "
                        f"{k!r} (المسموح y/r/g/b)")
        for c in CURVE_CHANNELS:
            if c in curves:
                grade["curves"][c] = _normalize_curve(
                    curves[c], f"{where}.grade.curves.{c}")
    return grade


def _label(index: int) -> str:
    return f"{index + 1:02d}"


def _extract_nodes(spec) -> tuple[list, str, dict]:
    """spec ← (عقد خام، صيغة المصدر، بيانات وصفية للتحقق)."""
    if isinstance(spec, (str, bytes)):
        nodes, _fmt, meta = _extract_nodes(_parse_json_spec(spec))
        return nodes, "json", meta
    if not isinstance(spec, dict) or not spec:
        _reject("ليست قاموس حالة عقد/payload غير فارغ "
                "(الهوية الصريحة هي None أو عقد محايدة/معطّلة)")
    keys = set(spec)
    if "kind" in keys or "order" in keys or "previewOnly" in keys:
        for k in keys - {"kind", "version", "previewOnly", "activeId",
                         "activeLabel", "order", "nodes", "note"}:
            _reject(f"مفتاح مجهول في payload: {k!r}")
        if spec.get("kind") != KIND:
            _reject(f"kind غير معروف في payload: {spec.get('kind')!r} "
                    f"(المتوقع {KIND!r})")
        if isinstance(spec.get("version"), bool) \
                or spec.get("version") != 1:
            _reject(f"version payload غير مدعومة: "
                    f"{spec.get('version')!r} (المدعومة 1)")
        if "previewOnly" in spec \
                and not isinstance(spec["previewOnly"], bool):
            _reject(f"previewOnly في payload ليست bool: "
                    f"{spec['previewOnly']!r}")
        if "note" in spec and not isinstance(spec["note"], str):
            _reject(f"note في payload ليست نصًا: {spec['note']!r}")
        return spec.get("nodes"), "payload", spec
    for k in keys - {"nodes", "activeId", "seq"}:
        _reject(f"مفتاح مجهول بجانب nodes: {k!r} (المسموح "
                f"nodes/activeId/seq، أو payload كامل بمفتاح kind)")
    return spec.get("nodes"), "state", spec


def _legacy_plan(spec) -> dict:
    """خطة الصيغة القديمة حرفيًا: سلسلة واحدة على البرنامج
    كاملًا. None/هوية ← applied=False؛ فاسد ← Reject مسمّى."""
    if spec is None:
        return {"applied": False, "identity": True, "legacy": False,
                "clips": [], "summary": {"windows": [], "clips": 0,
                                         "applied_clips": 0},
                "nodes": [], "chain": "", "filter": "", "stages": [],
                "warnings": [], "spec_format": "none",
                "standalone_reencode": False}
    raw_nodes, fmt, meta = _extract_nodes(spec)
    if not isinstance(raw_nodes, list) or not raw_nodes:
        _reject(f"nodes ليست قائمة عقد غير فارغة: {raw_nodes!r}")
    if len(raw_nodes) > MAX_NODES:
        _reject(f"عدد العقد {len(raw_nodes)} فوق سقف الواجهة "
                f"{MAX_NODES}")
    nodes, seen = [], set()
    for i, raw in enumerate(raw_nodes):
        where = f"nodes[{i}]"
        if not isinstance(raw, dict):
            _reject(f"{where} ليست قاموس عقدة: {raw!r}")
        for k in raw:
            if k not in ("id", "label", "type", "enabled", "grade"):
                _reject(f"مفتاح مجهول في {where}: {k!r} (المسموح "
                        f"id/label/type/enabled/grade)")
        nid = raw.get("id")
        if not isinstance(nid, str) or not nid:
            _reject(f"{where}.id ليست نصًا غير فارغ: {nid!r}")
        if nid in seen:
            _reject(f"id عقدة مكرر: {nid!r}")
        seen.add(nid)
        if "label" in raw and raw["label"] != _label(i):
            _reject(f"{where}.label متناقضة مع موضعها: "
                    f"{raw['label']!r} والمتوقع {_label(i)!r} "
                    f"(payload معدّل/تالف)")
        if "type" in raw and raw["type"] != "serial":
            _reject(f"{where}.type غير مدعومة: {raw['type']!r} "
                    f"(المدعومة serial فقط)")
        enabled = raw.get("enabled", True)
        if not isinstance(enabled, bool):
            _reject(f"{where}.enabled ليست bool: {enabled!r}")
        nodes.append({"id": nid, "label": _label(i), "type": "serial",
                      "enabled": enabled,
                      "grade": _normalize_grade(raw.get("grade"),
                                                where)})
    active_id = meta.get("activeId")
    if active_id is not None and active_id not in seen:
        _reject(f"activeId لا تطابق أي عقدة: {active_id!r}")
    if fmt == "payload":
        order = meta.get("order")
        expected = [_label(i) for i in range(len(nodes))]
        if order is not None and order != expected:
            _reject(f"order في payload متناقضة مع العقد: {order!r} "
                    f"والمتوقع {expected!r}")
        if active_id is not None and "activeLabel" in meta:
            idx = next(i for i, n in enumerate(nodes)
                       if n["id"] == active_id)
            if meta["activeLabel"] != _label(idx):
                _reject(f"activeLabel متناقضة مع activeId: "
                        f"{meta['activeLabel']!r} والمتوقع "
                        f"{_label(idx)!r}")
    if "seq" in meta:
        _int_in(meta["seq"], "seq", 1, 9999)
    active_nodes = [n for n in nodes
                    if n["enabled"] and not _grade_neutral(n["grade"])]
    identity = not active_nodes
    warnings = []
    for n in active_nodes:
        g = n["grade"]
        if g["sat"] > 150:
            warnings.append(f"عقدة {n['label']}: تشبع {g['sat']}٪ — "
                            f"قصّ قنوات متوقع")
        if g["bright"] * g["contrast"] > 22500:
            warnings.append(f"عقدة {n['label']}: سطوع×تباين عالٍ — "
                            f"قصّ إضاءات متوقع")
    stages = []
    for n in nodes:
        if not n["enabled"]:
            stages.append({"label": n["label"], "id": n["id"],
                           "enabled": False, "applied": False,
                           "steps": []})
        elif _grade_neutral(n["grade"]):
            stages.append({"label": n["label"], "id": n["id"],
                           "enabled": True, "applied": False,
                           "steps": []})
        else:
            stages.append({"label": n["label"], "id": n["id"],
                           "enabled": True, "applied": True,
                           "steps": _node_steps(n["grade"])})
    return {"applied": not identity, "identity": identity,
            "legacy": True, "clips": [],
            "summary": {"windows": [], "clips": 0,
                        "applied_clips": 0},
            "nodes": nodes,
            "chain": " > ".join(
                n["label"] + (" ON" if n["enabled"] else " BYPASS")
                for n in nodes),
            "filter": "" if identity else core_filter(nodes),
            "stages": stages, "warnings": warnings,
            "spec_format": fmt, "standalone_reencode": not identity}


def _window_num(v, name: str) -> float:
    """حد نافذة: رقم منتهٍ في [0,86400] (مرآة Photo/Transform)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _reject(f"{name} ليست رقمًا: {v!r}")
    v = float(v)
    if not math.isfinite(v):
        _reject(f"{name} غير منتهية: {v!r}")
    if v < 0 or v > 86400:
        _reject(f"{name}={v} خارج [0,86400]")
    return v


def _clips_plan(spec: dict) -> dict:
    """صيغة clips[]: سلسلة عقد كل كليب في نافذته فقط.

    رفض مسمّى قبل أي رندر: خلط مع مفاتيح قديمة/مجهول/مكرر/>64/
    start>=end/غير منتهٍ/سالب/متداخل (التجاور مسموح)/حالة
    كليب فاسدة باسم الكليب. الكل محايد ← applied=False.
    summary بالنوافذ المعلنة (الفعلية إطاريًا في تقرير
    التطبيق بعد قياس المدة/fps)."""
    mixed = set(spec) & {"nodes", "activeId", "seq", "kind",
                         "version", "previewOnly", "activeLabel",
                         "order", "note"}
    if mixed:
        _reject(f"خلط clips مع مفاتيح الصيغة القديمة "
                f"{sorted(mixed)} مرفوض — صيغة واحدة فقط")
    extra = set(spec) - {"clips", "crossfade_ms",
                         "crossfade_adjacent"}
    if extra:
        _reject(f"مفاتيح مجهولة بجانب clips: {sorted(extra)}")
    xf_ms = spec.get("crossfade_ms", 0)
    if isinstance(xf_ms, bool) \
            or not isinstance(xf_ms, (int, float)):
        _reject(f"crossfade_ms ليست رقمًا: {xf_ms!r}")
    xf_ms = float(xf_ms)
    if not math.isfinite(xf_ms) or xf_ms < 0 or xf_ms > 500:
        _reject(f"crossfade_ms={xf_ms} خارج [0,500] مرفوضة")
    xf_adj = spec.get("crossfade_adjacent", False)
    if not isinstance(xf_adj, bool):
        _reject(f"crossfade_adjacent ليست bool: "
                f"{xf_adj!r} مرفوضة — True/False صريحان فقط")
    if xf_adj and xf_ms <= 0:
        _reject("crossfade_adjacent=True بلا "
                "crossfade_ms>0 مرفوضة — طول المنحدر من "
                "crossfade_ms ولا طول افتراضي مفروض")
    clips_in = spec["clips"]
    if not isinstance(clips_in, list):
        _reject(f"clips ليست قائمة: {clips_in!r}")
    if len(clips_in) > MAX_CLIPS:
        _reject(f"{len(clips_in)} كليبًا فوق حد {MAX_CLIPS} مرفوض")
    entries, seen, warnings = [], set(), []
    for i, c in enumerate(clips_in):
        if not isinstance(c, dict):
            _reject(f"clips[{i}] ليس كائنًا: {c!r}")
        cid = c.get("clip")
        extra = set(c) - {"clip", "start", "end", "state"}
        if extra:
            _reject(f"{cid or i}: مفاتيح كليب مجهولة {sorted(extra)}")
        if not isinstance(cid, str) or not cid.strip():
            _reject(f"clips[{i}].clip معرف غائب/غير نصي: {cid!r}")
        if cid in seen:
            _reject(f"{cid}: معرف كليب مكرر مرفوض")
        seen.add(cid)
        if "start" not in c or "end" not in c:
            _reject(f"{cid}: نافذة start/end غائبة")
        start = _window_num(c["start"], f"{cid}.start")
        end = _window_num(c["end"], f"{cid}.end")
        if start >= end:
            _reject(f"{cid}: نافذة فارغة start={start} >= "
                    f"end={end} مرفوضة")
        try:
            sub = _legacy_plan(c.get("state"))
        except Reject as e:
            _reject(f"{cid}: " + str(e).removeprefix(
                "color_node_graph مرفوضة: "))
        entry_warnings = [f"{cid}: {w}" for w in sub["warnings"]]
        entries.append({
            "clip": cid, "start": start, "end": end,
            "applied": sub["applied"], "identity": sub["identity"],
            "nodes": sub["nodes"], "chain": sub["chain"],
            "stages": sub["stages"], "filter": sub["filter"],
            "state_format": sub["spec_format"],
            "warnings": entry_warnings})
        warnings += entry_warnings
    entries.sort(key=lambda e: e["start"])
    for a, b in zip(entries, entries[1:]):
        if b["start"] < a["end"] - 1e-6:
            _reject(f"نوافذ متداخلة {a['clip']} "
                    f"[{a['start']},{a['end']}] و{b['clip']} "
                    f"[{b['start']},{b['end']}] مرفوضة "
                    "(التجاور مسموح)")
    adjacent_pairs = [[a["clip"], b["clip"]]
                      for a, b in zip(entries, entries[1:])
                      if abs(b["start"] - a["end"]) <= 1e-6]
    if xf_adj and not adjacent_pairs:
        _reject("crossfade_adjacent=True بلا زوج نوافذ "
                "متجاورة (نهاية كليب = بداية التالي) "
                "مرفوضة — لا حد مشترك يُمزج مباشرة")
    applied = any(e["applied"] for e in entries)
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms,
            "clips": entries, "nodes": [],
            "chain": " | ".join(
                f"{e['clip']}[{e['start']:g}-{e['end']:g}]: "
                f"{e['chain'] or 'هوية'}" for e in entries),
            "filter": "",
            "stages": [dict(s, clip=e["clip"])
                       for e in entries for s in e["stages"]],
            "warnings": warnings,
            "summary": {
                "windows": [{"clip": e["clip"],
                             "start": e["start"], "end": e["end"],
                             "applied": e["applied"],
                             "chain": e["chain"]}
                            for e in entries],
                "clips": len(entries),
                "crossfade_ms": xf_ms,
                "applied_clips": sum(e["applied"]
                                     for e in entries)},
            "standalone_reencode": applied}
    if xf_adj:
        # غائب/False: لا مفتاح جديد — الخطة القائمة حرفيًا
        plan["crossfade_adjacent"] = True
        plan["adjacent_pairs"] = adjacent_pairs
        plan["summary"]["crossfade_adjacent"] = True
        plan["summary"]["adjacent_pairs"] = adjacent_pairs
    return plan


def color_node_graph_plan(spec) -> dict:
    """تحقق opt-in بلا رندر ولا ملفات: None/هوية ← applied=False؛
    فاسد ← Reject مسمّى. صيغة clips[] لكل كليب في نافذته، أو
    قديمة على البرنامج كاملًا بسلوكها الحرفي (legacy=True)؛
    الخلط رفض مسمّى."""
    parsed = _parse_json_spec(spec) \
        if isinstance(spec, (str, bytes)) else spec
    if isinstance(parsed, dict) and "clips" in parsed:
        return _clips_plan(parsed)
    if isinstance(parsed, dict) and (
            "crossfade_ms" in parsed
            or "crossfade_adjacent" in parsed):
        _reject("crossfade_ms/crossfade_adjacent بلا clips "
                "مرفوضة — حدود نوافذ صيغة clips[] فقط، "
                "والصيغة القديمة العالمية بسلوكها الحرفي "
                "بلا crossfade")
    return _legacy_plan(spec)


def _node_steps(grade: dict) -> list:
    steps = []
    if grade["bright"] != 100 or grade["contrast"] != 100:
        steps.append("sliders-linear")
    if grade["sat"] != 100:
        steps.append("saturate")
    if grade["hue"] != 0:
        steps.append("hue-rotate")
    if not _wheels_neutral(grade["wheels"]):
        steps.append("wheels")
    if not _curves_neutral(grade["curves"]):
        steps.append("curves-table17")
    return steps


# ------------------------------------------------------------ فلاتر ffmpeg
def _fmt_num(v: float) -> str:
    return f"{v:.10g}"


def _lutrgb(exprs: dict) -> str:
    return "lutrgb=" + ":".join(f"{ch}='{exprs[ch]}'"
                                 for ch in CHANNELS)


def _linear_filter(slope: float, intercept: float) -> str:
    expr = (f"255*clip({_fmt_num(slope)}*val/255"
            f"+({_fmt_num(intercept)}),0,1)")
    return _lutrgb({ch: expr for ch in CHANNELS})


def _mixer_filter(mat) -> str:
    names = (("rr", "rg", "rb"), ("gr", "gg", "gb"), ("br", "bg", "bb"))
    parts = []
    for i in range(3):
        for j in range(3):
            v = mat[i][j]
            if not -2.0 <= v <= 2.0:
                _reject(f"معامل مصفوفة لون خارج [-2,2] لفلتر "
                        f"colorchannelmixer: {v}")
            parts.append(f"{names[i][j]}={v:.6f}")
    return "colorchannelmixer=" + ":".join(parts)


def _wheels_filter(wheels: dict) -> str:
    gr = grade_from_wheels(wheels)
    exprs = {}
    for ch in CHANNELS:
        lift = _fmt_num(gr["lift"][ch])
        exprs[ch] = (
            f"255*clip({_fmt_num(gr['gain'][ch])}"
            f"*pow(clip((1-({lift}))*val/255+({lift}),0,1),"
            f"{_fmt_num(gr['gammaExp'][ch])})"
            f"+({_fmt_num(gr['offset'][ch])}),0,1)")
    return _lutrgb(exprs)


def _table_expr(lut) -> str:
    """جدول 17 قيمة ← تعبير lutrgb قطعي خطي مطابق لـtype=table."""
    segs = []
    for i in range(len(lut) - 1):
        a, b = lut[i], lut[i + 1]
        segs.append(f"({_fmt_num(a)}+({_fmt_num(b - a)})"
                    f"*(val/255*16-{i}))")
    expr = segs[-1]
    for i in range(len(segs) - 2, -1, -1):
        thr = _fmt_num((i + 1) * 255 / 16)
        expr = f"if(lt(val,{thr}),{segs[i]},{expr})"
    return f"255*clip({expr},0,1)"


def core_filter(nodes) -> str:
    """سلسلة مراحل العقد المفعّلة في RGB (بلا scale الدخول/الخروج)."""
    parts = []
    for node in nodes:
        if not node["enabled"]:
            continue
        g = node["grade"]
        if _grade_neutral(g):
            continue
        b, c = g["bright"] / 100.0, g["contrast"] / 100.0
        if b != 1 or c != 1:
            parts.append(_linear_filter(b * c, (1 - c) / 2))
        if g["sat"] != 100:
            parts.append(_mixer_filter(
                _saturate_matrix(g["sat"] / 100.0)))
        if g["hue"] != 0:
            parts.append(_mixer_filter(_hue_matrix(g["hue"])))
        if not _wheels_neutral(g["wheels"]):
            parts.append(_wheels_filter(g["wheels"]))
        if not _curves_neutral(g["curves"]):
            luts = channel_luts(g["curves"])
            parts.append(_lutrgb({ch: _table_expr(luts[ch])
                                  for ch in CHANNELS}))
    return ",".join(parts)


# ------------------------------------------------------------ تطبيق ffmpeg
def _probe(path: str) -> dict:
    p = subprocess.run(
        [FFPROBE, "-v", "error", "-show_streams", "-show_format",
         "-of", "json", path], capture_output=True, timeout=120)
    if p.returncode != 0:
        raise Reject(f"إدخال غير قابل للفحص (ffprobe): {path} — "
                     f"{p.stderr.decode('utf-8', 'replace')[-300:]}")
    try:
        return json.loads(p.stdout.decode("utf-8", "replace"))
    except ValueError:
        raise Reject(f"مخرجات ffprobe غير صالحة لملف: {path}")


def _input_color(stream: dict) -> tuple[dict, list]:
    warns = []
    space = stream.get("color_space") or ""
    matrix = _MATRIX.get(space)
    if matrix is None:
        matrix = "bt709"
        warns.append(f"مصفوفة لون المصدر غير موسومة/غير معروفة "
                     f"({space or 'غائبة'}) — افتُرضت bt709")
    rng = stream.get("color_range") or ""
    if rng not in ("tv", "pc"):
        warns.append(f"مدى لون المصدر غير موسوم ({rng or 'غائب'}) "
                     f"— افتُرض tv (محدود)")
        rng = "tv"
    return {"matrix": matrix, "range": rng,
            "pix_fmt": stream.get("pix_fmt") or "",
            "color_space": space or None,
            "primaries": stream.get("color_primaries") or "bt709",
            "transfer": stream.get("color_transfer") or "bt709",
            "assumed": bool(warns)}, warns


def build_filter_chain(nodes, color: dict) -> str:
    """سلسلة كاملة: مصدر ← RGB كامل المدى ← عقد ← yuv420p."""
    core = core_filter(nodes)
    flags = "flags=accurate_rnd+full_chroma_int"
    back = (f"scale=in_range=pc:out_range=tv:"
            f"out_color_matrix={color['matrix']}:{flags},format=yuv420p")
    if color["pix_fmt"].startswith(("rgb", "bgr", "gbr")):
        return f"format=rgb24,{core},{back}"
    into = (f"scale=in_color_matrix={color['matrix']}:"
            f"in_range={color['range']}:"
            f"out_color_matrix={color['matrix']}:out_range=pc:{flags},"
            f"format=rgb24")
    return f"{into},{core},{back}"


def _fps_of(stream: dict) -> float:
    """fps من r_frame_rate ثم avg_frame_rate؛ صفر/فاسد ← Reject."""
    for key in ("r_frame_rate", "avg_frame_rate"):
        num, _, den = str(stream.get(key) or "").partition("/")
        try:
            fps = float(num) / float(den or 1)
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if math.isfinite(fps) and fps > 0:
            return fps
    _reject("fps المصدر غير قابل للقياس لنوافذ clips "
            f"(r_frame_rate={stream.get('r_frame_rate')!r})")


def _clips_graph(plan: dict, color: dict, fps: float,
                 duration, frames) -> tuple:
    """تقسيم [0,المدة] عند حدود النوافذ إطاريًا + غراف مقاطع.

    كل مقطع trim بحدود round(t*fps) وsetpts لصفره؛ مقطع الكليب
    المفعّل build_filter_chain(nodes) القائمة، والفجوة/المحايد
    هوية passthrough، ثم concat فيديو فقط والصوت copy من
    الأصل. يرجع (graph, warnings, segments) ويكتب في كل entry
    effective_end وحدّيه الإطاريين. رفض مسمّى قبل الرندر:
    start عند/بعد المدة، نافذة أضيق من إطار، تداخل إطاري."""
    if duration is None or not math.isfinite(duration) \
            or duration <= 0:
        _reject(f"مدة برنامج غير قابلة للقياس لنوافذ clips: "
                f"{duration!r}")
    total = frames if frames and frames > 0 \
        else int(round(duration * fps))
    if total <= 0:
        _reject("مدة/إطارات برنامج صفرية لنوافذ clips")
    warnings, entries = [], plan["clips"]
    for e in entries:
        cid = e["clip"]
        if e["start"] >= duration:
            _reject(f"{cid}: start={e['start']} عند/بعد مدة "
                    f"البرنامج {round(duration, 3)} مرفوض")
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
            _reject(f"{cid}: start={e['start']} بعد آخر إطار "
                    "في البرنامج مرفوض")
        if e["_f1"] <= e["_f0"]:
            _reject(f"{cid}: نافذة [{e['start']},{e['end']}] "
                    f"أضيق من إطار بعد تقريب حدودها عند "
                    f"fps={fps:g} مرفوضة")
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
            _reject(f"نوافذ {a['clip']} و{b['clip']} تتداخل "
                    "إطاريًا بعد تقريب الحدود مرفوضة")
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
    report = [{"start": round(sg["f0"] / fps, 3),
               "end": round(sg["f1"] / fps, 3),
               "clip": sg["entry"]["clip"] if sg["entry"] else None,
               "rendered": sg["rendered"]} for sg in segments]
    parts = [f"[0:v]split={len(segments)}"
             + "".join(f"[sp{i}]" for i in range(len(segments)))]
    xf_ms = plan.get("crossfade_ms", 0)
    adj_on = plan.get("crossfade_adjacent") is True

    def _ramp_frames(sg):
        # طول منحدر المقطع إطاريًا بلا شرط rendered: زوج متجاور
        # يرندر طرفيه ولو هوية أحدهما (بفرع identity)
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
                    _reject(
                        f"زوج متجاور {a['entry']['clip']}"
                        f"/{b['entry']['clip']} مقطعاه إطار واحد "
                        "لكل منهما — لا إطارات منحدر للمزج "
                        "المباشر المطلوب صراحة مرفوض صفر ناتج")
                _pairs += 1
                right_direct[i] = left_direct[i + 1] = True
        if not _pairs:
            _reject("crossfade_adjacent=True بلا حد "
                    "مشترك إطاري بين نافذتين متجاورتين "
                    "مرفوضة صفر ناتج")
        for i, rep_seg in enumerate(report):
            rep_seg["adjacent_direct"] = bool(
                left_direct[i] or right_direct[i])

    def _branch(entry):
        """سلسلة فرع مزج: سلسلة عقد كليب مفعّلة أو identity."""
        if entry is not None and entry["applied"]:
            return (build_filter_chain(entry["nodes"], color)
                    + ",setsar=1,settb=AVTB")
        return f"fps={fps:g},format=yuv420p,setsar=1,settb=AVTB"

    for i, sg in enumerate(segments):
        trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                f":end_frame={sg['f1']},setpts=PTS-STARTPTS")
        seg_frames = sg["f1"] - sg["f0"]
        ramp_f = min(max(1, int(round(xf_ms / 1000 * fps))),
                     seg_frames // 2) \
            if xf_ms > 0 and seg_frames >= 2 else 0
        if adj_on and sg["entry"] is not None \
                and (left_direct[i] or right_direct[i]):
            # مزج مباشر حول الحد المشترك: أساس سلسلة الطرف
            # السابق (أو السلسلة نفسها) وفوقه سلسلة التالي
            # بـalpha smoothstep واحد بعيّنة مركز الإطار
            # ممتد بمنحدرَي الطرفين، بلا مرور بالهوية عند
            # الحد المشترك؛ منحدر الهوية عند الطرف الخارجي
            # فقط. كليب هوية يشارك بفرع identity نفسه.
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
                parts.append(f"[adj{i}in{j}]{_branch(entry)}"
                             f"[adj{i}b{j}]")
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
                parts.append(
                    f"[adj{i}in{len(layers)}]{_branch(None)}"
                    f"[adj{i}go]")
                parts.append(
                    f"[adj{i}go][adj{i}ga]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB[st{i}]")
            continue
        if sg["rendered"] and ramp_f:
            # مزج smoothstep مع الهوية عند الحدين داخل
            # النافذة (مرآة عجلات التلوين): alpha خطي fade
            # بعيّنة مركز الإطار ثم lutyuv يحوّله smoothstep،
            # وoverlay فوق الهوية؛ المدة/الإطارات بلا تغيير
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
            chain = build_filter_chain(sg["entry"]["nodes"], color)
            parts.append(trim + f",split=2[xfp{i}][xfi{i}]")
            parts.append(f"[xfp{i}]{chain},{fade}[xfpo{i}]")
            parts.append(
                f"[xfi{i}]fps={fps:g},format=yuv420p,setsar=1,"
                f"settb=AVTB[xfio{i}]")
            parts.append(
                f"[xfio{i}][xfpo{i}]overlay=0:0:format=yuv420,"
                f"setsar=1,settb=AVTB[st{i}]")
        elif sg["rendered"]:
            chain = build_filter_chain(sg["entry"]["nodes"], color)
            parts.append(trim + f",{chain},setsar=1,settb=AVTB"
                         f"[st{i}]")
        else:
            parts.append(trim + f",fps={fps:g},format=yuv420p"
                         f",setsar=1,settb=AVTB[st{i}]")
    parts.append("".join(f"[st{i}]" for i in range(len(segments)))
                 + f"concat=n={len(segments)}:v=1:a=0[vout]")
    return ";".join(parts), warnings, report


def _clips_summary(plan: dict, fps: float, segments: list) -> dict:
    """summary بالنوافذ الفعلية إطاريًا بعد قياس المدة/fps."""
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": round(e["_f0"] / fps, 3),
                     "end": round(e["_f1"] / fps, 3),
                     "declared_start": e["start"],
                     "declared_end": e["end"],
                     "effective_end": round(e["effective_end"], 3),
                     "applied": e["applied"],
                     "chain": e["chain"]}
                    for e in plan["clips"]],
        "segments": segments,
        "clips": len(plan["clips"]),
        "crossfade_ms": plan.get("crossfade_ms", 0),
        "applied_clips": sum(e["applied"] for e in plan["clips"])}
    if plan.get("crossfade_adjacent"):
        summary["crossfade_adjacent"] = True
        summary["adjacent_pairs"] = plan["adjacent_pairs"]
    return summary


def _validate_encode(crf, preset, timeout) -> None:
    if isinstance(crf, bool) or not isinstance(crf, int) \
            or not 0 <= crf <= 51:
        _reject(f"crf خارج عدد صحيح 0..51: {crf!r}")
    if preset not in _PRESETS:
        _reject(f"preset غير معروف: {preset!r}")
    if isinstance(timeout, bool) \
            or not isinstance(timeout, (int, float)) \
            or not math.isfinite(timeout) or timeout <= 0:
        _reject(f"timeout غير صالح: {timeout!r}")


def apply_color_node_graph(src, dst, spec, crf=16, preset="medium",
                           timeout=1800) -> dict:
    """تطبيق السلسلة من src إلى dst جديد ذريًا (tmp بجانب dst ثم
    رابط صلب لا يكتب فوق قائم). هوية ← applied=False بلا إنشاء/
    لمس أي ملف. فاسد/مصدر تالف/dst قائم ← Reject قبل الرندر
    وبصفر ناتج، وأي فشل ffmpeg يترك src وdst كما هما بلا tmp
    متبقٍّ. الصوت منسوخ copy."""
    plan = color_node_graph_plan(spec)
    _validate_encode(crf, preset, timeout)
    if not plan["applied"]:
        return {**plan, "output": None, "audio": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not src or not os.path.isfile(src):
        _reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _reject(f"مسار إخراج غير صالح: {dst!r}")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_color_node_graph_file(
            src, spec, crf=crf, preset=preset, timeout=timeout)
    if os.path.lexists(dst):
        _reject(f"مسار إخراج قائم لا يُكتب فوقه: {dst} "
                f"(احذفه باعتمادك أو اختر اسمًا آخر)")
    info = _probe(src)
    streams = info.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if not vids:
        _reject(f"لا قناة فيديو في الإدخال: {src}")
    v = vids[0]
    if (v.get("color_transfer") or "") in _HDR_TRC:
        _reject(f"مصدر HDR ({v['color_transfer']}) مرفوض: صيغة "
                f"عقد المعاينة sRGB ولا تُطبق على PQ/HLG بصمت")
    color, color_warns = _input_color(v)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = None
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        pass
    seg_warns, segments, summary = [], [], None
    if plan["legacy"]:
        chain = build_filter_chain(plan["nodes"], color)
        graph = None
    else:
        fps = _fps_of(v)
        frames = v.get("nb_frames")
        frames = int(frames) if str(frames).isdigit() else None
        graph, seg_warns, segments = _clips_graph(
            plan, color, fps, duration, frames)
        summary = _clips_summary(plan, fps, segments)
        chain = graph
    dst_dir = os.path.dirname(os.path.abspath(dst))
    os.makedirs(dst_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".عقد-تلوين-", suffix=".mp4",
                                dir=dst_dir)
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
               "-color_primaries", color["primaries"],
               "-color_trc", color["transfer"],
               "-colorspace", color["color_space"] or "bt709",
               "-color_range", "tv", "-c:a", "copy", tmp]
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
        out_info = _probe(tmp)
        if not any(s.get("codec_type") == "video"
                   for s in out_info.get("streams") or []) \
                or os.path.getsize(tmp) == 0:
            raise RuntimeError("ناتج ffmpeg بلا قناة فيديو/فارغ — "
                               "لم يُستبدل شيء")
        with open(tmp, "rb") as fh:
            os.fsync(fh.fileno())
        os.link(tmp, dst)       # ذري ولا يكتب فوق قائم أبدًا
        os.unlink(tmp)
        tmp = None
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
    note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ "
            "الناتج yuv420p ‏8-بت بوسوم لون المصدر")
    if not plan["legacy"]:
        note += ("؛ سلسلة عقد كل كليب في نافذته فقط وخارج "
                 "النوافذ هوية، بتقسيم إطاري round(t*fps) "
                 "وconcat")
        if plan.get("crossfade_adjacent"):
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep مباشر بين سلسلتي عقدتي "
                     "المتجاورين حول الحد المشترك بلا مرور "
                     "بالهوية، والأطراف الخارجية منحدر هوية، "
                     "بلا تغيير مدة/إطارات")
        elif plan.get("crossfade_ms", 0) > 0:
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep مع الهوية عند حدود النوافذ "
                     "داخلها")
    return {**plan, "filter": chain,
            **({"core_filter": plan["filter"]}
               if plan["legacy"] else
               {"summary": summary, "segments": segments}),
            "output": dst, "audio": "copy" if has_audio else "none",
            "input_color": color, "duration_s": duration,
            "warnings": plan["warnings"] + seg_warns + color_warns,
            "note": note}


def apply_color_node_graph_file(path, spec, crf=16, preset="medium",
                                timeout=1800) -> dict:
    """تطبيق في مكان الملف نفسه ذريًا: هوية ← بلا لمس؛ فشل ←
    الأصل سليم؛ الإحلال الأخير replace واحد."""
    plan = color_node_graph_plan(spec)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    fd, staging = tempfile.mkstemp(
        prefix=".عقد-تلوين-", suffix=".mp4",
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)               # اسم فريد فقط؛ الكتابة ذرية هناك
    try:
        rep = apply_color_node_graph(path, staging, spec, crf=crf,
                                     preset=preset, timeout=timeout)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


# ------------------------------------------------------------ CLI
def _cli(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Color Node Graph للتصدير")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("خطة", "plan"):
        p = sub.add_parser(name)
        p.add_argument("--spec-json")
        p.add_argument("--spec-file")
    for name in ("تطبيق", "apply"):
        p = sub.add_parser(name)
        p.add_argument("src")
        p.add_argument("dst", nargs="?")
        p.add_argument("--spec-json")
        p.add_argument("--spec-file")
        p.add_argument("--crf", type=int, default=16)
        p.add_argument("--preset", default="medium")
    a = ap.parse_args(argv)
    spec = None
    if a.spec_file:
        with open(a.spec_file, encoding="utf-8") as fh:
            spec = fh.read()          # نص: يكشف المفاتيح المكررة
    elif a.spec_json is not None:
        spec = a.spec_json
    try:
        if a.cmd in ("خطة", "plan"):
            rep = color_node_graph_plan(spec)
        elif a.dst:
            rep = apply_color_node_graph(a.src, a.dst, spec,
                                         crf=a.crf, preset=a.preset)
        else:
            rep = apply_color_node_graph_file(a.src, spec,
                                              crf=a.crf,
                                              preset=a.preset)
    except Reject as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2
    except RuntimeError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
