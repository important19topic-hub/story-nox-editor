#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Power Window للتصدير: صيغة حالة/JSON واجهة برنامج.py،
تحقق صارم برفض مسمّى وصفر ناتج (شكل مجهول وhighlight مفعّلًا
وHDR)، هوية opt-in بلا ملفات (مطفأ/opacity=0/تصحيحان صفريان)،
رياضيات بايثون مقابل قيم PowerWindowLogic JS حرفية مستخرجة
بـnode من برنامج.py، برهان بكسلي شبكة كاملة عبر geq مقابل
الصيغة النقية بسماحية معلنة ±1 (ellipse/rect/polygon مع
feather/invert/opacity)، وملف ffmpeg داخل/خارج القناع ±4
(تكميم YUV) وإحلال ذري بلا كتابة فوق قائم وصوت منسوخ،
وcrossfade_ms opt-in عند حدود نوافذ clips[] (غائب/صفر = قطع
صلب حرفيًا، و400ms منحدر smoothstep مقاس عبر الهوية).
التشغيل: python3 اختبارات-power-window-تصدير.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "power_window_export", os.path.join(HERE, "power-window-تصدير.py"))
q = importlib.util.module_from_spec(_spec)
sys.modules["power_window_export"] = q
_spec.loader.exec_module(q)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def rejects(name, spec, needle=""):
    try:
        q.power_window_plan(spec)
    except q.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


TMP = tempfile.mkdtemp(prefix="power-window-اختبار-")
SOLID = (180, 90, 60)
SPEC = {"enabled": True, "shape": "ellipse", "cx": 0.5, "cy": 0.5,
        "w": 0.5, "h": 0.5, "feather": 0, "opacity": 100,
        "inside": {"exposure": 50}, "outside": {"exposure": -50}}


