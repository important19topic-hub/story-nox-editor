#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fairlight للتصدير — EQ ستة نطاقات + Compressor/Gate/Limiter +
Mixer (A1/A2/Main) لبرنامج مونتاج Story Nox: وحدة backend مستقلة
تطبّق حالة Fairlight في واجهة برنامج.py على ملف فعليًا عبر
ffmpeg، opt-in صريح، بنفس نمط عجلات-تلوين-تصدير.py.

صيغ spec المقبولة (مطابقة لحالة الواجهة وJSON المصدّر منها):
  1) None                                   ← هوية، بلا أي ملف/تغيير
  2) payload زر «تصدير JSON» في الواجهة حرفيًا، وmixer اختياري معه:
       {"tool": "Story Nox Fairlight EQ + Dynamics", "version": 1,
        "eq": {"on": true, "bands": [6×{type,freq,gain,q,on}]},
        "dynamics": {"on": true, "comp": {…}, "gate": {…},
                     "limiter": {…}},
        "mixer": {…}, "note": "…"}
  3) حالة مباشرة جزئية (الغائب = مطفأ/محايد، والحاضر تُكمل حقوله
     الغائبة بقيم واجهة الافتراضية):
       {"eq": {"on":…, "bands":[…]},
        "dynamics": {"on":…, "comp":…, "gate":…, "limiter":…},
        "mixer": {"A1":{db,pan,mute,solo}, "A2":{…}, "MAIN":{…}}}
  4) حالة EQ/Dynamics المحفوظة حرفيًا (storynox.fairlightEqDyn.v1):
       {"eqOn":…, "dynOn":…, "bands":[…], "comp":…, "gate":…,
        "limiter":…}   (وmixer اختياري بجانبها)
  5) حالة Mixer المحفوظة وحدها (storynox.fairlightMixer.v1):
       {"A1": {…}, "A2": {…}, "MAIN": {…}}
  6) نص/بايتات JSON لأيٍّ من (2)-(5) — بهذا الشكل وحده تُكشف
     المفاتيح المكررة.
  7) لكل كليب في نافذته الزمنية فقط (الصيغة الجديدة، مرآة
     photo-develop/color-node-graph):
       {"clips": [{"clip": "a", "start": 0, "end": 12.5,
                   "state": {…حالة أيٍّ من (2)-(5) أو None/غائبة…}},
                  …], "crossfade_ms": 50,
                   "crossfade_adjacent": true}  ← اختياريان opt-in
     حالة كل كليب داخل [start,end] فقط وخارج النوافذ هوية
     صوتية. التنفيذ تقسيم الصوت عند حدود النوافذ بحدود عيّنات
     round(t*sample_rate) ‏(asplit+atrim+asetpts) وسلسلة كل
     مقطع ثم concat صوت فقط والفيديو copy من الأصل؛ end
     متجاوز مدة الصوت يُقص بتحذير مسمّى. رفض مسمّى قبل أي
     رندر وصفر ناتج: خلط clips مع مفاتيح الصيغ القديمة،
     مفاتيح مجهولة، start>=end/غير منتهٍ/سالب، نوافذ متداخلة
     (التجاور مسموح)، معرف مكرر، أكثر من 64 كليبًا، حالة
     كليب فاسدة/متداخلة clips، start عند/بعد مدة الصوت،
     نافذة أضيق من عيّنة بعد تقريب حدودها، تداخل عيّني بعد
     التقريب. الصيغ (2)-(5) تبقى مقبولة بسلوكها الحرفي
     (حالة واحدة على البرنامج كاملًا، legacy=True في الخطة)
     مع تحذير معلن عند تطبيقها. الكل محايد (كل الحالات
     مطفأة/محايدة أو clips فارغة) = applied=False بلا ملفات.

النطاقات الستة بترتيب الواجهة الثابت: lowshelf, peaking×4,
highshelf؛ type إن حضر يجب أن يطابق موضعه. النطاقات إن حضرت
فستة كاملة كما تصدرها الواجهة. النطاقات والحدود كما في
FairlightEqDynLogic/FairlightMixerLogic حرفيًا، والتقريب لخطوات
الواجهة (freq صحيح، gain/q/dB بخطوة 0.1، pan صحيح…).

الهوية (لا مرحلة فعّالة: EQ مطفأ أو كل نطاقاته مطفأة/كسبها صفر،
وDynamics مطفأة أو comp/gate مطفآن وlimiter مطفأ، وMixer كسبه
الفعّال 1 وPan صفر ومسموع) ترجع applied=False بلا إنشاء ملفات
وبلا لمس القائم. تنبيه معلن: limiter الواجهة افتراضيًا مشغّل
بسقف ‎-1dB، فحالة واجهة افتراضية كاملة ليست هوية — تُطبّق
limiter فعليًا ويظهر ذلك في stages/warnings؛ المفتاح الصريح في
الواجهة (opt-in مطفأ افتراضيًا) هو ما يحمي المسار القائم.
أي فساد (مفتاح مجهول/مكرر، نوع فاسد، خارج النطاق، type مخالف
لموضعه، عدد نطاقات ≠6) رفض مسمّى قبل أي رندر وبصفر ناتج:
لا تقصيص صامت خلافًا لتلجيم الواجهة التفاعلي.

التحويل لمرشحات ffmpeg فعلية بترتيب سلسلة معاينة WebAudio
نفسها (EQ ← Gate ← Comp ← Limiter ← Mixer):
  lowshelf/highshelf/equalizer: f, width_type=q, width=q, gain dB
  agate: threshold/range خطيان من dB، attack/release ms،
         ratio=2 (افتراضي ffmpeg؛ الواجهة بلا ratio)
  acompressor: threshold خطي، ratio، attack/release ms من ثواني
         الواجهة، makeup خطي من dB؛ knee يبقى افتراضي ffmpeg
         (2.828) لأن knee الواجهة 12dB بلا مقابل بنفس الوحدة
  alimiter: limit خطي من ceiling، level=false (لا إعادة تطبيع
         صامتة)، latency=true (تعويض تأخير lookahead)
  Mixer: الكسب الفعّال بصيغة الواجهة حرفيًا
         sqrt((gA1²+gA2²)/2)×gMAIN للقنوات المسموعة (Mute/Solo)،
         وPan مرجّح بمربع الكسب + Pan الرئيسي ملجومًا [-1,1]،
         ثم volume=الكسب وpan بمعاملات توازن قدرة ثابتة
         (أحادي: توزيع ستيريو؛ ستيريو: تخفيف القناة المقابلة).
الفيديو منسوخ copy بلا إعادة ترميز؛ الصوت يُعاد ترميزه AAC
192k بمعدل عيّنة المصدر (أحادي مع Pan يصير ستيريو معلنًا).

