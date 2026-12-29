#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
رندر منحنيات Graph Editor فعليًا في التصدير — وحدة جديدة مستقلة
================================================================
محلية مجانية، بعيدًا عن متصفح المستخدم، بلا ثري دي/نشر/مدفوع.
لا تعدّل برنامج.py ولا أي ملف قائم؛ الدمج عند المنسّق (انظر آخر الترويسة).

السياق المفحوص فعليًا قبل الكتابة:
- سحب-قص-وغراف.py: منحنى خاصية {property, points:[{t,value,in,out,
  interp}]}، خصائص x/y (px) وscale وopacity (0..1) وspeed (>0)،
  evaluate_curve بيزير/خطي/hold، وintegrate_speed: ∫speed dt = زمن
  المصدر المستهلك (t زمن تايملاين نسبي لبداية الكليب). حدودها المعلنة:
  «op graph_curve غير موصولة بالرندر» و«speed نموذج وتكامل فقط».
- برنامج.py: op graph_curve تحفظ المنحنيات في
  house_spec["graph_curves"][clip_id][property] وتعرّضها timeline_view،
  لكن export_project_file لا يرندرها (التصدير = run_project +
  _apply_export_options كابشن/مقسّم + proof).

ما تضيفه هذه الوحدة (رندر فعلي بـffmpeg، مُتحقق منه بالقياس):
1) render_clip_graph(input, output, curves, ...) يرندر كليبًا واحدًا
   (t=0 عند بداية الكليب) بمنحنيات x/y/scale/opacity/speed:
   - scale/x/y: حشو (pad) حول المحتوى ثم zoompan بتعبيرات زمنية
     (z=k*scale(t)، وx/y مشتقة بحيث مركز المحتوى = مركز الإطار +
     (x(t),y(t)) بالبكسل). جُرّب scale eval=frame+overlay فثبّت
     overlay حجم أول فريم، وpad+crop كذلك؛ zoompan وحده أعطى حجمًا
     وموضعًا متغيرين صحيحين بالقياس، فهو المسار المعتمد.
   - opacity: sendcmd لكل فريم إلى colorchannelmixer aa (هدف الأمر
     اسم الفلتر لا اسم النسخة — بالنسخة يرجع Function not implemented
     في ffmpeg 8.1 المثبت هنا؛ مُتحقق). المحتوى فوق خلفية bg_color.
   - speed: إعادة توقيت حقيقية. F(t)=∫0..t speed = زمن المصدر،
     والفيديو setpts بمعكوس F التقريبي الخطي المتقطع ثم fps ثابت.
     الصوت مقاطع rubberband (أو atempo عند غيابه) بمتوسط سرعة كل مقطع (زمن مصدر المقطع مقصوص
     بدقة من F فحدود المقاطع متزامنة نظريًا؛ الانحراف داخل المقطع
     محسوب ومُبلَّغ max_audio_sync_deviation_ms).
   - تقريب المنحنيات خطيًا متقطعًا بعقد تكيّفية (تسامح معلن لكل
     خاصية) وتعبير if متوازن العمق؛ أقصى خطأ تقريب مقاس بالعينات
     ومُبلَّغ في التقرير، لا مدّعى صفرًا.
2) plan_graph_render(...) خطة بلا رندر: مدة الناتج المتوقعة، تكامل
   السرعة، زمن المصدر المستهلك/المطلوب، عدد العقد وأخطاء التقريب.
3) apply_graph_curves_to_final(final, project, output, ...) خطوة ما
   بعد رندر للمنسّق: تقرأ house_spec.graph_curves من dict مشروع أو
   مسار JSON، وتطبّق كل كليب له منحنيات على نافذته الزمنية في
   النهائي (قصّ نافذة -> render_clip_graph -> وصل). بلا منحنيات:
   no-op صريح بلا كتابة ملف (إلا always_write=True فينسخ).
4) CLI مستقل: render / plan / apply-final (انظر --help).

دلالة مدة speed (مهمة للدمج):
- بلا duration: مدة الناتج T تحل ∫0..T speed dt = مدة مصدر الكليب
  المتاحة (بعد آخر نقطة منحنى تُثبَّت السرعة عند قيمتها الأخيرة).
  مثال: مصدر 4ث وspeed خطي 1->3 خلال ثانيتين: التكامل حتى 2 = 4
  فالناتج 2.0ث.
- مع duration (طول الكليب على التايملاين): الناتج بهذه المدة،
  والمصدر المستهلك = ∫0..duration speed. إن تجاوز المتاح:
  on_short="error" (افتراضي، خطأ صريح) أو "freeze" (تجميد آخر فريم
  مصدر للفائض، معلن في التقرير) أو "clamp" (تقصير المدة لما يكفيه
  المصدر فعليًا).
- بلا speed: duration الافتراضية = مدة المصدر؛ أطول منها يخضع
  لنفس on_short.

نقطة الدمج المقترحة بدقة عند المنسّق (لا تعديل هنا):
  في برنامج.py بعد run_project_file داخل export_project_file وقبل
  _apply_export_options وproof (حتى يرى الكابشن وproof الناتج
  المنحني فعليًا)، أو داخل _apply_export_options كمرحلة أولى:
      gm = _load("final_graph_render",
                 os.path.join(HERE, "رندر-غراف-وسرعة.py"))
      project_dict = load_project(project_path)[0].to_dict()
      res = gm.apply_graph_curves_to_final(final, project_dict,
                                           final_graph_path)
      if res["applied"]:
          os.replace(final_graph_path, final)   # إحلال ذرّي كالقائم
      summary["graph_curves"] = res             # تقرير صريح
  تنبيه ترتيب: إن كان كابشن الكلمة مفعّلًا فهو يُركَّب على
  RAW_NAME (رندر-هرمي-بلا-كابشن.mp4) لا على final؛ عندها طبّق
  المنحنيات على RAW_NAME قبل الكابشن حتى لا تنزاح توقيتات الكلمات
  بفعل speed، أو أعد توليد توقيت الكلمات بعد إعادة التوقيت.
  والأدق مستقبلًا: render_clip_graph لكل كليب قبل التركيب داخل
  المشغّل الموحّد (عزل طبقة حقيقي) بدل نافذة النهائي أدناه.

