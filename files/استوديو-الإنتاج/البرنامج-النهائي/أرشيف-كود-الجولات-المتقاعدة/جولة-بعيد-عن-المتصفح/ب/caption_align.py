#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محاذاة كابشن صوتية حقيقية — مسار ب.

طريقان، بلا أي تناسب مع طول الكلمة:
1) كلمات موقوتة من تفريغ محلي (Whisper/faster-whisper/Descript export):
   تُقبل كما هي بعد تحقق/إصلاح رتابة، ولا يُعاد توزيعها.
2) محاذاة قسرية بالطاقة/الصمت: VAD تكيفي (أرضية ضجيج + هستيريسيس)
   ثم برمجة ديناميكية DP تضع حدود الكلمات في وديان الطاقة/الصمت،
   وتكافئ تغطية الفريمات المُصوِّتة، وتعاقب تخطي كلام أو ابتلاع صمت.
   المدة المتوقعة للكلمة مشتقة من إجمالي الكلام/عدد الكلمات فقط —
   طول الكلمة (حروفها) لا يدخل الحساب إطلاقًا.

المخرجات: JSON كلمات موقوتة + ASS كاراوكي كلمة-بكلمة + SRT + VTT.
لا متصفح، لا شبكة، لا مدفوع. الاعتماد: ffmpeg لفك الصوت + numpy.
"""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import argparse, json, math, os, subprocess, sys
import numpy as np

SR = 16000
HOP = 0.010          # فريم طاقة كل 10ms
WIN = 0.025


# ---------------------------------------------------------------- صوت/VAD
def decode_audio(path: str) -> np.ndarray:
    """فك أي صوت/فيديو إلى mono float32 عند 16kHz عبر ffmpeg المحلي."""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
           "-ar", str(SR), "-f", "f32le", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0 or len(p.stdout) < SR // 2:
        raise ValueError(f"تعذر فك الصوت من {path}: {p.stderr.decode(errors='replace')[:300]}")
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


def energy_frames(x: np.ndarray):
    """RMS dBFS واحتمال تصويت لكل فريم 10ms، بعتبة تكيفية من أرضية الضجيج."""
    hop, win = int(SR * HOP), int(SR * WIN)
    n = max(1, (len(x) - win) // hop + 1)
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    frames = x[np.minimum(idx, len(x) - 1)]
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    floor = float(np.percentile(db, 15))
    peak = float(np.percentile(db, 97))
    # عتبة فوق الأرضية، ولا تتجاوز منتصف المدى الديناميكي
    thr = min(floor + 9.0, floor + 0.45 * max(peak - floor, 1.0))
    voiced = 1.0 / (1.0 + np.exp(-(db - thr) / 2.5))
    return db, voiced, {"noise_floor_db": round(floor, 2),
                         "peak_db": round(peak, 2), "vad_threshold_db": round(thr, 2)}


def speech_segments(voiced: np.ndarray, min_gap=0.18, min_dur=0.12):
    """مقاطع كلام بهستيريسيس: بدء عند >0.6 وإنهاء عند <0.35."""
    segs, start = [], None
    for i, v in enumerate(voiced):
        if start is None and v > 0.6:
            start = i
        elif start is not None and v < 0.35:
            segs.append([start, i]); start = None
    if start is not None:
        segs.append([start, len(voiced)])
    merged = []
    for s in segs:
        if merged and (s[0] - merged[-1][1]) * HOP < min_gap:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    return [[round(a * HOP, 3), round(b * HOP, 3)] for a, b in merged
            if (b - a) * HOP >= min_dur]


# ---------------------------------------------------------------- محاذاة DP
def align_energy(words: list[str], voiced: np.ndarray,
                 boundary: np.ndarray | None = None) -> list[dict]:
    """
    DP: كل كلمة مدة 70ms..1.4s بخطوة 20ms.
    كلفة = عقوبة مدة شاذة (حول متوسط الكلام/كلمة، لا طول الحروف)
          + طاقة الحدّين (نفضّل الوادي/الصمت)
          - مكافأة تغطية تصويت داخل الكلمة
          + عقوبة تخطي فريمات مُصوِّتة بين الكلمات (فجوة = صمت فقط).
    """
    if boundary is None:
        boundary = voiced
    n, w = len(voiced), len(words)
    if w == 0:
        raise ValueError("لا كلمات للمحاذاة")
    total_voiced = float(voiced.sum())
    if total_voiced < w * 3:   # <30ms كلام لكل كلمة: لا محاذاة موثوقة
        raise ValueError(f"كلام غير كافٍ للمحاذاة: {total_voiced*HOP:.2f}s مُصوِّتة "
                         f"لـ{w} كلمة — أوقف بدل اختراع توقيت")
    expected = max(7.0, total_voiced / w)          # فريمات/كلمة من الصوت نفسه
    step = 2                                        # 20ms
    durs = list(range(8, 141, step))   # على شبكة الخطوة نفسها: 80ms..1.4s
    V = np.concatenate([[0.0], np.cumsum(voiced)])  # بادئة التصويت
    INF = 1e18
    # dp على شبكة خطوة 2 فريم؛ t = فريم نهاية آخر كلمة
    grid = list(range(0, n + 1, step))
    if grid[-1] != n:
        grid.append(n)
    gi = {t: i for i, t in enumerate(grid)}
    dp_prev = np.full(len(grid), INF); dp_prev[0] = 0.0
    back = []   # لكل كلمة: (start_frame, prev_grid_idx) لكل نهاية
    gap_w = 2.2     # عقوبة كل فريم مُصوِّت يُتخطى بين كلمتين
    for wi in range(w):
        # أفضل سابق حتى كل بداية s: min_p dp_prev[p] + gap_w*(V[s]-V[p])
        best_val = np.full(len(grid), INF); best_p = np.zeros(len(grid), dtype=int)
        run_min, run_p = INF, 0
        for i, t in enumerate(grid):
            val = dp_prev[i] - gap_w * V[t]
            if val < run_min:
                run_min, run_p = val, i
            best_val[i] = run_min + gap_w * V[t]; best_p[i] = run_p
        dp_cur = np.full(len(grid), INF)
        bk = [None] * len(grid)
        for si, s in enumerate(grid):
            if best_val[si] >= INF / 2 or s >= n:
                continue
            bnd_start = 2.4 * float(boundary[min(s, n - 1)]) if wi > 0 else 0.0
            for d in durs:
                e = s + d
                if e > n:
                    break
                ei = gi.get(e)
                if ei is None:
                    continue
                inside = V[e] - V[s]
                dur_pen = 1.1 * (math.log(d / expected) ** 2) * expected / 10.0
                bnd_end = 2.4 * float(boundary[min(e, n - 1)]) if wi < w - 1 else 0.0
                silence_inside = 0.55 * (d - inside)   # ابتلاع صمت داخل الكلمة مكلف
                cost = (best_val[si] + bnd_start + bnd_end + dur_pen
                        + silence_inside - 1.15 * inside)
                if cost < dp_cur[ei]:
                    dp_cur[ei] = cost; bk[ei] = (s, int(best_p[si]))
        back.append(bk); dp_prev = dp_cur
    # نهاية: عقوبة كلام متبقٍ غير مغطى بعد آخر كلمة
    finals = dp_prev + gap_w * (V[n] - V[np.array(grid)])
    ei = int(np.argmin(finals))
    if not np.isfinite(finals[ei]):
        raise ValueError("فشلت المحاذاة: لا مسار صالح — الصوت أقصر من الكلمات")
    spans = []
    for wi in range(w - 1, -1, -1):
        s, pi = back[wi][ei]
        spans.append((s, grid[ei])); ei = pi
    spans.reverse()
    out = []
    for word, (s, e) in zip(words, spans):
        inside = voiced[s:e]
        conf = float(np.clip(inside.mean() if len(inside) else 0, 0, 1))
        out.append({"word": word, "start": round(s * HOP, 3),
                    "end": round(e * HOP, 3), "confidence": round(conf, 3),
                    "source": "energy_dp"})
    return out


# ------------------------------------------------- كلمات موقوتة من تفريغ محلي
def load_timed_words(path: str) -> list[dict]:
    """
    يقبل: {"words":[{word,start,end}]} أو Whisper {"segments":[{words:[...]}]}
    أو قائمة مباشرة. التوقيت يُحترم كما هو؛ نصلح الرتابة فقط ونعلّم الإصلاح.
    """
    data = read_json(path)
    raw = []
    if isinstance(data, dict) and "segments" in data:
        for seg in data["segments"]:
            raw += seg.get("words") or []
    elif isinstance(data, dict):
        raw = data.get("words") or []
    elif isinstance(data, list):
        raw = data
    words, repaired = [], 0
    prev_end = 0.0
    for r in raw:
        text = str(r.get("word") or r.get("text") or "").strip()
        if not text:
            continue
        s, e = float(r["start"]), float(r["end"])
        if s < prev_end:            # تداخل من المفرّغ: إزاحة بداية لا إعادة توزيع
            s = prev_end; repaired += 1
        if e <= s:
            e = s + 0.08; repaired += 1
        words.append({"word": text, "start": round(s, 3), "end": round(e, 3),
                      "confidence": round(float(r.get("probability", r.get("confidence", 1.0))), 3),
                      "source": "timed_transcript"})
        prev_end = e
    if not words:
        raise ValueError(f"لا كلمات موقوتة في {path}")
    if repaired:
        words[0]["repairs"] = repaired
    return words


# ---------------------------------------------------------------- مخرجات
def group_lines(words, max_words=4, max_dur=2.4, max_gap=0.45):
    lines, cur = [], []
    for wd in words:
        if cur and (len(cur) >= max_words or wd["end"] - cur[0]["start"] > max_dur
                    or wd["start"] - cur[-1]["end"] > max_gap):
            lines.append(cur); cur = []
        cur.append(wd)
    if cur:
        lines.append(cur)
    return lines


def _ass_time(t):
    cs = int(round(t * 100)); h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass(words, path, width=540, height=960, font="Noto Kufi Arabic",
              fontsize=44, margin_v=250, highlight="&H000000FF&"):
    """ASS كاراوكي: الكلمة المنطوقة تتلون (أحمر افتراضيًا) بتوقيتها الصوتي."""
    head = f"""[Script Info]