حدود صادقة:
  - تمريرة مستقلة (standalone) مثل بقية وحدات opt-in، لا مدمجة
    في غراف التصدير؛ تُحفظ أول قناة فيديو وكل قنوات الصوت
    (نفس السلسلة لكل قناة صوت)، وترجمة/بيانات/مرفقات لا تُنقل.
  - حالة الواجهة لكل كليب؛ الصيغة الجديدة clips[] تطبّق حالة
    كل كليب في نافذته فقط وخارجها هوية صوتية (مقاطع الهوية
    تُعاد ترميزها AAC ضمن التمريرة نفسها كأي مقطع، بلا تغيير
    مستوى من السلسلة؛ حدود عيّنية round(t*sample_rate) لكل
    قناة صوت بمعدلها، وsummary بحدود أول قناة صوت)، والصيغ
    القديمة حالة واحدة على البرنامج كاملًا بتحذير معلن.
    حدود النوافذ قطع صلب افتراضيًا؛ crossfade_ms اختياري
    (0..500، غائب/صفر = الغراف القديم حرفيًا) يمزج كل مقطع
    مفعّل مع نسخته الهوية بمنحنى smoothstep عند حدّيه داخل
    النافذة (لا يمدّها ولا يغيّر المدة؛ متجاوران يمران بالهوية
    عند الحد المشترك افتراضيًا، والمقاطع
    الأقصر من ضعف المنحدر تُقص منحدراتها لنصف طولها)، وحالة
    Gate/Comp/Limiter وEQ تبدأ من جديد عند بداية كل مقطع
    (لا lookahead/ذيل عبر الحد)، فطقطقة/عابر عند الحد ممكن.
    crossfade_adjacent اختياري بجانب clips فقط (bool صريح،
    غائب/False = الخطة والغراف والتقرير القائمة حرفيًا بلا
    مفتاح جديد، وغير bool رفض مسمّى) يحوّل الحد المشترك بين
    نافذتين متجاورتين (نهاية واحدة = بداية التالية ضمن 1e-6)
    إلى مزج smoothstep مباشر بين حالتي الكليبين حول الحد بلا
    مرور بالهوية: smoothstep واحد ممتد حول الحد بمنحدرَي
    الطرفين معًا (عند الحد وزن كل حالة نصف عند تساوي
    المنحدرين)، وسلسلة
    الجار تُرندر على مقطع الطرف الآخر (حالة Dynamics تبدأ من
    بداية ذلك المقطع)، والطرفان الخارجيان منحدر هوية كما
    كانا، وسلسلة متجاورة كل حد على حدة، وكليب هوية داخل زوج
    يشارك بفرع الهوية نفسه. يشترط crossfade_ms>0 وزوجًا
    متجاورًا واحدًا على الأقل وإلا رفض مسمّى صفر ناتج،
    وcrossfade_ms/adjacent بلا clips رفض مسمّى. التقرير عند
    التفعيل فقط يحمل crossfade_adjacent وadjacent_pairs.
    الحدود نسبية لبداية قناة الصوت (عيّنة صفر) لا لpts
    الحاوية. تجميع clips[] من كليبات التايملاين توصيل
    برنامج.py لاحقًا؛ هذه الوحدة backend فقط.
  - المصدر المخلوط واحد: A1/A2 لا عزل stems بينهما؛ Mixer
    يُطبّق ككسب/Pan كليين بصيغة معاينة الواجهة نفسها، لا ميكس
    حقيقي لقناتين منفصلتين.
  - Pan ستيريو توازن (balance) لا إعادة تموضع مصدر أحادي داخل
    صورة ستيريو قائمة؛ >2 قناة صوت مع Pan≠0 رفض مسمّى.
  - تردد نطاق فعّال ≥ نصف معدل العيّنة رفض مسمّى (لا تقصيص).
  - بلا قناة صوت وspec فعّال = رفض مسمّى بصفر ناتج.
  - تطابق المعاينة تقريبي في Dynamics (كاشف/knee مختلفان بين
    WebAudio وffmpeg)؛ EQ biquad RBJ في الطرفين.

الاستخدام كمكتبة (نمط تحميل برنامج.py بالمسار عبر importlib):
    mod = _load("fairlight", os.path.join(HERE, "fairlight-تصدير.py"))
    plan = mod.fairlight_plan(spec)            # تحقق بلا رندر
    rep  = mod.apply_fairlight_file(path, spec)        # في مكانه ذريًا
    rep  = mod.apply_fairlight(src, dst, spec)         # لملف آخر ذريًا
CLI:
    python3 fairlight-تصدير.py خطة --spec-json '{"mixer":{"MAIN":{"db":-6}}}'
    python3 fairlight-تصدير.py تطبيق in.mp4 [out.mp4] --spec-file حالة.json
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

TOOL_NAME = "Story Nox Fairlight EQ + Dynamics"
BAND_TYPES = ("lowshelf", "peaking", "peaking", "peaking",
              "peaking", "highshelf")
BAND_DEFAULTS = ((80, 0.0, 0.7), (250, 0.0, 1.0), (1000, 0.0, 1.0),
                 (3500, 0.0, 1.0), (8000, 0.0, 1.0), (12000, 0.0, 0.7))
# حدود الواجهة حرفيًا: (أدنى، أعلى، افتراضي، خطوة تقريب)
COMP_FIELDS = {"threshold": (-60.0, 0.0, -18.0, 0.1),
               "ratio": (1.0, 20.0, 3.0, 0.1),
               "attack": (0.001, 0.5, 0.01, 0.001),
               "release": (0.01, 1.0, 0.25, 0.001),
               "makeup": (0.0, 24.0, 0.0, 0.1)}
GATE_FIELDS = {"threshold": (-80.0, -10.0, -45.0, 0.1),
               "attack": (1.0, 100.0, 5.0, 1.0),
               "release": (50.0, 1000.0, 200.0, 1.0),
               "range": (-60.0, 0.0, -40.0, 0.1)}
LIMITER_FIELDS = {"ceiling": (-12.0, 0.0, -1.0, 0.1)}
MIXER_CHANNELS = ("A1", "A2", "MAIN")
MAX_CLIPS = 64
_EXTS = (".mp4", ".mov", ".m4v", ".mkv", ".m4a")


class Reject(ValueError):
    """spec/إدخال فاسد — رفض مسمّى السبب قبل أي رندر وبصفر ناتج."""


def _reject(msg: str):
    raise Reject(f"fairlight مرفوضة: {msg}")


# ------------------------------------------------------------ تحقق صارم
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
        _reject("JSON ليس كائن حالة Fairlight/payload")
    return parsed


