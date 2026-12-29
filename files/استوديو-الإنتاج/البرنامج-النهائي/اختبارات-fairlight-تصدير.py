#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات Fairlight للتصدير (EQ ستة نطاقات + Compressor/Gate/
Limiter + Mixer): صيغ حالة/JSON واجهة برنامج.py، تحقق صارم برفض
مسمّى وصفر ناتج، هوية opt-in بلا ملفات، إحلال ذري وفيديو منسوخ.

برهان صوتي مقاس على مولّد موسوم (lavfi sine بذروة معلومة،
قياس volumedetect على مقطع مستقر بعد 0.5ث) — العتبات معلنة
قبل التشغيل:
  EQ peaking +12dB@1kHz Q1: كسب 1kHz ‏+12±1.5dB، وكسب 100Hz ≤+3dB
  EQ lowshelf +12dB@100Hz: كسب 50Hz ≥+9dB، وكسب 4kHz ≤+2dB
  Compressor عتبة ‎-20dB نسبة 4 على ذروة ‎-6dBFS: متوسط مستقر
    ‎-19.5±2.5dB وذروة ‎-16.5±2.5dB؛ وmakeup ‏+6 يرفع المتوسط
    إلى ‎-13.5±2.5dB
  Gate عتبة ‎-30dB range ‏-40dB: مقطع ‎-50dBFS يخفت ≥25dB،
    ومقطع ‎-10dBFS يبقى ضمن ±2dB
  Limiter سقف ‎-6dB على 0dBFS: ذروة بين ‎-8 و‎-5.5dBFS
  Mixer MAIN ‏-6dB: متوسط ‎-6±0.7dB؛ Pan يمين كامل: يسار يخفت
    ≥40dB ويمين ضمن ±1.5dB؛ Mute رئيسي: ذروة ≤‎-60dBFS
  الفيديو: streamhash لقناة الفيديو قبل/بعد متطابق (copy فعلي)
  clips[] لكل كليب في نافذته: مصدر 6ث بنغمات/مستوى موسومة
    (500Hz ‏[0,2]، 1000Hz فجوة [2,3]، 2000Hz ‏[3,5]،
    1000Hz فجوة [5,6]، الكل ذروة ‎-20dBFS): نافذة a ‏EQ
    ‏+12dB@500Hz كسبها +12±1.5dB، نافذة b ‏Mixer ‎-12dB
    كسبها ‎-12±0.7dB، والفجوتان هوية ضمن ±0.7dB؛ Pan أحادي
    في نافذة يخرج ستيريو وفجوته مكررة متساوية القناتين
التشغيل: python3 اختبارات-fairlight-تصدير.py"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "fairlight_export", os.path.join(HERE, "fairlight-تصدير.py"))
fl = importlib.util.module_from_spec(_spec)
sys.modules["fairlight_export"] = fl
_spec.loader.exec_module(fl)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def rejects(name, spec, needle=""):
    try:
        fl.fairlight_plan(spec)
    except fl.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


TMP = tempfile.mkdtemp(prefix="fairlight-اختبار-")


def make_src(path, freq=1000, peak_db=-20, dur=2, channels=2,
             sr=48000, video=True):
    """مصدر مولّد موسوم: sine بذروة معلومة (lavfi sine ذروته
    ‎-18.06dBFS فالكسب 8×10^(dB/20)) + فيديو لون ثابت اختياري."""
    gain = 8 * 10 ** (peak_db / 20)
    layout = "stereo" if channels == 2 else "mono"
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if video:
        cmd += ["-f", "lavfi", "-i",
                f"color=c=0x204060:s=64x64:r=10:d={dur}"]
    cmd += ["-f", "lavfi", "-i",
            f"sine=frequency={freq}:sample_rate={sr}:d={dur}",
            "-af", f"volume={gain},aformat=channel_layouts={layout}"]
    if video:
        cmd += ["-c:v", "libx264", "-crf", "18", "-preset",
                 "veryfast", "-pix_fmt", "yuv420p", "-shortest"]
    cmd += ["-c:a", "aac", "-b:a", "192k", path]
    r = subprocess.run(cmd, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return path


def measure(path, start=0.5, end=None, channel=None):
    """(متوسط، ذروة) dBFS على مقطع مستقر، قناة واحدة اختياريًا."""
    chain = []
    if channel is not None:
        chain.append(f"pan=mono|c0=c{channel}")
    chain.append(f"atrim=start={start}" + (f":end={end}" if end
                                            else ""))
    chain.append("volumedetect")
    p = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af",
                        ",".join(chain), "-f", "null", "-"],
                       capture_output=True, text=True)
    def grab(key):
        m = re.search(key + r": (-?[\d.]+|-inf) dB", p.stderr)
        return float(m.group(1)) if m else None
    return grab("mean_volume"), grab("max_volume")


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def streamhash(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                        "-map", "0:v:0", "-c", "copy", "-f",
                        "streamhash", "-hash", "sha256", "-"],
                       capture_output=True, text=True)
    return p.stdout.strip()


# ------------------------------------------------------------ خطة/هوية
check("None هوية بلا مراحل",
      fl.fairlight_plan(None)["applied"] is False
      and fl.fairlight_plan(None)["stages"] == [])
check("mixer افتراضي هوية (كسب فعّال 1)",
      fl.fairlight_plan({"mixer": {}})["identity"] is True)
check("EQ كسب صفر هوية",
      fl.fairlight_plan({"eq": {"on": True, "bands": [
          {"gain": 0}] * 6}})["identity"] is True)
check("dynamics مطفأة هوية رغم limiter مشغّل",
      fl.fairlight_plan({"dynamics": {"on": False}})["identity"]
      is True)
