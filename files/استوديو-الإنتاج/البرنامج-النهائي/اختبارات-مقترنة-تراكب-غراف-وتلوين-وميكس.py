#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: تراكب-غراف-كليبات.py + تلوين-وميكس.py
+ تمديد-وجلد.py + تلوين-حر-وسكوب.py + غراف-لكل-كليب.py
(كانت مقترنة بتوكنات/توقيع فقط؛ هنا تمديد وHSL وسكوب وخطة/رندر فعلي).

أعلى مساس بالتصدير: رندر تراكب فعلي صغير (64x64) بترميز واحد،
منحنيات/LUT/.cube، بوابة صوت بعد الميكس، وحالات فشل صريحة
(مصدر مفقود، مدة أقصر من كليب، منحنى خارج النطاق، LUT تالف).
كل الوسائط مولّدة في مجلد مؤقت.
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def raises(fn, exc=Exception):
    try:
        fn()
    except exc:
        return True
    except Exception:
        return False
    return False


def make_clip(path, color, freq):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", f"color=c={color}:s=64x64:r=10:d=1",
         "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=1",
         "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", path], check=True)


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height:format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


ov = load("paired_overlay", "تراكب-غراف-كليبات.py")
cm = load("paired_colormix", "تلوين-وميكس.py")
check("استيراد الوحدتين وواجهتهما",
      all(hasattr(ov, f) for f in ("plan_overlay", "render_overlay",
                                   "build_overlay_graph"))
      and all(hasattr(cm, f) for f in ("curve_lut", "load_cube",
                                       "audio_gate", "mix_audio")))

with tempfile.TemporaryDirectory() as td:
    a, b = os.path.join(td, "a.mp4"), os.path.join(td, "b.mp4")
    make_clip(a, "red", 440)
    make_clip(b, "blue", 660)
    clips = [{"id": "base", "source": a, "duration": 1.0},
             {"id": "top", "source": b, "duration": 0.5,
              "timeline_start": 0.25,
              "curves": {"opacity": {"property": "opacity", "points": [
                  {"t": 0, "value": 0.5}, {"t": 0.5, "value": 0.5}]}}}]
    plan = ov.plan_overlay(clips, width=64, height=64, fps=10)
    check("تراكب: خطة بطبقتين ومدة كلية صحيحة",
          len(plan["clips"]) == 2 and abs(plan["duration"] - 1.0) < 0.05,
          f"duration={plan['duration']}")
    check("تراكب: كشف منحنى opacity للطبقة العليا",
          plan["clips"][1]["opacity_curve"] is True)

    out = os.path.join(td, "out.mp4")
    rep = ov.render_overlay(clips, out, os.path.join(td, "work"),
                            width=64, height=64, fps=10, preset="ultrafast")
    info = probe(out)
    vstreams = [s for s in info["streams"] if s["codec_type"] == "video"]
    check("تراكب: رندر فعلي ينتج فيديو 64x64 بمدة ~1ث",
          os.path.isfile(out) and vstreams
          and vstreams[0]["width"] == 64
          and abs(float(info["format"]["duration"]) - 1.0) < 0.35,
          f"dur={info['format']['duration']}")
    check("تراكب: ترميز فيديو واحد فقط (لا ترميز مزدوج)",
          ov.count_video_encodes(
              ["ffmpeg", "-c:v", "libx264", "-c:v", "copy"]) == 1
          and rep["video_encodes"] == 1 and rep["ffmpeg_commands"] == 1
          and rep["intermediate_media"] == [],
          f"encodes={rep['video_encodes']} cmds={rep['ffmpeg_commands']}")

    check("تراكب: قائمة فارغة مرفوضة",
          raises(lambda: ov.plan_overlay([]), ValueError))
    check("تراكب: مصدر مفقود مرفوض صراحة",
          raises(lambda: ov.plan_overlay(
              [{"source": os.path.join(td, "nope.mp4"), "duration": 1}]),
              ValueError))
    check("تراكب: مدة كلية أقصر من كليب مرفوضة (لا قص صامت)",
          raises(lambda: ov.plan_overlay(clips, duration=0.5), ValueError))
    check("تراكب: معرّفات مكررة مرفوضة",
          raises(lambda: ov.plan_overlay(
              [{"id": "x", "source": a, "duration": 0.5},
               {"id": "x", "source": b, "duration": 0.5}]), ValueError))
    check("تراكب: مجال مصدر مقلوب مرفوض",
          raises(lambda: ov.plan_overlay(
              [{"source": a, "source_start": 0.8, "source_end": 0.2}]),
              ValueError))

    # ---- تلوين-وميكس ----
    lut = cm.curve_lut([(0, 0), (1, 1)])
    check("تلوين: LUT هوية 256 قيمة رتيبة",
          len(lut) == 256 and lut[0] == 0 and lut[-1] == 255
          and all(lut[i] <= lut[i + 1] for i in range(255)))
    lift = cm.curve_lut([(0, 0.2), (1, 0.8)])
    check("تلوين: LUT رفع أسود يبدأ فوق الصفر وينتهي دون 255",
          lift[0] > 40 and lift[-1] < 215, f"{lift[0]}..{lift[-1]}")
    check("تلوين: منحنى خارج [0,1] مرفوض لا يُقص بصمت",
          raises(lambda: cm.validate_curve_points([(0, 0), (1, 1.5)]),
                 cm.Reject))
    check("تلوين: منحنى غير متزايد مرفوض",
          raises(lambda: cm.validate_curve_points([(0.5, 0.5), (0.2, 0.2)]),
                 cm.Reject))
    filt, _ = cm.curves_filter({"master": [(0, 0), (0.5, 0.7), (1, 1)]})
    check("تلوين: فلتر منحنى غير هوية يُبنى", "curves" in filt, filt[:80])

    cube = os.path.join(td, "id.cube")
    cm.write_cube(cube, lambda r, g, bb: (r, g, bb), size=5)
    loaded = cm.load_cube(cube)
    check("تلوين: .cube هوية يُكتب ويُقرأ بمدخلات كاملة وتحذير هوية",
          loaded["entries"] == 125 and loaded["size"] == 5
          and any("هوية" in w for w in loaded["warnings"]))
    bad = os.path.join(td, "bad.cube")
    with open(bad, "w", encoding="utf-8") as f:
        f.write("LUT_3D_SIZE 2\n0 0 0\n")
    check("تلوين: .cube ناقص مرفوض",
          raises(lambda: cm.load_cube(bad), cm.Reject))
    check("تلوين: نطاق HSL مجهول مرفوض",
          raises(lambda: cm.hsl_filter(color_range="bogus"), cm.Reject))
    check("تلوين: EQ خارج النطاق مرفوض",
          raises(lambda: cm.eq_filter([{"freq": -5, "gain": 0}]), cm.Reject))

    ok, _ = cm.audio_gate(
        {"lufs": -16.0, "true_peak_dbtp": -2.0},
        {"silent": False, "lufs": -16.2, "true_peak_dbtp": -2.0,
         "sample_peak_db": -3.0}, target_lufs=-16.0)
    check("ميكس: بوابة صوت سليم تنجح", ok is True)
    ok_hot, notes = cm.audio_gate(
        {"lufs": -16.0, "true_peak_dbtp": -2.0},
        {"silent": False, "lufs": -10.0, "true_peak_dbtp": -0.2,
         "sample_peak_db": -0.1}, target_lufs=-16.0)
    check("ميكس: بوابة صوت حار/مقصوص تفشل بملاحظات",
          ok_hot is False and len(notes) >= 2, str(notes)[:160])
    ok_sil, _ = cm.audio_gate(
        {"lufs": None, "true_peak_dbtp": None},
        {"silent": True, "lufs": None, "true_peak_dbtp": None,
         "sample_peak_db": None})
    check("ميكس: ناتج صامت فشل صريح", ok_sil is False)

    wav_in, wav_out = os.path.join(td, "in.wav"), os.path.join(td, "out.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "sine=frequency=440:duration=1",
                    "-ar", "48000", wav_in], check=True)
    cm.mix_audio(wav_in, wav_out,
                 eq=[{"freq": 1000, "gain": -3}], limiter_db=-3.0)
    meas = cm.measure_audio(wav_out)
    check("ميكس: mix_audio فعلي ينتج صوتًا مقاسًا غير صامت",
          os.path.isfile(wav_out) and meas["silent"] is False
          and meas["lufs"] is not None, str(meas)[:160])
    check("ميكس: مصدر مفقود يفشل لا ينتج ملفًا صامتًا",
          raises(lambda: cm.mix_audio(os.path.join(td, "nope.wav"),
                                      os.path.join(td, "x.wav"))))

