#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Photo Develop للتصدير: صيغة حالة/JSON واجهة برنامج.py
وصيغة clips[] لكل كليب في نافذته (برهان بكسل مولّد 3ث: حالة A
وفجوة هوية framemd5 وحالة B وحدود إطار وصوت copy)، تحقق صارم
برفض مسمّى وصفر ناتج، هوية opt-in بلا ملفات، برهان
بكسلي على رقع لون معلومة لكل مجموعة (WB/Tone/Presence/كامل)
وشبكة ألوان RGB مباشرة مقابل الصيغة النقية، حدة مكانية على حافة
درجية (موجبة وسالبة)، إحلال ذري بلا كتابة فوق قائم وصوت منسوخ،
وcrossfade_ms opt-in عند حدود النوافذ (غائب/صفر = قطع صلب
وغراف حرفي، و400ms smoothstep مقاس حافة/منحدر/وسط/فجوة/مدة،
ومتجاوران عبر الهوية، وقصير إطارين/إطار واحد)،
وcrossfade_adjacent opt-in (غائب/False حرفيًا بلا مفتاح،
وTrue مزج smoothstep مباشر بين حالتي المتجاورين بلا هبوط
هوية مقاس عند الحد ووسطي النافذتين والفجوات، وهوية داخل
زوج/سلسلة، ومنحدرات غير متساوية، ورفض مسمّى صفر ناتج).
التشغيل: python3 اختبارات-photo-develop-تصدير.py"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "photo_develop_export",
    os.path.join(HERE, "photo-develop-تصدير.py"))
pd = importlib.util.module_from_spec(_spec)
sys.modules["photo_develop_export"] = pd
_spec.loader.exec_module(pd)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def rejects(name, spec, needle=""):
    try:
        pd.photo_develop_plan(spec)
    except pd.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


TMP = tempfile.mkdtemp(prefix="photo-develop-اختبار-")
PATCHES = [(200, 40, 30), (40, 160, 90), (30, 60, 200),
           (150, 150, 150)]


def make_src(path, mode="709"):
    """مصدر أربع رقع لون معلومة 256x64 ← yuv420p bt709/tv + صوت
    (mode=none بلا وسم لون، mode=hdr موسوم PQ)."""
    row = b"".join(bytes(c) * 64 for c in PATCHES)
    frame = row * 64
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
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "256x64",
           "-r", "10", "-i", "-",
           "-f", "lavfi", "-i", "sine=frequency=440:d=0.5",
           "-vf", vf, "-c:v", "libx264", "-crf", "8",
           "-preset", "veryfast"] + tags + \
          ["-c:a", "aac", "-shortest", path]
    r = subprocess.run(cmd, input=frame * 5, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def make_step(path):
    """حافة درجية رمادية 128|64 في 64x64 ← yuv420p bt709/tv."""
    row = bytes([128, 128, 128]) * 32 + bytes([64, 64, 64]) * 32
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "64x64",
           "-r", "10", "-i", "-",
           "-vf", "scale=in_range=pc:out_range=tv:"
                  "out_color_matrix=bt709,format=yuv420p",
           "-c:v", "libx264", "-crf", "8", "-preset", "veryfast",
           "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv", path]
    r = subprocess.run(cmd, input=row * 64 * 5, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def mean_patch(path, idx):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf",
         f"crop=32:32:{idx * 64 + 16}:16,"
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,"
         "format=rgb24", "-f", "rawvideo", "-"], capture_output=True)
    d = p.stdout
    n = len(d) // 3
    assert n > 0, path
    return tuple(sum(d[i::3]) / n for i in range(3))


