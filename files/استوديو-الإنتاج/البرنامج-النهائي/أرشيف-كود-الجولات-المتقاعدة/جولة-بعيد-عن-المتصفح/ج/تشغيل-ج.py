#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تشغيل مسار ج كاملًا: خام أصعب -> تفريغ محلي -> قص -> كابشن طبقي ->
صوت LUFS/ذروة -> ماستر بلا كابشن + نسخة بكابشن + جانبي -> proof ->
سماع بديل + حزمة بشرية -> بطاقة أدوار ولا تراجع."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("fix", os.path.join(HERE, "إصلاحات-ج.py"))
F = importlib.util.module_from_spec(spec); sys.modules["fix"] = F; spec.loader.exec_module(F)
run, dump = F.run, F.dump
S, HUMAN = F.SAMPLES, F.HUMAN
os.makedirs(S, exist_ok=True); os.makedirs(HUMAN, exist_ok=True)
ASR_PY = os.path.expanduser("~/workspace/tools/asr-venv/bin/python")

def asr(path, out_json):
    if os.path.exists(out_json):
        return read_json(out_json)
    wav = out_json + ".wav"
    run(["ffmpeg","-y","-v","error","-i",path,"-vn","-ac","1","-ar","16000",wav])
    path = wav
    code = ("import json,sys,wave,numpy as np;from faster_whisper import WhisperModel;"
            "w=wave.open(sys.argv[1]);a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768;"
            "m=WhisperModel('small',device='cpu',compute_type='int8');"
            "segs,info=m.transcribe(a,language='ar',word_timestamps=True,beam_size=1,vad_filter=True,condition_on_previous_text=False);"
            "out={'language':info.language,'sentences':[{'start':round(s.start,3),"
            "'end':round(s.end,3),'text':s.text.strip(),'words':[{'word':w.word.strip(),"
            "'start':round(w.start,3),'end':round(w.end,3),'prob':round(w.probability,3)} "
            "for w in (s.words or [])]} for s in segs]};"
            "json.dump(out,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=1)")
    run([ASR_PY, "-c", code, path, out_json])
    return read_json(out_json)

def sim(a, b):
    A, B = set(F.norm_words(a)), set(F.norm_words(b))
    return len(A & B) / max(1, len(A | B))

def propose_keeps(sentences):
    drop, reasons = {}, {}
    for i, s in enumerate(sentences):
        words = F.norm_words(s["text"])
        for j in range(i + 1, min(len(sentences), i + 2)):
            nxt = sentences[j]
            if sim(s["text"], nxt["text"]) >= 0.8 and len(words) >= 4:
                drop[i] = "محاولة معادة: تُبقى الأخيرة"; break
            if len(words) <= 4 and F.norm_words(nxt["text"])[:len(words)] == words:
                drop[i] = "محاولة ناقصة/تعثر: جزء من الجملة التالية"; break
    keeps = []
    for i, s in enumerate(sentences):
        if i in drop:
            reasons[s["text"]] = drop[i]; continue
        keeps.append({"start": max(0, s["start"] - 0.12), "end": s["end"] + 0.38,
                      "text": s["text"], "words": s["words"]})
    # منع تداخل التمديد مع كلام محذوف تالٍ
    for k in keeps:
        for i, s in enumerate(sentences):
            if i in drop and k["start"] < s["start"] < k["end"]:
                k["end"] = min(k["end"], s["start"] - 0.05)
    return keeps, reasons

def map_time(t, keeps):
    acc = 0.0
    for k in keeps:
        if k["start"] <= t <= k["end"]:
            return acc + (t - k["start"])
        acc += k["end"] - k["start"]
    return None

def map_interval(a, b, keeps):
    out, acc = [], 0.0
    for k in keeps:
        lo, hi = max(a, k["start"]), min(b, k["end"])
        if hi > lo:
            out.append([round(acc + lo - k["start"], 3), round(acc + hi - k["start"], 3)])
        acc += k["end"] - k["start"]
    return out


