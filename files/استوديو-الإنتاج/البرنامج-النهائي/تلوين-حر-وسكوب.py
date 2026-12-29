#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تلوين حر وسكوب — وحدة مستقلة لبرنامج مونتاج Story Nox
========================================================
1) HSL ثانوي حر أدق من قطاعات huesaturation (60° ثابتة في تلوين-وميكس.py):
   مركز hue أي قيمة 0..360، عرض نطاق plateau بوزن كامل، وfeather ناعم
   (smoothstep) على كل جانب يهبط بالوزن 1←0 تدريجيًا — بلا قفزات قطاعات.
   تعديل hue/saturation/lightness يُضرب في الوزن لكل بكسل، وبوابة تشبّع
   ناعمة تمنع انجراف الرمادي (hue غير مستقر عند s≈0).
   حماية جلد اختيارية (skin_protect 0..1): هيورستك لوني بسيط موثّق أدناه،
   ليست كشف وجوه.
2) Scopes متعددة الفريمات: عيّنة فريمات موزعة بالتساوي من فيديو (ffmpeg)
   وتجميع waveform + vectorscope + histogram بمتوسط وذروة (peak) عبر
   الفريمات، وقياس رقمي: نسب قصّ أسود/أبيض (متوسط وذروة وأسوأ فريم)،
   تشبّع، توزيع hue، وإنذارات بعتبات معلنة قابلة للضبط، وصورة scope
   مركّبة PNG بـPIL.
محلي بالكامل (numpy + PIL + ffmpeg)، بلا ثري دي، بلا نشر، بلا مدفوع.

دلالة النطاق (مهمة للدمج):
    width_deg   = عرض المنطقة ذات الوزن الكامل (plateau) بالدرجات.
    feather_deg = عرض منطقة الانتقال الناعم على *كل* جانب خارج الـplateau.
    الوزن = 1 داخل width/2 من المركز، يهبط smoothstep إلى 0 عند
    width/2 + feather، وصفر بعدها. feather=0 حافة صلبة (تُحذَّر).
    مثال: center=17, width=20, feather=10 ← كامل 7..27، ناعم حتى 37،
    صفر عند 47 — بينما قطاعا huesaturation ‏(ry) يعطيان 47 وزنًا كاملًا.

حماية الجلد (هيورستك، حدودها صريحة):
    جلد-شبيه = hue في ~8..48° ببوابات ناعمة، s في ~0.12..0.80،
    l في ~0.15..0.90، وR>G>B. الوزن النهائي ×= (1 - skin_protect×جلد).
    قد تحمي خشبًا/برتقاليًا باهتًا مشابهًا، وقد تفوّت جلدًا تحت إضاءة
    ملوّنة قوية أو خارج نطاق s/l — راجع بصريًا دائمًا.

الاستخدام كمكتبة (نفس نمط برنامج.py: تحميل بالمسار عبر importlib):
    mod = _load("free_color", os.path.join(HERE, "تلوين-حر-وسكوب.py"))
    mod.apply_free_hsl("in.mp4", "out.mp4", center_deg=17, width_deg=24,
                       feather_deg=18, saturation=-0.5, skin_protect=0.8)
    data = mod.scopes_multi("in.mp4", max_frames=12, png_path="scopes.png")

CLI:
    python3 تلوين-حر-وسكوب.py --self-test
    python3 تلوين-حر-وسكوب.py hsl-حر in.mp4 out.mp4 --center 17 --width 24 \
        --feather 18 --saturation -0.5 [--hue 10] [--light 0.05] [--skin-protect 0.8]
    python3 تلوين-حر-وسكوب.py سكوبس in.mp4 [--frames 12] [--png scopes.png]
رمز الخروج: 0 نجاح، 1 فشل اختبار، 2 خطأ إدخال. الإنذارات قياس لا فشل.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

def _load_q24(name, filename):
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(name, os.path.join(HERE, filename))
    _mod = _ilu.module_from_spec(_spec)
    import sys as _sys
    _sys.modules[name] = _mod
    _spec.loader.exec_module(_mod)
    return _mod


_design_q2 = _load_q24("design_tokens_q2", "توكنات-تصميم-Q2.py")
TOKENS = _design_q2.load_design_tokens()

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff", ".ppm")


class Reject(ValueError):
    """إعداد ضار/غير صالح — يُرفض قبل أي رندر."""


def _run(cmd, timeout=900):
    p = subprocess.run(cmd, capture_output=True, timeout=timeout)
    if p.returncode != 0:
        tail = p.stderr.decode("utf-8", "replace")[-1500:]
        raise RuntimeError(f"ffmpeg فشل ({p.returncode}): {tail}")
    return p