_lim = fl.fairlight_plan({"dynamics": {}})
check("dynamics افتراضية: limiter الواجهة مشغّل ومعلن بتحذير",
      _lim["stages"] == ["limiter"] and _lim["warnings"]
      and "alimiter=limit=" in _lim["filter"]
      and "level=false" in _lim["filter"], str(_lim["stages"]))
check("comp نسبة 1 بلا makeup هوية",
      fl.fairlight_plan({"dynamics": {
          "comp": {"on": True, "ratio": 1},
          "limiter": {"on": False}}})["identity"] is True)
check("gate range صفر هوية",
      fl.fairlight_plan({"dynamics": {
          "gate": {"on": True, "range": 0},
          "limiter": {"on": False}}})["identity"] is True)

_payload = {"tool": "Story Nox Fairlight EQ + Dynamics",
            "version": 1,
            "eq": {"on": True, "bands": [
                {"type": t, "freq": f, "gain": g, "q": q,
                 "on": True}
                for t, (f, g, q) in zip(
                    fl.BAND_TYPES,
                    [(80, 0, 0.7), (250, 0, 1), (1000, 6, 1),
                     (3500, 0, 1), (8000, 0, 1), (12000, 0, 0.7)])]},
            "dynamics": {"on": True,
                         "comp": {"on": False, "threshold": -18,
                                  "ratio": 3, "attack": 0.01,
                                  "release": 0.25, "makeup": 0},
                         "gate": {"on": False, "threshold": -45,
                                  "attack": 5, "release": 200,
                                  "range": -40},
                         "limiter": {"on": False, "ceiling": -1}},
            "note": "إعدادات معاينة"}
_p = fl.fairlight_plan(_payload)
check("payload الواجهة حرفيًا: EQ فقط وسلسلة equalizer",
      _p["stages"] == ["eq"] and _p["spec_format"] == "payload"
      and "equalizer=f=1000:width_type=q:width=1:gain=6"
      in _p["filter"], _p["filter"])
check("حالة eqdyn المحفوظة (eqOn/bands/comp) مقبولة",
      fl.fairlight_plan({"eqOn": True, "dynOn": False,
                         "bands": [{"gain": 3}] * 6}
                        )["stages"] == ["eq"])
check("حالة mixer المحفوظة وحدها مقبولة",
      fl.fairlight_plan({"A1": {"db": 0}, "A2": {"db": 0},
                         "MAIN": {"db": -6}})["stages"] == ["mixer"])
check("JSON نصي مقبول",
      fl.fairlight_plan(json.dumps({"mixer": {"MAIN": {"db": -3}}})
                        )["spec_format"] == "json")
_eff = fl.mixer_effective(fl._normalize_mixer(
    {"A1": {"db": 0, "pan": -100, "solo": True},
     "A2": {"db": 12}, "MAIN": {"db": 0, "pan": 50}}))
check("mixer effective: Solo يعزل A2 وPan مرجّح+رئيسي",
      _eff["audible"] == ["A1"] and abs(_eff["gain"] - 0.7071) < 1e-9
      and _eff["pan"] == -0.5, str(_eff))

# ------------------------------------------------------------ رفض صارم
rejects("مفتاح مجهول", {"eq": {}, "foo": 1}, "مجهول")
rejects("قاموس فارغ", {}, "غير فارغ")
rejects("tool غريب", {"tool": "X", "eq": {}}, "tool")
rejects("version 2", {"tool": fl.TOOL_NAME, "version": 2,
                      "eq": {}}, "version")
rejects("bands خمسة", {"eq": {"bands": [{}] * 5}}, "ستة")
rejects("type مخالف لموضعه",
        {"eq": {"bands": [{"type": "peaking"}] + [{}] * 5}},
        "مخالف")
rejects("gain خارج ±15",
        {"eq": {"bands": [{}, {}, {"gain": 16}, {}, {}, {}]}},
        "خارج")
rejects("freq خارج 20..20000",
        {"eq": {"bands": [{"freq": 10}] + [{}] * 5}}, "خارج")
rejects("q خارج 0.3..10",
        {"eq": {"bands": [{}, {"q": 20}] + [{}] * 4}}, "خارج")
rejects("comp threshold موجب",
        {"dynamics": {"comp": {"threshold": 3}}}, "خارج")
rejects("comp ratio فوق 20",
        {"dynamics": {"comp": {"ratio": 21}}}, "خارج")
rejects("gate threshold فوق ‎-10",
        {"dynamics": {"gate": {"threshold": -5}}}, "خارج")
rejects("limiter ceiling موجب",
        {"dynamics": {"limiter": {"ceiling": 1}}}, "خارج")
rejects("mixer db فوق +12", {"mixer": {"MAIN": {"db": 13}}},
        "خارج")
rejects("mixer pan خارج ±100", {"mixer": {"A1": {"pan": 101}}},
        "خارج")
rejects("on ليست bool", {"eq": {"on": "yes"}}, "true/false")
rejects("عدد bool مرفوض", {"mixer": {"MAIN": {"db": True}}},
        "ليست عددًا")
rejects("NaN مرفوض", {"mixer": {"MAIN": {"db": float("nan")}}},
        "غير منتهية")
rejects("JSON مفتاح مكرر",
        '{"mixer":{"MAIN":{"db":-3}},"mixer":{"MAIN":{"db":-6}}}',
        "مكرر")
rejects("JSON ثابت NaN", '{"mixer":{"MAIN":{"db":NaN}}}',
        "غير منتهٍ")