# ============================================================ تمديد/تلوين حر/غراف لكل كليب
import numpy as np

ext = load("paired_extend", "تمديد-وجلد.py")
free = load("paired_free_color", "تلوين-حر-وسكوب.py")
per = load("paired_per_clip", "غراف-لكل-كليب.py")
check("تمديد/تلوين-حر/غراف-لكل: استيراد وواجهات معلنة",
      all(hasattr(ext, n) for n in ("extend_trim", "validate_extend_delta",
                                    "apply_extend_op_to_project_dict",
                                    "skin_weight_v2", "apply_free_hsl_array_v2"))
      and all(hasattr(free, n) for n in ("rgb_to_hsl", "hue_weight",
                                         "apply_free_hsl_array",
                                         "_frame_metrics"))
      and all(hasattr(per, n) for n in ("plan_per_clip", "render_per_clip",
                                        "segmented_push_clips")))

r = ext.extend_trim(0, 4, 2, 4, other_max_end=4, grid=None)
check("تمديد: تجاوز نهاية التايملاين يمدّها فعليًا لا يُلجم عندها",
      r["new_end"] == 6.0 and r["timeline_after"] == 6.0
      and r["extended_by"] == 2.0 and r["clamped_to_max"] is False)
r = ext.extend_trim(0, 4, -10, 10, other_max_end=10, grid=None)
check("تمديد: تقصير مفرط يُلجم عند حد أدنى للكليب والمدة لا تنكمش بغير علم",
      r["new_duration"] == 0.1 and r["timeline_after"] == 10.0)
r = ext.extend_trim(0, 4, 1.03, 4, snap_targets=[5.0])
check("تمديد: الالتصاق بهدف قريب يسبق الشبكة ويُعلن",
      r["new_end"] == 5.0 and r["snapped_to"] == 5.0)
check("تمديد: سقف التايملاين الصارم يرفض التجاوز ويقبل ما دونه",
      ext.validate_extend_delta(4, 4, 2, max_timeline=10) == 6.0
      and raises(lambda: ext.validate_extend_delta(4, 4, 7, max_timeline=10),
                 ValueError)
      and raises(lambda: ext.extend_trim(4, 4, 1, 4), ValueError))
proj = {"timeline": {"tracks": [{"id": "V", "clips": [
    {"id": "A", "timeline_start": 0, "source_in": 1, "source_out": 5,
     "duration": 4},
    {"id": "B", "timeline_start": 4, "duration": 3}]}]}}
d = ext.apply_extend_op_to_project_dict(
    proj, {"op": "trim", "clip_id": "A", "edge": "end", "delta": 2})
clip_a = proj["timeline"]["tracks"][0]["clips"][0]
check("تمديد dict: duration وsource_out يتسقان بعد التمديد",
      d["duration"] == 6.0 and clip_a["duration"] == 6.0
      and clip_a["source_out"] == 7.0
      and raises(lambda: ext.apply_extend_op_to_project_dict(
          proj, {"op": "trim", "clip_id": "ZZ", "edge": "end", "delta": 1}),
          ValueError))
skin = np.array([[[241, 194, 165], [0, 0, 255], [128, 128, 128]]],
                dtype=np.uint8)
w = ext.skin_weight_v2(skin / 255.0)
check("جلد v2: لون جلد مرسوم وزن عالٍ وأزرق/رمادي صفر",
      w[0, 0] > 0.8 and w[0, 1] == 0.0 and w[0, 2] == 0.0, str(w))
out = ext.apply_free_hsl_array_v2(skin, 240, width_deg=60, feather_deg=10,
                                  hue_shift=60)
check("HSL v2: داخل النطاق يتحول وخارجه يبقى بتًّا ببت",
      list(out[0, 1]) == [255, 0, 255]
      and list(out[0, 0]) == [241, 194, 165]
      and raises(lambda: ext.apply_free_hsl_array_v2(
          skin, 999, hue_shift=10), ValueError))

hue, sat, light = free.rgb_to_hsl(np.array([[1.0, 0, 0], [0, 1.0, 0]]))
check("تلوين حر: أحمر/أخضر hue وsat وlight صحيحة ومسافة دائرية",
      list(hue) == [0.0, 120.0] and list(sat) == [1.0, 1.0]
      and list(light) == [0.5, 0.5] and free.hue_distance(350, 10) == 20.0)
hw = free.hue_weight(np.array([0.0, 30.0, 90.0]), 0, 30, 20)
check("تلوين حر: وزن النطاق كامل بالداخل وناعم بالحافة وصفر بعيدًا",
      hw[0] == 1.0 and 0.0 < hw[1] < 1.0 and hw[2] == 0.0, str(hw))
red = np.zeros((4, 4, 3), dtype=np.uint8)
red[:] = [255, 0, 0]
check("تلوين حر: إزاحة +120 على الأحمر تعطي أخضر وخارج النطاق هوية",
      list(free.apply_free_hsl_array(red, 0, width_deg=30, feather_deg=10,
                                     hue_shift=120)[0, 0]) == [0, 255, 0]
      and list(free.apply_free_hsl_array(red, 240, width_deg=30,
                                         feather_deg=10,
                                         hue_shift=120)[0, 0]) == [255, 0, 0]
      and raises(lambda: free.apply_free_hsl_array(red, 0, width_deg=0),
                 ValueError))
fm = free._frame_metrics(red)
check("سكوب: قياسات فريم أحمر (luma/تشبع/ملوّن) محسوبة لا مخترعة",
      abs(fm["luma_mean"] - 76.245) < 0.01 and fm["sat_mean"] == 1.0
      and fm["colored_pct"] == 100.0 and fm["clip_black_pct"] == 0.0)

push = per.segmented_push_clips("x.mp4", 8, segments=4, scale_from=1.0,
                                scale_to=1.2)
ends = [c["curves"]["scale"]["points"][-1]["value"] for c in push]
starts = [c["curves"]["scale"]["points"][0]["value"] for c in push]
check("غراف لكل كليب: دفع مقسّم متصل بلا قفزة ويغطي المدة كلها",
      len(push) == 4 and starts[0] == 1.0 and ends[-1] == 1.2
      and starts[1:] == ends[:-1]
      and push[0]["source_start"] == 0.0 and push[-1]["source_end"] == 8)
with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "v.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=red:s=64x64:r=10:d=2",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", src], check=True)
    plan = per.plan_per_clip([
        {"id": "a", "source": src, "source_start": 0, "duration": 1},
        {"id": "b", "source": src, "source_start": 1, "duration": 1,
         "timeline_start": 1.5,
         "curves": {"scale": {"property": "scale", "points": [
             {"t": 0, "value": 1}, {"t": 1, "value": 1.2}]}}}],
        width=64, height=64, fps=10)
    check("غراف لكل كليب: خطة تسجل الفجوة والمنحنى الفعلي والمدة الكلية",
          plan["total_duration"] == 2.5 and plan["warnings"] == []
          and plan["clips"][1]["gap_before"] == 0.5
          and plan["clips"][0]["has_curve"] is False
          and plan["clips"][1]["has_curve"] is True)
    check("غراف لكل كليب: تداخل ومصدر مفقود وقائمة فارغة مرفوضة",
          raises(lambda: per.plan_per_clip([
              {"id": "a", "source": src, "duration": 1},
              {"id": "b", "source": src, "duration": 1,
               "timeline_start": 0.5}]), ValueError)
          and raises(lambda: per.plan_per_clip([
              {"id": "a", "source": os.path.join(td, "لا.mp4"),
               "duration": 1}]), ValueError)
          and raises(lambda: per.plan_per_clip([]), ValueError))
    out = os.path.join(td, "out.mp4")
    rep = per.render_per_clip(
        [{"id": "a", "source": src, "source_start": 0, "duration": 0.5}],
        out, os.path.join(td, "w"))
    check("غراف لكل كليب: رندر فعلي صغير بناتج مقاس 64x64 ومدة ~0.5ث",
          os.path.isfile(out) and rep["output_probe"]["width"] == 64
          and abs(rep["output_probe"]["duration"] - 0.5) < 0.15
          and rep["output_probe"]["has_audio"] is True)

