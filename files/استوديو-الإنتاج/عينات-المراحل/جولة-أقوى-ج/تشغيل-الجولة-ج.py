#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
جولة أقوى ج — تدريب الإيجنت المحرر على خام مركب أصعب وتقييمه بالبيان المرجعي.
يُشغَّل ببيئة asr-venv (faster-whisper). لا نشر، لا مدفوع، لا ثري دي.
الخام مركب من عينة الكلام العربية الموقوتة (خام-كلام.mp3) بقطع معلومة الحدود:
محاولة ناقصة، محاولة معادة، تعثر كلمة، تعثر عبارة، لازمة بعيدة (فخ لا تُقص)،
صمت بداية/طويل/نهاية، ضجيج وردي تحت كلام + دفقة ضجيج داخل صمت، جملة خافتة
-15dB، جملة عالية +8dB، سواد مزروع داخل منطقة قص، تجميد صحيح الزرع (إطار
ثابت حرفيًا) داخل منطقة إبقاء.
ثم: تفريغ + قاموس، اقتراح قص، كابشن ASS، تنظيف صوت + تطبيع، رندر، proof
للخام والنهائي، مقارنة رقمية بالبيان، وبطاقة تقييم لكل دور + تغطية قائمتي
العشرين بندًا بندًا.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
FONTS = os.path.join(os.path.dirname(STUDIO), "مكتبة-ملحقات-Story-Nox",
                     "04-النصوص-والفونتات", "Cairo")
sys.path.insert(0, STUDIO)
import audio as audiomod          # noqa: E402
import proof as proofmod          # noqa: E402
_spec = importlib.util.spec_from_file_location(
    "tc", os.path.join(STUDIO, "تفريغ-وقص.py"))
tc = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(tc)


def run(cmd, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1500:])
    return r


# ------------------------------------------------------------ بناء الخام
# (النوع, بداية_المصدر, نهاية_المصدر/المدة, كسب_dB, فيديو, النص_المقصود, الحكم)
SEGMENTS = [
    ("صمت بداية + دفقة ضجيج", None, 1.40, 0, "متحرك", "", "قص الفائض"),
    ("محاولة ناقصة", 0.00, 1.45, 0, "سواد", "سمعت طرق على", "قص"),
    ("صمت", None, 0.60, 0, "سواد", "", "قص"),
    ("محاولة أولى معادة", 0.00, 3.10, 0, "متحرك",
     "سمعت طرقة على الباب في نص الليل", "قص"),
    ("صمت", None, 0.50, 0, "متحرك", "", "إبقاء نَفَس"),
    ("محاولة أخيرة + ضجيج وردي", 3.30, 6.30, 0, "متحرك",
     "سمعت طرقة على الباب في نص الليل", "إبقاء"),
    ("صمت طويل", None, 2.40, 0, "متحرك", "", "قص الفائض"),
    ("تعثر كلمة", 6.50, 7.10, 0, "متحرك", "كنت", "قص"),
    ("جملة بعد التعثر", 6.50, 9.10, 0, "متحرك",
     "كنت خايف افتح الباب", "إبقاء"),
    ("صمت", None, 0.50, 0, "متحرك", "", "إبقاء نَفَس"),
    ("تعثر عبارة", 9.38, 10.86, 0, "متحرك", "وبعدها سمعت", "قص"),
    ("جملة بعد تعثر العبارة", 9.38, 13.30, 0, "متحرك",
     "وبعدها سمعت صوت يناديني من ورا الباب", "إبقاء"),
    ("صمت", None, 0.70, 0, "متحرك", "", "قص الفائض"),
    ("لازمة خافتة -15dB + تجميد", 6.50, 9.10, -15, "تجميد",
     "كنت خايف افتح الباب", "إبقاء (لازمة، لا تُقص)"),
    ("صمت", None, 0.50, 0, "متحرك", "", "إبقاء نَفَس"),
    ("ختام عالٍ +8dB", 10.80, 13.30, 8, "متحرك",
     "صوت يناديني من ورا الباب", "إبقاء"),
    ("صمت نهاية", None, 1.80, 0, "متحرك", "", "قص الفائض"),
]


