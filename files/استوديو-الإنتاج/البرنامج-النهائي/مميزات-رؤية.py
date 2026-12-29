# -*- coding: utf-8 -*-
"""
مميزات-رؤية.py — كشف وجه/موضوع محلي بلا تنزيل وبلا مدفوع.

البيئة المفحوصة (19 ديسمبر 2026): لا OpenCV ولا mediapipe مثبتان،
المتاح numpy + PIL + ffmpeg فقط. لذلك الكاشف هنا خفيف وصادق الحدود:

  وجه-شبيه (face_like): مكوّن لون بشرة (YCbCr) متماسك + نسبة أبعاد
    وجه + تناظر مرآتي + شريط عينين داكن في النصف العلوي. كتلة بشرة
    بلا بنية عينين تُرفض (سقف ثقة) — خشب/قماش بلون بشرة ليس وجهًا.
  موضوع (subject): أكبر مكوّن حركة بين إطارين متتاليين، بثقة مسقوفة.
    حركة كاميرا شاملة (>55% من الإطار) تُرفض ولا تُسمّى موضوعًا.
  رفض صريح: كل كشف له conf وaccepted؛ دون العتبة لا يُخترع صندوق.

لا كشف هوية ولا تعرّف على أشخاص — صناديق موضع فقط.
الاستخدامان: (1) عوائق كابشن تلقائية بصيغة إصلاح-صوت-وكابشن.py
{name,start,end,box:[x,y,w,h]} بكسل؛ (2) Auto Frame يتبع الموضوع
بصيغة بصري.plan_autoframe_path {box:(x0,y0,x1,y1) نسبي,cx,cy,conf}.

حدود صريحة: وجه ملثم/جانبي/بنظارة شمسية/إضاءة قاسية قد يُرفض كوجه
(ويبقى موضوع حركة إن تحرك). موضوع ساكن بلا بشرة ظاهرة لا يُكشف.
هذا بديل محلي مجاني، ليس بديلًا مكافئًا لنموذج كشف وجوه حقيقي.
"""
import json
import os
import subprocess
import sys

import numpy as np

MIN_CONF = 0.45          # عتبة قبول افتراضية — دونها رفض لا تخمين
ANALYSIS_WIDTH = 192     # عرض التحليل: سرعة CPU وذاكرة محدودة


# ------------------------------------------------------------------ حالة
def detector_status() -> dict:
    """ما هو مثبت فعلًا، وما البديل المستخدم."""
    st = {"opencv": False, "mediapipe": False}
    for name, key in (("cv2", "opencv"), ("mediapipe", "mediapipe")):
        try:
            __import__(name)
            st[key] = True
        except Exception:
            pass
    st["backend"] = ("opencv-haar-available" if st["opencv"]
                     else "skin+symmetry+eye-band+motion (numpy/PIL)")
    st["paid_or_download"] = False
    st["identity_recognition"] = False
    return st


# ------------------------------------------------------------- أدوات صورة
def _downscale(rgb: np.ndarray, width=ANALYSIS_WIDTH) -> np.ndarray:
    h, w = rgb.shape[:2]
    if w <= width:
        return rgb
    from PIL import Image
    nh = max(2, round(h * width / w))
    return np.asarray(Image.fromarray(rgb).resize((width, nh)))


def skin_mask(rgb: np.ndarray) -> np.ndarray:
    """قناع بشرة YCbCr كلاسيكي + قواعد RGB. مدخل HxWx3 uint8."""
    a = rgb.astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
    spread = a.max(axis=2) - a.min(axis=2)
    return ((cb >= 77) & (cb <= 127) & (cr >= 133) & (cr <= 173)
            & (r > 40) & (r > g) & (r > b) & (spread > 15))


def _dilate(mask: np.ndarray) -> np.ndarray:
    m = mask.copy()
    m[1:, :] |= mask[:-1, :]; m[:-1, :] |= mask[1:, :]
    m[:, 1:] |= mask[:, :-1]; m[:, :-1] |= mask[:, 1:]
    return m