# منحنيات لكل كليب clips[] (عقد color_curves_plan/apply في
# تلوين-وميكس.py): خطة/رفض مسمّى/برهان بكسل كليبين وفجوة هوية
import hashlib as _hashlib


def _rejects_curves(name, spec, needle=""):
    try:
        cm.color_curves_plan(spec)
    except cm.Reject as e:
        check(name, needle in str(e), f"سبب غير متوقع: {e}")
        return
    check(name, False, "لم يُرفض")


def _mean_frame(path, n):
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf",
         f"select='eq(n\\,{n})',format=rgb24",
         "-frames:v", "1", "-fps_mode", "passthrough",
         "-f", "rawvideo", "-"], capture_output=True)
    d = p.stdout
    cnt = len(d) // 3
    assert cnt > 0, (path, n)
    return tuple(sum(d[i::3]) / cnt for i in range(3))


def _audio_md5(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                        "-map", "0:a", "-c", "copy", "-f", "md5",
                        "-"], capture_output=True, text=True)
    return p.stdout.strip()


_lift = {"y": [[0, 0], [0.5, 0.75], [1, 1]]}
_dark = {"y": [[0, 0], [0.5, 0.25], [1, 1]]}
_spec_clips = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "state": _lift},
    {"clip": "b", "start": 2, "end": 3, "state": _dark}]}
_p = cm.color_curves_plan(_spec_clips)
check("منحنيات clips: خطة لكل كليب legacy=False وsummary نافذتان",
      _p["applied"] and _p["legacy"] is False
      and _p["spec_format"] == "clips" and _p["curves"] is None
      and _p["summary"]["clips"] == 2
      and _p["summary"]["applied_clips"] == 2
      and _p["clips"][0]["channels"] == ["master"]
      and "curves=master=" in _p["clips"][0]["filter"])
_p = cm.color_curves_plan(_lift)
check("منحنيات قديمة عالمية: legacy=True بتحذير والفلتر حرفيًا",
      _p["legacy"] is True and _p["clips"] == []
      and any("البرنامج كاملًا" in w for w in _p["warnings"])
      and _p["filter"] == cm.curves_filter(
          {"master": _lift["y"]})[0])
check("منحنيات None: legacy=False بلا تحذير عالمي",
      cm.color_curves_plan(None)["legacy"] is False
      and cm.color_curves_plan(None)["warnings"] == [])
_p = cm.color_curves_plan({"clips": [
    {"clip": "a", "start": 0, "end": 1,
     "state": {"y": [[0, 0], [1, 1]]}},
    {"clip": "b", "start": 1, "end": 2}]})
check("منحنيات clips كلها هوية/غائبة (تجاور مسموح) بلا تطبيق",
      _p["applied"] is False and _p["identity"]
      and _p["summary"]["applied_clips"] == 0)
check("منحنيات clips فارغة هوية",
      cm.color_curves_plan({"clips": []})["applied"] is False)
_rejects_curves("منحنيات clips مخلوطة مع قنوات قديمة تُرفض",
                {"clips": [], "y": [[0, 0], [1, 1]]}, "خلط")
_rejects_curves("منحنيات مفتاح مجهول بجانب clips يُرفض",
                {"clips": [], "foo": 1}, "مجهولة بجانب clips")
_rejects_curves("منحنيات معرف كليب مكرر يُرفض",
                {"clips": [{"clip": "a", "start": 0, "end": 1},
                           {"clip": "a", "start": 1, "end": 2}]},
                "مكرر")
_rejects_curves("منحنيات أكثر من 64 كليبًا يُرفض",
                {"clips": [{"clip": f"c{i}", "start": i,
                            "end": i + 0.5} for i in range(65)]},
                "64")
_rejects_curves("منحنيات نوافذ متداخلة تُرفض",
                {"clips": [{"clip": "a", "start": 0, "end": 2},
                           {"clip": "b", "start": 1, "end": 3}]},
                "متداخلة")
_rejects_curves("منحنيات نافذة start>=end تُرفض",
                {"clips": [{"clip": "a", "start": 1, "end": 1}]},
                "فارغة")
_rejects_curves("منحنيات start سالب/bool وend NaN تُرفض",
                {"clips": [{"clip": "a", "start": -1, "end": 1}]},
                "خارج")
_rejects_curves("منحنيات start bool يُرفض",
                {"clips": [{"clip": "a", "start": True, "end": 1}]},
                "ليست رقمًا")
_rejects_curves("منحنيات end NaN يُرفض",
                {"clips": [{"clip": "a", "start": 0,
                            "end": float("nan")}]}, "غير منتهية")
_rejects_curves("منحنيات حالة كليب فاسدة تُرفض باسم الكليب",
                {"clips": [{"clip": "a", "start": 0, "end": 1,
                            "state": {"y": [[0, 0], [1, 1.4]]}}]},
                "a:")
_rejects_curves("منحنيات حالة clips متداخلة تُرفض",
                {"clips": [{"clip": "a", "start": 0, "end": 1,
                            "state": {"clips": []}}]}, "متداخلة")
_rejects_curves("منحنيات قناة مكررة بالاسمين في كليب تُرفض",
                {"clips": [{"clip": "a", "start": 0, "end": 1,
                            "state": {"y": [[0, 0], [1, 1]],
                                      "master": [[0, 0],
                                                 [1, 1]]}}]},
                "مكررة")
_rejects_curves("منحنيات قناة مجهولة تُرفض",
                {"z": [[0, 0], [1, 1]]}, "غير معروفة")
_rejects_curves("منحنيات نقطة نصية/bool/ثلاثية تُرفض صارمًا",
                {"y": [[0, 0], [1, "1"]]}, "ليس عددًا")
_rejects_curves("منحنيات نقطة ثلاثية تُرفض",
                {"y": [[0, 0, 0], [1, 1]]}, "زوج")
_rejects_curves("منحنيات JSON clips بمفتاح مكرر يُرفض",
                '{"clips":[],"clips":[]}', "مكرر")
check("منحنيات JSON clips نصي يُقبل",
      cm.color_curves_plan(json.dumps(_spec_clips))["applied"])

