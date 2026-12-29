# -*- coding: utf-8 -*-
"""اختبارات مميزات-رؤية + عينة تتبع/كابشن + أرقام دقة + 0022.
تشغيل: python3 اختبارات-رؤية.py  (من أي مجلد)"""
import importlib.util as iu
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.normpath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")


def load(name, path):
    spec = iu.spec_from_file_location(name, path)
    mod = iu.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


vision = load("vision_features", os.path.join(FINAL, "مميزات-رؤية.py"))
fix = load("fix_audio_caption", os.path.join(FINAL, "إصلاح-صوت-وكابشن.py"))
basri = load("basri", os.path.join(STUDIO, "بصري.py"))

results = {"checks": [], "metrics": {}}


def check(name, ok, detail=""):
    results["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)})
    print(("PASS" if ok else "FAIL"), name, detail)


def iou(a, b):
    x = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = x * y
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0


SKINS = [(240, 200, 170), (220, 170, 135), (190, 140, 105),
         (160, 110, 80), (125, 85, 60), (95, 62, 45)]
BGS = [(30, 34, 48), (52, 44, 38), (24, 40, 36), (70, 66, 60), (18, 18, 24)]


def draw_face(w, h, cx, cy, fw, skin, bg, eyes=True):
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    fh = fw * 1.25
    box = [cx - fw / 2, cy - fh / 2, cx + fw / 2, cy + fh / 2]
    d.ellipse(box, fill=skin)
    if eyes:
        for s in (-1, 1):
            ex, ey = cx + s * fw * 0.20, cy - fh * 0.10
            d.ellipse([ex - fw * 0.07, ey - fh * 0.045,
                       ex + fw * 0.07, ey + fh * 0.045], fill=(25, 18, 15))
        d.arc([cx - fw * 0.18, cy + fh * 0.08, cx + fw * 0.18,
               cy + fh * 0.30], 15, 165, fill=(90, 50, 45), width=3)
    return np.asarray(im), [box[0] / w, box[1] / h, box[2] / w, box[3] / h]


# ------------------------------------------------ 1) دقة على مرسوم
rng = np.random.default_rng(7)
pos_hit, pos_ious, pos_conf = 0, [], []
N_POS = 24
for i in range(N_POS):
    w, h = 640, 800
    fw = rng.uniform(150, 260)
    cx = rng.uniform(0.3, 0.7) * w
    cy = rng.uniform(0.3, 0.6) * h
    frame, gt = draw_face(w, h, cx, cy, fw, SKINS[i % len(SKINS)],
                          BGS[i % len(BGS)])
    best = vision.detect_in_frame(frame)["best"]
    if best and best["kind"] == "face_like":
        v = iou(best["box_rel"], gt)
        pos_ious.append(v); pos_conf.append(best["conf"])
        pos_hit += v >= 0.5
neg_fp, N_NEG = 0, 24
for i in range(N_NEG):
    w, h = 640, 800
    kind = i % 6
    if kind == 0:
        frame = np.full((h, w, 3), BGS[i % len(BGS)], dtype=np.uint8)
    elif kind == 1:   # كتلة بشرة بلا عينين
        frame, _ = draw_face(w, h, w / 2, h / 2, 220, SKINS[i % 6],
                             BGS[i % 5], eyes=False)
    elif kind == 2:   # مستطيل خشبي بلون قريب للبشرة
        im = Image.new("RGB", (w, h), BGS[i % 5]); d = ImageDraw.Draw(im)
        d.rectangle([200, 200, 440, 520], fill=(196, 150, 104))
        frame = np.asarray(im)
    elif kind == 3:   # دوائر ملوّنة
        im = Image.new("RGB", (w, h), BGS[i % 5]); d = ImageDraw.Draw(im)
        for k in range(5):
            x, y = 80 + k * 110, 200 + (k % 3) * 160
            d.ellipse([x, y, x + 90, y + 90],
                      fill=[(180, 60, 60), (60, 120, 180), (200, 180, 60),
                            (80, 170, 90), (150, 80, 170)][k])
        frame = np.asarray(im)
    elif kind == 4:   # وجه بعين واحدة (جانبي تقريبًا) — يُرفض أو لا يُدّعى
        frame, _ = draw_face(w, h, w / 2, h / 2, 220, SKINS[i % 6],
                             BGS[i % 5], eyes=False)
        im = Image.fromarray(frame); d = ImageDraw.Draw(im)
        d.ellipse([w / 2 - 60, h / 2 - 40, w / 2 - 25, h / 2 - 15],
                  fill=(25, 18, 15))
        frame = np.asarray(im)
    else:             # ضجيج
        frame = rng.integers(0, 255, (h, w, 3), dtype=np.uint8)
    res = vision.detect_in_frame(frame)
    if res["best"] and res["best"]["kind"] == "face_like":
        neg_fp += 1
results["metrics"]["drawn_faces"] = {
    "positives": N_POS, "detected_iou>=0.5": int(pos_hit),
    "recall": round(pos_hit / N_POS, 3),
    "mean_iou_detected": round(float(np.mean(pos_ious)), 3) if pos_ious else 0,
    "mean_conf": round(float(np.mean(pos_conf)), 3) if pos_conf else 0,
    "negatives": N_NEG, "face_false_positives": int(neg_fp),
    "fp_rate": round(neg_fp / N_NEG, 3)}
check("دقة مرسوم: استدعاء وجوه >=0.85", pos_hit / N_POS >= 0.85,
      results["metrics"]["drawn_faces"])
check("دقة مرسوم: إنذار كاذب وجه <=0.1", neg_fp / N_NEG <= 0.1, neg_fp)

# ------------------------------------------------ 2) رفض صادق
blank = np.full((800, 640, 3), (20, 20, 26), dtype=np.uint8)
r = vision.detect_in_frame(blank)
check("رفض إطار فارغ", r["refused"] and r["best"] is None, r["reason"])
blob, _ = draw_face(640, 800, 320, 400, 220, SKINS[1], BGS[0], eyes=False)
r = vision.detect_in_frame(blob)
check("رفض كتلة بشرة بلا عينين", r["best"] is None or
      r["best"]["kind"] != "face_like", r["detections"][:1])
pan_a = rng.integers(0, 255, (400, 640, 3), dtype=np.uint8)
pan_b = np.roll(pan_a, 30, axis=1)
r = vision.detect_in_frame(pan_b, pan_a)
check("رفض حركة كاميرا شاملة كموضوع",
      not any(d["kind"] == "subject" and d["accepted"]
              for d in r["detections"]), r["reason"])
check("حالة الكاشف بلا مدفوع/هوية",
      vision.detector_status()["paid_or_download"] is False
      and vision.detector_status()["identity_recognition"] is False,
      vision.detector_status())

# ------------------------------------------------ 3) فيديو موضوع متحرك
W, H, FPS, DUR = 1280, 720, 24, 6.0
src = os.path.join(HERE, "خام-موضوع-متحرك.mp4")
gt = {}   # t -> (cx_rel, head_box_rel)


def person_pos(t):
    cx = 0.20 + 0.60 * (t / DUR)                    # يسار → يمين
    cy = 0.40 + 0.27 * math.sin(t / DUR * math.pi)  # ينزل للأسفل منتصفًا
    return cx, cy


proc = subprocess.Popen(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000",
     "-t", str(DUR), "-c:v", "libx264", "-preset", "veryfast",
     "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src],
    stdin=subprocess.PIPE)
for i in range(int(FPS * DUR)):
    t = i / FPS
    im = Image.new("RGB", (W, H), (26, 30, 44))
    d = ImageDraw.Draw(im)
    for x in range(0, W, 160):                      # أعمدة خلفية ثابتة
        d.rectangle([x, 0, x + 60, H], fill=(38, 44, 62))
    d.rectangle([0, H - 90, W, H], fill=(20, 22, 30))
    cxr, cyr = person_pos(t)
    cx, cy = cxr * W, cyr * H
    d.rounded_rectangle([cx - 70, cy + 55, cx + 70, cy + 300],
                        radius=30, fill=(52, 56, 72))       # جسد
    fw, fh = 110, 138
    d.ellipse([cx - fw / 2, cy - fh / 2, cx + fw / 2, cy + fh / 2],
              fill=SKINS[2])                                 # رأس
    for s in (-1, 1):
        ex, ey = cx + s * fw * 0.20, cy - fh * 0.10
        d.ellipse([ex - 8, ey - 6, ex + 8, ey + 6], fill=(25, 18, 15))
    gt[round(t, 2)] = (cxr, [(cx - fw / 2) / W, (cy - fh / 2) / H,
                             (cx + fw / 2) / W, (cy + fh / 2) / H])
    proc.stdin.write(np.asarray(im).tobytes())
proc.stdin.close(); proc.wait()
check("توليد خام الموضوع المتحرك", proc.returncode == 0
      and os.path.getsize(src) > 10000, src)

track = vision.track_video(src, sample_fps=5.0)
errs = [abs(s["cx"] - person_pos(s["t"])[0])
        for s in track["samples"] if s["accepted"]]
results["metrics"]["moving_subject"] = {
    "coverage": track["coverage"], "kinds": track["kinds"],
    "mean_conf": track["mean_conf_accepted"],
    "cx_mae_rel": round(float(np.mean(errs)), 4) if errs else None,
    "cx_max_err_rel": round(float(np.max(errs)), 4) if errs else None}
check("تتبع موضوع متحرك: تغطية >=0.85", track["coverage"] >= 0.85,
      results["metrics"]["moving_subject"])
check("تتبع: خطأ مركز MAE <=0.05 من العرض",
      errs and float(np.mean(errs)) <= 0.05, results["metrics"]["moving_subject"])

obstacles = vision.obstacles_from_track(track, 720, 1280)
check("عوائق بصيغة الكابشن القائمة",
      obstacles and all(set(o) >= {"name", "start", "end", "box"}
                        and len(o["box"]) == 4 for o in obstacles),
      obstacles[:2])
subjects = vision.autoframe_subjects(track)
path_old, step_old, inside_old = basri.plan_autoframe_path(subjects, 0.316, max_step=0.048)  # 0.01/إطار@24 → /عينة@5
check("توافق Auto Frame القائم plan_autoframe_path",
      len(path_old) == len(subjects) and inside_old >= 0.8,
      {"inside": inside_old, "max_step": step_old})

# ------------------------------------------------ 4) عينة: قص يتبع + كابشن يتجنب
OW, OH = 720, 1280
crop_w = int(H * OW / OH)                    # 405 من 1280
crop_frac = crop_w / W
follow = vision.plan_follow_path(track, crop_frac, max_step=0.035)


def follow_cx(t):
    s = min(follow, key=lambda p: abs(p["t"] - t))
    return s["cx"]


# عوائق في إحداثيات الإخراج لكل ثانية (اتحاد صندوق الموضوع بعد القص)
out_obstacles, events = [], []
texts = ["كان يمشي وحده", "وسمع الصوت خلفه", "توقف فجأة", "ولا واحد رجع",
         "الخطوات تقترب", "ثم صمت كل شيء"]
for sec in range(6):
    boxes = []
    for s in track["samples"]:
        if sec <= s["t"] < sec + 1 and s["box_rel"]:
            cx = follow_cx(s["t"])
            x0 = (s["box_rel"][0] - (cx - crop_frac / 2)) / crop_frac
            x1 = (s["box_rel"][2] - (cx - crop_frac / 2)) / crop_frac
            bh=s["box_rel"][3]-s["box_rel"][1]
            boxes.append([x0, s["box_rel"][1], x1, min(1.0, s["box_rel"][3]+1.2*bh)])
    if boxes:
        u = [min(b[0] for b in boxes), min(b[1] for b in boxes),
             max(b[2] for b in boxes), max(b[3] for b in boxes)]
        out_obstacles.append({
            "name": f"موضوع-{sec + 1}", "start": float(sec),
            "end": float(sec + 1),
            "box": [int(max(0, u[0]) * OW), int(u[1] * OH),
                    int((min(1, u[2]) - max(0, u[0])) * OW),
                    int((u[3] - u[1]) * OH)]})
    events.append({"text": texts[sec], "start": float(sec) + 0.1,
                   "end": float(sec) + 0.95})
placed = fix.solve_caption_layer_positions(events, out_obstacles, OW, OH)
collision = fix.measure_caption_collision(placed, out_obstacles)
results["metrics"]["caption_avoidance"] = {
    "max_overlap_px": collision["max_overlap_px"],
    "moved_events": sum(e["moved_from_default"] for e in placed),
    "events": len(placed)}
check("كابشن يتجنب الموضوع: تصادم 0px وتحرك فعلًا عند النزول",
      collision["max_overlap_px"] == 0 and results["metrics"]["caption_avoidance"]["moved_events"] >= 1, results["metrics"]["caption_avoidance"])

font = ImageFont.truetype(fix.find_arabic_font(), 40)
out = os.path.join(HERE, "عينة-تتبع-وكابشن.mp4")
proc = subprocess.Popen(
    ["ffmpeg", "-y", "-v", "error", "-i", src, "-f", "rawvideo",
     "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
     "-map", "1:v", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast",
     "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out],
    stdin=subprocess.PIPE)
frames_raw = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps={FPS}",
     "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
    capture_output=True, check=True).stdout
fb = W * H * 3
for i in range(int(FPS * DUR)):
    t = i / FPS
    frame = Image.fromarray(np.frombuffer(
        frames_raw[i * fb:(i + 1) * fb], dtype=np.uint8).reshape(H, W, 3))
    cx = follow_cx(t) * W
    x0 = int(min(max(cx - crop_w / 2, 0), W - crop_w))
    im = frame.crop((x0, 0, x0 + crop_w, H)).resize((OW, OH))
    d = ImageDraw.Draw(im, "RGBA")
    for ev in placed:
        if ev["start"] <= t < ev["end"]:
            bx, by, bw, bh = ev["box"]
            d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=18,
                                fill=(0, 0, 0, 175))
            d.text((bx + bw // 2, by + bh // 2), ev["text"], font=font,
                   fill=(255, 255, 255), anchor="mm",
                   direction="rtl", language="ar")
    proc.stdin.write(np.asarray(im).tobytes())
proc.stdin.close(); proc.wait()
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json",
                        out], capture_output=True, text=True)