def column_profile(path):
    """متوسط كل عمود (قناة R) بعد فك إلى RGB كامل المدى."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf",
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,"
         "format=rgb24", "-f", "rawvideo", "-"], capture_output=True)
    d = p.stdout
    w = 64
    return [sum(d[(y * w + x) * 3] for y in range(16, 48)) / 32
            for x in range(w)]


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
            if f.startswith(".photo-develop")]


def close(got, want, tol):
    return all(abs(g - w) <= tol for g, w in zip(got, want))


# ------------------------------------------------ خطة/تحقق بلا رندر
p = pd.photo_develop_plan(None)
check("None هوية applied=False بلا فلتر",
      p["applied"] is False and p["identity"] and p["filter"] == "")
p = pd.photo_develop_plan({"enabled": False, "exposure": 50})
check("enabled=false مع تعديل: هوية opt-in",
      p["applied"] is False and p["identity"])
p = pd.photo_develop_plan({"exposure": 50})
check("غياب enabled: هوية (opt-in صريح مطلوب)",
      p["applied"] is False and p["identity"])
p = pd.photo_develop_plan({"enabled": True})
check("مفعّل والاثنا عشر صفرًا: هوية",
      p["applied"] is False and p["identity"] and p["stages"] == [])
p = pd.photo_develop_plan(
    {"enabled": True, "saturation": 20, "vibrance": -40})
check("saturation/vibrance متعاكسان (s=1): هوية معلنة",
      p["applied"] is False and p["identity"]
      and any("تلغي" in w for w in p["warnings"]), str(p["warnings"]))
p = pd.photo_develop_plan({"enabled": True, "preset": "horror"})
check("preset وحده يوسّع قيم الواجهة (horror)",
      p["applied"] and p["photo_develop"]["exposure"] == -22
      and p["photo_develop"]["sharpness"] == 30
      and p["stages"] == ["white_balance", "saturation",
                          "tone_lut", "sharpness"], str(p["stages"]))
p = pd.photo_develop_plan({"enabled": True, "preset": "horror",
                           "exposure": 10})
check("حقول مع preset: الحقول حاكمة والباقي صفر",
      p["photo_develop"]["exposure"] == 10
      and p["photo_develop"]["contrast"] == 0)
payload = {"tool": "Story Nox Photo Develop", "version": 1,
           "clip": "program", "previewOnly": True, "enabled": True,
           "preset": "warm",
           "fields": dict(pd.PRESETS["warm"]),
           "note": "تطوير معاينة"}
_st = pd.photo_develop_plan({"enabled": True, **pd.PRESETS["warm"]})
payload["toneLut"] = _st["tone_lut"]
payload["wbMatrix"] = pd.wb_matrix(_st["photo_develop"])
payload["saturation"] = _st["saturation_value"]
payload["kernel"] = _st["kernel"]
p = pd.photo_develop_plan(payload)
check("payload الواجهة المصدّر بمشتقات متسقة مقبول",
      p["applied"] and p["spec_format"] == "payload")
p = pd.photo_develop_plan(json.dumps(payload))
check("payload كنص JSON مقبول spec_format=json",
      p["applied"] and p["spec_format"] == "json")
check("wb_gains horror مطابقة صيغة الواجهة",
      pd.wb_gains(pd.photo_develop_plan(
          {"enabled": True, "preset": "horror"})["photo_develop"])
      == (0.9685, 0.982, 1.0405))
check("sat_value: saturation+vibrance/2",
      pd.sat_value({"saturation": 60, "vibrance": 40}) == 1.8
      and pd.sat_value({"saturation": 100, "vibrance": 100}) == 2.5
      and pd.sat_value({"saturation": -100, "vibrance": 0}) == 0)
check("tone_lut محايد = هوية 17 نقطة",
      pd.tone_lut(pd.DEFAULTS)
      == [round(i / 16, 4) for i in range(17)])
check("kernel sharpness=50: k=0.4 ومركز 2.6",
      pd.kernel({"sharpness": 50})
      == [0, -0.4, 0, -0.4, 2.6, -0.4, 0, -0.4, 0])
p = pd.photo_develop_plan({"enabled": True, "saturation": 100,
                           "vibrance": 100})
check("s=2.5 فوق 2: تحذير geq وفلتر geq بمصفوفة واحدة",
      any("geq" in w for w in p["warnings"])
      and "geq=" in p["filter"]
      and "colorchannelmixer" not in p["filter"], p["filter"])
p = pd.photo_develop_plan({"enabled": True, "vibrance": 30,
                           "clarity": 20})
check("vibrance/clarity: تحذيرا تقريب مسمّيان",
      any("vibrance" in w for w in p["warnings"])
      and any("clarity" in w for w in p["warnings"]))

rejects("مفتاح مجهول في الحالة",
        {"enabled": True, "dehaze": 10}, "مجهول")
rejects("قيمة خارج النطاق", {"enabled": True, "exposure": 101},
        "خارج")
rejects("sharpness تحت −50", {"enabled": True, "sharpness": -51},
        "خارج")
rejects("عدد غير صحيح", {"enabled": True, "contrast": 10.5},
        "صحيحًا")
rejects("enabled ليست منطقية", {"enabled": "yes", "exposure": 5},
        "منطقية")
rejects("preset مجهول", {"enabled": True, "preset": "neon"},
        "preset")
rejects("قاموس فارغ", {}, "غير فارغ")
rejects("نوع spec فاسد", 42, "قاموس")
rejects("JSON بمفتاح مكرر",
        '{"enabled":true,"exposure":10,"exposure":20}', "مكرر")
rejects("JSON ثابت NaN", '{"enabled":true,"exposure":NaN}',
        "غير منتهٍ")
bad = dict(payload)
bad["toneLut"] = [0] * 17
rejects("payload بمشتق toneLut متناقض", bad, "toneLut")
bad = dict(payload)
bad["tool"] = "أداة أخرى"
rejects("payload tool مجهول", bad, "tool")
bad = dict(payload)
del bad["fields"]
rejects("payload بلا fields", bad, "fields")
bad = dict(payload)
bad["previewOnly"] = False
rejects("payload previewOnly ليست true", bad, "previewOnly")
bad = dict(payload)
bad["fields"] = {"enabled": True}
rejects("fields بمفتاح ليس تعديلًا", bad, "مجهول")

# ------------------------------------------------ برهان RGB مباشر
def core_rgb(spec, colors, w=64):
    """ألوان خام ← core_filter مباشرة (بلا YUV) ← ألوان ناتجة."""
    h = (len(colors) + w - 1) // w
    raw = b"".join(bytes(c) for c in colors)
    raw += bytes(colors[-1]) * (w * h - len(colors))
    st = pd.photo_develop_plan(spec)["photo_develop"]
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt",
         "rgb24", "-s", f"{w}x{h}", "-i", "-",
         "-vf", pd.core_filter(st), "-frames:v", "1",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        input=raw, capture_output=True)
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")
    d = p.stdout
    return [tuple(d[i * 3:i * 3 + 3]) for i in range(len(colors))], st


grid = [(r, g, b) for r in range(0, 256, 17)
        for g in range(0, 256, 17) for b in range(0, 256, 17)]
for name, spec, tol in [
        ("WB فقط", {"enabled": True, "temperature": 80,
                    "tint": -40}, 1),
        ("Tone+clarity فقط",
         {"enabled": True, "exposure": -30, "contrast": 40,
          "highlights": -50, "shadows": 35, "whites": 20,
          "blacks": -25, "clarity": 45}, 1),
        ("Presence تشبع/vibrance",
         {"enabled": True, "saturation": 60, "vibrance": 40}, 1),
        ("تشبع أقصى s=2.5 عبر geq",
         {"enabled": True, "saturation": 100, "vibrance": 100}, 1),
        ("كامل بلا حدة (horror)",
         {"enabled": True, **{k: v for k, v in
                              pd.PRESETS["horror"].items()
                              if k != "sharpness"}}, 2)]:
    got, st = core_rgb(spec, grid)
    worst = max(abs(g[i] - pd.transform_rgb(c, st)[i])
                for g, c in zip(got, grid) for i in range(3))
    check(f"core_filter مطابق للصيغة النقية ({name}): "
          f"{len(grid)} لونًا، أسوأ انحراف {worst} ≤ {tol}",
          worst <= tol, f"worst={worst}")
grays = [(i, i, i) for i in range(256)]
got, st = core_rgb({"enabled": True, "exposure": 45,
                    "contrast": -35, "highlights": 60,
                    "shadows": -60, "whites": -40, "blacks": 40,
                    "clarity": -70}, grays, w=256)
worst = max(abs(g[0] - pd.transform_rgb(c, st)[0])
            for g, c in zip(got, grays))
check(f"Tone LUT على 256 رماديًا: أسوأ انحراف {worst} ≤ 1",
      worst <= 1, f"worst={worst}")

# ------------------------------------------------ رقع ملف فعلي
src = make_src(os.path.join(TMP, "مصدر.mp4"))
base = [mean_patch(src, i) for i in range(4)]
check("رقع المصدر معلومة مقاسة قريبة من المعلنة",
      all(close(base[i], PATCHES[i], 4) for i in range(4)),
      str(base))
groups = [
    ("WB", {"enabled": True, "temperature": 80, "tint": -40}),
    ("Tone", {"enabled": True, "exposure": -30, "contrast": 40,
              "highlights": -50, "shadows": 35, "whites": 20,
              "blacks": -25}),
    ("Presence", {"enabled": True, "vibrance": 50,
                  "saturation": 40, "clarity": 40}),
    ("horror كامل", {"enabled": True, "preset": "horror"}),
    ("mono أبيض وأسود", {"enabled": True, "preset": "mono"}),
]
for name, spec in groups:
    dst = os.path.join(TMP, f"ناتج-{name}.mp4")
    rep = pd.apply_photo_develop(src, dst, spec, crf=8,
                                 preset="veryfast")
    st = rep["photo_develop"]
    ok = rep["applied"] and rep["audio"] == "copy"
    detail = ""
    for i in range(4):
        want = pd.transform_rgb(
            tuple(round(v) for v in base[i]), st)
        got = mean_patch(dst, i)
        if not close(got, want, 5):
            ok, detail = False, f"رقعة {i}: got={got} want={want}"
    check(f"رقع {name}: الناتج بالمتوقع من الصيغة ±5 وصوت منسوخ",
          ok, detail)
check("الصوت منسوخ حرفيًا (md5 القناة متطابق)",
      audio_md5(src) == audio_md5(
          os.path.join(TMP, "ناتج-horror كامل.mp4")))
check("لا ملفات مؤقتة متبقية بعد التطبيق", leftovers() == [])

# حدة مكانية: حافة درجية 128|64
step = make_step(os.path.join(TMP, "حافة.mp4"))
prof0 = column_profile(step)
check("حافة المصدر: يسار ~128 ويمين ~64",
      abs(prof0[16] - 128) <= 4 and abs(prof0[48] - 64) <= 4,
      f"{prof0[16]:.1f}/{prof0[48]:.1f}")
for name, sharp, want_l, want_r in [
        ("حدة +50 (k=0.4)", 50, 154, 38),
        ("تنعيم −50 (k=−0.4)", -50, 102, 90)]:
    dst = os.path.join(TMP, f"حافة-{sharp}.mp4")
    pd.apply_photo_develop(step, dst,
                           {"enabled": True, "sharpness": sharp},
                           crf=8, preset="veryfast")
    prof = column_profile(dst)
    check(f"{name}: عمودا الحافة {prof[31]:.0f}/{prof[32]:.0f} "
          f"بالمتوقع {want_l}/{want_r} ±7 والداخل ثابت",
          abs(prof[31] - want_l) <= 7
          and abs(prof[32] - want_r) <= 7
          and abs(prof[16] - 128) <= 5
          and abs(prof[48] - 64) <= 5,
          f"{prof[31]:.1f}/{prof[32]:.1f}/{prof[16]:.1f}/"
          f"{prof[48]:.1f}")

# ------------------------------------------------ هوية/رفض بلا ملفات
dst = os.path.join(TMP, "هوية.mp4")
rep = pd.apply_photo_develop(src, dst, None)
check("None: applied=False ولا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst))
rep = pd.apply_photo_develop(src, dst,
                             {"enabled": False, "exposure": 90})
check("مطفأ: applied=False ولا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst))
before = sha(src)
rep = pd.apply_photo_develop_file(src, {"enabled": True})
check("هوية في المكان: الملف لم يُلمس (بصمة ثابتة)",
      rep["applied"] is False and sha(src) == before)
dst = os.path.join(TMP, "قائم.mp4")
with open(dst, "wb") as fh:
    fh.write(b"keep-me")
try:
    pd.apply_photo_develop(src, dst, {"enabled": True,
                                      "exposure": 20})
    ok, msg = False, ""
except pd.Reject as e:
    ok, msg = True, str(e)
check("ناتج قائم مختلف: رفض بلا كتابة فوقه",
      ok and "قائم" in msg
      and open(dst, "rb").read() == b"keep-me", msg)
try:
    pd.apply_photo_develop(src, os.path.join(TMP, "فاسد.mp4"),
                           {"enabled": True, "exposure": 500})
    ok, msg = False, ""
except pd.Reject as e:
    ok, msg = True, str(e)
check("spec فاسد: رفض وصفر ناتج",
      ok and not os.path.exists(os.path.join(TMP, "فاسد.mp4")), msg)
corrupt = os.path.join(TMP, "تالف.mp4")
with open(corrupt, "wb") as fh:
    fh.write(b"not a video" * 100)
dst = os.path.join(TMP, "تالف-ناتج.mp4")
try:
    pd.apply_photo_develop(corrupt, dst, {"enabled": True,
                                          "exposure": 20})
    ok, msg = False, ""
except pd.Reject as e:
    ok, msg = True, str(e)
check("مصدر تالف: رفض مسمّى وصفر ناتج",
      ok and not os.path.exists(dst), msg)
dst = os.path.join(TMP, "غائب-ناتج.mp4")
try:
    pd.apply_photo_develop(os.path.join(TMP, "غائب.mp4"), dst,
                           {"enabled": True, "exposure": 20})
    ok = False
except pd.Reject:
    ok = True
check("مصدر غائب: رفض وصفر ناتج", ok and not os.path.exists(dst))

# تطبيق في المكان + صوت
inplace = make_src(os.path.join(TMP, "في-المكان.mp4"))
md5_before, sha_before = audio_md5(inplace), sha(inplace)
rep = pd.apply_photo_develop_file(
    inplace, {"enabled": True, "preset": "vivid"},
    crf=8, preset="veryfast")
check("تطبيق في المكان: تغيّر الفيديو وبقي الصوت منسوخًا بلا tmp",
      rep["applied"] and sha(inplace) != sha_before
      and audio_md5(inplace) == md5_before and leftovers() == [])

untagged = make_src(os.path.join(TMP, "بلا-وسم.mp4"), mode="none")
dst = os.path.join(TMP, "بلا-وسم-ناتج.mp4")
rep = pd.apply_photo_develop(untagged, dst,
                             {"enabled": True, "exposure": 20},
                             crf=8, preset="veryfast")
check("مصدر بلا وسم لون: افتراض bt709/tv معلَن في التحذيرات",
      rep["applied"] and rep["input_color"]["assumed"]
      and any("افتُرض" in w for w in rep["warnings"]),
      str(rep["warnings"]))
hdr = make_src(os.path.join(TMP, "hdr.mp4"), mode="hdr")
dst = os.path.join(TMP, "hdr-ناتج.mp4")
try:
    pd.apply_photo_develop(hdr, dst, {"enabled": True,
                                      "exposure": 20})
    ok, msg = False, ""
except pd.Reject as e:
    ok, msg = True, str(e)
check("مصدر HDR ‏PQ يُرفض صراحة وصفر ناتج",
      ok and "HDR" in msg and not os.path.exists(dst), msg)

# ------------------------------------------------ لكل كليب في نافذته
# عقد clips[] ورفض مسمّى قبل الرندر (مرآة Transform)
p = pd.photo_develop_plan({"clips": [
    {"clip": "b", "start": 2, "end": 3,
     "state": {"enabled": True, "exposure": -40}},
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": True, "temperature": 80}}]})
check("clips[] مرتبة بالبداية وstages موحدة وsummary نوافذ",
      p["applied"] and p["legacy"] is False
      and p["spec_format"] == "clips"
      and [c["clip"] for c in p["clips"]] == ["a", "b"]
      and p["stages"] == ["white_balance", "tone_lut"]
      and [(w["clip"], w["start"], w["end"])
           for w in p["summary"]["windows"]]
      == [("a", 0.0, 1.0), ("b", 2.0, 3.0)]
      and p["summary"]["applied_clips"] == 2, str(p["summary"]))
rejects("خلط clips مع enabled قديم مرفوض",
        {"clips": [], "enabled": True, "exposure": 5}, "خلط")
rejects("خلط clips مع fields payload مرفوض",
        {"clips": [], "fields": {}}, "خلط")
rejects("مفتاح مجهول مع clips مرفوض", {"clips": [], "x": 1},
        "مجهولة")
rejects("مفتاح كليب مجهول مرفوض",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "state": {"enabled": True, "exposure": 5},
                    "zoom": 2}]}, "مجهولة")
rejects("نوافذ متداخلة مرفوضة",
        {"clips": [{"clip": "a", "start": 0, "end": 2,
                    "state": {"enabled": True, "exposure": 5}},
                   {"clip": "b", "start": 1, "end": 3,
                    "state": {"enabled": True, "exposure": 5}}]},
        "متداخلة")
rejects("معرف كليب مكرر مرفوض",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "state": {"enabled": True, "exposure": 5}},
                   {"clip": "a", "start": 1, "end": 2,
                    "state": {"enabled": True, "exposure": 5}}]},
        "مكرر")
rejects("أكثر من 64 كليبًا مرفوض",
        {"clips": [{"clip": f"c{i}", "start": i, "end": i + 1,
                    "state": {"enabled": True, "exposure": 5}}
                   for i in range(65)]}, "64")
rejects("start>=end مرفوض",
        {"clips": [{"clip": "a", "start": 1, "end": 1,
                    "state": {"enabled": True, "exposure": 5}}]},
        "فارغة")
rejects("start سالب مرفوض",
        {"clips": [{"clip": "a", "start": -1, "end": 1,
                    "state": {"enabled": True, "exposure": 5}}]},
        "خارج")
rejects("end غير منتهٍ مرفوض",
        {"clips": [{"clip": "a", "start": 0, "end": float("inf"),
                    "state": {"enabled": True, "exposure": 5}}]},
        "غير منتهية")
rejects("clips ليست قائمة مرفوضة", {"clips": {}}, "قائمة")
rejects("نافذة بلا end مرفوضة",
        {"clips": [{"clip": "a", "start": 0,
                    "state": {"enabled": True, "exposure": 5}}]},
        "غائبة")
rejects("حالة كليب فاسدة مرفوضة مسبوقة بمعرفه",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "state": {"enabled": True, "exposure": 500}}]},
        "a: ")
p = pd.photo_develop_plan({"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": False, "exposure": 90}},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"enabled": True}}]})
check("تجاور مسموح والكل محايد/مطفأ هوية applied=False",
      p["applied"] is False and p["identity"]
      and p["stages"] == [] and len(p["clips"]) == 2)

# مولد موسوم 3ث: رقع معلومة 256x64 عند 10fps + نغمة
src3 = os.path.join(TMP, "مصدر3.mp4")
_row = b"".join(bytes(c) * 64 for c in PATCHES)
_r = subprocess.run(
    ["ffmpeg", "-v", "error", "-y",
     "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "256x64",
     "-r", "10", "-i", "-",
     "-f", "lavfi", "-i", "sine=frequency=440:d=3",
     "-vf", "scale=in_range=pc:out_range=tv:"
            "out_color_matrix=bt709,format=yuv420p",
     "-c:v", "libx264", "-crf", "8", "-preset", "veryfast",
     "-color_primaries", "bt709", "-color_trc", "bt709",
     "-colorspace", "bt709", "-color_range", "tv",
     "-c:a", "aac", "-shortest", src3],
    input=_row * 64 * 30, capture_output=True)
assert _r.returncode == 0, _r.stderr.decode("utf-8", "replace")
sha3 = sha(src3)


def frame_patch(path, idx, frame):
    """متوسط رقعة idx في إطار بعينه (حدود النوافذ إطاريًا)."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='eq(n\\,{frame})',"
         f"crop=32:32:{idx * 64 + 16}:16,"
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,"
         "format=rgb24", "-frames:v", "1",
         "-f", "rawvideo", "-"], capture_output=True)
    d = p.stdout
    n = len(d) // 3
    assert n > 0, (path, frame)
    return tuple(sum(d[i::3]) / n for i in range(3))


