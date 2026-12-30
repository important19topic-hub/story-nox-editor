#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات فجوات الاستوديو GAP-1/2/3 — وحدة فقط؛ قبول ElevenLabs
الحقيقي يحتاج مفتاحًا ولا يُدّعى هنا (fake opener موسوم)."""
import importlib.util
import io
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, cond, detail=""):
    print(("ناجح" if cond else "فاشل"), name, detail)
    if not cond:
        FAILS.append(name)


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    af = load("تأطير", "تأطير-ذكي.py")
    el = load("إليفن", "موصل-إليفن-لابس.py")
    vp = load("برهان", "برهان-بصري-بعد-التصدير.py")
    cm = load("ألوان", "مطابقة-ألوان.py")
    tr = load("تفريغ", "تفريغ-وقص.py")
    check("كابشن base مرفوض", not tr.caption_gate({"sentences": []}, "base")["ok"])
    check("كابشن ثقة منخفضة مرفوض", not tr.caption_gate(
        {"sentences": [{"words": [{"prob": 0.2}, {"prob": 0.3}]}]}, "small")["ok"])
    check("كابشن ثقة عالية مقبول", tr.caption_gate(
        {"sentences": [{"words": [{"prob": 0.95}]}]}, "small")["ok"])

    st = af.detector_status()
    check("GAP1 كاشف معلن بلا ادعاء", st["active"] in
          ("mediapipe", "opencv-haar", "motion-subject-numpy"), st["active"])
    check("GAP1 أسماء grep صريحة", all(hasattr(af, n) for n in
          ("smart_crop", "auto_frame", "track_face", "follow_subject")))

    with tempfile.TemporaryDirectory() as td:
        # فيديو شخص متحرك يمين/شمال مولّد للاختبار
        import numpy as np
        from PIL import Image, ImageDraw
        W, H, FPS, SEC = 1280, 720, 24, 4
        src = os.path.join(td, "moving.mp4")
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
             "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", src],
            stdin=subprocess.PIPE)
        for i in range(FPS * SEC):
            cx = 0.5 + 0.3 * math.sin(2 * math.pi * i / FPS / SEC)
            im = Image.new("RGB", (W, H), (18, 18, 28))
            d = ImageDraw.Draw(im)
            px = int(cx * W)
            d.ellipse([px-55, 150, px+55, 260], fill=(220, 180, 150))
            d.rounded_rectangle([px-95, 260, px+95, 620], 40,
                                fill=(160, 30, 40))
            proc.stdin.write(np.asarray(im).tobytes())
        proc.stdin.close(); proc.wait()
        out = os.path.join(td, "vertical.mp4")
        r = af.smart_crop(src, out, seconds=SEC)
        check("GAP1 خرج عمودي 720x1280", r["output_size"] == [720, 1280]
              and os.path.getsize(out) > 10000, str(r["output_size"]))
        check("GAP1 مركز الشخص داخل الحد المعلن",
              r["acceptance_pass"] and r["center_offset_max"] <= 0.18,
              f"max={r['center_offset_max']} mean={r['center_offset_mean']}")
        check("GAP1 مسار ناعم بلا قفز", r["max_step_per_frame"] <= 0.0301,
              str(r["max_step_per_frame"]))
        check("GAP1 بلا اعتماد ذاتي", r["status"] == "pending_human_approval")

        # GAP-3 على نفس الخرج
        srt = os.path.join(td, "c.srt")
        open(srt, "w", encoding="utf-8").write(
            "1\n00:00:00,500 --> 00:00:02,000\nمرحبا\n\n"
            "2\n00:00:02,500 --> 00:00:03,500\nبالعالم\n")
        boxes = os.path.join(td, "b.json")
        json.dump([{"name": "كابشن", "box": [0.1, 0.8, 0.9, 0.95]},
                   {"name": "أيقونة", "box": [0.4, 0.4, 0.6, 0.6]}],
                  open(boxes, "w", encoding="utf-8"))
        rep = vp.visual_proof(out, os.path.join(td, "proof"), srt, boxes)
        check("GAP3 فريمات كل ثانية", rep["frames_extracted"] >= 3,
              str(rep["frames_extracted"]))
        check("GAP3 كونتاكت شيت فعلي", bool(rep["contact_sheet"])
              and os.path.getsize(rep["contact_sheet"]) > 1000)
        check("GAP3 تطابق كابشن مقاس", rep["caption_audio_sync"]["cues"] == 2)
        check("GAP3 تداخل عناصر مقاس",
              rep["element_overlap"]["pairs"] == [])
        check("GAP3 بلا حكم ذاتي", rep["status"] == "pending_human_approval")
        check("GAP3 صيغة خطأ حرفية وعينة 20%",
              all(set(e) == {"ERROR ID","SEVERITY","TIMECODE","FRAME NUMBER",
                  "REGION","ERROR TYPE","VISUAL DESCRIPTION",
                  "PROBABLE CAUSE","RECOMMENDED FIX","STATUS"}
                  for e in rep["errors"]) and len(rep["sample_20pct"]) >= 1)
        # GAP-4 على نفس الخرج
        cout = os.path.join(td, "color.mp4")
        cr = cm.match_colors(out, cout, seconds=SEC)
        check("GAP4 سواد داخل 8-16", cr["checks"]["black_in_8_16"],
              str(cr["after"]["black_point"]))
        check("GAP4 بياض داخل 235-245", cr["checks"]["white_in_235_245"],
              str(cr["after"]["white_point"]))
        check("GAP4 تشبع مخفض وقائمة قبول حرفية",
              cr["checks"]["saturation_step_-15pct_applied"]
              and len(cr["acceptance_checklist"]) == 6)

    # GAP-2: بوابات بلا مفتاح/بلا إذن/سر في إعدادات
    saved = os.environ.pop("ELEVENLABS_API_KEY", None)
    try:
        check("GAP2 حالة بلا مفتاح معلنة",
              el.status()["api_key_present"] is False
              and el.status()["blocker"])
        try:
            el.synthesize("مرحبا", "/tmp/x.mp3", explicit_permission=True)
            check("GAP2 بلا مفتاح يرفض", False)
        except el.ElevenLabsKeyMissing:
            check("GAP2 بلا مفتاح يرفض", True)
        os.environ["ELEVENLABS_API_KEY"] = "test-only-not-real"
        try:
            el.synthesize("مرحبا", "/tmp/x.mp3")
            check("GAP2 بلا إذن صريح يرفض", False)
        except el.PaidPermissionRequired:
            check("GAP2 بلا إذن صريح يرفض", True)
        try:
            el.synthesize("مرحبا", "/tmp/x.mp3", explicit_permission=True,
                          config={"api_key": "x"})
            check("GAP2 _reject_secrets يرفض سرًا في الإعدادات", False)
        except ValueError:
            check("GAP2 _reject_secrets يرفض سرًا في الإعدادات", True)
        # اختبار وحدة بـfake opener موسوم — ليس قبولًا حقيقيًا
        fake_mp3 = b"ID3" + b"\x00" * 5000

        class Resp(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): self.close()
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "fake.mp3")
            r = el.synthesize("مرحبا بالعالم", out,
                              explicit_permission=True,
                              opener=lambda req, timeout=0: Resp(fake_mp3))
            check("GAP2 وحدة: طلب/حفظ سليم (fake موسوم)",
                  r["bytes"] == len(fake_mp3) and r["real_api_call"] is False)
    finally:
        os.environ.pop("ELEVENLABS_API_KEY", None)
        if saved:
            os.environ["ELEVENLABS_API_KEY"] = saved

    print(f"فجوات-الاستوديو: {'فشل ' + str(FAILS) if FAILS else 'الكل ناجح'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
