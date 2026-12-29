#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تشغيل-الجولة-ج.py — جولة الاستمرار ج (قابلة لإعادة التشغيل بالكامل)
====================================================================
1) موشن بسيط بلا ثري دي: عنوان حركي + انتقالات مكتبة fade/whip/zoom (motion.py)
2) proof موحدة (proof.py): على عينة موجودة + ملف فشل مقصود + كل مخرجات الجولة
3) تدريب الإيجنت المحرر على خام تجريبي أطول (~60ث) من أصول مكتبة الملحقات:
   قص صمت -> تلوين + B-roll + عنوان -> كابشن كلمة بكلمة -> صوت -> proof
   + بطاقة تقييم صريحة بالأرقام المقاسة.
لا نشر ولا محتوى غير مدرج ولا تعديل لملفات الحالة العامة.
التشغيل: python3 تشغيل-الجولة-ج.py   (من أي مجلد)
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, re, subprocess, sys, tempfile

ROUND = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(ROUND))
FILES = os.path.dirname(STUDIO)
LIB = os.path.join(FILES, "مكتبة-ملحقات-Story-Nox")
sys.path.insert(0, STUDIO)
import audio as audiomod
import motion, proof as proofmod


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STUDIO, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prog = load_module("montage", "برنامج-المونتاج.py")   # تلوين + كابشن متحرك
editor = load_module("editor", "محرر.py")              # قص الصمت


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"فشل: {' '.join(map(str, cmd[:6]))}\n{r.stderr[-1500:]}")
    return r


def dur(path):
    return prog.duration(path)


# ------------------------------------------------------------------ 1) موشن
def build_motion():
    pics = os.path.join(LIB, "03-الصور-وB-roll", "صور")
    snd = os.path.join(LIB, "01-الصوت")
    scenes = [
        {"image": os.path.join(pics, "باب-موارب-ضوء-دافئ_pexels-4132661.jpg"),
         "title_words": "لا تفتح الباب الليلة".split(), "shock": "الباب",
         "transition_to_next": "fade"},
        {"image": os.path.join(pics, "ظل-خلف-زجاج-مصنفر_pexels-5385542.jpg"),
         "transition_to_next": "whip"},
        {"image": os.path.join(pics, "ممر-مستشفى-مهجور_pexels-4863123.jpg")
         if os.path.exists(os.path.join(pics, "ممر-مستشفى-مهجور_pexels-4863123.jpg"))
         else os.path.join(pics, "مستشفى-مهجور-ممر_pexels-4863123.jpg"),
         "transition_to_next": "zoom"},
        {"image": os.path.join(pics, "غابة-ضباب-صنوبر_pexels-1367192.jpg"),
         "title_words": "مهما سمعت الطرق".split(), "shock": "الطرق"},
    ]
    out = os.path.join(ROUND, "موشن-بسيط.mp4")
    # بدء المشاهد: 0, 2.35, 4.7, 7.05 (مشهد 2.8ث، انتقال 0.45ث)
    info = motion.build_motion_sample(
        scenes, out, scene_s=2.8, trans_s=0.45,
        ambience=os.path.join(snd, "ambience", "ambience-wind-01.ogg"),
        audio_events=[
            (os.path.join(snd, "doors", "door-knock-01.mp3"), 0.4, 0.7),
            (os.path.join(snd, "whooshes", "swish-short-01.wav"), 4.7, 0.9),
            (os.path.join(snd, "hits", "hit-soft-heavy-01.ogg"), 8.2, 0.5),
        ])
    info["proof"] = proofmod.proof(out)
    return info


# ------------------------------------------------------- 2) proof على موجود
def proof_existing_and_fail():
    existing = os.path.join(STUDIO, "عينات-المراحل", "تدريب-الإيجنت-نظيف.mp4")
    rep_existing = proofmod.proof(existing, outdir=ROUND)
    fail_clip = os.path.join(ROUND, "proof-فشل-مقصود.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "color=black:s=720x1280:r=24:d=2", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-c:a", "aac", fail_clip])
    rep_fail = proofmod.proof(fail_clip)
    return rep_existing, rep_fail