def frame_md5s(path, stream="0:v", copy=False):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-map", stream]
    if copy:
        cmd += ["-c", "copy"]
    p = subprocess.run(cmd + ["-f", "framemd5", "-"],
                       capture_output=True, text=True)
    return [ln.rsplit(",", 1)[-1].strip()
            for ln in p.stdout.splitlines()
            if ln and not ln.startswith("#")]


def patches_at(path, frame):
    return [frame_patch(path, i, frame) for i in range(4)]


def want_patches(state_spec):
    st = pd.photo_develop_plan(state_spec)["photo_develop"]
    return [pd.transform_rgb(tuple(round(v) for v in base[i]), st)
            for i in range(4)]


# الكل محايد: بلا ملفات والملف لم يُلمس
dst = os.path.join(TMP, "نوافذ-محايد.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": False, "exposure": 90}},
    {"clip": "b", "start": 2, "end": 3,
     "state": {"enabled": True}}]})
check("كل الكليبات محايدة applied=False بلا ملفات ولا لمس",
      rep["applied"] is False and not os.path.exists(dst)
      and sha(src3) == sha3 and len(rep["clips"]) == 2)

# الرئيسي: حالة A في [0,1]، فجوة هوية، حالة B في [2,3]، crf0
# بلا فقد حتى تُقارن فجوة الهوية framemd5 حرفيًا بالمصدر
state_a = {"enabled": True, "temperature": 80, "tint": -40}
state_b = {"enabled": True, "exposure": -40, "contrast": 30,
           "saturation": -60}
