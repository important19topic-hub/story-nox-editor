#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تطوير الكابشن والتصدير — تشغيل: python3 اختبارات.py"""
import importlib.util, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
def load(name, file):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
cap, exp = load("cap", "كابشن-كلمة.py"), load("exp", "وحدة-تصدير.py")
fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

# --- كلمات 0022
with open(os.path.join(HERE, "كلمات/كلمات-0022-موقوتة.json"),
                   encoding="utf-8") as _json_file:
    d = json.load(_json_file)
words = d["words"]
check("80 كلمة مصححة", len(words) == 80)
check("بدايات رتيبة متزايدة",
      all(words[i]["start"] < words[i + 1]["start"]
          for i in range(len(words) - 1)))
check("كل نهاية بعد بدايتها وداخل المدة",
      all(w["start"] < w["end"] <= 33.41 for w in words))
check("أغلبية التوقيت مباشر من ASR (>=85%)",
      d["meta"]["توقيت_مباشر_من_asr"] >= 0.85 * len(words))
check("المستوفاة معلّمة كلها",
      all(w["source"] in ("asr", "interpolated") for w in words)
      and d["meta"]["مستوفاة_بين_مراسي"]
      == sum(1 for w in words if w["source"] == "interpolated"))
check("عبارة في يوم 23 يناير موزعة لا مضغوطة",
      all(words[i + 1]["start"] - words[i]["start"] >= 0.25
          for i in range(len(words) - 1)
          if words[i]["word"] in ("يوم", "23")))
with open(os.path.join(HERE, "كلمات/كابشن-كلمة-0022.ass"),
           encoding="utf-8") as _f2_file:
    ass = _f2_file.read()
check("ASS فيه وسوم كاراوكي لكل كلمة",
      len(re.findall(r"\\k\d+", ass)) == len(words))
chunks = cap.chunk_words(words)
check("مجموعات عرض <=4 كلمات", all(len(c) <= 4 for c in chunks))

# --- وحدة التصدير على فيديو اصطناعي صغير
tmp = tempfile.mkdtemp(prefix="exp-test-")
src = os.path.join(tmp, "src.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                "-i", "testsrc2=size=320x568:rate=30:duration=7",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=7",
                "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
                "-shortest", src], check=True)
out = os.path.join(tmp, "out.mp4"); work = os.path.join(tmp, "work")
kw = dict(chunk_s=2.0, workers=2, preset="ultrafast", crf=23)
job = exp.ChunkedExport(src, out, work, **kw)
check("تقسيم 7ث/2 = 4 أجزاء", len(job.chunks) == 4)
r1 = job.run(fail_after=1)
check("انقطاع محاكى يوقف قبل الاكتمال",
      r1["interrupted"] and not os.path.exists(out))
victim = job.chunk_path(r1["encoded_this_run"][0])
with open(victim, "ab") as f:
    f.write(b"X")
r2 = exp.ChunkedExport(src, out, work, **kw).run()
check("الاستئناف يعيد ترميز التالف ويكمل",
      r1["encoded_this_run"][0] in r2["encoded_this_run"]
      and os.path.isfile(out))
check("مدة الناتج ~7ث وإطاراته 210",
      abs(r2["out_duration"] - 7) < 0.2 and r2["out_frames"] == 210)
r3 = exp.ChunkedExport(src, out, work, **kw).run()
check("استئناف كامل الصلاحية: صفر ترميز",
      r3["encoded_this_run"] == [] and len(r3["skipped_valid"]) == 4)
job_diff = exp.ChunkedExport(src, out, work, **{**kw, "crf": 20})
check("تغيير CRF يغيّر البصمة (لا إعادة استخدام صامتة)",
      job_diff.fingerprint != job.fingerprint)
r4 = job_diff.run()
check("بصمة جديدة = إعادة ترميز الكل", len(r4["encoded_this_run"]) == 4)
shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{len(fails)} فشل" if fails else "\nكل الاختبارات ناجحة")
sys.exit(1 if fails else 0)