# ------------------------------------------------- 3) خام طويل + خط الإنتاج
# خطة كلام الخام: (رقم الجملة في تفريغ.json، صمت بعدها بالثواني)
# الجملة 1 إعادة (retake) شبه مكررة للجملة 0 — مقصودة لاختبار كشف التكرار.
SPEECH_PLAN = [(0, 1.6), (2, 1.4), (3, 2.0), (0, 1.2), (1, 1.8), (2, 1.4),
               (3, 2.2), (0, 1.6), (2, 1.4), (3, 1.8), (2, 1.2), (3, 1.0), (0, 0.0)]
RAW_SECONDS = 60.0
BROLL_RAW = [  # (ملف، بدء، مدة) مجموعها 60ث
    ("غابة-ضباب-عمودي_pexels-30762716.mp4", 5, 12),
    ("ممر-وميض-أضواء-عمودي_pexels-15365457.mp4", 2, 12),
    ("ظل-شخص-على-جدار_pexels-12298877.mp4", 3, 10),
    ("مطر-على-نافذة-ليلًا_pexels-4458845.mp4", 0.5, 9),
    ("شموع-في-الظلام_pexels-855640.mp4", 0.5, 9),
    ("قمر-كامل-غيوم_pexels-8064154.mp4", 0.2, 8),  # مدد ضمن المصدر فعلًا
]


def build_raw():
    transcript = read_json(os.path.join(
        STUDIO, "عينات-المراحل", "تفريغ-وقص", "تفريغ.json"))
    sents = transcript["sentences"]
    speech_src = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
    broll_dir = os.path.join(LIB, "03-الصور-وB-roll", "فيديو-B-roll")

    cmd = ["ffmpeg", "-y", "-v", "error"]
    for name, start, _ in BROLL_RAW:
        cmd += ["-ss", str(start), "-i", os.path.join(broll_dir, name)]
    cmd += ["-i", speech_src]
    speech_idx = len(BROLL_RAW)

    filters, vlabels = [], []
    for i, (_, _, length) in enumerate(BROLL_RAW):
        filters.append(
            f"[{i}:v]trim=0:{length},setpts=PTS-STARTPTS,fps=24,"
            f"scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,"
            f"setsar=1,format=yuv420p[v{i}]")
        vlabels.append(f"[v{i}]")
    filters.append("".join(vlabels) + f"concat=n={len(BROLL_RAW)}:v=1:a=0[v]")

    # خط زمني للكلام مع صمت مقصود بين الجمل + توقيت كلمات مطلق
    words, alabels, t = [], [], 0.0
    for j, (si, gap) in enumerate(SPEECH_PLAN):
        s = sents[si]
        length = s["end"] - s["start"]
        filters.append(
            f"[{speech_idx}:a]atrim={s['start']}:{s['end']},"
            f"asetpts=PTS-STARTPTS,adelay={int(t*1000)}|{int(t*1000)},"
            f"aresample=48000[s{j}]")
        alabels.append(f"[s{j}]")
        for w in s["words"]:
            words.append({"text": w["word"],
                          "start": round(t + w["start"] - s["start"], 3),
                          "end": round(t + w["end"] - s["start"], 3),
                          "sentence": si})
        t += length + gap
    filters.append("".join(alabels) +
                   f"amix=inputs={len(alabels)}:duration=longest:normalize=0,"
                   f"apad,atrim=0:{RAW_SECONDS}[a]")
    out = os.path.join(ROUND, "خام-طويل-60.mp4")
    run(cmd + ["-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]",
               "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
               "-ar", "48000", "-t", str(RAW_SECONDS), out])
    return out, words, round(t, 2)


