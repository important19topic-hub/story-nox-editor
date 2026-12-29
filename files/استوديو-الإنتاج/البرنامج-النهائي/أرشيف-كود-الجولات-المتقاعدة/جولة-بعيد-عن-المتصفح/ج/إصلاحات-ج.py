#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسار ج: إصلاح أضعف 3 نقاط في تقييم الإيجنت المحرر (8.0/10).
1) كابشن فوق كل شيء -> طبقة مستقلة + حلّال تصادم مع الوجه/B-roll/الجرافيك
   + ماستر بلا كابشن + ASS/SRT جانبي (قابل للإطفاء) + برهان فرق بكسل.
2) LUFS محدود بالذروة -> تسوية جمل + إزالة همهمة + بحث كسب/محدّد ذروة
   (alimiter) بقياس loudnorm لكل مرشح حتى -16 LUFS وذروة <= -1.1 dBTP.
3) لا سماع بشري -> تدقيق سماع بديل مقاس (WER إعادة تفريغ، مزامنة كابشن،
   SNR لكل جملة، قصّ/تشويش، صمت) + حزمة مراجعة بشرية وبوابة محجوبة صراحة.
لا متصفح، لا ثري دي، لا نشر، لا مدفوع. المخرجات بجانب هذا الملف فقط.
"""
import json, math, os, re, subprocess, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
FONT = os.path.join(os.path.dirname(STUDIO), "مكتبة-ملحقات-Story-Nox",
                    "04-النصوص-والفونتات", "Almarai", "Almarai-ExtraBold.ttf")
W, H, FPS = 720, 1280, 24
SAMPLES = os.path.join(HERE, "عينات")
HUMAN = os.path.join(HERE, "حزمة-مراجعة-بشرية")

def run(cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} فشل:\n{r.stderr[-1600:]}")
    return r

def dur(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries",
                      "format=duration", "-of", "csv=p=0", path]).stdout)

def dump(name, obj, base=HERE):
    p = os.path.join(base, name)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return p

# ============================================================ 1) الكابشن الطبقي
def overlap_area(a, b):
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y

def solve_caption(events, obstacles, width=W, height=H):
    """لكل حدث: اختر موضعًا من مرشحين بأقل تصادم مع العوائق النشطة زمنيًا
    (وجه/جرافيك/B-roll) ثم الأقرب للافتراضي السفلي. الكابشن طبقة لا سيد."""
    placed = []
    for ev in events:
        active = [o for o in obstacles
                  if o["start"] < ev["end"] and ev["start"] < o["end"]]
        best = None
        for scale in (1.0, 0.85, 0.72):
            bw, bh = int(ev.get("w", 620) * scale), int(ev.get("h", 92) * scale)
            for cy in (1010, 900, 780, 640, 210, 1120):
                box = [(width - bw) // 2, cy - bh // 2, bw, bh]
                if box[1] < 70 or box[1] + bh > height - 60:
                    continue
                ov = sum(overlap_area(box, o["box"]) for o in active)
                cost = ov * 10 + abs(cy - 1010) * 0.35 + (1 - scale) * 900
                if best is None or cost < best[0]:
                    best = (cost, box, scale, ov, [o["name"] for o in active
                            if overlap_area(box, o["box"]) > 0])
            if best and best[3] == 0:
                break
        cost, box, scale, ov, hit = best
        placed.append({**ev, "box": box, "scale": scale,
                       "overlap_px": ov, "collides_with": hit,
                       "moved_from_default": abs(box[1] + box[3] // 2 - 1010) > 40})
    return placed

def render_caption_pngs(events, outdir):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(outdir, exist_ok=True)
    paths = []
    for i, ev in enumerate(events):
        bw, bh = ev["box"][2], ev["box"][3]
        img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=18, fill=(0, 0, 0, 165))
        size = int(44 * ev["scale"])
        font = ImageFont.truetype(FONT, size)
        text = ev["text"]
        while size > 24 and d.textlength(text, font=font) > bw - 36:
            size -= 2; font = ImageFont.truetype(FONT, size)
        color = (255, 64, 64, 255) if ev.get("shock") else (255, 255, 255, 255)
        d.text((bw // 2, bh // 2), text, font=font, fill=color,
               anchor="mm", direction="rtl", language="ar")
        p = os.path.join(outdir, f"كابشن-{i:02d}.png")
        img.save(p); paths.append(p)
    return paths

def write_sidecars(events, ass_path, srt_path):
    def ts(t, srt=False):
        h, m, s = int(t // 3600), int(t // 60) % 60, t % 60
        return (f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",") if srt
                else f"{h}:{m:02d}:{s:05.2f}")
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
           "[V4+ Styles]",
           "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,"
           "Bold,Alignment,MarginL,MarginR,MarginV,Encoding",
           "Style: Default,Almarai,44,&H00FFFFFF,&H00000000,&HA0000000,-1,2,50,50,180,1",
           "[Events]",
           "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    srt = []
    for i, ev in enumerate(events, 1):
        x, y = ev["box"][0] + ev["box"][2] // 2, ev["box"][1] + ev["box"][3] // 2
        ass.append(f"Dialogue: 0,{ts(ev['start'])},{ts(ev['end'])},Default,,0,0,0,,"
                   f"{{\\an5\\pos({x},{y})}}{ev['text']}")
        srt += [str(i), f"{ts(ev['start'],1)} --> {ts(ev['end'],1)}", ev["text"], ""]
    open(ass_path, "w", encoding="utf-8").write("\n".join(ass) + "\n")
    open(srt_path, "w", encoding="utf-8").write("\n".join(srt))

# ============================================================ 2) LUFS والذروة
def measure_loudness(path):
    r = run(["ffmpeg", "-i", path, "-vn", "-af",
             "loudnorm=I=-16:TP=-1.0:LRA=11:print_format=json",
             "-f", "null", "-"], check=False)
    m = re.search(r"\{\s*\"input_i\".*?\}", r.stderr, re.S)
    if not m:
        raise RuntimeError("قياس loudnorm فشل: " + r.stderr[-500:])
    d = json.loads(m.group(0))
    return {"LUFS": float(d["input_i"]), "TP_dBTP": float(d["input_tp"]),
            "LRA": float(d["input_lra"]), "threshold": float(d["input_thresh"])}

def pcm(path, sr=48000):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                        "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32), sr

def fix_lufs_peak(in_wav, out_wav, target=-16.0, tp_max=-1.1):
    """بحث مرشحين: كسب × حدّ محدّد. الكسب الساذج وحده محدود بالذروة؛
    المحدّد يقص القمم العابرة فقط فيسمح برفع المتوسط للهدف."""
    before = measure_loudness(in_wav)
    naive_gain = target - before["LUFS"]
    naive_tp = before["TP_dBTP"] + naive_gain
    trials = []
    best = None
    for limit in (0.84, 0.80, 0.76, 0.72, 0.68, 0.60, 0.52):
        for extra in (0.0, 0.3, 0.6, 0.9, 1.2, 1.6, 2.0, 2.6, 3.4, 4.5, 6.5, 9.0):
            gain = naive_gain + extra
            tmp = out_wav + ".trial.wav"
            run(["ffmpeg", "-y", "-v", "error", "-i", in_wav, "-af",
                 f"aresample=192000,volume={gain:.2f}dB,alimiter=limit={limit}:level=false:"
                 f"attack=1:release=50,aresample=48000",
                 "-c:a", "pcm_s16le", tmp])
            m = measure_loudness(tmp)
            x, _ = pcm(tmp)
            clipped = int((abs(x) >= 0.999).sum())
            score = abs(m["LUFS"] - target) * 6 + max(0, m["TP_dBTP"] - tp_max) * 20 \
                + clipped * 0.01 + extra * 0.05
            trials.append({"gain_dB": round(gain, 2), "limit": limit, **m,
                           "clipped_samples": clipped, "score": round(score, 3)})
            if best is None or score < best[0]:
                best = (score, tmp, trials[-1])
                os.replace(tmp, out_wav + ".best.wav")
    os.replace(out_wav + ".best.wav", out_wav)
    if os.path.exists(out_wav + ".trial.wav"): os.remove(out_wav + ".trial.wav")
    after = measure_loudness(out_wav)
    return {"before": before, "naive_gain_dB": round(naive_gain, 2),
            "naive_would_peak_dBTP": round(naive_tp, 2),
            "naive_peak_limited": naive_tp > tp_max,
            "chosen": best[2], "after": after, "trials": trials,
            "target_LUFS": target, "tp_max": tp_max,
            "pass": abs(after["LUFS"] - target) <= 0.5 and after["TP_dBTP"] <= tp_max}

# ============================================================ 3) سماع بديل مقاس
def norm_words(text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[ً-ٰٟ]", "", text).replace("ة", "ه").replace("ى", "ي")
    return [w for w in re.split(r"[^\w]+", text) if w]

def wer(ref, hyp):
    r, h = norm_words(ref), norm_words(hyp)
    dp = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        prev, dp[0] = dp[0], i
        for j, hw in enumerate(h, 1):
            cur = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (rw != hw))
            prev = cur
    return round(dp[-1] / max(1, len(r)), 3)

def proxy_listen(final_path, sentences, caption_events, asr_text=""):
    """تدقيق آلي صريح الحدود: لا يدّعي سماعًا بشريًا، يجهّز أرقامًا وبوابة."""
    import numpy as np
    x, sr = pcm(final_path)
    noise = float(np.percentile(np.abs(x), 10)) if len(x) else 0
    rows, flags = [], []
    for s in sentences:
        seg = x[int(s["start"] * sr):int(s["end"] * sr)]
        if not len(seg):
            continue
        rms = float(np.sqrt(np.mean(seg ** 2)))
        peak = float(np.max(np.abs(seg)))
        snr = 20 * math.log10(max(rms, 1e-9) / max(noise, 1e-9))
        clipped = int((abs(seg) >= 0.999).sum())
        row = {"text": s["text"], "start": round(s["start"], 2),
               "end": round(s["end"], 2),
               "RMS_dBFS": round(20 * math.log10(max(rms, 1e-9)), 1),
               "peak_dBFS": round(20 * math.log10(max(peak, 1e-9)), 1),
               "SNR_vs_floor_dB": round(snr, 1), "clipped": clipped}
        if snr < 12: flags.append(f"وضوح منخفض محتمل {s['start']:.1f}ث SNR={snr:.1f}")
        if clipped: flags.append(f"قصّ رقمي {s['start']:.1f}ث ×{clipped}")
        rows.append(row)
    # مزامنة: بداية الكابشن مقابل أول طاقة كلام بعدها/قبلها
    sync = []
    for ev in caption_events:
        a = max(0, int((ev["start"] - 0.6) * sr)); b = int((ev["start"] + 0.8) * sr)
        seg = np.abs(x[a:b])
        if not len(seg):
            continue
        thr = max(0.02, float(np.max(seg)) * 0.18)
        idx = np.argmax(seg > thr)
        onset = (a + idx) / sr
        sync.append(round(ev["start"] - onset, 3))
    intended = " ".join(s["text"] for s in sentences)
    return {"per_sentence": rows, "flags": flags,
            "caption_sync_offset_s": sync,
            "caption_sync_median_abs_s": round(float(np.median(np.abs(sync))), 3) if sync else None,
            "retranscribe_WER_vs_intended": wer(intended, asr_text) if asr_text else None,
            "human_listening": "لم يحدث — بوابة بشرية محجوبة حتى مراجعة المستخدم",
            "limits": "SNR/طاقة/WER بدائل قياس لا أذن؛ لا تحكم على طبيعية الأداء ولا إزعاج المؤثر"}

# ============================================================ الخام الأصعب
# (اسم، بداية مصدر، نهاية/مدة صمت، كسب، فيديو، نص، حكم مرجعي)
SEGMENTS = [
    ("صمت + نقرة ذروة", None, 1.00, 0, "متحرك", "", "قص"),
    ("محاولة ناقصة + سواد", 0.00, 1.45, 0, "سواد", "سمعت طرق على", "قص"),
    ("صمت", None, 0.60, 0, "متحرك", "", "قص"),
    ("محاولة أولى معادة", 3.30, 6.30, 0, "متحرك", "سمعت طرقة على الباب في نص الليل", "قص"),
    ("صمت", None, 0.60, 0, "متحرك", "", "قص"),
    ("محاولة أخيرة خافتة + ضجيج + جرافيك سفلي", 3.30, 6.30, -7, "جرافيك",
     "سمعت طرقة على الباب في نص الليل", "إبقاء"),
    ("صمت طويل", None, 3.00, 0, "متحرك", "", "قص الفائض"),
    ("تعثر كلمة كنت", 6.50, 7.10, 0, "متحرك", "كنت", "قص"),
    ("صمت + طرقة ذروة عابرة", None, 0.70, 0, "متحرك", "", "إبقاء نَفَس بلا ذروة"),
    ("جملة + تجميد مُبقى", 6.50, 9.10, 0, "تجميد", "كنت خايف افتح الباب", "إبقاء"),
    ("صمت", None, 0.60, 0, "متحرك", "", "إبقاء نَفَس"),
    ("تعثر عبارة", 9.38, 10.86, 0, "متحرك", "وبعدها سمعت", "قص"),
    ("صمت", None, 0.50, 0, "متحرك", "", "قص"),
    ("جملة + سواد مُبقى + همهمة", 9.38, 13.30, 0, "سواد",
     "وبعدها سمعت صوت يناديني من ورا الباب", "إبقاء"),
    ("صمت", None, 0.70, 0, "متحرك", "", "إبقاء نَفَس"),
    ("لازمة همس -20 + B-roll سفلي", 6.50, 9.10, -20, "broll",
     "كنت خايف افتح الباب", "إبقاء لازمة"),
    ("صمت", None, 0.50, 0, "متحرك", "", "إبقاء نَفَس"),
    ("ختام عالٍ +12", 10.80, 13.30, 12, "متحرك", "صوت يناديني من ورا الباب", "إبقاء"),
    ("صمت نهاية", None, 2.00, 0, "متحرك", "", "قص"),
]

def build_raw(out):
    manifest, t = [], 0.0
    for name, a, b, gain, vid, text, verdict in SEGMENTS:
        d = b if a is None else round(b - a, 3)
        manifest.append({"المقطع": name, "بداية": round(t, 3), "نهاية": round(t + d, 3),
                         "مدة": d, "مصدر": [a, b] if a is not None else None,
                         "كسب_dB": gain, "فيديو": vid, "النص_المقصود": text,
                         "الحكم_المرجعي": verdict})
        t += d
    fc, la, lv = [], [], []
    for i, (name, a, b, gain, vid, text, verdict) in enumerate(SEGMENTS):
        d = manifest[i]["مدة"]
        if a is None:
            fc.append(f"anullsrc=r=48000:cl=mono,atrim=0:{d},asetpts=PTS-STARTPTS[a{i}]")
        else:
            vol = f"volume={gain}dB," if gain else ""
            lim = "alimiter=limit=0.95:level=false," if gain > 0 else ""
            fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,{vol}{lim}aresample=48000[a{i}]")
        base = {"سواد": "color=c=black:s=720x1280:r=24",
                "تجميد": "color=c=0x1a2433:s=720x1280:r=24,drawgrid=w=90:h=90:t=2:c=0x3a4a63",
                "جرافيك": "testsrc2=s=720x1280:r=24,drawbox=x=40:y=920:w=640:h=210:c=0x7a1020:t=fill",
                "broll": "testsrc2=s=720x1280:r=24,drawbox=x=40:y=930:w=640:h=200:c=0x104a6a:t=fill",
                }.get(vid, "testsrc2=s=720x1280:r=24")
        fc.append(f"{base},trim=0:{d},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
        la.append(f"[a{i}]"); lv.append(f"[v{i}]")
    n = len(SEGMENTS)
    fc.append("".join(la) + f"concat=n={n}:v=0:a=1[acat]")
    fc.append("".join(lv) + f"concat=n={n}:v=1:a=0[vcat]")
    keep, hum = manifest[5], manifest[13]
    fc.append(f"anoisesrc=color=pink:r=48000:a=0.5,atrim=0:{keep['مدة']},volume=-34dB,"
              f"adelay={int(keep['بداية']*1000)}[pink]")
    fc.append(f"sine=frequency=50:r=48000,atrim=0:{hum['مدة']},volume=-30dB,"
              f"adelay={int(hum['بداية']*1000)}[hum]")
    # نقرات ذروة قصيرة جدًا: ترفع الذروة ولا ترفع LUFS (فخ التطبيع)
    for j, at in enumerate((0.45, manifest[8]["بداية"] + 0.30)):
        fc.append(f"anoisesrc=color=white:r=48000:a=0.95,atrim=0:0.012,volume=-1dB,"
                  f"adelay={int(at*1000)}[spike{j}]")
    fc.append("[acat][pink][hum][spike0][spike1]amix=inputs=5:duration=first:normalize=0[aout]")
    run(["ffmpeg", "-y", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc),
         "-map", "[vcat]", "-map", "[aout]", "-t", str(round(t, 3)),
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "48000", out])
    man = {"الملف": out, "المدة": round(t, 3), "المقاطع": manifest,
           "عوائق_كابشن_خام": [
               {"name": "جرافيك سفلي", "start": manifest[5]["بداية"],
                "end": manifest[5]["نهاية"], "box": [40, 920, 640, 210]},
               {"name": "B-roll سفلي", "start": manifest[15]["بداية"],
                "end": manifest[15]["نهاية"], "box": [40, 930, 640, 200]}],
           "ملاحظة": "خام مركب تدريبي أصعب؛ ليس راويًا حقيقيًا ولا وجهًا"}
    dump("بيان-الخام-الأصعب.json", man)
    return man

if __name__ == "__main__":
    print("وحدة إصلاحات ج — شغّل تشغيل-ج.py")