with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "gray.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0x808080:s=64x64:r=10:d=3",
                    "-f", "lavfi",
                    "-i", "sine=frequency=440:duration=3",
                    "-shortest", "-c:v", "libx264", "-crf", "8",
                    "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", src], check=True)
    before = _mean_frame(src, 15)
    dst = os.path.join(td, "clips.mp4")
    rep = cm.apply_color_curves(src, dst, _spec_clips,
                                crf=8, preset="veryfast")
    px_a, px_gap, px_b = (_mean_frame(dst, 5),
                          _mean_frame(dst, 15),
                          _mean_frame(dst, 25))
    exp_a = cm.curve_lut(_lift["y"])[round(before[0])]
    exp_b = cm.curve_lut(_dark["y"])[round(before[0])]
    check("منحنيات برهان بكسل clips: رفع/فجوة هوية/خفض ±8",
          rep["applied"] and rep["legacy"] is False
          and abs(px_a[0] - exp_a) <= 8
          and px_a[0] > before[0] + 30
          and abs(px_gap[0] - before[0]) <= 8
          and abs(px_b[0] - exp_b) <= 8
          and px_b[0] < before[0] - 30,
          f"before={before} a={px_a} exp_a={exp_a} "
          f"gap={px_gap} b={px_b} exp_b={exp_b}")
    check("منحنيات clips: مقاطع وsummary وصوت copy بلا tmp",
          [s["rendered"] for s in rep["segments"]]
          == [True, False, True]
          and [s["clip"] for s in rep["segments"]]
          == ["a", None, "b"]
          and rep["summary"]["windows"][1]["start"] == 2.0
          and _audio_md5(src) == _audio_md5(dst)
          and rep["audio"] == "copy"
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [])
    dst_id = os.path.join(td, "id.mp4")
    rep = cm.apply_color_curves(src, dst_id, {"clips": [
        {"clip": "a", "start": 0, "end": 1,
         "state": {"y": [[0, 0], [1, 1]]}}]})
    check("منحنيات clips هوية: applied=False ولا ملف ناتج",
          rep["applied"] is False and not os.path.exists(dst_id))
    sentinel = os.path.join(td, "قائم.mp4")
    with open(sentinel, "wb") as fh:
        fh.write(b"sentinel")
    check("منحنيات clips فاسدة: رفض والقائم كما هو بصفر كتابة",
          raises(lambda: cm.apply_color_curves(
              src, sentinel, {"clips": [
                  {"clip": "a", "start": 0, "end": 1,
                   "state": {"y": [[0, 0], [1, 2]]}}]}),
              cm.Reject)
          and open(sentinel, "rb").read() == b"sentinel"
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [])
    dst_far = os.path.join(td, "far.mp4")
    check("منحنيات clips start بعد المدة: رفض مسمّى وصفر ناتج",
          raises(lambda: cm.apply_color_curves(
              src, dst_far, {"clips": [
                  {"clip": "a", "start": 99, "end": 100,
                   "state": _lift}]}), cm.Reject)
          and not os.path.exists(dst_far))
    dst_clip = os.path.join(td, "clip-end.mp4")
    rep = cm.apply_color_curves(src, dst_clip, {"clips": [
        {"clip": "a", "start": 2, "end": 99, "state": _lift}]},
        crf=8, preset="veryfast")
    check("منحنيات clips end متجاوز المدة يُقص بتحذير ويُطبق",
          rep["applied"]
          and any("يتجاوز مدة البرنامج" in w and "قُص" in w
                  for w in rep["warnings"])
          and _mean_frame(dst_clip, 25)[0] > before[0] + 30)
    dst_legacy = os.path.join(td, "legacy.mp4")
    rep = cm.apply_color_curves(src, dst_legacy, _lift,
                                crf=8, preset="veryfast")
    check("منحنيات قديمة عالمية تُطبق على الكل بتحذير معلن",
          rep["applied"] and rep["legacy"] is True
          and any("البرنامج كاملًا" in w for w in rep["warnings"])
          and _mean_frame(dst_legacy, 15)[0] > before[0] + 30
          and _audio_md5(src) == _audio_md5(dst_legacy))
    inplace = os.path.join(td, "inplace.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src,
                    "-c", "copy", inplace], check=True)
    h0 = _hashlib.sha256(open(inplace, "rb").read()).hexdigest()
    a0 = _audio_md5(inplace)
    rep = cm.apply_color_curves_file(inplace, None)
    check("منحنيات هوية في المكان: الملف لم يُلمس",
          rep["applied"] is False
          and _hashlib.sha256(
              open(inplace, "rb").read()).hexdigest() == h0)
    rep = cm.apply_color_curves_file(inplace, _spec_clips,
                                     crf=8, preset="veryfast")
    check("منحنيات clips في المكان ذريًا: فيديو تغيّر وصوت copy",
          rep["applied"]
          and _hashlib.sha256(
              open(inplace, "rb").read()).hexdigest() != h0
          and _audio_md5(inplace) == a0
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [])

# crossfade حدود نوافذ المنحنيات opt-in (مرآة العجلات): غائب/صفر
# = قطع صلب حرفيًا، و400ms منحدر smoothstep مقاس بكسلًا
for _bad in (-1, 501, True, "50", float("nan"), float("inf"), None):
    _rejects_curves(f"منحنيات crossfade_ms مرفوضة {_bad!r}",
                    {"clips": [], "crossfade_ms": _bad},
                    "crossfade_ms")
_rejects_curves("منحنيات crossfade_ms بلا clips تُرفض",
                {"crossfade_ms": 50}, "بلا clips")
_rejects_curves("منحنيات crossfade_ms مع صيغة قديمة تُرفض",
                {**_lift, "crossfade_ms": 50}, "بلا clips")
_rejects_curves("منحنيات crossfade_ms JSON بلا clips تُرفض",
                '{"crossfade_ms":50}', "بلا clips")
check("منحنيات crossfade خطة: 50 مقبولة وغائبة/صفر صفر "
      "وsummary يحملها",
      cm.color_curves_plan({"clips": [], "crossfade_ms": 50})
      ["crossfade_ms"] == 50
      and cm.color_curves_plan({"clips": []})["crossfade_ms"] == 0
      and cm.color_curves_plan({"clips": [], "crossfade_ms": 0})
      ["crossfade_ms"] == 0
      and cm.color_curves_plan({"clips": [], "crossfade_ms": 50})
      ["summary"]["crossfade_ms"] == 50)
_g_absent = cm._clips_curves_graph(
    cm.color_curves_plan(_spec_clips), 10.0, 3.0, 30)[0]
_g_zero = cm._clips_curves_graph(
    cm.color_curves_plan({**_spec_clips, "crossfade_ms": 0}),
    10.0, 3.0, 30)[0]
check("منحنيات crossfade غائب/صفر: الغراف القائم حرفيًا "
      "بلا fade/overlay",
      _g_absent == _g_zero and "fade" not in _g_absent
      and "overlay" not in _g_absent)


def _framemd5_curves(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                        "-map", "0:v", "-f", "framemd5", "-"],
                       capture_output=True, text=True)
    return [ln.split(",")[-1].strip()
            for ln in p.stdout.splitlines()
            if ln and not ln.startswith("#")]


