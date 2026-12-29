#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
جودة-Q1-Q7.py — بوابات جودة قابلة للقياس من الفريمات (والعينات الصوتية لـQ3)
داخل نطاق الدمج الموحد (ب): لا حكم مراجع، كل معيار قبول رقم وعتبة وبرهان.

  Q1 تصدير      مقاس/fps/بت ريت/فك ترميز/حدة — لا تصدير صغير أو مضغوط بعنف
  Q2 جرافيك     تشبع لوني + حواف + تغيّر خريطة الحواف (لا جرافيك ثابت/باهت)
  Q3 صوت        ذروة/RMS/صمت/قصّ clipping/مدى ديناميكي من العينات فعليًا
  Q4 موشن       حركة وسيطة في نطاق حي + تجميد محدود + نعومة (jerk منخفض)
  Q5 انتقالات   قطع مكتشفة من فرق الفريمات: لا سواد/وميض عند القطع، لا قطع مفرط
  Q6 زوم        تقدير معدل الزوم بمطابقة مقياس بين فريمات متتالية + نعومته
  Q7 كابشن آمن  حواف نصية داخل المنطقة الآمنة وهامشان نظيفان (من الروبريك)

كل بوابة ترجع: pass + score + measured + acceptance[] كل بند فيه
{metric, value, threshold, pass} + proof (فترات/أعداد من القياس نفسه).
تشغيل: python3 جودة-Q1-Q7.py فيديو.mp4 [--json تقرير.json]
"""
from __future__ import annotations
import argparse, importlib.util, json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rubric = _load("روبريك_Q", "قياس-روبريك-فريمات.py")
fix_q67 = _load("إصلاح_Q67", "إصلاح-Q6-Q7.py")


def _gate(qid, name, checks, measured, proof=None):
    """checks: [(metric, value, threshold_text, passed)]"""
    acc = [{"metric": m, "value": v, "threshold": t, "pass": bool(p)}
           for m, v, t, p in checks]
    passed = sum(a["pass"] for a in acc)
    return {"id": qid, "name": name, "pass": passed == len(acc),
            "score": round(10 * passed / len(acc), 2) if acc else 0,
            "acceptance": acc, "measured": measured, "proof": proof or {}}


def probe_full(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration,size,bit_rate:stream=codec_type,width,height,"
                        "r_frame_rate,bit_rate,sample_rate,channels",
                        "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError("ffprobe فشل")
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        raise ValueError("لا مسار فيديو")
    num, den = (v.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
    fps = float(num) / float(den) if float(den) else 0
    dur = float(d["format"]["duration"])
    size = int(d["format"].get("size") or os.path.getsize(path))
    return {"duration": dur, "size": size, "width": int(v["width"]),
            "height": int(v["height"]), "fps": round(fps, 3),
            "bitrate_kbps": round(size * 8 / dur / 1000) if dur else 0,
            "has_audio": a is not None,
            "audio_rate": int(a["sample_rate"]) if a else None}


def extract_rgb(path, duration, max_frames=160, width=216):
    info = rubric.probe(path)
    fps = min(4.0, max_frames / max(duration, 0.1))
    h = max(2, int(round(width * info["height"] / info["width"] / 2)) * 2)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        f"fps={fps:.4f},scale={width}:{h},format=rgb24",
                        "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise ValueError("فك فريمات RGB فشل")
    n = len(r.stdout) // (width * h * 3)
    return (np.frombuffer(r.stdout[:n * width * h * 3], dtype=np.uint8)
            .reshape(n, h, width, 3).copy()), fps


def audio_samples(path, rate=16000):
    """(عينات أحادية بالمتوسط، المعدل، ذروة لكل قناة، نسبة قص لكل قناة).

    الدمج الأحادي بـ-ac 1 يجمع القناتين فيتجاوز 0dBFS كذبًا لستيريو
    مترابط (قيس +1.49dBFS لذروة حقيقية -1.5)؛ لذا تُفك القنوات كما هي،
    الذروة/القص من كل قناة، والمتوسط الحسابي لـRMS/الصمت فقط."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=channels", "-of", "csv=p=0", path],
        capture_output=True, text=True)
    try:
        channels = max(1, min(2, int(probe.stdout.strip())))
    except ValueError:
        channels = 1
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn",
                        "-ac", str(channels), "-ar", str(rate),
                        "-f", "f32le", "-"], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None, rate, 0.0, 0.0
    raw = np.frombuffer(r.stdout, dtype=np.float32)
    raw = raw[:len(raw) // channels * channels].reshape(-1, channels)
    peak = float(np.max(np.abs(raw))) if raw.size else 0.0
    clip_r = float((np.abs(raw) >= 0.999).mean()) if raw.size else 0.0
    return raw.mean(axis=1).copy(), rate, peak, clip_r


# ---------------------------------------------------------------- Q6 زوم
def _scaled_center(gray, scale):
    """قص مركزي بمقياس >=1 (تقريب) ثم إعادة لحجم الفريم بنفس النسبة.
    scale<1 غير صالح هنا: القص أكبر من الفريم نفسه."""
    h, w = gray.shape
    scale = max(1.0, scale)
    ch, cw = max(2, int(h / scale)), max(2, int(w / scale))
    y, x = (h - ch) // 2, (w - cw) // 2
    im = Image.fromarray(gray[y:y + ch, x:x + cw])
    return np.asarray(im.resize((w // 2, h // 2)), dtype=np.float32)


def estimate_zoom(gray_frames, fps):
    """لكل زوج متباعد 0.5ث: أي مقياس من فريم لاحق يطابق السابق؟
    scale>1 يعني تقريب (zoom in). يرجع معدلات %/ث ونعومة الاتجاه."""
    step = max(1, int(round(fps * 0.5)))
    # زوم للداخل: اللاحق ≈ قص مركزي من السابق. زوم للخارج: السابق ≈ قص من اللاحق.
    scales = [1.0, 1.01, 1.02, 1.03, 1.05, 1.08, 1.12]
    rates = []
    for i in range(0, len(gray_frames) - step, step):
        prev, nxt = gray_frames[i], gray_frames[i + step]
        if prev.std() < 5:      # فريم مسطح: لا زوم قابل للقياس
            continue
        nxt_small = _scaled_center(nxt, 1.0)
        prev_small = _scaled_center(prev, 1.0)
        best, best_err = 1.0, float(np.abs(nxt_small - prev_small).mean())
        for s in scales[1:]:
            err_in = float(np.abs(_scaled_center(prev, s) - nxt_small).mean())
            if err_in < best_err:
                best, best_err = s, err_in
            err_out = float(np.abs(_scaled_center(nxt, s) - prev_small).mean())
            if err_out < best_err:
                best, best_err = 1.0 / s, err_out
        rates.append(round((best - 1.0) * 100 / (step / fps), 3))  # %/ث
    if not rates:
        return {"rates_pct_s": [], "median_rate": 0.0, "sign_consistency": 0.0,
                "jerk": 0.0}
    nz = [r for r in rates if abs(r) > 0.2]
    sign = (max(sum(r > 0 for r in nz), sum(r < 0 for r in nz)) / len(nz)
            if nz else 1.0)
    jerk = float(np.std(np.diff(rates))) if len(rates) > 2 else 0.0
    return {"rates_pct_s": rates,
            "median_rate": round(float(np.median(rates)), 3),
            "sign_consistency": round(float(sign), 3),
            "jerk": round(jerk, 3)}


# ---------------------------------------------------------------- البوابات
def measure_quality(path, expect_caption=True,
                    expect_zoom=None, caption_band=None):
    if not os.path.isfile(path):
        raise ValueError(f"ملف غير موجود: {path}")
    info = probe_full(path)
    rep = rubric.measure(path, expect_caption=expect_caption)
    m, dims = rep["measured"], rep["dimensions"]
    rgb, rgb_fps = extract_rgb(path, info["duration"])
    gray = rgb.mean(axis=3).astype(np.uint8)
    vertical = info["height"] >= info["width"]

    # Q1 تصدير
    min_w, min_h = (720, 1280) if vertical else (1280, 720)
    # بت ريت أدنى 0.006 بت/بكسل/فريم: جرافيك رعب مسطح ينضغط جيدًا، والحدة هي الحكم الأساسي
    min_kbps = round(info["width"] * info["height"] * max(info["fps"], 1) * 0.006 / 1000)
    q1 = _gate("Q1", "جودة تصدير", [
        ("width", info["width"], f">={min_w}", info["width"] >= min_w),
        ("height", info["height"], f">={min_h}", info["height"] >= min_h),
        ("fps", info["fps"], "23..61", 23 <= info["fps"] <= 61),
        ("bitrate_kbps", info["bitrate_kbps"], f">={min_kbps}",
         info["bitrate_kbps"] >= min_kbps),
        ("sharpness_lap_var_median", m["median_sharpness_lap_var"], ">=80",
         m["median_sharpness_lap_var"] >= 80),
        ("black_frame_ratio", m["black_frame_ratio"], "<=0.35",
         m["black_frame_ratio"] <= 0.35),
    ], info, {"frames_sampled": m["frames"], "black_intervals": rep["black_intervals"]})

    # Q2 جرافيك: تشبع + حواف + تغير الحواف عبر الزمن
    sat = (rgb.max(axis=3) - rgb.min(axis=3)).astype(np.float32)
    sat_med = float(np.median(sat.mean(axis=(1, 2))))
    edge_maps = []
    for g in gray[::max(1, len(gray) // 24)][:24]:
        gx = np.abs(np.diff(g.astype(np.float32), axis=1)) > 25
        edge_maps.append(gx)
    edge_density = float(np.mean([e.mean() for e in edge_maps])) if edge_maps else 0
    edge_change = (float(np.mean([np.abs(edge_maps[i].astype(float)
                                          - edge_maps[i - 1].astype(float)).mean()
                                   for i in range(1, len(edge_maps))]))
                   if len(edge_maps) > 1 else 0.0)
    q2 = _gate("Q2", "جرافيك", [
        ("saturation_median", round(sat_med, 2), ">=2.5 (رعب داكن أحادي مقبول، رمادي صرف مرفوض)", sat_med >= 2.5),
        ("edge_density", round(edge_density, 4), "0.008..0.30",
         0.008 <= edge_density <= 0.30),
        ("edge_map_change", round(edge_change, 4), ">=0.002", edge_change >= 0.002),
        ("contrast_std_median", m["median_contrast_std"], ">=18",
         m["median_contrast_std"] >= 18),
    ], {"saturation_median": round(sat_med, 2), "edge_density": round(edge_density, 4),
        "edge_map_change": round(edge_change, 4)},
        {"frames_compared": len(edge_maps)})

    # Q3 صوت من العينات
    samples, rate, peak, clip_r = audio_samples(path)
    if samples is None or len(samples) == 0:
        q3 = _gate("Q3", "صوت", [("has_audio", False, "true", False)],
                   {"has_audio": False})
    else:
        peak_db = 20 * math.log10(peak) if peak > 0 else -99
        rms = float(np.sqrt(np.mean(samples ** 2)))
        rms_db = 20 * math.log10(rms) if rms > 0 else -99
        win = rate // 10
        nwin = len(samples) // win
        wrms = (np.sqrt(np.mean(samples[:nwin * win].reshape(nwin, win) ** 2, axis=1))
                if nwin else np.array([rms]))
        silence_r = float((wrms < 10 ** (-45 / 20)).mean()) if nwin else 1.0
        wdb = 20 * np.log10(np.maximum(wrms, 1e-9))
        dyn = float(np.percentile(wdb, 95) - np.percentile(wdb, 10)) if nwin > 4 else 0
        q3 = _gate("Q3", "صوت", [
            ("peak_dBFS", round(peak_db, 2), "-12..-0.3", -12 <= peak_db <= -0.3),
            ("rms_dBFS", round(rms_db, 2), "-32..-10", -32 <= rms_db <= -10),
            ("clipping_ratio", round(clip_r, 5), "<=0.001", clip_r <= 0.001),
            ("silence_ratio", round(silence_r, 3), "<=0.45", silence_r <= 0.45),
            ("dynamic_range_dB", round(dyn, 2), ">=3", dyn >= 3),
        ], {"peak_dBFS": round(peak_db, 2), "rms_dBFS": round(rms_db, 2),
            "clipping_ratio": round(clip_r, 5), "silence_ratio": round(silence_r, 3),
            "dynamic_range_dB": round(dyn, 2), "samples": len(samples)})

    # Q4 موشن
    motions = [s["motion"] for s in rep["series"][1:]]
    jerk = float(np.median(np.abs(np.diff(motions)))) if len(motions) > 2 else 0.0  # وسيط: القطع المشروع لا يعاقب
    longest_freeze = max((b - a for a, b in rep["freeze_intervals"]), default=0.0)
    q4 = _gate("Q4", "موشن", [
        ("median_motion", m["median_motion"], "0.0015..0.08",
         0.0015 <= m["median_motion"] <= 0.08),
        ("freeze_ratio", m["freeze_ratio"], "<=0.45", m["freeze_ratio"] <= 0.45),
        ("longest_freeze_s", round(longest_freeze, 2), "<=3.0", longest_freeze <= 3.0),
        ("motion_jerk_median", round(jerk, 5), "<=0.02", jerk <= 0.02),
    ], {"median_motion": m["median_motion"], "freeze_ratio": m["freeze_ratio"],
        "longest_freeze_s": round(longest_freeze, 2),
        "motion_jerk_median": round(jerk, 5)},
        {"freeze_intervals": rep["freeze_intervals"]})

    # Q5 انتقالات: قطع = قفزة فرق فريمات فوق عتبة، فحص سواد/وميض حولها
    diffs = np.array([float(np.abs(gray[i].astype(np.float32)
                                    - gray[i - 1].astype(np.float32)).mean() / 255)
                      for i in range(1, len(gray))]) if len(gray) > 1 else np.array([])
    luma = gray.mean(axis=(1, 2))
    black = np.array([float((g < 16).mean()) > 0.92 for g in gray])
    cut_idx = [int(i + 1) for i, d in enumerate(diffs) if d > 0.18]
    # دمج القطع المتجاورة (انتقال ممتد فريمات) في حدث واحد
    cuts = []
    for i in cut_idx:
        if not cuts or i - cuts[-1] > max(2, rgb_fps // 2):
            cuts.append(i)
    black_at_cut = sum(1 for i in cuts
                       if black[max(0, i - 1):i + 2].any())
    flash = sum(1 for i in range(1, len(luma) - 1)
                if abs(luma[i] - luma[i - 1]) > 70 and abs(luma[i + 1] - luma[i]) > 70
                and abs(luma[i + 1] - luma[i - 1]) < 25)
    cuts_per_min = len(cuts) / max(info["duration"], 0.1) * 60
    q5 = _gate("Q5", "انتقالات", [
        ("cuts_detected", len(cuts), "معلومة", True),
        ("black_at_cut", black_at_cut, "==0", black_at_cut == 0),
        ("flash_frames", flash, "==0", flash == 0),
        ("cuts_per_min", round(cuts_per_min, 2), "<=30", cuts_per_min <= 30),
    ], {"cuts_detected": len(cuts), "black_at_cut": black_at_cut,
        "flash_frames": flash, "cuts_per_min": round(cuts_per_min, 2)},
        {"cut_times_s": [round(i / rgb_fps, 2) for i in cuts]})

    # Q6 زوم (مصلح: غياب غير مطلوب لا يُعاقب، ضار واثق يُعاقب)
    zoom = estimate_zoom(gray, rgb_fps)
    q6 = fix_q67.gate_q6(zoom, expect_zoom=expect_zoom)

    # Q7 كابشن آمن (مصلح: منطقة الكابشن فقط، محتوى الهامش معلومة)
    q7 = fix_q67.gate_q7(gray, vertical=vertical,
                         expect_caption=expect_caption,
                         caption_band=caption_band)

    gates = [q1, q2, q3, q4, q5, q6, q7]
    return {"file": os.path.basename(path), "duration": round(info["duration"], 3),
            "width": info["width"], "height": info["height"],
            "gates": gates,
            "passed": [g["id"] for g in gates if g["pass"]],
            "failed": [g["id"] for g in gates if not g["pass"]],
            "overall_pass": all(g["pass"] for g in gates),
            "rubric_overall": rep["overall"],
            "method": "قياس فريمات RGB/رمادية + عينات صوتية، عتبات معلنة، لا مراجع"}


def summary_text(rep):
    lines = [f"جودة Q1-Q7: {rep['file']} — "
             f"{'ناجح كليًا' if rep['overall_pass'] else 'فشل: ' + ','.join(rep['failed'])}"
             f" (روبريك {rep['rubric_overall']}/10)"]
    for g in rep["gates"]:
        lines.append(f"  {g['id']} {g['name']}: {'✓' if g['pass'] else '✗'} {g['score']}/10")
        for a in g["acceptance"]:
            if not a["pass"]:
                lines.append(f"      ✗ {a['metric']}={a['value']} (القبول {a['threshold']})")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="بوابات جودة Q1-Q7 من الفريمات")
    ap.add_argument("video")
    ap.add_argument("--json")
    ap.add_argument("--no-caption", action="store_true")
    ap.add_argument("--expect-zoom", action="store_true",
                    help="زوم مطلوب: غيابه فشل")
    ap.add_argument("--caption-band",
                    help="top,bottom كسور ارتفاع معلنة لمنطقة الكابشن")
    a = ap.parse_args()
    try:
        band = (tuple(float(x) for x in a.caption_band.split(","))
                if a.caption_band else None)
        rep = measure_quality(a.video, expect_caption=not a.no_caption,
                              expect_zoom=True if a.expect_zoom else None,
                              caption_band=band)
    except ValueError as e:
        print("خطأ:", e, file=sys.stderr); sys.exit(2)
    print(summary_text(rep))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
        print("كُتب:", a.json)
    sys.exit(0 if rep["overall_pass"] else 1)
