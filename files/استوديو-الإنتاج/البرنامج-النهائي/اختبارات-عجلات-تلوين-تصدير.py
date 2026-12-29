#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات عجلات تلوين التصدير (Lift/Gamma/Gain/Offset + Master Y):
صيغة حالة/JSON واجهة برنامج.py، تحقق صارم برفض مسمّى وصفر ناتج،
هوية opt-in بلا ملفات، وcrossfade_ms opt-in عند حدود النوافذ،
برهان بكسلي على لون معلوم قبل/بعد لكل عجلة
(اتجاه + قيمة متوقعة من صيغة المعاينة)، إحلال ذري وصوت منسوخ.
التشغيل: python3 اختبارات-عجلات-تلوين-تصدير.py"""
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "color_wheels_export", os.path.join(HERE, "عجلات-تلوين-تصدير.py"))
cw = importlib.util.module_from_spec(_spec)
sys.modules["color_wheels_export"] = cw
_spec.loader.exec_module(cw)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def rejects(name, spec, needle=""):
    try:
        cw.color_wheels_plan(spec)
    except cw.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


TMP = tempfile.mkdtemp(prefix="عجلات-اختبار-")


def make_src(path, hexcolor, mode="709"):
    """مصدر لون معلوم حرفيًا: فريمات RGB خام ← yuv420p bt709/tv
    (mode=none بلا وسم لون، mode=hdr موسوم PQ)."""
    rgb = bytes.fromhex(hexcolor[2:])
    frame = rgb * 64 * 64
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
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "64x64",
           "-r", "10", "-i", "-",
           "-f", "lavfi", "-i", "sine=frequency=440:d=0.5",
           "-vf", vf, "-c:v", "libx264", "-crf", "8",
           "-preset", "veryfast"] + tags + \
          ["-c:a", "aac", "-shortest", path]
    r = subprocess.run(cmd, input=frame * 5, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def mean_rgb(path):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf",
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
    return [f for f in os.listdir(TMP) if f.startswith(".عجلات")]


# ------------------------------------------------ خطة/تحقق بلا رندر
p = cw.color_wheels_plan(None)
check("None هوية applied=False بلا فلتر",
      p["applied"] is False and p["identity"] and p["filter"] == "")
zero = {w: {"x": 0, "y": 0, "master": 0} for w in cw.WHEELS}
p = cw.color_wheels_plan(zero)
check("عجلات صفرية كاملة هوية", p["applied"] is False and p["identity"])
p = cw.color_wheels_plan({"gain": {"master": 50}})
check("جزئي gain master+50: gain=1.2 لكل قناة",
      p["applied"] and p["grade"]["gain"] == {"r": 1.2, "g": 1.2,
                                              "b": 1.2}
      and p["wheels"]["lift"] == {"x": 0.0, "y": 0.0, "master": 0})
spec_full = {"lift": {"x": 0, "y": 0, "master": 50},
             "gamma": {"x": 0, "y": 0, "master": 40},
             "gain": {"x": 0, "y": 0.8, "master": 50},
             "offset": {"x": 0, "y": 0, "master": -20}}
grade = cw.color_wheels_plan(spec_full)["grade"]
check("grade مطابق لصيغ JS يدويًا (lift/gammaExp/gain/offset)",
      grade == {"lift": {"r": 0.06, "g": 0.06, "b": 0.06},
                 "gammaExp": {"r": 0.8772, "g": 0.8772, "b": 0.8772},
                 "gain": {"r": 1.56, "g": 1.02, "b": 1.02},
                 "offset": {"r": -0.03, "g": -0.03, "b": -0.03}},
      str(grade))
payload = {"tool": "Story Nox Color Wheels", "version": 1,
           "wheels": spec_full, "grade": grade, "note": "درجة معاينة"}
check("payload الواجهة المصدّر يُقبل",
      cw.color_wheels_plan(payload)["applied"]
      and cw.color_wheels_plan(json.dumps(payload))["applied"])
bad = json.loads(json.dumps(payload))
bad["grade"]["gain"]["r"] = 1.9
rejects("payload grade متناقض مع wheels يُرفض", bad, "متناقض")
rejects("JSON بمفتاح مكرر يُرفض",
        '{"gain":{"master":10},"gain":{"master":20}}', "مكرر")
rejects("JSON بمفتاح متداخل مكرر يُرفض",
        '{"gain":{"x":0,"x":0.5}}', "مكرر")
rejects("JSON NaN يُرفض", '{"gain":{"x":NaN}}', "غير منتهٍ")
rejects("عجلة مجهولة تُرفض", {"shadows": {"master": 1}}, "مجهول")
rejects("Lift بحرف كبير تُرفض (الصيغة lowercase فقط)",
        {"Lift": {"master": 1}}, "مجهول")
rejects("مفتاح مجهول داخل عجلة يُرفض",
        {"gain": {"z": 1}}, "مجهول")
rejects("مفتاح غريب بجانب العجلات يُرفض",
        {"gain": {"master": 1}, "foo": 2}, "مجهول")
rejects("x خارج [-1,1] يُرفض", {"gain": {"x": 1.2}}, "خارج")
rejects("موضع خارج قرص الوحدة يُرفض لا يُلجم",
        {"gain": {"x": 0.9, "y": 0.9}}, "قرص الوحدة")
rejects("master فوق 100 يُرفض", {"gain": {"master": 101}}, "خارج")
rejects("master غير صحيح يُرفض", {"gain": {"master": 10.5}},
        "صحيح")
rejects("master bool يُرفض", {"gain": {"master": True}}, "عددًا")
rejects("x نصي يُرفض", {"gain": {"x": "0.5"}}, "عددًا")
rejects("x NaN يُرفض", {"gain": {"x": float("nan")}}, "منتهية")
rejects("قاموس فارغ يُرفض", {}, "غير فارغ")
rejects("grade وحده بلا wheels يُرفض", {"grade": grade}, "wheels")
rejects("version غير مدعومة تُرفض",
        {"version": 2, "wheels": spec_full}, "version")
rejects("tool غريب يُرفض", {"tool": "غيره", "wheels": spec_full},
        "tool")
rejects("spec قائمة يُرفض", [1, 2], "غير فارغ")
rejects("عجلة ليست قاموسًا تُرفض", {"gain": 5}, "قاموس")
p = cw.color_wheels_plan({"gain": {"x": 0.00001}})
check("x أصغر من تقريب r4 الواجهة = هوية",
      p["identity"] and p["applied"] is False)
# رياضيات تحويل معلومة يدويًا
g = cw.color_wheels_plan({"gain": {"master": 50}})["grade"]
check("transform: gain+50 على 100 ← 120",
      cw.transform_rgb((100, 100, 100), g) == (120.0, 120.0, 120.0))
g = cw.color_wheels_plan({"lift": {"master": 100}})["grade"]
check("transform: lift+100 يرفع الأسود 0 ← 30.6",
      abs(cw.transform_rgb((0, 0, 0), g)[0] - 30.6) < 1e-9)
g = cw.color_wheels_plan({"gamma": {"master": 100}})["grade"]
exp_mid = 255 * 0.5 ** (1 / 1.35)
check("transform: gamma+100 يفتّح الوسط كما الصيغة",
      abs(cw.transform_rgb((127.5, 127.5, 127.5), g)[0]
          - 255 * 0.5 ** g["gammaExp"]["r"]) < 1e-9
      and exp_mid > 150)

# ------------------------------------------------ برهان بكسلي ffmpeg
src = make_src(os.path.join(TMP, "مصدر.mp4"), "0x804020")
before = mean_rgb(src)
check("مصدر معلوم مقاس قريب من 0x804020",
      all(abs(before[i] - (128, 64, 32)[i]) <= 3 for i in range(3)),
      str(before))
dst = os.path.join(TMP, "gain.mp4")
rep = cw.apply_color_wheels(src, dst, {"gain": {"master": 50}},
                            crf=8, preset="veryfast")
after = mean_rgb(dst)
exp = cw.transform_rgb(before, rep["grade"])
check("Gain master+50: كل قناة ارتفعت وبالقيمة المتوقعة ±4",
      rep["applied"] and all(after[i] > before[i] + 5
                             and abs(after[i] - exp[i]) <= 4
                             for i in range(3)),
      f"before={before} after={after} exp={exp}")
check("الصوت منسوخ حرفيًا (md5 القناة متطابق)",
      audio_md5(src) == audio_md5(dst) and rep["audio"] == "copy")
check("لا ملفات مؤقتة متبقية بعد التطبيق", leftovers() == [])

dark = make_src(os.path.join(TMP, "داكن.mp4"), "0x101418")
b_dark = mean_rgb(dark)
dst = os.path.join(TMP, "lift.mp4")
rep = cw.apply_color_wheels(dark, dst, {"lift": {"master": 100}},
                            crf=8, preset="veryfast")
a_dark = mean_rgb(dst)
exp = cw.transform_rgb(b_dark, rep["grade"])
check("Lift master+100: الظلال ارتفعت بقوة وبالمتوقع ±4",
      all(a_dark[i] > b_dark[i] + 15
          and abs(a_dark[i] - exp[i]) <= 4 for i in range(3)),
      f"before={b_dark} after={a_dark} exp={exp}")

dst = os.path.join(TMP, "gain-أحمر.mp4")
rep = cw.apply_color_wheels(src, dst, {"gain": {"x": 0, "y": 1}},
                            crf=8, preset="veryfast")
after = mean_rgb(dst)
check("Gain نحو الأحمر (y=1): R يرتفع وG/B ينخفضان",
      after[0] > before[0] + 20 and after[1] < before[1] - 5
      and after[2] < before[2] - 3,
      f"before={before} after={after}")

mid = make_src(os.path.join(TMP, "وسط.mp4"), "0x808080")
b_mid = mean_rgb(mid)
dst = os.path.join(TMP, "gamma.mp4")
rep = cw.apply_color_wheels(mid, dst, {"gamma": {"master": 100}},
                            crf=8, preset="veryfast")
a_mid = mean_rgb(dst)
exp = cw.transform_rgb(b_mid, rep["grade"])
check("Gamma master+100: الوسط افتتح وبالمتوقع ±4",
      all(a_mid[i] > b_mid[i] + 15
          and abs(a_mid[i] - exp[i]) <= 4 for i in range(3)),
      f"before={b_mid} after={a_mid} exp={exp}")
dst = os.path.join(TMP, "offset.mp4")
rep = cw.apply_color_wheels(mid, dst, {"offset": {"master": -100}},
                            crf=8, preset="veryfast")
a_off = mean_rgb(dst)
exp = cw.transform_rgb(b_mid, rep["grade"])
check("Offset master-100: إزاحة شاملة للأسفل وبالمتوقع ±4",
      all(a_off[i] < b_mid[i] - 25
          and abs(a_off[i] - exp[i]) <= 4 for i in range(3)),
      f"before={b_mid} after={a_off} exp={exp}")

# ------------------------------------------------ هوية/ذرية/رفض بلا ناتج
dst = os.path.join(TMP, "هوية.mp4")
rep = cw.apply_color_wheels(src, dst, None)
check("None: applied=False ولا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst))
rep = cw.apply_color_wheels(src, dst, zero)
check("هوية صفرية: applied=False ولا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst))
h0 = sha(src)
rep = cw.apply_color_wheels_file(src, None)
check("هوية في المكان: الملف لم يُلمس (بصمة ثابتة)",
      rep["applied"] is False and sha(src) == h0
      and leftovers() == [])
sentinel = os.path.join(TMP, "قائم.mp4")
with open(sentinel, "wb") as fh:
    fh.write(b"sentinel")
try:
    cw.apply_color_wheels(src, sentinel, {"gain": {"master": 999}})
    ok = False
except cw.Reject:
    ok = True
check("spec فاسد: رفض والناتج القائم كما هو بصفر كتابة",
      ok and open(sentinel, "rb").read() == b"sentinel"
      and leftovers() == [])
corrupt = os.path.join(TMP, "فاسد.mp4")
with open(corrupt, "wb") as fh:
    fh.write(b"not a video at all")
dst = os.path.join(TMP, "من-فاسد.mp4")
try:
    cw.apply_color_wheels(corrupt, dst, {"gain": {"master": 50}})
    ok = False
except cw.Reject:
    ok = True
check("مصدر فاسد: رفض مسمّى وصفر ناتج والأصل كما هو",
      ok and not os.path.exists(dst)
      and open(corrupt, "rb").read() == b"not a video at all"
      and leftovers() == [])
try:
    cw.apply_color_wheels(os.path.join(TMP, "غائب.mp4"), dst,
                          {"gain": {"master": 50}})
    ok = False
except cw.Reject:
    ok = True
check("مصدر غائب: رفض وصفر ناتج", ok and not os.path.exists(dst))

inplace = make_src(os.path.join(TMP, "في-المكان.mp4"), "0x406080")
h0, a0 = sha(inplace), audio_md5(inplace)
rep = cw.apply_color_wheels_file(inplace, {"gain": {"master": 40}},
                                 crf=8, preset="veryfast")
check("تطبيق في المكان: تغيّر الفيديو وبقي الصوت منسوخًا بلا tmp",
      rep["applied"] and sha(inplace) != h0
      and audio_md5(inplace) == a0 and leftovers() == [])

untagged = make_src(os.path.join(TMP, "بلا-وسم.mp4"), "0x606060",
                    mode="none")
dst = os.path.join(TMP, "بلا-وسم-ناتج.mp4")
rep = cw.apply_color_wheels(untagged, dst, {"gain": {"master": 30}},
                            crf=8, preset="veryfast")
check("مصدر بلا وسم لون: افتراض bt709/tv معلَن في التحذيرات",
      rep["applied"] and rep["input_color"]["assumed"]
      and any("افتُرض" in w for w in rep["warnings"]),
      str(rep["warnings"]))
hdr = make_src(os.path.join(TMP, "hdr.mp4"), "0x606060",
               mode="hdr")
dst = os.path.join(TMP, "hdr-ناتج.mp4")
try:
    cw.apply_color_wheels(hdr, dst, {"gain": {"master": 30}})
    ok, msg = False, ""
except cw.Reject as e:
    ok, msg = True, str(e)
check("مصدر HDR ‏PQ يُرفض صراحة وصفر ناتج",
      ok and "HDR" in msg and not os.path.exists(dst), msg)

# ------------------------------------------------ CLI
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "عجلات-تلوين-تصدير.py"),
                    "خطة", "--spec-json", '{"gain":{"master":50}}'],
                   capture_output=True, text=True)
check("CLI خطة: خروج 0 وapplied=true",
      r.returncode == 0 and json.loads(r.stdout)["applied"] is True)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "عجلات-تلوين-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"gain":{"master":10},"gain":{"master":20}}'],
                   capture_output=True, text=True)
check("CLI مفتاح مكرر: خروج 2 وسبب مسمّى",
      r.returncode == 2 and "مكرر" in r.stdout)

# ------------------------------------------------ clips[] لكل كليب
def make_long_src(path, hexcolor="0x804020", seconds=3):
    """مصدر مولّد موسوم: لون معلوم ثابت 10fps + صوت، bt709/tv."""
    rgb = bytes.fromhex(hexcolor[2:])
    frame = rgb * 64 * 64
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "64x64",
           "-r", "10", "-i", "-",
           "-f", "lavfi", "-i", f"sine=frequency=440:d={seconds}",
           "-vf", ("scale=in_range=pc:out_range=tv:"
                   "out_color_matrix=bt709,format=yuv420p"),
           "-c:v", "libx264", "-crf", "8", "-preset", "veryfast",
           "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-shortest", path]
    r = subprocess.run(cmd, input=frame * 10 * seconds,
                       capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def mean_rgb_frame(path, n):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='eq(n\\,{n})',"
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,"
         "format=rgb24", "-frames:v", "1", "-fps_mode", "passthrough",
         "-f", "rawvideo", "-"], capture_output=True)
    d = p.stdout
    cnt = len(d) // 3
    assert cnt > 0, (path, n, p.stderr.decode("utf-8", "replace"))
    return tuple(sum(d[i::3]) / cnt for i in range(3))


spec_clips = {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"gain": {"master": 50}}},
    {"clip": "b", "start": 2, "end": 3,
     "state": {"gain": {"master": -50}}}]}
p = cw.color_wheels_plan(spec_clips)
check("clips: خطة لكل كليب legacy=False وsummary بنافذتين مفعّلتين",
      p["applied"] and p["legacy"] is False
      and p["spec_format"] == "clips" and p["grade"] is None
      and p["summary"]["clips"] == 2
      and p["summary"]["applied_clips"] == 2
      and [w["clip"] for w in p["summary"]["windows"]] == ["a", "b"]
      and p["clips"][0]["grade"]["gain"]["r"] == 1.2
      and p["clips"][1]["grade"]["gain"]["r"] == 0.8)
p = cw.color_wheels_plan({"gain": {"master": 50}})
check("قديم عالمي: legacy=True مع تحذير معلن والدرجة حرفيًا",
      p["legacy"] is True and p["clips"] == []
      and any("البرنامج كاملًا" in w for w in p["warnings"])
      and p["grade"]["gain"] == {"r": 1.2, "g": 1.2, "b": 1.2})
check("None: legacy=False بلا تحذير عالمي",
      cw.color_wheels_plan(None)["legacy"] is False
      and cw.color_wheels_plan(None)["warnings"] == [])
p = cw.color_wheels_plan({"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": zero},
    {"clip": "b", "start": 1, "end": 2}]})
check("clips كلها محايدة/غائبة الحالة (تجاور مسموح) هوية",
      p["applied"] is False and p["identity"]
      and p["summary"]["applied_clips"] == 0)
check("clips فارغة هوية بلا تطبيق",
      cw.color_wheels_plan({"clips": []})["applied"] is False)
rejects("clips مخلوطة مع عجلات قديمة تُرفض",
        {"clips": [], "gain": {"master": 1}}, "خلط")
rejects("clips مخلوطة مع payload قديم تُرفض",
        {"clips": [], "wheels": spec_full}, "خلط")
rejects("مفتاح مجهول بجانب clips يُرفض",
        {"clips": [], "foo": 1}, "مجهولة بجانب clips")
rejects("مفتاح كليب مجهول يُرفض",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "state": None, "foo": 1}]}, "مجهولة")
rejects("معرف كليب مكرر يُرفض",
        {"clips": [{"clip": "a", "start": 0, "end": 1},
                   {"clip": "a", "start": 1, "end": 2}]}, "مكرر")
rejects("أكثر من 64 كليبًا يُرفض",
        {"clips": [{"clip": f"c{i}", "start": i, "end": i + 0.5}
                   for i in range(65)]}, "64")
rejects("نوافذ متداخلة تُرفض",
        {"clips": [{"clip": "a", "start": 0, "end": 2},
                   {"clip": "b", "start": 1, "end": 3}]}, "متداخلة")
rejects("نافذة start>=end تُرفض",
        {"clips": [{"clip": "a", "start": 1, "end": 1}]}, "فارغة")
rejects("start سالب يُرفض",
        {"clips": [{"clip": "a", "start": -1, "end": 1}]}, "خارج")
rejects("start bool يُرفض",
        {"clips": [{"clip": "a", "start": True, "end": 1}]},
        "ليست رقمًا")
rejects("end NaN يُرفض",
        {"clips": [{"clip": "a", "start": 0,
                    "end": float("nan")}]}, "غير منتهية")
rejects("نافذة غائبة تُرفض",
        {"clips": [{"clip": "a", "start": 0}]}, "غائبة")
rejects("معرف كليب غائب يُرفض",
        {"clips": [{"start": 0, "end": 1}]}, "معرف غائب")
rejects("حالة كليب فاسدة تُرفض باسم الكليب",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "state": {"gain": {"master": 999}}}]},
        "a: gain.master خارج")
rejects("حالة clips متداخلة تُرفض",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "state": {"clips": []}}]}, "متداخلة")
rejects("JSON clips بمفتاح مكرر يُرفض",
        '{"clips":[],"clips":[]}', "مكرر")
check("JSON clips نصي يُقبل",
      cw.color_wheels_plan(json.dumps(spec_clips))["applied"])

long_src = make_long_src(os.path.join(TMP, "طويل.mp4"))
before_long = mean_rgb_frame(long_src, 15)
dst = os.path.join(TMP, "clips.mp4")
rep = cw.apply_color_wheels(long_src, dst, spec_clips,
                            crf=8, preset="veryfast")
px_a = mean_rgb_frame(dst, 5)      # داخل a: gain+50
px_gap = mean_rgb_frame(dst, 15)   # فجوة هوية
px_b = mean_rgb_frame(dst, 25)     # داخل b: gain-50
exp_a = cw.transform_rgb(before_long, rep["clips"][0]["grade"])
exp_b = cw.transform_rgb(before_long, rep["clips"][1]["grade"])
check("برهان بكسل clips: كليبان مختلفي الدرجة وفجوة هوية ±4",
      rep["applied"] and rep["legacy"] is False
      and all(abs(px_a[i] - exp_a[i]) <= 4
              and px_a[i] > before_long[i] + 5 for i in range(3))
      and all(abs(px_gap[i] - before_long[i]) <= 4
              for i in range(3))
      and all(abs(px_b[i] - exp_b[i]) <= 4
              and px_b[i] < before_long[i] - 5 for i in range(3)),
      f"before={before_long} a={px_a} exp_a={exp_a} "
      f"gap={px_gap} b={px_b} exp_b={exp_b}")
check("clips: مقاطع [مفعّل، هوية، مفعّل] وsummary فعلي وصوت copy",
      [s["rendered"] for s in rep["segments"]] == [True, False, True]
      and [s["clip"] for s in rep["segments"]] == ["a", None, "b"]
      and rep["summary"]["windows"][1]["start"] == 2.0
      and audio_md5(long_src) == audio_md5(dst)
      and rep["audio"] == "copy" and leftovers() == [])
dst = os.path.join(TMP, "clips-هوية.mp4")
rep = cw.apply_color_wheels(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": zero}]})
check("clips هوية: applied=False ولا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst))
sentinel2 = os.path.join(TMP, "قائم2.mp4")
with open(sentinel2, "wb") as fh:
    fh.write(b"sentinel2")
try:
    cw.apply_color_wheels(long_src, sentinel2, {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "state": {"gain": {"master": 999}}}]})
    ok = False
except cw.Reject:
    ok = True
check("clips فاسدة: رفض والناتج القائم كما هو بصفر كتابة",
      ok and open(sentinel2, "rb").read() == b"sentinel2"
      and leftovers() == [])
dst = os.path.join(TMP, "clips-بعد-المدة.mp4")
try:
    cw.apply_color_wheels(long_src, dst, {"clips": [
        {"clip": "a", "start": 99, "end": 100,
         "state": {"gain": {"master": 50}}}]})
    ok, msg = False, ""
except cw.Reject as e:
    ok, msg = True, str(e)
check("clips start بعد مدة البرنامج: رفض مسمّى وصفر ناتج",
      ok and "عند/بعد مدة" in msg and not os.path.exists(dst), msg)
dst = os.path.join(TMP, "clips-قص-نهاية.mp4")
rep = cw.apply_color_wheels(long_src, dst, {"clips": [
    {"clip": "a", "start": 2, "end": 99,
     "state": {"gain": {"master": 50}}}]},
    crf=8, preset="veryfast")
check("clips end متجاوز المدة يُقص بتحذير مسمّى ويُطبق",
      rep["applied"]
      and any("يتجاوز مدة البرنامج" in w and "قُص" in w
              for w in rep["warnings"])
      and mean_rgb_frame(dst, 25)[0] > before_long[0] + 5)
inplace2 = make_long_src(os.path.join(TMP, "clips-في-المكان.mp4"))
h0, a0 = sha(inplace2), audio_md5(inplace2)
rep = cw.apply_color_wheels_file(inplace2, spec_clips,
                                 crf=8, preset="veryfast")
check("clips في المكان ذريًا: تغيّر الفيديو وبقي الصوت بلا tmp",
      rep["applied"] and sha(inplace2) != h0
      and audio_md5(inplace2) == a0 and leftovers() == [])
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "عجلات-تلوين-تصدير.py"),
                    "خطة", "--spec-json", json.dumps(spec_clips)],
                   capture_output=True, text=True)
check("CLI خطة clips: خروج 0 وlegacy=false",
      r.returncode == 0 and json.loads(r.stdout)["legacy"] is False
      and json.loads(r.stdout)["summary"]["clips"] == 2)

# crossfade حدود النوافذ opt-in: غائب/صفر = قطع صلب حرفيًا،
# و400ms منحدر smoothstep مقاس بكسلًا على مولّد موسوم
for _bad in (-1, 501, True, "50", float("nan"), float("inf"), None):
    rejects(f"crossfade_ms مرفوضة {_bad!r}",
            {"clips": [], "crossfade_ms": _bad}, "crossfade_ms")
rejects("crossfade_ms بلا clips تُرفض",
        {"crossfade_ms": 50}, "بلا clips")
rejects("crossfade_ms مع صيغة قديمة تُرفض",
        {"gain": {"master": 50}, "crossfade_ms": 50}, "بلا clips")
rejects("crossfade_ms JSON بلا clips تُرفض",
        '{"crossfade_ms":50}', "بلا clips")
check("crossfade خطة: 50 مقبولة وغائبة/صفر صفر وsummary يحملها",
      cw.color_wheels_plan({"clips": [], "crossfade_ms": 50})
      ["crossfade_ms"] == 50
      and cw.color_wheels_plan({"clips": []})["crossfade_ms"] == 0
      and cw.color_wheels_plan({"clips": [], "crossfade_ms": 0})
      ["crossfade_ms"] == 0
      and cw.color_wheels_plan({"clips": [], "crossfade_ms": 50})
      ["summary"]["crossfade_ms"] == 50)
_color = {"matrix": "bt709", "range": "tv", "pix_fmt": "yuv420p"}
_g_absent = cw._clips_graph(cw.color_wheels_plan(spec_clips),
                            _color, 10.0, 3.0, 30)[0]
_g_zero = cw._clips_graph(
    cw.color_wheels_plan({**spec_clips, "crossfade_ms": 0}),
    _color, 10.0, 3.0, 30)[0]
check("crossfade غائب/صفر: الغراف القائم حرفيًا بلا fade/overlay",
      _g_absent == _g_zero and "fade" not in _g_absent
      and "overlay" not in _g_absent)


def _framemd5(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                        "-map", "0:v", "-f", "framemd5", "-"],
                       capture_output=True, text=True)
    return [ln.split(",")[-1].strip()
            for ln in p.stdout.splitlines()
            if ln and not ln.startswith("#")]


_dst_a = os.path.join(TMP, "xf-غائب.mp4")
_dst_z = os.path.join(TMP, "xf-صفر.mp4")
cw.apply_color_wheels(long_src, _dst_a, spec_clips,
                      crf=8, preset="veryfast")
cw.apply_color_wheels(long_src, _dst_z,
                      {**spec_clips, "crossfade_ms": 0},
                      crf=8, preset="veryfast")
check("crossfade غائب/صفر: framemd5 حرفي و30 إطارًا",
      _framemd5(_dst_a) == _framemd5(_dst_z)
      and len(_framemd5(_dst_a)) == 30)
_spec_xf = {"clips": [{"clip": "a", "start": 1, "end": 2,
                       "state": {"gain": {"master": 100}}}],
            "crossfade_ms": 400}
_dst_xf = os.path.join(TMP, "xf-400.mp4")
_rep_xf = cw.apply_color_wheels(long_src, _dst_xf, _spec_xf,
                                crf=8, preset="veryfast")
_exp_xf = cw.transform_rgb(before_long, _rep_xf["clips"][0]["grade"])


def _ratio(n):
    px = mean_rgb_frame(_dst_xf, n)
    return sum((px[i] - before_long[i])
               / (_exp_xf[i] - before_long[i])
               for i in range(3)) / 3


# نافذة إطارات 10..19 ومنحدر 4 إطارات: smoothstep بمركز الإطار
# ‏0.043/0.316/0.684/0.957 ثم كامل في الوسط ثم نزول متماثل
_r = {n: _ratio(n) for n in (5, 10, 11, 12, 13, 14, 15, 19, 25)}
print("crossfade مقاس نسب:", {n: round(v, 3) for n, v in _r.items()})
check("crossfade 400ms: حافة≈هوية ومنحدر smoothstep صاعد مقاس",
      abs(_r[10] - 0.043) <= 0.06 and abs(_r[11] - 0.316) <= 0.08
      and abs(_r[12] - 0.684) <= 0.08 and abs(_r[13] - 0.957) <= 0.06
      and _r[10] < _r[11] < _r[12] < _r[13],
      str(_r))
check("crossfade 400ms: وسط كامل وفجوتان هوية ومدة/صوت/تقرير",
      abs(_r[14] - 1.0) <= 0.06 and abs(_r[15] - 1.0) <= 0.06
      and abs(_r[19] - 0.043) <= 0.06
      and abs(_r[5]) <= 0.06 and abs(_r[25]) <= 0.06
      and len(_framemd5(_dst_xf)) == 30
      and audio_md5(long_src) == audio_md5(_dst_xf)
      and _rep_xf["summary"]["crossfade_ms"] == 400
      and "crossfade 400ms" in _rep_xf["note"]
      and leftovers() == [], str(_r))
# crossfade_adjacent opt-in: غائب/False حرفيًا، رفض مسمّى،
# ومزج مباشر بين درجتين بلا هوية بوزن مقاس عند إطاري الحد
# (offset خطي: وزن b النظري smoothstep(7/16)=0.409 عند آخر
# إطار a وsmoothstep(9/16)=0.591 عند أول إطار b، منحدر 4+4)
_spec_adj = {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"offset": {"master": 50}}},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"offset": {"master": -50}}}],
    "crossfade_ms": 400}
_p_abs = cw.color_wheels_plan(_spec_adj)
_p_false = cw.color_wheels_plan(
    {**_spec_adj, "crossfade_adjacent": False})
_plan_abs_g = cw.color_wheels_plan(_spec_adj)
_g_abs = cw._clips_graph(_plan_abs_g, _color, 10.0, 3.0, 30)
_plan_false_g = cw.color_wheels_plan(
    {**_spec_adj, "crossfade_adjacent": False})
_g_false = cw._clips_graph(_plan_false_g, _color, 10.0, 3.0, 30)
_sum_abs = cw._clips_summary(_plan_abs_g, 10.0, _g_abs[2])
_sum_false = cw._clips_summary(_plan_false_g, 10.0, _g_false[2])
_dst_abs = os.path.join(TMP, "xf-adj-غائب.mp4")
_dst_false = os.path.join(TMP, "xf-adj-false.mp4")
_rep_abs = cw.apply_color_wheels(long_src, _dst_abs, _spec_adj,
                                 crf=8, preset="veryfast")
_rep_false = cw.apply_color_wheels(
    long_src, _dst_false,
    {**_spec_adj, "crossfade_adjacent": False},
    crf=8, preset="veryfast")
check("crossfade_adjacent غائب=False: خطة وغراف وتقرير حرفيًا "
      "بلا مفتاح جديد",
      _p_abs == _p_false
      and "crossfade_adjacent" not in _p_abs
      and "adjacent_pairs" not in _p_abs
      and "crossfade_adjacent" not in _p_abs["summary"]
      and "adjacent_pairs" not in _p_abs["summary"]
      and _g_abs == _g_false
      and all("adjacent_direct" not in s for s in _g_abs[2])
      and _sum_abs == _sum_false
      and "crossfade_adjacent" not in _sum_abs
      and _framemd5(_dst_abs) == _framemd5(_dst_false)
      and {k: v for k, v in _rep_abs.items() if k != "output"}
      == {k: v for k, v in _rep_false.items() if k != "output"})


def _adj_rejects(spec):
    try:
        cw.color_wheels_plan(spec)
    except cw.Reject as e:
        return "crossfade_adjacent" in str(e)
    return False


_sentinel_adj = os.path.join(TMP, "xf-adj-قائم.mp4")
with open(_sentinel_adj, "wb") as fh:
    fh.write(b"sentinel-adj")
def _adj_rejects_apply():
    try:
        cw.apply_color_wheels(
            long_src, _sentinel_adj,
            {"clips": _spec_adj["clips"],
             "crossfade_adjacent": True})
    except cw.Reject as e:
        return "crossfade_adjacent" in str(e)
    return False


check("crossfade_adjacent رفض: غير bool/بلا ms/بلا زوج/بلا "
      "clips وصفر ناتج",
      _adj_rejects({**_spec_adj, "crossfade_adjacent": 1})
      and _adj_rejects({**_spec_adj,
                        "crossfade_adjacent": "true"})
      and _adj_rejects({"clips": _spec_adj["clips"],
                        "crossfade_adjacent": True})
      and _adj_rejects({**_spec_adj, "crossfade_ms": 0,
                        "crossfade_adjacent": True})
      and _adj_rejects(
          {"clips": [_spec_adj["clips"][0],
                     {**_spec_adj["clips"][1],
                      "start": 1.5, "end": 2.5}],
           "crossfade_ms": 400, "crossfade_adjacent": True})
      and _adj_rejects({"gain": {"master": 50},
                        "crossfade_adjacent": True})
      and _adj_rejects({"crossfade_adjacent": False})
      and _adj_rejects('{"crossfade_adjacent":true}')
      and _adj_rejects({"clips": [], "crossfade_ms": 400,
                        "crossfade_adjacent": True})
      and (lambda: _adj_rejects_apply())()
      and open(_sentinel_adj, "rb").read() == b"sentinel-adj"
      and leftovers() == [])


_chain_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"offset": {"master": 50}}},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"offset": {"master": -50}}},
    {"clip": "c", "start": 2, "end": 3,
     "state": {"offset": {"master": 100}}},
    {"clip": "d", "start": 3.5, "end": 4,
     "state": {"offset": {"master": 50}}}],
    "crossfade_ms": 400, "crossfade_adjacent": True}
_chain_plan = cw.color_wheels_plan(_chain_spec)
_chain_g = cw._clips_graph(_chain_plan, _color, 10.0, 4.0, 40)
_chain_sum = cw._clips_summary(_chain_plan, 10.0, _chain_g[2])
check("crossfade_adjacent سلسلة: كل حد على حدة وغير المتجاور "
      "بلا مباشر",
      _chain_plan["adjacent_pairs"] == [["a", "b"], ["b", "c"]]
      and _chain_sum["crossfade_adjacent"] is True
      and _chain_sum["adjacent_pairs"] == [["a", "b"], ["b", "c"]]
      and [s["adjacent_direct"] for s in _chain_g[2]]
      == [True, True, True, False, False]
      and [s["clip"] for s in _chain_g[2]]
      == ["a", "b", "c", None, "d"],
      f"segments={_chain_g[2]}")
_dst_adj = os.path.join(TMP, "xf-متجاور.mp4")
_rep_adj = cw.apply_color_wheels(
    long_src, _dst_adj,
    {**_spec_adj, "crossfade_adjacent": True},
    crf=8, preset="veryfast")
_px5 = mean_rgb_frame(_dst_adj, 5)    # وسط a: درجة كاملة
_px15 = mean_rgb_frame(_dst_adj, 15)  # وسط b: درجة كاملة
_px9 = mean_rgb_frame(_dst_adj, 9)    # آخر a: مزج مباشر
_px10 = mean_rgb_frame(_dst_adj, 10)  # أول b: مزج مباشر


def _w_toward(px, pure_from, pure_to):
    return sum((px[i] - pure_from[i])
               / (pure_to[i] - pure_from[i])
               for i in range(3)) / 3


_w9 = _w_toward(_px9, _px5, _px15)
_w10 = _w_toward(_px10, _px5, _px15)
print("crossfade_adjacent مقاس وزن b:",
      f"f9={_w9:.3f} (نظري 0.409) f10={_w10:.3f} (نظري 0.591) "
      f"pure_a={_px5} pure_b={_px15} before={before_long}")
check("crossfade_adjacent متجاوران: مزج مباشر بوزن مقاس عند "
      "إطاري الحد لا هوية",
      abs(_w9 - 0.409) <= 0.06 and abs(_w10 - 0.591) <= 0.06
      and _w9 < 0.5 < _w10
      and all(_px5[i] > before_long[i] + 5
              and _px15[i] < before_long[i] - 5
              and abs(mean_rgb_frame(_dst_adj, 0)[i]
                      - before_long[i]) <= 4
              and abs(mean_rgb_frame(_dst_adj, 19)[i]
                      - before_long[i]) <= 4
              and abs(mean_rgb_frame(_dst_adj, 25)[i]
                      - before_long[i]) <= 4 for i in range(3))
      and _rep_adj["crossfade_adjacent"] is True
      and _rep_adj["adjacent_pairs"] == [["a", "b"]]
      and _rep_adj["summary"]["crossfade_adjacent"] is True
      and _rep_adj["summary"]["adjacent_pairs"] == [["a", "b"]]
      and [s["adjacent_direct"] for s in _rep_adj["segments"]]
      == [True, True, False]
      and "مزج مباشر" in _rep_adj["note"]
      and len(_framemd5(_dst_adj)) == 30
      and audio_md5(long_src) == audio_md5(_dst_adj)
      and _rep_adj["audio"] == "copy" and leftovers() == [],
      f"w9={_w9} w10={_w10} f9={_px9} f10={_px10}")
_dst_id = os.path.join(TMP, "xf-adj-هوية.mp4")
_rep_id = cw.apply_color_wheels(long_src, _dst_id, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"offset": {"master": 50}}},
    {"clip": "b", "start": 1, "end": 2, "state": None}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=8, preset="veryfast")
_id_pure = mean_rgb_frame(_dst_id, 5)
_id_w9 = _w_toward(mean_rgb_frame(_dst_id, 9),
                   _id_pure, before_long)
_id_w10 = _w_toward(mean_rgb_frame(_dst_id, 10),
                    _id_pure, before_long)
print("crossfade_adjacent هوية داخل زوج وزن مقاس:",
      f"f9={_id_w9:.3f} f10={_id_w10:.3f}")
check("crossfade_adjacent هوية داخل زوج: تشارك بوزن مقاس "
      "وتُرندر قسرًا",
      abs(_id_w9 - 0.409) <= 0.06
      and abs(_id_w10 - 0.591) <= 0.06
      and _rep_id["summary"]["applied_clips"] == 1
      and [s["rendered"] for s in _rep_id["segments"]]
      == [True, True, False]
      and [s["adjacent_direct"] for s in _rep_id["segments"]]
      == [True, True, False]
      and all(abs(mean_rgb_frame(_dst_id, 15)[i]
                  - before_long[i]) <= 4 for i in range(3))
      and len(_framemd5(_dst_id)) == 30
      and audio_md5(long_src) == audio_md5(_dst_id),
      f"w9={_id_w9} w10={_id_w10}")
_dst_chain = os.path.join(TMP, "xf-adj-سلسلة.mp4")
_rep_chain = cw.apply_color_wheels(
    long_src, _dst_chain,
    {"clips": _chain_spec["clips"][:3], "crossfade_ms": 400,
     "crossfade_adjacent": True}, crf=8, preset="veryfast")
_ch_a = mean_rgb_frame(_dst_chain, 5)
_ch_b = mean_rgb_frame(_dst_chain, 15)
_ch_c = mean_rgb_frame(_dst_chain, 25)
_ch_w = [_w_toward(mean_rgb_frame(_dst_chain, 9), _ch_a, _ch_b),
         _w_toward(mean_rgb_frame(_dst_chain, 10), _ch_a, _ch_b),
         _w_toward(mean_rgb_frame(_dst_chain, 19), _ch_b, _ch_c),
         _w_toward(mean_rgb_frame(_dst_chain, 20), _ch_b, _ch_c)]
print("crossfade_adjacent سلسلة ثلاثية أوزان مقاسة:",
      [round(v, 3) for v in _ch_w])
check("crossfade_adjacent سلسلة ثلاثية بكسل: حدّان مباشران "
      "بوزن مقاس",
      abs(_ch_w[0] - 0.409) <= 0.06
      and abs(_ch_w[1] - 0.591) <= 0.06
      and abs(_ch_w[2] - 0.409) <= 0.06
      and abs(_ch_w[3] - 0.591) <= 0.06
      and _rep_chain["adjacent_pairs"] == [["a", "b"], ["b", "c"]]
      and [s["adjacent_direct"] for s in _rep_chain["segments"]]
      == [True, True, True]
      and len(_framemd5(_dst_chain)) == 30
      and audio_md5(long_src) == audio_md5(_dst_chain),
      f"weights={_ch_w}")
_sentinel_nr = os.path.join(TMP, "xf-adj-إطار.mp4")
with open(_sentinel_nr, "wb") as fh:
    fh.write(b"sentinel-nr")


def _no_ramp():
    try:
        cw.apply_color_wheels(long_src, _sentinel_nr, {"clips": [
            {"clip": "a", "start": 0, "end": 0.1,
             "state": {"offset": {"master": 50}}},
            {"clip": "b", "start": 0.1, "end": 0.2,
             "state": {"offset": {"master": -50}}}],
            "crossfade_ms": 400, "crossfade_adjacent": True})
    except cw.Reject as e:
        return "لا إطارات منحدر" in str(e)
    return False


check("crossfade_adjacent زوج إطار/إطار: رفض مسمّى وصفر "
      "ناتج",
      _no_ramp()
      and open(_sentinel_nr, "rb").read() == b"sentinel-nr"
      and leftovers() == [])
_sentinel_xf = os.path.join(TMP, "xf-قائم.mp4")
with open(_sentinel_xf, "wb") as fh:
    fh.write(b"sentinel-xf")
try:
    cw.apply_color_wheels(long_src, _sentinel_xf,
                          {**spec_clips, "crossfade_ms": 999})
    _ok_xf = False
except cw.Reject:
    _ok_xf = True
check("crossfade فاسدة عند التطبيق: رفض مسمّى وصفر ناتج",
      _ok_xf and open(_sentinel_xf, "rb").read() == b"sentinel-xf"
      and leftovers() == [])

# ربط برنامج.py: خطة العجلات عبر القانوني نفسه
import importlib.util as _ilu
_spec=_ilu.spec_from_file_location("prog_wheels",os.path.join(HERE,"برنامج.py"))
_prog=_ilu.module_from_spec(_spec);_spec.loader.exec_module(_prog)
check("ربط: _color_wheels_plan غائب/محايد بلا تطبيق",
      _prog._color_wheels_plan(None)["applied"] is False
      and _prog._color_wheels_plan({"gain":{"master":0}})["applied"] is False)
def _raises_wheels():
    try:
        _prog._color_wheels_plan({"gain":{"master":999}})
    except ValueError as e:
        return "color_wheels" in str(e)
    return False
check("ربط: _color_wheels_plan فعّال وفاسد رفض مسمّى",
      _prog._color_wheels_plan({"gain":{"master":50}})["applied"] is True
      and (lambda: (lambda: (_ for _ in ()).throw(ValueError)) if False else _raises_wheels())())

check("ربط: export/API يحملان color_wheels",
      "color_wheels=None" in open(os.path.join(HERE,"برنامج.py"),encoding="utf-8").read()
      and 'color_wheels=b.get("color_wheels")' in open(os.path.join(HERE,"برنامج.py"),encoding="utf-8").read()
      and 'color_wheels=body.get("color_wheels")' in open(os.path.join(HERE,"برنامج.py"),encoding="utf-8").read())

print(f"\nالنتيجة: {passed} ناجح، {failed} فاشل، "
      f"المجموع {passed + failed}")
sys.exit(1 if failed else 0)
