#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
جولة تالية ج — تدريب الإيجنت المحرر على خام أطول/أصعب (~3 دقائق) بعيوب
مزروعة موثقة في بيان مرجعي، ثم قياس كل دور برقم مقابل المرجع:
تفريغ ASR حقيقي (faster-whisper small محلي) + قاموس + كشف مكرر/صمت +
قص + كابشن متفرق + تنظيف/تطبيع صوت + تغطية سواد بـB-roll + proof مطوّرة.
بلا نشر، بلا ثري دي، بلا استهلاك مدفوع. الخام مركّب من عينة كلام عربية
حقيقية موجودة + B-roll مكتبة موثقة — ليس قصة راوٍ حقيقية.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
FILES = os.path.dirname(STUDIO)
LIB = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox")
SPEECH = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
BROLL = os.path.join(LIB, "03-الصور-وB-roll", "فيديو-B-roll",
                     "ممر-وميض-أضواء-عمودي_pexels-15365457.mp4")
DOOR = os.path.join(LIB, "03-الصور-وB-roll", "فيديو-B-roll",
                    "باب-رعب-يفتح-دخان_pexels-27239437.mp4")
VENV_PY = os.path.expanduser("~/workspace/tools/asr-venv/bin/python")
SENTS = [(0.0, 3.04, "سمعت طرق على الباب في نص الليل"),
         (3.328, 6.228, "سمعت طرقه على الباب في نص الليل"),
         (6.539, 9.059, "كنت خايف افتح الباب"),
         (9.42, 13.26, "وبعدها سمعت صوت يناديني من ورا الباب")]


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(STUDIO, fname))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[:4]}: {r.stderr[-800:]}")
    return r


def dur(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries",
                      "format=duration", "-of", "csv=p=0", path]).stdout)


# خطة الخام: (جملة, صمت بعدها, كسب dB, وسم) — retake = نسخة أولى تُحذف
PLAN = [
    (0, 0.6, 0, ""), (2, 1.2, 0, "retake"), (2, 0.5, 0, ""),
    (3, 2.8, 0, ""), (0, 0.4, -15, "هادئ"), (2, 1.0, 0, ""),
    (3, 4.5, 0, "retake"), (3, 0.7, 0, ""), (0, 1.5, 5, "عالٍ"),
    (2, 0.5, 0, ""), (3, 1.1, 0, ""), (0, 0.9, 0, "retake"),
    (1, 2.2, 0, ""), (2, 0.6, -15, "هادئ"), (3, 1.4, 0, ""),
    (0, 0.5, 0, ""), (2, 3.6, 0, ""), (3, 0.8, 0, ""),
    (0, 1.0, 0, ""), (2, 0.5, 0, "retake"), (2, 1.8, 0, ""),
    (3, 0.6, 5, "عالٍ"), (0, 1.3, 0, ""), (2, 0.7, 0, ""),
    (3, 5.0, 0, ""), (0, 0.5, -15, "هادئ"), (2, 1.0, 0, ""),
    (3, 0.9, 0, ""), (0, 2.0, 0, ""), (2, 0.6, 0, ""),
    (3, 1.2, 0, ""), (0, 0.8, 0, ""), (2, 1.6, 0, ""),
    (3, 0.7, 0, ""), (0, 1.1, 0, ""), (2, 0.5, 0, ""),
    (3, 2.4, 0, ""), (0, 0.6, 0, ""), (2, 1.0, 0, ""), (3, 0.4, 0, ""),
]