def speech_intervals(path, total_dur):
    r = run(["ffmpeg", "-i", path, "-af", "silencedetect=noise=-38dB:d=0.35",
             "-f", "null", "-"], check=False)
    import re as _re
    sil, start = [], None
    for line in r.stderr.splitlines():
        m = _re.search(r"silence_start: ([0-9.]+)", line)
        if m: start = float(m.group(1))
        m = _re.search(r"silence_end: ([0-9.]+)", line)
        if m and start is not None:
            sil.append((start, float(m.group(1)))); start = None
    if start is not None: sil.append((start, total_dur))
    out, cur = [], 0.0
    for a, b in sil:
        if a - cur >= 0.28: out.append((round(cur,3), round(a,3)))
        cur = max(cur, b)
    if total_dur - cur >= 0.28: out.append((round(cur,3), round(total_dur,3)))
    return out

def fingerprint(x, sr, a, b, frames=48):
    import numpy as np
    seg = x[int(a*sr):int(b*sr)]
    if len(seg) < 2048: seg = np.pad(seg, (0, 2048-len(seg)))
    hop = max(1, len(seg)//frames); feats = []
    for i in range(frames):
        chunk = seg[i*hop:i*hop+1024]
        if len(chunk) < 1024: chunk = np.pad(chunk, (0, 1024-len(chunk)))
        mag = np.log1p(np.abs(np.fft.rfft(chunk*np.hanning(1024))))
        feats.append([mag[j*16:(j+1)*16].mean() for j in range(24)])
    v = np.array(feats).flatten(); v = v - v.mean()
    return v / (np.linalg.norm(v) + 1e-9)

def utterance_keeps(raw, tr, total_dur):
    """قرار القص على فترات طاقة حقيقية لا توقيت ASR المنزلق؛
    تكرار المحاولة يُكشف بصمة صوتية حتى لو فات التفريغ."""
    import numpy as np
    x, sr = F.pcm(raw, sr=16000)
    words = [w for s in tr["sentences"] for w in s["words"]]
    utts = []
    for a, b in speech_intervals(raw, total_dur):
        txt = " ".join(w["word"] for w in words if a <= (w["start"]+w["end"])/2 <= b)
        utts.append({"start": a, "end": b, "text": txt.strip(" ."),
                     "fp": fingerprint(x, sr, a, b)})
    drop = {}
    for i in range(len(utts)-1):
        u, v = utts[i], utts[i+1]
        audio_sim = float(np.dot(u["fp"], v["fp"]))
        u["sim_next"] = round(audio_sim, 3)
        uw, vw = F.norm_words(u["text"]), F.norm_words(v["text"])
        if audio_sim >= 0.80:
            drop[i] = f"محاولة معادة بصمة صوتية {audio_sim:.2f}: تُبقى الأخيرة"
            if not v["text"]: v["text"] = u["text"]
        elif uw and len(uw) <= 2 and len(set(uw) & set(vw)) >= max(1, len(uw)-1) and (u["end"]-u["start"]) < 0.6*(v["end"]-v["start"]):
            drop[i] = "محاولة ناقصة/تعثر قصير: كلماته داخل الجملة التالية"
        elif uw and len(uw) <= 4 and vw[:len(uw)] == uw:
            drop[i] = "محاولة ناقصة/تعثر: بداية الجملة التالية"
        elif (u["end"]-u["start"]) < 0.9:
            pref = fingerprint(x, sr, v["start"], v["start"]+(u["end"]-u["start"]))
            ps = float(np.dot(u["fp"], pref))
            u["prefix_sim_next"] = round(ps, 3)
            if ps >= 0.72:
                drop[i] = f"تعثر قصير يطابق بداية التالية صوتيًا {ps:.2f}"
    keeps, reasons = [], {}
    for i, u in enumerate(utts):
        if i in drop:
            reasons[f"{u['start']:.2f}-{u['end']:.2f} {u['text']}"] = drop[i]; continue
        text = u["text"] or "كلام بلا تفريغ — مراجعة بشرية"
        ws, t = [], u["start"]
        toks = text.split()
        span = (u["end"]-u["start"]) / max(1, sum(len(tok)+1 for tok in toks))
        for tok in toks:
            d = span*(len(tok)+1)
            ws.append({"word": tok, "start": round(t,3), "end": round(t+d,3)})
            t += d
        keeps.append({"start": max(0, u["start"]-0.10), "end": u["end"]+0.32,
                      "text": text, "words": ws})
    for k in keeps:
        for i, u in enumerate(utts):
            if i in drop and k["start"] < u["start"] < k["end"]:
                k["end"] = min(k["end"], u["start"]-0.05)
    meta = [{kk: vv for kk, vv in u.items() if kk != "fp"} for u in utts]
    return keeps, reasons, meta

def main():
    raw = os.path.join(S, "خام-أصعب-جديد.mp4")
    man = F.build_raw(raw)
    print("خام", man["المدة"], flush=True)
    tr = asr(raw, os.path.join(HERE, "تفريغ-الخام.json"))
    print("جمل ASR", len(tr["sentences"]), [s["text"] for s in tr["sentences"]], flush=True)
    keeps, drop_reasons, utterances = utterance_keeps(raw, tr, man['المدة'])
    total = sum(k["end"] - k["start"] for k in keeps)
    print("إبقاء", len(keeps), round(total, 2), drop_reasons, flush=True)

    # تقييم القص مقابل البيان المرجعي (للقياس فقط، لا للقرار)
    def frac(verdict_word):
        tot = cut = 0.0
        for m in man["المقاطع"]:
            if verdict_word in m["الحكم_المرجعي"] and m["النص_المقصود"]:
                tot += m["مدة"]
                kept = sum(max(0, min(m["نهاية"], k["end"]) - max(m["بداية"], k["start"]))
                           for k in keeps)
                cut += m["مدة"] - kept
        return round(cut / tot, 3) if tot else None
    cut_eval = {"قص_المحاولات_المعادة_والناقصة": frac("قص"),
                "إبقاء_المقصود": None}
    tot = kept_s = 0.0
    for m in man["المقاطع"]:
        if m["الحكم_المرجعي"].startswith("إبقاء") and m["النص_المقصود"]:
            tot += m["مدة"]
            kept_s += sum(max(0, min(m["نهاية"], k["end"]) - max(m["بداية"], k["start"]))
                          for k in keeps)
    cut_eval["إبقاء_المقصود"] = round(kept_s / tot, 3) if tot else None

    # ---- رندر الماستر بلا كابشن + تغطية سواد/تجميد مُبقيين
    fc, labels = [], []
    for i, k in enumerate(keeps):
        fc.append(f"[0:v]trim={k['start']:.3f}:{k['end']:.3f},setpts=PTS-STARTPTS,"
                  f"fps=24,format=yuv420p[v{i}]")
        fc.append(f"[0:a]atrim={k['start']:.3f}:{k['end']:.3f},asetpts=PTS-STARTPTS,"
                  f"aresample=48000[a{i}]")
        labels.append(i)
    fc.append("".join(f"[v{i}]" for i in labels) + f"concat=n={len(keeps)}:v=1:a=0[vcat]")
    fc.append("".join(f"[a{i}]" for i in labels) + f"concat=n={len(keeps)}:v=0:a=1[acat]")
    covers = []
    for m in man["المقاطع"]:
        if m["فيديو"] in ("سواد", "تجميد") and m["الحكم_المرجعي"].startswith("إبقاء"):
            covers += map_interval(m["بداية"], m["نهاية"], keeps)
    cur = "vcat"
    for i, (a, b) in enumerate(covers):
        fc.append(f"testsrc2=s=720x1280:r=24,eq=brightness=-0.12:saturation=0.55,"
                  f"trim=0:{total:.3f},setpts=PTS-STARTPTS[cov{i}]")
        fc.append(f"[{cur}][cov{i}]overlay=0:0:enable='between(t,{a},{b})'[vc{i}]")
        cur = f"vc{i}"
    edited_wav = os.path.join(S, "صوت-مقصوص-قبل-الإصلاح.wav")
    master_video = os.path.join(S, "ماستر-بلا-كابشن-فيديو.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-filter_complex", ";".join(fc),
         "-map", f"[{cur}]", "-map", "[acat]", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "19", "-c:a", "pcm_s16le", master_video.replace(".mp4", ".mkv")])
    run(["ffmpeg", "-y", "-v", "error", "-i", master_video.replace(".mp4", ".mkv"),
         "-vn", "-c:a", "pcm_s16le", edited_wav])

    # ---- تسوية لكل جملة + إزالة همهمة 50Hz
    import numpy as np
    notch = os.path.join(S, "صوت-بعد-الهمهمة.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", edited_wav, "-af",
         "bandreject=f=50:w=8,highpass=f=70", "-c:a", "pcm_s16le", notch])
    x, sr = F.pcm(notch)
    sentences_ed, acc = [], 0.0
    for k in keeps:
        d = k["end"] - k["start"]
        sentences_ed.append({"start": acc, "end": acc + d, "text": k["text"]})
        acc += d
    y = x.copy(); gains = []
    for s in sentences_ed:
        seg = x[int(s["start"] * sr):int(s["end"] * sr)]
        active = seg[np.abs(seg) > 0.01]
        rms = float(np.sqrt(np.mean(active ** 2))) if len(active) else 0.001
        gain_db = max(-10.0, min(14.0, -23.0 - 20 * math.log10(max(rms, 1e-9))))
        gains.append({"text": s["text"], "gain_dB": round(gain_db, 2)})
        a, b = int(s["start"] * sr), int(s["end"] * sr)
        fade = int(0.03 * sr)
        g = np.full(b - a, 10 ** (gain_db / 20), dtype=np.float32)
        if len(g) > 2 * fade:
            g[:fade] *= np.linspace(0.3, 1, fade); g[-fade:] *= np.linspace(1, 0.3, fade)
        y[a:b] = x[a:b] * g[:len(y[a:b])]
    leveled = os.path.join(S, "صوت-مسوّى-قبل-المحدد.wav")
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", "48000",
                        "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", leveled],
                       input=y.astype(np.float32).tobytes())
    assert p.returncode == 0
    fixed_wav = os.path.join(S, "صوت-نهائي-16LUFS.wav")
    lufs = F.fix_lufs_peak(leveled, fixed_wav, tp_max=-1.6)
    print("LUFS", lufs["before"], "->", lufs["after"], lufs["chosen"], flush=True)

    master = os.path.join(S, "ماستر-بلا-كابشن.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", master_video.replace(".mp4", ".mkv"),
         "-i", fixed_wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", master])

    # ---- كابشن طبقي: أحداث كلمات + عوائق على خط التحرير
    events = []
    for k in keeps:
        words = [w for w in k["words"] if w["word"]]
        for i in range(0, len(words), 3):
            grp = words[i:i + 3]
            a, b = map_time(grp[0]["start"], keeps), map_time(grp[-1]["end"], keeps)
            if a is None or b is None:
                continue
            events.append({"start": round(a, 3), "end": round(max(b, a + 0.45), 3),
                           "text": " ".join(w["word"] for w in grp)})
    if events:
        events[-1]["shock"] = True
    obstacles = [{"name": "وجه الراوي (منطقة محاكاة)", "start": 0, "end": total,
                  "box": [210, 300, 300, 360]}]
    for o in man["عوائق_كابشن_خام"]:
        for a, b in map_interval(o["start"], o["end"], keeps):
            obstacles.append({"name": o["name"], "start": a, "end": b, "box": o["box"]})
    placed = F.solve_caption(events, obstacles)
    import glob as _g3
    for _f in _g3.glob(os.path.join(S, "كابشن-طبقة", "*.png")): os.remove(_f)
    pngs = F.render_caption_pngs(placed, os.path.join(S, "كابشن-طبقة"))
    F.write_sidecars(placed, os.path.join(S, "كابشن-جانبي.ass"),
                     os.path.join(S, "كابشن-جانبي.srt"))
    captioned = os.path.join(S, "نهائي-بكابشن-طبقي.mp4")
    inputs, fc2 = [], []
    for pth in pngs:
        inputs += ["-loop", "1", "-i", pth]
    cur = "0:v"
    for i, ev in enumerate(placed):
        fc2.append(f"[{cur}][{i+1}:v]overlay={ev['box'][0]}:{ev['box'][1]}:"
                   f"enable='between(t,{ev['start']},{ev['end']})'[o{i}]")
        cur = f"o{i}"
    run(["ffmpeg", "-y", "-v", "error", "-i", master] + inputs +
        ["-filter_complex", ";".join(fc2), "-map", f"[{cur}]", "-map", "0:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-c:a", "copy",
         "-t", f"{total:.3f}", captioned])

    # برهان الإطفاء: فرق إطار ماستر/بكابشن خارج صندوق الكابشن ~0
    from PIL import Image
    import glob as _g2
    for _f in _g2.glob(os.path.join(S, "إطار-*.png")): os.remove(_f)
    diffs = []
    for ev in placed[::max(1, len(placed) // 4)][:4]:
        t = (ev["start"] + ev["end"]) / 2
        frames = []
        for src, tag in ((master, "m"), (captioned, "c")):
            fp = os.path.join(S, f"إطار-{tag}-{t:.1f}.png")
            run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src,
                 "-frames:v", "1", fp])
            frames.append(np.asarray(Image.open(fp).convert("RGB"), dtype=float))
        d = np.abs(frames[0] - frames[1]).mean(axis=2)
        mask = np.ones_like(d, dtype=bool)
        x0, y0, bw, bh = ev["box"]
        mask[max(0, y0-4):y0+bh+4, max(0, x0-4):x0+bw+4] = False
        diffs.append({"t": round(t, 2), "mean_diff_outside_caption": round(float(d[mask].mean()), 3),
                      "mean_diff_inside_caption": round(float(d[~mask].mean()), 3)})
    caption_rep = {"events": len(placed), "placed": placed, "obstacles": obstacles,
                   "moved_events": sum(e["moved_from_default"] for e in placed),
                   "total_overlap_px": sum(e["overlap_px"] for e in placed),
                   "toggle_proof_frame_diff": diffs,
                   "master_without_caption": master, "sidecars": ["كابشن-جانبي.ass", "كابشن-جانبي.srt"]}
    dump("تقرير-الكابشن-الطبقي.json", caption_rep)
    dump("تقرير-LUFS-والذروة.json", lufs)

    # ---- proof قبل/بعد الكابشن بالنظام القائم
    def proof_of(path):
        code = ("import sys,json;sys.path.insert(0,%r);import proof;"
                "print(json.dumps(proof.proof(%r,expect={'width':720,'height':1280,'fps':24}),"
                "ensure_ascii=False))" % (F.STUDIO, os.path.abspath(path)))
        r = run(["python3", "-c", code])
        return json.loads(r.stdout.strip().splitlines()[-1])
    proof_master, proof_cap = proof_of(master), proof_of(captioned)
    dump("proof-ماستر-بلا-كابشن.json", proof_master)
    dump("proof-نهائي-بكابشن.json", proof_cap)

    # ---- إعادة تفريغ النهائي + سماع بديل + حزمة بشرية
    tr2 = asr(captioned, os.path.join(HERE, "تفريغ-النهائي-للتحقق.json"))
    asr_text = " ".join(s["text"] for s in tr2["sentences"])
    proxy = F.proxy_listen(captioned, sentences_ed, placed, asr_text)
    dump("تقرير-السماع-البديل.json", proxy)
    import glob as _g
    for _f in _g.glob(os.path.join(HUMAN, "مراجعة-*.wav")): os.remove(_f)
    for i, s in enumerate(sentences_ed):
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(max(0, s["start"] - 0.2)),
             "-i", captioned, "-t", str(s["end"] - s["start"] + 0.4),
             "-c:a", "pcm_s16le", os.path.join(HUMAN, f"مراجعة-{i+1:02d}.wav")])
    run(["ffmpeg", "-y", "-v", "error", "-i", captioned, "-filter_complex",
         "showwavespic=s=1440x360:colors=0x66ccff", "-frames:v", "1",
         os.path.join(HUMAN, "موجة-الصوت.png")])
    run(["ffmpeg", "-y", "-v", "error", "-i", captioned, "-lavfi",
         "showspectrumpic=s=1440x512", "-frames:v", "1",
         os.path.join(HUMAN, "طيف-الصوت.png")])
    checklist = ["حزمة مراجعة بشرية — بوابة محجوبة حتى سماع المستخدم (لا ادعاء سماع آلي)",
                 "=" * 60]
    for i, s in enumerate(sentences_ed, 1):
        checklist.append(f"{i}. [{s['start']:.1f}-{s['end']:.1f}ث] {s['text']} "
                         f"— ملف مراجعة-{i:02d}.wav: طبيعية؟ كلمة مبتورة؟ مؤثر مزعج؟")
    checklist += ["", "أسئلة حسم: هل الهمس مفهوم؟ هل الختام العالي مريح؟ "
                  "هل الكابشن يغطي شيئًا مهمًا عند تحركه؟ فحص هاتف؟",
                  f"أعلام آلية: {proxy['flags'] or 'لا أعلام'}",
                  f"WER إعادة التفريغ: {proxy['retranscribe_WER_vs_intended']}"]
    open(os.path.join(HUMAN, "قائمة-المراجعة-البشرية.txt"), "w",
         encoding="utf-8").write("\n".join(checklist) + "\n")

    # كونتاكت
    for src, name in ((raw, "كونتاكت-الخام-الأصعب.jpg"), (captioned, "كونتاكت-النهائي.jpg")):
        d = F.dur(src)
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf",
             f"fps=8/{d:.2f},scale=180:320,tile=4x2", "-frames:v", "1",
             os.path.join(S, name)])

    # ---- بطاقة أدوار + لا تراجع مقابل 8.0
    baseline = {"agent_score": 8.0, "LUFS": -17.2, "TP": -1.62, "proof": 10.0,
                "caption_overlap": "غير مقاس/فوق كل شيء", "human_listening": "لا"}
    no_reg = {
        "LUFS_أقرب_للهدف": abs(lufs["after"]["LUFS"] + 16) < abs(baseline["LUFS"] + 16),
        "ذروة_آمنة": lufs["after"]["TP_dBTP"] <= -1.0,
        "proof_ماستر": proof_master.get("درجة_من_10"),
        "proof_بكابشن": proof_cap.get("درجة_من_10"),
        "تصادم_كابشن_px": caption_rep["total_overlap_px"],
        "قص": cut_eval}
    no_reg["pass"] = bool(no_reg["LUFS_أقرب_للهدف"] and no_reg["ذروة_آمنة"]
                          and proof_cap.get("verdict") == "pass"
                          and caption_rep["total_overlap_px"] == 0
                          and (cut_eval["إبقاء_المقصود"] or 0) >= 0.9)
    report = {"raw_duration": man["المدة"], "edited_duration": round(total, 2),
              "asr_sentences": tr["sentences"], "utterances": utterances, "dropped": drop_reasons,
              "keeps": [{k: v for k, v in kk.items() if k != "words"} for kk in keeps],
              "cut_eval": cut_eval, "sentence_gains": gains, "covers": covers,
              "lufs": {k: lufs[k] for k in ("before", "after", "chosen",
                       "naive_gain_dB", "naive_would_peak_dBTP", "pass")},
              "caption": {k: caption_rep[k] for k in
                          ("events", "moved_events", "total_overlap_px",
                           "toggle_proof_frame_diff")},
              "proof_master_score": proof_master.get("درجة_من_10"),
              "proof_captioned_score": proof_cap.get("درجة_من_10"),
              "proxy": proxy, "baseline_8": baseline, "no_regression": no_reg}
    dump("تقرير-التشغيل.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=1)[:4000])
    return report

if __name__ == "__main__":
    main()
