#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات القسم (ب): القص والصوت فقط."""
import importlib.util, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
def load(name, fn):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
fails = []
def check(name, cond, detail=""):
    print(("[ناجح] " if cond else "[فاشل] ") + name + (f" — {detail}" if detail else ""))
    if not cond: fails.append(name)

ed = load("editor_b", "محرر.py")
tc = load("tc_b", "تفريغ-وقص.py")
pf = load("proof_b", "proof.py")

# 1) صمت >0.35 يُقص من منتصفه مع نفس على الطرفين
plan = ed.plan_silence_cuts([(2.0, 4.0)], 6.0) if hasattr(ed, "plan_silence_cuts") else None
check("خطة قص صمت من المنتصف مع نفس", bool(plan) and abs(plan["keep"][0][1] - 2.15) < 0.01
      and abs(plan["keep"][1][0] - 3.85) < 0.01 and len(plan["cuts"]) == 1, str(plan))
plan2 = ed.plan_silence_cuts([(2.0, 2.3)], 6.0) if hasattr(ed, "plan_silence_cuts") else None
check("صمت قصير لا يُقص", bool(plan2) and plan2["cuts"] == [], str(plan2))

# 2) فيد 10-30ms على كل نقطة قص + إعادة ترميز دقيقة لا copy
fc = ed.cut_filter_complex([(0, 2.85), (3.15, 6.0)]) if hasattr(ed, "cut_filter_complex") else ""
check("فيد صوتي 20ms على نقاط القص", fc.count("afade=t=in") >= 2 and "d=0.02" in fc, fc[:200])

# 3) J/L cut
jl = ed.jl_cut_plan(10.0, j=0.4, l=0.0) if hasattr(ed, "jl_cut_plan") else {}
check("J-cut صوت التالية قبل صورتها", jl.get("audio_next_start") == 9.6 and jl.get("video_cut") == 10.0, str(jl))
jl2 = ed.jl_cut_plan(10.0, j=0.0, l=0.5) if hasattr(ed, "jl_cut_plan") else {}
check("L-cut صوت الحالية يستمر بعد صورتها", jl2.get("audio_prev_end") == 10.5, str(jl2))

# 4) الإعادة تُقارن بآخر جملة حقيقية لا الحشو بينهما
def sent(s, e, t):
    ws = t.split(); step = (e - s) / max(1, len(ws))
    return {"start": s, "end": e, "text": t,
            "words": [{"word": w, "start": s + i * step, "end": s + (i + 1) * step} for i, w in enumerate(ws)]}
sents = [sent(0, 2, "فتحت الباب وسمعت صوت أمي يناديني"),
         sent(2.2, 2.6, "امم"),
         sent(3, 5, "فتحت الباب وسمعت صوت أمي يناديني")]
props = tc.detect(sents, 6.0)
dup = [p for p in props if p["type"] == "جملة مكررة" and p["confidence"] >= 0.8]
check("إعادة عبر حشو تُكشف بثقة عالية وتُبقى الأخيرة", bool(dup) and dup[0]["start"] == 0, str(props))

# 5) قياس ebur128 true peak فعلي
with tempfile.TemporaryDirectory() as td:
    wav = os.path.join(td, "t.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "aevalsrc=0.25*sin(2*PI*440*t):duration=2:sample_rate=48000", wav], check=True)
    m = pf.measure_ebur128(wav) if hasattr(pf, "measure_ebur128") else None
    check("ebur128 peak=true يقيس LUFS وtrue peak",
          bool(m) and m["LUFS"] is not None and abs(m["ذروة_dBTP"] - (-12)) < 1.5, str(m))

print("المجموع:", "الكل ناجح" if not fails else f"{len(fails)} فاشل: {fails}")
sys.exit(1 if fails else 0)