def build_raw(out):
    manifest, t = [], 0.0
    with tempfile.TemporaryDirectory() as td:
        parts = []
        for i, (si, gap, gain, tag) in enumerate(PLAN):
            a, b, text = SENTS[si]
            seg = os.path.join(td, f"s{i}.wav")
            run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-to", str(b),
                 "-i", SPEECH, "-af", f"volume={gain}dB,aresample=48000",
                 "-ac", "2", seg])
            sil = os.path.join(td, f"g{i}.wav")
            run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                 "-i", "anullsrc=r=48000:cl=stereo", "-t", str(gap), sil])
            parts += [seg, sil]
            manifest.append({"i": i, "جملة": si, "نص": text,
                             "بداية": round(t, 2), "نهاية": round(t + b - a, 2),
                             "صمت_بعدها": gap, "كسب_dB": gain, "وسم": tag})
            t += (b - a) + gap
        lst = os.path.join(td, "list.txt")
        open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        voice = os.path.join(td, "voice.wav")
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", lst, "-c:a", "pcm_s16le", voice])
        total = dur(voice)
        black = [round(total * 0.40, 2), round(total * 0.40 + 3.0, 2)]
        freeze = [round(total * 0.70, 2), round(total * 0.70 + 4.0, 2)]
        noise = [round(total * 0.33, 2), round(total * 0.47, 2)]
        # صوت: كلام + ضجيج وردي خفيف في نافذة موثقة
        fc_a = (f"[1:a]atrim=0:{total},volume=-34dB,"
                f"afade=t=in:st={noise[0]}:d=0.5,afade=t=out:st={noise[1]-0.5}:d=0.5,"
                f"adelay={int(noise[0]*1000)}|{int(noise[0]*1000)}[nz];"
                f"[0:a][nz]amix=inputs=2:duration=first:normalize=0[a]")
        # صورة: B-roll عمودي مكرر + سواد مزروع + تجميد (إطار ثابت فوقه)
        fc_v = (f"[2:v]scale=540:960:force_original_aspect_ratio=increase,"
                f"crop=540:960,fps=30,trim=duration={total},setpts=PTS-STARTPTS,"
                f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:"
                f"enable='between(t,{black[0]},{black[1]})'[base];"
                f"[2:v]scale=540:960:force_original_aspect_ratio=increase,"
                f"crop=540:960,fps=30,trim=start={freeze[0]}:duration=0.1,"
                f"setpts=PTS-STARTPTS,loop=loop=-1:size=3:start=0,"
                f"trim=duration={total},setpts=PTS-STARTPTS[still];"
                f"[base][still]overlay=0:0:enable='between(t,{freeze[0]},{freeze[1]})'[v]")
        run(["ffmpeg", "-y", "-v", "error", "-i", voice,
             "-f", "lavfi", "-i", "anoisesrc=color=pink:r=48000",
             "-stream_loop", "-1", "-i", BROLL,
             "-filter_complex", fc_a + ";" + fc_v,
             "-map", "[v]", "-map", "[a]", "-t", str(total),
             "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-ar", "48000", out])
    return {"مدة_الخام": round(total, 2), "جمل": manifest,
            "سواد_مزروع": black, "تجميد_مزروع": freeze, "ضجيج_مزروع": noise,
            "retakes_مزروعة": [m for m in manifest if m["وسم"] == "retake"]}


def wer(ref, hyp):
    r, h = ref.split(), hyp.split()
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1): d[i][0] = i
    for j in range(len(h) + 1): d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i-1][j] + 1, d[i][j-1] + 1,
                          d[i-1][j-1] + (r[i-1] != h[j-1]))
    return round(d[len(r)][len(h)] / max(1, len(r)), 3)


