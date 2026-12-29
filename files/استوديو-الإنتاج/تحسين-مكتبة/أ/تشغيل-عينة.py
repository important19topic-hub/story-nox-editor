#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة إثبات: 5 كليبات على 3 مسارات بتداخل وz-order، رندر فعلي،
سجل تكرارات (فشل موثق ثم نجاح)، وتقرير موصلات. مصادر مولدة محليًا."""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "عينات")


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # لازم قبل exec: dataclass يقرأ sys.modules
    spec.loader.exec_module(mod)
    return mod


model = load("model", "نموذج-متعدد-المسارات.py")
conn = load("conn", "طبقة-موصلات.py")
ilog = load("ilog", "سجل-تكرارات.py")


def gen_sources():
    os.makedirs(SAMPLES, exist_ok=True)
    jobs = [
        ("أساس.mp4", ["-f", "lavfi", "-i", "color=c=0x10202e:s=360x640:r=24:d=6",
                       "-f", "lavfi", "-i", "sine=frequency=220:d=6",
                       "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac"]),
        ("تراكب.mp4", ["-f", "lavfi", "-i", "color=c=0x8e1f1f:s=360x640:r=24:d=4",
                       "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p"]),
        ("صوت.wav", ["-f", "lavfi", "-i", "sine=frequency=440:d=5", "-c:a", "pcm_s16le"]),
        ("بطاقة.png", ["-f", "lavfi", "-i", "color=c=0xd8c98a:s=300x120:d=0.1",
                       "-frames:v", "1"]),
    ]
    for name, args in jobs:
        dst = os.path.join(SAMPLES, name)
        if not os.path.isfile(dst):
            subprocess.run(["ffmpeg", "-y", "-v", "error", *args, dst],
                           check=True, timeout=120)


def build_project():
    C, T = model.Clip, model.Track
    return model.Project(
        name="عينة-5كليبات-3مسارات",
        timeline=model.Timeline(width=360, height=640, fps=24, tracks=[
            T("رئيسي", "video", 0, clips=[
                C("أساس-1", "video", "أساس.mp4", timeline_start=0.0,
                  source_in=0.0, source_out=3.0),
                C("أساس-2", "video", "أساس.mp4", timeline_start=2.5,
                  source_in=3.0, source_out=6.0)]),          # تداخل 0.5ث داخل المسار
            T("تراكب", "video", 10, clips=[
                C("أحمر", "video", "تراكب.mp4", timeline_start=1.0,
                  source_in=0.0, source_out=2.0, scale=0.6, opacity=0.85),
                C("بطاقة", "image", "بطاقة.png", timeline_start=3.5,
                  duration=1.5, scale=0.8)]),                # فوق الرئيسي بـz
            T("صوت", "audio", 0, clips=[
                C("نغمة", "audio", "صوت.wav", timeline_start=0.5,
                  source_in=0.0, source_out=4.5, gain_db=-12.0)]),
        ]))


def main():
    gen_sources()
    project = build_project()
    errors = project.validate()
    assert not errors, errors
    proj_path = os.path.join(SAMPLES, "مشروع-5كليبات-3مسارات.json")
    project.save(proj_path)
    # round-trip دقيق: المحمَّل يساوي المحفوظ بايتًا بمعناه
    loaded = model.Project.load(proj_path)
    assert loaded.to_dict() == project.to_dict(), "JSON round-trip غير دقيق"

    out = os.path.join(SAMPLES, "رندر-متعدد-المسارات.mp4")
    proof = model.render(loaded, out, base_dir=SAMPLES)
    proof["overlaps_main_track"] = loaded.timeline.tracks[0].overlaps()
    proof["clips_at_1.5s"] = [c.id for _, c in loaded.timeline.clips_at(1.5)]
    with open(os.path.join(SAMPLES, "proof-الرندر.json"), "w", encoding="utf-8") as f:
        json.dump(proof, f, ensure_ascii=False, indent=2)

    # سجل تكرارات: تكرار بمعيار خاطئ عمدًا (يوثَّق فشله) ثم المعيار الصحيح
    log_path = os.path.join(SAMPLES, "سجل-التكرارات.jsonl")
    if os.path.exists(log_path):
        os.remove(log_path)
    log = ilog.IterationLog(log_path)
    log.record("معيار-مدة-خاطئ", out,
               ilog.Criteria(duration_s=9.0, width=360, height=640),
               note="فشل متوقع: يثبت أن السجل يحتفظ بالفشل ولا يجمّله")
    log.record("معيار-صحيح", out,
               ilog.Criteria(duration_s=proof["expected_duration_s"],
                             width=360, height=640),
               note="نفس الناتج بمعايير المشروع الحقيقية")
    comparison = log.compare(1, 2)

    reg = conn.default_registry()
    report = {"describe": reg.describe_all(),
              "probe_ok": reg.execute("probe", {"path": out}).to_dict(),
              "probe_missing": reg.execute(
                  "probe", {"path": os.path.join(SAMPLES, "لا-يوجد.mp4")}).to_dict(),
              "paid_blocked": reg.execute(
                  "video_generation", {"role": "video_generation"}).to_dict(),
              "iteration_summary": log.summary(), "comparison": comparison}
    with open(os.path.join(SAMPLES, "تقرير-الموصلات-والتكرارات.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps({"proof": proof, "iterations": log.summary(),
                      "probe_ok": report["probe_ok"]["ok"],
                      "paid_blocked_mode": report["paid_blocked"]["failure_mode"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
