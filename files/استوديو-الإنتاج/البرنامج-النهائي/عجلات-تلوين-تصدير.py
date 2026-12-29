#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
عجلات تلوين التصدير — Color Wheels (Lift/Gamma/Gain/Offset) لبرنامج
مونتاج Story Nox: وحدة backend مستقلة تطبّق حالة عجلات واجهة
برنامج.py على ملف فيديو فعليًا عبر ffmpeg، opt-in صريح.

صيغة spec المقبولة (مطابقة لحالة الواجهة وJSON المصدّر منها):
  1) None                                   ← هوية، بلا أي ملف/تغيير
  2) حالة العجلات مباشرة (جزئية مسموحة، الغائب محايد):
       {"lift":  {"x": 0.0, "y": 0.0, "master": 0},
        "gamma": {"x": 0.0, "y": 0.0, "master": 0},
        "gain":  {"x": 0.0, "y": 0.0, "master": 0},
        "offset":{"x": 0.0, "y": 0.0, "master": 0}}
     x/y موضع القرص داخل قرص الوحدة (x يمين، y أعلى، كلٌّ في
     [-1,1] وsqrt(x²+y²)≤1 كما تلجم الواجهة)، master هو منزلق
     Master Y عدد صحيح في [-100,100].
  3) payload زر «تصدير الدرجة JSON» في الواجهة حرفيًا:
       {"tool": "Story Nox Color Wheels", "version": 1,
        "wheels": {…الحالة أعلاه…}, "grade": {…}, "note": "…"}
     grade إن حضر يُتحقق من تطابقه مع grade المحسوب من wheels
     (اختلافه رفض: payload متناقض/معدّل)، ولا يُقبل grade وحده.
  4) نص/بايتات JSON لأيٍّ من (2)/(3) — بهذا الشكل وحده تُكشف
     المفاتيح المكررة (قاموس Python/JSON المفسَّر مسبقًا فقدها).
  5) لكل كليب في نافذته الزمنية فقط (الصيغة الجديدة، مرآة
     photo-develop/fairlight):
       {"clips": [{"clip": "a", "start": 0, "end": 12.5,
                   "state": {…حالة أيٍّ من (2)/(3) أو None/غائبة…}},
                  …],
        "crossfade_ms": 50,
        "crossfade_adjacent": true}  ← اختياريان opt-in
     درجة كل كليب داخل [start,end] فقط وخارج النوافذ هوية.
     التنفيذ تقسيم [0,المدة] عند حدود النوافذ بحدود إطارات
     round(t*fps) ‏(split+trim+setpts) وسلسلة عجلات كل مقطع
     المفعّل ثم concat فيديو فقط والصوت copy من الأصل؛ حد غير
     مصطف يُقرّب بتحذير إن الانزياح >1ms، وend متجاوز المدة
     يُقص بتحذير مسمّى. رفض مسمّى قبل أي رندر وصفر ناتج: خلط
     clips مع مفاتيح الصيغ القديمة، مفاتيح مجهولة،
     start>=end/غير منتهٍ/سالب، نوافذ متداخلة (التجاور مسموح)،
     معرف مكرر، أكثر من 64 كليبًا، حالة كليب فاسدة/متداخلة
     clips باسم الكليب، start عند/بعد مدة البرنامج، نافذة
     أضيق من إطار بعد تقريب حدودها، تداخل إطاري بعد التقريب.
     الصيغ (2)/(3) تبقى مقبولة بسلوكها الحرفي (درجة واحدة على
     البرنامج كاملًا، legacy=True في الخطة) مع تحذير معلن عند
     تطبيقها. الكل محايد (كل الحالات صفرية/غائبة أو clips
     فارغة) = applied=False بلا ملفات.
     crossfade_ms اختياري بجانب clips فقط (0..500؛ غائب/صفر
     = قطع صلب والغراف القائم حرفيًا، وفاسد/خارج النطاق أو
     بلا clips/مع صيغة قديمة رفض مسمّى بصفر ناتج): يمزج كل
     مقطع مفعّل مع نسخته الهوية بمنحنى smoothstep عند حدّيه
     داخل النافذة (لا يمدّها ولا يغيّر المدة/الإطارات؛
     متجاوران يمران بالهوية عند الحد المشترك ما لم يُفعَّل
     crossfade_adjacent opt-in بجانب clips فقط (bool صريح،
     غائب/False = الخطة والغراف والتقرير القائمة حرفيًا بلا
     مفتاح جديد، وغير bool رفض مسمّى) فيحوّل الحد المشترك
     بين نافذتين متجاورتين (نهاية واحدة = بداية التالية ضمن
     1e-6) إلى مزج smoothstep مباشر واحد بين درجتي عجلات
     الكليبين حول الحد بلا مرور بالهوية؛ يشترط
     crossfade_ms>0 وزوجًا متجاورًا واحدًا على الأقل وإلا
     رفض مسمّى صفر ناتج، والطرفان الخارجيان والحدود غير
     المتجاورة منحدر هوية كما كانت، وسلسلة متجاورة كل حد
     على حدة، وكليب هوية داخل زوج يشارك بفرع الهوية،
     والمنحدر يُكمَّم لإطارات كاملة
     round(crossfade_ms/1000*fps) بحد أدنى إطار واحد وبحد
     أقصى نصف طول المقطع، ومقطع الإطار الواحد يبقى قطعًا
     صلبًا؛ المزج alpha فوق الهوية في yuv420p بعيّنة مركز
     الإطار، وسلسلة العجلات على إطارات النافذة فقط).