try:
    fl.build_filter_chain(
        fl.fairlight_plan({"mixer": {"MAIN": {"pan": 50}}})["state"],
        6)
    check("Pan على 6 قنوات رفض مسمّى", False, "لم يُرفض")
except fl.Reject as e:
    check("Pan على 6 قنوات رفض مسمّى", "6" in str(e), str(e))

# ------------------------------------------------------------ هوية بلا ملفات
src = make_src(os.path.join(TMP, "src.mp4"), 1000, -20)
dst = os.path.join(TMP, "dst.mp4")
rep = fl.apply_fairlight(src, dst, None)
check("هوية: لا ملف ناتج", rep["applied"] is False
      and not os.path.exists(dst))
with open(dst, "wb") as fh:
    fh.write(b"sentinel")
before = sha(dst)
rep = fl.apply_fairlight(src, dst, {"mixer": {}})
check("هوية: dst القائم لم يُلمس",
      rep["applied"] is False and sha(dst) == before)
src_before = sha(src)
rep = fl.apply_fairlight_file(src, None)
check("هوية في المكان: المصدر لم يُلمس",
      rep["applied"] is False and sha(src) == src_before)
try:
    fl.apply_fairlight(src, dst, {"mixer": {"MAIN": {"db": 99}}})
    check("فاسد: رفض وصفر ناتج", False, "لم يُرفض")
except fl.Reject:
    check("فاسد: رفض وdst القائم سليم", sha(dst) == before)

# ------------------------------------------------------------ برهان EQ
eq_peak = {"eq": {"on": True, "bands": [
    {}, {}, {"freq": 1000, "gain": 12, "q": 1}, {}, {}, {}]}}
out = os.path.join(TMP, "eq1k.mp4")
rep = fl.apply_fairlight(src, out, eq_peak)
mean_in, _ = measure(src)
mean_out, _ = measure(out)
check("EQ peaking +12@1k: كسب +12±1.5dB مقاس",
      abs((mean_out - mean_in) - 12) <= 1.5,
      f"in={mean_in} out={mean_out}")
check("فيديو منسوخ: streamhash متطابق",
      rep["video"] == "copy" and streamhash(src) == streamhash(out))
src100 = make_src(os.path.join(TMP, "src100.mp4"), 100, -20)
out100 = os.path.join(TMP, "eq100.mp4")
fl.apply_fairlight(src100, out100, eq_peak)
gain100 = measure(out100)[0] - measure(src100)[0]
check("EQ peaking انتقائية: كسب 100Hz ≤+3dB",
      gain100 <= 3, f"gain={gain100}")
eq_shelf = {"eq": {"on": True, "bands": [
    {"freq": 100, "gain": 12, "q": 0.7}, {}, {}, {}, {}, {}]}}
src50 = make_src(os.path.join(TMP, "src50.mp4"), 50, -20)
out50 = os.path.join(TMP, "shelf50.mp4")
fl.apply_fairlight(src50, out50, eq_shelf)
gain50 = measure(out50)[0] - measure(src50)[0]
src4k = make_src(os.path.join(TMP, "src4k.mp4"), 4000, -20)
out4k = os.path.join(TMP, "shelf4k.mp4")
fl.apply_fairlight(src4k, out4k, eq_shelf)
gain4k = measure(out4k)[0] - measure(src4k)[0]
check("EQ lowshelf +12@100: ‏50Hz ≥+9 و4kHz ≤+2 مقاس",
      gain50 >= 9 and gain4k <= 2,
      f"50Hz={gain50} 4kHz={gain4k}")

# ------------------------------------------------------------ Dynamics
src_m6 = make_src(os.path.join(TMP, "srcm6.mp4"), 1000, -6)
comp = {"dynamics": {"on": True,
                     "comp": {"on": True, "threshold": -20,
                              "ratio": 4, "attack": 0.01,
                              "release": 0.25, "makeup": 0},
                     "limiter": {"on": False}}}
out_c = os.path.join(TMP, "comp.mp4")
fl.apply_fairlight(src_m6, out_c, comp)
mean_c, peak_c = measure(out_c, start=1.0)
check("Compressor: متوسط مستقر ‎-19.5±2.5 وذروة ‎-16.5±2.5",
      abs(mean_c + 19.5) <= 2.5 and abs(peak_c + 16.5) <= 2.5,
      f"mean={mean_c} peak={peak_c}")
comp_mk = json.loads(json.dumps(comp))
comp_mk["dynamics"]["comp"]["makeup"] = 6
out_mk = os.path.join(TMP, "compmk.mp4")
fl.apply_fairlight(src_m6, out_mk, comp_mk)
mean_mk, _ = measure(out_mk, start=1.0)
check("Compressor makeup +6: متوسط ‎-13.5±2.5",
      abs(mean_mk + 13.5) <= 2.5, f"mean={mean_mk}")

gate_src = os.path.join(TMP, "gate-src.mp4")
r = subprocess.run(
    ["ffmpeg", "-v", "error", "-y",
     "-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=48000:d=1",
     "-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=48000:d=1",
     "-filter_complex",
     "[0:a]volume=2.5298,aformat=channel_layouts=stereo[loud];"
     "[1:a]volume=0.0253,aformat=channel_layouts=stereo[quiet];"
     "[loud][quiet]concat=n=2:v=0:a=1[a]",
     "-map", "[a]", "-c:a", "aac", "-b:a", "192k", gate_src],
    capture_output=True)
assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
gate = {"dynamics": {"on": True,
                     "gate": {"on": True, "threshold": -30,
                              "attack": 5, "release": 200,
                              "range": -40},
                     "limiter": {"on": False}}}
