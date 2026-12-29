#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تشغيل-برهان-Q.py — برهان مرفق لكل بوابة Q1-Q7: زوج مقاطع صناعية (ناجح/فاشل
مقصود) يُقاس بنفس جودة-Q1-Q7.py، فيثبت أن البوابة تميّز فعلًا لا أنها
تُخرج أرقامًا فقط. المخرجات في عينة/جودة-Q/:
  Q1-ناجح.mp4 / Q1-فاشل.mp4 ... Q7 (14 مقطعًا قصيرًا)
  تقرير-برهان-Q.json/.txt  نتيجة كل بوابة على زوجها + القياسات الفاصلة
  كونتاكت-برهان-Q.jpg      فريم من كل مقطع موسوم
تشغيل: python3 تشغيل-برهان-Q.py
"""
import importlib.util, json, os, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "عينة", "جودة-Q")
# سعة 0.30 لا 0.25: ذروة 0.25 = -12.04dBFS تحت حد Q3 ‏(-12) فتفشل العينة
# «الناجحة» بتصميمها؛ 0.30 ذروتها نحو -10.5dBFS داخل -12..-0.3 بهامش آمن.
AUDIO = "aevalsrc='0.30*sin(2*PI*440*t)*(0.6+0.4*sin(2*PI*0.5*t))':s=44100:d=3"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


quality = load("جودة_Q_برهان", "جودة-Q1-Q7.py")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg فشل: " + " ".join(cmd[:8]) + "\n" + r.stderr[-500:])


def clip(out, video_src, vf=None, audio=AUDIO, crf=20, dur=3):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", video_src,
           "-f", "lavfi", "-i", audio, "-t", str(dur)]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-c:v", "libx264", "-preset", "ultrafast", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out]
    run(cmd)
    return out


def zoom_image(path):
    im = Image.new("RGB", (720, 1280), (18, 24, 38))
    d = ImageDraw.Draw(im)
    for y in range(0, 1280, 80):
        for x in range(0, 720, 80):
            if (x // 80 + y // 80) % 2:
                d.rectangle([x, y, x + 80, y + 80], fill=(46, 64, 92))
    d.ellipse([210, 340, 510, 640], outline=(232, 106, 16), width=14)
    d.rectangle([160, 760, 560, 860], fill=(240, 230, 210))
    d.text((360, 790), "ZOOM", font=ImageFont.truetype(FONT, 64),
           fill=(20, 20, 20), anchor="ma")
    im.save(path)
    return path


def generate(outdir=OUT):
    os.makedirs(outdir, exist_ok=True)
    p = lambda n: os.path.join(outdir, n)
    base = "testsrc2=s=720x1280:r=24:d=3"
    # Q1 تصدير: كامل مقابل صغير مضغوط
    clip(p("Q1-ناجح.mp4"), base, crf=18)
    clip(p("Q1-فاشل.mp4"), "testsrc2=s=270x480:r=24:d=3", crf=42)
    # Q2 جرافيك: ملون متحرك مقابل رمادي ثابت
    clip(p("Q2-ناجح.mp4"), base)
    clip(p("Q2-فاشل.mp4"), "color=c=0x555555:s=720x1280:r=24:d=3")
    # Q3 صوت: مضبوط مقابل مقصوص clipping
    clip(p("Q3-ناجح.mp4"), base)
    clip(p("Q3-فاشل.mp4"), base,
         audio="aevalsrc='1.6*sin(2*PI*440*t)':s=44100:d=3")
    # Q4 موشن: متحرك مقابل ثابت
    clip(p("Q4-ناجح.mp4"), base)
    clip(p("Q4-فاشل.mp4"), "smptebars=s=720x1280:r=24:d=3")
    # Q5 انتقالات: xfade ناعم مقابل فجوة سوداء
    run(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "testsrc2=s=720x1280:r=24:d=2",
         "-f", "lavfi", "-i", "smptebars=s=720x1280:r=24:d=2",
         "-f", "lavfi", "-i", AUDIO.replace(":d=3", ":d=3.5"),
         "-filter_complex",
         "[0][1]xfade=transition=fade:duration=0.5:offset=1.5[v]",
         "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "ultrafast",
         "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
         p("Q5-ناجح.mp4")])
    run(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "testsrc2=s=720x1280:r=24:d=1.2",
         "-f", "lavfi", "-i", "color=c=black:s=720x1280:r=24:d=0.8",
         "-f", "lavfi", "-i", "smptebars=s=720x1280:r=24:d=1.2",
         "-f", "lavfi", "-i", AUDIO.replace(":d=3", ":d=3.2"),
         "-filter_complex", "[0][1][2]concat=n=3:v=1:a=0[v]",
         "-map", "[v]", "-map", "3:a", "-c:v", "libx264", "-preset", "ultrafast",
         "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
         p("Q5-فاشل.mp4")])
    # Q6 زوم: دفع سلس مقابل قفزات مقياس متناوبة
    img = zoom_image(p("مصدر-زوم.png"))
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img,
         "-f", "lavfi", "-i", AUDIO,
         "-vf", "zoompan=z='min(1+0.0012*on,1.4)':d=72:s=720x1280:fps=24",
         "-t", "3", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p("Q6-ناجح.mp4")])
    segs = []
    for i, z in enumerate((1.0, 1.35, 1.0, 1.35, 1.0, 1.35)):
        seg = p(f"_زوم-{i}.mp4")
        w, h = int(720 / z), int(1280 / z)
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img,
             "-vf", f"crop={w}:{h},scale=720:1280", "-t", "0.5", "-r", "24",
             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
             "-pix_fmt", "yuv420p", "-an", seg])
        segs.append(seg)
    lst = p("_قائمة-زوم.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.write("".join(f"file '{os.path.basename(s)}'\n" for s in segs))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
         "-f", "lavfi", "-i", AUDIO, "-c:v", "libx264", "-preset", "ultrafast",
         "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
         p("Q6-فاشل.mp4")])
    for s in segs + [lst]:
        os.remove(s)
    # Q7 كابشن: نص داخل المنطقة الآمنة مقابل بلا كابشن
    cap = (f"drawbox=x=60:y=920:w=600:h=110:color=black@0.75:t=fill,"
           f"drawtext=fontfile={FONT}:text='CAPTION HERE':fontsize=54:"
           f"fontcolor=white:x=(w-text_w)/2:y=950")
    clip(p("Q7-ناجح.mp4"), "color=c=0x14202e:s=720x1280:r=24:d=3", vf=cap)
    clip(p("Q7-فاشل.mp4"), "color=c=0x14202e:s=720x1280:r=24:d=3")
    return outdir


def prove(outdir=OUT):
    rows = []
    for q in range(1, 8):
        row = {"gate": f"Q{q}"}
        for kind in ("ناجح", "فاشل"):
            path = os.path.join(outdir, f"Q{q}-{kind}.mp4")
            rep = quality.measure_quality(path)
            gate = next(g for g in rep["gates"] if g["id"] == f"Q{q}")
            row[kind] = {"file": os.path.basename(path), "pass": gate["pass"],
                         "score": gate["score"], "measured": gate["measured"],
                         "failed_checks": [a for a in gate["acceptance"]
                                           if not a["pass"]],
                         "proof": gate["proof"]}
        row["discriminates"] = row["ناجح"]["pass"] and not row["فاشل"]["pass"]
        rows.append(row)
    return rows


def contact_sheet(outdir=OUT):
    thumbs = []
    for q in range(1, 8):
        for kind in ("ناجح", "فاشل"):
            fp = os.path.join(outdir, f"_فريم-Q{q}-{kind}.jpg")
            run(["ffmpeg", "-y", "-v", "error", "-ss", "1.5", "-i",
                 os.path.join(outdir, f"Q{q}-{kind}.mp4"), "-frames:v", "1",
                 "-vf", "scale=180:320", fp])
            im = Image.open(fp).convert("RGB")
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 180, 30], fill=(0, 0, 0))
            d.text((8, 6), f"Q{q} {'PASS' if kind == 'ناجح' else 'FAIL'}",
                   font=ImageFont.truetype(FONT, 20),
                   fill=(80, 255, 120) if kind == "ناجح" else (255, 90, 90))
            thumbs.append(im)
            os.remove(fp)
    sheet = Image.new("RGB", (180 * 7, 320 * 2), (10, 10, 10))
    # ترتيب: صف الناجح فوق، صف الفاشل تحت، عمود لكل بوابة
    for q in range(7):
        sheet.paste(thumbs[q * 2], (q * 180, 0))
        sheet.paste(thumbs[q * 2 + 1], (q * 180, 320))
    out = os.path.join(outdir, "كونتاكت-برهان-Q.jpg")
    sheet.save(out, quality=88)
    return out


def main():
    generate()
    rows = prove()
    sheet = contact_sheet()
    report = {"gates": rows,
              "all_discriminate": all(r["discriminates"] for r in rows),
              "contact_sheet": os.path.basename(sheet)}
    with open(os.path.join(OUT, "تقرير-برهان-Q.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    lines = ["برهان Q1-Q7: زوج ناجح/فاشل مقصود لكل بوابة، قياس من الفريمات"]
    for r in rows:
        lines.append(f"{r['gate']}: ناجح={'✓' if r['ناجح']['pass'] else '✗'} "
                     f"({r['ناجح']['score']}/10) | فاشل مقصود="
                     f"{'✗ كما يجب' if not r['فاشل']['pass'] else '✓ خطأ!'} "
                     f"({r['فاشل']['score']}/10) | يميّز: {r['discriminates']}")
        for a in r["فاشل"]["failed_checks"]:
            lines.append(f"    سبب فشل المقصود: {a['metric']}={a['value']} "
                         f"(القبول {a['threshold']})")
    lines.append(f"الكل يميّز: {report['all_discriminate']}")
    txt = "\n".join(lines)
    with open(os.path.join(OUT, "تقرير-برهان-Q.txt"), "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    # قياس العينات الحقيقية بنفس البوابات (برهان على بيانات الاستوديو لا الصناعية فقط)
    studio = os.path.abspath(os.path.join(HERE, "..", ".."))
    real = {}
    for name, rel in (("عينة-الاستوديو", "عينة-الاستوديو.mp4"),
                      ("نتيجة-تفريغ-وقص",
                       os.path.join("عينات-المراحل", "تفريغ-وقص", "نتيجة-تفريغ-وقص.mp4"))):
        real[name] = quality.measure_quality(os.path.join(studio, rel))
    with open(os.path.join(OUT, "تقرير-عينات-حقيقية.json"), "w", encoding="utf-8") as f:
        json.dump(real, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "تقرير-عينات-حقيقية.txt"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(quality.summary_text(r) for r in real.values()) + "\n")
    print(txt)
    for r in real.values():
        print(quality.summary_text(r))
    return report


if __name__ == "__main__":
    main()
