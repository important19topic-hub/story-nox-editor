#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
أداة مونتاج Story Nox — النسخة الأولى العملية (Linux)
======================================================
توسيع لاستوديو الإنتاج بفكرة فيديو «بنيت برنامج مونتاج كامل»:
قص صمت، كابشن عربي، تايملاين/بطاقات، B-roll، تصدير، proof بعد التصدير.

الاستخدام:
  python3 محرر.py مشروع.json
مشروع JSON:
{
  "input": "خام.mp4",            // اختياري: فيديو أساسي
  "output": "مخرج.mp4",
  "width": 1080, "height": 1920, "fps": 24,
  "silence": {"enabled": true, "threshold_db": -38, "min_silence": 0.45},
  "cards": [
    {"start": 0.0, "end": 3.0, "caption": "لا تفتح الباب", "keyword": "الباب",
     "broll": "صورة.jpg", "note": "خطاف"}
  ]
}
بدون input: تُبنى البطاقات كمشاهد (B-roll أو خلفية داكنة) بمددها.
المخرجات بجانب output: كونتاكت شيت + تقرير proof نصي وJSON.
"""
import argparse, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"فشل أمر: {' '.join(map(str, cmd[:6]))}...\n{r.stderr[-1500:]}")
    return r


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "format=duration,size:stream=codec_name,width,height,r_frame_rate",
             "-of", "json", path])
    return json.loads(r.stdout)


def plan_silence_cuts(silences, dur, min_silence=0.35, keep_silence=0.30):
    """خطة قص صمت: الصمت الأطول من min يُقص من منتصفه ويبقى keep_silence
    موزعًا نفسًا على الطرفين، فلا قص ملاصق للكلام. يعيد keep وcuts بسبب."""
    cuts = []
    for s0, e0 in silences:
        s0, e0 = max(0.0, float(s0)), min(float(dur), float(e0))
        if e0 - s0 <= min_silence:
            continue
        if s0 <= 0.01:  # صمت بداية: أبقِ نفسًا قصيرًا فقط
            cs, ce = 0.0, max(0.0, e0 - keep_silence / 2)
        elif e0 >= dur - 0.01:  # صمت نهاية
            cs, ce = min(dur, s0 + keep_silence / 2), float(dur)
        else:  # من المنتصف: نفس متساوٍ على الطرفين
            mid = (s0 + e0) / 2
            cs, ce = mid - (e0 - s0 - keep_silence) / 2, mid + (e0 - s0 - keep_silence) / 2
        if ce > cs:
            cuts.append({"start": round(cs, 3), "end": round(ce, 3),
                         "reason": f"صمت {e0-s0:.2f}ث أطول من {min_silence}ث؛ قُص من منتصفه وبقي نفس {keep_silence/2:.2f}ث على الطرفين"})
    keep, cur = [], 0.0
    for c in cuts:
        if c["start"] - cur > 0.05:
            keep.append((round(cur, 3), c["start"]))
        cur = max(cur, c["end"])
    if dur - cur > 0.05:
        keep.append((round(cur, 3), round(float(dur), 3)))
    return {"keep": keep or [(0.0, round(float(dur), 3))], "cuts": cuts}


def cut_filter_complex(keep, fade=0.02):
    """trim/concat مع فيد صوتي fade (10-30ms) على كل نقطة قص لمنع الطقطقة."""
    if not 0.01 <= fade <= 0.03:
        raise ValueError(f"فيد القص يجب 10-30ms: {fade}")
    parts, labels = [], []
    for i, (s0, e0) in enumerate(keep):
        d = max(0.0, e0 - s0)
        parts.append(f"[0:v]trim={s0}:{e0},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={s0}:{e0},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:st=0:d={fade},afade=t=out:st={max(0.0, d-fade):.3f}:d={fade}[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    return ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(keep)}:v=1:a=1[v][a]"


def jl_cut_plan(cut_at, j=0.0, l=0.0):
    """J-cut: صوت اللقطة التالية يبدأ قبل صورتها بـj. L-cut: صوت الحالية
    يستمر بعد صورتها بـl. لا يجتمعان على نفس القطع."""
    if j < 0 or l < 0 or (j and l):
        raise ValueError("J/L: قيمة واحدة موجبة فقط")
    return {"video_cut": round(float(cut_at), 3),
            "audio_next_start": round(float(cut_at) - j, 3) if j else round(float(cut_at), 3),
            "audio_prev_end": round(float(cut_at) + l, 3) if l else round(float(cut_at), 3),
            "type": "J-cut" if j else "L-cut" if l else "straight"}


def cut_silence(src, dst, threshold_db=-38, min_silence=0.35):
    """قص الصمت الطويل من منتصفه مع نفس وفيد 20ms، بإعادة ترميز دقيقة
    (لا -c copy الذي يقص على keyframes فقط). يعيد قائمة القصات وسببها."""
    import re
    r = subprocess.run(["ffmpeg", "-i", src, "-af",
                        f"silencedetect=noise={threshold_db}dB:d={min_silence}",
                        "-f", "null", "-"], capture_output=True, text=True)
    dur = float(probe(src)["format"]["duration"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    silences = list(zip(starts, ends + [dur] * (len(starts) - len(ends))))
    plan = plan_silence_cuts(silences, dur, min_silence=min_silence)
    keep = plan["keep"]
    if not plan["cuts"]:
        run(["ffmpeg", "-y", "-v", "error", "-i", src,
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", dst])
        return plan
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex",
         cut_filter_complex(keep), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", dst])
    return plan


def caption_png(text, keyword, w, h, path):
    """بطاقة كابشن عربي شفافة أسفل الثلث، كلمة مفتاحية حمراء، بعيدًا عن الوجه."""
    from PIL import Image, ImageDraw
    import studio
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    size = max(40, w // 14)
    f = studio.font(size)
    # قياس وتوسيط مع تظليل مقروء
    bbox = d.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = (w - tw) // 2, int(h * 0.78)
    pad = size // 2
    d.rounded_rectangle([x - pad, y - pad // 2, x + tw + pad, y + th + pad],
                        radius=pad // 2, fill=(0, 0, 0, 165))
    d.text((x, y), text, font=f, fill=(245, 245, 240, 255),
           stroke_width=2, stroke_fill=(0, 0, 0, 255))
    img.save(path)
    return path


def build(project):
    w = int(project.get("width", 1080)); h = int(project.get("height", 1920))
    fps = int(project.get("fps", 24))
    out = os.path.abspath(project["output"])
    cards = project.get("cards", [])
    tmp = tempfile.mkdtemp(prefix="nox-editor-")
    steps = []

    # 1) الأساس: خام مع قص صمت، أو مشاهد بطاقات
    base = os.path.join(tmp, "base.mp4")
    if project.get("input"):
        src = os.path.abspath(project["input"])
        sil = project.get("silence", {})
        if sil.get("enabled", True):
            cut_silence(src, base, sil.get("threshold_db", -38),
                        sil.get("min_silence", 0.45))
            steps.append(f"قص صمت: {float(probe(src)['format']['duration']):.2f}s "
                         f"-> {float(probe(base)['format']['duration']):.2f}s")
        else:
            run(["ffmpeg", "-y", "-v", "error", "-i", src, "-c", "copy", base])
            steps.append("بدون قص صمت")
        # تطبيع المقاس بملء الإطار
        norm = os.path.join(tmp, "norm.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-i", base,
             "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", norm])
        base = norm
    else:
        # مشاهد من البطاقات: B-roll صورة أو خلفية داكنة، صوت صامت مؤقت
        segs = []
        for i, c in enumerate(cards):
            dur = float(c.get("end", 3)) - float(c.get("start", 0)) or 3.0
            seg = os.path.join(tmp, f"seg{i}.mp4")
            if c.get("broll") and os.path.exists(c["broll"]):
                run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", c["broll"],
                     "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(dur),
                     "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", seg])
            else:
                run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                     "-i", f"color=c=0x0B0F0E:s={w}x{h}:r={fps}",
                     "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(dur),
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", seg])
            segs.append(seg)
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as _f2_file:
            _f2_file.write("\n".join(f"file '{s}'" for s in segs))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", lst, "-c", "copy", base])
        steps.append(f"بناء {len(cards)} بطاقة مشاهد")

    # 2) كابشن البطاقات فوق الأساس
    overlays = [c for c in cards if c.get("caption")]
    if overlays:
        inputs = ["-i", base]; filters = []; last = "0:v"
        for i, c in enumerate(overlays):
            png = caption_png(c["caption"], c.get("keyword"), w, h,
                              os.path.join(tmp, f"cap{i}.png"))
            inputs += ["-i", png]
            s, e = float(c.get("start", 0)), float(c.get("end", 3))
            filters.append(f"[{last}][{i+1}:v]overlay=0:0:enable='between(t,{s},{e})'[v{i}]")
            last = f"v{i}"
        run(["ffmpeg", "-y", "-v", "error", *inputs,
             "-filter_complex", ";".join(filters), "-map", f"[{last}]",
             "-map", "0:a?", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-c:a", "aac", out])
        steps.append(f"كابشن عربي على {len(overlays)} بطاقة")
    else:
        run(["ffmpeg", "-y", "-v", "error", "-i", base, "-c", "copy", out])

    # 3) proof بعد التصدير
    proof = proof_after_export(out)
    proof["steps"] = steps
    base_name = os.path.splitext(out)[0]
    with open(base_name + "-proof.json", "w") as _f2_file:
        json.dump(proof, _f2_file, ensure_ascii=False, indent=2)
    with open(base_name + "-proof.txt", "w") as f:
        f.write("تقرير proof بعد التصدير\n========================\n")
        for s in steps:
            f.write(f"- {s}\n")
        for k, v in proof.items():
            if k != "steps":
                f.write(f"- {k}: {v}\n")
    return out, proof


def proof_after_export(path):
    info = probe(path)
    dur = float(info["format"]["duration"])
    # فك ترميز كامل
    dec = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"],
                         capture_output=True, text=True)
    # قياس صوت
    loud = subprocess.run(["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
                           "-f", "null", "-"], capture_output=True, text=True)
    lufs = peak = None
    try:
        j = json.loads(loud.stderr[loud.stderr.rindex("{"):loud.stderr.rindex("}") + 1])
        lufs, peak = j.get("input_i"), j.get("input_tp")
    except Exception:
        pass
    # كونتاكت شيت 12 فريمًا
    sheet = os.path.splitext(path)[0] + "-كونتاكت.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path,
                    "-vf", f"fps=12/{max(dur,1)},scale=270:-1,tile=4x3",
                    "-frames:v", "1", sheet], capture_output=True)
    vs = next((s for s in info["streams"] if s["codec_name"] == "h264"), {})
    return {"المدة_ثانية": round(dur, 2), "الحجم_بايت": int(info["format"]["size"]),
            "المقاس": f"{vs.get('width')}x{vs.get('height')}",
            "فك_الترميز": "ناجح" if dec.returncode == 0 else "فشل",
            "LUFS": lufs, "الذروة_dBTP": peak,
            "كونتاكت_شيت": sheet if os.path.exists(sheet) else "غير متاح"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="أداة مونتاج Story Nox")
    ap.add_argument("project", help="ملف مشروع JSON")
    a = ap.parse_args()
    with open(a.project) as _json_file:
        proj = json.load(_json_file)
    out, proof = build(proj)
    print(json.dumps({"output": out, **proof}, ensure_ascii=False, indent=2))
