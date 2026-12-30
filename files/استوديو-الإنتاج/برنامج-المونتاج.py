#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
برنامج مونتاج Story Nox — محركنا الخاص بالكود (Linux)
======================================================
بُني باتباع خطوات فيديو «بنيت برنامج مونتاج كامل بالذكاء الاصطناعي»
وبرومبتاته الـ11 بالترتيب، لكن بأدواتنا فقط: Python + ffmpeg + PIL/numpy.
لا EffectCraft ولا Claude ولا B Studio.

المراحل المنفذة هنا:
 2) مشاريع متعددة المقاطع + مكتبة مشاريع (إنشاء/قائمة/نسخ/بناء)
 3) مزامنة كاميرات بالصوت (ارتباط متبادل) + تلوين presets وقبل/بعد
    + Auto Frame بتتبع مركز الحركة + كابشن متحرك كلمة بكلمة (ASS karaoke)
 4) أولويات 20 ميزة: تنظيف صوت، تطبيع علو، كشف خطاف، فصول،
    تصدير منصات دفعة واحدة، قوالب
 5) موشن داخلي: Parallax طبقات، كاميرا بمنحنى Ease، Whip وPush Through،
    عنوان حركي، Grain وVignette — كلها بمحركنا
 6) قواعد متعلمة JSON + proof إلزامي بعد كل تصدير
 7) تدريب الإيجنت: خط إنتاج كامل على خام حقيقي من مكتبة الملحقات

الاستخدام:
  python3 برنامج-المونتاج.py demo            # بناء كل العينات واختبارها
  python3 برنامج-المونتاج.py sync a.mp4 b.mp4
  python3 برنامج-المونتاج.py build مشروع.json
  python3 برنامج-المونتاج.py proof فيديو.mp4
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = os.path.dirname(HERE)
LIB = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox")
FONT = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf"
FONT2 = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("صوت_منصة", os.path.join(HERE, "صوت-منصة.py"))
_صوت = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_صوت)
measure_loudnorm, loudnorm_filter, amix_filter = (
    _صوت.measure_loudnorm, _صوت.loudnorm_filter, _صوت.amix_filter)
loudnorm_chain, is_silent_measured = _صوت.loudnorm_chain, _صوت.is_silent_measured


def run(cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"فشل: {' '.join(map(str, cmd[:5]))}\n{r.stderr[-1200:]}")
    return r


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "format=duration,size:stream=codec_type,codec_name,width,height",
             "-of", "json", path])
    return json.loads(r.stdout)


def duration(path):
    return float(probe(path)["format"]["duration"])


def has_audio(path):
    return any(s["codec_type"] == "audio" for s in probe(path)["streams"])


# ---------------------------------------------------------------- المرحلة 2
# مشاريع متعددة المقاطع ومكتبة مشاريع
PROJECTS = os.path.join(HERE, "مشاريع")


def project_create(name, clips):
    os.makedirs(PROJECTS, exist_ok=True)
    p = {"name": name, "width": 1080, "height": 1920, "fps": 24, "clips": clips}
    path = os.path.join(PROJECTS, name + ".json")
    with open(path, "w", encoding="utf-8") as _f2_file:
        json.dump(p, _f2_file, ensure_ascii=False, indent=1)
    return path


def project_list():
    os.makedirs(PROJECTS, exist_ok=True)
    return sorted(f[:-5] for f in os.listdir(PROJECTS) if f.endswith(".json"))


def project_duplicate(name, new):
    shutil.copy(os.path.join(PROJECTS, name + ".json"),
                os.path.join(PROJECTS, new + ".json"))
    return new


COLOR_PRESETS = {
    "أصل": "null",
    "رعب-بارد": "eq=contrast=1.18:brightness=-0.06:saturation=0.55,"
                 "colorbalance=bs=0.12:bm=0.06:rs=-0.08,curves=preset=darker",
    "دافئ": "eq=contrast=1.08:saturation=1.15,colorbalance=rs=0.10:bs=-0.10",
    "أبيض-وأسود": "hue=s=0,eq=contrast=1.25:brightness=-0.04",
    "سينمائي": "eq=contrast=1.12:saturation=0.8,colorbalance=bs=0.08:rh=0.05,"
                "vignette=angle=0.55",
    # محسّن: لا يسحق الظلال (curves ترفع الأسود قليلًا)، أزرق في الظلال
    # ودفء خفيف في الإضاءات، فينييت أخف من السينمائي
    "رعب-بارد-محسّن": "eq=contrast=1.12:saturation=0.62,"
                       "colorbalance=bs=0.10:bm=0.04:rs=-0.05:rh=0.03,"
                       "curves=all='0/0.03 0.25/0.22 0.75/0.78 1/0.98',"
                       "vignette=angle=0.42",
}


def normalize_clip(src, dst, start, end, w, h, fps, color="أصل", autoframe=False):
    """لقطة واحدة: قص، مقاس موحد، تلوين، صوت موحد (صمت إن غاب).
    صورة ثابتة تُقبل كلقطة (loop) حتى يعمل استبدال لقطة بصورة B-roll."""
    vf = (f"trim=start={start}:duration={end - start},"
          f"setpts=PTS-STARTPTS,fps={fps},"
          f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
          f"{COLOR_PRESETS.get(color, 'null')},format=yuv420p")
    if str(src).lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", src,
             "-f", "lavfi", "-t", str(end - start),
             "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
             f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a",
             "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
             "-shortest", dst])
    elif has_audio(src):
        af = (f"atrim=start={start}:duration={end - start},"
              f"asetpts=PTS-STARTPTS,aresample=48000")
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex",
             f"[0:v]{vf}[v];[0:a]{af}[a]", "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", dst])
    else:
        run(["ffmpeg", "-y", "-v", "error", "-i", src,
             "-f", "lavfi", "-t", str(end - start),
             "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
             f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a",
             "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
             "-shortest", dst])
    return dst


