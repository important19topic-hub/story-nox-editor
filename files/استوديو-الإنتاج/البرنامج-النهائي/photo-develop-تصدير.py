#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photo Develop للتصدير — وحدة backend مستقلة تطبّق حالة Photo
Develop Pro في واجهة برنامج.py (معاينة SVG فقط حاليًا) على ملف
فيديو فعليًا عبر ffmpeg، opt-in صريح، بنفس عقد qualifier-تصدير.py
وعجلات-تلوين-تصدير.py. التعديلات الاثنا عشر:
  White Balance: temperature, tint
  Tone: exposure, contrast, highlights, shadows, whites, blacks
  Presence: vibrance, saturation, clarity, sharpness

صيغة spec المقبولة (مطابقة لحالة الواجهة وJSON المصدّر منها):
  1) None                                   ← هوية، بلا أي ملف/تغيير
  2) حالة مباشرة (جزئية مسموحة، الغائب = افتراضي الواجهة 0):
       {"enabled": true, "preset": "horror",
        "temperature": -18, "tint": 6, "exposure": -22,
        "contrast": 34, "highlights": -28, "shadows": -34,
        "whites": -12, "blacks": -30, "vibrance": -24,
        "saturation": -18, "clarity": 26, "sharpness": 30}
     enabled يجب أن يكون true صراحةً للتطبيق (opt-in)؛ غيابه/false
     هوية مهما كانت بقية القيم. كل القيم أعداد صحيحة كما منزلقات
     الواجهة (خطوة 1): الكل في [-100,100] عدا sharpness في
     [-50,100]. preset اسم معروف من الواجهة أو ""؛ إن ورد preset
     غير فارغ بلا أي حقل تعديل وُسّع إلى قيمه كما زر الواجهة، وإن
     وردت حقول فهي الحاكمة وpreset مجرد وسم مُتحقق من اسمه.
  3) payload زر «تصدير JSON» في الواجهة حرفيًا (exportObj):
       {"tool": "Story Nox Photo Develop", "version": 1,
        "clip": "…", "previewOnly": true, "enabled": true,
        "preset": "…", "fields": {…الاثنا عشر…},
        "toneLut": […17…], "wbMatrix": […20…],
        "saturation": 0.73, "kernel": […9…], "note": "…"}
     fields مطلوبة (جزئية مسموحة) وenabled من المستوى الأعلى.
     المشتقات toneLut/wbMatrix/saturation/kernel إن وردت يُتحقق
     من تطابقها مع إعادة حسابها من fields (تفاوت 1e-4) ورفض
     المتناقض بدل تطبيقه بصمت؛ غيابها مسموح.
  4) نص/بايتات JSON لأيٍّ من (2)/(3) — بهذا الشكل وحده تُكشف
     المفاتيح المكررة.
  5) لكل كليب في نافذته الزمنية فقط (الصيغة الجديدة، مرآة
     transform-تصدير.py):
       {"clips": [{"clip": "a", "start": 0, "end": 12.5,
                   "state": {…حالة (2) أو payload (3)…}}, …],
        "crossfade_ms": 50,
        "crossfade_adjacent": true}  ← اختياريان opt-in
     حالة كل كليب داخل [start,end] فقط وخارج النوافذ هوية.
     التنفيذ تقسيم [0,المدة] عند حدود النوافذ بحدود إطارات
     round(t*fps) ‏(trim+setpts) وسلسلة كل مقطع ثم concat
     فيديو فقط والصوت copy من الأصل؛ حد غير مصطف يُقرّب
     بتحذير إن الانزياح >1ms، وend متجاوز المدة يُقص بتحذير
     مسمّى. رفض مسمّى قبل أي رندر وصفر ناتج: خلط clips مع
     مفاتيح الصيغ القديمة، مفاتيح مجهولة، start>=end/غير
     منتهٍ/سالب، نوافذ متداخلة (التجاور مسموح)، معرف مكرر،
     أكثر من 64 كليبًا، start عند/بعد مدة البرنامج، نافذة
     أضيق من إطار بعد تقريب حدودها، تداخل إطاري بعد التقريب.
     الصيغتان (2)/(3) تبقيان مقبولتين بسلوكهما الحرفي (حالة
     واحدة على البرنامج كاملًا) مع تحذير معلن. الكل محايد
     (كل الحالات مطفأة/محايدة) = applied=False بلا ملفات.

الهوية (None أو enabled غير true أو الاثنا عشر صفرًا أو قيم
متعاكسة تلغي بعضها رياضيًا) ترجع applied=False بلا إنشاء ملفات
وبلا لمس الملف القائم. أي فساد (مفتاح مجهول/مكرر، نوع فاسد، عدد
غير صحيح، قيمة خارج النطاق، preset مجهول، payload متناقض) رفض
مسمّى السبب قبل أي رندر وبصفر ناتج: لا تلجيم صامت كالواجهة
التفاعلية ولا إصلاح ضمني.

