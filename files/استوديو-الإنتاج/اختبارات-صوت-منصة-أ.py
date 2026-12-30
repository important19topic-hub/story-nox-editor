#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات القسم (أ) من حزمة مهارات المونتاج — ثلاثة بنود:
1) loudnorm تمريرتان (قياس ثم measured_*) وبعدها aresample=48000.
2) amix بـ normalize=0 + ضبط مستويات يدوي + limiter.
3) أهداف العلو إعداد حسب المنصة (يوتيوب/ريلز -14/-1، الافتراضي -16/-1.5).
كل بند: فحص ساكن على مواضع الاستدعاء + فحص وظيفي على صوت مولّد فعلي."""
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FAIL = []


def check(name, cond, detail=""):
    print(f"[{'ناجح' if cond else 'فاشل'}] {name}" + (f" — {detail}" if detail else ""))
    if not cond:
        FAIL.append(name)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[:4]}: {r.stderr[-600:]}")
    return r


# ---------- فحص ساكن: مواضع الاستدعاء في الملفين المذكورين في الحزمة ----------
for fname in ("برنامج-المونتاج.py", "studio.py"):
    src = open(os.path.join(HERE, fname), encoding="utf-8").read()
    # بند 1: لا loudnorm بتمريرة واحدة مكتوب حرفيًا في موضع الاستدعاء
    check(f"{fname}: لا loudnorm حرفي بتمريرة واحدة",
          not re.search(r"loudnorm=I=", src))
    check(f"{fname}: يستخدم قياس loudnorm قبل التطبيق",
          "measure_loudnorm" in src and "loudnorm_filter" in src)
    # بند 2: كل amix فيه normalize=0 (مباشرة أو عبر amix_filter)
    bare = [m for m in re.findall(r"amix=[^\"']*", src) if "normalize=0" not in m]
    check(f"{fname}: كل amix بـ normalize=0", not bare, str(bare))
    # بند 3: لا هدف علو مثبّت حرفيًا، بل إعداد منصة
    check(f"{fname}: هدف العلو من إعداد المنصة لا رقم مثبّت",
          "I=-16" not in src and "platform" in src)

# ---------- الوحدة المشتركة ----------
spec = importlib.util.find_spec("صوت_منصة") or importlib.util.find_spec("صوت-منصة")
check("وحدة صوت-منصة موجودة", spec is not None)
if spec is None:
    print(f"\nالمجموع: فشل {len(FAIL)}")
    sys.exit(1)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# بند 3 وظيفيًا
check("هدف يوتيوب -14/-1", mod.loudness_target("youtube")[:2] == (-14.0, -1.0),
      str(mod.loudness_target("youtube")))
check("هدف ريلز -14/-1", mod.loudness_target("reels")[:2] == (-14.0, -1.0))
check("هدف shorts/تيك-توك -14/-1",
      mod.loudness_target("shorts")[:2] == (-14.0, -1.0)
      and mod.loudness_target("تيك-توك")[:2] == (-14.0, -1.0))
check("الافتراضي يبقى -16/-1.5 (لا فرض -14)",
      mod.loudness_target()[:2] == (-16.0, -1.5)
      and mod.loudness_target("default")[:2] == (-16.0, -1.5))
try:
    mod.loudness_target("منصة-مجهولة")
    check("منصة مجهولة تُرفض صراحة", False)
except ValueError:
    check("منصة مجهولة تُرفض صراحة", True)

# بند 2 وظيفيًا: صيغة amix
f = mod.amix_filter(2, duration="first", weights="0.7 1")
check("amix_filter فيه normalize=0 والأوزان وlimiter",
      "normalize=0" in f and "weights=0.7 1" in f and "alimiter" in f, f)

with tempfile.TemporaryDirectory() as td:
    # صوت مولّد: نغمة 440Hz بمستوى منخفض معلوم
    src = os.path.join(td, "in.wav")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "sine=frequency=440:sample_rate=44100:duration=3",
         "-af", "volume=0.1", src])

    # بند 1 وظيفيًا: قياس ثم تطبيق measured_* ثم aresample=48000
    measured = mod.measure_loudnorm(["-i", src], platform="youtube")
    check("القياس أعاد measured_* كاملة",
          all(k in measured for k in
              ("input_i", "input_tp", "input_lra", "input_thresh",
               "target_offset")), str(measured))
    chain = mod.loudnorm_filter("youtube", measured)
    check("سلسلة التطبيق فيها measured_* وlinear وaresample=48000 أخيرًا",
          "measured_I=" in chain and "measured_TP=" in chain
          and "linear=true" in chain and chain.endswith("aresample=48000"),
          chain)
    out = os.path.join(td, "out.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", chain, out])
    probe = run(["ffprobe", "-v", "error", "-show_entries",
                 "stream=sample_rate", "-of", "csv=p=0", out]).stdout.strip()
    check("معدل عينات الناتج 48000 لا 192000", probe == "48000", probe)
    after = mod.measure_loudnorm(["-i", out], platform="youtube")
    check("علو الناتج قرب هدف يوتيوب -14 (±1 LUFS)",
          abs(float(after["input_i"]) - (-14.0)) <= 1.0,
          f"input_i={after['input_i']}")
    check("ذروة الناتج لا تتجاوز -1 dBTP (+0.1 تسامح قياس)",
          float(after["input_tp"]) <= -0.9, f"input_tp={after['input_tp']}")

    # بند 2 وظيفيًا: مدخلان أحدهما صامت لا يخفضان الصوت 6dB
    def max_db(path, af=None):
        cmd = ["ffmpeg", "-i", path]
        if af:
            cmd += ["-af", af]
        cmd += ["-f", "null", "-"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        # volumedetect منفصل أدق
        cmd2 = ["ffmpeg", "-i", path]
        if af:
            cmd2 += ["-filter_complex", af, "-map", "[a]"]
        cmd2 += ["-af", "volumedetect", "-f", "null", "-"]
        r = subprocess.run(cmd2, capture_output=True, text=True)
        m = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
        return float(m.group(1)) if m else None

    silent = os.path.join(td, "silent.wav")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "anullsrc=r=44100:cl=mono", "-t", "3", silent])
    single = max_db(src)
    mixed_path = os.path.join(td, "mixed.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", silent,
         "-filter_complex",
         f"[0:a][1:a]{mod.amix_filter(2, duration='first')}[a]",
         "-map", "[a]", mixed_path])
    mixed = max_db(mixed_path)
    check("amix مع صامت لا يخفض المستوى ~6dB",
          single is not None and mixed is not None and mixed >= single - 1.0,
          f"single={single} mixed={mixed}")

print(f"\nالمجموع: {'الكل ناجح' if not FAIL else 'فشل ' + str(len(FAIL)) + ': ' + '، '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
