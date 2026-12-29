#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سحب قص بالمؤشر + Graph Editor للكي فريمات — وحدة جديدة مستقلة
================================================================
محلية مجانية، بعيدًا عن متصفح المستخدم، بلا ثري دي/نشر/مدفوع.
لا تعدّل برنامج.py ولا أي ملف قائم؛ الدمج عند المنسّق بسطر واحد
(انظر آخر هذا الترويسة).

السياق المفحوص فعليًا قبل الكتابة:
- سلسلة إصلاح الواجهة: patch_html (مميزات-تحرير) ثم patch_ui_html
  (تحسين-موشن-وكاش) ثم patch_html (تحرير-دقيق-وحفظ). بعدها يوجد
  attachDragX بسحب نقل/قص أساسي (لقط 0.05ث، Escape/pointercancel،
  قيود MIN_CLIP=0.1 وsource_in)، لكن بلا سناب لحواف الكليبات
  المجاورة/المؤشر، وبلا معاينة رقمية حية، ومقابضه 9px فقط.
- op القص القائمة في الخادم: {op:'trim', clip_id, edge:'start'|'end',
  delta} بالثواني؛ قص البداية يحرّك timeline_start وsource_in معًا،
  والحد الأدنى MIN_CLIP=0.1، ولا قبل الصفر ولا قبل بداية المصدر.
- كي فريمات الموشن القائمة (تحسين-موشن-وكاش): [{t,x,y,scale,opacity,
  ease}] بـeasing مسمّاة فقط، بلا مقابض bezier وبلا محرر منحنى.
- عرض التايملاين يعطي لكل كليب: id/track_id/start/end/duration/
  source_in/source_out. عناصر .clip في DOM بلا dataset للمعرّف.

ما تضيفه هذه الوحدة:
1) patch_pointer_trim_html(html) -> (html, report) بنفس عقد الباتشات
   القائمة، idempotent، يُطبَّق آخر السلسلة:
   - يضيف el.dataset.clipId/trackId عند رسم الكليب (مرساة نصية واحدة؛
     إن غابت يُبلَّغ في التقرير ويعمل احتياط مطابقة هندسية).
   - مقابض قص أوسع (14px) + طبقة سحب قص فقط: مستمع pointerdown
     بمرحلة capture على .handle حصرًا فيوقف انتشار الحدث قبل معالج
     الكليب القائم؛ سحب النقل وبين المسارات لا يُلمس إطلاقًا.
   - pointerdown/move/up/cancel + Escape إلغاء يعيد الشكل ولا يرسل.
   - سناب (8px) لحواف كل الكليبات الأخرى و0 ونهاية التايملاين وموضع
     المؤشر، مع خط سناب مرئي؛ Alt يعطّل السناب ويصغّر اللقط إلى
     0.01ث، واللقط الافتراضي 0.05ث كما القائم.
   - قيود مطابقة للخادم: MIN_CLIP وsource_in والصفر، وقص النهاية لا
     يتجاوز مدة التايملاين الحالية (حدّ معلن أدناه).
   - معاينة حية: شكل الكليب + تولتيب (بداية–نهاية، المدة، delta،
     وهدف السناب إن وُجد) أثناء السحب، وop trim القائمة تُرسَل عند
     الإفلات فقط وإن تغيّر delta فعلًا.
2) Graph Editor كي فريمات (نموذج بايثون + لوحة SVG في نفس الباتش):
   - منحنى خاصية واحدة: {property, points:[{t, value, in, out,
     interp}]} حيث in/out مقبضا bezier [dt, dv] نسبةً للنقطة
     (dt للمقبض الداخل ≤0 وللخارج ≥0 ومقيّدان بامتداد المقطع حتى
     يبقى زمن المنحنى رتيبًا وقابلًا للحل)، وinterp في
     {bezier, linear, hold} يحكم المقطع الذي يبدأ عند النقطة.
   - خصائص: x/y (موضع px)، scale (حجم)، opacity (شفافية 0..1)،
     speed (عامل سرعة >0؛ تكامله يعطي زمن المصدر = إعادة توقيت).
   - تقييم easing بيزير بحل x(u)=t (نيوتن + تنصيف احتياطي)، سرعة
     تحليلية dv/dt، عينات series، حفظ/تحميل JSON (نص وملف).
   - ربط بالموشن القائم: to_motion_keyframes يحوّل منحنيات الخصائص
     إلى [{t,x,y,scale,opacity,ease:'linear'}] بعينات كثيفة (fps)
     تقرّب شكل بيزير، وcurve_from_motion_keyframes يعكس التحويل
     بمقابض تقارب easing المسمّاة.
   - لوحة SVG داخل الواجهة: اختيار خاصية، سحب نقطة ومقبضيها
     بالمؤشر (Escape إلغاء)، نقر مزدوج لإضافة نقطة، حذف/تبديل
     interp، تنزيل/رفع JSON، وزر إرسال op جديدة موثقة:
         {op:'graph_curve', clip_id, property, curve}
     تطبيقها على dict مشروع: apply_graph_op_to_project_dict أدناه
     (يخزّن تحت clip['graph_curves'][property] بعد تحقق كامل).
     الخادم الحالي لا يعرف هذه op بعد؛ زر الإرسال سيُظهر خطأ الخادم
     الصريح حتى يدمج المنسّق الخطّاف (حدّ معلن، لا نجاح وهمي).
   - محور الزمن في اللوحة RTL كالتايملاين (البداية يمينًا)، والزمن
     نسبي لبداية الكليب المحدد.

سطر الدمج الواحد عند المنسّق (بعد patch تحرير-دقيق-وحفظ مباشرة):
    HTML = _load("final_trim_graph", os.path.join(HERE, "سحب-قص-وغراف.py")).patch_pointer_trim_html(HTML)[0]
وخطّاف op الاختياري في UiState._apply قبل _find:
    if op == "graph_curve": ... apply_graph_op_to_project_dict على
    dict المشروع ثم إعادة بنائه — يحتاج تحقق المنسّق أن مخطط
    UnifiedProject يحفظ graph_curves ولا يسقطها عند الحفظ/التحميل،
    وأن timeline_view يعرّضها للواجهة (اللوحة تقرأ clip.graph_curves
    إن وُجدت). لم يُتحقق من ذلك هنا لأن تعديل القائم خارج المهمة.

حدود صريحة:
- قص النهاية بالمؤشر لا يمدّ الكليب بعد مدة التايملاين الحالية
  (الخادم يسمح، لكن المسار overflow:hidden فلا معاينة صادقة)؛
  التمديد أبعد من ذلك يبقى عبر API/لوحة.
- op graph_curve غير موصولة بالخادم ولا بالرندر بعد (توثيق + نموذج
  + تطبيق على dict + تحويل لموشن قائم فقط)؛ لا ادعاء تأثير بصري.
- منحنى speed نموذج وتكامل فقط؛ لا إعادة توقيت رندر بعد.
- اختبارات DOM هنا محاكاة منطق + node على JS المستخرج، لا متصفح
  حقيقي ولا فحص هاتف/لمس فعلي.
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

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_sibling(name, filename):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# Q2/Q4: ألوان/مقاسات CSS الغراف من design-tokens.json، وافتراضيات
# interp/easing ومقابضها من motion-config.json — مطابقة للقائم حرفيًا.
_design = _load_sibling("design_tokens_q2", "توكنات-تصميم-Q2.py")
TOKENS = _design.load_design_tokens()
_motion_cfg_mod = _load_sibling("motion_config_q4", "إعدادات-موشن-Q4.py")
MOTION_CONFIG = _motion_cfg_mod.load_motion_config()
_GRAPH_EL = MOTION_CONFIG["elements"]["graph_curve"]

VERSION = "trim-graph/1"
MIN_CLIP = 0.1
PROPS = ("x", "y", "scale", "opacity", "speed")
PROP_DEFAULTS = {"x": 0.0, "y": 0.0, "scale": 1.0, "opacity": 1.0,
                 "speed": 1.0}
# نطاقات عرض/تحرير اللوحة (ليست قيود نموذج إلا ما في validate_curve)
PROP_RANGES = {"x": (-200.0, 200.0), "y": (-200.0, 200.0),
               "scale": (0.2, 3.0), "opacity": (0.0, 1.0),
               "speed": (0.1, 4.0)}
INTERPS = ("bezier", "linear", "hold")
GRAPH_OP = "graph_curve"


