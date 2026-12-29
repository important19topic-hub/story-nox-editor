#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تصنيف-داكن-حي.py — تصنيف أدق: داكن حي مقابل سواد/داكن مجمّد (مسار ب).

المشكلة (آخر تدريب أقسى، حالة البناء 20 ديسمبر 2026): داكن حي صُنّف
سوادًا مجمّدًا FP. القائم (معالجة-تجميد-سواد.py) رمادي فقط، بلوكات كبيرة
(~20px عند عرض 160)، ودليل حي = نسبة فريمات تتجاوز عتبة بلوك 3.0 إضاءة
بحد أدنى 30% من الفريمات. هذا يذيب: تنفسًا خفيفًا (سعة 1-2 إضاءة)، شمعة
صغيرة، حركة متقطعة (وميض/رمشة كل ثانيتين)، حركة لونية بلا تغيّر إضاءة،
وانجراف تدرّج بطيئًا. وفي المقابل مجمّد ملون/تدرّج متوسطه فوق عتبات
«شبه السواد» لا يدخل أصلًا فئة داكنة (FN)، وجزئي مجمّد لا يُقترح أبدًا.

هذه الوحدة (جديدة، لا تعدّل القائم ولا تُفرض افتراضيًا؛ المنسّق يدمج):
  - RGB لا رمادي: إضاءة + كروما (R-B و G-(R+B)/2).
  - متعدد المقاييس: بلوكات 4px و8px، فروق فورية ومتأخرة (0.75ث)
    وأول-آخر ربع، وحدث أقصى (لا نسبة فريمات) للحركة المتقطعة.
  - تصحيح أرضية ضجيج: كل دليل تماسك يُقاس فائضًا فوق المتوقع من ضجيج
    أبيض مقدَّر من بقايا الفرق عالية التردد، فلا يمرّ تجميدٌ بـgrain
    ولا يُقرأ ضجيج حساس كحركة متماسكة.
  - ضجيج حساس (كروما عالية، قرب سواد، بنية ضعيفة) = حي. grain أحادي
    اللون فوق بنية ثابتة = مجمّد رغم الضجيج. ما بينهما = «غير مؤكد
    يحتاج مراجعة» بلا اقتراح قص (FP أخطر من FN مراجَع).
  - اقتراحات فقط بحالة «بانتظار-اعتماد»، auto_delete/auto_apply=False
    دائمًا، وسواد أقصر من 1.0ث (درامي محتمل) لا يُقترح قصّه أبدًا.

واجهة الدمج المقترحة للمنسّق:
  classify_frames(rgb_frames, fps) -> dict (verdict/confidence/features)
  classify_video(path) -> dict (فك ترميز RGB مصغّر عبر ffmpeg)
  propose_dark_fixes(path) -> اقتراحات بانتظار اعتماد فقط (لا تطبيق)
  generate_dataset(split) / evaluate(split) -> مجموعة مركّبة موسومة
    ومقارنة قبل (القائم) وبعد (هذه) FP/FN.

تشغيل:
  python3 تصنيف-داكن-حي.py فحص فيديو.mp4
  python3 تصنيف-داكن-حي.py اقتراح فيديو.mp4 -o اقتراحات.json
  python3 تصنيف-داكن-حي.py مجموعة --split heldout -o نتائج.json
