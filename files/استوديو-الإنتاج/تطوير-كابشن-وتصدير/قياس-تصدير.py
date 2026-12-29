#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس قبل/بعد على نفس العينة ونفس الإعدادات (medium/crf18):
مسار واحد مقابل مقسّم متوازٍ + انقطاع محاكى + إفساد جزء + استئناف."""
import importlib.util, json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "exp", os.path.join(HERE, "وحدة-تصدير.py"))
exp = importlib.util.module_from_spec(spec); spec.loader.exec_module(exp)

SRC = os.path.join(HERE, "قاعدة-نظيفة-0022.mp4")
TRACK = os.path.join(HERE, "مسار-كابشن.mov")
MEAS = os.path.join(HERE, "قياسات")
os.makedirs(MEAS, exist_ok=True)
KW = dict(overlay=TRACK, preset="medium", crf=18, audio="copy")
report = {}

print("== مسار واحد (قبل) ==", flush=True)
report["baseline"] = exp.baseline_single_pass(
    SRC, os.path.join(MEAS, "مسار-واحد.mp4"), **KW)
print(report["baseline"], flush=True)

work = os.path.join(HERE, "أجزاء-تصدير")
shutil.rmtree(work, ignore_errors=True)
final = os.path.join(HERE, "عينة-0022-كابشن-كلمة.mp4")

print("== مقسّم: انقطاع محاكى بعد جزأين ==", flush=True)
job = exp.ChunkedExport(SRC, final, work, chunk_s=6.0, workers=4, **KW)
report["interrupted"] = job.run(fail_after=2)
print(report["interrupted"], flush=True)

# إفساد جزء مكتمل لاختبار كشف البصمة عند الاستئناف
done = report["interrupted"]["encoded_this_run"]
victim = job.chunk_path(done[0])
with open(victim, "ab") as f:
    f.write(b"CORRUPT")
report["corrupted_chunk"] = done[0]
print(f"أُفسد الجزء {done[0]} عمدًا", flush=True)

print("== استئناف ==", flush=True)
job2 = exp.ChunkedExport(SRC, final, work, chunk_s=6.0, workers=4, **KW)
report["resumed"] = job2.run()
print(report["resumed"], flush=True)

print("== استئناف ثانٍ (كل الأجزاء صالحة) ==", flush=True)
report["resume_all_valid"] = job2.run()
print(report["resume_all_valid"], flush=True)

print("== مقسّم كامل نظيف (بعد، للمقارنة العادلة) ==", flush=True)
shutil.rmtree(work)
job3 = exp.ChunkedExport(SRC, final, work, chunk_s=6.0, workers=4, **KW)
report["chunked_full"] = job3.run()
print(report["chunked_full"], flush=True)

report["ssim_chunked_vs_baseline"] = exp.ssim(
    final, os.path.join(MEAS, "مسار-واحد.mp4"))
b, c = report["baseline"], report["chunked_full"]
report["speedup"] = round(b["elapsed_s"] / c["elapsed_s"], 2)
report["size_ratio"] = round(c["out_size"] / b["out_size"], 3)
with open(os.path.join(MEAS, "تقرير-قياس-التصدير.json"), "w",
                       encoding="utf-8") as _f2_file:
    json.dump(report, _f2_file, ensure_ascii=False, indent=1)
print(json.dumps({k: report[k] for k in
                  ("ssim_chunked_vs_baseline", "speedup", "size_ratio")},
                 ensure_ascii=False))