with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "gray.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0x808080:s=64x64:r=10:d=3",
                    "-f", "lavfi",
                    "-i", "sine=frequency=440:duration=3",
                    "-shortest", "-c:v", "libx264", "-crf", "8",
                    "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", src], check=True)
    before = _mean_frame(src, 15)
    dst_a = os.path.join(td, "xf-غائب.mp4")
    dst_z = os.path.join(td, "xf-صفر.mp4")
    cm.apply_color_curves(src, dst_a, _spec_clips,
                          crf=8, preset="veryfast")
    cm.apply_color_curves(src, dst_z,
                          {**_spec_clips, "crossfade_ms": 0},
                          crf=8, preset="veryfast")
    check("منحنيات crossfade غائب/صفر: framemd5 حرفي و30 إطارًا",
          _framemd5_curves(dst_a) == _framemd5_curves(dst_z)
          and len(_framemd5_curves(dst_a)) == 30)
    spec_xf = {"clips": [{"clip": "a", "start": 1, "end": 2,
                          "state": _lift}],
               "crossfade_ms": 400}
    dst_xf = os.path.join(td, "xf-400.mp4")
    rep_xf = cm.apply_color_curves(src, dst_xf, spec_xf,
                                   crf=8, preset="veryfast")
    exp_xf = cm.curve_lut(_lift["y"])[round(before[0])]

    def _ratio(n):
        return ((_mean_frame(dst_xf, n)[0] - before[0])
                / (exp_xf - before[0]))

    # نافذة إطارات 10..19 ومنحدر 4 إطارات: smoothstep بمركز
    # الإطار 0.043/0.316/0.684/0.957 ثم كامل في الوسط ثم نزول
    _r = {n: _ratio(n) for n in (5, 10, 11, 12, 13, 14, 15, 19, 25)}
    print("منحنيات crossfade مقاس نسب:",
          {n: round(v, 3) for n, v in _r.items()})
    check("منحنيات crossfade 400ms: حافة≈هوية ومنحدر "
          "smoothstep صاعد مقاس",
          abs(_r[10] - 0.043) <= 0.06
          and abs(_r[11] - 0.316) <= 0.08
          and abs(_r[12] - 0.684) <= 0.08
          and abs(_r[13] - 0.957) <= 0.06
          and _r[10] < _r[11] < _r[12] < _r[13],
          str(_r))
    check("منحنيات crossfade 400ms: وسط كامل وفجوتان هوية "
          "ومدة/صوت/تقرير",
          abs(_r[14] - 1.0) <= 0.06 and abs(_r[15] - 1.0) <= 0.06
          and abs(_r[19] - 0.043) <= 0.06
          and abs(_r[5]) <= 0.06 and abs(_r[25]) <= 0.06
          and len(_framemd5_curves(dst_xf)) == 30
          and _audio_md5(src) == _audio_md5(dst_xf)
          and rep_xf["summary"]["crossfade_ms"] == 400
          and "crossfade 400ms" in rep_xf["note"]
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [], str(_r))
    # crossfade_adjacent opt-in: غائب/False حرفيًا، رفض
    # مسمّى، ومزج مباشر بلا هوية بوزن مقاس عند إطاري الحد
    # (نظري smoothstep(7/16)=0.409 وsmoothstep(9/16)=0.591)
    _spec_adj = {"clips": [
        {"clip": "a", "start": 0, "end": 1, "state": _lift},
        {"clip": "b", "start": 1, "end": 2, "state": _dark}],
        "crossfade_ms": 400}
    _p_abs = cm.color_curves_plan(_spec_adj)
    _p_false = cm.color_curves_plan(
        {**_spec_adj, "crossfade_adjacent": False})
    _plan_abs_g = cm.color_curves_plan(_spec_adj)
    _g_abs = cm._clips_curves_graph(_plan_abs_g, 10.0, 3.0, 30)
    _plan_false_g = cm.color_curves_plan(
        {**_spec_adj, "crossfade_adjacent": False})
    _g_false = cm._clips_curves_graph(
        _plan_false_g, 10.0, 3.0, 30)
    _sum_abs = cm._clips_curves_summary(
        _plan_abs_g, 10.0, _g_abs[2])
    _sum_false = cm._clips_curves_summary(
        _plan_false_g, 10.0, _g_false[2])
    _dst_abs = os.path.join(td, "xf-adj-غائب.mp4")
    _dst_false = os.path.join(td, "xf-adj-false.mp4")
    _rep_abs = cm.apply_color_curves(src, _dst_abs, _spec_adj,
                                     crf=8, preset="veryfast")
    _rep_false = cm.apply_color_curves(
        src, _dst_false,
        {**_spec_adj, "crossfade_adjacent": False},
        crf=8, preset="veryfast")
    check("منحنيات crossfade_adjacent غائب=False: خطة وغراف "
          "وتقرير حرفيًا بلا مفتاح جديد",
          _p_abs == _p_false
          and "crossfade_adjacent" not in _p_abs
          and "adjacent_pairs" not in _p_abs
          and "crossfade_adjacent" not in _p_abs["summary"]
          and "adjacent_pairs" not in _p_abs["summary"]
          and _g_abs == _g_false
          and all("adjacent_direct" not in s for s in _g_abs[2])
          and _sum_abs == _sum_false
          and "crossfade_adjacent" not in _sum_abs
          and _framemd5_curves(_dst_abs)
          == _framemd5_curves(_dst_false)
          and {k: v for k, v in _rep_abs.items()
               if k != "output"}
          == {k: v for k, v in _rep_false.items()
              if k != "output"})

    def _adj_rejects(spec):
        try:
            cm.color_curves_plan(spec)
        except cm.Reject as e:
            return "crossfade_adjacent" in str(e)
        return False

    _sentinel_adj = os.path.join(td, "xf-adj-قائم.mp4")
    with open(_sentinel_adj, "wb") as fh:
        fh.write(b"sentinel-adj")

    def _adj_rejects_apply():
        try:
            cm.apply_color_curves(
                src, _sentinel_adj,
                {"clips": _spec_adj["clips"],
                 "crossfade_adjacent": True})
        except cm.Reject as e:
            return "crossfade_adjacent" in str(e)
        return False

    check("منحنيات crossfade_adjacent رفض: غير bool/بلا ms/"
          "بلا زوج/بلا clips وصفر ناتج",
          _adj_rejects({**_spec_adj, "crossfade_adjacent": 1})
          and _adj_rejects({**_spec_adj,
                            "crossfade_adjacent": "true"})
          and _adj_rejects({"clips": _spec_adj["clips"],
                            "crossfade_adjacent": True})
          and _adj_rejects({**_spec_adj, "crossfade_ms": 0,
                            "crossfade_adjacent": True})
          and _adj_rejects(
              {"clips": [_spec_adj["clips"][0],
                         {**_spec_adj["clips"][1],
                          "start": 1.5, "end": 2.5}],
               "crossfade_ms": 400, "crossfade_adjacent": True})
          and _adj_rejects({**_lift,
                            "crossfade_adjacent": True})
          and _adj_rejects({"crossfade_adjacent": False})
          and _adj_rejects('{"crossfade_adjacent":true}')
          and _adj_rejects({"clips": [], "crossfade_ms": 400,
                            "crossfade_adjacent": True})
          and _adj_rejects_apply()
          and open(_sentinel_adj, "rb").read()
          == b"sentinel-adj"
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [])
    _chain_spec = {"clips": [
        {"clip": "a", "start": 0, "end": 1, "state": _lift},
        {"clip": "b", "start": 1, "end": 2, "state": _dark},
        {"clip": "c", "start": 2, "end": 3, "state": _lift},
        {"clip": "d", "start": 3.5, "end": 4, "state": _lift}],
        "crossfade_ms": 400, "crossfade_adjacent": True}
    _chain_plan = cm.color_curves_plan(_chain_spec)
    _chain_g = cm._clips_curves_graph(
        _chain_plan, 10.0, 4.0, 40)
    _chain_sum = cm._clips_curves_summary(
        _chain_plan, 10.0, _chain_g[2])
    check("منحنيات crossfade_adjacent سلسلة: كل حد على حدة "
          "وغير المتجاور بلا مباشر",
          _chain_plan["adjacent_pairs"]
          == [["a", "b"], ["b", "c"]]
          and _chain_sum["crossfade_adjacent"] is True
          and _chain_sum["adjacent_pairs"]
          == [["a", "b"], ["b", "c"]]
          and [s["adjacent_direct"] for s in _chain_g[2]]
          == [True, True, True, False, False]
          and [s["clip"] for s in _chain_g[2]]
          == ["a", "b", "c", None, "d"],
          f"segments={_chain_g[2]}")
    dst_adj = os.path.join(td, "xf-متجاور.mp4")
    rep_adj = cm.apply_color_curves(
        src, dst_adj,
        {**_spec_adj, "crossfade_adjacent": True},
        crf=8, preset="veryfast")
    px5 = _mean_frame(dst_adj, 5)     # وسط a: رفع كامل
    px15 = _mean_frame(dst_adj, 15)   # وسط b: خفض كامل
    px9 = _mean_frame(dst_adj, 9)     # آخر a: مزج مباشر
    px10 = _mean_frame(dst_adj, 10)   # أول b: مزج مباشر

    def _w_toward(px, pure_from, pure_to):
        return (px[0] - pure_from[0]) / (pure_to[0] - pure_from[0])

    _w9 = _w_toward(px9, px5, px15)
    _w10 = _w_toward(px10, px5, px15)
    print("منحنيات crossfade_adjacent مقاس وزن b:",
          f"f9={_w9:.3f} (نظري 0.409) f10={_w10:.3f} "
          f"(نظري 0.591) pure_a={px5} pure_b={px15} "
          f"before={before}")
    check("منحنيات crossfade_adjacent متجاوران: مزج مباشر "
          "بوزن مقاس عند إطاري الحد لا هوية",
          abs(_w9 - 0.409) <= 0.06
          and abs(_w10 - 0.591) <= 0.06
          and _w9 < 0.5 < _w10
          and px5[0] > before[0] + 30
          and px15[0] < before[0] - 30
          and abs(_mean_frame(dst_adj, 0)[0] - before[0]) <= 4
          and abs(_mean_frame(dst_adj, 19)[0] - before[0]) <= 4
          and abs(_mean_frame(dst_adj, 25)[0] - before[0]) <= 4
          and rep_adj["crossfade_adjacent"] is True
          and rep_adj["adjacent_pairs"] == [["a", "b"]]
          and rep_adj["summary"]["crossfade_adjacent"] is True
          and rep_adj["summary"]["adjacent_pairs"]
          == [["a", "b"]]
          and [s["adjacent_direct"]
               for s in rep_adj["segments"]]
          == [True, True, False]
          and "مزج مباشر" in rep_adj["note"]
          and len(_framemd5_curves(dst_adj)) == 30
          and _audio_md5(src) == _audio_md5(dst_adj)
          and rep_adj["audio"] == "copy"
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [],
          f"w9={_w9} w10={_w10} f9={px9} f10={px10}")
    _dst_id = os.path.join(td, "xf-adj-هوية.mp4")
    _rep_id = cm.apply_color_curves(src, _dst_id, {"clips": [
        {"clip": "a", "start": 0, "end": 1, "state": _lift},
        {"clip": "b", "start": 1, "end": 2, "state": None}],
        "crossfade_ms": 400, "crossfade_adjacent": True},
        crf=8, preset="veryfast")
    _id_pure = _mean_frame(_dst_id, 5)
    _id_w9 = _w_toward(_mean_frame(_dst_id, 9), _id_pure, before)
    _id_w10 = _w_toward(_mean_frame(_dst_id, 10),
                        _id_pure, before)
    print("منحنيات crossfade_adjacent هوية داخل زوج وزن مقاس:",
          f"f9={_id_w9:.3f} f10={_id_w10:.3f}")
    check("منحنيات crossfade_adjacent هوية داخل زوج: تشارك "
          "بوزن مقاس وتُرندر قسرًا",
          abs(_id_w9 - 0.409) <= 0.06
          and abs(_id_w10 - 0.591) <= 0.06
          and _rep_id["summary"]["applied_clips"] == 1
          and [s["rendered"] for s in _rep_id["segments"]]
          == [True, True, False]
          and [s["adjacent_direct"]
               for s in _rep_id["segments"]]
          == [True, True, False]
          and abs(_mean_frame(_dst_id, 15)[0] - before[0]) <= 4
          and len(_framemd5_curves(_dst_id)) == 30
          and _audio_md5(src) == _audio_md5(_dst_id),
          f"w9={_id_w9} w10={_id_w10}")
    _dst_chain = os.path.join(td, "xf-adj-سلسلة.mp4")
    _rep_chain = cm.apply_color_curves(
        src, _dst_chain,
        {"clips": _chain_spec["clips"][:3],
         "crossfade_ms": 400, "crossfade_adjacent": True},
        crf=8, preset="veryfast")
    _ch_a = _mean_frame(_dst_chain, 5)
    _ch_b = _mean_frame(_dst_chain, 15)
    _ch_c = _mean_frame(_dst_chain, 25)
    _ch_w = [_w_toward(_mean_frame(_dst_chain, 9), _ch_a, _ch_b),
             _w_toward(_mean_frame(_dst_chain, 10), _ch_a, _ch_b),
             _w_toward(_mean_frame(_dst_chain, 19), _ch_b, _ch_c),
             _w_toward(_mean_frame(_dst_chain, 20), _ch_b, _ch_c)]
    print("منحنيات crossfade_adjacent سلسلة ثلاثية أوزان "
          "مقاسة:", [round(v, 3) for v in _ch_w])
    check("منحنيات crossfade_adjacent سلسلة ثلاثية بكسل: "
          "حدّان مباشران بوزن مقاس",
          abs(_ch_w[0] - 0.409) <= 0.06
          and abs(_ch_w[1] - 0.591) <= 0.06
          and abs(_ch_w[2] - 0.409) <= 0.06
          and abs(_ch_w[3] - 0.591) <= 0.06
          and _rep_chain["adjacent_pairs"]
          == [["a", "b"], ["b", "c"]]
          and [s["adjacent_direct"]
               for s in _rep_chain["segments"]]
          == [True, True, True]
          and len(_framemd5_curves(_dst_chain)) == 30
          and _audio_md5(src) == _audio_md5(_dst_chain),
          f"weights={_ch_w}")
    _sentinel_nr = os.path.join(td, "xf-adj-إطار.mp4")
    with open(_sentinel_nr, "wb") as fh:
        fh.write(b"sentinel-nr")

    def _no_ramp():
        try:
            cm.apply_color_curves(src, _sentinel_nr, {"clips": [
                {"clip": "a", "start": 0, "end": 0.1,
                 "state": _lift},
                {"clip": "b", "start": 0.1, "end": 0.2,
                 "state": _dark}],
                "crossfade_ms": 400,
                "crossfade_adjacent": True})
        except cm.Reject as e:
            return "لا إطارات منحدر" in str(e)
        return False

    check("منحنيات crossfade_adjacent زوج إطار/إطار: رفض "
          "مسمّى وصفر ناتج",
          _no_ramp()
          and open(_sentinel_nr, "rb").read() == b"sentinel-nr"
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [])
    sentinel_xf = os.path.join(td, "xf-قائم.mp4")
    with open(sentinel_xf, "wb") as fh:
        fh.write(b"sentinel-xf")
    check("منحنيات crossfade فاسدة عند التطبيق: رفض مسمّى "
          "وصفر ناتج",
          raises(lambda: cm.apply_color_curves(
              src, sentinel_xf,
              {**_spec_clips, "crossfade_ms": 999}), cm.Reject)
          and open(sentinel_xf, "rb").read() == b"sentinel-xf"
          and [f for f in os.listdir(td)
               if f.startswith(".منحنيات")] == [])

