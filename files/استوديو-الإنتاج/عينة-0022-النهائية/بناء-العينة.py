#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة 0022 النهائية: مقطع حقيقي من النسخة النظيفة (الأصل لا يُعدَّل).
المقاطع من 0022-clean-assembly.mp4 (720x1280): 0-3.25 + 3.65-11.13 + 14.72-37.39
= حذف صمت إضافي 0.4ث (3.25-3.65) وحذف جملة الاشتراك (11.13-14.72). المدة 33.40ث.
الكابشن/العنوان PNG مرسوم بـPIL+raqm بفونت Almarai ExtraBold من مكتبة الملحقات
(حرق ASS عبر libass فقد حروفًا ب/و في جولة 1 — موثق في التقرير).
لا موسيقى ولا هواء مستمر؛ Foley/Hit خفيف من المكتبة المرخصة عند الوقفات فقط."""
import subprocess, sys, os, textwrap
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
GOAL = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(GOAL, "hidden_files/0022-clean/0022-clean-assembly.mp4")
LIB = os.path.join(GOAL, "files/مكتبة-ملحقات-Story-Nox")
BROLL = os.path.join(LIB, "03-الصور-وB-roll/فيديو-B-roll/غابة-ضباب-عمودي_pexels-30762716.mp4")
HIT = os.path.join(LIB, "01-الصوت/hits/hit-soft-heavy-01.ogg")
SWISH = os.path.join(LIB, "01-الصوت/whooshes/swish-short-01.wav")
STEP = os.path.join(LIB, "01-الصوت/footsteps/footstep-grass-01.ogg")
HEART = os.path.join(LIB, "01-الصوت/hits/heartbeat-slow-01.wav")
FONTFILE = os.path.join(LIB, "04-النصوص-والفونتات/Almarai/Almarai-ExtraBold.ttf")
W, H = 720, 1280

# (بداية, نهاية, نص, أحمر؟) من قرارات-القص-0022 بعد إزاحة القصات
CAPS = [
 (0.00,2.06,"تسعة طلاب طلعوا لرحلة سياحية",0),
 (2.06,3.25,"لكن للأسف…",0),
 (3.25,4.66,"ولا واحد منهم رجع",1),
 (4.66,8.04,"القصة غريبة، مضى عليها أكثر من 65 سنة",0),
 (8.04,10.73,"وإلى الآن هذا اللغز جنّن العالم كله",0),
 (10.73,12.03,"في يوم 23 يناير",0),
 (12.03,14.66,"وتحديدًا في سنة 1959",0),
 (14.66,16.57,"كان في شاب اسمه إيغور",0),
 (16.57,18.86,"قرر أن يجمع أخوياه ويطلعون إلى رحلة",0),
 (18.86,21.50,"رحلة استكشاف جبال روسيا",0),
 (21.50,24.34,"الجبل اللي كانوا رايحين له كان خطيرًا جدًا",0),
 (24.34,26.17,"كان يسمونه: جبل الموت",1),
 (26.17,27.42,"لكن مع كل هذا",0),
 (27.42,29.57,"كانوا مصرّين يروحون إلى هذه الرحلة",0),
 (29.57,31.66,"ويخيّمون فيها ولا يوقفهم شيء",0),
 (31.66,33.40,"الشباب كانوا صاملين",0),
]

def wrap(draw, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if draw.textlength(t, font=font, direction="rtl", language="ar") <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def card(path, text, size, cy, color=(255,255,255,255), bar=False):
    img = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONTFILE, size)
    lines = wrap(d, text, font, 620)
    lh = int(size * 1.35); th = lh * len(lines)
    widths = [d.textlength(l, font=font, direction="rtl", language="ar") for l in lines]
    bw = max(widths) + 56; x0, x1 = (W-bw)/2, (W+bw)/2
    y0, y1 = cy - th/2 - 20, cy + th/2 + 20
    d.rounded_rectangle([x0, y0, x1, y1], 22, fill=(0,0,0,165))
    if bar: d.rounded_rectangle([W/2-70, y1+10, W/2+70, y1+18], 4, fill=(216,43,43,255))
    for i, l in enumerate(lines):
        d.text((W/2, cy - th/2 + lh*(i+0.5)), l, font=font, fill=color,
               anchor="mm", direction="rtl", language="ar",
               stroke_width=2, stroke_fill=(0,0,0,220))
    bbox = img.getbbox()
    img.crop(bbox).save(path)
    return bbox[0], bbox[1]

def ts(s):
    m, sec = divmod(s, 60); return f"0:{int(m):02d}:{sec:05.2f}"

def write_ass(path):  # ملف جانبي للمراجعة/إعادة الاستخدام، لا يُحرق (عيب libass موثق)
    ev = [f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{t}" for a,b,t,_ in CAPS]
    with open(path, "w", encoding="utf-8") as _f2_file:
        _f2_file.write(
                "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n\n"
                "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, Alignment, MarginL, MarginR, MarginV\n"
                "Style: Cap,Almarai ExtraBold,44,&H00FFFFFF,2,36,36,150\n\n[Events]\n"
                "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                + "\n".join(ev) + "\n")

def build(out):
    pngdir = os.path.join(HERE, "كابشن-صور"); os.makedirs(pngdir, exist_ok=True)
    write_ass(os.path.join(HERE, "كابشن-العينة.ass"))
    inputs = ["-i", SRC, "-i", BROLL, "-i", HIT, "-i", SWISH, "-i", STEP, "-i", HEART]
    cards = [(0.15, 2.06, "تسعة طلاب… ولا واحد رجع", 48, 92, (255,255,255,255), True)]
    cards += [(a, b, t, 46, 1052, (255,90,90,255) if red else (255,255,255,255), False)
              for a, b, t, red in CAPS]
    offsets = []
    for i, (a, b, t, size, cy, col, bar) in enumerate(cards):
        p = os.path.join(pngdir, f"بطاقة-{i:02d}.png")
        offsets.append(card(p, t, size, cy, col, bar)); inputs += ["-loop", "1", "-i", p]
    fc = [
      "[0:v]trim=0:3.25,setpts=PTS-STARTPTS[v0];[0:v]trim=3.65:11.13,setpts=PTS-STARTPTS[v1];"
      "[0:v]trim=14.72:37.39,setpts=PTS-STARTPTS[v2];[v0][v1][v2]concat=n=3:v=1:a=0[vc];"
      "[0:a]atrim=0:3.25,asetpts=PTS-STARTPTS[a0];[0:a]atrim=3.65:11.13,asetpts=PTS-STARTPTS[a1];"
      "[0:a]atrim=14.72:37.39,asetpts=PTS-STARTPTS[a2];[a0][a1][a2]concat=n=3:v=0:a=1[ac];"
      # زوم بطيء + تلوين خفيف + فينييت
      "[vc]crop=w='720-40*min(t\\,33.4)/33.4':h='1280-71*min(t\\,33.4)/33.4',scale=720:1280,"
      "eq=contrast=1.06:saturation=1.08:brightness=-0.015,vignette=angle=0.55[base];"
      # B-roll غابة ضبابية نافذة علوية يمين أثناء جبال روسيا، بتوقيت التايملاين
      "[1:v]trim=2:8,setpts=PTS-STARTPTS+18.86/TB,scale=196:348,eq=contrast=1.05:saturation=0.9,"
      "format=yuva420p,fade=t=in:st=18.86:d=0.4:alpha=1,fade=t=out:st=23.96:d=0.5:alpha=1,"
      "pad=208:360:6:6:color=white@0.85[br];"
      "[base][br]overlay=x=500:y=168:enable='between(t,18.86,24.46)'[vb0]"
    ]
    prev = "vb0"
    for i, (a, b, *_rest) in enumerate(cards):
        fc.append(f"[{6+i}:v]format=yuva420p,fade=t=in:st={a}:d=0.12:alpha=1,"
                  f"fade=t=out:st={max(a, b-0.12)}:d=0.12:alpha=1[c{i}];"
                  f"[{prev}][c{i}]overlay={offsets[i][0]}:{offsets[i][1]}:enable='between(t,{a},{b})'[vb{i+1}]")
        prev = f"vb{i+1}"
    fc.append(f"[{prev}]format=yuv420p[vout];"
      "[2:a]adelay=4550|4550,volume=0.55[hit];"
      "[3:a]adelay=10600|10600,volume=0.5[sw];"
      "[4:a]adelay=18900|18900,volume=0.4[st1];"
      "[4:a]adelay=19600|19600,volume=0.32[st2];"
      "[5:a]adelay=24900|24900,volume=0.35[he];"
      "[ac][hit][sw][st1][st2][he]amix=inputs=6:duration=first:normalize=0,"
      "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[aout]")
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
           "-map", "[vout]", "-map", "[aout]", "-dn", "-map_metadata", "-1", "-t", "33.40",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stderr[-3000:] if r.returncode else f"OK {out}")
    return r.returncode

if __name__ == "__main__":
    sys.exit(build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "عينة-0022-النهائية.mp4")))