حدود صريحة:
- apply_graph_curves_to_final يحوّل إطار النهائي المركّب كاملًا داخل
  نافذة الكليب (صحيح حين الكليب هو الصورة الرئيسية كاملة الإطار؛
  ليس عزل طبقة: كابشن/بطاقة داخل النافذة تتحرك/تتسرّع معه).
  speed فيها يغيّر مدة النهائي الكلية ويزيح ما بعد النافذة —
  مُبلَّغ duration_shift_seconds، وكسر تزامن أي مسار خارجي معلن.
- zoompan استيفاؤه ثنائي الخطية تقريبًا: zoom كبير = نعومة/ضبابية،
  وموضعه صحيح لأجزاء البكسل عبر الحشو المضاعف لكنه ليس subpixel
  مثاليًا. حشو ضخم (scale صغير جدًا + إزاحة كبيرة) يُسقَّف عند
  MAX_PAD_DIM ويُبلَّغ pad_capped (قد تُقصّ الإزاحة عند الأطراف).
- صوت speed: rubberband مقطّع (افتراضي 0.5ث تايملاين/مقطع،
  transients=mixed لتماسك طور المستدام عبر الحدود) قد يُسمع
  التحامًا خفيفًا عند حدود المقاطع؛ لا pitch shift. عابر عند
  حد مقطع تمامًا كان يتأخر ~4.94ms بلا ماضٍ لنافذة rubberband،
  فكل مقطع بعد الأول يُقص بـlookbehind ‏50ms مصدر يُحذف مقابله
  بعد التمديد (مقاس: خطأ نبضة حدّية 5.167->ضمن 1.5ms). عند غياب
  rubberband يرجع atempo بسلسلة لسرعة <0.5 لكنه يقدّم المحتوى
  ~21ms لكل مقطع (priming مقاس) فالمزامنة المطلقة غير مضمونة.
- مدخل الكليب يُمدّ/يُقصّ cover إلى قماش width×height قبل المنحنيات
  (الافتراضي أبعاد المصدر نفسها). خلفية scale<1/opacity لون ثابت
  bg_color (افتراضي أسود) لا صورة خلفية ولا blur.
- لا سماع بشري ولا فحص هاتف هنا؛ القياسات بكسل/مدة/ffprobe فقط.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "graph-render/2"
PROPS = ("x", "y", "scale", "opacity", "speed")
PROP_DEFAULTS = {"x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0,
                 "speed": 1.0}
# تسامح التقريب الخطي المتقطع لكل خاصية (وحدات الخاصية نفسها)
TOLERANCES = {"x": 0.5, "y": 0.5, "scale": 0.002, "opacity": 0.004,
              "speed": 0.004}
MAX_KNOTS = 220
MAX_PAD_DIM = 6000

_cache: dict = {}