# ربط منحنيات Color بالتصدير القانوني (opt-in): خطة/رفض/بكسل
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location(
    "prog_curves", os.path.join(HERE, "برنامج.py"))
_prog = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_prog)
check("منحنيات تصدير: غائب/هوية بلا فلتر وفاسد/مكرر/مجهول رفض مسمّى",
      _prog._color_curves_plan(None)["applied"] is False
      and _prog._color_curves_plan(
          {"y": [[0, 0], [1, 1]]})["identity"] is True
      and raises(lambda: _prog._color_curves_plan(
          {"y": [[0, 0], [0, 1]]}), ValueError)
      and raises(lambda: _prog._color_curves_plan(
          {"y": [[0, 0], [1, float("nan")]]}), ValueError)
      and raises(lambda: _prog._color_curves_plan(
          {"y": [[0, 0], [1, 1]], "master": [[0, 0], [1, 1]]}),
          ValueError)
      and raises(lambda: _prog._color_curves_plan(
          {"z": [[0, 0], [1, 1]]}), ValueError))
with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "c.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0x804020:s=64x64:r=10:d=1",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", src], check=True)
    plan = _prog._color_curves_plan(
        {"y": [[0, 0], [0.5, 0.75], [1, 1]]})
    rep = _prog._apply_color_curves_file(src, plan)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", src, "-frames:v", "1",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True).stdout
    px = list(raw[:3])
    check("منحنيات تصدير: تمريرة فعلية ترفع رقعة 0x804020 "
          "باتجاه الحساب وبلا حذف صوت",
          rep["applied"] is True and px[0] > 150 and px[0] > px[1] > px[2],
          str(px))


# LUT خارجي .cube من الواجهة (opt-in): خطة/هوية/رفض/بكسل/قوة
_swap_cube = "TITLE \"swap\"\nLUT_3D_SIZE 2\n" + "\n".join(
    f"{b} {g} {r}" for b in (0, 1) for g in (0, 1) for r in (0, 1)) + "\n"
_ident_cube = "LUT_3D_SIZE 2\n" + "\n".join(
    f"{r} {g} {b}" for b in (0, 1) for g in (0, 1) for r in (0, 1)) + "\n"
check("LUT خارجي: غائب/هوية بلا تطبيق وفاسد/مجهول/قوة رفض مسمّى",
      cm.external_lut_plan(None)["applied"] is False
      and cm.external_lut_plan(
          {"name": "i.cube", "cube": _ident_cube})["identity"] is True
      and cm.external_lut_plan(
          {"name": "s.cube", "cube": _swap_cube,
           "strength": 0.5})["applied"] is True
      and raises(lambda: cm.external_lut_plan(
          {"name": "s.cube", "cube": "LUT_3D_SIZE 2\n0 0 0\n"}),
          cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"name": "s.txt", "cube": _swap_cube}), cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"name": "s.cube", "cube": _swap_cube, "x": 1}),
          cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"name": "s.cube", "cube": _swap_cube,
           "strength": 0}), cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"name": "s.cube", "cube": _swap_cube,
           "strength": True}), cm.Reject)
      and _prog._external_lut_plan(None)["applied"] is False
      and raises(lambda: _prog._external_lut_plan(
          {"cube": "بلا حجم"}), ValueError))
