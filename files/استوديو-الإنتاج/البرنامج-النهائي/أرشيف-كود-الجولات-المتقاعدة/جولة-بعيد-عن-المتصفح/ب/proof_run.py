#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
برهان مسار ب كاملًا بلا متصفح/شبكة/مدفوع:
1) صوت اصطناعي بحدود كلمات معروفة (مدد معاكسة لطول الكلمة عمدًا) ->
   محاذاة طاقة DP مقابل خط أساس تناسب الطول، ونسخة أصعب بلا صمت بين
   الكلمات (انخفاض طاقة فقط)، وملف كلمات موقوتة من «تفريغ محلي».
2) فيديوهات معايرة موسومة (ناجحة + فشل مقصود لكل بُعد) -> اشتقاق عتبات
   الروبريك منها، ثم تقييم عينات محتجزة لم تُستخدم في المعايرة.
3) فيديو كابشن محروق + كونتاكت شيت عند بدايات كلمات.
كل المخرجات داخل هذا المجلد فقط.
"""
from __future__ import annotations
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import caption_align as ca
import rubric as rb

SAMPLES = os.path.join(HERE, "عينات")
CAL_DIR = os.path.join(SAMPLES, "فيديو-معايرة")
HELD_DIR = os.path.join(SAMPLES, "فيديو-محتجزة")
for d in (SAMPLES, CAL_DIR, HELD_DIR):
    os.makedirs(d, exist_ok=True)
rng_global = np.random.default_rng(7)

# ================================================================ الصوت
WORDS = "سمعتُ صوتًا خلفَ البابِ المغلقِ فتجمّدتُ مكاني ولم أتحرّك أبدًا".split()
# مدد معاكسة لطول الكلمة عمدًا: الطويلة قصيرة والقصيرة طويلة، لكسر التناسب
DURATIONS = [0.62, 0.30, 0.78, 0.34, 0.28, 0.30, 0.72, 0.66, 0.30, 0.80]
GAPS = [0.10, 0.08, 0.12, 0.09, 0.55, 0.10, 0.08, 0.11, 0.09]  # وقفة جملة بعد الخامسة


def synth_audio(path, dip_only=False, seed=3):
    """نبضات صوتية شبيهة بالكلام (توافقيات + نبض مقاطع) بحدود معروفة."""
    rng = np.random.default_rng(seed)
    sr = ca.SR
    t_cursor, truth, chunks = 0.35, [], []
    total = 0.35 + sum(DURATIONS) + sum(GAPS) + 0.4
    x = rng.normal(0, 0.004, int(total * sr))          # أرضية ضجيج واقعية
    for i, (w, dur) in enumerate(zip(WORDS, DURATIONS)):
        n = int(dur * sr); t = np.arange(n) / sr
        f0 = 105 + 14 * math.sin(i * 1.7) + rng.normal(0, 3)
        sig = sum((1.0 / k) * np.sin(2 * np.pi * f0 * k * t + rng.uniform(0, 6))
                  for k in (1, 2, 3, 5))
        pulses = 0.55 + 0.45 * np.sin(2 * np.pi * (3 + i % 3) * t / dur) ** 2
        env = np.minimum(1, np.minimum(t / 0.03, (dur - t) / 0.04))
        burst = 0.34 * sig * pulses * np.clip(env, 0, 1)
        burst += rng.normal(0, 0.012, n) * np.clip(env, 0, 1)
        a = int(t_cursor * sr); x[a:a + n] += burst
        truth.append({"word": w, "start": round(t_cursor, 3),
                      "end": round(t_cursor + dur, 3)})
        t_cursor += dur
        if i < len(GAPS):
            if dip_only and GAPS[i] < 0.3:
                # لا صمت: همهمة منخفضة بين الكلمات (انخفاض طاقة فقط)
                g = int(GAPS[i] * sr); tg = np.arange(g) / sr
                x[int(t_cursor * sr):int(t_cursor * sr) + g] += \
                    0.045 * np.sin(2 * np.pi * 95 * tg)
            t_cursor += GAPS[i]
    pcm = np.clip(x, -0.95, 0.95)
    raw = (pcm * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(sr),
                    "-ac", "1", "-i", "-", path], input=raw, check=True)
    return truth


def mae(pred, truth):
    errs = [abs(p["start"] - t["start"]) for p, t in zip(pred, truth)]
    erre = [abs(p["end"] - t["end"]) for p, t in zip(pred, truth)]
    return {"start_mae_s": round(float(np.mean(errs)), 4),
            "end_mae_s": round(float(np.mean(erre)), 4),
            "start_max_s": round(float(np.max(errs)), 4),
            "within_120ms_start": f"{sum(e <= 0.12 for e in errs)}/{len(errs)}"}


# ================================================================ الفيديو
W, H, FPS, SECS = 360, 640, 24, 4.0


def base_scene(seed):
    """مشهد داكن مفصّل: جدار، باب، نافذة، ملمس — حواف حقيقية لقياس الحدة."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (720, 1280), (26, 28, 38))
    d = ImageDraw.Draw(img)
    for y in range(1280):   # تدرج عمودي
        d.line([(0, y), (720, y)], fill=(26 + y // 40, 28 + y // 48, 38 + y // 30))
    for _ in range(260):    # ملمس جدار
        x, y, r = rng.integers(0, 720), rng.integers(0, 900), rng.integers(2, 9)
        v = int(rng.integers(45, 120)); d.ellipse([x, y, x + r, y + r], fill=(v, v, v + 12))
    d.rectangle([430, 180, 640, 820], fill=(74, 52, 40), outline=(150, 110, 70), width=6)
    for i in range(5):
        d.line([(430, 300 + i * 120), (640, 300 + i * 120)], fill=(52, 36, 26), width=5)
    d.ellipse([600, 500, 628, 528], fill=(210, 180, 90))           # مقبض
    d.rectangle([70, 140, 300, 430], fill=(120, 150, 180), outline=(200, 215, 230), width=6)
    d.line([(185, 140), (185, 430)], fill=(200, 215, 230), width=5)
    d.line([(70, 285), (300, 285)], fill=(200, 215, 230), width=5)
    d.polygon([(0, 1280), (720, 1280), (560, 860), (160, 860)], fill=(40, 36, 34))  # أرضية
    for i in range(7):
        d.line([(160 + i * 66, 860), (i * 120, 1280)], fill=(66, 58, 50), width=4)
    return img


def render(path, kind, seed=11):
    """kind: good_zoom/good_pan/good_subject أو فشل واحد مقصود لكل بُعد."""
    scene = base_scene(seed)
    rng = np.random.default_rng(seed + 100)
    frames = []
    n = int(FPS * SECS)
    frozen_frame = None
    for i in range(n):
        t = i / n
        if kind in ("good_zoom", "caption_base"):
            scale = 1.0 + 0.20 * t; cx, cy = 0.5, 0.46
        elif kind == "zoom_bad":
            scale = 1.12 + 0.30 * math.sin(t * math.pi * 6); cx, cy = 0.5, 0.46
        elif kind == "good_pan":
            scale = 1.22; cx, cy = 0.42 + 0.16 * t, 0.46
        elif kind == "shake":
            scale = 1.25; cx = 0.5 + rng.uniform(-0.045, 0.045)
            cy = 0.46 + rng.uniform(-0.045, 0.045)
        else:
            scale = 1.10 + 0.06 * t; cx, cy = 0.5, 0.46
        cw, ch = int(720 / scale), int(1280 / scale)
        x0 = int(np.clip(cx * 720 - cw / 2, 0, 720 - cw))
        y0 = int(np.clip(cy * 1280 - ch / 2, 0, 1280 - ch))
        f = scene.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
        d = ImageDraw.Draw(f, "RGBA")
        # شخصية متحركة في المنتصف (حركة مشروعة بعيدًا عن منطقة الكابشن)
        px = int(90 + 150 * (0.5 + 0.5 * math.sin(t * math.pi * 2)))
        d.ellipse([px, 250, px + 64, 314], fill=(18, 18, 22, 255))
        d.rectangle([px + 6, 310, px + 58, 470], fill=(22, 22, 28, 255))
        d.ellipse([px + 18, 268, px + 30, 280], fill=(235, 235, 235, 255))
        d.ellipse([px + 36, 268, px + 48, 280], fill=(235, 235, 235, 255))
        # منطقة كابشن: شريط داكن هادئ + أشرطة نص بيضاء (ناجح) أو ضجيج (فاشل)
        if kind == "caption_base":
            pass  # قاعدة نظيفة لحرق الكابشن: بلا أشرطة محاكاة تحت النص
        elif kind == "caption_clutter":
            noise = rng.integers(90, 255, (int(H * 0.20), W, 3), dtype=np.uint8)
            f.paste(Image.fromarray(noise), (0, int(H * 0.70)))
            d = ImageDraw.Draw(f, "RGBA")
        else:
            d.rectangle([0, int(H * 0.70), W, int(H * 0.90)], fill=(8, 8, 12, 215))
            for j, ln in enumerate((190, 130)):
                yy = int(H * 0.755) + j * 34
                d.rounded_rectangle([(W - ln) // 2, yy, (W + ln) // 2, yy + 15],
                                    radius=7, fill=(240, 240, 240, 255))
        if kind == "blur":
            f = f.filter(ImageFilter.GaussianBlur(4.5))
        elif kind == "low_contrast":
            a = np.asarray(f).astype(float); f = Image.fromarray(
                np.clip(118 + (a - 118) * 0.22, 0, 255).astype(np.uint8))
        elif kind == "black" and 0.15 < t < 0.85:
            f = Image.new("RGB", (W, H), (2, 2, 2))
        if kind == "freeze":
            if frozen_frame is None and t > 0.12:
                frozen_frame = f.copy()
            if frozen_frame is not None and t < 0.88:
                f = frozen_frame
        frames.append(np.asarray(f).tobytes())
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-c:v", "libx264", "-crf", "20",
                        "-pix_fmt", "yuv420p", path],
                       input=b"".join(frames), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode(errors="replace")[:300])


TRAIN = {"good_zoom": "good", "good_pan": "good", "good_subject": "good",
         "blur": "sharpness", "low_contrast": "contrast", "black": "black",
         "freeze": "freeze", "shake": "motion", "caption_clutter": "caption_zone",
         "zoom_bad": "zoom"}
HELD = {"good_zoom": "good", "good_pan": "good", "blur": "sharpness",
        "low_contrast": "contrast", "black": "black", "freeze": "freeze",
        "shake": "motion", "caption_clutter": "caption_zone", "zoom_bad": "zoom"}


def calibrate(train_metrics):
    """عتبة = منتصف هندسي بين أسوأ ناجح وأفضل فاشل للبُعد نفسه."""
    good = [m for k, m in train_metrics.items() if TRAIN[k] == "good"]
    def bad(dim):
        return [m for k, m in train_metrics.items() if TRAIN[k] == dim]
    def thr_high(key, dim):   # أعلى = أفضل
        return round(math.sqrt(min(m[key] for m in good) *
                               max(max(m[key] for m in bad(dim)), 1e-3)), 4)
    def thr_low(key, dim, floor=1e-3):  # أدنى = أفضل
        return round(math.sqrt(max(max(m[key] for m in good), floor) *
                               max(min(m[key] for m in bad(dim)), floor)), 4)
    return {
        "sharpness_min": thr_high("sharpness_median", "sharpness"),
        "contrast_min": thr_high("contrast_median", "contrast"),
        "black_ratio_max": thr_low("black_ratio_mean", "black", 0.01),
        "freeze_ratio_max": thr_low("freeze_ratio", "freeze", 0.01),
        "motion_min": thr_low("motion_mad_median", "freeze", 0.05) if False else
            round(math.sqrt(max(min(m["motion_mad_median"] for m in good), 0.05) *
                            max(max(m["motion_mad_median"] for m in bad("freeze")), 0.02)), 4),
        "motion_max": thr_low("motion_mad_median", "motion"),
        "caption_edge_max": thr_low("caption_edge_density", "caption_zone"),
        "caption_luma_max": thr_low("caption_luma_mean", "caption_zone"),
        "zoom_rate_max": thr_low("zoom_log_per_s_mean_abs", "zoom", 0.01),
        "zoom_jitter_max": thr_low("zoom_jitter_per_s", "zoom", 0.01),
    }


def main():
    proof = {"scope": "مسار ب فقط — بلا متصفح/شبكة/نشر/مدفوع/ثري دي"}

    # ---- 1) محاذاة صوتية
    wav = os.path.join(SAMPLES, "صوت-حدود-معروفة.wav")
    truth = synth_audio(wav)
    json.dump(truth, open(os.path.join(SAMPLES, "حدود-حقيقية.json"), "w",
                          encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(SAMPLES, "سكربت.txt"), "w", encoding="utf-8").write(
        " ".join(WORDS) + "\n")
    words, meta = ca.align(wav, " ".join(WORDS))
    json.dump({"meta": meta, "words": words},
              open(os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.json"), "w",
                   encoding="utf-8"), ensure_ascii=False, indent=1)
    ca.write_ass(words, os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.ass"),
                 width=W, height=H, fontsize=40, margin_v=140)
    ca.write_srt_vtt(words, os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.srt"),
                     os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.vtt"))
    dur = meta["audio_duration"]
    base = ca.proportional_baseline(WORDS, dur)
    # ثبات تجاه طول الكلمة: أسماء مختلفة الأطوال جذريًا، نفس العدد -> نفس التوقيت
    renamed = ["أ", "كلمةطويلةجداجداجدا"] * 5
    words2, _ = ca.align(wav, " ".join(renamed))
    length_invariant = all(abs(a["start"] - b["start"]) < 1e-9 and
                           abs(a["end"] - b["end"]) < 1e-9
                           for a, b in zip(words, words2))
    # نسخة أصعب: انخفاض طاقة فقط بين الكلمات
    wav2 = os.path.join(SAMPLES, "صوت-انخفاض-طاقة-فقط.wav")
    truth2 = synth_audio(wav2, dip_only=True, seed=5)
    words_dip, meta_dip = ca.align(wav2, " ".join(WORDS))
    # كلمات موقوتة من تفريغ محلي (محاكاة مخرجات faster-whisper)
    timed = {"segments": [{"words": [
        {"word": t["word"], "start": round(t["start"] + 0.02, 3),
         "end": round(t["end"] - 0.01, 3), "probability": 0.93} for t in truth]}]}
    timed_path = os.path.join(SAMPLES, "تفريغ-محلي-كلمات-موقوتة.json")
    json.dump(timed, open(timed_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    words_timed, meta_timed = ca.align(wav, timed_path=timed_path)
    proof["caption"] = {
        "method": meta["method"], "vad": meta["vad"],
        "speech_segments": meta["speech_segments"],
        "energy_dp_vs_truth": mae(words, truth),
        "proportional_length_baseline_vs_truth": mae(base, truth),
        "dip_only_no_silence_vs_truth": mae(words_dip, truth2),
        "length_invariant_same_audio": length_invariant,
        "timed_transcript_passthrough_exact": all(
            abs(w["start"] - (t["start"] + 0.02)) < 1e-9
            for w, t in zip(words_timed, truth)),
        "timed_words_mean_voiced_crosscheck": meta_timed.get("timed_words_mean_voiced"),
        "words": words,
    }

    # ---- 2) روبريك: معايرة ثم عينات محتجزة
    train_m = {}
    for kind in TRAIN:
        p = os.path.join(CAL_DIR, kind + ".mp4")
        if not os.path.isfile(p): render(p, kind, seed=11)
        train_m[kind] = rb.metrics(p)
    thresholds = calibrate(train_m)
    cal_doc = {"method": "منتصف هندسي بين أسوأ عينة ناجحة وأفضل عينة فشل مقصود لكل بُعد",
               "thresholds": thresholds,
               "train_metrics": train_m, "train_labels": TRAIN}
    json.dump(cal_doc, open(os.path.join(HERE, "calibration.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    held_results = {}
    for kind, expect in HELD.items():
        p = os.path.join(HELD_DIR, kind + ".mp4")
        if not os.path.isfile(p): render(p, kind, seed=47)
        r = rb.evaluate(p, thresholds); r["expected"] = expect
        r["correct"] = (r["verdict"] == "pass" if expect == "good"
                        else r["scores"][expect] < 4.0 and r["verdict"] != "pass")
        held_results[kind] = r
    json.dump(held_results, open(os.path.join(HERE, "rubric-heldout-results.json"),
                                 "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    proof["rubric"] = {
        "thresholds": thresholds,
        "heldout": {k: {"expected": v["expected"], "overall": v["overall"],
                        "verdict": v["verdict"], "scores": v["scores"],
                        "correct": v["correct"]}
                    for k, v in held_results.items()},
        "heldout_correct": f"{sum(v['correct'] for v in held_results.values())}/{len(held_results)}",
    }

    # ---- 3) فيديو كابشن محروق + كونتاكت شيت
    src = os.path.join(SAMPLES, "قاعدة-كابشن-نظيفة.mp4")
    if not os.path.isfile(src):
        render(src, "caption_base", seed=11)
    ass = os.path.join(SAMPLES, "كابشن-محاذاة-طاقة.ass")
    out_mp4 = os.path.join(SAMPLES, "عينة-كابشن-محاذاة-صوتية.mp4")
    # الصوت أطول من الفيديو: نمد آخر فريم (tpad) ليتسع للكلمات كلها
    vf = (f"tpad=stop_mode=clone:stop_duration={dur:.2f},"
          f"ass='{ass}':fontsdir=/usr/share/fonts/truetype/noto")
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", wav,
                        "-vf", vf, "-map", "0:v", "-map", "1:a",
                        "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest", out_mp4],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("حرق الكابشن فشل: " + p.stderr[:400])
    # كونتاكت: فريم عند بداية 6 كلمات موزعة
    picks = [words[i] for i in (0, 2, 4, 5, 7, 9)]
    tiles = []
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    for wd in picks:
        fp = os.path.join(SAMPLES, "_tile.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(wd["start"] + 0.12),
                        "-i", out_mp4, "-frames:v", "1", fp], check=True)
        im = Image.open(fp).resize((270, 480)); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 150, 34], fill=(0, 0, 0))
        d.text((8, 5), f"{wd['start']:.2f}s", fill=(255, 220, 80), font=font)
        tiles.append(im)
    os.remove(os.path.join(SAMPLES, "_tile.png"))
    sheet = Image.new("RGB", (270 * 3, 480 * 2), (10, 10, 10))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % 3) * 270, (i // 3) * 480))
    sheet_path = os.path.join(SAMPLES, "كونتاكت-كابشن-كلمة-بكلمة.jpg")
    sheet.save(sheet_path, quality=88)
    proof["caption_video"] = {"file": os.path.basename(out_mp4),
                              "contact_sheet": os.path.basename(sheet_path),
                              "contact_at_word_starts": [w["start"] for w in picks]}
    json.dump(proof, open(os.path.join(HERE, "proof.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"caption": {k: v for k, v in proof["caption"].items()
                                  if k != "words"},
                      "rubric_heldout_correct": proof["rubric"]["heldout_correct"],
                      "heldout": proof["rubric"]["heldout"]},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
