#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Q2 design tokens معزولة: قراءة من الملف الواحد، رفض قيمة
فاسدة، تطابق الافتراضي مع القيم الموزعة سابقًا في الكابشن/الغراف.
تشغيل: python3 اختبارات-توكنات-تصميم-Q2.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import copy
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


dt = load("design_tokens_q2", "توكنات-تصميم-Q2.py")
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


def rejects(name, mutate):
    data = read_json(dt.TOKENS_PATH)
    mutate(data)
    try:
        dt.validate_design_tokens(data)
        check(name, False, "لم يُرفض")
    except ValueError as e:
        check(name, True, str(e)[:70])


# 1) قراءة من الملف الواحد
tok = dt.load_design_tokens()
check("يقرأ design-tokens.json الواحد بجانب الوحدة",
      dt.TOKENS_PATH.endswith("design-tokens.json")
      and os.path.isfile(dt.TOKENS_PATH) and tok["version"] == "design-tokens/1")

# 2) تطابق الافتراضي مع القائم سابقًا (إصلاح-صوت-وكابشن + CSS الغراف)
check("كابشن: فونت/حجم/ألوان/نصف قطر كما كان",
      tok["fonts"]["caption_family"] == "Almarai"
      and tok["fonts"]["caption_size_px"] == 44
      and tok["fonts"]["caption_min_size_px"] == 24
      and dt.hex_to_rgba(tok["colors"]["caption_text"]) == (255, 255, 255, 255)
      and dt.hex_to_rgba(tok["colors"]["caption_shock"]) == (255, 64, 64, 255)
      and tok["colors"]["caption_box_fill_rgba"] == [0, 0, 0, 165]
      and tok["radii"]["caption_box_px"] == 18)
check("هوامش آمنة وASS كما كانت",
      tok["safe_margins"] == {"caption_safe_top_px": 70,
                              "caption_safe_bottom_px": 60,
                              "ass_margin_l_px": 50, "ass_margin_r_px": 50,
                              "ass_margin_v_px": 180}
      and tok["caption"]["ass_primary_colour"] == "&H00FFFFFF"
      and tok["caption"]["ass_back_colour"] == "&HA0000000")
check("نسب كابشن كسور مطابقة حسابيًا للأصل",
      dt.ratio(tok, "default_cy_ratio") == 1010 / 1280
      and dt.ratio(tok, "box_width_ratio") == 620 / 720
      and dt.ratio(tok, "box_height_ratio") == 92 / 1280
      and tok["caption"]["candidate_scales"] == (1.0, 0.85, 0.72))
check("ألوان UI الغراف كما كانت",
      tok["colors"]["ui_accent"] == "#ffd43b"
      and tok["colors"]["ui_accent_2"] == "#e86a10"
      and tok["colors"]["ui_bg"] == "#14100c"
      and tok["colors"]["ui_panel"] == "#2c2318"
      and tok["colors"]["ui_muted"] == "#b8a888"
      and tok["radii"]["ui_card_px"] == 8)

# 3) رفض قيم فاسدة
rejects("يرفض لونًا فاسدًا",
        lambda d: d["colors"].__setitem__("caption_shock", "أحمر"))
rejects("يرفض هامش أمان سالبًا",
        lambda d: d["safe_margins"].__setitem__("caption_safe_top_px", -1))
rejects("يرفض قسمًا مفقودًا", lambda d: d.pop("radii"))
rejects("يرفض نسبة أكبر من 1",
        lambda d: d["caption"].__setitem__("box_width_ratio", [800, 720]))
rejects("يرفض accent hex/RGB غير متطابقين",
        lambda d: d["colors"].__setitem__("ui_accent_rgb", [1, 2, 3]))
rejects("يرفض لون ASS فاسدًا",
        lambda d: d["caption"].__setitem__("ass_back_colour", "أسود"))
with tempfile.TemporaryDirectory() as td:
    bad = os.path.join(td, "bad.json")
    open(bad, "w").write("{ليس json")
    try:
        dt.load_design_tokens(bad)
        check("يرفض ملف JSON فاسدًا", False)
    except ValueError:
        check("يرفض ملف JSON فاسدًا", True)

# 4) الربط الفعلي: وحدة الكابشن تقرأ نفس الملف وافتراضياتها مطابقة
cap = load("caption_q2", "إصلاح-صوت-وكابشن.py")
import inspect
sig = inspect.signature(cap.solve_caption_layer_positions)
check("حلّال الكابشن: افتراضيات من التوكنات مطابقة للقائم",
      sig.parameters["width"].default == 720
      and sig.parameters["height"].default == 1280
      and sig.parameters["default_cy_ratio"].default == 1010 / 1280
      and sig.parameters["safe_top"].default == 70
      and sig.parameters["safe_bottom"].default == 60
      and cap.TOKENS["colors"] == tok["colors"])
placed = cap.solve_caption_layer_positions(
    [{"text": "اختبار", "start": 0.0, "end": 1.0}], [])
check("حلّال الكابشن يعمل بلا عوائق كما قبل",
      # شبكة مسح 20px من safe_top: أقرب cy للافتراضي 1010 هو 1016
      placed[0]["box"] == [50, 970, 620, 92]
      and placed[0]["overlap_px"] == 0, str(placed[0]["box"]))
with tempfile.TemporaryDirectory() as td:
    ev = [{**placed[0], "shock": True}]
    ass, srt = os.path.join(td, "a.ass"), os.path.join(td, "a.srt")
    cap.write_caption_sidecars(ev, ass, srt)
    style = [ln for ln in open(ass, encoding="utf-8")
             if ln.startswith("Style:")][0].strip()
    check("سطر ASS مطابق حرفيًا للقائم سابقًا",
          style == "Style: Default,Almarai,44,&H00FFFFFF,&H00000000,"
                   "&HA0000000,-1,2,50,50,180,1", style)
    pngs = cap.render_caption_layer_pngs(ev, td)
    from PIL import Image
    img = Image.open(pngs[0])
    check("PNG كابشن بمقاس الصندوق وخلفية التوكن",
          img.size == (620, 92) and img.getpixel((2, 46))[3] > 0)

# 5) الربط الفعلي: CSS الغراف من التوكنات بلا placeholders متبقية
graph = load("graph_q2", "سحب-قص-وغراف.py")
check("CSS الغراف مملوء من التوكنات",
      "__ACCENT__" not in graph._UI_SNIPPET
      and "#ffd43b" in graph._UI_SNIPPET
      and "rgba(255,212,59,.55)" in graph._UI_SNIPPET
      and "border-radius:8px" in graph._UI_SNIPPET
      and "font-size:10px" in graph._UI_SNIPPET)

print(f"\n{sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
