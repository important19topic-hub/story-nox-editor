#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة دمج-موحد/أ: خام مولّد محليًا + مشروع موحّد بمسار كابشن هرمي
← خط موحّد كامل ← فيديو بكابشن محروق + كونتاكت شيت + تقرير."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "عينة")


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    import sys; sys.modules[name] = mod  # dataclasses تحتاج الوحدة مسجلة
    spec.loader.exec_module(mod)
    return mod


schema = _load("dmj_schema_s", "مخطط-موحد.py")
runner = _load("dmj_runner_s", "مشغّل-موحد.py")
hier = schema.hier


def make_media():
    os.makedirs(SAMPLE, exist_ok=True)
    base = os.path.join(SAMPLE, "خام-عينة.mp4")
    # خلفية داكنة متدرجة متحركة (لا جرافيك ثابت) 6 ثوانٍ عمودي
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "gradients=s=720x1280:c0=0x16223c:c1=0x2c4066:c2=0x0d1424:"
               "c3=0x364e78:speed=0.02:d=6:r=24",
         "-f", "lavfi", "-i", "sine=frequency=165:sample_rate=48000:d=6",
         "-filter:a", "tremolo=f=2:d=0.6,volume=3.0",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-shortest", base], check=True, timeout=300)
    card = os.path.join(SAMPLE, "بطاقة-باب.png")
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (360, 480), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([30, 20, 330, 460], 18, fill=(38, 26, 18, 235),
                        outline=(150, 105, 60, 255), width=6)
    d.ellipse([272, 232, 300, 260], fill=(210, 170, 90, 255))  # مقبض
    img.save(card)
    return base, card


def build_project():
    tl = hier.Timeline(width=720, height=1280, fps=24, tracks=[
        hier.Track("رئيسي", "video", 0, [hier.Clip(
            id="خام-1", kind="video", source="خام-عينة.mp4",
            timeline_start=0.0, source_in=0.0, source_out=6.0, duration=6.0)]),
        hier.Track("تراكب", "video", 10, [hier.Clip(
            id="باب", kind="image", source="بطاقة-باب.png",
            timeline_start=0.4, duration=5.2, scale=0.62, opacity=0.96)]),
        hier.Track("كابشن", "caption", 20, [
            hier.Clip(id="ك1", kind="text", text="لا تفتح **الباب**",
                      timeline_start=0.3, duration=1.8),
            hier.Clip(id="ك2", kind="text", text="**الطرقة** لا ترد",
                      timeline_start=2.3, duration=1.8),
            hier.Clip(id="ك3", kind="text", text="الصوت يعرف **اسمك**",
                      timeline_start=4.3, duration=1.6),
        ]),
    ])
    return schema.UnifiedProject(
        name="عينة-دمج-موحد-أ", timeline=tl, style="horror_cold",
        captions={"font_scale": 1.0},
        edit_requests=[{"text": "راجع توقيت كلمة الباب", "at_seconds": 0.3,
                        "target": "caption", "status": "open"}],
        provenance={"converted_from": "sample", "warnings": []})


def contact_sheet(video, out):
    frames = []
    for i, t in enumerate((1.2, 3.2, 5.1)):
        png = os.path.join(SAMPLE, f"_إطار-{i}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t),
                        "-i", video, "-frames:v", "1", png],
                       check=True, timeout=120)
        frames.append(png)
    from PIL import Image
    imgs = [Image.open(p).resize((360, 640)) for p in frames]
    sheet = Image.new("RGB", (360 * 3, 640), "black")
    for i, im in enumerate(imgs):
        sheet.paste(im, (360 * i, 0))
    sheet.save(out, quality=88)
    for p in frames:
        os.remove(p)
    return out


if __name__ == "__main__":
    make_media()
    project = build_project()
    project_path = os.path.join(SAMPLE, "مشروع-موحد-عينة.json")
    project.save(project_path)
    report = runner.run_project(project, SAMPLE, base_dir=SAMPLE)
    sheet = contact_sheet(report["final"],
                          os.path.join(SAMPLE, "كونتاكت-كابشن-هرمي.jpg"))
    print(json.dumps({"project": project_path, "final": report["final"],
                      "contact": sheet, "pipeline_ok": report["pipeline_ok"],
                      "proof": report["gates"]["proof"],
                      "zone_diff": report["burn"]["zone_diff"],
                      "quality": report["gates"]["quality_gate_b"].get("حكم")},
                     ensure_ascii=False, indent=2, default=str))
