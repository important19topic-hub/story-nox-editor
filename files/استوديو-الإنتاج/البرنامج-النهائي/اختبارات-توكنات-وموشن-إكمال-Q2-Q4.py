#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات إكمال Q2/Q4 معزولة: القيم المتفرقة سابقًا (واجهة-prompt07،
PROP_COLORS/طبقة الغراف، تمديد-وجلد، HTML برنامج.py، تحرير-دقيق،
مميزات/وحدة-متقدم، سكوب، سحب-قص) تأتي من design-tokens.json الواحد،
ومدد الموشن (graph_layer/image_clip/ui_toast/fps) من motion-config.json
الواحد، وتغيير التوكن/الكونفيج يغيّر الناتج، والافتراضي مطابق للقائم
حرفيًا. مدد caller تبقى null بلا رقم مخترع.
تشغيل: python3 اختبارات-توكنات-وموشن-إكمال-Q2-Q4.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import copy
import hashlib
import importlib.util
import inspect
import json
import os
import re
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


results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


dt = load("design_tokens_q2", "توكنات-تصميم-Q2.py")
mc = load("motion_config_q4", "إعدادات-موشن-Q4.py")
tok = dt.load_design_tokens()
cfg = mc.load_motion_config()

# 1) التوكنات/الكونفيج الموسّعة صارمة التحقق
check("أقسام ui/graph_layer/scope موجودة ومُتحقق منها",
      tok["ui"]["clip_video"] == "#2b6cb0"
      and tok["graph_layer"]["prop_colors"]["x"] == [64, 196, 255]
      and tok["scope"]["bg_rgb"] == [18, 18, 22])
for name, mutate in (
        ("يرفض لون ui فاسدًا",
         lambda d: d["ui"].__setitem__("clip_video", "أزرق")),
        ("يرفض prop_color ناقصًا",
         lambda d: d["graph_layer"]["prop_colors"].pop("speed")),
        ("يرفض مفتاح توكن مجهولًا",
         lambda d: d["spacing"].__setitem__("bogus", 3)),
        ("يرفض scope rgb خارج 255",
         lambda d: d["scope"].__setitem__("bg_rgb", [0, 0, 999]))):
    data = read_json(dt.TOKENS_PATH)
    mutate(data)
    try:
        dt.validate_design_tokens(data)
        check(name, False, "لم يُرفض")
    except ValueError:
        check(name, True)
check("عناصر موشن جديدة بمدد القائم حرفيًا",
      cfg["elements"]["graph_layer"]["duration_s"] == 4.0
      and cfg["elements"]["graph_layer"]["fps"] == 24
      and cfg["elements"]["image_clip"]["duration_s"] == 3.0
      and cfg["elements"]["ui_toast"]["duration_s"] == 6.0
      and cfg["elements"]["motion_render"]["fps"] == 24
      and cfg["elements"]["motion_keyframes_export"]["fps"] == 12)
check("مدد caller تبقى null بلا اختراع + resolve_duration",
      cfg["elements"]["transition"]["duration_s"] is None
      and mc.resolve_duration(cfg, "transition") is None
      and mc.resolve_duration(cfg, "transition", 0.8) == 0.8
      and mc.resolve_duration(cfg, "ui_toast") == 6.0
      and mc.resolve_duration(cfg, "ui_toast", 2.0) == 2.0)
try:
    dt.fill_placeholders("__DT:ui.nope__", tok)
    check("placeholder مجهول يُرفض", False)
except ValueError:
    check("placeholder مجهول يُرفض", True)
check("fill_placeholders ألفا حرفية وpx",
      dt.fill_placeholders("__DT_RGBA:ui.black|.45__ __DT_PX:radii.ui_card_px__",
                           tok) == "rgba(0,0,0,.45) 8px"
      and mc.fill_placeholders("__MC_MS:ui_toast__", cfg) == "6000")

# 2) واجهة-prompt07: افتراضي مطابق + تغيير توكن/مدة يغيّر الناتج
p07 = load("p07_q24", "واجهة-prompt07.py")
check("prompt07 افتراضي كما كان (ألوان/toast 6000)",
      "#ffd43b" in p07._CSS and "#5c1616" in p07._CSS
      and "6000" in p07._JS and "__DT" not in p07._CSS + p07._JS)
