#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Power Window للتصدير — وحدة backend مستقلة تطبّق حالة PowerWindow
واجهة برنامج.py (معاينة Canvas فقط حاليًا) على ملف فيديو فعليًا عبر
ffmpeg، opt-in صريح، بنفس عقد qualifier-تصدير.py.

صيغة spec المقبولة (مطابقة لحالة الواجهة وJSON المصدّر منها):
  1) None                                   ← هوية، بلا أي ملف/تغيير
  2) حالة PowerWindow مباشرة (جزئية مسموحة، الغائب = افتراضي الواجهة):
       {"enabled": true, "highlight": false, "invert": false,
        "showHandles": true, "shape": "ellipse",
        "cx": 0.5, "cy": 0.5, "w": 0.55, "h": 0.55, "rotation": 0,
        "feather": 20, "opacity": 100, "selPoint": 0,
        "points": [{"x": 0.32, "y": 0.28}, …],
        "inside":  {"exposure": 0, "contrast": 0, "saturation": 0},
        "outside": {"exposure": 0, "contrast": 0, "saturation": 0}}
     enabled يجب أن يكون true صراحةً للتطبيق (opt-in)؛ غيابه/false
     هوية مهما كانت بقية القيم. النطاقات كما PowerWindowLogic:
     cx/cy ‏[0,1] وw/h ‏[0.05,1] (تُقرّب r4 كتطبيع الواجهة)،
     rotation ‏[-180,180] وfeather ‏[0,50] وopacity ‏[0,100]
     وتصحيحات inside/outside ‏[-100,100] — كلها صحيحة كما
     منزلقات الواجهة (خطوة 1) —، وpoints من 3 إلى 32 نقطة
     x/y في [0,1]، وselPoint ضمن نقاطها. showHandles/selPoint
     حالة واجهة فقط لا أثر لها في البكسل.
  3) payload زر «تصدير JSON» في الواجهة حرفيًا:
       {"tool": "Story Nox Power Window", "version": 1,
        "powerWindow": {…الحالة أعلاه…}, "stats": {…}|null,
        "note": "…"}
     stats إحصاء معاينة لا يُستخدم ولا يُوثق به (يُتحقق من نوعه فقط).
  4) نص/بايتات JSON لأيٍّ من (2)/(3) — بهذا الشكل وحده تُكشف
     المفاتيح المكررة.
  5) لكل كليب في نافذته الزمنية فقط (مرآة Photo/Transform/Node):
       {"clips": [{"clip": "a", "start": 0, "end": 12.5,
                   "state": {…حالة (2) أو payload (3) أو null…}},
                  …],
        "crossfade_ms": 50,
        "crossfade_adjacent": true}  ← اختياريان opt-in
     state الغائبة/null هوية لذلك الكليب، وكل حالة مفعّلة
     opt-in بذاتها (enabled=true صراحة) وتُطبق في نافذتها فقط
     وخارج النوافذ هوية. رفض مسمّى قبل أي رندر وصفر ناتج:
     خلط clips مع مفاتيح الصيغ القديمة، مفاتيح مجهولة، معرف
     غائب/مكرر، أكثر من 64 كليبًا، نافذة فارغة/غير منتهية/
     سالبة/متداخلة (التجاور مسموح)، highlight مفعّلًا في أي
     كليب (باسمه)، وstart عند/بعد مدة البرنامج أو نافذة أضيق
     من إطار أو تداخل إطاري بعد تقريب الحدود round(t*fps).
     end بعد المدة يُقص إليها بتحذير مسمّى. الكل محايد ←
     applied=False بلا ملفات كالهوية القديمة تمامًا.
     crossfade_ms اختياري بجانب clips فقط (0..500؛ غائب/صفر
     = قطع صلب والغراف القائم حرفيًا، وفاسد/خارج النطاق أو
     مع صيغة قديمة رفض مسمّى بصفر ناتج): يمزج كل مقطع مفعّل
     مع نسخته الهوية بمنحنى smoothstep عند حدّيه داخل النافذة
     (لا يمدّها ولا يغيّر المدة/الإطارات؛ متجاوران يمران
     بالهوية عند الحد المشترك لا مزجًا مباشرًا بين حالتيهما
     ما لم يُفعَّل crossfade_adjacent opt-in بجانب clips فقط
     (bool صريح، غائب/False = الخطة والغراف والتقرير القائمة
     حرفيًا بلا مفتاح جديد) فيُستبدل الحد المشترك بمزج
     smoothstep واحد ممتد حوله بمنحدرَي الطرفين بين
     حالتيهما مباشرة بلا مرور بالهوية وبلا قفزة، وكليب
     هوية داخل زوج يشارك بفرع هوية، والطرفان الخارجيان
     منحدر هوية كما كانا، وسلسلة متجاورة كل حد على حدة؛
     رفض مسمّى صفر ناتج: غير bool/True بلا
     crossfade_ms>0/بلا زوج متجاور/بلا clips/مقطعا زوج
     إطار واحد لكل منهما، والمنحدر يُكمَّم لإطارات كاملة
     round(crossfade_ms/1000*fps) بحد أدنى إطار واحد وبحد
     أقصى نصف طول المقطع، ومقطع الإطار الواحد يبقى قطعًا
     صلبًا؛ المزج alpha فوق الهوية في yuv420p بعيّنة مركز
     الإطار، وgeq يبقى على إطارات النافذة فقط).

الهوية (None أو enabled غير true أو opacity=0 أو تصحيحا داخل
وخارج صفريان) ترجع applied=False بلا إنشاء ملفات وبلا لمس الملف
القائم. highlight=true مع enabled=true رفض مسمّى لا هوية ولا
تطبيق: وضع تشخيصي في الواجهة (خارج القناع رمادي) ويتجاوز
opacity في صيغة المعاينة نفسها، فلا يمرّ إلى التصدير بصمت ولا
يُحرق في ناتج. أي فساد آخر (مفتاح مجهول/مكرر، شكل مجهول، نوع
فاسد، عدد غير صحيح حيث المنزلق صحيح، قيمة خارج النطاق،
NaN/Infinity، points فاسدة/أقل من 3/أكثر من 32، payload
متناقض) رفض مسمّى السبب قبل أي رندر وبصفر ناتج: لا تقصيص صامت
ولا إصلاح ضمني، خلافًا لتلجيم الواجهة التفاعلي. التحقق الصارم
يسبق الهوية (قيمة فاسدة تُرفض ولو مطفأة) عدا highlight الذي
لا يُرفض إلا مفعّلًا لأنه بلا أثر مطفأً.

