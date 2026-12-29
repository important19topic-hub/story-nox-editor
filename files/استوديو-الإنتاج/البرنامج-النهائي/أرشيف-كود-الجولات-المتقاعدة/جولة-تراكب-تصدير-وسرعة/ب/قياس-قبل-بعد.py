#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
قياس قبل/بعد لحدود كشف السواد على عينات مزروعة معلومة الحدود بالفريم.
يولّد العينات (حتمية) في عينات/ إن غابت، ثم يقيس أي نسخة من الوحدة:
  python3 قياس-قبل-بعد.py [مسار-الوحدة] [وسم]
بلا وسائط: يقيس وحدة-قبل-التحسين.py ثم الوحدة الحالية ويكتب تقرير-قياس.json/.txt
الحقيقة الأرضية: حدود بالفريم عند 30fps، وداكن حي لا يجوز أن يُقترح قصّه،
وصوت كلامي الشكل مقابل نغمة/همهمة/ضجيج/رنين منخفض/موسيقى/ووش.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "عينات")
MODULE_NOW = os.path.join(HERE, "..", "..", "البرنامج-النهائي",
                          "معالجة-تجميد-سواد.py")
MODULE_BEFORE = os.path.join(HERE, "وحدة-قبل-التحسين.py")
FPS, W, H, SR = 30, 270, 480, 22050
rng = np.random.default_rng(20261220)


# ------------------------------------------------------------------ صوت مزروع
def _norm(x, rms_db=-20.0):
    x = np.asarray(x, dtype=np.float64)
    r = np.sqrt(np.mean(x ** 2)) if len(x) else 0.0
    if r < 1e-9:
        return x
    return x * (10 ** (rms_db / 20.0) / r)


def speech_like(dur, seed=7, rms_db=-20.0):
    """كلامي الشكل: مقاطع فورمانت بـF0 منزلق وفجوات واحتكاكيات، لا كلام حقيقي."""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    x = np.zeros(n)
    t = 0.05
    while t < dur - 0.15:
        if r.random() < 0.18:  # احتكاكي: ضجيج عالي التردد قصير
            d = r.uniform(0.06, 0.14)
            i0, i1 = int(t * SR), min(n, int((t + d) * SR))
            seg = np.diff(r.standard_normal(i1 - i0 + 1))
            env = np.hanning(len(seg))
            x[i0:i1] += seg * env * 0.5
            t += d + r.uniform(0.03, 0.12)
            continue
        d = r.uniform(0.11, 0.30)
        i0, i1 = int(t * SR), min(n, int((t + d) * SR))
        tt = np.arange(i1 - i0) / SR
        f0 = r.uniform(95, 145) * (1 + 0.12 * np.sin(2 * np.pi * r.uniform(2, 5) * tt))
        phase = 2 * np.pi * np.cumsum(f0) / SR
        formants = [(r.uniform(350, 800), 1.0), (r.uniform(1100, 2200), 0.55),
                    (r.uniform(2400, 3300), 0.25)]
        seg = np.zeros_like(tt)
        for k in range(1, 28):
            fk = k * np.mean(f0)
            amp = sum(a * math.exp(-0.5 * ((fk - fc) / 260.0) ** 2)
                      for fc, a in formants) / k ** 0.7
            seg += amp * np.sin(k * phase + r.uniform(0, 6.28))
        env = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 1.5
        x[i0:i1] += seg * env
        t += d + r.uniform(0.04, 0.28)
    return _norm(x, rms_db)