dst = os.path.join(TMP, "نوافذ-رئيسي.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": state_a},
    {"clip": "b", "start": 2, "end": 3, "state": state_b}]},
    crf=0, preset="veryfast")
want_a, want_b = want_patches(state_a), want_patches(state_b)
got_a = patches_at(dst, 5)
check("حالة A داخل [0,1] بالمتوقع من الصيغة ±5 وتختلف عن الأصل",
      rep["applied"] and rep["audio"] == "copy"
      and all(close(got_a[i], want_a[i], 5) for i in range(4))
      and not close(got_a[0], base[0], 5), str(got_a))
check("حد إطار: 9 آخر A و10 أول فجوة هوية و19 آخرها و20 أول B",
      all(close(frame_patch(dst, i, 9), want_a[i], 5)
          for i in range(4))
      and all(close(frame_patch(dst, i, 10), base[i], 2)
          for i in range(4))
      and all(close(frame_patch(dst, i, 19), base[i], 2)
          for i in range(4))
      and all(close(frame_patch(dst, i, 20), want_b[i], 5)
          for i in range(4)))
_md5_src, _md5_dst = frame_md5s(src3), frame_md5s(dst)
check("فجوة [1,2] هوية حرفيًا framemd5 وعدد إطارات 30=30",
      len(_md5_src) == len(_md5_dst) == 30
      and _md5_src[10:20] == _md5_dst[10:20]
      and _md5_src[5] != _md5_dst[5]
      and _md5_src[25] != _md5_dst[25])
got_b = patches_at(dst, 25)
check("حالة B داخل [2,3] بالمتوقع من الصيغة ±5",
      all(close(got_b[i], want_b[i], 5) for i in range(4)),
      str(got_b))
check("summary/segments نوافذ فعلية ومقاطع فجوة غير مرندرة",
      [(w["clip"], w["start"], w["end"], w["applied"])
       for w in rep["summary"]["windows"]]
      == [("a", 0.0, 1.0, True), ("b", 2.0, 3.0, True)]
      and [(x["start"], x["end"], x["clip"], x["rendered"])
           for x in rep["segments"]]
      == [(0.0, 1.0, "a", True), (1.0, 2.0, None, False),
          (2.0, 3.0, "b", True)], str(rep["summary"]))
check("صوت copy حرفيًا framemd5 وmd5 قناة في مسار النوافذ",
      frame_md5s(src3, "0:a", copy=True)
      == frame_md5s(dst, "0:a", copy=True)
      and audio_md5(src3) == audio_md5(dst)
      and leftovers() == [])