# ============================================================ 1) منطق القص
def trim_delta(edge, start, end, raw_dt, source_in=0.0, timeline_dur=None,
               snap_targets=(), snap_threshold=0.12, grid=0.05,
               min_clip=MIN_CLIP) -> dict:
    """حساب قص نقي يطابق نسخة JS حرفيًا (computeTrimDelta).

    raw_dt: إزاحة الحافة المطلوبة بالثواني قبل السناب/القيود.
    يرجع {delta, new_start, new_end, new_duration, snapped_to}.
    القيود مطابقة للخادم: لا قبل الصفر ولا قبل source_in ولا أقصر
    من min_clip؛ وقص النهاية لا يتجاوز timeline_dur إن أُعطي.
    """
    if edge not in ("start", "end"):
        raise ValueError(f"edge يجب أن يكون start أو end: {edge!r}")
    start, end, raw_dt = float(start), float(end), float(raw_dt)
    duration = end - start
    if duration <= 0:
        raise ValueError("مدة كليب غير موجبة")
    edge_time = start if edge == "start" else end
    target = edge_time + raw_dt
    snapped_to = None
    best = None
    for t in snap_targets or ():
        d = abs(float(t) - target)
        if d <= snap_threshold and (best is None or d < best[0]):
            best = (d, float(t))
    if best is not None:
        target, snapped_to = best[1], round(best[1], 3)
    elif grid:
        target = round(target / grid) * grid
    if edge == "start":
        lo = max(-start, -float(source_in or 0.0))
        hi = duration - min_clip
    else:
        lo = min_clip - duration
        hi = (float(timeline_dur) - end) if timeline_dur is not None \
            else math.inf
    delta = round(min(hi, max(lo, target - edge_time)), 3)
    new_start = round(start + delta, 3) if edge == "start" else start
    new_end = round(end + delta, 3) if edge == "end" else end
    return {"delta": delta, "new_start": new_start, "new_end": new_end,
            "new_duration": round(new_end - new_start, 3),
            "snapped_to": snapped_to}