def build_multiclip(project, out):
    """بناء مشروع متعدد المقاطع: ترتيب اللقطات وتجميعها بانتقالات قصيرة."""
    w, h, fps = project.get("width", 1080), project.get("height", 1920), project.get("fps", 24)
    with tempfile.TemporaryDirectory() as td:
        parts = []
        for i, c in enumerate(project["clips"]):
            dst = os.path.join(td, f"clip{i}.mp4")
            normalize_clip(c["src"], dst, c.get("start", 0),
                           c.get("end", duration(c["src"])), w, h, fps,
                           c.get("color", "أصل"))
            parts.append(dst)
        lst = os.path.join(td, "list.txt")
        with open(lst, "w") as _f2_file:
            _f2_file.write("\n".join(f"file '{p}'" for p in parts))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", lst, "-c", "copy", out])
    return out


XFADE_KINDS = {"fade": "fade", "whip": "slideleft", "zoom": "zoomin",
               "slide": "slideright"}


def render_timeline_project(project, out, transition_s=0.4, base_dir=None):
    """بناء مشروع لقطات محرَّر (ترتيب ClipProject في البرنامج-النهائي/قدرات-محلية.py) بانتقالات حقيقية.

    كل لقطة تُوحَّد مقاسًا وتلوينًا (preset اللقطة)، ثم تُربط بـxfade
    (fade/whip=slideleft/zoom=zoomin/slide=slideright — موشن بسيط بلا
    ثري دي) وacrossfade للصوت. المدة المتوقعة = مجموع اللقطات ناقص
    تداخل الانتقالات، وتُقارن بالمدة الفعلية في الناتج للـproof.
    src النسبي يُحلّ من base_dir (افتراضيًا مجلد الاستوديو)."""
    clips = project["clips"]
    if not clips:
        raise ValueError("مشروع بلا لقطات")
    w = int(project.get("width", 720)); h = int(project.get("height", 1280))
    fps = int(project.get("fps", 24))
    base_dir = base_dir or HERE
    durations = []
    for c in clips:
        d = float(c["end"]) - float(c["start"])
        if d <= transition_s + 0.2:
            raise ValueError(f"لقطة أقصر من الانتقال: {c.get('label')} ({d:.2f}ث)")
        durations.append(d)
    with tempfile.TemporaryDirectory() as td:
        parts = []
        for i, c in enumerate(clips):
            src = c["src"] if os.path.isabs(c["src"]) else os.path.join(base_dir, c["src"])
            if not os.path.exists(src):
                raise FileNotFoundError(f"مصدر لقطة مفقود: {src}")
            dst = os.path.join(td, f"clip{i}.mp4")
            normalize_clip(src, dst, float(c["start"]), float(c["end"]),
                           w, h, fps, c.get("color", "أصل"))
            parts.append(dst)
        if len(parts) == 1:
            shutil.copy(parts[0], out)
            transitions = []
        else:
            cmd = ["ffmpeg", "-y", "-v", "error"]
            for p in parts:
                cmd += ["-i", p]
            filters, vlabel, alabel = [], "0:v", "0:a"
            transitions = []
            offset = 0.0
            for i in range(1, len(parts)):
                kind = clips[i - 1].get("transition", "fade")
                if kind not in XFADE_KINDS:
                    raise ValueError(f"انتقال غير معروف: {kind}")
                offset += durations[i - 1] - transition_s
                filters.append(
                    f"[{vlabel}][{i}:v]xfade=transition={XFADE_KINDS[kind]}:"
                    f"duration={transition_s}:offset={offset:.3f}[v{i}]")
                filters.append(f"[{alabel}][{i}:a]acrossfade=d={transition_s}[a{i}]")
                vlabel, alabel = f"v{i}", f"a{i}"
                transitions.append(kind)
            cmd += ["-filter_complex", ";".join(filters),
                    "-map", f"[{vlabel}]", "-map", f"[{alabel}]",
                    "-c:v", "libx264", "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", out]
            run(cmd)
    expected = sum(durations) - transition_s * (len(clips) - 1)
    return {"out": out, "order": [c.get("label") for c in clips],
            "colors": [c.get("color", "أصل") for c in clips],
            "transitions": transitions, "transition_s": transition_s,
            "expected_duration_s": round(expected, 3),
            "actual_duration_s": round(duration(out), 3)}


def color_preset_sheet(src, out, t=2.0):
    """لوحة كل presets التلوين على نفس الإطار بأسمائها وإحصاء كل واحد،
    لاختيار بصري سريع قبل التصدير. يعيد قاموس proof."""
    from PIL import Image, ImageDraw, ImageFont
    names = list(COLOR_PRESETS)
    stats, tiles = {}, []
    with tempfile.TemporaryDirectory() as td:
        for i, name in enumerate(names):
            vf = COLOR_PRESETS[name]
            stats[name] = frame_stats(src, t, vf=None if vf == "null" else vf)
            dst = os.path.join(td, f"{i}.png")
            run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src,
                 "-frames:v", "1", "-vf",
                 "scale=360:640:force_original_aspect_ratio=increase,crop=360:640"
                 + ("" if vf == "null" else f",{vf}"), dst])
            tiles.append(Image.open(dst).convert("RGB"))
    cols, bar = 3, 48
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 360, rows * (640 + bar)), (16, 18, 22))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT, 30)
    for i, (name, tile) in enumerate(zip(names, tiles)):
        x, y = (i % cols) * 360, (i // cols) * (640 + bar)
        sheet.paste(tile, (x, y + bar))
        # الشرطة في اسم preset تظهر مربعًا في بعض الخطوط العربية
        d.text((x + 180, y + bar // 2), name.replace("-", " "), font=font,
               anchor="mm", fill=(235, 230, 220))
    sheet.save(out, quality=90)
    return {"صورة": out, "ثانية_الإطار": t, "presets": names, "إحصاء": stats}


# ---------------------------------------------------------------- المرحلة 3
# مزامنة كاميرات بالصوت: ارتباط متبادل لمغلف الصوت
def audio_envelope(path, rate=100):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                        "-ar", "8000", "-f", "s16le", "-"],
                       capture_output=True)
    import numpy as np
    a = np.frombuffer(r.stdout, dtype=np.int16).astype(float)
    step = 8000 // rate
    n = len(a) // step
    env = np.abs(a[:n * step].reshape(n, step)).mean(axis=1)
    return env - env.mean()