def main():
    t0 = time.time()
    proof_m = load("proof", "proof.py")
    tq = load("tq", "تفريغ-وقص.py")
    audio_m = load("audio", "audio.py")
    raw = os.path.join(HERE, "خام-صعب-طويل.mp4")
    man_p = os.path.join(HERE, "بيان-الخام-المرجعي.json")
    asr_p = os.path.join(HERE, "تفريغ-الخام-الصعب.json")
    reuse = "--reuse" in sys.argv and os.path.exists(raw) \
        and os.path.exists(man_p) and os.path.exists(asr_p)
    if reuse:  # إعادة تشغيل القص فأعلى دون إعادة بناء/تفريغ مكلفين
        man = read_json(man_p)
        asr = read_json(asr_p)
        proof_raw = read_json(os.path.join(
            HERE, "خام-صعب-طويل-proof.json"))
        print("reuse raw+asr", man["مدة_الخام"], flush=True)
    else:
        man = build_raw(raw)
        json.dump(man, open(man_p, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("raw", man["مدة_الخام"], "black", man["سواد_مزروع"],
              "freeze", man["تجميد_مزروع"], flush=True)
        proof_raw = proof_m.proof(raw, outdir=HERE)
        print("proof raw:", proof_raw["verdict"], proof_raw["درجة_من_10"],
              proof_raw["تحذيرات"], flush=True)
        # تفريغ حقيقي في بيئة ASR ثم قاموس اللهجة
        r = subprocess.run([VENV_PY, os.path.join(STUDIO, "تفريغ-وقص.py"),
                            "transcribe", raw], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-1200:])
        asr = json.loads(r.stdout[r.stdout.index("{"):])
        json.dump(asr, open(asr_p, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    sents = asr["sentences"]
    ref_text = tq.norm(" ".join(m["نص"] for m in man["جمل"]))
    hyp_text = tq.norm(" ".join(s["text"] for s in sents))
    w = wer(ref_text, hyp_text)
    print(f"ASR sentences={len(sents)} WER={w} glossary={asr.get('glossary')}",
          flush=True)

    total = man["مدة_الخام"]
    props = tq.detect(sents, total)
    keeps = tq.keep_ranges(total, props)
    json.dump(props, open(os.path.join(HERE, "اقتراحات-القص.json"), "w",
                          encoding="utf-8"), ensure_ascii=False, indent=1)
    dups = [p for p in props if p["type"] == "جملة مكررة"
            and p["confidence"] >= 0.82]
    planted = man["retakes_مزروعة"]
    def overlaps(p, m): return p["start"] < m["نهاية"] and p["end"] > m["بداية"]
    tp = sum(1 for m in planted if any(overlaps(p, m) for p in dups))
    fp = sum(1 for p in dups if not any(overlaps(p, m) for m in planted))
    print(f"proposals={len(props)} dups={len(dups)} planted={len(planted)} "
          f"tp={tp} fp={fp} keeps={len(keeps)}", flush=True)

    # قص بحسب مديات الإبقاء + تلوين خفيف + كابشن متفرق (كل رابعة جملة)
    cut = os.path.join(HERE, "بعد-القص.mp4")
    parts, labels = [], []
    for i, (a, b) in enumerate(keeps):
        parts.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    fc = (";".join(parts) + ";" + "".join(labels) +
          f"concat=n={len(keeps)}:v=1:a=1[vv][aa];"
          f"[vv]eq=brightness=-0.03:saturation=0.85,vignette=PI/5[v];"
          f"[aa]highpass=f=80,afftdn=nf=-25,"
          f"acompressor=threshold=-18dB:ratio=3[a]")
    if not (reuse and os.path.exists(cut)):
        run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-filter_complex", fc,
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset",
             "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", cut])
    key_sents = sents[::4]
    ass = os.path.join(HERE, "كابشن-متفرق.ass")
    events = tq.build_ass(key_sents, keeps, ass, width=540, height=960)
    withcap = os.path.join(HERE, "مع-كابشن.mp4")
    if not (reuse and os.path.exists(withcap)):
        run(["ffmpeg", "-y", "-v", "error", "-i", cut, "-vf",
             f"ass='{ass}':fontsdir='{os.path.join(LIB, '04-النصوص-والفونتات', 'Cairo')}'",
             "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
             "-c:a", "copy", withcap])

    # تغطية السواد المزروع بعد إعادة توقيته بـB-roll باب (نافذة علوية).
    # حدّ السواد قد يقع داخل صمت مقصوص: يُثبَّت لأقرب حد إبقاء لا يُترك None.
    def remap_clamped(t):
        v = tq.remap_time(t, keeps)
        if v is not None:
            return round(v, 2)
        acc = 0.0
        for a, b in keeps:
            if t < a:
                return round(acc, 2)
            acc += b - a
        return round(acc, 2)
    b0 = remap_clamped(man["سواد_مزروع"][0] + 0.1)
    b1 = remap_clamped(man["سواد_مزروع"][1] - 0.1)
    covered = withcap
    if b0 is not None and b1 is not None and b1 > b0:
        covered = os.path.join(HERE, "بعد-تغطية-السواد.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-i", withcap,
             "-stream_loop", "-1", "-i", DOOR, "-filter_complex",
             # سواد كامل الإطار يُستبدل كامل الإطار، لا نافذة علوية جزئية
             f"[1:v]scale=540:960:force_original_aspect_ratio=increase,"
             f"crop=540:960,fps=30,trim=duration={b1-b0:.2f},"
             f"setpts=PTS-STARTPTS+{b0:.2f}/TB,format=rgba,"
             f"fade=t=in:st={b0:.2f}:d=0.3:alpha=1,"
             f"fade=t=out:st={b1-0.3:.2f}:d=0.3:alpha=1[br];"
             f"[0:v][br]overlay=0:0:enable='between(t,{b0:.2f},{b1:.2f})'[v]",
             "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset",
             "veryfast", "-pix_fmt", "yuv420p", "-c:a", "copy", covered])
    final = os.path.join(HERE, "نهائي-تدريب-صعب.mp4")
    loud = audio_m.normalize_loudness(covered, final, target_lufs=-16.0)
    proof_final = proof_m.proof(final, outdir=HERE,
                                expect={"width": 540, "height": 960, "fps": 30})
    expected_keep = round(sum(b - a for a, b in keeps), 2)
    summary = {
        "خام": raw, "مدة_الخام": total, "جمل_مزروعة": len(man["جمل"]),
        "proof_الخام": {"verdict": proof_raw["verdict"],
                        "درجة": proof_raw["درجة_من_10"],
                        "سواد": proof_raw["فترات_السواد"],
                        "تجميد": proof_raw["فترات_التجميد"],
                        "أطول_صمت": proof_raw["أطول_صمت_ثانية"]},
        "تفريغ": {"جمل": len(sents), "WER": w,
                  "قاموس": asr.get("glossary")},
        "كشف_المكرر": {"مزروع": len(planted), "مكتشف_صحيح": tp,
                       "إنذار_كاذب": fp, "اقتراحات_كلية": len(props)},
        "قص": {"مديات_إبقاء": len(keeps), "مدة_متوقعة": expected_keep,
               "مدة_فعلية": round(dur(cut), 2)},
        "كابشن": {"جمل_مفتاحية": len(key_sents), "أحداث": events},
        "تغطية_سواد": [b0, b1], "علو_نهائي": loud,
        "proof_نهائي": {"verdict": proof_final["verdict"],
                        "درجة": proof_final["درجة_من_10"],
                        "تحذيرات": proof_final["تحذيرات"],
                        "أسباب_فشل": proof_final["أسباب_الفشل"],
                        "سواد_متبقٍ": proof_final["فترات_السواد"],
                        "تجميد_متبقٍ": proof_final["فترات_التجميد"],
                        "أطول_صمت": proof_final["أطول_صمت_ثانية"]},
        "نهائي": final, "زمن_التشغيل_ثانية": round(time.time() - t0, 1)}
    json.dump(summary, open(os.path.join(HERE, "ملخص-الجولة-ج.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