check("عينة فيديو التتبع والكابشن", proc.returncode == 0
      and os.path.getsize(out) > 10000, probe.stdout.strip()[:200])
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out, "-vf",
                "fps=1,scale=240:427,tile=6x1", "-frames:v", "1",
                os.path.join(HERE, "كونتاكت-العينة.jpg")], check=True)

# ------------------------------------------------ 5) 0022 الحقيقي (بلا هوية)
real = os.path.join(STUDIO, "عينة-0022-النهائية", "عينة-0022-النهائية.mp4")
if os.path.isfile(real):
    rt = vision.track_video(real, sample_fps=5.0)
    robs = vision.obstacles_from_track(rt, 720, 1280)
    results["metrics"]["real_0022"] = {
        "duration": rt["duration"], "coverage": rt["coverage"],
        "held_ratio": rt["held_ratio"], "kinds": rt["kinds"],
        "mean_conf_accepted": rt["mean_conf_accepted"],
        "obstacles": len(robs),
        "note": "راوٍ ملثم في نسخة معدّلة؛ أرقام موضع فقط، لا هوية"}
    check("0022: تتبع بلا انهيار وأرقام معلنة", len(rt["samples"]) > 100,
          results["metrics"]["real_0022"])
    with open(os.path.join(HERE, "عوائق-0022.json"), "w",
              encoding="utf-8") as f:
        json.dump(robs, f, ensure_ascii=False, indent=1)
else:
    check("0022 متاح", False, real)

with open(os.path.join(HERE, "تتبع-العينة.json"), "w", encoding="utf-8") as f:
    json.dump({"track": track, "obstacles_720x1280": obstacles,
               "out_obstacles": out_obstacles, "placed_captions": placed,
               "follow_path": follow}, f, ensure_ascii=False, indent=1)
passed = sum(c["ok"] for c in results["checks"])
results["summary"] = f"{passed}/{len(results['checks'])}"
with open(os.path.join(HERE, "نتائج-الاختبارات.json"), "w",
          encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print("SUMMARY", results["summary"], json.dumps(results["metrics"],
                                                 ensure_ascii=False))
sys.exit(0 if passed == len(results["checks"]) else 1)
