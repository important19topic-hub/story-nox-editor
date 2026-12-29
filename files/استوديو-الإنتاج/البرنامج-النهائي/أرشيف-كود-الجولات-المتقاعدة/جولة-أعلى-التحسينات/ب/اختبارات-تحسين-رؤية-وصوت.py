# -*- coding: utf-8 -*-
"""اختبارات عامل ب: رؤية v2 مقابل الحالي على مرسوم معلوم، وصوت أنظف
بقياس SNR مقابل مرجع نظيف معلوم + بوابة LUFS/ذروة. يولّد عينات
ونتائج في مجلده. تشغيل: python3 اختبارات-تحسين-رؤية-وصوت.py"""
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
rng = np.random.default_rng(7)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


v2 = load("vision_audio_v2", os.path.join(FINAL, "تحسين-رؤية-وصوت.py"))
old = v2._vision_old()

W, H = 360, 640
SKIN = [(198, 150, 118), (172, 122, 92), (222, 178, 140), (150, 104, 78)]
WALL = [(52, 54, 66), (70, 62, 58), (44, 58, 62), (82, 74, 66)]
CLOTH = [(24, 24, 30), (38, 30, 44), (20, 34, 30), (46, 26, 26)]


def canvas(wall):
    img = Image.new("RGB", (W, H), wall)
    d = ImageDraw.Draw(img)
    for y in range(H):  # تدرج إضاءة
        f = 1.12 - 0.35 * y / H
        d.line([(0, y), (W, y)],
               fill=tuple(min(255, int(c * f)) for c in wall))
    d.rectangle([18, 60, 92, 210], fill=tuple(min(255, c + 26) for c in wall))
    d.rectangle([W - 84, 44, W - 20, 150],
                fill=tuple(min(255, c + 18) for c in wall))
    return img, d


def person(d, cx, head_w, skin, cloth, mode):
    """يرسم رأسًا+كتفين ويعيد صندوق الرأس الحقيقي نسبيًا."""
    head_h = head_w / 0.78
    top = 120 + rng.integers(-25, 35)
    x0, x1, y0, y1 = cx - head_w / 2, cx + head_w / 2, top, top + head_h
    # كتفان/جذع
    d.polygon([(cx - head_w * 1.25, H), (cx - head_w * 1.05, y1 + head_h * 0.28),
               (cx - head_w * 0.28, y1 - 6), (cx + head_w * 0.28, y1 - 6),
               (cx + head_w * 1.05, y1 + head_h * 0.28),
               (cx + head_w * 1.25, H)], fill=cloth)
    if mode == "profile":
        # وجه جانبي: بشرة بملمح أنف + شعر خلفي + عين واحدة أمامية
        d.ellipse([x0, y0, x1, y1], fill=(28, 22, 20))          # شعر
        d.pieslice([x0 + head_w * 0.18, y0 + 4, x1 + head_w * 0.10, y1],
                   start=-80, end=95, fill=skin)
        d.polygon([(x1 - 2, y0 + head_h * 0.42),
                   (x1 + head_w * 0.16, y0 + head_h * 0.56),
                   (x1 - 4, y0 + head_h * 0.62)], fill=skin)    # أنف
        ex, ey = x1 - head_w * 0.20, y0 + head_h * 0.38
        d.ellipse([ex - 5, ey - 3, ex + 5, ey + 3], fill=(15, 12, 12))
    elif mode == "still":  # ظهر رأس/هودي: لا بشرة لا عينين
        d.ellipse([x0, y0, x1, y1], fill=tuple(min(255, c + 14) for c in cloth))
        d.arc([x0 + 8, y0 + 8, x1 - 8, y1 - 4], 200, 340,
              fill=tuple(min(255, c + 34) for c in cloth), width=5)
    else:
        d.ellipse([x0, y0, x1, y1], fill=skin)
        d.pieslice([x0 - 2, y0 - 4, x1 + 2, y0 + head_h * 0.42],
                   start=180, end=360, fill=(30, 24, 22))        # شعر
        for s in (-1, 1):                                        # عينان
            ex, ey = cx + s * head_w * 0.19, y0 + head_h * 0.42
            d.ellipse([ex - 6, ey - 3.5, ex + 6, ey + 3.5],
                      fill=(18, 14, 14))
        if mode == "masked":                                     # لثام
            d.pieslice([x0 + 3, y0 + head_h * 0.30, x1 - 3, y1 + 4],
                       start=0, end=180, fill=(16, 16, 20))
            d.rectangle([x0 + 3, y0 + head_h * 0.52, x1 - 3,
                         y0 + head_h * 0.60], fill=(16, 16, 20))
        else:                                                    # فم
            d.arc([cx - 14, y0 + head_h * 0.62, cx + 14,
                   y0 + head_h * 0.82], 15, 165, fill=(120, 70, 66), width=3)
    return [x0 / W, y0 / H, x1 / W, y1 / H]


