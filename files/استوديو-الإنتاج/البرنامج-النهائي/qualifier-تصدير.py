#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Qualifier HSL للتصدير — وحدة backend مستقلة تطبّق حالة Qualifier
واجهة برنامج.py (معاينة Canvas فقط حاليًا) على ملف فيديو فعليًا عبر
ffmpeg، opt-in صريح، بنفس عقد عجلات-تلوين-تصدير.py.

صيغة spec المقبولة (مطابقة لحالة الواجهة وJSON المصدّر منها):
  1) None                                   ← هوية، بلا أي ملف/تغيير
  2) حالة Qualifier مباشرة (جزئية مسموحة، الغائب = افتراضي الواجهة):
       {"enabled": true, "highlight": false, "invert": false,
        "hueCenter": 20, "hueWidth": 60, "hueSoft": 25,
        "satLo": 10, "satHi": 100, "lumLo": 0, "lumHi": 100,
        "hueShift": 0, "satGain": 0, "lumGain": 0}
     enabled يجب أن يكون true صراحةً للتطبيق (opt-in)؛ غيابه/false
     هوية مهما كانت بقية القيم. كل الأعداد صحيحة كما منزلقات
     الواجهة (خطوة 1): hueCenter ‏[0,360] (360←0 كتطبيع الواجهة)،
     hueWidth ‏[0,360]، hueSoft ‏[0,180]، sat/lum ‏[0,100] مع
     lo≤hi، hueShift ‏[-180,180]، satGain ‏[-100,100]،
     lumGain ‏[-50,50].
  3) payload زر «تصدير JSON» في الواجهة حرفيًا:
       {"tool": "Story Nox Qualifier HSL", "version": 1,
        "qualifier": {…الحالة أعلاه…}, "stats": {…}|null, "note": "…"}
     stats إحصاء معاينة لا يُستخدم ولا يُوثق به (يُتحقق من نوعه فقط).
  4) نص/بايتات JSON لأيٍّ من (2)/(3) — بهذا الشكل وحده تُكشف
     المفاتيح المكررة.
  5) لكل كليب في نافذته الزمنية فقط (مرآة Transform/Photo/
     ColorNode/PowerWindow):
       {"clips": [{"clip": "a", "start": 0, "end": 12.5,
                   "state": {…حالة (2) أو payload (3) أو null…}},
                  …],
        "crossfade_ms": 50,
        "crossfade_adjacent": true}  ← اختياريان opt-in
     state الغائبة/null هوية لذلك الكليب، وكل حالة مفعّلة
     opt-in بذاتها (enabled=true صراحة) وتُطبق في نافذتها فقط
     وخارج النوافذ هوية. محرك كل كليب مفعّل يُختار بذاته بنفس
     بوابة Hald/‏fallback geq المعلن أدناه. رفض مسمّى قبل أي
     رندر وصفر ناتج: خلط clips مع مفاتيح الصيغ القديمة،
     مفاتيح مجهولة، معرف غائب/مكرر، أكثر من 64 كليبًا، نافذة
     فارغة/غير منتهية/سالبة/متداخلة (التجاور مسموح)، حالة
     فاسدة باسم كليبها، وstart عند/بعد مدة البرنامج أو نافذة
     أضيق من إطار أو تداخل إطاري بعد تقريب الحدود
     round(t*fps). end بعد المدة يُقص إليها بتحذير مسمّى.
     الكل محايد ← applied=False بلا ملفات كالهوية القديمة
     تمامًا.
     crossfade_ms اختياري بجانب clips فقط (0..500؛ غائب/صفر
     = قطع صلب والغراف القائم حرفيًا، وفاسد/خارج النطاق أو
     بلا clips/مع صيغة قديمة رفض مسمّى بصفر ناتج): يمزج كل
     مقطع مفعّل مع نسخته الهوية بمنحنى smoothstep عند حدّيه
     داخل النافذة أيًا كان محركه Hald أو geq (لا يمدّها ولا
     يغيّر المدة/الإطارات؛ متجاوران يمران بالهوية عند الحد
     المشترك لا مزجًا مباشرًا بين حالتيهما ما لم يُفعَّل
     crossfade_adjacent opt-in بجانب clips فقط (bool صريح،
     غائب/False = الخطة والغراف والتقرير القائمة حرفيًا بلا
     مفتاح جديد) فيُستبدل الحد المشترك بمزج smoothstep واحد
     ممتد حوله بمنحدرَي الطرفين بين حالتيهما مباشرة (كلٌّ
     بمحركه Hald/geq، وكليب هوية داخل زوج يشارك بفرع هوية)
     بلا مرور بالهوية وبلا قفزة، والطرفان الخارجيان منحدر
     هوية كما كانا، وسلسلة متجاورة كل حد على حدة؛ رفض مسمّى
     صفر ناتج: غير bool/True بلا crossfade_ms>0/بلا زوج
     متجاور/بلا clips/مقطعا زوج إطار واحد لكل منهما،
     والمنحدر يُكمَّم
     لإطارات كاملة round(crossfade_ms/1000*fps) بحد أدنى
     إطار واحد وبحد أقصى نصف طول المقطع، ومقطع الإطار
     الواحد يبقى قطعًا صلبًا؛ المزج alpha فوق الهوية في
     yuv420p بعيّنة مركز الإطار، والمحرك يبقى على إطارات
     النافذة فقط).

الهوية (None أو enabled غير true أو تصحيح صفري بلا highlight)
ترجع applied=False بلا إنشاء ملفات وبلا لمس الملف القائم. أي فساد
(مفتاح مجهول/مكرر، نوع فاسد، عدد غير صحيح، قيمة خارج النطاق،
lo>hi — الواجهة تبدّلهما تفاعليًا والتصدير يرفض —، payload متناقض)
رفض مسمّى السبب قبل أي رندر وبصفر ناتج: لا تقصيص صامت ولا إصلاح
ضمني، خلافًا لتلجيم الواجهة التفاعلي.

الرياضيات مطابقة لمعاينة الواجهة حرفيًا (QualifierLogic في برنامج.py):
  rgb→hsl (h بالدرجات، s/l في [0,1]، كلها مقرّبة r4)، وزن اختيار
  w = hueTrap × satTrap × lumTrap مقرّبًا r4، حيث hueTrap=1 داخل
  hueCenter±hueWidth/2 ويهبط خطيًا عبر hueSoft (و=1 إن width=360)،
  وsat/lum شبه منحرف بنعومة ثابتة 0.15 خارج [lo,hi]، وinvert يقلب
  w←1-w. التصحيح cor=hsl→rgb(h+hueShift, s·(1+satGain/100),
  l·(1+lumGain/100)) مع قصّ s/l إلى [0,1] وتقريب القنوات، والناتج
  round(base+(cor-base)·w) حيث base هو البكسل الأصلي، أو رمادي
  round(l·255) في وضع highlight (تشخيصي: خارج الاختيار رمادي).