# ============================================================ تحويلات لون
def rgb_to_hsl(rgb):
    """RGB ‏(...,3) float ‏[0,1] ← (hue درجات 0..360, sat, light) كلٌّ (...)."""
    a = np.asarray(rgb, dtype=np.float64)
    mx, mn = a.max(axis=-1), a.min(axis=-1)
    chroma = mx - mn
    light = (mx + mn) / 2.0
    denom = 1.0 - np.abs(2.0 * light - 1.0)
    sat = np.where(denom > 1e-9, chroma / np.maximum(denom, 1e-9), 0.0)
    sat = np.clip(sat, 0.0, 1.0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hue = np.zeros_like(mx)
    nz = chroma > 1e-9
    safe = np.where(nz, chroma, 1.0)
    idx = nz & (mx == r)
    hue[idx] = (60.0 * ((g - b) / safe) % 360.0)[idx]
    idx = nz & (mx == g)
    hue[idx] = (60.0 * ((b - r) / safe) + 120.0)[idx]
    idx = nz & (mx == b)
    hue[idx] = (60.0 * ((r - g) / safe) + 240.0)[idx]
    return hue % 360.0, sat, light


def hsl_to_rgb(hue, sat, light):
    """(hue درجات, sat, light) ← RGB ‏(...,3) float ‏[0,1]."""
    h = (np.asarray(hue, dtype=np.float64) % 360.0) / 60.0
    s = np.clip(np.asarray(sat, dtype=np.float64), 0.0, 1.0)
    l = np.clip(np.asarray(light, dtype=np.float64), 0.0, 1.0)
    c = (1.0 - np.abs(2.0 * l - 1.0)) * s
    x = c * (1.0 - np.abs(h % 2.0 - 1.0))
    m = l - c / 2.0
    z = np.zeros_like(c)
    conds = [(h < 1), (h < 2), (h < 3), (h < 4), (h < 5), (h >= 5)]
    r = np.select(conds, [c, x, z, z, x, c]) + m
    g = np.select(conds, [x, c, c, x, z, z]) + m
    b = np.select(conds, [z, z, x, c, c, x]) + m
    return np.stack([r, g, b], axis=-1)


def _smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gate(v, lo, hi, soft):
    """بوابة ناعمة: 0 تحت lo-soft..، 1 بين lo..hi، 0 فوق hi+soft."""
    return (_smoothstep((v - (lo - soft)) / max(soft, 1e-9))
            * (1.0 - _smoothstep((v - hi) / max(soft, 1e-9))))


def hue_distance(hue, center_deg):
    """مسافة دائرية بالدرجات 0..180."""
    return np.abs((np.asarray(hue, dtype=np.float64) - center_deg + 180.0) % 360.0 - 180.0)


def hue_weight(hue, center_deg, width_deg, feather_deg):
    """وزن النطاق الناعم 0..1 (انظر دلالة النطاق في رأس الملف)."""
    d = hue_distance(hue, center_deg)
    half = width_deg / 2.0
    if feather_deg <= 0:
        return (d <= half).astype(np.float64)
    return 1.0 - _smoothstep((d - half) / feather_deg)


def skin_weight(rgb, hue=None, sat=None, light=None):
    """هيورستك جلد-شبيه 0..1 (حدوده في رأس الملف). rgb float [0,1]."""
    a = np.asarray(rgb, dtype=np.float64)
    if hue is None:
        hue, sat, light = rgb_to_hsl(a)
    w = _gate(hue, 12.0, 44.0, 8.0)
    w = w * _gate(sat, 0.16, 0.72, 0.10)
    w = w * _gate(light, 0.20, 0.85, 0.12)
    order = _smoothstep((a[..., 0] - a[..., 1]) / 0.08) \
        * _smoothstep((a[..., 1] - a[..., 2]) / 0.05)
    return np.clip(w * order, 0.0, 1.0)


_SKIN_V2 = None


def skin_weight_v2(rgb):
    """حماية جلد v2 من تمديد-وجلد.py (CbCr غاوسي مزدوج + HSV + نسب قنوات):
    F1 مرسوم 0.681←0.840. skin_weight القديمة باقية لقياس قبل/بعد."""
    global _SKIN_V2
    if _SKIN_V2 is None:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "تمديد-وجلد.py")
        spec = importlib.util.spec_from_file_location("extend_skin_v2", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _SKIN_V2 = mod.skin_weight_v2
    return _SKIN_V2(rgb)


def _validate_free(center_deg, width_deg, feather_deg, hue_shift,
                   saturation, lightness, skin_protect):
    warns = []
    checks = (("center_deg", center_deg, 0.0, 360.0),
              ("width_deg", width_deg, 0.0, 360.0),
              ("feather_deg", feather_deg, 0.0, 180.0),
              ("hue_shift", hue_shift, -180.0, 180.0),
              ("saturation", saturation, -1.0, 1.0),
              ("lightness", lightness, -1.0, 1.0),
              ("skin_protect", skin_protect, 0.0, 1.0))
    for name, v, lo, hi in checks:
        if not math.isfinite(float(v)) or not (lo <= float(v) <= hi):
            raise Reject(f"{name} خارج [{lo},{hi}]: {v}")
    if width_deg <= 0:
        raise Reject("width_deg يجب أن يكون > 0")
    if feather_deg == 0:
        warns.append("feather=0 — حافة صلبة، قفزة لونية عند الحد محتملة")
    if width_deg + 2 * feather_deg >= 360:
        warns.append("النطاق+feather يغطي عجلة اللون كلها — تعديل شامل لا ثانوي")
    if abs(hue_shift) > 60:
        warns.append(f"إزاحة hue كبيرة {hue_shift}° — ألوان غير طبيعية غالبًا")
    if saturation <= -0.99:
        warns.append("saturation=-1 داخل النطاق: إطفاء لون كلي (مقصود؟)")
    if abs(lightness) > 0.4:
        warns.append(f"lightness {lightness} قوية — خطر قصّ داخل النطاق")
    return warns


def free_hsl_weight(rgb, center_deg, width_deg=30.0, feather_deg=20.0,
                    skin_protect=0.0, sat_gate=0.06):
    """خريطة الوزن الفعلية 0..1 لمصفوفة RGB float [0,1] (للفحص/المعاينة):
    وزن hue الناعم × بوابة تشبّع × (1 - حماية جلد)."""
    hue, sat, light = rgb_to_hsl(rgb)
    w = hue_weight(hue, center_deg, width_deg, feather_deg)
    if sat_gate > 0:
        w = w * _smoothstep(sat / sat_gate)
    if skin_protect > 0:
        w = w * (1.0 - skin_protect * skin_weight_v2(rgb))
    return w


def apply_free_hsl_array(rgb_u8, center_deg, width_deg=30.0, feather_deg=20.0,
                         hue_shift=0.0, saturation=0.0, lightness=0.0,
                         skin_protect=0.0):
    """تطبيق HSL الحر على مصفوفة uint8 ‏(H,W,3) ← uint8. التعديلات دلتا
    مضروبة في الوزن الناعم لكل بكسل: hue+=shift×w، sat/light += delta×w."""
    _validate_free(center_deg, width_deg, feather_deg, hue_shift,
                   saturation, lightness, skin_protect)
    a = np.asarray(rgb_u8, dtype=np.float64) / 255.0
    hue, sat, light = rgb_to_hsl(a)
    w = free_hsl_weight(a, center_deg, width_deg, feather_deg, skin_protect)
    out = hsl_to_rgb(hue + hue_shift * w,
                     np.clip(sat + saturation * w, 0.0, 1.0),
                     np.clip(light + lightness * w, 0.0, 1.0))
    # بكسلات وزنها صفر تبقى بتًّا ببت (لا ذهاب/عودة HSL يغيّرها)
    out = np.where(w[..., None] > 0, out, a)
    return np.round(np.clip(out, 0.0, 1.0) * 255.0).astype(np.uint8)


def _probe(path):
    if not os.path.isfile(path):
        raise Reject(f"ملف إدخال غير موجود: {path}")
    p = _run([FFPROBE, "-v", "error", "-select_streams", "v:0",
              "-show_entries", "stream=width,height,avg_frame_rate,r_frame_rate,"
              "duration,nb_frames", "-show_entries", "format=duration",
              "-of", "json", path])
    d = json.loads(p.stdout.decode("utf-8", "replace"))
    if not d.get("streams"):
        raise Reject(f"لا مسار فيديو/صورة في: {path}")
    st = d["streams"][0]
    fps = 30.0
    for key in ("avg_frame_rate", "r_frame_rate"):
        v = st.get(key) or ""
        if "/" in v:
            num, den = v.split("/")
            if float(den) > 0 and float(num) > 0:
                fps = float(num) / float(den)
                break
    dur = float(st.get("duration") or d.get("format", {}).get("duration") or 0.0)
    pa = _run([FFPROBE, "-v", "error", "-select_streams", "a",
               "-show_entries", "stream=index", "-of", "csv=p=0", path])
    return {"width": int(st["width"]), "height": int(st["height"]),
            "fps": fps, "duration": dur, "has_audio": bool(pa.stdout.strip())}


def apply_free_hsl(src, dst, center_deg, width_deg=30.0, feather_deg=20.0,
                   hue_shift=0.0, saturation=0.0, lightness=0.0,
                   skin_protect=0.0, crf=16, preset="medium"):
    """HSL حر على صورة (PIL) أو فيديو (ffmpeg rawvideo pipe + صوت منسوخ).
    يرجع dict فيه التحذيرات ومتوسط الوزن على أول فريم/الصورة."""
    warns = _validate_free(center_deg, width_deg, feather_deg, hue_shift,
                           saturation, lightness, skin_protect)
    if not os.path.isfile(src):
        raise Reject(f"ملف إدخال غير موجود: {src}")
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    kw = dict(width_deg=width_deg, feather_deg=feather_deg,
              hue_shift=hue_shift, saturation=saturation,
              lightness=lightness, skin_protect=skin_protect)
    if os.path.splitext(src)[1].lower() in IMAGE_EXTS:
        img = Image.open(src).convert("RGB")
        arr = np.asarray(img)
        w = free_hsl_weight(arr / 255.0, center_deg, width_deg,
                            feather_deg, skin_protect)
        Image.fromarray(apply_free_hsl_array(arr, center_deg, **kw)).save(dst)
        return {"output": dst, "warnings": warns, "kind": "image",
                "mean_weight": round(float(w.mean()), 4),
                "affected_pct": round(100.0 * float((w > 0.01).mean()), 2)}
    info = _probe(src)
    w_px, h_px, fps = info["width"], info["height"], info["fps"]
    frame_bytes = w_px * h_px * 3
    dec = subprocess.Popen([FFMPEG, "-v", "error", "-i", src, "-map", "0:v:0",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc_cmd = [FFMPEG, "-y", "-v", "error",
               "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{w_px}x{h_px}", "-r", f"{fps:.6f}", "-i", "-",
               "-i", src, "-map", "0:v:0"]
    if info["has_audio"]:
        enc_cmd += ["-map", "1:a:0?", "-c:a", "copy", "-shortest"]
    enc_cmd += ["-c:v", "libx264", "-crf", str(crf), "-preset", preset,
                "-pix_fmt", "yuv420p", dst]
    enc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE,
                           stderr=subprocess.PIPE)
    frames, mean_w = 0, None
    try:
        while True:
            raw = dec.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            arr = np.frombuffer(raw, dtype=np.uint8).reshape(h_px, w_px, 3)
            if frames == 0:
                wm = free_hsl_weight(arr / 255.0, center_deg, width_deg,
                                     feather_deg, skin_protect)
                mean_w = round(float(wm.mean()), 4)
            enc.stdin.write(apply_free_hsl_array(arr, center_deg, **kw).tobytes())
            frames += 1
    finally:
        dec.stdout.close()
        dec.wait()
        try:
            enc.stdin.close()
        except BrokenPipeError:
            pass
        err = enc.stderr.read().decode("utf-8", "replace")
        enc.wait()
    if enc.returncode != 0 or frames == 0:
        raise RuntimeError(f"رندر HSL الحر فشل ({enc.returncode}, "
                           f"{frames} فريم): {err[-1000:]}")
    return {"output": dst, "warnings": warns, "kind": "video",
            "frames": frames, "fps": round(fps, 3),
            "audio_copied": info["has_audio"], "mean_weight_first_frame": mean_w}


# ============================================================ scopes متعددة
def _decode_at(src, at, max_w):
    """فريم واحد عند زمن at مصغّرًا إلى max_w عرضًا ← مصفوفة uint8."""
    vf = f"scale='min({max_w},iw)':-2" if max_w else None
    cmd = [FFMPEG, "-v", "error"]
    if at:
        cmd += ["-ss", f"{at:.3f}"]
    cmd += ["-i", src, "-frames:v", "1"]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = _run(cmd).stdout
    # المقاس الفعلي بعد التصغير: من أول فريم نستنتجه بمحاولة القسمة
    info = _probe(src)
    w, h = info["width"], info["height"]
    if max_w and w > max_w:
        h = max(2, round(h * max_w / w / 2) * 2)
        w = max_w
    if len(raw) < w * h * 3:
        # قد يختلف التقريب الزوجي — جرّب h±1
        for hh in (h - 1, h + 1, h - 2, h + 2):
            if hh > 0 and len(raw) == w * hh * 3:
                h = hh
                break
        else:
            raise RuntimeError(f"فك فريم ناقص عند {at}ث: {len(raw)} بايت لـ{w}x{h}")
    return np.frombuffer(raw[:w * h * 3], dtype=np.uint8).reshape(h, w, 3)


def sample_frames(src, max_frames=12, max_w=320):
    """عيّنة فريمات موزعة بالتساوي عبر المدة. يرجع (قائمة مصفوفات, أزمنة).
    صورة ← فريم واحد. max_frames 1..120."""
    if not (1 <= int(max_frames) <= 120):
        raise Reject(f"max_frames خارج 1..120: {max_frames}")
    if os.path.splitext(src)[1].lower() in IMAGE_EXTS:
        if not os.path.isfile(src):
            raise Reject(f"ملف غير موجود: {src}")
        img = Image.open(src).convert("RGB")
        if max_w and img.width > max_w:
            img = img.resize((max_w, max(2, round(img.height * max_w / img.width))))
        return [np.asarray(img)], [0.0]
    info = _probe(src)
    dur = info["duration"]
    if dur <= 0:
        return [_decode_at(src, 0.0, max_w)], [0.0]
    n = int(max_frames)
    # مراكز خانات متساوية: نتجنب أول/آخر لحظة (سواد انتقال غالبًا)
    times = [round(dur * (i + 0.5) / n, 3) for i in range(n)]
    return [_decode_at(src, t, max_w) for t in times], times


def _frame_metrics(arr, columns=64):
    """قياسات فريم واحد: histogram/waveform/vectorscope/قصّ/تشبّع/hue."""
    a = arr.astype(np.float64)
    h_px, w_px = arr.shape[:2]
    n = h_px * w_px
    luma = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    hue, sat, light = rgb_to_hsl(a / 255.0)
    hist = {}
    for i, name in enumerate(("r", "g", "b")):
        bins = np.bincount((arr[..., i] >> 4).ravel(), minlength=16)[:16]
        hist[name] = (100.0 * bins / n).tolist()
    bounds = np.linspace(0, w_px, columns + 1).astype(int)
    wave_mean, wave_min, wave_max = [], [], []
    for c in range(columns):
        col = luma[:, bounds[c]:max(bounds[c] + 1, bounds[c + 1])]
        wave_mean.append(float(col.mean()))
        wave_min.append(float(col.min()))
        wave_max.append(float(col.max()))
    # vectorscope: 36 خانة hue × (نسبة بكسلات ملوّنة، متوسط/ذروة تشبّع)
    colored = (sat > 0.15) & (light > 0.05) & (light < 0.95)
    hue_bins = np.zeros(36)
    sat_mean_bin = np.zeros(36)
    sat_peak_bin = np.zeros(36)
    if colored.any():
        idx = (hue[colored] // 10).astype(int) % 36
        counts = np.bincount(idx, minlength=36).astype(np.float64)
        hue_bins = 100.0 * counts / max(counts.sum(), 1)
        sums = np.bincount(idx, weights=sat[colored], minlength=36)
        sat_mean_bin = np.where(counts > 0, sums / np.maximum(counts, 1), 0.0)
        for b in range(36):
            if counts[b]:
                sat_peak_bin[b] = float(sat[colored][idx == b].max())
    # مركز كروما (انحراف لوني عام): u=B-luma، v=R-luma معياريًا
    u = float(((a[..., 2] - luma) / 255.0).mean())
    v = float(((a[..., 0] - luma) / 255.0).mean())
    return {
        "luma_mean": float(luma.mean()),
        "luma_p5": float(np.percentile(luma, 5)),
        "luma_p95": float(np.percentile(luma, 95)),
        "clip_black_pct": 100.0 * float((luma <= 2).mean()),
        "clip_white_pct": 100.0 * float((luma >= 253).mean()),
        "channel_clip_pct": {
            name: {"black": 100.0 * float((arr[..., i] <= 2).mean()),
                   "white": 100.0 * float((arr[..., i] >= 253).mean())}
            for i, name in enumerate(("r", "g", "b"))},
        "sat_mean": float(sat.mean()),
        "sat_p95": float(np.percentile(sat, 95)),
        "sat_high_pct": 100.0 * float((sat > 0.9).mean()),
        "colored_pct": 100.0 * float(colored.mean()),
        "hist_bins16_pct": hist,
        "wave_mean": wave_mean, "wave_min": wave_min, "wave_max": wave_max,
        "hue_bins36_pct": hue_bins.tolist(),
        "vector_sat_mean36": sat_mean_bin.tolist(),
        "vector_sat_peak36": sat_peak_bin.tolist(),
        "chroma_center": [u, v],
    }


def scopes_multi(src, max_frames=12, max_w=320, columns=64, png_path=None,
                 clip_white_mean_alert=2.0, clip_white_peak_alert=5.0,
                 clip_black_mean_alert=25.0, clip_black_peak_alert=40.0,
                 sat_high_alert=15.0):
    """Scopes مجمعة عبر عيّنة فريمات: متوسط وذروة لكل قياس + إنذارات.
    الإنذار قياس بعتبة معلنة لا حكم نشر (رعب داكن قد يقصّ أسود مقصودًا —
    ارفع العتبة عندها). png_path يكتب صورة مركّبة."""
    frames, times = sample_frames(src, max_frames=max_frames, max_w=max_w)
    per = [_frame_metrics(f, columns=columns) for f in frames]

    def agg(key):
        vals = [p[key] for p in per]
        return {"mean": round(float(np.mean(vals)), 3),
                "peak": round(float(np.max(vals)), 3),
                "min": round(float(np.min(vals)), 3)}

    def worst(key):
        i = int(np.argmax([p[key] for p in per]))
        return {"frame": i, "at_sec": times[i],
                "value": round(per[i][key], 3)}

    hist = {}
    for name in ("r", "g", "b"):
        bins = np.array([p["hist_bins16_pct"][name] for p in per])
        hist[name] = {"bins16_mean_pct": [round(float(x), 3) for x in bins.mean(0)],
                      "bins16_peak_pct": [round(float(x), 3) for x in bins.max(0)]}
    hue_bins = np.array([p["hue_bins36_pct"] for p in per])
    hue_mean = hue_bins.mean(0)
    dom = int(np.argmax(hue_mean))
    wave_mean = np.array([p["wave_mean"] for p in per])
    wave_min = np.array([p["wave_min"] for p in per])
    wave_max = np.array([p["wave_max"] for p in per])
    vec_mean = np.array([p["vector_sat_mean36"] for p in per])
    vec_peak = np.array([p["vector_sat_peak36"] for p in per])
    chroma = np.array([p["chroma_center"] for p in per])
    data = {
        "source": src, "frames_sampled": len(frames), "times_sec": times,
        "sample_size": [int(frames[0].shape[1]), int(frames[0].shape[0])],
        "histogram": hist,
        "luma": {"mean": agg("luma_mean"), "p5_mean": round(
                     float(np.mean([p["luma_p5"] for p in per])), 2),
                 "p95_mean": round(float(np.mean([p["luma_p95"] for p in per])), 2)},
        "clip_black_pct": {**agg("clip_black_pct"), "worst": worst("clip_black_pct")},
        "clip_white_pct": {**agg("clip_white_pct"), "worst": worst("clip_white_pct")},
        "channel_clip_white_peak_pct": {
            name: round(max(p["channel_clip_pct"][name]["white"] for p in per), 3)
            for name in ("r", "g", "b")},
        "saturation": {"mean": agg("sat_mean"), "p95_mean": round(
                           float(np.mean([p["sat_p95"] for p in per])), 4),
                       "high_pct_gt_0.9": agg("sat_high_pct")},
        "colored_pct": agg("colored_pct"),
        "hue_distribution36": {
            "bins_mean_pct": [round(float(x), 3) for x in hue_mean],
            "bins_peak_pct": [round(float(x), 3) for x in hue_bins.max(0)],
            "dominant_hue_deg": dom * 10 + 5,
            "dominant_pct": round(float(hue_mean[dom]), 3),
            "note": "من البكسلات الملوّنة فقط (s>0.15 و0.05<l<0.95)"},
        "waveform": {"columns": columns,
                     "mean_profile": [round(float(x), 2) for x in wave_mean.mean(0)],
                     "peak_envelope_max": [round(float(x), 2) for x in wave_max.max(0)],
                     "peak_envelope_min": [round(float(x), 2) for x in wave_min.min(0)]},
        "vectorscope": {
            "hue_bins_deg": [b * 10 + 5 for b in range(36)],
            "sat_mean_by_hue": [round(float(x), 4) for x in vec_mean.mean(0)],
            "sat_peak_by_hue": [round(float(x), 4) for x in vec_peak.max(0)],
            "chroma_center_mean": [round(float(x), 4) for x in chroma.mean(0)],
            "chroma_offset": round(float(np.hypot(*chroma.mean(0))), 4)},
        "per_frame": [{"at_sec": times[i],
                       "luma_mean": round(p["luma_mean"], 2),
                       "clip_black_pct": round(p["clip_black_pct"], 3),
                       "clip_white_pct": round(p["clip_white_pct"], 3),
                       "sat_mean": round(p["sat_mean"], 4)}
                      for i, p in enumerate(per)],
    }
    alerts = []
    cw, cb = data["clip_white_pct"], data["clip_black_pct"]
    if cw["mean"] > clip_white_mean_alert or cw["peak"] > clip_white_peak_alert:
        alerts.append(f"قصّ أبيض: متوسط {cw['mean']}% ذروة {cw['peak']}% "
                      f"(أسوأ فريم {cw['worst']['frame']} عند {cw['worst']['at_sec']}ث) "
                      f"— فوق عتبة {clip_white_mean_alert}/{clip_white_peak_alert}%")
    if cb["mean"] > clip_black_mean_alert or cb["peak"] > clip_black_peak_alert:
        alerts.append(f"قصّ أسود: متوسط {cb['mean']}% ذروة {cb['peak']}% "
                      f"(أسوأ فريم {cb['worst']['frame']} عند {cb['worst']['at_sec']}ث) "
                      f"— فوق عتبة {clip_black_mean_alert}/{clip_black_peak_alert}% "
                      "(رعب داكن مقصود؟ ارفع العتبة)")
    if data["saturation"]["high_pct_gt_0.9"]["mean"] > sat_high_alert:
        alerts.append(f"تشبّع متطرف s>0.9 في "
                      f"{data['saturation']['high_pct_gt_0.9']['mean']}% متوسطًا "
                      f"— فوق عتبة {sat_high_alert}%")
    data["alerts"] = alerts
    data["ok"] = not alerts
    if png_path:
        data["png"] = render_scopes_png(data, png_path)
    return data


def render_scopes_png(data, path, size=(960, 640), tokens=None):
    _sc = {k: tuple(v) for k, v in
           (tokens or TOKENS)["scope"].items()}  # Q2: ألوان السكوب
    """صورة scope مركّبة: histogram | waveform / vectorscope | hue + أرقام.
    تسميات ASCII (خط PIL الافتراضي) — الأرقام الكاملة في dict/JSON."""
    W, H = size
    img = Image.new("RGB", (W, H), _sc["bg_rgb"])
    d = ImageDraw.Draw(img)
    pw, ph = W // 2 - 16, H // 2 - 40

    def panel(x, y, title):
        d.rectangle([x, y, x + pw, y + ph], outline=_sc["panel_outline_rgb"])
        d.text((x + 6, y + 4), title, fill=_sc["title_rgb"])
        return x + 8, y + 22, pw - 16, ph - 30

    # histogram (متوسط ممتلئ + ذروة خط)
    x, y, w, h = panel(8, 8, "HISTOGRAM mean/peak (16 bins)")
    peak = max(max(data["histogram"][c]["bins16_peak_pct"]) for c in "rgb") or 1
    for c, col in (("r", _sc["channel_r_rgb"]), ("g", _sc["channel_g_rgb"]), ("b", _sc["channel_b_rgb"])):
        mean_b = data["histogram"][c]["bins16_mean_pct"]
        peak_b = data["histogram"][c]["bins16_peak_pct"]
        for i in range(16):
            bx = x + i * w / 16
            d.rectangle([bx, y + h - h * mean_b[i] / peak, bx + w / 16 - 2, y + h],
                        fill=col)
            py = y + h - h * peak_b[i] / peak
            d.line([bx, py, bx + w / 16 - 2, py], fill=_sc["peak_rgb"])
    # waveform (مغلّف ذروة + متوسط)
    x, y, w, h = panel(W // 2 + 8, 8, "WAVEFORM luma envelope/mean")
    for lvl in (0, 64, 128, 192, 255):
        gy = y + h - h * lvl / 255
        d.line([x, gy, x + w, gy], fill=_sc["grid_rgb"])
        d.text((x + 2, gy - 6), str(lvl), fill=_sc["axis_label_rgb"])
    cols = data["waveform"]["columns"]
    for i in range(cols):
        bx = x + i * w / cols
        top = y + h - h * data["waveform"]["peak_envelope_max"][i] / 255
        bot = y + h - h * data["waveform"]["peak_envelope_min"][i] / 255
        d.line([bx, top, bx, bot], fill=_sc["wave_rgb"])
        my = y + h - h * data["waveform"]["mean_profile"][i] / 255
        d.point((bx, my), fill=_sc["wave_mean_rgb"])
        d.rectangle([bx, my - 1, bx + max(1, w / cols - 1), my + 1],
                    fill=_sc["wave_mean_rgb"])
    # vectorscope
    x, y, w, h = panel(8, H // 2 + 8, "VECTORSCOPE hue x saturation")
    cx, cy, rad = x + w / 2, y + h / 2, min(w, h) / 2 - 6
    for frac in (0.25, 0.5, 0.75, 1.0):
        r = rad * frac
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=_sc["grid_rgb"])
    for name, deg in (("R", 0), ("Y", 60), ("G", 120), ("C", 180),
                      ("B", 240), ("M", 300)):
        a = math.radians(deg)
        d.text((cx + (rad + 2) * math.cos(a) - 3, cy - (rad + 2) * math.sin(a) - 5),
               name, fill=_sc["vector_label_rgb"])
    bins = data["hue_distribution36"]["bins_mean_pct"]
    for b in range(36):
        if bins[b] <= 0:
            continue
        a = math.radians(b * 10 + 5)
        s_mean = data["vectorscope"]["sat_mean_by_hue"][b]
        s_peak = data["vectorscope"]["sat_peak_by_hue"][b]
        rgb = tuple(int(255 * v) for v in hsl_to_rgb(b * 10 + 5, 0.9, 0.6))
        px, py = cx + rad * s_peak * math.cos(a), cy - rad * s_peak * math.sin(a)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], outline=rgb)
        px, py = cx + rad * s_mean * math.cos(a), cy - rad * s_mean * math.sin(a)
        rr = 2 + min(7, bins[b] / 4)
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=rgb)
    # hue distribution + أرقام
    x, y, w, h = panel(W // 2 + 8, H // 2 + 8, "HUE DIST + METRICS")
    bh = h * 0.55
    peak = max(bins) or 1
    for b in range(36):
        bx = x + b * w / 36
        rgb = tuple(int(255 * v) for v in hsl_to_rgb(b * 10 + 5, 0.9, 0.55))
        d.rectangle([bx, y + bh - bh * bins[b] / peak, bx + w / 36 - 1, y + bh],
                    fill=rgb)
    lines = [
        f"frames={data['frames_sampled']} size={data['sample_size']}",
        f"clipW mean/peak {data['clip_white_pct']['mean']}%/"
        f"{data['clip_white_pct']['peak']}%",
        f"clipB mean/peak {data['clip_black_pct']['mean']}%/"
        f"{data['clip_black_pct']['peak']}%",
        f"sat mean {data['saturation']['mean']['mean']} "
        f"high {data['saturation']['high_pct_gt_0.9']['mean']}%",
        f"dominant hue {data['hue_distribution36']['dominant_hue_deg']}deg "
        f"{data['hue_distribution36']['dominant_pct']}%",
        f"chroma offset {data['vectorscope']['chroma_offset']}",
        f"alerts={len(data['alerts'])}",
    ]
    for i, ln in enumerate(lines):
        d.text((x + 4, y + bh + 8 + i * 14), ln,
               fill=_sc["alert_rgb"] if ln.startswith("alerts=") and data["alerts"]
               else _sc["metric_rgb"])
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    img.save(path)
    return path


# ============================================================ اختبار ذاتي
def _patch(hue, sat=0.85, light=0.5, size=24):
    rgb = hsl_to_rgb(np.array(float(hue)), np.array(float(sat)),
                     np.array(float(light)))
    px = np.round(rgb * 255).astype(np.uint8)
    return np.tile(px, (size, size, 1))


def _sat_of(arr):
    return float(rgb_to_hsl(arr.astype(np.float64) / 255.0)[1].mean())


def _hue_of(arr):
    return float(rgb_to_hsl(arr.astype(np.float64) / 255.0)[0].mean())


def _write_video(path, frames, fps=10, audio=False):
    h, w = frames[0].shape[:2]
    cmd = [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"]
    if audio:
        dur = len(frames) / fps
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={dur:.2f}",
                "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for f in frames:
        p.stdin.write(np.asarray(f, dtype=np.uint8).tobytes())
    p.stdin.close()
    err = p.stderr.read().decode("utf-8", "replace")
    p.wait()
    if p.returncode != 0:
        raise RuntimeError(f"كتابة فيديو اختبار فشلت: {err[-800:]}")


def self_test(verbose=True):
    """عينات مركّبة: دقة hue حر مقابل قطاع، نعومة حدود، حماية جلد،
    scopes تكشف قصًّا مزروعًا ولا تنذر على سليم، أرقام قبل/بعد."""
    results = []

    def check(name, ok, detail):
        results.append({"test": name, "ok": bool(ok), "detail": detail})
        if verbose:
            print(f"{'✓' if ok else '✗'} {name}: {detail}")

    def rejects(name, fn):
        try:
            fn()
            check(name, False, "لم يُرفض!")
        except Reject as e:
            check(name, True, f"رُفض: {e}")

    # --- 1) دقة hue حر: مركز 17° (ليس مركز قطاع) width20 feather10
    kw = dict(center_deg=17, width_deg=20, feather_deg=10, saturation=-1.0)
    p17, p32, p47, p120 = _patch(17), _patch(32), _patch(47), _patch(120)
    s = {h: (_sat_of(p), _sat_of(apply_free_hsl_array(p, **kw)))
         for h, p in ((17, p17), (32, p32), (47, p47), (120, p120))}
    check("hue حر: المركز 17° كامل الأثر", s[17][1] < 0.05,
          f"sat عند 17°: {s[17][0]:.3f} ← {s[17][1]:.3f}")
    check("hue حر: منتصف feather ‏32° نصف الأثر تقريبًا",
          0.35 < s[32][1] / s[32][0] < 0.65,
          f"sat عند 32°: {s[32][0]:.3f} ← {s[32][1]:.3f} "
          f"(نسبة باقية {s[32][1]/s[32][0]:.2f})")
    check("hue حر: 47° خارج النطاق صفر أثر", abs(s[47][1] - s[47][0]) < 0.01
          and abs(s[120][1] - s[120][0]) < 0.01,
          f"sat عند 47°: {s[47][0]:.3f} ← {s[47][1]:.3f}؛ 120° ثابت")
    # مقارنة قطاع 60°: huesaturation بأعلام ry (أحمر+أصفر لالتقاط 17°)
    # يعطي 47° وزنًا كاملًا لأنه داخل قطاع الأصفر [30,90]
    sector_w47 = 1.0 if 30 <= 47 <= 90 else 0.0
    free_w47 = float(hue_weight(np.array(47.0), 17, 20, 10))
    free_w17 = float(hue_weight(np.array(17.0), 17, 20, 10))
    check("مقابل قطاع 60°: الحر يستثني 47° والقطاع يصيبه كاملًا",
          free_w47 == 0.0 and sector_w47 == 1.0 and free_w17 == 1.0,
          f"وزن عند 47°: حر={free_w47:.2f} قطاع(ry)={sector_w47:.2f}؛ "
          f"عند 17° حر={free_w17:.2f}")
    # التفاف دائري حول 0/360
    w_wrap = float(hue_weight(np.array(355.0), 5, 20, 10))
    check("التفاف 0/360", w_wrap == 1.0, f"وزن 355° لمركز 5° = {w_wrap:.2f}")
    # رمادي لا ينجرف
    gray = np.tile(np.array([128, 128, 128], dtype=np.uint8), (16, 16, 1))
    out_gray = apply_free_hsl_array(gray, 0, 60, 30, hue_shift=90,
                                    saturation=0.8, lightness=0.2)
    check("رمادي محمي ببوابة التشبّع", bool((out_gray == gray).all()),
          f"128 ← {out_gray[0,0].tolist()}")
    # إزاحة hue + lightness داخل النطاق فقط
    shifted = apply_free_hsl_array(_patch(200), 200, 30, 15,
                                   hue_shift=40, lightness=0.15)
    check("hue/light داخل النطاق",
          abs(_hue_of(shifted) - 240) < 3,
          f"hue ‏200° ← {_hue_of(shifted):.1f}°")

    # --- 2) نعومة الحدود: منحدر hue متصل، قفزة قصوى بين جارين
    ramp_h = np.linspace(0, 180, 721)
    ramp = np.round(hsl_to_rgb(ramp_h, np.full_like(ramp_h, 0.85),
                               np.full_like(ramp_h, 0.5)) * 255).astype(np.uint8)
    ramp = np.tile(ramp[None, :, :], (8, 1, 1))
    def max_jump(arr):
        hh = rgb_to_hsl(arr[0].astype(np.float64) / 255.0)[0]
        d = np.abs((np.diff(hh) + 180) % 360 - 180)
        return float(d.max())
    soft = apply_free_hsl_array(ramp, 60, 30, 30, hue_shift=30, saturation=-0.5)
    hard = apply_free_hsl_array(ramp, 60, 30, 0, hue_shift=30, saturation=-0.5)
    check("نعومة حدود feather مقابل حافة صلبة",
          max_jump(soft) < 2.0 and max_jump(hard) > 20.0,
          f"أقصى قفزة hue بين جارين: feather30={max_jump(soft):.2f}° "
          f"حافة صلبة={max_jump(hard):.1f}° (خطوة المنحدر 0.25°)")

    # --- 3) حماية الجلد
    skin = np.tile(np.array([198, 134, 102], dtype=np.uint8), (24, 24, 1))
    orange = _patch(30, sat=1.0, light=0.5)
    skw = dict(center_deg=25, width_deg=40, feather_deg=10, saturation=-1.0)
    skin_un = _sat_of(apply_free_hsl_array(skin, skin_protect=0.0, **skw))
    skin_pr = _sat_of(apply_free_hsl_array(skin, skin_protect=1.0, **skw))
    org_pr = _sat_of(apply_free_hsl_array(orange, skin_protect=1.0, **skw))
    check("حماية جلد: جلد-شبيه يبقى، برتقالي مشبّع يُعدَّل",
          skin_pr > 0.6 * _sat_of(skin) and skin_un < 0.05 and org_pr < 0.1,
          f"sat جلد {_sat_of(skin):.3f} ← بلا حماية {skin_un:.3f} "
          f"بحماية {skin_pr:.3f}؛ برتقالي بحماية ← {org_pr:.3f}")
    rejects("center خارج يُرفض", lambda: apply_free_hsl_array(p17, 400))
    rejects("saturation خارج يُرفض",
            lambda: apply_free_hsl_array(p17, 17, saturation=-2))
    rejects("width صفر يُرفض", lambda: apply_free_hsl_array(p17, 17, width_deg=0))

    with tempfile.TemporaryDirectory(prefix="free-color-test-") as td:
        J = lambda n: os.path.join(td, n)
        # --- 4) scopes: سليم لا ينذر، قصّ مزروع يُكشف (متوسط وذروة)
        def clean_frame(t):
            yy, xx = np.mgrid[0:90, 0:160]
            hue = (xx / 160 * 360 + t * 30) % 360
            light = 0.25 + 0.45 * (yy / 90)
            sat = np.full_like(hue, 0.45)
            return np.round(hsl_to_rgb(hue, sat, light) * 255).astype(np.uint8)
        clean = [clean_frame(i / 10) for i in range(30)]
        _write_video(J("clean.mp4"), clean, fps=10)
        sc_clean = scopes_multi(J("clean.mp4"), max_frames=10)
        check("scopes سليم: لا إنذار",
              sc_clean["ok"] and sc_clean["clip_white_pct"]["peak"] < 0.5
              and sc_clean["frames_sampled"] == 10,
              f"قصّ أبيض متوسط/ذروة {sc_clean['clip_white_pct']['mean']}%/"
              f"{sc_clean['clip_white_pct']['peak']}%، أسود "
              f"{sc_clean['clip_black_pct']['mean']}%، إنذارات={sc_clean['alerts']}")
        clipped = []
        for i, f in enumerate(clean):
            g = f.copy()
            if i >= 15:      # نصف الفريمات: 50% أبيض محروق + 25% أسود
                g[:, :80] = 255
                g[:, 80:120] = 0
            clipped.append(g)
        _write_video(J("clipped.mp4"), clipped, fps=10)
        sc_clip = scopes_multi(J("clipped.mp4"), max_frames=10,
                               png_path=J("scopes.png"))
        check("scopes يكشف قصًّا مزروعًا بمتوسط وذروة",
              not sc_clip["ok"]
              and sc_clip["clip_white_pct"]["peak"] > 40
              and 15 < sc_clip["clip_white_pct"]["mean"] < 35
              and any("قصّ أبيض" in a for a in sc_clip["alerts"]),
              f"قصّ أبيض متوسط/ذروة {sc_clip['clip_white_pct']['mean']}%/"
              f"{sc_clip['clip_white_pct']['peak']}% أسوأ فريم "
              f"{sc_clip['clip_white_pct']['worst']}؛ أسود ذروة "
              f"{sc_clip['clip_black_pct']['peak']}%")
        check("scopes: waveform/histogram/vectorscope مكتملة",
              len(sc_clip["waveform"]["mean_profile"]) == 64
              and max(sc_clip["waveform"]["peak_envelope_max"]) > 250
              and len(sc_clip["histogram"]["r"]["bins16_mean_pct"]) == 16
              and len(sc_clip["vectorscope"]["sat_mean_by_hue"]) == 36
              and abs(sum(sc_clean["hue_distribution36"]["bins_mean_pct"]) - 100) < 2,
              f"wave ذروة قصوى {max(sc_clip['waveform']['peak_envelope_max'])}، "
              f"hue غالب سليم {sc_clean['hue_distribution36']['dominant_hue_deg']}° "
              f"({sc_clean['hue_distribution36']['dominant_pct']}%)، "
              f"chroma offset {sc_clean['vectorscope']['chroma_offset']}")
        png = Image.open(J("scopes.png"))
        colors = len({tuple(px) for px in
                      np.asarray(png).reshape(-1, 3)[::37].tolist()})
        check("صورة scope مركّبة PNG", png.size == (960, 640) and colors > 30,
              f"{png.size}، ألوان مميزة بالعيّنة {colors}")
        # --- 5) قبل/بعد رقميًا: إطفاء أحمر مشبّع ثم scopes
        red = [np.tile(np.array([230, 25, 25], dtype=np.uint8), (90, 160, 1))
               for _ in range(20)]
        _write_video(J("red.mp4"), red, fps=10, audio=True)
        before = scopes_multi(J("red.mp4"), max_frames=6)
        res = apply_free_hsl(J("red.mp4"), J("red_out.mp4"), center_deg=0,
                             width_deg=30, feather_deg=20, saturation=-0.85)
        after = scopes_multi(J("red_out.mp4"), max_frames=6)
        info = _probe(J("red_out.mp4"))
        check("قبل/بعد: تشبّع ينخفض والفيديو/الصوت سليمان",
              before["saturation"]["mean"]["mean"] > 0.8
              and after["saturation"]["mean"]["mean"] < 0.25
              and res["frames"] == 20 and info["has_audio"]
              and abs(info["duration"] - 2.0) < 0.35,
              f"sat متوسط {before['saturation']['mean']['mean']} ← "
              f"{after['saturation']['mean']['mean']}، hue غالب "
              f"{before['hue_distribution36']['dominant_hue_deg']}°، "
              f"فريمات {res['frames']} مدة {info['duration']:.2f}ث "
              f"صوت={info['has_audio']}")
        # صورة مفردة عبر API الملفات
        Image.fromarray(_patch(17, size=64)).save(J("p.png"))
        r_img = apply_free_hsl(J("p.png"), J("p_out.png"), 17, 20, 10,
                               saturation=-1.0)
        check("تطبيق على صورة", r_img["affected_pct"] > 99,
              f"متأثر {r_img['affected_pct']}% متوسط وزن {r_img['mean_weight']}")
    passed = sum(1 for r in results if r["ok"])
    if verbose:
        print(f"\n{passed}/{len(results)} اختبارًا ناجحًا")
    return {"passed": passed, "total": len(results), "results": results}


# ============================================================ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="تلوين حر وسكوب Story Nox")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("hsl-حر", aliases=["free-hsl"])
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--center", type=float, required=True, help="hue مركزي 0..360")
    p.add_argument("--width", type=float, default=30.0, help="عرض plateau")
    p.add_argument("--feather", type=float, default=20.0, help="انتقال ناعم/جانب")
    p.add_argument("--hue", type=float, default=0.0)
    p.add_argument("--saturation", type=float, default=0.0)
    p.add_argument("--light", type=float, default=0.0)
    p.add_argument("--skin-protect", type=float, default=0.0)
    p = sub.add_parser("سكوبس", aliases=["scopes"])
    p.add_argument("src")
    p.add_argument("--frames", type=int, default=12)
    p.add_argument("--png", default=None)
    args = ap.parse_args(argv)
    try:
        if args.self_test:
            r = self_test()
            return 0 if r["passed"] == r["total"] else 1
        if args.cmd in ("hsl-حر", "free-hsl"):
            out = apply_free_hsl(args.src, args.dst, args.center,
                                 width_deg=args.width, feather_deg=args.feather,
                                 hue_shift=args.hue, saturation=args.saturation,
                                 lightness=args.light,
                                 skin_protect=args.skin_protect)
        elif args.cmd in ("سكوبس", "scopes"):
            out = scopes_multi(args.src, max_frames=args.frames, png_path=args.png)
        else:
            ap.print_help()
            return 2
    except Reject as e:
        print(f"مرفوض: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        r = self_test()
        sys.exit(0 if r["passed"] == r["total"] else 1)
    sys.exit(main())
