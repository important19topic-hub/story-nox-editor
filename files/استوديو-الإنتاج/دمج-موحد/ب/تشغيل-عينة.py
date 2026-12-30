#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تشغيل-عينة.py — يولّد عينة الدمج الموحد (ب) من بيانات الاستوديو الحقيقية:
  عينة/تايملاين-موحد.json      مصدر sample بعد التحويل للعقد الموحد
  عينة/روبريك-عينة.json/.txt   قياس فريمات فيديو التفريغ والقص
  عينة/روبريك-سكربت.json/.txt  قياس فريمات عينة الاستوديو (18.8ث)
  عينة/لقطة-الواجهة.png        لقطة مرسومة بـPIL من نفس JSON التايملاين
                                والروبريك وشريط فريمات حقيقي (ليست لقطة
                                متصفح؛ لا Chromium هنا — تُسمّى بصدق)
تشغيل: python3 تشغيل-عينة.py
"""
import importlib.util, json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "عينة")
COLORS = {"caption": (123, 79, 208), "graphics": (14, 116, 144),
          "broll": (232, 106, 16), "video": (43, 108, 176),
          "audio": (47, 158, 68), "sfx": (183, 121, 31), "cut": (201, 42, 42)}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# F4: قدرات التشخيص انتقلت من واجهة-موحدة المتقاعدة إلى وحدة بجانب القانوني
ui = load("تشخيص_مصادر_عينة", os.path.join(
    HERE, "..", "..", "البرنامج-النهائي", "تشخيص-مصادر.py"))
rubric = ui.rubric_mod


FONT_CANDIDATES = [
    os.path.normpath(os.path.join(HERE, "..", "..", "..", "مكتبة-ملحقات-Story-Nox", "04-النصوص-والفونتات", "Cairo", "Cairo-ExtraBold.ttf")),
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
]


def font(size):
    for p in FONT_CANDIDATES:

        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise FileNotFoundError("لا خط عربي متاح للرندر — أوقف بدل تصدير عربي مكسور؛ المرشحات: " + "، ".join(FONT_CANDIDATES))


def frame_strip(video, dur, n=6, w=180):
    thumbs = []
    with tempfile.TemporaryDirectory() as td:
        for i in range(n):
            fp = os.path.join(td, f"{i}.jpg")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss",
                            f"{dur * (i + 0.5) / n:.2f}", "-i", video,
                            "-frames:v", "1", "-vf", f"scale={w}:-2", fp],
                           capture_output=True)
            if os.path.exists(fp):
                thumbs.append(Image.open(fp).convert("RGB"))
    return thumbs


def screenshot(tl, rep, video):
    W, H = 1280, 860
    img = Image.new("RGB", (W, H), (20, 16, 13))
    d = ImageDraw.Draw(img)
    d.text((W - 24, 18), "تايملاين موحد", font=font(30),
           fill=(242, 233, 220), anchor="ra")
    d.text((W - 24, 58),
           f"المخطط الموحد - المدة {tl['duration']} ثانية",
           font=font(18), fill=(185, 168, 143), anchor="ra")
    # شريط فريمات حقيقي
    thumbs = frame_strip(video, rep["duration"])
    x = 24
    for t in thumbs:
        t = t.resize((190, 300))
        img.paste(t, (x, 96)); x += 200
    # مسارات
    y, x0, x1 = 430, 150, W - 24
    pps = (x1 - x0) / tl["duration"]
    for tr in tl["tracks"]:
        d.text((x0 - 12, y + 6), {"broll":"لقطات مساندة"}.get(tr["kind"], tr["label"]), font=font(17),
               fill=(242, 233, 220), anchor="ra")
        d.rounded_rectangle([x0, y, x1, y + 30], 7, fill=(36, 27, 20))
        for c in tr["clips"]:
            a, b = x0 + c["start"] * pps, x0 + c["end"] * pps
            d.rounded_rectangle([a, y + 3, max(a + 10, b), y + 27], 5,
                                fill=COLORS.get(tr["kind"], (120, 120, 120)))
            if b - a > 90:
                d.text(((a + b) / 2, y + 7), "باب" if tr["kind"]=="broll" else c["label"][:28], font=font(13),
                       fill=(255, 255, 255), anchor="ma")
        y += 40
    # روبريك
    y += 8
    d.text((W - 24, y), f"روبريك الفريمات: {rep['overall']} من 10 — {rep['verdict']}",
           font=font(22), fill=(232, 106, 16), anchor="ra")
    y += 38
    for k, v in rep["dimensions"].items():
        d.text((x1, y), f"{k.replace('_',' ')}: {v} من 10", font=font(16),
               fill=(242, 233, 220), anchor="ra")
        d.rounded_rectangle([x0, y + 3, x1 - 190, y + 15], 6, fill=(51, 41, 31))
        if v:
            d.rounded_rectangle([x0, y + 3, x0 + (x1 - 190 - x0) * v / 10, y + 15],
                                6, fill=(232, 106, 16))
        y += 26
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    tl = ui.build_timeline("sample")
    with open(os.path.join(OUT, "تايملاين-موحد.json"), "w", encoding="utf-8") as f:
        json.dump(tl, f, ensure_ascii=False, indent=1)
    for src, name in (("sample", "روبريك-عينة"), ("script", "روبريك-سكربت")):
        rep = ui.measure_rubric(src)
        with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
        with open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(rubric.summary_text(rep) + "\n")
        print(rubric.summary_text(rep), "\n")
    rep = ui.measure_rubric("sample")
    img = screenshot(tl, rep, ui._require_source_file(
        "sample", ui.SOURCES["sample"]["video"]))  # F6
    img.save(os.path.join(OUT, "لقطة-الواجهة.png"))
    print("كُتبت العينة في:", OUT)


if __name__ == "__main__":
    main()