الرياضيات مطابقة لمعاينة الواجهة (PhotoDevelopLogic في برنامج.py)
وبنفس ترتيب فلتر SVG فيها: WB ثم تشبع ثم Tone LUT ثم حدة، على
قيم sRGB ‏0..1 ‏(color-interpolation-filters=sRGB):
  1) WB مصفوفة قطرية: r=1+0.002·temperature+0.00075·tint،
     g=1+0.0005·temperature−0.0015·tint،
     b=1−0.002·temperature+0.00075·tint (مقرّبة r4)
     ← colorchannelmixer=rr/gg/bb حرفيًا.
  2) تشبع feColorMatrix type=saturate بقيمة
     s=clamp(1+saturation/100+vibrance/200, 0, 3) مقرّبة r4
     ← colorchannelmixer بمصفوفة SVG القياسية
     (0.213/0.715/0.072) حرفيًا. Vibrance هنا تقريب المعاينة
     نفسه (نصف وزن تشبع عام، لا انتقائي للبشرة) ويُعلن تحذيرًا.
  3) Tone: ‏feComponentTransfer table من 17 نقطة toneValue
     (تعريض x·2^(exposure/50)، تباين حول 0.5، أوزان
     highlights/shadows تربيعية 0.25، whites/blacks تكعيبية
     0.15، clarity وسطي 0.35·(x−0.5)·sin(πx)، لجم 0..1 وr4)
     ← lutrgb بتعبير خطي قطعي يعيد استيفاء الجدول نفسه بين
     نقاطه الـ17 (لا الصيغة المستمرة)، بتقريب +0.5. Clarity
     إذن تباين وسطي على المنحنى كما المعاينة، لا تباين محلي
     (local contrast) كـLightroom — يُعلن تحذيرًا.
  4) حدة feConvolveMatrix ‏3×3: ‏k=sharpness/100·0.8، النواة
     [0,−k,0; −k,1+4k,−k; 0,−k,0] وedgeMode=duplicate
     ← convolution بمصفوفة صحيحة مضروبة ×1000 (جار −8·sharpness،
     مركز 1000+32·sharpness، مجموعها 1000 فيكون rdiv التلقائي
     1000) وحافة مكررة — النواة نفسها حرفيًا، وsharpness السالب
     (حتى −50) تنعيم بنفس النواة كما المعاينة.

تقريبات معلنة بصدق (لا مطابقة بت-ببت مع المتصفح):
  - كل مرحلة هنا 8-بت RGB بتقريب/لجم بين المراحل؛ متصفح المعاينة
    قد يحمل وسيطًا بدقة أعلى داخل فلتر SVG الواحد، فانحراف
    ±1..2 لكل قناة ممكن عند تكديس مراحل قوية (قيس في الاختبارات
    على رقع معلومة مقابل الصيغة النقية المرحلية).
  - s>2 (saturation+vibrance/2 فوق 100): معاملات مصفوفة التشبع
    تتجاوز حد colorchannelmixer ‏(±2)، وتقسيمها مرحلتين √s×√s
    قيس انحرافه حتى 13 درجة بسبب اللجم الوسيط فلم يُختر؛ بدلًا
    منه geq بمصفوفة واحدة حرفية (أبطأ، للحالة القصوى فقط) مع
    تحذير مسمّى في الخطة.
  - الدخول/الخروج YUV محدود المدى كما بقية المراحل: تكميم
    الكروما/المدى انحرافه عن رقع RGB الأصلية بضع درجات.