def _graph_mod():
    """نموذج المنحنى القائم (تحقق/تقييم/تكامل) — لا إعادة اختراع."""
    if "g" not in _cache:
        path = os.path.join(HERE, "سحب-قص-وغراف.py")
        spec = importlib.util.spec_from_file_location("graph_model", path)
        if spec is None or spec.loader is None:
            raise ImportError(f"تعذر تحميل نموذج المنحنى: {path}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["graph_model"] = mod
        spec.loader.exec_module(mod)
        _cache["g"] = mod
    return _cache["g"]


def _run(cmd, what="ffmpeg"):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        tail = (p.stderr or p.stdout or "")[-1500:]
        raise RuntimeError(f"{what} فشل ({p.returncode}): {tail}")
    return p


def probe(path) -> dict:
    """ffprobe: مدة/أبعاد/fps/وجود صوت ومدة كل مسار."""
    out = _run(["ffprobe", "-v", "error", "-show_streams",
                "-show_format", "-of", "json", os.path.abspath(path)],
               "ffprobe").stdout
    data = json.loads(out)
    v = next((s for s in data.get("streams", [])
              if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", [])
              if s.get("codec_type") == "audio"), None)
    if v is None:
        raise ValueError(f"لا مسار فيديو في {path}")
    fps = 24.0
    rate = v.get("avg_frame_rate") or v.get("r_frame_rate") or "24/1"
    try:
        num, den = rate.split("/")
        fps = float(num) / float(den) if float(den) else 24.0
    except (ValueError, ZeroDivisionError):
        pass
    fmt_dur = float((data.get("format") or {}).get("duration") or 0.0)
    return {
        "path": os.path.abspath(path),
        "duration": fmt_dur,
        "width": int(v["width"]), "height": int(v["height"]),
        "fps": fps,
        "video_duration": float(v.get("duration") or fmt_dur),
        "has_audio": a is not None,
        "audio_duration": (float(a.get("duration") or 0.0)
                           if a else None),
        "video_codec": v.get("codec_name"),
        "audio_codec": a.get("codec_name") if a else None,
    }


# ------------------------------------------------------- تحقق المنحنيات
def normalize_curves(curves) -> dict:
    """{property: curve} متحقق منه بنموذج سحب-قص-وغراف (أخطاء صريحة).

    يقبل أيضًا قائمة منحنيات [{property,...}] فيحوّلها dict.
    منحنى خاصية ثابتة عند الافتراضي يُبقى كما هو (الرندر يقرر)."""
    if curves is None:
        return {}
    if isinstance(curves, list):
        curves = {c.get("property"): c for c in curves
                  if isinstance(c, dict)}
    if not isinstance(curves, dict):
        raise ValueError("curves يجب dict {property: curve} أو قائمة")
    g = _graph_mod()
    out = {}
    for prop, curve in curves.items():
        if prop not in PROPS:
            raise ValueError(f"خاصية منحنى مجهولة: {prop!r} "
                             f"(المتاح: {PROPS})")
        if curve is None:
            continue
        c = g.validate_curve(curve)
        if c["property"] != prop:
            raise ValueError(f"مفتاح {prop!r} لا يطابق property "
                             f"المنحنى {c['property']!r}")
        out[prop] = c
    return out


def _value(curves, prop, t):
    c = curves.get(prop)
    if c is None:
        return PROP_DEFAULTS[prop]
    return _graph_mod().evaluate_curve(c, t)


def _is_constant(curves, prop, duration, tol=1e-9):
    c = curves.get(prop)
    if c is None:
        return True, PROP_DEFAULTS[prop]
    vals = [_graph_mod().evaluate_curve(c, duration * i / 40.0)
            for i in range(41)]
    return (max(vals) - min(vals) <= tol), vals[0]


# ------------------------------------------- تقريب خطي متقطع + تعبيرات
def _breakpoints(curve, t0, t1):
    """نقاط المنحنى داخل المجال + قبل قفزات hold بـ2ms (منحدر قصير)."""
    pts = [t0, t1]
    if curve:
        for i, p in enumerate(curve["points"]):
            if t0 < p["t"] < t1:
                pts.append(p["t"])
                prev = curve["points"][i - 1] if i else None
                if prev and prev["interp"] == "hold" \
                        and p["t"] - 0.002 > t0:
                    pts.append(p["t"] - 0.002)
    return sorted(set(pts))


def piecewise_knots(fn, t0, t1, tol, curve=None, max_knots=MAX_KNOTS):
    """عقد [(t, fn(t))] تقرّب fn خطيًا ضمن tol (تنصيف تكيّفي).

    يرجع (knots, max_error_measured) والخطأ مقاس بعينات كثيفة
    مستقلة عن عقد التقريب."""
    if t1 <= t0:
        return [(t0, fn(t0)), (t0 + 1e-3, fn(t0))], 0.0
    knots = []

    def subdivide(a, fa, b, fb, depth):
        m = 0.5 * (a + b)
        # فحص عند الربع والنصف وثلاثة الأرباع: النصف وحده يخدع في
        # منحنيات متماثلة (ease_in_out يمر بمنتصف الوتر تمامًا)
        fm = fn(m)
        err = max(abs(fn(a + (b - a) * q)
                      - (fa + (fb - fa) * q))
                  for q in (0.25, 0.5, 0.75))
        if err <= tol or depth >= 14 or (b - a) < 1e-4:
            knots.append((a, fa))
            return
        subdivide(a, fa, m, fm, depth + 1)
        subdivide(m, fm, b, fb, depth + 1)

    bps = _breakpoints(curve, t0, t1)
    for a, b in zip(bps, bps[1:]):
        subdivide(a, fn(a), b, fn(b), 0)
    knots.append((t1, fn(t1)))
    # إزالة عقد مكررة/متقاربة جدًا مع الحفاظ على الترتيب
    clean = [knots[0]]
    for t, v in knots[1:]:
        if t - clean[-1][0] > 1e-6:
            clean.append((t, v))
    if len(clean) > max_knots:      # تخفيف بتسامح أكبر، معلن بالخطأ
        return piecewise_knots(fn, t0, t1, tol * 4, curve,
                               max_knots=max_knots)
    # قياس أقصى خطأ بعينات كثيفة
    max_err, j = 0.0, 0
    n = 800
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        while j + 1 < len(clean) - 1 and clean[j + 1][0] < t:
            j += 1
        (ta, va), (tb, vb) = clean[j], clean[j + 1]
        approx = va if tb <= ta else va + (vb - va) * (t - ta) / (tb - ta)
        max_err = max(max_err, abs(approx - fn(t)))
    return clean, max_err


def _fmt(v):
    return f"{float(v):.6f}"


def pw_expr(knots, var):
    """تعبير ffmpeg خطي متقطع بعقد (t,value) — شجرة if متوازنة.

    خارج المجال تثبيت عند الطرفين (كدلالة evaluate_curve)."""
    if len(knots) == 1:
        return _fmt(knots[0][1])

    def build(lo, hi):
        # قيمة على [knots[lo].t, knots[hi].t] بعقد lo..hi
        if hi - lo == 1:
            (ta, va), (tb, vb) = knots[lo], knots[hi]
            if abs(vb - va) < 1e-12 or tb <= ta:
                return _fmt(va)
            slope = (vb - va) / (tb - ta)
            return f"({_fmt(va)}+{_fmt(slope)}*({var}-{_fmt(ta)}))"
        mid = (lo + hi) // 2
        return (f"if(lt({var},{_fmt(knots[mid][0])}),"
                f"{build(lo, mid)},{build(mid, hi)})")

    inner = build(0, len(knots) - 1)
    t0, v0 = knots[0]
    t1, v1 = knots[-1]
    return (f"if(lt({var},{_fmt(t0)}),{_fmt(v0)},"
            f"if(gt({var},{_fmt(t1)}),{_fmt(v1)},{inner}))")


# ------------------------------------------------------------ خريطة السرعة
class SpeedMap:
    """F(t)=∫0..t speed dt وخريطة مدة الناتج/المصدر المستهلك."""

    def __init__(self, curve):
        self.curve = curve
        self.g = _graph_mod()

    def speed_at(self, t):
        return self.g.evaluate_curve(self.curve, max(0.0, t))

    def source_at(self, t):
        """زمن المصدر عند زمن تايملاين t (تكامل Simpson من النموذج)."""
        if t <= 0:
            return 0.0
        return self.g.integrate_speed(self.curve, 0.0, float(t),
                                      steps=800)

    def timeline_for_source(self, source_dur):
        """T بحيث F(T)=source_dur (تنصيف؛ F رتيبة لأن speed>0)."""
        if source_dur <= 0:
            return 0.0
        lo, hi = 0.0, max(1.0, source_dur)
        while self.source_at(hi) < source_dur:
            hi *= 2.0
            if hi > 1e7:
                raise ValueError("تعذر حل مدة الناتج من منحنى السرعة")
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if self.source_at(mid) < source_dur:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)