def _num(value, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _reject(f"{where} ليست عددًا: {value!r}")
    v = float(value)
    if not math.isfinite(v):
        _reject(f"{where} غير منتهية: {value!r}")
    return v


def _bool(value, where: str) -> bool:
    if not isinstance(value, bool):
        _reject(f"{where} ليست true/false: {value!r}")
    return value


def _field(raw: dict, name: str, spec4, where: str) -> float:
    lo, hi, default, step = spec4
    if name not in raw:
        return default
    v = _num(raw[name], f"{where}.{name}")
    if not lo <= v <= hi:
        _reject(f"{where}.{name} خارج [{lo:g},{hi:g}] كما في "
                f"الواجهة: {v:g} (التصدير يرفض بدل التقصيص الصامت)")
    # تقريب خطوة الواجهة: Math.round(v/step)*step نحو +∞ عند النصف
    return math.floor(v / step + 0.5) * step


def _section(raw, where: str, allowed) -> dict:
    if not isinstance(raw, dict):
        _reject(f"{where} ليست قاموسًا: {raw!r}")
    for k in raw:
        if k not in allowed:
            _reject(f"مفتاح مجهول في {where}: {k!r} "
                    f"(المسموح {'/'.join(allowed)})")
    return raw


def _normalize_bands(raw) -> list:
    if raw is None:
        raw = [{} for _ in range(6)]
    if not isinstance(raw, list) or len(raw) != 6:
        _reject("bands ليست قائمة ستة نطاقات كما تصدرها الواجهة: "
                f"{raw!r}"[:160])
    out = []
    for i, b in enumerate(raw):
        _section(b, f"bands[{i}]", ("type", "freq", "gain", "q", "on"))
        if "type" in b and b["type"] != BAND_TYPES[i]:
            _reject(f"bands[{i}].type مخالف لموضعه الثابت في "
                    f"الواجهة: {b['type']!r} (المتوقع "
                    f"{BAND_TYPES[i]!r})")
        f0, g0, q0 = BAND_DEFAULTS[i]
        out.append({
            "type": BAND_TYPES[i],
            "freq": int(_field(b, "freq", (20, 20000, f0, 1),
                               f"bands[{i}]")),
            "gain": _field(b, "gain", (-15, 15, g0, 0.1),
                           f"bands[{i}]"),
            "q": _field(b, "q", (0.3, 10, q0, 0.1), f"bands[{i}]"),
            "on": _bool(b["on"], f"bands[{i}].on") if "on" in b
                  else True})
    return out


def _normalize_dyn_unit(raw, where: str, fields: dict,
                        default_on: bool) -> dict:
    if raw is None:
        raw = {}
    _section(raw, where, ("on",) + tuple(fields))
    out = {"on": _bool(raw["on"], f"{where}.on") if "on" in raw
           else default_on}
    for name, spec4 in fields.items():
        out[name] = _field(raw, name, spec4, where)
    return out


def _normalize_mixer(raw) -> dict:
    if raw is None:
        raw = {}
    _section(raw, "mixer", MIXER_CHANNELS)
    out = {}
    for ch in MIXER_CHANNELS:
        c = raw.get(ch) or {}
        _section(c, f"mixer.{ch}", ("db", "pan", "mute", "solo"))
        out[ch] = {
            "db": _field(c, "db", (-60, 12, 0.0, 0.1), f"mixer.{ch}"),
            "pan": int(_field(c, "pan", (-100, 100, 0, 1),
                              f"mixer.{ch}")),
            "mute": _bool(c["mute"], f"mixer.{ch}.mute")
                    if "mute" in c else False,
            "solo": _bool(c["solo"], f"mixer.{ch}.solo")
                    if "solo" in c else False}
    out["MAIN"]["solo"] = False     # كما في normalize الواجهة حرفيًا
    return out


def _extract(spec) -> tuple[dict, str]:
    """spec ← (أقسام خام eq/dynamics/mixer، صيغة المصدر)."""
    if isinstance(spec, (str, bytes)):
        return _extract(_parse_json_spec(spec))[0], "json"
    if not isinstance(spec, dict) or not spec:
        _reject("ليست قاموس حالة Fairlight/payload غير فارغ "
                "(الهوية الصريحة هي None أو حالة محايدة)")
    keys = set(spec)
    if keys <= set(MIXER_CHANNELS):
        return {"mixer": spec}, "mixer-state"
    if keys & {"eqOn", "dynOn", "bands", "comp", "gate", "limiter"}:
        for k in keys - {"eqOn", "dynOn", "bands", "comp", "gate",
                         "limiter", "mixer"}:
            _reject(f"مفتاح مجهول بجانب حالة EQ/Dynamics: {k!r}")
        return {"eq": {"on": spec.get("eqOn", True),
                       "bands": spec.get("bands")},
                "dynamics": {"on": spec.get("dynOn", True),
                             "comp": spec.get("comp"),
                             "gate": spec.get("gate"),
                             "limiter": spec.get("limiter")},
                "mixer": spec.get("mixer")}, "eqdyn-state"
    for k in keys - {"tool", "version", "eq", "dynamics", "mixer",
                     "note"}:
        _reject(f"مفتاح مجهول في spec/payload: {k!r} (المسموح "
                f"eq/dynamics/mixer أو payload الواجهة)")
    if not keys & {"eq", "dynamics", "mixer"}:
        _reject("payload بلا eq/dynamics/mixer")
    if "tool" in spec and spec["tool"] != TOOL_NAME:
        _reject(f"tool غير معروف في payload: {spec['tool']!r} "
                f"(المتوقع {TOOL_NAME!r})")
    if "version" in spec and (isinstance(spec["version"], bool)
                               or spec["version"] != 1):
        _reject(f"version payload غير مدعومة: {spec['version']!r} "
                f"(المدعومة 1)")
    if "note" in spec and not isinstance(spec["note"], str):
        _reject(f"note في payload ليست نصًا: {spec['note']!r}")
    fmt = "payload" if "tool" in spec else "direct"
    return {k: spec.get(k) for k in ("eq", "dynamics", "mixer")}, fmt


def _normalize(spec) -> tuple[dict, str]:
    raw, fmt = _extract(spec)
    eq_raw = raw.get("eq")
    if eq_raw is None:
        eq = {"on": False, "bands": _normalize_bands(None)}
    else:
        _section(eq_raw, "eq", ("on", "bands"))
        eq = {"on": _bool(eq_raw["on"], "eq.on") if "on" in eq_raw
              else True,
              "bands": _normalize_bands(eq_raw.get("bands"))}
    dyn_raw = raw.get("dynamics")
    if dyn_raw is None:
        dyn = {"on": False,
               "comp": _normalize_dyn_unit(None, "comp",
                                           COMP_FIELDS, False),
               "gate": _normalize_dyn_unit(None, "gate",
                                           GATE_FIELDS, False),
               "limiter": _normalize_dyn_unit(None, "limiter",
                                              LIMITER_FIELDS, False)}
    else:
        _section(dyn_raw, "dynamics",
                 ("on", "comp", "gate", "limiter"))
        dyn = {"on": _bool(dyn_raw["on"], "dynamics.on")
               if "on" in dyn_raw else True,
               "comp": _normalize_dyn_unit(dyn_raw.get("comp"),
                                           "comp", COMP_FIELDS,
                                           False),
               "gate": _normalize_dyn_unit(dyn_raw.get("gate"),
                                           "gate", GATE_FIELDS,
                                           False),
               # limiter الواجهة افتراضيًا مشغّل (on!==false)
               "limiter": _normalize_dyn_unit(dyn_raw.get("limiter"),
                                              "limiter",
                                              LIMITER_FIELDS, True)}
    mixer = _normalize_mixer(raw.get("mixer"))
    return {"eq": eq, "dynamics": dyn, "mixer": mixer}, fmt


# ------------------------------------------------------------ رياضيات نقية
def _db_to_gain(db: float) -> float:
    """كما في الواجهة: ‎-60dB فأدنى = صفر (كتم فعلي)."""
    if db <= -59.95:
        return 0.0
    return round(10 ** (db / 20) * 10000) / 10000


def mixer_effective(mixer: dict) -> dict:
    """كسب/Pan كليان بصيغة FairlightMixerLogic.effective حرفيًا."""
    any_solo = mixer["A1"]["solo"] or mixer["A2"]["solo"]
    audible = [ch for ch in ("A1", "A2")
               if not mixer[ch]["mute"]
               and (not any_solo or mixer[ch]["solo"])]
    if mixer["MAIN"]["mute"] or not audible:
        return {"gain": 0.0, "pan": 0.0, "audible": audible}
    sum_sq = pan_w = 0.0
    for ch in audible:
        g = _db_to_gain(mixer[ch]["db"])
        sum_sq += g * g
        pan_w += (mixer[ch]["pan"] / 100) * g * g
    gain = math.sqrt(sum_sq / 2) * _db_to_gain(mixer["MAIN"]["db"])
    pan = (pan_w / sum_sq if sum_sq > 0 else 0.0) \
        + mixer["MAIN"]["pan"] / 100
    return {"gain": round(gain * 10000) / 10000,
            "pan": round(min(1.0, max(-1.0, pan)) * 10000) / 10000,
            "audible": audible}


def _stages(state: dict) -> list:
    """المراحل الفعّالة فعليًا بترتيب السلسلة."""
    out = []
    eq, dyn = state["eq"], state["dynamics"]
    if eq["on"] and any(b["on"] and b["gain"] != 0
                        for b in eq["bands"]):
        out.append("eq")
    if dyn["on"] and dyn["gate"]["on"] and dyn["gate"]["range"] != 0:
        out.append("gate")
    if dyn["on"] and dyn["comp"]["on"] and (
            dyn["comp"]["ratio"] != 1 or dyn["comp"]["makeup"] != 0):
        out.append("comp")
    if dyn["on"] and dyn["limiter"]["on"]:
        out.append("limiter")
    eff = mixer_effective(state["mixer"])
    if eff["gain"] != 1 or eff["pan"] != 0:
        out.append("mixer")
    return out


_STAGE_ORDER = ("eq", "gate", "comp", "limiter", "mixer")
_LEGACY_KEYS = {"tool", "version", "eq", "dynamics", "mixer",
                "note", "eqOn", "dynOn", "bands", "comp", "gate",
                "limiter", "A1", "A2", "MAIN"}


def _legacy_plan(spec, warn_global=True) -> dict:
    """خطة الصيغة القديمة حرفيًا: حالة واحدة على البرنامج كاملًا.
    None/هوية ← applied=False؛ فاسد ← Reject مسمّى. warn_global
    يضيف تحذير «على البرنامج كاملًا» المعلن (يُطفأ لحالة كليب
    داخل نافذته في صيغة clips[])."""
    if spec is None:
        state, fmt = _normalize({"mixer": {}})[0], "none"
        state["dynamics"]["limiter"]["on"] = False
    else:
        state, fmt = _normalize(spec)
    stages = _stages(state)
    warnings = []
    if "limiter" in stages and stages == ["limiter"]:
        warnings.append(
            "المرحلة الفعّالة الوحيدة limiter بسقف "
            f"{state['dynamics']['limiter']['ceiling']:g}dB — وهو "
            "افتراضي الواجهة المشغّل؛ أطفئه إن لم تقصده")
    if "mixer" in stages:
        eff = mixer_effective(state["mixer"])
        if eff["gain"] == 0:
            warnings.append("Mixer يكتم الناتج كليًا (كسب فعّال صفر)")
        elif eff["gain"] > 1:
            warnings.append(
                f"كسب Mixer الفعّال {eff['gain']:g} (>0dB) — "
                "قصّ ذروات متوقع بلا limiter")
    if stages and warn_global:
        warnings.append(
            "حالة Fairlight واحدة تُطبق على البرنامج كاملًا — "
            "الصيغة الجديدة clips[] لكل كليب في نافذته")
    return {"applied": bool(stages), "identity": not stages,
            "legacy": spec is not None, "clips": [],
            "summary": {"windows": [], "clips": 0,
                        "applied_clips": 0},
            "state": state, "stages": stages,
            "mixer_effective": mixer_effective(state["mixer"]),
            "filter": build_filter_chain(state, 2) if stages else "",
            "warnings": warnings, "spec_format": fmt,
            "standalone_reencode": bool(stages)}


def _window_num(v, name: str) -> float:
    """حد نافذة: رقم منتهٍ في [0,86400] (مرآة Photo/Color)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _reject(f"{name} ليست رقمًا: {v!r}")
    v = float(v)
    if not math.isfinite(v):
        _reject(f"{name} غير منتهية: {v!r}")
    if v < 0 or v > 86400:
        _reject(f"{name}={v} خارج [0,86400]")
    return v


def _clips_plan(spec: dict) -> dict:
    """صيغة clips[]: حالة Fairlight كل كليب في نافذته فقط.

    رفض مسمّى قبل أي رندر: خلط مع مفاتيح قديمة/مجهول/مكرر/>64/
    start>=end/غير منتهٍ/سالب/متداخل (التجاور مسموح)/حالة كليب
    فاسدة أو clips متداخلة باسم الكليب. الكل محايد ←
    applied=False. مفاتيح الخطة العليا applied/identity/stages/
    warnings كما القديمة، وsummary بالنوافذ المعلنة (الفعلية
    عيّنيًا في تقرير التطبيق بعد قياس المدة/معدل العيّنة).
    لا state/filter/mixer_effective عالميين (None/""/None):
    حالة كل كليب ومرشحه الستيريو المرجعي في clips[] نفسها."""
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
            _reject(f"{cid}: نافذة فارغة start={start} >= "
                    f"end={end} مرفوضة")
        raw_state = c.get("state")
        if isinstance(raw_state, dict) and "clips" in raw_state:
            _reject(f"{cid}: حالة كليب بصيغة clips متداخلة "
                    f"مرفوضة — state حالة Fairlight قديمة فقط")
        try:
            sub = _legacy_plan(raw_state, warn_global=False)
        except Reject as e:
            _reject(f"{cid}: " + str(e).removeprefix(
                "fairlight مرفوضة: "))
        entry_warnings = [f"{cid}: {w}" for w in sub["warnings"]]
        entries.append({
            "clip": cid, "start": start, "end": end,
            "state": sub["state"],
            "state_format": sub["spec_format"],
            "applied": sub["applied"], "identity": sub["identity"],
            "stages": sub["stages"], "filter": sub["filter"],
            "mixer_effective": sub["mixer_effective"],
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
    stages = [s for s in _STAGE_ORDER
              if any(s in e["stages"] for e in entries)]
    plan = {"applied": applied, "identity": not applied,
            "legacy": False, "spec_format": "clips",
            "crossfade_ms": xf_ms,
            "clips": entries, "state": None, "filter": "",
            "mixer_effective": None, "stages": stages,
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
        plan["crossfade_adjacent"] = True
        plan["adjacent_pairs"] = adjacent_pairs
        plan["summary"]["crossfade_adjacent"] = True
        plan["summary"]["adjacent_pairs"] = adjacent_pairs
    return plan


def fairlight_plan(spec) -> dict:
    """تحقق opt-in بلا رندر ولا ملفات (عقد مثل color_wheels_plan):
    None/هوية ← applied=False؛ فاسد ← Reject مسمّى؛ غير ذلك خطة
    فيها الحالة المنظّفة الكاملة والمراحل الفعّالة وسلسلة مرشحات
    ستيريو مرجعية (apply يعيد بناءها لكل قناة صوت بحسب قنواتها).
    صيغة clips[] لكل كليب في نافذته، أو قديمة على البرنامج
    كاملًا بسلوكها الحرفي (legacy=True) وتحذير معلن؛ الخلط
    رفض مسمّى."""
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
    return _legacy_plan(spec)


# ------------------------------------------------------------ مرشحات ffmpeg
def _fmt(v: float) -> str:
    return f"{v:.10g}"


def _lin(db: float) -> float:
    return 10 ** (db / 20)


def build_filter_chain(state: dict, channels: int) -> str:
    """سلسلة مرشحات صوت كاملة لقناة صوت بعدد قنواتها (1 أو 2).
    >2 مع Pan≠0 رفض مسمّى؛ >2 بلا Pan تُبنى بلا مرحلة Pan."""
    if isinstance(channels, bool) or not isinstance(channels, int) \
            or channels < 1:
        _reject(f"عدد قنوات صوت غير صالح: {channels!r}")
    stages = _stages(state)
    eq, dyn = state["eq"], state["dynamics"]
    parts = []
    if "eq" in stages:
        for b in eq["bands"]:
            if not b["on"] or b["gain"] == 0:
                continue
            name = {"lowshelf": "lowshelf",
                    "highshelf": "highshelf"}.get(b["type"],
                                                  "equalizer")
            parts.append(f"{name}=f={b['freq']}:width_type=q:"
                         f"width={_fmt(b['q'])}:"
                         f"gain={_fmt(b['gain'])}")
    if "gate" in stages:
        g = dyn["gate"]
        parts.append(
            f"agate=threshold={_fmt(_lin(g['threshold']))}:"
            f"range={_fmt(_lin(g['range']))}:ratio=2:"
            f"attack={_fmt(g['attack'])}:"
            f"release={_fmt(g['release'])}")
    if "comp" in stages:
        c = dyn["comp"]
        parts.append(
            f"acompressor=threshold={_fmt(_lin(c['threshold']))}:"
            f"ratio={_fmt(c['ratio'])}:"
            f"attack={_fmt(c['attack'] * 1000)}:"
            f"release={_fmt(c['release'] * 1000)}:"
            f"makeup={_fmt(_lin(c['makeup']))}")
    if "limiter" in stages:
        parts.append(
            f"alimiter=limit={_fmt(_lin(dyn['limiter']['ceiling']))}"
            f":level=false:latency=true")
    if "mixer" in stages:
        eff = mixer_effective(state["mixer"])
        if eff["gain"] != 1:
            parts.append(f"volume={_fmt(eff['gain'])}")
        pan = eff["pan"]
        if pan != 0:
            if channels > 2:
                _reject(f"Pan Mixer ({pan:g}) على صوت {channels} "
                        f"قنوات غير مدعوم — أعد Pan للمركز أو "
                        f"حوّل المصدر لستيريو أولًا")
            if channels == 1:
                gl = math.cos((pan + 1) * math.pi / 4)
                gr = math.sin((pan + 1) * math.pi / 4)
                parts.append(f"pan=stereo|c0={_fmt(gl)}*c0"
                             f"|c1={_fmt(gr)}*c0")
            else:
                gl = math.cos(max(0.0, pan) * math.pi / 2)
                gr = math.cos(max(0.0, -pan) * math.pi / 2)
                parts.append(f"pan=stereo|c0={_fmt(gl)}*c0"
                             f"|c1={_fmt(gr)}*c1")
    return ",".join(parts) if parts else "anull"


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


def _validate_timeout(timeout) -> None:
    if isinstance(timeout, bool) \
            or not isinstance(timeout, (int, float)) \
            or not math.isfinite(timeout) or timeout <= 0:
        _reject(f"timeout غير صالح: {timeout!r}")


def _audio_duration(info: dict, auds: list):
    """مدة الصوت للنوافذ: أقصر مدة قناة صوت معلومة، وإلا مدة
    الحاوية؛ غير قابلة للقياس ← None (رفض لاحق مسمّى)."""
    durs = []
    for a in auds:
        try:
            d = float(a.get("duration"))
        except (TypeError, ValueError):
            continue
        if math.isfinite(d) and d > 0:
            durs.append(d)
    if durs:
        return min(durs)
    try:
        d = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        return None
    return d if math.isfinite(d) and d > 0 else None


def _validate_clip_windows(plan: dict, duration) -> list:
    """نوافذ clips مقابل مدة الصوت قبل الرندر: start عند/بعد
    المدة رفض، end متجاوز يُقص بتحذير مسمّى. يكتب
    effective_end في كل entry ويرجع التحذيرات."""
    if duration is None or not math.isfinite(duration) \
            or duration <= 0:
        _reject(f"مدة صوت غير قابلة للقياس لنوافذ clips: "
                f"{duration!r}")
    warnings = []
    for e in plan["clips"]:
        cid = e["clip"]
        if e["start"] >= duration:
            _reject(f"{cid}: start={e['start']} عند/بعد مدة "
                    f"الصوت {round(duration, 3)} مرفوض")
        eff_end = min(e["end"], duration)
        if e["end"] > duration + 1e-9:
            warnings.append(
                f"{cid}: end={e['end']} يتجاوز مدة الصوت "
                f"{round(duration, 3)} قُص إلى "
                f"{round(eff_end, 3)}")
        e["effective_end"] = eff_end
    return warnings


def _clips_audio_graph(plan: dict, stream_idx: int, sr: int,
                       channels: int, layout, duration) -> tuple:
    """غراف مقاطع صوت لقناة صوت واحدة: تقسيم [0,المدة] عند
    حدود النوافذ عيّنيًا round(t*sr) وconcat صوت فقط.

    كل مقطع atrim بحدود عيّنات وasetpts لصفره؛ مقطع الكليب
    المفعّل build_filter_chain(state) القائمة، والفجوة/المحايد
    هوية anull، وaformat موحّد (fltp/المعدل/التخطيط) قبل
    concat. أحادي مع Pan في أي كليب مفعّل: كل المقاطع تخرج
    ستيريو (الفجوة/بلا Pan تُنسخ لقناتين) ليصح concat.
    المقطع الأخير مفتوح النهاية (لا end_sample) فلا يُقتطع
    ذيل أطول من مدة الحاوية المعلنة. يرجع (fragment,
    segments, bounds) وbounds حدود عيّنات كل entry.
    رفض مسمّى قبل الرندر: نافذة أضيق من عيّنة، تداخل عيّني،
    Pan على >2 قناة (عبر build_filter_chain)، نايكويست."""
    total = int(round(duration * sr))
    if total <= 0:
        _reject("مدة/عيّنات صوت صفرية لنوافذ clips")
    entries = plan["clips"]
    bounds = []
    for e in entries:
        cid = e["clip"]
        if "eq" in e["stages"]:
            for b in e["state"]["eq"]["bands"]:
                if b["on"] and b["gain"] != 0 \
                        and b["freq"] >= sr / 2:
                    _reject(f"{cid}: تردد نطاق {b['type']} "
                            f"{b['freq']}Hz عند/فوق نايكويست "
                            f"معدل العيّنة {sr}Hz — خفّض "
                            f"التردد أو ارفع معدل المصدر")
        s0 = min(total, max(0, int(round(e["start"] * sr))))
        s1 = min(total, max(0, int(round(e["effective_end"] * sr))))
        if s0 >= total:
            _reject(f"{cid}: start={e['start']} بعد آخر عيّنة "
                    "في الصوت مرفوض")
        if s1 <= s0:
            _reject(f"{cid}: نافذة [{e['start']},{e['end']}] "
                    f"أضيق من عيّنة بعد تقريب حدودها عند "
                    f"sample_rate={sr} مرفوضة")
        bounds.append((s0, s1))
    for (a, (a0, a1)), (b, (b0, b1)) in zip(
            zip(entries, bounds), zip(entries[1:], bounds[1:])):
        if b0 < a1:
            _reject(f"نوافذ {a['clip']} و{b['clip']} تتداخل "
                    "عيّنيًا بعد تقريب الحدود مرفوضة")
    cuts = sorted({0, total}
                  | {s for pair in bounds for s in pair})
    segments = []
    for s0, s1 in zip(cuts, cuts[1:]):
        if s1 <= s0:
            continue
        entry = next((e for e, (w0, w1) in zip(entries, bounds)
                      if w0 <= s0 < w1), None)
        segments.append({"s0": s0, "s1": s1, "entry": entry,
                         "rendered": bool(entry
                                          and entry["applied"])})
    out_stereo = channels == 1 and any(
        e["applied"] and e["mixer_effective"]["pan"] != 0
        for e in entries)
    out_layout = "stereo" if out_stereo else layout
    aformat = f"aformat=sample_fmts=fltp:sample_rates={sr}"
    if out_layout:
        aformat += f":channel_layouts={out_layout}"
    report = [{"start": round(sg["s0"] / sr, 6),
               "end": round(sg["s1"] / sr, 6),
               "clip": sg["entry"]["clip"] if sg["entry"] else None,
               "rendered": sg["rendered"]} for sg in segments]
    pfx = f"fl{stream_idx}_"
    parts = [f"[0:a:{stream_idx}]asplit={len(segments)}"
             + "".join(f"[{pfx}sp{i}]"
                       for i in range(len(segments)))]

    def branch_chain(e):
        """سلسلة فرع مزج: حالة كليب مفعّلة أو هوية anull،
        مع نسخ ستيريو عند الحاجة ليصح amix/concat."""
        if e is not None and e["applied"]:
            chain = build_filter_chain(e["state"], channels)
            if out_stereo and e["mixer_effective"]["pan"] == 0:
                chain += ",pan=stereo|c0=c0|c1=c0"
            return chain
        chain = "anull"
        if out_stereo:
            chain += ",pan=stereo|c0=c0|c1=c0"
        return chain

    adj_on = plan.get("crossfade_adjacent") is True
    for i, sg in enumerate(segments):
        last = i == len(segments) - 1
        trim = f"[{pfx}sp{i}]atrim=start_sample={sg['s0']}"
        if not last:
            trim += f":end_sample={sg['s1']}"
        trim += ",asetpts=PTS-STARTPTS"
        entry = sg["entry"]
        prev_e = segments[i - 1]["entry"] if i > 0 else None
        next_e = segments[i + 1]["entry"] \
            if i + 1 < len(segments) else None
        prev_adj = bool(adj_on and entry and prev_e
                        and abs(entry["start"]
                                - prev_e["end"]) <= 1e-6)
        next_adj = bool(adj_on and entry and next_e
                        and abs(next_e["start"]
                                - entry["end"]) <= 1e-6)
        xf_adj_s = plan.get("crossfade_ms", 0) / 1000.0
        if entry and xf_adj_s > 0 and (prev_adj or next_adj) \
                and (sg["rendered"]
                     or (prev_adj and prev_e["applied"])
                     or (next_adj and next_e["applied"])):
            # مزج مباشر بين المتجاورين: ثلاثة فروع (حالة
            # الكليب/جار الرأس أو الهوية/جار الذيل أو الهوية)
            # بأوزان تقسيم وحدة smoothstep: عند حد مشترك
            # ينتقل الوزن من حالة الجار لحالة الكليب بلا
            # مرور بالهوية، والطرف الخارجي منحدر هوية كما
            # كان. كليب هوية بجار مفعّل يشارك بفرع anull.
            seg_dur = (sg["s1"] - sg["s0"]) / sr
            ramp = min(xf_adj_s, seg_dur / 2)
            if prev_adj:
                # smoothstep واحد حول الحد: بدأ قبل هذا
                # المقطع بمنحدر السابق وينتهي بمنحدر هذا،
                # فعند الحد وزن الحالتين متكامل بلا قفزة
                prev_dur = (segments[i - 1]["s1"]
                            - segments[i - 1]["s0"]) / sr
                r_prev = min(xf_adj_s, prev_dur / 2)
                uh = (f"min(1\\,max(0\\,(t+{r_prev:.6f})/"
                      f"{r_prev + ramp:.6f}))")
            else:
                uh = f"min(1\\,t/{ramp:.6f})"
            ah = f"({uh}*{uh}*(3-2*{uh}))"
            if next_adj:
                next_dur = (segments[i + 1]["s1"]
                            - segments[i + 1]["s0"]) / sr
                r_next = min(xf_adj_s, next_dur / 2)
                uv = (f"min(1\\,max(0\\,1-(t-"
                      f"{seg_dur - ramp:.6f})/"
                      f"{ramp + r_next:.6f}))")
            else:
                uv = (f"min(1\\,max(0\\,"
                      f"({seg_dur:.6f}-t)/{ramp:.6f}))")
            bv = f"({uv}*{uv}*(3-2*{uv}))"
            branches = [
                (branch_chain(entry), f"min({ah}\\,{bv})", "o"),
                (branch_chain(prev_e if prev_adj else None),
                 f"((1-{ah})*{bv})", "h"),
                (branch_chain(next_e if next_adj else None),
                 f"({ah}*(1-{bv}))", "t")]
            parts.append(
                f"{trim},asplit=3"
                + "".join(f"[{pfx}xf{i}{tag}]"
                          for _, _, tag in branches))
            for chain, weight, tag in branches:
                parts.append(
                    f"[{pfx}xf{i}{tag}]{chain},"
                    f"asetnsamples=n=64,"
                    f"volume=eval=frame:volume='{weight}',"
                    f"{aformat}[{pfx}xf{i}{tag}g]")
            parts.append(
                "".join(f"[{pfx}xf{i}{tag}g]"
                        for _, _, tag in branches)
                + f"amix=inputs=3:normalize=0,{aformat}"
                f"[{pfx}st{i}]")
            continue
        if sg["rendered"]:
            chain = build_filter_chain(sg["entry"]["state"],
                                       channels)
            xf = plan.get("crossfade_ms", 0) / 1000.0
            seg_dur = (sg["s1"] - sg["s0"]) / sr
            ramp = min(xf, seg_dur / 2) if xf > 0 else 0
            if ramp > 0:
                # مزج smoothstep مع الهوية عند الحدين داخل
                # النافذة: asetnsamples صغير فتقييم volume
                # كل ~64 عيّنة، والمدة/الحدود بلا تغيير
                u = (f"min(1\\,min(t/{ramp:.6f}\\,"
                     f"max(0\\,({seg_dur:.6f}-t)/{ramp:.6f})))")
                g = f"({u}*{u}*(3-2*{u}))"
                ident = "anull"
                if out_stereo:
                    ident += ",pan=stereo|c0=c0|c1=c0"
                proc = chain
                if out_stereo and sg["entry"][
                        "mixer_effective"]["pan"] == 0:
                    proc += ",pan=stereo|c0=c0|c1=c0"
                parts.append(
                    f"{trim},asplit=2[{pfx}xf{i}p][{pfx}xf{i}i]")
                parts.append(
                    f"[{pfx}xf{i}p]{proc},asetnsamples=n=64,"
                    f"volume=eval=frame:volume='{g}',"
                    f"{aformat}[{pfx}xf{i}pg]")
                parts.append(
                    f"[{pfx}xf{i}i]{ident},asetnsamples=n=64,"
                    f"volume=eval=frame:volume='1-{g}',"
                    f"{aformat}[{pfx}xf{i}ig]")
                parts.append(
                    f"[{pfx}xf{i}pg][{pfx}xf{i}ig]"
                    f"amix=inputs=2:normalize=0,{aformat}"
                    f"[{pfx}st{i}]")
                continue
            seg = f"{trim},{chain}"
            if out_stereo and \
                    sg["entry"]["mixer_effective"]["pan"] == 0:
                seg += ",pan=stereo|c0=c0|c1=c0"
        else:
            seg = f"{trim},anull"
            if out_stereo:
                seg += ",pan=stereo|c0=c0|c1=c0"
        parts.append(f"{seg},{aformat}[{pfx}st{i}]")
    parts.append("".join(f"[{pfx}st{i}]"
                         for i in range(len(segments)))
                 + f"concat=n={len(segments)}:v=0:a=1"
                 f"[aout{stream_idx}]")
    return ";".join(parts), report, bounds


def _clips_summary(plan: dict, sr: int, bounds: list,
                   segments: list) -> dict:
    """summary بالنوافذ الفعلية عيّنيًا (أول قناة صوت) بعد
    قياس المدة/معدل العيّنة."""
    summary = {
        "windows": [{"clip": e["clip"],
                     "start": round(s0 / sr, 6),
                     "end": round(s1 / sr, 6),
                     "declared_start": e["start"],
                     "declared_end": e["end"],
                     "effective_end": round(e["effective_end"], 6),
                     "applied": e["applied"],
                     "stages": e["stages"]}
                    for e, (s0, s1) in zip(plan["clips"], bounds)],
        "segments": segments,
        "clips": len(plan["clips"]),
        "crossfade_ms": plan.get("crossfade_ms", 0),
        "applied_clips": sum(e["applied"] for e in plan["clips"])}
    if plan.get("crossfade_adjacent"):
        summary["crossfade_adjacent"] = True
        summary["adjacent_pairs"] = plan["adjacent_pairs"]
    return summary


def apply_fairlight(src, dst, spec, timeout=1800) -> dict:
    """تطبيق Fairlight من src إلى dst ذريًا (tmp بجانب dst ثم
    replace). هوية ← applied=False بلا إنشاء/لمس أي ملف. فاسد/
    مصدر بلا صوت/تردد فوق نايكويست ← Reject قبل الرندر وبصفر
    ناتج، وفشل ffmpeg يترك src وdst القائم كما هما بلا tmp.
    الفيديو منسوخ copy؛ الصوت AAC 192k بمعدل عيّنة المصدر."""
    plan = fairlight_plan(spec)
    _validate_timeout(timeout)
    if not plan["applied"]:
        return {**plan, "output": None, "video": None,
                "note": "هوية/غياب opt-in: لا ملفات ولا تغيير"}
    if not isinstance(src, str) or not src or not os.path.isfile(src):
        _reject(f"ملف إدخال غير موجود: {src!r}")
    if not isinstance(dst, str) or not dst:
        _reject(f"مسار إخراج غير صالح: {dst!r}")
    ext = os.path.splitext(dst)[1].lower()
    if ext not in _EXTS:
        _reject(f"امتداد إخراج غير مدعوم: {ext or 'بلا امتداد'} "
                f"(المسموح {'/'.join(_EXTS)})")
    if os.path.abspath(src) == os.path.abspath(dst):
        return apply_fairlight_file(src, spec, timeout=timeout)
    info = _probe(src)
    streams = info.get("streams") or []
    auds = [s for s in streams if s.get("codec_type") == "audio"]
    if not auds:
        _reject(f"لا قناة صوت في الإدخال لتطبيق Fairlight: {src}")
    has_video = any(s.get("codec_type") == "video" for s in streams)
    seg_warns, segments, summary = [], [], None
    chains = []
    if plan["legacy"]:
        state = plan["state"]
        for i, a in enumerate(auds):
            try:
                sr = int(a.get("sample_rate") or 0)
                ch = int(a.get("channels") or 0)
            except (TypeError, ValueError):
                sr = ch = 0
            if sr <= 0 or ch < 1:
                _reject(f"قناة صوت {i} بلا معدل عيّنة/قنوات معلومة")
            if "eq" in plan["stages"]:
                for b in state["eq"]["bands"]:
                    if b["on"] and b["gain"] != 0 \
                            and b["freq"] >= sr / 2:
                        _reject(f"تردد نطاق {b['type']} "
                                f"{b['freq']}Hz عند/فوق نايكويست "
                                f"معدل العيّنة {sr}Hz — خفّض "
                                f"التردد أو ارفع معدل المصدر")
            chains.append(build_filter_chain(state, ch))
    else:
        duration = _audio_duration(info, auds)
        seg_warns = _validate_clip_windows(plan, duration)
        for i, a in enumerate(auds):
            try:
                sr = int(a.get("sample_rate") or 0)
                ch = int(a.get("channels") or 0)
            except (TypeError, ValueError):
                sr = ch = 0
            if sr <= 0 or ch < 1:
                _reject(f"قناة صوت {i} بلا معدل عيّنة/قنوات معلومة")
            layout = a.get("channel_layout") or (
                "mono" if ch == 1 else
                "stereo" if ch == 2 else None)
            graph, segs, bounds = _clips_audio_graph(
                plan, i, sr, ch, layout, duration)
            chains.append(graph)
            if i == 0:
                segments = segs
                summary = _clips_summary(plan, sr, bounds, segs)
    dst_dir = os.path.dirname(os.path.abspath(dst))
    os.makedirs(dst_dir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".fairlight-", suffix=ext,
                                dir=dst_dir)
    os.close(fd)
    try:
        fc = ";".join(f"[0:a:{i}]{c}[aout{i}]"
                      for i, c in enumerate(chains)) \
            if plan["legacy"] else ";".join(chains)
        cmd = [FFMPEG, "-y", "-v", "error", "-i", src,
               "-filter_complex", fc]
        if has_video:
            cmd += ["-map", "0:v:0"]
        for i in range(len(auds)):
            cmd += ["-map", f"[aout{i}]"]
        cmd += ["-map_metadata", "0", "-map_chapters", "0"]
        if has_video:
            cmd += ["-c:v", "copy"]
        cmd += ["-c:a", "aac", "-b:a", "192k", tmp]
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
        out_auds = [s for s in out_info.get("streams") or []
                    if s.get("codec_type") == "audio"]
        if len(out_auds) != len(auds) or os.path.getsize(tmp) == 0:
            raise RuntimeError("ناتج ffmpeg بلا قنوات الصوت "
                               "المتوقعة/فارغ — لم يُستبدل شيء")
        with open(tmp, "rb") as fh:
            os.fsync(fh.fileno())
        os.replace(tmp, dst)
        tmp = None
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)
    duration = None
    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError):
        pass
    note = ("تمريرة مستقلة؛ الفيديو منسوخ بلا إعادة "
            "ترميز والصوت AAC 192k؛ ترجمة/بيانات لا تُنقل")
    if not plan["legacy"]:
        note += ("؛ حالة كل كليب في نافذته فقط وخارج النوافذ "
                 "هوية صوتية، بتقسيم عيّني "
                 "round(t*sample_rate) وconcat صوت فقط")
    return {**plan, "filter": chains[0], "filters": chains,
            **({} if plan["legacy"] else
               {"summary": summary, "segments": segments}),
            "output": dst,
            "video": "copy" if has_video else "none",
            "audio_streams": len(auds), "duration_s": duration,
            "warnings": plan["warnings"] + seg_warns,
            "note": note}


def apply_fairlight_file(path, spec, timeout=1800) -> dict:
    """تطبيق في مكان الملف نفسه ذريًا: هوية ← بلا لمس؛
    فشل ← الأصل سليم كما هو."""
    plan = fairlight_plan(spec)
    if not plan["applied"]:
        return {**plan, "path": path, "output": None,
                "note": "هوية/غياب opt-in: الملف لم يُلمس"}
    ext = os.path.splitext(path)[1].lower() or ".mp4"
    fd, staging = tempfile.mkstemp(
        prefix=".fairlight-", suffix=ext,
        dir=os.path.dirname(os.path.abspath(path)))
    os.close(fd)
    os.unlink(staging)               # اسم فريد فقط؛ الكتابة ذرية هناك
    try:
        rep = apply_fairlight(path, staging, spec, timeout=timeout)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    return {**rep, "path": path, "output": path}


# ------------------------------------------------------------ CLI
def _cli(argv) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Fairlight للتصدير")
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
    a = ap.parse_args(argv)
    spec = None
    if a.spec_file:
        with open(a.spec_file, encoding="utf-8") as fh:
            spec = fh.read()          # نص: يكشف المفاتيح المكررة
    elif a.spec_json is not None:
        spec = a.spec_json
    try:
        if a.cmd in ("خطة", "plan"):
            rep = fairlight_plan(spec)
        elif a.dst:
            rep = apply_fairlight(a.src, a.dst, spec)
        else:
            rep = apply_fairlight_file(a.src, spec)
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
