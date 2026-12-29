#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Transform/Crop/Keyframe للتصدير opt-in: عقد صارم،
هوية بلا ملفات، رفض مسمّى صفر ناتج، برهان بكسل على مولّد موسوم
(أحمر/أزرق)، صوت منسوخ، وربط قانوني في برنامج.py.
التشغيل: python3 اختبارات-transform-تصدير.py"""
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "tr", os.path.join(HERE, "transform-تصدير.py"))
tr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)

passed = failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        passed += 1
        print(f"✓ {name}")
    else:
        failed += 1
        print(f"✗ {name}")


def rejects(name, spec_):
    try:
        tr.transform_plan(spec_)
        check(name, False)
    except ValueError:
        check(name, True)


# عقد/هوية
check("غائب هوية", tr.transform_plan(None)["applied"] is False)
check("محايد هوية",
      tr.transform_plan({"inspector": {}})["applied"] is False)
check("Bypass بلا كي فريم هوية",
      tr.transform_plan({"inspector": {"enabled": False,
                                       "zoomX": 50}})["applied"]
      is False)
check("كي فريم افتراضي القيم هوية",
      tr.transform_plan({"keyframes": {"tracks": {
          "scale": [{"t": 0, "v": 100}]}}})["applied"] is False)
check("zoom مطبق",
      tr.transform_plan({"inspector": {"zoomX": 50}})["applied"])
check("position kf مطبق",
      tr.transform_plan({"keyframes": {"tracks": {
          "positionX": [{"t": 0, "v": 10}]}}})["applied"])
check("Bypass+position تحذير معلن",
      bool(tr.transform_plan(
          {"inspector": {"enabled": False},
           "keyframes": {"tracks": {
               "positionX": [{"t": 0, "v": 10}]}}})["warnings"]))
# عقد Composite Blend: أوضاع الواجهة الستة عشر فقط، ضد أسود معلن
check("normal صريح محايد هوية",
      tr.transform_plan({"inspector": {"mode": "normal"}})
      ["applied"] is False)
for _m in tr.MODES[1:]:
    _p = tr.transform_plan({"inspector": {"mode": _m}})
    check(f"Mode {_m} وحده مطبق ضد أسود معلن",
          _p["applied"] and _p["composite"]["effective"]
          and "black" in _p["composite"]["backdrop"]
          and bool(_p["composite"]["formula"]))
rejects("Mode مجهول vivid-light مرفوض",
        {"inspector": {"mode": "vivid-light"}})
rejects("Mode غير نصي مرفوض", {"inspector": {"mode": 3}})
rejects("Mode بحالة أحرف مختلفة مرفوض",
        {"inspector": {"mode": "Screen"}})
_bp = tr.transform_plan({"inspector": {"enabled": False,
                                       "mode": "screen"}})
check("Bypass+screen هوية بتحذير معلن كما blendOf",
      _bp["applied"] is False
      and not _bp["composite"]["effective"]
      and any("Composite Mode" in w for w in _bp["warnings"]))
# رياضيات B(0,Cs) مستقلة في الاختبار لعينة (0.8,0.4,0.2)
_c = (0.8, 0.4, 0.2)
_lum = 0.3 * 0.8 + 0.59 * 0.4 + 0.11 * 0.2
_exp = {m: _c for m in ("normal", "screen", "lighten",
                        "difference", "exclusion")}
_exp.update({m: (0.0, 0.0, 0.0) for m in (
    "multiply", "overlay", "soft-light", "darken", "color-dodge",
    "color-burn", "hue", "saturation", "color")})
_exp["hard-light"] = (0.6, 0.0, 0.0)
_exp["luminosity"] = (_lum, _lum, _lum)
check("blend_over_black مطابق W3C لكل الأوضاع الستة عشر",
      all(all(abs(a - b) < 1e-9 for a, b in
              zip(tr.blend_over_black(m, *_c), _exp[m]))
          for m in tr.MODES))
_g_scr = tr.filter_graph(tr.transform_plan(
    {"inspector": {"mode": "screen"}}), 320, 90, 10, 2)
_g_hard = tr.filter_graph(tr.transform_plan(
    {"inspector": {"mode": "hard-light"}}), 320, 90, 10, 2)
check("screen هوية بلا مرحلة RGB وhard-light geq RGBA قبل overlay",
      "rgba" not in _g_scr and "geq=" in _g_hard
      and "format=rgba" in _g_hard
      and _g_hard.index("geq=") < _g_hard.index("overlay"))
rejects("crop فوق 45 مرفوض", {"inspector": {"cropL": 46}})
rejects("zoom خارج مرفوض", {"inspector": {"zoomX": 401}})
rejects("مفتاح مجهول مرفوض", {"bogus": 1})
rejects("interp مجهول مرفوض",
        {"keyframes": {"tracks": {"scale": [
            {"t": 0, "v": 100, "interp": "bounce"}]}}})
rejects("قيمة غير رقمية مرفوضة", {"inspector": {"posX": "10"}})
rejects("bool مرفوض", {"inspector": {"posX": True}})
# استيفاء مطابق JS
track = tr._track("scale", [{"t": 0, "v": 50, "interp": "easeIn"},
                            {"t": 1, "v": 100}])
check("easeIn منتصف 56.25", tr.track_value(track, .5, 100) == 56.25)
check("قبل الأول أول قيمة", tr.track_value(track, -1, 100) == 50)
check("بعد الأخير آخر قيمة", tr.track_value(track, 9, 100) == 100)
hold = tr._track("scale", [{"t": 0, "v": 50, "interp": "hold"},
                           {"t": 1, "v": 100}])
check("hold ثابت قبل النهاية", tr.track_value(hold, .99, 100) == 50)
# عقد Crop/Anchor كي فريم
check("crop kf مطبق",
      tr.transform_plan({"keyframes": {"tracks": {
          "cropL": [{"t": 0, "v": 0}, {"t": 1, "v": 45}]}}})
      ["applied"])
check("anchor kf مطبق",
      tr.transform_plan({"keyframes": {"tracks": {
          "anchorX": [{"t": 0, "v": 0}, {"t": 1, "v": 100}]}}})
      ["applied"])
check("crop/anchor kf افتراضي القيم هوية",
      tr.transform_plan({"keyframes": {"tracks": {
          "cropL": [{"t": 0, "v": 0}], "cropB": [{"t": 0, "v": 0}],
          "anchorX": [{"t": 0, "v": 50}],
          "anchorY": [{"t": 0, "v": 50}]}}})["applied"] is False)
check("Bypass+crop/anchor تحذير معلن",
      bool(tr.transform_plan(
          {"inspector": {"enabled": False},
           "keyframes": {"tracks": {
               "cropL": [{"t": 0, "v": 45}],
               "anchorY": [{"t": 0, "v": 0}]}}})["warnings"]))
rejects("cropL kf فوق 45 مرفوض",
        {"keyframes": {"tracks": {"cropL": [{"t": 0, "v": 46}]}}})
rejects("cropR kf سالب مرفوض",
        {"keyframes": {"tracks": {"cropR": [{"t": 0, "v": -1}]}}})
rejects("anchorX kf فوق 100 مرفوض",
        {"keyframes": {"tracks": {"anchorX": [{"t": 0, "v": 101}]}}})
rejects("anchorY kf سالب مرفوض",
        {"keyframes": {"tracks": {"anchorY": [{"t": 0, "v": -1}]}}})
rejects("cropT kf غير رقمي مرفوض",
        {"keyframes": {"tracks": {"cropT": [{"t": 0, "v": "10"}]}}})
rejects("anchor kf bool مرفوض",
        {"keyframes": {"tracks": {"anchorX": [{"t": 0, "v": True}]}}})
rejects("anchor kf NaN مرفوض",
        {"keyframes": {"tracks": {
            "anchorY": [{"t": 0, "v": float("nan")}]}}})
rejects("interp cropB مجهول مرفوض",
        {"keyframes": {"tracks": {"cropB": [
            {"t": 0, "v": 0, "interp": "bounce"}]}}})
rejects("مفتاح كي فريم anchor مجهول مرفوض",
        {"keyframes": {"tracks": {"anchorX": [
            {"t": 0, "v": 50, "ease": 1}]}}})
rejects("مسار cropX مجهول مرفوض",
        {"keyframes": {"tracks": {"cropX": [{"t": 0, "v": 0}]}}})
ctrack = tr._track("cropL", [{"t": 0, "v": 0, "interp": "easeInOut"},
                             {"t": 1, "v": 40}])
check("crop easeInOut ربع/منتصف مطابق valueAt",
      tr.track_value(ctrack, .25, 0) == 2.5
      and tr.track_value(ctrack, .5, 0) == 20)
g_anim = tr.filter_graph(tr.transform_plan(
    {"keyframes": {"tracks": {
        "cropL": [{"t": 0, "v": 0}, {"t": 1, "v": 45}]}}}),
    320, 90, 10, 2)
g_const = tr.filter_graph(tr.transform_plan(
    {"keyframes": {"tracks": {
        "cropL": [{"t": 0, "v": 45}, {"t": 1, "v": 45}]}}}),
    320, 90, 10, 2)
check("crop متحرك geq وثابت القيمة crop فيزيائي بلا geq",
      "geq=" in g_anim and "geq=" not in g_const
      and "crop=" in g_const)

# عقد Scale X/Y كي فريم + توافق scale scalar القديم
check("scaleX/Y kf مطبق",
      tr.transform_plan({"keyframes": {"tracks": {
          "scaleX": [{"t": 0, "v": 50}, {"t": 1, "v": 150}],
          "scaleY": [{"t": 0, "v": 150}, {"t": 1, "v": 50}]}}})
      ["applied"])
check("scaleX/Y افتراضي 100 هوية",
      tr.transform_plan({"keyframes": {"tracks": {
          "scaleX": [{"t": 0, "v": 100}],
          "scaleY": [{"t": 0, "v": 100}]}}})["applied"] is False)
check("scale قديم وحده هوية عند 100 ومطبق غيره بلا تغيير عقد",
      tr.transform_plan({"keyframes": {"tracks": {
          "scale": [{"t": 0, "v": 100}]}}})["applied"] is False
      and tr.transform_plan({"keyframes": {"tracks": {
          "scale": [{"t": 0, "v": 150}]}}})["applied"])
check("Bypass+scaleX/Y تحذير معلن",
      any("Scale X/Y" in w for w in tr.transform_plan(
          {"inspector": {"enabled": False},
           "keyframes": {"tracks": {
               "scaleX": [{"t": 0, "v": 50}]}}})["warnings"]))
rejects("scaleX kf فوق 400 مرفوض",
        {"keyframes": {"tracks": {"scaleX": [{"t": 0, "v": 401}]}}})
rejects("scaleY kf تحت 10 مرفوض",
        {"keyframes": {"tracks": {"scaleY": [{"t": 0, "v": 9}]}}})
rejects("scaleX kf bool مرفوض",
        {"keyframes": {"tracks": {"scaleX": [{"t": 0, "v": True}]}}})
rejects("scaleY kf NaN مرفوض",
        {"keyframes": {"tracks": {
            "scaleY": [{"t": 0, "v": float("nan")}]}}})
rejects("مسار scaleZ مجهول مرفوض",
        {"keyframes": {"tracks": {"scaleZ": [{"t": 0, "v": 100}]}}})
g_xy = tr.filter_graph(tr.transform_plan(
    {"keyframes": {"tracks": {
        "scaleX": [{"t": 0, "v": 50}, {"t": 1, "v": 100}],
        "scaleY": [{"t": 0, "v": 50}]}}}), 320, 90, 10, 2)
g_xyc = tr.filter_graph(tr.transform_plan(
    {"keyframes": {"tracks": {
        "scaleX": [{"t": 0, "v": 50}, {"t": 1, "v": 50}],
        "scaleY": [{"t": 0, "v": 50}]}}}), 320, 90, 10, 2)
check("scaleX متحرك geq قماش ثابت قبل overlay وثابت scale عادي",
      "geq=" in g_xy and g_xy.index("geq=")
      < g_xy.index("overlay")
      and "scale=160:44" in g_xyc and "geq=" not in g_xyc)

# TINY20: Opacity كامل 0-100 كي فريم وgfx (كان حدّه الأدنى 10
# فينكسر تصدير منزلق الواجهة 0-100)، والافتراضي 100 هوية
check("kf opacity 0 و5 مقبولان مطبقان لا مرفوضان",
      tr.transform_plan({"keyframes": {"tracks": {
          "opacity": [{"t": 0, "v": 0}]}}})["applied"]
      and tr.transform_plan({"keyframes": {"tracks": {
          "opacity": [{"t": 0, "v": 5}]}}})["applied"])
check("gfx opacity 0 و5 مقبولان مطبقان وغيابه افتراضي 100 هوية",
      tr.transform_plan({"gfx": {"opacity": 0}})["applied"]
      and tr.transform_plan({"gfx": {"opacity": 5}})["applied"]
      and tr.transform_plan({"gfx": {}})["applied"] is False
      and tr.KF_RANGES["opacity"] == (0, 100, 100))
rejects("kf opacity تحت صفر مرفوض",
        {"keyframes": {"tracks": {"opacity": [{"t": 0, "v": -1}]}}})
rejects("gfx opacity تحت صفر مرفوض", {"gfx": {"opacity": -1}})

tmp = tempfile.mkdtemp(prefix="tr-test-")
try:
    src = os.path.join(tmp, "in.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "color=red:s=160x90:d=1:r=10",
         "-f", "lavfi", "-i", "color=blue:s=160x90:d=1:r=10",
         "-f", "lavfi", "-i", "sine=frequency=440:d=1",
         "-filter_complex", "[0][1]hstack,format=yuv420p[v]",
         "-map", "[v]", "-map", "2:a", "-c:v", "libx264",
         "-c:a", "aac", "-shortest", src],
        check=True, capture_output=True)

    def px(f, x, y, t=.1):
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(t), "-i", f,
             "-vf", f"crop=2:2:{x}:{y},format=rgb24",
             "-frames:v", "1", "-f", "rawvideo", "-"],
            capture_output=True)
        return tuple(r.stdout[:3])

    def is_red(c):
        return c[0] > 200 and c[2] < 60

    def is_blue(c):
        return c[2] > 200 and c[0] < 60

    def is_black(c):
        return max(c) < 30

    def apply(name, spec_):
        dst = os.path.join(tmp, name + ".mp4")
        shutil.copy(src, dst)
        return dst, tr.apply_transform_file(dst, spec_)

    h0 = hashlib.sha256(open(src, "rb").read()).hexdigest()
    r = tr.apply_transform_file(src, {"inspector": {}})
    check("هوية بلا لمس ملف", not r["applied"] and hashlib.sha256(
        open(src, "rb").read()).hexdigest() == h0)
    f, _ = apply("zoom", {"inspector": {"zoomX": 50, "zoomY": 50}})
    check("zoom50 أسود/أحمر/أزرق/أسود",
          is_black(px(f, 40, 44)) and is_red(px(f, 100, 44))
          and is_blue(px(f, 220, 44)) and is_black(px(f, 280, 44)))
    f, _ = apply("pos", {"inspector": {"posX": 25}})
    check("posX25 إزاحة يمين",
          is_black(px(f, 40, 44)) and is_red(px(f, 100, 44)))
    f, _ = apply("crop", {"inspector": {"cropL": 45}})
    check("cropL45 أسود ثم أزرق",
          is_black(px(f, 40, 44)) and is_blue(px(f, 200, 44)))
    f, _ = apply("rot", {"inspector": {"rotation": 90, "zoomX": 50,
                                        "zoomY": 50}})
    check("rotation90 أحمر أعلى أزرق أسفل",
          is_red(px(f, 158, 10)) and is_blue(px(f, 158, 78)))
    f, _ = apply("anchor", {"inspector": {"zoomX": 50, "zoomY": 50,
                                           "anchorX": 0,
                                           "anchorY": 0}})
    check("anchor00 انكماش لليسار الأعلى",
          is_red(px(f, 20, 20)) and is_black(px(f, 200, 20)))
    f, _ = apply("flip", {"inspector": {"flipH": True}})
    check("flipH أزرق يسار أحمر يمين",
          is_blue(px(f, 40, 44)) and is_red(px(f, 280, 44)))
    f, _ = apply("kfscale", {"keyframes": {"tracks": {
        "scale": [{"t": 0, "v": 50}, {"t": .9, "v": 100}]}}})
    check("kf scale يتحرك مع الزمن",
          is_black(px(f, 40, 44, .05)) and is_red(px(f, 40, 44, .85)))
    f, _ = apply("kfposop", {"keyframes": {"tracks": {
        "positionX": [{"t": 0, "v": -25}, {"t": .9, "v": 25}],
        "opacity": [{"t": 0, "v": 20}, {"t": .9, "v": 100}]}}})
    check("kf position+opacity يتحركان",
          30 < px(f, 40, 44, .05)[0] < 120
          and is_black(px(f, 40, 44, .85))
          and is_blue(px(f, 280, 44, .85)))
    f, _ = apply("kfrot", {"keyframes": {"tracks": {
        "scale": [{"t": 0, "v": 50}, {"t": .9, "v": 100}],
        "rotation": [{"t": 0, "v": 0}, {"t": .9, "v": 45}]}}})
    check("kf scale+rotation معًا بلا كسر", os.path.getsize(f) > 0)
    f, _ = apply("op", {"inspector": {"opacity": 50}})
    check("opacity50 أحمر خافت", 90 < px(f, 40, 44)[0] < 170)
    # TINY20 برهان بكسل: كي فريم opacity=0 ألفا صفر فيظهر الأسود
    # المعلن كاملًا (أحمر وأزرق)، و5 خافت جدًا لا أحمر صريح
    f, _ = apply("kfop0", {"keyframes": {"tracks": {
        "opacity": [{"t": 0, "v": 0}]}}})
    check("kf opacity0 بكسل أسود/ألفا صفر على الأحمر والأزرق",
          is_black(px(f, 40, 44)) and is_black(px(f, 280, 44)))
    f, _ = apply("kfop5", {"keyframes": {"tracks": {
        "opacity": [{"t": 0, "v": 5}]}}})
    check("kf opacity5 بكسل خافت جدًا دون حد الأحمر الصريح",
          px(f, 40, 44)[0] < 60 and px(f, 280, 44)[2] < 60)
    f, _ = apply("gfxop0", {"gfx": {"opacity": 0}})
    check("gfx opacity0 بكسل أسود/ألفا صفر",
          is_black(px(f, 40, 44)) and is_black(px(f, 280, 44)))
    # Crop/Anchor كي فريم: هوية ورفض وبكسل متحرك
    r = tr.apply_transform_file(src, {"keyframes": {"tracks": {
        "cropL": [{"t": 0, "v": 0}], "anchorX": [{"t": 0, "v": 50}],
        "anchorY": [{"t": 0, "v": 50}]}}})
    check("crop/anchor افتراضي بلا لمس ملف", not r["applied"]
          and hashlib.sha256(open(src, "rb").read()).hexdigest() == h0)
    bad_out = os.path.join(tmp, "bad.mp4")
    try:
        tr.apply_transform_file(
            src, {"keyframes": {"tracks": {
                "cropL": [{"t": 0, "v": 46}]}}}, out=bad_out)
        check("crop kf فاسد صفر ناتج", False)
    except ValueError:
        check("crop kf فاسد صفر ناتج", not os.path.exists(bad_out)
              and hashlib.sha256(
                  open(src, "rb").read()).hexdigest() == h0)
    # القياس المتأخر عند .75: آخر فريم (.9) قد يسقط بـ-shortest في
    # مسارات قائمة أصلًا (zoom الثابت أيضًا)، فلا يُقاس عنده
    f, _ = apply("kfcrop", {"keyframes": {"tracks": {
        s: [{"t": 0, "v": 0}, {"t": .9, "v": 25}]
        for s in ("cropL", "cropR", "cropT", "cropB")}}})
    check("kf crop رباعي الجوانب يتحرك مع الزمن",
          is_red(px(f, 40, 44, .05)) and is_blue(px(f, 280, 44, .05))
          and is_red(px(f, 100, 10, .05))
          and is_red(px(f, 100, 80, .05))
          and is_black(px(f, 40, 44, .75))
          and is_black(px(f, 280, 44, .75))
          and is_black(px(f, 100, 10, .75))
          and is_black(px(f, 100, 80, .75))
          and is_red(px(f, 100, 44, .75))
          and is_blue(px(f, 220, 44, .75)))
    f, _ = apply("kfanchor", {
        "inspector": {"zoomX": 50, "zoomY": 50},
        "keyframes": {"tracks": {
            "anchorX": [{"t": 0, "v": 0}, {"t": .9, "v": 100}],
            "anchorY": [{"t": 0, "v": 0}, {"t": .9, "v": 100}]}}})
    check("kf anchorX/Y يتحركان مع الزمن",
          is_red(px(f, 20, 10, .05)) and is_black(px(f, 260, 70, .05))
          and is_black(px(f, 20, 10, .75))
          and is_blue(px(f, 260, 70, .75)))
    f, _ = apply("kfcropflip", {
        "inspector": {"flipH": True},
        "keyframes": {"tracks": {
            "cropL": [{"t": 0, "v": 0}, {"t": .9, "v": 45}]}}})
    check("kf cropL مع flipH يقص جهة الأصل",
          is_blue(px(f, 40, 44, .05)) and is_red(px(f, 280, 44, .05))
          and is_blue(px(f, 40, 44, .75))
          and is_black(px(f, 280, 44, .75)))
    f, _ = apply("kfcropop", {"keyframes": {"tracks": {
        "cropL": [{"t": 0, "v": 0}, {"t": .9, "v": 45}],
        "opacity": [{"t": 0, "v": 20}, {"t": .9, "v": 100}]}}})
    check("kf crop+opacity معًا في geq واحد",
          30 < px(f, 40, 44, .05)[0] < 120
          and is_black(px(f, 40, 44, .75))
          and is_blue(px(f, 200, 44, .75)))
    f, _ = apply("kfcropconst", {"keyframes": {"tracks": {
        "cropL": [{"t": 0, "v": 45}]}}})
    check("kf cropL ثابت 45 كالثابت",
          is_black(px(f, 40, 44)) and is_blue(px(f, 200, 44)))
    f, _ = apply("kfanchorconst", {
        "inspector": {"zoomX": 50, "zoomY": 50, "anchorX": 100,
                      "anchorY": 100},
        "keyframes": {"tracks": {
            "anchorX": [{"t": 0, "v": 0}],
            "anchorY": [{"t": 0, "v": 0}]}}})
    check("kf anchor ثابت يحل محل Inspector",
          is_red(px(f, 20, 20)) and is_black(px(f, 200, 20)))
    f, _ = apply("kfbypass", {
        "inspector": {"enabled": False, "zoomX": 50, "cropL": 45},
        "keyframes": {"tracks": {
            "cropL": [{"t": 0, "v": 0}, {"t": .9, "v": 45}],
            "anchorX": [{"t": 0, "v": 0}, {"t": .9, "v": 100}]}}})
    check("Bypass يتجاهل kf crop/anchor بكسلًا",
          is_red(px(f, 40, 44, .75)) and is_blue(px(f, 280, 44, .75)))
    f, _ = apply("kfcroprot", {
        "inspector": {"rotation": 30, "zoomX": 50, "zoomY": 50},
        "keyframes": {"tracks": {
            "cropL": [{"t": 0, "v": 0}, {"t": .9, "v": 45}]}}})
    check("kf crop متحرك+rotation بلا كسر", os.path.getsize(f) > 0)
    # Scale X/Y بكسل: تباين محورين وحركة مستقلة وحاصل القديم
    r = tr.apply_transform_file(src, {"keyframes": {"tracks": {
        "scaleX": [{"t": 0, "v": 100}],
        "scaleY": [{"t": 0, "v": 100}]}}})
    check("scaleX/Y افتراضي بلا لمس ملف", not r["applied"]
          and hashlib.sha256(open(src, "rb").read()).hexdigest() == h0)
    bad_xy = os.path.join(tmp, "badxy.mp4")
    try:
        tr.apply_transform_file(
            src, {"keyframes": {"tracks": {
                "scaleX": [{"t": 0, "v": 401}]}}}, out=bad_xy)
        check("scaleX فاسد صفر ناتج", False)
    except ValueError:
        check("scaleX فاسد صفر ناتج", not os.path.exists(bad_xy)
              and hashlib.sha256(
                  open(src, "rb").read()).hexdigest() == h0)
    f, _ = apply("kfscaleX", {"keyframes": {"tracks": {
        "scaleX": [{"t": 0, "v": 50}, {"t": .9, "v": 100}],
        "scaleY": [{"t": 0, "v": 50}]}}})
    check("kf scaleX يتحرك وscaleY ثابت 50 (تباين X/Y)",
          is_black(px(f, 40, 44, .05)) and is_red(px(f, 100, 44, .05))
          and is_black(px(f, 100, 10, .05))
          and is_red(px(f, 40, 44, .75))
          and is_blue(px(f, 280, 44, .75))
          and is_black(px(f, 100, 10, .75)))
    f, _ = apply("kfscaleY", {"keyframes": {"tracks": {
        "scaleX": [{"t": 0, "v": 50}],
        "scaleY": [{"t": 0, "v": 50}, {"t": .9, "v": 100}]}}})
    check("kf scaleY يتحرك وscaleX ثابت 50 (تباين معكوس)",
          is_black(px(f, 100, 10, .05))
          and is_red(px(f, 100, 10, .75))
          and is_black(px(f, 40, 44, .75)))
    f, _ = apply("kfscaleXYlegacy", {"keyframes": {"tracks": {
        "scale": [{"t": 0, "v": 50}],
        "scaleX": [{"t": 0, "v": 100}],
        "scaleY": [{"t": 0, "v": 200}]}}})
    check("scale قديم×scaleX/Y حاصل فعّال 50x100 بلا فقد",
          is_black(px(f, 40, 44)) and is_red(px(f, 100, 10))
          and is_blue(px(f, 220, 44)))
    f, _ = apply("kfscaleXYrot", {
        "inspector": {"rotation": 30},
        "keyframes": {"tracks": {
            "scaleX": [{"t": 0, "v": 50}, {"t": .9, "v": 100}],
            "scaleY": [{"t": 0, "v": 100}, {"t": .9, "v": 50}]}}})
    check("kf scaleX/Y متعاكسان+rotation بلا كسر",
          os.path.getsize(f) > 0)
    f, _ = apply("kfscaleXYbypass", {
        "inspector": {"enabled": False},
        "keyframes": {"tracks": {
            "scaleX": [{"t": 0, "v": 50}],
            "scaleY": [{"t": 0, "v": 50}]}}})
    check("Bypass يتجاهل kf scaleX/Y بكسلًا",
          is_red(px(f, 40, 44)) and is_blue(px(f, 280, 44)))
    f, _ = apply("kfscaleXYcrop", {"keyframes": {"tracks": {
        "scaleX": [{"t": 0, "v": 50}, {"t": .9, "v": 100}],
        "cropL": [{"t": 0, "v": 0}, {"t": .9, "v": 45}]}}})
    check("kf scaleX متحرك+cropL متحرك في geq واحد",
          is_red(px(f, 100, 44, .05)) and is_black(px(f, 40, 44, .75))
          and is_blue(px(f, 200, 44, .75)))
    f, _ = apply("kfscaleXYop", {"keyframes": {"tracks": {
        "scaleY": [{"t": 0, "v": 50}, {"t": .9, "v": 100}],
        "opacity": [{"t": 0, "v": 20}, {"t": .9, "v": 100}]}}})
    check("kf scaleY متحرك+opacity متحرك",
          30 < px(f, 40, 44, .05)[0] < 120
          and is_red(px(f, 40, 10, .75)))
    # صوت منسوخ framemd5
    def amd5(f):
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", f, "-map", "0:a",
             "-f", "framemd5", "-"], capture_output=True, text=True)
        return [ln.split(",")[-1].strip()
                for ln in r.stdout.splitlines()
                if ln and not ln.startswith("#")]
    check("صوت منسوخ حرفيًا", amd5(src) == amd5(f) and amd5(src))
    # Composite Blend برهان بكسل: رقعة لون معلومة موسومة bt709
    # فوق خلفية سوداء، والمتوقع محسوب من بكسل المصدر المقاس
    bsrc = os.path.join(tmp, "blend-in.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "color=0xC86432:s=160x90:d=1:r=10",
         "-f", "lavfi", "-i", "sine=frequency=440:d=1",
         "-filter_complex",
         "[0:v]format=rgb24,scale=out_color_matrix=bt709"
         ":out_range=tv:flags=accurate_rnd+full_chroma_int,"
         "format=yuv420p,setparams=range=tv"
         ":color_primaries=bt709:color_trc=bt709"
         ":colorspace=bt709[v]",
         "-map", "[v]", "-map", "1:a", "-c:v", "libx264",
         "-crf", "12", "-c:a", "aac", "-shortest", bsrc],
        check=True, capture_output=True)

    def px709(f_, x, y):
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", "0.1", "-i", f_,
             "-vf", f"crop=2:2:{x}:{y},scale=in_color_matrix=bt709"
                    ":in_range=tv:out_range=pc,format=rgb24",
             "-frames:v", "1", "-f", "rawvideo", "-"],
            capture_output=True)
        return tuple(r.stdout[:3])

    def blend_expected(mode, c):
        if mode in ("screen", "lighten", "difference",
                    "exclusion"):
            return c
        if mode == "hard-light":
            return tuple(max(0, 2 * v - 255) for v in c)
        if mode == "luminosity":
            lum = round(0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2])
            return (lum, lum, lum)
        return (0, 0, 0)

    c_src = px709(bsrc, 78, 44)
    print(f"رقعة المصدر المقاسة bt709: {c_src}")
    check("رقعة مصدر المزج مقاسة فعلًا وقريبة من 0xC86432",
          len(c_src) == 3
          and all(abs(a - b) <= 12
                  for a, b in zip(c_src, (200, 100, 50))))
    hard_f = None
    for mode in tr.MODES[1:]:
        bf = os.path.join(tmp, f"blend-{mode}.mp4")
        shutil.copy(bsrc, bf)
        rep = tr.apply_transform_file(
            bf, {"inspector": {"mode": mode}})
        got, exp = px709(bf, 78, 44), blend_expected(mode, c_src)
        check(f"بكسل {mode} ضد أسود مقاس{got} متوقع{exp}",
              rep["applied"] and len(got) == 3
              and rep["composite"]["mode"] == mode
              and all(abs(a - b) <= 9 for a, b in zip(got, exp)))
        if mode == "hard-light":
            hard_f = bf
    check("صوت منسوخ في مسار المزج",
          amd5(bsrc) == amd5(hard_f) and amd5(bsrc))
    bf = os.path.join(tmp, "blend-hard-op.mp4")
    shutil.copy(bsrc, bf)
    tr.apply_transform_file(bf, {"inspector": {
        "mode": "hard-light", "opacity": 50}})
    got = px709(bf, 78, 44)
    exp = tuple(round(v / 2)
                for v in blend_expected("hard-light", c_src))
    check(f"بكسل hard-light+opacity50 ‏α·B مقاس{got} متوقع{exp}",
          all(abs(a - b) <= 9 for a, b in zip(got, exp)))
    bf = os.path.join(tmp, "blend-screen-zoom.mp4")
    shutil.copy(bsrc, bf)
    tr.apply_transform_file(bf, {"inspector": {
        "mode": "screen", "zoomX": 50, "zoomY": 50}})
    check("screen+zoom50 مركز لون المصدر وركن أسود الخلفية",
          all(abs(a - b) <= 9
              for a, b in zip(px709(bf, 78, 44), c_src))
          and is_black(px709(bf, 4, 4)))
    h_b = hashlib.sha256(open(bsrc, "rb").read()).hexdigest()
    r = tr.apply_transform_file(bsrc, {"inspector": {
        "enabled": False, "mode": "screen"}})
    check("Bypass+screen بلا لمس ملف", not r["applied"]
          and hashlib.sha256(open(bsrc, "rb").read()).hexdigest()
          == h_b)
    bad_blend = os.path.join(tmp, "badblend.mp4")
    try:
        tr.apply_transform_file(
            bsrc, {"inspector": {"mode": "vivid-light"}},
            out=bad_blend)
        check("Mode مجهول صفر ناتج", False)
    except ValueError:
        check("Mode مجهول صفر ناتج", not os.path.exists(bad_blend)
              and hashlib.sha256(
                  open(bsrc, "rb").read()).hexdigest() == h_b)
    hdr = os.path.join(tmp, "hdr.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "color=0x808080:s=160x90:d=1:r=10",
         "-vf", "format=yuv420p10le,setparams=range=tv"
                ":color_primaries=bt2020:color_trc=smpte2084"
                ":colorspace=bt2020nc",
         "-c:v", "libx264", hdr],
        check=True, capture_output=True)
    for mode in ("screen", "hard-light"):
        hdr_out = os.path.join(tmp, f"hdr-{mode}.mp4")
        try:
            tr.apply_transform_file(
                hdr, {"inspector": {"mode": mode}}, out=hdr_out)
            check(f"HDR PQ+{mode} مرفوض صفر ناتج", False)
        except ValueError:
            check(f"HDR PQ+{mode} مرفوض صفر ناتج",
                  not os.path.exists(hdr_out))
    # dst قائم مرفوض صفر كتابة فوق
    try:
        tr.apply_transform_file(src, {"inspector": {"zoomX": 50}},
                                out=f)
        check("dst قائم مرفوض", False)
    except ValueError:
        check("dst قائم مرفوض", True)

    # لكل كليب في نافذته فقط: عقد clips[] ورفض مسمّى قبل الرندر
    rejects("خلط clips مع inspector قديم مرفوض",
            {"clips": [], "inspector": {}})
    rejects("خلط clips مع clip_start مرفوض",
            {"clips": [], "clip_start": 0})
    rejects("مفتاح مجهول مع clips مرفوض", {"clips": [], "x": 1})
    rejects("مفتاح كليب مجهول مرفوض",
            {"clips": [{"clip": "a", "start": 0, "end": 1,
                        "zoom": 2}]})
    rejects("start>=end مرفوض",
            {"clips": [{"clip": "a", "start": 1, "end": 1}]})
    rejects("start سالب مرفوض",
            {"clips": [{"clip": "a", "start": -1, "end": 1}]})
    rejects("end غير منتهٍ مرفوض",
            {"clips": [{"clip": "a", "start": 0,
                        "end": float("inf")}]})
    rejects("نوافذ متداخلة مرفوضة",
            {"clips": [{"clip": "a", "start": 0, "end": 2},
                       {"clip": "b", "start": 1, "end": 3}]})
    rejects("معرف مكرر مرفوض",
            {"clips": [{"clip": "a", "start": 0, "end": 1},
                       {"clip": "a", "start": 1, "end": 2}]})
    rejects("أكثر من 64 كليبًا مرفوض",
            {"clips": [{"clip": f"c{i}", "start": i, "end": i + 1}
                       for i in range(65)]})
    rejects("clips ليست قائمة مرفوضة", {"clips": {}})
    rejects("نافذة بلا end مرفوضة",
            {"clips": [{"clip": "a", "start": 0}]})
    check("تجاور نوافذ مسموح ومحايد هوية",
          tr.transform_plan({"clips": [
              {"clip": "a", "start": 0, "end": 1},
              {"clip": "b", "start": 1, "end": 2}]})
          ["applied"] is False)
    check("gfx وحده مع clips فارغة مطبق عالميًا",
          tr.transform_plan({"clips": [],
                             "gfx": {"scale": 90}})["applied"])
    _lg = tr.filter_graph(
        tr.transform_plan({"inspector": {"flipH": True}}),
        320, 90, 10, 2)
    _sg = tr.filter_graph(
        tr.transform_plan({"inspector": {"flipH": True}}),
        320, 90, 10, 2, in_label="[in0]", out_label="[s0]",
        overlay_shortest=True)
    check("filter_graph افتراضي [0:v]->[vout] ومقطع in/out موسوم",
          _lg.startswith("[0:v]hflip") and _lg.endswith("[vout]")
          and "[fg]" in _lg and _sg.startswith("[in0]hflip")
          and _sg.endswith("[s0]") and "[s0fg]" in _sg
          and "shortest=1" in _sg)
    # مولد موسوم 3ث: نصف أحمر/نصف أزرق + نغمة، 10fps
    src3 = os.path.join(tmp, "in3.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "color=red:s=160x90:d=3:r=10",
         "-f", "lavfi", "-i", "color=blue:s=160x90:d=3:r=10",
         "-f", "lavfi", "-i", "sine=frequency=440:d=3",
         "-filter_complex", "[0][1]hstack,format=yuv420p[v]",
         "-map", "[v]", "-map", "2:a", "-c:v", "libx264",
         "-c:a", "aac", "-shortest", src3],
        check=True, capture_output=True)
    h3 = hashlib.sha256(open(src3, "rb").read()).hexdigest()

    def apply3(name, spec_):
        dst = os.path.join(tmp, name + ".mp4")
        shutil.copy(src3, dst)
        return dst, tr.apply_transform_file(dst, spec_)

    def frames_dur(f):
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-count_frames",
             "-select_streams", "v:0", "-show_entries",
             "stream=nb_read_frames", "-show_entries",
             "format=duration", "-of", "csv=p=0", f],
            capture_output=True, text=True)
        n, d = r.stdout.split()
        return int(n), float(d)

    # الرئيسي: Flip[0,1] فجوة هوية Blend luminosity[2,3]
    f, rep = apply3("win-main", {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "inspector": {"flipH": True}},
        {"clip": "b", "start": 2, "end": 3,
         "inspector": {"mode": "luminosity"}}],
        "gfx": {"scale": 100, "rot": 0, "opacity": 100}})
    check("نافذة Flip تنعكس الجهتان عند 0.5",
          is_blue(px(f, 40, 44, .5)) and is_red(px(f, 280, 44, .5)))
    check("إطار حد 1-1/fps ما يزال Flip و1.0 هوية حرفيًا",
          is_blue(px(f, 40, 44, .9)) and is_red(px(f, 40, 44, 1.0))
          and is_blue(px(f, 280, 44, 1.0)))
    check("فجوة [1,2] هوية عند 1.5 و1.9 بلا تلوث Flip/Blend",
          is_red(px(f, 40, 44, 1.5)) and is_blue(px(f, 280, 44, 1.5))
          and is_red(px(f, 40, 44, 1.9)))
    _gl, _gr = px(f, 40, 44, 2.5), px(f, 280, 44, 2.5)
    check(f"Blend luminosity داخل [2,3] فقط رمادي {_gl}/{_gr}",
          abs(_gl[0] - _gl[1]) < 12 and abs(_gl[0] - _gl[2]) < 12
          and 60 < _gl[0] < 115 and _gr[0] < _gl[0] - 25
          and abs(_gr[0] - _gr[2]) < 12)
    check("تقرير clips/segments نوافذ ومقاطع فعلية",
          [c["clip"] for c in rep["clips"]] == ["a", "b"]
          and [(x["start"], x["end"], x["clip"], x["rendered"])
               for x in rep["segments"]]
          == [(0.0, 1.0, "a", True), (1.0, 2.0, None, False),
              (2.0, 3.0, "b", True)]
          and rep["composite"]["modes"] == ["luminosity"]
          and "black" in rep["clips"][1]["composite"]["backdrop"])
    _n0, _d0 = frames_dur(src3)
    _n1, _d1 = frames_dur(f)
    check(f"ffprobe إطارات/مدة مطابقان {_n0}->{_n1} {_d0}->{_d1}",
          _n0 == _n1 == 30 and abs(_d0 - _d1) < .05)
    check("صوت copy حرفيًا في مسار النوافذ",
          amd5(src3) == amd5(f) and amd5(src3))
    # متجاوران بلا فجوة
    f, _ = apply3("win-adj", {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "inspector": {"flipH": True}},
        {"clip": "b", "start": 1, "end": 2,
         "inspector": {"cropL": 45}}]})
    check("متجاوران بلا فجوة: Flip ثم Crop ثم هوية",
          is_blue(px(f, 40, 44, .5)) and is_black(px(f, 40, 44, 1.5))
          and is_blue(px(f, 200, 44, 1.5))
          and is_red(px(f, 40, 44, 2.5)))
    # كي فريم Position نسبي لبداية كليبه ويتحرك داخل نافذته فقط
    f, _ = apply3("win-kfpos", {"clips": [
        {"clip": "b", "start": 2, "end": 3,
         "keyframes": {"tracks": {"positionX": [
             {"t": 0, "v": -25}, {"t": .9, "v": 25}]}}}]})
    check("كي فريم Position يتحرك داخل [2,3] وساكن هوية خارجها",
          is_red(px(f, 40, 44, 2.05))
          and is_black(px(f, 280, 44, 2.05))
          and is_black(px(f, 40, 44, 2.85))
          and is_blue(px(f, 280, 44, 2.85))
          and is_red(px(f, 40, 44, 1.5))
          and is_blue(px(f, 280, 44, 1.5)))
    # Crop/Opacity داخل النافذة فقط
    f, _ = apply3("win-cropop", {"clips": [
        {"clip": "b", "start": 2, "end": 3,
         "inspector": {"cropL": 45, "opacity": 50}}]})
    check("Crop/Opacity داخل [2,3] فقط والفجوة كاملة الشفافية",
          is_black(px(f, 40, 44, 2.5))
          and 90 < px(f, 200, 44, 2.5)[2] < 180
          and is_red(px(f, 40, 44, 1.5))
          and is_blue(px(f, 280, 44, 1.5)))
    # gfx عالمي في الفجوة أيضًا وFlip لا يتسرب
    f, _ = apply3("win-gfx", {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "inspector": {"flipH": True}}],
        "gfx": {"scale": 90, "rot": 0, "opacity": 100}})
    check("gfx scale90 في الفجوة أيضًا وFlip في نافذته فقط",
          is_blue(px(f, 40, 44, .5)) and is_black(px(f, 8, 44, .5))
          and is_red(px(f, 40, 44, 1.5))
          and is_black(px(f, 8, 44, 1.5))
          and is_black(px(f, 312, 44, 1.5)))
    # كي فريم scale افتراضي يحل محل gfx داخل نافذته فقط
    f, _ = apply3("win-kfoverride", {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "keyframes": {"tracks": {"scale": [{"t": 0, "v": 100}]}}}],
        "gfx": {"scale": 50, "rot": 0, "opacity": 100}})
    check("كي فريم scale100 يلغي gfx50 داخل النافذة لا خارجها",
          is_red(px(f, 40, 44, .5)) and is_black(px(f, 40, 44, 1.5))
          and is_red(px(f, 100, 44, 1.5)))
    # Bypass لكل كليب بتحذير مسبوق بمعرفه ونافذته هوية
    f, rep = apply3("win-bypass", {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "inspector": {"enabled": False, "mode": "screen",
                       "zoomX": 50}},
        {"clip": "b", "start": 2, "end": 3,
         "inspector": {"flipH": True}}]})
    check("Bypass per-clip تحذير مسبوق بالمعرف ونافذة هوية",
          any(w.startswith("a: ") and "Bypass" in w
              for w in rep["warnings"])
          and is_red(px(f, 40, 44, .5))
          and is_blue(px(f, 40, 44, 2.5)))
    # الكل محايد بلا ملفات
    neutral_out = os.path.join(tmp, "win-neutral.mp4")
    r = tr.apply_transform_file(src3, {"clips": [
        {"clip": "a", "start": 0, "end": 1, "inspector": {}},
        {"clip": "b", "start": 2, "end": 3,
         "keyframes": {"tracks": {"scale": [{"t": 0, "v": 100}]}}}],
        "gfx": {"scale": 100, "rot": 0, "opacity": 100}},
        out=neutral_out)
    check("كل الكليبات محايدة applied=False بلا ملفات",
          not r["applied"] and not os.path.exists(neutral_out)
          and hashlib.sha256(open(src3, "rb").read()).hexdigest()
          == h3 and len(r["clips"]) == 2 and r["segments"] == [])
    # gfx وحده بلا كليبات
    f, rep = apply3("win-gfxonly",
                    {"clips": [], "gfx": {"scale": 50}})
    check("gfx وحده clips فارغة يطبق عالميًا بمقطع واحد",
          rep["applied"] and is_black(px(f, 40, 44, 1.5))
          and is_red(px(f, 100, 44, 1.5))
          and len(rep["segments"]) == 1
          and rep["segments"][0]["clip"] is None)
    # قديم بسلوكه الحرفي على البرنامج كاملًا + تحذير معلن
    f, rep = apply3("win-legacy", {"clip": "x", "clip_start": 0,
                                   "inspector": {"flipH": True}})
    check("صيغة قديمة Flip على البرنامج كاملًا بتحذير معلن",
          is_blue(px(f, 40, 44, .5)) and is_blue(px(f, 40, 44, 1.5))
          and is_blue(px(f, 40, 44, 2.5))
          and any("قديمة" in w for w in rep["warnings"])
          and rep["segments"][0].get("legacy") is True)
    # end متجاوز المدة قليلًا يُقص بتحذير مسمّى لا رفض
    f, rep = apply3("win-endtrim", {"clips": [
        {"clip": "b", "start": 2, "end": 3.4,
         "inspector": {"flipH": True}}]})
    check("end بعد المدة يُقص بتحذير مسمّى والنافذة تعمل",
          any(w.startswith("b: ") and "قُص" in w
              for w in rep["warnings"])
          and rep["clips"][0]["end"] <= 3.01
          and is_blue(px(f, 40, 44, 2.5))
          and is_red(px(f, 40, 44, 1.5)))
    # حد غير مصطف يُقرّب لإطار بتحذير انزياح
    f, rep = apply3("win-misalign", {"clips": [
        {"clip": "a", "start": 1.04, "end": 2,
         "inspector": {"flipH": True}}]})
    check("حد 1.04 عند 10fps يُقرّب إلى 1.0 بتحذير انزياح",
          any(w.startswith("a: ") and "انزياح" in w
              for w in rep["warnings"])
          and is_red(px(f, 40, 44, .9))
          and is_blue(px(f, 40, 44, 1.0)))
    # start بعد مدة البرنامج رفض صفر ناتج
    bad_start = os.path.join(tmp, "win-badstart.mp4")
    try:
        tr.apply_transform_file(src3, {"clips": [
            {"clip": "z", "start": 3.5, "end": 4,
             "inspector": {"flipH": True}}]}, out=bad_start)
        check("start بعد المدة مرفوض صفر ناتج", False)
    except ValueError:
        check("start بعد المدة مرفوض صفر ناتج",
              not os.path.exists(bad_start)
              and hashlib.sha256(
                  open(src3, "rb").read()).hexdigest() == h3)
    # HDR مع Blend فعال في كليب رفض مسمّى صفر ناتج
    hdr_win = os.path.join(tmp, "win-hdr.mp4")
    try:
        tr.apply_transform_file(hdr, {"clips": [
            {"clip": "a", "start": 0, "end": 1,
             "inspector": {"mode": "screen"}}]}, out=hdr_win)
        check("HDR+Blend في كليب مرفوض صفر ناتج", False)
    except ValueError as e:
        check("HDR+Blend في كليب مرفوض صفر ناتج",
              not os.path.exists(hdr_win) and "a:" in str(e))
    # crossfade حدود النوافذ opt-in: غائب/صفر = قطع صلب حرفيًا،
    # و400ms يمزج عبر نسخة الفجوة داخل النافذة بلا تغيير مدة/وسط
    for _bad in (-1, 501, "x", True, float("inf"), float("nan")):
        rejects(f"crossfade_ms مرفوضة {_bad!r}",
                {"clips": [], "crossfade_ms": _bad})
    check("crossfade خطة: 50 مقبولة وغائبة صفر",
          tr.transform_plan({"clips": [], "crossfade_ms": 50})
          ["crossfade_ms"] == 50
          and tr.transform_plan({"clips": []})["crossfade_ms"] == 0)
    rejects("crossfade_ms مع صيغة قديمة مرفوضة (clips فقط)",
            {"inspector": {"flipH": True}, "crossfade_ms": 50})
    xf_bad = os.path.join(tmp, "win-xf-bad.mp4")
    try:
        tr.apply_transform_file(src3, {"clips": [
            {"clip": "a", "start": 1, "end": 2,
             "inspector": {"flipH": True}}],
            "crossfade_ms": 501}, out=xf_bad)
        check("crossfade فاسدة عند التطبيق رفض مسمّى وصفر ناتج",
              False)
    except ValueError as e:
        check("crossfade فاسدة عند التطبيق رفض مسمّى وصفر ناتج",
              "crossfade_ms" in str(e)
              and not os.path.exists(xf_bad)
              and hashlib.sha256(
                  open(src3, "rb").read()).hexdigest() == h3)
    xf_neutral = os.path.join(tmp, "win-xf-neutral.mp4")
    r = tr.apply_transform_file(src3, {"clips": [
        {"clip": "a", "start": 0, "end": 1, "inspector": {}}],
        "crossfade_ms": 400}, out=xf_neutral)
    check("crossfade مع كل محايد: applied=False بلا ملفات ولا لمس",
          not r["applied"] and r["crossfade_ms"] == 400
          and not os.path.exists(xf_neutral)
          and hashlib.sha256(
              open(src3, "rb").read()).hexdigest() == h3)
    _xf_spec = {"clips": [{"clip": "a", "start": 1, "end": 2,
                           "inspector": {"flipH": True}}]}
    _graphs = {}
    for _name, _spec in (("hard", _xf_spec),
                         ("zero", {**_xf_spec, "crossfade_ms": 0}),
                         ("xf", {**_xf_spec,
                                 "crossfade_ms": 400})):
        _graphs[_name] = tr._clips_graph(
            tr.transform_plan(_spec), 320, 90, 10, 3.0, 30,
            {"matrix": "bt709", "range": "tv"})[0]
    check("crossfade غائب/صفر: نص الغراف حرفيًا واحد و400 يختلف",
          _graphs["hard"] == _graphs["zero"]
          and "lutyuv" not in _graphs["hard"]
          and "lutyuv" in _graphs["xf"]
          and _graphs["xf"] != _graphs["hard"])

    def vmd5(f):
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", f, "-map", "0:v",
             "-f", "framemd5", "-"], capture_output=True, text=True)
        return [ln.split(",")[-1].strip()
                for ln in r.stdout.splitlines()
                if ln and not ln.startswith("#")]

    def flip_ratio(f, frame):
        c = px(f, 40, 44, frame / 10)
        return c[2] / max(1, c[0] + c[2])

    _xf_outs = {}
    for _name, _spec in (("hard", _xf_spec),
                         ("zero", {**_xf_spec, "crossfade_ms": 0}),
                         ("xf", {**_xf_spec,
                                 "crossfade_ms": 400})):
        _xf_outs[_name] = apply3(f"win-xf-{_name}", _spec)
    _fh, _ = _xf_outs["hard"]
    _fz, _repz = _xf_outs["zero"]
    _fx, _repx = _xf_outs["xf"]
    check("crossfade غائب قطع صلب وصفر framemd5 حرفيًا كالغائب",
          flip_ratio(_fh, 9) <= 0.02 and flip_ratio(_fh, 10) >= 0.95
          and flip_ratio(_fh, 19) >= 0.95
          and flip_ratio(_fh, 20) <= 0.02
          and vmd5(_fz) == vmd5(_fh) and _repz["crossfade_ms"] == 0)
    _r = {fr: flip_ratio(_fx, fr)
          for fr in (9, 10, 11, 12, 13, 15, 16, 19, 20)}
    _n, _d = frames_dur(_fx)
    check(f"crossfade ‏400ms مقاس smoothstep {_r} ومدة/إطارات ثابتة",
          _r[9] <= 0.02 and _r[20] <= 0.02
          and abs(_r[10] - 0.043) <= 0.03
          and abs(_r[11] - 0.316) <= 0.04
          and abs(_r[12] - 0.684) <= 0.04
          and abs(_r[13] - 0.957) <= 0.04
          and _r[15] >= 0.95
          and abs(_r[16] - 0.957) <= 0.04
          and abs(_r[19] - 0.043) <= 0.03
          and _n == 30 and abs(_d - 3.0) < .05
          and _repx["crossfade_ms"] == 400)
    check("crossfade: صوت copy حرفيًا ولا tmp متبقٍّ",
          amd5(_fx) == amd5(src3) and amd5(src3)
          and not [x for x in os.listdir(tmp)
                   if x.endswith(".mp4") and x.startswith("tmp")])
    # متجاوران: يمران بنسخة الفجوة عند الحد لا مزج Flip↔Crop مباشر
    f, _ = apply3("win-xf-adj", {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "inspector": {"flipH": True}},
        {"clip": "b", "start": 1, "end": 2,
         "inspector": {"cropL": 45}}], "crossfade_ms": 400})
    check("crossfade متجاوران: وسطا Flip/Crop كاملان والحد عبر الهوية",
          is_blue(px(f, 40, 44, .5)) and is_black(px(f, 40, 44, 1.5))
          and flip_ratio(f, 9) <= 0.1
          and px(f, 40, 44, 1.0)[0] > 200
          and px(f, 40, 44, 1.0)[2] < 60
          and is_red(px(f, 40, 44, 2.5)))
    # الأساس نسخة الفجوة gfx لا الخام: حافة النافذة gfx50 أحمر
    # عند x100 وأسود عند x8، ووسطها Flip+gfx أزرق عند x100
    f, _ = apply3("win-xf-gfx", {"clips": [
        {"clip": "a", "start": 1, "end": 2,
         "inspector": {"flipH": True}}],
        "gfx": {"scale": 50, "rot": 0, "opacity": 100},
        "crossfade_ms": 400})
    check("crossfade أساسه نسخة الفجوة gfx50 لا الهوية الخام",
          is_red(px(f, 100, 44, .5)) and is_black(px(f, 8, 44, .5))
          and px(f, 100, 44, 1.0)[0] > 200
          and is_black(px(f, 8, 44, 1.0))
          and is_blue(px(f, 100, 44, 1.5)))
    # نافذة تغطي البرنامج كاملًا: منحدر عند الطرفين بمقطع واحد
    f, rep = apply3("win-xf-full", {"clips": [
        {"clip": "a", "start": 0, "end": 3,
         "inspector": {"flipH": True}}], "crossfade_ms": 400})
    check("crossfade نافذة كاملة البرنامج: حافتان≈هوية ووسط Flip",
          len(rep["segments"]) == 1
          and flip_ratio(f, 0) <= 0.1 and flip_ratio(f, 15) >= 0.95
          and flip_ratio(f, 29) <= 0.1
          and frames_dur(f)[0] == 30)
    # قصير: إطاران نصف مزج، وإطار واحد قطع صلب معلن
    f, _ = apply3("win-xf-two", {"clips": [
        {"clip": "a", "start": 1, "end": 1.2,
         "inspector": {"flipH": True}}], "crossfade_ms": 500})
    check("crossfade نافذة إطارين: نصف مزج في الإطارين وفجوة هوية",
          abs(flip_ratio(f, 10) - 0.5) <= 0.08
          and abs(flip_ratio(f, 11) - 0.5) <= 0.08
          and flip_ratio(f, 12) <= 0.02)
    f, _ = apply3("win-xf-one", {"clips": [
        {"clip": "a", "start": 1, "end": 1.1,
         "inspector": {"flipH": True}}], "crossfade_ms": 500})
    check("crossfade نافذة إطار واحد: قطع صلب كامل معلن",
          flip_ratio(f, 10) >= 0.95 and flip_ratio(f, 11) <= 0.02)
    # crossfade_adjacent opt-in صريح: مزج مباشر بين درجتي
    # متجاورين حول الحد بلا هوية؛ غائب/False حرفيًا كما كان
    _adj_spec = {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "inspector": {"flipH": True}},
        {"clip": "b", "start": 1, "end": 2,
         "inspector": {"cropL": 45}}], "crossfade_ms": 400}
    for _bad in (1, "yes", None, 0.5):
        rejects(f"crossfade_adjacent غير bool مرفوضة {_bad!r}",
                {**_adj_spec, "crossfade_adjacent": _bad})
    rejects("crossfade_adjacent بلا crossfade_ms مرفوضة",
            {"clips": _adj_spec["clips"],
             "crossfade_adjacent": True})
    rejects("crossfade_adjacent مع crossfade_ms=0 مرفوضة",
            {**_adj_spec, "crossfade_ms": 0,
             "crossfade_adjacent": True})
    rejects("crossfade_adjacent بلا زوج متجاور (فجوة) مرفوضة",
            {"clips": [
                {"clip": "a", "start": 0, "end": 1,
                 "inspector": {"flipH": True}},
                {"clip": "b", "start": 2, "end": 3,
                 "inspector": {"cropL": 45}}],
             "crossfade_ms": 400, "crossfade_adjacent": True})
    rejects("crossfade_adjacent مع صيغة قديمة مرفوضة",
            {"inspector": {"flipH": True},
             "crossfade_adjacent": True})
    check("adjacent غائب/False: خطة وغراف حرفيًا بلا مفتاح جديد",
          tr.transform_plan(_adj_spec)
          == tr.transform_plan({**_adj_spec,
                                "crossfade_adjacent": False})
          and "crossfade_adjacent"
          not in tr.transform_plan(_adj_spec)
          and tr._clips_graph(
              tr.transform_plan(_adj_spec), 320, 90, 10, 3.0, 30,
              {"matrix": "bt709", "range": "tv"})[0]
          == tr._clips_graph(
              tr.transform_plan({**_adj_spec,
                                 "crossfade_adjacent": False}),
              320, 90, 10, 3.0, 30,
              {"matrix": "bt709", "range": "tv"})[0]
          != tr._clips_graph(
              tr.transform_plan({**_adj_spec,
                                 "crossfade_adjacent": True}),
              320, 90, 10, 3.0, 30,
              {"matrix": "bt709", "range": "tv"})[0])
    _adj_bad = os.path.join(tmp, "win-xfadj-bad.mp4")
    try:
        tr.apply_transform_file(src3, {"clips": [
            {"clip": "a", "start": 0, "end": 1,
             "inspector": {"flipH": True}},
            {"clip": "b", "start": 2, "end": 3,
             "inspector": {"cropL": 45}}],
            "crossfade_ms": 400, "crossfade_adjacent": True},
            out=_adj_bad)
        check("adjacent غير متجاورة عند التطبيق رفض صفر ناتج",
              False)
    except ValueError as e:
        check("adjacent غير متجاورة عند التطبيق رفض صفر ناتج",
              "crossfade_adjacent" in str(e)
              and not os.path.exists(_adj_bad)
              and hashlib.sha256(
                  open(src3, "rb").read()).hexdigest() == h3)
    _adj_tiny = os.path.join(tmp, "win-xfadj-tiny.mp4")
    try:
        tr.apply_transform_file(src3, {"clips": [
            {"clip": "a", "start": 1, "end": 1.1,
             "inspector": {"flipH": True}},
            {"clip": "b", "start": 1.1, "end": 1.2,
             "inspector": {"cropL": 45}}],
            "crossfade_ms": 400, "crossfade_adjacent": True},
            out=_adj_tiny)
        check("adjacent زوج إطار/إطار رفض مسمّى صفر ناتج", False)
    except ValueError as e:
        check("adjacent زوج إطار/إطار رفض مسمّى صفر ناتج",
              "إطار واحد" in str(e)
              and not os.path.exists(_adj_tiny))
    # برهان بكسل: Flip[0,1] ثم Crop[1,2] عند x40 أزرق->أسود
    # مباشرة (R≈0 طوال منحدر 6..13، لا أحمر هوية كما عبر
    # الفجوة)، smoothstep حول الحد 10 بمنحدر 4+4 إطارات
    f, _rep_adj = apply3("win-xfadj", {**_adj_spec,
                                       "crossfade_adjacent": True})
    _px = {fr: px(f, 40, 44, fr / 10) for fr in range(30)}
    _exp_b = {6: 252, 7: 231, 8: 195, 9: 150, 10: 103, 11: 58,
              12: 24, 13: 2}
    _n, _d = frames_dur(f)
    check(f"adjacent مزج مباشر smoothstep بلا هوية "
          f"{ {fr: _px[fr] for fr in range(6, 14)} }",
          all(abs(_px[fr][2] - _exp_b[fr]) <= 14
              and _px[fr][0] < 30 for fr in _exp_b)
          and _rep_adj["crossfade_adjacent"] is True
          and _rep_adj["adjacent_pairs"] == [["a", "b"]]
          and [x["adjacent_direct"]
               for x in _rep_adj["segments"]]
          == [True, True, False])
    check("adjacent وسطا الدرجتين وفجوة هوية وطرفان خارجيان",
          is_blue(_px[4]) and is_blue(_px[5])
          and is_black(_px[14]) and is_black(_px[15])
          and _px[0][0] > 200 and _px[19][0] > 200
          and is_red(_px[25]) and _n == 30
          and abs(_d - 3.0) < .05)
    check("adjacent صوت copy حرفيًا ولا tmp متبقٍّ",
          amd5(f) == amd5(src3) and amd5(src3)
          and not [x for x in os.listdir(tmp)
                   if x.endswith(".mp4") and x.startswith("tmp")])
    # False عند التطبيق: framemd5 وحمولة كالغائب حرفيًا
    _f_off, _rep_off = apply3("win-xfadj-off", _adj_spec)
    _f_false, _rep_false = apply3(
        "win-xfadj-false",
        {**_adj_spec, "crossfade_adjacent": False})
    check("adjacent False تطبيقًا framemd5 كالغائب وبلا مفتاح",
          vmd5(_f_false) == vmd5(_f_off)
          and "crossfade_adjacent" not in _rep_off
          and "crossfade_adjacent" not in _rep_false
          and _rep_false["segments"] == _rep_off["segments"])
    # جار هويته مطلقة يُرندر قسرًا: ذيله يمزج نحو Flip التالي
    f, _ = apply3("win-xfadj-ident", {"clips": [
        {"clip": "a", "start": 0, "end": 1, "inspector": {}},
        {"clip": "b", "start": 1, "end": 2,
         "inspector": {"flipH": True}}],
        "crossfade_ms": 400, "crossfade_adjacent": True})
    check("adjacent جار هوية: قبل الحد مزج نحو التالي لا قطع",
          flip_ratio(f, 5) <= 0.02
          and abs(flip_ratio(f, 9) - 0.42) <= 0.06
          and abs(flip_ratio(f, 10) - 0.58) <= 0.06
          and flip_ratio(f, 15) >= 0.95
          and is_red(px(f, 40, 44, 2.5)))
    # سلسلة ثلاثة متجاورة: حدّان مباشران بلا أحمر هوية
    f, _rep_chain = apply3("win-xfadj-chain", {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "inspector": {"flipH": True}},
        {"clip": "b", "start": 1, "end": 2,
         "inspector": {"cropL": 45}},
        {"clip": "c", "start": 2, "end": 3,
         "inspector": {"flipH": True}}],
        "crossfade_ms": 400, "crossfade_adjacent": True})
    check("adjacent سلسلة Flip/Crop/Flip حدّان مباشران",
          _rep_chain["adjacent_pairs"] == [["a", "b"], ["b", "c"]]
          and px(f, 40, 44, .9)[0] < 30
          and px(f, 40, 44, 1.0)[0] < 30
          and is_black(px(f, 40, 44, 1.5))
          and px(f, 40, 44, 1.9)[0] < 30
          and px(f, 40, 44, 2.0)[0] < 30
          and is_blue(px(f, 40, 44, 2.5))
          and frames_dur(f)[0] == 30)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

prog = open(os.path.join(HERE, "برنامج.py"), encoding="utf-8").read()
for name, needle in [
        ("ربط قانوني loader", "def transform_mod()"),
        ("مفتاح واجهة opt-in", "rzTransformExportToggle"),
        ("refresh واجهة", "__rzRefreshTransformExport"),
        ("clips نوافذ واجهة", "var out={clips:clips,"),
        ("حالات لكل كليب واجهة", "insStates[id]"),
        ("ملخص نوافذ تصدير", "لكل كليب في نافذته فقط"),
        ("API transform", 'transform=b.get("transform")'),
        ("Auto-Key معاينة", "rzDmAutoKey"),
        ("Bypass معاينة", "rzDmBypass"),
        ("زوم عارض معاينة", "rzDmZoomIn")]:
    check(name, needle in prog)

print(f"\nTransform: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