def plan_graph_render(curves, source_duration, duration=None,
                      on_short="error") -> dict:
    """خطة رندر بلا تنفيذ: مدة ناتج/مصدر مستهلك/تكامل/تحذيرات.

    curves: dict منحنيات (أو قائمة)؛ source_duration: مصدر متاح ث؛
    duration: طول تايملاين مطلوب أو None (يُشتق من المصدر/السرعة)."""
    curves = normalize_curves(curves)
    if on_short not in ("error", "freeze", "clamp"):
        raise ValueError(f"on_short مجهول: {on_short!r}")
    src = float(source_duration)
    if src <= 0:
        raise ValueError("source_duration يجب أن تكون موجبة")
    warnings = []
    smap = SpeedMap(curves["speed"]) if "speed" in curves else None
    freeze_seconds = 0.0
    if duration is None:
        out_dur = smap.timeline_for_source(src) if smap else src
        consumed = src
    else:
        out_dur = float(duration)
        if out_dur <= 0:
            raise ValueError("duration يجب أن تكون موجبة")
        consumed = smap.source_at(out_dur) if smap else out_dur
        if consumed > src + 1e-6:
            short = consumed - src
            if on_short == "error":
                raise ValueError(
                    f"المصدر لا يكفي: مطلوب {consumed:.3f}ث مصدر "
                    f"(تكامل السرعة حتى {out_dur:.3f}ث) والمتاح "
                    f"{src:.3f}ث؛ زد المصدر أو on_short=freeze/clamp")
            if on_short == "freeze":
                freeze_seconds = short
                warnings.append(
                    f"تجميد آخر فريم مصدر {short:.3f}ث (on_short=freeze)")
            else:  # clamp
                out_dur = (smap.timeline_for_source(src) if smap
                           else src)
                consumed = src
                warnings.append(
                    f"قُصّرت المدة إلى {out_dur:.3f}ث بقدر المصدر "
                    f"(on_short=clamp)")
    integral = smap.source_at(out_dur) if smap else None
    return {
        "version": VERSION,
        "properties": sorted(curves),
        "source_duration": round(src, 4),
        "output_duration": round(out_dur, 4),
        "source_consumed": round(consumed, 4),
        "speed_integral": (round(integral, 4)
                           if integral is not None else None),
        "freeze_seconds": round(freeze_seconds, 4),
        "on_short": on_short,
        "warnings": warnings,
        "_curves": curves, "_smap": smap,
    }


def _even(v):
    return max(2, int(round(v / 2.0)) * 2)


_RUBBERBAND_CACHE = None


def _has_rubberband():
    """rubberband متاح في ffmpeg المحلي؟ (مخبأ؛ فشل الفحص = لا)."""
    global _RUBBERBAND_CACHE
    if _RUBBERBAND_CACHE is None:
        try:
            r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                               capture_output=True, text=True,
                               timeout=30)
            _RUBBERBAND_CACHE = any(
                line.split()[1:2] == ["rubberband"]
                for line in r.stdout.splitlines()
                if len(line.split()) > 1)
        except Exception:
            _RUBBERBAND_CACHE = False
    return _RUBBERBAND_CACHE


def _atempo_chain(factor):
    """تمديد زمني حافظ للطبقة بسرعة factor.

    rubberband أولًا إن توفر: atempo يقدّم المحتوى ~21ms لكل مقطع
    (priming نافذة WSOLA بلا تعويض، مقاس 21 ديسمبر 2026 على نبضة
    معلومة) فيتراكم مع التقطيع ويدمر المزامنة المطلقة رغم صحة
    المدة؛ rubberband على نفس النبضة خطأه <0.2ms. بلا rubberband
    يبقى atempo بسلسلة عند factor<0.5 (حد الفلتر الأدنى 0.5) مع
    حد priming المعلن في الترويسة.

    transients=mixed لا الافتراضي crisp: crisp مع التقطيع 0.5ث
    يكسر تماسك طور النغمة المستدامة عند حدود المقاطع (مقاس
    21 ديسمبر 2026 على 440Hz بسرعة 0.5: RMS ثابت ~-16dB لكن
    قدرة النغمة المتماسكة تهبط -20.5 مبكرًا إلى -29.9 متأخرًا)،
    وmixed يبقيها ~-16.5 في النافذتين مع توقيت عابر حاد لا
    يختلف عن crisp عمليًا (<0.3ms وسعة مقاربة على نبضات
    معلومة) — smooth بالمقابل يلطّخ العابر ويرفع سعته."""
    f = float(factor)
    if _has_rubberband():
        return f"rubberband=tempo={f:.6f}:transients=mixed"
    parts = []
    while f < 0.5:
        parts.append("atempo=0.5")
        f /= 0.5
    parts.append(f"atempo={f:.6f}")
    return ",".join(parts)