اختيار الفلتر — مساران، لا تقريب صامت:
  1) سريع (الافتراضي عند التطبيق): Hald CLUT مولّد من نفس
     الرياضيات النقية (transform_rgb عند عقد الشبكة) ويُطبق
     haldclut=interp=tetrahedral. مستوى 8 (64 قيمة/قناة،
     512x512، 786432 بايت) ثم 10 عند الحاجة (100/قناة،
     1000x1000، 3000000 بايت). ملاحظة مقاسة: haldclut في ffmpeg
     يقسم الإدخال على 256 لا 255 (هوية L8: ‏128←127) فعقد
     الشبكة معوّضة: العقدة i تحمل transform عند
     min(255, i*256/(n-1)) لا i*255/(n-1) — بلا التعويض خطأ
     منهجي ~1/قناة. قبل أي رندر يُتحقق من الخطأ فعليًا على عينة
     حتمية 31848 لونًا (شبكة خطوة 15 + عشوائي LCG بذرة ثابتة +
     حلقة hue) مقابل الصيغة النقية: لا يُستخدم Hald إلا إن كان
     أقصى خطأ قناة مقاس ≤6/255 (تسامح معلن في الخطة والتقرير،
     وهو عتبة بوابة على العينة لا برهان حدّ لكل لون ممكن).
     قياسات هذا الجهاز (عينة مولّدة موسومة testsrc2، فلتر فقط):
     640x360 من 1.743ث/فريم geq إلى 0.022ث hald، و1280x720
     من 6.801 إلى 0.048ث؛ توليد L8 نحو 0.53ث وL10 نحو 2.0ث
     مرة واحدة (كاش داخل العملية لحالة+مستوى مكررين). خطأ
     مقاس على 65536 لونًا عشوائيًا: إزاحة hue افتراضية max=3،
     متوسطة (hueShift40+satGain30+lumGain10) max=6 عند L10.
  2) دقيق fallback: geq بتعبير لكل قناة ينسخ الصيغة خطوة بخطوة
     (متغيرات st/ld، تقييم يسار←يمين) فالتطابق رياضي حتى تقريب
     القناة الأخير، لكنه بطيء جدًا (الأرقام أعلاه). يُختار
     تلقائيًا وبإعلان في التقرير (fallback_reason + محاولات
     التحقق بأخطائها) حين تتجاوز العينة التسامح — يحدث عند
     حواف حادة (hueSoft صغير) أو highlight+invert أو نطاقات
     sat/lum ضيقة، حيث خطأ LUT المقاس عشرات/255 — أو حين يتعذر
     haldclut في بناء ffmpeg. plan["filter"] يبقى geq الدقيق
     (عقد الإدخال الواحد/الاحتياطي) وplan["engine"] يعلن مسار
     التطبيق؛ الاختبارات تقارن geq بشبكة ألوان كاملة حرفيًا
     وHald بالعينة والرقع.

حدود صادقة:
  - تمريرة إعادة ترميز فيديو مستقلة (standalone) مثل العجلات
    والمنحنيات، لا مدمجة في غراف التصدير؛ الناتج yuv420p ‏8-بت
    دائمًا والألفا لا تُحفظ (format=rgb24).
  - تُحفظ أول قناة فيديو وكل قنوات الصوت فقط؛ ترجمة/بيانات/مرفقات
    لا تُنقل. HDR ‏(PQ/HLG) مرفوض صراحة: صيغة المعاينة sRGB.
  - مصفوفة/مدى غير موسومين يُفترضان bt709/tv مع تحذير مسمّى في
    التقرير (assumed) لا بصمت.
  - المعاينة تعالج فريمًا بعرض ≤320px فوق خام ثم تنسخ فلتر
    منزلقات/عجلات/منحنيات فوقه؛ هذه الوحدة تطبّق Qualifier وحده
    على كامل الدقة بلا ذلك الفلتر — ترتيب التركيب عند التوصيل
    قرار المنسق، والنتيجة البصرية المركّبة قد تختلف عن المعاينة.
  - highlight وضع تشخيصي في الواجهة؛ تطبيقه هنا كما هو (رمادي
    خارج الاختيار) بتحذير مسمّى، لا يُمنع ولا يُخفى.
  - الصيغة القديمة (2)/(3) نافذة عالمية على البرنامج كله
    بسلوكها الحرفي؛ صيغة clips[] (5) لكل كليب في نافذته فقط
    وخارجها هوية (مقاطع الهوية تُعاد ترميزها ضمن التمريرة
    نفسها، وHald/geq لا يعملان إلا على إطارات النوافذ
    المفعّلة فكلفتهما بقدرها لا بقدر البرنامج؛ حدود النوافذ
    قطع صلب افتراضيًا وcrossfade_ms opt-in ‏(0..500) يمزج
    smoothstep مع الهوية داخل النافذة عند الحدين بلا تغيير
    مدة كما (5)). حالة الواجهة
    نفسها ما تزال عالمية في برنامج.py؛ تجميع clips[] من
    كليبات التايملاين توصيل المنسق (عقد في تقرير التسليم)،
    وبدونه المفتاح القائم يرسل الصيغة العالمية كما هي.

الاستخدام كمكتبة (نمط تحميل برنامج.py بالمسار عبر importlib):
    mod = _load("qualifier", os.path.join(HERE, "qualifier-تصدير.py"))
    plan = mod.qualifier_plan(spec)            # تحقق بلا رندر
    rep  = mod.apply_qualifier_file(path, spec)        # في مكانه ذريًا
    rep  = mod.apply_qualifier(src, dst, spec)         # لملف آخر ذريًا
CLI:
    python3 qualifier-تصدير.py خطة --spec-json '{"enabled":true,"hueShift":40}'
    python3 qualifier-تصدير.py تطبيق in.mp4 [out.mp4] --spec-file حالة.json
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
import time

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"

TOOL_NAME = "Story Nox Qualifier HSL"
BOOL_KEYS = ("enabled", "highlight", "invert")
# حقل ← (افتراضي الواجهة، أدنى، أقصى) كما QualifierLogic.normalize
INT_FIELDS = {
    "hueCenter": (20, 0, 360), "hueWidth": (60, 0, 360),
    "hueSoft": (25, 0, 180),
    "satLo": (10, 0, 100), "satHi": (100, 0, 100),
    "lumLo": (0, 0, 100), "lumHi": (100, 0, 100),
    "hueShift": (0, -180, 180), "satGain": (0, -100, 100),
    "lumGain": (0, -50, 50),
}
STATE_KEYS = BOOL_KEYS + tuple(INT_FIELDS)
DEFAULTS = {"enabled": False, "highlight": False, "invert": False,
            **{k: v[0] for k, v in INT_FIELDS.items()}}
_RANGE_SOFT = 0.15          # نعومة sat/lum الثابتة في الواجهة
_PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast",
            "medium", "slow", "slower", "veryslow", "placebo")
_MATRIX = {"bt709": "bt709", "bt470bg": "bt601", "smpte170m": "bt601",
           "bt601": "bt601", "smpte240m": "smpte240", "fcc": "fcc",
           "bt2020nc": "bt2020", "bt2020c": "bt2020"}
_HDR_TRC = ("smpte2084", "arib-std-b67")
# مسار Hald السريع: مستويات بالتصعيد، وتسامح بوابة التحقق المقاسة
# (أقصى خطأ قناة /255 على عينة التحقق الحتمية) قبل أي رندر.
HALD_LEVELS = (8, 10)
HALD_TOLERANCE = 6
_PAYLOAD_KEYS = ("tool", "version", "qualifier", "stats", "note")
MAX_CLIPS = 64
_HALD_CACHE = {}            # (حالة, مستوى) ← بايتات CLUT، داخل العملية
_HALD_CACHE_MAX = 8         # ≤24MB بايتات CLUT داخل العملية


class Reject(ValueError):
    """spec/إدخال فاسد — رفض مسمّى السبب قبل أي رندر وبصفر ناتج."""


# ------------------------------------------------------------ رياضيات نقية
def _r4(v: float) -> float:
    """تقريب الواجهة: Math.round(v*10000)/10000 (نحو +∞ عند النصف)."""
    return math.floor(v * 10000 + 0.5) / 10000


def _clamp(v: float, lo: float, hi: float) -> float:
    return min(hi, max(lo, v))


def _round_js(v: float) -> int:
    """Math.round: floor(v+0.5) حتى للسالب."""
    return math.floor(v + 0.5)


def rgb_to_hsl(r: float, g: float, b: float) -> tuple:
    """QualifierLogic.rgbToHsl حرفيًا (r/g/b في 0..255)."""
    r, g, b = r / 255, g / 255, b / 255
    mx, mn = max(r, g, b), min(r, g, b)
    lum = (mx + mn) / 2
    d = mx - mn
    h = s = 0.0
    if d > 0:
        s = d / (2 - mx - mn) if lum > 0.5 else d / (mx + mn)
        if mx == r:
            h = ((g - b) / d + (6 if g < b else 0)) * 60
        elif mx == g:
            h = ((b - r) / d + 2) * 60
        else:
            h = ((r - g) / d + 4) * 60
    return _r4(h), _r4(s), _r4(lum)


