#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Q6 زوم وكاميرا: رفض بلا سبب، رفض تجاوز السرعة، قبول
المسبب ضمن الحد، easing إلزامي، Ken Burns نحو الموضوع، سجل مقروء،
ومحوّلات المسارات القائمة (موشن/غراف/Auto Frame/push_last).
تشغيل: python3 اختبارات-زوم-وكاميرا-Q6.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "q6", os.path.join(HERE, "زوم-وكاميرا-Q6.py"))
q6 = importlib.util.module_from_spec(spec)
sys.modules["q6"] = q6
spec.loader.exec_module(q6)

results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


def codes(report):
    return [v["code"] for v in report["violations"]]


BASE = {"id": "m1", "kind": "zoom", "start": 0, "duration": 4,
        "scale_from": 1.0, "scale_to": 1.15, "easing": "ease_in_out",
        "reason_code": "emphasize_face",
        "reason_detail": "اقتراب بطيء على وجه الراوي عند الجملة الصادمة"}

# 1) مسبب ضمن الحد يُقبل (ذروة ln1.15/4*1.875 ≈ 6.55%/ث ≤ 10)
r = q6.check_moves([BASE])
check("مسبب ضمن الحد مقبول", r["ok"], str(r["moves"][0]["peak_scale_rate_pct_s"]))
check("ذروة المعدل محسوبة لا متوسط فقط",
      6.4 < r["moves"][0]["peak_scale_rate_pct_s"] < 6.7
      and r["moves"][0]["avg_scale_rate_pct_s"] < 3.6,
      f"avg={r['moves'][0]['avg_scale_rate_pct_s']} "
      f"peak={r['moves'][0]['peak_scale_rate_pct_s']}")

# 2) بلا سبب يُرفض قبل الرندر (كود وتفصيل كلٌّ وحده)
for label, mod in (("بلا reason_code", {"reason_code": None}),
                   ("بلا reason_detail", {"reason_detail": None}),
                   ("سبب خارج المفردات", {"reason_code": "لأنه حلو"})):
    mv = {**BASE, **mod}
    r = q6.check_moves([mv])
    check(f"رفض {label}", not r["ok"] and any(
        c.startswith(("missing_reason", "unknown_reason")) for c in codes(r)),
        str(codes(r)))
try:
    q6.assert_pre_render([{**BASE, "reason_code": None,
                           "reason_detail": None}])
    check("assert_pre_render يرفع بلا سبب", False)
except q6.Q6Rejected as e:
    check("assert_pre_render يرفع بلا سبب",
          "missing_reason_code" in codes(e.report), str(e)[:90])
# سبب بالعربية من المفردات يُطبع
r = q6.check_moves([{**BASE, "reason_code": "إبراز وجه"}])
check("reason_code عربي يُطبع", r["ok"]
      and r["moves"][0]["reason_code"] == "emphasize_face")

# 3) تجاوز السرعة يُرفض؛ طلب أسلوبي موثق وحده يقبله
whip = {**BASE, "duration": 0.5, "scale_to": 2.0}
r = q6.check_moves([whip])
check("whip-zoom مرفوض بالسقف", not r["ok"]
      and "scale_rate_exceeded" in codes(r),
      f"peak={r['moves'][0]['peak_scale_rate_pct_s']}%/ث")
r = q6.check_moves([{**whip, "exceptions": {"speed": "طلب أسلوبي"}}])
check("استثناء سرعة نصي غير مهيكل لا يكفي", not r["ok"])
r = q6.check_moves([{**whip, "exceptions": {"speed": {
    "stylistic": True, "note": "طلب صريح: زوم صادم عند كشف الباب"}}}])
check("طلب أسلوبي موثق يقبل التجاوز ويُسجل", r["ok"]
      and r["moves"][0]["exceptions_used"][0]["type"] == "speed")
# سقف قابل للضبط: نفس الحركة المقبولة تُرفض بسقف 5
r = q6.check_moves([BASE], q6.Q6Config(max_scale_rate_pct_per_sec=5.0))
check("السقف قابل للضبط", not r["ok"]
      and "scale_rate_exceeded" in codes(r))