def sync_offset(ref, other):
    """إزاحة other بالنسبة إلى ref بالثواني (موجبة = other متأخرة)."""
    import numpy as np
    a, b = audio_envelope(ref), audio_envelope(other)
    corr = np.correlate(a, b, mode="full")
    lag = int(np.argmax(corr)) - (len(b) - 1)
    return -lag / 100.0  # موجبة = other متأخرة عن ref


def build_twocam(cam_a, cam_b, out, switch_at=2.0, length=4.0, platform=None):
    """مزامنة كاميرتين بالصوت والقطع بين الزاويتين في اللحظة نفسها."""
    if has_audio(cam_a) and has_audio(cam_b):
        off = sync_offset(cam_a, cam_b)
    else:
        print("تنبيه: كاميرا بلا مسار صوت — مزامنة بالصوت متعذرة، "
              "الإزاحة 0", file=sys.stderr)
        off = 0.0
    with tempfile.TemporaryDirectory() as td:
        p1, p2 = os.path.join(td, "1.mp4"), os.path.join(td, "2.mp4")
        normalize_clip(cam_a, p1, 0, switch_at, 1080, 1920, 24)
        start_b = max(0.0, switch_at + off)
        normalize_clip(cam_b, p2, start_b, start_b + (length - switch_at),
                       1080, 1920, 24)
        lst = os.path.join(td, "l.txt")
        with open(lst, "w") as _f2_file:
            _f2_file.write(f"file '{p1}'\nfile '{p2}'")
        # normalize_clip يضيف صمتًا إن غاب الصوت، فالحالة هنا صامت
        # لا بلا مسار: loudnorm_chain يتخطى ويُبلّغ عند -inf.
        chain = loudnorm_chain(
            ["-f", "concat", "-safe", "0", "-i", lst], platform=platform)
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", lst, "-af", chain or "aresample=48000",
             "-c:v", "copy", "-c:a", "aac", out])
    return off


# ------------------------------------------------ وحدات أساس قابلة لإعادة الاستخدام
def frame_stats(src, t=2.0, vf=None):
    """إحصاء إطار واحد: متوسط إضاءة/تشبع ونسب قصّ الأسود والأبيض (0-1)."""
    import numpy as np
    from PIL import Image
    import io
    chain = "scale=320:-2" + (f",{vf}" if vf else "")
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", src,
                        "-frames:v", "1", "-vf", chain, "-f", "image2pipe",
                        "-vcodec", "png", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError("تعذر استخراج إطار للإحصاء: " + src)
    arr = np.asarray(Image.open(io.BytesIO(r.stdout)).convert("RGB"),
                     dtype=float) / 255.0
    luma = arr @ np.array([0.2126, 0.7152, 0.0722])
    sat = arr.max(axis=2) - arr.min(axis=2)
    return {"mean_luma": round(float(luma.mean()), 4),
            "mean_saturation": round(float(sat.mean()), 4),
            "black_clip_pct": round(float((luma < 0.02).mean() * 100), 2),
            "white_clip_pct": round(float((luma > 0.98).mean() * 100), 2)}


def adaptive_color_filter(stats, preset="رعب-بارد-محسّن"):
    """تلوين يتكيف مع إضاءة المصدر: مصدر مظلم لا يُظلَّم أكثر، ومصدر
    ساطع يُخفَّض قليلًا. تصحيح السطوع محصور في [-0.05, +0.06] دائمًا.
    يعيد (فلتر ffmpeg, تصحيح السطوع). دالة نقية قابلة للاختبار."""
    base = COLOR_PRESETS.get(preset, "null")
    if base == "null":
        return base, 0.0
    luma = float(stats.get("mean_luma", 0.35))
    # الهدف إضاءة متوسطة ~0.32 بعد التلوين، بنصف قوة حتى لا نبالغ
    adj = max(-0.05, min(0.06, (0.32 - luma) * 0.35))
    return f"eq=brightness={adj:.3f}," + base, round(adj, 3)


def broll_placement(width, height, broll_aspect=16 / 9, caption_zone_top=None):
    """موضع B-roll داخل الإطار بعيدًا عن منطقة الكابشن (الأسفل).
    نافذة علوية بعرض 80% مع إطار، وأسفلها فوق بداية منطقة الكابشن
    بهامش أمان. دالة نقية: ترفع ValueError إن استحال الفصل."""
    if caption_zone_top is None:
        caption_zone_top = int(height * 0.68)
    margin_x = int(width * 0.10)
    box_w = width - 2 * margin_x
    box_h = int(box_w / broll_aspect)
    x, y = margin_x, int(height * 0.055)
    border = 4
    bottom = y + box_h + 2 * border
    if bottom >= caption_zone_top:
        raise ValueError(
            f"B-roll يصل إلى {bottom}px ويلامس منطقة الكابشن "
            f"التي تبدأ {caption_zone_top}px")
    return {"x": x, "y": y, "width": box_w, "height": box_h,
            "border": border, "bottom": bottom,
            "caption_zone_top": caption_zone_top,
            "gap_to_caption_px": caption_zone_top - bottom}


def _overlap_area(a, b):
    x = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return x * y