def finish(img):
    a = np.asarray(img).astype(float)
    a += rng.normal(0, 3.5, a.shape)
    return np.clip(a, 0, 255).astype(np.uint8)


def make_scenes():
    scenes = []  # (name, rgb, gt_box|None)
    for mode in ("frontal", "masked", "profile", "still"):
        for i in range(5):
            img, d = canvas(WALL[i % 4])
            gt = person(d, W * (0.38 + 0.06 * i), 118 + 14 * (i % 3),
                        SKIN[i % 4], CLOTH[i % 4], mode)
            scenes.append((f"{mode}-{i + 1}", finish(img), gt))
    # سلبيات: لا شخص
    for i, kind in enumerate(("wall", "door", "lamp", "plant",
                              "curtain", "chair", "poster", "tv")):
        img, d = canvas(WALL[i % 4])
        if kind == "door":
            d.rectangle([120, 80, 250, 560], fill=(168, 124, 92))
            d.rectangle([140, 110, 230, 300], outline=(120, 84, 60), width=6)
            d.ellipse([228, 330, 242, 344], fill=(60, 50, 40))
        elif kind == "lamp":
            d.polygon([(150, 90), (215, 90), (235, 170), (130, 170)],
                      fill=(214, 190, 140))
            d.rectangle([178, 170, 188, 470], fill=(40, 38, 36))
            d.rectangle([130, 470, 235, 492], fill=(40, 38, 36))
        elif kind == "plant":
            for k in range(26):
                x = 180 + rng.integers(-70, 70)
                d.line([(180, 470), (x, 180 + rng.integers(0, 140))],
                       fill=(36, 84, 44), width=5)
            d.polygon([(135, 470), (228, 470), (212, 570), (150, 570)],
                      fill=(110, 70, 52))
        elif kind == "curtain":
            for x in range(60, 310, 26):
                d.rectangle([x, 40, x + 13, 600],
                            fill=(96, 44, 48) if (x // 26) % 2 else (70, 32, 38))
        elif kind == "chair":
            d.rectangle([120, 300, 245, 330], fill=(88, 64, 48))
            d.rectangle([120, 180, 142, 470], fill=(88, 64, 48))
            d.rectangle([222, 180, 245, 470], fill=(88, 64, 48))
            d.rectangle([120, 180, 245, 205], fill=(88, 64, 48))
            d.rectangle([128, 330, 140, 560], fill=(70, 50, 38))
            d.rectangle([224, 330, 236, 560], fill=(70, 50, 38))
        elif kind == "poster":
            d.rectangle([105, 110, 258, 330], fill=(196, 152, 120))
            d.rectangle([105, 110, 258, 330], outline=(30, 30, 34), width=8)
        elif kind == "tv":
            d.rectangle([55, 150, 308, 330], fill=(18, 22, 34))
            d.rectangle([75, 175, 200, 300], fill=(52, 84, 120))
            d.rectangle([160, 330, 205, 380], fill=(26, 26, 30))
        scenes.append((f"neg-{kind}", finish(img), None))
    return scenes


def eval_detector(fn, scenes):
    per, fp = {}, 0
    for name, rgb, gt in scenes:
        cls = name.rsplit("-", 1)[0] if not name.startswith("neg") else "neg"
        best = fn(rgb, rgb)["best"]  # prev=نفسه: ساكن، لا حركة تساعد
        rec = per.setdefault(cls, {"n": 0, "hit": 0, "ious": []})
        rec["n"] += 1
        if gt is None:
            if best is not None:
                fp += 1
        elif best is not None:
            iou = v2._iou(best["box_rel"], gt)
            rec["ious"].append(round(iou, 3))
            if iou >= 0.35:
                rec["hit"] += 1
    for rec in per.values():
        rec["recall_iou>=0.35"] = round(rec["hit"] / rec["n"], 3) \
            if rec["n"] else None
        rec["mean_iou_hits"] = round(float(np.mean(rec["ious"])), 3) \
            if rec["ious"] else None
    return per, fp


# --------------------------------------------------------------- صوت
def write_wav(path, x, sr=48000):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le",
                    "-ar", str(sr), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s16le", path],
                   input=pcm.tobytes(), check=True)


def voice_like(sr=48000, dur=8.0):
    t = np.arange(int(sr * dur)) / sr
    x = np.zeros_like(t)
    bursts = [(0.3, 1.6), (2.0, 3.4), (3.9, 5.2), (5.8, 7.5)]
    for a, b in bursts:
        seg = (t >= a) & (t < b)
        f0 = 105 + 18 * np.sin(2 * np.pi * 0.7 * t[seg])
        ph = np.cumsum(2 * np.pi * f0 / sr)
        env = np.minimum(1, np.minimum((t[seg] - a) / 0.06,
                                       (b - t[seg]) / 0.08))
        env *= 0.75 + 0.25 * np.sin(2 * np.pi * 3.1 * t[seg])
        s = sum((1 / k) * np.sin(k * ph + 0.3 * k) for k in range(1, 14))
        x[seg] = 0.30 * env * s / 2.2
    return x


def degrade(clean, sr=48000, noise_db=-26, hum_amp=0.035):
    t = np.arange(len(clean)) / sr
    white = rng.normal(0, 1, len(clean))
    pink = np.convolve(white, np.ones(24) / 24, "same") * 3.2
    noise = pink / np.sqrt((pink ** 2).mean()) * 10 ** (noise_db / 20)
    hum = hum_amp * (np.sin(2 * np.pi * 50 * t)
                     + 0.55 * np.sin(2 * np.pi * 100 * t)
                     + 0.30 * np.sin(2 * np.pi * 150 * t)
                     + 0.18 * np.sin(2 * np.pi * 200 * t))
    rumble = 0.02 * np.sin(2 * np.pi * 32 * t)
    return clean + noise + hum + rumble


def main():
    results, checks = {}, []

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail else ""))

    # ---- رؤية: قبل/بعد على مرسوم معلوم، إطار ساكن (prev=نفسه)
    scenes = make_scenes()
    old_per, old_fp = eval_detector(old.detect_in_frame, scenes)
    v2_per, v2_fp = eval_detector(v2.detect_in_frame_v2, scenes)
    results["vision"] = {"old": old_per, "v2": v2_per,
                         "old_false_positives_of_8": old_fp,
                         "v2_false_positives_of_8": v2_fp,
                         "note": "prev=نفس الإطار: لا حركة؛ 5 لكل صنف إيجابي"}
    for cls in ("frontal", "masked", "profile", "still"):
        check(f"رؤية {cls}: v2 استدعاء >= الحالي",
              v2_per[cls]["recall_iou>=0.35"] >= old_per[cls]["recall_iou>=0.35"],
              f"old={old_per[cls]['recall_iou>=0.35']} v2={v2_per[cls]['recall_iou>=0.35']} "
              f"IoU v2={v2_per[cls]['mean_iou_hits']}")
    check("رؤية ملثم+ساكن: v2 >= 0.8 لكل منهما",
          v2_per["masked"]["recall_iou>=0.35"] >= 0.8
          and v2_per["still"]["recall_iou>=0.35"] >= 0.8)
    check("رؤية سلبيات: إنذارات كاذبة v2 <= 1/8", v2_fp <= 1,
          f"old={old_fp} v2={v2_fp}")
    # رفض ثقة منخفضة: جدار فارغ تمامًا
    blank = finish(canvas(WALL[0])[0])
    r = v2.detect_in_frame_v2(blank, blank)
    check("رفض صريح بلا شخص", r["refused"] and r["best"] is None, str(r["reason"]))

    # كونتاكت شيت: صناديق v2 على عينات
    picks = [s for s in scenes if s[0] in
             ("frontal-3", "masked-3", "profile-3", "still-3",
              "neg-door", "neg-lamp")]
    sheet = Image.new("RGB", (W * 3 // 2, H), (20, 20, 20))
    for i, (name, rgb, gt) in enumerate(picks):
        im = Image.fromarray(rgb).resize((W // 2, H // 2))
        d = ImageDraw.Draw(im)
        if gt:
            d.rectangle([gt[0] * W / 2, gt[1] * H / 2, gt[2] * W / 2,
                         gt[3] * H / 2], outline=(60, 220, 90), width=2)
        best = v2.detect_in_frame_v2(rgb, rgb)["best"]
        if best:
            b = best["box_rel"]
            d.rectangle([b[0] * W / 2, b[1] * H / 2, b[2] * W / 2,
                         b[3] * H / 2], outline=(240, 70, 60), width=2)
            d.text((4, 4), f"{name} {best['kind']} {best['conf']}",
                   fill=(255, 255, 120))
        else:
            d.text((4, 4), f"{name} REFUSED", fill=(255, 255, 120))
        sheet.paste(im, ((i % 3) * W // 2, (i // 3) * H // 2))
    sheet.save(os.path.join(HERE, "كونتاكت-رؤية-v2.jpg"), quality=88)

    # ---- فيديو ملثم ساكن تقريبًا: تغطية تتبع قبل/بعد + عوائق
    frames_dir = os.path.join(HERE, "إطارات-ملثم")
    os.makedirs(frames_dir, exist_ok=True)
    for i in range(45):  # 3 ثوانٍ 15fps، اهتزاز رأس ±3px فقط
        img, d = canvas(WALL[0])
        person(d, W / 2 + 3 * np.sin(i / 6), 132, SKIN[0], CLOTH[0], "masked")
        Image.fromarray(finish(img)).save(
            os.path.join(frames_dir, f"{i:03d}.png"))
    vid = os.path.join(HERE, "عينة-ملثم-ساكن.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "15",
                    "-i", os.path.join(frames_dir, "%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", vid],
                   check=True)
    t_old = old.track_video(vid)
    t_v2 = v2.track_video_v2(vid)
    obs = v2.obstacles_from_track(t_v2, W, H, expand_down_frac=0.6)
    results["masked_video_track"] = {
        "old_coverage": t_old["coverage"], "v2_coverage": t_v2["coverage"],
        "v2_kinds": t_v2["kinds"], "obstacles": obs}
    check("تتبع ملثم: تغطية v2 > الحالي و>=0.8",
          t_v2["coverage"] > t_old["coverage"] and t_v2["coverage"] >= 0.8,
          f"old={t_old['coverage']} v2={t_v2['coverage']} kinds={t_v2['kinds']}")
    check("عوائق كابشن من تتبع v2 بصيغة قائمة", len(obs) >= 1
          and all(set(("name", "start", "end", "box")) <= set(o) for o in obs),
          json.dumps(obs, ensure_ascii=False))

    # ---- صوت 1: سرد مركب + ضجيج وردي + همهمة 50Hz معلومة
    clean = voice_like()
    ref1 = os.path.join(HERE, "صوت-مرجع-نظيف.wav")
    deg1 = os.path.join(HERE, "صوت-مفسد-ضجيج-وهمهمة.wav")
    out1 = os.path.join(HERE, "صوت-منظف.wav")
    write_wav(ref1, clean)
    write_wav(deg1, degrade(clean))
    rep1 = v2.clean_audio(deg1, out1)
    snr_before = v2.snr_vs_reference(ref1, deg1)
    snr_after = v2.snr_vs_reference(ref1, out1)
    results["audio_synthetic"] = {
        "snr_vs_ref_before": snr_before, "snr_vs_ref_after": snr_after,
        "report": rep1}
    check("صوت مركب: همهمة 50 مكتشفة",
          rep1["before"]["hum"]["fundamental"] == 50,
          json.dumps(rep1["before"]["hum"]))
    check("صوت مركب: SNR مقابل المرجع يتحسن >=1.2dB وصمت أنظف >=6dB",
          snr_after["snr_db"] - snr_before["snr_db"] >= 1.2
          and snr_before["pause_noise_dbfs"] - snr_after["pause_noise_dbfs"] >= 6
          and snr_after["speech_correlation"] >= 0.85,
          f"SNR {snr_before['snr_db']}->{snr_after['snr_db']} dB, "
          f"pause {snr_before['pause_noise_dbfs']}->{snr_after['pause_noise_dbfs']} dBFS, "
          f"speech_corr {snr_after['speech_correlation']}")
    check("صوت مركب: بوابة LUFS/ذروة/مدة", rep1["gate"]["pass"],
          f"LUFS {rep1['before']['lufs']}->{rep1['after']['lufs']}, "
          f"TP {rep1['after']['true_peak_dbtp']}, gate={rep1['gate']}")

    # ---- صوت 2: عينة حقيقية خام-صغير مُفسدة بضجيج+همهمة معلومين
    real_src = os.path.join(FINAL, "عينة", "خام-صغير.mp4")
    if os.path.isfile(real_src):
        ref2 = os.path.join(HERE, "حقيقي-مرجع.wav")
        deg2 = os.path.join(HERE, "حقيقي-مفسد.wav")
        out2 = os.path.join(HERE, "حقيقي-منظف.wav")
        x, sr = v2._decode_mono(real_src)
        write_wav(ref2, x)
        write_wav(deg2, degrade(x, noise_db=-30, hum_amp=0.025))
        rep2 = v2.clean_audio(deg2, out2)
        sb = v2.snr_vs_reference(ref2, deg2)
        sa = v2.snr_vs_reference(ref2, out2)
        results["audio_real_sample_degraded"] = {
            "snr_vs_ref_before": sb, "snr_vs_ref_after": sa, "report": rep2}
        check("صوت حقيقي مفسد: صمت أنظف >=5dB وسرد محفوظ وبوابة تنجح",
              sb["pause_noise_dbfs"] - sa["pause_noise_dbfs"] >= 5
              and sa["speech_correlation"] >= 0.94
              and sa["snr_db"] - sb["snr_db"] >= -1.5
              and rep2["gate"]["pass"],
              f"SNR {sb['snr_db']}->{sa['snr_db']} dB, "
              f"pause {sb['pause_noise_dbfs']}->{sa['pause_noise_dbfs']}, "
              f"speech_corr {sa['speech_correlation']}, "
              f"LUFS->{rep2['after']['lufs']} TP {rep2['after']['true_peak_dbtp']}")
        # تنظيف النظيف أصلًا: لا تدمير سرد
        out3 = os.path.join(HERE, "حقيقي-نظيف-بعد-تنظيف.wav")
        rep3 = v2.clean_audio(ref2, out3)
        s3 = v2.snr_vs_reference(ref2, out3)
        results["audio_clean_input"] = {"snr_vs_ref": s3, "report": rep3}
        check("تنظيف نظيف أصلًا: ارتباط >=0.9 وبوابة تنجح",
              s3["correlation"] >= 0.9 and rep3["gate"]["pass"],
              f"corr={s3['correlation']} hum={rep3['before']['hum']} "
              f"chain={rep3['chain_info']}")

    results["checks"] = checks
    results["passed"] = sum(c["pass"] for c in checks)
    results["total"] = len(checks)
    with open(os.path.join(HERE, "نتائج-تحسين-رؤية-وصوت.json"), "w",
              encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print(f"\n{results['passed']}/{results['total']} فحصًا ناجحًا")
    return 0 if results["passed"] == results["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
