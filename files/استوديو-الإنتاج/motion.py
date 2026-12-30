#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motion.py — مكتبة موشن بسيط ثنائي الأبعاد (Story Nox، Linux، بالكود فقط)
=========================================================================
لا ثري دي ولا EffectCraft: فريمات PIL + ffmpeg.
 - انتقالات مكتبة: fade / whip (خفيف) / zoom — دالة واحدة transition(a, b, kind, k)
 - عنوان حركي عربي: كلمات تصعد وتظهر تباعًا من اليمين، كلمة صدمة واحدة حمراء،
   شريط سفلي ينمو — draw_kinetic_title(frame, words, t, ...)
 - مشهد صورة بدفع بطيء Ken Burns — scene_frame(img, t, w, h)
 - بناء عينة كاملة بصوت من مكتبة الملحقات — build_motion_sample(...)
الستايل واحد لكل عمل: داكن، نص عاجي، أحمر للصدمة فقط (قواعد-متعلمة.json).
"""
import math, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "مكتبة-ملحقات-Story-Nox")
FONT_CANDIDATES = [
    os.path.normpath(os.path.join(HERE, "..", "مكتبة-ملحقات-Story-Nox", "04-النصوص-والفونتات", "Cairo", "Cairo-ExtraBold.ttf")),
    os.path.join(LIB, "04-النصوص-والفونتات", "Cairo", "Cairo-Bold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
]
IVORY = (232, 224, 205)
RED = (225, 40, 40)


def font(size):
    from PIL import ImageFont
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise FileNotFoundError("لا خط عربي متاح للرندر — أوقف بدل تصدير عربي مكسور؛ المرشحات: " + "، ".join(FONT_CANDIDATES))


def clamp01(x):
    return min(1.0, max(0.0, x))


def ease_inout(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ease_out_cubic(t):
    return 1 - (1 - clamp01(t)) ** 3


def _cover(img, w, h, zoom=1.0, cx=0.5, cy=0.5):
    """قصّ يملأ الإطار مع زوم ومركز قابلين للتحريك."""
    scale = max(w / img.width, h / img.height) * zoom
    nw, nh = max(w, int(img.width * scale)), max(h, int(img.height * scale))
    big = img.resize((nw, nh))
    x = int(min(max(cx * nw - w / 2, 0), nw - w))
    y = int(min(max(cy * nh - h / 2, 0), nh - h))
    return big.crop((x, y, x + w, y + h))


def scene_frame(img, t, w, h, push=0.07):
    """مشهد ثابت بدفع بطيء (zoom in خفيف) + تدرج داكن أسفل لقراءة العنوان."""
    import numpy as np
    from PIL import Image
    frame = _cover(img, w, h, zoom=1.04 + push * ease_inout(t))
    arr = np.asarray(frame).astype(float)
    # تدرج ناعم يبدأ من 45% من الارتفاع بلا حافة حادة
    y = np.linspace(0, 1, h)
    s = np.clip((y - 0.45) / 0.55, 0, 1)
    grad = (1.0 - 0.58 * s * s * (3 - 2 * s))[:, None, None]
    return Image.fromarray((arr * grad).clip(0, 255).astype("uint8"))


def transition(a, b, kind, k):
    """انتقال بين فريمين بنفس المقاس. k من 0 إلى 1.
    fade: ذوبان مع دفع خفيف. whip: انزلاق أفقي سريع + blur حركي (خفيف، 0.4ث).
    zoom: دفع داخل المشهد الأول وذوبان للثاني وهو يقترب (push-through خفيف)."""
    from PIL import Image, ImageFilter
    w, h = a.size
    e = ease_inout(k)
    if kind == "fade":
        return Image.blend(_cover(a, w, h, 1.0 + 0.03 * e),
                           _cover(b, w, h, 1.03 - 0.03 * e), e)
    if kind == "zoom":
        fa = _cover(a, w, h, 1.0 + 0.16 * e)
        fb = _cover(b, w, h, 1.20 - 0.20 * e)
        return Image.blend(fa, fb, e)
    if kind == "slide":
        # دفع هادئ: الأول ينزاح يسارًا والثاني يدخل من اليمين بلا blur
        off = int(e * w)
        canvas = Image.new("RGB", (w, h), (0, 0, 0))
        canvas.paste(_cover(a, w, h, 1.02), (-off, 0))
        canvas.paste(_cover(b, w, h, 1.02), (w - off, 0))
        return canvas
    if kind == "whip":
        off = int(e * w)
        canvas = Image.new("RGB", (w, h), (0, 0, 0))
        canvas.paste(_cover(a, w, h, 1.06), (-off, 0))
        canvas.paste(_cover(b, w, h, 1.06), (w - off, 0))
        blur = 9 * math.sin(math.pi * clamp01(k))
        if blur > 0.6:
            canvas = canvas.filter(ImageFilter.GaussianBlur(blur))
        return canvas
    raise ValueError(f"انتقال غير معروف: {kind} (fade/whip/zoom/slide)")


TRANSITIONS = ("fade", "whip", "zoom", "slide")


def draw_kinetic_title(frame, words, t, shock=None, y_ratio=0.76, size=64,
                       stagger=0.16, rise=30, caption_safe=False):
    """عنوان عربي حركي: كل كلمة تصعد وتظهر تباعًا (يمينًا لليسار).
    words: قائمة كلمات بترتيب القراءة. shock: كلمة واحدة حمراء. t: ثوانٍ منذ بدء العنوان.
    caption_safe: يرفع العنوان فوق منطقة الكابشن (تبدأ ~68% من الارتفاع)
    فلا يتنافس مع كابشن أسفل الشاشة — يُستخدم عند وجود كابشن معًا."""
    if caption_safe:
        y_ratio = min(y_ratio, 0.60)
    from PIL import Image, ImageDraw
    w, h = frame.size
    f = font(size)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    widths = []
    for wd in words:
        bb = d.textbbox((0, 0), wd, font=f)
        widths.append(bb[2] - bb[0])
    gap = int(size * 0.32)
    total = sum(widths) + gap * (len(words) - 1)
    # تصغير تلقائي إن تجاوز العرض الآمن
    if total > w * 0.88:
        return draw_kinetic_title(frame, words, t, shock, y_ratio,
                                  int(size * w * 0.88 / total), stagger, rise, caption_safe)
    x_right = w / 2 + total / 2
    y = int(h * y_ratio)
    for i, (wd, ww) in enumerate(zip(words, widths)):
        k = ease_out_cubic((t - i * stagger) / 0.35)
        if k <= 0:
            x_right -= ww + gap
            continue
        cx = x_right - ww / 2
        cy = y + int(rise * (1 - k))
        col = RED if wd == shock else IVORY
        d.text((cx, cy), wd, font=f, fill=col + (int(255 * k),), anchor="mm",
               stroke_width=3, stroke_fill=(0, 0, 0, int(220 * k)))
        x_right -= ww + gap
    # شريط أحمر ينمو تحت العنوان بعد اكتمال الكلمات
    bk = ease_out_cubic((t - len(words) * stagger) / 0.4)
    if bk > 0:
        bw = int(total * 0.55 * bk)
        d.rectangle([w / 2 - bw / 2, y + size * 0.72, w / 2 + bw / 2,
                     y + size * 0.72 + 5], fill=RED + (230,))
    return Image.alpha_composite(frame.convert("RGBA"), layer).convert("RGB")


def title_overlay_mov(words, out, seconds=2.6, w=720, h=1280, fps=24,
                      shock=None, y_ratio=0.76, size=64, caption_safe=False):
    """عنوان حركي على شفافية (qtrle .mov) لتركيبه فوق أي فيديو بـ overlay."""
    from PIL import Image
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
         "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
         "-c:v", "qtrle", out], stdin=subprocess.PIPE)
    for i in range(int(seconds * fps)):
        t = i / fps
        fade_out = 1.0 if t < seconds - 0.4 else max(0.0, (seconds - t) / 0.4)
        frame = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        # نرسم على أسود ثم نستعيد الشفافية من طبقة العنوان نفسها
        from PIL import ImageDraw
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        tmp = draw_kinetic_title(Image.new("RGB", (w, h), (0, 0, 0)), words, t,
                                 shock=shock, y_ratio=y_ratio, size=size, caption_safe=caption_safe)
        # ألفا تقريبية من الإضاءة: النص فاتح/أحمر على أسود
        import numpy as np
        arr = np.asarray(tmp).astype(int)
        alpha = arr.max(axis=2).clip(0, 255).astype("uint8")
        alpha = (alpha.astype(float) * fade_out).astype("uint8")
        # شريط داكن خلف العنوان حتى يقرأ على خلفية فاتحة
        band = np.zeros((h, w), dtype=float)
        yc = int(h * (min(y_ratio, 0.60) if caption_safe else y_ratio))
        yy = np.arange(h)
        band[:] = (110 * np.clip(1 - np.abs(yy - yc) / (size * 1.6), 0, 1))[:, None]
        band = (band * fade_out).astype("uint8")
        dark = np.zeros_like(arr, dtype="uint8")
        m = alpha > 0
        arr = np.where(m[:, :, None], arr, dark)
        alpha = np.maximum(alpha, band)
        rgba = np.dstack([arr.astype("uint8"), alpha])
        proc.stdin.write(Image.fromarray(rgba, "RGBA").tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("فشل بناء طبقة العنوان الشفافة")
    return out


def build_motion_sample(scenes, out, w=720, h=1280, fps=24, scene_s=3.2,
                        trans_s=0.45, audio_events=(), ambience=None):
    """عينة موشن: مشاهد صور بدفع بطيء + انتقالات مكتبة + عناوين حركية + صوت.
    scenes: [{image, title_words, shock, transition_to_next, tag}]
    audio_events: [(path, at_s, volume)] — تُخلط ثم loudnorm=-16/TP=-1.5."""
    from PIL import Image, ImageDraw
    imgs = [Image.open(s["image"]).convert("RGB") for s in scenes]
    n = len(scenes)
    total_s = n * scene_s - (n - 1) * trans_s
    total_f = int(total_s * fps)
    # توقيت بدء كل مشهد وكل انتقال
    starts = [i * (scene_s - trans_s) for i in range(n)]

    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
    inputs, filters, labels = [], [], []
    idx = 1
    if ambience and os.path.exists(ambience):
        cmd += ["-i", ambience]
        filters.append(f"[{idx}:a]atrim=0:{total_s:.2f},volume=0.18,"
                       f"aresample=48000[a{idx}]")
        labels.append(f"[a{idx}]"); idx += 1
    for path, at, vol in audio_events:
        if not os.path.exists(path):
            continue
        cmd += ["-i", path]
        ms = int(at * 1000)
        filters.append(f"[{idx}:a]adelay={ms}|{ms},volume={vol},"
                       f"aresample=48000[a{idx}]")
        labels.append(f"[a{idx}]"); idx += 1
    if labels:
        filters.append("".join(labels) +
                       f"amix=inputs={len(labels)}:duration=longest:normalize=0,"
                       f"atrim=0:{total_s:.2f},"
                       f"acompressor=threshold=-18dB:ratio=4:attack=5:release=200,"
                       f"aresample=48000[a]")  # العلو يطبَّع بعدها بمرورين
        cmd += ["-filter_complex", ";".join(filters),
                "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-f", "lavfi", "-t", str(total_s), "-i", "anullsrc=r=48000:cl=stereo",
                "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-t", f"{total_s:.2f}", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for fi in range(total_f):
        t = fi / fps
        # أي مشهد/انتقال؟
        frame, tag = None, None
        for i in range(n - 1):
            t0 = starts[i + 1]
            if t0 <= t < t0 + trans_s:
                k = (t - t0) / trans_s
                a = scene_frame(imgs[i], (t - starts[i]) / scene_s, w, h)
                b = scene_frame(imgs[i + 1], (t - starts[i + 1]) / scene_s, w, h)
                kind = scenes[i].get("transition_to_next", "fade")
                frame, tag = transition(a, b, kind, k), kind
                break
        if frame is None:
            i = max(j for j in range(n) if starts[j] <= t)
            frame = scene_frame(imgs[i], (t - starts[i]) / scene_s, w, h)
            sc = scenes[i]
            lt = t - starts[i]
            if sc.get("title_words") and lt > 0.35:
                frame = draw_kinetic_title(
                    frame, sc["title_words"], lt - 0.35,
                    shock=sc.get("shock"), size=sc.get("title_size", 64))
        if tag:  # وسم صغير يثبت نوع الانتقال في العينة
            d = ImageDraw.Draw(frame)
            d.text((18, 16), tag, font=font(26), fill=(200, 200, 200),
                   stroke_width=2, stroke_fill=(0, 0, 0))
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("فشل بناء عينة الموشن")
    if labels:  # تطبيع علو بمرورين حتى لا تتجاوز الذروة بعد AAC
        import audio as audiomod
        audiomod.normalize_loudness(out, out)
    return {"out": out, "duration_s": round(total_s, 2),
            "transitions": [s.get("transition_to_next") for s in scenes[:-1]],
            "scene_starts": [round(s, 2) for s in starts]}
