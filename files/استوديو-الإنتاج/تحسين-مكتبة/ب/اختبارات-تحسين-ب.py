#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تحسين مكتبة ب (Prompt05–08): عينات مولدة بإزاحات معلومة وحالات فشل مقصودة."""
import importlib.util, json, os, struct, subprocess, sys, wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "عينات")
os.makedirs(SAMPLES, exist_ok=True)
RESULTS = []


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def check(name, cond, detail=""):
    RESULTS.append({"اختبار": name, "ناجح": bool(cond), "تفصيل": str(detail)})
    print(("✓" if cond else "✗"), name, detail)


def write_wav(name, x, sr=16000):
    p = os.path.join(SAMPLES, name)
    x = np.clip(x, -1, 1)
    with wave.open(p, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes(struct.pack("<%dh" % len(x), *(x * 32767).astype(np.int16)))
    return p


sync_m = load("sync", "مزامنة-صوتية.py")
road_m = load("road", "خارطة-طريق.py")
ui_m = load("ui", "تدقيق-واجهة.py")
gate_m = load("gate", "بوابة-جودة.py")

# ---- 05: إشارة أم بنبضات شبيهة بالكلام، إزاحات معلومة
rng = np.random.default_rng(7); sr = 16000
master = np.zeros(sr * 16); t = 0.3
while t < 15:
    d = rng.uniform(.15, .5); f = rng.uniform(180, 700); n = int(d * sr)
    master[int(t * sr):int(t * sr) + n] += \
        np.sin(2 * np.pi * f * np.arange(n) / sr) * np.hanning(n) * .7
    t += d + rng.uniform(.1, .6)
ref = write_wav("مرجع.wav", master[:sr * 10])
late = write_wav("أخرى-متأخرة-كسب-منخفض.wav",
                 master[int(1.37 * sr):int(1.37 * sr) + sr * 8] * 0.1)
noise = rng.normal(0, 0.05, sr * 8)  # ضجيج قوي نسبيًا فوق كسب منخفض
noisy = write_wav("أخرى-ضجيج.wav",
                  master[int(2.53 * sr):int(2.53 * sr) + sr * 8] * 0.3 + noise)
partial = write_wav("أخرى-تداخل-جزئي.wav",
                    master[int(8.2 * sr):int(8.2 * sr) + sr * 6] * 0.5)
unrelated = write_wav("أخرى-غريبة.wav", rng.normal(0, 0.2, sr * 8))

r = sync_m.sync(ref, late, fps=25)
check("05 إزاحة 1.37 وكسب -20dB داخل فريم", abs(r["إزاحة_ثانية"] - 1.37) <= 1/25
      and r["حكم_الثقة"] == "عالية", r["إزاحة_ثانية"])
check("05 وضع تلقائي: قص المرجع 1.37 ومشترك 8ث",
      r["وضع"]["قص_بداية_المرجع_ثانية"] == 1.37
      and r["وضع"]["مدة_مشتركة_ثانية"] == 8.0, r["وضع"])
r = sync_m.sync(ref, noisy, fps=25)
check("05 ضجيج: إزاحة 2.53 داخل فريم", abs(r["إزاحة_ثانية"] - 2.53) <= 1/25,
      f"{r['إزاحة_ثانية']} ثقة={r['ثقة']}")
r = sync_m.sync(ref, partial, fps=25)
check("05 تداخل جزئي 1.8ث فقط: إزاحة 8.2", abs(r["إزاحة_ثانية"] - 8.2) <= 1/25,
      f"{r['إزاحة_ثانية']} تداخل={r.get('تداخل_ثانية')}")
r = sync_m.sync(late, ref, fps=25)
check("05 إشارة سالبة عند عكس الأدوار", abs(r["إزاحة_ثانية"] + 1.37) <= 1/25,
      r["إزاحة_ثانية"])
r = sync_m.sync(ref, unrelated, fps=25)
check("05 صوت غريب: ثقة منخفضة ولا وضع تلقائي",
      r["حكم_الثقة"] == "منخفضة" and not r["وضع_تلقائي_مسموح"],
      f"ثقة={r['ثقة']} ارتباط={r.get('ارتباط_مطبّع')}")
r = sync_m.sync(ref, unrelated, fps=25, manual_offset=34/25)
check("05 تجاوز يدوي يتخطى الكشف ويوسم يدوي",
      r["حكم_الثقة"] == "يدوي" and r["إزاحة_فريمات"] == 34, r["إزاحة_ثانية"])
cam_a = os.path.join(HERE, "..", "..", "عينات-المراحل", "كاميرا-أ.mp4")
cam_b = os.path.join(HERE, "..", "..", "عينات-المراحل", "كاميرا-ب.mp4")
if os.path.exists(cam_a) and os.path.exists(cam_b):
    r = sync_m.sync(cam_a, cam_b, fps=24)
    check("05 عينة كاميرتين القائمة (إزاحة معلومة 1.25 في demo)",
          abs(abs(r["إزاحة_ثانية"]) - 1.25) <= 1/24,
          f"{r['إزاحة_ثانية']} ثقة={r['ثقة']} {r['حكم_الثقة']}")

# ---- 06: خارطة مرتبة
doc = road_m.build()
check("06 عشرون ميزة بلا أخطاء تحقق", not road_m.validate(doc), road_m.validate(doc))
check("06 ثلاث مشكوك بأولويتها بالضبط", doc["مشكوك_بأولويتها_عدد"] == 3,
      [x["ميزة"] for x in doc["ميزات"] if x["مشكوك_بأولويتها"]])
check("06 غير المنجز قبل المنجز في الأولوية",
      doc["ميزات"][0]["حالة"] != "تم" or all(
          x["حالة"] == "تم" for x in doc["ميزات"]),
      [(x["أولوية"], x["حالة"]) for x in doc["ميزات"][:5]])

# ---- 07: تدقيق واجهة ضد الكود الفعلي
audit = ui_m.audit()
check("07 عشرون بندًا كلها بعنصر وهيورستك وقياس ونمط NLE",
      audit["العدد"] == 20 and all(
          r["عنصر_الواجهة"] and r["هيورستك"] and r["تحسين_قابل_للقياس"]
          and r["نمط_NLE"] for r in audit["بنود"]), f"مثبت={audit['مثبت']}/20")
check("07 أغلب البنود مثبتة في كود الواجهة فعليًا", audit["مثبت"] >= 15,
      [r["تحسين"] for r in audit["بنود"] if r["حالة"] != "مثبت في الكود"])

# ---- 08: بوابة جودة
bad_proj = os.path.join(SAMPLES, "مشروع-جرافيك-ثابت.json")
with open(bad_proj, "w", encoding="utf-8") as _f2_file:
    json.dump({"scenes": [
        {"type": "title", "duration": 4.0, "text": "عنوان ثابت", "keyframes": []},
        {"type": "callout", "duration": 2.0, "keyframes": [{"t": 0}]},
        {"type": "graphic", "duration": 4.0,
         "keyframes": [{"t": 0, "scale": 1}, {"t": 4, "scale": 1.1}]},
        {"start": 0, "end": 5, "caption": "كابشن ثابت مقصود لا يُحسب جرافيك"},
    ]}, _f2_file, ensure_ascii=False)
rep = gate_m.gate(project=bad_proj)
check("08 جرافيك ثابت صفر كي فريم >3ث يفشل البوابة",
      rep["حكم"] == "fail" and rep["جرافيك_ثابت_صفر_كي_فريم"] == 1,
      rep["أسباب_الفشل"])
check("08 كي فريم واحد تحذير وكابشن لا يُحسب ومتحرك يمر",
      len(rep["تحذيرات"]) == 1 and len(rep["جرافيك"]) == 3, rep["تحذيرات"])
good_proj = os.path.join(SAMPLES, "مشروع-جرافيك-متحرك.json")
with open(good_proj, "w", encoding="utf-8") as _f2_file:
    json.dump({"scenes": [{"type": "title", "duration": 4.0, "motion": "pop"},
                          {"type": "graphic", "duration": 3.0,
                           "keyframes": [{"t": 0}, {"t": 3}]}]},
              _f2_file, ensure_ascii=False)
check("08 مشروع متحرك ينجح", gate_m.gate(project=good_proj)["حكم"] == "pass")
template = os.path.join(HERE, "..", "..", "قوالب", "قالب-قصة.json")
if os.path.exists(template):
    rep = gate_m.gate(project=template)
    check("08 قالب القصة القائم (motion معلن) لا يفشل", rep["حكم"] != "fail",
          rep["حكم"])
silent = os.path.join(SAMPLES, "صامت.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                "-i", "color=c=black:s=320x240:d=2:r=24", "-f", "lavfi",
                "-i", "anullsrc=r=48000:cl=stereo", "-t", "2",
                "-c:v", "libx264", "-c:a", "aac", "-shortest", silent], check=True)
