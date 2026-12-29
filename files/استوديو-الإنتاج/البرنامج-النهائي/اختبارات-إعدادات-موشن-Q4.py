#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Q4 motion-config معزولة: قراءة من الملف الواحد، رفض قيمة
فاسدة وlinear غير مبرر، تطابق الافتراضي مع القائم (كي فريمات/غراف/
senior_motion).
تشغيل: python3 اختبارات-إعدادات-موشن-Q4.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import inspect
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


mc = load("motion_config_q4", os.path.join(HERE, "إعدادات-موشن-Q4.py"))
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


def rejects(name, mutate):
    data = read_json(mc.CONFIG_PATH)
    mutate(data)
    try:
        mc.validate_motion_config(data)
        check(name, False, "لم يُرفض")
    except ValueError as e:
        check(name, True, str(e)[:80])


# 1) قراءة من الملف الواحد + لا linear افتراضيًا
cfg = mc.load_motion_config()
check("يقرأ motion-config.json الواحد بجانب الوحدة",
      mc.CONFIG_PATH.endswith("motion-config.json")
      and os.path.isfile(mc.CONFIG_PATH)
      and cfg["version"] == "motion-config/1")
check("لا عنصر افتراضي linear",
      all(el.get("easing") != "linear" and el.get("interp") != "linear"
          for el in cfg["elements"].values())
      and cfg["policy"]["linear_banned_by_default"] is True)

# 2) تطابق الافتراضي مع القائم سابقًا
check("كي فريمات/غراف: ease_in_out وbezier ومقابض كما كانت",
      cfg["elements"]["keyframe_camera"]["easing"] == "ease_in_out"
      and cfg["elements"]["graph_curve"] == {
          "interp": "bezier", "easing": "ease_in_out",
          "duration_s": None, "duration_source": "curve_points"}
      and cfg["ease_handles"]["ease_in_out"] == (0.42, -0.42)
      and cfg["ease_handles"]["ease_out"] == (0.0, -0.58)
      and cfg["ease_handles"]["ease_in"] == (0.42, 0.0)
      and cfg["elements"]["graph_series"]["fps"] == 24)
doc = cfg["elements"]["documentary_preset"]
check("preset وثائقي كما كان (push/drift/fade)",
      (doc["push"], doc["drift_x_px"], doc["drift_y_px"],
       doc["fade_in_s"], doc["fade_out_s"]) == (0.08, 24.0, -10.0, 0.0, 0.0))
senior_expected = {
    "camera_push": "ease_inout_sine", "camera_pan": "ease_inout_quart",
    "title_word": "ease_out_cubic", "title_pop": "ease_out_back",
    "transition": "ease_inout_cubic", "shock_hit": "ease_out_expo",
    "reveal": "anticipate"}
check("عناصر senior_motion كما كانت + حد كاميرا 0.4ث",
      {k: cfg["elements"][k]["easing"] for k in senior_expected}
      == senior_expected
      and cfg["elements"]["camera_push"]["min_duration_s"] == 0.4)

# 3) رفض فاسد وlinear غير مبرر؛ وقبول linear بمبرر موثق
rejects("يرفض linear بلا مبرر في عنصر",
        lambda d: d["elements"]["transition"].__setitem__("easing", "linear"))
rejects("يرفض linear بمبرر قصير",
        lambda d: d["elements"]["transition"].update(
            easing="linear", justification="هيك"))
rejects("يرفض interp linear بلا مبرر",
        lambda d: d["elements"]["graph_curve"].__setitem__("interp", "linear"))
rejects("يرفض easing مجهولًا",
        lambda d: d["elements"]["reveal"].__setitem__("easing", "bouncy_x"))
rejects("يرفض مدة سالبة",
        lambda d: d["elements"]["transition"].__setitem__("duration_s", -1))
rejects("يرفض إلغاء سياسة حظر linear",
        lambda d: d["policy"].__setitem__("linear_banned_by_default", False))