الهوية (None أو كل العجلات صفرًا بعد تقريب الواجهة r4) ترجع
applied=False بلا إنشاء ملفات وبلا لمس الملف القائم. أي فساد
(مفتاح مجهول/مكرر، نوع فاسد، قيمة خارج النطاق/القرص، master غير
صحيح، payload متناقض) رفض مسمّى السبب قبل أي رندر وبصفر ناتج:
لا تقصيص صامت ولا إصلاح ضمني، خلافًا لتلجيم الواجهة التفاعلي.

الرياضيات مطابقة لمعاينة SVG في برنامج.py حرفيًا
(ColorWheelsLogic.grade + feComponentTransfer بثلاث مراحل):
  اتجاهات القنوات على القرص: r=(0,1) g=(0.866,-0.5) b=(-0.866,-0.5)
  lift_c   = clamp(0.18·(x·dx+y·dy) + 0.12·master/100, -0.35, 0.35)
  gammaExp = clamp(1/(1+0.45·(…) + 0.35·master/100), 0.45, 2.2)
  gain_c   = clamp(1 + 0.45·(…) + 0.40·master/100, 0.2, 2)
  offset_c = clamp(0.18·(…) + 0.15·master/100, -0.35, 0.35)
  لكل قناة v∈[0,1]:  v1=clamp((1-lift)·v+lift)
                      v2=v1^gammaExp
                      v3=clamp(gain·v2+offset)
  (كل المعاملات مقرّبة r4 بتقريب JS كما في الواجهة.)

اختيار الفلتر: lutrgb بتعبير مطابق للصيغة أعلاه لكل قناة — جدول
256 قيمة محسوب من التعبير نفسه، بلا استيفاء وبلا ملف LUT مؤقت.
قورن على بكسل معلوم (0x804020، درجة مركّبة) مع lut3d ‏.cube ‏33
tetrahedral ومع curves ‏17 نقطة pchip: الثلاثة أعطت البكسل نفسه
والخطأ عن المتوقع الحسابي ≤2.4/255 مصدره تكميم إعادة ترميز
YUV محدود المدى لا الفلتر؛ فاختير lutrgb لأنه الأدق صيغيًا.
السلسلة: scale (مصفوفة/مدى المصدر المفحوصين ← RGB كامل المدى)
ثم format=rgb24 ثم lutrgb ثم scale عكسي إلى yuv420p بوسوم لون
المصدر. الصوت منسوخ copy بلا إعادة ترميز.