def render_clip_graph(input_path, output_path, curves, *,
                      duration=None, width=None, height=None, fps=None,
                      bg_color="black", on_short="error",
                      audio="auto", audio_chunk_seconds=0.5,
                      crf=18, preset="medium") -> dict:
    """يرندر كليبًا واحدًا بمنحنيات Graph Editor إلى output_path.

    input_path: ملف كليب (t=0 بداية الكليب؛ قصّ source_in مسؤولية
    المستدعي). curves: {x/y/scale/opacity/speed: curve}.
    duration: طول تايملاين أو None (دلالة السرعة في الترويسة).
    width/height/fps: قماش الناتج (الافتراضي أبعاد/معدل المصدر).
    audio: auto (صوت المصدر إن وُجد وإلا صمت) | silence | none.
    يرجع تقريرًا: خطة + عقد/أخطاء تقريب + ffprobe الناتج + تزامن."""
    curves = normalize_curves(curves)
    if audio not in ("auto", "silence", "none"):
        raise ValueError(f"audio مجهول: {audio!r}")
    info = probe(input_path)
    W = _even(width or info["width"])
    H = _even(height or info["height"])
    FPS = float(fps or info["fps"] or 24.0)
    if not 1.0 <= FPS <= 120.0:
        raise ValueError(f"fps خارج النطاق: {FPS}")
    plan = plan_graph_render(curves, info["video_duration"],
                             duration=duration, on_short=on_short)
    out_dur = plan["output_duration"]
    smap = plan["_smap"]
    g = _graph_mod()

    # عقد تقريب كل خاصية على مجال الناتج [0, out_dur]
    knots, approx_err = {}, {}
    for prop in ("x", "y", "scale", "opacity"):
        if prop in curves:
            fn = (lambda p: lambda t: _value(curves, p, t))(prop)
            knots[prop], approx_err[prop] = piecewise_knots(
                fn, 0.0, out_dur, TOLERANCES[prop], curve=curves[prop])
    scale_min = min([v for _, v in knots.get("scale", [(0, 1.0)])] + [1.0])
    scale_max = max([v for _, v in knots.get("scale", [(0, 1.0)])] + [1.0])
    if scale_min <= 0:
        raise ValueError("scale المنحنى يصل إلى صفر/سالب أثناء الرندر")
    dx_max = max([abs(v) for _, v in knots.get("x", [(0, 0.0)])] + [0.0])
    dy_max = max([abs(v) for _, v in knots.get("y", [(0, 0.0)])] + [0.0])

    # حشو zoompan: pad_w=K*W وpad_h=K*H بنفس النسبة K وz=K*scale
    # (حجم المحتوى الناتج = W*z/pad_w = scale تمامًا). K يضمن
    # z>=1 وبقاء نافذة القص داخل المحشو مع أقصى إزاحة:
    # x=K*W/2-(W/2+dx)/scale>=0 عند أصغر scale وأكبر dx.
    k = max((W + 2.0 * dx_max) / (W * scale_min),
            (H + 2.0 * dy_max) / (H * scale_min),
            1.0 / scale_min)
    pad_w = _even(k * W)
    pad_h = _even(pad_w * H / W)   # نسبة واحدة للبعدين
    k = pad_w / W                  # z يطابق الحشو الفعلي بعد التقريب
    pad_capped = False
    if pad_w > MAX_PAD_DIM or pad_h > MAX_PAD_DIM:
        pad_w = min(pad_w, MAX_PAD_DIM)
        pad_h = min(pad_h, MAX_PAD_DIM)
        pad_capped = True
    need_transform = bool(knots) or smap is not None
    warnings = list(plan["warnings"])
    if pad_capped:
        warnings.append("حشو zoompan سُقّف عند "
                        f"{MAX_PAD_DIM}px؛ الإزاحة/التصغير عند "
                        "الأطراف القصوى قد تُقصّ")

    tmpdir = tempfile.mkdtemp(prefix="graph-render-")
    try:
        # --- سلسلة الفيديو
        vchain = []
        consumed = plan["source_consumed"]
        vchain.append(f"trim=0:{min(consumed, info['video_duration']):.4f}")
        if plan["freeze_seconds"] > 0:
            vchain.append(
                f"tpad=stop_mode=clone:stop_duration="
                f"{plan['freeze_seconds'] + 0.1:.4f}")
        vchain.append("setpts=PTS-STARTPTS")
        inv_knots = inv_err = None
        if smap is not None:
            # معكوس F: عقد (زمن مصدر، زمن تايملاين) من عقد تايملاين
            # تكيّفية على F نفسها، ثم setpts بتعبيرها في T المصدر.
            t_knots, _ = piecewise_knots(smap.source_at, 0.0, out_dur,
                                         0.004, curve=curves["speed"])
            inv_knots = [(smap.source_at(t), t) for t, _ in t_knots]
            # خطأ المعكوس مقاس: |G(F(t))-t| بعينات
            inv_err = 0.0
            for i in range(201):
                t = out_dur * i / 200.0
                s = smap.source_at(t)
                j = 0
                while j + 1 < len(inv_knots) - 1 \
                        and inv_knots[j + 1][0] < s:
                    j += 1
                (sa, ta), (sb, tb) = inv_knots[j], inv_knots[j + 1]
                approx = ta if sb <= sa else \
                    ta + (tb - ta) * (s - sa) / (sb - sa)
                inv_err = max(inv_err, abs(approx - t))
            vchain.append(f"setpts='({pw_expr(inv_knots, 'T')})/TB'")
        vchain.append(f"fps={FPS:.4f}")
        vchain.append(f"scale={W}:{H}:force_original_aspect_ratio="
                      f"increase,crop={W}:{H}")
        if knots.get("scale") or knots.get("x") or knots.get("y"):
            s_expr = pw_expr(knots["scale"], "time") \
                if "scale" in knots else "1"
            x_expr = pw_expr(knots["x"], "time") \
                if "x" in knots else "0"
            y_expr = pw_expr(knots["y"], "time") \
                if "y" in knots else "0"
            vchain.append(
                f"pad={pad_w}:{pad_h}:{(pad_w - W) // 2}:"
                f"{(pad_h - H) // 2}:color={bg_color}")
            vchain.append(
                f"zoompan=z='{k:.6f}*({s_expr})'"
                f":x='{pad_w / 2.0:.3f}-{W / 2.0:.3f}/({s_expr})"
                f"-({x_expr})/({s_expr})'"
                f":y='{pad_h / 2.0:.3f}-{H / 2.0:.3f}/({s_expr})"
                f"-({y_expr})/({s_expr})'"
                f":d=1:s={W}x{H}:fps={FPS:.4f}")
        # شفافية: sendcmd لكل فريم إلى colorchannelmixer aa فوق خلفية
        use_opacity = "opacity" in knots and not _is_constant(
            curves, "opacity", out_dur)[0] or (
            "opacity" in knots
            and abs(_value(curves, "opacity", 0) - 1.0) > 1e-9)
        graph_parts = []
        if use_opacity:
            cmd_path = os.path.join(tmpdir, "opacity.cmd")
            n_frames = max(1, int(math.ceil(out_dur * FPS)))
            with open(cmd_path, "w", encoding="utf-8") as f:
                for i in range(n_frames):
                    t = i / FPS
                    op = min(1.0, max(0.0, _value(curves, "opacity", t)))
                    f.write(f"{t:.4f} colorchannelmixer aa {op:.5f};\n")
            vchain.append("format=rgba")
            vchain.append(f"sendcmd=f='{cmd_path}'")
            vchain.append("colorchannelmixer=aa=1")
            graph_parts.append(
                f"color=c={bg_color}:s={W}x{H}:r={FPS:.4f}"
                f":d={out_dur:.4f}[bg]")
            graph_parts.append("[0:v]" + ",".join(vchain) + "[fg]")
            graph_parts.append(
                "[bg][fg]overlay=0:0:eval=frame:shortest=1,"
                "format=yuv420p[vout]")
        else:
            vchain.append("format=yuv420p")
            graph_parts.append("[0:v]" + ",".join(vchain) + "[vout]")

        # --- الصوت: نفس خريطة السرعة (مقاطع rubberband/atempo) أو تمرير
        want_audio = audio == "silence" or (
            audio == "auto" and info["has_audio"])
        silent_input = audio == "silence" or (
            audio == "auto" and not info["has_audio"])
        max_sync_dev_ms = 0.0
        audio_chunks = 0
        if want_audio and not silent_input:
            if smap is None:
                graph_parts.append(
                    f"[0:a]atrim=0:{out_dur:.4f},asetpts=PTS-STARTPTS,"
                    f"aresample=48000,apad,atrim=0:{out_dur:.4f}[aout]")
                audio_chunks = 1
            else:
                chunk = max(0.1, float(audio_chunk_seconds))
                bounds = []
                t = 0.0
                while t < out_dur - 1e-9:
                    bounds.append((t, min(out_dur, t + chunk)))
                    t += chunk
                audio_chunks = len(bounds)
                graph_parts.append(
                    f"[0:a]asplit={len(bounds)}"
                    + "".join(f"[ain{i}]" for i in range(len(bounds))))
                labels = []
                for i, (ta, tb) in enumerate(bounds):
                    sa, sb = smap.source_at(ta), smap.source_at(tb)
                    avg = (sb - sa) / (tb - ta)
                    # انحراف داخل المقطع: |F(t)-(sa+avg*(t-ta))|/speed
                    for j in range(11):
                        tt = ta + (tb - ta) * j / 10.0
                        dev = abs(smap.source_at(tt)
                                  - (sa + avg * (tt - ta))) \
                            / max(smap.speed_at(tt), 1e-6)
                        max_sync_dev_ms = max(max_sync_dev_ms,
                                              dev * 1000.0)
                    # lookbehind: عابر حاد عند حد مقطع تمامًا كان
                    # يتأخر ~4.94ms (نافذة rubberband بلا ماضٍ، مقاس
                    # 21 ديسمبر 2026 بنبضات على حدود 0.5ث)؛ يُقص
                    # المقطع من sa-50ms ويُحذف مقابله بعد التمديد
                    # فتبقى حدود المقاطع ومدتها كما هي
                    pad = min(0.05, sa) if i else 0.0
                    head = (f",atrim=start={pad / avg:.6f},"
                            "asetpts=PTS-STARTPTS" if pad else "")
                    graph_parts.append(
                        f"[ain{i}]atrim={sa - pad:.4f}:{sb:.4f},"
                        f"asetpts=PTS-STARTPTS,{_atempo_chain(avg)},"
                        f"aresample=48000{head}[aseg{i}]")
                    labels.append(f"[aseg{i}]")
                graph_parts.append(
                    "".join(labels)
                    + f"concat=n={len(bounds)}:v=0:a=1,apad,"
                    f"atrim=0:{out_dur:.4f}[aout]")

        os.makedirs(os.path.dirname(os.path.abspath(output_path))
                    or ".", exist_ok=True)
        cmd = ["ffmpeg", "-v", "error", "-y",
               "-i", os.path.abspath(input_path)]
        if silent_input and want_audio:
            cmd += ["-f", "lavfi", "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000"]
        cmd += ["-filter_complex", ";".join(graph_parts),
                "-map", "[vout]"]
        if want_audio:
            cmd += ["-map", "[aout]"] if not silent_input else \
                ["-map", "1:a"]
            cmd += ["-c:a", "aac", "-b:a", "160k"]
        cmd += ["-t", f"{out_dur:.4f}", "-r", f"{FPS:.4f}",
                "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                os.path.abspath(output_path)]
        _run(cmd, "ffmpeg رندر منحنيات")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    out_info = probe(output_path)
    report = {k2: v for k2, v in plan.items()
              if not k2.startswith("_")}
    report.update({
        "ok": True,
        "input": info, "output": out_info,
        "width": W, "height": H, "fps": FPS, "bg_color": bg_color,
        "transform_applied": need_transform,
        "knots": {p: len(knots[p]) for p in knots},
        "approx_max_error": {p: round(approx_err[p], 6)
                             for p in approx_err},
        "scale_range": [round(scale_min, 4), round(scale_max, 4)],
        "max_offset_px": [round(dx_max, 2), round(dy_max, 2)],
        "pad": [pad_w, pad_h], "pad_capped": pad_capped,
        "speed_inverse_knots": (len(inv_knots)
                                if inv_knots else None),
        "speed_inverse_max_error_seconds": (
            round(inv_err, 6) if inv_err is not None else None),
        "audio": {
            "mode": audio, "present": want_audio,
            "source_had_audio": info["has_audio"],
            "chunks": audio_chunks,
            "chunk_seconds": (float(audio_chunk_seconds)
                              if smap is not None else None),
            "max_sync_deviation_ms": round(max_sync_dev_ms, 2),
            "sync": ("محفوظ بنفس خريطة السرعة؛ حدود المقاطع دقيقة "
                     "والانحراف داخل المقطع هو الرقم أعلاه"
                     if smap is not None else "بلا إعادة توقيت"),
        },
        "duration_error_seconds": round(
            out_info["duration"] - out_dur, 4),
        "warnings": warnings,
    })
    return report


# ------------------------------------------- تطبيق على نهائي (للمنسّق)
def graph_curves_from_project(project) -> dict:
    """{clip_id: {property: curve}} من dict مشروع أو مسار JSON.

    يقرأ house_spec.graph_curves (موضع حفظ op graph_curve في
    برنامج.py) ويدمج clip['graph_curves'] إن وُجدت (شكل
    apply_graph_op_to_project_dict)."""
    if isinstance(project, (str, os.PathLike)):
        with open(project, encoding="utf-8") as f:
            project = json.load(f)
    if not isinstance(project, dict):
        raise ValueError("project يجب dict أو مسار JSON")
    out = {}
    house = ((project.get("house_spec") or {}).get("graph_curves")
             or {})
    for clip_id, curves in house.items():
        if curves:
            out[str(clip_id)] = normalize_curves(curves)
    for track in ((project.get("timeline") or {}).get("tracks") or []):
        for clip in track.get("clips") or []:
            if clip.get("graph_curves"):
                merged = dict(out.get(str(clip.get("id")), {}))
                merged.update(normalize_curves(clip["graph_curves"]))
                out[str(clip.get("id"))] = merged
    return out


def _clip_windows(project):
    """[(clip_id, start, length)] من dict مشروع (أسماء حقول مرنة)."""
    if isinstance(project, (str, os.PathLike)):
        with open(project, encoding="utf-8") as f:
            project = json.load(f)
    windows = {}
    for track in ((project.get("timeline") or {}).get("tracks") or []):
        for clip in track.get("clips") or []:
            start = clip.get("timeline_start", clip.get("start"))
            length = clip.get("length", clip.get("duration"))
            if length is None and clip.get("end") is not None \
                    and start is not None:
                length = float(clip["end"]) - float(start)
            if start is not None and length is not None:
                windows[str(clip.get("id"))] = (float(start),
                                                float(length))
    return windows


def _extract_window(src, dst, start, dur, info):
    """قصّ نافذة [start, start+dur) إعادة ترميز (دقة فريم)."""
    parts = [f"[0:v]trim={start:.4f}:{start + dur:.4f},"
             f"setpts=PTS-STARTPTS,fps={info['fps']:.4f},"
             f"format=yuv420p[v]"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", os.path.abspath(src)]
    if info["has_audio"]:
        parts.append(f"[0:a]atrim={start:.4f}:{start + dur:.4f},"
                     f"asetpts=PTS-STARTPTS,aresample=48000,"
                     f"apad,atrim=0:{dur:.4f}[a]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]"]
    if info["has_audio"]:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-t", f"{dur:.4f}", "-c:v", "libx264", "-preset", "medium",
            "-crf", "18", "-pix_fmt", "yuv420p", os.path.abspath(dst)]
    _run(cmd, "ffmpeg قص نافذة")


def _splice(segments, dst, info):
    """وصل مقاطع [(path, dur)] بفلتر concat (إعادة ترميز واحدة)."""
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for path, _ in segments:
        cmd += ["-i", os.path.abspath(path)]
    parts, labels = [], []
    for i, (_, dur) in enumerate(segments):
        parts.append(f"[{i}:v]trim=0:{dur:.4f},setpts=PTS-STARTPTS,"
                     f"fps={info['fps']:.4f},scale={info['width']}:"
                     f"{info['height']},format=yuv420p[v{i}]")
        if info["has_audio"]:
            parts.append(f"[{i}:a]atrim=0:{dur:.4f},"
                         f"asetpts=PTS-STARTPTS,aresample=48000,"
                         f"apad,atrim=0:{dur:.4f}[a{i}]")
            labels.append(f"[v{i}][a{i}]")
        else:
            labels.append(f"[v{i}]")
    parts.append("".join(labels)
                 + f"concat=n={len(segments)}:v=1:"
                 f"a={1 if info['has_audio'] else 0}"
                 + ("[v][a]" if info["has_audio"] else "[v]"))
    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]"]
    if info["has_audio"]:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            os.path.abspath(dst)]
    _run(cmd, "ffmpeg وصل مقاطع")