حدود صادقة:
  - تمريرة إعادة ترميز فيديو مستقلة (standalone) مثل العجلات
    وQualifier، لا مدمجة في غراف التصدير؛ الناتج yuv420p ‏8-بت
    دائمًا والألفا لا تُحفظ (format=rgb24).
  - تُحفظ أول قناة فيديو وكل قنوات الصوت فقط (منسوخة copy)؛
    ترجمة/بيانات/مرفقات لا تُنقل عدا metadata/chapters.
    HDR ‏(PQ/HLG) مرفوض صراحة: صيغة المعاينة sRGB.
  - مصفوفة/مدى غير موسومين يُفترضان bt709/tv مع تحذير مسمّى
    في التقرير (assumed) لا بصمت.
  - حالة الواجهة لكل كليب؛ الصيغة الجديدة clips[] تطبّق حالة
    كل كليب في نافذته فقط وخارجها هوية (مقاطع الهوية تُعاد
    ترميزها ضمن التمريرة نفسها كأي مقطع، بلا تغيير بكسل من
    السلسلة؛ setsar=1 لمقاطع النوافذ كما Transform)،
    والصيغتان القديمتان حالة واحدة على البرنامج كاملًا بتحذير
    معلن. حدود النوافذ قطع صلب افتراضيًا؛ crossfade_ms
    اختياري (0..500، غائب/صفر = الغراف القديم حرفيًا) يمزج
    كل مقطع مفعّل مع نسخته الهوية بمنحنى smoothstep عند
    حدّيه داخل النافذة (لا يمدّها ولا يغيّر المدة/الإطارات؛
    متجاوران يمران بالهوية عند الحد المشترك افتراضيًا،
    والمنحدر يُكمَّم لإطارات كاملة
    round(crossfade_ms/1000*fps) بحد أدنى إطار واحد وبحد
    أقصى نصف طول المقطع، ومقطع الإطار الواحد يبقى قطعًا
    صلبًا؛ المزج alpha فوق الهوية في yuv420p بعيّنة مركز
    الإطار). crossfade_adjacent اختياري بجانب clips فقط
    (bool صريح، غائب/False = الخطة والغراف والتقرير القائمة
    حرفيًا بلا مفتاح جديد، وغير bool رفض مسمّى) يحوّل الحد
    المشترك بين نافذتين متجاورتين (نهاية واحدة = بداية
    التالية ضمن 1e-6) إلى مزج smoothstep مباشر بين حالتي
    الكليبين حول الحد بلا مرور بالهوية: smoothstep واحد
    ممتد حول الحد بمنحدرَي الطرفين معًا (عند الحد وزن كل
    حالة نصف عند تساوي المنحدرين)، وحالة الجار تُرندر على
    مقطع الطرف الآخر، والطرفان الخارجيان منحدر هوية كما
    كانا، وسلسلة متجاورة كل حد على حدة بتركيب متتابع،
    وكليب هوية داخل زوج يشارك بفرع identity. يشترط
    crossfade_ms>0 وزوجًا متجاورًا واحدًا على الأقل وإلا
    رفض مسمّى صفر ناتج، وcrossfade_ms/adjacent بلا clips
    رفض مسمّى، وزوج مقطعاه إطار واحد لكل منهما (لا إطارات
    منحدر) رفض مسمّى عند بناء الغراف صفر ناتج. التقرير عند
    التفعيل فقط يحمل crossfade_adjacent وadjacent_pairs.
    ترتيب المرحلة عند التوصيل قرار المنسق. المقترح:
    بعد Color Node Graph
    والعجلات والمنحنيات وQualifier وPower Window وقبل Fairlight
    وكابشن الكلمة وproof والبوابات، لأن المعاينة تلحق قطعة
    التطوير فوق تلوين/عجلات/Curves/Fusion (آخر طبقة لون)،
    والحدة أخيرًا على الصورة النهائية كما فلتر SVG.
  - لا كتابة فوق ناتج قائم: apply_photo_develop(src,dst) يرفض
    dst قائمًا مختلفًا عن src؛ التطبيق على ملف قائم في مكانه
    عبر apply_photo_develop_file (إحلال ذري tmp+replace).

الاستخدام كمكتبة (نمط تحميل برنامج.py بالمسار عبر importlib):
    mod = _load("photo_develop",
                os.path.join(HERE, "photo-develop-تصدير.py"))
    plan = mod.photo_develop_plan(spec)        # تحقق بلا رندر
    rep  = mod.apply_photo_develop_file(path, spec)   # في مكانه ذريًا
    rep  = mod.apply_photo_develop(src, dst, spec)    # dst جديد فقط
CLI:
    python3 photo-develop-تصدير.py خطة --spec-json '{"enabled":true,"exposure":20}'
    python3 photo-develop-تصدير.py تطبيق in.mp4 [out.mp4] --spec-file حالة.json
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

TOOL_NAME = "Story Nox Photo Develop"
# حقل ← (أدنى، أقصى) كما PhotoDevelopLogic.FIELDS (الافتراضي 0 للكل)
INT_FIELDS = {
    "temperature": (-100, 100), "tint": (-100, 100),
    "exposure": (-100, 100), "contrast": (-100, 100),
    "highlights": (-100, 100), "shadows": (-100, 100),
    "whites": (-100, 100), "blacks": (-100, 100),
    "vibrance": (-100, 100), "saturation": (-100, 100),
    "clarity": (-100, 100), "sharpness": (-50, 100),
}
STATE_KEYS = ("enabled", "preset") + tuple(INT_FIELDS)
DEFAULTS = {"enabled": False, "preset": "",
            **{k: 0 for k in INT_FIELDS}}
# PhotoDevelopLogic.PRESETS حرفيًا (neutral فارغ)
PRESETS = {
    "neutral": {},
    "horror": {"temperature": -18, "tint": 6, "exposure": -22,
               "contrast": 34, "highlights": -28, "shadows": -34,
               "whites": -12, "blacks": -30, "vibrance": -24,
               "saturation": -18, "clarity": 26, "sharpness": 30},
    "warm": {"temperature": 26, "tint": 4, "exposure": 6,
             "contrast": 12, "highlights": -14, "shadows": 16,
             "whites": 8, "blacks": -8, "vibrance": 18,
             "saturation": 6, "clarity": 8, "sharpness": 18},
    "mono": {"temperature": 0, "tint": 0, "exposure": 2,
             "contrast": 28, "highlights": -10, "shadows": -12,
             "whites": 14, "blacks": -22, "vibrance": 0,
             "saturation": -100, "clarity": 20, "sharpness": 24},
    "faded": {"temperature": 8, "tint": -4, "exposure": 10,
              "contrast": -26, "highlights": -20, "shadows": 30,
              "whites": -24, "blacks": 34, "vibrance": -16,
              "saturation": -22, "clarity": -12, "sharpness": 6},
    "vivid": {"temperature": 6, "tint": 0, "exposure": 8,
              "contrast": 18, "highlights": -16, "shadows": 12,
              "whites": 10, "blacks": -14, "vibrance": 42,
              "saturation": 24, "clarity": 16, "sharpness": 34},
}
_PRESETS_ENC = ("ultrafast", "superfast", "veryfast", "faster",
                "fast", "medium", "slow", "slower", "veryslow",
                "placebo")