# قديمة بسلوكها الحرفي: غراف حرفي وعلى البرنامج كاملًا بتحذير
dst = os.path.join(TMP, "قديمة.mp4")
rep = pd.apply_photo_develop(src3, dst, state_a,
                             crf=0, preset="veryfast")
check("صيغة قديمة غراف حرفي وحالة على البرنامج كاملًا بتحذير",
      rep["legacy"] is True
      and rep["core_filter"] == pd.core_filter(
          rep["photo_develop"])
      and rep["filter"] == pd.build_filter_chain(
          rep["photo_develop"], rep["input_color"])
      and any("على البرنامج كاملًا" in w and "clips[]" in w
              for w in rep["warnings"])
      and all(close(frame_patch(dst, i, 15), want_a[i], 5)
              for i in range(4)), str(rep["warnings"]))

# end متجاوز المدة يُقص بتحذير مسمّى لا رفض
dst = os.path.join(TMP, "نوافذ-قص.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "b", "start": 2, "end": 3.4, "state": state_b}]},
    crf=0, preset="veryfast")
check("end بعد المدة يُقص بتحذير مسمّى والنافذة تعمل",
      any(w.startswith("b: ") and "قُص" in w
          for w in rep["warnings"])
      and rep["summary"]["windows"][0]["end"] == 3.0
      and rep["summary"]["windows"][0]["declared_end"] == 3.4
      and all(close(frame_patch(dst, i, 25), want_b[i], 5)
              for i in range(4))
      and all(close(frame_patch(dst, i, 15), base[i], 2)
              for i in range(4)), str(rep["warnings"]))

# حد غير مصطف يُقرّب لإطار بتحذير انزياح >1ms
dst = os.path.join(TMP, "نوافذ-انزياح.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 1.04, "end": 2, "state": state_a}]},
    crf=0, preset="veryfast")
check("حد 1.04 عند 10fps يُقرّب إلى 1.0 بتحذير انزياح",
      any(w.startswith("a: ") and "انزياح" in w
          for w in rep["warnings"])
      and rep["summary"]["windows"][0]["start"] == 1.0
      and all(close(frame_patch(dst, i, 9), base[i], 2)
              for i in range(4))
      and all(close(frame_patch(dst, i, 10), want_a[i], 5)
              for i in range(4)), str(rep["warnings"]))

# start بعد المدة ومتداخل عند التطبيق: رفض وصفر ناتج
for _name, _spec in [
        ("start بعد المدة", {"clips": [
            {"clip": "z", "start": 3.5, "end": 4,
             "state": state_a}]}),
        ("متداخل", {"clips": [
            {"clip": "a", "start": 0, "end": 2, "state": state_a},
            {"clip": "b", "start": 1, "end": 3,
             "state": state_b}]})]:
    dst = os.path.join(TMP, f"نوافذ-رفض-{_name}.mp4")
    try:
        pd.apply_photo_develop(src3, dst, _spec)
        ok, msg = False, ""
    except pd.Reject as e:
        ok, msg = True, str(e)
    check(f"{_name} عند التطبيق رفض مسمّى وصفر ناتج",
          ok and not os.path.exists(dst) and sha(src3) == sha3,
          msg)

# crossfade حدود النوافذ opt-in: غائب/صفر = قطع صلب حرفيًا،
# و400ms يمزج عبر الهوية داخل النافذة بلا تغيير مدة/وسط/فجوة
for _bad in (-1, 501, "x", True, float("inf"), float("nan")):
    rejects(f"crossfade_ms مرفوضة {_bad!r}",
            {"clips": [], "crossfade_ms": _bad}, "crossfade_ms")
check("crossfade خطة: 50 مقبولة وغائبة صفر وsummary يحملها",
      pd.photo_develop_plan({"clips": [], "crossfade_ms": 50})
      ["crossfade_ms"] == 50
      and pd.photo_develop_plan({"clips": []})["crossfade_ms"] == 0
      and pd.photo_develop_plan({"clips": [], "crossfade_ms": 50})
      ["summary"]["crossfade_ms"] == 50)
rejects("crossfade_ms مع صيغة قديمة مرفوضة (clips فقط)",
        {"enabled": True, "exposure": 20, "crossfade_ms": 50},
        "crossfade_ms")
dst = os.path.join(TMP, "xf-رفض.mp4")
try:
    pd.apply_photo_develop(src3, dst, {"clips": [
        {"clip": "a", "start": 1, "end": 2, "state": state_b}],
        "crossfade_ms": 501})
    _ok, _msg = False, ""
except pd.Reject as e:
    _ok, _msg = True, str(e)
check("crossfade فاسدة عند التطبيق رفض مسمّى وصفر ناتج",
      _ok and "crossfade_ms" in _msg
      and not os.path.exists(dst) and sha(src3) == sha3, _msg)
dst = os.path.join(TMP, "xf-محايد.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": False, "exposure": 90}}],
    "crossfade_ms": 400})
check("crossfade مع كل محايد: applied=False بلا ملفات ولا لمس",
      rep["applied"] is False and not os.path.exists(dst)
      and sha(src3) == sha3)


def _ratio(got, want):
    """نسبة بُعد البكسل عن الهوية إلى بُعد الحالة الكاملة عنها."""
    return (sum(abs(got[i][c] - base[i][c])
                for i in range(4) for c in range(3))
            / sum(abs(want[i][c] - base[i][c])
                  for i in range(4) for c in range(3)))


_xf_spec = {"clips": [{"clip": "a", "start": 1, "end": 2,
                       "state": state_b}]}
_xf_outs = {}
for _name, _spec in (("hard", _xf_spec),
                     ("zero", {**_xf_spec, "crossfade_ms": 0}),
                     ("xf", {**_xf_spec, "crossfade_ms": 400})):
    _out = os.path.join(TMP, f"xf-{_name}.mp4")
    _rep = pd.apply_photo_develop(src3, _out, _spec,
                                  crf=0, preset="veryfast")
    _xf_outs[_name] = (_out, _rep)
    _r = {f: _ratio(patches_at(_out, f), want_b)
          for f in (9, 10, 11, 12, 13, 15, 16, 19, 20)}
    if _name == "hard":
        check("crossfade غائب: قطع صلب كامل عند الحافة حرفيًا",
              _r[9] <= 0.02 and _r[10] >= 0.95 and _r[19] >= 0.95
              and _r[20] <= 0.02
              and "overlay" not in _rep["filter"]
              and _rep["summary"]["crossfade_ms"] == 0, str(_r))
    elif _name == "zero":
        check("crossfade صفر: غراف وframemd5 حرفيًا كالغائب",
              _rep["filter"] == _xf_outs["hard"][1]["filter"]
              and frame_md5s(_out)
              == frame_md5s(_xf_outs["hard"][0])
              and _rep["summary"]["crossfade_ms"] == 0)
    else:
        _md5 = frame_md5s(_out)
        _dur = float(json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_format", "-of",
             "json", _out], capture_output=True,
            text=True).stdout)["format"]["duration"])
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
              frame_md5s(src3, "0:a", copy=True)
              == frame_md5s(_out, "0:a", copy=True)
              and audio_md5(src3) == audio_md5(_out)
              and leftovers() == [])