def broll_placement_face_aware(width, height, face_box=None,
                               broll_aspect=16 / 9, caption_zone_top=None):
    """موضع B-roll يتجنب منطقة الكابشن (أسفل) وصندوق الوجه معًا.

    face_box: (x0, y0, x1, y1) بالبكسل كما يمرّره المستدعي (لا كشف
    وجوه هنا — الصندوق مدخل صريح من الإيجنت/الإنسان). تُجرَّب نوافذ
    بعرض 80% ثم 68% ثم 56% في مواضع علوية وجانبية، ويُختار أكبر نافذة
    بلا أي تقاطع مع الوجه (بهامش أمان 12px) وأسفلها فوق الكابشن.
    بلا face_box يرجع لموضع broll_placement الأصلي. دالة نقية."""
    if caption_zone_top is None:
        caption_zone_top = int(height * 0.68)
    if not face_box:
        place = broll_placement(width, height, broll_aspect, caption_zone_top)
        place.update({"face_box": None, "face_overlap_px": 0,
                      "strategy": "علوي افتراضي (لا صندوق وجه)"})
        return place
    fx0, fy0, fx1, fy1 = (int(v) for v in face_box)
    safe = (fx0 - 12, fy0 - 12, fx1 + 12, fy1 + 12)
    border = 4
    candidates = []
    for frac in (0.80, 0.68, 0.56):
        box_w = int(width * frac)
        box_h = int(box_w / broll_aspect)
        xs = sorted({int(width * 0.04), (width - box_w) // 2,
                     width - box_w - int(width * 0.04),
                     int(width * 0.25) - box_w // 2,
                     int(width * 0.75) - box_w // 2})
        # هامش أمان 24px على الأقل فوق منطقة الكابشن
        max_y = caption_zone_top - box_h - 2 * border - 24
        ys = list(range(int(height * 0.03), max_y + 1, 24)) + [max_y]
        for x in xs:
            for y in ys:
                rect = (x - border, y - border,
                        x + box_w + border, y + box_h + border)
                if rect[0] < 0 or rect[2] > width or rect[3] >= caption_zone_top:
                    continue
                if _overlap_area(rect, safe) > 0:
                    continue
                # المنطقة العلوية أولًا، ثم الأكبر، ثم الأعلى والأقرب للوسط
                tier = 0 if y < height * 0.25 else 1
                candidates.append((tier, -box_w, y,
                                   abs(x + box_w / 2 - width / 2),
                                   x, box_w, box_h))
    if not candidates:
        raise ValueError(
            f"لا موضع B-roll يتجنب الوجه {face_box} والكابشن "
            f"(يبدأ {caption_zone_top}px) في إطار {width}x{height}")
    candidates.sort()
    tier, _, y, _, x, box_w, box_h = candidates[0]
    name = "علوي" if tier == 0 else "أسفل الوجه فوق الكابشن"
    rect = (x - border, y - border, x + box_w + border, y + box_h + border)
    return {"x": x, "y": y, "width": box_w, "height": box_h,
            "border": border, "bottom": rect[3],
            "caption_zone_top": caption_zone_top,
            "gap_to_caption_px": caption_zone_top - rect[3],
            "face_box": [fx0, fy0, fx1, fy1],
            "face_overlap_px": _overlap_area(rect, safe),
            "strategy": f"{name} بعرض {round(box_w / width * 100)}%"}


def overlay_broll(base, broll, out, start=0.8, end=3.6, broll_start=0.0,
                  caption_ass=None,
                  fonts_dir=None, audio=None, audio_start=0.0,
                  seconds=None, color="رعب-بارد-محسّن", face_box=None,
                  platform=None):
    """B-roll فيديو من المكتبة فوق الخام كنافذة بتلاشي دخول/خروج،
    وكابشن ASS في الأسفل إن أُعطي — منطقتان منفصلتان حسابيًا،
    والنافذة تتجنب صندوق الوجه إن مُرِّر face_box.
    audio: ملف صوت بديل اختياري (مثلًا كلام الخام) يبدأ من audio_start.
    يعيد قاموس الموضع والمناطق للـproof."""
    info = probe(base)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    width, height = int(v["width"]), int(v["height"])
    place = broll_placement_face_aware(width, height, face_box=face_box)
    fade = 0.35
    stats = frame_stats(base, t=min(1.0, duration(base) / 2))
    grade, adj = adaptive_color_filter(stats, color)
    base_vf = f"trim=duration={seconds},setpts=PTS-STARTPTS," if seconds else ""
    base_vf += grade
    if caption_ass:
        base_vf += f",ass='{caption_ass}'"
        if fonts_dir:
            base_vf += f":fontsdir='{fonts_dir}'"
    fc = (f"[0:v]{base_vf}[base];"
          f"[1:v]trim=duration={end - start + 2 * fade},"
          f"setpts=PTS-STARTPTS+{start}/TB,"
          f"scale={place['width']}:{place['height']},"
          f"pad={place['width'] + 2 * place['border']}:"
          f"{place['height'] + 2 * place['border']}:{place['border']}:"
          f"{place['border']}:color=white@0.85,format=rgba,"
          f"fade=t=in:st={start}:d={fade}:alpha=1,"
          f"fade=t=out:st={end - fade}:d={fade}:alpha=1[br];"
          f"[base][br]overlay={place['x'] - place['border']}:"
          f"{place['y'] - place['border']}:"
          f"enable='between(t,{start},{end})'[v]")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", base,
           "-stream_loop", "-1", "-ss", str(broll_start), "-i", broll]
    if audio and not has_audio(audio):
        print("تنبيه: ملف الصوت البديل بلا مسار صوت — يُتجاهل "
              "ويُستخدم صوت الأساس أو الصمت", file=sys.stderr)
        audio = None
    if audio:
        cmd += ["-ss", str(audio_start), "-i", audio]
        pre = "aresample=48000,highpass=f=80"
        m_args = ["-ss", str(audio_start), "-i", audio]
        if seconds:
            m_args = ["-ss", str(audio_start), "-t", str(seconds), "-i", audio]
        chain = loudnorm_chain(m_args, platform=platform, pre_filter=pre)
        fc += (f";[2:a]{pre},"
               + (chain + "," if chain else "")
               + "alimiter=limit=0.70:level=false,aresample=48000[a]")
        amap = "[a]"
    elif has_audio(base):
        fc += ";[0:a]aresample=48000[a]"
        amap = "[a]"
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        amap = "2:a"
    if seconds:
        cmd += ["-t", str(seconds)]
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", amap,
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", out]
    run(cmd)
    return {"placement": place, "broll_window_seconds": [start, end],
            "broll_source_start": broll_start,
            "color_preset": color, "brightness_adjust": adj,
            "base_frame_stats": stats}


def smooth_center_path(centers, confidences=None, max_step=0.012,
                       deadzone=0.01, bias_to_center=0.25):
    """تنعيم مسار مركز Auto Frame: منطقة ميتة ضد الاهتزاز، حد أقصى
    لخطوة الإطار، وثقة منخفضة تعني البقاء على المركز السابق.
    دالة نقية قابلة للاختبار. تعيد (مسار منعم، أكبر خطوة)."""
    if not centers:
        return [], 0.0
    conf = confidences or [1.0] * len(centers)
    # متوسط متحرك أولي
    avg = []
    for i in range(len(centers)):
        lo, hi = max(0, i - 6), min(len(centers), i + 7)
        m = sum(centers[lo:hi]) / (hi - lo)
        avg.append(m * (1 - bias_to_center) + 0.5 * bias_to_center)
    out, prev, max_seen = [], avg[0], 0.0
    for i, target in enumerate(avg):
        if conf[i] < 0.15:            # حركة ضعيفة: لا نطارد الضجيج
            target = prev
        delta = target - prev
        if abs(delta) < deadzone and i > 0:
            delta = 0.0
        delta = max(-max_step, min(max_step, delta))
        prev = min(1.0, max(0.0, prev + delta))
        max_seen = max(max_seen, abs(delta))
        out.append(round(prev, 4))
    return out, round(max_seen, 4)


def color_before_after(src, out, preset="رعب-بارد-محسّن", t=2.0):
    """قبل/بعد جنبًا لجنب بعناوين، مع قياس إضاءة/تشبع/قصّ قبل وبعد.
    يعيد قاموس proof لا مجرد مسار."""
    from PIL import Image, ImageDraw, ImageFont
    before = frame_stats(src, t)
    grade, adj = adaptive_color_filter(before, preset)
    after = frame_stats(src, t, vf=grade)
    with tempfile.TemporaryDirectory() as td:
        paths = []
        for name, vf in (("a", None), ("b", grade)):
            dst = os.path.join(td, name + ".png")
            cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src,
                   "-frames:v", "1", "-vf",
                   "scale=540:-2" + (f",{vf}" if vf else ""), dst]
            run(cmd)
            paths.append(dst)
        a, b = (Image.open(p).convert("RGB") for p in paths)
        bar = 56
        sheet = Image.new("RGB", (a.width + b.width, a.height + bar),
                          (16, 18, 22))
        sheet.paste(a, (0, bar)); sheet.paste(b, (a.width, bar))
        d = ImageDraw.Draw(sheet)
        font = ImageFont.truetype(FONT, 34)
        d.text((a.width // 2, bar // 2), "قبل", font=font, anchor="mm",
               fill=(235, 230, 220))
        d.text((a.width + b.width // 2, bar // 2), "بعد", font=font,
               anchor="mm", fill=(235, 230, 220))
        sheet.save(out, quality=90)
    return {"صورة": out, "preset": preset, "ثانية_الإطار": t,
            "تصحيح_سطوع_تكيفي": adj, "فلتر": grade,
            "قبل": before, "بعد": after}


def autoframe(src, out, w=720, h=1280, seconds=4.0, start=0.0,
              return_stats=False):
    """Auto Frame: قص 9:16 يتبع مركز الحركة أفقيًا بسلاسة، زوم داخل الإطار.
    تحسينات: تحليل على نسخة مصغرة (سرعة)، ثقة حركة تمنع مطاردة الضجيج،
    منطقة ميتة وحد خطوة ضد القفز، وحفظ صوت المصدر إن وجد."""
    import numpy as np
    from PIL import Image
    fps = 24
    frames_dir = tempfile.mkdtemp()
    try:
        # تحليل مصغر 480px + إطارات قص كاملة من نفس الاستخراج المصغر
        # (المصدر 4K لا يحتاج فكًا كاملًا لقص 720)
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", src,
             "-t", str(seconds),
             "-vf", f"fps={fps},scale=960:-2",
             os.path.join(frames_dir, "f%04d.png")])
        files = sorted(os.listdir(frames_dir))
        if not files:
            raise RuntimeError("لا فريمات")
        prev, centers, confs = None, [], []
        for f in files:
            im = np.asarray(Image.open(os.path.join(frames_dir, f))
                            .convert("L"), dtype=float)
            if prev is not None and prev.shape == im.shape:
                col = np.abs(im - prev).mean(axis=0)
                total = float(col.sum())
                centers.append(float((col * np.arange(len(col))).sum()
                                     / max(total, 1e-6)) / im.shape[1])
                # ثقة: مقدار الحركة الكلي نسبة لعتبة ضجيج تقريبية
                confs.append(min(1.0, total / (im.shape[1] * 2.0)))
            else:
                centers.append(0.5); confs.append(0.0)
            prev = im
        sm, max_step = smooth_center_path(centers, confs)
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
               "-i", "-"]
        if has_audio(src):
            cmd += ["-ss", str(start), "-i", src, "-map", "0:v", "-map", "1:a",
                    "-c:a", "aac", "-t", str(seconds), "-shortest"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast",
                "-pix_fmt", "yuv420p", out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f, cx in zip(files, sm):
            im = Image.open(os.path.join(frames_dir, f)).convert("RGB")
            cw = int(im.height * w / h)
            if cw >= im.width:
                crop = im.resize((w, h))
            else:
                x = int(min(max(cx * im.width - cw / 2, 0), im.width - cw))
                crop = im.crop((x, 0, x + cw, im.height)).resize((w, h))
            proc.stdin.write(crop.tobytes())
        proc.stdin.close(); proc.wait()
        if proc.returncode != 0:
            raise RuntimeError("فشل ترميز Auto Frame")
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    stats = {"frames": len(files), "fps": fps, "size": [w, h],
             "source_start": start,
             "center_start": sm[0], "center_end": sm[-1],
             "center_min": min(sm), "center_max": max(sm),
             "max_step_per_frame": max_step,
             "mean_motion_confidence": round(sum(confs) / len(confs), 3),
             "audio_preserved": has_audio(src)}
    return stats if return_stats else out


def animated_captions(src, words, out):
    """كابشن متحرك كلمة بكلمة: إبراز الكلمة المنطوقة (ASS karaoke).
    words: [{text,start,end,shock}] — أحمر لكلمة صدمة واحدة فقط."""
    def ts(t):
        return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
    lines = []
    # تجميع 3 كلمات في سطر
    for i in range(0, len(words), 3):
        grp = words[i:i + 3]
        parts = []
        for wd in grp:
            cs = max(1, int((wd["end"] - wd["start"]) * 100))
            col = r"\c&H1F1F8E&" if wd.get("shock") else r"\c&HFFFFFF&"
            parts.append(r"{\k%d%s}%s" % (cs, col, wd["text"]))
        lines.append(f"Dialogue: 0,{ts(grp[0]['start'])},{ts(grp[-1]['end'])},"
                     f"Cap,,0,0,0,,{' '.join(parts)}")
    ass = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n"
           "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,"
           "SecondaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,"
           "Shadow,Alignment,MarginL,MarginR,MarginV\n"
           "Style: Cap,Noto Kufi Arabic,120,&H00FFFFFF,&H0000D7FF,&H00000000,"
           "&H64000000,-1,1,4,2,2,60,60,420\n"
           "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,"
           "MarginV,Effect,Text\n" + "\n".join(lines) + "\n")
    with tempfile.TemporaryDirectory() as td:
        ap = os.path.join(td, "cap.ass")
        with open(ap, "w", encoding="utf-8") as _f2_file:
            _f2_file.write(ass)
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf",
             f"ass={ap}", "-c:a", "copy", out])
    return out