# بان سريع يُرفض بسقف البان
r = q6.check_moves([{**BASE, "kind": "pan", "scale_to": 1.0,
                     "duration": 1.0, "pan_from": [0.2, 0.5],
                     "pan_to": [0.8, 0.5],
                     "reason_code": "follow_action"}])
check("بان سريع مرفوض", not r["ok"] and "pan_rate_exceeded" in codes(r),
      f"peak={r['moves'][0]['peak_pan_rate_pct_s']}%/ث")

# 4) easing إلزامي: linear/snap/hold/غائب مرفوضة، استثناء موثق يقبل
for ease in ("linear", "snap", "hold", None):
    r = q6.check_moves([{**BASE, "easing": ease}])
    check(f"easing={ease} مرفوض", not r["ok"] and any(
        c in ("forbidden_easing", "missing_easing") for c in codes(r)),
        str(codes(r)))
r = q6.check_moves([{**BASE, "easing": "linear", "exceptions": {
    "easing": "محاكاة كاميرا مراقبة ثابتة السرعة بقصد موثق"}}])
check("linear باستثناء موثق مقبول ومسجل", r["ok"]
      and r["moves"][0]["exceptions_used"][0]["type"] == "easing")
r = q6.check_moves([{**BASE, "duration": 0}])
check("مدة صفرية مع تغيّر = snap مرفوض", not r["ok"])

# 5) Ken Burns: نحو الموضوع مقبول، بعيدًا عنه مرفوض، بلا موضوع مرفوض
kb = q6.ken_burns_move([0.7, 0.4], 6, zoom_pct=12,
                       reason_detail="اقتراب على الباب في الصورة الثابتة")
r = q6.check_moves(kb)
check("Ken Burns نحو الموضوع مقبول", r["ok"]
      and r["moves"][0]["ken_burns"]["toward_subject"], str(codes(r)))
away = [{**kb[0], "scale_from": 1.12, "scale_to": 1.0,
         "pan_from": [0.7, 0.4], "pan_to": [0.5, 0.5]}]
r = q6.check_moves(away)
check("Ken Burns بعيدًا عن الموضوع مرفوض", not r["ok"]
      and "ken_burns_away_from_subject" in codes(r))
r = q6.check_moves([{**away[0], "exceptions": {
    "ken_burns_reverse": "عكس مقصود: انسحاب لكشف الغرفة كاملة"}}])
check("عكس Ken Burns موثق مقبول", r["ok"])
r = q6.check_moves([{**kb[0], "subject": None}])
check("Ken Burns بلا subject مرفوض", not r["ok"]
      and "ken_burns_subject_missing" in codes(r))

# 6) سجل قابل للقراءة: نص + JSON
report = q6.check_moves([BASE, whip])
log = q6.format_log(report)
check("سجل نصي فيه السبب والمعدل والحكم",
      "إبراز وجه" in log and "ذروة" in log and "مرفوضة" in log
      and "scale_rate_exceeded" in log)
with tempfile.TemporaryDirectory() as td:
    paths = q6.write_log(report, os.path.join(td, "سجل-Q6.txt"))
    ok = os.path.exists(paths["txt"]) and os.path.exists(paths["json"])
    data = read_json(paths["json"])
    check("write_log يكتب txt+json قابلين للقراءة",
          ok and data["moves"][0]["reason_code"] == "emphasize_face"
          and "سجل حركات" in open(paths["txt"], encoding="utf-8").read())

# 7) محوّل كي فريمات الموشن (تحسين-موشن-وكاش)
kfs = [{"t": 0, "x": 0, "y": 0, "scale": 1.0, "ease": "ease_in_out"},
       {"t": 4, "x": 36, "y": 0, "scale": 1.15, "ease": "ease_in_out"}]
r = q6.validate_motion_keyframes_pre_render(
    kfs, width=720, height=1280, reason_code="emphasize_subject",
    reason_detail="دفع وثائقي بطيء نحو الراوي")
check("كي فريمات موشن مسببة ضمن الحد مقبولة", r["ok"],
      str(r["moves"][0]["peak_scale_rate_pct_s"]))
try:
    q6.validate_motion_keyframes_pre_render(kfs, width=720, height=1280)
    check("كي فريمات موشن بلا سبب مرفوضة", False)