Title: Story Nox caption (acoustic alignment)
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{fontsize},{highlight},&H00FFFFFF&,&H00000000&,&H96000000&,-1,0,0,0,100,100,0,0,1,4,1,2,36,36,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    for line in group_lines(words):
        parts = []
        for i, wd in enumerate(line):
            # مدة الكاراوكي حتى بداية الكلمة التالية (تُبقي الإبراز حتى نطق التالية)
            nxt = line[i + 1]["start"] if i + 1 < len(line) else wd["end"]
            k = max(1, int(round((nxt - wd["start"]) * 100)))
            parts.append(f"{{\\kf{k}}}{wd['word']}")
        rows.append(f"Dialogue: 0,{_ass_time(line[0]['start'])},"
                    f"{_ass_time(line[-1]['end'])},Cap,,0,0,0,," + " ".join(parts))
    open(path, "w", encoding="utf-8").write(head + "\n".join(rows) + "\n")


def _srt_time(t, comma=True):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{',' if comma else '.'}{ms:03d}"


def write_srt_vtt(words, srt_path, vtt_path):
    lines = group_lines(words)
    srt = "\n\n".join(f"{i+1}\n{_srt_time(l[0]['start'])} --> {_srt_time(l[-1]['end'])}\n"
                      + " ".join(w["word"] for w in l) for i, l in enumerate(lines))
    vtt = "WEBVTT\n\n" + "\n\n".join(
        f"{_srt_time(l[0]['start'], False)} --> {_srt_time(l[-1]['end'], False)}\n"
        + " ".join(w["word"] for w in l) for l in lines)
    open(srt_path, "w", encoding="utf-8").write(srt + "\n")
    open(vtt_path, "w", encoding="utf-8").write(vtt + "\n")