حدود صادقة:
  - تمريرة إعادة ترميز فيديو مستقلة (standalone) مثل منحنيات
    التلوين، لا مدمجة في غراف التصدير؛ الناتج yuv420p ‏8-بت دائمًا.
  - حالة الواجهة لكل كليب؛ الصيغة الجديدة clips[] تطبّق درجة
    كل كليب في نافذته فقط وخارجها هوية (مقاطع الهوية تُعاد
    ترميزها ضمن التمريرة نفسها كأي مقطع، بلا تغيير لون من
    السلسلة)، والصيغ القديمة درجة واحدة على البرنامج كاملًا
    بتحذير معلن. حدود النوافذ قطع صلب افتراضيًا وcrossfade_ms
    opt-in ‏(0..500) يمزج smoothstep مع الهوية داخل النافذة
    عند الحدين بلا تغيير مدة/إطارات، وcrossfade_adjacent
    opt-in يجعل الحد المشترك بين متجاورين مزجًا مباشرًا بين
    درجتيهما بلا هوية، والحدود
    نسبية لبداية قناة الفيديو (إطار صفر) لا لpts الحاوية.
    تجميع clips[] من كليبات التايملاين توصيل برنامج.py لاحقًا؛
    هذه الوحدة backend فقط.
  - تُحفظ أول قناة فيديو وكل قنوات الصوت فقط؛ ترجمة/بيانات/مرفقات
    لا تُنقل. HDR ‏(PQ/HLG) مرفوض صراحة: صيغة المعاينة sRGB.
  - مصفوفة/مدى غير موسومين يُفترضان bt709/tv مع تحذير مسمّى في
    التقرير (assumed) لا بصمت.
  - التطابق مع المعاينة رياضي في RGB؛ اختلاف متصفح/شاشة وYUV
    المحدود قد يزيح البكسل النهائي بضع درجات (مقاس ≤2.4 أعلاه).

الاستخدام كمكتبة (نمط تحميل برنامج.py بالمسار عبر importlib):
    mod = _load("color_wheels", os.path.join(HERE, "عجلات-تلوين-تصدير.py"))
    plan = mod.color_wheels_plan(spec)          # تحقق بلا رندر
    rep  = mod.apply_color_wheels_file(path, spec)        # في مكانه ذريًا
    rep  = mod.apply_color_wheels(src, dst, spec)         # لملف آخر ذريًا
CLI:
    python3 عجلات-تلوين-تصدير.py خطة --spec-json '{"gain":{"master":50}}'
    python3 عجلات-تلوين-تصدير.py تطبيق in.mp4 [out.mp4] --spec-file درجة.json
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

MAX_CLIPS = 64
WHEELS = ("lift", "gamma", "gain", "offset")
_LEGACY_KEYS = set(WHEELS) | {"tool", "version", "wheels",
                              "grade", "note"}
WHEEL_KEYS = ("x", "y", "master")
CHANNELS = ("r", "g", "b")
# اتجاهات الأساسيات على القرص كما في ColorWheelsLogic.DIRS حرفيًا
DIRS = {"r": (0.0, 1.0), "g": (0.866, -0.5), "b": (-0.866, -0.5)}
TOOL_NAME = "Story Nox Color Wheels"
# سماحية تجاوز قرص الوحدة: تقريب r4 في الواجهة قد يرفع المقدار
# فوق 1 بأقل من 0.0001؛ ما فوق 1.001 لم تصدره الواجهة قط فيُرفض
_DISC_TOL = 1.001
_PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast",
            "medium", "slow", "slower", "veryslow", "placebo")
# ffprobe color_space ← اسم مصفوفة scale في ffmpeg
_MATRIX = {"bt709": "bt709", "bt470bg": "bt601", "smpte170m": "bt601",
           "bt601": "bt601", "smpte240m": "smpte240", "fcc": "fcc",
           "bt2020nc": "bt2020", "bt2020c": "bt2020"}
_HDR_TRC = ("smpte2084", "arib-std-b67")


class Reject(ValueError):
    """spec/إدخال فاسد — رفض مسمّى السبب قبل أي رندر وبصفر ناتج."""


# ------------------------------------------------------------ رياضيات نقية
def _r4(v: float) -> float:
    """تقريب الواجهة: Math.round(v*10000)/10000 (نحو +∞ عند النصف)."""
    return math.floor(v * 10000 + 0.5) / 10000


def _clamp(v: float, lo: float, hi: float) -> float:
    return min(hi, max(lo, v))


def _channels(wheel: dict) -> dict:
    """إسقاط موضع القرص على R/G/B كما في ColorWheelsLogic.channels."""
    return {ch: _r4(wheel["x"] * DIRS[ch][0] + wheel["y"] * DIRS[ch][1])
            for ch in CHANNELS}