# ---------------------------------------------------------------- المرحلة 4
# أولويات 20 ميزة
def voice_cleanup(src, out, platform=None):
    if not has_audio(src):
        print("تنبيه: بلا مسار صوت — يُصدَّر بدون فلاتر صوت",
              file=sys.stderr)
        run(["ffmpeg", "-y", "-v", "error", "-i", src,
             "-c:v", "copy", "-an", out])
        return out
    pre = ("highpass=f=80,afftdn=nf=-25,"
           "acompressor=threshold=-18dB:ratio=3")
    chain = loudnorm_chain(["-i", src], platform=platform, pre_filter=pre)
    af = pre + ("," + chain if chain else ",aresample=48000")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", af,
         "-c:v", "copy", out])
    return out


def hook_detector(src):
    """أقوى لحظة صوتية في أول 5 ثوانٍ = مرشح خطاف."""
    env = audio_envelope(src)
    import numpy as np
    head = env[:500]
    return float(np.argmax(head)) / 100.0 if len(head) else 0.0


def batch_platforms(src, outdir):
    os.makedirs(outdir, exist_ok=True)
    specs = {"يوتيوب": (1920, 1080), "shorts": (1080, 1920), "تيك-توك": (1080, 1920)}
    outs = []
    audio = has_audio(src)
    silent = False
    if not audio:
        print("تنبيه: بلا مسار صوت — تُصدَّر المنصات بدون فلاتر صوت",
              file=sys.stderr)
    elif is_silent_measured(measure_loudnorm(["-i", src])):
        silent = True
        print("تنبيه: الصوت صامت تمامًا (قياس loudnorm ‏-inf) — "
              "تُخطّي loudnorm ويُصدَّر الصوت كما هو", file=sys.stderr)
    for name, (w, h) in specs.items():
        dst = os.path.join(outdir, f"{name}.mp4")
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src, "-vf",
               f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"]
        if not audio:
            cmd += ["-an"]
        elif silent:
            cmd += ["-af", "aresample=48000", "-c:a", "aac"]
        else:
            # هدف علو كل منصة (-14/-1) بتمريرتين بدل نسخ الصوت كما هو
            chain = loudnorm_chain(["-i", src], platform=name)
            cmd += ["-af", chain or "aresample=48000", "-c:a", "aac"]
        run(cmd + [dst])
        outs.append(dst)
    return outs