with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "lut.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=1",
                    "-f", "lavfi", "-i",
                    "sine=frequency=440:duration=1",
                    "-shortest", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", src],
                   check=True)
    def _px(path):
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", path,
             "-frames:v", "1", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True).stdout
        return list(raw[:3])
    before = _px(src)
    rep_id = cm.apply_external_lut_file(
        src, {"name": "i.cube", "cube": _ident_cube})
    check("LUT خارجي هوية: بلا لمس وبكسل حرفي",
          rep_id["applied"] is False and _px(src) == before,
          f"{before} -> {_px(src)}")
    sentinel = open(src, "rb").read()
    check("LUT خارجي فاسد عند التطبيق: رفض وصفر تغيير وبقايا",
          raises(lambda: cm.apply_external_lut_file(
              src, {"name": "s.cube", "cube": "LUT_1D_SIZE 2\n"}),
              cm.Reject)
          and open(src, "rb").read() == sentinel
          and [f for f in os.listdir(td)
               if f.startswith(".lut")] == [])
    rep = cm.apply_external_lut_file(
        src, {"name": "swap.cube", "cube": _swap_cube})
    after = _px(src)
    _probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,nb_frames", "-of", "csv=p=0", src],
        capture_output=True, text=True).stdout
    check("LUT خارجي بكسل: تبديل R/B فعلي وصوت باقٍ و10 إطارات",
          rep["applied"] is True and rep["audio"] == "copy"
          and after[2] > after[0] + 80
          and abs(after[2] - before[0]) <= 12
          and abs(after[0] - before[2]) <= 12
          and "audio" in _probe and "10" in _probe,
          f"before={before} after={after} probe={_probe!r}")
    src2 = os.path.join(td, "lut2.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", src2],
                   check=True)
    cm.apply_external_lut_file(
        src2, {"name": "swap.cube", "cube": _swap_cube,
               "strength": 0.5})
    half = _px(src2)
    check("LUT خارجي قوة 50%: مزج مقاس بين الأصل والمبدّل",
          before[0] > half[0] > before[2]
          and before[2] < half[2] < before[0]
          and abs(half[0] - half[2]) <= 16,
          f"before={before} half={half}")

# LUT خارجي لكل كليب clips[]: خطة/رفض/بكسل نوافذ/crossfade
_clips_spec = {"clips": [
    {"clip": "a", "start": 1, "end": 2, "name": "swap.cube",
     "cube": _swap_cube},
    {"clip": "b", "start": 2, "end": 2.5, "name": "i.cube",
     "cube": _ident_cube}]}
_lp = cm.external_lut_plan(_clips_spec)
check("LUT لكل كليب: خطة clips بنوافذ وsummary وهوية كليب",
      _lp["applied"] is True and _lp["legacy"] is False
      and _lp["summary"]["applied_clips"] == 1
      and _lp["clips"][1]["identity"] is True
      and all("cube" not in e for e in _lp["clips"])
      and cm.external_lut_plan(
          {"clips": [{"clip": "a", "start": 0, "end": 1,
                      "cube": _ident_cube}]})["applied"] is False
      and raises(lambda: cm.external_lut_plan(
          {"clips": _clips_spec["clips"], "cube": _swap_cube}),
          cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"cube": _swap_cube, "crossfade_ms": 50}), cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"clips": [{"clip": "a", "start": 0, "end": 2,
                      "cube": _swap_cube},
                     {"clip": "a", "start": 2, "end": 3,
                      "cube": _swap_cube}]}), cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"clips": [{"clip": "a", "start": 0, "end": 2,
                      "cube": _swap_cube},
                     {"clip": "b", "start": 1, "end": 3,
                      "cube": _swap_cube}]}), cm.Reject)
      and raises(lambda: cm.external_lut_plan(
          {"clips": [{"clip": "a", "start": 0, "end": 1,
                      "cube": "LUT_1D_SIZE 2\n"}]}), cm.Reject))
with tempfile.TemporaryDirectory() as td:
    src = os.path.join(td, "lutclips.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=3",
                    "-f", "lavfi", "-i",
                    "sine=frequency=440:duration=3",
                    "-shortest", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", src],
                   check=True)
    def _px_at(path, t):
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
             "-frames:v", "1", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True).stdout
        return list(raw[:3])
    _orig = _px_at(src, 0.5)
    rep = cm.apply_external_lut_file(src, _clips_spec)
    _gap1, _in, _gap2 = (_px_at(src, 0.5), _px_at(src, 1.5),
                         _px_at(src, 2.7))
    _probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,nb_frames", "-of", "csv=p=0", src],
        capture_output=True, text=True).stdout
    check("LUT لكل كليب بكسل: تبديل داخل النافذة فقط وهوية "
          "خارجها وصوت/30 إطارًا",
          rep["applied"] is True and rep["audio"] == "copy"
          and _in[2] > _in[0] + 80
          and abs(_gap1[0] - _orig[0]) <= 12
          and abs(_gap2[0] - _orig[0]) <= 12
          and _gap1[0] > _gap1[2] + 80
          and "audio" in _probe and "30" in _probe
          and rep["summary"]["windows"][0]["start"] == 1.0,
          f"orig={_orig} gap1={_gap1} in={_in} gap2={_gap2} "
          f"probe={_probe!r}")
    src2 = os.path.join(td, "lutxf.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", src2],
                   check=True)
    cm.apply_external_lut_file(
        src2, {"clips": [{"clip": "a", "start": 1, "end": 2,
                          "name": "swap.cube",
                          "cube": _swap_cube}],
               "crossfade_ms": 400})
    _edge, _mid = _px_at(src2, 1.05), _px_at(src2, 1.5)
    check("LUT لكل كليب crossfade400: حافة جزئية ووسط كامل",
          _orig[0] > _edge[0] > _mid[0]
          and _mid[2] > _mid[0] + 80,
          f"orig={_orig} edge={_edge} mid={_mid}")

# LUT خارجي crossfade_adjacent (مرآة Transform): غائب/False
# حرفيًا، رفض مسمّى، ومزج مباشر بين درجتين بلا هوية
_inv_cube = "LUT_3D_SIZE 2\n" + "\n".join(
    f"{1 - r} {g} {1 - b}"
    for b in (0, 1) for g in (0, 1) for r in (0, 1)) + "\n"
_adj_spec = {"clips": [
    {"clip": "a", "start": 1, "end": 2, "name": "swap.cube",
     "cube": _swap_cube},
    {"clip": "b", "start": 2, "end": 3, "name": "inv.cube",
     "cube": _inv_cube, "strength": 0.5}],
    "crossfade_ms": 400}
_p_abs = cm.external_lut_plan(_adj_spec)
_p_false = cm.external_lut_plan(
    {**_adj_spec, "crossfade_adjacent": False})
_g_abs = cm._clips_lut_graph(
    cm.external_lut_plan(_adj_spec), _adj_spec, 10, 4.0, 40,
    {"a": "/tmp/a.cube", "b": "/tmp/b.cube"})
_g_false = cm._clips_lut_graph(
    cm.external_lut_plan({**_adj_spec,
                          "crossfade_adjacent": False}),
    _adj_spec, 10, 4.0, 40,
    {"a": "/tmp/a.cube", "b": "/tmp/b.cube"})
check("LUT crossfade_adjacent غائب=False: خطة وغراف حرفيًا "
      "بلا مفتاح جديد",
      _p_abs == _p_false
      and "crossfade_adjacent" not in _p_abs
      and "adjacent_pairs" not in _p_abs
      and "crossfade_adjacent" not in _p_abs["summary"]
      and _g_abs == _g_false
      and all("adjacent_direct" not in s for s in _g_abs[2])
      and "crossfade_adjacent" not in _g_abs[3])
