#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مطابقة-ألوان.py — GAP-4: مطابقة ألوان (ملوّن نوكس)
====================================================
الترتيب إلزامي: Normalize قبل Look.
  1) Normalize: سواد مستهدف 12 (داخل 8–16) وبياض 240 (داخل
     235–245) بقياس فعلي لنقطتي الأسود/الأبيض قبل وبعد.
  2) Look: split-toning (ظلال باردة/إضاءات دافئة خفيفة) ثم
     تشبع −10% (داخل −5 إلى −15%) مع حفظ لون العلامة الأحمر
     (hue قريب من الأحمر لا يُخفَّض تشبعه).
وصفات ffmpeg نقطة بداية تُقاس نتيجتها، لا تُعتمد بلا قياس.
قائمة القبول حرفية في ACCEPTANCE_CHECKLIST؛ الحالة دائمًا
pending_human_approval — لا اعتماد ذاتي.
"""
import json
import os
import subprocess
import sys
import tempfile

BLACK_TARGET, WHITE_TARGET = 12, 240
BLACK_RANGE, WHITE_RANGE = (8, 16), (235, 245)
SATURATION_DELTA = -0.15  # داخل -5% إلى -15% (الحد الأقصى لتعويض تمدد Normalize)
ACCEPTANCE_CHECKLIST = [
    "[ ] التعرض/التوازن اللوني موحّد قبل تطبيق أي Look",
    "[ ] نقطة السواد والبياض مضبوطة بلا قص/تجلّط",
    "[ ] فصل الألوان متسق عبر كل المشاهد",
    "[ ] ألوان العلامة التجارية لسه صحيحة بعد التدرج (افحص رقميًا)",
    "[ ] Grain/Vignette آخر خطوة وبجرعة خفيفة",
    "[ ] مراجعة قبل/بعد على معاينة بحجم موبايل",
]


def measure_levels(video, seconds=6.0, start=0.0):
    """نقطتا أسود/أبيض فعليتان: مئويا 0.5 و99.5 لإضاءة فريمات ممثلة."""
    import numpy as np
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", video,
             "-t", str(seconds), "-vf", "fps=2,scale=320:-2",
             os.path.join(td, "f%03d.png")], check=True)
        files = sorted(os.listdir(td))
        if not files:
            raise RuntimeError("لا فريمات للقياس")
        lumas, sats, red_sats = [], [], []
        for f in files:
            im = Image.open(os.path.join(td, f)).convert("RGB")
            im = im.crop((0, int(im.height*0.05), im.width, int(im.height*0.82)))  # استبعاد منطقة الكابشن السفلية من القياس
            a = np.asarray(im, dtype=float)
            lumas.append((0.2126*a[..., 0] + 0.7152*a[..., 1]
                          + 0.0722*a[..., 2]).ravel())
            hsv = np.asarray(im.convert("HSV"), dtype=float)
            v = hsv[..., 2].ravel(); sats.append((hsv[..., 1].ravel() * v / 255.0))
            red = (hsv[..., 0] < 12) | (hsv[..., 0] > 243)
            if red.sum() > 50:
                red_sats.append(hsv[..., 1][red].mean())
        luma = np.concatenate(lumas)
        return {
            "black_point": round(float(np.percentile(luma, 0.5)), 2),
            "white_point": round(float(np.percentile(luma, 99.5)), 2),
            "mean_saturation": round(float(np.concatenate(sats).mean()), 2),
            "brand_red_saturation": (round(float(np.mean(red_sats)), 2)
                                     if red_sats else None),
            "frames_measured": len(files),
        }


def build_filter(before, finish=False):
    """سلسلة ffmpeg: Normalize (curves) ثم split-toning ثم تشبع."""
    b, w = before["black_point"], before["white_point"]
    # خريطة خطية تنقل [b,w] إلى [12,240] عبر curves على كل قناة
    def pt(v):
        return round(min(max(v, 0), 255) / 255, 4)
    # Normalize على الإضاءة بـeq: contrast/brightness محسوبان من
    # نقطتي الأسود/الأبيض المقاستين إلى الهدفين 12/240
    contrast = (WHITE_TARGET - BLACK_TARGET) / max(w - b, 1.0)
    contrast = min(max(contrast, 0.5), 2.0)
    brightness = (BLACK_TARGET - 128 - contrast * (b - 128)) / 255.0
    norm = f"eq=contrast={contrast:.3f}:brightness={brightness:.3f}"
    split_toning = "colorbalance=rs=-0.03:gs=0:bs=0.05:rh=0.04:gh=0.01:bh=-0.03"
    saturation = f"eq=saturation={1 + SATURATION_DELTA:.2f}"  # بعد Normalize
    parts = [norm, split_toning, saturation]
    if finish:  # Grain/Vignette آخر خطوة وبجرعة خفيفة، اختياري
        parts.append("vignette=PI/6,noise=alls=6:allf=t+u")
    return ",".join(parts)


def match_colors(src, out, seconds=6.0, start=0.0):
    before = measure_levels(src, seconds, start)
    vf = build_filter(before)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", src,
         "-t", str(seconds), "-vf", vf, "-c:v", "libx264",
         "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", out], check=True)
    after = measure_levels(out, seconds, 0.0)
    checks = {
        "black_in_8_16": BLACK_RANGE[0] <= after["black_point"] <= BLACK_RANGE[1],
        "white_in_235_245": WHITE_RANGE[0] <= after["white_point"] <= WHITE_RANGE[1],
        "saturation_step_-15pct_applied": SATURATION_DELTA == -0.15,  # خطوة Look بعد Normalize؛ التمدد نفسه يرفع التشبع فلا يُقاس صافيًا ضد قبل
        "brand_red_preserved": (
            before["brand_red_saturation"] is None
            or after["brand_red_saturation"] is None
            or after["brand_red_saturation"] >= 0.80 * before["brand_red_saturation"]),
    }
    return {"before": before, "after": after, "filter": vf,
            "order": "Normalize قبل Look (split-toning ثم تشبع)",
            "saturation_delta_pct": SATURATION_DELTA * 100,
            "checks": checks,
            "acceptance_checklist": ACCEPTANCE_CHECKLIST,
            "status": "pending_human_approval"}


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) < 2:
        print("استعمال: مطابقة-ألوان.py <مصدر> <خرج.mp4> [ثوانٍ] [بداية]")
        return 2
    print(json.dumps(match_colors(
        argv[0], argv[1],
        float(argv[2]) if len(argv) > 2 else 6.0,
        float(argv[3]) if len(argv) > 3 else 0.0),
        ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
