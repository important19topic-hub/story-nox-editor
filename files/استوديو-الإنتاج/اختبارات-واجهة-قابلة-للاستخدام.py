#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""واجهة قابلة للاستخدام: تايملاين ظاهر + معاينة من الكليبات +
إصلاح el + زوم Inspector يكتب zoom في المشروع."""
import importlib.util, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "أدوات_مشتركة", os.path.join(HERE, "أدوات-مشتركة.py"))
_shared = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_shared)
read_json = _shared.read_json
fails = []
def check(name, cond, detail=""):
    print(("[ناجح] " if cond else "[فاشل] ") + name + (f" — {detail}" if detail else ""))
    if not cond: fails.append(name)

src = open(os.path.join(HERE, "البرنامج-النهائي", "برنامج.py"),
           encoding="utf-8").read()

# 3) محرر الكي فريم يعرّف el قبل استعمالها داخل نطاقه
kf = src.split("_KEYFRAME_JS = ", 1)[1].split("var host=el(", 1)[0]
check("محرر الكي فريم يعرّف el محليًا",
      "function el(id)" in kf or "var el=" in kf)

# 2) المعاينة من الكليبات قبل التصدير
check("نقطة معاينة من الكليبات /media/preview.mp4",
      "/media/preview.mp4" in src and "def preview_path" in src)
check("load يعرض المعاينة بلا تصدير نهائي",
      "المعاينة: من كليبات التايملاين" in src)

# 1) CSS تثبيت التايملاين والمعاينة داخل الشاشة
check("CSS واجهة قابلة للاستخدام موجود",
      "__USABLE_UI__" in src and "#rzTimelineDock{" in src
      and "show-program" in src.split("__USABLE_UI__", 1)[1][:4000])

# 4) زوم Inspector 100..300 ويكتب clip_zoom
check("منزلق زوم Inspector 100..300",
      "sliderRow('Zoom','rzZoom',100,300,100)" in src)
check("زوم Inspector يرسل clip_zoom",
      "clip_zoom" in src and "op:'clip_zoom'" in src.replace('"', "'"))

# سلوك فعلي: timeline_view يعرض zoom، وedit clip_zoom يكتب ويتراجع
spec = importlib.util.spec_from_file_location(
    "prog_usable", os.path.join(HERE, "البرنامج-النهائي", "برنامج.py"))
prog = importlib.util.module_from_spec(spec); sys.modules["prog_usable"] = prog
spec.loader.exec_module(prog)

with tempfile.TemporaryDirectory() as td:
    media = os.path.join(td, "سلطان.mp4")
    with open(media, "wb") as f: f.write(b"\0" * 64)
    proj = {"schema": "story-nox-unified/2", "name": "اختبار-واجهة",
            "timeline": {"width": 1280, "height": 720, "fps": 30, "tracks": [
                {"id": "فيديو", "kind": "video", "z_order": 0, "muted": False,
                 "hidden": False, "clips": [
                     {"id": "c1", "kind": "video", "source": "سلطان.mp4",
                      "timeline_start": 0.0, "source_in": 0.0,
                      "source_out": 5.0, "duration": None, "text": "",
                      "opacity": 1.0, "gain_db": 0.0, "scale": 1.0,
                      "zoom": 1.0}]}]},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": {}, "edit_requests": [], "approvals": {},
            "provenance": {}}
    ppath = os.path.join(td, "project.json")
    with open(ppath, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False)
    state = prog.UiState(ppath, td, td)
    view = state.timeline(validation_errors=[])
    clip = view["tracks"][0]["clips"][0]
    check("timeline_view يعرض zoom/scale",
          clip.get("zoom") == 1.0 and clip.get("scale") == 1.0, str(clip.get("zoom")))
    try:
        out = state.edit({"op": "clip_zoom", "clip_id": "c1", "zoom": 1.3})
        msg = ""
    except Exception as e:
        out, msg = {}, str(e)
    saved = read_json(ppath)
    check("clip_zoom يكتب zoom=1.3 في project.json",
          saved["timeline"]["tracks"][0]["clips"][0].get("zoom") == 1.3,
          msg or str(saved["timeline"]["tracks"][0]["clips"][0].get("zoom")))
    try:
        state.edit({"op": "clip_zoom", "clip_id": "c1", "zoom": 3.5}); msg = ""
    except ValueError as e:
        msg = str(e)
    check("clip_zoom خارج 1..3 مرفوض برسالة واضحة", "zoom" in msg, msg[:100])
    state.edit({"op": "undo"})
    saved = read_json(ppath)
    check("التراجع يعيد zoom=1",
          saved["timeline"]["tracks"][0]["clips"][0].get("zoom") == 1.0)

print("المجموع:", "الكل ناجح" if not fails else f"{len(fails)} فاشل")
sys.exit(1 if fails else 0)