_MATRIX = {"bt709": "bt709", "bt470bg": "bt601", "smpte170m": "bt601",
           "bt601": "bt601", "smpte240m": "smpte240", "fcc": "fcc",
           "bt2020nc": "bt2020", "bt2020c": "bt2020"}
_HDR_TRC = ("smpte2084", "arib-std-b67")
MAX_CLIPS = 64
_PAYLOAD_KEYS = {"tool", "version", "clip", "previewOnly", "enabled",
                 "preset", "fields", "toneLut", "wbMatrix",
                 "saturation", "kernel", "note"}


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


def wb_gains(st: dict) -> tuple:
    """مكاسب WB القطرية (r,g,b) كما wbMatrix في الواجهة."""
    t, n = st["temperature"], st["tint"]
    return (_r4(1 + t * 0.002 + n * 0.00075),
            _r4(1 + t * 0.0005 - n * 0.0015),
            _r4(1 - t * 0.002 + n * 0.00075))


def wb_matrix(st: dict) -> list:
    """مصفوفة feColorMatrix ‏4×5 كما wbMatrix (لتحقق payload)."""
    r, g, b = wb_gains(st)
    return [r, 0, 0, 0, 0, 0, g, 0, 0, 0,
            0, 0, b, 0, 0, 0, 0, 0, 1, 0]


def sat_value(st: dict) -> float:
    """قيمة saturate كما satValue (Vibrance نصف وزن، تقريب معلن)."""
    return _r4(_clamp(1 + st["saturation"] / 100
                      + st["vibrance"] / 200, 0, 3))


def tone_value(x: float, st: dict) -> float:
    """toneValue في الواجهة حرفيًا: تعريض/تباين/أوزان/وضوح وسطي."""
    x = _clamp(x, 0, 1)
    x = x * (2 ** (st["exposure"] / 50))
    x = (x - 0.5) * (1 + st["contrast"] / 100) + 0.5
    hw = max(0.0, (x - 0.5) * 2) ** 2
    sw = max(0.0, (0.5 - x) * 2) ** 2
    x += st["highlights"] / 100 * 0.25 * hw
    x += st["shadows"] / 100 * 0.25 * sw
    x += st["whites"] / 100 * 0.15 * _clamp(x, 0, 1) ** 3
    x += st["blacks"] / 100 * 0.15 * (1 - _clamp(x, 0, 1)) ** 3
    xc = _clamp(x, 0, 1)
    x += st["clarity"] / 100 * 0.35 * (xc - 0.5) * math.sin(math.pi * xc)
    return _r4(_clamp(x, 0, 1))


def tone_lut(st: dict, size: int = 17) -> list:
    """جدول feComponentTransfer كما toneLut في الواجهة."""
    return [tone_value(i / (size - 1), st) for i in range(size)]


def _tone_table_apply(v255: float, lut: list) -> float:
    """استيفاء خطي بين نقاط الجدول كما feFunc type=table."""
    x = _clamp(v255 / 255, 0, 1) * (len(lut) - 1)
    i = min(int(math.floor(x)), len(lut) - 2)
    return lut[i] + (lut[i + 1] - lut[i]) * (x - i)


def kernel(st: dict) -> list:
    """نواة الحدة 3×3 كما kernel في الواجهة."""
    k = _r4(st["sharpness"] / 100 * 0.8)
    return [0, -k, 0, -k, _r4(1 + 4 * k), -k, 0, -k, 0]


def transform_rgb(rgb, st: dict) -> tuple:
    """(r,g,b) في 0..255 + حالة منظّفة ← بعد WB/تشبع/Tone بترتيب
    المعاينة وبتقريب/لجم 8-بت بعد كل مرحلة (برهان بكسلي/اختبارات).
    الحدة مكانية فلا تدخل هنا: على رقعة منتظمة أثرها صفر."""
    c = [float(v) for v in rgb]
    gains = wb_gains(st)
    c = [_clamp(_round_js(c[i] * gains[i]), 0, 255) for i in range(3)]
    s = sat_value(st)
    if s != 1:
        m = _sat_matrix(s)
        c = [_clamp(_round_js(sum(m[i][j] * c[j] for j in range(3))),
                    0, 255) for i in range(3)]
    lut = tone_lut(st)
    if lut != tone_lut(DEFAULTS):
        c = [_clamp(_round_js(_tone_table_apply(v, lut) * 255), 0, 255)
             for v in c]
    return tuple(int(v) for v in c)


