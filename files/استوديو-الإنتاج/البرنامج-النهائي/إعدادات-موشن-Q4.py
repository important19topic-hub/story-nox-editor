#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q4 — motion-config: ملف واحد (motion-config.json) لمدد/easing كل
عنصر متحرك، بدل أرقام موزعة في وحدات الموشن.

العقد:
- load_motion_config(path=None) يقرأ الملف الواحد بجانب هذه الوحدة
  ويتحقق صارمًا؛ قيمة فاسدة = ValueError صريح.
- linear محظور افتراضيًا: أي عنصر في الملف بـeasing/interp خطي بلا
  justification موثق (>= min_justification_chars) يُرفض عند القراءة.
  linear الصريح في بيانات مشروع قائمة (كي فريم/منحنى محفوظ) يبقى
  طلبًا صريحًا من المستخدم ولا يُكسر هنا؛ لكن أي مبرر مرفق قصير
  يُرفض عبر require_linear_justification عند تمريره.
- القيم الافتراضية مطابقة للقائم سابقًا: DEFAULT_EASE=ease_in_out
  (تحسين-موشن-وكاش)، interp الافتراضي bezier ومقابض ease_curve
  (سحب-قص-وغراف)، DEFAULT_EASING وحد 0.4ث (senior_motion) —
  لا تغيير سلوك افتراضي.
- duration_s=null يعني المدة من المستدعي/الكليب/نقاط المنحنى كما
  كان قائمًا؛ لا مدة مخترعة تفرض نفسها على عنصر لم تكن له مدة.