الرياضيات مطابقة لمعاينة الواجهة حرفيًا (PowerWindowLogic في
برنامج.py): normalize/_weight/correct/_apply/process منقولة
إلى بايثون بتقريب JS ‏(Math.round = floor(v+0.5)) وr4. إحداثيات
مطبّعة بمراكز البكسل كما process: ‏px=(x+0.5)/W وpy=(y+0.5)/H.
وزن القناع: ellipse/rect بإحداثيات محلية بعد فك التدوير حول
(cx,cy)، ‏r = max(|lx|/(w/2),|ly|/(h/2)) للمستطيل أو جذر مجموع
المربعين للبيضاوي، وfeather ‏f=feather/100 ينعّم smoothstep
عبر (1+f/2-r)/f (حافة حادة عند f=0). polygon بمسافة موقّعة
لأقرب ضلع (موجبة داخلًا بفحص زوجي/فردي) وعرض تنعيم
feather/100*0.25 حول الحافة. invert يعكس الوزن، والوزن
مقرّب r4. التصحيح لكل جهة: تعريض ×(1+e/100) ثم تباين حول
128 ثم تشبع حول إضاءة 0.2126/0.7152/0.0722 مع قصّ [0,255]
وتقريب القنوات، والمزج corr=outside+(inside-outside)*w ثم
opacity فوق الأصل. rotation لا يدخل وزن polygon (النقاط
مدوّرة أصلًا في الواجهة) وcx/cy/w/h لا تدخل وزنها، وpoints
لا تدخل وزن ellipse/rect — كما المعاينة حرفيًا، مع تحذير
مسمّى عند rotation مضلع غير صفري.

اختيار الفلتر: geq بتعبير لكل قناة ينسخ الصيغة أعلاه خطوة
بخطوة (متغيرات st/ld داخل التعبير الواحد، بترتيب تقييم
يسار←يمين، وpx/py من (X+0.5)/W و(Y+0.5)/H)، فلا تقريب LUT
ولا استيفاء: التطابق مع المعاينة رياضي في RGB حتى تقريب
القناة الأخير. قيس على شبكة بكسلات كاملة ellipse/rect/
polygon مع feather/invert/opacity في الاختبارات بسماحية
معلنة ±1 لقناة (المتوقع صفر؛ الانحراف المتبقي في ملف
yuv420p من تكميم YUV محدود المدى لا الفلتر). الثمن: geq
بطيء جدًا (تعبير لكل بكسل ×3 قنوات، وpolygon يعيد حساب
مسافة كل ضلع واحتواءه في كل قناة؛ قيس على هذا الجهاز
640x360 بنحو 1.5ث/فريم ellipse و4.1ث/فريم polygon بست
نقاط و13.8ث/فريم باثنتين وثلاثين نقطة) — تمريرة
standalone للمقاطع القصيرة/الاعتماد، لا رندر طويل.

حدود صادقة:
  - تمريرة إعادة ترميز فيديو مستقلة (standalone) مثل qualifier
    والعجلات، لا مدمجة في غراف التصدير؛ الناتج yuv420p ‏8-بت
    دائمًا والألفا لا تُحفظ (format=rgb24)، وstandalone_reencode
    معلن في الخطة/التقرير.
  - تُحفظ أول قناة فيديو وكل قنوات الصوت فقط (الصوت منسوخ
    copy)؛ ترجمة/بيانات/مرفقات لا تُنقل. HDR ‏(PQ/HLG) مرفوض
    صراحة: صيغة المعاينة sRGB.
  - مصفوفة/مدى غير موسومين يُفترضان bt709/tv مع تحذير مسمّى
    في التقرير (assumed) لا بصمت.
  - لا كتابة فوق ناتج قائم: dst موجود (غير src نفسه) رفض
    مسمّى قبل الرندر، والإحلال ذري برابط صلب من tmp بجانب
    dst يفشل إن ظهر dst أثناء الرندر؛ التطبيق في المكان
    صريح وحده (apply_power_window_file) يستبدل ملفه ذريًا.
  - المعاينة تعالج فريمًا بعرض ≤320px فوق خام ثم تنسخ فلتر
    منزلقات/عجلات/منحنيات/qualifier فوقه؛ هذه الوحدة تطبّق
    Power Window وحده على كامل الدقة بلا ذلك الفلتر — ترتيب
    التركيب عند التوصيل قرار المنسق، والنتيجة البصرية
    المركّبة قد تختلف عن المعاينة.
  - الصيغة القديمة (2)/(3) نافذة عالمية على البرنامج كله
    بسلوكها الحرفي؛ صيغة clips[] (5) لكل كليب في نافذته فقط
    وخارجها هوية (مقاطع الهوية تُعاد ترميزها ضمن التمريرة
    نفسها، وgeq لا يعمل إلا على إطارات النوافذ المفعّلة
    فكلفته بقدرها لا بقدر البرنامج؛ حدود النوافذ قطع صلب
    افتراضيًا وcrossfade_ms opt-in ‏(0..500) يمزج smoothstep
    مع الهوية داخل النافذة عند الحدين بلا تغيير مدة كما (5)).
    حالة الواجهة نفسها ما
    تزال عالمية في برنامج.py؛ تجميع clips[] من كليبات
    التايملاين توصيل المنسق (عقد في تقرير التسليم)، وبدونه
    المفتاح القائم يرسل الصيغة العالمية كما هي.

الاستخدام كمكتبة (نمط تحميل برنامج.py بالمسار عبر importlib):
    mod = _load("pw", os.path.join(HERE, "power-window-تصدير.py"))
    plan = mod.power_window_plan(spec)         # تحقق بلا رندر
    rep  = mod.apply_power_window_file(path, spec)   # في مكانه ذريًا
    rep  = mod.apply_power_window(src, dst, spec)    # لملف جديد ذريًا
CLI:
    python3 power-window-تصدير.py خطة --spec-json '{"enabled":true,"inside":{"exposure":20}}'
    python3 power-window-تصدير.py تطبيق in.mp4 [out.mp4] --spec-file حالة.json
رمز الخروج: 0 نجاح/هوية، 2 رفض spec/إدخال، 1 فشل ffmpeg.
مكتبة قياسية فقط + ffmpeg/ffprobe محليان.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"