def grade_from_wheels(wheels: dict) -> dict:
    """حالة عجلات منظّفة كاملة ← معاملات grade كما في الواجهة حرفيًا:
    {"lift":{r,g,b},"gammaExp":{…},"gain":{…},"offset":{…}}."""
    lc = _channels(wheels["lift"])
    gc = _channels(wheels["gamma"])
    nc = _channels(wheels["gain"])
    oc = _channels(wheels["offset"])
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


def transform_channel(v255: float, grade: dict, ch: str) -> float:
    """قيمة قناة 0..255 بعد مراحل Lift ثم Gamma ثم Gain/Offset."""
    v = _clamp(v255 / 255.0, 0.0, 1.0)
    lift = grade["lift"][ch]
    v1 = _clamp((1 - lift) * v + lift, 0.0, 1.0)
    v2 = v1 ** grade["gammaExp"][ch]
    return _clamp(grade["gain"][ch] * v2 + grade["offset"][ch],
                  0.0, 1.0) * 255.0


def transform_rgb(rgb, grade: dict) -> tuple:
    """(r,g,b) في 0..255 ← بعد الدرجة (برهان بكسلي/اختبارات)."""
    return tuple(transform_channel(rgb[i], grade, ch)
                 for i, ch in enumerate(CHANNELS))


def _grade_is_identity(grade: dict) -> bool:
    return all(grade["lift"][ch] == 0 and grade["gammaExp"][ch] == 1
               and grade["gain"][ch] == 1 and grade["offset"][ch] == 0
               for ch in CHANNELS)


# ------------------------------------------------------------ تحقق صارم
def _reject(msg: str):
    raise Reject(f"color_wheels مرفوضة: {msg}")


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
        _reject("JSON ليس كائن حالة عجلات/payload")
    return parsed


