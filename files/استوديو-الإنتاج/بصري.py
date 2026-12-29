#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
بصري.py — جولة أقوى ب: صورة وB-roll وواجهة وموشن (محلي فقط، بلا مدفوع)
======================================================================
1) كشف وجوه محلي بما هو مثبت أصلًا فقط: OpenCV Haar إن وُجد cv2 وملف
   cascade على الجهاز — بلا تنزيل. إن تعذر: توثيق صريح + بديل حركة
   (صندوق موضوع من فروق الإطارات، مناسب للراوي الملثم أصلًا).
2) B-roll يتجنب عدة عوائق معًا (وجه/موضوع + كابشن + عنوان) ويتدرج
   بالحجم حتى 44%، وإن استحال يقترح قصّة كاملة (cutaway) بدل الخطأ.
3) تلوين تكيفي متعدد الإطارات (وسيط لا إطار واحد) مع حماية قصّ
   الأسود/الأبيض وضبط تشبع حسب المصدر.
4) Auto Frame بمسار مقيد: تنعيم أمامي/خلفي (lookahead)، حد سرعة
   وتسارع، منطقة ميتة، وإبقاء صندوق الموضوع داخل القص قدر الإمكان.
5) موشن بسيط ثنائي الأبعاد: بطاقة فصل + فينييت/حبيبات خفيفة حتمية.
كل الدوال الحسابية نقية قابلة للاختبار؛ الرندر ffmpeg/PIL/numpy فقط.
"""
import glob, importlib.util, io, math, os, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- كشف الوجه
def face_detector_status():
    """حالة كاشف الوجه المحلي دون أي تنزيل: cv2؟ cascade على القرص؟"""
    cv2_present = importlib.util.find_spec("cv2") is not None
    cascades = []
    for pat in ("/usr/share/opencv*/haarcascades/haarcascade_frontalface*.xml",
                "/usr/local/share/opencv*/haarcascades/haarcascade_frontalface*.xml",
                os.path.expanduser("~/.local/share/opencv*/haarcascades/"
                                   "haarcascade_frontalface*.xml")):
        cascades += glob.glob(pat)
    if cv2_present:
        try:
            import cv2
            d = getattr(cv2, "data", None)
            base = getattr(d, "haarcascades", "") if d else ""
            if base:
                cascades += glob.glob(os.path.join(
                    base, "haarcascade_frontalface*.xml"))
        except Exception:
            pass
    return {"cv2_installed": cv2_present,
            "haar_cascades_found": sorted(set(cascades)),
            "usable": bool(cv2_present and cascades),
            "fallback": "صندوق موضوع بالحركة (motion_subject_boxes)"}


def detect_faces_haar(frame_rgb):
    """وجوه Haar إن توفر cv2+cascade، وإلا [] مع سبب في status.
    frame_rgb: مصفوفة numpy HxWx3. يعيد [(x0,y0,x1,y1),...] بالبكسل."""
    st = face_detector_status()
    if not st["usable"]:
        return []
    import cv2
    gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)
    clf = cv2.CascadeClassifier(st["haar_cascades_found"][0])
    faces = clf.detectMultiScale(gray, 1.1, 5, minSize=(40, 40))
    return [(int(x), int(y), int(x + w), int(y + h)) for x, y, w, h in faces]


def motion_subject_boxes(frames_gray, thresh=18.0, min_frac=0.002,
                         expand=0.18):
    """بديل الحركة: صندوق موضوع لكل إطار من فروق متتالية (numpy فقط).

    frames_gray: قائمة مصفوفات رمادية بنفس المقاس. الصندوق هو حدود
    البكسلات المتحركة فوق العتبة بعد تجاهل أطراف 2% (ضجيج حواف)،
    موسّعًا بهامش expand (رأس/كتفان). إطار بلا حركة كافية يعيد آخر
    صندوق معروف أو None. يعيد [{box:(x0,y0,x1,y1)|None, cx, cy, conf}]
    بإحداثيات نسبية 0..1 حتى يعمل على أي مقاس رندر."""
    import numpy as np
    out, last = [], None
    prev = None
    for fr in frames_gray:
        a = np.asarray(fr, dtype=float)
        h, w = a.shape
        box, conf = None, 0.0
        if prev is not None and prev.shape == a.shape:
            diff = np.abs(a - prev)
            my, mx = int(h * 0.02), int(w * 0.02)
            core = diff[my:h - my or h, mx:w - mx or w]
            mask = core > thresh
            frac = float(mask.mean()) if mask.size else 0.0
            conf = min(1.0, frac / 0.05)
            if frac >= min_frac:
                ys, xs = np.where(mask)
                # حدود متينة: مئويات 2/98 ضد بكسلات شاذة بعيدة
                x0, x1 = np.percentile(xs, [2, 98])
                y0, y1 = np.percentile(ys, [2, 98])
                x0 = (x0 + mx) / w; x1 = (x1 + mx) / w
                y0 = (y0 + my) / h; y1 = (y1 + my) / h
                ex = (x1 - x0) * expand; ey = (y1 - y0) * expand
                box = (max(0.0, x0 - ex), max(0.0, y0 - ey),
                       min(1.0, x1 + ex), min(1.0, y1 + ey))
                last = box
        if box is None:
            box = last
        if box:
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        else:
            cx, cy = 0.5, 0.5
        out.append({"box": tuple(round(v, 4) for v in box) if box else None,
                    "cx": round(float(cx), 4), "cy": round(float(cy), 4),
                    "conf": round(float(conf), 3)})
        prev = a
    return out


def median_subject_box(boxes):
    """صندوق موضوع وسيط عبر الزمن (لثبات موضع B-roll طوال النافذة)."""
    import statistics
    valid = [b["box"] for b in boxes if b.get("box")]
    if not valid:
        return None
    return tuple(round(statistics.median([b[i] for b in valid]), 4)
                 for i in range(4))


# ---------------------------------------------------------------- B-roll
def _overlap(a, b):
    return (max(0, min(a[2], b[2]) - max(a[0], b[0])) *
            max(0, min(a[3], b[3]) - max(a[1], b[1])))


def broll_placement_v2(width, height, avoid_boxes=(), broll_aspect=16 / 9,
                       caption_zone_top=None, title_zone=None,
                       min_frac=0.44):
    """موضع B-roll يتجنب كل العوائق + الكابشن + منطقة عنوان اختيارية.

    avoid_boxes: صناديق بكسل (وجه/موضوع). يتدرج العرض 84%→44% ويختار
    أكبر نافذة صفرية التقاطع، مفضّلًا الأعلى والأقرب للوسط. إن استحال
    كل شيء يعيد mode=cutaway (قصّة كاملة الشاشة) بدل رفع خطأ — قرار
    مونتاج صالح بدل كسر البناء. دالة نقية."""
    if caption_zone_top is None:
        caption_zone_top = int(height * 0.68)
    obstacles = []
    for b in avoid_boxes or ():
        if b:
            obstacles.append((b[0] - 12, b[1] - 12, b[2] + 12, b[3] + 12))
    if title_zone:
        obstacles.append(tuple(title_zone))
    border = 4
    frac = 0.84
    while frac >= min_frac - 1e-9:
        box_w = int(width * frac)
        box_h = int(box_w / broll_aspect)
        max_y = caption_zone_top - box_h - 2 * border - 24
        if max_y >= int(height * 0.03):
            xs = sorted({int(width * 0.04), (width - box_w) // 2,
                         width - box_w - int(width * 0.04)})
            ys = list(range(int(height * 0.03), max_y + 1, 16)) + [max_y]
            cands = []
            for x in xs:
                for y in ys:
                    rect = (x - border, y - border,
                            x + box_w + border, y + box_h + border)
                    if rect[0] < 0 or rect[2] > width:
                        continue
                    if any(_overlap(rect, o) > 0 for o in obstacles):
                        continue
                    cands.append((y, abs(x + box_w / 2 - width / 2), x))
            if cands:
                cands.sort()
                y, _, x = cands[0]
                rect = (x - border, y - border,
                        x + box_w + border, y + box_h + border)
                return {"mode": "window", "x": x, "y": y, "width": box_w,
                        "height": box_h, "border": border,
                        "bottom": rect[3],
                        "caption_zone_top": caption_zone_top,
                        "gap_to_caption_px": caption_zone_top - rect[3],
                        "overlap_px": sum(_overlap(rect, o)
                                          for o in obstacles),
                        "strategy": f"نافذة {round(frac * 100)}% تتجنب "
                                    f"{len(obstacles)} عائقًا والكابشن"}
        frac = round(frac - 0.08, 2)
    return {"mode": "cutaway", "x": 0, "y": 0, "width": width,
            "height": height, "border": 0, "bottom": height,
            "caption_zone_top": caption_zone_top, "gap_to_caption_px": 0,
            "overlap_px": 0,
            "strategy": "لا نافذة آمنة — قصّة B-roll كاملة الشاشة "
                        "(الكابشن يبقى فوقها في الأسفل)"}


# ---------------------------------------------------------------- تلوين
def multi_frame_stats(src, times=(0.5, 1.5, 2.5)):
    """إحصاء وسيط من عدة إطارات (لا يحكم إطار شاذ على اللقطة كلها)."""
    import importlib.util as iu
    spec = iu.spec_from_file_location(
        "برنامج_المونتاج", os.path.join(HERE, "برنامج-المونتاج.py"))
    mod = iu.module_from_spec(spec); spec.loader.exec_module(mod)
    dur = mod.duration(src)
    ts = [min(t, max(0.1, dur - 0.1)) for t in times]
    rows = [mod.frame_stats(src, t) for t in ts]
    import statistics
    med = {k: round(statistics.median([r[k] for r in rows]), 4)
           for k in rows[0]}
    med["frames_sampled"] = len(rows)
    med["sample_times"] = [round(t, 2) for t in ts]
    return med


def adaptive_color_filter_v2(stats, preset="رعب-بارد-محسّن"):
    """تلوين تكيفي v2: سطوع + حماية قصّ + تشبع حسب المصدر. دالة نقية.

    - إضاءة منخفضة: رفع محدود؛ ساطعة: خفض محدود (كما v1 لكن أضيق).
    - قصّ أبيض عالٍ: لا رفع أبدًا + خفض تباين خفيف.
    - قصّ أسود عالٍ: رفع ظلال (gamma) بدل سطوع عام يغسل الصورة.
    - تشبع مصدر عالٍ أصلًا: تخفيف إضافي حتى لا تصرخ الألوان."""
    import importlib.util as iu
    spec = iu.spec_from_file_location(
        "برنامج_المونتاج", os.path.join(HERE, "برنامج-المونتاج.py"))
    mod = iu.module_from_spec(spec); spec.loader.exec_module(mod)
    base = mod.COLOR_PRESETS.get(preset, "null")
    if base == "null":
        return base, {"brightness": 0.0, "gamma": 1.0, "extra_saturation": 1.0}
    luma = float(stats.get("mean_luma", 0.35))
    white = float(stats.get("white_clip_pct", 0))
    black = float(stats.get("black_clip_pct", 0))
    sat = float(stats.get("mean_saturation", 0.1))
    adj = max(-0.04, min(0.05, (0.32 - luma) * 0.30))
    if white > 3.0:
        adj = min(adj, -0.02)
    gamma = 1.12 if black > 8.0 else (1.06 if black > 4.0 else 1.0)
    if gamma > 1.0:
        adj = min(adj, 0.02)  # الظلال تُرفع بالغاما لا بالسطوع العام
    extra_sat = 0.88 if sat > 0.22 else (0.94 if sat > 0.15 else 1.0)
    parts = [f"eq=brightness={adj:.3f}:gamma={gamma:.2f}"]
    if extra_sat != 1.0:
        parts.append(f"hue=s={extra_sat:.2f}")
    return ",".join(parts) + "," + base, {
        "brightness": round(adj, 3), "gamma": gamma,
        "extra_saturation": extra_sat,
        "reason": f"luma={luma} white_clip={white}% black_clip={black}% "
                  f"sat={sat}"}


# ---------------------------------------------------------------- Auto Frame
def plan_autoframe_path(subjects, crop_frac=0.5625, max_step=0.010,
                        max_accel=0.0025, deadzone=0.008):
    """مسار مركز قص أفقي مقيد السرعة/التسارع مع نظر أمامي.

    subjects: ناتج motion_subject_boxes (cx/conf/box نسبية).
    crop_frac: عرض القص نسبة لعرض المصدر (9:16 من 16:9 ≈ 0.316؛
    من مصدر عمودي أضيق... يُمرَّر من المستدعي).
    تنعيم متماثل (أمامي+خلفي) يمنع التأخر خلف الحركة، ثم قيود
    سرعة/تسارع تمنع القفز، وثقة منخفضة = ثبات. دالة نقية.
    يعيد (مسار, أكبر خطوة, نسبة إطارات الموضوع داخل القص)."""
    if not subjects:
        return [], 0.0, 0.0
    targets, prev_t = [], 0.5
    for s in subjects:
        t = s["cx"] if s["conf"] >= 0.15 else prev_t
        # إبقاء صندوق الموضوع داخل القص: المركز محصور بحيث لا يخرج
        if s.get("box"):
            lo = s["box"][2] - crop_frac / 2
            hi = s["box"][0] + crop_frac / 2
            if lo <= hi:
                t = min(max(t, lo), hi)
        half = crop_frac / 2
        t = min(max(t, half), 1 - half) if crop_frac < 1 else 0.5
        targets.append(t); prev_t = t
    # تنعيم متماثل بنافذة 13 (lookahead فعلي بلا تأخر طوري)
    sm = []
    for i in range(len(targets)):
        lo, hi = max(0, i - 6), min(len(targets), i + 7)
        sm.append(sum(targets[lo:hi]) / (hi - lo))
    out, pos, vel, max_seen = [], sm[0], 0.0, 0.0
    for i, base_target in enumerate(sm):
        # قيادة تنبؤية: الهدف يتقدم نحو موضع الموضوع بعد 6 إطارات
        # حتى لا تتأخر الكاميرا خلف حركة مستمرة (حد السرعة يبقى حاكمًا)
        ahead = sm[min(i + 6, len(sm) - 1)]
        target = base_target + 0.6 * (ahead - base_target)
        delta = target - pos
        if abs(delta) < deadzone and i > 0:
            delta = 0.0
        want = max(-max_step, min(max_step, delta))
        vel = max(vel - max_accel, min(vel + max_accel, want))
        pos = min(1.0, max(0.0, pos + vel))
        max_seen = max(max_seen, abs(vel))
        out.append(round(pos, 4))
    inside = 0
    for s, cx in zip(subjects, out):
        if not s.get("box"):
            inside += 1
            continue
        lo, hi = cx - crop_frac / 2, cx + crop_frac / 2
        if s["box"][0] >= lo - 0.02 and s["box"][2] <= hi + 0.02:
            inside += 1
    return out, round(max_seen, 4), round(inside / len(subjects), 3)


def autoframe_v2(src, out, w=720, h=1280, seconds=4.0, start=0.0):
    """Auto Frame v2: تحليل حركة مصغر + مسار مقيد + رندر PIL/ffmpeg.
    يحفظ صوت المصدر. يعيد إحصاء المسار والموضوع."""
    import numpy as np
    from PIL import Image
    fps = 24
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", src,
             "-t", str(seconds), "-vf", f"fps={fps},scale=960:-2",
             os.path.join(td, "f%04d.png")], check=True)
        files = sorted(os.listdir(td))
        if not files:
            raise RuntimeError("لا فريمات Auto Frame")
        grays, imgs = [], []
        for f in files:
            im = Image.open(os.path.join(td, f)).convert("RGB")
            imgs.append(im)
            grays.append(np.asarray(im.convert("L"), dtype=float))
        subjects = motion_subject_boxes(grays)
        src_w, src_h = imgs[0].size
        crop_w = int(src_h * w / h)
        crop_frac = min(1.0, crop_w / src_w)
        path, max_step, inside = plan_autoframe_path(subjects, crop_frac)
        has_audio = bool(subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a",
             "-show_entries", "stream=index", "-of", "csv=p=0", src],
            capture_output=True, text=True).stdout.strip())
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps),
               "-i", "-"]
        if has_audio:
            cmd += ["-ss", str(start), "-i", src, "-map", "0:v",
                    "-map", "1:a", "-c:a", "aac", "-t", str(seconds),
                    "-shortest"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast",
                "-pix_fmt", "yuv420p", out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for im, cx in zip(imgs, path):
            if crop_w >= im.width:
                crop = im.resize((w, h))
            else:
                x = int(min(max(cx * im.width - crop_w / 2, 0),
                            im.width - crop_w))
                crop = im.crop((x, 0, x + crop_w, im.height)).resize((w, h))
            proc.stdin.write(crop.tobytes())
        proc.stdin.close(); proc.wait()
        if proc.returncode != 0:
            raise RuntimeError("فشل ترميز Auto Frame v2")
    return {"frames": len(files), "fps": fps, "size": [w, h],
            "crop_frac_of_source": round(crop_frac, 3),
            "center_start": path[0], "center_end": path[-1],
            "center_min": min(path), "center_max": max(path),
            "max_step_per_frame": max_step,
            "subject_inside_crop_ratio": inside,
            "mean_motion_confidence": round(
                sum(s["conf"] for s in subjects) / len(subjects), 3),
            "median_subject_box": median_subject_box(subjects),
            "audio_preserved": has_audio}


# ---------------------------------------------------------------- موشن بسيط
def apply_vignette_grain(frame, t=0.0, strength=0.35, grain=4.0):
    """فينييت ناعم + حبيبات فيلم خفيفة حتمية (بذرة من t، لا عشوائية
    حرة) — لمسة سينمائية بلا ثري دي وبلا وميض مزعج."""
    import numpy as np
    from PIL import Image
    arr = np.asarray(frame).astype(float)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 +
                ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    vig = 1.0 - strength * np.clip(r - 0.45, 0, 1) ** 2
    rng = np.random.default_rng(int(t * 24) + 7)
    noise = rng.normal(0, grain, (h, w, 1))
    out = arr * vig[:, :, None] + noise
    return Image.fromarray(out.clip(0, 255).astype("uint8"))


def draw_chapter_card(frame, number, title, t, duration=2.4, y_ratio=0.30):
    """بطاقة فصل ثنائية الأبعاد: رقم صغير أحمر + عنوان عربي يصعد +
    خط ينمو، دخول/خروج ناعم. t ثوانٍ منذ بدء البطاقة."""
    import motion
    from PIL import Image, ImageDraw
    w, h = frame.size
    fade_in = motion.ease_out_cubic(t / 0.45)
    fade_out = 1.0 if t < duration - 0.4 else max(0.0, (duration - t) / 0.4)
    alpha = fade_in * fade_out
    if alpha <= 0:
        return frame
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rise = int(26 * (1 - fade_in))
    cy = int(h * y_ratio) + rise
    d.text((w / 2, cy - 64), f"الفصل {number}", font=motion.font(34),
           fill=motion.RED + (int(255 * alpha),), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, int(200 * alpha)))
    d.text((w / 2, cy), title, font=motion.font(58),
           fill=motion.IVORY + (int(255 * alpha),), anchor="mm",
           stroke_width=3, stroke_fill=(0, 0, 0, int(220 * alpha)))
    line_w = int(w * 0.42 * motion.ease_out_cubic((t - 0.25) / 0.6))
    if line_w > 0:
        d.rectangle([w / 2 - line_w / 2, cy + 52, w / 2 + line_w / 2,
                     cy + 57], fill=motion.RED + (int(235 * alpha),))
    return Image.alpha_composite(
        frame.convert("RGBA"), layer).convert("RGB")