"""
import argparse
import importlib.util
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# --- عتبات معلنة (قرار اقتراح، لا عتبات Q4) ---
DRAMATIC_MAX_S = 1.0        # أقصر من هذا: درامي محتمل، لا اقتراح قص أبدًا
DARK_MEAN_MAX = 70.0        # وسيط إضاءة فوقه وليس أسود غالبًا: ليس داكنًا
ALIVE_SCORE_MIN = 0.45      # درجة حياة متماسكة فوقها: حي
FROZEN_SCORE_MAX = 0.22     # تحتها (مع حسم الضجيج): مجمّد؛ بينهما: مراجعة
STATIC_NOISE_MAX = 0.18     # ضجيج أبيض تحته: ثابت فعليًا
SENSOR_NOISE_MIN = 0.40     # ضجيج إضاءة أبيض فوقه مرشح ضجيج حساس
SENSOR_CHROMA_RATIO = 0.9   # كروما/إضاءة: حساس مستقل القنوات >> grain أحادي
STRUCTURE_STD_MIN = 4.0     # انحراف بنية الصورة المتوسطة زمنيًا (حساس ~2.8، بنية ثابتة >5)
STATUS_PENDING = "بانتظار-اعتماد"


def _ramp(x, lo, hi):
    return float(min(1.0, max(0.0, (x - lo) / (hi - lo)))) if hi > lo else 0.0


def _blocks(arr, bh, bw):
    """متوسطات بلوكات: (T,H,W) -> (T,gh,gw) بقص الحواف غير القابلة للقسمة."""
    t, h, w = arr.shape
    gh, gw = h // bh, w // bw
    return arr[:, :gh * bh, :gw * bw].reshape(t, gh, bh, gw, bw).mean(axis=(2, 4))


def _white_noise_sigma(diff):
    """تقدير sigma ضجيج أبيض من بقايا فرق الفريمات بعد إزالة متوسط بلوك 4px.

    فرق فريمين ضجيجهما مستقل: var(diff)=2*sigma^2. البقايا داخل البلوك
    تزيل الحركة المتماسكة البطيئة وتبقي عالي التردد."""
    t, h, w = diff.shape
    bh = bw = 4
    gh, gw = h // bh, w // bw
    d = diff[:, :gh * bh, :gw * bw].reshape(t, gh, bh, gw, bw)
    resid = d - d.mean(axis=(2, 4), keepdims=True)
    # تصحيح درجات حرية إزالة متوسط 16 بكسل: var_resid = var*(15/16)
    return float(np.sqrt(max(resid.var(), 0.0) * 16.0 / 15.0 / 2.0))


def extract_features(frames, fps):
    """سمات تصنيف من فريمات RGB (T,H,W,3) uint8/float. دالة صافية."""
    rgb = np.asarray(frames, dtype=np.float32)
    if rgb.ndim != 4 or rgb.shape[-1] != 3 or len(rgb) < 4:
        raise ValueError("frames يجب أن تكون (T,H,W,3) وT>=4")
    # توحيد مقاس التحليل (~128 ارتفاعًا): عتبات البلوك/الشمعة مضبوطة عليه،
    # وgrain مكبّر/مرمّز كتليًا يعود لمقياس بكسل واحد تقريبًا
    factor = int(round(rgb.shape[1] / 128.0))
    if factor >= 2:
        t0, h0, w0, _ = rgb.shape
        gh, gw = h0 // factor, w0 // factor
        rgb = rgb[:, :gh * factor, :gw * factor].reshape(
            t0, gh, factor, gw, factor, 3).mean(axis=(2, 4))
    t = len(rgb)
    luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    chroma = rgb[..., 0] - rgb[..., 2]                    # R-B
    mean_luma = float(np.median(luma.mean(axis=(1, 2))))
    black_ratio = float(np.median((luma < 16).mean(axis=(1, 2))))
    p95 = float(np.median(np.percentile(luma.reshape(t, -1), 95, axis=1)))
    temporal_mean = luma.mean(axis=0)
    structure_std = float(temporal_mean.std())
    gy, gx = np.gradient(temporal_mean)
    structure_grad = float(np.percentile(np.hypot(gx, gy), 95))
    chroma_mag = float(np.abs(chroma).mean())

    d_luma = np.diff(luma, axis=0)
    d_chroma = np.diff(chroma, axis=0)
    noise_sigma = _white_noise_sigma(d_luma)
    chroma_noise_sigma = _white_noise_sigma(d_chroma)
    dup_fraction = float((np.abs(d_luma).mean(axis=(1, 2)) < 0.01).mean())
    # عودة دقيقة لخط أساس واحد: نبض ترميز/تكميم يخطو ويرجع لنفس الفريم،
    # بينما تنفس/شمعة/انجراف لا يعودان لخط أساس مطابق أبدًا
    median_frame = np.median(luma, axis=0)
    baseline_return = float(
        (np.abs(luma - median_frame).mean(axis=(1, 2)) < 0.05).mean())

    # بلوكات صغيرة 4px (شمعة/وميض) وكبيرة 8px (تنفس/انجراف)
    b4 = _blocks(luma, 4, 4)
    b8 = _blocks(luma, 8, 8)
    c8 = _blocks(chroma, 8, 8)
    # ضجيج البلوك نفسه من MAD زمني لوسيط البلوكات: يلتقط grain كتليًا بعد
    # الترميز/التكبير حيث ينهار افتراض الضجيج الأبيض مكانيًا، والحركة
    # الموضعية (شمعة/ظل) لا ترفع الوسيط
    def block_noise(blocks):
        bd = np.diff(blocks, axis=0)
        mad = np.median(np.abs(bd - np.median(bd, axis=0)), axis=0)
        return float(np.median(mad) / 0.6745 / math.sqrt(2.0))
    bn4, bn8, bnc = block_noise(b4), block_noise(b8), block_noise(c8)

    def excess_std(blocks, bn, bias):
        std_map = blocks.std(axis=0)
        top3 = float(np.mean(np.sort(std_map.ravel())[-3:]))
        # انحياز اختيار أعلى 3 من مئات البلوكات: مقاس ~x1.29 عند 48 فريمًا
        expected = bias * bn
        return math.sqrt(max(top3 ** 2 - expected ** 2, 0.0)), top3
    coh4, coh4_raw = excess_std(b4, bn4, 1.34)
    coh8, _ = excess_std(b8, bn8, 1.26)
    coh_chroma, _ = excess_std(c8, bnc, 1.26)

    def excess_max(diff_blocks, bn, z=4.0):
        raw = float(np.abs(diff_blocks).max()) if diff_blocks.size else 0.0
        expected = z * math.sqrt(2.0) * bn
        return max(raw - expected, 0.0), raw
    event4, event4_raw = excess_max(np.diff(b4, axis=0), bn4)
    lag = max(1, int(round(0.75 * fps)))
    if t > lag:
        lag_max, _ = excess_max(b8[lag:] - b8[:-lag], bn8)
        lag_chroma, _ = excess_max(c8[lag:] - c8[:-lag], bnc)
    else:
        lag_max = lag_chroma = 0.0
    q = max(1, t // 4)
    first_last, _ = excess_max(
        (b8[-q:].mean(axis=0) - b8[:q].mean(axis=0))[None],
        bn8 / math.sqrt(q), z=3.0)

    g = luma.mean(axis=(1, 2))                            # إضاءة عالمية
    gd = np.diff(g)
    global_std = float(g.std())
    # ارتباط ذاتي لفرق الإضاءة العالمية: تنفس/وميض متماسك زمنيًا لا أبيض
    if len(gd) > 4 and gd.std() > 1e-6:
        a, b = gd[:-1] - gd[:-1].mean(), gd[1:] - gd[1:].mean()
        autocorr = float((a * b).sum() / max(np.sqrt((a * a).sum() * (b * b).sum()), 1e-9))
    else:
        autocorr = 0.0
    return {
        "duration_s": round(t / float(fps), 3), "frames": int(t),
        "mean_luma": round(mean_luma, 2), "black_ratio": round(black_ratio, 4),
        "p95_luma": round(p95, 2), "structure_std": round(structure_std, 3),
        "structure_grad_p95": round(structure_grad, 3),
        "chroma_mag": round(chroma_mag, 3),
        "noise_sigma": round(noise_sigma, 4),
        "chroma_noise_sigma": round(chroma_noise_sigma, 4),
        "chroma_noise_ratio": round(chroma_noise_sigma / max(noise_sigma, 1e-6), 3),
        "dup_fraction": round(dup_fraction, 4),
        "baseline_return_fraction": round(baseline_return, 4),
        "coherent_std_b4": round(coh4, 4), "coherent_std_b4_raw": round(coh4_raw, 4),
        "coherent_std_b8": round(coh8, 4),
        "coherent_chroma_std": round(coh_chroma, 4),
        "event_max_b4_excess": round(event4, 4), "event_max_b4_raw": round(event4_raw, 4),
        "lag_block_max_excess": round(lag_max, 4),
        "lag_chroma_max_excess": round(lag_chroma, 4),
        "first_last_block_excess": round(first_last, 4),
        "block_noise_b4": round(bn4, 4), "block_noise_b8": round(bn8, 4),
        "global_luma_std": round(global_std, 4),
        "global_diff_autocorr": round(autocorr, 3),
    }


def alive_score(f):
    """درجة حياة متماسكة 0..1 من سمات مصححة الضجيج + تفكيكها للبرهان."""
    parts = {
        "coherent_b4": _ramp(f["coherent_std_b4"], 0.10, 0.42),
        "coherent_b8": _ramp(f["coherent_std_b8"], 0.08, 0.35),
        "event_b4": _ramp(f["event_max_b4_excess"], 1.0, 2.6),
        "lag_block": _ramp(f["lag_block_max_excess"], 0.9, 2.2),
        "first_last": _ramp(f["first_last_block_excess"], 0.5, 1.8),
        "global_breath": _ramp(f["global_luma_std"], 0.12, 0.50),
        "chroma_motion": max(_ramp(f["coherent_chroma_std"], 0.35, 0.90),
                             _ramp(f["lag_chroma_max_excess"], 1.6, 3.2)),
    }
    # أقوى دليلين يهيمنان (وميض متقطع: حدث+متأخر؛ تنفس: متماسك+عالمي)
    # حتى لا يذوب دليل وحيد قوي في متوسط، ولا يكفي وميض ترميز وحيد ضعيف.
    s = sorted(parts.values(), reverse=True)
    score = 0.55 * s[0] + 0.30 * s[1] + 0.15 * (sum(s[2:]) / max(len(s) - 2, 1))
    return round(float(score), 4), {k: round(v, 3) for k, v in parts.items()}


def classify_frames(frames, fps):
    """حكم فترة واحدة: داكن-حي / مجمّد (بأنواعه) / غير-مؤكد / ليس-داكنًا.

    لا اقتراح هنا؛ الاقتراح في propose_from_classification بسياسة المدة."""
    f = extract_features(frames, fps)
    score, parts = alive_score(f)
    is_dark = f["mean_luma"] <= DARK_MEAN_MAX or f["black_ratio"] >= 0.30
    out = {"features": f, "alive_score": score, "score_parts": parts,
           "is_dark": bool(is_dark), "auto_delete": False, "auto_apply": False}
    if not is_dark:
        out.update(verdict="ليس-داكنًا", confidence=0.8,
                   reason="متوسط إضاءة فوق نطاق الداكن؛ تجميده خارج وحدة السواد")
        return out
    if score >= ALIVE_SCORE_MIN and f["baseline_return_fraction"] >= 0.85 \
            and f["event_max_b4_excess"] < 1.6 and f["coherent_std_b4"] < 0.35:
        out.update(verdict="غير-مؤكد-يحتاج-مراجعة", confidence=0.5,
                   reason="خطوات معزولة صغيرة تعود لخط أساس مطابق: نبض "
                          "ترميز أم وميض خفيف؟ مراجعة، لا اقتراح قص")
        return out
    if score >= ALIVE_SCORE_MIN:
        kind = "داكن-حي"
        if f["black_ratio"] > 0.92:
            kind = "سواد-به-عنصر-حي"
        out.update(verdict=kind, confidence=round(0.55 + 0.45 * score, 3),
                   reason="حركة متماسكة فوق أرضية الضجيج (تنفس/شمعة/انجراف/لون)")
        return out
    if score > FROZEN_SCORE_MAX:
        out.update(verdict="غير-مؤكد-يحتاج-مراجعة", confidence=0.5,
                   reason="دليل حياة ضعيف/حدّي: لا اقتراح قص، مراجعة بشرية")
        return out
    # لا حياة متماسكة: حسم الضجيج قبل إعلان التجميد
    noise, ratio = f["noise_sigma"], f["chroma_noise_ratio"]
    structure = f["structure_std"]
    if noise >= SENSOR_NOISE_MIN and ratio >= SENSOR_CHROMA_RATIO:
        if structure < STRUCTURE_STD_MIN and f["mean_luma"] <= 40:
            out.update(verdict="داكن-حي-ضجيج-حساس", confidence=0.72,
                       reason="ضجيج حساس كرومي قرب سواد بلا بنية ثابتة: "
                              "كاميرا حية في ظلام، لا تجميد")
            return out
        out.update(verdict="غير-مؤكد-يحتاج-مراجعة", confidence=0.5,
                   reason="ضجيج كرومي فوق بنية ثابتة: حساس حي ساكن أم "
                          "grain ملون على مجمّد؟ مراجعة، لا اقتراح")
        return out
    # ثابت فعليًا، أو grain أحادي فوق صورة ثابتة (لا يمرّر التجميد)
    if f["black_ratio"] > 0.92 and f["p95_luma"] <= 20 and structure < 3:
        kind = "سواد-ثابت-تمامًا"
    elif f["chroma_mag"] >= 6.0:
        kind = "مجمّد-ملون"
    else:
        kind = "داكن-مجمّد"
    conf = 0.92 if noise < STATIC_NOISE_MAX else 0.78
    out.update(verdict=kind, confidence=conf,
               reason=("ثابت بلا حياة متماسكة ولا ضجيج حساس"
                       if noise < STATIC_NOISE_MAX else
                       "grain أحادي فوق صورة ثابتة لا يصنع حياة"))
    return out


FROZEN_VERDICTS = {"سواد-ثابت-تمامًا", "مجمّد-ملون", "داكن-مجمّد"}


def propose_from_classification(cls, start_s=0.0):
    """سياسة اقتراح: مجمّد ومدة >=1ث فقط؛ درامي قصير وحي وغير مؤكد: لا قص."""
    dur = cls["features"]["duration_s"]
    base = {"start_s": round(start_s, 3), "end_s": round(start_s + dur, 3),
            "duration_s": dur, "verdict": cls["verdict"],
            "confidence": cls["confidence"], "status": STATUS_PENDING,
            "auto_delete": False, "auto_apply": False}
    if cls["verdict"] in FROZEN_VERDICTS and dur < DRAMATIC_MAX_S:
        return {**base, "proposal": None,
                "note": "سواد قصير محتمل درامي: لا يُقترح قصّه"}
    if cls["verdict"] in FROZEN_VERDICTS:
        return {**base, "proposal": {
                    "type": "cut_or_cover", "status": STATUS_PENDING,
                    "recommended": "push_or_card_if_narration_else_cut",
                    "reason": cls["reason"]},
                "note": "اقتراح فقط بانتظار اعتماد صريح؛ لا تطبيق آلي"}
    if cls["verdict"] == "غير-مؤكد-يحتاج-مراجعة":
        return {**base, "proposal": None, "note": "مراجعة بشرية؛ لا اقتراح قص"}
    return {**base, "proposal": None, "note": "داكن حي/ليس داكنًا: لا اقتراح"}


# ------------------------------------------------------------------ فيديو
def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height,r_frame_rate",
                        "-show_entries", "format=duration", "-of", "json", path],
                       capture_output=True, text=True)
    d = json.loads(r.stdout)
    st = d["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    return {"width": st["width"], "height": st["height"],
            "fps": float(num) / max(float(den), 1),
            "duration": float(d["format"]["duration"])}


def classify_video(path, width=144, fps_cap=12.0):
    """تصنيف فيديو كامل كفترة واحدة (للعينات/المقاطع القصيرة)."""
    info = _probe(path)
    fps = min(info["fps"], fps_cap)
    h = max(2, int(round(width * info["height"] / info["width"] / 2)) * 2)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf",
                        f"fps={fps:.4f},scale={width}:{h},format=rgb24",
                        "-f", "rawvideo", "-"], capture_output=True)
    n = len(r.stdout) // (width * h * 3)
    if n < 4:
        raise RuntimeError("تعذر فك ترميز فريمات كافية")
    frames = np.frombuffer(r.stdout[:n * width * h * 3],
                           dtype=np.uint8).reshape(n, h, width, 3).copy()
    cls = classify_frames(frames, fps)
    cls["video"] = {**info, "sample_fps": fps, "sample_size": [width, h]}
    return cls


def propose_dark_fixes(path):
    """واجهة دمج: اقتراح لفيديو/مقطع واحد، بانتظار اعتماد فقط."""
    cls = classify_video(path)
    return {"file": path, "classification": cls,
            "period": propose_from_classification(cls),
            "status": STATUS_PENDING, "auto_delete": False, "auto_apply": False}


# ------------------------------------------------- مجموعة مركّبة موسومة
H, W, FPS = 128, 72, 12.0


def _base_scene(rng, mean=14.0, grad=10.0, tint=(1.0, 0.95, 0.9)):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = mean + grad * (yy / H - 0.5) + grad * 0.5 * (xx / W - 0.5)
    # صورة ظلية داكنة (باب/شخص) بتباين خفيف
    img[(yy > H * 0.35) & (yy < H * 0.9) & (xx > W * 0.38) & (xx < W * 0.62)] += 7
    img[(yy > H * 0.12) & (yy < H * 0.35) & (xx > W * 0.42) & (xx < W * 0.58)] += 5
    return np.stack([img * tint[0], img * tint[1], img * tint[2]], axis=-1)


def _blob(cx, cy, radius):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * radius ** 2))


def _finish(seq):
    return np.clip(np.rint(seq), 0, 255).astype(np.uint8)


def _case(kind, rng, p):
    """توليد حالة واحدة. p: معامل صعوبة/سعة يختلف بين dev وheldout."""
    dur = p.get("dur", 4.0)
    t = int(round(dur * FPS))
    ts = np.arange(t) / FPS
    base = _base_scene(rng, mean=p.get("mean", 14.0), grad=p.get("grad", 10.0),
                       tint=p.get("tint", (1.0, 0.95, 0.9)))
    seq = np.repeat(base[None], t, axis=0).astype(np.float32)
    if kind == "تنفس-خفيف":
        amp = p["amp"]
        seq += (amp * np.sin(2 * np.pi * ts / p.get("period", 4.0)))[:, None, None, None]
    elif kind == "شمعة":
        flick = 1 + 0.35 * np.sin(2 * np.pi * 2.3 * ts + rng.uniform(0, 6)) \
            + rng.normal(0, 0.12, t)
        blob = _blob(W * 0.5, H * 0.62, p.get("radius", 4.0))
        seq += (p["amp"] * flick)[:, None, None, None] * blob[None, :, :, None] \
            * np.array([1.0, 0.62, 0.25], np.float32)
    elif kind == "ضجيج-حساس":
        seq = np.repeat(_base_scene(rng, mean=p.get("mean", 9.0), grad=4.0)[None],
                        t, axis=0).astype(np.float32)
        seq += rng.normal(0, p["sigma"], seq.shape).astype(np.float32)
    elif kind == "تدرج-منجرف":
        yy = np.linspace(0, 1, H, dtype=np.float32)[None, :, None, None]
        seq += (p["amp"] * (ts / dur))[:, None, None, None] * (yy - 0.5) * 2
    elif kind == "ظل-بطيء":
        for i in range(t):
            cx = W * (0.25 + 0.5 * i / max(t - 1, 1))
            seq[i] -= p["amp"] * _blob(cx, H * 0.55, 11)[..., None]
    elif kind == "وميض-متقطع":
        blob = _blob(W * 0.46, H * 0.30, 2.5)
        for start in p["at"]:
            for i in range(int(start * FPS), min(t, int(start * FPS) + 3)):
                seq[i] += p["amp"] * blob[..., None] * np.array([0.9, 0.95, 1.0], np.float32)
    elif kind == "انجراف-كاميرا":
        for i in range(t):
            shift = int(round(i * p["px_per_frame"]))
            seq[i] = np.roll(base, shift, axis=0)
    elif kind == "حركة-لونية":
        s = np.sin(2 * np.pi * ts / 5.0)
        seq[..., 0] += (0.38 * p["amp"] * s)[:, None, None]
        seq[..., 2] -= (p["amp"] * s)[:, None, None]  # 0.299*0.38 ~= 0.114
    elif kind == "غبار":
        for _ in range(p.get("n", 26)):
            x, y = rng.uniform(4, W - 4), rng.uniform(4, H - 4)
            vx, vy = rng.uniform(-2, 2), rng.uniform(1, 4)
            for i in range(t):
                xi, yi = int(x + vx * ts[i]), int(y + vy * ts[i])
                if 0 <= xi < W and 0 <= yi < H:
                    seq[i, yi, xi] += p["amp"]
    elif kind == "سواد-ثابت":
        seq[:] = p["level"]
    elif kind == "مجمّد-ملون":
        pass  # base بتدرج ولون، ثابت
    elif kind == "داكن-مجمّد-بنية":
        pass
    elif kind == "مجمّد-ليتربوكس":
        seq[:, :18] = 2
        seq[:, -18:] = 2
    elif kind == "مجمّد-grain":
        g = rng.normal(0, p["sigma"], (t, H, W, 1)).astype(np.float32)
        if p.get("colored"):
            g = rng.normal(0, p["sigma"], seq.shape).astype(np.float32)
        seq += g
    elif kind == "مجمّد-نبض-ترميز":
        for i in range(t):
            if i % int(FPS) == 0 and i:
                seq[i, 32:64, 18:54] += p["amp"]
    elif kind == "مجمّد-شمعة-ثابتة":
        blob = _blob(W * 0.5, H * 0.62, 4.0)
        seq += p["amp"] * blob[..., None] * np.array([1.0, 0.62, 0.25], np.float32)
    elif kind == "مجمّد-نمط-ثابت":
        seq += rng.normal(0, p["sigma"], (1, H, W, 3)).astype(np.float32)
    elif kind == "مجمّد-نص-ثابت":
        seq[:, 88:94, 12:60] += 55
        seq[:, 98:102, 20:52] += 40
    else:
        raise ValueError(kind)
    return _finish(seq)


# (kind, label, params) — dev للضبط، heldout ببذور/سعات مختلفة لم تُضبط عليها
_DEV = [
    ("تنفس-خفيف", "حي", {"amp": 1.6}), ("تنفس-خفيف", "حي", {"amp": 0.9, "period": 3.2}),
    ("تنفس-خفيف", "حي", {"amp": 2.6, "period": 5.0}),
    ("شمعة", "حي", {"amp": 34}), ("شمعة", "حي", {"amp": 16, "radius": 3.0}),
    ("شمعة", "حي", {"amp": 9, "radius": 2.2}),
    ("ضجيج-حساس", "حي", {"sigma": 2.2}), ("ضجيج-حساس", "حي", {"sigma": 1.2}),
    ("ضجيج-حساس", "حي", {"sigma": 3.5, "mean": 12}),
    ("تدرج-منجرف", "حي", {"amp": 3.2}), ("تدرج-منجرف", "حي", {"amp": 1.8}),
    ("ظل-بطيء", "حي", {"amp": 8}), ("ظل-بطيء", "حي", {"amp": 5}),
    ("وميض-متقطع", "حي", {"amp": 42, "at": [0.8, 2.6]}),
    ("وميض-متقطع", "حي", {"amp": 26, "at": [1.4]}),
    ("انجراف-كاميرا", "حي", {"px_per_frame": 0.34}),
    ("حركة-لونية", "حي", {"amp": 5.0, "mean": 20, "tint": (0.8, 0.9, 1.25)}),
    ("غبار", "حي", {"amp": 46}),
    ("تنفس-خفيف", "حي", {"amp": 1.1, "mean": 7, "grad": 3}),
    ("شمعة", "حي", {"amp": 13, "radius": 2.4, "mean": 6, "grad": 2}),
    ("وميض-متقطع", "حي", {"amp": 30, "at": [1.2, 3.0], "mean": 6, "grad": 2}),
    ("تدرج-منجرف", "حي", {"amp": 2.2, "mean": 7, "grad": 3}),
    ("سواد-ثابت", "مجمّد", {"level": 0}), ("سواد-ثابت", "مجمّد", {"level": 6}),
    ("سواد-ثابت", "مجمّد", {"level": 13}),
    ("مجمّد-ملون", "مجمّد", {"mean": 30, "grad": 26, "tint": (0.55, 0.75, 1.5)}),
    ("مجمّد-ملون", "مجمّد", {"mean": 44, "grad": 30, "tint": (1.45, 0.6, 0.55)}),
    ("داكن-مجمّد-بنية", "مجمّد", {"mean": 24, "grad": 18}),
    ("مجمّد-ليتربوكس", "مجمّد", {"mean": 26, "grad": 14}),
    ("مجمّد-grain", "مجمّد", {"sigma": 1.6, "mean": 22, "grad": 16}),
    ("مجمّد-grain", "مجمّد", {"sigma": 2.8, "mean": 18, "grad": 12}),
    ("مجمّد-grain", "مجمّد", {"sigma": 2.0, "mean": 5, "grad": 2}),
    ("مجمّد-نبض-ترميز", "مجمّد", {"amp": 0.8, "mean": 20}),
    ("مجمّد-شمعة-ثابتة", "مجمّد", {"amp": 30}),
    ("مجمّد-نمط-ثابت", "مجمّد", {"sigma": 2.4, "mean": 10, "grad": 5}),
    ("مجمّد-نص-ثابت", "مجمّد", {"mean": 16}),
    # حدّية: تُحسب وتُعلَّم edge؛ غير المؤكد فيها ليس FP
    ("تنفس-خفيف", "حي", {"amp": 0.45, "period": 4.0, "edge": True}),
    ("ضجيج-حساس", "حي", {"sigma": 0.65, "edge": True}),
    ("مجمّد-grain", "مجمّد", {"sigma": 2.2, "mean": 20, "grad": 14,
                              "colored": True, "edge": True}),
    ("سواد-ثابت", "مجمّد", {"level": 4, "dur": 0.6, "edge": True}),  # درامي قصير
]
_HELDOUT = [
    ("تنفس-خفيف", "حي", {"amp": 1.25, "period": 3.7}),
    ("تنفس-خفيف", "حي", {"amp": 2.1, "period": 4.6}),
    ("تنفس-خفيف", "حي", {"amp": 0.75, "period": 2.9}),
    ("شمعة", "حي", {"amp": 24, "radius": 3.4}),
    ("شمعة", "حي", {"amp": 12, "radius": 2.6}),
    ("شمعة", "حي", {"amp": 46, "radius": 5.0}),
    ("ضجيج-حساس", "حي", {"sigma": 1.7, "mean": 8}),
    ("ضجيج-حساس", "حي", {"sigma": 2.9, "mean": 11}),
    ("ضجيج-حساس", "حي", {"sigma": 0.95, "mean": 7}),
    ("تدرج-منجرف", "حي", {"amp": 2.5}), ("تدرج-منجرف", "حي", {"amp": 4.4}),
    ("ظل-بطيء", "حي", {"amp": 6.5}), ("ظل-بطيء", "حي", {"amp": 10}),
    ("وميض-متقطع", "حي", {"amp": 34, "at": [0.6, 2.1, 3.4]}),
    ("وميض-متقطع", "حي", {"amp": 20, "at": [2.0]}),
    ("انجراف-كاميرا", "حي", {"px_per_frame": 0.25}),
    ("حركة-لونية", "حي", {"amp": 3.8, "mean": 24, "tint": (0.7, 0.95, 1.35)}),
    ("غبار", "حي", {"amp": 38, "n": 18}),
    ("تنفس-خفيف", "حي", {"amp": 0.95, "period": 3.5, "mean": 8, "grad": 3}),
    ("شمعة", "حي", {"amp": 17, "radius": 2.8, "mean": 7, "grad": 2}),
    ("وميض-متقطع", "حي", {"amp": 24, "at": [1.8], "mean": 7, "grad": 2}),
    ("تدرج-منجرف", "حي", {"amp": 2.8, "mean": 8, "grad": 4}),
    ("سواد-ثابت", "مجمّد", {"level": 2}), ("سواد-ثابت", "مجمّد", {"level": 9}),
    ("سواد-ثابت", "مجمّد", {"level": 15}),
    ("مجمّد-ملون", "مجمّد", {"mean": 36, "grad": 34, "tint": (0.5, 1.15, 0.8)}),
    ("مجمّد-ملون", "مجمّد", {"mean": 52, "grad": 26, "tint": (0.65, 0.8, 1.45)}),
    ("داكن-مجمّد-بنية", "مجمّد", {"mean": 30, "grad": 22}),
    ("مجمّد-ليتربوكس", "مجمّد", {"mean": 34, "grad": 18}),
    ("مجمّد-grain", "مجمّد", {"sigma": 2.2, "mean": 26, "grad": 18}),
    ("مجمّد-grain", "مجمّد", {"sigma": 3.4, "mean": 20, "grad": 10}),
    ("مجمّد-grain", "مجمّد", {"sigma": 1.4, "mean": 4, "grad": 2}),
    ("مجمّد-نبض-ترميز", "مجمّد", {"amp": 1.1, "mean": 24}),
    ("مجمّد-شمعة-ثابتة", "مجمّد", {"amp": 22}),
    ("مجمّد-نمط-ثابت", "مجمّد", {"sigma": 3.0, "mean": 12, "grad": 6}),
    ("مجمّد-نص-ثابت", "مجمّد", {"mean": 20, "grad": 14}),
    ("تنفس-خفيف", "حي", {"amp": 0.55, "period": 4.4, "edge": True}),
    ("ضجيج-حساس", "حي", {"sigma": 0.8, "edge": True}),
    ("مجمّد-grain", "مجمّد", {"sigma": 1.8, "mean": 24, "grad": 16,
                              "colored": True, "edge": True}),
    ("سواد-ثابت", "مجمّد", {"level": 3, "dur": 0.7, "edge": True}),
]


_GENERALIZATION = [
    ("تنفس-خفيف", "حي", {"amp": 1.05, "period": 3.4, "mean": 9, "grad": 4}),
    ("تنفس-خفيف", "حي", {"amp": 1.9, "period": 4.2}),
    ("شمعة", "حي", {"amp": 15, "radius": 2.7, "mean": 7, "grad": 3}),
    ("شمعة", "حي", {"amp": 28, "radius": 3.8}),
    ("ضجيج-حساس", "حي", {"sigma": 1.45, "mean": 8}),
    ("ضجيج-حساس", "حي", {"sigma": 2.6, "mean": 10}),
    ("تدرج-منجرف", "حي", {"amp": 2.4, "mean": 8, "grad": 3}),
    ("ظل-بطيء", "حي", {"amp": 7}),
    ("وميض-متقطع", "حي", {"amp": 28, "at": [0.9, 2.9], "mean": 7, "grad": 2}),
    ("انجراف-كاميرا", "حي", {"px_per_frame": 0.29}),
    ("حركة-لونية", "حي", {"amp": 4.4, "mean": 22, "tint": (0.75, 0.9, 1.3)}),
    ("غبار", "حي", {"amp": 42, "n": 22}),
    ("سواد-ثابت", "مجمّد", {"level": 5}),
    ("سواد-ثابت", "مجمّد", {"level": 11}),
    ("مجمّد-ملون", "مجمّد", {"mean": 40, "grad": 30, "tint": (0.6, 0.85, 1.4)}),
    ("داكن-مجمّد-بنية", "مجمّد", {"mean": 27, "grad": 20}),
    ("مجمّد-ليتربوكس", "مجمّد", {"mean": 30, "grad": 16}),
    ("مجمّد-grain", "مجمّد", {"sigma": 2.5, "mean": 24, "grad": 15}),
    ("مجمّد-grain", "مجمّد", {"sigma": 1.7, "mean": 6, "grad": 3}),
    ("مجمّد-نبض-ترميز", "مجمّد", {"amp": 0.95, "mean": 22}),
    ("مجمّد-شمعة-ثابتة", "مجمّد", {"amp": 26}),
    ("مجمّد-نمط-ثابت", "مجمّد", {"sigma": 2.7, "mean": 11, "grad": 5}),
    ("مجمّد-نص-ثابت", "مجمّد", {"mean": 18, "grad": 12}),
    ("سواد-ثابت", "مجمّد", {"level": 4, "dur": 0.8, "edge": True}),
]


def generate_dataset(split="dev"):
    spec = {"dev": _DEV, "heldout": _HELDOUT,
            "generalization": _GENERALIZATION}[split]
    seed0 = {"dev": 20261220, "heldout": 20271207,
             "generalization": 20281225}[split]
    cases = []
    for i, (kind, label, p) in enumerate(spec):
        rng = np.random.default_rng(seed0 + i * 131)
        cases.append({"id": f"{split}-{i:02d}", "kind": kind, "label": label,
                      "edge": bool(p.get("edge")), "params": {k: v for k, v in p.items()},
                      "frames": _case(kind, rng, p), "fps": FPS})
    return cases


def _load_baseline():
    path = os.path.join(HERE, "معالجة-تجميد-سواد.py")
    spec = importlib.util.spec_from_file_location("baseline_black_freeze", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def baseline_actionable(frames, fps, mod=None):
    """قبل: دوال القائم نفسها على نفس الفريمات (رمادي، أكبر فترة داكنة).

    تقريب معلن: detect_black_freeze على ملف تضيف تنقية حدود/صوت، لكن
    قرار التصنيف نفسه classify_period بعتباته؛ هنا نغذّيه بنفس الفريمات."""
    mod = mod or _load_baseline()
    rgb = frames.astype(np.float32)
    gray = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1]
            + 0.114 * rgb[..., 2]).astype(np.uint8)
    feats = mod._frame_features(gray, fps)
    runs = mod._dark_runs(feats["category"], fps)
    if not runs:
        return {"actionable": False, "kind": "لا-فترة-داكنة-عند-القائم"}
    a, b, cat = max(runs, key=lambda r: r[1] - r[0])
    frozen, live = mod._run_stats(feats, a, b)
    dur = (b - a + 1) / fps
    cls = mod.classify_period(dur, frozen, False, live_evidence=live, category=cat)
    return {"actionable": bool(cls["actionable"]), "kind": cls["kind"],
            "category": cat, "run_duration_s": round(dur, 3),
            "frozen_fraction": round(frozen, 3), "live_evidence": round(live, 3)}


def evaluate(split="heldout"):
    """مقارنة قبل/بعد: إيجابي = اقتراح قص قابل للتنفيذ باعتماد.

    FP: حي اقتُرح قصّه (الأخطر). FN: مجمّد لم يُقترح (منه مراجعة معلنة
    وحالة درامي قصير محمي بالسياسة تُستثنى من FN وتُذكر وحدها)."""
    mod = _load_baseline()
    rows = []
    for case in generate_dataset(split):
        cls = classify_frames(case["frames"], case["fps"])
        prop = propose_from_classification(cls)
        after = prop["proposal"] is not None
        before = baseline_actionable(case["frames"], case["fps"], mod)
        dramatic = case["params"].get("dur", 4.0) < DRAMATIC_MAX_S
        rows.append({
            "id": case["id"], "kind": case["kind"], "label": case["label"],
            "edge": case["edge"], "dramatic_short": dramatic,
            "before_actionable": before["actionable"], "before_kind": before["kind"],
            "after_actionable": after, "after_verdict": cls["verdict"],
            "alive_score": cls["alive_score"], "confidence": cls["confidence"],
            "features": cls["features"]})
    def counts(key):
        tp = sum(r[key] and r["label"] == "مجمّد" and not r["dramatic_short"] for r in rows)
        fp = sum(r[key] and r["label"] == "حي" for r in rows)
        fn = sum(not r[key] and r["label"] == "مجمّد" and not r["dramatic_short"] for r in rows)
        tn = sum(not r[key] and r["label"] == "حي" for r in rows)
        return {"TP": tp, "FP": fp, "FN": fn, "TN": tn}
    return {"split": split, "cases": len(rows),
            "before": counts("before_actionable"),
            "after": counts("after_actionable"),
            "after_review": sum(r["after_verdict"] == "غير-مؤكد-يحتاج-مراجعة"
                                for r in rows),
            "dramatic_protected": sum(r["dramatic_short"] and not r["after_actionable"]
                                      for r in rows),
            "rows": rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description="تصنيف داكن حي مقابل مجمّد — اقتراح فقط")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("فحص", "اقتراح"):
        s = sub.add_parser(name)
        s.add_argument("video")
        s.add_argument("-o", "--out")
    s = sub.add_parser("مجموعة")
    s.add_argument("--split", choices=["dev", "heldout", "generalization"],
                   default="heldout")
    s.add_argument("-o", "--out")
    a = ap.parse_args(argv)
    if a.cmd == "مجموعة":
        result = evaluate(a.split)
        print(f"split={a.split} cases={result['cases']} "
              f"before={result['before']} after={result['after']} "
              f"review={result['after_review']}")
        for r in result["rows"]:
            flag = ""
            if r["before_actionable"] and r["label"] == "حي":
                flag += " [قبل FP]"
            if r["after_actionable"] and r["label"] == "حي":
                flag += " [بعد FP!]"
            if not r["after_actionable"] and r["label"] == "مجمّد" \
                    and not r["dramatic_short"]:
                flag += " [بعد FN]"
            print(f"{r['id']} {r['kind']} label={r['label']} "
                  f"before={r['before_actionable']} after={r['after_verdict']} "
                  f"score={r['alive_score']}{flag}")
    elif a.cmd == "فحص":
        result = classify_video(a.video)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        result = propose_dark_fixes(a.video)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    if getattr(a, "out", None):
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
