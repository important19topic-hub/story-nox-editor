#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الخطوة 2 — zoom حقيقي 1..3 على الكليب: عقد + فتح + تصدير فعلي."""
import importlib.util, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
fails = []
def check(name, cond, detail=""):
    print(("[ناجح] " if cond else "[فاشل] ") + name + (f" — {detail}" if detail else ""))
    if not cond: fails.append(name)

spec = importlib.util.spec_from_file_location(
    "schema_step2", os.path.join(HERE, "دمج-موحد", "أ", "مخطط-موحد.py"))
schema = importlib.util.module_from_spec(spec); sys.modules["schema_step2"] = schema
spec.loader.exec_module(schema)
hier = schema.hier

def project_dict(clip_extra=None, drop_zoom=True):
    clip = {"id": "c1", "kind": "video", "source": "خام/سلطان.mp4",
            "timeline_start": 0.0, "source_in": 2.0, "source_out": 7.0,
            "duration": None, "text": "", "opacity": 1.0,
            "gain_db": 0.0, "scale": 1.0}
    if not drop_zoom:
        clip["zoom"] = 1.0
    clip.update(clip_extra or {})
    return {"schema": "story-nox-unified/2", "name": "اختبار-zoom",
            "timeline": {"width": 1280, "height": 720, "fps": 30, "tracks": [
                {"id": "فيديو", "kind": "video", "z_order": 0, "muted": False,
                 "hidden": False, "clips": [clip]}]},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": {}, "edit_requests": [], "approvals": {},
            "provenance": {}}

# 1) مشروع قديم بلا zoom يفتح كما هو والافتراضي 1
old = schema.UnifiedProject.from_dict(project_dict())
check("مشروع قديم بلا zoom يفتح", old is not None)
check("zoom الافتراضي 1", getattr(old.timeline.tracks[0].clips[0], "zoom", None) == 1.0,
      str(getattr(old.timeline.tracks[0].clips[0], "zoom", "غير موجود")))

# 2) ذهاب وعودة يحفظ zoom
d = project_dict({"zoom": 1.3}, drop_zoom=False)
loaded = schema.UnifiedProject.from_dict(json.loads(json.dumps(d)))
check("zoom=1.3 محفوظ ذهابًا وعودة",
      loaded.to_dict()["timeline"]["tracks"][0]["clips"][0].get("zoom") == 1.3,
      str(loaded.to_dict()["timeline"]["tracks"][0]["clips"][0].get("zoom")))

# 3) قيم خارج المدى خطأ واضح عند الفتح (لا قبول صامت)
for label, extra in [("zoom=0.5", {"zoom": 0.5}), ("zoom=3.5", {"zoom": 3.5}),
                     ("zoom=0", {"zoom": 0}), ("scale=-2", {"scale": -2}),
                     ("scale=0", {"scale": 0}), ("scale=1.5", {"scale": 1.5})]:
    bad = project_dict(extra, drop_zoom=False)
    try:
        schema.UnifiedProject.from_dict(bad); msg = ""
    except ValueError as e:
        msg = str(e)
    check(f"{label} يُرفض عند الفتح برسالة واضحة",
          bool(msg) and ("zoom" in msg or "scale" in msg), msg[:120])

# حدود المدى مقبولة
for z in (1, 3):
    ok = schema.UnifiedProject.from_dict(project_dict({"zoom": z}, drop_zoom=False))
    check(f"zoom={z} مقبول", ok.timeline.tracks[0].clips[0].zoom == z)

# 4) وثيقة العقد محدّثة بـzoom
contract = open(os.path.join(HERE, "عقد-المشروع-الموحد.txt"), encoding="utf-8").read()
check("وثيقة العقد تذكر zoom ومداه", "zoom" in contract and "1..3" in contract)

# 5) التصدير يطبق zoom فعلًا من project.json: أبعاد نفسها ومحتوى مكبّر من المنتصف
with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "مصدر.mp4")
    # أسود بمربع أبيض مركزي 40x40: zoom=2 يجب أن يضاعف عرضه في الناتج
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=black:s=320x240:r=10:d=1",
                    "-vf", "drawbox=x=140:y=100:w=40:h=40:color=white:t=fill",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", src],
                   check=True, timeout=120)

    def export(zoom, scale, name):
        proj = schema.UnifiedProject(
            name=name,
            timeline=hier.Timeline(width=320, height=240, fps=10, tracks=[
                hier.Track(id="فيديو", kind="video", z_order=0, clips=[
                    hier.Clip(id="c1", kind="video", source=src,
                              timeline_start=0.0, source_in=0.0,
                              source_out=1.0, scale=scale,
                              **({"zoom": zoom} if hasattr(hier.Clip, "__dataclass_fields__")
                                 and "zoom" in hier.Clip.__dataclass_fields__ else {}))])]))
        ppath = os.path.join(td, name + ".json"); proj.save(ppath)
        reopened = schema.UnifiedProject.load(ppath)  # من project.json فقط
        out = os.path.join(td, name + ".mp4")
        hier.render(hier.Project(name=name, timeline=reopened.timeline), out,
                    base_dir=td)
        return out

    def probe_dims(path):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", path],
                           capture_output=True, text=True, timeout=60)
        return r.stdout.strip()

    def white_count(path):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                            "-vf", "select='eq(n\\,5)',format=gray",
                            "-frames:v", "1", "-f", "rawvideo", "-"],
                           capture_output=True, timeout=60)
        return sum(1 for b in r.stdout if b > 200)

    out1 = export(1.0, 1.0, "zoom1")
    out2 = export(2.0, 1.0, "zoom2")
    out3 = export(2.0, 0.5, "zoom2-scale05")
    check("أبعاد الناتج نفسها مع zoom=2", probe_dims(out2) == "320,240",
          probe_dims(out2))
    w1, w2 = white_count(out1), white_count(out2)
    check("المحتوى مكبّر من المنتصف (أبيض zoom2 ≈ 4× zoom1)",
          w1 > 0 and 3.0 < w2 / w1 < 5.0, f"zoom1={w1} zoom2={w2}")
    check("zoom+scale معًا: أبعاد الإطار ثابتة", probe_dims(out3) == "320,240",
          probe_dims(out3))
    w3 = white_count(out3)
    # scale=0.5 يصغّر الكليب للنصف وzoom=2 يكبّر محتواه: الأبيض ≈ مثل zoom1
    check("zoom+scale معًا يعملان (أبيض ≈ zoom1)",
          w1 > 0 and 0.6 < w3 / w1 < 1.6, f"zoom1={w1} zoom2+scale0.5={w3}")

print("المجموع:", "الكل ناجح" if not fails else f"{len(fails)} فاشل: {fails}")
sys.exit(1 if fails else 0)