def proportional_baseline(words_text, duration):
    """خط الأساس القديم (تناسب طول الكلمة) — للمقارنة في البرهان فقط، لا يُستخدم."""
    weights = [max(1, len(w)) for w in words_text]
    total, t, out = sum(weights), 0.0, []
    for w, wt in zip(words_text, weights):
        d = duration * wt / total
        out.append({"word": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def align(audio_path=None, script_text=None, timed_path=None):
    """الواجهة: كلمات موقوتة إن وُجدت، وإلا محاذاة طاقة على نص السكربت."""
    meta = {}
    if timed_path:
        words = load_timed_words(timed_path)
        meta["method"] = "timed_transcript (توقيت التفريغ المحلي كما هو)"
        if audio_path:   # تحقق متقاطع: هل تقع الكلمات على كلام فعلي؟
            db, voiced, vad = energy_frames(decode_audio(audio_path))
            meta["vad"] = vad
            meta["speech_segments"] = speech_segments(voiced)
            hits = []
            for wd in words:
                a, b = int(wd["start"] / HOP), max(int(wd["end"] / HOP), int(wd["start"] / HOP) + 1)
                hits.append(float(voiced[a:b].mean()) if a < len(voiced) else 0.0)
            meta["timed_words_mean_voiced"] = round(float(np.mean(hits)), 3)
        return words, meta
    if not audio_path or not script_text:
        raise ValueError("يلزم إما --timed أو (--audio + --script)")
    x = decode_audio(audio_path)
    db, voiced, vad = energy_frames(x)
    meta.update({"method": "energy_dp (طاقة/صمت، بلا طول كلمة)", "vad": vad,
                 "audio_duration": round(len(x) / SR, 3),
                 "speech_segments": speech_segments(voiced)})
    # إشارة حدّ نسبية غير مشبعة: ترى انخفاض الطاقة بين الكلمات حتى بلا صمت
    lo, hi = vad["noise_floor_db"] + 4.0, vad["peak_db"]
    boundary = np.clip((db - lo) / max(hi - lo, 1.0), 0, 1)
    words = align_energy(script_text.split(), voiced, boundary)
    return words, meta


def main(argv=None):
    ap = argparse.ArgumentParser(description="محاذاة كابشن صوتية حقيقية")
    ap.add_argument("--audio"); ap.add_argument("--script", help="ملف نص أو نص مباشر")
    ap.add_argument("--timed", help="JSON كلمات موقوتة من تفريغ محلي")
    ap.add_argument("--out-prefix", required=True)
    a = ap.parse_args(argv)
    script = None
    if a.script:
        script = (open(a.script, encoding="utf-8").read()
                  if os.path.isfile(a.script) else a.script)
    words, meta = align(a.audio, script, a.timed)
    os.makedirs(os.path.dirname(os.path.abspath(a.out_prefix)), exist_ok=True)
    json.dump({"meta": meta, "words": words},
              open(a.out_prefix + ".json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    write_ass(words, a.out_prefix + ".ass")
    write_srt_vtt(words, a.out_prefix + ".srt", a.out_prefix + ".vtt")
    print(json.dumps({"method": meta["method"], "words": len(words),
                      "first": words[0], "last": words[-1]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