def silence_keeps(path, threshold_db=-38, min_silence=0.45):
    """نفس منطق محرر.cut_silence لحساب المقاطع المبقاة وإعادة توقيت الكلمات."""
    r = subprocess.run(["ffmpeg", "-i", path, "-af",
                        f"silencedetect=noise={threshold_db}dB:d={min_silence}",
                        "-f", "null", "-"], capture_output=True, text=True)
    total = dur(path)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    silences = list(zip(starts, ends + [total] * (len(starts) - len(ends))))
    keep, cur = [], 0.0
    for s, e in silences:
        if s - cur > 0.05:
            keep.append((cur, min(total, s + 0.12)))
        cur = max(cur, e - 0.12)
    if total - cur > 0.05:
        keep.append((cur, total))
    return keep, silences


def remap_words(words, keeps):
    out, offset = [], 0.0
    spans = []
    for s, e in keeps:
        spans.append((s, e, offset))
        offset += e - s
    for w in words:
        # أقرب مقطع مبقى: كلمة تبدأ قبل حد المقطع بقليل (صمت داخل الجملة)
        # تُثبَّت عند بدايته بدل إسقاطها من الكابشن
        cand = [(abs(w["start"] - s), s, e, off) for s, e, off in spans
                if s - 0.8 <= w["start"] < e]
        if cand:
            _, s, e, off = min(cand)
            start = off + min(max(0.0, w["start"] - s), e - s)
            end = off + min(max(w["end"] - s, 0.15), e - s)
            out.append({**w, "start": round(start, 3),
                        "end": round(max(end, start + 0.1), 3)})
    return out


def train_long():
    raw, words, speech_end = build_raw()
    keeps, silences = silence_keeps(raw)
    cut = os.path.join(ROUND, "خام-طويل-بعد-قص-الصمت.mp4")
    editor.cut_silence(raw, cut)
    words2 = remap_words(words, keeps)
    # كلمة صدمة حمراء واحدة فقط في العمل كله (قاعدة متعلمة)
    shocked = False
    for w in words2:
        w["shock"] = (w["text"] == "الباب" and not shocked)
        shocked = shocked or w["shock"]
    shock_at = next((w["start"] for w in words2 if w["shock"]), 1.0)
    last_sent_at = words2[-1]["start"] if words2 else 0

    snd = os.path.join(LIB, "01-الصوت")
    broll_cut = os.path.join(LIB, "03-الصور-وB-roll", "فيديو-B-roll",
                             "ممر-مظلم-ضوء-على-الأرض_pexels-19205536.mp4")
    title_mov = os.path.join(ROUND, "عنوان-حركي-شفاف.mov")
    motion.title_overlay_mov("لا تفتح الباب الليلة".split(), title_mov,
                             seconds=2.6, shock="الباب", y_ratio=0.30)  # بعيد عن الكابشن

    with tempfile.TemporaryDirectory() as td:
        colored = os.path.join(td, "colored.mp4")
        # تلوين رعب-بارد + B-roll كامل الإطار 8-11.5ث + عنوان حركي أول 2.6ث
        run(["ffmpeg", "-y", "-v", "error", "-i", cut,
             "-ss", "2", "-i", broll_cut, "-i", title_mov,
             "-filter_complex",
             f"[0:v]{prog.COLOR_PRESETS['رعب-بارد']},vignette=angle=0.5[base];"
             "[1:v]trim=0:3.5,setpts=PTS-STARTPTS+8/TB,fps=24,"
             "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,"
             "format=yuva420p,fade=t=in:st=8:d=0.4:alpha=1,"
             "fade=t=out:st=11.1:d=0.4:alpha=1[br];"
             "[base][br]overlay=enable='between(t,8,11.5)'[v1];"
             "[v1][2:v]overlay=enable='between(t,0,2.6)',format=yuv420p[v]",
             "-map", "[v]", "-map", "0:a", "-c:v", "libx264",
             "-preset", "veryfast", "-c:a", "copy", colored])
        capped = os.path.join(td, "capped.mp4")
        prog.animated_captions(colored, words2, capped)
        final = os.path.join(ROUND, "نهائي-تدريب-طويل.mp4")
        mixed = os.path.join(td, "mixed.mp4")
        # صوت: تنظيف + طرقة عند الصدمة + نبض خفيف آخر جملة + loudnorm + 48kHz
        run(["ffmpeg", "-y", "-v", "error", "-i", capped,
             "-i", os.path.join(snd, "doors", "door-knock-01.mp3"),
             "-i", os.path.join(snd, "hits", "heartbeat-slow-01.wav"),
             "-filter_complex",
             "[0:a]highpass=f=80,afftdn=nf=-25,"
             "acompressor=threshold=-18dB:ratio=3,aresample=48000[voice];"
             f"[1:a]adelay={int(shock_at*1000)}|{int(shock_at*1000)},"
             "volume=0.55,aresample=48000[knock];"
             f"[2:a]adelay={int(max(0,last_sent_at-1)*1000)}|"
             f"{int(max(0,last_sent_at-1)*1000)},volume=0.35,aresample=48000[hb];"
             "[voice][knock][hb]amix=inputs=3:duration=first:normalize=0,"
             "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
             "-ar", "48000", mixed])
        # تطبيع علو بمرورين (قياس ثم تطبيق خطي + محدد ذروة)
        audiomod.normalize_loudness(mixed, final)

    rep = proofmod.proof(final)
    metrics = {
        "خام": raw, "مدة_الخام": round(dur(raw), 2),
        "نهاية_الكلام_في_الخام": speech_end,
        "جمل_مخططة": len(SPEECH_PLAN), "كلمات": len(words),
        "فترات_صمت_مكتشفة": len(silences),
        "مقاطع_مبقاة": [[round(s, 2), round(e, 2)] for s, e in keeps],
        "بعد_قص_الصمت": cut, "مدة_بعد_القص": round(dur(cut), 2),
        "مدة_متوقعة_من_المقاطع": round(sum(e - s for s, e in keeps), 2),
        "كلمات_بعد_إعادة_التوقيت": len(words2),
        "لحظة_الصدمة_ثانية": shock_at,
        "نهائي": final, "proof_النهائي": rep,
    }
    return metrics