tok2 = copy.deepcopy(tok)
tok2["ui"]["error_bg"] = "#123456"
cfg2 = copy.deepcopy(cfg)
cfg2["elements"]["ui_toast"]["duration_s"] = 9.0
css2, _, js2 = p07._render_p07(tok2, cfg2)
check("prompt07 تغيير التوكن والمدة يغيّر الناتج",
      "#123456" in css2 and "#5c1616" not in css2 and "9000" in js2)

# 3) تمديد-وجلد
ext = load("extend_q24", "تمديد-وجلد.py")
check("تمديد افتراضي كما كان",
      "background:#14100c;color:#ffd43b" in ext.ui_snippet())
tok2 = copy.deepcopy(tok)
tok2["colors"]["ui_accent"] = "#00ff00"
tok2["colors"]["ui_accent_rgb"] = [0, 255, 0]
check("تمديد تغيير accent يغيّر الناتج",
      "#00ff00" in ext.ui_snippet(tok2)
      and "#ffd43b" not in ext.ui_snippet(tok2))

# 4) PROP_COLORS + طبقة الغراف + مدة/fps
iso = load("iso_q24", "محاولات-وغراف-معزول.py")
check("PROP_COLORS من التوكنات ومطابقة للقائم",
      iso.PROP_COLORS == {"x": (64, 196, 255), "y": (255, 176, 64),
                          "scale": (120, 255, 170),
                          "opacity": (255, 110, 180),
                          "speed": (190, 150, 255)})
sig = inspect.signature(iso.render_graph_layer)
check("render_graph_layer مدة/fps من motion-config",
      sig.parameters["duration"].default == 4.0
      and sig.parameters["fps"].default == 24)
curves = iso.normalize_curves(
    {"x": {"property": "x",
           "points": [{"t": 0, "value": 0}, {"t": 4, "value": 80}]}})
img1 = iso._draw_layer_frame(curves, 1.0, 4.0, 540, 960, [])
tok2 = copy.deepcopy(tok)
tok2["graph_layer"]["prop_colors"]["x"] = [1, 2, 3]
img2 = iso._draw_layer_frame(curves, 1.0, 4.0, 540, 960, [], tokens=tok2)
check("طبقة الغراف تغيير prop_color يغيّر البكسلات",
      hashlib.sha256(img1.tobytes()).hexdigest()
      != hashlib.sha256(img2.tobytes()).hexdigest())

# 5) تحرير-دقيق + مميزات + وحدة-متقدم
fine = load("fine_q24", "تحرير-دقيق-وحفظ.py")
check("تحرير-دقيق افتراضي كما كان",
      "background:#211a13" in fine.fine_edit_js())
tok2 = copy.deepcopy(tok)
tok2["ui"]["card"] = "#abcdef"
check("تحرير-دقيق تغيير card يغيّر الناتج",
      "#abcdef" in fine.fine_edit_js(tok2))
feat = load("feat_q24", "مميزات-تحرير.py")
adv = load("adv_q24", "وحدة-تحرير-متقدم.py")
check("مميزات/متقدم outline accent من التوكنات بلا placeholder",
      "2px dashed #ffd43b" in feat.DRAG_JS_FIXED
      and "2px dashed #ffd43b" in adv.HTML_JS_SNIPPET
      and "__DT" not in feat.DRAG_JS_FIXED + adv.HTML_JS_SNIPPET)
check("image_duration الافتراضي من motion-config = 3.0",
      inspect.signature(adv.add_clip_from_file)
      .parameters["image_duration"].default == 3.0)

# 6) سحب-قص-وغراف: باقي rgba/font + fps
trim = load("trim_q24", "سحب-قص-وغراف.py")
check("سحب-قص snippet افتراضي كما كان بلا placeholder",
      "rgba(255,255,255,.5)" in trim._UI_SNIPPET
      and "__DT" not in trim._UI_SNIPPET)
tok2 = copy.deepcopy(tok)
tok2["colors"]["ui_text_on_panel"] = "#010203"
check("سحب-قص تغيير لون النص يغيّر rgba الناتج",
      "rgba(1,2,3,.5)" in trim._apply_design_tokens(
          "#graphSvg .ghandle{stroke:__DT_RGBA:colors.ui_text_on_panel|.5__}",
          tok2))
