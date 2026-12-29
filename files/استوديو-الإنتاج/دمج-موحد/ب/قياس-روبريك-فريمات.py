#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
قياس-روبريك-فريمات.py — روبريك بصري يُقاس من بكسلات الفريمات فعليًا.
لا إدخال مراجع ولا حكم ذوقي: كل درجة دالة معلنة في قياس رقمي من الفريم.

الأبعاد (0..10 لكل بُعد، أوزان معلنة):
  سواد        نسبة فريمات شبه سوداء + متوسط نسبة البكسل الأسود
  تجميد       نسبة فريمات لا تتغير عن سابقتها (فرق متوسط < عتبة)
  حدة         تباين لابلاسيان (log) — الحواف الحقيقية لا الانطباع
  تباين       انحراف معياري للإضاءة + مدى p5..p95
  حركة        متوسط فرق الفريمات: صفر=ميت، مفرط=اهتزاز/ضجيج، بينهما حيّ
  منطقة كابشن حواف/سطوع داخل منطقة الكابشن الآمنة مقابل خارجها وحوافها

العينة: فريمات رمادية بعرض 270px بمعدل حتى 2fps (سقف 240 فريمًا،
يُخفَّض المعدل للطويل حتى لا يتحول القياس لرندر ثانٍ).
الحكم: >=7.5 جاهز للمراجعة | 6..7.5 يحتاج تحسينًا | <6 إعادة
(قاعدة طبقة نظام البرومبتات: «روبريك تحت 6 إعادة»).
تشغيل: python3 قياس-روبريك-فريمات.py فيديو.mp4 [--json تقرير.json] [--no-caption]
"""
from __future__ import annotations
import argparse, json, math, os, subprocess, sys
import numpy as np

WEIGHTS = {"سواد": 0.18, "تجميد": 0.14, "حدة": 0.18,
           "تباين": 0.14, "حركة": 0.16, "منطقة_كابشن": 0.20}
BLACK_PIXEL = 16        # إضاءة تحتها = بكسل أسود
BLACK_FRAME = 0.92      # نسبة بكسل أسود تجعل الفريم «أسود»
FREEZE_DIFF = 0.002     # متوسط فرق مطلق/255 تحتها = فريم مجمّد
EDGE_GRAD = 25.0        # تدرج فوقه = حافة (نص/تفصيل)


def _clamp10(x):
    return round(max(0.0, min(10.0, float(x))), 2)


def _band(x, lo, hi, peak_lo, peak_hi):
    """0 عند lo/hi خارجًا، 10 داخل [peak_lo,peak_hi]، خطي بينهما."""
    if peak_lo <= x <= peak_hi:
        return 10.0
    if x < peak_lo:
        return 0.0 if x <= lo else 10.0 * (x - lo) / (peak_lo - lo)
    return 0.0 if x >= hi else 10.0 * (hi - x) / (hi - peak_hi)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height",
                        "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"ffprobe فشل على {path}")
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        raise ValueError("لا مسار فيديو")
    return {"duration": float(d["format"]["duration"]),
            "width": int(v["width"]), "height": int(v["height"])}


def extract_frames(path, duration, max_frames=240, width=270):
    """يرجع (مصفوفة N×H×W uint8, fps العينة). فك ترميز واحد بأنبوب خام."""
    fps = min(2.0, max_frames / max(duration, 0.1))
    # الارتفاع من النسبة مع تقريب لزوجي حتى لا يرفض ffmpeg
    info = probe(path)
    h = max(2, int(round(width * info["height"] / info["width"] / 2)) * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", path,
           "-vf", f"fps={fps:.4f},scale={width}:{h},format=gray",
           "-f", "rawvideo", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise ValueError("فك ترميز الفريمات فشل: " + r.stderr.decode()[-300:])
    n = len(r.stdout) // (width * h)
    frames = np.frombuffer(r.stdout[:n * width * h], dtype=np.uint8)
    return frames.reshape(n, h, width).copy(), fps, info


def _laplacian_var(g):
    g = g.astype(np.float32)
    lap = (-4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1]
           + g[1:-1, :-2] + g[1:-1, 2:])
    return float(lap.var())


def _edge_density(g):
    gx = np.abs(np.diff(g.astype(np.float32), axis=1))
    gy = np.abs(np.diff(g.astype(np.float32), axis=0))
    return float((gx > EDGE_GRAD).mean()), float((gy > EDGE_GRAD).mean())


def caption_zone(h, w, vertical):
    """منطقة الكابشن الآمنة: عمودي 62%..90%، أفقي 72%..94% من الارتفاع."""
    a, b = (0.62, 0.90) if vertical else (0.72, 0.94)
    return int(h * a), int(h * b)


def frame_metrics(frames, vertical=True):
    """قياسات كل فريم على حدة (تُعرض كسلسلة في الواجهة أيضًا)."""
    out, prev = [], None
    h, w = frames.shape[1], frames.shape[2]
    za, zb = caption_zone(h, w, vertical)
    for i, g in enumerate(frames):
        gf = g.astype(np.float32)
        motion = 0.0 if prev is None else float(np.abs(gf - prev).mean() / 255.0)
        zone = g[za:zb]
        zex, zey = _edge_density(zone)
        top = g[:max(2, int(h * 0.08))]           # هامش علوي يجب أن يبقى نظيفًا
        bottom = g[int(h * 0.95):]                 # هامش سفلي (واجهة المنصة)
        out.append({
            "i": i,
            "black_ratio": round(float((g < BLACK_PIXEL).mean()), 4),
            "mean_luma": round(float(gf.mean()), 2),
            "contrast_std": round(float(gf.std()), 2),
            "range_p5_p95": round(float(np.percentile(g, 95) - np.percentile(g, 5)), 2),
            "sharpness_lap_var": round(_laplacian_var(g), 2),
            "motion": round(motion, 5),
            "caption_edge": round(max(zex, zey), 4),
            "caption_bright": round(float((zone > 180).mean()), 4),
            "top_edge": round(max(_edge_density(top)), 4),
            "bottom_edge": round(max(_edge_density(bottom)), 4) if bottom.size else 0.0,
        })
        prev = gf
    return out


def _intervals(flags, fps):
    """فترات [بداية,نهاية] بالثواني من أعلام فريمات متتالية."""
    out, start = [], None
    for i, f in enumerate(flags + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append([round(start / fps, 2), round(i / fps, 2)])
            start = None
    return out


def score(metrics, expect_caption=True):
    """من قياسات الفريمات إلى درجات الروبريك — كل صيغة معلنة هنا."""
    n = len(metrics)
    if n == 0:
        raise ValueError("لا فريمات للقياس")
    med = lambda k: float(np.median([m[k] for m in metrics]))
    mean = lambda k: float(np.mean([m[k] for m in metrics]))
    black_frames = [m["black_ratio"] > BLACK_FRAME for m in metrics]
    frozen = [i > 0 and m["motion"] < FREEZE_DIFF for i, m in enumerate(metrics)]
    black_r, freeze_r = np.mean(black_frames), np.mean(frozen[1:]) if n > 1 else 0.0

    s_black = _clamp10(10 * (1 - black_r / 0.5) if black_r < 0.5 else 0)
    s_freeze = _clamp10(10 * (1 - freeze_r / 0.8) if freeze_r < 0.8 else 0)
    # حدة: log10(تباين لابلاسيان) — 1=ضبابي جدًا، 3+=حاد
    s_sharp = _clamp10(_band(math.log10(med("sharpness_lap_var") + 1),
                             0.3, 5.5, 2.2, 4.5))
    s_contrast = _clamp10(0.6 * _band(med("contrast_std"), 2, 130, 28, 85)
                          + 0.4 * _band(med("range_p5_p95"), 5, 255, 70, 230))
    # حركة: وسيط فرق الفريمات؛ 0.002..0.06 حيّ، فوق 0.15 اهتزاز/قطع متواصل
    mot = med("motion") if n > 2 else mean("motion")
    s_motion = _clamp10(_band(mot, 0.0, 0.18, 0.004, 0.06))
    if expect_caption:
        # كابشن مقروء = حواف نصية معتدلة داخل المنطقة، وهامشان نظيفان
        presence = _band(med("caption_edge"), 0.0, 0.35, 0.008, 0.12)
        bright = _band(med("caption_bright"), 0.0, 0.6, 0.002, 0.25)
        margins = 10 - 40 * max(0.0, med("bottom_edge") - 0.02) \
                     - 25 * max(0.0, med("top_edge") - 0.03)
        # نظافة الهوامش لا تُحتسب وحدها: شاشة سوداء هوامشها نظيفة وليست كابشن
        s_caption = _clamp10(0.55 * presence + 0.20 * bright
                             + 0.25 * max(0.0, margins) * presence / 10.0)
    else:
        s_caption = None

    dims = {"سواد": s_black, "تجميد": s_freeze, "حدة": s_sharp,
            "تباين": s_contrast, "حركة": s_motion, "منطقة_كابشن": s_caption}
    wsum = sum(w for k, w in WEIGHTS.items() if dims[k] is not None)
    overall = round(sum(WEIGHTS[k] * dims[k] for k in WEIGHTS
                        if dims[k] is not None) / wsum, 2)
    verdict = ("جاهز للمراجعة" if overall >= 7.5 else
               "يحتاج تحسينًا" if overall >= 6 else "إعادة (روبريك تحت 6)")
    return {
        "dimensions": dims, "weights": WEIGHTS, "overall": overall,
        "verdict": verdict,
        "measured": {
            "frames": n, "black_frame_ratio": round(float(black_r), 4),
            "freeze_ratio": round(float(freeze_r), 4),
            "median_sharpness_lap_var": med("sharpness_lap_var"),
            "median_contrast_std": med("contrast_std"),
            "median_motion": round(mot, 5),
            "median_caption_edge": med("caption_edge"),
            "median_caption_bright": med("caption_bright"),
            "median_mean_luma": med("mean_luma"),
        },
        "_black_flags": black_frames, "_freeze_flags": frozen,
    }


def measure(path, expect_caption=True, max_frames=240):
    """القياس الكامل لملف فيديو: فريمات -> قياسات -> روبريك + فترات."""
    if not os.path.isfile(path):
        raise ValueError(f"ملف غير موجود: {path}")
    info = probe(path)
    frames, fps, _ = extract_frames(path, info["duration"], max_frames)
    vertical = info["height"] >= info["width"]
    metrics = frame_metrics(frames, vertical=vertical)
    for m in metrics:
        m["t"] = round(m["i"] / fps, 3)
    rep = score(metrics, expect_caption=expect_caption)
    rep["black_intervals"] = _intervals(rep.pop("_black_flags"), fps)
    rep["freeze_intervals"] = _intervals(rep.pop("_freeze_flags"), fps)
    rep.update({"file": os.path.basename(path), "duration": round(info["duration"], 3),
                "width": info["width"], "height": info["height"],
                "vertical": vertical, "sample_fps": round(fps, 3),
                "expect_caption": expect_caption,
                "method": "بكسلات فريمات رمادية 270px، لا إدخال مراجع",
                "series": metrics})
    return rep


def summary_text(rep):
    d = rep["dimensions"]
    lines = [f"روبريك فريمات: {rep['file']} — {rep['overall']}/10 ({rep['verdict']})",
             f"المدة {rep['duration']}ث، {rep['width']}×{rep['height']}، "
             f"عينة {rep['measured']['frames']} فريمًا @ {rep['sample_fps']}fps"]
    for k, v in d.items():
        lines.append(f"  {k}: {'—' if v is None else v}/10 (وزن {WEIGHTS[k]})")
    m = rep["measured"]
    lines.append(f"قياسات: سواد {m['black_frame_ratio']:.1%}، تجميد {m['freeze_ratio']:.1%}، "
                 f"حدة وسيط {m['median_sharpness_lap_var']}، تباين {m['median_contrast_std']}، "
                 f"حركة وسيط {m['median_motion']}، حواف كابشن {m['median_caption_edge']}")
    if rep["black_intervals"]:
        lines.append(f"فترات سواد: {rep['black_intervals']}")
    if rep["freeze_intervals"]:
        lines.append(f"فترات تجميد: {rep['freeze_intervals']}")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="روبريك بصري من فريمات الفيديو فعليًا")
    ap.add_argument("video")
    ap.add_argument("--json", help="اكتب التقرير الكامل JSON هنا")
    ap.add_argument("--no-caption", action="store_true",
                    help="لا تتوقع كابشن (يُستبعد بُعده من الوزن)")
    a = ap.parse_args()
    try:
        rep = measure(a.video, expect_caption=not a.no_caption)
    except ValueError as e:
        print("خطأ:", e, file=sys.stderr); sys.exit(2)
    print(summary_text(rep))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
        print("كُتب:", a.json)