out_g = os.path.join(TMP, "gate.mp4")
fl.apply_fairlight(gate_src, out_g, gate)
loud_in, _ = measure(gate_src, 0.5, 1.0)
loud_out, _ = measure(out_g, 0.5, 1.0)
quiet_in, _ = measure(gate_src, 1.5, 2.0)
quiet_out, _ = measure(out_g, 1.5, 2.0)
check("Gate: هادئ ‎-50 يخفت ≥25dB وصاخب ‎-10 ضمن ±2dB",
      quiet_in - quiet_out >= 25
      and abs(loud_out - loud_in) <= 2,
      f"loud {loud_in}->{loud_out} quiet {quiet_in}->{quiet_out}")

src_0 = make_src(os.path.join(TMP, "src0.mp4"), 1000, 0)
lim = {"dynamics": {"on": True,
                    "limiter": {"on": True, "ceiling": -6}}}
out_l = os.path.join(TMP, "lim.mp4")
fl.apply_fairlight(src_0, out_l, lim)
_, peak_l = measure(out_l)
check("Limiter سقف ‎-6: ذروة بين ‎-8 و‎-5.5dBFS",
      -8 <= peak_l <= -5.5, f"peak={peak_l}")

# ------------------------------------------------------------ Mixer
out_m = os.path.join(TMP, "mixgain.mp4")
fl.apply_fairlight(src, out_m, {"mixer": {"MAIN": {"db": -6}}})
gain_m = measure(out_m)[0] - mean_in
check("Mixer MAIN ‎-6dB: كسب ‎-6±0.7 مقاس",
      abs(gain_m + 6) <= 0.7, f"gain={gain_m}")
out_p = os.path.join(TMP, "mixpan.mp4")
fl.apply_fairlight(src, out_p, {"mixer": {"MAIN": {"pan": 100}}})
left = measure(out_p, channel=0)[0]
right = measure(out_p, channel=1)[0]
check("Mixer Pan يمين كامل: يسار ≥40dB أخفت ويمين ±1.5",
      mean_in - left >= 40 and abs(right - mean_in) <= 1.5,
      f"L={left} R={right} in={mean_in}")
out_mute = os.path.join(TMP, "mixmute.mp4")
fl.apply_fairlight(src, out_mute,
                   {"mixer": {"MAIN": {"mute": True}}})
_, peak_mute = measure(out_mute)
check("Mixer Mute رئيسي: ذروة ≤‎-60dBFS",
      peak_mute is not None and peak_mute <= -60,
      f"peak={peak_mute}")
src_mono = make_src(os.path.join(TMP, "mono.m4a"), 1000, -20,
                    channels=1, video=False)
out_mono = os.path.join(TMP, "monopan.m4a")
fl.apply_fairlight(src_mono, out_mono,
                   {"mixer": {"MAIN": {"pan": -100}}})
probe = json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_streams", "-of", "json",
     out_mono], capture_output=True, text=True).stdout)
ch_out = probe["streams"][0]["channels"]
left_m = measure(out_mono, channel=0)[0]
right_m = measure(out_mono, channel=1)[0]
mean_mono_in = measure(src_mono)[0]
check("Mixer Pan أحادي: ناتج ستيريو ويسار كامل يمين صامت",
      ch_out == 2 and abs(left_m - mean_mono_in) <= 1.5
      and mean_mono_in - right_m >= 40,
      f"ch={ch_out} L={left_m} R={right_m} in={mean_mono_in}")

# ------------------------------------------------------------ رفض إدخال/ذرية
src_novid_aud = make_src(os.path.join(TMP, "audonly.m4a"), 1000,
                         -20, video=False)
rep = fl.apply_fairlight(src_novid_aud,
                         os.path.join(TMP, "audout.m4a"),
                         {"mixer": {"MAIN": {"db": -3}}})
check("صوت فقط: يطبق بلا فيديو",
      rep["applied"] and rep["video"] == "none")
src_noaud = os.path.join(TMP, "noaud.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                "-i", "color=c=black:s=64x64:r=10:d=1",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", src_noaud],
               check=True, capture_output=True)
dst_noaud = os.path.join(TMP, "noaud-out.mp4")
try:
    fl.apply_fairlight(src_noaud, dst_noaud,
                       {"mixer": {"MAIN": {"db": -3}}})
    check("بلا صوت: رفض بصفر ناتج", False, "لم يُرفض")
except fl.Reject as e:
    check("بلا صوت: رفض مسمّى بصفر ناتج",
          "لا قناة صوت" in str(e) and not os.path.exists(dst_noaud),
          str(e))
src_22k = make_src(os.path.join(TMP, "src22k.mp4"), 1000, -20,
                   sr=22050)
dst_22k = os.path.join(TMP, "out22k.mp4")
try:
    fl.apply_fairlight(src_22k, dst_22k, {"eq": {"bands": [
        {}, {}, {}, {}, {}, {"freq": 12000, "gain": 6}]}})
    check("تردد فوق نايكويست: رفض بصفر ناتج", False, "لم يُرفض")
except fl.Reject as e:
    check("تردد فوق نايكويست: رفض مسمّى بصفر ناتج",
          "نايكويست" in str(e) and not os.path.exists(dst_22k),
          str(e))
inplace = os.path.join(TMP, "inplace.mp4")
make_src(inplace, 1000, -20)
rep = fl.apply_fairlight_file(inplace,
                              {"mixer": {"MAIN": {"db": -6}}})
check("في المكان ذريًا: كسب ‎-6 مقاس",
      rep["applied"] and rep["output"] == inplace
      and abs(measure(inplace)[0] - (mean_in - 6)) <= 0.7)