def build_raw(out):
    manifest, t = [], 0.0
    for name, a, b, gain, vid, text, verdict in SEGMENTS:
        dur = b if a is None else round(b - a, 3)
        manifest.append({"المقطع": name, "بداية": round(t, 3),
                         "نهاية": round(t + dur, 3), "مدة": dur,
                         "مصدر": [a, b] if a is not None else None,
                         "كسب_dB": gain, "فيديو": vid, "النص_المقصود": text,
                         "الحكم_المرجعي": verdict})
        t += dur
    total = round(t, 3)
    fc, labels_a, labels_v = [], [], []
    for i, (name, a, b, gain, vid, text, verdict) in enumerate(SEGMENTS):
        dur = manifest[i]["مدة"]
        if a is None:
            fc.append(f"anullsrc=r=48000:cl=mono,atrim=0:{dur},"
                      f"asetpts=PTS-STARTPTS[a{i}]")
        else:
            vol = f"volume={gain}dB," if gain else ""
            lim = "alimiter=limit=0.95:level=false," if gain > 0 else ""
            fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,{vol}{lim}"
                      f"aresample=48000[a{i}]")
        if vid == "سواد":
            base = "color=c=black:s=720x1280:r=24"
        elif vid == "تجميد":   # إطار ثابت حرفيًا: شبكة بلا أي حركة
            base = ("color=c=0x1a2433:s=720x1280:r=24,"
                    "drawgrid=w=90:h=90:t=2:c=0x3a4a63,"
                    "drawbox=x=260:y=520:w=200:h=200:c=0xe86a10:t=fill")
        else:                  # متحرك فعلًا: testsrc2 (drawbox بلا eval=frame
            base = "testsrc2=s=720x1280:r=24"  # ثابت رغم تعبير t — درس الجولة)
        fc.append(f"{base},trim=0:{dur},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
        labels_a.append(f"[a{i}]"); labels_v.append(f"[v{i}]")
    n = len(SEGMENTS)
    fc.append("".join(labels_a) + f"concat=n={n}:v=0:a=1[acat]")
    fc.append("".join(labels_v) + f"concat=n={n}:v=1:a=0[vcat]")
    # ضجيج: وردي تحت المحاولة الأخيرة، ودفقة بيضاء داخل صمت البداية
    keep_seg = manifest[5]
    fc.append(f"anoisesrc=color=pink:r=48000:a=0.5,atrim=0:{keep_seg['مدة']},"
              f"volume=-40dB,adelay={int(keep_seg['بداية']*1000)}|"
              f"{int(keep_seg['بداية']*1000)}[pink]")
    fc.append("anoisesrc=color=white:r=48000:a=0.5,atrim=0:0.25,"
              "volume=-22dB,adelay=600|600[burst]")
    fc.append("[acat][pink][burst]amix=inputs=3:duration=first:normalize=0[aout]")
    run(["ffmpeg", "-y", "-v", "error", "-i", SRC,
         "-filter_complex", ";".join(fc), "-map", "[vcat]", "-map", "[aout]",
         "-t", str(total), "-c:v", "libx264", "-preset", "veryfast",
         "-c:a", "aac", "-ar", "48000", out])
    black = [manifest[1]["بداية"], manifest[2]["نهاية"]]
    freeze = [manifest[13]["بداية"], manifest[13]["نهاية"]]
    return {"الملف": out, "المدة": total, "المقاطع": manifest,
            "سواد_مزروع": black, "تجميد_مزروع": freeze,
            "ملاحظة": "خام مركب للتدريب من عينة كلام موقوتة؛ ليس قصة راوٍ حقيقية"}


# ------------------------------------------------------------ مقاييس المقارنة
def overlap(a, b, c, d):
    return max(0.0, min(b, d) - max(a, c))


def wer(ref, hyp):
    r, h = tc.norm(ref).split(), tc.norm(hyp).split()
    dp = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        prev, dp[0] = dp[0], i
        for j, hw in enumerate(h, 1):
            cur = dp[j]
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + (rw != hw))
            prev = cur
    return round(dp[len(h)] / max(1, len(r)), 3), len(r), len(h)