def make_src(path, mode="709"):
    """مصدر لون معلوم واحد 192x128 ← yuv420p bt709/tv
    (mode=none بلا وسم لون، mode=hdr موسوم PQ)."""
    frame = bytes(SOLID) * (192 * 128)
    vf = ("scale=in_range=pc:out_range=tv:out_color_matrix=bt709,"
          "format=yuv420p")
    tags = ["-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-color_range", "tv"]
    if mode == "none":
        vf += (",setparams=range=unknown:color_primaries=unknown"
               ":color_trc=unknown:colorspace=unknown")
        tags = []
    elif mode == "hdr":
        vf = ("scale=in_range=pc:out_range=tv:out_color_matrix=bt2020,"
              "format=yuv420p10le,setparams=range=limited"
              ":color_primaries=bt2020:color_trc=smpte2084"
              ":colorspace=bt2020nc")
        tags = ["-color_primaries", "bt2020", "-color_trc",
                "smpte2084", "-colorspace", "bt2020nc",
                "-color_range", "tv"]
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "192x128",
           "-r", "10", "-i", "-",
           "-f", "lavfi", "-i", "sine=frequency=440:d=0.5",
           "-vf", vf, "-c:v", "libx264", "-crf", "8",
           "-preset", "veryfast"] + tags + \
          ["-c:a", "aac", "-shortest", path]
    r = subprocess.run(cmd, input=frame * 5, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def mean_crop(path, x, y):
    """متوسط RGB لقصاصة 32x32 عند (x,y)."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf",
         f"crop=32:32:{x}:{y},"
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,"
         "format=rgb24", "-f", "rawvideo", "-"], capture_output=True)
    d = p.stdout
    n = len(d) // 3
    assert n > 0, path
    return tuple(sum(d[i::3]) / n for i in range(3))


def audio_md5(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map",
                        "0:a", "-c", "copy", "-f", "md5", "-"],
                       capture_output=True, text=True)
    return p.stdout.strip()


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def leftovers():
    return [f for f in os.listdir(TMP)
            if f.startswith(".power-window")]


# ------------------------------------------------ خطة/تحقق بلا رندر
p = q.power_window_plan(None)
check("None هوية applied=False بلا فلتر ولا reencode",
      p["applied"] is False and p["identity"] and p["filter"] == ""
      and p["standalone_reencode"] is False)
p = q.power_window_plan({"enabled": False, "highlight": True,
                         "inside": {"exposure": 80}})
check("مطفأ مع highlight وتصحيح: هوية opt-in بلا رفض",
      p["applied"] is False and p["identity"])
p = q.power_window_plan({"inside": {"exposure": 80}})
check("غياب enabled: هوية (opt-in صريح مطلوب)",
      p["applied"] is False and p["identity"])
p = q.power_window_plan({"enabled": True, "opacity": 0,
                         "inside": {"exposure": 80},
                         "outside": {"saturation": -80}})
check("opacity=0 مع تصحيحين: هوية",
      p["applied"] is False and p["identity"])
p = q.power_window_plan({"enabled": True, "invert": True,
                         "feather": 50, "shape": "polygon"})
check("مفعّل بتصحيحين صفريين: هوية مهما الشكل/invert/feather",
      p["applied"] is False and p["identity"])
rejects("highlight مفعّلًا مرفوض مسمّى لا يُحرق في التصدير",
        {"enabled": True, "highlight": True,
         "inside": {"exposure": 20}}, "highlight")
rejects("highlight مفعّلًا يرفض ولو opacity=0 (يتجاوزه بالمعاينة)",
        {"enabled": True, "highlight": True, "opacity": 0},
        "highlight")
p = q.power_window_plan(SPEC)
check("حالة جزئية: الغائب افتراضي الواجهة والفلتر geq وreencode معلن",
      p["applied"] and p["standalone_reencode"]
      and p["power_window"]["rotation"] == 0
      and p["power_window"]["points"][0] == {"x": 0.32, "y": 0.28}
      and p["power_window"]["inside"]
      == {"exposure": 50, "contrast": 0, "saturation": 0}
      and p["filter"].startswith("geq="))
p = q.power_window_plan({"enabled": True, "cx": 0.123456,
                         "inside": {"exposure": 20}})
check("cx يُقرّب r4 كتطبيع الواجهة", p["power_window"]["cx"] == 0.1235)
payload = {"tool": "Story Nox Power Window", "version": 1,
           "powerWindow": SPEC, "stats": None, "note": "معاينة"}
p = q.power_window_plan(payload)
check("payload الواجهة المصدّر مقبول spec_format=payload",
      p["applied"] and p["spec_format"] == "payload")
p = q.power_window_plan(json.dumps(payload))
check("payload كنص JSON مقبول spec_format=json",
      p["applied"] and p["spec_format"] == "json")
p = q.power_window_plan('{"enabled":true,"invert":true,'
                        '"inside":{"exposure":40}}')
check("invert فعّال مع تحذير مسمّى",
      p["applied"] and any("invert" in w for w in p["warnings"]))
p = q.power_window_plan({"enabled": True, "shape": "polygon",
                         "rotation": 30,
                         "inside": {"exposure": 40}})
check("rotation مضلع: تحذير أنه لا يدخل الوزن كالمعاينة",
      p["applied"] and any("rotation" in w for w in p["warnings"]))

rejects("قاموس فارغ مرفوض", {}, "غير فارغ")
rejects("مفتاح مجهول مرفوض", {"enabled": True, "foo": 1}, "مجهول")
rejects("شكل مجهول مرفوض مسمّى",
        {"enabled": True, "shape": "circle",
         "inside": {"exposure": 10}}, "شكل مجهول")
rejects("شكل غير نصي مرفوض", {"enabled": True, "shape": 3},
        "شكل مجهول")
rejects("enabled غير منطقي مرفوض", {"enabled": 1}, "منطقية")
rejects("showHandles غير منطقي مرفوض",
        {"enabled": True, "showHandles": "yes"}, "منطقية")
rejects("cx خارج [0,1] مرفوض بلا تلجيم صامت",
        {"enabled": True, "cx": 1.2}, "خارج")
rejects("w تحت 0.05 مرفوض", {"enabled": True, "w": 0.01}, "خارج")
rejects("feather فوق 50 مرفوض", {"enabled": True, "feather": 51},
        "خارج")
rejects("opacity غير صحيح مرفوض (منزلق خطوة 1)",
        {"enabled": True, "opacity": 50.5}, "صحيحًا")
rejects("rotation فوق 180 مرفوض",
        {"enabled": True, "rotation": 181}, "خارج")
rejects("قيمة نصية مرفوضة", {"enabled": True, "cx": "0.5"}, "عددًا")
rejects("NaN بايثون مرفوض", {"enabled": True, "cx": math.nan},
        "عددًا")
rejects("Infinity مرفوض", {"enabled": True, "cy": math.inf},
        "عددًا")
rejects("NaN في JSON مرفوض", '{"enabled":true,"cx":NaN}',
        "غير منتهٍ")
rejects("مفتاح مكرر في JSON مرفوض",
        '{"enabled":true,"cx":0.4,"cx":0.6}', "مكرر")
rejects("JSON ليس كائنًا مرفوض", "[1,2]", "ليس كائن")
rejects("points أقل من 3 مرفوضة بلا استبدال صامت",
        {"enabled": True, "shape": "polygon",
         "points": [{"x": 0.1, "y": 0.1}, {"x": 0.9, "y": 0.9}]},
        "أقل من 3")
rejects("points أكثر من 32 مرفوضة بلا اقتطاع صامت",
        {"enabled": True, "shape": "polygon",
         "points": [{"x": 0.5, "y": 0.5}] * 33}, "أكثر من 32")
rejects("نقطة بلا y مرفوضة",
        {"enabled": True, "shape": "polygon",
         "points": [{"x": 0.1}, {"x": 0.9, "y": 0.1},
                    {"x": 0.5, "y": 0.9}]}, "بلا x/y")
rejects("نقطة x خارج [0,1] مرفوضة",
        {"enabled": True, "shape": "polygon",
         "points": [{"x": 1.5, "y": 0.1}, {"x": 0.9, "y": 0.1},
                    {"x": 0.5, "y": 0.9}]}, "خارج")
rejects("مفتاح مجهول في نقطة مرفوض",
        {"enabled": True, "shape": "polygon",
         "points": [{"x": 0.1, "y": 0.1, "z": 0},
                    {"x": 0.9, "y": 0.1}, {"x": 0.5, "y": 0.9}]},
        "مجهول")
rejects("selPoint خارج النقاط مرفوض",
        {"enabled": True, "selPoint": 6}, "خارج")
rejects("inside ليست قاموسًا مرفوضة",
        {"enabled": True, "inside": 5}, "قاموس")
rejects("مفتاح مجهول في inside مرفوض",
        {"enabled": True, "inside": {"gamma": 10}}, "مجهول")
rejects("exposure فوق 100 مرفوض",
        {"enabled": True, "inside": {"exposure": 101}}, "خارج")
rejects("saturation غير صحيح مرفوض",
        {"enabled": True, "outside": {"saturation": 10.5}}, "صحيحًا")
rejects("payload بلا powerWindow مرفوض",
        {"tool": "Story Nox Power Window", "version": 1},
        "بلا powerWindow")
rejects("tool غريب في payload مرفوض",
        {"tool": "Other", "powerWindow": SPEC}, "tool")
rejects("version غير مدعومة مرفوضة",
        {"version": 2, "powerWindow": SPEC}, "version")
rejects("stats فاسدة في payload مرفوضة",
        {"powerWindow": SPEC, "stats": 5}, "stats")
rejects("مفتاح مجهول بجانب الحالة مرفوض",
        {"enabled": True, "powerWindow": SPEC}, "مجهول")
rejects("قيمة فاسدة تُرفض ولو مطفأة (التحقق يسبق الهوية)",
        {"enabled": False, "feather": 99}, "خارج")

# -------------------------------- رياضيات مقابل قيم JS حرفية
# القيم التالية مخرجات PowerWindowLogic نفسه من برنامج.py
# (استُخرج وشُغّل بـnode) لبكسل (180,90,60).
JS_CASES = {
    "ellipse": (
        {"enabled": True, "shape": "ellipse", "cx": 0.5, "cy": 0.45,
         "w": 0.55, "h": 0.6, "rotation": 25, "feather": 30,
         "opacity": 80,
         "inside": {"exposure": 20, "contrast": 10,
                    "saturation": -30},
         "outside": {"exposure": -25, "contrast": 5,
                     "saturation": 40}},
        [(0.5, 0.45, [193, 108, 80, 1]), (0.1, 0.1, [162, 65, 33, 0]),
         (0.72, 0.6, [183, 94, 64, 0.6659]),
         (0.5, 0.2, [193, 108, 80, 1]),
         (0.85, 0.85, [162, 65, 33, 0]),
         (0.3, 0.75, [162, 65, 33, 0])],
        {"count": 48, "selected": 12, "meanWeight": 0.2514,
         "selectedPct": 25}, [162, 65, 33, 255], [193, 108, 80, 255]),
    "rect": (
        {"enabled": True, "shape": "rect", "cx": 0.4, "cy": 0.6,
         "w": 0.5, "h": 0.4, "rotation": -15, "feather": 0,
         "opacity": 100, "invert": True,
         "inside": {"exposure": -10},
         "outside": {"exposure": 15, "contrast": -20,
                     "saturation": 10}},
        [(0.5, 0.45, [198, 107, 76, 0]), (0.1, 0.1, [162, 81, 54, 1]),
         (0.72, 0.6, [162, 81, 54, 1]),
         (0.5, 0.2, [162, 81, 54, 1]),
         (0.85, 0.85, [162, 81, 54, 1]),
         (0.3, 0.75, [198, 107, 76, 0])],
        {"count": 48, "selected": 37, "meanWeight": 0.7708,
         "selectedPct": 77.0833}, [162, 81, 54, 255],
        [198, 107, 76, 255]),
    "polygon": (
        {"enabled": True, "shape": "polygon", "feather": 20,
         "opacity": 65, "invert": True,
         "points": [{"x": 0.2, "y": 0.2}, {"x": 0.8, "y": 0.25},
                    {"x": 0.7, "y": 0.8}, {"x": 0.3, "y": 0.75}],
         "inside": {"exposure": 30, "contrast": -10,
                    "saturation": 20},
         "outside": {"exposure": -15, "contrast": 15,
                     "saturation": -40}},
        [(0.5, 0.45, [146, 80, 59, 0]),
         (0.1, 0.1, [219, 106, 68, 1]),
         (0.72, 0.6, [166, 87, 61, 0.2669]),
         (0.5, 0.2, [208, 102, 66, 0.8428]),
         (0.85, 0.85, [219, 106, 68, 1]),
         (0.3, 0.75, [183, 93, 63, 0.5])],
        {"count": 48, "selected": 32, "meanWeight": 0.6918,
         "selectedPct": 66.6667}, [219, 106, 68, 255],
        [146, 80, 59, 255]),
}
for name, (st, samples, stats, first, mid) in JS_CASES.items():
    got = [q.apply_pixel(*SOLID, st, x, y) for x, y, _ in samples]
    check(f"apply_pixel بايثون = JS حرفيًا ({name}: داخل/حافة/خارج)",
          got == [exp for _, _, exp in samples], str(got))
    data = []
    for _ in range(48):
        data += [*SOLID, 255]
    got_stats = q.process(data, 8, 6, st)
    check(f"process بايثون = JS حرفيًا ({name}: إحصاء وأول/وسط بكسل)",
          got_stats == stats and data[:4] == first
          and data[27 * 4:27 * 4 + 4] == mid,
          f"{got_stats} {data[:4]} {data[27 * 4:27 * 4 + 4]}")
check("correct بايثون = JS حرفيًا (تشبع/قصّ/رمادي)",
      q.correct(200, 40, 30, {"exposure": 20, "contrast": 10,
                              "saturation": -30}) == (201, 53, 44)
      and q.correct(10, 250, 128, {"exposure": -50, "contrast": 50,
                                   "saturation": 100}) == (0, 168, 0)
      and q.correct(128, 128, 128, {"exposure": 0, "contrast": 0,
                                    "saturation": 0}) == (128, 128, 128))
n = q.normalize({"shape": "circle", "cx": 2, "w": 0.01, "feather": 99,
                 "opacity": -5, "points": [{"x": 0.1, "y": 0.2}],
                 "inside": {"exposure": 500}})
check("normalize بايثون متسامحة = JS (تلجيم/افتراض/نقاط افتراضية)",
      n["shape"] == "ellipse" and n["cx"] == 1 and n["w"] == 0.05
      and n["feather"] == 50 and n["opacity"] == 0
      and len(n["points"]) == 6 and n["inside"]["exposure"] == 100)
check("contains: مركز البيضاوي داخل والركن خارج بلا feather/invert",
      q.contains(0.5, 0.5, {"shape": "ellipse", "invert": True,
                            "feather": 50})
      and not q.contains(0.02, 0.02, {"shape": "ellipse"}))

# شبكة بكسلات كاملة عبر geq الخام مقابل الصيغة النقية (بلا YUV)
random.seed(7)
W, H = 64, 48
px = [(random.randrange(256), random.randrange(256),
       random.randrange(256)) for _ in range(W * H)]
raw = bytes(v for t in px for v in t)
for name, sp in (
        ("ellipse مدوّر feather+opacity",
         JS_CASES["ellipse"][0]),
        ("rect حاد invert", JS_CASES["rect"][0]),
        ("polygon feather+invert+opacity",
         JS_CASES["polygon"][0])):
    plan = q.power_window_plan(sp)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt",
         "rgb24", "-s", f"{W}x{H}", "-i", "-", "-vf",
         "format=rgb24," + plan["filter"],
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        input=raw, capture_output=True)
    got = [tuple(r.stdout[i:i + 3])
           for i in range(0, len(r.stdout), 3)]
    errs = [max(abs(got[i][c]
                    - q.transform_rgb(
                        px[i], plan["power_window"],
                        (i % W + 0.5) / W, (i // W + 0.5) / H)[0][c])
                for c in range(3))
            for i in range(len(px))] if len(got) == len(px) else []
    check(f"geq مطابق للصيغة بسماحية معلنة ±1 ({name}): "
          f"{W * H} بكسلًا بمراكزها المطبّعة",
          r.returncode == 0 and errs and max(errs) <= 1,
          f"maxerr={max(errs) if errs else 'لا ناتج'}")

# ------------------------------------------------ برهان بكسلي ffmpeg
src = make_src(os.path.join(TMP, "مصدر.mp4"))
before_c = mean_crop(src, 80, 48)      # مركز القناع
before_o = mean_crop(src, 0, 0)        # ركن خارج القناع
check("لون المصدر معلوم مقاس قريب من المعلن ±4",
      all(abs(before_c[c] - SOLID[c]) <= 4 for c in range(3)),
      str(before_c))
dst = os.path.join(TMP, "ناتج.mp4")
rep = q.apply_power_window(src, dst, SPEC, crf=8, preset="veryfast")
after_c, after_o = mean_crop(dst, 80, 48), mean_crop(dst, 0, 0)
exp_c = q.transform_rgb(before_c, rep["power_window"], 0.5, 0.5)[0]
exp_o = q.transform_rgb(before_o, rep["power_window"], 0.05, 0.05)[0]
check("داخل القناع: تعريض +50 وبالقيمة المتوقعة ±4",
      rep["applied"] and rep["standalone_reencode"]
      and after_c[0] > before_c[0] + 60
      and all(abs(after_c[c] - exp_c[c]) <= 4 for c in range(3)),
      f"before={before_c} after={after_c} exp={exp_c}")
check("خارج القناع: تعريض -50 وبالقيمة المتوقعة ±4",
      after_o[0] < before_o[0] - 60
      and all(abs(after_o[c] - exp_o[c]) <= 4 for c in range(3)),
      f"before={before_o} after={after_o} exp={exp_o}")
check("الصوت منسوخ حرفيًا (md5 القناة متطابق)",
      audio_md5(src) == audio_md5(dst) and rep["audio"] == "copy")
check("لا ملفات مؤقتة متبقية بعد التطبيق", leftovers() == [])

# ------------------------------------------------ هوية/ذرية/رفض بلا ناتج
dst = os.path.join(TMP, "هوية.mp4")
for label, sp in (("None", None),
                  ("مطفأ", {"enabled": False,
                            "inside": {"exposure": 80}}),
                  ("opacity=0", {"enabled": True, "opacity": 0,
                                 "inside": {"exposure": 80}}),
                  ("تصحيحان صفريان", {"enabled": True,
                                       "shape": "polygon"})):
    rep = q.apply_power_window(src, dst, sp)
    check(f"{label}: applied=False ولا ملف ناتج",
          rep["applied"] is False and not os.path.exists(dst))
h0 = sha(src)
rep = q.apply_power_window_file(src, None)
check("هوية في المكان: الملف لم يُلمس (بصمة ثابتة)",
      rep["applied"] is False and sha(src) == h0
      and leftovers() == [])
sentinel = os.path.join(TMP, "قائم.mp4")
with open(sentinel, "wb") as fh:
    fh.write(b"sentinel")
try:
    q.apply_power_window(src, sentinel, SPEC)
    ok, msg = False, ""
except q.Reject as e:
    ok, msg = True, str(e)
check("ناتج قائم مع spec صالح: رفض لا كتابة فوقه وبصفر تغيير",
      ok and "قائم" in msg
      and open(sentinel, "rb").read() == b"sentinel"
      and leftovers() == [], msg)
try:
    q.apply_power_window(src, sentinel,
                         {"enabled": True, "highlight": True})
    ok = False
except q.Reject:
    ok = True
check("highlight: رفض والناتج القائم كما هو بصفر كتابة",
      ok and open(sentinel, "rb").read() == b"sentinel"
      and leftovers() == [])
corrupt = os.path.join(TMP, "فاسد.mp4")
with open(corrupt, "wb") as fh:
    fh.write(b"not a video at all")
dst = os.path.join(TMP, "من-فاسد.mp4")
try:
    q.apply_power_window(corrupt, dst, SPEC)
    ok = False
except q.Reject:
    ok = True
check("مصدر فاسد: رفض مسمّى وصفر ناتج والأصل كما هو",
      ok and not os.path.exists(dst)
      and open(corrupt, "rb").read() == b"not a video at all"
      and leftovers() == [])
try:
    q.apply_power_window(os.path.join(TMP, "غائب.mp4"), dst, SPEC)
    ok = False
except q.Reject:
    ok = True
check("مصدر غائب: رفض وصفر ناتج", ok and not os.path.exists(dst))

inplace = make_src(os.path.join(TMP, "في-المكان.mp4"))
h0, a0 = sha(inplace), audio_md5(inplace)
rep = q.apply_power_window_file(inplace, SPEC, crf=8,
                               preset="veryfast")
check("تطبيق في المكان: تغيّر الفيديو وبقي الصوت منسوخًا بلا tmp",
      rep["applied"] and sha(inplace) != h0
      and audio_md5(inplace) == a0 and leftovers() == [])

untagged = make_src(os.path.join(TMP, "بلا-وسم.mp4"), mode="none")
dst = os.path.join(TMP, "بلا-وسم-ناتج.mp4")
rep = q.apply_power_window(untagged, dst, SPEC, crf=8,
                           preset="veryfast")
check("مصدر بلا وسم لون: افتراض bt709/tv معلَن في التحذيرات",
      rep["applied"] and rep["input_color"]["assumed"]
      and any("افتُرض" in w for w in rep["warnings"]),
      str(rep["warnings"]))
hdr = make_src(os.path.join(TMP, "hdr.mp4"), mode="hdr")
dst = os.path.join(TMP, "hdr-ناتج.mp4")
try:
    q.apply_power_window(hdr, dst, SPEC)
    ok, msg = False, ""
except q.Reject as e:
    ok, msg = True, str(e)
check("مصدر HDR ‏PQ يُرفض صراحة وصفر ناتج",
      ok and "HDR" in msg and not os.path.exists(dst), msg)

# ------------------------------------------------ CLI
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "power-window-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"inside":{"exposure":20}}'],
                   capture_output=True, text=True)
check("CLI خطة: خروج 0 وapplied=true",
      r.returncode == 0 and json.loads(r.stdout)["applied"] is True)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "power-window-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"highlight":true}'],
                   capture_output=True, text=True)
check("CLI highlight: خروج 2 وسبب مسمّى",
      r.returncode == 2 and "highlight" in r.stdout)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "power-window-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"cx":0.4,"cx":0.6}'],
                   capture_output=True, text=True)
check("CLI مفتاح مكرر: خروج 2 وسبب مسمّى",
      r.returncode == 2 and "مكرر" in r.stdout)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "power-window-تصدير.py"),
                    "خطة"], capture_output=True, text=True)
check("CLI بلا spec: هوية applied=false خروج 0",
      r.returncode == 0 and json.loads(r.stdout)["applied"] is False)

# ------------------------------------------------ clips[] لكل كليب
# عتبات معلنة قبل التشغيل على مولّد موسوم (لون معلوم SOLID،
# 96x64/10fps/3ث=30 إطارًا): أ[0,1] داخل+50/خارج-50، فجوة
# [1,2] هوية، ب[2,3] داخل-50/خارج+50. مركز أ فوق الأصل+40
# وركنه تحته-40، فجوة ±4، مركز ب تحت-40 وركنه فوق+40،
# إطارات 30 كاملة وصوت copy حرفيًا.
CLIPS_SPEC = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": SPEC},
    {"clip": "b", "start": 2, "end": 3, "state": {
        "enabled": True, "shape": "ellipse", "cx": 0.5, "cy": 0.5,
        "w": 0.5, "h": 0.5, "feather": 0, "opacity": 100,
        "inside": {"exposure": -50}, "outside": {"exposure": 50}}}]}
_p = q.power_window_plan(CLIPS_SPEC)
check("clips: خطة applied وsummary نافذتين مفعّلتين وlegacy=False",
      _p["applied"] and _p["legacy"] is False
      and _p["spec_format"] == "clips"
      and _p["summary"]["clips"] == 2
      and _p["summary"]["applied_clips"] == 2
      and [w["clip"] for w in _p["summary"]["windows"]] == ["a", "b"])
check("clips: الصيغة القديمة بلا مفاتيح جديدة (مسار قائم حرفيًا)",
      "legacy" not in q.power_window_plan(SPEC)
      and "clips" not in q.power_window_plan(SPEC)
      and "legacy" not in q.power_window_plan(None))
check("clips: JSON نصي مقبول وحالة payload داخل كليب مقبولة",
      q.power_window_plan(json.dumps(CLIPS_SPEC))["applied"]
      and q.power_window_plan({"clips": [{
          "clip": "a", "start": 0, "end": 1, "state": {
              "tool": "Story Nox Power Window", "version": 1,
              "powerWindow": SPEC}}]})["applied"])
rejects("clips: خلط مع مفتاح قديم مرفوض مسمّى",
        {"clips": [], "enabled": True}, "خلط clips")
rejects("clips: مفتاح مجهول بجانب clips مرفوض",
        {"clips": [], "bogus": 1}, "مجهولة بجانب clips")
rejects("clips: نوافذ متداخلة مرفوضة (التجاور وحده مسموح)",
        {"clips": [{"clip": "a", "start": 0, "end": 2,
                    "state": SPEC},
                   {"clip": "b", "start": 1, "end": 3,
                    "state": SPEC}]}, "متداخلة")
rejects("clips: معرف مكرر مرفوض",
        {"clips": [{"clip": "a", "start": 0, "end": 1},
                   {"clip": "a", "start": 1, "end": 2}]}, "مكرر")
rejects("clips: فوق 64 كليبًا مرفوض",
        {"clips": [{"clip": f"c{i}", "start": i, "end": i + 1}
                   for i in range(65)]}, "64")
rejects("clips: highlight مفعّلًا مرفوض باسم كليبه",
        {"clips": [{"clip": "bad", "start": 0, "end": 1,
                    "state": {"enabled": True, "highlight": True,
                              "inside": {"exposure": 20}}}]},
        "bad: highlight")
rejects("clips: نافذة فارغة وحالة فاسدة مرفوضتان مسمّاتين",
        {"clips": [{"clip": "a", "start": 1, "end": 1}]}, "فارغة")
rejects("clips: حالة فاسدة مرفوضة باسم كليبها",
        {"clips": [{"clip": "z", "start": 0, "end": 1,
                    "state": {"enabled": True, "cx": 2}}]}, "z: cx")
dst = os.path.join(TMP, "clips-هوية.mp4")
rep = q.apply_power_window(src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": None},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"enabled": False, "inside": {"exposure": 80}}}]})
check("clips: الكل محايد/غائب applied=False وبلا أي ملف",
      rep["applied"] is False and not os.path.exists(dst)
      and leftovers() == [])


def make_long_src(path):
    frame = bytes(SOLID) * (96 * 64)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", "96x64", "-r", "10", "-i", "-",
         "-f", "lavfi", "-i", "sine=frequency=440:d=3",
         "-vf", "scale=in_range=pc:out_range=tv:"
                "out_color_matrix=bt709,format=yuv420p",
         "-c:v", "libx264", "-crf", "8", "-preset", "veryfast",
         "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-color_range", "tv",
         "-c:a", "aac", "-shortest", path],
        input=frame * 30, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def mean_at(path, n, x, y, s=16):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='eq(n\\,{n})',crop={s}:{s}:{x}:{y},"
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,"
         "format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-"],
        capture_output=True)
    d = p.stdout
    assert len(d) >= 3, (path, n)
    return tuple(sum(d[i::3]) / (len(d) // 3) for i in range(3))


long_src = make_long_src(os.path.join(TMP, "clips-مصدر.mp4"))
dst = os.path.join(TMP, "clips-ناتج.mp4")
rep = q.apply_power_window(long_src, dst, CLIPS_SPEC, crf=8,
                           preset="veryfast")
_base = mean_at(long_src, 15, 40, 24)[0]
_a_c, _a_o = mean_at(dst, 5, 40, 24)[0], mean_at(dst, 5, 0, 0)[0]
_gap = mean_at(dst, 15, 40, 24)[0]
_b_c, _b_o = mean_at(dst, 25, 40, 24)[0], mean_at(dst, 25, 0, 0)[0]
_frames = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0",
     "-count_frames", "-show_entries", "stream=nb_read_frames",
     "-of", "csv=p=0", dst], capture_output=True, text=True)
check("clips بكسل: أ مركز+40/ركن-40 وفجوة هوية ±4 وب مركز-40/ركن+40",
      rep["applied"] and _a_c > _base + 40 and _a_o < _base - 40
      and abs(_gap - _base) <= 4
      and _b_c < _base - 40 and _b_o > _base + 40,
      f"base={_base:.1f} a={_a_c:.1f}/{_a_o:.1f} "
      f"gap={_gap:.1f} b={_b_c:.1f}/{_b_o:.1f}")
check("clips: 30 إطارًا كاملة وصوت copy وsummary/segments فعلية",
      _frames.stdout.strip() == "30"
      and audio_md5(long_src) == audio_md5(dst)
      and rep["audio"] == "copy" and leftovers() == []
      and [(w["clip"], w["start"], w["end"])
           for w in rep["summary"]["windows"]]
      == [("a", 0.0, 1.0), ("b", 2.0, 3.0)]
      and [s["rendered"] for s in rep["segments"]]
      == [True, False, True],
      f"frames={_frames.stdout.strip()} {rep['summary']}")
for _label, _spec, _needle in (
        ("start بعد المدة",
         {"clips": [{"clip": "a", "start": 9, "end": 10,
                     "state": SPEC}]}, "عند/بعد مدة"),
        ("نافذة أضيق من إطار",
         {"clips": [{"clip": "a", "start": 0.01, "end": 0.04,
                     "state": SPEC}]}, "أضيق من إطار")):
    _dst = os.path.join(TMP, "clips-مرفوض.mp4")
    try:
        q.apply_power_window(long_src, _dst, _spec)
        _ok, _msg = False, ""
    except q.Reject as e:
        _ok, _msg = _needle in str(e), str(e)
    check(f"clips: {_label} رفض مسمّى وصفر ناتج بلا tmp",
          _ok and not os.path.exists(_dst) and leftovers() == [],
          _msg)
try:
    q.apply_power_window(long_src, sentinel, CLIPS_SPEC)
    _ok = False
except q.Reject:
    _ok = True
check("clips: ناتج قائم رفض بلا كتابة فوقه (إحلال ذري برابط)",
      _ok and open(sentinel, "rb").read() == b"sentinel"
      and leftovers() == [])

# crossfade حدود النوافذ opt-in: غائب/صفر = قطع صلب حرفيًا،
# و400ms يمزج عبر الهوية داخل النافذة بلا تغيير مدة/وسط/فجوة.
# عتبات معلنة قبل التشغيل على long_src الموسوم (96x64/10fps/
# 3ث=30 إطارًا، نافذة أ[1,2]=إطارات 10..19 بحالة SPEC داخل
# +50/خارج-50): منحدر 4 إطارات smoothstep بعيّنة مركز الإطار
# نسبته عن الهوية 0.043/0.316/0.684/0.957 عند 10..13 ومتماثل
# عند الخروج 16..19، وسط 15 كامل، فجوتا 9/20 هوية.
for _bad in (-1, 501, "x", True, float("inf"), float("nan")):
    rejects(f"crossfade_ms مرفوضة {_bad!r}",
            {"clips": [], "crossfade_ms": _bad}, "crossfade_ms")
check("crossfade خطة: 50 مقبولة وغائبة صفر وsummary يحملها",
      q.power_window_plan({"clips": [], "crossfade_ms": 50})
      ["crossfade_ms"] == 50
      and q.power_window_plan({"clips": []})["crossfade_ms"] == 0
      and q.power_window_plan({"clips": [], "crossfade_ms": 50})
      ["summary"]["crossfade_ms"] == 50)
rejects("crossfade_ms مع صيغة قديمة مرفوضة (clips فقط)",
        {"enabled": True, "inside": {"exposure": 20},
         "crossfade_ms": 50}, "crossfade_ms")
rejects("crossfade: نوافذ متداخلة تبقى مرفوضة مع crossfade",
        {"clips": [{"clip": "a", "start": 0, "end": 2,
                    "state": SPEC},
                   {"clip": "b", "start": 1, "end": 3,
                    "state": SPEC}],
         "crossfade_ms": 400}, "متداخلة")
_long_sha = sha(long_src)
dst = os.path.join(TMP, "xf-رفض.mp4")
try:
    q.apply_power_window(long_src, dst, {"clips": [
        {"clip": "a", "start": 1, "end": 2, "state": SPEC}],
        "crossfade_ms": 501})
    _ok, _msg = False, ""
except q.Reject as e:
    _ok, _msg = True, str(e)
check("crossfade فاسدة عند التطبيق رفض مسمّى وصفر ناتج",
      _ok and "crossfade_ms" in _msg
      and not os.path.exists(dst) and sha(long_src) == _long_sha
      and leftovers() == [], _msg)
dst = os.path.join(TMP, "xf-محايد.mp4")
rep = q.apply_power_window(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": False, "inside": {"exposure": 80}}}],
    "crossfade_ms": 400})
check("crossfade مع كل محايد: applied=False بلا ملفات ولا لمس",
      rep["applied"] is False and not os.path.exists(dst)
      and sha(long_src) == _long_sha and leftovers() == [])


def _patches(path, n):
    """(مركز داخل القناع، ركن خارجه) RGB عند إطار n."""
    return (mean_at(path, n, 40, 24), mean_at(path, n, 0, 0))


def _frame_md5s(path):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:v",
         "-f", "framemd5", "-"], capture_output=True, text=True)
    return [ln.rsplit(",", 1)[-1].strip()
            for ln in p.stdout.splitlines()
            if ln and not ln.startswith("#")]


_base_p = _patches(long_src, 15)
_md5_src = _frame_md5s(long_src)


def _ratio(got, want):
    """نسبة بُعد البكسل عن الهوية إلى بُعد الحالة الكاملة عنها."""
    return (sum(abs(got[i][c] - _base_p[i][c])
                for i in range(2) for c in range(3))
            / sum(abs(want[i][c] - _base_p[i][c])
                  for i in range(2) for c in range(3)))


_xf_spec = {"clips": [{"clip": "a", "start": 1, "end": 2,
                       "state": SPEC}]}
_xf_outs, _want_a = {}, None
for _name, _spec in (("hard", _xf_spec),
                     ("zero", {**_xf_spec, "crossfade_ms": 0}),
                     ("xf", {**_xf_spec, "crossfade_ms": 400})):
    _out = os.path.join(TMP, f"xf-{_name}.mp4")
    _rep = q.apply_power_window(long_src, _out, _spec, crf=0,
                                preset="veryfast")
    _xf_outs[_name] = (_out, _rep)
    if _name == "hard":
        _want_a = _patches(_out, 15)
    _r = {f: _ratio(_patches(_out, f), _want_a)
          for f in (9, 10, 11, 12, 13, 15, 16, 19, 20)}
    print(f"قياس crossfade {_name}: "
          + " ".join(f"f{f}={_r[f]:.3f}" for f in sorted(_r)))
    if _name == "hard":
        check("crossfade غائب: قطع صلب كامل عند الحافة حرفيًا",
              _r[9] <= 0.02 and _r[10] >= 0.95 and _r[19] >= 0.95
              and _r[20] <= 0.02
              and "overlay" not in _rep["filter"]
              and _rep["summary"]["crossfade_ms"] == 0, str(_r))
    elif _name == "zero":
        check("crossfade صفر: غراف وframemd5 حرفيًا كالغائب",
              _rep["filter"] == _xf_outs["hard"][1]["filter"]
              and _frame_md5s(_out)
              == _frame_md5s(_xf_outs["hard"][0])
              and _rep["summary"]["crossfade_ms"] == 0)
    else:
        _md5 = _frame_md5s(_out)
        _dur = float(json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_format", "-of",
             "json", _out], capture_output=True,
            text=True).stdout)["format"]["duration"])
        print(f"قياس crossfade مدة={_dur:.3f} إطارات={len(_md5)}")
        check("crossfade ‏400ms مقاس: حافة≈هوية ومنحدر smoothstep "
              "ووسط كامل وفجوات هوية ومدة/إطارات ثابتة",
              _r[9] <= 0.02 and _r[20] <= 0.02
              and abs(_r[10] - 0.043) <= 0.03
              and abs(_r[11] - 0.316) <= 0.04
              and abs(_r[12] - 0.684) <= 0.04
              and abs(_r[13] - 0.957) <= 0.04
              and _r[15] >= 0.95
              and abs(_r[16] - 0.957) <= 0.04
              and abs(_r[19] - 0.043) <= 0.03
              and len(_md5) == 30
              and _md5[:10] == _md5_src[:10]
              and _md5[20:] == _md5_src[20:]
              and abs(_dur - 3.0) <= 0.1
              and _rep["summary"]["crossfade_ms"] == 400
              and "overlay" in _rep["filter"]
              and "smoothstep" in _rep["note"], str(_r))
        check("crossfade: صوت copy حرفيًا ولا tmp متبقٍّ",
              audio_md5(long_src) == audio_md5(_out)
              and _rep["audio"] == "copy" and leftovers() == [])
# متجاوران: يمران بالهوية عند الحد المشترك لا مزج A↔B مباشر
# (ب معكوسة أ: مركزها=ركن أ وركنها=مركز أ تقريبًا)
_want_b = (_want_a[1], _want_a[0])
dst = os.path.join(TMP, "xf-متجاوران.mp4")
rep = q.apply_power_window(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": SPEC},
    {"clip": "b", "start": 1, "end": 2, "state": {
        "enabled": True, "shape": "ellipse", "cx": 0.5, "cy": 0.5,
        "w": 0.5, "h": 0.5, "feather": 0, "opacity": 100,
        "inside": {"exposure": -50}, "outside": {"exposure": 50}}}],
    "crossfade_ms": 400}, crf=0, preset="veryfast")
_adj = (_ratio(_patches(dst, 5), _want_a),
        _ratio(_patches(dst, 9), _want_a),
        _ratio(_patches(dst, 10), _want_b),
        _ratio(_patches(dst, 15), _want_b),
        _ratio(_patches(dst, 25), _want_b))
print("قياس crossfade متجاوران: وسطA=%.3f حدA=%.3f حدB=%.3f "
      "وسطB=%.3f فجوة=%.3f" % _adj)
check("crossfade متجاوران: وسطا A/B كاملان والحد عبر الهوية",
      _adj[0] >= 0.9 and _adj[1] <= 0.1 and _adj[2] <= 0.1
      and _adj[3] >= 0.95 and _adj[4] <= 0.02, str(_adj))
# قصير: إطاران منحدرهما مقصوص لنصف الطول (نصف مزج)،
# وإطار واحد يبقى قطعًا صلبًا معلنًا
dst = os.path.join(TMP, "xf-قصير.mp4")
q.apply_power_window(long_src, dst, {"clips": [
    {"clip": "a", "start": 1, "end": 1.2, "state": SPEC}],
    "crossfade_ms": 500}, crf=0, preset="veryfast")
_short = (_ratio(_patches(dst, 10), _want_a),
          _ratio(_patches(dst, 11), _want_a),
          _ratio(_patches(dst, 12), _want_a))
print("قياس crossfade إطاران: %.3f/%.3f فجوة=%.3f" % _short)
check("crossfade نافذة إطارين: نصف مزج في الإطارين وفجوة هوية",
      abs(_short[0] - 0.5) <= 0.08 and abs(_short[1] - 0.5) <= 0.08
      and _short[2] <= 0.02, str(_short))
dst = os.path.join(TMP, "xf-إطار.mp4")
q.apply_power_window(long_src, dst, {"clips": [
    {"clip": "a", "start": 1, "end": 1.1, "state": SPEC}],
    "crossfade_ms": 500}, crf=0, preset="veryfast")
_one = (_ratio(_patches(dst, 10), _want_a),
        _ratio(_patches(dst, 11), _want_a))
print("قياس crossfade إطار واحد: %.3f فجوة=%.3f" % _one)
check("crossfade نافذة إطار واحد: قطع صلب كامل معلن",
      _one[0] >= 0.95 and _one[1] <= 0.02, str(_one))
# crossfade_adjacent opt-in: غائب/False حرفيًا بلا مفتاح جديد،
# وTrue يمزج حالتي المتجاورين مباشرة حول الحد بلا هوية.
# منحدر 4+4 إطارات smoothstep: وزن B عند آخر A ‏0.414 وأول
# B ‏0.594 (وسطهما≈نصف)، وسطا النافذتين كاملان وفجوة هوية.
_adj_b_state = {
    "enabled": True, "shape": "ellipse", "cx": 0.5, "cy": 0.5,
    "w": 0.5, "h": 0.5, "feather": 0, "opacity": 100,
    "inside": {"exposure": -50}, "outside": {"exposure": 50}}
_adj_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": SPEC},
    {"clip": "b", "start": 1, "end": 2, "state": _adj_b_state}],
    "crossfade_ms": 400}
_p_abs = q.power_window_plan(_adj_spec)
_p_false = q.power_window_plan(
    {**_adj_spec, "crossfade_adjacent": False})
check("adjacent غائب/False: خطة حرفيًا بلا مفتاح جديد",
      _p_abs == _p_false
      and "crossfade_adjacent" not in _p_false
      and "adjacent_pairs" not in _p_false
      and "crossfade_adjacent" not in _p_false["summary"])
_p_true = q.power_window_plan(
    {**_adj_spec, "crossfade_adjacent": True})
check("adjacent True: خطة وsummary يحملانها وأزواجها",
      _p_true["crossfade_adjacent"] is True
      and _p_true["adjacent_pairs"] == [["a", "b"]]
      and _p_true["summary"]["crossfade_adjacent"] is True
      and _p_true["summary"]["adjacent_pairs"] == [["a", "b"]])
for _bad in (1, "x", None, 0.5):
    rejects(f"crossfade_adjacent غير bool مرفوضة {_bad!r}",
            {**_adj_spec, "crossfade_adjacent": _bad},
            "crossfade_adjacent")
rejects("adjacent True بلا crossfade_ms موجب مرفوضة",
        {"clips": _adj_spec["clips"],
         "crossfade_adjacent": True}, "crossfade_adjacent")
rejects("adjacent True بلا زوج متجاور مرفوضة",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "state": SPEC},
                   {"clip": "b", "start": 2, "end": 3,
                    "state": SPEC}],
         "crossfade_ms": 400, "crossfade_adjacent": True},
        "crossfade_adjacent")
rejects("crossfade_adjacent مع صيغة قديمة مرفوضة (clips فقط)",
        {"enabled": True, "inside": {"exposure": 20},
         "crossfade_adjacent": True}, "crossfade_adjacent")
dst = os.path.join(TMP, "adj-رفض.mp4")
try:
    q.apply_power_window(long_src, dst, {"clips": [
        {"clip": "a", "start": 0, "end": 0.1, "state": SPEC},
        {"clip": "b", "start": 0.1, "end": 0.2,
         "state": SPEC}],
        "crossfade_ms": 400, "crossfade_adjacent": True},
        crf=0, preset="veryfast")
    _ok, _msg = False, ""
except q.Reject as e:
    _ok, _msg = True, str(e)
check("adjacent زوج إطار واحد: رفض مسمّى وصفر ناتج",
      _ok and "إطار واحد" in _msg
      and not os.path.exists(dst)
      and sha(long_src) == _long_sha and leftovers() == [],
      _msg)


def _dist(got, want):
    return sum(abs(got[i][c] - want[i][c])
               for i in range(2) for c in range(3))


def _weight_b(path, n):
    got = _patches(path, n)
    da, db = _dist(got, _want_a), _dist(got, _want_b)
    return da / (da + db) if da + db else 0.0


_adj_outs = {}
for _name, _spec in (("abs", _adj_spec),
                     ("false", {**_adj_spec,
                                "crossfade_adjacent": False}),
                     ("adj", {**_adj_spec,
                              "crossfade_adjacent": True})):
    _out = os.path.join(TMP, f"adj-{_name}.mp4")
    _rep = q.apply_power_window(long_src, _out, _spec, crf=0,
                                preset="veryfast")
    _adj_outs[_name] = (_out, _rep)
_w = {f: _weight_b(_adj_outs["adj"][0], f)
      for f in (5, 9, 10, 15, 25)}
print("قياس adjacent PowerWindow وزنB: "
      + " ".join(f"f{f}={_w[f]:.3f}" for f in sorted(_w)))
check("adjacent False: غراف وframemd5 حرفيًا كالغائب",
      _adj_outs["false"][1]["filter"]
      == _adj_outs["abs"][1]["filter"]
      and _frame_md5s(_adj_outs["false"][0])
      == _frame_md5s(_adj_outs["abs"][0])
      and "crossfade_adjacent" not in _adj_outs["false"][1]
      and "adjacent_direct" not in
      _adj_outs["false"][1]["segments"][0])
check("adjacent مقاس: مزج مباشر حول الحد بلا هوية ووسطان "
      "كاملان وفجوة هوية وإطارات ثابتة",
      _w[5] <= 0.05 and abs(_w[9] - 0.414) <= 0.08
      and abs(_w[10] - 0.594) <= 0.08
      and abs((_w[9] + _w[10]) / 2 - 0.5) <= 0.06
      and _w[15] >= 0.95
      and _ratio(_patches(_adj_outs["adj"][0], 25),
                 _want_b) <= 0.02
      and len(_frame_md5s(_adj_outs["adj"][0])) == 30
      and _adj_outs["adj"][1]["summary"]["crossfade_adjacent"]
      is True
      and _adj_outs["adj"][1]["summary"]["adjacent_pairs"]
      == [["a", "b"]]
      and [sg.get("adjacent_direct")
           for sg in _adj_outs["adj"][1]["segments"]]
      == [True, True, False]
      and "crossfade_adjacent" in _adj_outs["adj"][1]["note"]
      and audio_md5(long_src)
      == audio_md5(_adj_outs["adj"][0])
      and leftovers() == [], str(_w))
# كليب هوية داخل زوج يشارك بفرع هوية: نسبة A تهبط بلا قفزة
dst = os.path.join(TMP, "adj-هوية.mp4")
q.apply_power_window(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": SPEC},
    {"clip": "b", "start": 1, "end": 2, "state": None}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
_idr = (_ratio(_patches(dst, 5), _want_a),
        _ratio(_patches(dst, 9), _want_a),
        _ratio(_patches(dst, 10), _want_a),
        _ratio(_patches(dst, 15), _want_a))
print("قياس adjacent هوية نسبةA: %.3f/%.3f/%.3f/%.3f" % _idr)
check("adjacent كليب هوية بجار مفعّل: هبوط smoothstep بلا قفزة",
      _idr[0] >= 0.95 and abs(_idr[1] - 0.586) <= 0.08
      and abs(_idr[2] - 0.406) <= 0.08 and _idr[3] <= 0.02,
      str(_idr))
# في المكان ذريًا مع crossfade
_inplace = os.path.join(TMP, "xf-في-المكان.mp4")
shutil.copy(long_src, _inplace)
rep = q.apply_power_window_file(
    _inplace, {**_xf_spec, "crossfade_ms": 400},
    crf=0, preset="veryfast")
check("crossfade في المكان ذريًا: حافة≈هوية وصوت copy بلا tmp",
      rep["applied"] and rep["output"] == _inplace
      and _ratio(_patches(_inplace, 10), _want_a) <= 0.1
      and _ratio(_patches(_inplace, 15), _want_a) >= 0.95
      and audio_md5(_inplace) == audio_md5(long_src)
      and leftovers() == [])

# ------------------------------------------------- ربط قانوني فعلي
# عقد التوصيل في برنامج.py: power_window في export_project_file
# و/api/export و/api/export/start، بترتيب بعد Qualifier وقبل كابشن
# الكلمة وproof، وكابشن ثابت محروق تعارض مرفوض قبل الرندر بصفر
# ناتج، وفاسد مرفوض قبل الرندر بصفر ناتج.
_prog_src = open(os.path.join(HERE, "برنامج.py"),
                 encoding="utf-8").read()
_order = [_prog_src.index("qualifier_mod().apply_qualifier_file"),
          _prog_src.index("power_window_mod().apply_power_window_file"),
          _prog_src.index("summary.update(_apply_export_options")]
# proof تظهر أيضًا في مسار run الأسبق؛ المقصودة proof التصدير
# بعد كابشن الكلمة في export_project_file
_order.append(_prog_src.index("_apply_full_proof(summary, final",
                              _order[-1]))
check("ترتيب معلن: Qualifier ثم Power Window ثم كابشن الكلمة ثم proof",
      _order == sorted(_order))
check("API: /api/export/start و/api/export يمرران power_window",
      _prog_src.count('power_window=b.get("power_window")') == 1
      and _prog_src.count('power_window=body.get("power_window")') == 1
      and _prog_src.index('"/api/export/start"')
      < _prog_src.index('power_window=b.get("power_window")')
      < _prog_src.index('power_window=body.get("power_window")'))
_prog_spec = importlib.util.spec_from_file_location(
    "prog_pw_wire", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(_prog_spec)
sys.modules["prog_pw_wire"] = prog
_prog_spec.loader.exec_module(prog)
check("واجهة: مفتاح opt-in مطفأ افتراضيًا وrefresh وجسم تصدير موصول",
      all(x in prog.HTML for x in (
          "rzPowerWindowExportToggle",
          "__rzRefreshPowerWindowExport",
          "power_window:(window.__rzRefreshPowerWindowExport"))
      and 'id="rzPowerWindowExportToggle" checked' not in prog.HTML)
wire_tmp = os.path.join(TMP, "wire")
os.makedirs(wire_tmp)
for _f in ("خام-صغير.mp4", "بطاقة-باب.png"):
    shutil.copy(os.path.join(HERE, "عينة", _f),
                os.path.join(wire_tmp, _f))
_proj = read_json(os.path.join(HERE, "عينة", "مشروع-صغير.json"))
# مشروع مصغّر (180x320/0.3ث): geq بطيء جدًا فلا يُختبر الربط
# بدقة العينة الكاملة؛ برهان البكسل الكامل في اختبارات الوحدة أعلاه
_proj["timeline"].update({"width": 180, "height": 320, "fps": 10})
for _t in _proj["timeline"]["tracks"]:
    _t["clips"] = [c for c in _t["clips"] if c.get("kind") != "text"]
    for _c in _t["clips"]:
        _c["duration"] = 0.3
        if _c.get("kind") == "video":
            _c["source_out"] = 0.3
_proj_path = os.path.join(wire_tmp, "مشروع.json")
json.dump(_proj, open(_proj_path, "w", encoding="utf-8"),
          ensure_ascii=False)
try:
    prog.export_project_file(
        _proj_path, os.path.join(wire_tmp, "out-bad"),
        power_window={"enabled": True, "highlight": True,
                      "inside": {"exposure": 20}})
    check("spec فاسد (highlight) مرفوض قبل الرندر", False)
except ValueError as e:
    check("spec فاسد (highlight) مرفوض قبل الرندر بصفر ناتج",
          "power_window مرفوضة قبل الرندر" in str(e)
          and not os.path.exists(os.path.join(wire_tmp, "out-bad")))
try:
    prog.export_project_file(
        os.path.join(HERE, "عينة", "مشروع-صغير.json"),
        os.path.join(wire_tmp, "out-cap"), power_window=SPEC)
    check("كابشن ثابت محروق مرفوض قبل الرندر", False)
except ValueError as e:
    check("كابشن ثابت محروق مرفوض قبل الرندر بصفر ناتج",
          "كابشن ثابت" in str(e)
          and not os.path.exists(os.path.join(wire_tmp, "out-cap")))
_summ = prog.export_project_file(
    _proj_path, os.path.join(wire_tmp, "out"),
    power_window=SPEC, preset="veryfast")
check("تصدير قانوني فعلي: ملخص power_window مطبق ونهائي موجود "
      "(ok قد يحجبه sign-off بوابات معلن لا مرحلة Power Window)",
      _summ["power_window"]["applied"] is True
      and _summ["power_window"]["standalone_reencode"] is True
      and os.path.isfile(_summ["final"]))

print(f"\nالنتيجة: {passed} ناجح، {failed} فاشل، "
      f"المجموع {passed + failed}")
sys.exit(1 if failed else 0)