check("sample_series/to_motion fps من motion-config",
      inspect.signature(trim.sample_series).parameters["fps"].default == 24
      and inspect.signature(trim.to_motion_keyframes)
      .parameters["fps"].default == 12)

# 7) سكوب PNG
scope = load("scope_q24", "تلوين-حر-وسكوب.py")
data = {"histogram": {c: {"bins16_mean_pct": [1] * 16,
                          "bins16_peak_pct": [2] * 16} for c in "rgb"},
        "waveform": {"columns": 4, "peak_envelope_max": [200] * 4,
                     "peak_envelope_min": [50] * 4,
                     "mean_profile": [128] * 4},
        "hue_distribution36": {"bins_mean_pct": [1] * 36,
                               "dominant_hue_deg": 10, "dominant_pct": 5},
        "vectorscope": {"sat_mean_by_hue": [0.5] * 36,
                        "sat_peak_by_hue": [0.8] * 36,
                        "chroma_offset": 0.1},
        "frames_sampled": 3, "sample_size": "320x568",
        "clip_white_pct": {"mean": 1, "peak": 2},
        "clip_black_pct": {"mean": 1, "peak": 2},
        "saturation": {"mean": {"mean": 0.5},
                       "high_pct_gt_0.9": {"mean": 0}},
        "alerts": []}
with tempfile.TemporaryDirectory() as td:
    p1, p2 = os.path.join(td, "a.png"), os.path.join(td, "b.png")
    scope.render_scopes_png(data, p1)
    tok2 = copy.deepcopy(tok)
    tok2["scope"]["bg_rgb"] = [200, 0, 0]
    scope.render_scopes_png(data, p2, tokens=tok2)
    from PIL import Image
    check("سكوب افتراضي كما كان + تغيير bg يغيّر البكسل",
          Image.open(p1).getpixel((0, 0)) == (18, 18, 22)
          and Image.open(p2).getpixel((0, 0)) == (200, 0, 0))

# 8) موشن: fps رندر + resolve في graph_series + senior
motion = load("motion_q24", "تحسين-موشن-وكاش.py")
check("render fps الافتراضي من motion-config = 24",
      inspect.signature(motion.render_motion).parameters["fps"].default == 24
      and inspect.signature(motion.render_parallax)
      .parameters["fps"].default == 24)
kfs = motion.validate_keyframes([{"t": 0, "x": 0}, {"t": 2, "x": 10}])
check("graph_series بلا مدة = آخر كي فريم كما كان",
      motion.graph_series(kfs)["duration"] == 2.0
      and motion.graph_series(kfs, duration=3.0)["duration"] == 3.0)
per = load("perclip_q24", "غراف-لكل-كليب.py")
check("غراف-لكل-كليب fps الدفع من motion-config = 24.0",
      inspect.signature(per.segmented_push_clips)
      .parameters["fps"].default == 24.0)
senior_path = os.path.normpath(os.path.join(
    HERE, "..", "تحسين-مكتبة", "ج", "senior_motion.py"))
sm = load("senior_q24", senior_path)
check("senior DEFAULT_DURATIONS null من الكونفيج + resolve",
      all(v is None for v in sm.DEFAULT_DURATIONS.values())
      and sm.resolve_duration("transition") is None
      and sm.resolve_duration("transition", 0.5) == 0.5)

# 9) برنامج.py HTML كامل بلا placeholder وبألوان التوكنات.
# لا طول دقيق: طبقات الواجهة (مزدوج/مزامنة/Glass/صفحات) تنمو بلا كسر
# التوكنات، فالطول الحرفي هشّ. البديل بنيوي أقوى: كل طبقة بعلاماتها
# + حد أدنى طول فوق حجم ما قبل الطبقات (87718) بهامش يثبت عدم الاقتطاع
# ولا يربط الاختبار بكل بايت مضاف لاحقًا.
prog = load("prog_q24", "برنامج.py")
_html = prog.HTML
check("HTML برنامج.py بلا placeholder وبقيم التوكنات الافتراضية",
      "__DT" not in _html and "__MC" not in _html
      and "background:#14100c" in _html
      and ".video{background:#2b6cb0}" in _html, f"len={len(_html)}")