def apply_graph_curves_to_final(final_path, project, output_path, *,
                                bg_color="black", on_short="freeze",
                                always_write=False, crf=18,
                                preset="medium") -> dict:
    """خطوة ما بعد رندر: منحنيات كل كليب على نافذته في النهائي.

    project: dict مشروع موحّد أو مسار JSON (house_spec.graph_curves).
    كل نافذة تُرندر بـrender_clip_graph بمدة = طول الكليب على
    التايملاين (duration=length)؛ speed إذن يستهلك مصدرًا بقدر
    تكامله من داخل النافذة نفسها، وإن تجاوزها فالافتراضي freeze
    معلن (النافذة لا تملك مصدرًا خارجها). مدة النهائي لا تتغير
    بهذا الوضع — إزاحة صفر معلنة؛ تغيير المدة الحقيقي يكون بدمج
    render_clip_graph قبل التركيب (انظر الترويسة).
    بلا منحنيات: applied=False ولا يُكتب output (إلا always_write)."""
    curves_by_clip = graph_curves_from_project(project)
    info = probe(final_path)
    if not curves_by_clip:
        if always_write:
            shutil.copyfile(final_path, output_path)
        return {"ok": True, "applied": False, "clips": [],
                "reason": "لا منحنيات Graph Editor في المشروع",
                "input": info,
                "output": (probe(output_path) if always_write
                           else None),
                "duration_shift_seconds": 0.0}
    windows = _clip_windows(project)
    missing = [cid for cid in curves_by_clip if cid not in windows]
    if missing:
        raise ValueError(f"كليبات بمنحنيات بلا نافذة زمنية في "
                         f"المشروع: {missing}")
    jobs = sorted(
        ((windows[cid][0], windows[cid][1], cid, curves)
         for cid, curves in curves_by_clip.items()),
        key=lambda j: j[0])
    for (s1, l1, c1, _), (s2, l2, c2, _) in zip(jobs, jobs[1:]):
        if s2 < s1 + l1 - 1e-6:
            raise ValueError(
                f"نوافذ منحنيات متداخلة ({c1} و{c2}) — رندر ما بعد "
                f"النهائي لا يعزل طبقات؛ ادمج render_clip_graph "
                f"قبل التركيب لهذه الحالة")
    tmpdir = tempfile.mkdtemp(prefix="graph-final-")
    try:
        segments, reports, cursor = [], [], 0.0
        for idx, (start, length, clip_id, curves) in enumerate(jobs):
            if start > cursor + 1e-6:
                seg = os.path.join(tmpdir, f"before{idx}.mp4")
                _extract_window(final_path, seg, cursor,
                                start - cursor, info)
                segments.append((seg, start - cursor))
            win = os.path.join(tmpdir, f"win{idx}.mp4")
            _extract_window(final_path, win, start, length, info)
            rendered = os.path.join(tmpdir, f"rendered{idx}.mp4")
            rep = render_clip_graph(
                win, rendered, curves, duration=length,
                width=info["width"], height=info["height"],
                fps=info["fps"], bg_color=bg_color,
                on_short=on_short, crf=crf, preset=preset)
            rep = {k2: v for k2, v in rep.items()
                   if k2 not in ("input",)}
            rep["clip_id"] = clip_id
            rep["window"] = [round(start, 4), round(length, 4)]
            reports.append(rep)
            segments.append((rendered, length))
            cursor = start + length
        if cursor < info["duration"] - 1e-6:
            seg = os.path.join(tmpdir, "after.mp4")
            _extract_window(final_path, seg, cursor,
                            info["duration"] - cursor, info)
            segments.append((seg, info["duration"] - cursor))
        os.makedirs(os.path.dirname(os.path.abspath(output_path))
                    or ".", exist_ok=True)
        _splice(segments, output_path, info)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    out_info = probe(output_path)
    return {
        "ok": True, "applied": True,
        "clips": reports,
        "input": info, "output": out_info,
        "duration_shift_seconds": round(
            out_info["duration"] - info["duration"], 4),
        "sync_note": ("مدة النهائي ثابتة (نوافذ بطول الكليب) فلا "
                      "إزاحة لما بعد النوافذ؛ speed داخل النافذة "
                      "يعيد توقيت محتواها فقط وقد يجمّد آخر فريم "
                      "إن تجاوز تكامله طول النافذة (معلن لكل كليب)"),
        "layer_note": ("التحويل على إطار النهائي المركّب داخل "
                       "النافذة، لا عزل طبقة"),
    }