inplace_before = sha(inplace)
try:
    fl.apply_fairlight_file(inplace, {"mixer": {"MAIN": {"db": 99}}})
    check("في المكان فاسد: الأصل سليم", False, "لم يُرفض")
except fl.Reject:
    check("في المكان فاسد: الأصل سليم حرفيًا",
          sha(inplace) == inplace_before)
leftovers = [f for f in os.listdir(TMP) if f.startswith(".fairlight-")]
check("لا tmp متبقٍّ بعد كل العمليات", leftovers == [],
      str(leftovers))

# ------------------------------------------------------------ clips[]
_eq500 = {"eq": {"on": True, "bands": [
    {}, {"freq": 500, "gain": 12, "q": 1}, {}, {}, {}, {}]}}
_clips_spec = {"clips": [
    {"clip": "b", "start": 3, "end": 5,
     "state": {"mixer": {"MAIN": {"db": -12}}}},
    {"clip": "a", "start": 0, "end": 2, "state": _eq500}]}
_cp = fl.fairlight_plan(_clips_spec)
check("clips: مرتبة زمنيًا وlegacy=False ومراحل مجمعة وsummary",
      _cp["applied"] and _cp["legacy"] is False
      and _cp["spec_format"] == "clips"
      and [e["clip"] for e in _cp["clips"]] == ["a", "b"]
      and _cp["stages"] == ["eq", "mixer"]
      and _cp["summary"]["clips"] == 2
      and _cp["summary"]["applied_clips"] == 2
      and _cp["summary"]["windows"][0]["stages"] == ["eq"]
      and _cp["state"] is None and _cp["filter"] == "",
      str(_cp["summary"]))
check("clips JSON نصي مقبول",
      fl.fairlight_plan(json.dumps(_clips_spec))["spec_format"]
      == "clips")
check("clips: حالات payload/eqdyn/mixer-state/None/غائبة",
      fl.fairlight_plan({"clips": [
          {"clip": "p", "start": 0, "end": 1, "state": _payload},
          {"clip": "e", "start": 1, "end": 2,
           "state": {"eqOn": True, "dynOn": False,
                     "bands": [{"gain": 3}] * 6}},
          {"clip": "m", "start": 2, "end": 3,
           "state": {"MAIN": {"db": -6}}},
          {"clip": "n", "start": 3, "end": 4, "state": None},
          {"clip": "x", "start": 4, "end": 5}]})
      ["summary"]["applied_clips"] == 3)
check("clips تجاور مسموح وكل محايد/فارغة هوية",
      fl.fairlight_plan({"clips": [
          {"clip": "a", "start": 0, "end": 2,
           "state": {"mixer": {}}},
          {"clip": "b", "start": 2, "end": 4}]})["applied"]
      is False
      and fl.fairlight_plan({"clips": []})["identity"] is True)
_leg = fl.fairlight_plan({"mixer": {"MAIN": {"db": -6}}})
check("legacy: legacy=True وclips فارغة وتحذير برنامج كامل",
      _leg["legacy"] is True and _leg["clips"] == []
      and _leg["summary"]["clips"] == 0
      and any("clips[]" in w for w in _leg["warnings"]),
      str(_leg["warnings"]))
check("legacy هوية/None: بلا تحذير برنامج كامل",
      not any("clips[]" in w for w in
              fl.fairlight_plan({"mixer": {}})["warnings"])
      and fl.fairlight_plan(None)["legacy"] is False)
rejects("clips خلط مع mixer", {"clips": [], "mixer": {}}, "خلط")
rejects("clips خلط مع eqOn", {"clips": [], "eqOn": True}, "خلط")
rejects("clips خلط مع A1", {"clips": [], "A1": {}}, "خلط")
rejects("clips خلط مع tool",
        {"clips": [], "tool": fl.TOOL_NAME}, "خلط")
rejects("clips مفتاح مجهول بجانبها", {"clips": [], "foo": 1},
        "مجهولة")
rejects("clips ليست قائمة", {"clips": {}}, "ليست قائمة")
rejects("clips فوق 64", {"clips": [
    {"clip": f"c{i}", "start": i, "end": i + 0.5}
    for i in range(65)]}, "64")
rejects("clips كليب ليس كائنًا", {"clips": ["a"]}, "ليس كائنًا")
rejects("clips معرف فارغ",
        {"clips": [{"clip": " ", "start": 0, "end": 1}]}, "معرف")
rejects("clips معرف مكرر", {"clips": [
    {"clip": "a", "start": 0, "end": 1},
    {"clip": "a", "start": 1, "end": 2}]}, "مكرر")
rejects("clips نوافذ متداخلة", {"clips": [
    {"clip": "a", "start": 0, "end": 2},
    {"clip": "b", "start": 1, "end": 3}]}, "متداخلة")
rejects("clips مفتاح كليب مجهول", {"clips": [
    {"clip": "a", "start": 0, "end": 1, "foo": 1}]}, "مجهولة")
rejects("clips نافذة غائبة",
        {"clips": [{"clip": "a", "start": 0}]}, "غائبة")
rejects("clips start>=end", {"clips": [
    {"clip": "a", "start": 2, "end": 2}]}, "فارغة")
rejects("clips start سالب", {"clips": [
    {"clip": "a", "start": -1, "end": 2}]}, "خارج")
rejects("clips end فوق 86400", {"clips": [
    {"clip": "a", "start": 0, "end": 86401}]}, "خارج")
rejects("clips start bool", {"clips": [
    {"clip": "a", "start": True, "end": 2}]}, "ليست رقمًا")
