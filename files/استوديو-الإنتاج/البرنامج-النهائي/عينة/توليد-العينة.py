#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يولّد مشروعًا صغيرًا (4 ثوانٍ) لاختبار البرنامج النهائي محليًا:
خام متدرج متحرك بصوت + بطاقة صورة + مشروع موحّد بمسارات فيديو/تراكب/كابشن.
لا أصول خارجية، لا مدفوع. التشغيل: python3 توليد-العينة.py"""
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "gradients=s=720x1280:c0=0x16223c:c1=0x2c4066:c2=0x0d1424:"
               "speed=0.02:d=4:r=24",
         "-f", "lavfi", "-i", "sine=frequency=165:sample_rate=48000:d=4",
         "-filter:a", "tremolo=f=2:d=0.6,volume=3.0",
         "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-ar", "48000", "-shortest",
         os.path.join(HERE, "خام-صغير.mp4")], check=True)
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (440, 300), (20, 16, 28, 235))
    d = ImageDraw.Draw(img)
    d.rectangle([150, 40, 290, 300], outline=(232, 106, 16), width=6)
    d.ellipse([262, 165, 278, 181], fill=(255, 212, 59))
    img.save(os.path.join(HERE, "بطاقة-باب.png"))
    project = {
        "schema": "story-nox-unified/2",
        "name": "عينة-البرنامج-النهائي",
        "timeline": {"width": 720, "height": 1280, "fps": 24, "tracks": [
            {"id": "رئيسي", "kind": "video", "z_order": 0, "muted": False,
             "hidden": False, "clips": [
                 {"id": "خام-1", "kind": "video", "source": "خام-صغير.mp4",
                  "timeline_start": 0.0, "source_in": 0.0, "source_out": 4.0,
                  "duration": 4.0, "text": "", "opacity": 1.0,
                  "gain_db": 0.0, "scale": 1.0}]},
            {"id": "تراكب", "kind": "video", "z_order": 10, "muted": False,
             "hidden": False, "clips": [
                 {"id": "باب", "kind": "image", "source": "بطاقة-باب.png",
                  "timeline_start": 0.3, "source_in": 0.0, "source_out": None,
                  "duration": 3.4, "text": "", "opacity": 0.96,
                  "gain_db": 0.0, "scale": 0.62}]},
            {"id": "كابشن", "kind": "caption", "z_order": 20, "muted": False,
             "hidden": False, "clips": [
                 {"id": "ك1", "kind": "text", "source": "",
                  "timeline_start": 0.2, "source_in": 0.0, "source_out": None,
                  "duration": 1.7, "text": "لا تفتح **الباب**",
                  "opacity": 1.0, "gain_db": 0.0, "scale": 1.0},
                 {"id": "ك2", "kind": "text", "source": "",
                  "timeline_start": 2.1, "source_in": 0.0, "source_out": None,
                  "duration": 1.7, "text": "**الطرقة** تعرف اسمك",
                  "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}]},
        ]},
        "style": "horror_cold", "captions": {"font_scale": 1.0}, "audio": {},
        "export": {"targets": ["draft"],
                   "color_declared_source": "rec709",
                   "color_declaration_note": "عينة مولدة محليًا بلا وسوم؛ تصريح صريح لا افتراض صامت (Q1)"},
        "notes": [], "broll": [],
        "house_spec": {},
        "edit_requests": [{"text": "راجع توقيت كلمة الباب", "at_seconds": 0.2,
                           "target": "caption", "status": "open"}],
        "approvals": {}, "provenance": {"converted_from": "final-sample"},
    }
    path = os.path.join(HERE, "مشروع-صغير.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False, indent=1)
    print(path)


if __name__ == "__main__":
    main()