# ------------------------------------------------------------------ CLI
def _load_curves_arg(text):
    """--curves: مسار JSON أو نص JSON {property: curve}."""
    if text and os.path.isfile(text):
        with open(text, encoding="utf-8") as f:
            return json.load(f)
    return json.loads(text)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="رندر منحنيات Graph Editor (x/y/scale/opacity/"
                    "speed) فعليًا بـffmpeg — بلا نشر")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("render", help="رندر كليب واحد بمنحنيات")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--curves", required=True,
                   help="مسار JSON أو نص {property: curve}")
    p.add_argument("--duration", type=float, default=None)
    p.add_argument("--width", type=int, default=None)
    p.add_argument("--height", type=int, default=None)
    p.add_argument("--fps", type=float, default=None)
    p.add_argument("--bg", default="black")
    p.add_argument("--on-short", default="error",
                   choices=("error", "freeze", "clamp"))
    p.add_argument("--audio", default="auto",
                   choices=("auto", "silence", "none"))
    p.add_argument("--crf", type=int, default=18)
    p.add_argument("--preset", default="medium")

    p = sub.add_parser("plan", help="خطة مدة/تكامل بلا رندر")
    p.add_argument("--curves", required=True)
    p.add_argument("--source-duration", type=float, required=True)
    p.add_argument("--duration", type=float, default=None)
    p.add_argument("--on-short", default="error",
                   choices=("error", "freeze", "clamp"))

    p = sub.add_parser("apply-final",
                       help="تطبيق منحنيات مشروع على نهائي مرندر")
    p.add_argument("final")
    p.add_argument("project", help="مسار JSON مشروع موحّد")
    p.add_argument("output")
    p.add_argument("--bg", default="black")
    p.add_argument("--on-short", default="freeze",
                   choices=("error", "freeze", "clamp"))
    p.add_argument("--always-write", action="store_true")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "render":
            report = render_clip_graph(
                args.input, args.output, _load_curves_arg(args.curves),
                duration=args.duration, width=args.width,
                height=args.height, fps=args.fps, bg_color=args.bg,
                on_short=args.on_short, audio=args.audio,
                crf=args.crf, preset=args.preset)
        elif args.cmd == "plan":
            report = plan_graph_render(
                _load_curves_arg(args.curves), args.source_duration,
                duration=args.duration, on_short=args.on_short)
            report = {k2: v for k2, v in report.items()
                      if not k2.startswith("_")}
        else:
            report = apply_graph_curves_to_final(
                args.final, args.project, args.output,
                bg_color=args.bg, on_short=args.on_short,
                always_write=args.always_write)
    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(json.dumps({"ok": False, "error": str(e)},
                         ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2,
                     default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