def hsl_to_rgb(h: float, s: float, lum: float) -> tuple:
    """QualifierLogic.hslToRgb حرفيًا ← قنوات صحيحة 0..255."""
    h = (((h % 360) + 360) % 360) / 360
    s = _clamp(s, 0, 1)
    lum = _clamp(lum, 0, 1)
    if s == 0:
        v = _round_js(lum * 255)
        return v, v, v
    q = lum * (1 + s) if lum < 0.5 else lum + s - lum * s
    p = 2 * lum - q

    def f(t):
        if t < 0:
            t += 1
        if t > 1:
            t -= 1
        if t < 1 / 6:
            return p + (q - p) * 6 * t
        if t < 1 / 2:
            return q
        if t < 2 / 3:
            return p + (q - p) * (2 / 3 - t) * 6
        return p

    return tuple(_round_js(f(h + off) * 255)
                 for off in (1 / 3, 0, -1 / 3))


def _range_weight(v: float, lo: float, hi: float, soft: float) -> float:
    w = 1.0
    if v < lo:
        w = min(w, 1 - (lo - v) / soft if soft > 0 else 0)
    if v > hi:
        w = min(w, 1 - (v - hi) / soft if soft > 0 else 0)
    return _r4(_clamp(w, 0, 1))


def qualifier_weight(hsl: tuple, st: dict) -> float:
    """QualifierLogic._weight حرفيًا لحالة منظّفة كاملة."""
    h, s, lum = hsl
    hw = 1.0
    if st["hueWidth"] < 360:
        d = abs((((h - st["hueCenter"]) % 360) + 360) % 360)
        if d > 180:
            d = 360 - d
        half = st["hueWidth"] / 2
        hw = 1.0 if d <= half else (
            _clamp(1 - (d - half) / st["hueSoft"], 0, 1)
            if st["hueSoft"] > 0 else 0.0)
    w = hw * _range_weight(s, st["satLo"] / 100, st["satHi"] / 100,
                           _RANGE_SOFT) \
        * _range_weight(lum, st["lumLo"] / 100, st["lumHi"] / 100,
                        _RANGE_SOFT)
    if st["invert"]:
        w = 1 - w
    return _r4(w)


def transform_rgb(rgb, st: dict) -> tuple:
    """(r,g,b) في 0..255 + حالة منظّفة ← ((r,g,b) بعد، وزن الاختيار)
    كما QualifierLogic._apply حرفيًا (برهان بكسلي/اختبارات)."""
    r, g, b = rgb
    hsl = rgb_to_hsl(r, g, b)
    w = qualifier_weight(hsl, st)
    if w == 0 and not st["highlight"]:
        return (r, g, b), w
    if w == 1 and not st["highlight"] and not st["hueShift"] \
            and not st["satGain"] and not st["lumGain"]:
        return (r, g, b), w
    cor = hsl_to_rgb(hsl[0] + st["hueShift"],
                     hsl[1] * (1 + st["satGain"] / 100),
                     hsl[2] * (1 + st["lumGain"] / 100))
    if st["highlight"]:
        gray = _round_js(hsl[2] * 255)
        base = (gray, gray, gray)
    else:
        base = (r, g, b)
    return tuple(_round_js(base[i] + (cor[i] - base[i]) * w)
                 for i in range(3)), w


def _is_identity(st: dict) -> bool:
    """لا تغيير لأي بكسل: مطفأ، أو تصحيح صفري بلا highlight
    (الاختيار وحده لا يغيّر شيئًا حينها مهما كان invert/النطاق)."""
    if not st["enabled"]:
        return True
    return not st["highlight"] and not st["hueShift"] \
        and not st["satGain"] and not st["lumGain"]


# ------------------------------------------------------------ تحقق صارم
def _reject(msg: str):
    raise Reject(f"qualifier مرفوضة: {msg}")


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
        _reject("JSON ليس كائن حالة qualifier/payload")
    return parsed


def _normalize_state(raw) -> dict:
    if not isinstance(raw, dict) or not raw:
        _reject("ليست قاموس حالة qualifier غير فارغ "
                "(الهوية الصريحة هي None أو enabled=false)")
    for k in raw:
        if k not in STATE_KEYS:
            _reject(f"مفتاح مجهول في حالة qualifier: {k!r} "
                    f"(المسموح {'/'.join(STATE_KEYS)})")
    st = dict(DEFAULTS)
    for k in BOOL_KEYS:
        if k in raw:
            if not isinstance(raw[k], bool):
                _reject(f"{k} ليست قيمة منطقية true/false: {raw[k]!r}")
            st[k] = raw[k]
    for k, (_default, lo, hi) in INT_FIELDS.items():
        if k not in raw:
            continue
        v = raw[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v):
            _reject(f"{k} ليست عددًا منتهيًا: {v!r}")
        if v != int(v):
            _reject(f"{k} ليست عددًا صحيحًا (منزلق الواجهة بخطوة 1): "
                    f"{v!r}")
        v = int(v)
        if not lo <= v <= hi:
            _reject(f"{k} خارج [{lo},{hi}]: {v}")
        st[k] = v
    if st["hueCenter"] == 360:      # تطبيع الواجهة: ‎%360
        st["hueCenter"] = 0
    for lo_k, hi_k in (("satLo", "satHi"), ("lumLo", "lumHi")):
        if st[lo_k] > st[hi_k]:
            _reject(f"{lo_k} أكبر من {hi_k} ({st[lo_k]}>{st[hi_k]}): "
                    f"الواجهة تبدّلهما تفاعليًا والتصدير يرفض "
                    f"بدل الإصلاح الصامت")
    return st


def _extract_state(spec) -> tuple[dict, str]:
    """spec ← (حالة خام جزئية/كاملة، صيغة المصدر)."""
    if isinstance(spec, (str, bytes)):
        return _extract_state(_parse_json_spec(spec))[0], "json"
    if not isinstance(spec, dict) or not spec:
        _reject("ليست قاموس حالة qualifier/payload غير فارغ "
                "(الهوية الصريحة هي None أو enabled=false)")
    keys = set(spec)
    if keys & set(STATE_KEYS):
        for k in keys - set(STATE_KEYS):
            _reject(f"مفتاح مجهول بجانب حالة qualifier: {k!r} "
                    f"(أو payload كامل بمفتاح qualifier)")
        return spec, "state"
    for k in keys - {"tool", "version", "qualifier", "stats", "note"}:
        _reject(f"مفتاح مجهول في payload: {k!r}")
    if "qualifier" not in spec:
        _reject("payload بلا qualifier (الحالة الأصلية مطلوبة)")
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
    return spec["qualifier"], "payload"


def _state_warnings(st: dict, prefix: str = "",
                    hald_note: bool = True) -> list:
    """تحذيرات حالة واحدة؛ الصيغة القديمة بلا prefix وبتحذير
    بوابة Hald حرفيًا كما كانت، وclips[] ببادئة اسم الكليب
    وبلا تكرار تحذير البوابة لكل كليب (يُعلن مرة في الخطة)."""
    warnings = []
    if _is_identity(st):
        return warnings
    if st["highlight"]:
        warnings.append(f"{prefix}highlight مفعّل: خارج الاختيار "
                        f"رمادي (وضع تشخيصي في الواجهة) — "
                        f"يُطبق كما هو")
    if st["invert"]:
        warnings.append(f"{prefix}invert مفعّل: التصحيح خارج "
                        f"النطاق المختار لا داخله")
    if st["hueWidth"] == 0 and st["hueSoft"] == 0:
        warnings.append(f"{prefix}hueWidth=0 وhueSoft=0: الاختيار "
                        f"عند مركز hue بالضبط فقط")
    if st["satGain"] == -100:
        warnings.append(f"{prefix}satGain=-100: إزالة تشبع كاملة "
                        f"داخل الاختيار")
    if hald_note:
        warnings.append(
            f"مسار سريع Hald CLUT (مستوى {HALD_LEVELS[0]} ثم "
            f"{HALD_LEVELS[-1]}) لا يُستخدم إلا إن كان أقصى خطأ "
            f"قناة مقاس على عينة تحقق حتمية ≤{HALD_TOLERANCE}/255 "
            f"مقابل صيغة المعاينة؛ وإلا fallback geq الدقيق "
            f"البطيء جدًا (نحو 1.7ث/فريم عند 640x360 على جهاز "
            f"القياس) معلنًا في تقرير التطبيق")
    return warnings