"""
from __future__ import annotations

import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "motion-config.json")
VERSION = "motion-config/1"

# اتحاد أسماء easing في الوحدات القائمة (senior_motion + كي فريمات + غراف)
KNOWN_EASINGS = frozenset({
    "linear", "hold", "ease_in", "ease_out", "ease_in_out",
    "ease_in_quad", "ease_out_quad", "ease_inout_quad",
    "ease_in_cubic", "ease_out_cubic", "ease_inout_cubic",
    "ease_out_quart", "ease_inout_quart",
    "ease_in_expo", "ease_out_expo", "ease_inout_sine",
    "ease_out_back", "ease_out_elastic", "anticipate", "smoothstep",
})
KNOWN_INTERPS = frozenset({"bezier", "linear", "hold"})
_REQUIRED_ELEMENTS = (
    "keyframe_camera", "documentary_preset", "graph_curve", "graph_series",
    "camera_push", "camera_pan", "title_word", "title_pop", "transition",
    "shock_hit", "reveal", "graph_layer", "motion_render", "image_clip",
    "ui_toast", "motion_keyframes_export",
)


def _num(v, what, lo=None, strict_lo=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(float(v)):
        raise ValueError(f"motion-config {what} يجب رقمًا منتهيًا: {v!r}")
    v = float(v)
    if lo is not None and (v <= lo if strict_lo else v < lo):
        raise ValueError(f"motion-config {what} خارج الحد {lo}: {v}")
    return v


def require_linear_justification(justification, min_chars=8, what="linear"):
    """linear لا يمر إلا بطلب صريح موثق؛ يرجع المبرر المنظّف."""
    if not isinstance(justification, str) \
            or len(justification.strip()) < int(min_chars):
        raise ValueError(
            f"{what} محظور افتراضيًا: يلزم justification موثق "
            f"(>= {int(min_chars)} أحرف) أو منحنى غير خطي")
    return justification.strip()


def validate_motion_config(data) -> dict:
    if not isinstance(data, dict):
        raise ValueError("motion-config يجب أن يكون كائن JSON")
    if data.get("version") != VERSION:
        raise ValueError(f"نسخة motion-config غير مدعومة: {data.get('version')!r}")
    policy = data.get("policy")
    if not isinstance(policy, dict):
        raise ValueError("motion-config/policy مفقود")
    if policy.get("linear_banned_by_default") is not True \
            or policy.get("linear_requires_justification") is not True:
        raise ValueError("سياسة linear يجب أن تبقى: محظور افتراضيًا "
                         "ولا يمر إلا بمبرر موثق")
    min_chars = policy.get("min_justification_chars")
    if isinstance(min_chars, bool) or not isinstance(min_chars, int) \
            or min_chars < 1:
        raise ValueError("min_justification_chars يجب صحيحًا موجبًا")

    elements = data.get("elements")
    if not isinstance(elements, dict) or not elements:
        raise ValueError("motion-config/elements مفقود/فارغ")
    missing = [k for k in _REQUIRED_ELEMENTS if k not in elements]
    if missing:
        raise ValueError(f"motion-config/elements ينقصه: {missing}")
    out_elements = {}
    for name, el in elements.items():
        if not isinstance(el, dict):
            raise ValueError(f"عنصر موشن {name} يجب كائنًا")
        el = dict(el)
        easing = el.get("easing")
        if easing is not None and easing not in KNOWN_EASINGS:
            raise ValueError(f"easing مجهول لعنصر {name}: {easing!r}")
        interp = el.get("interp")
        if interp is not None and interp not in KNOWN_INTERPS:
            raise ValueError(f"interp مجهول لعنصر {name}: {interp!r}")
        if easing is None and interp is None:
            raise ValueError(f"عنصر موشن {name} بلا easing/interp")
        if easing == "linear" or interp == "linear":
            el["justification"] = require_linear_justification(
                el.get("justification"), min_chars, f"عنصر {name} linear")
        for k in ("duration_s", "min_duration_s", "fade_in_s", "fade_out_s"):
            if el.get(k) is not None:
                el[k] = _num(el[k], f"{name}.{k}", lo=0,
                             strict_lo=(k in ("duration_s", "min_duration_s")))
        if el.get("fps") is not None:
            el["fps"] = _num(el["fps"], f"{name}.fps", lo=0, strict_lo=True)
            if int(el["fps"]) == el["fps"]:
                el["fps"] = int(el["fps"])
        for k in ("push", "drift_x_px", "drift_y_px"):
            if el.get(k) is not None:
                el[k] = _num(el[k], f"{name}.{k}")
        out_elements[name] = el

    handles = data.get("ease_handles")
    if not isinstance(handles, dict) or not handles:
        raise ValueError("motion-config/ease_handles مفقود")
    out_handles = {}
    for name, h in handles.items():
        if name not in KNOWN_EASINGS:
            raise ValueError(f"مقبض easing مجهول: {name!r}")
        if h is None:
            out_handles[name] = None
        elif isinstance(h, list) and len(h) == 2:
            out_handles[name] = tuple(_num(x, f"ease_handles.{name}")
                                      for x in h)
        else:
            raise ValueError(f"مقبض {name} يجب null أو [out, in]")
    for needed in ("linear", "hold", "ease_in_out", "ease_out", "ease_in"):
        if needed not in out_handles:
            raise ValueError(f"ease_handles ينقصه {needed}")

    return {"version": VERSION, "notes": data.get("notes", ""),
            "policy": {"linear_banned_by_default": True,
                       "linear_requires_justification": True,
                       "min_justification_chars": min_chars},
            "elements": out_elements, "ease_handles": out_handles}


def load_motion_config(path=None) -> dict:
    p = os.path.abspath(path or CONFIG_PATH)
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as e:
        raise ValueError(f"تعذر قراءة motion-config من {p}: {e}") from e
    return validate_motion_config(data)


def element(config, name) -> dict:
    try:
        return config["elements"][name]
    except (KeyError, TypeError):
        raise ValueError(f"عنصر موشن مجهول في motion-config: {name!r}") from None


import re as _re

_PLACEHOLDER = _re.compile(r"__MC(_MS)?:([a-z_]+)(?:\.([a-z_]+))?__")


def resolve_duration(config, name, caller_duration=None):
    """مدة عنصر من مصدر واحد: قيمة المستدعي الصريحة أولًا، وإلا
    duration_s في الكونفيج. null في الكونفيج + بلا مستدعي = None
    معلن (لا مدة مخترعة) — المستدعي الذي يحتاج رقمًا يرفض بنفسه."""
    if caller_duration is not None:
        return _num(caller_duration, f"{name}.caller_duration",
                    lo=0, strict_lo=True)
    return element(config, name).get("duration_s")


def fill_placeholders(text: str, config: dict) -> str:
    """يملأ __MC:عنصر.مفتاح__ و__MC_MS:عنصر__ (duration_s×1000 صحيح)
    من motion-config؛ مجهول/متبقٍّ = ValueError صريح."""
    def repl(m):
        kind, name, key = m.groups()
        el = element(config, name)
        if kind == "_MS":
            dur = el.get("duration_s")
            if dur is None:
                raise ValueError(f"__MC_MS:{name} وduration_s=null")
            return str(int(round(float(dur) * 1000)))
        if key is None or el.get(key) is None:
            raise ValueError(f"placeholder موشن مجهول: {name}.{key}")
        v = el[key]
        return str(int(v)) if float(v) == int(v) else str(v)
    out = _PLACEHOLDER.sub(repl, text)
    if "__MC" in out:
        raise ValueError("placeholder موشن غير مملوء متبقٍّ في النص")
    return out