def audio_case(kind, dur):
    t = np.arange(int(dur * SR)) / SR
    r = np.random.default_rng(99)
    if kind == "كلامي":
        return speech_like(dur, seed=11)
    if kind == "كلامي-هادئ":
        return speech_like(dur, seed=12, rms_db=-36.0)
    if kind == "كلامي-وضجيج":
        return _norm(speech_like(dur, seed=13, rms_db=-20)
                     + _norm(r.standard_normal(len(t)), -27), -20)
    if kind == "نغمة-220":
        return _norm(np.sin(2 * np.pi * 220 * t))
    if kind == "همهمة":
        return _norm(sum(np.sin(2 * np.pi * f * t) / (i + 1)
                         for i, f in enumerate((100, 200, 300, 400))))
    if kind == "ضجيج-أبيض":
        return _norm(r.standard_normal(len(t)))
    if kind == "رنين-منخفض":
        return _norm(np.sin(2 * np.pi * 55 * t)
                     + 0.6 * np.sin(2 * np.pi * 82 * t))
    if kind == "موسيقى-أربيجو":
        x = np.zeros_like(t)
        notes = [220, 261.6, 329.6, 440, 329.6, 261.6]
        for i, f in enumerate(notes * 2):
            i0, i1 = int(i * dur / 12 * SR), int((i + 1) * dur / 12 * SR)
            seg_t = t[i0:i1] - t[i0]
            x[i0:i1] = (np.sin(2 * np.pi * f * seg_t)
                        + 0.5 * np.sin(2 * np.pi * 2 * f * seg_t)) \
                * np.exp(-2.5 * seg_t)
        return _norm(x)
    if kind == "ووش":
        env = np.sin(np.pi * t / dur) ** 2
        return _norm(np.diff(np.concatenate([[0], r.standard_normal(len(t))]))
                     * env)
    if kind == "صمت":
        return np.zeros_like(t)
    raise ValueError(kind)


AUDIO_CASES = [  # (الاسم, سرد متوقع؟)
    ("كلامي", True), ("كلامي-هادئ", True), ("كلامي-وضجيج", True),
    ("نغمة-220", False), ("همهمة", False), ("ضجيج-أبيض", False),
    ("رنين-منخفض", False), ("موسيقى-أربيجو", False), ("ووش", False),
    ("صمت", False),
]


# ------------------------------------------------------------------ صورة مزروعة
def frame(kind, t, local_t):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W), dtype=np.float32)
    if kind == "حي":
        img[:] = 55 + 45 * (yy / H) + 18 * np.sin(xx / 31.0 + t * 2)
        cx, cy = W * (0.5 + 0.3 * np.sin(t * 1.7)), H * (0.42 + 0.1 * np.cos(t * 2.3))
        img[((xx - cx) ** 2 + (yy - cy) ** 2) < 42 ** 2] = 185
        img[int(H * 0.72):int(H * 0.72) + 26, 30:30 + int(60 + 40 * np.sin(t * 3))] = 150
    elif kind == "أسود":
        img[:] = 0
    elif kind == "جزئي-حي":  # ~72% أسود وموضوع داكن متحرك
        cx = W * (0.68 + 0.12 * np.sin(t * 2.1))
        m = ((xx - cx) ** 2 / 55 ** 2 + (yy - H * 0.55) ** 2 / 130 ** 2) < 1
        img[m] = 42 + 26 * np.sin(yy[m] / 17.0 + t * 4)
    elif kind == "شمعة":  # >94% أسود ونقطة لهب وامضة متحركة
        img[:] = 4
        cx = W * 0.5 + 9 * np.sin(t * 2.7)
        cy = H * 0.52 + 6 * np.cos(t * 3.9)
        flick = 0.75 + 0.25 * np.sin(t * 23) * np.sin(t * 7.3)
        d2 = ((xx - cx) / 13.0) ** 2 + ((yy - cy) / 26.0) ** 2
        img += 215 * flick * np.exp(-d2 * 2.2)
        img += 26 * flick * np.exp(-(((xx - cx) / 70.0) ** 2
                                     + ((yy - cy) / 110.0) ** 2))
    elif kind == "شبه-داكن-حي":
        img[:] = 9 + 9 * (0.5 + 0.5 * np.sin((xx + 26 * t) / 47.0)) + 5 * (yy / H)
        cx = W * (0.5 + 0.22 * np.sin(t * 0.9))
        m = ((xx - cx) ** 2 / 62 ** 2 + (yy - H * 0.5) ** 2 / 150 ** 2) < 1
        img[m] = 27 + 8 * np.sin(yy[m] / 23.0 - t * 3)
    elif kind == "تنفس-داكن":
        img[:] = 13 + 7 * np.sin(t * 1.4) + 8 * (0.5 + 0.5 * np.sin((xx - 18 * t) / 60.0))
    elif kind == "ليتربوكس-داكن":
        mid = slice(int(H * 0.3), int(H * 0.7))
        sub = 24 + 20 * (0.5 + 0.5 * np.sin(xx[mid] / 29.0 + t * 2.6))
        cx = W * (0.5 + 0.28 * np.sin(t * 1.9))
        sub[((xx[mid] - cx) ** 2 + (yy[mid] - H * 0.5) ** 2) < 38 ** 2] = 78
        img[mid] = sub
    elif kind == "فيد":  # نزول وصعود خلال المقطع، بلا سواد ثابت طويل
        a = abs(1 - 2 * (local_t / 4.0))
        return frame("حي", t, local_t) * float(np.clip(a, 0, 1))
    elif kind == "شبه-مجمّد":
        img[:] = 24
    elif kind == "أسود-شعار":
        img[int(H * 0.86):int(H * 0.86) + 18, int(W * 0.78):int(W * 0.78) + 34] = 190
    elif kind == "نقطة-متحركة":
        img[:] = 2
        cx, cy = W * (0.5 + 0.3 * np.sin(t * 2.2)), H * (0.5 + 0.2 * np.cos(t * 1.6))
        img[((xx - cx) ** 2 + (yy - cy) ** 2) < 9 ** 2] = 220
    else:
        raise ValueError(kind)
    return np.clip(img, 0, 255)