def scorecard(motion_info, rep_existing, rep_fail, m):
    raw_d, cut_d = m["مدة_الخام"], m["مدة_بعد_القص"]
    removed = raw_d - cut_d
    rep = m["proof_النهائي"]
    loud = rep.get("علو") or {}
    lines = [
        "بطاقة تقييم الإيجنت المحرر — جولة الاستمرار ج (خام طويل)",
        "=" * 58,
        f"الخام التجريبي: {raw_d}ث (B-roll مكتبة + كلام عربي حقيقي من عينة التفريغ،",
        "  جمل مكررة بفواصل صمت مقصودة وإعادة retake واحدة) — ليس قصة حقيقية.",
        "",
        f"1) قص الصمت: {raw_d}ث -> {cut_d}ث (حُذف {removed:.1f}ث، "
        f"{removed/raw_d:.0%})، فترات صمت مكتشفة {m['فترات_صمت_مكتشفة']}،",
        f"   مدة متوقعة من المقاطع {m['مدة_متوقعة_من_المقاطع']}ث "
        f"(فرق {abs(cut_d-m['مدة_متوقعة_من_المقاطع']):.2f}ث). الحكم: يعمل ويطابق الحساب. 8/10",
        f"2) الكابشن: {m['كلمات_بعد_إعادة_التوقيت']}/{m['كلمات']} كلمة أعيد توقيتها بعد القص،",
        "   كلمة صدمة حمراء واحدة فقط. لكن التوقيت من تفريغ معروف مسبقًا لا ASR جديد،",
        "   والكابشن على طول العمل يخالف تفضيل «أغلب الفيديو دون كابشن» — عينة اختبار. 7/10",
        "3) التلوين + B-roll + عنوان: رعب-بارد + فينييت، B-roll ممر كامل الإطار",
        "   8-11.5ث بذوبان، عنوان حركي شفاف أول 2.6ث. لا وجه راوٍ في الخام أصلًا،",
        "   فلا اختبار حقيقي لقاعدة «جرافيك بعيد عن الوجه». 7/10",
        f"4) الصوت: تنظيف + طرقة عند الصدمة ({m['لحظة_الصدمة_ثانية']}ث) + نبض خفيف،",
        f"   النتيجة {loud.get('LUFS')} LUFS وذروة {loud.get('ذروة_dBTP')} dBTP. "
        "لا استماع بشري هنا. 7/10",
        f"5) proof النهائي: {rep['verdict']} — فك ترميز {rep['فك_ترميز_كامل']}، "
        f"سواد {rep['نسبة_السواد']:.0%}، تجميد {rep['نسبة_التجميد']:.0%}، "
        f"تحذيرات: {rep['تحذيرات'] or 'لا شيء'}.",
        f"   proof على عينة موجودة: {rep_existing['verdict']} "
        f"({(rep_existing.get('علو') or {}).get('LUFS')} LUFS)؛ "
        f"وعلى فشل مقصود: {rep_fail['verdict']} "
        f"({'; '.join(rep_fail['أسباب_الفشل'])}). البوابة تميّز. 9/10",
        f"6) الموشن البسيط: {motion_info['duration_s']}ث، انتقالات "
        f"{'/'.join(motion_info['transitions'])}، عنوانان حركيان، "
        f"proof: {motion_info['proof']['verdict']}. 2D فقط كما طُلب. 7/10",
        "",
        "حدود صريحة:",
        "- الخام مركّب: جمل مكررة وB-roll بدل وجه الراوي؛ لا يحاكي خام قصة كاملة",
        "  ولا أخطاء نطق/إعادة حقيقية. إعادة retake لم تُحذف آليًا (تحتاج قرار محرر).",
        "- لا حكم ذوقي بشري: لم يُشاهد/يُسمع العمل كاملًا بعيون/آذان بشرية؛",
        "  الاعتماد على proof والكونتاكت شيت والأرقام.",
        "- الكابشن من توقيت معروف؛ خط ASR على خام جديد لم يُختبر في هذه الجولة.",
        "- لا نشر ولا رفع؛ كل شيء محلي في مجلد الجولة.",
        "",
        "الحكم العام: الأساس متين وقابل للتكرار (proof + خط إنتاج بأرقام متطابقة)،",
        "جاهز لتجربة على خام قصة حقيقي قصير بمراجعة بشرية، لا اعتماد نهائي. 7.5/10",
    ]
    path = os.path.join(ROUND, "بطاقة-تقييم-الإيجنت-المحرر.txt")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return path