FEATURES_20 = [
    ("قص الصمت", "تم"), ("كابشن عربي", "تم"), ("بطاقات تايملاين", "تم"),
    ("B-roll", "تم"), ("تصدير", "تم"), ("proof بعد التصدير", "تم"),
    ("مشاريع متعددة المقاطع", "تم"), ("واجهة ويب محلية", "جزئي"),
    ("مزامنة كاميرات بالصوت", "تم"), ("تفريغ كلام عربي محلي", "قادم"),
    ("كشف جمل مكررة", "قادم"), ("تنظيف صوت ومكساج", "تم"),
    ("موصّلات أدواتنا الداخلية", "جزئي"), ("انتقالات Whip/Push", "تم"),
    ("جرافيك متحرك قوالب", "تم"), ("تلوين وقبل/بعد", "تم"),
    ("ملاحظات مكانية M", "جزئي"), ("خطة من مرجع", "جزئي"),
    ("تصدير منصات دفعة", "تم"), ("ذاكرة قواعد الفريق", "تم"),
]
UI_20 = [
    "معاينة حية", "عدّاد بناء بطاقات", "اختصارات قص وتراجع", "سحب كابشن للموضع",
    "بحث في المكتبة", "زر proof واحد", "مكتبة مشاريع", "نسخ مشروع",
    "حفظ تلقائي", "موجة صوتية", "رقائق كابشن", "مفتش لون وصوت وإطار",
    "قبل/بعد لون", "قائمة ملاحظات M", "حالة تصدير", "قوالب جاهزة",
    "تبديل طولي/عرضي", "بحث نصي في الكابشن", "سجل فيدباك", "وضع داكن/فاتح",
]


# ---------------------------------------------------------------- المرحلة 5
# موشن داخلي بمحركنا: Parallax + كاميرا Ease + Whip/Push + عنوان حركي
def ease_inout(t, influence=0.78):
    """منحنى S بقمة سرعة واحدة، Influence يصنع التباعد."""
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t) if influence >= 0.5 else t


