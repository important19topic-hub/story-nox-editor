#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Fusion للتصدير: عقد exportObj الواجهة + opt-in، رفض
مسمّى وصفر ناتج، هوية Bypass/محايد بلا ملفات، برهان بكسل لكل
عقدة (Color/Blur/Glow/Transform/Opacity/Background/Text/Merge)
وإحلال ذري وصوت منسوخ وCLI، وclips[] لكل كليب في نافذته
(برهان بكسل كليبين وفجوة هوية ورفض مسمّى).
التشغيل: python3 اختبارات-fusion-تصدير.py"""
import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "fusion_export", os.path.join(HERE, "fusion-تصدير.py"))
fz = importlib.util.module_from_spec(_spec)
sys.modules["fusion_export"] = fz
_spec.loader.exec_module(fz)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def rejects(name, spec, needle=""):
    try:
        fz.fusion_plan(spec)
    except fz.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


def graph(nodes, enabled=True):
    """nodes: [(id,type,params)] بين MediaIn/MediaOut متسلسلة."""
    alln = [{"id": "MediaIn", "type": "MediaIn",
             "params": {"enabled": True}}]
    alln += [{"id": i, "type": t, "params": p} for i, t, p in nodes]
    alln.append({"id": "MediaOut", "type": "MediaOut",
                 "params": {"enabled": True}})
    wires = [[alln[k]["id"], alln[k + 1]["id"]]
             for k in range(len(alln) - 1)]
    return {"enabled": enabled, "kind": "storynox-fusion-nodes",
            "version": 1, "previewOnly": True,
            "order": [n[0] for n in nodes],
            "nodes": alln, "wires": wires}


TMP = tempfile.mkdtemp(prefix="fusion-اختبار-")
SRC = os.path.join(TMP, "src.mp4")
subprocess.run(
    ["ffmpeg", "-y", "-v", "error",
     "-f", "lavfi", "-i",
     "color=c=0x808080:s=128x128:r=10:d=1,"
     "drawbox=x=0:y=0:w=64:h=128:color=0xC8281E:t=fill",
     "-f", "lavfi", "-i", "sine=frequency=440:d=1",
     "-c:v", "libx264", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-shortest", SRC], check=True)


def pixel(path, x, y):
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path,
         "-vf", f"crop=2:2:{x}:{y},format=rgb24",
         "-frames:v", "1", "-f", "rawvideo", "-"],
        capture_output=True).stdout
    return list(out[:3])


def apply(name, spec):
    dst = os.path.join(TMP, name + ".mp4")
    rep = fz.apply_fusion(SRC, dst, spec)
    return dst, rep


# --- عقد/هوية/رفض ---
check("None هوية", fz.fusion_plan(None)["applied"] is False)
g = graph([("Color1", "Color", {"enabled": True, "brightness": 120})])
check("بلا enabled هوية رغم التأثير",
      fz.fusion_plan({**g, "enabled": False})["applied"] is False)
check("Color سطوع applied+مرحلة",
      fz.fusion_plan(g)["stages"] == ["color"])
check("Bypass هوية", fz.fusion_plan(graph(
    [("Color1", "Color", {"enabled": False, "brightness": 150})]))
    ["identity"] is True)
check("محايد افتراضي هوية", fz.fusion_plan(graph(
    [("Transform1", "Transform", {"enabled": True})]))
    ["identity"] is True)
check("Glow افتراضي تأثير فعلي (radius14/strength55)",
      fz.fusion_plan(graph([("Glow1", "Glow", {"enabled": True})]))
      ["stages"] == ["glow"])
check("Background افتراضي تأثير فعلي",
      fz.fusion_plan(graph(
          [("Background1", "Background", {"enabled": True})]))
      ["stages"] == ["background"])
bad = copy.deepcopy(g)
bad["nodes"][1]["params"]["brightness"] = 999
rejects("خارج النطاق رفض بلا تلجيم", bad, "خارج")
bad = copy.deepcopy(g)
bad["nodes"][1]["params"]["zzz"] = 1
rejects("حقل مجهول رفض", bad, "مجهولة")
bad = copy.deepcopy(g)
bad["order"] = ["MediaOut"]
rejects("order متناقض رفض", bad, "متناقض")
rejects("مفتاح JSON مكرر رفض",
        '{"enabled":true,"enabled":true,"nodes":[]}', "مكرر")
rejects("نوع مجهول رفض", graph(
    [("X1", "Nope", {"enabled": True})]), "مجهول")
rejects("نص أطول من 120 رفض", graph(
    [("Text1", "Text", {"enabled": True, "text": "x" * 121})]),
    "120")
check("JSON نصي مقبول", fz.fusion_plan(json.dumps(g))["applied"])
agg = fz.fusion_plan(graph([
    ("Transform1", "Transform",
     {"enabled": True, "posX": 10, "scale": 120, "rotation": 15,
      "opacity": 50}),
    ("Transform2", "Transform",
     {"enabled": True, "posX": 5, "scale": 50, "rotation": -15}),
    ("Merge1", "Merge", {"enabled": True, "opacity": 50})]))
check("تجميع Transform/Opacity كالمعاينة (x15 scale0.6 rot0 op0.25)",
      agg["aggregate"]["transform"]["x"] == 15
      and agg["aggregate"]["transform"]["scale"] == 0.6
      and agg["aggregate"]["transform"]["rotation"] == 0
      and agg["aggregate"]["opacity"] == 0.25)

# --- برهان بكسل ---
dst, rep = apply("color", g)
p = pixel(dst, 96, 64)
check("Color brightness120: رمادي 128→~154", abs(p[0] - 154) <= 4,
      str(p))
check("صوت منسوخ معلن", rep["audio"] == "copy")
dst, _ = apply("blur", graph(
    [("Blur1", "Blur", {"enabled": True, "amount": 20, "mix": 100})]))
edge = pixel(dst, 62, 64)
check("Blur يمزج حافة الأحمر/الرمادي", 140 < edge[0] < 195,
      str(edge))
dst, _ = apply("glow", graph(
    [("Glow1", "Glow",
      {"enabled": True, "radius": 20, "strength": 80, "hue": 0})]))
p = pixel(dst, 96, 64)
check("Glow أحمر يرفع قناة R فوق G", p[0] > p[1] + 15, str(p))
dst, _ = apply("transform", graph(
    [("Transform1", "Transform",
      {"enabled": True, "scale": 50, "posX": 0, "posY": 0})]))
corner, center = pixel(dst, 4, 4), pixel(dst, 40, 64)
check("Transform scale50: ركن أسود ومركز أحمر",
      max(corner) < 25 and center[0] > 150, f"{corner} {center}")
dst, _ = apply("opacity", graph(
    [("Merge1", "Merge", {"enabled": True, "opacity": 50})]))
p = pixel(dst, 96, 64)
check("Merge opacity50 فوق أسود: رمادي→~64",
      abs(p[0] - 64) <= 6, str(p))
dst, _ = apply("bg", graph(
    [("Background1", "Background",
      {"enabled": True, "hue": 0, "saturation": 100,
       "lightness": 50, "opacity": 100})]))
p = pixel(dst, 96, 64)
check("Background overlay أحمر: R يعلو G كثيرًا",
      p[0] > p[1] + 40, str(p))
dst, _ = apply("text", graph(
    [("Text1", "Text",
      {"enabled": True, "text": "عنوان", "size": 60, "posY": 50,
       "opacity": 100, "glow": 0, "hue": 45})]))
before = pixel(SRC, 64, 64)
diff = 0
for x in range(20, 110, 6):
    for y in range(50, 80, 6):
        a, b = pixel(dst, x, y), pixel(SRC, x, y)
        if max(abs(a[i] - b[i]) for i in range(3)) > 25:
            diff += 1
check("Text عربي محروق فعليًا (بكسلات مختلفة)", diff >= 3,
      f"diff={diff} center={before}")

# --- ذرية/هوية ملف ---
h0 = hashlib.sha256(open(SRC, "rb").read()).hexdigest()
rep = fz.apply_fusion_file(SRC, graph(
    [("Color1", "Color", {"enabled": False, "brightness": 150})]))
check("هوية في المكان: بلا لمس",
      rep["applied"] is False
      and hashlib.sha256(open(SRC, "rb").read()).hexdigest() == h0)
try:
    fz.apply_fusion(SRC, dst, g)
    check("dst قائم رفض", False)
except fz.Reject:
    check("dst قائم رفض", True)
leftovers = [f for f in os.listdir(TMP) if f.startswith(".fusion")]
check("لا tmp متبقٍّ", not leftovers, str(leftovers))

# --- clips[] لكل كليب في نافذته ---
def pixel_at(path, t, x, y):
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
         "-vf", f"crop=2:2:{x}:{y},format=rgb24",
         "-frames:v", "1", "-f", "rawvideo", "-"],
        capture_output=True).stdout
    return list(out[:3])


bright = graph([("Color1", "Color",
                 {"enabled": True, "brightness": 150})])
dark = graph([("Color1", "Color",
               {"enabled": True, "brightness": 50})])
clips_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 0.4, "state": bright},
    {"clip": "b", "start": 0.6, "end": 1.0, "state": dark}]}
plan = fz.fusion_plan(clips_spec)
check("clips خطة applied وsummary نوافذ",
      plan["applied"] and plan["spec_format"] == "clips"
      and plan["summary"]["applied_clips"] == 2
      and plan["clips"][0]["stages"] == ["color"])
check("clips JSON نصي مقبول",
      fz.fusion_plan(json.dumps(clips_spec))["applied"])
check("clips كلها هوية applied=False",
      fz.fusion_plan({"clips": [
          {"clip": "a", "start": 0, "end": 0.5,
           "state": graph([("Color1", "Color",
                            {"enabled": False,
                             "brightness": 150})])}]})
      ["applied"] is False)
rejects("clips خلط مع قديمة رفض",
        {"clips": [], "nodes": []}, "خلط")
rejects("clips متداخلة رفض", {"clips": [
    {"clip": "a", "start": 0, "end": 0.6, "state": bright},
    {"clip": "b", "start": 0.5, "end": 1, "state": dark}]},
    "متداخلة")
rejects("clips مكرر رفض", {"clips": [
    {"clip": "a", "start": 0, "end": 0.4, "state": bright},
    {"clip": "a", "start": 0.6, "end": 1, "state": dark}]},
    "مكرر")
rejects("clips فوق 64 رفض", {"clips": [
    {"clip": str(i), "start": i, "end": i + 0.5,
     "state": bright} for i in range(65)]}, "64")
bad_state = copy.deepcopy(bright)
bad_state["nodes"][1]["params"]["brightness"] = 999
rejects("clips حالة فاسدة باسم كليبها", {"clips": [
    {"clip": "zz", "start": 0, "end": 0.5,
     "state": bad_state}]}, "zz:")
rejects("clips نافذة فارغة رفض", {"clips": [
    {"clip": "a", "start": 0.5, "end": 0.5,
     "state": bright}]}, "فارغة")
dst_c, rep_c = apply("clips", clips_spec)
pa = pixel_at(dst_c, 0.2, 96, 64)
pg = pixel_at(dst_c, 0.5, 96, 64)
pb = pixel_at(dst_c, 0.8, 96, 64)
check("clips بكسل: a ساطع ~192 وفجوة هوية ~128 وb داكن ~64",
      abs(pa[0] - 192) <= 6 and abs(pg[0] - 128) <= 6
      and abs(pb[0] - 64) <= 6, f"{pa} {pg} {pb}")
check("clips صوت copy وsummary فعلي بمقاطع",
      rep_c["audio"] == "copy"
      and rep_c["summary"]["clips"] == 2
      and len(rep_c["summary"]["segments"]) == 3
      and rep_c["summary"]["windows"][0]["end"] == 0.4)
probe = json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_streams", "-of", "json",
     dst_c], capture_output=True, text=True).stdout)
vstream = [x for x in probe["streams"]
           if x["codec_type"] == "video"][0]
check("clips إطارات محفوظة 10",
      int(vstream.get("nb_frames") or 0) == 10,
      str(vstream.get("nb_frames")))


# --- Crossfade حدود نوافذ clips (مرآة عقد التلوين) ---
for bad_xf in (True, "50", -1, 501, float("inf")):
    rejects(f"crossfade {bad_xf!r} رفض",
            {"clips": clips_spec["clips"],
             "crossfade_ms": bad_xf}, "crossfade_ms")
rejects("crossfade بلا clips رفض (قديمة حرفية)",
        {**bright, "crossfade_ms": 50}, "بلا clips")
rejects("crossfade JSON بلا clips رفض",
        json.dumps({**bright, "crossfade_ms": 50}), "بلا clips")
xf_plan = fz.fusion_plan({**clips_spec, "crossfade_ms": 400})
check("crossfade خطة/summary محمولة",
      xf_plan["crossfade_ms"] == 400
      and xf_plan["summary"]["crossfade_ms"] == 400)
dst_x0, rep_x0 = apply("clips-xf0",
                       {**clips_spec, "crossfade_ms": 0})
def framemd5(path):
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:v",
         "-f", "framemd5", "-"], capture_output=True,
        text=True).stdout
check("crossfade صفر = غائب framemd5 حرفي",
      framemd5(dst_x0) == framemd5(dst_c)
      and "overlay=0:0" not in rep_x0["filter_complex"])
dst_xf, rep_xf = apply("clips-xf400",
                       {**clips_spec, "crossfade_ms": 400})
# نافذة a ‏0-0.4 عند 10fps: منحدر إطاران smoothstep بمركز
# الإطار: ألفا .156/.844/.844/.156 بين هوية128 وسطوع192
_raw = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", dst_xf,
     "-vf", "crop=2:2:96:64,format=gray",
     "-f", "rawvideo", "-"], capture_output=True).stdout
_frames = [_raw[i * 4] for i in range(len(_raw) // 4)]
ratios = [round((v - 128) / 64, 3) for v in _frames[:4]]
check("crossfade 400ms نسب smoothstep مقاسة",
      all(abs(r - e) <= 0.06 for r, e in
          zip(ratios, (0.156, 0.844, 0.844, 0.156))),
      str(ratios))
check("crossfade فجوة هوية وصوت copy وsummary",
      abs(_frames[4] - 128) <= 6 and abs(_frames[5] - 128) <= 6
      and rep_xf["audio"] == "copy"
      and rep_xf["summary"]["crossfade_ms"] == 400
      and "crossfade" in rep_xf["note"])
bad_dst = os.path.join(TMP, "clips-xf-bad.mp4")
try:
    fz.apply_fusion(SRC, bad_dst,
                    {**clips_spec, "crossfade_ms": 999})
    check("crossfade تطبيق 999 رفض صفر ناتج", False, "لم يُرفض")
except fz.Reject:
    check("crossfade تطبيق 999 رفض صفر ناتج",
          not os.path.exists(bad_dst))

# --- Crossfade مباشر بين المتجاورين (opt-in) ---
adj_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 0.5, "state": bright},
    {"clip": "b", "start": 0.5, "end": 1.0,
     "state": graph([("Color1", "Color",
                      {"enabled": True, "brightness": 75})])}],
    "crossfade_ms": 400}
for bad_adj in (1, "true", None):
    rejects(f"adjacent {bad_adj!r} غير bool رفض",
            {**adj_spec, "crossfade_adjacent": bad_adj},
            "crossfade_adjacent")
rejects("adjacent بلا crossfade_ms رفض",
        {"clips": adj_spec["clips"],
         "crossfade_adjacent": True}, "بلا")
rejects("adjacent بلا زوج متجاور رفض (فجوة)",
        {**clips_spec, "crossfade_ms": 400,
         "crossfade_adjacent": True}, "متجاورة")
rejects("adjacent بلا clips رفض",
        {**bright, "crossfade_adjacent": True}, "بلا clips")
adj_plan = fz.fusion_plan({**adj_spec,
                           "crossfade_adjacent": True})
check("adjacent خطة/أزواج/summary محمولة",
      adj_plan["crossfade_adjacent"] is True
      and adj_plan["adjacent_pairs"] == [["a", "b"]]
      and adj_plan["summary"]["adjacent_pairs"] == [["a", "b"]])
check("adjacent غائب/False بلا مفاتيح جديدة",
      "crossfade_adjacent" not in fz.fusion_plan(adj_spec)
      and "adjacent_pairs" not in fz.fusion_plan(
          {**adj_spec, "crossfade_adjacent": False})["summary"])
dst_via, rep_via = apply("clips-adj-via", adj_spec)
dst_adj, rep_adj = apply(
    "clips-adj-direct",
    {**adj_spec, "crossfade_adjacent": True})
dst_adjf, _rep_adjf = apply(
    "clips-adj-false",
    {**adj_spec, "crossfade_adjacent": False})
check("adjacent False = غائب framemd5 حرفي",
      framemd5(dst_adjf) == framemd5(dst_via))


def _gray_frames(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path,
         "-vf", "crop=2:2:96:64,format=gray",
         "-f", "rawvideo", "-"], capture_output=True).stdout
    return [raw[i * 4] for i in range(len(raw) // 4)]


_fv, _fa = _gray_frames(dst_via), _gray_frames(dst_adj)
# ساطع192/داكن96 وهوية128: عبر الهوية آخر a ‏139 وأول b ‏123
# (هبوط نحو الهوية)، والمباشر 162/127 حول منتصف الحالتين 144
# بلا مرور بالهوية، والطرفان الخارجيان منحدر هوية كما كانا
check("adjacent حد مباشر مقاس بلا مرور بالهوية",
      abs(_fa[4] - 162) <= 8 and abs(_fa[5] - 127) <= 8
      and abs((_fa[4] + _fa[5]) / 2 - 144) <= 8
      and _fv[4] < 145 and _fv[5] < 130
      and abs(_fa[2] - 192) <= 6 and abs(_fa[7] - 96) <= 6,
      f"via={_fv} adj={_fa}")
check("adjacent أطراف خارجية هوية وsummary/مقاطع وصوت",
      _fa[0] == _fv[0] and _fa[9] == _fv[9]
      and rep_adj["summary"]["crossfade_adjacent"] is True
      and rep_adj["summary"]["adjacent_pairs"] == [["a", "b"]]
      and all(sg.get("adjacent_direct")
              for sg in rep_adj["summary"]["segments"])
      and rep_adj["audio"] == "copy"
      and "المتجاورين" in rep_adj["note"])
dst_id, _rep_id = apply("clips-adj-identity", {
    "clips": [
        {"clip": "a", "start": 0, "end": 0.5, "state": bright},
        {"clip": "b", "start": 0.5, "end": 1.0,
         "state": None}],
    "crossfade_ms": 400, "crossfade_adjacent": True})
_fi = _gray_frames(dst_id)
check("adjacent كليب هوية يشارك بفرع identity",
      _fi[4] > 160 and 140 < _fi[5] < 160
      and abs(_fi[9] - 128) <= 6, str(_fi))
bad_adj_dst = os.path.join(TMP, "clips-adj-bad.mp4")
try:
    fz.apply_fusion(SRC, bad_adj_dst,
                    {**clips_spec, "crossfade_ms": 400,
                     "crossfade_adjacent": True})
    check("adjacent تطبيق بلا زوج رفض صفر ناتج", False,
          "لم يُرفض")
except fz.Reject:
    check("adjacent تطبيق بلا زوج رفض صفر ناتج",
          not os.path.exists(bad_adj_dst))

# --- CLI ---
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "fusion-تصدير.py"),
                    "خطة", "--spec-json", json.dumps(g)],
                   capture_output=True, text=True)
check("CLI خطة applied", r.returncode == 0
      and json.loads(r.stdout)["applied"] is True)
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "fusion-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"enabled":true,"enabled":true}'],
                   capture_output=True, text=True)
check("CLI مكرر خروج 2", r.returncode == 2 and "مكرر" in r.stdout)

print(f"\nالنتيجة: {passed} ناجح، {failed} فاشل، "
      f"المجموع {passed + failed}")
sys.exit(1 if failed else 0)