# متجاوران: يمران بالهوية عند الحد المشترك لا مزج A↔B مباشر
dst = os.path.join(TMP, "xf-متجاوران.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": state_a},
    {"clip": "b", "start": 1, "end": 2, "state": state_b}],
    "crossfade_ms": 400}, crf=0, preset="veryfast")
check("crossfade متجاوران: وسطا A/B كاملان والحد عبر الهوية",
      _ratio(patches_at(dst, 5), want_a) >= 0.9
      and _ratio(patches_at(dst, 9), want_a) <= 0.1
      and _ratio(patches_at(dst, 10), want_b) <= 0.1
      and _ratio(patches_at(dst, 15), want_b) >= 0.95
      and all(close(frame_patch(dst, i, 25), base[i], 2)
              for i in range(4)))
# قصير: إطاران منحدرهما مقصوص لنصف الطول (نصف مزج)،
# وإطار واحد يبقى قطعًا صلبًا معلنًا
dst = os.path.join(TMP, "xf-قصير.mp4")
pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 1, "end": 1.2, "state": state_b}],
    "crossfade_ms": 500}, crf=0, preset="veryfast")
check("crossfade نافذة إطارين: نصف مزج في الإطارين وفجوة هوية",
      abs(_ratio(patches_at(dst, 10), want_b) - 0.5) <= 0.08
      and abs(_ratio(patches_at(dst, 11), want_b) - 0.5) <= 0.08
      and _ratio(patches_at(dst, 12), want_b) <= 0.02)
dst = os.path.join(TMP, "xf-إطار.mp4")
pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 1, "end": 1.1, "state": state_b}],
    "crossfade_ms": 500}, crf=0, preset="veryfast")
check("crossfade نافذة إطار واحد: قطع صلب كامل معلن",
      _ratio(patches_at(dst, 10), want_b) >= 0.95
      and _ratio(patches_at(dst, 11), want_b) <= 0.02)
# في المكان ذريًا مع crossfade
_inplace = os.path.join(TMP, "xf-في-المكان.mp4")
with open(src3, "rb") as _fh:
    _data = _fh.read()
with open(_inplace, "wb") as _fh:
    _fh.write(_data)
rep = pd.apply_photo_develop_file(
    _inplace, {**_xf_spec, "crossfade_ms": 400},
    crf=0, preset="veryfast")
check("crossfade في المكان ذريًا: حافة≈هوية وصوت copy بلا tmp",
      rep["applied"] and rep["output"] == _inplace
      and _ratio(patches_at(_inplace, 10), want_b) <= 0.1
      and _ratio(patches_at(_inplace, 15), want_b) >= 0.95
      and audio_md5(_inplace) == audio_md5(src3)
      and leftovers() == [])

# crossfade_adjacent opt-in: غائب/False حرفيًا بلا مفتاح جديد،
# وTrue مزج smoothstep مباشر بين حالتي المتجاورين حول الحد
# المشترك بلا مرور بالهوية (مرآة Fairlight/Transform)
_adj_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": state_a},
    {"clip": "b", "start": 1, "end": 2, "state": state_b}],
    "crossfade_ms": 400}
_p_abs = pd.photo_develop_plan(_adj_spec)
_p_false = pd.photo_develop_plan(
    {**_adj_spec, "crossfade_adjacent": False})
check("adjacent غائب/False: خطة حرفيًا بلا مفتاح جديد",
      _p_abs == _p_false
      and "crossfade_adjacent" not in _p_false
      and "adjacent_pairs" not in _p_false
      and "crossfade_adjacent" not in _p_false["summary"]
      and "adjacent_pairs" not in _p_false["summary"])
_p_true = pd.photo_develop_plan(
    {**_adj_spec, "crossfade_adjacent": True})
check("adjacent True: خطة وsummary يحملان المفتاح والزوج",
      _p_true["crossfade_adjacent"] is True
      and _p_true["adjacent_pairs"] == [["a", "b"]]
      and _p_true["summary"]["crossfade_adjacent"] is True
      and _p_true["summary"]["adjacent_pairs"] == [["a", "b"]])
for _bad in ("yes", 1, 0, None):
    rejects(f"crossfade_adjacent غير bool مرفوضة {_bad!r}",
            {**_adj_spec, "crossfade_adjacent": _bad},
            "crossfade_adjacent ليست bool")
rejects("adjacent True بلا crossfade_ms مرفوضة",
        {"clips": _adj_spec["clips"],
         "crossfade_adjacent": True},
        "crossfade_adjacent=True بلا crossfade_ms>0")
rejects("adjacent True مع crossfade_ms=0 مرفوضة",
        {**_adj_spec, "crossfade_ms": 0,
         "crossfade_adjacent": True},
        "crossfade_adjacent=True بلا crossfade_ms>0")
rejects("adjacent True بلا زوج متجاور (فجوة) مرفوضة",
        {"clips": [
            {"clip": "a", "start": 0, "end": 1, "state": state_a},
            {"clip": "b", "start": 2, "end": 3, "state": state_b}],
         "crossfade_ms": 400, "crossfade_adjacent": True},
        "بلا زوج نوافذ متجاورة")
rejects("adjacent True مع clips فارغة مرفوضة",
        {"clips": [], "crossfade_ms": 400,
         "crossfade_adjacent": True},
        "بلا زوج نوافذ متجاورة")
rejects("adjacent True بلا clips (صيغة قديمة) مرفوضة",
        {"enabled": True, "exposure": 20,
         "crossfade_adjacent": True},
        "crossfade_adjacent بلا clips")
rejects("adjacent False بلا clips مرفوضة (بجانب clips فقط)",
        {"crossfade_adjacent": False},
        "crossfade_adjacent بلا clips")
dst = os.path.join(TMP, "adj-محايد.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": False, "exposure": 90}},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"enabled": True}}],
    "crossfade_ms": 400, "crossfade_adjacent": True})
check("adjacent مع كل محايد: applied=False بلا ملفات ولا لمس",
      rep["applied"] is False and not os.path.exists(dst)
      and sha(src3) == sha3
      and rep["crossfade_adjacent"] is True
      and rep["adjacent_pairs"] == [["a", "b"]])
for _name, _spec in [
        ("بلا زوج", {"clips": [
            {"clip": "a", "start": 0, "end": 1, "state": state_a},
            {"clip": "b", "start": 2, "end": 3,
             "state": state_b}],
         "crossfade_ms": 400, "crossfade_adjacent": True}),
        ("غير bool", {**_adj_spec, "crossfade_adjacent": "yes"})]:
    dst = os.path.join(TMP, f"adj-رفض-{_name}.mp4")
    try:
        pd.apply_photo_develop(src3, dst, _spec)
        _ok, _msg = False, ""
    except pd.Reject as e:
        _ok, _msg = True, str(e)
    check(f"adjacent {_name} عند التطبيق رفض مسمّى وصفر ناتج",
          _ok and "crossfade_adjacent" in _msg
          and not os.path.exists(dst) and sha(src3) == sha3, _msg)


def _smooth(u):
    return u * u * (3 - 2 * u)


def _blend_w(got, x, y):
    """وزن y في got على خط x→y (إسقاط على كل الرقع/القنوات)."""
    num = sum((got[i][c] - x[i][c]) * (y[i][c] - x[i][c])
              for i in range(4) for c in range(3))
    den = sum((y[i][c] - x[i][c]) ** 2
              for i in range(4) for c in range(3))
    return num / den