TOOL_NAME = "Story Nox Power Window"
SHAPES = ("ellipse", "rect", "polygon")
BOOL_KEYS = ("enabled", "highlight", "invert", "showHandles")
# حقل ← (افتراضي الواجهة، أدنى، أقصى) كما PowerWindowLogic.normalize
FLOAT_FIELDS = {
    "cx": (0.5, 0.0, 1.0), "cy": (0.5, 0.0, 1.0),
    "w": (0.55, 0.05, 1.0), "h": (0.55, 0.05, 1.0),
}
INT_FIELDS = {
    "rotation": (0, -180, 180), "feather": (20, 0, 50),
    "opacity": (100, 0, 100),
}
CORR_KEYS = ("exposure", "contrast", "saturation")
STATE_KEYS = BOOL_KEYS + ("shape",) + tuple(FLOAT_FIELDS) \
    + tuple(INT_FIELDS) + ("points", "selPoint", "inside", "outside")
_DEFAULT_POINTS = (
    {"x": 0.32, "y": 0.28}, {"x": 0.68, "y": 0.28},
    {"x": 0.78, "y": 0.55}, {"x": 0.62, "y": 0.78},
    {"x": 0.38, "y": 0.78}, {"x": 0.22, "y": 0.55},
)
_PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast",
            "medium", "slow", "slower", "veryslow", "placebo")
_MATRIX = {"bt709": "bt709", "bt470bg": "bt601", "smpte170m": "bt601",
           "bt601": "bt601", "smpte240m": "smpte240", "fcc": "fcc",
           "bt2020nc": "bt2020", "bt2020c": "bt2020"}
_HDR_TRC = ("smpte2084", "arib-std-b67")
_PAYLOAD_KEYS = ("tool", "version", "powerWindow", "stats", "note")
MAX_CLIPS = 64


class Reject(ValueError):
    """spec/إدخال فاسد — رفض مسمّى السبب قبل أي رندر وبصفر ناتج."""


# ------------------------------------------------------------ رياضيات نقية
# نقل حرفي PowerWindowLogic (normalize/_weight/correct/_apply/process
# ومساعداتها) بتقريب JS وr4؛ normalize هنا متسامحة كالواجهة
# (تلجيم/افتراض) والتحقق الصارم للتصدير في _normalize_state أدناه.
def _r4(v: float) -> float:
    """تقريب الواجهة: Math.round(v*10000)/10000 (نحو +∞ عند النصف)."""
    if not math.isfinite(v):
        return v
    return math.floor(v * 10000 + 0.5) / 10000


def _round_js(v: float) -> int:
    """Math.round: floor(v+0.5) حتى للسالب."""
    return math.floor(v + 0.5)


_JS_NUM = re.compile(
    r"^\s*[+-]?(?:Infinity|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)")


def _parse_float(v) -> float:
    """parseFloat في JS: عدد كما هو، نص ببادئة عددية، غيره NaN."""
    if isinstance(v, bool) or v is None:
        return math.nan
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        m = _JS_NUM.match(v)
        if not m:
            return math.nan
        try:
            return float(m.group(0))
        except ValueError:
            return math.nan
    return math.nan


def _clamp(v, lo: float, hi: float) -> float:
    """PowerWindowLogic.clamp: parseFloat وغير المنتهي ← lo."""
    v = _parse_float(v)
    if not math.isfinite(v):
        return lo
    return min(hi, max(lo, v))


def _smooth(t: float) -> float:
    t = _clamp(t, 0, 1)
    return _r4(t * t * (3 - 2 * t))


def _truthy(v) -> bool:
    """!!v في JS (القائمة/القاموس الفارغان صادقان هناك)."""
    if v is None or v is False:
        return False
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v != 0 and not math.isnan(v)
    if isinstance(v, str):
        return v != ""
    return True


def defaults() -> dict:
    """PowerWindowLogic.defaults حرفيًا (نسخة جديدة كل مرة)."""
    return {"enabled": False, "highlight": False, "invert": False,
            "showHandles": True, "shape": "ellipse",
            "cx": 0.5, "cy": 0.5, "w": 0.55, "h": 0.55, "rotation": 0,
            "feather": 20, "opacity": 100, "selPoint": 0,
            "points": [dict(p) for p in _DEFAULT_POINTS],
            "inside": {"exposure": 0, "contrast": 0, "saturation": 0},
            "outside": {"exposure": 0, "contrast": 0, "saturation": 0}}


def _corr(c) -> dict:
    """PowerWindowLogic._corr: c||{} وكل قيمة ||0 ثم تلجيم وتقريب."""
    if not isinstance(c, dict):
        c = {}
    return {k: _round_js(_clamp(c.get(k) or 0, -100, 100))
            for k in CORR_KEYS}


_MISSING = object()


def normalize(saved) -> dict:
    """PowerWindowLogic.normalize حرفيًا (متسامحة كالواجهة)."""
    d = defaults()
    s = saved if isinstance(saved, dict) else {}
    o = {}
    o["enabled"] = _truthy(s.get("enabled"))
    o["highlight"] = _truthy(s.get("highlight"))
    o["invert"] = _truthy(s.get("invert"))
    sh = s.get("showHandles", _MISSING)
    o["showHandles"] = True if sh is _MISSING else _truthy(sh)
    o["shape"] = s.get("shape") if s.get("shape") in SHAPES \
        else d["shape"]
    for k, (default, lo, hi) in FLOAT_FIELDS.items():
        v = s.get(k, _MISSING)
        o[k] = _r4(_clamp(default if v is _MISSING else v, lo, hi))
    o["rotation"] = _round_js(_clamp(s.get("rotation") or 0, -180, 180))
    for k in ("feather", "opacity"):
        default, lo, hi = INT_FIELDS[k]
        v = s.get(k, _MISSING)
        o[k] = _round_js(_clamp(default if v is _MISSING else v, lo, hi))
    pts = s.get("points")
    if not isinstance(pts, list):
        pts = d["points"]
    o["points"] = [
        {"x": _r4(_clamp(p["x"], 0, 1)), "y": _r4(_clamp(p["y"], 0, 1))}
        for p in pts[:32]
        if isinstance(p, dict)
        and math.isfinite(_parse_float(p.get("x")))
        and math.isfinite(_parse_float(p.get("y")))]
    if len(o["points"]) < 3:
        o["points"] = [dict(p) for p in d["points"]]
    o["selPoint"] = _round_js(_clamp(s.get("selPoint") or 0,
                                     0, len(o["points"]) - 1))
    o["inside"] = _corr(s.get("inside"))
    o["outside"] = _corr(s.get("outside"))
    return o


def _local(x: float, y: float, st: dict) -> tuple:
    """نقطة في إحداثيات الشكل المحلية بعد فك التدوير حول المركز."""
    a = -st["rotation"] * math.pi / 180
    dx, dy = x - st["cx"], y - st["cy"]
    return (dx * math.cos(a) - dy * math.sin(a),
            dx * math.sin(a) + dy * math.cos(a))