rejects("يرفض عنصرًا مفقودًا", lambda d: d["elements"].pop("shock_hit"))
data = read_json(mc.CONFIG_PATH)
data["elements"]["transition"].update(
    easing="linear", justification="مؤشر ميكانيكي مقصود بسرعة ثابتة")
ok_cfg = mc.validate_motion_config(data)
check("يقبل linear بمبرر موثق صريح",
      ok_cfg["elements"]["transition"]["easing"] == "linear")
with tempfile.TemporaryDirectory() as td:
    bad = os.path.join(td, "bad.json")
    open(bad, "w").write("{ليس json")
    try:
        mc.load_motion_config(bad)
        check("يرفض ملف JSON فاسدًا", False)
    except ValueError:
        check("يرفض ملف JSON فاسدًا", True)

# 4) الربط الفعلي: كي فريمات
motion = load("motion_q4", os.path.join(HERE, "تحسين-موشن-وكاش.py"))
check("DEFAULT_EASE من الملف ومطابق للقائم",
      motion.DEFAULT_EASE == "ease_in_out"
      and inspect.signature(motion.graph_series).parameters["fps"].default == 24
      and inspect.signature(motion.documentary_preset)
      .parameters["push"].default == 0.08)
kfs = motion.validate_keyframes([{"t": 0, "x": 0}, {"t": 2, "x": 10}])
check("كي فريم بلا ease يأخذ ease_in_out كما قبل",
      all(k["ease"] == "ease_in_out" for k in kfs)
      and motion.sample_keyframes(kfs, 1.0)["x"] == 5.0)
try:
    motion.validate_keyframes(
        [{"t": 0, "ease": "linear", "linear_justification": "هيك"},
         {"t": 1}])
    check("كي فريم linear بمبرر قصير يُرفض", False)
except ValueError:
    check("كي فريم linear بمبرر قصير يُرفض", True)
kfs2 = motion.validate_keyframes(
    [{"t": 0, "ease": "linear",
      "linear_justification": "سرعة ثابتة مقصودة لمؤشر"}, {"t": 1}])
check("كي فريم linear بمبرر موثق يمر ويُحفظ المبرر",
      kfs2[0]["linear_justification"] == "سرعة ثابتة مقصودة لمؤشر")

# 5) الربط الفعلي: غراف
graph = load("graph_q4", os.path.join(HERE, "سحب-قص-وغراف.py"))
curve = graph.validate_curve(
    {"property": "x", "points": [{"t": 0, "value": 0},
                                 {"t": 2, "value": 10}]})
check("منحنى بلا interp يأخذ bezier كما قبل",
      all(p["interp"] == "bezier" for p in curve["points"])
      and graph._EASE_HANDLES["ease_in_out"] == (0.42, -0.42)
      and inspect.signature(graph.ease_curve).parameters["kind"].default
      == "ease_in_out")
try:
    graph.ease_curve("x", 0, 1, 0, 1, "linear", justification="هيك")
    check("ease_curve linear بمبرر قصير يُرفض", False)
except ValueError:
    check("ease_curve linear بمبرر قصير يُرفض", True)
check("ease_curve الافتراضي يعمل كما قبل",
      graph.evaluate_curve(graph.ease_curve("x", 0, 2, 0, 10), 1.0) == 5.0)

# 6) الربط الفعلي: senior_motion يقرأ نفس الملف
senior_path = os.path.normpath(os.path.join(
    HERE, "..", "تحسين-مكتبة", "ج", "senior_motion.py"))
sm = load("senior_motion_q4", senior_path)
check("senior_motion DEFAULT_EASING من الملف ومطابق للقائم",
      sm.DEFAULT_EASING == senior_expected
      and sm.MIN_CAMERA_DURATION_S == 0.4
      and os.path.samefile(sm.MOTION_CONFIG_PATH, mc.CONFIG_PATH))

print(f"\n{sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