def _blend_resid(got, x, y, w):
    """بقايا got عن (1-w)x+wy نسبة لبُعد x عن y."""
    return (sum(abs(got[i][c]
                    - ((1 - w) * x[i][c] + w * y[i][c]))
                for i in range(4) for c in range(3))
            / sum(abs(y[i][c] - x[i][c])
                  for i in range(4) for c in range(3)))


# برهان بكسل قبل/بعد على المولد الموسوم: A[0,1] B[1,2] فجوة،
# منحدر 4 إطارات لكل طرف عند 10fps/400ms
_adj_outs = {}
for _name, _spec in (("before", _adj_spec),
                     ("false", {**_adj_spec,
                                "crossfade_adjacent": False}),
                     ("adj", {**_adj_spec,
                              "crossfade_adjacent": True})):
    _out = os.path.join(TMP, f"adj-{_name}.mp4")
    _rep = pd.apply_photo_develop(src3, _out, _spec,
                                  crf=0, preset="veryfast")
    _adj_outs[_name] = (_out, _rep)
check("adjacent False: غراف وframemd5 وتقرير حرفيًا كالغائب",
      _adj_outs["false"][1]["filter"]
      == _adj_outs["before"][1]["filter"]
      and frame_md5s(_adj_outs["false"][0])
      == frame_md5s(_adj_outs["before"][0])
      and _adj_outs["false"][1]["note"]
      == _adj_outs["before"][1]["note"]
      and "crossfade_adjacent" not in _adj_outs["false"][1]
      and "crossfade_adjacent"
      not in _adj_outs["false"][1]["summary"]
      and all("adjacent_direct" not in s
              for s in _adj_outs["false"][1]["segments"]))
_before = _adj_outs["before"][0]
check("قبل adjacent: الحد عبر الهوية (9≈هوية من A و10≈هوية من B)",
      _ratio(patches_at(_before, 9), want_a) <= 0.1
      and _ratio(patches_at(_before, 10), want_b) <= 0.1
      and _ratio(patches_at(_before, 5), want_a) >= 0.9
      and _ratio(patches_at(_before, 15), want_b) >= 0.95)
_adj, _adj_rep = _adj_outs["adj"]
_w = {f: _blend_w(patches_at(_adj, f), want_a, want_b)
      for f in (6, 7, 8, 9, 10, 11, 12, 13)}
check("adjacent عند الحد: وزن B ‏9≈0.407 و10≈0.593 ووسطهما نصف "
      "بلا هبوط هوية",
      abs(_w[9] - _smooth(3.5 / 8)) <= 0.06
      and abs(_w[10] - _smooth(4.5 / 8)) <= 0.06
      and abs((_w[9] + _w[10]) / 2 - 0.5) <= 0.05
      and _blend_resid(patches_at(_adj, 9), want_a, want_b,
                       _w[9]) <= 0.08
      and _blend_resid(patches_at(_adj, 10), want_a, want_b,
                       _w[10]) <= 0.08
      and _ratio(patches_at(_adj, 9), want_a) >= 0.4
      and _ratio(patches_at(_adj, 10), want_b) >= 0.4,
      str(_w))
_md5_adj = frame_md5s(_adj)
_dur = float(json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_format", "-of", "json",
     _adj], capture_output=True,
    text=True).stdout)["format"]["duration"])
check("adjacent منحدر واحد ووسطا النافذتين كاملان وطرفان "
      "خارجيان منحدر هوية وفجوة هوية ومدة/إطارات ثابتة",
      abs(_w[6] - _smooth(0.5 / 8)) <= 0.06
      and abs(_w[7] - _smooth(1.5 / 8)) <= 0.06
      and abs(_w[8] - _smooth(2.5 / 8)) <= 0.06
      and abs(_w[11] - _smooth(5.5 / 8)) <= 0.06
      and abs(_w[12] - _smooth(6.5 / 8)) <= 0.06
      and abs(_w[13] - _smooth(7.5 / 8)) <= 0.06
      and _ratio(patches_at(_adj, 5), want_a) >= 0.95
      and _ratio(patches_at(_adj, 14), want_b) >= 0.95
      and _ratio(patches_at(_adj, 15), want_b) >= 0.95
      and abs(_ratio(patches_at(_adj, 0), want_a) - 0.043) <= 0.03
      and abs(_ratio(patches_at(_adj, 19), want_b) - 0.043) <= 0.03
      and all(close(frame_patch(_adj, i, 25), base[i], 2)
              for i in range(4))
      and len(_md5_adj) == 30
      and _md5_adj[20:] == _md5_src[20:]
      and abs(_dur - 3.0) <= 0.1, str(_w))
check("adjacent تقرير: مفاتيح وزوج وadjacent_direct ونوتة "
      "وصوت copy حرفيًا ولا tmp",
      _adj_rep["crossfade_adjacent"] is True
      and _adj_rep["adjacent_pairs"] == [["a", "b"]]
      and _adj_rep["summary"]["crossfade_adjacent"] is True
      and _adj_rep["summary"]["adjacent_pairs"] == [["a", "b"]]
      and [s["adjacent_direct"] for s in _adj_rep["segments"]]
      == [True, True, False]
      and "مباشر" in _adj_rep["note"]
      and "بلا مرور بالهوية" in _adj_rep["note"]
      and frame_md5s(src3, "0:a", copy=True)
      == frame_md5s(_adj, "0:a", copy=True)
      and audio_md5(src3) == audio_md5(_adj)
      and leftovers() == [])
# كليب هوية داخل زوج/سلسلة يشارك بفرع identity: هوية→B→هوية
dst = os.path.join(TMP, "adj-هوية-سلسلة.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": False, "exposure": 90}},
    {"clip": "b", "start": 1, "end": 2, "state": state_b},
    {"clip": "c", "start": 2, "end": 3, "state": None}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent هوية→B→هوية: حدان بوزن B ‏0.407/0.593 ووسط "
      "كامل وطرفا هوية",
      abs(_ratio(patches_at(dst, 9), want_b)
          - _smooth(3.5 / 8)) <= 0.07
      and abs(_ratio(patches_at(dst, 10), want_b)
              - _smooth(4.5 / 8)) <= 0.07
      and abs(_ratio(patches_at(dst, 19), want_b)
              - _smooth(4.5 / 8)) <= 0.07
      and abs(_ratio(patches_at(dst, 20), want_b)
              - _smooth(3.5 / 8)) <= 0.07
      and _ratio(patches_at(dst, 14), want_b) >= 0.95
      and _ratio(patches_at(dst, 0), want_b) <= 0.02
      and _ratio(patches_at(dst, 29), want_b) <= 0.02
      and [s["rendered"] for s in rep["segments"]]
      == [False, True, False]
      and [s["adjacent_direct"] for s in rep["segments"]]
      == [True, True, True]
      and rep["adjacent_pairs"] == [["a", "b"], ["b", "c"]])
# سلسلة ثلاث حالات مفعّلة: كل حد على حدة بتركيب متتابع
state_c = {"enabled": True, "exposure": 30, "saturation": 80,
           "temperature": -60}