check("HTML غير مقتطع: doctype/إغلاق + طول فوق حد الطبقات الكاملة",
      _html.startswith("<!DOCTYPE html>") and "</html>" in _html
      and len(_html) >= 150000, f"len={len(_html)}")
check("HTML تايملاين مزدوج: Overview فوق مسطرة فوق تفصيلي وplayhead واحد",
      _html.count('id="dualTl"') >= 1
      and _html.count('id="playhead"') == 1
      and _html.index('id="tlOverview"') < _html.index('id="ruler"')
      < _html.index('id="tlDetail"'))
check("HTML مزامنة تايملاين<->فيديو حاضرة (منطق/scrub/shuttle/حلقة)",
      all(s in _html for s in ("__TIMELINE_SYNC__", "TimelineSyncLogic",
                               "syncPlayhead", "shuttleNext", "loopWrap",
                               "followDelta")))
check("HTML فصل صوت عن صورة: موجة ومسارات صوت وربط/فك ربط",
      all(s in _html for s in ("waveLane", "/api/waveform", "clip.audio",
                               "labelTracks", "link_id", "unlink")))
check("HTML Glass 3D وpreset الموشن العمودي حاضران",
      all(s in _html for s in ("__GLASS_3D_MOTION__", "--rz-glass",
                               "backdrop-filter:blur(18px)",
                               "Preset موشن عمودي", "rzMotionStyleBtn")))
check("HTML صفحات Media..Deliver الثمانية وتايملاين في كل صفحة",
      "__RESOLVE_UI__" in _html and "rzPageBar" in _html
      and "rzSwitchPage" in _html
      and all(f"'{p}'" in _html for p in
              ("media", "photo", "cut", "edit", "fusion", "color",
               "fairlight", "deliver"))
      and all(n in _html for n in
              ("Media", "Photo", "Cut", "Edit", "Fusion", "Color",
               "Fairlight", "Deliver"))
      and _html.count("timeline:[") == 8)


# 10) باقي قيم prompt07/تمديد/طبقة الغراف: لا حرفي مكرر + استهلاك فعلي
def _strip_dt(s):
    return re.sub(r"__DT(?:_PX|_RGBA)?:[a-z_]+\.[a-z0-9_]+"
                  r"(?:\|@[a-z_]+\.[a-z0-9_]+)?__", "", s)


_css_raw = _strip_dt(p07._CSS_RAW)
_ext_raw = _strip_dt(ext._UI_SNIPPET)
check("prompt07 CSS الخام بلا hex/px/opacity/z-index حرفية خارج التوكنات",
      not re.search(r"#[0-9a-fA-F]{3,8}\b|\d+(?:\.\d+)?px|"
                    r"opacity:\.?\d|z-index:\d|max-width:\d", _css_raw),
      str(re.findall(r"\d+(?:\.\d+)?px|opacity:\.?\d|z-index:\d",
                     _css_raw)))
check("تمديد snippet الخام بلا hex/px/z-index حرفية خارج التوكنات",
      not re.search(r"#[0-9a-fA-F]{3,8}\b|\d+(?:\.\d+)?px|z-index:\d",
                    _ext_raw))
check("لا ألفا حرفية في placeholder (مرجع توكن فقط) في النطاق",
      not re.search(r"__DT_RGBA:[^_]*\|[0-9.]",
                    p07._CSS_RAW + p07._JS_RAW + ext._UI_SNIPPET))
check("prompt07 JS بلا إزاحات/94px حرفية مكررة",
      all(s not in p07._JS_RAW for s in
          ("94px", "clientX+14", "innerWidth-140", "clientY-150",
           "cv.height-8", 'width="640"', 'height="160"')))
check("تمديد JS بلا إزاحات tip/عتبة سناب/حد عرض حرفية",
      all(s not in ext._UI_SNIPPET for s in
          ("clientX+12", "clientY-34", "snapThreshold:8/", "viewDur*100,0.5")))
_iso_src = open(os.path.join(HERE, "محاولات-وغراف-معزول.py"),
                encoding="utf-8").read()
