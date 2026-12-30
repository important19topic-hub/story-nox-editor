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

# ---------- regression 2fbc762: بلا مسار صوت / صوت صامت تمامًا ----------
# كانا يعملان في f7d9aa4؛ بلا مسار = تصدير بلا فلاتر صوت،
# وصامت (قياس -inf) = تخطّي loudnorm مع إبلاغ المستخدم، لا استثناء.
import contextlib
import io
import json as _json

_spec2 = importlib.util.spec_from_file_location(
    "برنامج_المونتاج", os.path.join(HERE, "برنامج-المونتاج.py"))
_editor = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(_editor)


def _streams(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
             "-of", "csv=p=0", path])
    return r.stdout.split()


with tempfile.TemporaryDirectory() as td:
    noaudio = os.path.join(td, "noaudio.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "color=c=black:s=320x240:r=24:d=1", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", noaudio])
    silentv = os.path.join(td, "silent.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "color=c=black:s=320x240:r=24:d=1", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=stereo", "-t", "1", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", silentv])

    for label, src, want_audio in (("بلا مسار صوت", noaudio, False),
                                   ("صوت صامت تمامًا", silentv, True)):
        out = os.path.join(td, f"vc-{want_audio}.mp4")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), \
                    contextlib.redirect_stderr(buf):
                _editor.voice_cleanup(src, out)
            ok = os.path.isfile(out) and (("audio" in _streams(out)) == want_audio)
            check(f"voice_cleanup {label}: يصدّر بلا استثناء", ok,
                  f"streams={_streams(out) if os.path.isfile(out) else 'لا ملف'}")
        except Exception as e:  # regression: RuntimeError/Numerical out of range
            check(f"voice_cleanup {label}: يصدّر بلا استثناء", False, repr(e))
        if want_audio:
            check("voice_cleanup صامت: يُبلَّغ المستخدم بتخطي loudnorm",
                  "صامت" in buf.getvalue() and "loudnorm" in buf.getvalue(),
                  buf.getvalue().strip()[-200:])

        odir = os.path.join(td, f"batch-{want_audio}")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), \
                    contextlib.redirect_stderr(buf):
                outs = _editor.batch_platforms(src, odir)
            ok = len(outs) == 3 and all(
                os.path.isfile(o) and (("audio" in _streams(o)) == want_audio)
                for o in outs)
            check(f"batch_platforms {label}: يصدّر الثلاثة بلا استثناء", ok)
        except Exception as e:
            check(f"batch_platforms {label}: يصدّر الثلاثة بلا استثناء",
                  False, repr(e))
        if want_audio:
            check("batch_platforms صامت: يُبلَّغ المستخدم بتخطي loudnorm",
                  "صامت" in buf.getvalue() and "loudnorm" in buf.getvalue(),
                  buf.getvalue().strip()[-200:])

    # نفس الحالتين: overlay_broll بصوت بديل صامت، وbuild_twocam بلا صوت/صامت
    broll = os.path.join(td, "broll.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "color=c=red:s=160x120:r=24:d=2", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", broll])
    silent_wav = os.path.join(td, "silent.wav")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", silent_wav])
    base_big = os.path.join(td, "base-big.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "color=c=black:s=720x1280:r=24:d=1", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=stereo", "-t", "1", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", base_big])
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            _editor.overlay_broll(base_big, broll, os.path.join(td, "ov.mp4"),
                                  start=0.2, end=0.8, audio=silent_wav,
                                  seconds=1)
        check("overlay_broll صوت بديل صامت: يصدّر بلا استثناء",
              os.path.isfile(os.path.join(td, "ov.mp4")))
    except Exception as e:
        check("overlay_broll صوت بديل صامت: يصدّر بلا استثناء", False, repr(e))
    check("overlay_broll صامت: يُبلَّغ المستخدم بتخطي loudnorm",
          "صامت" in buf.getvalue() and "loudnorm" in buf.getvalue(),
          buf.getvalue().strip()[-200:])

    for label, cam in (("بلا مسار صوت", noaudio), ("صامت", silentv)):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), \
                    contextlib.redirect_stderr(buf):
                _editor.build_twocam(cam, cam, os.path.join(td, "two.mp4"),
                                     switch_at=0.5, length=1.0)
            check(f"build_twocam {label}: يصدّر بلا استثناء",
                  os.path.isfile(os.path.join(td, "two.mp4")))
        except Exception as e:
            check(f"build_twocam {label}: يصدّر بلا استثناء", False, repr(e))

    # studio.py: مشهد بلا sfx ولا voiceover = صوت صامت تمامًا في raw
    script = os.path.join(td, "script.json")
    with open(script, "w", encoding="utf-8") as f:
        _json.dump({"width": 270, "height": 480, "fps": 24,
                    "scenes": [{"duration": 1.0, "type": "figure",
                                "text": "اختبار", "sfx": "none"}]}, f,
                   ensure_ascii=False)
    r = subprocess.run([sys.executable, os.path.join(HERE, "studio.py"),
                        script, "-o", os.path.join(td, "studio.mp4")],
                       capture_output=True, text=True)
    check("studio.py صوت صامت: يصدّر بلا استثناء",
          r.returncode == 0 and os.path.isfile(os.path.join(td, "studio.mp4")),
          (r.stdout + r.stderr).strip()[-300:])
    check("studio.py صامت: يُبلَّغ المستخدم بتخطي loudnorm",
          "صامت" in (r.stdout + r.stderr)
          and "loudnorm" in (r.stdout + r.stderr),
          (r.stdout + r.stderr).strip()[-200:])

# ---------- خط عربي داخل الريبو + raqm صريح ----------
# سبب فشل CI الحقيقي: FONT_CANDIDATES كلها خارج الريبو فسقط إلى
# load_default بلا تشكيل ثم KeyError عند direction=rtl.
_studio_src = open(os.path.join(HERE, "studio.py"), encoding="utf-8").read()
check("studio.py: أول FONT_CANDIDATES خط داخل الريبو بمسار نسبي من HERE",
      '"..", "مكتبة-ملحقات-Story-Nox"' in _studio_src
      and "Cairo-ExtraBold.ttf" in _studio_src)
check("studio.py: لا load_default ولا rtl_kwargs",
      "load_default" not in _studio_src and "rtl_kwargs" not in _studio_src)
_spec3 = importlib.util.spec_from_file_location(
    "studio_font", os.path.join(HERE, "studio.py"))
_studio = importlib.util.module_from_spec(_spec3)
_spec3.loader.exec_module(_studio)
check("studio.py: أول مرشح موجود فعليًا داخل الريبو",
      os.path.isfile(_studio.FONT_CANDIDATES[0]), _studio.FONT_CANDIDATES[0])
try:
    _f = _studio.font(40)
    _font_ok = _f is not None
except Exception as _e:
    _font_ok = False
    print("font error:", _e)
check("studio.py: font() يرجع خطًا عربيًا حقيقيًا لا افتراضيًا", _font_ok)
print(f"\nالمجموع: {'الكل ناجح' if not FAIL else 'فشل ' + str(len(FAIL)) + ': ' + '، '.join(FAIL)}")
sys.exit(1 if FAIL else 0)
