#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات معزولة لمراحل 4–7: كل وحدة بأرضية معروفة، بلا شبكة/مدفوع.
ASR الحقيقي يعمل فقط ببيئة asr-venv (وإلا يُتخطى ويُعلن).
  python3 اختبارات-مراحل-4-7.py
  ~/workspace/tools/asr-venv/bin/python اختبارات-مراحل-4-7.py   # + ASR فعلي
"""
import importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
TMP = tempfile.mkdtemp(prefix="stages47-")
RESULTS = []


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


s4 = _load("s4", "مرحلة4-كابشن-وصمت-وأخطاء.py")
s5 = _load("s5", "مرحلة5-مزامنة.py")
s6 = _load("s6", "مرحلة6-بوابة-qa.py")
s7 = _load("s7", "مرحلة7-موشن-رفيع.py")


def check(name, cond, detail=""):
    RESULTS.append({"اختبار": name, "ناجح": bool(cond), "تفصيل": str(detail)[:220]})
    print(("✓" if cond else "✗"), name, "—", str(detail)[:140])


def ff(*args):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *args],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]


def tone_wav(name, expr, dur):
    p = os.path.join(TMP, name)
    ff("-f", "lavfi", "-i", f"aevalsrc={expr}:s=16000:d={dur}", p)
    return p


# ================= مرحلة 4أ: كابشن من تفريغ (معزول) =================
SENTS = [
    {"start": 0.1, "end": 1.7, "text": "سمعت طرق على الباب",
     "words": [{"word": w, "start": round(0.1 + i * .4, 2),
                "end": round(.45 + i * .4, 2), "prob": .95}
               for i, w in enumerate("سمعت طرق على الباب".split())]},
    {"start": 2.0, "end": 2.9, "text": "في في نص الليل",
     "words": [{"word": w, "start": round(2.0 + i * .22, 2),
                "end": round(2.2 + i * .22, 2), "prob": .9}
               for i, w in enumerate("في في نص الليل".split())]},
]
ass = os.path.join(TMP, "cap.ass")
cap = s4.caption_from_transcript(SENTS, 4.0, ass)
check("4أ كابشن ASS أحداث ورقائق سليمة", cap["سليم"] and cap["أحداث"] > 0
      and os.path.getsize(ass) > 200, cap["أحداث"])
check("4أ رقاقة ≤3 كلمات", all(len(c["text"].split()) <= 3
      for c in cap["رقائق"]), [c["text"] for c in cap["رقائق"]])
props = s4.cut_proposals(SENTS, 4.0)
check("4أ كشف تعثر «في في» بثقة", any(p["type"] == "تعثر"
      and p["confidence"] >= 0.8 for p in props), props)
try:
    s4.caption_from_transcript([], 4.0, ass); ok = False
except ValueError:
    ok = True
check("4أ تفريغ فارغ يُرفض صراحة", ok)

# ASR حقيقي إن توفرت البيئة
try:
    import faster_whisper  # noqa
    raw_speech = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص",
                              "خام-كلام.mp3")
    tr = s4.transcribe_file(raw_speech, model_size="base")
    words = [w for s in tr["sentences"] for w in s["words"]]
    check("4أ ASR فعلي: جمل وكلمات موقوتة متصاعدة",
          len(tr["sentences"]) >= 2 and len(words) >= 8
          and all(words[i]["start"] <= words[i + 1]["start"] + 0.01
                  for i in range(len(words) - 1)),
          f"{len(tr['sentences'])} جمل، {len(words)} كلمة: "
          + " / ".join(s['text'] for s in tr['sentences'][:3]))
except ImportError:
    print("○ 4أ ASR فعلي متخطى (لا faster-whisper هنا؛ شغّل asr-venv)")

# ================= مرحلة 4ب: قص صمت =================
log = "silence_start: 1.8\nsilence_end: 3.4 | silence_duration: 1.6\n"
check("4ب محلل سجل صمت نقي", s4.parse_silence_log(log, 7) == [(1.8, 3.4)])
plan = s4.silence_cut_plan([(1.8, 3.4), (4.6, 5.8)], 7.0)
check("4ب خطة قص تبقي نَفَسًا وتوفر >1.5ث",
      plan["موفَّر_ثانية"] > 1.5 and plan["قصات"][0][1] <= 3.4 - 0.28 + 0.001,
      plan)
check("4ب صمت قصير لا يُقص", s4.silence_cut_plan([(1.0, 1.3)], 3.0)["قصات"] == [])
wav = tone_wav("sil.wav",
               "if(between(t\\,0\\,1.8)+between(t\\,3.4\\,5)\\,0.35*sin(2*PI*330*t)\\,0)", 5)
sil = s4.silence_intervals(wav)
check("4ب كشف صمت فعلي ~1.8–3.4",
      sil and abs(sil[0][0] - 1.8) < 0.25 and abs(sil[0][1] - 3.4) < 0.25, sil)
cut_out = os.path.join(TMP, "cut.wav")
res = s4.apply_keep_ranges(wav, cut_out,
                           s4.silence_cut_plan(sil, 5.0)["إبقاء"])
check("4ب تنفيذ قص يقصّر المدة فعلًا", res["مدة_الناتج"] < 4.2, res)

# ================= مرحلة 4ج/د: أخطاء صوتية/بصرية =================
import numpy as np
clip = s4.analyze_pcm(np.ones(16000) * 1.0)
check("4ج قصّ صوتي يُكشف", any(i["نوع"] == "قصّ_صوتي" for i in clip["مشاكل"]), clip)
quiet = s4.analyze_pcm(np.zeros(16000))
check("4ج صمت تام يُكشف", any(i["نوع"] == "صوت_شبه_صامت" for i in quiet["مشاكل"]))
clean = s4.analyze_pcm(0.3 * np.sin(2 * np.pi * 330 * np.arange(16000) / 16000))
check("4ج صوت نظيف بلا مشاكل عالية",
      not any(i["شدة"] == "عالية" for i in clean["مشاكل"]), clean)
check("4د محلل سواد نقي", s4.parse_black_log(
    "black_start:1.0 black_end:2.5 black_duration:1.5") == [(1.0, 2.5)])
bad_vid = os.path.join(TMP, "bad.mp4")
ff("-f", "lavfi", "-i", "color=black:size=320x240:rate=25:duration=3",
   "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "3",
   "-c:v", "libx264", "-c:a", "aac", "-shortest", bad_vid)
vis = s4.detect_visual_errors(bad_vid)
check("4د سواد فعلي يُكشف", any(i["نوع"] == "إطارات_سوداء" for i in vis["مشاكل"]), vis["سواد"])
aud = s4.detect_audio_errors(bad_vid)
check("4ج صمت الملف الفعلي يُكشف",
      any(i["نوع"] in ("صوت_شبه_صامت", "صمت_مفرط") for i in aud["مشاكل"]), aud)

# ================= مرحلة 5: مزامنة =================
ref = tone_wav("ref.wav",
               "0.4*sin(2*PI*(220+55*sin(2*PI*0.7*t))*t)"
               "+0.2*sin(2*PI*913*t)*gt(sin(2*PI*1.3*t)\\,0.6)", 9.37)
other = os.path.join(TMP, "other.wav")
ff("-ss", "1.37", "-i", ref, "-af", "volume=0.25", other)
r = s5.sync_cameras(ref, other, fps=25)
check("5 إزاحة 1.37 ضمن فريم وبثقة", abs(r["إزاحة_ثانية"] - 1.37) <= 1 / 25
      and r["ضمن_فريم"] and r["ثقة"] is not None and r["ثقة"] >= 0.4, r)
check("5 وضع تلقائي مطبَّق عند ثقة كافية",
      r["وضع_مطبَّق"] is not None
      and abs(r["وضع_مطبَّق"]["قص_بداية_المرجع_ثانية"] - 1.37) < 0.05,
      r["وضع_مطبَّق"])
neg = os.path.join(TMP, "neg.wav")
ff("-i", ref, "-af", "adelay=2000:all=1,atrim=0:11.37", neg)
rn = s5.sync_cameras(ref, neg, fps=25)  # الأخرى بدأت قبل المرجع بـ2ث
check("5 إزاحة سالبة (الأخرى بدأت قبلًا) ضمن فريم",
      abs(rn["إزاحة_ثانية"] + 2.0) <= 1 / 25 and rn["ضمن_فريم"]
      and rn["وضع_مطبَّق"]["قص_بداية_الأخرى_ثانية"] > 1.9, rn["إزاحة_ثانية"])
alien = tone_wav("alien.wav", "0.4*sin(2*PI*1750*t)*sin(2*PI*0.31*t)", 8)
ra = s5.sync_cameras(ref, alien, fps=25)
check("5 غريب: ثقة موجودة ولا وضع تلقائي",
      ra["ثقة"] is not None and ra["وضع_مطبَّق"] is None
      and ra["سبب_عدم_التطبيق"], f"ثقة={ra['ثقة']} {ra['حكم_الثقة']}")
rm = s5.sync_cameras(ref, other, fps=25, manual_frames=34)
check("5 يدوي: ثقة مقاسة دائمًا لا None",
      rm["ثقة"] is not None and rm["ثقة"] >= 0.4
      and "يدوي" in rm["حكم_الثقة"], rm["ثقة"])
rmb = s5.sync_cameras(ref, other, fps=25, manual_offset=5.0)
check("5 يدوي خاطئ يُوسم مشكوكًا ولا يُطبَّق",
      "مشكوك" in rmb["حكم_الثقة"] and rmb["وضع_مطبَّق"] is None,
      f"ثقة={rmb['ثقة']}")
many = s5.sync_many(ref, [other, alien], fps=25)
check("5 كاميرات متعددة: لكل واحدة ثقة",
      all(c["ثقة"] is not None for c in many["كاميرات"])
      and not many["كلها_قابلة_للوضع"], [c["ثقة"] for c in many["كاميرات"]])

# ================= مرحلة 6: بوابة QA =================
check("6 بلا مدخلات = فشل محظور",
      s6.qa_gate()["حكم"] == "fail" and s6.exit_code(s6.qa_gate()) == 1)
check("6 مشروع مفقود = فشل معلن",
      s6.qa_gate(project="/nonexistent/x.json")["حكم"] == "fail")
static_p = os.path.join(TMP, "static.json")
with open(static_p, "w") as _f2_file:
    json.dump({"scenes": [{"type": "title", "duration": 5.0}]},
              _f2_file)
rs = s6.qa_gate(project=static_p)
check("6 جرافيك ثابت صفر كي فريم >3ث = فشل آلي",
      rs["حكم"] == "fail" and rs["قرار_التصدير"] == "محظور"
      and rs["مراجعة_يدوية_مطلوبة"] is False, rs["أسباب_الفشل"])
anim_p = os.path.join(TMP, "anim.json")
with open(anim_p, "w") as _f2_file:
    json.dump({"scenes": [{"type": "title", "duration": 5.0,
                           "keyframes": [{"t": 0}, {"t": 0.6}]},
                          {"type": "caption", "duration": 5.0}]},
              _f2_file)
check("6 جرافيك متحرك + كابشن ثابت مقصود = ناجح",
      s6.qa_gate(project=anim_p)["حكم"] == "pass")
one_kf = os.path.join(TMP, "onekf.json")
with open(one_kf, "w") as _f2_file:
    json.dump({"scenes": [{"type": "card", "duration": 2.0,
                           "keyframes": [{"t": 0}]}]}, _f2_file)
rw = s6.qa_gate(project=one_kf)
check("6 كي فريم واحد = تحذير، وstrict يحظر (خروج 3)",
      rw["حكم"] == "warn" and s6.exit_code(rw) == 0
      and s6.exit_code(rw, strict=True) == 3
      and s6.qa_gate(project=one_kf, strict=True)["قرار_التصدير"] == "محظور")
silent_vid = os.path.join(TMP, "silent.mp4")
ff("-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=3",
   "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "3",
   "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
   "-shortest", silent_vid)
check("6 تصدير صامت = فشل LUFS آلي",
      s6.qa_gate(video=silent_vid)["حكم"] == "fail")
good_vid = os.path.join(TMP, "good.mp4")
ff("-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=3",
   "-f", "lavfi", "-i", "aevalsrc=0.22*sin(2*PI*(300+60*t)*t):s=48000:d=3",
   "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:v", "libx264",
   "-preset", "veryfast", "-c:a", "aac", "-shortest", good_vid)
rg = s6.qa_gate(video=good_vid, project=anim_p)
check("6 علو مضبوط + جرافيك متحرك = يُصدَّر",
      rg["حكم"] in ("pass", "warn") and rg["قرار_التصدير"] != "محظور",
      f"{rg['حكم']} LUFS={rg['ملخص']['LUFS']}")

# ================= مرحلة 7: موشن رفيع =================
fn, name = s7.get_easing(use="camera_push")
check("7 افتراضي غير خطي ونهايات سليمة",
      name != "linear" and fn(0) == 0 and abs(fn(1) - 1) < 1e-9
      and fn(0.25) != 0.25, name)
try:
    s7.get_easing("linear"); ok = False
except ValueError:
    ok = True
check("7 خطي بلا مبرر مرفوض", ok)
fn2, _ = s7.get_easing("linear", justification="حركة ميكانيكية مقصودة للساعة")
check("7 خطي بمبرر مكتوب مقبول وموسوم", fn2(0.5) == 0.5)
try:
    s7.plan_move(motive=None); ok = False
except ValueError:
    ok = True
check("7 كاميرا بلا مبرر سردي مرفوضة", ok)
try:
    s7.plan_move(kind="static", motive="تصعيد"); ok = False
except ValueError:
    ok = True
check("7 ثبات بلا مبرر ترقب مرفوض", ok)
mv = s7.plan_move()
check("7 حركة مبررة بمنحنى محلول", mv["easing"] == "ease_inout_sine"
      and mv["مبرر_سردي"], mv["easing"])
cont_bad = s7.continuity_check([
    {"name": "أ", "screen_dir": "يمين", "style": "داكن", "shock_words": 2},
    {"name": "ب", "screen_dir": "يسار", "style": "فاتح"}])
check("7 استمرارية تكشف كسر محور وستايلين وكلمتي صدمة",
      not cont_bad["ناجح"] and len(cont_bad["مشاكل"]) >= 3, cont_bad["مشاكل"])
low = s7.evaluate_shot("ضعيفة", {k: 4 for k in
                       ("تكوين", "حركة_وكاميرا", "استمرارية", "نص_وقراءة",
                        "صوت_ومزامنة", "وحدة_ستايل")})
check("7 روبريك تحت 6 = إعادة", low["درجة_من_10"] < 6
      and low["حكم"] == "إعادة", low["درجة_من_10"])
rep7 = s7.stage7_report(
    moves=[{"kind": "push_in", "motive": "تصعيد", "amplitude": 0.12,
            "duration_s": 3.0, "easing": "linear"}],
    scenes=[{"name": "أ", "style": "داكن"}],
    shots=[{"name": "لقطة", "scores": {k: 9 for k in
            ("تكوين", "حركة_وكاميرا", "استمرارية", "نص_وقراءة",
             "صوت_ومزامنة", "وحدة_ستايل")}}])
check("7 خطي واحد يمنع الاعتماد رغم روبريك عالٍ",
      not rep7["قابل_للاعتماد"] and rep7["تدقيق_easing"]["خطي_بلا_مبرر"] == 1)
motion_out = os.path.join(TMP, "motion.mp4")
try:
    rend = s7.render_thin_motion(motion_out, seconds=2.0, w=360, h=640, fps=24)
    check("7 رندر موشن رفيع فعلي بلا ثري دي",
          os.path.getsize(motion_out) > 10000 and rend["ثري_دي"] is False,
          os.path.getsize(motion_out))
except ModuleNotFoundError as e:
    print(f"○ 7 رندر متخطى (لا PIL في هذه البيئة: {e.name}؛ "
          "يعمل ببيئة النظام)")

passed = sum(r["ناجح"] for r in RESULTS)
print(json.dumps({"ناجح": passed, "الكل": len(RESULTS),
                  "نتائج": RESULTS}, ensure_ascii=False, indent=1))
out = os.path.join(HERE, "عينات", "نتائج-اختبارات-4-7.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as _f2_file:
    json.dump({"ناجح": passed, "الكل": len(RESULTS), "نتائج": RESULTS},
              _f2_file, ensure_ascii=False, indent=1)
sys.exit(0 if passed == len(RESULTS) else 1)