def point_in_polygon(x: float, y: float, pts: list) -> bool:
    """PowerWindowLogic.pointInPolygon (زوجي/فردي) حرفيًا."""
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]["x"], pts[i]["y"]
        xj, yj = pts[j]["x"], pts[j]["y"]
        if ((yi > y) != (yj > y)) \
                and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def dist_seg(px: float, py: float, a: dict, b: dict) -> float:
    """PowerWindowLogic.distSeg حرفيًا."""
    vx, vy = b["x"] - a["x"], b["y"] - a["y"]
    len2 = vx * vx + vy * vy
    t = ((px - a["x"]) * vx + (py - a["y"]) * vy) / len2 if len2 else 0
    t = _clamp(t, 0, 1)
    dx = px - (a["x"] + t * vx)
    dy = py - (a["y"] + t * vy)
    return math.sqrt(dx * dx + dy * dy)


def contains(x: float, y: float, st: dict) -> bool:
    """احتواء هندسي صرف: بلا feather وبلا invert."""
    st = normalize(st)
    if st["shape"] == "polygon":
        return point_in_polygon(x, y, st["points"])
    lx, ly = _local(x, y, st)
    qx, qy = abs(lx) / (st["w"] / 2), abs(ly) / (st["h"] / 2)
    return max(qx, qy) <= 1 if st["shape"] == "rect" \
        else qx * qx + qy * qy <= 1


def weight(x: float, y: float, st: dict) -> float:
    """وزن القناع 0..1 لحالة خام (تُطبّع أولًا كالواجهة)."""
    return _weight(x, y, normalize(st))


def _weight(x: float, y: float, st: dict) -> float:
    """PowerWindowLogic._weight حرفيًا لحالة منظّفة كاملة."""
    if st["shape"] == "polygon":
        pts = st["points"]
        d = min(dist_seg(x, y, pts[i], pts[(i + 1) % len(pts)])
                for i in range(len(pts)))
        if not point_in_polygon(x, y, pts):
            d = -d
        fw = st["feather"] / 100 * 0.25
        w = (1.0 if d >= 0 else 0.0) if fw <= 0 \
            else _smooth(0.5 + d / (2 * fw))
    else:
        lx, ly = _local(x, y, st)
        qx, qy = abs(lx) / (st["w"] / 2), abs(ly) / (st["h"] / 2)
        r = max(qx, qy) if st["shape"] == "rect" \
            else math.sqrt(qx * qx + qy * qy)
        f = st["feather"] / 100
        w = (1.0 if r <= 1 else 0.0) if f <= 0 \
            else _smooth((1 + f / 2 - r) / f)
    if st["invert"]:
        w = 1 - w
    return _r4(w)


def correct(r: float, g: float, b: float, c: dict) -> tuple:
    """PowerWindowLogic.correct حرفيًا ← قنوات صحيحة 0..255."""
    e = 1 + c["exposure"] / 100
    k = 1 + c["contrast"] / 100
    s = 1 + c["saturation"] / 100
    v = [(x * e - 128) * k + 128 for x in (r, g, b)]
    lum = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    return tuple(_round_js(_clamp(lum + (x - lum) * s, 0, 255))
                 for x in v)


def apply_pixel(r: float, g: float, b: float, st: dict,
                x: float, y: float) -> list:
    """PowerWindowLogic.applyPixel: [r,g,b,w] لحالة خام."""
    return _apply(r, g, b, normalize(st), x, y)


def _apply(r: float, g: float, b: float, st: dict,
           x: float, y: float) -> list:
    """PowerWindowLogic._apply حرفيًا لحالة منظّفة كاملة.
    highlight فرع تشخيصي معاينة فقط (يُرفض في خطة التصدير)
    منقول هنا لاكتمال مطابقة الرياضيات."""
    w = _weight(x, y, st)
    ci = correct(r, g, b, st["inside"])
    co = correct(r, g, b, st["outside"])
    base = (r, g, b)
    if st["highlight"]:
        gray = _round_js(0.2126 * r + 0.7152 * g + 0.0722 * b)
        return [_round_js(gray + (ci[i] - gray) * w)
                for i in range(3)] + [w]
    op = st["opacity"] / 100
    out = []
    for i in range(3):
        corr = co[i] + (ci[i] - co[i]) * w
        out.append(_round_js(base[i] + (corr - base[i]) * op))
    return out + [w]