rep = gate_m.gate(video=silent)
check("08 فيديو صامت يفشل LUFS آليًا", rep["حكم"] == "fail", rep["أسباب_الفشل"])
loud_ok = os.path.join(SAMPLES, "علو-مضبوط.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                "-i", "testsrc=s=320x240:d=3:r=24", "-f", "lavfi",
                "-i", "sine=frequency=440:d=3", "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
                "-c:v", "libx264", "-c:a", "aac", "-shortest", loud_ok], check=True)
rep = gate_m.gate(video=loud_ok)
check("08 فيديو مضبوط -16 LUFS يقاس ولا يفشل",
      rep["حكم"] != "fail" and rep["علو"]["LUFS"] is not None,
      f"{rep['حكم']} {rep['علو']}")

summary = {"ناجح": sum(1 for r in RESULTS if r["ناجح"]), "الكل": len(RESULTS),
           "نتائج": RESULTS}
with open(os.path.join(HERE, "نتائج-اختبارات-ب.json"), "w",
                        encoding="utf-8") as _f2_file:
    json.dump(summary, _f2_file, ensure_ascii=False, indent=1)
print(f"\n{summary['ناجح']}/{summary['الكل']} ناجح")
sys.exit(0 if summary["ناجح"] == summary["الكل"] else 1)
