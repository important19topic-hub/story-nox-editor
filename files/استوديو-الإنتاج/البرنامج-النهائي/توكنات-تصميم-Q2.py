#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q2 — design tokens: ملف واحد (design-tokens.json) للألوان والفونتات
والمسافات وأنصاف الأقطار والهوامش الآمنة، تقرأ منه وحدات الجرافيك/
الكابشن بدل قيم موزعة في الكود.

العقد:
- load_design_tokens(path=None) يقرأ الملف الواحد بجانب هذه الوحدة
  ويتحقق تحققًا صارمًا؛ أي قيمة فاسدة = ValueError صريح، لا سقوط
  صامت لقيمة افتراضية مخفية (الجرافيك خارج الهوية لا يُشحن).
- القيم الافتراضية في JSON مطابقة حرفيًا للقيم الموزعة سابقًا في
  إصلاح-صوت-وكابشن.py وسحب-قص-وغراف.py — لا تغيير بصري افتراضي.
- نسب الكابشن كسور [بسط, مقام] حتى تبقى مطابقة حسابيًا للأصل
  (1010/1280 و620/720 و92/1280) بلا تقريب عشري.
"""
from __future__ import annotations

import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENS_PATH = os.path.join(HERE, "design-tokens.json")
VERSION = "design-tokens/1"

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_ASS = re.compile(r"^&H[0-9A-Fa-f]{8}$")
_REQUIRED = {
    "colors": ("caption_text", "caption_shock", "caption_outline",
               "caption_secondary",
               "caption_box_fill_rgba", "ui_accent", "ui_accent_rgb",
               "ui_accent_2", "ui_bg", "ui_panel", "ui_muted",
               "ui_text_on_panel"),
    "fonts": ("caption_family", "caption_size_px", "caption_min_size_px",
              "caption_size_step_px", "graph_label_size_px",
              "badge_size_px", "arabic_font_candidates"),
    "spacing": ("caption_text_inset_total_px", "badge_padding_px",
                "scale_px"),
    "radii": ("caption_box_px", "ui_card_px"),
    "safe_margins": ("caption_safe_top_px", "caption_safe_bottom_px",
                     "ass_margin_l_px", "ass_margin_r_px",
                     "ass_margin_v_px"),
    "caption": ("default_cy_ratio", "box_width_ratio", "box_height_ratio",
                "reference_width_px", "reference_height_px",
                "candidate_scales", "scan_step_px",
                "moved_from_default_threshold_px", "ass_primary_colour",
                "ass_outline_colour", "ass_back_colour", "ass_bold",
                "ass_alignment", "ass_encoding"),
    "ui": ("text", "card", "border", "black", "white", "input_border",
           "clip_video", "clip_caption", "clip_audio", "clip_sfx",
           "clip_cut", "error_bg", "error_border", "success", "wave",
           "light_bg", "light_text", "light_border", "rubric_black",
           "rubric_motion", "font_family"),
    "graph_layer": ("prop_colors", "trail_rgb", "glow_rgb", "core_rgba_rgb",
                    "panel_fill_rgba", "title_rgba", "font_bold_path",
                    "font_path", "title_size_px", "label_size_px"),
    "caption_hierarchical": ("font_family", "font_size_width_ratio",
                             "font_size_min_px", "margin_lr_width_ratio",
                             "margin_v_height_ratio", "back_colour",
                             "bold", "alignment", "border_style",
                             "outline_px", "shadow_px", "boxed",
                             "reference_font_size_px",
                             "reference_margin_lr_px",
                             "reference_margin_v_px"),
    "scope": ("bg_rgb", "panel_outline_rgb", "title_rgb", "channel_r_rgb",
              "channel_g_rgb", "channel_b_rgb", "peak_rgb", "grid_rgb",
              "wave_rgb", "wave_mean_rgb", "alert_rgb", "metric_rgb"),
}


def _num(v, what, lo=None, hi=None, strict_lo=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(float(v)):
        raise ValueError(f"design token {what} يجب أن يكون رقمًا منتهيًا: {v!r}")
    v = float(v)
    if lo is not None and (v <= lo if strict_lo else v < lo):
        raise ValueError(f"design token {what} خارج الحد الأدنى {lo}: {v}")
    if hi is not None and v > hi:
        raise ValueError(f"design token {what} خارج الحد الأعلى {hi}: {v}")
    return v


def _int(v, what, lo=None, hi=None):
    _num(v, what, lo, hi)
    if int(v) != v:
        raise ValueError(f"design token {what} يجب أن يكون صحيحًا: {v!r}")
    return int(v)


def validate_design_tokens(data) -> dict:
    """تحقق صارم من بنية/قيم التوكنات؛ يرجع نسخة مطبّعة (أرقام نظيفة)."""
    if not isinstance(data, dict):
        raise ValueError("design-tokens يجب أن يكون كائن JSON")
    if data.get("version") != VERSION:
        raise ValueError(f"نسخة design-tokens غير مدعومة: {data.get('version')!r}")
    out = {"version": VERSION, "notes": data.get("notes", "")}
    for section, keys in _REQUIRED.items():
        sec = data.get(section)
        if not isinstance(sec, dict):
            raise ValueError(f"قسم design-tokens مفقود/فاسد: {section}")
        missing = [k for k in keys if k not in sec]
        if missing:
            raise ValueError(f"design-tokens/{section} ينقصه: {missing}")
        out[section] = dict(sec)

    c = out["colors"]
    for k in ("caption_text", "caption_shock", "caption_outline",
              "caption_secondary",
              "ui_accent", "ui_accent_2", "ui_bg", "ui_panel",
              "ui_muted", "ui_text_on_panel"):
        if not isinstance(c[k], str) or not _HEX.match(c[k]):
            raise ValueError(f"لون design token فاسد {k}: {c[k]!r} (يلزم #RRGGBB)")
    for k, n in (("caption_box_fill_rgba", 4), ("ui_accent_rgb", 3)):
        v = c[k]
        if not isinstance(v, list) or len(v) != n:
            raise ValueError(f"design token {k} يجب قائمة {n} أعداد 0..255")
        c[k] = [_int(x, f"{k}[{i}]", 0, 255) for i, x in enumerate(v)]
    # اتساق accent hex مع RGB حتى لا ينحرف مصدرا نفس اللون
    hex_rgb = [int(c["ui_accent"][i:i + 2], 16) for i in (1, 3, 5)]
    if hex_rgb != c["ui_accent_rgb"]:
        raise ValueError("ui_accent وui_accent_rgb غير متطابقين")

    f = out["fonts"]
    if not isinstance(f["caption_family"], str) or not f["caption_family"].strip():
        raise ValueError("caption_family يجب اسم فونت غير فارغ")
    for k in ("caption_size_px", "caption_min_size_px",
              "caption_size_step_px", "graph_label_size_px", "badge_size_px"):
        f[k] = _int(f[k], k, lo=1)
    if f["caption_min_size_px"] > f["caption_size_px"]:
        raise ValueError("caption_min_size_px أكبر من caption_size_px")
    cand = f["arabic_font_candidates"]
    if not isinstance(cand, list) or not cand:
        raise ValueError("arabic_font_candidates يجب قائمة غير فارغة")
    for i, item in enumerate(cand):
        if not isinstance(item, dict) or len(item) != 1:
            raise ValueError(f"مرشح فونت {i} يجب {{relative_to_program|absolute}}")
        if "absolute" in item:
            if not isinstance(item["absolute"], str) \
                    or not os.path.isabs(item["absolute"]):
                raise ValueError(f"مرشح فونت {i}: absolute يجب مسارًا مطلقًا")
        elif "relative_to_program" in item:
            parts = item["relative_to_program"]
            if not isinstance(parts, list) or not parts or \
                    not all(isinstance(p, str) and p for p in parts):
                raise ValueError(f"مرشح فونت {i}: relative_to_program فاسد")
        else:
            raise ValueError(f"مرشح فونت {i}: مفتاح مجهول {list(item)}")

    s = out["spacing"]
    s["caption_text_inset_total_px"] = _int(
        s["caption_text_inset_total_px"], "caption_text_inset_total_px", lo=0)
    bp = s["badge_padding_px"]
    if not isinstance(bp, list) or len(bp) != 2:
        raise ValueError("badge_padding_px يجب [عمودي, أفقي]")
    s["badge_padding_px"] = [_int(x, "badge_padding_px", lo=0) for x in bp]
    if not isinstance(s["scale_px"], list) or not s["scale_px"]:
        raise ValueError("spacing.scale_px يجب قائمة غير فارغة")
    s["scale_px"] = [_num(x, "spacing.scale_px", lo=0, strict_lo=True)
                     for x in s["scale_px"]]

    for k in _REQUIRED["radii"]:
        out["radii"][k] = _int(out["radii"][k], k, lo=0)
    for k in _REQUIRED["safe_margins"]:
        out["safe_margins"][k] = _int(out["safe_margins"][k], k, lo=0)

    cap = out["caption"]
    for k in ("default_cy_ratio", "box_width_ratio", "box_height_ratio"):
        v = cap[k]
        if not isinstance(v, list) or len(v) != 2:
            raise ValueError(f"{k} يجب كسر [بسط, مقام]")
        num = _num(v[0], k, lo=0, strict_lo=True)
        den = _num(v[1], k, lo=0, strict_lo=True)
        if num > den:
            raise ValueError(f"{k} أكبر من 1: {v}")
        cap[k] = [num, den]
    cap["reference_width_px"] = _int(cap["reference_width_px"],
                                     "reference_width_px", lo=1)
    cap["reference_height_px"] = _int(cap["reference_height_px"],
                                      "reference_height_px", lo=1)
    scales = cap["candidate_scales"]
    if not isinstance(scales, list) or not scales:
        raise ValueError("candidate_scales يجب قائمة غير فارغة")
    cap["candidate_scales"] = tuple(
        _num(x, "candidate_scales", lo=0, hi=1, strict_lo=True)
        for x in scales)
    cap["scan_step_px"] = _int(cap["scan_step_px"], "scan_step_px", lo=1)
    cap["moved_from_default_threshold_px"] = _int(
        cap["moved_from_default_threshold_px"],
        "moved_from_default_threshold_px", lo=0)
    for k in ("ass_primary_colour", "ass_outline_colour", "ass_back_colour"):
        if not isinstance(cap[k], str) or not _ASS.match(cap[k]):
            raise ValueError(f"لون ASS فاسد {k}: {cap[k]!r} (يلزم &HAABBGGRR)")
    cap["ass_bold"] = _int(cap["ass_bold"], "ass_bold")
    cap["ass_alignment"] = _int(cap["ass_alignment"], "ass_alignment", 1, 9)
    cap["ass_encoding"] = _int(cap["ass_encoding"], "ass_encoding", lo=0)

    # توحيد Q2/هرمي: قيم ASS الهرمي الحاكمة فعليًا (لا قيم الطبقي)
    hier = out["caption_hierarchical"]
    if not isinstance(hier["font_family"], str) or not hier["font_family"].strip():
        raise ValueError("caption_hierarchical.font_family يجب اسم فونت غير فارغ")
    for k in ("font_size_width_ratio", "margin_lr_width_ratio",
              "margin_v_height_ratio"):
        v = hier[k]
        if not isinstance(v, list) or len(v) != 2:
            raise ValueError(f"caption_hierarchical.{k} يجب كسر [بسط, مقام]")
        num = _num(v[0], k, lo=0, strict_lo=True)
        den = _num(v[1], k, lo=0, strict_lo=True)
        if num > den:
            raise ValueError(f"caption_hierarchical.{k} أكبر من 1: {v}")
        hier[k] = [num, den]
    for k in ("font_size_min_px", "outline_px", "shadow_px",
              "reference_font_size_px", "reference_margin_lr_px",
              "reference_margin_v_px"):
        hier[k] = _int(hier[k], f"caption_hierarchical.{k}", lo=0)
    if not isinstance(hier["back_colour"], str) or not _ASS.match(hier["back_colour"]):
        raise ValueError(f"لون ASS فاسد caption_hierarchical.back_colour: "
                         f"{hier['back_colour']!r} (يلزم &HAABBGGRR)")
    hier["bold"] = _int(hier["bold"], "caption_hierarchical.bold")
    hier["alignment"] = _int(hier["alignment"], "caption_hierarchical.alignment", 1, 9)
    hier["border_style"] = _int(hier["border_style"],
                                "caption_hierarchical.border_style", 1, 3)
    boxed = hier["boxed"]
    if not isinstance(boxed, dict) or set(boxed) != {"border_style",
                                                     "outline_px", "shadow_px"}:
        raise ValueError("caption_hierarchical.boxed يجب "
                         "border_style/outline_px/shadow_px فقط")
    boxed["border_style"] = _int(boxed["border_style"], "boxed.border_style", 1, 3)
    boxed["outline_px"] = _int(boxed["outline_px"], "boxed.outline_px", lo=0)
    boxed["shadow_px"] = _int(boxed["shadow_px"], "boxed.shadow_px", lo=0)
    _hier_known = set(_REQUIRED["caption_hierarchical"])
    if set(hier) - _hier_known:
        raise ValueError(f"مفاتيح توكن مجهولة caption_hierarchical: "
                         f"{sorted(set(hier) - _hier_known)}")

    # إكمال Q2: أقسام ui/graph_layer/scope + أي مقاس *_px إضافي يُتحقق
    # منه صارمًا (لا قيمة متفرقة جديدة تمر بلا تحقق).
    ui = out["ui"]
    for k, v in list(ui.items()):
        if k == "font_family":
            if not isinstance(v, str) or not v.strip():
                raise ValueError("ui.font_family يجب اسم خط غير فارغ")
        elif k.endswith("_alpha"):
            ui[k] = _num(v, f"ui.{k}", lo=0, hi=1)
        elif k.endswith("_z_index"):
            ui[k] = _int(v, f"ui.{k}", lo=0)
        elif k.endswith("_vw") or k.endswith("_pct"):
            v = _num(v, f"ui.{k}", lo=0, hi=100)
            ui[k] = int(v) if v == int(v) else v
        elif not isinstance(v, str) or not _HEX.match(v):
            raise ValueError(f"لون ui فاسد {k}: {v!r} (يلزم #RGB/#RRGGBB)")
    for section in ("fonts", "spacing", "radii"):
        for k, v in list(out[section].items()):
            if k in _REQUIRED[section]:
                continue
            if k.endswith("_padding_px") and isinstance(v, list):
                if len(v) != 2:
                    raise ValueError(f"{section}.{k} يجب [عمودي, أفقي]")
                out[section][k] = [_int(x, k, lo=0) for x in v]
            elif k.endswith("_px"):
                out[section][k] = _int(v, f"{section}.{k}", lo=0)
            else:
                raise ValueError(f"مفتاح توكن مجهول {section}.{k}")
    def _rgb_list(v, what, n):
        if not isinstance(v, list) or len(v) != n:
            raise ValueError(f"{what} يجب قائمة {n} أعداد 0..255")
        return [_int(x, what, 0, 255) for x in v]
    gl = out["graph_layer"]
    pc = gl["prop_colors"]
    if not isinstance(pc, dict) or set(pc) != {"x", "y", "scale",
                                              "opacity", "speed"}:
        raise ValueError("graph_layer.prop_colors يجب x/y/scale/opacity/speed")
    gl["prop_colors"] = {k: _rgb_list(v, f"prop_colors.{k}", 3)
                         for k, v in pc.items()}
    for k, v in list(gl.items()):
        if k == "prop_colors":
            continue
        if k.endswith("_rgba"):
            gl[k] = _rgb_list(v, f"graph_layer.{k}", 4)
        elif k.endswith("_rgb"):
            gl[k] = _rgb_list(v, f"graph_layer.{k}", 3)
        elif k.endswith("_px") or k in ("trail_alpha",):
            gl[k] = _int(v, f"graph_layer.{k}", lo=0)
        elif k.endswith("_ratio"):
            gl[k] = _num(v, f"graph_layer.{k}", lo=0, hi=4, strict_lo=True)
        elif k.endswith("_length"):
            gl[k] = _int(v, f"graph_layer.{k}", lo=1)
        elif k == "glow_alphas":
            if not isinstance(v, list) or not v:
                raise ValueError("graph_layer.glow_alphas قائمة غير فارغة")
            gl[k] = [_int(x, k, 0, 255) for x in v]
        elif k.endswith("_path"):
            if not isinstance(v, str) or not v.strip():
                raise ValueError(f"graph_layer.{k} مسار خط غير فارغ")
        else:
            raise ValueError(f"مفتاح توكن مجهول graph_layer.{k}")
    for k, v in list(out["scope"].items()):
        if not k.endswith("_rgb"):
            raise ValueError(f"مفتاح توكن مجهول scope.{k}")
        out["scope"][k] = _rgb_list(v, f"scope.{k}", 3)
    return out


def load_design_tokens(path=None) -> dict:
    """يقرأ ملف التوكنات الواحد (افتراضيًا design-tokens.json بجانب الوحدة)."""
    p = os.path.abspath(path or TOKENS_PATH)
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as e:
        raise ValueError(f"تعذر قراءة design-tokens من {p}: {e}") from e
    return validate_design_tokens(data)


def ratio(tokens, key) -> float:
    num, den = tokens["caption"][key]
    return num / den


def hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple:
    if not _HEX.match(hex_color or ""):
        raise ValueError(f"لون hex فاسد: {hex_color!r}")
    _int(alpha, "alpha", 0, 255)
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5)) + (alpha,)


_PLACEHOLDER = re.compile(
    r"__DT(_PX|_RGBA)?:([a-z_]+)\.([a-z0-9_]+)"
    r"(?:\|([0-9.]+|@[a-z_]+\.[a-z0-9_]+))?__")


def _expand_hex(hex_color: str) -> tuple:
    h = hex_color[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fill_placeholders(text: str, tokens: dict) -> str:
    """يملأ __DT:قسم.مفتاح__ و__DT_PX:...__ و__DT_RGBA:...|ألفا__
    من التوكنات؛ مفتاح مجهول/placeholder متبقٍّ = ValueError صريح.
    ألفا إما حرفية تُنسخ كما كُتبت (.55 تبقى .55) أو مرجع توكن
    |@قسم.مفتاح فيُقرأ من التوكنات ويُتحقق أنه في [0,1]."""
    def repl(m):
        kind, section, key, alpha = m.groups()
        try:
            v = tokens[section][key]
        except (KeyError, TypeError):
            raise ValueError(
                f"placeholder توكن مجهول: {section}.{key}") from None
        if kind == "_RGBA":
            if alpha is None:
                raise ValueError(f"__DT_RGBA:{section}.{key} بلا ألفا")
            if alpha.startswith("@"):
                asec, akey = alpha[1:].split(".", 1)
                try:
                    alpha = _num(tokens[asec][akey], f"{asec}.{akey}",
                                 lo=0, hi=1)
                except (KeyError, TypeError):
                    raise ValueError(
                        f"placeholder ألفا مجهول: {asec}.{akey}") from None
            rgb = _expand_hex(v) if isinstance(v, str) else tuple(v[:3])
            return f"rgba({rgb[0]},{rgb[1]},{rgb[2]},{alpha})"
        if kind == "_PX":
            if isinstance(v, list):
                return " ".join(f"{x}px" for x in v)
            return f"{v}px"
        if isinstance(v, list):
            return ",".join(str(x) for x in v)
        return str(v)
    out = _PLACEHOLDER.sub(repl, text)
    if "__DT" in out:
        raise ValueError("placeholder توكن غير مملوء متبقٍّ في النص")
    return out