# ============================================================ 2) نموذج المنحنى
def _num(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(float(v)):
        raise ValueError(f"{what} يجب أن يكون رقمًا منتهيًا: {v!r}")
    return float(v)


def validate_curve(curve) -> dict:
    """يتحقق ويطبّع منحنى خاصية واحدة؛ أخطاء صريحة لا صامتة.

    يقبل {property, points:[{t,value,in?,out?,interp?}]} ويرجع نسخة
    مرتبة زمنيًا بمقابض مقيّدة داخل مقاطعها (رتابة الزمن مضمونة).
    مقابض غائبة تبقى None وتُستكمل تلقائيًا عند التقييم (ميل
    الجيران Catmull-Rom) لا عند الحفظ، فلا يتغيّر JSON المستخدم.
    """
    if not isinstance(curve, dict):
        raise ValueError("المنحنى يجب أن يكون كائن JSON")
    prop = curve.get("property")
    if prop not in PROPS:
        raise ValueError(f"property مجهولة: {prop!r} (المتاح: {PROPS})")
    raw = curve.get("points")
    if not isinstance(raw, list) or len(raw) < 2:
        raise ValueError("المنحنى يحتاج نقطتين على الأقل")
    points = []
    for i, p in enumerate(raw):
        if not isinstance(p, dict) or "t" not in p or "value" not in p:
            raise ValueError(f"نقطة {i} بلا t/value")
        interp = p.get("interp", _GRAPH_EL["interp"])
        if interp not in INTERPS:
            raise ValueError(f"interp مجهول عند نقطة {i}: {interp!r}")
        row = {"t": _num(p["t"], f"t نقطة {i}"),
               "value": _num(p["value"], f"value نقطة {i}"),
               "interp": interp, "in": None, "out": None}
        if "linear_justification" in p:
            row["linear_justification"] = \
                _motion_cfg_mod.require_linear_justification(
                    p["linear_justification"],
                    MOTION_CONFIG["policy"]["min_justification_chars"],
                    f"نقطة {i} linear")
        if row["t"] < 0:
            raise ValueError(f"t سالب عند نقطة {i}")
        for side in ("in", "out"):
            h = p.get(side)
            if h is not None:
                if not isinstance(h, (list, tuple)) or len(h) != 2:
                    raise ValueError(f"مقبض {side} نقطة {i} يجب [dt, dv]")
                row[side] = [_num(h[0], f"{side}.dt نقطة {i}"),
                             _num(h[1], f"{side}.dv نقطة {i}")]
        if prop == "opacity" and not 0.0 <= row["value"] <= 1.0:
            raise ValueError(f"opacity خارج 0..1 عند نقطة {i}")
        if prop in ("scale", "speed") and row["value"] <= 0:
            raise ValueError(f"{prop} يجب أن يكون موجبًا عند نقطة {i}")
        points.append(row)
    points.sort(key=lambda r: r["t"])
    for a, b in zip(points, points[1:]):
        if b["t"] - a["t"] < 1e-6:
            raise ValueError(f"نقطتان عند نفس الزمن تقريبًا: {a['t']}")
    for i, row in enumerate(points):      # تقييد المقابض داخل المقطع
        if row["out"] is not None:
            span = (points[i + 1]["t"] - row["t"]) if i + 1 < len(points) \
                else 0.0
            row["out"][0] = min(max(row["out"][0], 0.0), span)
        if row["in"] is not None:
            span = (row["t"] - points[i - 1]["t"]) if i > 0 else 0.0
            row["in"][0] = max(min(row["in"][0], 0.0), -span)
    return {"property": prop, "points": points}


def _handles(points, i):
    """مقابضا مقطع i الفعّالان (P1, P2) مع استكمال تلقائي عند الغياب."""
    a, b = points[i], points[i + 1]
    span = b["t"] - a["t"]

    def slope(j):
        prev_p = points[j - 1] if j > 0 else points[j]
        next_p = points[j + 1] if j + 1 < len(points) else points[j]
        dt = next_p["t"] - prev_p["t"]
        return (next_p["value"] - prev_p["value"]) / dt if dt > 0 else 0.0

    out_h = a["out"] or [span / 3.0, slope(i) * span / 3.0]
    in_h = b["in"] or [-span / 3.0, -slope(i + 1) * span / 3.0]
    return ((a["t"] + out_h[0], a["value"] + out_h[1]),
            (b["t"] + in_h[0], b["value"] + in_h[1]))


def _bezier(p0, p1, p2, p3, u):
    v = 1.0 - u
    return (v ** 3 * p0 + 3 * v * v * u * p1
            + 3 * v * u * u * p2 + u ** 3 * p3)


def _bezier_d(p0, p1, p2, p3, u):
    v = 1.0 - u
    return (3 * v * v * (p1 - p0) + 6 * v * u * (p2 - p1)
            + 3 * u * u * (p3 - p2))


def _solve_u(xs, t):
    """يحل x(u)=t على [0,1]: نيوتن محروس بتنصيف (x رتيبة بالمقابض
    المقيّدة، فالحل وحيد)."""
    lo, hi, u = 0.0, 1.0, min(1.0, max(0.0, (t - xs[0])
                                      / max(xs[3] - xs[0], 1e-12)))
    for _ in range(50):
        x = _bezier(*xs, u) - t
        if abs(x) < 1e-10:
            break
        if x > 0:
            hi = u
        else:
            lo = u
        d = _bezier_d(*xs, u)
        cand = u - x / d if d > 1e-12 else (lo + hi) / 2.0
        u = cand if lo < cand < hi else (lo + hi) / 2.0
    return u


def _segment(points, t):
    if t <= points[0]["t"]:
        return None, 0
    if t >= points[-1]["t"]:
        return None, len(points) - 1
    for i in range(len(points) - 1):
        if points[i]["t"] <= t < points[i + 1]["t"]:
            return i, None
    return None, len(points) - 1


def evaluate_curve(curve, t) -> float:
    """قيمة المنحنى عند زمن t (تثبيت عند الطرفين خارج النطاق)."""
    c = validate_curve(curve)
    points, t = c["points"], float(t)
    i, edge = _segment(points, t)
    if i is None:
        return points[edge]["value"]
    a, b = points[i], points[i + 1]
    if a["interp"] == "hold":
        return a["value"]
    if a["interp"] == "linear":
        u = (t - a["t"]) / (b["t"] - a["t"])
        return a["value"] + (b["value"] - a["value"]) * u
    (x1, y1), (x2, y2) = _handles(points, i)
    u = _solve_u((a["t"], x1, x2, b["t"]), t)
    return _bezier(a["value"], y1, y2, b["value"], u)


def curve_velocity(curve, t) -> float:
    """السرعة dv/dt عند t (تحليلية للبيزير؛ صفر خارج النطاق/hold)."""
    c = validate_curve(curve)
    points, t = c["points"], float(t)
    i, _ = _segment(points, t)
    if i is None:
        return 0.0
    a, b = points[i], points[i + 1]
    if a["interp"] == "hold":
        return 0.0
    if a["interp"] == "linear":
        return (b["value"] - a["value"]) / (b["t"] - a["t"])
    (x1, y1), (x2, y2) = _handles(points, i)
    u = _solve_u((a["t"], x1, x2, b["t"]), t)
    dx = _bezier_d(a["t"], x1, x2, b["t"], u)
    if dx <= 1e-12:
        return 0.0
    return _bezier_d(a["value"], y1, y2, b["value"], u) / dx


def sample_series(curve, fps=MOTION_CONFIG["elements"]["graph_series"]["fps"],
                  duration=None) -> dict:
    """عينات {t, value, velocity} جاهزة JSON للواجهة/الفحص."""
    c = validate_curve(curve)
    dur = float(duration if duration is not None else c["points"][-1]["t"])
    n = max(2, int(round(dur * fps)) + 1)
    ts = [dur * i / (n - 1) for i in range(n)]
    return {"property": c["property"], "fps": fps, "duration": dur,
            "t": [round(t, 4) for t in ts],
            "value": [round(evaluate_curve(c, t), 5) for t in ts],
            "velocity": [round(curve_velocity(c, t), 5) for t in ts]}


def make_curve(prop, points) -> dict:
    return validate_curve({"property": prop, "points": points})


# مقابض تقارب cubic-bezier الشائعة (كسور من امتداد المقطع، dv=0)
# المقابض من motion-config.json (ease_handles) — نفس قيم cubic-bezier
# القائمة: ease_in_out(.42,0,.58,1) وease_out(0,0,.58,1) وease_in(.42,0,1,1)
_EASE_HANDLES = dict(MOTION_CONFIG["ease_handles"])


def ease_curve(prop, t0, t1, v0, v1, kind=_GRAPH_EL["easing"],
               justification=None) -> dict:
    """منحنى نقطتين بـeasing مسمّاة (جسر لستايل الموشن القائم)."""
    if kind not in _EASE_HANDLES:
        raise ValueError(f"easing مجهول: {kind!r} "
                         f"(المتاح: {sorted(_EASE_HANDLES)})")
    if justification is not None:
        _motion_cfg_mod.require_linear_justification(
            justification,
            MOTION_CONFIG["policy"]["min_justification_chars"],
            "ease_curve linear")
    span = float(t1) - float(t0)
    if span <= 0:
        raise ValueError("t1 يجب أن يكون بعد t0")
    if kind in ("linear", "hold"):
        points = [{"t": t0, "value": v0, "interp": kind},
                  {"t": t1, "value": v1}]
    else:
        out_f, in_f = _EASE_HANDLES[kind]
        points = [{"t": t0, "value": v0, "interp": "bezier",
                   "out": [out_f * span, 0.0]},
                  {"t": t1, "value": v1, "in": [in_f * span, 0.0]}]
    return make_curve(prop, points)


def integrate_speed(curve, t0=None, t1=None, steps=400) -> float:
    """∫ speed dt (Simpson): زمن المصدر المستهلك بين زمنين تايملاين."""
    c = validate_curve(curve)
    if c["property"] != "speed":
        raise ValueError("التكامل لمنحنى speed فقط")
    a = c["points"][0]["t"] if t0 is None else float(t0)
    b = c["points"][-1]["t"] if t1 is None else float(t1)
    if b <= a:
        return 0.0
    n = max(2, steps if steps % 2 == 0 else steps + 1)
    h = (b - a) / n
    total = evaluate_curve(c, a) + evaluate_curve(c, b)
    for i in range(1, n):
        total += (4 if i % 2 else 2) * evaluate_curve(c, a + i * h)
    return total * h / 3.0


def source_time_at(curve, timeline_t) -> float:
    """زمن المصدر عند زمن تايملاين نسبي تحت منحنى سرعة."""
    c = validate_curve(curve)
    return integrate_speed(c, c["points"][0]["t"], float(timeline_t))


# ------------------------------------------- حفظ/تحميل وربط بالموشن القائم
def curve_to_json(curve) -> str:
    return json.dumps(validate_curve(curve), ensure_ascii=False, indent=2)


def curve_from_json(text) -> dict:
    try:
        data = json.loads(text)
    except (TypeError, ValueError) as e:
        raise ValueError(f"JSON منحنى غير صالح: {e}") from e
    return validate_curve(data)


def save_curve(curve, path) -> str:
    """حفظ JSON ذرّي (tmp + replace)؛ يرجع المسار المطلق."""
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(curve_to_json(curve) + "\n")
    os.replace(tmp, path)
    return path


def load_curve(path) -> dict:
    with open(path, encoding="utf-8") as f:
        return curve_from_json(f.read())


def to_motion_keyframes(curves: dict,
                        fps=MOTION_CONFIG["elements"]
                        ["motion_keyframes_export"]["fps"],
                        duration=None) -> list:
    """منحنيات خصائص -> كي فريمات تحسين-موشن-وكاش [{t,x,y,scale,
    opacity,ease}] بعينات كثيفة وease خطي (الشكل البيزيري يُقرَّب
    بالعينات؛ speed لا مقابل له هناك فيُتجاهل معلنًا في الترويسة).
    خصائص غائبة تأخذ افتراضيات الموشن القائم."""
    norm = {p: validate_curve(c) for p, c in (curves or {}).items()
            if p in ("x", "y", "scale", "opacity")}
    if not norm:
        raise ValueError("لا منحنيات موشن (x/y/scale/opacity)")
    dur = float(duration) if duration is not None else max(
        c["points"][-1]["t"] for c in norm.values())
    n = max(2, int(round(dur * fps)) + 1)
    rows = []
    for i in range(n):
        t = dur * i / (n - 1)
        row = {"t": round(t, 4), "ease": "linear"}
        for p in ("x", "y", "scale", "opacity"):
            v = evaluate_curve(norm[p], t) if p in norm \
                else PROP_DEFAULTS[p]
            if p == "scale" and v <= 0:
                raise ValueError("scale غير موجب في العينات")
            if p == "opacity" and not 0.0 <= v <= 1.0:
                raise ValueError("opacity خارج 0..1 في العينات "
                                 "(مقابض تتجاوز النطاق؟)")
            row[p] = round(v, 5)
        rows.append(row)
    return rows


def curve_from_motion_keyframes(kfs, prop) -> dict:
    """كي فريمات موشن قائمة -> منحنى خاصية (مقابض تقارب easing كل
    مقطع؛ ease المجهولة خطأ صريح)."""
    if prop not in ("x", "y", "scale", "opacity"):
        raise ValueError(f"خاصية موشن غير مدعومة: {prop!r}")
    if not kfs:
        raise ValueError("كي فريمات فارغة")
    rows = sorted(kfs, key=lambda k: float(k["t"]))
    points = []
    for i, k in enumerate(rows):
        ease = k.get("ease", "ease_in_out")
        if ease not in _EASE_HANDLES:
            raise ValueError(f"easing مجهول: {ease!r}")
        point = {"t": float(k["t"]),
                 "value": float(k.get(prop, PROP_DEFAULTS[prop])),
                 "interp": ease if ease in ("linear", "hold") else "bezier"}
        if point["interp"] == "bezier":
            if i + 1 < len(rows):
                span = float(rows[i + 1]["t"]) - point["t"]
                point["out"] = [_EASE_HANDLES[ease][0] * span, 0.0]
            if i > 0:
                prev_ease = rows[i - 1].get("ease", "ease_in_out")
                if prev_ease in _EASE_HANDLES \
                        and _EASE_HANDLES[prev_ease] is not None:
                    span = point["t"] - float(rows[i - 1]["t"])
                    point["in"] = [_EASE_HANDLES[prev_ease][1] * span, 0.0]
        points.append(point)
    return make_curve(prop, points)


def graph_op_body(clip_id, curve) -> dict:
    """جسم op الجديدة الموثقة للإرسال إلى /api/edit بعد دمج الخطّاف."""
    c = validate_curve(curve)
    return {"op": GRAPH_OP, "clip_id": str(clip_id),
            "property": c["property"], "curve": c}


def apply_graph_op_to_project_dict(project: dict, body: dict) -> dict:
    """يطبّق op graph_curve على dict مشروع موحّد (في مكانه).

    يبحث عن الكليب في timeline.tracks[].clips[] ويخزّن المنحنى
    المتحقق منه تحت clip['graph_curves'][property]. يرجع تفاصيل.
    curve=None يحذف منحنى الخاصية. أخطاء صريحة عند غياب الكليب.
    """
    if not isinstance(body, dict) or body.get("op") != GRAPH_OP:
        raise ValueError(f"op يجب أن تكون {GRAPH_OP!r}")
    clip_id = str(body.get("clip_id") or "")
    prop = body.get("property")
    if prop not in PROPS:
        raise ValueError(f"property مجهولة: {prop!r}")
    tracks = ((project or {}).get("timeline") or {}).get("tracks") or []
    clip = next((c for tr in tracks for c in tr.get("clips", [])
                 if str(c.get("id")) == clip_id), None)
    if clip is None:
        raise ValueError(f"كليب غير موجود: {clip_id!r}")
    curves = clip.setdefault("graph_curves", {})
    if body.get("curve") is None:
        curves.pop(prop, None)
        return {"clip_id": clip_id, "property": prop, "deleted": True,
                "graph_curves": sorted(curves)}
    curve = validate_curve(body["curve"])
    if curve["property"] != prop:
        raise ValueError("property الجسم لا تطابق property المنحنى")
    curves[prop] = curve
    return {"clip_id": clip_id, "property": prop,
            "points": len(curve["points"]),
            "graph_curves": sorted(curves)}


# ============================================================ 3) باتش الواجهة
_DATASET_ANCHOR = "el.className='clip '+(tr.kind==='caption'?'caption':c.kind);"
_DATASET_PATCH = (_DATASET_ANCHOR
                  + "el.dataset.clipId=c.id;el.dataset.trackId=tr.id;")

_UI_SNIPPET = r"""
<style>
.handle{width:14px!important;background:rgba(__ACCENT_RGB__,.55)!important}
.handle:hover{background:rgba(__ACCENT_RGB__,.9)!important}
#trimTip{position:fixed;z-index:50;pointer-events:none;display:none;
 background:__BG__;color:__ACCENT__;border:1px solid __ACCENT__;border-radius:__RADIUS__px;
 padding:__BADGE_PAD__;font-size:__BADGE_SIZE__px;direction:rtl}
#snapLine{position:absolute;top:0;bottom:0;width:2px;background:__ACCENT__;
 z-index:6;pointer-events:none;display:none}
#graphSvg{width:100%;height:200px;background:__PANEL__;border-radius:__RADIUS__px;
 touch-action:none;user-select:none}
#graphSvg .gpt{fill:__ACCENT__;stroke:__BG__;cursor:grab}
#graphSvg .gpt.sel{fill:__ACCENT2__}
#graphSvg .gh{fill:__TEXT__;stroke:__BG__;cursor:ew-resize}
#graphSvg .gline{stroke:__ACCENT2__;stroke-width:2;fill:none}
#graphSvg .ghandle{stroke:__DT_RGBA:colors.ui_text_on_panel|.5__;stroke-width:1}
#graphSvg text{fill:__MUTED__;font-size:__LABEL_SIZE__px}
</style>
<script>
/*__TRIM_GRAPH_V1__ سحب قص بسناب ومعاينة + Graph Editor كي فريمات.
   طبقة فوق القائم: القص فقط يُعترض (capture على .handle)، النقل لا يُلمس.
   يعتمد على globals الواجهة عند الاستدعاء فقط: TL, SEL, editOp, show, $. */
(function(){
'use strict';
var MIN_CLIP_JS=0.1;
var PROPS=['x','y','scale','opacity','speed'];
var PROP_DEF={x:0,y:0,scale:1,opacity:1,speed:1};
var PROP_RANGE={x:[-200,200],y:[-200,200],scale:[0.2,3],opacity:[0,1],speed:[0.1,4]};
var PROP_LABEL={x:'موضع X',y:'موضع Y',scale:'حجم scale',opacity:'شفافية',speed:'سرعة'};
function clamp(v,a,b){return Math.min(b,Math.max(a,v))}
function r3(v){return Math.round(v*1000)/1000}
/* منطق قص نقي — مرآة trim_delta في بايثون حرفيًا */
function computeTrimDelta(o){
 var duration=o.end-o.start;
 var edgeTime=o.edge==='start'?o.start:o.end;
 var target=edgeTime+o.rawDt,snappedTo=null,best=null;
 (o.snapTargets||[]).forEach(function(t){
  var d=Math.abs(t-target);
  if(d<=o.snapThreshold&&(best===null||d<best[0]))best=[d,t]});
 if(best){target=best[1];snappedTo=r3(best[1])}
 else if(o.grid)target=Math.round(target/o.grid)*o.grid;
 var lo,hi;
 if(o.edge==='start'){lo=Math.max(-o.start,-(o.sourceIn||0));hi=duration-MIN_CLIP_JS}
 else{lo=MIN_CLIP_JS-duration;
  hi=(o.timelineDur!=null)?o.timelineDur-o.end:Infinity}
 var delta=r3(clamp(target-edgeTime,lo,hi));
 var newStart=o.edge==='start'?r3(o.start+delta):o.start;
 var newEnd=o.edge==='end'?r3(o.end+delta):o.end;
 return{delta:delta,newStart:newStart,newEnd:newEnd,
  newDuration:r3(newEnd-newStart),snappedTo:snappedTo}}
/* منحنى بيزير — مرآة evaluate_curve في بايثون */
function bez(p0,p1,p2,p3,u){var v=1-u;
 return v*v*v*p0+3*v*v*u*p1+3*v*u*u*p2+u*u*u*p3}
function bezD(p0,p1,p2,p3,u){var v=1-u;
 return 3*v*v*(p1-p0)+6*v*u*(p2-p1)+3*u*u*(p3-p2)}
function solveU(xs,t){var lo=0,hi=1,
 u=clamp((t-xs[0])/Math.max(xs[3]-xs[0],1e-12),0,1);
 for(var k=0;k<50;k++){var x=bez(xs[0],xs[1],xs[2],xs[3],u)-t;
  if(Math.abs(x)<1e-10)break;
  if(x>0)hi=u;else lo=u;
  var d=bezD(xs[0],xs[1],xs[2],xs[3],u);
  var cand=d>1e-12?u-x/d:(lo+hi)/2;
  u=(cand>lo&&cand<hi)?cand:(lo+hi)/2}
 return u}
function normPoints(curve){var pts=curve.points.map(function(p){
  return{t:+p.t,value:+p.value,interp:p.interp||'bezier',
   'in':p['in']?[+p['in'][0],+p['in'][1]]:null,
   out:p.out?[+p.out[0],+p.out[1]]:null}});
 pts.sort(function(a,b){return a.t-b.t});
 pts.forEach(function(p,i){
  if(p.out)p.out[0]=clamp(p.out[0],0,
   i+1<pts.length?pts[i+1].t-p.t:0);
  if(p['in'])p['in'][0]=clamp(p['in'][0],
   i>0?-(p.t-pts[i-1].t):0,0)});
 return pts}
function slopeAt(pts,j){var a=pts[Math.max(0,j-1)],b=pts[Math.min(pts.length-1,j+1)];
 var dt=b.t-a.t;return dt>0?(b.value-a.value)/dt:0}
function evalCurve(curve,t){var pts=normPoints(curve);
 if(t<=pts[0].t)return pts[0].value;
 if(t>=pts[pts.length-1].t)return pts[pts.length-1].value;
 for(var i=0;i<pts.length-1;i++){var a=pts[i],b=pts[i+1];
  if(a.t<=t&&t<b.t){
   if(a.interp==='hold')return a.value;
   if(a.interp==='linear')return a.value+(b.value-a.value)*(t-a.t)/(b.t-a.t);
   var span=b.t-a.t;
   var oh=a.out||[span/3,slopeAt(pts,i)*span/3];
   var ih=b['in']||[-span/3,-slopeAt(pts,i+1)*span/3];
   var u=solveU([a.t,a.t+oh[0],b.t+ih[0],b.t],t);
   return bez(a.value,a.value+oh[1],b.value+ih[1],b.value,u)}}
 return pts[pts.length-1].value}
var API={computeTrimDelta:computeTrimDelta,evalCurve:evalCurve,
 MIN_CLIP:MIN_CLIP_JS,PROPS:PROPS};
if(typeof module!=='undefined'&&module.exports)module.exports=API;
if(typeof document==='undefined')return;
window.__trimGraph=API;
function getTL(){return (typeof TL!=='undefined')?TL:null}
function findClip(el,lane){
 var tl=getTL();if(!tl)return null;
 var id=el.dataset?el.dataset.clipId:null;
 var all=[];tl.tracks.forEach(function(tr){tr.clips.forEach(function(c){all.push(c)})});
 if(id){var f=all.filter(function(c){return c.id===id})[0];if(f)return f}
 /* احتياط هندسي إن غاب dataset (باتش مرساة لم يجد مكانه) */
 var dur=Math.max(tl.duration,0.1);
 var right=parseFloat(el.style.right)||0,width=parseFloat(el.style.width)||0;
 var trackId=lane&&lane.dataset?lane.dataset.trackId:null;
 var best=null,bestD=1e9;
 all.forEach(function(c){if(trackId&&c.track_id!==trackId)return;
  var d=Math.abs(c.start/dur*100-right)+Math.abs(c.duration/dur*100-width);
  if(d<bestD){bestD=d;best=c}});
 return bestD<2?best:null}
/* ---------- سحب القص ---------- */
var tip=null,snapLine=null;
function ensureHelpers(){
 if(!tip){tip=document.createElement('div');tip.id='trimTip';
  document.body.appendChild(tip)}
 if(!snapLine){snapLine=document.createElement('div');snapLine.id='snapLine'}}
document.addEventListener('pointerdown',function(e){
 var handle=e.target&&e.target.closest?e.target.closest('.handle'):null;
 if(!handle)return;
 var el=handle.closest('.clip'),lane=handle.closest('.lane');
 var tl=getTL();if(!el||!lane||!tl)return;
 var c=findClip(el,lane);if(!c)return;   /* لا بيانات: اترك القائم يعمل */
 if(e.button!==undefined&&e.button!==0)return;
 e.preventDefault();e.stopPropagation();
 ensureHelpers();
 var edge=handle.classList.contains('hstart')?'start':'end';
 var dur=Math.max(tl.duration,0.1);
 var laneW=Math.max(lane.getBoundingClientRect().width,1);
 var x0=e.clientX,pid=e.pointerId,done=false,result=null;
 SEL=c;
 document.querySelectorAll('.clip.sel').forEach(function(x){x.classList.remove('sel')});
 el.classList.add('sel');
 var orig={right:el.style.right,width:el.style.width};
 var targets=[0,dur];
 var vid=document.getElementById('vid');
 if(vid&&isFinite(vid.currentTime))targets.push(r3(vid.currentTime));
 tl.tracks.forEach(function(tr){tr.clips.forEach(function(o){
  if(o.id!==c.id){targets.push(o.start);targets.push(o.end)}})});
 try{handle.setPointerCapture(pid)}catch(_){}
 lane.appendChild(snapLine);
 function preview(ev){
  var rawDt=-(ev.clientX-x0)/laneW*dur;  /* RTL: يسار = لاحقًا زمنيًا */
  result=computeTrimDelta({edge:edge,start:c.start,end:c.end,rawDt:rawDt,
   sourceIn:c.source_in||0,timelineDur:dur,
   snapTargets:ev.altKey?[]:targets,
   snapThreshold:8/laneW*dur,grid:ev.altKey?0.01:0.05});
  el.style.right=(result.newStart/dur*100)+'%';
  el.style.width=(result.newDuration/dur*100)+'%';
  if(result.snappedTo!==null){snapLine.style.display='block';
   snapLine.style.right=(result.snappedTo/dur*100)+'%'}
  else snapLine.style.display='none';
  tip.style.display='block';
  tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY-34)+'px';
  tip.textContent=(edge==='start'?'قص بداية ':'قص نهاية ')+c.id+': '+
   result.newStart.toFixed(2)+'–'+result.newEnd.toFixed(2)+'ث · مدة '+
   result.newDuration.toFixed(2)+'ث · Δ '+
   (result.delta>=0?'+':'')+result.delta.toFixed(2)+
   (result.snappedTo!==null?' · سناب '+result.snappedTo.toFixed(2):'');
  var si=document.getElementById('selInfo');
  if(si)si.textContent='المحدد: '+c.id+' · '+result.newStart+'–'+
   result.newEnd+'ث (معاينة قص)'}
 function cleanup(){handle.removeEventListener('pointermove',mv);
  handle.removeEventListener('pointerup',up);
  handle.removeEventListener('pointercancel',cancel);
  document.removeEventListener('keydown',esc,true);
  tip.style.display='none';snapLine.style.display='none';
  if(snapLine.parentNode)snapLine.parentNode.removeChild(snapLine)}
 function restore(){el.style.right=orig.right;el.style.width=orig.width;
  var si=document.getElementById('selInfo');
  if(si)si.textContent='المحدد: '+c.id+' · '+c.start+'–'+c.end+'ث'}
 function mv(ev){if(ev.pointerId===pid)preview(ev)}
 function cancel(ev){if(ev&&ev.pointerId!==undefined&&ev.pointerId!==pid)return;
  if(done)return;done=true;cleanup();restore()}
 function esc(ev){if(ev.key==='Escape'){ev.stopPropagation();cancel()}}
 function up(ev){if(ev.pointerId!==pid||done)return;done=true;
  preview(ev);cleanup();restore();
  window.__suppressClickUntil=Date.now()+350;
  if(result&&result.delta!==0&&typeof editOp==='function')
   editOp({op:'trim',clip_id:c.id,edge:edge,delta:result.delta},
    'قُصّ '+c.id)}
 handle.addEventListener('pointermove',mv);
 handle.addEventListener('pointerup',up);
 handle.addEventListener('pointercancel',cancel);
 document.addEventListener('keydown',esc,true);
 preview(e);
},true);
/* ---------- Graph Editor ---------- */
var G={curves:{},prop:'scale',sel:0,clipId:null};
function clipDur(){var c=(typeof SEL!=='undefined')?SEL:null;
 return c?Math.max(c.duration,0.1):10}
function defaultCurve(prop,dur){
 var end={x:20,y:0,scale:1.08,opacity:1,speed:1}[prop];
 var span=dur;
 return{property:prop,points:[
  {t:0,value:PROP_DEF[prop],interp:'bezier',out:[0.42*span,0],'in':null},
  {t:dur,value:end,interp:'bezier',out:null,'in':[-0.42*span,0]}]}}
function curCurve(){
 var c=(typeof SEL!=='undefined')?SEL:null;
 var id=c?c.id:'_none';G.clipId=id;
 var key=id+'|'+G.prop;
 if(!G.curves[key]){
  var saved=c&&c.graph_curves?c.graph_curves[G.prop]:null;
  G.curves[key]=saved?JSON.parse(JSON.stringify(saved))
   :defaultCurve(G.prop,clipDur())}
 return G.curves[key]}
var svg=null,readout=null;
var VW=720,VH=200,PL=46,PR=674,PT=18,PB=172;
function xOf(t,T){return PR-(t/T)*(PR-PL)}       /* RTL كالتايملاين */
function tOf(x,T){return (PR-x)/(PR-PL)*T}
function yOf(v,rg){return PB-(v-rg[0])/(rg[1]-rg[0])*(PB-PT)}
function vOf(y,rg){return rg[0]+(PB-y)/(PB-PT)*(rg[1]-rg[0])}
function renderGraph(){
 if(!svg)return;
 var curve=curCurve(),T=clipDur(),rg=PROP_RANGE[G.prop];
 var pts=normPoints(curve);curve.points=pts;
 if(G.sel>=pts.length)G.sel=pts.length-1;
 var d='';
 for(var i=0;i<=120;i++){var t=T*i/120;
  d+=(i?'L':'M')+xOf(t,T).toFixed(1)+' '+yOf(evalCurve(curve,t),rg).toFixed(1)+' '}
 var s='<path class="gline" d="'+d+'"/>';
 for(var g=0;g<=4;g++){var gv=rg[0]+(rg[1]-rg[0])*g/4,gy=yOf(gv,rg);
  s+='<text x="2" y="'+(gy+3)+'">'+gv.toFixed(2)+'</text>'+
     '<line x1="'+PL+'" x2="'+PR+'" y1="'+gy+'" y2="'+gy+
     '" stroke="__DT_RGBA:colors.ui_text_on_panel|.08__"/>'}
 s+='<text x="'+(PR-30)+'" y="'+(VH-6)+'">0ث</text>'+
    '<text x="'+PL+'" y="'+(VH-6)+'">'+T.toFixed(1)+'ث</text>';
 pts.forEach(function(p,i){
  var px=xOf(p.t,T),py=yOf(p.value,rg);
  [['in',p['in']],['out',p.out]].forEach(function(pair){
   if(!pair[1])return;
   var hx=xOf(p.t+pair[1][0],T),hy=yOf(p.value+pair[1][1],rg);
   s+='<line class="ghandle" x1="'+px+'" y1="'+py+'" x2="'+hx+'" y2="'+hy+'"/>'+
      '<circle class="gh" data-kind="h-'+pair[0]+'" data-i="'+i+
      '" cx="'+hx+'" cy="'+hy+'" r="5"/>'});
  s+='<circle class="gpt'+(i===G.sel?' sel':'')+'" data-kind="pt" data-i="'+i+
     '" cx="'+px+'" cy="'+py+'" r="7"/>'});
 svg.innerHTML=s;
 var p=pts[G.sel];
 if(readout&&p)readout.textContent=PROP_LABEL[G.prop]+' · نقطة '+(G.sel+1)+
  '/'+pts.length+': t='+p.t.toFixed(2)+'ث قيمة='+p.value.toFixed(3)+
  ' interp='+p.interp+' — اسحب النقطة/المقبض، نقر مزدوج يضيف، Escape يلغي السحب'}
function svgPos(ev){var r=svg.getBoundingClientRect();
 return{x:(ev.clientX-r.left)/r.width*VW,y:(ev.clientY-r.top)/r.height*VH}}
function initGraph(){
 var tlEl=document.getElementById('tl');
 if(!tlEl||document.getElementById('graphCard'))return;
 var card=document.createElement('div');card.className='card';card.id='graphCard';
 card.innerHTML='<div class="bar"><b>Graph Editor — كي فريمات</b>'+
  '<select id="gProp">'+PROPS.map(function(p){
   return '<option value="'+p+'"'+(p===G.prop?' selected':'')+'>'+
    PROP_LABEL[p]+'</option>'}).join('')+'</select>'+
  '<button id="gAdd" class="alt">نقطة عند المؤشر</button>'+
  '<button id="gDel" class="alt">حذف النقطة</button>'+
  '<button id="gInterp" class="alt">interp: bezier/linear/hold</button>'+
  '<button id="gSave" class="alt">تنزيل JSON</button>'+
  '<label class="alt" style="font-size:__DT_PX:fonts.ui_body_px__">رفع JSON '+
  '<input id="gLoad" type="file" accept=".json" style="width:150px"></label>'+
  '<button id="gSend">إرسال graph_curve للخادم</button></div>'+
  '<svg id="graphSvg" viewBox="0 0 '+VW+' '+VH+'"></svg>'+
  '<small id="gRead"></small>';
 var host=tlEl.closest?tlEl.closest('.card'):null;
 if(host&&host.parentNode)host.parentNode.insertBefore(card,host.nextSibling);
 else document.body.appendChild(card);
 svg=document.getElementById('graphSvg');
 readout=document.getElementById('gRead');
 document.getElementById('gProp').onchange=function(){
  G.prop=this.value;G.sel=0;renderGraph()};
 document.getElementById('gAdd').onclick=function(){
  var c=(typeof SEL!=='undefined')?SEL:null,vid=document.getElementById('vid');
  var t=c&&vid?clamp((vid.currentTime||0)-c.start,0,clipDur()):clipDur()/2;
  addPoint(t,evalCurve(curCurve(),t))};
 document.getElementById('gDel').onclick=function(){
  var pts=curCurve().points;
  if(pts.length<=2){if(typeof show==='function')show('المنحنى يحتاج نقطتين على الأقل');return}
  pts.splice(G.sel,1);G.sel=Math.max(0,G.sel-1);renderGraph()};
 document.getElementById('gInterp').onclick=function(){
  var p=curCurve().points[G.sel];if(!p)return;
  var order=['bezier','linear','hold'];
  p.interp=order[(order.indexOf(p.interp||'bezier')+1)%3];renderGraph()};
 document.getElementById('gSave').onclick=function(){
  var blob=new Blob([JSON.stringify(curCurve(),null,2)],
   {type:'application/json'});
  var a=document.createElement('a');a.href=URL.createObjectURL(blob);
  a.download='منحنى-'+G.prop+'-'+(G.clipId||'clip')+'.json';a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href)},1000)};
 document.getElementById('gLoad').onchange=function(){
  var f=this.files&&this.files[0];if(!f)return;
  f.text().then(function(txt){
   try{var data=JSON.parse(txt);
    if(!data||PROPS.indexOf(data.property)<0||!Array.isArray(data.points)
       ||data.points.length<2)throw new Error('بنية منحنى غير صالحة');
    G.prop=data.property;
    document.getElementById('gProp').value=G.prop;
    G.curves[(G.clipId||'_none')+'|'+G.prop]=data;G.sel=0;renderGraph()}
   catch(err){if(typeof show==='function')show('خطأ تحميل منحنى: '+err.message)}})};
 document.getElementById('gSend').onclick=function(){
  var c=(typeof SEL!=='undefined')?SEL:null;
  if(!c){if(typeof show==='function')show('اختر كليبًا أولًا');return}
  if(typeof editOp==='function')
   editOp({op:'graph_curve',clip_id:c.id,property:G.prop,curve:curCurve()},
    'حُفظ منحنى '+G.prop+' على '+c.id)};
 function addPoint(t,v){
  var curve=curCurve(),pts=normPoints(curve);
  if(pts.some(function(p){return Math.abs(p.t-t)<0.01}))t+=0.02;
  pts.push({t:r3(clamp(t,0,clipDur())),value:v,interp:'bezier',
   'in':null,out:null});
  curve.points=pts;G.sel=normPoints(curve).findIndex(function(p){
   return Math.abs(p.t-r3(clamp(t,0,clipDur())))<0.011});
  renderGraph()}
 svg.addEventListener('dblclick',function(ev){
  var pos=svgPos(ev),T=clipDur(),rg=PROP_RANGE[G.prop];
  addPoint(clamp(tOf(pos.x,T),0,T),clamp(vOf(pos.y,rg),rg[0],rg[1]))});
 svg.addEventListener('pointerdown',function(ev){
  var kind=ev.target.dataset?ev.target.dataset.kind:null;
  if(!kind)return;
  ev.preventDefault();
  var i=+ev.target.dataset.i;G.sel=i;
  var curve=curCurve(),T=clipDur(),rg=PROP_RANGE[G.prop];
  var snapshot=JSON.stringify(curve.points),done=false,pid=ev.pointerId;
  try{svg.setPointerCapture(pid)}catch(_){}
  function mv(e2){if(e2.pointerId!==pid)return;
   var pos=svgPos(e2),pts=normPoints(curve),p=pts[i];
   if(kind==='pt'){
    var lo=i>0?pts[i-1].t+0.01:0,
        hi=i<pts.length-1?pts[i+1].t-0.01:T;
    p.t=r3(clamp(tOf(pos.x,T),lo,hi));
    p.value=Math.round(clamp(vOf(pos.y,rg),rg[0],rg[1])*1000)/1000}
   else{var side=kind==='h-in'?'in':'out';
    var dt=tOf(pos.x,T)-p.t,dv=vOf(pos.y,rg)-p.value;
    if(side==='out')dt=clamp(dt,0,i<pts.length-1?pts[i+1].t-p.t:0);
    else dt=clamp(dt,i>0?-(p.t-pts[i-1].t):0,0);
    p[side]=[r3(dt),Math.round(dv*1000)/1000]}
   curve.points=pts;renderGraph()}
  function cleanup(){svg.removeEventListener('pointermove',mv);
   svg.removeEventListener('pointerup',up);
   svg.removeEventListener('pointercancel',cancel);
   document.removeEventListener('keydown',esc,true)}
  function cancel(e2){if(e2&&e2.pointerId!==undefined&&e2.pointerId!==pid)return;
   if(done)return;done=true;cleanup();
   curve.points=JSON.parse(snapshot);renderGraph()}
  function esc(e2){if(e2.key==='Escape'){e2.stopPropagation();cancel()}}
  function up(e2){if(e2.pointerId!==pid||done)return;done=true;cleanup()}
  svg.addEventListener('pointermove',mv);
  svg.addEventListener('pointerup',up);
  svg.addEventListener('pointercancel',cancel);
  document.addEventListener('keydown',esc,true);
  renderGraph()});
 /* إعادة رسم اللوحة عند تغيّر التحديد/التايملاين (مراقبة خفيفة) */
 var lastKey='';
 setInterval(function(){
  var c=(typeof SEL!=='undefined')?SEL:null;
  var key=(c?c.id:'')+'|'+(c?c.duration:'');
  if(key!==lastKey){lastKey=key;G.sel=0;renderGraph()}},600);
 renderGraph()}
if(document.readyState==='loading')
 document.addEventListener('DOMContentLoaded',initGraph);
else initGraph();
})();
</script>
"""

def _apply_design_tokens(snippet: str, tokens=None) -> str:
    """يملأ placeholders CSS من design-tokens.json (Q2)؛ بالقيم
    الافتراضية الناتج مطابق حرفيًا للCSS الموزع سابقًا إلا #fff
    صارت #ffffff (نفس اللون)."""
    _tok = tokens or TOKENS
    c, f = _tok["colors"], _tok["fonts"]
    pad = _tok["spacing"]["badge_padding_px"]
    repl = {
        "__ACCENT_RGB__": ",".join(str(x) for x in c["ui_accent_rgb"]),
        "__ACCENT__": c["ui_accent"], "__ACCENT2__": c["ui_accent_2"],
        "__BG__": c["ui_bg"], "__PANEL__": c["ui_panel"],
        "__MUTED__": c["ui_muted"], "__TEXT__": c["ui_text_on_panel"],
        "__RADIUS__": str(_tok["radii"]["ui_card_px"]),
        "__BADGE_PAD__": f"{pad[0]}px {pad[1]}px",
        "__BADGE_SIZE__": str(f["badge_size_px"]),
        "__LABEL_SIZE__": str(f["graph_label_size_px"]),
    }
    for k, v in repl.items():
        snippet = snippet.replace(k, v)
    return _design.fill_placeholders(snippet, _tok)


_UI_SNIPPET = _apply_design_tokens(_UI_SNIPPET)


def ui_snippet() -> str:
    return _UI_SNIPPET.strip()


def patch_pointer_trim_html(html: str) -> tuple:
    """يضيف سحب قص بسناب/معاينة + لوحة Graph Editor. idempotent.

    يرجع (html_جديد, تقرير) بنفس عقد patch_html/patch_ui_html
    القائمين. يُطبَّق آخر سلسلة الإصلاحات. لا يستبدل attachDragX
    ولا أي معالج قائم؛ يعترض مقابض القص فقط بمرحلة capture.
    """
    report = {"applied": 0, "already_patched": False, "missing": [],
              "dataset_anchor": False}
    if "__TRIM_GRAPH_V1__" in html:
        report["already_patched"] = True
        report["dataset_anchor"] = "el.dataset.clipId=c.id" in html
        return html, report
    out = html
    if _DATASET_ANCHOR in out:
        out = out.replace(_DATASET_ANCHOR, _DATASET_PATCH, 1)
        report["dataset_anchor"] = True
    else:
        report["missing"].append(
            "مرساة رسم الكليب (dataset) — سيعمل احتياط المطابقة الهندسية")
    snippet = ui_snippet()
    if "</body>" in out:
        out = out.replace("</body>", snippet + "\n</body>", 1)
    else:
        report["missing"].append("</body> — أُلحق المقتطف في آخر الملف")
        out = out + "\n" + snippet
    report["applied"] = 1
    return out, report


# اسم بديل باتساق سلسلة الباتشات القائمة
patch_html = patch_pointer_trim_html


def extract_js(html: str) -> list:
    return re.findall(r"<script>(.*?)</script>", html, re.S)


def validate_js(html: str) -> dict:
    """فحص تحليل كل كتل JS بـnode --check (محلي، بلا متصفح)."""
    scripts = extract_js(html)
    node = shutil.which("node")
    if not node:
        return {"ok": None, "note": "node غير متاح", "blocks": len(scripts)}
    results = []
    for i, s in enumerate(scripts):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as f:
            f.write(s)
            path = f.name
        try:
            p = subprocess.run([node, "--check", path], capture_output=True,
                               text=True, timeout=30)
            results.append({"block": i, "ok": p.returncode == 0,
                            "error": (p.stderr or "").strip()
                            .splitlines()[-1] if p.returncode else ""})
        finally:
            os.unlink(path)
    return {"ok": bool(results) and all(r["ok"] for r in results),
            "blocks": len(scripts), "results": results}


# ============================================================ 4) اختبارات ذاتية
def _self_test() -> int:
    checks = []

    def check(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        print(f"{'ناجح' if cond else 'فاشل'}: {name}"
              + (f" — {detail}" if detail else ""))

    def close(a, b, tol=1e-6):
        return abs(a - b) <= tol

    # --- منطق قص: سناب/لقط/قيود
    r = trim_delta("start", 2.0, 6.0, 1.03, source_in=0.5,
                   snap_targets=[3.0, 8.0], snap_threshold=0.12)
    check("قص بداية يسناب لحافة مجاورة 3.0", r["delta"] == 1.0
          and r["snapped_to"] == 3.0 and r["new_duration"] == 3.0, str(r))
    r = trim_delta("end", 2.0, 6.0, 0.53, timeline_dur=10.0)
    check("قص نهاية بلقط 0.05 بلا سناب", r["delta"] == 0.55
          and r["snapped_to"] is None, str(r))
    r = trim_delta("start", 2.0, 6.0, 99.0, source_in=0.5)
    check("قص بداية يقف عند MIN_CLIP", r["new_duration"] == MIN_CLIP, str(r))
    r = trim_delta("start", 2.0, 6.0, -99.0, source_in=0.5)
    check("قص بداية لا قبل source_in", r["delta"] == -0.5
          and r["new_start"] == 1.5, str(r))
    r = trim_delta("start", 0.3, 4.0, -99.0, source_in=5.0)
    check("قص بداية لا قبل الصفر", r["new_start"] == 0.0, str(r))
    r = trim_delta("end", 2.0, 6.0, -99.0, timeline_dur=10.0)
    check("قص نهاية يقف عند MIN_CLIP", r["new_duration"] == MIN_CLIP, str(r))
    r = trim_delta("end", 2.0, 9.8, 99.0, timeline_dur=10.0)
    check("قص نهاية لا يتجاوز مدة التايملاين", r["new_end"] == 10.0, str(r))
    r = trim_delta("end", 2.0, 6.0, 0.0, snap_targets=[6.0])
    check("قص بلا حركة delta=0 (لا op تُرسَل)", r["delta"] == 0.0, str(r))

    # --- منحنى: قيم مرجعية/رتابة/حدود
    c = ease_curve("scale", 0, 2, 1.0, 2.0, "ease_in_out")
    check("بيزير ease_in_out طرفان ومنتصف مرجعي",
          evaluate_curve(c, 0) == 1.0 and evaluate_curve(c, 2) == 2.0
          and close(evaluate_curve(c, 1), 1.5, 1e-9),
          f"mid={evaluate_curve(c, 1)}")
    check("بيزير ease_in_out تناظر حول المنتصف",
          close(evaluate_curve(c, 0.5) + evaluate_curve(c, 1.5), 3.0, 1e-9))
    vals = [evaluate_curve(c, 2 * i / 100) for i in range(101)]
    check("بيزير رتيب تصاعديًا (101 عينة)",
          all(b >= a - 1e-12 for a, b in zip(vals, vals[1:])))
    check("سرعة المنتصف أعلى من الطرفين وصفر خارجه",
          curve_velocity(c, 1) > curve_velocity(c, 0.05) > 0
          and curve_velocity(c, -1) == 0 and curve_velocity(c, 3) == 0,
          f"v_mid={curve_velocity(c, 1):.3f}")
    lin = ease_curve("x", 0, 4, 0, 100, "linear")
    check("خطي: منتصف وسرعة ثابتة",
          evaluate_curve(lin, 2) == 50 and curve_velocity(lin, 2) == 25)
    hold = make_curve("opacity", [{"t": 0, "value": 0.2, "interp": "hold"},
                                  {"t": 1, "value": 0.9}])
    check("hold يثبّت حتى النقطة التالية",
          evaluate_curve(hold, 0.99) == 0.2
          and evaluate_curve(hold, 1) == 0.9)
    auto = make_curve("y", [{"t": 0, "value": 0}, {"t": 1, "value": 10},
                            {"t": 2, "value": 10}])
    check("مقابض تلقائية تمر بالنقاط وتثبّت خارج النطاق",
          close(evaluate_curve(auto, 1), 10, 1e-9)
          and evaluate_curve(auto, -5) == 0
          and evaluate_curve(auto, 9) == 10)
    clamped = validate_curve({"property": "x", "points": [
        {"t": 0, "value": 0, "out": [99, 5]},
        {"t": 1, "value": 1, "in": [-99, 0]}]})
    check("مقابض خارج المقطع تُقيَّد لرتابة الزمن",
          clamped["points"][0]["out"][0] == 1.0
          and clamped["points"][1]["in"][0] == -1.0)
    for bad, why in [
            ({"property": "opacity", "points": [{"t": 0, "value": 2},
                                                {"t": 1, "value": 1}]},
             "opacity>1"),
            ({"property": "scale", "points": [{"t": 0, "value": 0},
                                              {"t": 1, "value": 1}]},
             "scale=0"),
            ({"property": "x", "points": [{"t": 1, "value": 0},
                                          {"t": 1, "value": 1}]},
             "زمن مكرر"),
            ({"property": "zzz", "points": [{"t": 0, "value": 0},
                                            {"t": 1, "value": 1}]},
             "خاصية مجهولة")]:
        try:
            validate_curve(bad)
            check(f"رفض منحنى فاسد ({why})", False)
        except ValueError:
            check(f"رفض منحنى فاسد ({why})", True)

    # --- سرعة وتكامل
    const = make_curve("speed", [{"t": 0, "value": 2, "interp": "linear"},
                                 {"t": 3, "value": 2}])
    check("تكامل سرعة ثابتة 2×3ث=6ث مصدر",
          close(integrate_speed(const), 6.0, 1e-9)
          and close(source_time_at(const, 1.5), 3.0, 1e-9))
    ramp = make_curve("speed", [{"t": 0, "value": 1, "interp": "linear"},
                                {"t": 2, "value": 3}])
    check("تكامل منحدر سرعة خطي = متوسط×مدة = 4",
          close(integrate_speed(ramp), 4.0, 1e-6),
          f"{integrate_speed(ramp):.6f}")

    # --- JSON حفظ/تحميل + op + ربط موشن
    with tempfile.TemporaryDirectory() as td:
        path = save_curve(c, os.path.join(td, "منحنى.json"))
        check("حفظ/تحميل JSON منحنى بلا فقد",
              load_curve(path) == validate_curve(c))
    check("JSON نص ذهاب/عودة",
          curve_from_json(curve_to_json(c)) == validate_curve(c))
    project = {"timeline": {"tracks": [{"id": "v1", "clips": [
        {"id": "c1", "timeline_start": 0, "duration": 2}]}]}}
    detail = apply_graph_op_to_project_dict(project, graph_op_body("c1", c))
    check("op graph_curve تخزّن تحت الكليب",
          detail["points"] == 2
          and project["timeline"]["tracks"][0]["clips"][0]
          ["graph_curves"]["scale"] == validate_curve(c), str(detail))
    detail = apply_graph_op_to_project_dict(
        project, {"op": GRAPH_OP, "clip_id": "c1", "property": "scale",
                  "curve": None})
    check("op graph_curve بـcurve=None تحذف", detail["deleted"] is True)
    try:
        apply_graph_op_to_project_dict(project, graph_op_body("nope", c))
        check("op لكليب غائب تُرفض صراحة", False)
    except ValueError:
        check("op لكليب غائب تُرفض صراحة", True)
    kfs = to_motion_keyframes(
        {"scale": c,
         "opacity": ease_curve("opacity", 0, 2, 0.0, 1.0, "ease_out")},
        fps=12)
    check("تحويل لموشن قائم: عينات كثيفة وافتراضيات",
          len(kfs) == 25 and kfs[0]["scale"] == 1.0
          and kfs[-1]["scale"] == 2.0 and kfs[12]["x"] == 0.0
          and all(k["ease"] == "linear" for k in kfs))
    back = curve_from_motion_keyframes(
        [{"t": 0, "scale": 1.0, "ease": "ease_in_out"},
         {"t": 2, "scale": 2.0}], "scale")
    check("عكس التحويل من موشن قائم يطابق المنحنى",
          close(evaluate_curve(back, 1), 1.5, 1e-9)
          and close(evaluate_curve(back, 0.5),
                    evaluate_curve(c, 0.5), 1e-9))
    series = sample_series(c, fps=10)
    check("عينات series قيمة+سرعة",
          len(series["t"]) == 21 and series["value"][10] == 1.5
          and series["velocity"][10] > 0)

    # --- باتش HTML: حقن/تكرار/مرساة
    fake = ("<html><body><div class=\"lane\"></div><script>"
            + _DATASET_ANCHOR + "</script></body></html>")
    patched, rep = patch_pointer_trim_html(fake)
    check("باتش يحقن المقتطف ومرساة dataset",
          rep["applied"] == 1 and rep["dataset_anchor"]
          and "__TRIM_GRAPH_V1__" in patched
          and "el.dataset.clipId=c.id" in patched, str(rep))
    again, rep2 = patch_pointer_trim_html(patched)
    check("باتش idempotent (الثاني لا يغيّر)",
          again == patched and rep2["already_patched"])
    no_anchor, rep3 = patch_pointer_trim_html("<html><body></body></html>")
    check("غياب المرساة يُبلَّغ ولا يكسر الحقن",
          rep3["applied"] == 1 and rep3["missing"]
          and "__TRIM_GRAPH_V1__" in no_anchor, str(rep3))
    check("المقتطف فيه أحداث المؤشر وEscape وop القائمة فقط عند الإفلات",
          all(s in patched for s in (
              "pointerdown", "pointermove", "pointerup", "pointercancel",
              "Escape", "op:'trim'", "op:'graph_curve'", "graphSvg")))

    # --- JS المستخرج: node --check + تشغيل منطق ومطابقة بايثون
    js_blocks = extract_js(patched)
    v = validate_js(patched)
    check("node --check لكل كتل JS", v["ok"] is True, str(v))
    node = shutil.which("node")
    if node and js_blocks:
        trim_cases = [
            {"edge": "start", "start": 2, "end": 6, "rawDt": 1.03,
             "sourceIn": 0.5, "timelineDur": 10, "snapTargets": [3, 8],
             "snapThreshold": 0.12, "grid": 0.05},
            {"edge": "end", "start": 2, "end": 6, "rawDt": -99,
             "sourceIn": 0, "timelineDur": 10, "snapTargets": [],
             "snapThreshold": 0.12, "grid": 0.05},
            {"edge": "start", "start": 0.3, "end": 4, "rawDt": -99,
             "sourceIn": 5, "timelineDur": 10, "snapTargets": [0],
             "snapThreshold": 0.12, "grid": 0.05},
        ]
        curve_cases = [{"curve": validate_curve(c), "t": t}
                       for t in (0, 0.5, 1, 1.5, 2)]
        with tempfile.TemporaryDirectory() as td:
            js_path = os.path.join(td, "snippet.js")
            with open(js_path, "w", encoding="utf-8") as f:
                f.write(js_blocks[-1])
            runner = (
                "const m=require(process.argv[1]);"
                "const inp=JSON.parse(process.argv[2]);"
                "console.log(JSON.stringify({"
                "trim:inp.trim.map(o=>m.computeTrimDelta(o)),"
                "curve:inp.curve.map(o=>m.evalCurve(o.curve,o.t))}))")
            p = subprocess.run(
                [node, "-e", runner, js_path,
                 json.dumps({"trim": trim_cases, "curve": curve_cases})],
                capture_output=True, text=True, timeout=30)
            ok = p.returncode == 0
            check("تشغيل JS المنطق في node (محاكاة بلا DOM)", ok,
                  (p.stderr or "").strip()[:200])
            if ok:
                got = json.loads(p.stdout)
                py_trim = [trim_delta(
                    o["edge"], o["start"], o["end"], o["rawDt"],
                    source_in=o["sourceIn"],
                    timeline_dur=o["timelineDur"],
                    snap_targets=o["snapTargets"],
                    snap_threshold=o["snapThreshold"], grid=o["grid"])
                    for o in trim_cases]
                check("مطابقة قص JS↔بايثون (3 حالات)",
                      all(close(g["delta"], q["delta"], 1e-9)
                          and close(g["newDuration"], q["new_duration"],
                                    1e-9)
                          and g["snappedTo"] == q["snapped_to"]
                          for g, q in zip(got["trim"], py_trim)),
                      json.dumps(got["trim"]))
                check("مطابقة منحنى JS↔بايثون (5 نقاط مرجعية)",
                      all(close(g, evaluate_curve(c, o["t"]), 1e-9)
                          for g, o in zip(got["curve"], curve_cases)),
                      json.dumps(got["curve"]))
    else:
        check("تشغيل JS في node", False, "node غير متاح")

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"\nالنتيجة: {passed}/{len(checks)} ناجح")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(_self_test())
    print(__doc__)