want_c = want_patches(state_c)
dst = os.path.join(TMP, "adj-سلسلة.mp4")
rep = pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": state_a},
    {"clip": "b", "start": 1, "end": 2, "state": state_b},
    {"clip": "c", "start": 2, "end": 3, "state": state_c}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent سلسلة A→B→C: حدان مباشران وثلاثة أوساط كاملة "
      "وطرفان خارجيان منحدر هوية",
      abs(_blend_w(patches_at(dst, 9), want_a, want_b)
          - _smooth(3.5 / 8)) <= 0.06
      and abs(_blend_w(patches_at(dst, 10), want_a, want_b)
              - _smooth(4.5 / 8)) <= 0.06
      and abs(_blend_w(patches_at(dst, 19), want_b, want_c)
              - _smooth(3.5 / 8)) <= 0.06
      and abs(_blend_w(patches_at(dst, 20), want_b, want_c)
              - _smooth(4.5 / 8)) <= 0.06
      and _ratio(patches_at(dst, 5), want_a) >= 0.95
      and _ratio(patches_at(dst, 14), want_b) >= 0.95
      and _ratio(patches_at(dst, 24), want_c) >= 0.95
      and abs(_ratio(patches_at(dst, 0), want_a) - 0.043) <= 0.03
      and abs(_ratio(patches_at(dst, 29), want_c) - 0.043) <= 0.03
      and len(frame_md5s(dst)) == 30
      and rep["adjacent_pairs"] == [["a", "b"], ["b", "c"]]
      and audio_md5(dst) == audio_md5(src3))
# منحدرات غير متساوية: A أربعة إطارات (منحدر 2) وB عشرة (4)
dst = os.path.join(TMP, "adj-غير-متساوٍ.mp4")
pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 0.4, "state": state_a},
    {"clip": "b", "start": 0.4, "end": 1.4, "state": state_b}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent منحدرا 2+4: وزن B عند الحد بمنحدرَي الطرفين "
      "وطرف خارجي قصير منحدر هوية",
      abs(_blend_w(patches_at(dst, 2), want_a, want_b)
          - _smooth(0.5 / 6)) <= 0.06
      and abs(_blend_w(patches_at(dst, 3), want_a, want_b)
              - _smooth(1.5 / 6)) <= 0.06
      and abs(_blend_w(patches_at(dst, 4), want_a, want_b)
              - _smooth(2.5 / 6)) <= 0.06
      and abs(_blend_w(patches_at(dst, 7), want_a, want_b)
              - _smooth(5.5 / 6)) <= 0.06
      and _ratio(patches_at(dst, 8), want_b) >= 0.95
      and abs(_ratio(patches_at(dst, 0), want_a)
              - _smooth(0.25)) <= 0.07
      and abs(_ratio(patches_at(dst, 1), want_a)
              - _smooth(0.75)) <= 0.08
      and abs(_ratio(patches_at(dst, 13), want_b) - 0.043) <= 0.03
      and all(close(frame_patch(dst, i, 20), base[i], 2)
              for i in range(4)))
# إطار واحد بجانب طويل: المنحدر كله في الطويل وB كاملة ثم قطع
dst = os.path.join(TMP, "adj-إطار-طويل.mp4")
pd.apply_photo_develop(src3, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": state_a},
    {"clip": "b", "start": 1, "end": 1.1, "state": state_b}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent طويل+إطار واحد: وزن B ‏9≈0.957 و10 كاملة "
      "و11 فجوة هوية",
      abs(_blend_w(patches_at(dst, 9), want_a, want_b)
          - _smooth(3.5 / 4)) <= 0.06
      and _ratio(patches_at(dst, 10), want_b) >= 0.95
      and _ratio(patches_at(dst, 5), want_a) >= 0.95
      and all(close(frame_patch(dst, i, 11), base[i], 2)
              for i in range(4)))
# زوج إطار+إطار: لا إطارات منحدر — رفض مسمّى صفر ناتج
dst = os.path.join(TMP, "adj-إطار-إطار.mp4")
try:
    pd.apply_photo_develop(src3, dst, {"clips": [
        {"clip": "a", "start": 1, "end": 1.1, "state": state_a},
        {"clip": "b", "start": 1.1, "end": 1.2,
         "state": state_b}],
        "crossfade_ms": 400, "crossfade_adjacent": True},
        crf=0, preset="veryfast")
    _ok, _msg = False, ""
except pd.Reject as e:
    _ok, _msg = True, str(e)
check("adjacent زوج إطار+إطار رفض مسمّى وصفر ناتج بلا لمس",
      _ok and "إطار واحد" in _msg and not os.path.exists(dst)
      and sha(src3) == sha3 and leftovers() == [], _msg)
# في المكان ذريًا مع adjacent
_inplace = os.path.join(TMP, "adj-في-المكان.mp4")
with open(src3, "rb") as _fh:
    _data = _fh.read()
with open(_inplace, "wb") as _fh:
    _fh.write(_data)
rep = pd.apply_photo_develop_file(
    _inplace, {**_adj_spec, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
check("adjacent في المكان ذريًا: حد مباشر وصوت copy بلا tmp",
      rep["applied"] and rep["output"] == _inplace
      and abs(_blend_w(patches_at(_inplace, 10), want_a, want_b)
              - _smooth(4.5 / 8)) <= 0.06
      and audio_md5(_inplace) == audio_md5(src3)
      and leftovers() == [])

# ------------------------------------------------ CLI
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "photo-develop-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"exposure":20}'],
                   capture_output=True, text=True)
check("CLI خطة: خروج 0 وapplied=true",
      r.returncode == 0 and json.loads(r.stdout)["applied"] is True)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "photo-develop-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"exposure":10,"exposure":20}'],
                   capture_output=True, text=True)
check("CLI مفتاح مكرر: خروج 2 وسبب مسمّى",
      r.returncode == 2 and "مكرر" in r.stdout)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "photo-develop-تصدير.py"),
                    "خطة"], capture_output=True, text=True)
check("CLI بلا spec: هوية applied=false خروج 0",
      r.returncode == 0 and json.loads(r.stdout)["applied"] is False)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "photo-develop-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"clips":[{"clip":"a","start":0,"end":1,'
                    '"state":{"enabled":true,"exposure":20}},'
                    '{"clip":"b","start":1,"end":2,'
                    '"state":{"enabled":true,"exposure":-20}}],'
                    '"crossfade_ms":400,'
                    '"crossfade_adjacent":true}'],
                   capture_output=True, text=True)
check("CLI خطة adjacent: خروج 0 ومفتاح وزوج في الخطة",
      r.returncode == 0
      and json.loads(r.stdout)["crossfade_adjacent"] is True
      and json.loads(r.stdout)["adjacent_pairs"] == [["a", "b"]])
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "photo-develop-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"clips":[],"crossfade_ms":400,'
                    '"crossfade_adjacent":"yes"}'],
                   capture_output=True, text=True)
check("CLI adjacent غير bool: خروج 2 وسبب مسمّى",
      r.returncode == 2 and "crossfade_adjacent" in r.stdout)

print(f"\nالنتيجة: {passed} ناجح، {failed} فاشل، "
      f"المجموع {passed + failed}")
sys.exit(1 if failed else 0)