def seg_rms_db(path, a, b):
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(a), "-to", str(b),
                        "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else None


def main():
    os.makedirs(HERE, exist_ok=True)
    raw = os.path.join(HERE, "خام-أقوى-ج.mp4")
    reuse = "--reuse" in sys.argv
    manifest = (read_json(os.path.join(HERE, "بيان-الخام-المرجعي.json"))
                if reuse and "--rebuild-raw" not in sys.argv
                else build_raw(raw))
    json.dump(manifest, open(os.path.join(HERE, "بيان-الخام-المرجعي.json"),
                             "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    total = tc.duration(raw)
    print(f"الخام: {total:.2f}ث")

    # 1) تفريغ + قاموس
    result = (read_json(os.path.join(HERE, "تفريغ-الخام.json")) if reuse
              else tc.apply_glossary(tc.transcribe(raw)))
    json.dump(result, open(os.path.join(HERE, "تفريغ-الخام.json"), "w",
                           encoding="utf-8"), ensure_ascii=False, indent=1)
    sentences = result["sentences"]
    intended = " ".join(s["النص_المقصود"] for s in manifest["المقاطع"]
                        if s["النص_المقصود"])
    heard = " ".join(s["text"] for s in sentences)
    w, nr, nh = wer(intended, heard)
    print(f"تفريغ: {len(sentences)} جملة، WER={w} ({nh}/{nr} كلمة)")

    # 2) اقتراح قص + مديات إبقاء
    proposals = (read_json(os.path.join(HERE, "اقتراحات-القص.json")) if reuse
                 else tc.detect(sentences, total))
    json.dump(proposals, open(os.path.join(HERE, "اقتراحات-القص.json"), "w",
                              encoding="utf-8"), ensure_ascii=False, indent=1)
    keeps = tc.keep_ranges(total, proposals)
    approved = [p for p in proposals if p["confidence"] >= 0.82]
    print(f"اقتراحات: {len(proposals)} (معتمدة {len(approved)})، إبقاء {keeps}")

    # مقارنة القص بالمرجع
    cut_targets = [s for s in manifest["المقاطع"]
                   if s["الحكم_المرجعي"].startswith("قص") and s["النص_المقصود"]]
    keep_speech = [s for s in manifest["المقاطع"]
                   if s["الحكم_المرجعي"].startswith("إبقاء") and s["النص_المقصود"]]
    cut_cov = []
    for s in cut_targets:
        cov = sum(overlap(s["بداية"], s["نهاية"], p["start"], p["end"])
                  for p in approved)
        cut_cov.append({"المقطع": s["المقطع"],
                        "تغطية_القص": round(min(1.0, cov / s["مدة"]), 3)})
    false_cut = round(sum(overlap(s["بداية"], s["نهاية"], p["start"], p["end"])
                          for s in keep_speech for p in approved), 3)
    silence_targets = [s for s in manifest["المقاطع"]
                       if "صمت" in s["المقطع"] and s["مدة"] >= 1.4]
    sil_cov = []
    for s in silence_targets:
        cov = sum(overlap(s["بداية"], s["نهاية"], p["start"], p["end"])
                  for p in approved)
        sil_cov.append({"المقطع": s["المقطع"], "مدة": s["مدة"],
                        "مقصوص_منه": round(cov, 2)})

    # 3) كابشن
    ass = os.path.join(HERE, "كابشن.ass")
    events = tc.build_ass(sentences, keeps, ass, width=720, height=1280)
    ass_lines = [ln for ln in open(ass, encoding="utf-8")
                 if ln.startswith("Dialogue:")]
    print(f"كابشن: {events} حدث")

    # 4) رندر القص + الكابشن + تنظيف صوت، ثم تطبيع بمرورين
    expr = "+".join(f"between(t,{a},{b})" for a, b in keeps)
    new_total = round(sum(b - a for a, b in keeps), 3)
    mid = os.path.join(HERE, "بعد-القص-والكابشن.mp4")
    fc = (f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB,"
          f"ass='كابشن.ass':fontsdir='{FONTS}'[v];"
          f"[0:a]aselect='{expr}',asetpts=N/SR/TB,"
          f"{audiomod.clean_voice_filter()}[a]")
    if not reuse or "--rerender" in sys.argv:
        run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-filter_complex", fc,
            "-map", "[v]", "-map", "[a]", "-t", str(new_total),
            "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
            "-ar", "48000", mid], cwd=HERE)
    final = os.path.join(HERE, "نهائي-جولة-أقوى-ج.mp4")
    norm = (audiomod._summary(audiomod.measure_loudness(final))
            if reuse and "--rerender" not in sys.argv
            else audiomod.normalize_loudness(mid, final))
    print(f"نهائي: {tc.duration(final):.2f}ث (متوقع {new_total}) تطبيع {norm}")

    # 5) proof للخام والنهائي
    expect = {"width": 720, "height": 1280, "fps": 24}
    proof_raw = proofmod.proof(raw, outdir=HERE, expect=expect)
    proof_fin = proofmod.proof(final, outdir=HERE, expect=expect)
    print(f"proof خام: {proof_raw['verdict']} {proof_raw['درجة_من_10']} "
          f"سواد {proof_raw['فترات_السواد']} تجميد {proof_raw['فترات_التجميد']}")
    print(f"proof نهائي: {proof_fin['verdict']} {proof_fin['درجة_من_10']} "
          f"سواد {proof_fin['فترات_السواد']} تجميد {proof_fin['فترات_التجميد']} "
          f"علو {proof_fin['علو']}")

    # مستويات الخافت/العالي قبل وبعد (بالتوقيت المُعاد)
    quiet, loud = manifest["المقاطع"][13], manifest["المقاطع"][15]
    levels = {}
    for label, s in (("خافتة", quiet), ("عالية", loud)):
        qa, qb = tc.remap_time(s["بداية"] + 0.3, keeps), \
            tc.remap_time(s["نهاية"] - 0.3, keeps)
        levels[label] = {
            "خام_RMS_dB": seg_rms_db(raw, s["بداية"] + 0.3, s["نهاية"] - 0.3),
            "نهائي_RMS_dB": seg_rms_db(final, qa, qb) if qa and qb else None}

    report = {
        "مدة_الخام": round(total, 2), "مدة_النهائي": round(tc.duration(final), 2),
        "مدة_متوقعة_من_الإبقاء": new_total,
        "تفريغ": {"جمل": len(sentences), "WER": w, "كلمات_مرجعية": nr,
                  "كلمات_مسموعة": nh,
                  "نص_مسموع": heard,
                  "منخفضة_الثقة": len(result["glossary"]["low_confidence_words"]),
                  "تصحيحات_قاموس": result["glossary"]["corrections_count"]},
        "قص": {"اقتراحات": len(proposals), "معتمدة": len(approved),
               "تغطية_أهداف_القص": cut_cov, "قص_كاذب_من_كلام_مُبقى_ثانية": false_cut,
               "صمت": sil_cov, "مديات_إبقاء": keeps},
        "كابشن": {"أحداث": events, "أسطر_ASS": len(ass_lines)},
        "صوت": {"تطبيع": norm, "مستويات": levels},
        "proof_خام": {k: proof_raw[k] for k in
                      ("verdict", "درجة_من_10", "فترات_السواد", "فترات_التجميد",
                       "فترات_الصمت", "أطول_صمت_ثانية", "علو", "أسباب_الفشل",
                       "تحذيرات")},
        "proof_نهائي": {k: proof_fin[k] for k in
                        ("verdict", "درجة_من_10", "فترات_السواد", "فترات_التجميد",
                         "فترات_الصمت", "أطول_صمت_ثانية", "علو", "أسباب_الفشل",
                         "تحذيرات")},
        "مزروع": {"سواد": manifest["سواد_مزروع"],
                  "تجميد": manifest["تجميد_مزروع"]},
    }
    json.dump(report, open(os.path.join(HERE, "تقرير-المقارنة-بالمرجع.json"),
                           "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
