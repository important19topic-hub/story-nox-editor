#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import hashlib, importlib.util, os, stat, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "intake_mod", os.path.join(HERE, "استلام-وتجهيز-فيديو.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
SAMPLE = os.path.join(HERE, "عينة", "خام-صغير.mp4")
passed = failed = 0
def check(name, cond):
    global passed, failed
    print(("✓ " if cond else "✗ ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

before = sha(SAMPLE)
ok, reasons, info = m.validate_raw(SAMPLE, "long")
check("عينة قائمة مقبولة بصوت وأبعاد وبصمة", ok and info["sha256"] == before
      and info["audio_codec"] and info["width"] == 720)
check("ملف غير موجود مرفوض بسبب مسمى", not m.validate_raw("/لا/يوجد.mp4")[0])
check("عنوان شورت برقم جزء مرفوض",
      not m.validate_raw(SAMPLE, "short", "القصة الجزء 2")[0])
check("عنوان شورت برعب سعودي مرفوض",
      not m.validate_raw(SAMPLE, "short", "رعب سعودي")[0])
with tempfile.TemporaryDirectory() as td:
    noaudio = os.path.join(td, "بلا-صوت.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=black:s=720x1280:r=24:d=3",
                    "-c:v", "libx264", noaudio], check=True)
    ok2, reasons2, _ = m.validate_raw(noaudio, "long")
    check("بلا صوت مرفوض صراحة", not ok2 and any("صوت" in r for r in reasons2))
    bad = os.path.join(td, "خام.txt"); open(bad, "w").write("x")
    check("صيغة غير مقبولة مرفوضة", not m.validate_raw(bad)[0])
    r = m.intake(SAMPLE, "long", "قصة اختبار", root=td)
    check("استلام طويل يبني الهيكل والمانيفست", r["ok"] and all(
        os.path.isdir(os.path.join(r["folder"], d)) for d in m.DIRS)
        and os.path.isfile(os.path.join(r["folder"], "manifest.json")))
    copy = os.path.join(r["folder"], r["manifest"]["original_copy"])
    check("نسخة الأصل مطابقة وللقراءة فقط",
          sha(copy) == before and not (os.stat(copy).st_mode & stat.S_IWUSR))
    check("استلام مكرر لا يستبدل الموجود",
          not m.intake(SAMPLE, "long", "قصة اختبار", root=td)["ok"])
    dry = m.dry_run(SAMPLE, os.path.join(td, "dry"))
    check("dry-run المسارين بفريم إثبات وبلا ادعاء خام حقيقي",
          dry["ok"] and dry["real_raw_verified"] is False
          and dry["paths"]["long"]["steps"] == 13
          and dry["paths"]["short"]["steps"] == 9)
check("بوابات اعتماد في الطويل: قص وB-roll ونشر",
      {"cut_proposal", "graphics", "youtube_outputs"} <=
      {s["id"] for s in m.pipeline_plan("long") if s["approval_gate"]})
check("بوابات اعتماد في الشورت: لحظة وغلاف ونشر",
      {"moment", "cover_title", "short_outputs"} <=
      {s["id"] for s in m.pipeline_plan("short") if s["approval_gate"]})
check("الأصل لم يُمس", sha(SAMPLE) == before)
print(f"المجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