def _sat_matrix(s: float) -> list:
    """مصفوفة feColorMatrix type=saturate القياسية (SVG 1.1)."""
    return [[0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
            [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
            [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]]


def _stages(st: dict) -> list:
    """مراحل الفلتر الفعّالة بترتيب المعاينة (أسماء للخطة/التقرير)."""
    out = []
    if wb_gains(st) != (1, 1, 1):
        out.append("white_balance")
    if sat_value(st) != 1:
        out.append("saturation")
    if tone_lut(st) != tone_lut(DEFAULTS):
        out.append("tone_lut")
    if st["sharpness"] != 0:
        out.append("sharpness")
    return out


def _is_identity(st: dict) -> bool:
    """لا تغيير لأي بكسل: مطفأ، أو كل مرحلة محايدة رياضيًا
    (يشمل تعاكس saturation/vibrance إلى s=1)."""
    return not st["enabled"] or not _stages(st)


# ------------------------------------------------------------ تحقق صارم
def _reject(msg: str):
    raise Reject(f"photo-develop مرفوضة: {msg}")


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
        _reject("JSON ليس كائن حالة photo-develop/payload")
    return parsed


def _normalize_fields(raw: dict, where: str) -> dict:
    """حقول التعديل الاثنا عشر: جزئية، صحيحة، داخل النطاق، لا تلجيم."""
    st = {k: 0 for k in INT_FIELDS}
    for k in raw:
        if k not in INT_FIELDS:
            _reject(f"مفتاح مجهول في {where}: {k!r} "
                    f"(المسموح {'/'.join(INT_FIELDS)})")
    for k, (lo, hi) in INT_FIELDS.items():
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
    return st


def _check_preset(v) -> str:
    if v is None:
        return ""
    if not isinstance(v, str) or (v and v not in PRESETS):
        _reject(f"preset مجهول: {v!r} "
                f"(المعروف {'/'.join(PRESETS)} أو فارغ)")
    return v


def _check_bool(v, name: str) -> bool:
    if not isinstance(v, bool):
        _reject(f"{name} ليست قيمة منطقية true/false: {v!r}")
    return v


def _normalize_state(raw) -> dict:
    """حالة مباشرة: enabled/preset + حقول جزئية."""
    if not isinstance(raw, dict) or not raw:
        _reject("ليست قاموس حالة photo-develop غير فارغ "
                "(الهوية الصريحة هي None أو enabled=false)")
    for k in raw:
        if k not in STATE_KEYS:
            _reject(f"مفتاح مجهول في حالة photo-develop: {k!r} "
                    f"(المسموح {'/'.join(STATE_KEYS)})")
    st = dict(DEFAULTS)
    if "enabled" in raw:
        st["enabled"] = _check_bool(raw["enabled"], "enabled")
    st["preset"] = _check_preset(raw.get("preset", ""))
    fields_in = {k: raw[k] for k in INT_FIELDS if k in raw}
    if st["preset"] and not fields_in:
        # زر preset في الواجهة يعبّئ الحقول؛ بلا حقول نوسّعه كما هو
        fields_in = dict(PRESETS[st["preset"]])
    st.update(_normalize_fields(fields_in, "حالة photo-develop"))
    return st


def _check_derived(spec: dict, st: dict) -> None:
    """مشتقات payload إن وردت يجب أن تطابق إعادة حسابها من fields."""
    def num_list(name, want):
        if name not in spec:
            return
        got = spec[name]
        if not isinstance(got, list) or len(got) != len(want) or any(
                isinstance(v, bool) or not isinstance(v, (int, float))
                or not math.isfinite(v) or abs(v - w) > 1e-4
                for v, w in zip(got, want)):
            _reject(f"{name} في payload لا تطابق fields "
                    f"(المتوقع {want}): {got!r}")

    num_list("toneLut", tone_lut(st))
    num_list("wbMatrix", wb_matrix(st))
    num_list("kernel", kernel(st))
    if "saturation" in spec:
        v = spec["saturation"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v) \
                or abs(v - sat_value(st)) > 1e-4:
            _reject(f"saturation في payload لا تطابق fields "
                    f"(المتوقع {sat_value(st)}): {v!r}")


def _extract_state(spec) -> tuple[dict, str]:
    """spec ← (حالة منظّفة كاملة، صيغة المصدر)."""
    if isinstance(spec, (str, bytes)):
        return _extract_state(_parse_json_spec(spec))[0], "json"
    if not isinstance(spec, dict) or not spec:
        _reject("ليست قاموس حالة photo-develop/payload غير فارغ "
                "(الهوية الصريحة هي None أو enabled=false)")
    keys = set(spec)
    # payload يشارك الحالة enabled/preset؛ علامته fields/tool
    if keys & set(STATE_KEYS) and not keys & {"fields", "tool"}:
        for k in keys - set(STATE_KEYS):
            _reject(f"مفتاح مجهول بجانب حالة photo-develop: {k!r} "
                    f"(أو payload كامل بمفتاح fields)")
        return _normalize_state(spec), "state"
    for k in keys - _PAYLOAD_KEYS:
        _reject(f"مفتاح مجهول في payload: {k!r}")
    if "fields" not in spec:
        _reject("payload بلا fields (الحالة الأصلية مطلوبة)")
    if "tool" in spec and spec["tool"] != TOOL_NAME:
        _reject(f"tool غير معروف في payload: {spec['tool']!r} "
                f"(المتوقع {TOOL_NAME!r})")
    if "version" in spec and (isinstance(spec["version"], bool)
                               or spec["version"] != 1):
        _reject(f"version payload غير مدعومة: {spec['version']!r} "
                f"(المدعومة 1)")
    if "previewOnly" in spec and spec["previewOnly"] is not True:
        _reject(f"previewOnly في payload ليست true: "
                f"{spec['previewOnly']!r}")
    if "clip" in spec and not isinstance(spec["clip"], str):
        _reject(f"clip في payload ليست نصًا: {spec['clip']!r}")
    if "note" in spec and not isinstance(spec["note"], str):
        _reject(f"note في payload ليست نصًا: {spec['note']!r}")
    if not isinstance(spec["fields"], dict):
        _reject(f"fields في payload ليست قاموسًا: {spec['fields']!r}")
    st = dict(DEFAULTS)
    if "enabled" in spec:
        st["enabled"] = _check_bool(spec["enabled"], "enabled")
    st["preset"] = _check_preset(spec.get("preset", ""))
    fields_in = dict(spec["fields"])
    if st["preset"] and not fields_in:
        fields_in = dict(PRESETS[st["preset"]])
    st.update(_normalize_fields(fields_in, "fields في payload"))
    _check_derived(spec, st)
    return st, "payload"


def _state_warnings(st: dict, prefix: str = "") -> list:
    """تحذيرات تقريب حالة واحدة (بلا تحذير نطاق التطبيق)."""
    warnings = []
    if not _is_identity(st):
        if st["vibrance"]:
            warnings.append(
                f"{prefix}vibrance تقريب المعاينة نفسه: نصف وزن "
                "تشبع عام لا انتقائي للبشرة/الألوان المشبعة")
        if st["clarity"]:
            warnings.append(
                f"{prefix}clarity تباين وسطي على منحنى Tone كما "
                "المعاينة، لا تباين محلي (local contrast)")
        if sat_value(st) > 2:
            warnings.append(
                f"{prefix}saturation الفعّالة {sat_value(st)} فوق "
                "2: مصفوفة التشبع تتجاوز حد colorchannelmixer "
                "فتُنفذ geq بمصفوفة واحدة حرفية (أبطأ من بقية "
                "المراحل)")
    elif st["enabled"] and any(st[k] for k in INT_FIELDS):
        warnings.append(
            f"{prefix}قيم متعاكسة تلغي بعضها رياضيًا: هوية")
    return warnings


def _window_num(v, name: str) -> float:
    """حد نافذة: رقم منتهٍ في [0,86400] (مرآة _num في Transform)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _reject(f"{name} ليست رقمًا: {v!r}")
    v = float(v)
    if not math.isfinite(v):
        _reject(f"{name} غير منتهية: {v!r}")
    if v < 0 or v > 86400:
        _reject(f"{name}={v} خارج [0,86400]")
    return v


def _clips_plan(spec: dict) -> dict:
    """صيغة clips[]: حالة كل كليب في نافذته فقط (مرآة Transform).

    رفض مسمّى قبل أي رندر: خلط مع مفاتيح قديمة/مجهول/مكرر/>64/
    start>=end/غير منتهٍ/سالب/متداخل (التجاور مسموح). الكل
    محايد ← applied=False. مفاتيح الخطة العليا applied/identity/
    stages/warnings كما القديمة، وsummary بالنوافذ المعلنة
    (الفعلية إطاريًا في تقرير التطبيق بعد قياس المدة/fps)."""
    mixed = set(spec) & (set(STATE_KEYS) | _PAYLOAD_KEYS)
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
                st, fmt = _extract_state(raw_state)
            except Reject as e:
                _reject(f"{cid}: " + str(e).removeprefix(
                    "photo-develop مرفوضة: "))
        identity = _is_identity(st)
        entry_warnings = _state_warnings(st, prefix=f"{cid}: ")
        entries.append({
            "clip": cid, "start": start, "end": end,
            "state": st, "state_format": fmt,
            "applied": not identity, "identity": identity,
            "stages": [] if identity else _stages(st),
            "filter": "" if identity else core_filter(st),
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
    stages = [s for s in ("white_balance", "saturation",
                          "tone_lut", "sharpness")
              if any(s in e["stages"] for e in entries)]
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms,
            "clips": entries, "stages": stages,
            "warnings": warnings,
            "summary": {
                "windows": [{"clip": e["clip"],
                             "start": e["start"], "end": e["end"],
                             "applied": e["applied"],
                             "stages": e["stages"]}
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


def photo_develop_plan(spec) -> dict:
    """تحقق opt-in بلا رندر ولا ملفات (عقد qualifier_plan):
    None/هوية ← applied=False؛ فاسد ← Reject مسمّى؛ غير ذلك خطة
    فيها الحالة المنظّفة والفلتر الأساسي والمراحل وتحذيرات.
    صيغة clips[] لكل كليب في نافذته، أو قديمة على البرنامج
    كاملًا بسلوكها الحرفي وتحذير معلن؛ الخلط رفض مسمّى."""
    if spec is None:
        st = dict(DEFAULTS)
        return {"applied": False, "identity": True, "legacy": False,
                "clips": [], "summary": {"windows": [], "clips": 0,
                                         "applied_clips": 0},
                "photo_develop": st, "filter": "", "stages": [],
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
                "مرفوضة — منحدرات حدود النوافذ بصيغة "
                "clips[] فقط")
    st, fmt = _extract_state(spec)
    identity = _is_identity(st)
    stages = [] if identity else _stages(st)
    warnings = _state_warnings(st)
    if not identity:
        warnings.append(
            "حالة كليب واحد تُطبق على البرنامج كاملًا؛ ترتيب "
            "المرحلة المقترح آخر طبقة لون قبل Fairlight/الكابشن "
            "— الصيغة الجديدة clips[] لكل كليب في نافذته")
    return {"applied": not identity, "identity": identity,
            "legacy": True, "clips": [],
            "summary": {"windows": [], "clips": 0,
                        "applied_clips": 0},
            "photo_develop": st,
            "filter": "" if identity else core_filter(st),
            "stages": stages,
            "wb_gains": list(wb_gains(st)),
            "saturation_value": sat_value(st),
            "tone_lut": tone_lut(st), "kernel": kernel(st),
            "warnings": warnings, "spec_format": fmt,
            "standalone_reencode": not identity}


# ------------------------------------------------------------ فلتر ffmpeg
def _n(v: float) -> str:
    return f"{v:.10g}"


def _mixer_filter(m: list) -> str:
    names = (("rr", "rg", "rb"), ("gr", "gg", "gb"),
             ("br", "bg", "bb"))
    return "colorchannelmixer=" + ":".join(
        f"{names[i][j]}={_n(m[i][j])}"
        for i in range(3) for j in range(3))


def _tone_lut_expr(lut: list) -> str:
    """تعبير lutrgb: استيفاء خطي قطعي لجدول 17 نقطة + تقريب.
    القطعة i: ‏y255 = A_i + B_i·val حيث B_i=16·(y[i+1]−y[i])
    وA_i=255·y[i]−255·i·(y[i+1]−y[i])+0.5 (lutrgb يقتطع)."""
    n = len(lut) - 1
    expr = None
    for i in range(n - 1, -1, -1):
        dy = lut[i + 1] - lut[i]
        seg = f"{_n(255 * lut[i] - 255 * i * dy + 0.5)}+{_n(16 * dy)}*val"
        if expr is None:
            expr = seg
        else:
            expr = f"if(lt(val,{_n((i + 1) * 255 / n)}),{seg},{expr})"
    return f"clip({expr},0,255)"


def core_filter(st: dict) -> str:
    """سلسلة RGB الأساسية بترتيب فلتر SVG في المعاينة حرفيًا:
    WB قطري ← مصفوفة تشبع ← Tone LUT ‏17 ← نواة حدة convolution."""
    parts = []
    gains = wb_gains(st)
    if gains != (1, 1, 1):
        parts.append("colorchannelmixer="
                     f"rr={_n(gains[0])}:gg={_n(gains[1])}"
                     f":bb={_n(gains[2])}")
    s = sat_value(st)
    if s != 1:
        if s > 2:
            # معاملات فوق حد colorchannelmixer ‏±2؛ geq بمصفوفة
            # واحدة حرفية (تقسيم √s قيس انحرافه حتى 13 باللجم الوسيط)
            m = _sat_matrix(s)
            exprs = []
            for i, ch in enumerate(("r", "g", "b")):
                exprs.append(
                    f"{ch}='clip(floor({_n(m[i][0])}*r(X,Y)"
                    f"+{_n(m[i][1])}*g(X,Y)+{_n(m[i][2])}*b(X,Y)"
                    f"+0.5),0,255)'")
            parts.append("geq=" + ":".join(exprs))
        else:
            parts.append(_mixer_filter(_sat_matrix(s)))
    lut = tone_lut(st)
    if lut != tone_lut(DEFAULTS):
        e = _tone_lut_expr(lut)
        parts.append(f"lutrgb=r='{e}':g='{e}':b='{e}'")
    if st["sharpness"]:
        # نواة صحيحة ×1000؛ مجموعها 1000 = rdiv التلقائي، حافة مكررة
        nb = -8 * st["sharpness"]
        center = 1000 + 32 * st["sharpness"]
        m = f"'0 {nb} 0 {nb} {center} {nb} 0 {nb} 0'"
        parts.append(f"convolution={m}:{m}:{m}")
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
    """سلسلة كاملة: مصدر ← RGB كامل المدى ← تطوير ← yuv420p."""
    core = core_filter(st)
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
    المفعّل build_filter_chain(state) القائمة، والفجوة/المحايد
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
        """سلسلة فرع مزج: حالة كليب مفعّلة أو فرع identity."""
        if entry is not None and entry["applied"]:
            return (build_filter_chain(entry["state"], color)
                    + ",setsar=1,settb=AVTB")
        return f"fps={fps:g},format=yuv420p,setsar=1,settb=AVTB"

    for i, sg in enumerate(segments):
        trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                f":end_frame={sg['f1']},setpts=PTS-STARTPTS")
        if adj_on and sg["entry"] is not None \
                and (left_direct[i] or right_direct[i]):
            # مزج مباشر حول الحد المشترك: أساس حالة الطرف
            # السابق (أو الحالة نفسها) وفوقه حالة التالي
            # بـalpha smoothstep واحد بعيّنة مركز الإطار
            # ممتد بمنحدرَي الطرفين، بلا مرور بالهوية عند
            # الحد المشترك؛ منحدر الهوية عند الطرف الخارجي
            # فقط. كليب هوية يشارك بفرع identity نفسه.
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
                # المدة/عدد الإطارات بلا تغيير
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
                     "applied": e["applied"],
                     "stages": e["stages"]}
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
    if preset not in _PRESETS_ENC:
        _reject(f"preset ترميز غير معروف: {preset!r}")
    if isinstance(timeout, bool) \
            or not isinstance(timeout, (int, float)) \
            or not math.isfinite(timeout) or timeout <= 0:
        _reject(f"timeout غير صالح: {timeout!r}")


def apply_photo_develop(src, dst, spec, crf=16, preset="medium",
                        timeout=1800) -> dict:
    """تطبيق Photo Develop من src إلى dst جديد ذريًا (tmp بجانب
    dst ثم replace). هوية ← applied=False بلا إنشاء/لمس أي ملف.
    dst قائم مختلف عن src ← Reject (لا كتابة فوق قائم)؛ dst==src
    تطبيق في المكان. فاسد/مصدر تالف/HDR ← Reject قبل الرندر
    وبصفر ناتج، وأي فشل ffmpeg يترك src وdst كما هما بلا tmp
    متبقٍّ. الصوت منسوخ copy."""
    plan = photo_develop_plan(spec)
    _validate_encode(crf, preset, timeout)
    if not plan["applied"]:
        return {**plan, "output": None, "audio": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not src or not os.path.isfile(src):
        _reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _reject(f"مسار إخراج غير صالح: {dst!r}")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_photo_develop_file(src, spec, crf=crf,
                                        preset=preset, timeout=timeout)
    if os.path.exists(dst):
        _reject(f"الناتج قائم لا يُكتب فوقه: {dst} "
                f"(للتطبيق في المكان apply_photo_develop_file)")
    info = _probe(src)
    streams = info.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if not vids:
        _reject(f"لا قناة فيديو في الإدخال: {src}")
    v = vids[0]
    if (v.get("color_transfer") or "") in _HDR_TRC:
        _reject(f"مصدر HDR ({v['color_transfer']}) مرفوض: صيغة "
                f"Photo Develop المعاينة sRGB ولا تُطبق على "
                f"PQ/HLG بصمت")
    color, color_warns = _input_color(v)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = None
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        pass
    seg_warns, segments, summary = [], [], None
    if plan["legacy"]:
        chain = build_filter_chain(plan["photo_develop"], color)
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
    fd, tmp = tempfile.mkstemp(prefix=".photo-develop-",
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
    note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ "
            "الناتج yuv420p ‏8-بت بوسوم لون المصدر؛ "
            "WB/تشبع/Tone LUT/حدة بترتيب ورياضيات "
            "المعاينة مع تقريبات معلنة في docstring")
    if not plan["legacy"]:
        note += ("؛ حالة كل كليب في نافذته فقط وخارج النوافذ "
                 "هوية، بتقسيم إطاري round(t*fps) وconcat")
        if plan.get("crossfade_adjacent"):
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep مباشر بين حالتي المتجاورين حول "
                     "الحد المشترك بلا مرور بالهوية، والأطراف "
                     "الخارجية منحدر هوية، بلا تغيير مدة/إطارات")
        elif plan.get("crossfade_ms", 0) > 0:
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep مع الهوية عند حدود النوافذ "
                     "داخلها بلا تغيير مدة/إطارات")
    return {**plan, "filter": chain,
            **({"core_filter": plan["filter"]}
               if plan["legacy"] else
               {"summary": summary, "segments": segments}),
            "output": dst, "audio": "copy" if has_audio else "none",
            "input_color": color, "duration_s": duration,
            "warnings": plan["warnings"] + seg_warns + color_warns,
            "note": note}


def apply_photo_develop_file(path, spec, crf=16, preset="medium",
                             timeout=1800) -> dict:
    """تطبيق في مكان الملف نفسه ذريًا: هوية ← بلا لمس؛
    فشل ← الأصل سليم."""
    plan = photo_develop_plan(spec)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    fd, staging = tempfile.mkstemp(
        prefix=".photo-develop-", suffix=".mp4",
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)               # اسم فريد فقط؛ الكتابة ذرية هناك
    try:
        rep = apply_photo_develop(path, staging, spec, crf=crf,
                                  preset=preset, timeout=timeout)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


# ------------------------------------------------------------ CLI
def _cli(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Photo Develop للتصدير")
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
            rep = photo_develop_plan(spec)
        elif a.dst:
            rep = apply_photo_develop(a.src, a.dst, spec, crf=a.crf,
                                      preset=a.preset)
        else:
            rep = apply_photo_develop_file(a.src, spec, crf=a.crf,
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
