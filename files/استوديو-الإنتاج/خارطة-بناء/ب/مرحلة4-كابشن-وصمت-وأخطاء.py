#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرحلة 4 — كابشن ASR + قص صمت + كشف أخطاء بصرية/صوتية.

كل وحدة مستقلة وقابلة للاختبار المعزول (دوال نقية للمحللات/الخطط،
وffmpeg فقط عند فحص ملف فعلي). يعيد استخدام تفريغ-وقص.py القائم
(ASR محلي faster-whisper + كشف مكرر/متعثر + ASS) دون تعديله.
تعريف الإنجاز: انظر README-تعريف-الإنجاز.txt
"""
import importlib.util, json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))          # استوديو-الإنتاج/
ASR_VENV = os.path.expanduser("~/workspace/tools/asr-venv/bin/python")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_asr = None
def asr_mod():
    global _asr
    if _asr is None:
        _asr = _load("تفريغ_وقص", os.path.join(STUDIO, "تفريغ-وقص.py"))
    return _asr


def _run(cmd, timeout=600):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r


def duration(path):
    r = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
              "-of", "csv=p=0", path])
    try:
        d = float(r.stdout.strip())
    except ValueError:
        raise ValueError(f"لا مدة قابلة للقراءة: {path}")
    if not math.isfinite(d) or d <= 0:
        raise ValueError(f"مدة غير صالحة {d}: {path}")
    return d


# ---------------------------------------------------------- 4أ كابشن ASR
def transcribe_file(path, model_size="small", language="ar"):
    """تفريغ محلي بكلمات موقوتة. إن غاب faster-whisper: خطأ صريح يدل
    على بيئة asr-venv، لا تفريغ وهمي."""
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise FileNotFoundError(f"خام التفريغ غير موجود أو فارغ: {path}")
    return asr_mod().transcribe(path, model_size=model_size, language=language)


def caption_from_transcript(sentences, total_s, out_ass, width=720, height=1280):
    """كابشن ASS + رقائق من تفريغ (بكلمات موقوتة) + فحص سلامة آلي:
    توقيت متصاعد، رقاقة ≤3 كلمات، لا تداخل رقائق."""
    if not sentences:
        raise ValueError("تفريغ فارغ: لا كابشن بلا جمل")
    keeps = [(0.0, float(total_s))]
    mod = asr_mod()
    events, report = mod.build_ass(sentences, keeps, out_ass, width=width,
                                   height=height, return_report=True,
                                   total_s=float(total_s))
    chips = mod.caption_chips(sentences, keeps)
    problems = []
    prev_end = -1.0
    for c in chips:
        if len(c.get("words", c.get("text", "").split())) > 3:
            problems.append(f"رقاقة >3 كلمات: {c}")
        if c["start"] < prev_end - 0.001:
            problems.append(f"رقائق متداخلة عند {c['start']}")
        if c["end"] <= c["start"]:
            problems.append(f"رقاقة بلا مدة: {c}")
        prev_end = max(prev_end, c["end"])
    words = [w for s in sentences for w in s.get("words", [])]
    return {"ass": out_ass, "أحداث": events, "رقائق": chips,
            "كلمات": len(words), "مشاكل_سلامة": problems,
            "تقرير_بناء": report, "سليم": not problems and events > 0}


def cut_proposals(sentences, total_s):
    """اقتراحات قص (مكرر/متعثر/صمت) بسبب وثقة — لا حذف آلي هنا."""
    return asr_mod().detect(sentences, float(total_s))


# ---------------------------------------------------------- 4ب قص الصمت
def parse_silence_log(text, total_s=None):
    """محلل نقي لسجل silencedetect → [(start,end)] مرتبة ومقصوصة للمدة."""
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", text)]
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else (total_s if total_s else s)
        if total_s:
            s, e = min(s, total_s), min(e, total_s)
        if e > s:
            out.append((round(s, 3), round(e, 3)))
    return out


def silence_intervals(path, noise_db=-35, min_d=0.35):
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    r = _run(["ffmpeg", "-i", path, "-af",
              f"silencedetect=noise={noise_db}dB:d={min_d}", "-f", "null", "-"])
    return parse_silence_log(r.stderr, duration(path))


def silence_cut_plan(intervals, total_s, breath=0.28, keep_after=0.18,
                     min_cut=0.25, edge_keep=0.10):
    """خطة نقية: يقص فائض الصمت ويبقي نَفَسًا قبل الكلام وهامشًا بعده.
    يعيد قصات ومديات إبقاء وموفَّرًا؛ لا يقص صمتًا قصيرًا أصلًا."""
    cuts = []
    for s, e in sorted(intervals):
        a = s + (edge_keep if s <= 0.01 else keep_after)
        b = e - (edge_keep if e >= total_s - 0.01 else breath)
        if b - a >= min_cut:
            cuts.append((round(a, 3), round(b, 3)))
    keeps, cur = [], 0.0
    for a, b in cuts:
        if a > cur + 0.05:
            keeps.append((round(cur, 3), a))
        cur = max(cur, b)
    if total_s > cur + 0.05:
        keeps.append((round(cur, 3), round(float(total_s), 3)))
    saved = round(sum(b - a for a, b in cuts), 3)
    return {"قصات": cuts, "إبقاء": keeps, "موفَّر_ثانية": saved,
            "مدة_بعد_القص": round(total_s - saved, 3)}


def apply_keep_ranges(src, out, keeps):
    """تنفيذ القص فعليًا (صوت+صورة إن وجدت) بـtrim/concat، بلا إعادة
    ترميز للصوت وحده إن كان الإدخال صوتيًا فقط."""
    if not keeps:
        raise ValueError("مديات إبقاء فارغة")
    probe = _run(["ffprobe", "-v", "error", "-select_streams", "v",
                  "-show_entries", "stream=codec_type", "-of", "csv=p=0", src])
    has_video = "video" in probe.stdout
    parts, labels = [], []
    for i, (a, b) in enumerate(keeps):
        if has_video:
            parts.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}]")
            labels.append(f"[v{i}]")
        parts.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[a{i}]")
    n = len(keeps)
    fc = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={n}:v={1 if has_video else 0}:a=1" + \
        ("[v][a]" if has_video else "[a]")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", fc]
    if has_video:
        cmd += ["-map", "[v]", "-map", "[a]", "-c:v", "libx264",
                "-preset", "veryfast", "-c:a", "aac"]
    else:
        cmd += ["-map", "[a]"]
    cmd.append(out)
    r = _run(cmd)
    if r.returncode != 0 or not os.path.isfile(out):
        raise RuntimeError(f"فشل تنفيذ القص: {r.stderr[-500:]}")
    return {"ناتج": out, "مدة_الناتج": round(duration(out), 3)}


# ------------------------------------------------- 4ج كشف أخطاء صوتية
def analyze_pcm(samples, sr=16000):
    """تحليل نقي لعينات float [-1,1]: قصّ (clipping)، صمت، ذروة، DC."""
    import numpy as np
    x = np.asarray(samples, dtype=float)
    if x.size == 0:
        raise ValueError("عينات فارغة")
    peak = float(np.abs(x).max())
    clipped = float((np.abs(x) >= 0.999).mean())
    # صمت: نوافذ 50ms تحت -50dBFS
    win = max(1, sr // 20)
    n = len(x) // win
    silent_ratio = 0.0
    if n:
        rms = np.sqrt((x[:n * win].reshape(n, win) ** 2).mean(axis=1))
        silent_ratio = float((rms < 10 ** (-50 / 20)).mean())
    issues = []
    if clipped > 0.001:
        issues.append({"نوع": "قصّ_صوتي", "شدة": "عالية",
                       "تفصيل": f"{clipped:.2%} من العينات عند الحد الأقصى"})
    if peak < 0.01:
        issues.append({"نوع": "صوت_شبه_صامت", "شدة": "عالية",
                       "تفصيل": f"ذروة {peak:.4f}"})
    elif peak > 0.99 and clipped <= 0.001:
        issues.append({"نوع": "ذروة_قريبة_من_القص", "شدة": "متوسطة",
                       "تفصيل": f"ذروة {peak:.3f}"})
    if abs(float(x.mean())) > 0.02:
        issues.append({"نوع": "انحراف_DC", "شدة": "متوسطة",
                       "تفصيل": f"متوسط {float(x.mean()):.3f}"})
    if silent_ratio > 0.5:
        issues.append({"نوع": "صمت_مفرط", "شدة": "متوسطة",
                       "تفصيل": f"{silent_ratio:.0%} نوافذ صامتة"})
    return {"ذروة": round(peak, 4), "نسبة_قص": round(clipped, 5),
            "نسبة_صمت": round(silent_ratio, 3),
            "RMS_dBFS": round(20 * math.log10(float(np.sqrt((x ** 2).mean())) + 1e-12), 2),
            "مشاكل": issues}


def detect_audio_errors(path):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
                        "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return {"مشاكل": [{"نوع": "لا_مسار_صوت", "شدة": "عالية",
                            "تفصيل": path}], "ذروة": None}
    return analyze_pcm(np.frombuffer(r.stdout, dtype=np.float32))


# ------------------------------------------------- 4د كشف أخطاء بصرية
def parse_black_log(text):
    return [(round(float(a), 3), round(float(b), 3)) for a, b in
            re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", text)]


def parse_freeze_log(text, total_s=None):
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", text)]
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else (total_s or s)
        if e > s:
            out.append((round(s, 3), round(e, 3)))
    return out


def detect_visual_errors(path, black_min=0.5, freeze_min=2.0):
    """سواد وتجميد فعليان في الملف. ملف بلا صورة = مشكلة معلنة لا صمت."""
    probe = _run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                  "-show_entries", "stream=width,height,r_frame_rate",
                  "-of", "json", path])
    streams = json.loads(probe.stdout or "{}").get("streams", [])
    if not streams:
        return {"مشاكل": [{"نوع": "لا_مسار_صورة", "شدة": "عالية",
                            "تفصيل": path}], "سواد": [], "تجميد": []}
    total = duration(path)
    rb = _run(["ffmpeg", "-i", path, "-vf",
               f"blackdetect=d={black_min}:pix_th=0.10", "-an", "-f", "null", "-"])
    rf = _run(["ffmpeg", "-i", path, "-vf",
               f"freezedetect=n=-60dB:d={freeze_min}", "-an", "-f", "null", "-"])
    black = parse_black_log(rb.stderr)
    freeze = parse_freeze_log(rf.stderr, total)
    issues = []
    for a, b in black:
        issues.append({"نوع": "إطارات_سوداء", "شدة": "عالية" if b - a > 1.5 else "متوسطة",
                       "من": a, "إلى": b, "تفصيل": f"سواد {b-a:.2f}ث"})
    for a, b in freeze:
        # تجميد يغطي سوادًا معروفًا لا يُعدّ مرتين
        if any(a >= ba - 0.1 and b <= bb + 0.1 for ba, bb in black):
            continue
        issues.append({"نوع": "تجميد_صورة", "شدة": "متوسطة",
                       "من": a, "إلى": b, "تفصيل": f"تجميد {b-a:.2f}ث"})
    st = streams[0]
    return {"عرض": st.get("width"), "ارتفاع": st.get("height"),
            "سواد": black, "تجميد": freeze, "مشاكل": issues}


def stage4_report(path, transcript=None, out_ass=None):
    """تقرير مرحلة 4 كامل لملف واحد (بلا ASR إن مُرّر تفريغ جاهز)."""
    total = duration(path)
    sil = silence_intervals(path)
    plan = silence_cut_plan(sil, total)
    rep = {"ملف": path, "مدة": round(total, 3),
           "صمت": sil, "خطة_قص_الصمت": plan,
           "أخطاء_صوتية": detect_audio_errors(path),
           "أخطاء_بصرية": detect_visual_errors(path)}
    if transcript:
        sentences = transcript["sentences"] if isinstance(transcript, dict) else transcript
        rep["اقتراحات_قص"] = cut_proposals(sentences, total)
        if out_ass:
            rep["كابشن"] = caption_from_transcript(sentences, total, out_ass)
    return rep


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="مرحلة 4: كابشن/صمت/أخطاء")
    ap.add_argument("path")
    ap.add_argument("--transcribe", action="store_true",
                    help="فرّغ ASR محليًا (يلزم asr-venv)")
    ap.add_argument("--ass", help="مسار كابشن ASS ناتج")
    a = ap.parse_args()
    tr = transcribe_file(a.path) if a.transcribe else None
    print(json.dumps(stage4_report(a.path, tr, a.ass),
                     ensure_ascii=False, indent=1, default=str))