rejects("clips end غير منتهٍ", {"clips": [
    {"clip": "a", "start": 0, "end": float("inf")}]}, "غير منتهية")
rejects("clips حالة فاسدة باسم الكليب", {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"mixer": {"MAIN": {"db": 99}}}}]}, "a:")
rejects("clips حالة متداخلة", {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"clips": []}}]}, "متداخلة")
rejects("clips حالة فارغة فاسدة", {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": {}}]},
    "غير فارغ")

# مصدر موسوم 6ث: نغمة/نافذة وفجوتا هوية (ذروة ‎-20dBFS)
seg_src = os.path.join(TMP, "clips-src.mp4")
_gain = 8 * 10 ** (-20 / 20)
_fc = ";".join(
    f"[{i + 1}:a]volume={_gain},"
    f"aformat=channel_layouts=stereo[s{i}]" for i in range(4))
_fc += ";[s0][s1][s2][s3]concat=n=4:v=0:a=1[a]"
r = subprocess.run(
    ["ffmpeg", "-v", "error", "-y",
     "-f", "lavfi", "-i", "color=c=0x204060:s=64x64:r=10:d=6",
     "-f", "lavfi", "-i", "sine=frequency=500:sample_rate=48000:d=2",
     "-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=48000:d=1",
     "-f", "lavfi", "-i", "sine=frequency=2000:sample_rate=48000:d=2",
     "-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=48000:d=1",
     "-filter_complex", _fc, "-map", "0:v", "-map", "[a]",
     "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
     "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", seg_src],
    capture_output=True)
assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
seg_out = os.path.join(TMP, "clips-out.mp4")
rep = fl.apply_fairlight(seg_src, seg_out, _clips_spec)
_ranges = {"a": (0.5, 1.5), "gap1": (2.3, 2.8),
           "b": (3.5, 4.5), "gap2": (5.3, 5.8)}
_d = {k: measure(seg_out, *v)[0] - measure(seg_src, *v)[0]
      for k, v in _ranges.items()}
check("clips مقاس: a ‏EQ +12±1.5 وb ‏Mixer ‎-12±0.7",
      abs(_d["a"] - 12) <= 1.5 and abs(_d["b"] + 12) <= 0.7,
      str(_d))
check("clips مقاس: فجوتا هوية ضمن ±0.7dB",
      abs(_d["gap1"]) <= 0.7 and abs(_d["gap2"]) <= 0.7, str(_d))
check("clips: فيديو منسوخ وsummary/segments فعلية",
      rep["video"] == "copy"
      and streamhash(seg_src) == streamhash(seg_out)
      and rep["summary"]["windows"][0]["start"] == 0
      and rep["summary"]["windows"][1]["end"] == 5
      and [s["clip"] for s in rep["segments"]]
      == ["a", None, "b", None]
      and [s["rendered"] for s in rep["segments"]]
      == [True, False, True, False], str(rep["segments"]))
dst_neutral = os.path.join(TMP, "clips-neutral.mp4")
rep = fl.apply_fairlight(seg_src, dst_neutral, {"clips": [
    {"clip": "a", "start": 0, "end": 2, "state": {"mixer": {}}}]})
check("clips كل محايد: بلا ملف ناتج",
      rep["applied"] is False and not os.path.exists(dst_neutral))
dst_bad = os.path.join(TMP, "clips-bad.mp4")
try:
    fl.apply_fairlight(seg_src, dst_bad, {"clips": [
        {"clip": "a", "start": 0, "end": 2,
         "state": {"mixer": {"MAIN": {"db": -6}}}},
        {"clip": "b", "start": 1, "end": 3}]})
    check("clips متداخل تطبيقًا: صفر ناتج", False, "لم يُرفض")
except fl.Reject:
    check("clips متداخل تطبيقًا: رفض وصفر ناتج",
          not os.path.exists(dst_bad))
try:
    fl.apply_fairlight(seg_src, dst_bad, {"clips": [
        {"clip": "a", "start": 99, "end": 100,
         "state": {"mixer": {"MAIN": {"db": -6}}}}]})
    check("clips start بعد المدة: صفر ناتج", False, "لم يُرفض")
except fl.Reject as e:
    check("clips start بعد المدة: رفض مسمّى وصفر ناتج",
          "مدة" in str(e) and not os.path.exists(dst_bad), str(e))
try:
    fl.apply_fairlight(seg_src, dst_bad, {"clips": [
        {"clip": "a", "start": 1, "end": 1.000001,
         "state": {"mixer": {"MAIN": {"db": -6}}}}]})
    check("clips أضيق من عيّنة: صفر ناتج", False, "لم يُرفض")
except fl.Reject as e:
    check("clips أضيق من عيّنة: رفض مسمّى وصفر ناتج",
          "عيّنة" in str(e) and not os.path.exists(dst_bad), str(e))
seg_clip_end = os.path.join(TMP, "clips-end.mp4")
rep = fl.apply_fairlight(seg_src, seg_clip_end, {"clips": [
    {"clip": "c", "start": 5, "end": 99,
     "state": {"mixer": {"MAIN": {"db": -6}}}}]})
_d_end = measure(seg_clip_end, 5.3, 5.8)[0] \
    - measure(seg_src, 5.3, 5.8)[0]
check("clips end متجاوز: قُص بتحذير وكسب ‎-6±0.7 مقاس",
      any("قُص" in w for w in rep["warnings"])
      and rep["summary"]["windows"][0]["effective_end"] <= 6.1
      and abs(_d_end + 6) <= 0.7,
      f"warn={rep['warnings']} d={_d_end}")
mono4 = make_src(os.path.join(TMP, "mono4.m4a"), 1000, -20,
                 dur=4, channels=1, video=False)
mono4_out = os.path.join(TMP, "mono4-out.m4a")
fl.apply_fairlight(mono4, mono4_out, {"clips": [
    {"clip": "a", "start": 0, "end": 2,
     "state": {"mixer": {"MAIN": {"pan": -100}}}}]})
probe = json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_streams", "-of", "json",
     mono4_out], capture_output=True, text=True).stdout)