def _window_num(v, name: str) -> float:
    """حد نافذة: رقم منتهٍ في [0,86400] (مرآة Photo/PowerWindow)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _reject(f"{name} ليست رقمًا: {v!r}")
    v = float(v)
    if not math.isfinite(v):
        _reject(f"{name} غير منتهية: {v!r}")
    if v < 0 or v > 86400:
        _reject(f"{name}={v} خارج [0,86400]")
    return v


def _clips_plan(spec: dict) -> dict:
    """صيغة clips[]: حالة كل كليب في نافذته فقط (مرآة PowerWindow).

    رفض مسمّى قبل أي رندر: خلط مع مفاتيح قديمة/مجهول/مكرر/>64/
    start>=end/غير منتهٍ/سالب/متداخل (التجاور مسموح) وحالة
    فاسدة باسم كليبها. الكل محايد ← applied=False. مفاتيح الخطة
    العليا applied/identity/engine/warnings كما القديمة،
    وsummary بالنوافذ المعلنة (الفعلية إطاريًا في تقرير
    التطبيق)، وfilter كل كليب هو geq الدقيق الاحتياطي لحالته
    (محرك Hald/geq الفعلي لكل كليب في تقرير التطبيق)."""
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
            st, fmt = dict(DEFAULTS), "none"
        else:
            try:
                raw, fmt = _extract_state(raw_state)
                st = _normalize_state(raw)
            except Reject as e:
                _reject(f"{cid}: " + str(e).removeprefix(
                    "qualifier مرفوضة: "))
        identity = _is_identity(st)
        entry_warnings = _state_warnings(
            st, prefix=f"{cid}: ", hald_note=False)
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
            f"محرك كل كليب مفعّل بذاته: مسار سريع Hald CLUT "
            f"(مستوى {HALD_LEVELS[0]} ثم {HALD_LEVELS[-1]}) لا "
            f"يُستخدم لكليب إلا إن كان أقصى خطأ قناة مقاس على "
            f"عينة تحقق حتمية ≤{HALD_TOLERANCE}/255 مقابل صيغة "
            f"المعاينة؛ وإلا fallback geq الدقيق البطيء جدًا "
            f"(نحو 1.7ث/فريم عند 640x360 على جهاز القياس) "
            f"معلنًا باسم كليبه في تقرير التطبيق، ويعمل على "
            f"إطارات نافذته فقط")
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
            "standalone_reencode": applied,
            "engine": "identity" if not applied else
            "haldclut-verified-or-geq-fallback",
            "hald_levels": list(HALD_LEVELS),
            "tolerance": HALD_TOLERANCE if applied else None}
    if xf_adj:
        # غائب/False: لا مفتاح جديد — الخطة القائمة حرفيًا
        plan["crossfade_adjacent"] = True
        plan["adjacent_pairs"] = adjacent_pairs
        plan["summary"]["crossfade_adjacent"] = True
        plan["summary"]["adjacent_pairs"] = adjacent_pairs
    return plan


def qualifier_plan(spec) -> dict:
    """تحقق opt-in بلا رندر ولا ملفات (عقد color_wheels_plan):
    None/هوية ← applied=False؛ فاسد ← Reject مسمّى؛ غير ذلك خطة
    فيها الحالة المنظّفة الكاملة وفلتر geq الدقيق (احتياطي/عقد
    إدخال واحد) وإعلان مسار التطبيق: Hald سريع ببوابة تحقق مقاسة
    بتسامح HALD_TOLERANCE وإلا fallback geq معلن في تقرير التطبيق
    (الخطة نفسها لا ترندر ولا تتحقق بكسليًا ولا تنشئ ملفات).
    صيغة clips[] لكل كليب في نافذته، أو قديمة عالمية بسلوكها
    الحرفي؛ الخلط رفض مسمّى."""
    if spec is None:
        st = dict(DEFAULTS)
        return {"applied": False, "identity": True, "qualifier": st,
                "filter": "", "warnings": [], "spec_format": "none",
                "standalone_reencode": False, "engine": "identity",
                "hald_levels": list(HALD_LEVELS),
                "tolerance": None}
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
    identity = _is_identity(st)
    return {"applied": not identity, "identity": identity,
            "qualifier": st,
            "filter": "" if identity else geq_filter(st),
            "warnings": _state_warnings(st), "spec_format": fmt,
            "standalone_reencode": not identity,
            "engine": "identity" if identity else
            "haldclut-verified-or-geq-fallback",
            "hald_levels": list(HALD_LEVELS),
            "tolerance": None if identity else HALD_TOLERANCE}


# ------------------------------------------------------------ فلتر geq
def _n(v: float) -> str:
    return f"{v:.10g}"


def _r4_expr(e: str) -> str:
    return f"(floor(({e})*10000+0.5)/10000)"


def _range_weight_expr(var: str, lo: float, hi: float) -> str:
    return _r4_expr(
        f"clip(min(if(lt({var},{_n(lo)}),"
        f"1-({_n(lo)}-{var})/{_n(_RANGE_SOFT)},1),"
        f"if(gt({var},{_n(hi)}),1-({var}-{_n(hi)})/{_n(_RANGE_SOFT)},1)"
        f"),0,1)")


def _channel_expr(st: dict, ch: str, offset: float) -> str:
    """تعبير قناة واحدة ينسخ QualifierLogic خطوة بخطوة. متغيرات
    st/ld في ffmpeg عشر فقط (0..9) فتُعاد الخانات الميتة:
    0..2 RGB مقسومة ثم t/cor، 3 mx ثم وزن hue ثم h مصححة/360،
    4 mn ثم وزن sat ثم s مصححة، 5 d ثم وزن lum ثم l مصححة،
    6 l خام ثم w، 7 h ثم q، 8 s ثم base، 9 l ثم p. التخزينات
    تسبق الاستعمال في التعبير نفسه (تقييم ffmpeg يسار←يمين) فلا
    اعتماد على ترتيب القنوات ولا على بكسل سابق — والاختبارات
    تقارن شبكة ألوان كاملة بالصيغة النقية فأي كسر ترتيب يظهر."""
    if st["hueWidth"] >= 360:
        hw = "1"
    else:
        dist = (f"if(gt(abs(ld(7)-{st['hueCenter']}),180),"
                f"360-abs(ld(7)-{st['hueCenter']}),"
                f"abs(ld(7)-{st['hueCenter']}))")
        half = _n(st["hueWidth"] / 2)
        fall = (f"clip(1-({dist}-{half})/{st['hueSoft']},0,1)"
                if st["hueSoft"] > 0 else "0")
        hw = f"if(lte({dist},{half}),1,{fall})"
    w = "ld(3)*ld(4)*ld(5)"
    if st["invert"]:
        w = f"1-({w})"
    t = f"ld(3)+{_n(offset)}"
    steps = [
        (0, "r(X,Y)/255"), (1, "g(X,Y)/255"), (2, "b(X,Y)/255"),
        (3, "max(ld(0),max(ld(1),ld(2)))"),
        (4, "min(ld(0),min(ld(1),ld(2)))"),
        (5, "ld(3)-ld(4)"),
        (6, "(ld(3)+ld(4))/2"),
        (7, _r4_expr(
            "if(eq(ld(5),0),0,if(eq(ld(3),ld(0)),"
            "((ld(1)-ld(2))/ld(5)+if(lt(ld(1),ld(2)),6,0))*60,"
            "if(eq(ld(3),ld(1)),((ld(2)-ld(0))/ld(5)+2)*60,"
            "((ld(0)-ld(1))/ld(5)+4)*60)))")),
        (8, _r4_expr(
            "if(eq(ld(5),0),0,if(gt(ld(6),0.5),"
            "ld(5)/(2-ld(3)-ld(4)),ld(5)/(ld(3)+ld(4))))")),
        (9, _r4_expr("ld(6)")),
        (3, hw),
        (4, _range_weight_expr("ld(8)", st["satLo"] / 100,
                               st["satHi"] / 100)),
        (5, _range_weight_expr("ld(9)", st["lumLo"] / 100,
                               st["lumHi"] / 100)),
        (6, _r4_expr(w)),
        (3, f"({_t_hue(st)})"),
        (4, f"clip(ld(8)*{_n(1 + st['satGain'] / 100)},0,1)"),
        (8, "floor(ld(9)*255+0.5)" if st["highlight"]
            else f"{ch}(X,Y)"),
        (5, f"clip(ld(9)*{_n(1 + st['lumGain'] / 100)},0,1)"),
        (7, "if(lt(ld(5),0.5),ld(5)*(1+ld(4)),"
            "ld(5)+ld(4)-ld(5)*ld(4))"),
        (9, "2*ld(5)-ld(7)"),
        (0, f"if(lt({t},0),{t}+1,if(gt({t},1),{t}-1,{t}))"),
        (1, "if(eq(ld(4),0),floor(ld(5)*255+0.5),"
            "floor(if(lt(ld(0),1/6),ld(9)+(ld(7)-ld(9))*6*ld(0),"
            "if(lt(ld(0),1/2),ld(7),"
            "if(lt(ld(0),2/3),ld(9)+(ld(7)-ld(9))*(2/3-ld(0))*6,"
            "ld(9))))*255+0.5))"),
    ]
    return "+".join(f"0*st({i},{e})" for i, e in steps) \
        + "+floor(ld(8)+(ld(1)-ld(8))*ld(6)+0.5)"


def _t_hue(st: dict) -> str:
    """h مصححة مقسومة على 360 في [0,1): ‎t-floor(t) يكافئ
    (((h+shift)%360)+360)%360)/360 في الواجهة لكل h/shift."""
    t = f"(ld(7)+{st['hueShift']})/360"
    return f"{t}-floor({t})"


def geq_filter(st: dict) -> str:
    """فلتر geq الدقيق (fallback): تعبير كل قناة مطابق لصيغة
    المعاينة حرفيًا، بلا تقريب LUT."""
    return "geq=" + ":".join(
        f"{ch}='{_channel_expr(st, ch, off)}'"
        for ch, off in (("r", 1 / 3), ("g", 0), ("b", -1 / 3)))


# ------------------------------------------------------------ Hald سريع
def hald_clut(st: dict, level: int = 8) -> bytes:
    """بايتات Hald CLUT rgb24 (جانب level**3) لحالة منظّفة:
    كل عقدة = transform_rgb عند إحداثي معوّض min(255,
    i*256/(n-1)) حيث n=level**2 قيمة/قناة، لأن haldclut في
    ffmpeg يقسم الإدخال على 256 لا 255 (مقاس: هوية L8 تعطي
    128←127). ترتيب العقد b ثم g ثم r أسرع، كما haldclutsrc.
    مولّد مُحسّن ينسخ transform_rgb خطوة بخطوة (r4 والوزن
    والتصحيح) — الاختبارات تتحقق من العقد مقابل الصيغة النقية.
    الاستيفاء بين العقد هو التقريب الوحيد، وبوابته _hald_verify."""
    if level not in HALD_LEVELS:
        _reject(f"مستوى Hald غير مدعوم: {level!r} "
                f"(المدعوم {HALD_LEVELS})")
    n = level * level
    vals = [min(255.0, i * 256.0 / (n - 1)) for i in range(n)]
    unit = [v / 255.0 for v in vals]
    floor = math.floor
    hc, half, hsoft = st["hueCenter"], st["hueWidth"] / 2, \
        st["hueSoft"]
    full_hue = st["hueWidth"] >= 360
    sat_lo, sat_hi = st["satLo"] / 100, st["satHi"] / 100
    lum_lo, lum_hi = st["lumLo"] / 100, st["lumHi"] / 100
    invert, highlight = st["invert"], st["highlight"]
    hshift = st["hueShift"]
    sfac, lfac = 1 + st["satGain"] / 100, 1 + st["lumGain"] / 100
    out = bytearray(n * n * n * 3)
    i = 0
    for bi in range(n):
        b, bv = unit[bi], vals[bi]
        for gi in range(n):
            g, gv = unit[gi], vals[gi]
            gb_max = g if g > b else b
            gb_min = b if g > b else g
            for ri in range(n):
                r, rv = unit[ri], vals[ri]
                mx = r if r > gb_max else gb_max
                mn = r if r < gb_min else gb_min
                lum, d = (mx + mn) / 2, mx - mn
                if d > 0:
                    s = d / (2 - mx - mn) if lum > 0.5 \
                        else d / (mx + mn)
                    if mx == r:
                        h = ((g - b) / d
                             + (6 if g < b else 0)) * 60
                    elif mx == g:
                        h = ((b - r) / d + 2) * 60
                    else:
                        h = ((r - g) / d + 4) * 60
                else:
                    h = s = 0.0
                h = floor(h * 10000 + 0.5) / 10000
                s = floor(s * 10000 + 0.5) / 10000
                lum = floor(lum * 10000 + 0.5) / 10000
                if full_hue:
                    hw = 1.0
                else:
                    dist = abs(h - hc)
                    if dist > 180:
                        dist = 360 - dist
                    if dist <= half:
                        hw = 1.0
                    elif hsoft > 0:
                        hw = min(1.0, max(
                            0.0, 1 - (dist - half) / hsoft))
                    else:
                        hw = 0.0
                sw = 1.0
                if s < sat_lo:
                    sw = min(sw, 1 - (sat_lo - s) / _RANGE_SOFT)
                if s > sat_hi:
                    sw = min(sw, 1 - (s - sat_hi) / _RANGE_SOFT)
                sw = floor(min(1.0, max(0.0, sw)) * 10000
                           + 0.5) / 10000
                lw = 1.0
                if lum < lum_lo:
                    lw = min(lw, 1 - (lum_lo - lum) / _RANGE_SOFT)
                if lum > lum_hi:
                    lw = min(lw, 1 - (lum - lum_hi) / _RANGE_SOFT)
                lw = floor(min(1.0, max(0.0, lw)) * 10000
                           + 0.5) / 10000
                w = hw * sw * lw
                if invert:
                    w = 1 - w
                w = floor(w * 10000 + 0.5) / 10000
                if w == 0 and not highlight:
                    out[i] = floor(rv + 0.5)
                    out[i + 1] = floor(gv + 0.5)
                    out[i + 2] = floor(bv + 0.5)
                    i += 3
                    continue
                hh = (((h + hshift) % 360) + 360) % 360 / 360
                ss = min(1.0, max(0.0, s * sfac))
                ll = min(1.0, max(0.0, lum * lfac))
                if ss == 0:
                    cv = floor(ll * 255 + 0.5)
                    cor = (cv, cv, cv)
                else:
                    qq = ll * (1 + ss) if ll < 0.5 \
                        else ll + ss - ll * ss
                    pp, qmp = 2 * ll - qq, qq - (2 * ll - qq)
                    cor = []
                    for off in (1 / 3, 0.0, -1 / 3):
                        t = hh + off
                        if t < 0:
                            t += 1
                        if t > 1:
                            t -= 1
                        if t < 1 / 6:
                            f = pp + qmp * 6 * t
                        elif t < 1 / 2:
                            f = qq
                        elif t < 2 / 3:
                            f = pp + qmp * (2 / 3 - t) * 6
                        else:
                            f = pp
                        cor.append(floor(f * 255 + 0.5))
                if highlight:
                    gray = floor(lum * 255 + 0.5)
                    base = (gray, gray, gray)
                else:
                    base = (rv, gv, bv)
                out[i] = floor(base[0] + (cor[0] - base[0]) * w
                               + 0.5)
                out[i + 1] = floor(base[1] + (cor[1] - base[1]) * w
                                   + 0.5)
                out[i + 2] = floor(base[2] + (cor[2] - base[2]) * w
                                   + 0.5)
                i += 3
    return bytes(out)


def _hald_cached(st: dict, level: int) -> tuple[bytes, float, bool]:
    """(بايتات, ثواني توليد, من الكاش) — كاش داخل العملية فقط،
    بلا ملفات دائمة؛ يُخلى الأقدم فوق _HALD_CACHE_MAX مدخلًا."""
    key = (tuple(st[k] for k in STATE_KEYS), level)
    hit = _HALD_CACHE.get(key)
    if hit is not None:
        return hit, 0.0, True
    t0 = time.perf_counter()
    data = hald_clut(st, level)
    gen_s = time.perf_counter() - t0
    while len(_HALD_CACHE) >= _HALD_CACHE_MAX:
        _HALD_CACHE.pop(next(iter(_HALD_CACHE)))
    _HALD_CACHE[key] = data
    return data, gen_s, False


_VERIFY_SAMPLE = None


def _verify_sample() -> list:
    """عينة تحقق حتمية 31848 لونًا: شبكة خطوة 15 (18^3) +
    عشوائي LCG بذرة ثابتة 24576 + حلقة hue كل 3 درجات عند
    s/l متعددة (حواف الاختيار). نفس العينة لكل spec/تشغيل."""
    global _VERIFY_SAMPLE
    if _VERIFY_SAMPLE is not None:
        return _VERIFY_SAMPLE
    px = [(r, g, b) for r in range(0, 256, 15)
          for g in range(0, 256, 15) for b in range(0, 256, 15)]
    x = 7
    for _ in range(24576):
        rgb = []
        for _c in range(3):
            x = (1103515245 * x + 12345) & 0x7FFFFFFF
            rgb.append((x >> 16) & 0xFF)
        px.append(tuple(rgb))
    for h in range(0, 360, 3):
        for s in (0.1, 0.3, 0.6, 1.0):
            for lum in (0.25, 0.5, 0.75):
                px.append(hsl_to_rgb(h, s, lum))
    _VERIFY_SAMPLE = px
    return px


def _hald_verify(st: dict, lut_path: str, level: int,
                 timeout: float) -> dict:
    """قياس خطأ Hald مقابل الصيغة النقية على عينة التحقق عبر
    ffmpeg فعليًا. فشل ffmpeg (haldclut غائب مثلًا) نتيجة
    passed=False بسبب مسمّى لا استثناء — القرار fallback geq."""
    px = _verify_sample()
    width = 256
    height = -(-len(px) // width)
    raw = bytes(v for t in px for v in t)
    raw += b"\x00" * (width * height * 3 - len(raw))
    side = level ** 3
    try:
        p = subprocess.run(
            [FFMPEG, "-v", "error", "-f", "rawvideo", "-pix_fmt",
             "rgb24", "-s", f"{width}x{height}", "-i", "-",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
             f"{side}x{side}", "-i", lut_path,
             "-filter_complex",
             "[0][1]haldclut=interp=tetrahedral",
             "-frames:v", "1", "-f", "rawvideo", "-pix_fmt",
             "rgb24", "-"], input=raw, capture_output=True,
            timeout=min(timeout, 120))
    except subprocess.TimeoutExpired:
        return {"level": level, "sample": len(px),
                "tolerance": HALD_TOLERANCE, "passed": False,
                "max_err": None, "mean_err": None,
                "error": "تحقق Hald تجاوز المهلة"}
    if p.returncode != 0 or len(p.stdout) < len(px) * 3:
        return {"level": level, "sample": len(px),
                "tolerance": HALD_TOLERANCE, "passed": False,
                "max_err": None, "mean_err": None,
                "error": "haldclut تعذر في ffmpeg: "
                + p.stderr.decode("utf-8", "replace")[-300:]}
    max_err = total = 0
    for idx, rgb in enumerate(px):
        exp = transform_rgb(rgb, st)[0]
        err = max(abs(p.stdout[3 * idx + c] - exp[c])
                  for c in range(3))
        max_err = max(max_err, err)
        total += err
    return {"level": level, "sample": len(px),
            "tolerance": HALD_TOLERANCE,
            "passed": max_err <= HALD_TOLERANCE,
            "max_err": max_err,
            "mean_err": round(total / len(px), 3), "error": None}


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


def _chain_parts(color: dict) -> tuple[str, str]:
    """(دخول RGB كامل المدى، رجوع yuv420p محدود) حول قلب
    Qualifier أيًا كان محركه."""
    flags = "flags=accurate_rnd+full_chroma_int"
    back = (f"scale=in_range=pc:out_range=tv:"
            f"out_color_matrix={color['matrix']}:{flags},"
            f"format=yuv420p")
    if color["pix_fmt"].startswith(("rgb", "bgr", "gbr")):
        return "format=rgb24", back
    into = (f"scale=in_color_matrix={color['matrix']}:"
            f"in_range={color['range']}:"
            f"out_color_matrix={color['matrix']}:out_range=pc:"
            f"{flags},format=rgb24")
    return into, back


def build_filter_chain(st: dict, color: dict) -> str:
    """سلسلة geq الدقيقة كاملة (إدخال واحد):
    مصدر ← RGB كامل المدى ← geq ← yuv420p."""
    into, back = _chain_parts(color)
    return f"{into},{geq_filter(st)},{back}"


def build_hald_graph(color: dict) -> str:
    """غراف filter_complex لمسار Hald: إدخال 0 فيديو المصدر،
    إدخال 1 صورة CLUT الخام؛ الناتج [vout]."""
    into, back = _chain_parts(color)
    return (f"[0:v]{into}[qin];"
            f"[qin][1:v]haldclut=interp=tetrahedral,{back}[vout]")


def _select_engine(st: dict, dst_dir: str, timeout: float) -> dict:
    """اختيار محرك قبل الرندر: Hald مستوى 8 ثم 10 ببوابة تحقق
    مقاسة (≤HALD_TOLERANCE على العينة) وإلا geq. ينشئ ملف CLUT
    مؤقتًا بجانب الناتج عند نجاح Hald فقط (المستدعي يحذفه في
    finally)؛ عند fallback لا يبقى أي ملف. التقرير يعلن
    المحاولات كلها بأخطائها — لا تقريب صامت."""
    attempts = []
    for level in HALD_LEVELS:
        data, gen_s, cached = _hald_cached(st, level)
        fd, lut_path = tempfile.mkstemp(
            prefix=".qualifier-hald-", suffix=".raw", dir=dst_dir)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            ver = _hald_verify(st, lut_path, level, timeout)
        except BaseException:
            if os.path.exists(lut_path):
                os.unlink(lut_path)
            raise
        attempts.append({**ver, "lut_bytes": len(data),
                         "gen_s": round(gen_s, 3), "cached": cached})
        if ver["passed"]:
            return {"engine": "haldclut", "level": level,
                    "lut_path": lut_path, "lut_bytes": len(data),
                    "gen_s": round(gen_s, 3), "cached": cached,
                    "verification": ver, "attempts": attempts,
                    "fallback_reason": None}
        os.unlink(lut_path)
        if ver["error"]:            # haldclut غائب/مهلة: لا تصعيد
            break
    last = attempts[-1]
    if last["error"]:
        reason = f"{last['error']} — fallback geq الدقيق البطيء"
    else:
        reason = (f"خطأ Hald المقاس على عينة التحقق تجاوز "
                  f"التسامح {HALD_TOLERANCE}/255 حتى مستوى "
                  f"{last['level']} (max={last['max_err']}) — "
                  f"fallback geq الدقيق البطيء")
    return {"engine": "geq", "level": None, "lut_path": None,
            "lut_bytes": None, "gen_s": None, "cached": None,
            "verification": None, "attempts": attempts,
            "fallback_reason": reason}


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


def _clips_segments(plan: dict, fps: float, duration,
                    frames) -> tuple:
    """تقسيم [0,المدة] عند حدود النوافذ إطاريًا (مرآة PowerWindow).

    يرجع (segments, warnings, report) ويكتب في كل entry
    effective_end وحدّيه الإطاريين. رفض مسمّى قبل أي رندر
    وبلا أي ملف: start عند/بعد المدة، نافذة أضيق من إطار،
    تداخل إطاري. end بعد المدة يُقص بتحذير مسمّى."""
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
    if plan.get("crossfade_adjacent") is True:
        for i in range(len(segments) - 1):
            a, b = segments[i], segments[i + 1]
            if a["entry"] is not None and b["entry"] is not None \
                    and a["f1"] == b["f0"] \
                    and abs(b["entry"]["start"]
                            - a["entry"]["end"]) <= 1e-6:
                report[i]["adjacent_direct"] = True
                report[i + 1]["adjacent_direct"] = True
        for rep_seg in report:
            rep_seg.setdefault("adjacent_direct", False)
    return segments, warnings, report


def _clips_graph(plan: dict, color: dict, fps: float,
                 segments: list, engines: dict) -> tuple:
    """غراف مقاطع clips: كل مقطع trim بحدود إطارية وsetpts
    لصفره؛ مقطع الكليب المفعّل بمحركه المختار بذاته (Hald
    بإدخال CLUT خاص به أو geq الدقيق) على إطارات نافذته فقط،
    والفجوة/المحايد هوية passthrough، ثم concat فيديو فقط
    والصوت copy من الأصل. يرجع (graph, lut_inputs) حيث
    lut_inputs قائمة (entry, eng) بترتيب إدخالات ffmpeg بعد
    المصدر (إدخال 1 فصاعدًا)."""
    into, back = _chain_parts(color)
    lut_inputs, lut_idx = [], {}
    for e in plan["clips"]:
        if e["applied"] and engines[e["clip"]]["engine"] \
                == "haldclut":
            lut_idx[e["clip"]] = len(lut_inputs) + 1
            lut_inputs.append((e, engines[e["clip"]]))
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

    def _branch_parts(entry, in_label, out_label, tag):
        """فرع مزج: حالة كليب بمحركها Hald/geq أو هوية."""
        if entry is not None and entry["applied"]:
            if engines[entry["clip"]]["engine"] == "haldclut":
                return [f"{in_label}{into}[{tag}q]",
                        f"[{tag}q][{lut_idx[entry['clip']]}:v]"
                        f"haldclut=interp=tetrahedral,{back},"
                        f"setsar=1,settb=AVTB{out_label}"]
            chain = build_filter_chain(entry["state"], color)
            return [f"{in_label}{chain},setsar=1,settb=AVTB"
                    f"{out_label}"]
        return [f"{in_label}fps={fps:g},format=yuv420p,setsar=1,"
                f"settb=AVTB{out_label}"]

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
                parts += _branch_parts(
                    entry, f"[adj{i}in{j}]", f"[adj{i}b{j}]",
                    f"adj{i}b{j}")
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
                parts += _branch_parts(
                    None, f"[adj{i}in{len(layers)}]",
                    f"[adj{i}go]", f"adj{i}go")
                parts.append(
                    f"[adj{i}go][adj{i}ga]overlay=0:0"
                    f":format=yuv420,setsar=1,settb=AVTB[st{i}]")
            continue
        if not sg["rendered"]:
            parts.append(trim + f",fps={fps:g},format=yuv420p"
                         f",setsar=1,settb=AVTB[st{i}]")
            continue
        seg_frames = sg["f1"] - sg["f0"]
        ramp_f = min(max(1, int(round(xf_ms / 1000 * fps))),
                     seg_frames // 2) \
            if xf_ms > 0 and seg_frames >= 2 else 0
        if ramp_f:
            # مزج smoothstep مع الهوية عند الحدين داخل
            # النافذة أيًا كان المحرك: alpha خطي fade بعيّنة
            # مركز الإطار (إزاحة نصف إطار) ثم lutyuv على
            # الألفا يحوّله smoothstep، وoverlay فوق الهوية؛
            # المدة/عدد الإطارات بلا تغيير والمحرك على
            # إطارات النافذة فقط كما القطع الصلب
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
            if engines[sg["entry"]["clip"]]["engine"] \
                    == "haldclut":
                parts.append(f"[xfp{i}]{into}[qin{i}]")
                parts.append(
                    f"[qin{i}][{lut_idx[sg['entry']['clip']]}:v]"
                    f"haldclut=interp=tetrahedral,{back},"
                    f"{fade}[xfpo{i}]")
            else:
                chain = build_filter_chain(
                    sg["entry"]["state"], color)
                parts.append(f"[xfp{i}]{chain},{fade}[xfpo{i}]")
            parts.append(
                f"[xfi{i}]fps={fps:g},format=yuv420p,setsar=1,"
                f"settb=AVTB[xfio{i}]")
            parts.append(
                f"[xfio{i}][xfpo{i}]overlay=0:0:format=yuv420,"
                f"setsar=1,settb=AVTB[st{i}]")
            continue
        if engines[sg["entry"]["clip"]]["engine"] == "haldclut":
            parts.append(trim + f",{into}[qin{i}]")
            parts.append(
                f"[qin{i}][{lut_idx[sg['entry']['clip']]}:v]"
                f"haldclut=interp=tetrahedral,{back},"
                f"setsar=1,settb=AVTB[st{i}]")
        else:
            chain = build_filter_chain(sg["entry"]["state"], color)
            parts.append(trim + f",{chain},setsar=1,settb=AVTB"
                         f"[st{i}]")
    parts.append("".join(f"[st{i}]" for i in range(len(segments)))
                 + f"concat=n={len(segments)}:v=1:a=0[vout]")
    return ";".join(parts), lut_inputs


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


def apply_qualifier(src, dst, spec, crf=16, preset="medium",
                    timeout=1800) -> dict:
    """تطبيق Qualifier من src إلى dst ذريًا (tmp بجانب dst ثم
    replace). هوية ← applied=False بلا إنشاء/لمس أي ملف. فاسد/مصدر
    تالف ← Reject قبل الرندر وبصفر ناتج، وأي فشل ffmpeg يترك src
    وdst القائم كما هما بلا tmp متبقٍّ. الصوت منسوخ copy."""
    plan = qualifier_plan(spec)
    _validate_encode(crf, preset, timeout)
    if not plan["applied"]:
        return {**plan, "output": None, "audio": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not src or not os.path.isfile(src):
        _reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _reject(f"مسار إخراج غير صالح: {dst!r}")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_qualifier_file(src, spec, crf=crf,
                                    preset=preset, timeout=timeout)
    info = _probe(src)
    streams = info.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if not vids:
        _reject(f"لا قناة فيديو في الإدخال: {src}")
    v = vids[0]
    if (v.get("color_transfer") or "") in _HDR_TRC:
        _reject(f"مصدر HDR ({v['color_transfer']}) مرفوض: صيغة "
                f"Qualifier المعاينة sRGB ولا تُطبق على PQ/HLG بصمت")
    color, color_warns = _input_color(v)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = None
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        pass
    dst_dir = os.path.dirname(os.path.abspath(dst))
    # اختيار المحرك بعد رفض HDR/الفساد/النوافذ: هوية ورفض بلا
    # أي ملف، وCLUT المؤقت يُحذف في finally مهما كانت النتيجة.
    lut_paths = []
    if plan.get("legacy", True):
        os.makedirs(dst_dir, exist_ok=True)
        eng = _select_engine(plan["qualifier"], dst_dir, timeout)
        if eng["lut_path"]:
            lut_paths.append(eng["lut_path"])
        if eng["engine"] == "haldclut":
            chain = build_hald_graph(color)
            core = "haldclut=interp=tetrahedral"
            side = eng["level"] ** 3
            inputs = [FFMPEG, "-y", "-v", "error", "-i", src,
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                      f"{side}x{side}", "-i", eng["lut_path"]]
            maps = ["-map", "[vout]", "-map", "0:a?"]
            filt = ["-filter_complex", chain]
        else:
            chain = build_filter_chain(plan["qualifier"], color)
            core = plan["filter"]
            inputs = [FFMPEG, "-y", "-v", "error", "-i", src]
            maps = ["-map", "0:v:0", "-map", "0:a?"]
            filt = ["-vf", chain]
        seg_warns, summary, segments, engines = [], None, [], None
    else:
        fps = _fps_of(v)
        frames = v.get("nb_frames")
        frames = int(frames) if str(frames).isdigit() else None
        seg_list, seg_warns, segments = _clips_segments(
            plan, fps, duration, frames)
        summary = _clips_summary(plan, fps, segments)
        os.makedirs(dst_dir, exist_ok=True)
        # محرك كل كليب مفعّل بذاته بنفس بوابة Hald/fallback؛
        # حالات متطابقة تتشارك اختيارًا واحدًا وملف CLUT واحدًا
        # (إدخال ffmpeg مستقل لكل كليب يشير للملف نفسه).
        engines, by_state = {}, {}
        try:
            for e in plan["clips"]:
                if not e["applied"]:
                    continue
                key = tuple(e["state"][k] for k in STATE_KEYS)
                if key not in by_state:
                    by_state[key] = _select_engine(
                        e["state"], dst_dir, timeout)
                    if by_state[key]["lut_path"]:
                        lut_paths.append(by_state[key]["lut_path"])
                engines[e["clip"]] = by_state[key]
        except BaseException:
            for pth in lut_paths:
                if os.path.exists(pth):
                    os.unlink(pth)
            raise
        try:
            chain, lut_inputs = _clips_graph(
                plan, color, fps, seg_list, engines)
        except BaseException:
            # رفض غراف (زوج إطار واحد مثلًا) بعد توليد CLUT:
            # صفر ناتج يشمل صفر ملفات مؤقتة متبقية
            for pth in lut_paths:
                if os.path.exists(pth):
                    os.unlink(pth)
            raise
        inputs = [FFMPEG, "-y", "-v", "error", "-i", src]
        for _e, e_eng in lut_inputs:
            side = e_eng["level"] ** 3
            inputs += ["-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{side}x{side}", "-i",
                       e_eng["lut_path"]]
        maps = ["-map", "[vout]", "-map", "0:a?"]
        filt = ["-filter_complex", chain]
        eng = None
    fd, tmp = tempfile.mkstemp(prefix=".qualifier-", suffix=".mp4",
                                dir=dst_dir)
    os.close(fd)
    try:
        cmd = inputs + maps + [
               "-map_metadata", "0", "-map_chapters", "0"] + filt + [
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
        os.replace(tmp, dst)
        tmp = None
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
        for pth in lut_paths:
            if os.path.exists(pth):
                os.unlink(pth)
    warns = plan["warnings"] + seg_warns + color_warns
    if eng is not None:
        if eng["fallback_reason"]:
            warns.append(eng["fallback_reason"])
        if eng["engine"] == "haldclut":
            ver = eng["verification"]
            note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ الناتج "
                    "yuv420p ‏8-بت بوسوم لون المصدر؛ Hald CLUT مستوى "
                    f"{eng['level']} بخطأ مقاس max={ver['max_err']}/255 "
                    f"على عينة تحقق {ver['sample']} لونًا "
                    f"(تسامح {HALD_TOLERANCE}) مقابل صيغة المعاينة")
        else:
            note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ الناتج "
                    "yuv420p ‏8-بت بوسوم لون المصدر؛ geq مطابق لصيغة "
                    "المعاينة في RGB وبطيء (fallback معلن)")
        return {**plan, "engine": eng["engine"],
                "filter": chain, "core_filter": core,
                "hald": {"level": eng["level"],
                         "lut_bytes": eng["lut_bytes"],
                         "gen_s": eng["gen_s"],
                         "cached": eng["cached"],
                         "verification": eng["verification"],
                         "attempts": eng["attempts"]},
                "fallback_reason": eng["fallback_reason"],
                "output": dst,
                "audio": "copy" if has_audio else "none",
                "input_color": color, "duration_s": duration,
                "warnings": warns, "note": note}
    # تقرير clips: محرك/Hald/fallback لكل كليب باسمه، بلا مفاتيح
    # إطارية داخلية؛ engine العلوي haldclut/geq/مختلط معلن.
    report_clips, fallbacks, used = [], [], set()
    for e in plan["clips"]:
        e_eng = engines.get(e["clip"])
        if e_eng is None:
            report_clips.append({
                "clip": e["clip"], "start": e["start"],
                "end": e["end"],
                "effective_end": round(e["effective_end"], 3),
                "state": e["state"],
                "state_format": e["state_format"],
                "applied": False, "identity": True,
                "filter": "", "warnings": e["warnings"],
                "engine": "identity", "hald": None,
                "fallback_reason": None})
            continue
        used.add(e_eng["engine"])
        if e_eng["fallback_reason"]:
            fallbacks.append(
                f"{e['clip']}: {e_eng['fallback_reason']}")
            warns.append(f"{e['clip']}: "
                         f"{e_eng['fallback_reason']}")
        report_clips.append({
            "clip": e["clip"], "start": e["start"],
            "end": e["end"],
            "effective_end": round(e["effective_end"], 3),
            "state": e["state"], "state_format": e["state_format"],
            "applied": True, "identity": False,
            "filter": e["filter"], "warnings": e["warnings"],
            "engine": e_eng["engine"],
            "hald": {"level": e_eng["level"],
                     "lut_bytes": e_eng["lut_bytes"],
                     "gen_s": e_eng["gen_s"],
                     "cached": e_eng["cached"],
                     "verification": e_eng["verification"],
                     "attempts": e_eng["attempts"]},
            "fallback_reason": e_eng["fallback_reason"]})
    top_engine = used.pop() if len(used) == 1 else "haldclut+geq"
    note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ الناتج "
            "yuv420p ‏8-بت بوسوم لون المصدر؛ حالة كل كليب في "
            "نافذته فقط وخارج النوافذ هوية، بتقسيم إطاري "
            "round(t*fps) وconcat، ومحرك كل كليب مفعّل بذاته "
            "ببوابة Hald أو fallback geq معلن باسمه")
    if plan.get("crossfade_ms", 0) > 0:
        note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                 "smoothstep مع الهوية عند حدود النوافذ "
                 "داخلها بلا تغيير مدة/إطارات")
    if plan.get("crossfade_adjacent"):
        note += ("؛ crossfade_adjacent: الحد المشترك بين "
                 "المتجاورين مزج smoothstep مباشر بين "
                 "حالتيهما بلا مرور بالهوية")
    return {**plan, "engine": top_engine, "filter": chain,
            "clips": report_clips, "summary": summary,
            "segments": segments,
            "fallback_reason": "; ".join(fallbacks) or None,
            "output": dst, "audio": "copy" if has_audio else "none",
            "input_color": color, "duration_s": duration,
            "warnings": warns, "note": note}

def apply_qualifier_file(path, spec, crf=16, preset="medium",
                         timeout=1800) -> dict:
    """تطبيق في مكان الملف نفسه ذريًا: هوية ← بلا لمس؛
    فشل ← الأصل سليم."""
    plan = qualifier_plan(spec)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    fd, staging = tempfile.mkstemp(
        prefix=".qualifier-", suffix=".mp4",
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)               # اسم فريد فقط؛ الكتابة ذرية هناك
    try:
        rep = apply_qualifier(path, staging, spec, crf=crf,
                              preset=preset, timeout=timeout)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


# ------------------------------------------------------------ CLI
def _cli(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Qualifier HSL للتصدير")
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
            rep = qualifier_plan(spec)
        elif a.dst:
            rep = apply_qualifier(a.src, a.dst, spec, crf=a.crf,
                                  preset=a.preset)
        else:
            rep = apply_qualifier_file(a.src, spec, crf=a.crf,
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