def motion_sample(images, title, out, w=720, h=1280, seconds=6.0, fps=24):
    """مشهدان مرتبان بعمق، كاميرا تدفع ثم Whip للمشهد الثاني، عنوان حركي.
    طبقات Parallax: خلفية أبطأ، مقدمة أسرع، Grain وVignette موحدان."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    layers = []
    for p in images[:2]:
        im = Image.open(p).convert("RGB")
        scale = max(w * 1.5 / im.width, h * 1.5 / im.height)
        layers.append(im.resize((int(im.width * scale), int(im.height * scale))))
    font = ImageFont.truetype(FONT, 72)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-f", "lavfi", "-t", str(seconds), "-i", "anullsrc=r=48000:cl=stereo",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out],
        stdin=subprocess.PIPE)
    rng = np.random.default_rng(7)
    total = int(seconds * fps)
    for f in range(total):
        t = f / total
        # كاميرا: دفع بطيء ثم Whip عند المنتصف ثم استقرار
        if t < 0.45:
            scene, local = 0, ease_inout(t / 0.45)
            zoom, pan = 1.0 + 0.18 * local, -30 * local
            blur = 0
        elif t < 0.55:
            k = (t - 0.45) / 0.10
            scene = 0 if k < 0.5 else 1
            zoom, pan = 1.18, -30 - 260 * ease_inout(k)
            blur = int(14 * math.sin(math.pi * k))
        else:
            scene, local = 1, ease_inout((t - 0.55) / 0.45)
            zoom, pan = 1.16 - 0.10 * local, -290 + 250 * local
            blur = 0
        bg = layers[scene]
        cw, ch = int(w / zoom), int(h / zoom)
        x = int(min(max((bg.width - cw) / 2 + pan, 0), bg.width - cw))
        y = int(min(max((bg.height - ch) / 2, 0), bg.height - ch))
        frame = bg.crop((x, y, x + cw, y + ch)).resize((w, h))
        if blur:
            frame = frame.filter(ImageFilter.GaussianBlur(blur))
        # تدرج داكن أسفل + عنوان حركي يصعد بمنحنى
        arr = np.asarray(frame).astype(float)
        grad = np.linspace(1.0, 0.35, h)[:, None, None]
        arr *= grad
        arr += rng.normal(0, 4, arr.shape)  # grain موحد
        frame = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))
        d = ImageDraw.Draw(frame)
        k = ease_inout(min(1.0, max(0.0, (t - 0.08) / 0.25)))
        ty = int(h * 0.78 - 40 * k)
        d.text((w // 2, ty), title, font=font, fill=(216, 210, 196),
               anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    return out


# ---------------------------------------------------------------- المرحلة 6
RULES_PATH = os.path.join(HERE, "قواعد-متعلمة.json")
DEFAULT_RULES = {
    "وصلات_قصيرة_ثواني": 0.2,
    "جرافيك_بعيد_عن_الوجه": True,
    "لا_صوت_صاخب_فوق_الكلام": True,
    "لا_جرافيك_ثابت": True,
    "proof_بعد_كل_تصدير": True,
    "أحمر_لكلمة_صدمة_واحدة": True,
    "ستايل_واحد_لكل_عمل": True,
    "لقطة_تحت_6_تُعاد": True,
    "فيديوهات_منجزة_بالمراجعة": 0,
}


def load_rules():
    if os.path.exists(RULES_PATH):
        with open(RULES_PATH, encoding="utf-8") as _json_file:
            return json.load(_json_file)
    with open(RULES_PATH, "w", encoding="utf-8") as _f2_file:
        json.dump(DEFAULT_RULES, _f2_file,
                      ensure_ascii=False, indent=1)
    return dict(DEFAULT_RULES)


def proof(path, contact=True):
    """فحص إلزامي: فك ترميز كامل، قياس صوت، كونتاكت شيت، حكم قواعد."""
    info = probe(path)
    dur = float(info["format"]["duration"])
    dec = run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"],
              check=False)
    loud = None
    if has_audio(path):
        r = run(["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
                 "-f", "null", "-"], check=False)
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
        if m:
            j = json.loads(m.group(0))
            loud = {"LUFS": float(j["input_i"]), "ذروة_dBTP": float(j["input_tp"])}
    sheet = None
    if contact:
        sheet = os.path.splitext(path)[0] + "-كونتاكت.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vf",
             f"fps={max(1, int(12/max(dur,1)))}/1,scale=270:-2,tile=4x3",
             "-frames:v", "1", sheet], check=False)
        if not os.path.exists(sheet):
            sheet = None
    rules = load_rules()
    checks = {
        "فك_ترميز_كامل": dec.returncode == 0,
        "صوت_غير_صاخب": (loud is None) or loud["ذروة_dBTP"] <= -1.0,
        "مدة_معقولة": dur > 0.5,
    }
    report = {"ملف": path, "مدة_ثانية": round(dur, 2), "صوت": loud,
              "فحوص": checks, "قواعد_مطبقة": rules, "كونتاكت": sheet,
              "حكم": "ناجح" if all(checks.values()) else "يحتاج إصلاح"}
    rp = os.path.splitext(path)[0] + "-proof.json"
    with open(rp, "w", encoding="utf-8") as _f2_file:
        json.dump(report, _f2_file, ensure_ascii=False, indent=1)
    return report


# ---------------------------------------------------------------- المرحلة 7
def agent_training(outdir):
    """تدريب الإيجنت المحرر على خام حقيقي من مكتبة الملحقات، دون نشر:
    متعدد مقاطع + تلوين + كابشن متحرك + تنظيف صوت + موشن داخلي + proof."""
    os.makedirs(outdir, exist_ok=True)
    broll = os.path.join(LIB, "03-الصور-وB-roll", "فيديو-B-roll")
    pics = os.path.join(LIB, "03-الصور-وB-roll", "صور")
    clips_src = [os.path.join(broll, f) for f in
                 ("باب-رعب-يفتح-دخان_pexels-27239437.mp4",
                  "ممر-مظلم-ضوء-على-الأرض_pexels-19205536.mp4",
                  "غابة-ضباب-عمودي_pexels-30762716.mp4")
                 if os.path.exists(os.path.join(broll, f))]
    project = {"name": "تدريب-الإيجنت", "width": 720, "height": 1280, "fps": 24,
               "clips": [{"src": s, "start": 0, "end": 2.5, "color": "رعب-بارد"}
                         for s in clips_src]}
    project_create("تدريب-الإيجنت", project["clips"])
    raw = os.path.join(outdir, "تدريب-خام-متعدد.mp4")
    build_multiclip(project, raw)
    # صوت حقيقي من المكتبة: طرقة + ريح
    knock = os.path.join(LIB, "01-الصوت", "doors", "door-knock-01.mp3")
    wind = os.path.join(LIB, "01-الصوت", "ambience", "ambience-wind-01.ogg")
    with_audio = os.path.join(outdir, "تدريب-بصوت.mp4")
    if os.path.exists(knock) and os.path.exists(wind):
        run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-i", wind, "-i", knock,
             "-filter_complex",
             "[1:a]volume=0.25,atrim=0:7.5[a1];[2:a]adelay=800|800,volume=0.8[a2];"
             f"[a1][a2]{amix_filter(2, duration='first')}[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
             "-shortest", with_audio])
    else:
        shutil.copy(raw, with_audio)
    words = [{"text": w, "start": 0.4 + i * 0.55, "end": 0.95 + i * 0.55,
              "shock": w == "الباب"}
             for i, w in enumerate("لا تفتح الباب الليلة مهما سمعت".split())]
    capped = os.path.join(outdir, "تدريب-الإيجنت-نهائي.mp4")
    animated_captions(with_audio, words, capped)
    cleaned = os.path.join(outdir, "تدريب-الإيجنت-نظيف.mp4")
    voice_cleanup(capped, cleaned)
    imgs = [os.path.join(pics, f) for f in sorted(os.listdir(pics))
            if f.endswith(".jpg")][:2] if os.path.isdir(pics) else []
    motion = None
    if len(imgs) >= 2:
        motion = os.path.join(outdir, "موشن-داخلي.mp4")
        motion_sample(imgs, "لا تفتح الباب", motion)
    rep = proof(cleaned)
    return {"نهائي": cleaned, "موشن": motion, "proof": rep,
            "خطاف_ثانية": hook_detector(cleaned)}


def demo():
    outdir = os.path.join(HERE, "عينات-المراحل")
    os.makedirs(outdir, exist_ok=True)
    results = {}
    # مرحلة 2+3+4+5+6+7 عبر تدريب الإيجنت
    results["تدريب"] = agent_training(outdir)
    # مزامنة كاميرات: نفس الخام بإزاحة معلومة 1.25 ثانية للتحقق
    broll = os.path.join(LIB, "03-الصور-وB-roll", "فيديو-B-roll")
    src = os.path.join(broll, "ممر-مظلم-ضوء-على-الأرض_pexels-19205536.mp4")
    knock = os.path.join(LIB, "01-الصوت", "doors", "door-knock-01.mp3")
    if os.path.exists(src) and os.path.exists(knock):
        cam_a = os.path.join(outdir, "كاميرا-أ.mp4")
        cam_b = os.path.join(outdir, "كاميرا-ب.mp4")
        for dst, delay in ((cam_a, 0), (cam_b, 1250)):
            run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", knock,
                 "-filter_complex",
                 f"[0:v]trim=0:5,setpts=PTS-STARTPTS,scale=720:1280:"
                 f"force_original_aspect_ratio=increase,crop=720:1280[v];"
                 f"[1:a]adelay={delay}|{delay},apad[a]",
                 "-map", "[v]", "-map", "[a]", "-t", "5",
                 "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", dst])
        two = os.path.join(outdir, "مزامنة-كاميرتين.mp4")
        off = build_twocam(cam_a, cam_b, two)
        results["مزامنة"] = {"إزاحة_مقاسة_ثانية": round(off, 2),
                             "إزاحة_حقيقية": 1.25, "عينة": two,
                             "proof": proof(two)["حكم"]}
        # تلوين قبل/بعد + Auto Frame
        results["تلوين"] = color_before_after(
            src, os.path.join(outdir, "تلوين-قبل-بعد.jpg"))
        af = os.path.join(outdir, "auto-frame.mp4")
        autoframe(src, af, seconds=3.0)
        results["auto_frame"] = {"عينة": af, "proof": proof(af)["حكم"]}
        # تصدير منصات
        results["منصات"] = batch_platforms(
            results["تدريب"]["نهائي"], os.path.join(outdir, "منصات"))
    # قوائم المرحلة 4
    with open(os.path.join(HERE, "قائمتا-20-ميزة-و20-تحسين.txt"), "w",
              encoding="utf-8") as f:
        f.write("‏20 ميزة وحالتها\n" + "\n".join(
            f"{i}. [{s}] {n}" for i, (n, s) in enumerate(FEATURES_20, 1)))
        f.write("\n\n‏20 تحسين واجهة\n" + "\n".join(
            f"{i}. {n}" for i, n in enumerate(UI_20, 1)))
    print(json.dumps(results, ensure_ascii=False, indent=1, default=str))
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["demo", "sync", "build", "proof", "projects"])
    ap.add_argument("args", nargs="*")
    a = ap.parse_args()
    if a.cmd == "demo":
        demo()
    elif a.cmd == "sync":
        print(f"الإزاحة: {sync_offset(a.args[0], a.args[1]):.2f} ثانية")
    elif a.cmd == "build":
        with open(a.args[0], encoding="utf-8") as _json_file:
            p = json.load(_json_file)
        print(build_multiclip(p, p.get("output", "مخرج.mp4")))
    elif a.cmd == "proof":
        print(json.dumps(proof(a.args[0]), ensure_ascii=False, indent=1))
    elif a.cmd == "projects":
        print("\n".join(project_list()))