_in4 = measure(mono4, 0.5, 1.5)[0]
check("clips Pan أحادي: ستيريو ونافذة يسار وفجوة مكررة متساوية",
      probe["streams"][0]["channels"] == 2
      and abs(measure(mono4_out, 0.5, 1.5, 0)[0] - _in4) <= 1.5
      and _in4 - measure(mono4_out, 0.5, 1.5, 1)[0] >= 40
      and abs(measure(mono4_out, 2.5, 3.5, 0)[0] - _in4) <= 0.7
      and abs(measure(mono4_out, 2.5, 3.5, 1)[0] - _in4) <= 0.7)
inplace_c = os.path.join(TMP, "inplace-clips.mp4")
make_src(inplace_c, 1000, -20)
_before_c = measure(inplace_c, 0.3, 0.9)[0]
rep = fl.apply_fairlight_file(inplace_c, {"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"mixer": {"MAIN": {"db": -6}}}}]})
check("clips في المكان ذريًا: كسب ‎-6±0.7 في النافذة",
      rep["applied"] and rep["output"] == inplace_c
      and abs(measure(inplace_c, 0.3, 0.9)[0]
              - (_before_c - 6)) <= 0.7)
leftovers = [f for f in os.listdir(TMP) if f.startswith(".fairlight-")]
check("clips: لا tmp متبقٍّ", leftovers == [], str(leftovers))

# crossfade حدود النوافذ opt-in: غائب/صفر = قطع صلب حرفيًا،
# و400ms يمزج عبر الهوية داخل النافذة بلا تغيير مدة/وسط/فجوة
for _bad in (-1, 501, "x", True, float("inf")):
    rejects(f"crossfade_ms مرفوضة {_bad!r}",
            {"clips": [], "crossfade_ms": _bad}, "crossfade_ms")
check("crossfade خطة: 50 مقبولة وغائبة صفر",
      fl.fairlight_plan({"clips": [], "crossfade_ms": 50})
      ["crossfade_ms"] == 50
      and fl.fairlight_plan({"clips": []})["crossfade_ms"] == 0)
_xf_spec = {"clips": [{"clip": "a", "start": 1, "end": 3,
                       "state": {"mixer": {"MAIN": {"db": -12}}}}]}
_xf_src = make_src(os.path.join(TMP, "xf-src.mp4"), 1000, -20,
                   dur=4)
for _name, _spec in (("hard", _xf_spec),
                     ("xf", {**_xf_spec, "crossfade_ms": 400})):
    _out = os.path.join(TMP, f"xf-{_name}.mp4")
    _rep = fl.apply_fairlight(_xf_src, _out, _spec)
    _d = {k: measure(_out, *v)[0] - measure(_xf_src, *v)[0]
          for k, v in {"gap": (0.5, 0.9), "edge": (1.0, 1.05),
                       "ramp": (1.15, 1.25), "mid": (1.8, 2.2),
                       "edge2": (2.95, 3.0),
                       "gap2": (3.2, 3.6)}.items()}
    if _name == "hard":
        check("crossfade غائب: قطع صلب ‎-12 عند الحافة حرفيًا",
              abs(_d["edge"] + 12) <= 0.7
              and _rep["summary"]["crossfade_ms"] == 0, str(_d))
    else:
        check("crossfade ‏400ms مقاس: حافة≈هوية ومنحدر وسط "
              "ووسط ‎-12 وفجوات هوية ومدة ثابتة",
              abs(_d["edge"]) <= 1.0 and abs(_d["edge2"]) <= 1.0
              and -7 <= _d["ramp"] <= -2
              and abs(_d["mid"] + 12) <= 0.7
              and abs(_d["gap"]) <= 0.7
              and abs(_d["gap2"]) <= 0.7
              and _rep["summary"]["crossfade_ms"] == 400
              and abs(_rep["duration_s"] - 4) <= 0.1, str(_d))

# crossfade_adjacent opt-in: مزج مباشر بين متجاورين بلا هوية.
# عتبات معلنة قبل التشغيل (مولد موسوم 4ث ذروة -20، a ‏[1,2]
# ‏+6dB وb ‏[2,3] ‏-12dB، منحدر 400ms): عند الحد المشترك وزن
# الحالتين نصف فنحو +1dB في [1.95,2]/[2,2.05] للمباشر، ونحو
# هوية 0±0.7 للمرور بالهوية، وفرق جانبي الحد ≤1.5 (متوسط
# نافذة قياس 50ms وتأخير AAC) لا قفزة لحالة أي طرف؛
# وسطا النافذتين +6/-12±0.7
# والفجوات هوية والمدة ثابتة. كليب هوية بجار -12 يشارك:
# قبل الحد نحو -4dB لا هوية.
_adj_clips = [{"clip": "a", "start": 1, "end": 2,
               "state": {"mixer": {"MAIN": {"db": 6}}}},
              {"clip": "b", "start": 2, "end": 3,
               "state": {"mixer": {"MAIN": {"db": -12}}}}]
_adj_base = {"clips": _adj_clips, "crossfade_ms": 400}
for _bad in ("yes", 1, None):
    rejects(f"crossfade_adjacent غير bool مرفوضة {_bad!r}",
            {**_adj_base, "crossfade_adjacent": _bad},
            "crossfade_adjacent")
rejects("crossfade_adjacent بلا crossfade_ms مرفوضة",
        {"clips": _adj_clips, "crossfade_adjacent": True},
        "crossfade_adjacent")
rejects("crossfade_adjacent بلا زوج متجاور مرفوضة",
        {"clips": [_adj_clips[0]], "crossfade_ms": 400,
         "crossfade_adjacent": True}, "متجاورة")
rejects("crossfade_adjacent بلا clips مرفوضة",
        {"mixer": {"MAIN": {"db": -6}},
         "crossfade_adjacent": True}, "بلا clips")
check("adjacent غائب/False: لا مفاتيح جديدة في الخطة",
      "crossfade_adjacent" not in fl.fairlight_plan(_adj_base)
      and "crossfade_adjacent" not in fl.fairlight_plan(
          {**_adj_base, "crossfade_adjacent": False})
      and "adjacent_pairs" not in fl.fairlight_plan(
          _adj_base)["summary"])
_adj_plan = fl.fairlight_plan(
    {**_adj_base, "crossfade_adjacent": True})
check("adjacent True: خطة تحمل المفتاح والزوج",
      _adj_plan["crossfade_adjacent"] is True
      and _adj_plan["adjacent_pairs"] == [["a", "b"]]
      and _adj_plan["summary"]["adjacent_pairs"] == [["a", "b"]])
_no_out = os.path.join(TMP, "adj-reject.mp4")
try:
    fl.apply_fairlight(_xf_src, _no_out,
                       {**_adj_base, "crossfade_adjacent": "x"})
    check("adjacent فاسد: رفض بصفر ناتج", False, "لم يُرفض")
except fl.Reject:
    check("adjacent فاسد: رفض بصفر ناتج",
          not os.path.exists(_no_out))
for _name, _spec in (("via", _adj_base),
                     ("adj", {**_adj_base,
                              "crossfade_adjacent": True})):
    _out = os.path.join(TMP, f"adj-{_name}.mp4")
    _rep = fl.apply_fairlight(_xf_src, _out, _spec)
    _d = {k: measure(_out, *v)[0] - measure(_xf_src, *v)[0]
          for k, v in {"gap": (0.3, 0.7), "a_mid": (1.35, 1.55),
                       "before": (1.95, 2.0),
                       "after": (2.0, 2.05),
                       "b_mid": (2.45, 2.65),
                       "gap2": (3.3, 3.7)}.items()}
    if _name == "via":
        check("متجاوران عبر الهوية: حد≈هوية ووسطان +6/-12",
              abs(_d["before"]) <= 0.7 and abs(_d["after"]) <= 0.7
              and abs(_d["a_mid"] - 6) <= 0.7
              and abs(_d["b_mid"] + 12) <= 0.7
              and "crossfade_adjacent" not in _rep
              and "crossfade_adjacent" not in _rep["summary"],
              str(_d))
    else:
        check("مزج مباشر مقاس: حد≈+1dB بلا هوية/قفزة "
              "ووسطان وفجوات ومدة ثابتة",
              0.3 <= _d["before"] <= 1.8
              and 0.3 <= _d["after"] <= 1.8
              and abs(_d["before"] - _d["after"]) <= 1.5
              and abs(_d["a_mid"] - 6) <= 0.7
              and abs(_d["b_mid"] + 12) <= 0.7
              and abs(_d["gap"]) <= 0.7
              and abs(_d["gap2"]) <= 0.7
              and abs(_rep["duration_s"] - 4) <= 0.1
              and _rep["adjacent_pairs"] == [["a", "b"]]
              and _rep["summary"]["crossfade_adjacent"] is True,
              str(_d))
_id_out = os.path.join(TMP, "adj-identity.mp4")
fl.apply_fairlight(_xf_src, _id_out, {
    "clips": [{"clip": "a", "start": 1, "end": 2},
              {"clip": "b", "start": 2, "end": 3,
               "state": {"mixer": {"MAIN": {"db": -12}}}}],
    "crossfade_ms": 400, "crossfade_adjacent": True})
_d_id = measure(_id_out, 1.95, 2.0)[0] \
    - measure(_xf_src, 1.95, 2.0)[0]
check("كليب هوية داخل زوج يشارك: قبل الحد يخفت نحو -4dB",
      -5.5 <= _d_id <= -2.5, str(_d_id))

# ------------------------------------------------------------ CLI
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "fairlight-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"mixer":{"MAIN":{"db":-6}}}'],
                   capture_output=True, text=True)
check("CLI خطة: خروج 0 ومرحلة mixer",
      r.returncode == 0
      and json.loads(r.stdout)["stages"] == ["mixer"], r.stdout[:200])
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "fairlight-تصدير.py"),
                    "خطة", "--spec-json",
                    json.dumps(_clips_spec)],
                   capture_output=True, text=True)
check("CLI خطة clips: خروج 0 وspec_format=clips",
      r.returncode == 0
      and json.loads(r.stdout)["spec_format"] == "clips",
      r.stdout[:200])
r = subprocess.run([sys.executable,
                    os.path.join(HERE, "fairlight-تصدير.py"),
                    "خطة", "--spec-json",
                    '{"mixer":{},"mixer":{}}'],
                   capture_output=True, text=True)
check("CLI مفتاح مكرر: خروج 2 وسبب مسمّى",
      r.returncode == 2 and "مكرر" in r.stdout, r.stdout[:200])

print(f"\nالنتيجة: {passed} ناجح، {failed} فاشل، "
      f"المجموع {passed + failed}")
sys.exit(1 if failed else 0)