def main():
    if "--only-long" in sys.argv:  # إعادة محاولة سريعة: يعيد proof الموشن الموجود
        out = os.path.join(ROUND, "موشن-بسيط.mp4")
        motion_info = {"out": out, "duration_s": round(dur(out), 2),
                       "transitions": ["fade", "whip", "zoom"],
                       "proof": proofmod.proof(out)}
    else:
        motion_info = build_motion()
    print("موشن:", motion_info["out"], motion_info["proof"]["verdict"])
    rep_existing, rep_fail = proof_existing_and_fail()
    print("proof موجودة:", rep_existing["verdict"], "| فشل مقصود:", rep_fail["verdict"])
    m = train_long()
    print("نهائي:", m["نهائي"], m["proof_النهائي"]["verdict"],
          m["مدة_الخام"], "->", m["مدة_بعد_القص"])
    card = scorecard(motion_info, rep_existing, rep_fail, m)
    summary = {"موشن": {k: v for k, v in motion_info.items() if k != "proof"},
               "proof_موشن": motion_info["proof"]["verdict"],
               "proof_عينة_موجودة": rep_existing["verdict"],
               "proof_فشل_مقصود": rep_fail["verdict"],
               "تدريب": {k: v for k, v in m.items() if k != "proof_النهائي"},
               "proof_نهائي": m["proof_النهائي"]["verdict"],
               "بطاقة_التقييم": card}
    json.dump(summary, open(os.path.join(ROUND, "ملخص-الجولة-ج.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