check("طبقة الغراف بلا هندسة حرفية مكررة (مرجع/نسب/حواف/دبابيس)",
      all(s not in _iso_src for s in
          ("720.0", "1280.0", "height * 0.42", "r * 1.9", "r * 0.35",
           "del trail[:-14]", "width * 0.06", "height * 0.80",
           "[x0 - 10", "y0 - 22", "[kx - 5", "y1 - 18")))
check("افتراضي النطاق كما كان بصريًا (ألفا/حدود/breakpoint/94px)",
      "opacity:0.55" in p07._CSS and "rgba(0,0,0,0.45)" in p07._CSS
      and "border:1px solid" in p07._CSS and "max-width:850px" in p07._CSS
      and "max-width:80vw" in p07._CSS and "94px" in p07._JS
      and "width:2px" in ext.ui_snippet())
tok2 = copy.deepcopy(tok)
tok2["ui"]["wave_lane_alpha"] = 0.25
tok2["ui"]["black_overlay_alpha"] = 0.75
tok2["spacing"]["ui_border_width_px"] = 3
tok2["spacing"]["ui_p07_breakpoint_px"] = 700
tok2["ui"]["toast_z_index"] = 42
tok2["spacing"]["ui_ruler_margin_px"] = 50
tok2["spacing"]["ui_hover_offset_x_px"] = 20
css3, _, js3 = p07._render_p07(tok2, cfg)
check("prompt07 تغيير ألفا/حد/breakpoint/z/إزاحات يغيّر الناتج",
      "opacity:0.25" in css3 and "rgba(0,0,0,0.75)" in css3
      and "border:3px solid" in css3 and "max-width:700px" in css3
      and "z-index:42" in css3 and "50px" in js3 and "clientX+20" in js3)
tok2 = copy.deepcopy(tok)
tok2["spacing"]["ui_extend_tip_offset_x_px"] = 30
tok2["spacing"]["ui_extend_snap_line_width_px"] = 5
tok2["ui"]["extend_min_clip_width_pct"] = 1.5
tok2["ui"]["extend_tip_z_index"] = 77
_ext3 = ext.ui_snippet(tok2)
check("تمديد تغيير إزاحة/خط سناب/حد عرض/z يغيّر الناتج",
      "clientX+30" in _ext3 and "width:5px" in _ext3
      and "viewDur*100,1.5" in _ext3 and "z-index:77" in _ext3)
tok2 = copy.deepcopy(tok)
tok2["graph_layer"]["panel_inset_x_px"] = 40
tok2["graph_layer"]["keyframe_radius_px"] = 12
img3 = iso._draw_layer_frame(curves, 1.0, 4.0, 540, 960, [], tokens=tok2)
check("طبقة الغراف تغيير حواف اللوحة/نصف قطر الدبوس يغيّر البكسلات",
      hashlib.sha256(img1.tobytes()).hexdigest()
      != hashlib.sha256(img3.tobytes()).hexdigest())
for name, mutate in (
        ("يرفض ألفا ui فوق 1",
         lambda d: d["ui"].__setitem__("wave_lane_alpha", 1.5)),
        ("يرفض z-index سالبًا",
         lambda d: d["ui"].__setitem__("toast_z_index", -1)),
        ("يرفض نسبة غراف صفرًا",
         lambda d: d["graph_layer"].__setitem__("plot_pad_ratio", 0)),
        ("يرفض مفتاح ui مجهولًا غير لوني",
         lambda d: d["ui"].__setitem__("bogus", "x"))):
    data = read_json(dt.TOKENS_PATH)
    mutate(data)
    try:
        dt.validate_design_tokens(data)
        check(name, False, "لم يُرفض")
    except ValueError:
        check(name, True)
try:
    dt.fill_placeholders("__DT_RGBA:ui.black|@ui.nope__", tok)
    check("مرجع ألفا مجهول يُرفض", False)
except ValueError:
    check("مرجع ألفا مجهول يُرفض", True)
check("مرجع ألفا من التوكنات يُملأ",
      dt.fill_placeholders("__DT_RGBA:ui.black|@ui.black_overlay_alpha__",
                           tok) == "rgba(0,0,0,0.45)")

print(f"\n{sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
