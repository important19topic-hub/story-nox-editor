#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مهمة ج — اختبار شامل خام→تصدير عبر الخط الموحد + تدريب الإيجنت المحرر.
يُشغَّل ببيئة asr-venv: ~/workspace/tools/asr-venv/bin/python خط-موحد-ج.py
الخط: خام مركب صعب ببيان مرجعي ← proof خام ← تفريغ محلي+قاموس ← اقتراح قص
← جولة أساس (قص+كابشن+تنظيف+تطبيع) ← قياس مقابل البيان ← ميتا-برومبت
(ضعف محدد←إصلاح) ← جولة محسّنة: تصحيح بداية كلمة بالطاقة + تسوية علو لكل
مقطع إبقاء + تغطية B-roll متحركة لعيوب الصورة المُبقاة + مؤثر بسقف مقاس
وducking + عنوان حركي خطاف + proof قبل/بعد حرق الكابشن ← بطاقة تقييم.
لا ثري دي، لا نشر، لا مدفوع. كل المخرجات بجانب هذا الملف فقط.
"""
import importlib.util, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
FONTS = os.path.join(os.path.dirname(STUDIO), "مكتبة-ملحقات-Story-Nox",
                     "04-النصوص-والفونتات", "Cairo")
sys.path.insert(0, STUDIO)
import audio as audiomod  # noqa: E402

def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STUDIO, fname))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m  # dataclass يحتاج الوحدة مسجلة قبل التنفيذ
    spec.loader.exec_module(m); return m

tc = _load("tc", "تفريغ-وقص.py")
prompts = _load("prompts", "طبقة-نظام-البرومبتات.py")

META = []  # سجل التحسين الذاتي: ضعف محدد + إصلاح/خطوة بعد كل خطوة
def meta(step, weakness, fix, result=""):
    META.append({"الخطوة": step, "ضعف_محدد": weakness,
                 "إصلاح_أو_خطوة": fix, "النتيجة": result})
    print(f"[ميتا] {step}: {weakness} ← {fix} {result}", flush=True)

def run(cmd, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} فشل:\n{r.stderr[-1500:]}")
    return r

def dur(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries",
                      "format=duration", "-of", "csv=p=0", path]).stdout)

def proof_system(path, expect=None):
    """proof ببايثون النظام (فيه PIL للكونتاكت) لا ببيئة asr."""
    code = ("import sys,json;sys.path.insert(0,%r);import proof;"
            "print(json.dumps(proof.proof(%r,expect=%r),ensure_ascii=False))"
            % (STUDIO, os.path.abspath(path), expect))
    r = run(["python3", "-c", code])
    return json.loads(r.stdout.strip().splitlines()[-1])

# ------------------------------------------------------------ الخام الصعب
# (الاسم, بداية مصدر, نهاية مصدر/مدة صمت, كسب dB, فيديو, نص مقصود, حكم)
SEGMENTS = [
    ("صمت بداية + دفقة ضجيج", None, 1.20, 0, "متحرك", "", "قص الفائض"),
    ("محاولة ناقصة + سواد", 0.00, 1.45, 0, "سواد", "سمعت طرق على", "قص"),
    ("صمت", None, 0.50, 0, "سواد", "", "قص"),
    ("محاولة أولى معادة", 0.00, 3.10, 0, "متحرك",
     "سمعت طرقة على الباب في نص الليل", "قص"),
    ("صمت", None, 0.45, 0, "متحرك", "", "إبقاء نَفَس"),
    ("محاولة أخيرة + ضجيج وردي", 3.30, 6.30, 0, "متحرك",
     "سمعت طرقة على الباب في نص الليل", "إبقاء"),
    ("صمت طويل", None, 2.80, 0, "متحرك", "", "قص الفائض"),
    ("تعثر كلمة كنت", 6.50, 7.10, 0, "متحرك", "كنت", "قص"),
    ("صمت قصير", None, 0.15, 0, "متحرك", "", "إبقاء نَفَس"),
    ("جملة + تجميد مُبقى", 6.50, 9.10, 0, "تجميد",
     "كنت خايف افتح الباب", "إبقاء"),
    ("صمت", None, 0.50, 0, "متحرك", "", "إبقاء نَفَس"),
    ("تعثر عبارة", 9.38, 10.86, 0, "متحرك", "وبعدها سمعت", "قص"),
    ("جملة + سواد مُبقى", 9.38, 13.30, 0, "سواد",
     "وبعدها سمعت صوت يناديني من ورا الباب", "إبقاء"),
    ("صمت", None, 0.70, 0, "متحرك", "", "قص الفائض"),
    ("لازمة خافتة -20dB مظلمة", 6.50, 9.10, -20, "مظلم",
     "كنت خايف افتح الباب", "إبقاء (لازمة، لا تُقص)"),
    ("صمت", None, 0.50, 0, "متحرك", "", "إبقاء نَفَس"),
    ("ختام عالٍ +12dB", 10.80, 13.30, 12, "متحرك",
     "صوت يناديني من ورا الباب", "إبقاء"),
    ("صمت نهاية", None, 2.00, 0, "متحرك", "", "قص الفائض"),
]

def build_raw(out):
    manifest, t = [], 0.0
    for name, a, b, gain, vid, text, verdict in SEGMENTS:
        d = b if a is None else round(b - a, 3)
        manifest.append({"المقطع": name, "بداية": round(t, 3),
                         "نهاية": round(t + d, 3), "مدة": d,
                         "مصدر": [a, b] if a is not None else None,
                         "كسب_dB": gain, "فيديو": vid, "النص_المقصود": text,
                         "الحكم_المرجعي": verdict})
        t += d
    total = round(t, 3)
    fc, la, lv = [], [], []
    for i, (name, a, b, gain, vid, text, verdict) in enumerate(SEGMENTS):
        d = manifest[i]["مدة"]
        if a is None:
            fc.append(f"anullsrc=r=48000:cl=mono,atrim=0:{d},asetpts=PTS-STARTPTS[a{i}]")
        else:
            vol = f"volume={gain}dB," if gain else ""
            lim = "alimiter=limit=0.95:level=false," if gain > 0 else ""
            fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,{vol}{lim}aresample=48000[a{i}]")
        base = {
            "سواد": "color=c=black:s=720x1280:r=24",
            "تجميد": ("color=c=0x1a2433:s=720x1280:r=24,drawgrid=w=90:h=90:t=2:c=0x3a4a63,"
                      "drawbox=x=260:y=520:w=200:h=200:c=0xe86a10:t=fill"),
            "مظلم": "testsrc2=s=720x1280:r=24,eq=brightness=-0.38:saturation=0.4",
        }.get(vid, "testsrc2=s=720x1280:r=24")
        fc.append(f"{base},trim=0:{d},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
        la.append(f"[a{i}]"); lv.append(f"[v{i}]")
    n = len(SEGMENTS)
    fc.append("".join(la) + f"concat=n={n}:v=0:a=1[acat]")
    fc.append("".join(lv) + f"concat=n={n}:v=1:a=0[vcat]")
    keep = manifest[5]
    fc.append(f"anoisesrc=color=pink:r=48000:a=0.5,atrim=0:{keep['مدة']},"
              f"volume=-38dB,adelay={int(keep['بداية']*1000)}|{int(keep['بداية']*1000)}[pink]")
    fc.append("anoisesrc=color=white:r=48000:a=0.5,atrim=0:0.25,volume=-22dB,adelay=500|500[burst]")
    fc.append("[acat][pink][burst]amix=inputs=3:duration=first:normalize=0[aout]")
    run(["ffmpeg", "-y", "-v", "error", "-i", SRC, "-filter_complex", ";".join(fc),
         "-map", "[vcat]", "-map", "[aout]", "-t", str(total),
         "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-ar", "48000", out])
    man = {"الملف": out, "المدة": total, "المقاطع": manifest,
           "سواد_مزروع": [[manifest[1]["بداية"], manifest[2]["نهاية"]],
                          [manifest[12]["بداية"], manifest[12]["نهاية"]]],
           "تجميد_مزروع": [manifest[9]["بداية"], manifest[9]["نهاية"]],
           "ملاحظة": "خام مركب تدريبي من عينة كلام موقوتة؛ ليس قصة راوٍ ولا وجهًا حقيقيًا"}
    with open(os.path.join(HERE, "بيان-الخام-المرجعي.json"), "w",
                        encoding="utf-8") as _f2_file:
        json.dump(man, _f2_file, ensure_ascii=False, indent=1)
    return man

# ------------------------------------------------------------ أدوات قياس
def pcm(path, sr=16000):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                        "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32), sr

def rms_db(x):
    import numpy as np
    if len(x) == 0:
        return None
    r = float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
    return round(20 * math.log10(r), 2) if r > 1e-9 else -99.0

def overlap(a, b, c, d):
    return max(0.0, min(b, d) - max(a, c))

def coverage(target, keeps):
    a, b = target
    kept = sum(overlap(a, b, ka, kb) for ka, kb in keeps)
    return round(100 * (1 - kept / max(0.01, b - a)), 1)  # % مقصوص من الهدف

def kept_pct(seg, keeps):
    a, b = seg["بداية"], seg["نهاية"]
    return round(100 * sum(overlap(a, b, ka, kb) for ka, kb in keeps)
                 / max(0.01, b - a), 1)

def remap_interval(a, b, keeps):
    """فترة خام ← فترات نهائية بعد القص (قد تتجزأ)."""
    out, acc = [], 0.0
    for ka, kb in keeps:
        lo, hi = max(a, ka), min(b, kb)
        if hi > lo:
            out.append([round(acc + lo - ka, 3), round(acc + hi - ka, 3)])
        acc += kb - ka
    return out

def leveling_gains(rms_list, cap_up=14.0, cap_down=-10.0):
    """كسب لكل مقطع نحو وسيط RMS الكلام، بسقف صريح لا يرفع صمتًا."""
    vals = sorted(v for v in rms_list if v is not None and v > -60)
    if not vals:
        return [0.0] * len(rms_list), None
    med = vals[len(vals) // 2]
    gains = [0.0 if (v is None or v <= -60)
             else round(max(cap_down, min(cap_up, med - v)), 2) for v in rms_list]
    return gains, med

def onset_correct(sentences, audio, sr=16000, long_word=0.95):
    """كلمة ممتدة بشكل غير طبيعي: بداية حقيقية من الطاقة داخل مداها.
    يعيد (جمل مصححة, سجل). لا يحذف كلامًا؛ يزيح البداية فقط ويعلّم للمراجعة
    إن وُجدت دفعتا طاقة بينهما هبوط (تعثر كلمة مبتلع محتمل)."""
    import copy
    import numpy as np
    sents = copy.deepcopy(sentences)
    log = []
    win = int(0.02 * sr)
    for s in sents:
        for w in s["words"]:
            if w["end"] - w["start"] < long_word:
                continue
            a, b = int(w["start"] * sr), int(w["end"] * sr)
            seg = audio[a:b]
            if len(seg) < win * 5:
                continue
            env = np.array([np.sqrt(np.mean(seg[i:i+win].astype(np.float64)**2))
                            for i in range(0, len(seg) - win, win)])
            thr = max(0.02, 0.25 * float(env.max()))
            above = np.where(env > thr)[0]
            if len(above) == 0:
                continue
            onset = w["start"] + above[0] * 0.02
            # هبوط بين دفعتين؟
            mid = env[above[0]:above[-1] + 1]
            dip = bool(len(mid) > 8 and (mid < thr * 0.6).any()
                       and np.where(mid < thr * 0.6)[0][-1] > 3)
            rec = {"كلمة": w["word"], "بداية_تفريغ": w["start"],
                   "بداية_طاقة": round(float(onset), 3),
                   "نهاية": w["end"], "دفعتان_بينهما_هبوط": dip,
                   "إجراء": "مراجعة بشرية: تعثر مبتلع محتمل" if dip
                            else "إزاحة بداية للطاقة"}
            if onset > w["start"] + 0.2:
                w["start"] = round(float(onset), 3)
                s["start"] = min(x["start"] for x in s["words"])
            log.append(rec)
    return sents, log

# ------------------------------------------------------------ رندر جولة
def render(raw, keeps, ass, out, gains=None, cover=(), hook_mov=None, gain_pieces=None,
           sfx_at=None, tag=""):
    """قص+تسوية اختيارية+تغطية عيوب+خطاف+كابشن+تنظيف/مؤثر+تطبيع."""
    tmp = os.path.join(HERE, f"_tmp{tag}")
    os.makedirs(tmp, exist_ok=True)
    pieces = gain_pieces or [(a, b, gains[i] if gains else 0.0)
                             for i, (a, b) in enumerate(keeps)]
    fc, lv, la = [], [], []
    for i, (a, b, g) in enumerate(pieces):
        vol = f",volume={g}dB" if g else ""
        fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
        fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS{vol},aresample=48000[a{i}]")
        lv.append(f"[v{i}]"); la.append(f"[a{i}]")
    n = len(pieces)
    fc.append("".join(lv) + f"concat=n={n}:v=1:a=0[vcat]")
    fc.append("".join(la) + f"concat=n={n}:v=0:a=1[acat]")
    # تغطية B-roll متحركة (تدرج متحرك + باب مرسوم + دفع بطيء) فوق العيوب
    cur = "vcat"
    for j, (a, b) in enumerate(cover):
        d = max(0.2, b - a)
        fc.append(f"gradients=s=720x1280:r=24:c0=0x2a3a5f:c1=0x51638c:c2=0x33415e"
                  f":c3=0x6b3a3a:speed=0.05,trim=0:{d:.3f},"
                  f"drawbox=x=235:y=300:w=250:h=640:c=0x05070c:t=fill,"
                  f"drawbox=x=235:y=300:w=250:h=640:c=0x8a5a2a:t=6,"
                  f"drawbox=x=448:y=620:w=18:h=18:c=0xd8b36a:t=fill,"
                  f"drawbox=x=120:y=180:w=90:h=90:c=0xd8b36a@0.55:t=fill,scroll=h=0.015:v=0.004,"
                  f"eq=brightness=0.06,vignette=PI/5,format=yuv420p,setpts=PTS-STARTPTS+{a}/TB[br{j}]")
        fc.append(f"[{cur}][br{j}]overlay=0:0:enable='between(t,{a},{b})'[vc{j}]")
        cur = f"vc{j}"
    inputs = ["-i", raw]
    if hook_mov:
        inputs += ["-i", hook_mov]
        fc.append(f"[{cur}][1:v]overlay=0:0:enable='between(t,0,2.6)'[vhook]")
        cur = "vhook"
    pre = os.path.join(tmp, "قبل-الكابشن.mp4")
    run(["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", ";".join(fc),
         "-map", f"[{cur}]", "-map", "[acat]", "-c:v", "libx264",
         "-preset", "veryfast", "-c:a", "pcm_s16le", pre])
    # صوت: تنظيف ثم مؤثر اختياري بسقف+ducking ثم تطبيع أخير
    voice = os.path.join(tmp, "صوت-منظف.wav")
    clean_rep = audiomod.clean_voice(pre, voice)
    sfx_rep = None
    audio_final = voice
    if sfx_at is not None:
        knock = os.path.join(tmp, "طرقة.wav")
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "anoisesrc=color=brown:r=48000:a=0.9:d=0.5", "-af",
             "lowpass=f=900,afade=t=out:st=0.03:d=0.42,volume=-24dB",
             "-ar", "48000", knock])
        mixed = os.path.join(tmp, "صوت-بمؤثر.wav")
        sfx_rep = audiomod.mix_sfx_under_voice(voice, knock, mixed, sfx_at=sfx_at)
        audio_final = mixed
    # حرق كابشن (قبل التطبيع حتى يقيس proof النهائي كما سيُسلَّم)
    capped = os.path.join(tmp, "بكابشن.mp4")
    ass_esc = ass.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    fonts_esc = FONTS.replace(":", "\\:")
    run(["ffmpeg", "-y", "-v", "error", "-i", pre, "-i", audio_final,
         "-vf", f"ass='{ass_esc}':fontsdir='{fonts_esc}'",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
         "-c:a", "aac", "-ar", "48000", "-shortest", capped])
    norm_rep = audiomod.normalize_loudness(capped, out, target_lufs=-16.0,
                                           true_peak=-1.5)
    return {"قبل_الكابشن": pre, "تنظيف": clean_rep, "مؤثر": sfx_rep,
            "تطبيع": norm_rep}

def segment_rms_final(path, manifest, keeps):
    """RMS الخافتة والعالية في النهائي عبر إعادة توقيت فتراتهما."""
    audio, sr = pcm(path)
    out = {}
    for idx, key in ((14, "خافتة"), (16, "عالية")):
        seg = manifest["المقاطع"][idx]
        ivs = remap_interval(seg["بداية"], seg["نهاية"], keeps)
        vals = [rms_db(audio[int(a*sr):int(b*sr)]) for a, b in ivs]
        out[key] = vals[0] if vals else None
        out[key + "_فترات"] = ivs
    if out["خافتة"] is not None and out["عالية"] is not None:
        out["فجوة_dB"] = round(abs(out["عالية"] - out["خافتة"]), 2)
    return out

def evaluate(manifest, keeps, proposals, final_proof, rms_rep, caption_rep):
    segs = manifest["المقاطع"]
    cut_targets = {segs[i]["المقطع"]: coverage((segs[i]["بداية"], segs[i]["نهاية"]), keeps)
                   for i in (1, 3, 7, 11)}
    kept_speech = {segs[i]["المقطع"]: kept_pct(segs[i], keeps)
                   for i in (5, 9, 12, 14, 16)}
    refrain = kept_pct(segs[14], keeps)
    loud = final_proof.get("علو") or {}
    return {
        "تغطية_قص_الأهداف_%": cut_targets,
        "إبقاء_الكلام_المطلوب_%": kept_speech,
        "لازمة_مُبقاة_%": refrain,
        "اقتراحات": len(proposals),
        "اقتراحات_معتمدة": sum(1 for p in proposals if p["confidence"] >= 0.82),
        "لازمة_علّمت_للمراجعة_فقط": any(
            p["confidence"] < 0.82 and overlap(p["start"], p["end"],
            segs[14]["بداية"], segs[14]["نهاية"]) > 0.5
            or overlap(p["start"], p["end"], segs[9]["بداية"],
                       segs[9]["نهاية"]) > 0.5 for p in proposals),
        "proof_نهائي": {"حكم": final_proof["verdict"],
                        "درجة": final_proof["درجة_من_10"],
                        "سواد_ث": final_proof["سواد_ثانية"],
                        "تجميد_ث": final_proof["تجميد_ثانية"],
                        "أطول_صمت_ث": final_proof["أطول_صمت_ثانية"],
                        "LUFS": loud.get("LUFS"), "ذروة_dBTP": loud.get("ذروة_dBTP"),
                        "تحذيرات": final_proof["تحذيرات"],
                        "فشل": final_proof["أسباب_الفشل"]},
        "خافت_عالي": rms_rep, "كابشن": caption_rep,
        "مدة_نهائية_متوقعة": round(sum(b - a for a, b in keeps), 3),
    }

def main():
    reg = prompts.registry()
    meta("طبقة البرومبتات", f"سجل {len(reg['prompts'])} برومبتًا و{len(reg['agents'])} إيجنت "
         f"وPlaybook {len(reg['playbook'])} خطوات",
         "تطبيق Playbook حرفيًا في هذا الخط وإثبات كل خطوة بملف/رقم",
         "جاهز" if len(reg["agents"]) == 16 else "نقص أدوار!")
    raw = os.path.join(HERE, "خام-مركب-صعب.mp4")
    manifest = build_raw(raw)
    meta("بناء الخام", "خام سابق أخف: سواد/تجميد داخل قص أو إبقاء واحد",
         "سواد وتجميد داخل الإبقاء معًا + خافت -20 وعالٍ +12 ولازمة فخ وضجيج",
         f"مدة {manifest['المدة']}ث")
    raw_proof = proof_system(raw)
    meta("proof الخام", f"حكم {raw_proof['verdict']} درجة {raw_proof['درجة_من_10']} "
         f"سواد {raw_proof['فترات_السواد']} تجميد {raw_proof['فترات_التجميد']}",
         "مقارنة بالمزروع قبل محاكمة أي دور لاحق",
         f"مزروع سواد {manifest['سواد_مزروع']} تجميد {manifest['تجميد_مزروع']}")

    cache = os.path.join(HERE, "تفريغ-خام-قبل-القاموس.json")
    if os.path.exists(cache):  # لا إعادة تفريغ مكلفة عند إعادة التشغيل
        with open(cache, encoding="utf-8") as _json_file:
            result = json.load(_json_file)
        meta("التفريغ", "إعادة تشغيل بعد خطأ", "استخدام كاش التفريغ المحفوظ", cache)
    else:
        result = tc.transcribe(raw, model_size="small")
        with open(cache, "w", encoding="utf-8") as _f2_file:
            json.dump(result, _f2_file,
                              ensure_ascii=False, indent=1)
    result = tc.apply_glossary(result)  # يعيد الناتج وحده وتقريره داخله
    gloss_rep = result.get("glossary", {})
    sentences = result["sentences"]
    with open(os.path.join(HERE, "تفريغ-الخام.json"), "w", encoding="utf-8") as _f2_file:
        json.dump({"sentences": sentences, "قاموس": gloss_rep},
                      _f2_file,
                      ensure_ascii=False, indent=1)
    words = sum(len(s["words"]) for s in sentences)
    low = [w["word"] for s in sentences for w in s["words"] if w["prob"] < 0.5]
    meta("التفريغ", f"{len(sentences)} جملة/{words} كلمة؛ منخفضة الثقة: {low}",
         "تعليم منخفض الثقة للمراجعة لا اعتمادها صامتة",
         f"تصحيحات قاموس: {gloss_rep}")

    # ---- جولة الأساس
    proposals = tc.detect(sentences, manifest["المدة"])
    keeps = tc.keep_ranges(manifest["المدة"], proposals)
    with open(os.path.join(HERE, "اقتراحات-قص-أساس.json"), "w", encoding="utf-8") as _f2_file:
        json.dump({"اقتراحات": proposals, "إبقاء": keeps},
                      _f2_file,
                      ensure_ascii=False, indent=1)
    ass1 = os.path.join(HERE, "كابشن-أساس.ass")
    _, cap1 = tc.build_ass(sentences, keeps, ass1, width=720, height=1280,
                           return_report=True,
                           total_s=sum(b - a for a, b in keeps))
    final1 = os.path.join(HERE, "نهائي-أساس.mp4")
    rep1 = render(raw, keeps, ass1, final1, tag="-أساس")
    proof1 = proof_system(final1, expect={"width": 720, "height": 1280, "fps": 24})
    eval1 = evaluate(manifest, keeps, proposals, proof1,
                     segment_rms_final(final1, manifest, keeps),
                     tc.caption_qc(ass1))
    with open(os.path.join(HERE, "تقييم-أساس.json"), "w",
                          encoding="utf-8") as _f2_file:
        json.dump(eval1, _f2_file, ensure_ascii=False, indent=1)
    meta("جولة الأساس", f"قص {eval1['تغطية_قص_الأهداف_%']} فجوة خافت/عالي "
         f"{eval1['خافت_عالي'].get('فجوة_dB')}dB سواد نهائي "
         f"{eval1['proof_نهائي']['سواد_ث']}ث تجميد {eval1['proof_نهائي']['تجميد_ث']}ث",
         "إصلاحات الجولة المحسّنة: تسوية لكل مقطع + تغطية عيوب + طاقة كلمة",
         f"proof {proof1['verdict']} {proof1['درجة_من_10']}/10")

    # ---- إصلاحات محددة من ضعف الأساس
    audio_raw, sr = pcm(raw)
    sents2, onset_log = onset_correct(sentences, audio_raw, sr)
    meta("تصحيح بداية كلمة", f"كلمات ممتدة فُحصت بالطاقة: {onset_log}",
         "إزاحة بداية للطاقة؛ دفعتان بهبوط = مراجعة بشرية لا قص آلي",
         "مطبق في الجولة المحسّنة" if onset_log else "لا كلمة ممتدة هذه المرة")
    proposals2 = tc.detect(sents2, manifest["المدة"])
    for i in range(len(sents2) - 1):
        a_, b_ = sents2[i], sents2[i + 1]
        wa = [tc.norm(w["word"]) for w in a_["words"]]
        wb = [tc.norm(w["word"]) for w in b_["words"]]
        if 0 < len(wa) <= 2 and wb[:len(wa)] == wa and b_["start"] - a_["end"] <= 1.0:
            proposals2.append({"type": "محاولة ناقصة قصيرة", "start": a_["start"],
                               "end": a_["end"], "confidence": 0.86,
                               "text": a_["text"],
                               "reason": "جملة قصيرة تكرر بداية التالية فورًا؛ تُبقى الكاملة"})
            meta("كشف محاولة قصيرة", f"«{a_['text']}» وحدها قبل جملتها الكاملة",
                 "اقتراح قص 0.86 في الغلاف لا تعديل كاشف مشترك", "")
    keeps2 = tc.keep_ranges(manifest["المدة"], proposals2)
    # تسوية: RMS كل مدى إبقاء (كلامه) نحو الوسيط
    def active_rms(a, b):
        import numpy as np
        seg = audio_raw[int(a*sr):int(b*sr)]
        win = int(0.05 * sr)
        vals = [rms_db(seg[i:i+win]) for i in range(0, max(0, len(seg)-win), win)]
        act = sorted(v for v in vals if v is not None and v > -50)
        return act[int(len(act)*0.75)] if act else None  # ربع أعلى: مستوى كلام لا صمت
    bounds = sorted({x for a, b in keeps2 for x in (a, b)} |
                    {x for s_ in sents2 for x in (s_["start"], s_["end"])})
    raw_pieces = []
    for a, b in keeps2:
        pts = [a] + [x for x in bounds if a < x < b] + [b]
        raw_pieces += [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)
                       if pts[i + 1] - pts[i] > 0.03]
    rms_list = [active_rms(a, b) if b - a >= 0.8 else None
                for a, b in raw_pieces]
    gains, med = leveling_gains(rms_list)
    gain_pieces = [(round(a,3), round(b,3), g)
                   for (a, b), g in zip(raw_pieces, gains)]
    meta("تسوية العلو", f"RMS مديات الإبقاء {rms_list} وسيط {med}",
         f"كسب لكل قطعة جملة بسقف +14/-10dB: {gain_pieces}",
         "الخافت يُرفع والعالي يُخفض قبل التنظيف والتطبيع")
    # تغطية: عيوب proof الخام المتقاطعة مع الإبقاء، معاد توقيتها
    cover = []
    for a, b in (raw_proof["فترات_السواد"] + raw_proof["فترات_التجميد"]):
        cover += remap_interval(a, b, keeps2)
    cover = sorted({tuple(iv) for iv in cover if iv[1] - iv[0] >= 0.4})
    meta("تغطية عيوب الصورة", f"عيوب مُبقاة بعد القص: {cover}",
         "B-roll متحرك (تدرج+باب+فيجنيت) فوقها قبل حرق الكابشن",
         "الكابشن فوق التغطية لا تحتها")
    # خطاف حركي ببايثون النظام (PIL) + مؤثر عند أول «الباب» مُبقاة
    hook = os.path.join(HERE, "_خطاف.mov")
    run(["python3", "-c",
         "import sys;sys.path.insert(0,%r);import motion;"
         "motion.title_overlay_mov(['لا','تفتح','الباب'],%r,seconds=2.6,"
         "caption_safe=True,shock=2)" % (STUDIO, hook)])
    sfx_at = None
    for s in sents2:
        for w in s["words"]:
            if "باب" in w["word"]:
                t = tc.remap_time(w["start"], keeps2)
                if t is not None:
                    sfx_at = t; break
        if sfx_at is not None:
            break
    meta("خطاف ومؤثر", "الأساس بلا خطاف ولا مؤثر مقاس",
         f"عنوان حركي «لا تفتح الباب» 2.6ث آمن للكابشن + طرقة عند {sfx_at}ث "
         "بسقف وducking من audio.py", "لا موسيقى ولا طبقة هواء مستمرة")

    ass2 = os.path.join(HERE, "كابشن-نهائي.ass")
    _, cap2 = tc.build_ass(sents2, keeps2, ass2, width=720, height=1280,
                           return_report=True,
                           total_s=sum(b - a for a, b in keeps2))
    with open(os.path.join(HERE, "خطة-الجولة-المحسنة.json"), "w",
                   encoding="utf-8") as _f2_file:
        json.dump({"اقتراحات": proposals2, "إبقاء": keeps2, "كسب_تسوية": gains,
                       "تغطية": cover, "قطع_كسب": gain_pieces,
                       "تصحيح_طاقة": onset_log, "موضع_مؤثر": sfx_at},
                      _f2_file, ensure_ascii=False, indent=1)
    final2 = os.path.join(HERE, "نهائي.mp4")
    rep2 = render(raw, keeps2, ass2, final2, gain_pieces=gain_pieces, cover=cover,
                  hook_mov=hook, sfx_at=sfx_at, tag="-محسن")
    # proof قبل الكابشن (يكشف ما يحجبه الكابشن) وبعده
    pre_proof = proof_system(rep2["قبل_الكابشن"])
    proof2 = proof_system(final2, expect={"width": 720, "height": 1280, "fps": 24})
    meta("proof قبل/بعد الكابشن",
         f"قبل: سواد {pre_proof['سواد_ثانية']} تجميد {pre_proof['تجميد_ثانية']}؛ "
         f"بعد: سواد {proof2['سواد_ثانية']} تجميد {proof2['تجميد_ثانية']}",
         "اعتماد الأسوأ من الفحصين لا الأجمل",
         f"نهائي {proof2['verdict']} {proof2['درجة_من_10']}/10")
    eval2 = evaluate(manifest, keeps2, proposals2, proof2,
                     segment_rms_final(final2, manifest, keeps2),
                     tc.caption_qc(ass2))
    report = {"بيان": manifest, "proof_خام": {k: raw_proof[k] for k in
              ("verdict", "درجة_من_10", "فترات_السواد", "فترات_التجميد",
               "أطول_صمت_ثانية", "علو")},
              "تفريغ": {"جمل": len(sentences), "كلمات": words,
                        "منخفضة_الثقة": low, "قاموس": gloss_rep,
                        "نصوص": [s["text"] for s in sentences]},
              "أساس": eval1, "محسّن": eval2,
              "رندر_محسّن": {"تنظيف": rep2["تنظيف"], "مؤثر": rep2["مؤثر"],
                             "تطبيع": rep2["تطبيع"]},
              "proof_قبل_الكابشن": {k: pre_proof[k] for k in
              ("verdict", "درجة_من_10", "سواد_ثانية", "تجميد_ثانية")},
              "مدة_نهائي_فعلية": round(dur(final2), 3),
              "سجل_تحسين_ذاتي": META}
    with open(os.path.join(HERE, "تقرير-الاختبار-الشامل.json"), "w",
                           encoding="utf-8") as _f2_file:
        json.dump(report, _f2_file, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "سجل-تحسين-ذاتي.json"), "w",
                         encoding="utf-8") as _f2_file:
        json.dump(META, _f2_file, ensure_ascii=False, indent=1)
    print(json.dumps({"أساس": eval1, "محسّن": eval2}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
