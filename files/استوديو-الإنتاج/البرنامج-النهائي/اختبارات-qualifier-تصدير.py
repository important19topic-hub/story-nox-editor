#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Qualifier HSL للتصدير: صيغة حالة/JSON واجهة برنامج.py،
تحقق صارم برفض مسمّى وصفر ناتج، هوية opt-in بلا ملفات، برهان
بكسلي على رقع لون معلومة داخل/حافة/خارج الاختيار + شبكة ألوان
كاملة عبر geq الدقيق مقابل الصيغة النقية، مسار Hald سريع ببوابة
تحقق مقاسة (تسامح 6/255 على عينة حتمية) وfallback geq معلن عند
الحواف الحادة، إحلال ذري وصوت منسوخ، وصيغة clips[] لكل كليب في
نافذته فقط (كليبان مختلفان بمحركين مختلفين وفجوة هوية) بنفس
العقد والقديمة حرفيًا، وcrossfade_ms opt-in عند حدود النوافذ
(غائب/صفر = قطع صلب حرفيًا، ومزج smoothstep عبر الهوية داخل
النافذة لمحركي Hald وgeq بلا تغيير مدة/إطارات).
التشغيل: python3 اختبارات-qualifier-تصدير.py"""
import hashlib
import importlib.util
import json
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "qualifier_export", os.path.join(HERE, "qualifier-تصدير.py"))
q = importlib.util.module_from_spec(_spec)
sys.modules["qualifier_export"] = q
_spec.loader.exec_module(q)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def rejects(name, spec, needle=""):
    try:
        q.qualifier_plan(spec)
    except q.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


TMP = tempfile.mkdtemp(prefix="qualifier-اختبار-")
# رقع: داخل الاختيار (أحمر) | حافة ناعمة (برتقالي) | خارج (أزرق)
PATCHES = [(200, 40, 30), (220, 130, 30), (30, 60, 200)]


def make_src(path, mode="709"):
    """مصدر ثلاث رقع لون معلومة 192x64 ← yuv420p bt709/tv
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
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "192x64",
           "-r", "10", "-i", "-",
           "-f", "lavfi", "-i", "sine=frequency=440:d=0.5",
           "-vf", vf, "-c:v", "libx264", "-crf", "8",
           "-preset", "veryfast"] + tags + \
          ["-c:a", "aac", "-shortest", path]
    r = subprocess.run(cmd, input=frame * 5, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def mean_patch(path, idx):
    """متوسط RGB لمركز رقعة (بعيدًا عن حدود الكروما)."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-frames:v", "1", "-vf",
         f"crop=32:32:{idx * 64 + 16}:16,"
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
    return [f for f in os.listdir(TMP) if f.startswith(".qualifier")]


# ------------------------------------------------ خطة/تحقق بلا رندر
p = q.qualifier_plan(None)
check("None هوية applied=False بلا فلتر ومحرك identity",
      p["applied"] is False and p["identity"] and p["filter"] == ""
      and p["engine"] == "identity" and p["tolerance"] is None)
p = q.qualifier_plan({"enabled": False, "hueShift": 120})
check("enabled=false مع تصحيح: هوية opt-in",
      p["applied"] is False and p["identity"])
p = q.qualifier_plan({"hueShift": 120})
check("غياب enabled: هوية (opt-in صريح مطلوب)",
      p["applied"] is False and p["identity"])
p = q.qualifier_plan({"enabled": True})
check("مفعّل بتصحيح صفري بلا highlight: هوية",
      p["applied"] is False and p["identity"])
p = q.qualifier_plan({"enabled": True, "highlight": True})
check("highlight وحده فعّال مع تحذير تشخيصي",
      p["applied"] and any("highlight" in w for w in p["warnings"]))
spec = {"enabled": True, "hueCenter": 0, "hueWidth": 60,
        "hueSoft": 25, "satLo": 10, "hueShift": 120}
p = q.qualifier_plan(spec)
check("حالة جزئية: الغائب افتراضي الواجهة والفلتر geq احتياطي",
      p["applied"] and p["qualifier"]["satHi"] == 100
      and p["qualifier"]["lumLo"] == 0
      and p["filter"].startswith("geq="))
check("الخطة تعلن محرك Hald ببوابة وتسامح 6 ومستويين 8/10",
      p["engine"] == "haldclut-verified-or-geq-fallback"
      and p["tolerance"] == 6 and p["hald_levels"] == [8, 10]
      and any("Hald" in w and "6/255" in w
              for w in p["warnings"]))
p = q.qualifier_plan({"enabled": True, "hueCenter": 360,
                      "hueShift": 10})
check("hueCenter=360 يطبّع إلى 0 كالواجهة",
      p["qualifier"]["hueCenter"] == 0)
payload = {"tool": "Story Nox Qualifier HSL", "version": 1,
           "qualifier": spec, "stats": None, "note": "معاينة"}
p = q.qualifier_plan(payload)
check("payload الواجهة المصدّر مقبول spec_format=payload",
      p["applied"] and p["spec_format"] == "payload")
p = q.qualifier_plan(json.dumps(payload))
check("payload كنص JSON مقبول spec_format=json",
      p["applied"] and p["spec_format"] == "json")
p = q.qualifier_plan('{"enabled":true,"invert":true,"hueShift":40}')
check("invert فعّال مع تحذير مسمّى",
      p["applied"] and any("invert" in w for w in p["warnings"]))

rejects("قاموس فارغ مرفوض", {}, "غير فارغ")
rejects("مفتاح مجهول مرفوض", {"enabled": True, "foo": 1}, "مجهول")
rejects("enabled غير منطقي مرفوض", {"enabled": 1}, "منطقية")
rejects("hueCenter خارج النطاق مرفوض",
        {"enabled": True, "hueCenter": 361}, "خارج")
rejects("hueWidth سالب مرفوض", {"enabled": True, "hueWidth": -1},
        "خارج")
rejects("hueSoft فوق 180 مرفوض", {"enabled": True, "hueSoft": 181},
        "خارج")
rejects("عدد غير صحيح مرفوض", {"enabled": True, "hueShift": 10.5},
        "صحيحًا")
rejects("satLo أكبر من satHi مرفوض بلا تبديل صامت",
        {"enabled": True, "satLo": 80, "satHi": 20}, "أكبر")
rejects("lumLo أكبر من lumHi مرفوض",
        {"enabled": True, "lumLo": 90, "lumHi": 10}, "أكبر")
rejects("satGain فوق 100 مرفوض", {"enabled": True, "satGain": 101},
        "خارج")
rejects("lumGain تحت -50 مرفوض", {"enabled": True, "lumGain": -51},
        "خارج")
rejects("قيمة نصية مرفوضة", {"enabled": True, "hueShift": "40"},
        "عددًا")
rejects("NaN في JSON مرفوض", '{"enabled":true,"hueShift":NaN}',
        "غير منتهٍ")
rejects("مفتاح مكرر في JSON مرفوض",
        '{"enabled":true,"hueShift":10,"hueShift":20}', "مكرر")
rejects("JSON ليس كائنًا مرفوض", "[1,2]", "ليس كائن")
rejects("payload بلا qualifier مرفوض",
        {"tool": "Story Nox Qualifier HSL", "version": 1},
        "بلا qualifier")
rejects("tool غريب في payload مرفوض",
        {"tool": "Other", "qualifier": spec}, "tool")
rejects("version غير مدعومة مرفوضة",
        {"version": 2, "qualifier": spec}, "version")
rejects("stats فاسدة في payload مرفوضة",
        {"qualifier": spec, "stats": 5}, "stats")
rejects("مفتاح مجهول بجانب الحالة مرفوض",
        {"enabled": True, "qualifier": spec}, "مجهول")

# ------------------------------------------------ رياضيات نقية
st = q.qualifier_plan(spec)["qualifier"]
out, w = q.transform_rgb(PATCHES[0], st)
check("داخل الاختيار: أحمر w=1 وإزاحة +120 تصير أخضر",
      w == 1.0 and out == (30, 200, 40), f"{out} w={w}")
out, w = q.transform_rgb(PATCHES[2], st)
check("خارج الاختيار: أزرق w=0 بلا تغيير",
      w == 0.0 and out == PATCHES[2], f"{out} w={w}")
out, w = q.transform_rgb(PATCHES[1], st)
check("حافة ناعمة: برتقالي وزن جزئي 0<w<1",
      0.9 < w < 0.97, f"{out} w={w}")
check("rgb_to_hsl رمادي: h=0 s=0",
      q.rgb_to_hsl(128, 128, 128)[:2] == (0.0, 0.0))
st_inv = q.qualifier_plan(
    {"enabled": True, "hueCenter": 0, "hueWidth": 60,
     "invert": True, "hueShift": 120})["qualifier"]
check("invert: الأحمر الداخلي يصير w=0 والأزرق w=1",
      q.transform_rgb(PATCHES[0], st_inv)[1] == 0.0
      and q.transform_rgb(PATCHES[2], st_inv)[1] == 1.0)

# شبكة ألوان كاملة عبر geq الخام مقابل الصيغة النقية (بلا YUV)
random.seed(7)
px = [(random.randrange(256), random.randrange(256),
       random.randrange(256)) for _ in range(64 * 64)]
raw = bytes(v for t in px for v in t)
for name, sp in (
        ("إزاحة حمراء", spec),
        ("highlight+invert+كسب",
         {"enabled": True, "highlight": True, "invert": True,
          "hueCenter": 200, "hueWidth": 90, "hueSoft": 40,
          "satLo": 20, "satHi": 80, "lumLo": 10, "lumHi": 90,
          "hueShift": -70, "satGain": 60, "lumGain": -30})):
    plan = q.qualifier_plan(sp)
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt",
         "rgb24", "-s", "64x64", "-i", "-", "-vf",
         "format=rgb24," + plan["filter"],
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        input=raw, capture_output=True)
    got = [tuple(r.stdout[i:i + 3])
           for i in range(0, len(r.stdout), 3)]
    errs = [max(abs(got[i][c]
                    - q.transform_rgb(px[i], plan["qualifier"])[0][c])
                for c in range(3)) for i in range(len(px))]
    check(f"geq مطابق للصيغة حرفيًا ({name}): 4096 لونًا",
          r.returncode == 0 and max(errs) == 0,
          f"maxerr={max(errs) if errs else 'لا ناتج'}")

# ------------------------------------------------ Hald: عقد/بوابة
import math as _math
st_h = q.qualifier_plan(spec)["qualifier"]
lut8 = q.hald_clut(st_h, 8)
check("Hald L8: ‏512x512 rgb24 = 786432 بايت",
      len(lut8) == 786432)
check("Hald L10: ‏1000x1000 rgb24 = 3000000 بايت",
      len(q.hald_clut(st_h, 10)) == 3000000)
# عقد L8 مقابل transform_rgb عند إحداثي معوّض min(255,i*256/63)
_n = 64
_vals = [min(255.0, i * 256.0 / (_n - 1)) for i in range(_n)]
_bad = 0
for _idx in list(range(0, _n ** 3, 997)) + [_n ** 3 - 1]:
    _r = _vals[_idx % _n]
    _g = _vals[(_idx // _n) % _n]
    _b = _vals[_idx // (_n * _n)]
    _exp = q.transform_rgb((_r, _g, _b), st_h)[0]
    _exp = tuple(min(255, max(0, _math.floor(v + 0.5)))
                 for v in _exp)
    _bad += tuple(lut8[3 * _idx:3 * _idx + 3]) != _exp
check("عقد Hald = transform_rgb عند الإحداثي المعوّض /256",
      _bad == 0, f"عقد مختلفة: {_bad}")
try:
    q.hald_clut(st_h, 9)
    _ok = False
except q.Reject:
    _ok = True
check("مستوى Hald غير مدعوم مرفوض مسمّى", _ok)
check("عينة التحقق حتمية 31848 لونًا",
      len(q._verify_sample()) == 31848
      and q._verify_sample() == q._verify_sample())

# ------------------------------------------------ برهان بكسلي ffmpeg
src = make_src(os.path.join(TMP, "مصدر.mp4"))
before = [mean_patch(src, i) for i in range(3)]
check("رقع المصدر معلومة مقاسة قريبة من المعلنة",
      all(abs(before[i][c] - PATCHES[i][c]) <= 4
          for i in range(3) for c in range(3)), str(before))
dst = os.path.join(TMP, "ناتج.mp4")
rep = q.apply_qualifier(src, dst, spec, crf=8, preset="veryfast")
after = [mean_patch(dst, i) for i in range(3)]
exp = [q.transform_rgb(before[i], rep["qualifier"])[0]
       for i in range(3)]
check("داخل: الأحمر صار أخضر وبالقيمة المتوقعة ±4",
      rep["applied"] and after[0][1] > after[0][0] + 80
      and all(abs(after[0][c] - exp[0][c]) <= 4 for c in range(3)),
      f"before={before[0]} after={after[0]} exp={exp[0]}")
check("حافة: البرتقالي تحوّل جزئيًا وبالمتوقع ±4",
      all(abs(after[1][c] - exp[1][c]) <= 4 for c in range(3))
      and abs(after[1][0] - before[1][0]) > 50,
      f"before={before[1]} after={after[1]} exp={exp[1]}")
check("خارج: الأزرق بقي كما هو ±3",
      all(abs(after[2][c] - before[2][c]) <= 3 for c in range(3)),
      f"before={before[2]} after={after[2]}")
check("الصوت منسوخ حرفيًا (md5 القناة متطابق)",
      audio_md5(src) == audio_md5(dst) and rep["audio"] == "copy")
check("لا ملفات مؤقتة متبقية بعد التطبيق", leftovers() == [])
check("المسار السريع فعلي: engine=haldclut بتحقق مقاس ≤6",
      rep["engine"] == "haldclut"
      and rep["hald"]["level"] in (8, 10)
      and rep["hald"]["lut_bytes"] in (786432, 3000000)
      and rep["hald"]["verification"]["passed"]
      and rep["hald"]["verification"]["max_err"] <= 6
      and rep["hald"]["verification"]["sample"] == 31848
      and rep["fallback_reason"] is None
      and "haldclut" in rep["core_filter"],
      str(rep.get("hald")))

dst_mod = os.path.join(TMP, "متوسط.mp4")
rep_mod = q.apply_qualifier(
    src, dst_mod,
    {"enabled": True, "hueCenter": 20, "hueWidth": 60,
     "hueSoft": 25, "satLo": 10, "hueShift": 40,
     "satGain": 30, "lumGain": 10},
    crf=8, preset="veryfast")
check("spec متوسط (إزاحة+كسب): Hald يجتاز البوابة بلا fallback",
      rep_mod["engine"] == "haldclut"
      and rep_mod["hald"]["verification"]["max_err"] <= 6
      and leftovers() == [], str(rep_mod.get("hald")))

dst_sharp = os.path.join(TMP, "حاد.mp4")
rep_sharp = q.apply_qualifier(
    src, dst_sharp,
    {"enabled": True, "hueCenter": 0, "hueWidth": 60,
     "hueSoft": 0, "hueShift": 120, "satGain": 50},
    crf=8, preset="veryfast")
sharp = [mean_patch(dst_sharp, i) for i in range(3)]
check("حافة hue حادة: fallback geq معلن بمحاولات فاشلة مقاسة",
      rep_sharp["engine"] == "geq"
      and rep_sharp["fallback_reason"]
      and "fallback geq" in rep_sharp["fallback_reason"]
      and len(rep_sharp["hald"]["attempts"]) == 2
      and all(a["max_err"] > 6
              for a in rep_sharp["hald"]["attempts"])
      and any("fallback geq" in w for w in rep_sharp["warnings"]),
      str(rep_sharp.get("hald")))
check("fallback geq دقيق: الأحمر أخضر والأزرق ثابت والصوت منسوخ",
      sharp[0][1] > sharp[0][0] + 80
      and all(abs(sharp[2][c] - before[2][c]) <= 3
              for c in range(3))
      and audio_md5(src) == audio_md5(dst_sharp)
      and leftovers() == [], str(sharp))

dst_hl = os.path.join(TMP, "highlight.mp4")
rep = q.apply_qualifier(src, dst_hl,
                        {"enabled": True, "highlight": True,
                         "hueCenter": 0, "hueWidth": 60,
                         "hueShift": 120},
                        crf=8, preset="veryfast")
hl = [mean_patch(dst_hl, i) for i in range(3)]
check("highlight: الخارج رمادي (قنوات متساوية ±4) والداخل ملوّن",
      max(hl[2]) - min(hl[2]) <= 4 and hl[0][1] > hl[0][0] + 80,
      str(hl))

# ------------------------------------------------ هوية/ذرية/رفض بلا ناتج
dst = os.path.join(TMP, "هوية.mp4")
rep = q.apply_qualifier(src, dst, None)
check("None: applied=False ولا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst))
rep = q.apply_qualifier(src, dst, {"enabled": False,
                                   "hueShift": 120})
check("مطفأ: applied=False ولا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst))
h0 = sha(src)
rep = q.apply_qualifier_file(src, None)
check("هوية في المكان: الملف لم يُلمس (بصمة ثابتة)",
      rep["applied"] is False and sha(src) == h0
      and leftovers() == [])
sentinel = os.path.join(TMP, "قائم.mp4")
with open(sentinel, "wb") as fh:
    fh.write(b"sentinel")
try:
    q.apply_qualifier(src, sentinel,
                      {"enabled": True, "hueCenter": 999})
    ok = False
except q.Reject:
    ok = True
check("spec فاسد: رفض والناتج القائم كما هو بصفر كتابة",
      ok and open(sentinel, "rb").read() == b"sentinel"
      and leftovers() == [])
corrupt = os.path.join(TMP, "فاسد.mp4")
with open(corrupt, "wb") as fh:
    fh.write(b"not a video at all")
dst = os.path.join(TMP, "من-فاسد.mp4")
try:
    q.apply_qualifier(corrupt, dst, spec)
    ok = False
except q.Reject:
    ok = True
check("مصدر فاسد: رفض مسمّى وصفر ناتج والأصل كما هو",
      ok and not os.path.exists(dst)
      and open(corrupt, "rb").read() == b"not a video at all"
      and leftovers() == [])
try:
    q.apply_qualifier(os.path.join(TMP, "غائب.mp4"), dst, spec)
    ok = False
except q.Reject:
    ok = True
check("مصدر غائب: رفض وصفر ناتج", ok and not os.path.exists(dst))

inplace = make_src(os.path.join(TMP, "في-المكان.mp4"))
h0, a0 = sha(inplace), audio_md5(inplace)
rep = q.apply_qualifier_file(inplace, spec, crf=8,
                             preset="veryfast")
check("تطبيق في المكان: تغيّر الفيديو وبقي الصوت منسوخًا بلا tmp",
      rep["applied"] and sha(inplace) != h0
      and audio_md5(inplace) == a0 and leftovers() == [])
check("تكرار نفس الحالة: CLUT من كاش العملية (gen_s=0)",
      rep["engine"] == "haldclut" and rep["hald"]["cached"] is True
      and rep["hald"]["gen_s"] == 0.0, str(rep.get("hald")))

untagged = make_src(os.path.join(TMP, "بلا-وسم.mp4"), mode="none")
dst = os.path.join(TMP, "بلا-وسم-ناتج.mp4")
rep = q.apply_qualifier(untagged, dst, spec, crf=8,
                        preset="veryfast")
check("مصدر بلا وسم لون: افتراض bt709/tv معلَن في التحذيرات",
      rep["applied"] and rep["input_color"]["assumed"]
      and any("افتُرض" in w for w in rep["warnings"]),
      str(rep["warnings"]))
hdr = make_src(os.path.join(TMP, "hdr.mp4"), mode="hdr")
dst = os.path.join(TMP, "hdr-ناتج.mp4")
try:
    q.apply_qualifier(hdr, dst, spec)
    ok, msg = False, ""
except q.Reject as e:
    ok, msg = True, str(e)
check("مصدر HDR ‏PQ يُرفض صراحة وصفر ناتج وبلا CLUT مؤقت",
      ok and "HDR" in msg and not os.path.exists(dst)
      and leftovers() == [], msg)

# ------------------------------------------------ clips[] لكل كليب
# عتبات معلنة قبل التشغيل على مولّد موسوم (ثلاث رقع PATCHES،
# 192x64/10fps/3ث=30 إطارًا): أ[0,1] اختيار أحمر hueCenter=0
# ناعم hueShift=120 (Hald يجتاز البوابة مقاسًا max=3 عند L8)
# فتصير الرقعة الحمراء خضراء بالمتوقع من الصيغة النقية ±10
# (تسامح Hald المعلن 6 + تكميم YUV)، فجوة [1,2] هوية ±3،
# ب[2,3] اختيار أزرق hueCenter=220 حاد hueSoft=0 وsatGain=50
# (Hald يفشل مقاسًا 173/174 > 6 فfallback geq معلن) فتصير
# الرقعة الزرقاء حمراء بالمتوقع ±4 وتبقى الحمراء كما هي ±3،
# إطارات 30 كاملة وصوت copy حرفيًا وبلا tmp/CLUT متبقٍّ.
CLIPS_SPEC = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": spec},
    {"clip": "b", "start": 2, "end": 3, "state": {
        "enabled": True, "hueCenter": 220, "hueWidth": 60,
        "hueSoft": 0, "hueShift": 120, "satGain": 50}}]}
_p = q.qualifier_plan(CLIPS_SPEC)
check("clips: خطة applied وsummary نافذتين مفعّلتين وlegacy=False",
      _p["applied"] and _p["legacy"] is False
      and _p["spec_format"] == "clips"
      and _p["summary"]["clips"] == 2
      and _p["summary"]["applied_clips"] == 2
      and [w["clip"] for w in _p["summary"]["windows"]] == ["a", "b"]
      and _p["engine"] == "haldclut-verified-or-geq-fallback"
      and _p["tolerance"] == 6
      and all(e["filter"].startswith("geq=")
              for e in _p["clips"]))
check("clips: الصيغة القديمة بلا مفاتيح جديدة (مسار قائم حرفيًا)",
      "legacy" not in q.qualifier_plan(spec)
      and "clips" not in q.qualifier_plan(spec)
      and "legacy" not in q.qualifier_plan(None)
      and "clips" not in q.qualifier_plan(None))
check("clips: JSON نصي مقبول وحالة payload داخل كليب مقبولة",
      q.qualifier_plan(json.dumps(CLIPS_SPEC))["applied"]
      and q.qualifier_plan({"clips": [{
          "clip": "a", "start": 0, "end": 1, "state": {
              "tool": "Story Nox Qualifier HSL", "version": 1,
              "qualifier": spec}}]})["applied"])
rejects("clips: خلط مع مفتاح قديم مرفوض مسمّى",
        {"clips": [], "enabled": True}, "خلط clips")
rejects("clips: خلط مع مفتاح payload مرفوض مسمّى",
        {"clips": [], "qualifier": spec}, "خلط clips")
rejects("clips: مفتاح مجهول بجانب clips مرفوض",
        {"clips": [], "bogus": 1}, "مجهولة بجانب clips")
rejects("clips: ليست قائمة مرفوضة",
        {"clips": {"clip": "a"}}, "ليست قائمة")
rejects("clips: نوافذ متداخلة مرفوضة (التجاور وحده مسموح)",
        {"clips": [{"clip": "a", "start": 0, "end": 2,
                    "state": spec},
                   {"clip": "b", "start": 1, "end": 3,
                    "state": spec}]}, "متداخلة")
rejects("clips: معرف مكرر مرفوض",
        {"clips": [{"clip": "a", "start": 0, "end": 1},
                   {"clip": "a", "start": 1, "end": 2}]}, "مكرر")
rejects("clips: فوق 64 كليبًا مرفوض",
        {"clips": [{"clip": f"c{i}", "start": i, "end": i + 1}
                   for i in range(65)]}, "64")
rejects("clips: نافذة فارغة مرفوضة مسمّاة",
        {"clips": [{"clip": "a", "start": 1, "end": 1}]}, "فارغة")
rejects("clips: حد نافذة سالب/غير منتهٍ مرفوض",
        {"clips": [{"clip": "a", "start": -1, "end": 1}]},
        "خارج [0,86400]")
rejects("clips: حالة فاسدة مرفوضة باسم كليبها",
        {"clips": [{"clip": "z", "start": 0, "end": 1,
                    "state": {"enabled": True,
                              "hueCenter": 999}}]}, "z: hueCenter")
rejects("clips: مفتاح كليب مجهول مرفوض",
        {"clips": [{"clip": "a", "start": 0, "end": 1,
                    "bogus": 1}]}, "مفاتيح كليب مجهولة")
dst = os.path.join(TMP, "clips-هوية.mp4")
rep = q.apply_qualifier(src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": None},
    {"clip": "b", "start": 1, "end": 2,
     "state": {"enabled": False, "hueShift": 120}}]})
check("clips: الكل محايد/غائب applied=False وبلا أي ملف",
      rep["applied"] is False and not os.path.exists(dst)
      and leftovers() == [])
rep = q.apply_qualifier(src, dst, {"clips": []})
check("clips: قائمة فارغة هوية applied=False وبلا أي ملف",
      rep["applied"] is False and not os.path.exists(dst)
      and leftovers() == [])


def make_long_src(path):
    row = b"".join(bytes(c) * 64 for c in PATCHES)
    frame = row * 64
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", "192x64", "-r", "10", "-i", "-",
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


def mean_patch_at(path, n, idx):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='eq(n\\,{n})',crop=32:32:{idx * 64 + 16}:16,"
         "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,"
         "format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-"],
        capture_output=True)
    d = p.stdout
    assert len(d) >= 3, (path, n)
    return tuple(sum(d[i::3]) / (len(d) // 3) for i in range(3))


long_src = make_long_src(os.path.join(TMP, "clips-مصدر.mp4"))
_base = [mean_patch_at(long_src, 15, i) for i in range(3)]
dst = os.path.join(TMP, "clips-ناتج.mp4")
rep = q.apply_qualifier(long_src, dst, CLIPS_SPEC, crf=8,
                        preset="veryfast")
_a_red = mean_patch_at(dst, 5, 0)
_gap = [mean_patch_at(dst, 15, i) for i in range(3)]
_b_red, _b_blue = mean_patch_at(dst, 25, 0), \
    mean_patch_at(dst, 25, 2)
_exp_a = q.transform_rgb(_base[0], rep["clips"][0]["state"])[0]
_exp_b = q.transform_rgb(_base[2], rep["clips"][1]["state"])[0]
check("clips بكسل: أ أحمر←أخضر بالمتوقع ±10 وفجوة هوية ±3 "
      "وب أزرق←أحمر بالمتوقع ±4 وأحمر ب ثابت ±3",
      rep["applied"]
      and _a_red[1] > _a_red[0] + 80
      and all(abs(_a_red[c] - _exp_a[c]) <= 10 for c in range(3))
      and all(abs(_gap[i][c] - _base[i][c]) <= 3
              for i in range(3) for c in range(3))
      and _b_blue[0] > _b_blue[2] + 80
      and all(abs(_b_blue[c] - _exp_b[c]) <= 4 for c in range(3))
      and all(abs(_b_red[c] - _base[0][c]) <= 3 for c in range(3)),
      f"base={_base} a={_a_red} exp_a={_exp_a} gap={_gap} "
      f"b_red={_b_red} b_blue={_b_blue} exp_b={_exp_b}")
_frames = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0",
     "-count_frames", "-show_entries", "stream=nb_read_frames",
     "-of", "csv=p=0", dst], capture_output=True, text=True)
check("clips: 30 إطارًا وصوت copy وsummary/segments فعلية "
      "ومحركان معلنان Hald لأ وgeq fallback لب",
      _frames.stdout.strip() == "30"
      and audio_md5(long_src) == audio_md5(dst)
      and rep["audio"] == "copy" and leftovers() == []
      and [(w["clip"], w["start"], w["end"])
           for w in rep["summary"]["windows"]]
      == [("a", 0.0, 1.0), ("b", 2.0, 3.0)]
      and [s["rendered"] for s in rep["segments"]]
      == [True, False, True]
      and rep["engine"] == "haldclut+geq"
      and rep["clips"][0]["engine"] == "haldclut"
      and rep["clips"][0]["hald"]["verification"]["passed"]
      and rep["clips"][0]["hald"]["verification"]["max_err"] <= 6
      and rep["clips"][1]["engine"] == "geq"
      and rep["clips"][1]["fallback_reason"]
      and "fallback geq" in rep["clips"][1]["fallback_reason"]
      and all(a["max_err"] > 6
              for a in rep["clips"][1]["hald"]["attempts"])
      and rep["fallback_reason"].startswith("b: ")
      and any(w.startswith("b: ") and "fallback geq" in w
              for w in rep["warnings"]),
      f"frames={_frames.stdout.strip()} {rep['summary']} "
      f"{[c['engine'] for c in rep['clips']]}")
for _label, _spec, _needle in (
        ("start بعد المدة",
         {"clips": [{"clip": "a", "start": 9, "end": 10,
                     "state": spec}]}, "عند/بعد مدة"),
        ("نافذة أضيق من إطار",
         {"clips": [{"clip": "a", "start": 0.01, "end": 0.04,
                     "state": spec}]}, "أضيق من إطار")):
    _dst = os.path.join(TMP, "clips-مرفوض.mp4")
    try:
        q.apply_qualifier(long_src, _dst, _spec)
        _ok, _msg = False, ""
    except q.Reject as e:
        _ok, _msg = _needle in str(e), str(e)
    check(f"clips: {_label} رفض مسمّى وصفر ناتج بلا tmp",
          _ok and not os.path.exists(_dst) and leftovers() == [],
          _msg)
_dst = os.path.join(TMP, "clips-hdr-ناتج.mp4")
try:
    q.apply_qualifier(hdr, _dst, CLIPS_SPEC)
    _ok, _msg = False, ""
except q.Reject as e:
    _ok, _msg = "HDR" in str(e), str(e)
check("clips: مصدر HDR يُرفض صراحة وصفر ناتج وبلا CLUT مؤقت",
      _ok and not os.path.exists(_dst) and leftovers() == [], _msg)
try:
    q.apply_qualifier(long_src, sentinel,
                      {"clips": [{"clip": "a", "start": 0,
                                  "end": 1, "state": {
                                      "enabled": True,
                                      "hueCenter": 999}}]})
    _ok = False
except q.Reject:
    _ok = True
check("clips: حالة فاسدة رفض والناتج القائم كما هو بصفر كتابة",
      _ok and open(sentinel, "rb").read() == b"sentinel"
      and leftovers() == [])
clips_inplace = make_long_src(os.path.join(TMP, "clips-في-المكان.mp4"))
_h0, _a0 = sha(clips_inplace), audio_md5(clips_inplace)
rep = q.apply_qualifier_file(clips_inplace, CLIPS_SPEC, crf=8,
                             preset="veryfast")
check("clips: تطبيق في المكان ذريًا تغيّر الفيديو وبقي الصوت "
      "منسوخًا بلا tmp",
      rep["applied"] and sha(clips_inplace) != _h0
      and audio_md5(clips_inplace) == _a0 and leftovers() == [])
dst = os.path.join(TMP, "clips-متجاور.mp4")
rep = q.apply_qualifier(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": spec},
    {"clip": "b", "start": 1, "end": 99, "state": spec}]},
    crf=8, preset="veryfast")
check("clips: تجاور مسموح وend بعد المدة يُقص بتحذير مسمّى "
      "وحالتان متطابقتان Hald",
      rep["applied"] and rep["engine"] == "haldclut"
      and rep["summary"]["windows"][1]["end"] == 3.0
      and rep["summary"]["windows"][1]["declared_end"] == 99.0
      and any("قُص" in w for w in rep["warnings"])
      and [s["rendered"] for s in rep["segments"]] == [True, True]
      and leftovers() == [], str(rep["summary"]))
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "qualifier-تصدير.py"),
                    "خطة", "--spec-json",
                    json.dumps(CLIPS_SPEC)],
                   capture_output=True, text=True)
check("clips: CLI خطة خروج 0 وspec_format=clips",
      r.returncode == 0
      and json.loads(r.stdout)["spec_format"] == "clips")


# crossfade حدود النوافذ opt-in: غائب/صفر = قطع صلب حرفيًا،
# و400ms يمزج عبر الهوية داخل النافذة بلا تغيير مدة/وسط/فجوة.
# عتبات معلنة قبل التشغيل على long_src الموسوم (192x64/10fps/
# 3ث=30 إطارًا، ثلاث رقع PATCHES، نافذة أ[1,2]=إطارات 10..19
# بحالة spec أحمر←أخضر Hald): منحدر 4 إطارات smoothstep
# بعيّنة مركز الإطار نسبته عن الهوية 0.043/0.316/0.684/0.957
# عند 10..13 ومتماثل عند الخروج 16..19، وسط 15 كامل،
# فجوتا 9/20 هوية. متجاوران أ Hald وب geq (حالة CLIPS_SPEC
# الزرقاء الحادة) يمران بالهوية عند الحد المشترك.
for _bad in (-1, 501, "x", True, float("inf"), float("nan")):
    rejects(f"crossfade_ms مرفوضة {_bad!r}",
            {"clips": [], "crossfade_ms": _bad}, "crossfade_ms")
check("crossfade خطة: 50 مقبولة وغائبة صفر وsummary يحملها",
      q.qualifier_plan({"clips": [], "crossfade_ms": 50})
      ["crossfade_ms"] == 50
      and q.qualifier_plan({"clips": []})["crossfade_ms"] == 0
      and q.qualifier_plan({"clips": [], "crossfade_ms": 50})
      ["summary"]["crossfade_ms"] == 50
      and q.qualifier_plan(json.dumps(
          {"clips": [], "crossfade_ms": 50}))["crossfade_ms"] == 50)
rejects("crossfade_ms مع صيغة قديمة مرفوضة (clips فقط)",
        {"enabled": True, "hueShift": 120, "crossfade_ms": 50},
        "crossfade_ms")
rejects("crossfade_ms مع payload قديم مرفوضة (clips فقط)",
        {"tool": "Story Nox Qualifier HSL", "version": 1,
         "qualifier": spec, "crossfade_ms": 50}, "crossfade_ms")
rejects("crossfade: نوافذ متداخلة تبقى مرفوضة مع crossfade",
        {"clips": [{"clip": "a", "start": 0, "end": 2,
                    "state": spec},
                   {"clip": "b", "start": 1, "end": 3,
                    "state": spec}],
         "crossfade_ms": 400}, "متداخلة")
_long_sha = sha(long_src)
dst = os.path.join(TMP, "xf-رفض.mp4")
try:
    q.apply_qualifier(long_src, dst, {"clips": [
        {"clip": "a", "start": 1, "end": 2, "state": spec}],
        "crossfade_ms": 501})
    _ok, _msg = False, ""
except q.Reject as e:
    _ok, _msg = True, str(e)
check("crossfade فاسدة عند التطبيق رفض مسمّى وصفر ناتج",
      _ok and "crossfade_ms" in _msg
      and not os.path.exists(dst) and sha(long_src) == _long_sha
      and leftovers() == [], _msg)
dst = os.path.join(TMP, "xf-محايد.mp4")
rep = q.apply_qualifier(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"enabled": False, "hueShift": 120}}],
    "crossfade_ms": 400})
check("crossfade مع كل محايد: applied=False بلا ملفات ولا لمس",
      rep["applied"] is False and not os.path.exists(dst)
      and sha(long_src) == _long_sha and leftovers() == [])


def _patches_at(path, n):
    return [mean_patch_at(path, n, i) for i in range(3)]


def _frame_md5s(path):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:v",
         "-f", "framemd5", "-"], capture_output=True, text=True)
    return [ln.rsplit(",", 1)[-1].strip()
            for ln in p.stdout.splitlines()
            if ln and not ln.startswith("#")]


_md5_src = _frame_md5s(long_src)


def _ratio(got, want):
    """نسبة بُعد الرقع عن الهوية إلى بُعد الحالة الكاملة عنها."""
    return (sum(abs(got[i][c] - _base[i][c])
                for i in range(3) for c in range(3))
            / sum(abs(want[i][c] - _base[i][c])
                  for i in range(3) for c in range(3)))


_xf_spec = {"clips": [{"clip": "a", "start": 1, "end": 2,
                       "state": spec}]}
_xf_outs, _want_a = {}, None
for _name, _spec in (("hard", _xf_spec),
                     ("zero", {**_xf_spec, "crossfade_ms": 0}),
                     ("xf", {**_xf_spec, "crossfade_ms": 400})):
    _out = os.path.join(TMP, f"xf-{_name}.mp4")
    _rep = q.apply_qualifier(long_src, _out, _spec, crf=0,
                             preset="veryfast")
    _xf_outs[_name] = (_out, _rep)
    if _name == "hard":
        _want_a = _patches_at(_out, 15)
    _r = {f: _ratio(_patches_at(_out, f), _want_a)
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
              and _rep["crossfade_ms"] == 400
              and _rep["clips"][0]["engine"] == "haldclut"
              and "overlay" in _rep["filter"]
              and "smoothstep" in _rep["note"], str(_r))
        check("crossfade: صوت copy حرفيًا ولا tmp متبقٍّ",
              audio_md5(long_src) == audio_md5(_out)
              and _rep["audio"] == "copy" and leftovers() == [])
# متجاوران: أ Hald ثم ب geq، يمران بالهوية عند الحد المشترك
# لا مزج A↔B مباشر، وفجوة بعدهما هوية
dst = os.path.join(TMP, "xf-متجاوران.mp4")
rep = q.apply_qualifier(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": spec},
    {"clip": "b", "start": 1, "end": 2,
     "state": CLIPS_SPEC["clips"][1]["state"]}],
    "crossfade_ms": 400}, crf=0, preset="veryfast")
_want_b = _patches_at(dst, 15)
_adj = (_ratio(_patches_at(dst, 5), _want_a),
        _ratio(_patches_at(dst, 9), _want_a),
        _ratio(_patches_at(dst, 9), _want_b),
        _ratio(_patches_at(dst, 10), _want_b),
        _ratio(_patches_at(dst, 10), _want_a),
        _ratio(_patches_at(dst, 25), _want_b))
_gap = _patches_at(dst, 25)
print("قياس crossfade متجاوران: وسطA=%.3f حدA=%.3f حدA/B=%.3f "
      "حدB=%.3f حدB/A=%.3f فجوة=%.3f" % _adj)
check("crossfade متجاوران Hald/geq: وسطا A/B كاملان والحد "
      "عبر الهوية وفجوة هوية",
      _adj[0] >= 0.95 and _adj[1] <= 0.1 and _adj[2] <= 0.1
      and _adj[3] <= 0.1 and _adj[4] <= 0.1 and _adj[5] <= 0.02
      and _want_a[0][1] > _want_a[0][0] + 80
      and _want_b[2][0] > _want_b[2][2] + 80
      and all(abs(_gap[i][c] - _base[i][c]) <= 3
              for i in range(3) for c in range(3))
      and [c["engine"] for c in rep["clips"]]
      == ["haldclut", "geq"]
      and leftovers() == [], str(_adj))
# قصير: إطاران منحدرهما مقصوص لنصف الطول (نصف مزج)،
# وإطار واحد يبقى قطعًا صلبًا معلنًا
dst = os.path.join(TMP, "xf-قصير.mp4")
q.apply_qualifier(long_src, dst, {"clips": [
    {"clip": "a", "start": 1, "end": 1.2, "state": spec}],
    "crossfade_ms": 500}, crf=0, preset="veryfast")
_short = (_ratio(_patches_at(dst, 10), _want_a),
          _ratio(_patches_at(dst, 11), _want_a),
          _ratio(_patches_at(dst, 12), _want_a))
print("قياس crossfade إطاران: %.3f/%.3f فجوة=%.3f" % _short)
check("crossfade نافذة إطارين: نصف مزج في الإطارين وفجوة هوية",
      abs(_short[0] - 0.5) <= 0.08 and abs(_short[1] - 0.5) <= 0.08
      and _short[2] <= 0.02, str(_short))
dst = os.path.join(TMP, "xf-إطار.mp4")
q.apply_qualifier(long_src, dst, {"clips": [
    {"clip": "a", "start": 1, "end": 1.1, "state": spec}],
    "crossfade_ms": 500}, crf=0, preset="veryfast")
_one = (_ratio(_patches_at(dst, 10), _want_a),
        _ratio(_patches_at(dst, 11), _want_a))
print("قياس crossfade إطار واحد: %.3f فجوة=%.3f" % _one)
check("crossfade نافذة إطار واحد: قطع صلب كامل معلن",
      _one[0] >= 0.95 and _one[1] <= 0.02, str(_one))
# crossfade_adjacent opt-in: غائب/False حرفيًا بلا مفتاح جديد،
# وTrue يمزج حالتي المتجاورين مباشرة حول الحد بلا هوية.
# منحدر 4+4 إطارات smoothstep: وزن B عند آخر A ‏0.414 وأول
# B ‏0.594 (وسطهما≈نصف)، وسطا النافذتين كاملان وفجوة هوية.
_adj_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": spec},
    {"clip": "b", "start": 1, "end": 2,
     "state": CLIPS_SPEC["clips"][1]["state"]}],
    "crossfade_ms": 400}
_p_abs = q.qualifier_plan(_adj_spec)
_p_false = q.qualifier_plan(
    {**_adj_spec, "crossfade_adjacent": False})
check("adjacent غائب/False: خطة حرفيًا بلا مفتاح جديد",
      _p_abs == _p_false
      and "crossfade_adjacent" not in _p_false
      and "adjacent_pairs" not in _p_false
      and "crossfade_adjacent" not in _p_false["summary"])
_p_true = q.qualifier_plan(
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
                    "state": spec},
                   {"clip": "b", "start": 2, "end": 3,
                    "state": spec}],
         "crossfade_ms": 400, "crossfade_adjacent": True},
        "crossfade_adjacent")
rejects("crossfade_adjacent مع صيغة قديمة مرفوضة (clips فقط)",
        {"enabled": True, "hueShift": 120,
         "crossfade_adjacent": True}, "crossfade_adjacent")
dst = os.path.join(TMP, "adj-رفض.mp4")
try:
    q.apply_qualifier(long_src, dst, {"clips": [
        {"clip": "a", "start": 0, "end": 0.1, "state": spec},
        {"clip": "b", "start": 0.1, "end": 0.2,
         "state": spec}],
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
               for i in range(3) for c in range(3))


def _weight_b(path, n):
    got = _patches_at(path, n)
    da, db = _dist(got, _want_a), _dist(got, _want_b)
    return da / (da + db) if da + db else 0.0


_adj_outs = {}
for _name, _spec in (("abs", _adj_spec),
                     ("false", {**_adj_spec,
                                "crossfade_adjacent": False}),
                     ("adj", {**_adj_spec,
                              "crossfade_adjacent": True})):
    _out = os.path.join(TMP, f"adj-{_name}.mp4")
    _rep = q.apply_qualifier(long_src, _out, _spec, crf=0,
                             preset="veryfast")
    _adj_outs[_name] = (_out, _rep)
_w = {f: _weight_b(_adj_outs["adj"][0], f)
      for f in (5, 9, 10, 15, 25)}
print("قياس adjacent Qualifier وزنB: "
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
      and _ratio(_patches_at(_adj_outs["adj"][0], 25),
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
q.apply_qualifier(long_src, dst, {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": spec},
    {"clip": "b", "start": 1, "end": 2, "state": None}],
    "crossfade_ms": 400, "crossfade_adjacent": True},
    crf=0, preset="veryfast")
_idr = (_ratio(_patches_at(dst, 5), _want_a),
        _ratio(_patches_at(dst, 9), _want_a),
        _ratio(_patches_at(dst, 10), _want_a),
        _ratio(_patches_at(dst, 15), _want_a))
print("قياس adjacent هوية نسبةA: %.3f/%.3f/%.3f/%.3f" % _idr)
check("adjacent كليب هوية بجار مفعّل: هبوط smoothstep بلا قفزة",
      _idr[0] >= 0.95 and abs(_idr[1] - 0.586) <= 0.08
      and abs(_idr[2] - 0.406) <= 0.08 and _idr[3] <= 0.02,
      str(_idr))
# في المكان ذريًا مع crossfade
_inplace = make_long_src(os.path.join(TMP, "xf-في-المكان.mp4"))
_a0 = audio_md5(_inplace)
rep = q.apply_qualifier_file(
    _inplace, {**_xf_spec, "crossfade_ms": 400},
    crf=0, preset="veryfast")
check("crossfade في المكان ذريًا: حافة≈هوية وصوت copy بلا tmp",
      rep["applied"] and rep["output"] == _inplace
      and _ratio(_patches_at(_inplace, 10), _want_a) <= 0.1
      and _ratio(_patches_at(_inplace, 15), _want_a) >= 0.95
      and audio_md5(_inplace) == _a0
      and leftovers() == [])

# ------------------------------------------------ CLI
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "qualifier-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"hueShift":40}'],
                   capture_output=True, text=True)
check("CLI خطة: خروج 0 وapplied=true",
      r.returncode == 0 and json.loads(r.stdout)["applied"] is True)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "qualifier-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"hueShift":10,"hueShift":20}'],
                   capture_output=True, text=True)
check("CLI مفتاح مكرر: خروج 2 وسبب مسمّى",
      r.returncode == 2 and "مكرر" in r.stdout)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "qualifier-تصدير.py"),
                    "خطة"], capture_output=True, text=True)
check("CLI بلا spec: هوية applied=false خروج 0",
      r.returncode == 0 and json.loads(r.stdout)["applied"] is False)

print(f"\nالنتيجة: {passed} ناجح، {failed} فاشل، "
      f"المجموع {passed + failed}")
sys.exit(1 if failed else 0)
