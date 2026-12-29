#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات شاملة ج: وحدات الخط الموحد بلا تفريغ (بايثون النظام).
تشغيل: python3 اختبارات-شامل-ج.py  — خروج 0 = كلها ناجحة."""
import importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDIO)
import audio as audiomod  # noqa: E402
import proof as proofmod  # noqa: E402

def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    spec.loader.exec_module(m); return m

tc = _load("tc", os.path.join(STUDIO, "تفريغ-وقص.py"))
pr = _load("pr", os.path.join(STUDIO, "طبقة-نظام-البرومبتات.py"))
pipe = _load("pipe", os.path.join(HERE, "خط-موحد-ج.py"))

PASS = FAIL = 0
def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1; print(f"✓ {name}")
    else:
        FAIL += 1; print(f"✗ {name} {detail}")

def sent(a, b, text):
    ws = text.split(); step = (b - a) / len(ws)
    return {"start": a, "end": b, "text": text,
            "words": [{"word": w, "start": round(a + i * step, 3),
                       "end": round(a + (i + 1) * step, 3), "prob": 0.9}
                      for i, w in enumerate(ws)]}

# 1) طبقة البرومبتات: مكتب كامل + بوابات
reg = pr.registry()
check("16 برومبتًا و16 إيجنت و10 خطوات و10 مهارات",
      (len(reg["prompts"]), len(reg["agents"]), len(reg["playbook"]),
       len(reg["skills"])) == (16, 16, 10, 10))
check("Ask for an edit يرفض الفارغ",
      not pr.EditRequest("  ").validate() and pr.EditRequest("قص عند 3ث", 3).validate())
check("موافقة هاتف تعتمد الجاهز فقط",
      pr.PhoneApproval(["أ", "ب", "ج"]).approve_all({"أ", "ج"}) == ["أ", "ج"])
check("Keep going يتوقف عند تحقق المعيار",
      pr.keep_going(lambda r: r, lambda r: r >= 3)["rounds"] == 3)
check("فيدباك مؤثرات خافتة وظلمة",
      pr.feedback_sfx_too_low(-16, -40)["too_low"]
      and pr.feedback_dark(0.05)["dark"] and not pr.feedback_dark(0.5)["dark"])
try:
    pr.pick_from_twenty(["أ"], ["ب"], [5]); check("اختيار خارج العشرين يرفع", False)
except ValueError:
    check("اختيار خارج العشرين يرفع", True)

# 2) مقترح القص: فخاخ
sents = [sent(0, 3, "سمعت طرقة على الباب في نص الليل"),
         sent(3.5, 6.5, "سمعت طرقة على الباب في نص الليل"),   # معادة متجاورة
         sent(7, 9.5, "كنت خايف افتح الباب"),
         sent(20, 22.5, "كنت خايف افتح الباب")]               # لازمة بعيدة
props = tc.detect(sents, 25.0)
keeps = tc.keep_ranges(25.0, props)
check("المحاولة الأولى تُقص واللازمة البعيدة تُبقى",
      pipe.kept_pct({"بداية": 0, "نهاية": 3}, keeps) < 5
      and pipe.kept_pct({"بداية": 20, "نهاية": 22.5}, keeps) > 95,
      str((props, keeps)))
check("اللازمة معلّمة مراجعة فقط بثقة منخفضة",
      any(p["confidence"] < 0.82 and p["start"] >= 7 for p in props))
stut = [sent(0, 2, "كنت كنت خايف افتح")]
check("تعثر كلمة متجاورة يُقترح بثقة عالية",
      any(p["type"] == "تعثر" and p["confidence"] >= 0.82
          for p in tc.detect(stut, 2.0)))
fill = [sent(0, 3, "يعني سمعت صوت من ورا الباب")]
check("حشو اللهجة مراجعة فقط لا قص آلي",
      all(p["confidence"] < 0.82 for p in tc.detect(fill, 3.0)
          if p["type"] == "حشو محتمل"))
check("اقتراح تالف لا يسقط keep_ranges",
      tc.keep_ranges(10, [{"start": "x"}, None, {"start": 2, "end": 3,
                                                  "confidence": 0.9}])
      == [(0.0, 2.0), (3.0, 10.0)])
check("remap داخل قص = None وداخل إبقاء صحيح",
      tc.remap_time(2.5, [(0, 2), (3, 10)]) is None
      and tc.remap_time(4, [(0, 2), (3, 10)]) == 3.0)

# 3) أدوات الجولة المحسّنة
gains, med = pipe.leveling_gains([-40.0, -20.0, -8.0, -70.0])
check("تسوية: خافت يُرفع بسقف، عالٍ يُخفض، صمت لا يُرفع",
      gains[0] == 14.0 and gains[2] == -10.0 and gains[3] == 0.0, str(gains))
check("إعادة توقيت فترة عيب عبر قص",
      pipe.remap_interval(5, 9, [(0, 4), (6, 12)]) == [[4.0, 7.0]])
import numpy as np
audio = np.zeros(16000 * 3, dtype=np.float32)
audio[16000:16000 + 8000] = 0.3 * np.sin(np.arange(8000) * 0.3)  # كلام من 1.0ث
long_sent = [{"start": 0.0, "end": 1.5, "text": "كنت",
              "words": [{"word": "كنت", "start": 0.0, "end": 1.5, "prob": 0.6}]}]
fixed, log = pipe.onset_correct(long_sent, audio)
check("بداية كلمة ممتدة تُزاح لبداية الطاقة",
      fixed[0]["words"][0]["start"] >= 0.9 and log, str((fixed, log)))

# 4) كابشن + QC
with tempfile.TemporaryDirectory() as td:
    ass = os.path.join(td, "c.ass")
    n, rep = tc.build_ass(sents[1:3], [(3.5, 9.5)], ass, width=720,
                          height=1280, return_report=True, total_s=6.0)
    qc = tc.caption_qc(ass)
    check("كابشن أحداثه سليمة وهوامشه آمنة",
          n > 0 and qc["ناجح"] and rep["هامش_أيمن"] >= 90, str((rep, qc)))

# 5) صوت: سقف مؤثر لا يُتجاوز
gain, cap = audiomod.sfx_gain_db(-41.0, voice_lufs=-16.0)
check("كسب مؤثر خافت محدود ولا يتجاوز السقف",
      gain <= 6.0 and -41.0 + gain <= cap + 0.01, f"{gain} {cap}")
gain2, cap2 = audiomod.sfx_gain_db(-5.0, voice_lufs=-16.0)
check("مؤثر صاخب يُخفض تحت الراوي", -5.0 + gain2 <= cap2 + 0.01)

# 6) proof يحكم على الصامت/الأسود بالفشل ولا يمرره
with tempfile.TemporaryDirectory() as td:
    bad = os.path.join(td, "bad.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=black:s=720x1280:r=24:d=3",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                    "-t", "3", "-c:v", "libx264", "-c:a", "aac", "-shortest", bad],
                   check=True)
    rep = proofmod.proof(bad, outdir=td, expect={"width": 720, "height": 1280})
    check("proof يفشل الأسود الصامت صراحة",
          rep["verdict"] == "fail" and rep["سواد_ثانية"] > 2, str(rep["أسباب_الفشل"]))

print(f"\nالنتيجة: {PASS} ناجح / {FAIL} فاشل")
sys.exit(1 if FAIL else 0)
