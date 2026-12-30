#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
استوديو الإنتاج — محرك رندر فيديو عمودي بنظام «الفراغ الأسود والشخصية الواحدة»
النظام مستخرج من تحليل فيديو مرجعي (9:16، 24fps):
  خلفية سوداء، موضوع واحد في الحزام الأوسط، فراغ كبير فوق وتحت،
  شخصية حبرية أبيض/رمادي بلون إبراز واحد، نص عربي قصير على ضربات،
  كلمة مفتاحية ملوّنة، بطاقات مهام مرقمة، دوائر تكبير، علامات صح/خطأ،
  صفوف تقدّم، جدول حبوب، قطع صلب وإيقاع 2-4 ثوانٍ لكل ضربة.

الاستخدام:
  python3 studio.py سكربت.json -o مخرج.mp4
السكربت JSON: انظر قوالب/ ودليل-الاستوديو.txt
"""
import argparse, json, math, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, features

# direction/language/features في PIL تتطلب libraqm؛ عجلة Pillow قد
# تخلو منها حتى مع تثبيت libraqm-dev (CI). لا نفترضها: بلا raqm
# نرسم بلا direction مع تنبيه صريح بدل KeyError، ومع raqm يبقى
# تشكيل العربية واتجاهها صحيحين كما كانا.
_RAQM_AVAILABLE = features.check("raqm")
_RAQM_WARNED = False


def rtl_kwargs(raqm=None):
    """وسائط اتجاه النص العربي حسب دعم libraqm الفعلي."""
    global _RAQM_WARNED
    if raqm is None:
        raqm = _RAQM_AVAILABLE
    if raqm:
        return {"direction": "rtl"}
    if not _RAQM_WARNED:
        _RAQM_WARNED = True
        print("تنبيه: Pillow بلا libraqm — يُرسم النص العربي بلا "
              "direction؛ ثبّت Pillow مبنيًا ضد libraqm لتشكيل صحيح",
              file=sys.stderr)
    return {}

HERE = os.path.dirname(os.path.abspath(__file__))

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("صوت_منصة", os.path.join(HERE, "صوت-منصة.py"))
_صوت = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_صوت)
measure_loudnorm, loudnorm_filter, amix_filter = (
    _صوت.measure_loudnorm, _صوت.loudnorm_filter, _صوت.amix_filter)
loudnorm_chain = _صوت.loudnorm_chain
FONT_CANDIDATES = [
    os.path.expanduser("~/workspace/goals/story-nox-2/files/مكتبة-ملحقات-Story-Nox/04-النصوص-والفونتات/Cairo/Cairo-ExtraBold.ttf"),
    os.path.expanduser("~/.local/share/fonts/Almarai/Almarai-ExtraBold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-ExtraBold.ttf",
]
COLORS = {
    "white": (245, 245, 240), "red": (225, 40, 40), "green": (70, 220, 60),
    "cyan": (40, 190, 230), "orange": (245, 140, 40), "maroon": (120, 30, 40),
    "grey": (170, 170, 175), "dark": (30, 30, 34),
}

def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def ease_out_back(t):
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def ease_out_cubic(t):
    return 1 - (1 - t) ** 3

def clamp01(x):
    return max(0.0, min(1.0, x))

# ---------- الشخصية الحبرية العامة (مولّدة بالكود، ليست أصلًا منسوخًا) ----------
def draw_figure(w=760, h=980, pose="stand", highlight=None, glow=0.0):
    """شخصية ملثمة حبرية أبيض/رمادي على شفافية، منطقة إبراز ملوّنة اختيارية."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = w // 2
    ink, mid, light, shadow = (18, 18, 22, 255), (120, 122, 130, 255), (232, 232, 228, 255), (70, 72, 80, 255)
    maroon = COLORS["maroon"] + (255,)
    # الساقان والحذاء
    for s in (-1, 1):
        d.polygon([(cx + s * 55, 700), (cx + s * 130, 700), (cx + s * 120, 920), (cx + s * 60, 920)], fill=light, outline=ink, width=6)
        d.polygon([(cx + s * 45, 920), (cx + s * 150, 920), (cx + s * 165, 955), (cx + s * 40, 955)], fill=ink)
    # الشورت/الحزام العنابي
    d.polygon([(cx - 165, 560), (cx + 165, 560), (cx + 150, 715), (cx + 40, 715), (cx, 640),
               (cx - 40, 715), (cx - 150, 715)], fill=maroon, outline=ink, width=6)
    # الجذع
    d.polygon([(cx - 190, 300), (cx + 190, 300), (cx + 165, 575), (cx - 165, 575)], fill=light, outline=ink, width=7)
    # عضلات/تظليل حبري
    d.line([(cx, 320), (cx, 560)], fill=shadow, width=5)
    for yy in (400, 470, 535):
        d.arc([cx - 120, yy - 45, cx + 120, yy + 45], 15, 165, fill=shadow, width=5)
    for i in range(26):  # تهشير
        x = cx - 180 + i * 14
        d.line([(x, 330 + (i % 5) * 8), (x - 22, 420 + (i % 5) * 8)], fill=(200, 200, 200, 110), width=3)
    # منطقة الإبراز (قلب/بطن/عين) بنبض توهج
    if highlight:
        col = COLORS.get(highlight, COLORS["green"])
        r = 95 + int(14 * glow)
        glow_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow_img)
        gd.ellipse([cx - r, 430 - r, cx + r, 430 + r], fill=col + (110,))
        img.alpha_composite(glow_img.filter(ImageFilter.GaussianBlur(38)))
        d = ImageDraw.Draw(img)
        for dy in (-52, 8):
            for dx in (-52, 52):
                d.rounded_rectangle([cx + dx - 46, 430 + dy - 26, cx + dx + 46, 430 + dy + 26],
                                    radius=20, fill=col + (255,), outline=ink, width=5)
    # الذراعان حسب الوضعية
    if pose == "shrug":
        arms = [(-1, cx - 345, 430), (1, cx + 345, 430)]
    elif pose == "point":
        arms = [(-1, cx - 265, 640), (1, cx + 350, 330)]
    elif pose == "stop":
        arms = [(-1, cx - 265, 640), (1, cx + 300, 300)]
    else:
        arms = [(-1, cx - 265, 650), (1, cx + 265, 650)]
    for s, hx, hy in arms:
        sx, sy = cx + s * 185, 325
        mx, my = (sx + hx) // 2 + s * 35, (sy + hy) // 2
        d.line([(sx, sy), (mx, my), (hx, hy)], fill=light, width=74, joint="curve")
        d.line([(sx, sy), (mx, my), (hx, hy)], fill=ink, width=4)
        d.ellipse([hx - 42, hy - 42, hx + 42, hy + 42], fill=light, outline=ink, width=6)
        for f in range(4):  # أصابع مبسطة
            d.line([(hx + s * (f * 16 - 24), hy - 30), (hx + s * (f * 16 - 24), hy - 62)], fill=light, width=13)
    # الرأس الملثم والغطاء
    d.polygon([(cx - 130, 300), (cx - 105, 95), (cx, 30), (cx + 105, 95), (cx + 130, 300),
               (cx + 70, 250), (cx - 70, 250)], fill=mid, outline=ink, width=7)
    d.ellipse([cx - 92, 85, cx + 92, 285], fill=(28, 28, 34, 255), outline=ink, width=6)
    for s in (-1, 1):  # عينان
        d.ellipse([cx + s * 42 - 17, 160, cx + s * 42 + 17, 182], fill=(245, 245, 240, 255))
    d.arc([cx - 95, 60, cx + 95, 300], 200, 340, fill=shadow, width=8)
    return img