def _components(mask: np.ndarray, min_area=20):
    """مكوّنات متصلة (4-جوار) بـunion-find على بكسلات القناع فقط.
    يعيد [{box:(x0,y0,x1,y1) بكسل شامل-حصري, area, fill}]."""
    try:
        from scipy import ndimage
        lab, n = ndimage.label(mask)
        out = []
        for sl, area in zip(ndimage.find_objects(lab),
                            ndimage.sum(mask, lab, range(1, n + 1))):
            if area < min_area:
                continue
            y0, y1 = sl[0].start, sl[0].stop
            x0, x1 = sl[1].start, sl[1].stop
            out.append({"box": (x0, y0, x1, y1), "area": int(area),
                        "fill": float(area) / max(1, (x1 - x0) * (y1 - y0))})
        return sorted(out, key=lambda c: -c["area"])
    except ImportError:
        pass
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return []
    index = -np.ones(mask.shape, dtype=np.int32)
    index[ys, xs] = np.arange(len(xs))
    parent = list(range(len(xs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    h, w = mask.shape
    for i, (y, x) in enumerate(zip(ys, xs)):
        if x + 1 < w and index[y, x + 1] >= 0:
            a, b = find(i), find(index[y, x + 1])
            if a != b:
                parent[a] = b
        if y + 1 < h and index[y + 1, x] >= 0:
            a, b = find(i), find(index[y + 1, x])
            if a != b:
                parent[a] = b
    groups = {}
    for i in range(len(xs)):
        groups.setdefault(find(i), []).append(i)
    out = []
    for idxs in groups.values():
        if len(idxs) < min_area:
            continue
        gx, gy = xs[idxs], ys[idxs]
        x0, x1 = int(gx.min()), int(gx.max()) + 1
        y0, y1 = int(gy.min()), int(gy.max()) + 1
        out.append({"box": (x0, y0, x1, y1), "area": len(idxs),
                    "fill": len(idxs) / max(1, (x1 - x0) * (y1 - y0))})
    return sorted(out, key=lambda c: -c["area"])


def _eye_band_score(rgb: np.ndarray, box) -> float:
    """شريط عينين: بكسلات داكنة في 25–55% من ارتفاع الصندوق،
    موجودة في النصفين الأيمن والأيسر معًا. 0..1."""
    x0, y0, x1, y1 = box
    h, w = y1 - y0, x1 - x0
    if h < 12 or w < 12:
        return 0.0
    crop = rgb[y0:y1, x0:x1].astype(float)
    luma = crop.mean(axis=2)
    sm = skin_mask(rgb[y0:y1, x0:x1])
    skin_luma = np.median(luma[sm]) if sm.any() else np.median(luma)
    band = luma[int(h * 0.25):int(h * 0.55), int(w * 0.1):int(w * 0.9)]
    if band.size == 0:
        return 0.0
    dark = band < 0.55 * skin_luma
    frac = float(dark.mean())
    if frac < 0.02 or frac > 0.40:
        return 0.0
    left = float(dark[:, :dark.shape[1] // 2].mean())
    right = float(dark[:, dark.shape[1] // 2:].mean())
    balance = 1.0 - abs(left - right) / max(left + right, 1e-6)
    amount = min(1.0, frac / 0.10)
    return round(float(balance * amount), 3)


def _symmetry(mask: np.ndarray, box) -> float:
    x0, y0, x1, y1 = box
    crop = mask[y0:y1, x0:x1]
    if crop.size == 0:
        return 0.0
    flipped = crop[:, ::-1]
    union = float((crop | flipped).mean())
    return round(float((crop & flipped).mean() / union), 3) if union else 0.0


# ------------------------------------------------------------------ كشف
def detect_in_frame(rgb, prev_rgb=None, min_conf=MIN_CONF) -> dict:
    """كشف في إطار واحد. rgb/prev_rgb: HxWx3 uint8 (أي مقاس).
    يعيد {detections, best|None, refused, reason, status}.
    كل كشف: {kind, box_rel:[x0,y0,x1,y1], cx, cy, conf, accepted,
    signals{...}}. best هو الأعلى ثقة المقبول فقط؛ إن لا مقبول
    فـbest=None وrefused=True مع سبب — لا صندوق مخترع."""
    rgb = np.asarray(rgb)
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("الإطار يجب HxWx3 RGB")
    small = _downscale(rgb)
    sh, sw = small.shape[:2]
    detections = []

    # --- وجه-شبيه من البشرة + البنية
    smask = skin_mask(small)
    for comp in _components(_dilate(smask), min_area=max(20, sw * sh // 4000)):
        x0, y0, x1, y1 = comp["box"]
        bw, bh = x1 - x0, y1 - y0
        area_frac = comp["area"] / (sw * sh)
        aspect = bw / max(1, bh)
        if not (0.008 <= area_frac <= 0.25 and 0.45 <= aspect <= 1.25
                and bh / sh <= 0.75 and comp["fill"] >= 0.40):
            continue
        sym = _symmetry(smask, comp["box"])
        eye = _eye_band_score(small, comp["box"])
        aspect_score = 1.0 - min(1.0, abs(aspect - 0.8) / 0.7)
        area_score = min(1.0, area_frac / 0.04)
        conf = (0.25 * comp["fill"] + 0.20 * sym + 0.15 * aspect_score
                + 0.30 * eye + 0.10 * area_score)
        if eye < 0.15:
            conf = min(conf, 0.44)   # كتلة بشرة بلا عينين: رفض صريح
        if sym < 0.45:
            conf = min(conf, 0.44)   # بلا تناظر وجه: منطقة بشرة لا وجه
        box_rel = [round(x0 / sw, 4), round(y0 / sh, 4),
                   round(x1 / sw, 4), round(y1 / sh, 4)]
        detections.append({
            "kind": "face_like", "box_rel": box_rel,
            "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
            "cy": round((box_rel[1] + box_rel[3]) / 2, 4),
            "conf": round(float(conf), 3),
            "accepted": bool(conf >= min_conf),
            "signals": {"skin_area_frac": round(float(area_frac), 4),
                        "fill": round(float(comp["fill"]), 3),
                        "aspect": round(float(aspect), 3),
                        "symmetry": sym, "eye_band": eye}})

    # --- موضوع من الحركة
    motion_reason = None
    if prev_rgb is not None:
        prev = _downscale(np.asarray(prev_rgb))
        if prev.shape == small.shape:
            diff = np.abs(small.astype(float) - prev.astype(float)).mean(axis=2)
            mmask = diff > 18
            frac = float(mmask.mean())
            if frac > 0.55:
                motion_reason = "حركة شاملة (كاميرا غالبًا) — رُفضت كموضوع"
            elif frac >= 0.002:
                comps = _components(_dilate(mmask),
                                    min_area=max(20, sw * sh // 2000))
                for comp in comps[:2]:
                    x0, y0, x1, y1 = comp["box"]
                    area_frac = comp["area"] / (sw * sh)
                    if not (0.002 <= area_frac <= 0.60
                            and comp["fill"] >= 0.12):
                        continue
                    # توسيع خفيف: الحركة تلتقط الحواف لا الجسد كله
                    ex, ey = (x1 - x0) * 0.10, (y1 - y0) * 0.10
                    box_rel = [round(max(0, x0 - ex) / sw, 4),
                               round(max(0, y0 - ey) / sh, 4),
                               round(min(sw, x1 + ex) / sw, 4),
                               round(min(sh, y1 + ey) / sh, 4)]
                    conf = min(0.75, 0.30 + 0.45 * min(1.0, area_frac / 0.08)
                               + 0.20 * comp["fill"])
                    detections.append({
                        "kind": "subject", "box_rel": box_rel,
                        "cx": round((box_rel[0] + box_rel[2]) / 2, 4),
                        "cy": round((box_rel[1] + box_rel[3]) / 2, 4),
                        "conf": round(float(conf), 3),
                        "accepted": bool(conf >= min_conf),
                        "signals": {"motion_area_frac": round(float(area_frac), 4),
                                    "fill": round(float(comp["fill"]), 3),
                                    "global_motion_frac": round(frac, 4)}})

    detections.sort(key=lambda d: -d["conf"])
    accepted = [d for d in detections if d["accepted"]]
    # وجه مقبول يتقدم على موضوع حركة (أدق لعائق الكابشن)
    faces = [d for d in accepted if d["kind"] == "face_like"]
    best = faces[0] if faces else (accepted[0] if accepted else None)
    reason = None
    if best is None:
        reason = motion_reason or (
            "لا كشف فوق عتبة الثقة" if detections
            else "لا بشرة/حركة كافية في الإطار")
    return {"detections": detections, "best": best,
            "refused": best is None, "reason": reason,
            "min_conf": min_conf, "status": detector_status()}


# --------------------------------------------------------------- تتبع فيديو
def _probe(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,r_frame_rate:format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = d["streams"][0]
    num, den = (v.get("r_frame_rate") or "24/1").split("/")
    return {"width": v["width"], "height": v["height"],
            "fps": float(num) / max(float(den), 1),
            "duration": float(d["format"]["duration"])}


def track_video(path, sample_fps=5.0, max_seconds=None,
                min_conf=MIN_CONF, hold_seconds=0.8) -> dict:
    """تتبع موضوع/وجه عبر فيديو بعينات sample_fps.
    تنعيم EMA + بوابة قفزة (قفزة مركز >0.40 تحتاج عينتين متفقتين)
    + إمساك قصير عند الرفض بثقة متناقصة ومعلّم held.
    يعيد {width,height,duration,sample_fps,samples,coverage,...}
    كل عينة: {t,box_rel|None,cx,cy,conf,kind|None,accepted,held}."""
    info = _probe(path)
    aw = ANALYSIS_WIDTH
    ah = max(2, round(info["height"] * aw / info["width"]) // 2 * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if max_seconds:
        cmd += ["-t", str(max_seconds)]
    cmd += ["-vf", f"fps={sample_fps},scale={aw}:{ah}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    frame_bytes = aw * ah * 3
    n = len(raw) // frame_bytes
    samples, prev = [], None
    smoothed, last_t, pending = None, None, None
    for i in range(n):
        frame = np.frombuffer(raw[i * frame_bytes:(i + 1) * frame_bytes],
                              dtype=np.uint8).reshape(ah, aw, 3)
        t = round(i / sample_fps, 3)
        res = detect_in_frame(frame, prev, min_conf=min_conf)
        prev = frame.copy()
        best = res["best"]
        if best is not None and smoothed is not None:
            jump = abs(best["cx"] - (smoothed[0] + smoothed[2]) / 2)
            if jump > 0.40:
                if pending is None or abs(best["cx"] - pending) > 0.15:
                    pending = best["cx"]
                    best = None      # قفزة وحيدة: شك، لا قفز بالكاميرا
                else:
                    pending = None   # عينتان متفقتان: انتقال حقيقي
                    smoothed = None
            else:
                pending = None
        if best is not None:
            box = best["box_rel"]
            if smoothed is not None:
                a = 0.35 + 0.45 * best["conf"]     # EMA بثقة الكشف
                box = [round(a * box[k] + (1 - a) * smoothed[k], 4)
                       for k in range(4)]
            smoothed, last_t = box, t
            samples.append({"t": t, "box_rel": box,
                            "cx": round((box[0] + box[2]) / 2, 4),
                            "cy": round((box[1] + box[3]) / 2, 4),
                            "conf": best["conf"], "kind": best["kind"],
                            "accepted": True, "held": False})
        elif smoothed is not None and last_t is not None \
                and t - last_t <= hold_seconds:
            decay = max(0.0, 1 - (t - last_t) / max(hold_seconds, 1e-6))
            samples.append({"t": t, "box_rel": smoothed,
                            "cx": round((smoothed[0] + smoothed[2]) / 2, 4),
                            "cy": round((smoothed[1] + smoothed[3]) / 2, 4),
                            "conf": round(0.4 * decay, 3), "kind": "held",
                            "accepted": False, "held": True})
        else:
            smoothed = None
            samples.append({"t": t, "box_rel": None, "cx": 0.5, "cy": 0.5,
                            "conf": 0.0, "kind": None,
                            "accepted": False, "held": False})
    acc = [s for s in samples if s["accepted"]]
    return {"path": path, "width": info["width"], "height": info["height"],
            "duration": round(info["duration"], 3),
            "sample_fps": sample_fps, "samples": samples,
            "coverage": round(len(acc) / len(samples), 3) if samples else 0.0,
            "held_ratio": round(sum(s["held"] for s in samples)
                                / len(samples), 3) if samples else 0.0,
            "mean_conf_accepted": round(
                sum(s["conf"] for s in acc) / len(acc), 3) if acc else 0.0,
            "kinds": {k: sum(1 for s in acc if s["kind"] == k)
                      for k in ("face_like", "subject")},
            "status": detector_status()}


# ------------------------------------------------- عوائق كابشن + Auto Frame
def obstacles_from_track(track, width, height, pad_frac=0.12,
                         max_segment=2.0, merge_gap=1.0,
                         expand_down_frac=0.0) -> list:
    """عوائق بصيغة إصلاح-صوت-وكابشن.py: [{name,start,end,box:[x,y,w,h]}]
    بكسل على مقاس الإخراج. عينات متجاورة تُدمج بصندوق اتحاد (آمن
    لموضوع متحرك) وتُقطع عند max_segment أو فجوة >merge_gap.
    عينات held تدخل العائق (الكابشن يتجنب آخر موضع معروف).
    expand_down_frac: توسيع أسفل الصندوق بنسبة من ارتفاعه (وجه→رأس
    وكتفان) إن أريد ألا يغطي الكابشن الجسد أيضًا؛ افتراضيًا 0 لأن
    الكابشن فوق الجذع مقبول عادة في قصص الراوي."""
    step = 1.0 / track["sample_fps"]
    segs, cur = [], None
    for s in track["samples"]:
        if s["box_rel"] is None:
            if cur:
                segs.append(cur); cur = None
            continue
        if cur and (s["t"] - cur["end"] > merge_gap + step
                    or s["t"] - cur["start"] >= max_segment):
            segs.append(cur); cur = None
        if cur is None:
            cur = {"start": s["t"], "end": s["t"] + step,
                   "box": list(s["box_rel"]), "confs": [s["conf"]],
                   "kinds": [s["kind"]]}
        else:
            cur["end"] = s["t"] + step
            b = s["box_rel"]
            cur["box"] = [min(cur["box"][0], b[0]), min(cur["box"][1], b[1]),
                          max(cur["box"][2], b[2]), max(cur["box"][3], b[3])]
            cur["confs"].append(s["conf"]); cur["kinds"].append(s["kind"])
    if cur:
        segs.append(cur)
    out = []
    for i, seg in enumerate(segs):
        x0, y0, x1, y1 = seg["box"]
        px, py = (x1 - x0) * pad_frac, (y1 - y0) * pad_frac
        x0, y0 = max(0.0, x0 - px), max(0.0, y0 - py)
        x1 = min(1.0, x1 + px)
        y1 = min(1.0, y1 + py + (y1 - y0) * expand_down_frac)
        kind = "face_like" if "face_like" in seg["kinds"] else "subject"
        out.append({
            "name": f"موضوع-تلقائي-{i + 1}({kind})",
            "start": round(seg["start"], 3), "end": round(seg["end"], 3),
            "box": [int(x0 * width), int(y0 * height),
                    max(1, int((x1 - x0) * width)),
                    max(1, int((y1 - y0) * height))],
            "conf": round(sum(seg["confs"]) / len(seg["confs"]), 3),
            "kind": kind})
    return out


def autoframe_subjects(track) -> list:
    """بصيغة بصري.plan_autoframe_path: [{box:(x0,y0,x1,y1)|None,cx,cy,conf}]
    نسبية. المرفوض conf=0 فيثبت المسار ولا يطارد وهمًا.
    تنبيه دمج: max_step في plan_autoframe_path لكل عينة، فيُقاس على
    معدل العينات (مثال: 0.01/إطار عند 24fps ≈ 0.048/عينة عند 5fps)."""
    out = []
    for s in track["samples"]:
        out.append({"box": tuple(s["box_rel"]) if s["box_rel"] else None,
                    "cx": s["cx"], "cy": s["cy"],
                    "conf": s["conf"] if s["accepted"] else 0.0,
                    "t": s["t"]})
    return out


def plan_follow_path(track, crop_frac, max_step=0.03) -> list:
    """مسار مركز قص أفقي (نسبي) يتبع الموضوع: تنعيم متماثل + حد خطوة
    لكل عينة + ثبات عند الرفض. يعيد [{t,cx}] بنفس عينات التتبع."""
    targets, prev = [], 0.5
    half = min(crop_frac, 1.0) / 2
    for s in track["samples"]:
        if s["accepted"] or s["held"]:
            prev = min(max(s["cx"], half), 1 - half) if crop_frac < 1 else 0.5
        targets.append(prev)
    sm = []
    for i in range(len(targets)):
        lo, hi = max(0, i - 3), min(len(targets), i + 4)
        sm.append(sum(targets[lo:hi]) / (hi - lo))
    out, pos = [], (sm[0] if sm else 0.5)
    for s, target in zip(track["samples"], sm):
        pos += max(-max_step, min(max_step, target - pos))
        out.append({"t": s["t"], "cx": round(pos, 4)})
    return out


def caption_obstacles_for_video(path, width, height, out_json=None,
                                sample_fps=5.0, max_seconds=None) -> dict:
    """اختصار الدمج: فيديو → تتبع → عوائق كابشن جاهزة لـ--obstacles."""
    track = track_video(path, sample_fps=sample_fps,
                        max_seconds=max_seconds)
    obstacles = obstacles_from_track(track, width, height)
    if out_json:
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(obstacles, f, ensure_ascii=False, indent=1)
    return {"track": track, "obstacles": obstacles,
            "obstacles_path": out_json}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="كشف وجه/موضوع محلي → عوائق كابشن")
    p.add_argument("video")
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--height", type=int, default=1280)
    p.add_argument("--obstacles", default=None)
    p.add_argument("--track", default=None)
    p.add_argument("--sample-fps", type=float, default=5.0)
    p.add_argument("--max-seconds", type=float, default=None)
    a = p.parse_args()
    r = caption_obstacles_for_video(a.video, a.width, a.height,
                                    a.obstacles, a.sample_fps, a.max_seconds)
    if a.track:
        with open(a.track, "w", encoding="utf-8") as f:
            json.dump(r["track"], f, ensure_ascii=False, indent=1)
    t = r["track"]
    print(json.dumps({"coverage": t["coverage"],
                      "mean_conf_accepted": t["mean_conf_accepted"],
                      "kinds": t["kinds"], "obstacles": len(r["obstacles"]),
                      "status": t["status"]}, ensure_ascii=False, indent=1))