def _lut_adj_rejects(spec):
    try:
        cm.external_lut_plan(spec)
    except cm.Reject as e:
        return "crossfade_adjacent" in str(e)
    return False
check("LUT crossfade_adjacent رفض: غير bool/بلا ms/بلا زوج/"
      "بلا clips",
      _lut_adj_rejects({**_adj_spec,
                        "crossfade_adjacent": 1})
      and _lut_adj_rejects({**_adj_spec,
                            "crossfade_adjacent": "true"})
      and _lut_adj_rejects(
          {"clips": _adj_spec["clips"],
           "crossfade_adjacent": True})
      and _lut_adj_rejects({**_adj_spec, "crossfade_ms": 0,
                            "crossfade_adjacent": True})
      and _lut_adj_rejects(
          {"clips": [_adj_spec["clips"][0],
                     {**_adj_spec["clips"][1],
                      "start": 2.5, "end": 3.5}],
           "crossfade_ms": 400, "crossfade_adjacent": True})
      and _lut_adj_rejects({"cube": _swap_cube,
                            "crossfade_adjacent": True})
      and _lut_adj_rejects({"crossfade_adjacent": False}))
_chain_spec = {"clips": [
    {"clip": "a", "start": 0, "end": 1, "cube": _swap_cube},
    {"clip": "b", "start": 1, "end": 2, "cube": _inv_cube},
    {"clip": "c", "start": 2, "end": 3, "cube": _swap_cube},
    {"clip": "d", "start": 3.5, "end": 4, "cube": _swap_cube}],
    "crossfade_ms": 400, "crossfade_adjacent": True}
_chain_g = cm._clips_lut_graph(
    cm.external_lut_plan(_chain_spec), _chain_spec, 10, 4.0, 40,
    {k: f"/tmp/{k}.cube" for k in "abcd"})
check("LUT crossfade_adjacent سلسلة: كل حد على حدة وغير "
      "المتجاور بلا مباشر",
      _chain_g[3]["adjacent_pairs"] == [["a", "b"], ["b", "c"]]
      and _chain_g[3]["crossfade_adjacent"] is True
      and [s["adjacent_direct"] for s in _chain_g[2]]
      == [True, True, True, False, False],
      f"segments={_chain_g[2]}")
with tempfile.TemporaryDirectory() as td:
    # مولّد موسوم: لون ثابت معروف + صوت، درجتان مختلفتان
    src = os.path.join(td, "lutadj.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=4",
                    "-f", "lavfi", "-i",
                    "sine=frequency=440:duration=4",
                    "-shortest", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", src],
                   check=True)
    def _px_at(path, t):
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
             "-frames:v", "1", "-f", "rawvideo",
             "-pix_fmt", "rgb24", "-"],
            capture_output=True, check=True).stdout
        return list(raw[:3])
    _orig = _px_at(src, 0.5)
    rep = cm.apply_external_lut_file(
        src, {**_adj_spec, "crossfade_adjacent": True},
        crf=8, preset="veryfast")
    _gap1, _outer, _pure_a = (_px_at(src, 0.5), _px_at(src, 1.05),
                              _px_at(src, 1.45))
    _bound, _pure_b, _gap2 = (_px_at(src, 1.95), _px_at(src, 2.55),
                              _px_at(src, 3.5))
    _avg = [(_pure_a[k] + _pure_b[k]) / 2 for k in range(3)]
    _probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,nb_frames:format=duration",
         "-of", "csv=p=0", src],
        capture_output=True, text=True).stdout
    print("LUT crossfade_adjacent مقاس بكسل:",
          f"orig={_orig} outer={_outer} pure_a={_pure_a} "
          f"bound={_bound} avg={_avg} pure_b={_pure_b} "
          f"gap2={_gap2} probe={_probe!r}")
    check("LUT crossfade_adjacent بكسل: وسط الحد مزج الدرجتين "
          "لا الهوية وفجوتا هوية و40 إطارًا وصوت copy",
          rep["crossfade_adjacent"] is True
          and rep["adjacent_pairs"] == [["a", "b"]]
          and rep["summary"]["crossfade_adjacent"] is True
          and rep["summary"]["adjacent_pairs"] == [["a", "b"]]
          and [s["adjacent_direct"] for s in rep["segments"]]
          == [False, True, True, False]
          and rep["audio"] == "copy"
          and all(abs(_bound[k] - _avg[k]) <= 14
                  for k in range(3))
          and abs(_bound[0] - _orig[0]) > 60
          and _orig[0] > _outer[0] > _pure_a[0]
          and abs(_gap1[0] - _orig[0]) <= 12
          and abs(_gap2[0] - _orig[0]) <= 12
          and _gap2[0] > _gap2[2] + 80
          and "video,40" in _probe and "audio" in _probe,
          f"bound={_bound} avg={_avg} orig={_orig}")
    # كليب هوية داخل زوج يُرندر قسرًا ليشارك في المزج
    src_id = os.path.join(td, "lutadjid.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    src_id], check=True)
    rep_id = cm.apply_external_lut_file(
        src_id, {"clips": [
            {"clip": "a", "start": 0.5, "end": 1.5,
             "cube": _swap_cube},
            {"clip": "b", "start": 1.5, "end": 2.5,
             "cube": _ident_cube}],
            "crossfade_ms": 400, "crossfade_adjacent": True},
        crf=8, preset="veryfast")
    _pure, _bnd = _px_at(src_id, 0.95), _px_at(src_id, 1.45)
    _avg_id = [(_pure[k] + _orig[k]) / 2 for k in range(3)]
    check("LUT crossfade_adjacent هوية داخل زوج: تُرندر قسرًا "
          "ووسط الحد نصف الدرجة",
          rep_id["summary"]["applied_clips"] == 1
          and [s["rendered"] for s in rep_id["segments"]]
          == [False, True, True, False]
          and all(abs(_bnd[k] - _avg_id[k]) <= 18
                  for k in range(3))
          and abs(_bnd[0] - _orig[0]) > 40,
          f"pure={_pure} bound={_bnd} avg={_avg_id}")
    # سلسلة متجاورة تُرندر: حدّان مباشران حول كليب وسطي
    src_ch = os.path.join(td, "lutadjchain.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    src_ch], check=True)
    cm.apply_external_lut_file(
        src_ch, {"clips": _chain_spec["clips"][:3],
                 "crossfade_ms": 400,
                 "crossfade_adjacent": True},
        crf=8, preset="veryfast")
    _pa, _pb, _pc = (_px_at(src_ch, 0.45), _px_at(src_ch, 1.45),
                     _px_at(src_ch, 2.45))
    _m1, _m2 = _px_at(src_ch, 0.95), _px_at(src_ch, 1.95)
    check("LUT crossfade_adjacent سلسلة بكسل: حدّان مزج "
          "درجتين متتاليتين",
          all(abs(_m1[k] - (_pa[k] + _pb[k]) / 2) <= 14
              for k in range(3))
          and all(abs(_m2[k] - (_pb[k] + _pc[k]) / 2) <= 14
                  for k in range(3)),
          f"pa={_pa} pb={_pb} pc={_pc} m1={_m1} m2={_m2}")
    # زوج بلا إطارات منحدر: رفض مسمّى وصفر ناتج
    src_rj = os.path.join(td, "lutadjrej.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=0xC04020:s=64x64:r=10:d=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    src_rj], check=True)
    _sentinel = open(src_rj, "rb").read()
    def _no_ramp():
        try:
            cm.apply_external_lut_file(
                src_rj, {"clips": [
                    {"clip": "a", "start": 0, "end": 0.1,
                     "cube": _swap_cube},
                    {"clip": "b", "start": 0.1, "end": 0.2,
                     "cube": _inv_cube}],
                    "crossfade_ms": 400,
                    "crossfade_adjacent": True})
        except cm.Reject as e:
            return "لا إطارات منحدر" in str(e)
        return False
    check("LUT crossfade_adjacent زوج إطار/إطار: رفض مسمّى "
          "وصفر تغيير وبقايا",
          _no_ramp()
          and open(src_rj, "rb").read() == _sentinel
          and [f for f in os.listdir(td)
               if f.startswith(".lut")] == [])

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