def draw_door(w=620, h=940, glow=0.0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([70, 30, w - 70, h - 20], fill=(38, 40, 46, 255), outline=(210, 210, 205, 255), width=8)
    for i in range(4):
        y = 90 + i * 205
        d.rectangle([120, y, w - 120, y + 160], outline=(120, 122, 130, 255), width=6)
    r = int(26 + 10 * glow)
    d.ellipse([w - 165 - r, h // 2 - r, w - 165 + r, h // 2 + r], fill=COLORS["red"] + (255,), outline=(15, 15, 18, 255), width=5)
    return img

def draw_calendar(w=640, h=760, mark_day=28):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([30, 60, w - 30, h - 30], radius=26, fill=(238, 238, 234, 255), outline=(15, 15, 18, 255), width=7)
    d.rectangle([30, 60, w - 30, 165], fill=COLORS["maroon"] + (255,))
    for i in range(6):
        x = 95 + i * 92
        d.ellipse([x - 17, 28, x + 17, 92], outline=(200, 200, 200, 255), width=9)
    day = 1
    for row in range(5):
        for col in range(7):
            if day > 30:
                break
            x, y = 78 + col * 82, 225 + row * 98
            d.rounded_rectangle([x - 33, y - 33, x + 33, y + 33], radius=10, outline=(170, 170, 175, 255), width=3)
            if day == mark_day:
                d.ellipse([x - 40, y - 40, x + 40, y + 40], outline=COLORS["red"] + (255,), width=9)
            day += 1
    return img

# ---------- عناصر النظام ----------
def draw_text_center(d, text, cx, y, size, color, keyword=None, kw_color=None, alpha=255, max_w=940):
    """نص عربي RTL، كلمة مفتاحية ملوّنة إن وجدت داخل النص."""
    f = font(size)
    while d.textlength(text, font=f) > max_w and size > 30:
        size -= 4
        f = font(size)
    if keyword and keyword in text:
        parts = text.split(keyword)
        # قياس الكلي ثم رسم المقاطع من اليمين
        widths = [d.textlength(p, font=f) for p in parts]
        kw_w = d.textlength(keyword, font=f)
        total = sum(widths) + kw_w * (len(parts) - 1)
        x = cx + total / 2
        for i, p in enumerate(parts):
            if p:
                d.text((x, y), p, font=f, fill=color + (alpha,), anchor="ra", **rtl_kwargs())
                x -= widths[i]
            if i < len(parts) - 1:
                d.text((x, y), keyword, font=f, fill=(kw_color or COLORS["green"]) + (alpha,), anchor="ra", **rtl_kwargs())
                x -= kw_w
    else:
        d.text((cx, y), text, font=f, fill=color + (alpha,), anchor="ma", **rtl_kwargs())

_BG = {}
def _bg(W, H):
    if (W, H) not in _BG:
        img = Image.new("RGB", (W, H), (0, 0, 0))
        vig = Image.new("L", (W, H), 0)
        ImageDraw.Draw(vig).ellipse([-W * .35, H * .18, W * 1.35, H * .82], fill=26)
        _BG[(W, H)] = Image.composite(Image.new("RGB", (W, H), (16, 16, 20)), img,
                                       vig.filter(ImageFilter.GaussianBlur(120)))
    return _BG[(W, H)]

def render_scene(scene, t, W, H, cfg):
    """t: تقدم المشهد 0..1"""
    img = _bg(W, H).copy()
    d = ImageDraw.Draw(img, "RGBA")
    dur = scene.get("duration", 3.0)
    sec = t * dur
    motion = scene.get("motion", "pop")
    # حركة دخول: Pop بمقياس، أو Zoom دفع بطيء، أو Shake عند الصدمة
    enter = clamp01(sec / 0.38)
    scale = 0.72 + 0.28 * ease_out_back(enter) if motion == "pop" else 1.0
    if motion == "zoom":
        scale = 0.94 + 0.12 * ease_out_cubic(t)
    dx = dy = 0
    if motion == "shake" and sec < 0.45:
        amp = 16 * (1 - sec / 0.45)
        dx, dy = int(amp * math.sin(sec * 90)), int(amp * math.cos(sec * 75))
    glow = 0.5 + 0.5 * math.sin(sec * 5.2)
    stype = scene.get("type", "figure")
    subject = None
    if stype == "figure":
        subject = draw_figure(pose=scene.get("pose", "stand"), highlight=scene.get("highlight"), glow=glow)
    elif stype == "door":
        subject = draw_door(glow=glow)
    elif stype == "calendar":
        subject = draw_calendar(mark_day=scene.get("mark_day", 28))
    elif stype == "image" and scene.get("image") and os.path.exists(scene["image"]):
        subject = Image.open(scene["image"]).convert("RGBA")
    if subject is not None:
        target_h = int(H * scene.get("subject_h", 0.46) * scale)
        ratio = target_h / subject.height
        subject = subject.resize((max(1, int(subject.width * ratio)), target_h), Image.LANCZOS)
        x = (W - subject.width) // 2 + dx
        y = int(H * scene.get("subject_y", 0.30)) + dy
        img.paste(subject, (x, y), subject)
        d = ImageDraw.Draw(img, "RGBA")
        # دائرة التكبير
        co = scene.get("callout")
        if co:
            p = clamp01((sec - 0.55) / 0.4)
            if p > 0:
                cx = x + int(subject.width * co.get("x", 0.72))
                cy = y + int(subject.height * co.get("y", 0.45))
                r = int(co.get("r", 105) * ease_out_back(p))
                box = (max(0, cx - r // 2), max(0, cy - r // 2), min(W, cx + r // 2), min(H, cy + r // 2))
                zoomed = img.crop(box).resize((r * 2, r * 2), Image.LANCZOS)
                mask = Image.new("L", (r * 2, r * 2), 0)
                ImageDraw.Draw(mask).ellipse([0, 0, r * 2, r * 2], fill=255)
                zx, zy = min(W - r * 2 - 30, cx + 60), max(40, cy - r * 2 - 40)
                img.paste(zoomed, (zx, zy), mask)
                d = ImageDraw.Draw(img, "RGBA")
                d.ellipse([zx, zy, zx + r * 2, zy + r * 2], outline=COLORS["white"] + (255,), width=7)
                d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], outline=COLORS["white"] + (220,), width=5)
                d.line([(cx + 24, cy - 24), (zx + 30, zy + r * 2 - 30)], fill=COLORS["white"] + (200,), width=5)
    if stype == "progression":
        n = scene.get("count", 4)
        for i in range(n):
            p = clamp01((sec - i * 0.35) / 0.35)
            if p <= 0:
                continue
            fig = draw_figure(pose="stand", highlight=scene.get("highlight") if i == n - 1 else None, glow=glow)
            th = int(H * 0.30 * (0.8 + 0.2 * ease_out_back(p)))
            fig = fig.resize((int(fig.width * th / fig.height), th), Image.LANCZOS)
            x = int(W * (0.08 + i * (0.84 / max(1, n - 1))) - fig.width / 2) if n > 1 else (W - fig.width) // 2
            img.paste(fig, (x, int(H * 0.36)), fig)
        d = ImageDraw.Draw(img, "RGBA")
    if stype == "checklist":
        items = scene.get("items", [])
        for i, item in enumerate(items):
            p = clamp01((sec - 0.4 - i * 0.55) / 0.3)
            if p <= 0:
                continue
            y = int(H * 0.36) + i * 118
            ok = item.get("ok", True)
            col = COLORS["green"] if ok else COLORS["red"]
            mx = int(W * 0.82)
            if ok:
                d.line([(mx - 34, y + 8), (mx - 8, y + 36), (mx + 42, y - 34)], fill=col + (255,), width=16, joint="curve")
            else:
                d.line([(mx - 30, y - 30), (mx + 30, y + 30)], fill=col + (255,), width=16)
                d.line([(mx + 30, y - 30), (mx - 30, y + 30)], fill=col + (255,), width=16)
            draw_text_center(d, item.get("text", ""), int(W * 0.44), y - 34, 56, COLORS["white"],
                             alpha=int(255 * p), max_w=int(W * 0.62))
    if stype == "schedule":
        rows = scene.get("rows", [])
        for i, row in enumerate(rows):
            p = clamp01((sec - 0.35 - i * 0.45) / 0.3)
            if p <= 0:
                continue
            y = int(H * 0.34) + i * 122
            col = COLORS.get(row.get("color", "green"), COLORS["green"])
            draw_text_center(d, row.get("label", ""), int(W * 0.72), y - 32, 52, COLORS["white"], max_w=int(W * .4))
            d.rounded_rectangle([int(W * .14), y - 44, int(W * .46), y + 44], radius=44,
                                outline=col + (255,), width=5)
            draw_text_center(d, row.get("value", ""), int(W * 0.30), y - 32, 50, col, max_w=int(W * .3))
    # بطاقة مهمة/يوم يمينًا
    label = scene.get("label")
    if label:
        p = clamp01((sec - 0.3) / 0.3)
        if p > 0:
            col = COLORS.get(scene.get("label_color", "green"), COLORS["green"])
            f = font(64)
            tw = d.textlength(label, font=f)
            x = W - 70 - tw * ease_out_back(p)
            d.text((W - 70, int(H * (0.255 if stype in ("checklist", "schedule") else 0.335))), label, font=f, fill=col + (255,), anchor="ra", **rtl_kwargs())
    # نص الضربة
    text = scene.get("text")
    if text:
        p = clamp01((sec - scene.get("text_delay", 0.25)) / 0.28)
        if p > 0:
            size = int(scene.get("text_size", 66) * (0.82 + 0.18 * ease_out_back(p)))
            draw_text_center(d, text, W // 2, int(H * scene.get("text_y", 0.795)), size,
                             COLORS["white"], keyword=scene.get("keyword"),
                             kw_color=COLORS.get(scene.get("keyword_color", "red"), COLORS["red"]),
                             alpha=int(255 * min(1, p * 1.6)), max_w=int(W * 0.9))
    # الشعار والمعرف
    if cfg.get("brand"):
        f = font(40)
        d.text((W - 56, int(H * 0.115)), cfg["brand"], font=f, fill=(235, 235, 230, 255), anchor="ra")
    if cfg.get("handle"):
        f = font(38)
        d.text((W - 56, int(H * 0.885)), cfg["handle"], font=f, fill=(220, 220, 215, 235), anchor="ra")
    # تلاشي خروج اختياري
    if scene.get("fade_out") and t > 0.88:
        a = int(255 * (t - 0.88) / 0.12)
        d.rectangle([0, 0, W, H], fill=(0, 0, 0, a))
    return img

# ---------- الصوت: مؤثرات مولّدة + تعليق اختياري ----------
def synth_sfx(kind, sr=48000):
    if kind in (None, "none"):
        return np.zeros(0, dtype=np.float32)
    if kind == "hit":
        t = np.arange(int(sr * 0.55)) / sr
        return (np.sin(2 * np.pi * (120 - 70 * t) * t) * np.exp(-t * 9) * 0.85).astype(np.float32)
    if kind == "pop":
        t = np.arange(int(sr * 0.16)) / sr
        return (np.sin(2 * np.pi * (420 + 900 * t) * t) * np.exp(-t * 26) * 0.5).astype(np.float32)
    if kind == "check":
        t = np.arange(int(sr * 0.35)) / sr
        return ((np.sin(2 * np.pi * 880 * t) + 0.6 * np.sin(2 * np.pi * 1320 * t)) *
                np.exp(-t * 11) * 0.32).astype(np.float32)
    if kind == "whoosh":
        n = int(sr * 0.6)
        noise = np.random.default_rng(7).normal(0, 1, n)
        env = np.sin(np.pi * np.arange(n) / n) ** 2
        sm = np.convolve(noise, np.ones(240) / 240, mode="same")
        return (sm * env * 2.4).astype(np.float32)
    if kind == "heartbeat":
        out = np.zeros(int(sr * 0.9), dtype=np.float32)
        for off, amp in ((0, .9), (0.28, .65)):
            t = np.arange(int(sr * 0.22)) / sr
            seg = (np.sin(2 * np.pi * 58 * t) * np.exp(-t * 16) * amp).astype(np.float32)
            out[int(off * sr):int(off * sr) + len(seg)] += seg
        return out
    return np.zeros(0, dtype=np.float32)

def build_audio(scenes, total, sr=48000):
    track = np.zeros(int(total * sr) + sr, dtype=np.float32)
    # نبض/درون خفيف متقطع لا موسيقى مستمرة (قاعدة المستخدم)
    cursor = 0.0
    for sc in scenes:
        sfx = synth_sfx(sc.get("sfx", "pop"))
        at = int((cursor + sc.get("sfx_at", 0.08)) * sr)
        if len(sfx):
            track[at:at + len(sfx)] += sfx
        if sc.get("type") == "checklist":
            for i in range(len(sc.get("items", []))):
                s = synth_sfx("check")
                at = int((cursor + 0.4 + i * 0.55) * sr)
                track[at:at + len(s)] += s
        cursor += sc.get("duration", 3.0)
    return np.clip(track[:int(total * sr)], -0.95, 0.95)

def main():
    ap = argparse.ArgumentParser(description="استوديو الإنتاج")
    ap.add_argument("script")
    ap.add_argument("-o", "--out", default="مخرج-الاستوديو.mp4")
    args = ap.parse_args()
    with open(args.script, encoding="utf-8") as f:
        cfg = json.load(f)
    W, H, fps = cfg.get("width", 1080), cfg.get("height", 1920), cfg.get("fps", 24)
    scenes = cfg["scenes"]
    total = sum(s.get("duration", 3.0) for s in scenes)
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "sfx.wav")
        audio = build_audio(scenes, total)
        pcm = (audio * 32767).astype("<i2")
        import wave
        with wave.open(wav, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(48000)
            wf.writeframes(pcm.tobytes())
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", wav]
        # تمريرتا loudnorm: نرندر الصورة والمكساج أولًا لملف مؤقت،
        # نقيس، ثم نطبّق measured_* + aresample=48000. المنصة من
        # cfg["platform"] (افتراضي -16/-1.5، يوتيوب/ريلز -14/-1).
        platform = cfg.get("platform") or cfg.get("منصة")
        raw = os.path.join(td, "raw.mp4")
        vo = cfg.get("voiceover")
        if vo and os.path.exists(vo):
            cmd += ["-i", vo, "-filter_complex",
                    f"[1:a][2:a]{amix_filter(2, duration='first', weights='0.7 1')}[a]",
                    "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                "-c:a", "aac", "-b:a", "160k", "-t", str(total), raw]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n = 0
        for sc in scenes:
            frames = int(round(sc.get("duration", 3.0) * fps))
            for i in range(frames):
                frame = render_scene(sc, i / max(1, frames - 1), W, H, cfg)
                proc.stdin.write(frame.tobytes())
                n += 1
        proc.stdin.close()
        proc.wait()
        if proc.returncode != 0:
            sys.exit(f"ffmpeg failed {proc.returncode}")
        # raw دائمًا فيه مسار صوت (مكساج sfx/voiceover) فلا حالة
        # بلا مسار هنا؛ الصامت تمامًا يتخطاه loudnorm_chain ويُبلّغ.
        chain = loudnorm_chain(["-i", raw], platform=platform)
        r = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", raw, "-map", "0:v",
             "-map", "0:a", "-c:v", "copy",
             "-af", chain or "aresample=48000",
             "-c:a", "aac", "-b:a", "160k", args.out],
            capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"ffmpeg loudnorm failed {r.returncode}: {r.stderr[-500:]}")
    print(f"تم: {args.out} | {W}x{H} | {fps}fps | {total:.1f}s | {n} فريم")

if __name__ == "__main__":
    main()