def process(data: list, w: int, h: int, st: dict) -> dict:
    """PowerWindowLogic.process حرفيًا: يعدّل data ‏(RGBA) في
    مكانها بمراكز البكسل ويرجع إحصاء الوزن."""
    st = normalize(st)
    count = len(data) // 4
    sel = 0
    total = 0.0
    for i in range(count):
        px = (i % w + 0.5) / w if w else 0.5
        py = (i // w + 0.5) / h if h else 0.5
        out = _apply(data[i * 4], data[i * 4 + 1], data[i * 4 + 2],
                     st, px, py)
        data[i * 4], data[i * 4 + 1], data[i * 4 + 2] = out[:3]
        total += out[3]
        if out[3] > 0.5:
            sel += 1
    return {"count": count, "selected": sel,
            "meanWeight": _r4(total / count) if count else 0,
            "selectedPct": _r4(sel / count * 100) if count else 0}


def transform_rgb(rgb, st: dict, x: float, y: float) -> tuple:
    """(r,g,b) في 0..255 + حالة منظّفة + إحداثي مطبّع ←
    ((r,g,b) بعد، وزن القناع) كما _apply (برهان بكسلي/اختبارات)."""
    out = _apply(rgb[0], rgb[1], rgb[2], st, x, y)
    return tuple(out[:3]), out[3]


def _corr_zero(c: dict) -> bool:
    return not any(c[k] for k in CORR_KEYS)


def _is_identity(st: dict) -> bool:
    """لا تغيير لأي بكسل: مطفأ، أو opacity=0، أو تصحيحا داخل
    وخارج صفريان (الشكل/feather/invert وحدهما لا يغيّران شيئًا
    حينها). highlight مفعّلًا يُرفض قبلها فلا يدخل هنا."""
    if not st["enabled"]:
        return True
    return st["opacity"] == 0 \
        or (_corr_zero(st["inside"]) and _corr_zero(st["outside"]))


# ------------------------------------------------------------ تحقق صارم
def _reject(msg: str):
    raise Reject(f"power window مرفوضة: {msg}")


def _parse_json_spec(spec) -> dict:
    """نص JSON مع كشف مفاتيح مكررة في أي مستوى ورفض NaN/Infinity."""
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
        _reject("JSON ليس كائن حالة powerWindow/payload")
    return parsed


def _strict_number(name: str, v, lo: float, hi: float,
                   integer: bool) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        _reject(f"{name} ليست عددًا منتهيًا: {v!r}")
    if integer and v != int(v):
        _reject(f"{name} ليست عددًا صحيحًا (منزلق الواجهة بخطوة 1): "
                f"{v!r}")
    if not lo <= v <= hi:
        _reject(f"{name} خارج [{lo:g},{hi:g}]: {v!r} "
                f"(الواجهة تلجّم تفاعليًا والتصدير يرفض "
                f"بدل الإصلاح الصامت)")
    return int(v) if integer else float(v)


def _strict_corr(name: str, raw) -> dict:
    if not isinstance(raw, dict):
        _reject(f"{name} ليست قاموس تصحيح: {raw!r}")
    for k in raw:
        if k not in CORR_KEYS:
            _reject(f"مفتاح مجهول في {name}: {k!r} "
                    f"(المسموح {'/'.join(CORR_KEYS)})")
    return {k: _strict_number(f"{name}.{k}", raw[k], -100, 100, True)
            if k in raw else 0 for k in CORR_KEYS}


def _strict_points(raw) -> list:
    if not isinstance(raw, list):
        _reject(f"points ليست قائمة نقاط: {raw!r}")
    if len(raw) < 3:
        _reject(f"points أقل من 3 نقاط ({len(raw)}): الواجهة "
                f"تستبدلها بالافتراضية والتصدير يرفض")
    if len(raw) > 32:
        _reject(f"points أكثر من 32 نقطة ({len(raw)}): الواجهة "
                f"تقتطعها والتصدير يرفض")
    pts = []
    for i, p in enumerate(raw):
        if not isinstance(p, dict):
            _reject(f"points[{i}] ليست قاموس نقطة: {p!r}")
        for k in p:
            if k not in ("x", "y"):
                _reject(f"مفتاح مجهول في points[{i}]: {k!r}")
        if "x" not in p or "y" not in p:
            _reject(f"points[{i}] بلا x/y كاملين: {p!r}")
        pts.append({
            "x": _r4(_strict_number(f"points[{i}].x", p["x"],
                                    0, 1, False)),
            "y": _r4(_strict_number(f"points[{i}].y", p["y"],
                                    0, 1, False))})
    return pts


def _normalize_state(raw) -> dict:
    if not isinstance(raw, dict) or not raw:
        _reject("ليست قاموس حالة powerWindow غير فارغ "
                "(الهوية الصريحة هي None أو enabled=false)")
    for k in raw:
        if k not in STATE_KEYS:
            _reject(f"مفتاح مجهول في حالة powerWindow: {k!r} "
                    f"(المسموح {'/'.join(STATE_KEYS)})")
    st = defaults()
    for k in BOOL_KEYS:
        if k in raw:
            if not isinstance(raw[k], bool):
                _reject(f"{k} ليست قيمة منطقية true/false: {raw[k]!r}")
            st[k] = raw[k]
    if "shape" in raw:
        if raw["shape"] not in SHAPES:
            _reject(f"شكل مجهول في powerWindow: {raw['shape']!r} "
                    f"(المسموح {'/'.join(SHAPES)})")
        st["shape"] = raw["shape"]
    for k, (_default, lo, hi) in FLOAT_FIELDS.items():
        if k in raw:
            st[k] = _r4(_strict_number(k, raw[k], lo, hi, False))
    for k, (_default, lo, hi) in INT_FIELDS.items():
        if k in raw:
            st[k] = _strict_number(k, raw[k], lo, hi, True)
    if "points" in raw:
        st["points"] = _strict_points(raw["points"])
    if "selPoint" in raw:
        st["selPoint"] = _strict_number(
            "selPoint", raw["selPoint"], 0, len(st["points"]) - 1,
            True)
    for k in ("inside", "outside"):
        if k in raw:
            st[k] = _strict_corr(k, raw[k])
    return st


def _extract_state(spec) -> tuple[dict, str]:
    """spec ← (حالة خام جزئية/كاملة، صيغة المصدر)."""
    if isinstance(spec, (str, bytes)):
        return _extract_state(_parse_json_spec(spec))[0], "json"
    if not isinstance(spec, dict) or not spec:
        _reject("ليست قاموس حالة powerWindow/payload غير فارغ "
                "(الهوية الصريحة هي None أو enabled=false)")
    keys = set(spec)
    if keys & set(STATE_KEYS):
        for k in keys - set(STATE_KEYS):
            _reject(f"مفتاح مجهول بجانب حالة powerWindow: {k!r} "
                    f"(أو payload كامل بمفتاح powerWindow)")
        return spec, "state"
    for k in keys - {"tool", "version", "powerWindow", "stats",
                     "note"}:
        _reject(f"مفتاح مجهول في payload: {k!r}")
    if "powerWindow" not in spec:
        _reject("payload بلا powerWindow (الحالة الأصلية مطلوبة)")
    if "tool" in spec and spec["tool"] != TOOL_NAME:
        _reject(f"tool غير معروف في payload: {spec['tool']!r} "
                f"(المتوقع {TOOL_NAME!r})")
    if "version" in spec and (isinstance(spec["version"], bool)
                               or spec["version"] != 1):
        _reject(f"version payload غير مدعومة: {spec['version']!r} "
                f"(المدعومة 1)")
    if "stats" in spec and spec["stats"] is not None \
            and not isinstance(spec["stats"], dict):
        _reject(f"stats في payload ليست قاموسًا/null: "
                f"{spec['stats']!r}")
    if "note" in spec and not isinstance(spec["note"], str):
        _reject(f"note في payload ليست نصًا: {spec['note']!r}")
    return spec["powerWindow"], "payload"


def _state_warnings(st: dict, prefix: str = "",
                    slow: bool = True) -> list:
    """تحذيرات حالة واحدة؛ الصيغة القديمة بلا prefix وبتحذير
    بطء geq حرفيًا كما كانت، وclips[] ببادئة اسم الكليب
    وبلا تكرار تحذير البطء لكل كليب (يُعلن مرة في الخطة)."""
    warnings = []
    if _is_identity(st):
        return warnings
    if st["invert"]:
        warnings.append(f"{prefix}invert مفعّل: تصحيح inside "
                        "خارج الشكل وoutside داخله")
    if st["feather"] == 0:
        warnings.append(f"{prefix}feather=0: حافة قناع حادة "
                        "بلا تنعيم")
    if st["shape"] == "polygon" and st["rotation"]:
        warnings.append(f"{prefix}rotation={st['rotation']} "
                        f"للمضلع لا يدخل وزن القناع (النقاط "
                        f"مدوّرة أصلًا في الواجهة) — يُتجاهل "
                        f"كما المعاينة")
    if st["opacity"] < 100:
        warnings.append(f"{prefix}opacity={st['opacity']}: "
                        f"النتيجة المصححة تُمزج جزئيًا بالأصل")
    if slow:
        warnings.append("geq بطيء جدًا (نحو 1.5ث/فريم ellipse "
                        "و4.1ث/فريم polygon بست نقاط عند 640x360 "
                        "على جهاز القياس): مقاطع قصيرة/اعتماد "
                        "فقط لا رندر طويل")
    return warnings


def _check_highlight(st: dict, prefix: str = "") -> None:
    if st["enabled"] and st["highlight"]:
        _reject(f"{prefix}highlight=true مع enabled=true: وضع "
                "تشخيصي في المعاينة (خارج القناع رمادي "
                "ويتجاوز opacity) لا يُصدّر — أطفئ highlight "
                "للتصدير")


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
    """صيغة clips[]: حالة كل كليب في نافذته فقط (مرآة Photo).

    رفض مسمّى قبل أي رندر: خلط مع مفاتيح قديمة/مجهول/مكرر/>64/
    start>=end/غير منتهٍ/سالب/متداخل (التجاور مسموح) وhighlight
    مفعّلًا باسم كليبه. الكل محايد ← applied=False. مفاتيح الخطة
    العليا applied/identity/warnings كما القديمة، وsummary
    بالنوافذ المعلنة (الفعلية إطاريًا في تقرير التطبيق)."""
    mixed = set(spec) & (set(STATE_KEYS) | set(_PAYLOAD_KEYS))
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
        raw_state = c.get("state")
        if raw_state is None:
            st, fmt = defaults(), "none"
        else:
            try:
                raw, fmt = _extract_state(raw_state)
                st = _normalize_state(raw)
            except Reject as e:
                _reject(f"{cid}: " + str(e).removeprefix(
                    "power window مرفوضة: "))
        _check_highlight(st, prefix=f"{cid}: ")
        identity = _is_identity(st)
        entry_warnings = _state_warnings(
            st, prefix=f"{cid}: ", slow=False)
        entries.append({
            "clip": cid, "start": start, "end": end,
            "state": st, "state_format": fmt,
            "applied": not identity, "identity": identity,
            "filter": "" if identity else geq_filter(st),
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
    if applied:
        warnings.append(
            "geq بطيء جدًا (نحو 1.5ث/فريم ellipse و4.1ث/فريم "
            "polygon بست نقاط عند 640x360 على جهاز القياس) "
            "لكنه يعمل على إطارات النوافذ المفعّلة فقط: "
            "نوافذ قصيرة/اعتماد فقط لا رندر طويل")
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms,
            "clips": entries, "filter": "",
            "warnings": warnings,
            "summary": {
                "windows": [{"clip": e["clip"],
                             "start": e["start"], "end": e["end"],
                             "applied": e["applied"]}
                            for e in entries],
                "clips": len(entries),
                "applied_clips": sum(e["applied"]
                                     for e in entries),
                "crossfade_ms": xf_ms},
            "standalone_reencode": applied}
    if xf_adj:
        # غائب/False: لا مفتاح جديد — الخطة القائمة حرفيًا
        plan["crossfade_adjacent"] = True
        plan["adjacent_pairs"] = adjacent_pairs
        plan["summary"]["crossfade_adjacent"] = True
        plan["summary"]["adjacent_pairs"] = adjacent_pairs
    return plan


def power_window_plan(spec) -> dict:
    """تحقق opt-in بلا رندر ولا ملفات (عقد qualifier_plan):
    None/مطفأ/opacity=0/تصحيحان صفريان ← applied=False هوية؛
    فاسد أو highlight مفعّلًا ← Reject مسمّى؛ غير ذلك خطة فيها
    الحالة المنظّفة الكاملة وفلتر geq الأساسي وتحذيرات.
    صيغة clips[] لكل كليب في نافذته، أو قديمة عالمية بسلوكها
    الحرفي؛ الخلط رفض مسمّى."""
    if spec is None:
        return {"applied": False, "identity": True,
                "power_window": defaults(), "filter": "",
                "warnings": [], "spec_format": "none",
                "standalone_reencode": False}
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
    raw, fmt = _extract_state(spec)
    st = _normalize_state(raw)
    _check_highlight(st)
    identity = _is_identity(st)
    return {"applied": not identity, "identity": identity,
            "power_window": st,
            "filter": "" if identity else geq_filter(st),
            "warnings": _state_warnings(st), "spec_format": fmt,
            "standalone_reencode": not identity}


# ------------------------------------------------------------ فلتر geq
def _n(v: float) -> str:
    """ثابت عددي بدقة double كاملة حتى يطابق حساب JS."""
    return f"{v:.17g}"


def _r4_expr(e: str) -> str:
    return f"(floor(({e})*10000+0.5)/10000)"


def _weight_steps(st: dict) -> list:
    """خطوات st/ld لحساب وزن القناع في الخانة 2 من px=ld(0)
    وpy=ld(1) (مراكز البكسل المطبّعة)، بخانات مسودة 3..6.
    تنسخ _weight خطوة بخطوة: smooth مقرّبة r4 ثم invert ثم
    r4 أخيرة، ومسافة المضلع موقّعة بالاحتواء الزوجي/الفردي."""
    if st["shape"] == "polygon":
        pts = st["points"]
        dists = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            vx, vy = b["x"] - a["x"], b["y"] - a["y"]
            len2 = vx * vx + vy * vy
            if len2:
                t = (f"clip(((ld(0)-{_n(a['x'])})*{_n(vx)}"
                     f"+(ld(1)-{_n(a['y'])})*{_n(vy)})/{_n(len2)},0,1)")
                dx = f"(ld(0)-({_n(a['x'])}+{t}*{_n(vx)}))"
                dy = f"(ld(1)-({_n(a['y'])}+{t}*{_n(vy)}))"
            else:
                dx, dy = f"(ld(0)-{_n(a['x'])})", f"(ld(1)-{_n(a['y'])})"
            dists.append(f"sqrt({dx}*{dx}+{dy}*{dy})")
        d_expr = dists[-1]
        for d in reversed(dists[:-1]):
            d_expr = f"min({d},{d_expr})"
        crosses = []
        j = len(pts) - 1
        for i in range(len(pts)):
            xi, yi = pts[i]["x"], pts[i]["y"]
            xj, yj = pts[j]["x"], pts[j]["y"]
            crosses.append(
                f"if(not(eq(gt({_n(yi)},ld(1)),gt({_n(yj)},ld(1)))),"
                f"lt(ld(0),({_n(xj)}-{_n(xi)})*(ld(1)-{_n(yi)})"
                f"/({_n(yj)}-{_n(yi)})+{_n(xi)}),0)")
            j = i
        steps = [(3, d_expr), (4, f"mod({'+'.join(crosses)},2)")]
        signed = "if(ld(4),ld(3),-ld(3))"
        fw = st["feather"] / 100 * 0.25
        if fw <= 0:
            steps.append((2, f"gte({signed},0)"))
        else:
            steps.append((6, f"clip(0.5+{signed}/{_n(2 * fw)},0,1)"))
            steps.append((2, _r4_expr("ld(6)*ld(6)*(3-2*ld(6))")))
    else:
        a = -st["rotation"] * math.pi / 180
        ca, sa = _n(math.cos(a)), _n(math.sin(a))
        dx, dy = f"(ld(0)-{_n(st['cx'])})", f"(ld(1)-{_n(st['cy'])})"
        qx = f"abs(ld(3))/{_n(st['w'] / 2)}"
        qy = f"abs(ld(4))/{_n(st['h'] / 2)}"
        r = f"max({qx},{qy})" if st["shape"] == "rect" \
            else f"sqrt(({qx})*({qx})+({qy})*({qy}))"
        steps = [(3, f"({dx}*{ca}-{dy}*{sa})"),
                 (4, f"({dx}*{sa}+{dy}*{ca})"),
                 (5, r)]
        f = st["feather"] / 100
        if f <= 0:
            steps.append((2, "lte(ld(5),1)"))
        else:
            steps.append((6, f"clip((1+{_n(f / 2)}-ld(5))/{_n(f)},0,1)"))
            steps.append((2, _r4_expr("ld(6)*ld(6)*(3-2*ld(6))")))
    steps.append((2, _r4_expr("1-ld(2)" if st["invert"] else "ld(2)")))
    return steps


def _corr_steps(st: dict, ch: str) -> list:
    """خطوات تصحيح داخل (خانات 3..5) وخارج (6..8) لقناة واحدة
    تنسخ correct: قيمة القناة بعد تعريض/تباين، إضاءة RGB
    الكاملة، ثم تشبع وقصّ وتقريب. الخانة 9 للأصل."""
    steps = []
    for corr, v_slot, l_slot, out_slot in (
            (st["inside"], 3, 4, 5), (st["outside"], 6, 7, 8)):
        e = 1 + corr["exposure"] / 100
        k = 1 + corr["contrast"] / 100
        s = 1 + corr["saturation"] / 100

        def val(c):
            return f"(({c}(X,Y)*{_n(e)}-128)*{_n(k)}+128)"

        steps.append((v_slot, val(ch)))
        steps.append((l_slot,
                      f"0.2126*{val('r')}+0.7152*{val('g')}"
                      f"+0.0722*{val('b')}"))
        steps.append((out_slot,
                      f"floor(clip(ld({l_slot})"
                      f"+(ld({v_slot})-ld({l_slot}))*{_n(s)},0,255)"
                      f"+0.5)"))
    steps.append((9, f"{ch}(X,Y)"))
    return steps


def _channel_expr(st: dict, ch: str) -> str:
    """تعبير قناة واحدة ينسخ PowerWindowLogic خطوة بخطوة.
    متغيرات st/ld في ffmpeg عشر فقط (0..9): ‏0/1 إحداثيا مركز
    البكسل المطبّعان، 2 وزن القناع، 3..6 مسودة الهندسة ثم
    يعاد استعمال 3..5 لتصحيح الداخل و6..8 لتصحيح الخارج
    و9 للأصل. التخزينات تسبق الاستعمال في التعبير نفسه
    (تقييم ffmpeg يسار←يمين) فلا اعتماد على ترتيب القنوات
    ولا على بكسل سابق — والاختبارات تقارن شبكة بكسلات كاملة
    بالصيغة النقية فأي كسر ترتيب يظهر."""
    steps = [(0, "(X+0.5)/W"), (1, "(Y+0.5)/H")] \
        + _weight_steps(st) + _corr_steps(st, ch)
    op = _n(st["opacity"] / 100)
    return "+".join(f"0*st({i},{e})" for i, e in steps) \
        + f"+floor(ld(9)+((ld(8)+(ld(5)-ld(8))*ld(2))-ld(9))" \
          f"*{op}+0.5)"


def geq_filter(st: dict) -> str:
    """فلتر geq الأساسي: تعبير كل قناة مطابق لصيغة المعاينة."""
    return "geq=" + ":".join(
        f"{ch}='{_channel_expr(st, ch)}'" for ch in ("r", "g", "b"))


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
    """وسوم لون المصدر ← معاملات scale + تحذيرات افتراض مسمّاة."""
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
    pix = stream.get("pix_fmt") or ""
    return {"matrix": matrix, "range": rng, "pix_fmt": pix,
            "color_space": space or None,
            "primaries": stream.get("color_primaries") or "bt709",
            "transfer": stream.get("color_transfer") or "bt709",
            "assumed": bool(warns)}, warns


def build_filter_chain(st: dict, color: dict) -> str:
    """سلسلة كاملة: مصدر ← RGB كامل المدى ← geq ← yuv420p."""
    core = geq_filter(st)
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
    المفعّل build_filter_chain(state) القائمة (geq على إطارات
    نافذته فقط)، والفجوة/المحايد هوية passthrough، ثم concat
    فيديو فقط والصوت copy من الأصل. يرجع (graph, warnings,
    segments) ويكتب في كل entry effective_end وحدّيه الإطاريين.
    رفض مسمّى قبل الرندر: start عند/بعد المدة، نافذة أضيق من
    إطار، تداخل إطاري."""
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
        """سلسلة فرع مزج: حالة كليب مفعّلة أو identity."""
        if entry is not None and entry["applied"]:
            return (build_filter_chain(entry["state"], color)
                    + ",setsar=1,settb=AVTB")
        return f"fps={fps:g},format=yuv420p,setsar=1,settb=AVTB"

    for i, sg in enumerate(segments):
        trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                f":end_frame={sg['f1']},setpts=PTS-STARTPTS")
        if adj_on and sg["entry"] is not None \
                and (left_direct[i] or right_direct[i]):
            # مزج مباشر حول الحد المشترك (مرآة Color Node):
            # أساس حالة السابق وفوقه حالة التالي بـalpha
            # smoothstep واحد ممتد بمنحدرَي الطرفين بلا مرور
            # بالهوية؛ منحدر الهوية عند الطرف الخارجي فقط،
            # وكليب هوية يشارك بفرع identity نفسه
            seg_frames = sg["f1"] - sg["f0"]
            seg_dur = seg_frames / fps
            half = 0.5 / fps
            r_cur = _ramp_frames(sg)
            r_prev = (_ramp_frames(segments[i - 1])
                      if left_direct[i] else 0)
            r_next = (_ramp_frames(segments[i + 1])
                      if right_direct[i] else 0)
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
        if sg["rendered"]:
            chain = build_filter_chain(sg["entry"]["state"], color)
            seg_frames = sg["f1"] - sg["f0"]
            ramp_f = min(max(1, int(round(xf_ms / 1000 * fps))),
                         seg_frames // 2) \
                if xf_ms > 0 and seg_frames >= 2 else 0
            if ramp_f:
                # مزج smoothstep مع الهوية عند الحدين داخل
                # النافذة: alpha خطي fade بعيّنة مركز الإطار
                # (إزاحة نصف إطار) ثم lutyuv على الألفا
                # يحوّله smoothstep، وoverlay فوق الهوية؛
                # المدة/عدد الإطارات بلا تغيير وgeq على
                # إطارات النافذة فقط كما القطع الصلب
                ramp = ramp_f / fps
                seg_dur = seg_frames / fps
                half = 0.5 / fps
                parts.append(trim + f",split=2[xfp{i}][xfi{i}]")
                parts.append(
                    f"[xfp{i}]{chain},format=yuva420p,settb=AVTB,"
                    f"setpts='PTS+{half:.6f}/TB',"
                    f"fade=t=in:st=0:d={ramp:.6f}:alpha=1,"
                    f"fade=t=out:st={seg_dur - ramp:.6f}"
                    f":d={ramp:.6f}:alpha=1,"
                    "lutyuv=a='clip(val*val*(765-2*val)/65025"
                    "\\,0\\,255)',"
                    f"setpts='PTS-{half:.6f}/TB',setsar=1[xfpo{i}]")
                parts.append(
                    f"[xfi{i}]fps={fps:g},format=yuv420p,setsar=1,"
                    f"settb=AVTB[xfio{i}]")
                parts.append(
                    f"[xfio{i}][xfpo{i}]overlay=0:0:format=yuv420,"
                    f"setsar=1,settb=AVTB[st{i}]")
                continue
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
                     "applied": e["applied"]}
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


def apply_power_window(src, dst, spec, crf=16, preset="medium",
                       timeout=1800) -> dict:
    """تطبيق Power Window من src إلى dst جديد ذريًا (tmp بجانب
    dst ثم رابط صلب يفشل إن ظهر dst). هوية ← applied=False
    بلا إنشاء/لمس أي ملف. فاسد/مصدر تالف/dst قائم ← Reject
    قبل الرندر وبصفر ناتج، وأي فشل ffmpeg يترك src وdst
    القائم كما هما بلا tmp متبقٍّ. الصوت منسوخ copy."""
    plan = power_window_plan(spec)
    _validate_encode(crf, preset, timeout)
    if not plan["applied"]:
        return {**plan, "output": None, "audio": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not src or not os.path.isfile(src):
        _reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _reject(f"مسار إخراج غير صالح: {dst!r}")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_power_window_file(src, spec, crf=crf,
                                       preset=preset, timeout=timeout)
    if os.path.lexists(dst):
        _reject(f"مسار إخراج قائم لا يُكتب فوقه: {dst} "
                f"(اختر اسمًا جديدًا أو طبّق في المكان صراحة)")
    info = _probe(src)
    streams = info.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if not vids:
        _reject(f"لا قناة فيديو في الإدخال: {src}")
    v = vids[0]
    if (v.get("color_transfer") or "") in _HDR_TRC:
        _reject(f"مصدر HDR ({v['color_transfer']}) مرفوض: صيغة "
                f"Power Window المعاينة sRGB ولا تُطبق على "
                f"PQ/HLG بصمت")
    color, color_warns = _input_color(v)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = None
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        pass
    seg_warns, segments, summary, graph = [], [], None, None
    if plan.get("legacy", True):
        chain = build_filter_chain(plan["power_window"], color)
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
    fd, tmp = tempfile.mkstemp(prefix=".power-window-", suffix=".mp4",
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
        try:
            os.link(tmp, dst)       # ذري ولا يكتب فوق قائم أبدًا
        except FileExistsError:
            _reject(f"مسار إخراج ظهر أثناء الرندر لا يُكتب "
                    f"فوقه: {dst}")
        os.unlink(tmp)
        tmp = None
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
    note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ "
            "الناتج yuv420p ‏8-بت بوسوم لون المصدر؛ "
            "geq مطابق لصيغة المعاينة في RGB وبطيء")
    if graph is not None:
        note += ("؛ حالة كل كليب في نافذته فقط وخارج النوافذ "
                 "هوية، بتقسيم إطاري round(t*fps) وconcat، "
                 "وgeq على إطارات النوافذ المفعّلة فقط")
        if plan.get("crossfade_ms", 0) > 0:
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep مع الهوية عند حدود النوافذ "
                     "داخلها بلا تغيير مدة/إطارات")
        if plan.get("crossfade_adjacent"):
            note += ("؛ crossfade_adjacent: الحد المشترك بين "
                     "المتجاورين مزج smoothstep مباشر بين "
                     "حالتيهما بلا مرور بالهوية")
    return {**plan, "filter": chain,
            **({"core_filter": plan["filter"]}
               if graph is None else
               {"summary": summary, "segments": segments}),
            "output": dst, "audio": "copy" if has_audio else "none",
            "input_color": color, "duration_s": duration,
            "warnings": plan["warnings"] + seg_warns + color_warns,
            "note": note}


def apply_power_window_file(path, spec, crf=16, preset="medium",
                            timeout=1800) -> dict:
    """تطبيق في مكان الملف نفسه ذريًا: هوية ← بلا لمس؛
    فشل ← الأصل سليم."""
    plan = power_window_plan(spec)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    fd, staging = tempfile.mkstemp(
        prefix=".power-window-", suffix=".mp4",
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)               # اسم فريد فقط؛ الكتابة ذرية هناك
    try:
        rep = apply_power_window(path, staging, spec, crf=crf,
                                 preset=preset, timeout=timeout)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


# ------------------------------------------------------------ CLI
def _cli(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Power Window للتصدير")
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
            rep = power_window_plan(spec)
        elif a.dst:
            rep = apply_power_window(a.src, a.dst, spec, crf=a.crf,
                                     preset=a.preset)
        else:
            rep = apply_power_window_file(a.src, spec, crf=a.crf,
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