def _num(value, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _reject(f"{where} ليست عددًا: {value!r}")
    v = float(value)
    if not math.isfinite(v):
        _reject(f"{where} غير منتهية: {value!r}")
    return v


def _normalize_wheel(name: str, raw) -> dict:
    if not isinstance(raw, dict):
        _reject(f"عجلة {name} ليست قاموس x/y/master: {raw!r}")
    for k in raw:
        if k not in WHEEL_KEYS:
            _reject(f"مفتاح مجهول في عجلة {name}: {k!r} "
                    f"(المسموح x/y/master)")
    x = _num(raw.get("x", 0), f"{name}.x")
    y = _num(raw.get("y", 0), f"{name}.y")
    for axis, v in (("x", x), ("y", y)):
        if not -1.0 <= v <= 1.0:
            _reject(f"{name}.{axis} خارج [-1,1]: {v}")
    mag = math.hypot(x, y)
    if mag > _DISC_TOL:
        _reject(f"موضع عجلة {name} خارج قرص الوحدة: "
                f"sqrt(x²+y²)={mag:.4f} > 1 (الواجهة تلجمه، "
                f"والتصدير يرفض بدل التقصيص الصامت)")
    if mag > 1.0:            # تجاوز تقريب r4 فقط: إسقاط كالواجهة
        x, y = x / mag, y / mag
    master_raw = raw.get("master", 0)
    master_f = _num(master_raw, f"{name}.master")
    if master_f != int(master_f):
        _reject(f"{name}.master ليس عددًا صحيحًا (منزلق Y بخطوة 1): "
                f"{master_raw!r}")
    master = int(master_f)
    if not -100 <= master <= 100:
        _reject(f"{name}.master خارج [-100,100]: {master}")
    # تقريب r4 كما في normalize الواجهة حتى يطابق التصدير المعاينة
    return {"x": _r4(x), "y": _r4(y), "master": master}


def _check_payload_grade(raw_grade, grade: dict) -> None:
    """grade المصدّر مع payload يجب أن يطابق المحسوب من wheels."""
    if not isinstance(raw_grade, dict):
        _reject(f"grade في payload ليست قاموسًا: {raw_grade!r}")
    for k in raw_grade:
        if k not in grade:
            _reject(f"مفتاح مجهول في grade: {k!r}")
    for stage, chans in grade.items():
        sub = raw_grade.get(stage)
        if not isinstance(sub, dict):
            _reject(f"grade.{stage} غائبة/ليست قاموس قنوات")
        for k in sub:
            if k not in CHANNELS:
                _reject(f"قناة مجهولة في grade.{stage}: {k!r}")
        for ch in CHANNELS:
            if ch not in sub:
                _reject(f"grade.{stage}.{ch} غائبة")
            v = _num(sub[ch], f"grade.{stage}.{ch}")
            if abs(v - chans[ch]) > 0.00015:
                _reject(f"grade متناقض مع wheels عند {stage}.{ch}: "
                        f"payload={v} والمحسوب={chans[ch]} "
                        f"(payload معدّل/تالف)")


def _extract_wheels(spec) -> tuple[dict, str]:
    """spec ← (قاموس عجلات خام جزئي/كامل، صيغة المصدر)."""
    if isinstance(spec, (str, bytes)):
        return _extract_wheels(_parse_json_spec(spec))[0], "json"
    if not isinstance(spec, dict) or not spec:
        _reject("ليست قاموس حالة عجلات/payload غير فارغ "
                "(الهوية الصريحة هي None أو عجلات صفرية)")
    keys = set(spec)
    if keys & set(WHEELS):
        for k in keys - set(WHEELS):
            _reject(f"مفتاح مجهول بجانب العجلات: {k!r} "
                    f"(المسموح lift/gamma/gain/offset فقط، "
                    f"أو payload كامل بمفتاح wheels)")
        return spec, "wheels"
    # payload الواجهة المصدّر
    for k in keys - {"tool", "version", "wheels", "grade", "note"}:
        _reject(f"مفتاح مجهول في payload: {k!r}")
    if "wheels" not in spec:
        _reject("payload بلا wheels (grade وحده لا يُقبل: "
                "الحالة الأصلية مطلوبة)")
    if "tool" in spec and spec["tool"] != TOOL_NAME:
        _reject(f"tool غير معروف في payload: {spec['tool']!r} "
                f"(المتوقع {TOOL_NAME!r})")
    if "version" in spec and (isinstance(spec["version"], bool)
                               or spec["version"] != 1):
        _reject(f"version payload غير مدعومة: {spec['version']!r} "
                f"(المدعومة 1)")
    if "note" in spec and not isinstance(spec["note"], str):
        _reject(f"note في payload ليست نصًا: {spec['note']!r}")
    raw = spec["wheels"]
    if not isinstance(raw, dict) or not raw:
        _reject("wheels في payload ليست قاموس عجلات غير فارغ")
    for k in raw:
        if k not in WHEELS:
            _reject(f"عجلة مجهولة في payload: {k!r}")
    return raw, "payload"


def _legacy_plan(spec, warn_global=True) -> dict:
    """خطة الصيغة القديمة حرفيًا: درجة واحدة على البرنامج كاملًا.
    None/هوية ← applied=False؛ فاسد ← Reject مسمّى. warn_global
    يضيف تحذير «على البرنامج كاملًا» المعلن (يُطفأ لحالة كليب
    داخل نافذته في صيغة clips[])."""
    if spec is None:
        wheels = {w: {"x": 0.0, "y": 0.0, "master": 0} for w in WHEELS}
        return {"applied": False, "identity": True, "legacy": False,
                "clips": [], "summary": {"windows": [], "clips": 0,
                                         "applied_clips": 0},
                "wheels": wheels,
                "grade": grade_from_wheels(wheels), "filter": "",
                "warnings": [], "spec_format": "none",
                "standalone_reencode": False}
    raw, fmt = _extract_wheels(spec)
    wheels = {w: _normalize_wheel(w, raw.get(w, {})) for w in WHEELS}
    grade = grade_from_wheels(wheels)
    if fmt in ("payload", "json") and isinstance(spec, dict) \
            and "grade" in spec:
        _check_payload_grade(spec["grade"], grade)
    elif fmt == "json":
        parsed = _parse_json_spec(spec)
        if "grade" in parsed:
            _check_payload_grade(parsed["grade"], grade)
    identity = _grade_is_identity(grade)
    warnings = []
    if not identity:
        for ch in CHANNELS:
            if grade["gain"][ch] + grade["offset"][ch] > 1.02:
                warnings.append(
                    f"قناة {ch}: gain+offset>1 — قصّ إضاءات متوقع")
            if grade["lift"][ch] < -0.02:
                warnings.append(
                    f"قناة {ch}: lift سالب — سحق ظلال متوقع")
        if warn_global:
            warnings.append(
                "درجة عجلات واحدة تُطبق على البرنامج كاملًا — "
                "الصيغة الجديدة clips[] لكل كليب في نافذته")
    return {"applied": not identity, "identity": identity,
            "legacy": True, "clips": [],
            "summary": {"windows": [], "clips": 0,
                        "applied_clips": 0},
            "wheels": wheels, "grade": grade,
            "filter": "" if identity else lutrgb_filter(grade),
            "warnings": warnings, "spec_format": fmt,
            "standalone_reencode": not identity}


def _window_num(v, name: str) -> float:
    """حد نافذة: رقم منتهٍ في [0,86400] (مرآة Photo/Fairlight)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _reject(f"{name} ليست رقمًا: {v!r}")
    v = float(v)
    if not math.isfinite(v):
        _reject(f"{name} غير منتهية: {v!r}")
    if v < 0 or v > 86400:
        _reject(f"{name}={v} خارج [0,86400]")
    return v


def _clips_plan(spec: dict) -> dict:
    """صيغة clips[]: درجة عجلات كل كليب في نافذته فقط.

    رفض مسمّى قبل أي رندر: خلط مع مفاتيح قديمة/مجهول/مكرر/>64/
    start>=end/غير منتهٍ/سالب/متداخل (التجاور مسموح)/حالة كليب
    فاسدة أو clips متداخلة باسم الكليب. الكل محايد ←
    applied=False. مفاتيح الخطة العليا applied/identity/warnings
    كما القديمة، وsummary بالنوافذ المعلنة (الفعلية إطاريًا في
    تقرير التطبيق بعد قياس المدة/fps). لا wheels/grade/filter
    عالميين (None/None/""): حالة كل كليب ودرجته وفلتره الأساسي
    في clips[] نفسها. crossfade_adjacent opt-in بجانب clips
    فقط (bool صريح، غائب/False = الخطة القائمة حرفيًا بلا
    مفتاح جديد) يمزج الحد المشترك بين متجاورين مباشرة بين
    درجتيهما بلا هوية؛ يشترط crossfade_ms>0 وزوجًا متجاورًا
    واحدًا على الأقل وإلا رفض مسمّى صفر ناتج."""
    mixed = set(spec) & _LEGACY_KEYS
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
            _reject(f"{cid}: نافذة فارغة start={start} "
                    f">= end={end} مرفوضة")
        raw_state = c.get("state")
        if isinstance(raw_state, dict) and "clips" in raw_state:
            _reject(f"{cid}: حالة كليب بصيغة clips متداخلة "
                    f"مرفوضة — state حالة عجلات قديمة فقط")
        try:
            sub = _legacy_plan(raw_state, warn_global=False)
        except Reject as e:
            _reject(f"{cid}: " + str(e).removeprefix(
                "color_wheels مرفوضة: "))
        entry_warnings = [f"{cid}: {w}" for w in sub["warnings"]]
        entries.append({
            "clip": cid, "start": start, "end": end,
            "wheels": sub["wheels"], "grade": sub["grade"],
            "state_format": sub["spec_format"],
            "applied": sub["applied"], "identity": sub["identity"],
            "filter": sub["filter"], "warnings": entry_warnings})
        warnings += entry_warnings
    entries.sort(key=lambda e: e["start"])
    for a, b in zip(entries, entries[1:]):
        if b["start"] < a["end"] - 1e-6:
            _reject(f"نوافذ متداخلة {a['clip']} "
                    f"[{a['start']},{a['end']}] و{b['clip']} "
                    f"[{b['start']},{b['end']}] مرفوضة "
                    "(التجاور مسموح)")
    adj_pairs = [[a["clip"], b["clip"]]
                 for a, b in zip(entries, entries[1:])
                 if abs(b["start"] - a["end"]) <= 1e-6]
    if xf_adj and not adj_pairs:
        _reject("crossfade_adjacent=True بلا زوج نوافذ "
                "متجاور (نهاية كليب = بداية التالي) مرفوضة "
                "— لا حد مشترك يُمزج مباشرة")
    applied = any(e["applied"] for e in entries)
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": e["start"], "end": e["end"],
                     "applied": e["applied"]}
                    for e in entries],
        "clips": len(entries),
        "crossfade_ms": xf_ms,
        "applied_clips": sum(e["applied"] for e in entries)}
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms,
            "clips": entries, "wheels": None, "grade": None,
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


def color_wheels_plan(spec) -> dict:
    """تحقق opt-in بلا رندر ولا ملفات (عقد مثل _color_curves_plan):
    None/هوية ← applied=False؛ فاسد ← Reject مسمّى؛ غير ذلك خطة
    فيها الحالة المنظّفة الكاملة وgrade وفلتر lutrgb الأساسي.
    صيغة clips[] لكل كليب في نافذته، أو قديمة على البرنامج
    كاملًا بسلوكها الحرفي (legacy=True) وتحذير معلن؛ الخلط
    رفض مسمّى."""
    parsed = _parse_json_spec(spec) \
        if isinstance(spec, (str, bytes)) else spec
    if isinstance(parsed, dict) and "clips" in parsed:
        return _clips_plan(parsed)
    if isinstance(parsed, dict) and ("crossfade_ms" in parsed
                                     or "crossfade_adjacent"
                                     in parsed):
        _bad = ("crossfade_ms" if "crossfade_ms" in parsed
                else "crossfade_adjacent")
        _reject(f"{_bad} بلا clips مرفوضة — حدود نوافذ "
                "صيغة clips[] فقط، والصيغة القديمة العالمية "
                "بسلوكها الحرفي بلا crossfade")
    return _legacy_plan(spec)


def _fmt_num(v: float) -> str:
    return f"{v:.10g}"


def lutrgb_filter(grade: dict) -> str:
    """فلتر lutrgb الأساسي: تعبير كل قناة مطابق لمراحل SVG حرفيًا."""
    parts = []
    for ch in CHANNELS:
        lift = _fmt_num(grade["lift"][ch])
        expr = (f"255*clip({_fmt_num(grade['gain'][ch])}"
                f"*pow(clip((1-({lift}))*val/255+({lift}),0,1),"
                f"{_fmt_num(grade['gammaExp'][ch])})"
                f"+({_fmt_num(grade['offset'][ch])}),0,1)")
        parts.append(f"{ch}='{expr}'")
    return "lutrgb=" + ":".join(parts)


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


def build_filter_chain(grade: dict, color: dict) -> str:
    """سلسلة كاملة: مصدر ← RGB كامل المدى ← lutrgb ← yuv420p."""
    core = lutrgb_filter(grade)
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
    المفعّل build_filter_chain(grade) القائمة، والفجوة/المحايد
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
            _reject(f"{cid}: نافذة [{e['start']},"
                    f"{e['end']}] أضيق من إطار بعد تقريب حدودها "
                    f"عند fps={fps:g} مرفوضة")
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
                    _reject(
                        f"زوج متجاور {a['entry']['clip']}"
                        f"/{b['entry']['clip']} مقطعاه إطار واحد "
                        "لكل منهما — لا إطارات منحدر للمزج "
                        "المباشر المطلوب صراحة مرفوض صفر ناتج")
                _pairs += 1
                right_direct[i] = left_direct[i + 1] = True
        if not _pairs:
            _reject("crossfade_adjacent=True بلا حد مشترك "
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

    def _grade_parts(entry, in_label, out_label):
        # فرع مزج: درجة عجلات الكليب كاملة أو هوية passthrough
        if entry is not None and entry["applied"]:
            chain = build_filter_chain(entry["grade"], color)
            return [f"{in_label}{chain},setsar=1,settb=AVTB"
                    f"{out_label}"]
        return [f"{in_label}fps={fps:g},format=yuv420p,setsar=1,"
                f"settb=AVTB{out_label}"]

    for i, sg in enumerate(segments):
        trim = (f"[sp{i}]trim=start_frame={sg['f0']}"
                f":end_frame={sg['f1']},setpts=PTS-STARTPTS")
        if adj_on and sg["entry"] is not None \
                and (left_direct[i] or right_direct[i]):
            # مزج مباشر حول الحد المشترك: أساس درجة الطرف
            # السابق (أو الدرجة نفسها) وفوقه درجة التالي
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
            # الإطارات بلا تغيير والسلسلة على إطارات
            # النافذة فقط كما القطع الصلب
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
            chain = build_filter_chain(sg["entry"]["grade"], color)
            parts.append(trim + f",split=2[xfp{i}][xfi{i}]")
            parts.append(f"[xfp{i}]{chain},{fade}[xfpo{i}]")
            parts.append(
                f"[xfi{i}]fps={fps:g},format=yuv420p,setsar=1,"
                f"settb=AVTB[xfio{i}]")
            parts.append(
                f"[xfio{i}][xfpo{i}]overlay=0:0:format=yuv420,"
                f"setsar=1,settb=AVTB[st{i}]")
        elif sg["rendered"]:
            chain = build_filter_chain(sg["entry"]["grade"], color)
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


def apply_color_wheels(src, dst, spec, crf=16, preset="medium",
                       timeout=1800) -> dict:
    """تطبيق الدرجة من src إلى dst ذريًا (tmp بجانب dst ثم replace).
    هوية ← applied=False بلا إنشاء/لمس أي ملف. فاسد/مصدر تالف ←
    Reject قبل الرندر وبصفر ناتج، وأي فشل ffmpeg يترك src وdst
    القائم كما هما بلا tmp متبقٍّ. الصوت منسوخ copy."""
    plan = color_wheels_plan(spec)
    _validate_encode(crf, preset, timeout)
    if not plan["applied"]:
        return {**plan, "output": None, "audio": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not src or not os.path.isfile(src):
        _reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _reject(f"مسار إخراج غير صالح: {dst!r}")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_color_wheels_file(src, spec, crf=crf,
                                       preset=preset, timeout=timeout)
    info = _probe(src)
    streams = info.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video"]
    if not vids:
        _reject(f"لا قناة فيديو في الإدخال: {src}")
    v = vids[0]
    if (v.get("color_transfer") or "") in _HDR_TRC:
        _reject(f"مصدر HDR ({v['color_transfer']}) مرفوض: صيغة "
                f"عجلات المعاينة sRGB ولا تُطبق على PQ/HLG بصمت")
    color, color_warns = _input_color(v)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    duration = None
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        pass
    seg_warns, segments, summary, graph = [], [], None, None
    if plan["legacy"]:
        chain = build_filter_chain(plan["grade"], color)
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
    fd, tmp = tempfile.mkstemp(prefix=".عجلات-تلوين-", suffix=".mp4",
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
        os.replace(tmp, dst)
        tmp = None
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
    note = ("تمريرة إعادة ترميز مستقلة؛ الصوت منسوخ؛ "
            "الناتج yuv420p ‏8-بت بوسوم لون المصدر")
    if not plan["legacy"]:
        note += ("؛ درجة كل كليب في نافذته فقط وخارج النوافذ "
                 "هوية، بتقسيم إطاري round(t*fps) وconcat")
        if plan.get("crossfade_adjacent"):
            note += (f"؛ crossfade {plan['crossfade_ms']:g}ms "
                     "smoothstep: الحد المشترك بين المتجاورين "
                     "مزج مباشر بين درجتي العجلات بلا مرور "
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
            "input_color": color, "duration_s": duration,
            "warnings": plan["warnings"] + seg_warns + color_warns,
            "note": note}


def apply_color_wheels_file(path, spec, crf=16, preset="medium",
                            timeout=1800) -> dict:
    """تطبيق في مكان الملف نفسه ذريًا (عقد _apply_color_curves_file
    لكن بتحقق/فحص قبل أي كتابة): هوية ← بلا لمس؛ فشل ← الأصل سليم."""
    plan = color_wheels_plan(spec)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    fd, staging = tempfile.mkstemp(
        prefix=".عجلات-تلوين-", suffix=".mp4",
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)               # اسم فريد فقط؛ الكتابة ذرية هناك
    try:
        rep = apply_color_wheels(path, staging, spec, crf=crf,
                                 preset=preset, timeout=timeout)
        # الإحلال الأخير replace واحد فلا لحظة يكون فيها الأصل
        # ناقصًا/فاسدًا، وفشل أي خطوة قبلها يترك الأصل كما هو
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


# ------------------------------------------------------------ CLI
def _cli(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="عجلات تلوين التصدير")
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
            rep = color_wheels_plan(spec)
        elif a.dst:
            rep = apply_color_wheels(a.src, a.dst, spec, crf=a.crf,
                                     preset=a.preset)
        else:
            rep = apply_color_wheels_file(a.src, spec, crf=a.crf,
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