def encode(path, segments, audio):
    """segments: [(kind, frames)] بالفريم؛ audio: مصفوفة SR كاملة."""
    total_frames = sum(f for _, f in segments)
    dur = total_frames / FPS
    audio = np.asarray(audio, dtype=np.float64)[:int(dur * SR)]
    if len(audio) < int(dur * SR):
        audio = np.pad(audio, (0, int(dur * SR) - len(audio)))
    wav = path + ".wav"
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    import wave
    with wave.open(wav, "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR)
        wv.writeframes(pcm.tobytes())
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
           "-shortest", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    fi = 0
    for kind, count in segments:
        for k in range(count):
            fr = frame(kind, fi / FPS, k / FPS)
            p.stdin.write(fr.astype(np.uint8).tobytes())
            fi += 1
    p.stdin.close()
    err = p.stderr.read().decode()
    if p.wait() != 0:
        raise RuntimeError(err[:400])
    os.remove(wav)
    return dur


def _audio_track(dur, placements):
    """placements: [(start, end, kind)]"""
    x = np.zeros(int(dur * SR))
    for s, e, kind in placements:
        seg = audio_case(kind, e - s)
        i0 = int(s * SR)
        x[i0:i0 + len(seg)] += seg[:max(0, len(x) - i0)]
    return x


# الحقيقة الأرضية بالثواني (مشتقة من أعداد فريمات صحيحة)
def _seg_bounds(segments):
    out, cur = [], 0
    for kind, count in segments:
        out.append((kind, cur / FPS, (cur + count) / FPS))
        cur += count
    return out


CLIPS = {}


def generate(force=False):
    os.makedirs(SAMPLES, exist_ok=True)
    specs = {}
    # 1) حدود: سواد طويل بسرد، درامي قصير بصمت، سواد 2.5ث بنغمة
    seg = [("حي", 98), ("أسود", 153), ("حي", 79), ("أسود", 19),
           ("حي", 74), ("أسود", 75), ("حي", 102)]
    b = _seg_bounds(seg)
    specs["حدود"] = (seg, [(b[1][1], b[1][2], "كلامي"),
                           (b[5][1], b[5][2], "نغمة-220")],
                     {"black": [(b[1][1], b[1][2], True),
                                (b[3][1], b[3][2], False),
                                (b[5][1], b[5][2], True)]})
    # 2) داكن حي: لا فترة قابلة للمعالجة إطلاقًا
    kinds = ["جزئي-حي", "شمعة", "شبه-داكن-حي", "تنفس-داكن",
             "ليتربوكس-داكن", "فيد", "نقطة-متحركة"]
    seg = []
    for k in kinds:
        seg += [("حي", 30), (k, 120)]
    seg += [("حي", 30)]
    specs["داكن-حي"] = (seg, [], {"dark_live": kinds})
    # 3) شبه سواد مجمّد + أسود بشعار ثابت: قابلتان للمعالجة
    seg = [("حي", 30), ("شبه-مجمّد", 150), ("حي", 30),
           ("أسود-شعار", 150), ("حي", 30)]
    b = _seg_bounds(seg)
    specs["شبه-مجمّد"] = (seg, [], {"black": [(b[1][1], b[1][2], True),
                                              (b[3][1], b[3][2], True)]})
    # 4) درامي عند الحد: 0.5/0.9 لا اقتراح، 1.1/2.9/3.2 اقتراح
    seg, gt = [("حي", 30)], []
    for count in (15, 27, 33, 87, 96):
        seg += [("أسود", count), ("حي", 45)]
    b = _seg_bounds(seg)
    for kind, s, e in b:
        if kind == "أسود":
            gt.append((s, e, (e - s) >= 1.0))
    specs["درامي-حدود"] = (seg, [], {"black": gt})
    # 5) حالات صوت فوق سواد 4ث
    for name, _ in AUDIO_CASES:
        seg = [("حي", 30), ("أسود", 120), ("حي", 30)]
        specs[f"صوت-{name}"] = (seg, [(1.0, 5.0, name)],
                                {"black": [(1.0, 5.0, True)]})
    for name, (seg, placements, gt) in specs.items():
        path = os.path.join(SAMPLES, name + ".mp4")
        dur = sum(c for _, c in seg) / FPS
        if force or not os.path.isfile(path):
            encode(path, seg, _audio_track(dur, placements))
        CLIPS[name] = {"path": path, "duration": dur, **gt}
    with open(os.path.join(SAMPLES, "حقيقة-أرضية.json"), "w",
              encoding="utf-8") as f:
        json.dump(CLIPS, f, ensure_ascii=False, indent=2)
    return CLIPS


# ------------------------------------------------------------------ قياس
def load_module(path, tag):
    spec = importlib.util.spec_from_file_location(f"bf_{tag}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"bf_{tag}"] = mod
    spec.loader.exec_module(mod)
    return mod


def _match(periods, s, e):
    best, best_ov = None, 0.0
    for p in periods:
        ov = max(0.0, min(p["end_s"], e) - max(p["start_s"], s))
        if ov > best_ov:
            best, best_ov = p, ov
    return best if best_ov > 0.3 * (e - s) else None


def evaluate(module_path, tag):
    mod = load_module(module_path, tag)
    res = {"module": module_path, "boundary": [], "dark_live": {},
           "audio": [], "dramatic": []}
    for clip in ("حدود", "شبه-مجمّد", "درامي-حدود"):
        doc = mod.detect_black_freeze(CLIPS[clip]["path"], title="قياس")
        for s, e, actionable in CLIPS[clip]["black"]:
            p = _match(doc["periods"], s, e)
            row = {"clip": clip, "gt": [round(s, 4), round(e, 4)],
                   "gt_actionable": actionable,
                   "found": p is not None}
            if p:
                row.update({
                    "start_err_s": round(p["start_s"] - s, 4),
                    "end_err_s": round(p["end_s"] - e, 4),
                    "kind": p["kind"], "actionable": p["actionable"],
                    "confidence": p["confidence"],
                    "proposals": sum(1 for q in doc["proposals"]
                                     if q["period_id"] == p["id"])})
            (res["dramatic"] if clip == "درامي-حدود"
             else res["boundary"]).append(row)
    doc = mod.detect_black_freeze(CLIPS["داكن-حي"]["path"], title="قياس")
    res["dark_live"] = {
        "periods_reported": len(doc["periods"]),
        "actionable_periods": sum(1 for p in doc["periods"] if p["actionable"]),
        "proposals": len(doc["proposals"]),
        "kinds": [p["kind"] for p in doc["periods"]],
    }
    for name, expect in AUDIO_CASES:
        doc = mod.detect_black_freeze(CLIPS[f"صوت-{name}"]["path"], title="قياس")
        p = _match(doc["periods"], 1.0, 5.0)
        res["audio"].append({
            "case": name, "expect_narration": expect,
            "narration_likely": bool(p and p["narration_likely"]),
            "narration_score": p.get("narration_score") if p else None,
            "audio_preserve_likely": (p.get("audio_preserve_likely")
                                      if p else None),
            "audio_rms_db": p.get("audio_rms_db") if p else None,
            "correct": bool(p) and bool(p["narration_likely"]) == expect})
    b = [r for r in res["boundary"] + res["dramatic"] if r["found"]]
    res["summary"] = {
        "boundary_found": f"{len(b)}/{len(res['boundary']) + len(res['dramatic'])}",
        "start_mae_s": round(float(np.mean([abs(r["start_err_s"]) for r in b])), 4) if b else None,
        "end_mae_s": round(float(np.mean([abs(r["end_err_s"]) for r in b])), 4) if b else None,
        "start_max_abs_s": round(max(abs(r["start_err_s"]) for r in b), 4) if b else None,
        "end_max_abs_s": round(max(abs(r["end_err_s"]) for r in b), 4) if b else None,
        "actionable_correct": f"{sum(1 for r in b if r['actionable'] == r['gt_actionable'])}/{len(b)}",
        "dark_live_false_alarms": res["dark_live"]["actionable_periods"],
        "audio_correct": f"{sum(1 for a in res['audio'] if a['correct'])}/{len(res['audio'])}",
    }
    return res


def main():
    generate(force="--force" in sys.argv)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) >= 2:
        print(json.dumps(evaluate(args[0], args[1])["summary"],
                         ensure_ascii=False, indent=2))
        return 0
    report = {"before": evaluate(MODULE_BEFORE, "before"),
              "after": evaluate(MODULE_NOW, "after")}
    with open(os.path.join(HERE, "تقرير-قياس.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    lines = ["قياس حدود كشف السواد — عينات مزروعة معلومة الحدود (30fps)", ""]
    for tag, label in (("before", "قبل"), ("after", "بعد")):
        r = report[tag]
        lines.append(f"[{label}] {json.dumps(r['summary'], ensure_ascii=False)}")
        lines.append(f"  داكن حي: {json.dumps(r['dark_live'], ensure_ascii=False)}")
        for a in r["audio"]:
            lines.append(f"  صوت {a['case']}: متوقع سرد={a['expect_narration']} "
                         f"مكتشف={a['narration_likely']} درجة={a['narration_score']} "
                         f"حفظ-صوت={a['audio_preserve_likely']}")
        for row in r["boundary"] + r["dramatic"]:
            lines.append(f"  {row['clip']} GT{row['gt']} قابل={row['gt_actionable']} "
                         f"→ خطأ بداية={row.get('start_err_s')} نهاية={row.get('end_err_s')} "
                         f"{row.get('kind')} قابل={row.get('actionable')}")
        lines.append("")
    text = "\n".join(lines)
    with open(os.path.join(HERE, "تقرير-قياس.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