except q6.Q6Rejected:
    check("كي فريمات موشن بلا سبب مرفوضة", True)

# 8) محوّل منحنيات الغراف (رندر-غراف-وسرعة): bezier مقبول، linear مرفوض
curves = {"scale": {"property": "scale", "points": [
    {"t": 0, "value": 1.0, "interp": "bezier"},
    {"t": 4, "value": 1.15, "interp": "bezier"}]}}
r = q6.validate_graph_curves_pre_render(
    curves, width=720, height=1280, reason_code="build_tension",
    reason_detail="تصعيد بطيء قبل الكشف")
check("منحنى غراف bezier مسبب مقبول بذروة مقاسة", r["ok"]
      and r["moves"][0]["peak_scale_rate_pct_s"] > 0,
      str(r["moves"][0]["peak_scale_rate_pct_s"]))
curves_lin = {"scale": {"property": "scale", "points": [
    {"t": 0, "value": 1.0, "interp": "linear"},
    {"t": 4, "value": 1.15, "interp": "linear"}]}}
try:
    q6.validate_graph_curves_pre_render(
        curves_lin, width=720, height=1280, reason_code="build_tension",
        reason_detail="تصعيد بطيء قبل الكشف")
    check("منحنى غراف linear مرفوض", False)
except q6.Q6Rejected as e:
    check("منحنى غراف linear مرفوض",
          "forbidden_easing" in codes(e.report))

# 9) محوّل Auto Frame: تتبع منعم مقبول بسبب، قفزة سريعة مرفوضة، ثابت لا حركة
path = [{"t": i * 0.2, "cx": 0.5 + 0.01 * i} for i in range(11)]
r = q6.validate_autoframe_pre_render(
    path, reason_code="vertical_crop",
    reason_detail="قص عمودي يتبع الراوي ببطء")
check("Auto Frame منعم مسبب مقبول", r["ok"],
      f"peak_pan={r['moves'][0]['peak_pan_rate_pct_s']}%/ث")
jump = [{"t": 0, "cx": 0.2}, {"t": 0.2, "cx": 0.8}, {"t": 2, "cx": 0.8}]
try:
    q6.validate_autoframe_pre_render(
        jump, reason_code="follow_action",
        reason_detail="تتبع حدث مفاجئ")
    check("Auto Frame قافز مرفوض بسقف البان", False)
except q6.Q6Rejected as e:
    check("Auto Frame قافز مرفوض بسقف البان",
          "pan_rate_exceeded" in codes(e.report))
check("مسار Auto Frame ثابت = لا حركة",
      q6.move_from_autoframe_path([{"t": 0, "cx": 0.5},
                                   {"t": 2, "cx": 0.5}]) == [])

# 10) push_last القائم خطي فيُرفض كما هو؛ بالتعبير الميسّر يُقبل ضمن الحد
try:
    q6.validate_push_last_pre_render(
        4, reason_detail="إحياء فترة تجميد معتمدة بدفع بطيء")
    check("push_last الخطي القائم مرفوض Q6", False)
except q6.Q6Rejected as e:
    check("push_last الخطي القائم مرفوض Q6",
          "forbidden_easing" in codes(e.report))
r = q6.validate_push_last_pre_render(
    4, eased=True, reason_detail="إحياء فترة تجميد معتمدة بدفع بطيء")
check("push_last ميسّرًا مقبول ضمن الحد", r["ok"],
      f"peak={r['moves'][0]['peak_scale_rate_pct_s']}%/ث")
expr = q6.eased_zoompan_expr(4, 30)
check("تعبير zoompan الميسّر smootherstep لا خطي",
      "*on/" not in expr and "6-15" in expr, expr)
try:
    q6.validate_push_last_pre_render(
        1, eased=True, reason_detail="إحياء فترة تجميد معتمدة")
    check("push_last قصير ميسّر لكن فوق السقف مرفوض", False)
except q6.Q6Rejected as e:
    check("push_last قصير ميسّر لكن فوق السقف مرفوض",
          "scale_rate_exceeded" in codes(e.report),
          f"peak={e.report['moves'][0]['peak_scale_rate_pct_s']}%/ث")

print(f"\n{sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
