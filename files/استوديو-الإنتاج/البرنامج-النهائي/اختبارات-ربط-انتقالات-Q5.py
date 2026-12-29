#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ربط Q5: قطع من مشروع + conform يُرندر ويُقاس ffprobe فعليًا."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "q5link", os.path.join(HERE, "ربط-انتقالات-Q5.py"))
m = importlib.util.module_from_spec(spec)
sys.modules["q5link"] = m
spec.loader.exec_module(m)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


tmp = tempfile.mkdtemp(prefix="q5link-test-")


def make_source(name, fps, dur, x_expr="20+60*t", audio=True):
    path = os.path.join(tmp, name)
    # overlay يقيّم x لكل فريم (drawbox لا يفعل في هذا ffmpeg: مقاس)
    args = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
            "-i", f"color=black:s=320x180:r={fps}:d={dur}",
            "-f", "lavfi", "-i", f"color=white:s=40x40:r={fps}:d={dur}"]
    if audio:
        args += ["-f", "lavfi", "-i",
                 f"sine=frequency=440:sample_rate=48000:duration={dur}"]
    args += ["-filter_complex", f"[0:v][1:v]overlay=x='{x_expr}':y=70[v]",
             "-map", "[v]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-pix_fmt", "yuv420p"]
    if audio:
        args += ["-map", "2:a", "-c:a", "aac", "-ar", "48000"]
    args.append(path)
    r = subprocess.run(args, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return path


a24 = make_source("a24.mp4", 24, 2)
b60 = make_source("b60.mp4", 60, 1)
c30 = make_source("c30.mp4", 30, 1)
right30 = make_source("right30.mp4", 30, 1, "20+200*t")
left30 = make_source("left30.mp4", 30, 1, "260-200*t")


def clip(cid, source, start, dur, sin=0.0, sout=None, kind="video"):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "duration": dur,
            "source_in": sin, "source_out": sout, "text": ""}


def project(clips, fps=30, house=None, extra_tracks=None):
    tracks = [{"id": "رئيسي", "kind": "video", "z_order": 0,
               "hidden": False, "clips": clips}]
    tracks += extra_tracks or []
    return {"schema": "story-nox-unified/2", "name": "اختبار-Q5",
            "timeline": {"width": 320, "height": 180, "fps": fps,
                         "tracks": tracks},
            "house_spec": house or {}}


# --- مشروع مختلط المعدل: 24 + 60 + 30 على خط 30، تراكب وكابشن ---
proj = project(
    [clip("A", a24, 0, 1, 0, 1), clip("B", b60, 1, 1, 0, 1),
     clip("C", c30, 2, 1, 0, 1)],
    house={"q5": {"cuts": {"A->B": {"shock": True},
                           "B->C": {"scene_change": True,
                                    "time_jump_s": 3600}}}},
    extra_tracks=[
        {"id": "تراكب", "kind": "video", "z_order": 10, "hidden": False,
         "clips": [clip("OV", c30, 0.5, 0.5)]},
        {"id": "كابشن", "kind": "caption", "z_order": 20, "hidden": False,
         "clips": [clip("K1", "", 0.2, 0.5, kind="text")]}])
cuts = m.build_cuts_from_project(proj, tmp)
print("Q5LINK-CUTS:", json.dumps(cuts["decisions"], ensure_ascii=False))
check("قطعان من المسار الرئيسي فقط", len(cuts["decisions"]) == 2
      and cuts["main_clips"] == ["A", "B", "C"], str(cuts["main_clips"]))
check("A->B صدمة معلنة R1 hard_cut",
      cuts["decisions"][0]["transition"] == "hard_cut"
      and cuts["decisions"][0]["rule"] == "R1")
check("B->C تغيير مشهد R3 dissolve بمدة",
      cuts["decisions"][1]["transition"] == "dissolve"
      and cuts["decisions"][1]["rule"] == "R3"
      and cuts["decisions"][1]["duration_s"] == 0.4)
check("كل قرار بسبب مسجل ومصدر سمات",
      all(d["reason"] and d["declared_source"] == "house_spec.q5.cuts"
          for d in cuts["decisions"]))
check("تراكب وكابشن مستبعدان بسببين مسجلين",
      {e["clip_id"] for e in cuts["excluded_clips"]} == {"OV", "K1"}
      and all(e["reason"] for e in cuts["excluded_clips"]),
      str(cuts["excluded_clips"]))

plan = m.conform_plan_for_project(proj, tmp)
methods = {e["clip_id"]: e["method"] for e in plan["plans"] if e["clip_id"] in "ABC"}
print("Q5LINK-CONFORM:", json.dumps(
    [{k: e[k] for k in ("clip_id", "source_fps", "method", "video_filter")}
     for e in plan["plans"]], ensure_ascii=False))
check("conform: ‏24 fps_filter و60 drop و30 none",
      methods == {"A": "fps_filter", "B": "drop_frames", "C": "none"},
      str(methods))
check("فلتر فعلي لكل كليب", all(e["video_filter"] == "fps=30:round=near"
                                 for e in plan["plans"]))

preview = os.path.join(tmp, "preview.mp4")
rep = m.render_project_conform_preview(proj, preview, tmp)
print("Q5LINK-PREVIEW measured:", json.dumps(rep["measured"]),
      "expected_dur:", rep["expected_duration_s"])
check("رندر معاينة حقيقي fps مقاس 30",
      rep["fps_ok"] and abs(rep["measured"]["fps"] - 30) <= 0.02,
      str(rep["measured"]["fps"]))
check("مدة المعاينة 3ث ناقص إذابة 0.4 مقاسة",
      rep["duration_ok"] and abs(rep["measured"]["duration_s"] - 2.6) <= 0.2,
      str(rep["measured"]["duration_s"]))
check("تراكب OV داخل المعاينة لا مستبعد منها",
      [o["clip_id"] for o in rep["overlay_clips"]] == ["OV"]
      and rep["overlay_clips"][0]["z_order"] == 10,
      str(rep["overlay_clips"]))

# --- retime ‏24->25: setpts+rubberband، مدة تنكمش بنسبة السرعة ---
proj25 = project([clip("A", a24, 0, 25 / 24, 0, 25 / 24)], fps=25)
plan25 = m.conform_plan_for_project(proj25, tmp)
e25 = plan25["plans"][0]
print("Q5LINK-RETIME:", json.dumps(e25, ensure_ascii=False))
check("retime_speed بسرعة 1.0417 وفلترا setpts/rubberband",
      e25["method"] == "retime_speed" and e25["speed_factor"] == 1.0417
      and e25["video_filter"].startswith("setpts=PTS/1.0417")
      and e25["audio_filter"] in ("rubberband=tempo=1.0417",
                                  "atempo=1.0417"))
rep25 = m.render_project_conform_preview(
    proj25, os.path.join(tmp, "preview25.mp4"), tmp)
print("Q5LINK-RETIME measured:", json.dumps(rep25["measured"]))
check("رندر retime fps مقاس 25 ومدة ≈1.0",
      abs(rep25["measured"]["fps"] - 25) <= 0.02
      and abs(rep25["measured"]["duration_s"] - 1.0) <= 0.2,
      str(rep25["measured"]))

# --- minterpolate اختياري لرفع 24->30 يُرندر ويُقاس ---
entry30 = next(e for e in plan["plans"] if e["clip_id"] == "A")
mint = m.render_conformed_clip(a24, os.path.join(tmp, "mint.mp4"), entry30,
                               duration_s=0.5, width=320, height=180,
                               use_minterpolate=True)
print("Q5LINK-MINTERPOLATE:", mint["filter"], json.dumps(mint["measured"]))
check("minterpolate فعلي بسلسلة ذيل وfps ناتج 30 مقاس ومدة محفوظة",
      mint["filter"].startswith("tpad=stop_mode=clone")
      and "minterpolate=fps=30" in mint["filter"]
      and "trim=end_frame=15" in mint["filter"]
      and abs(mint["measured"]["fps"] - 30) <= 0.02
      and abs(mint["measured"]["duration_s"] - 0.5) <= 0.05,
      mint["filter"] + " " + json.dumps(mint["measured"]))

# --- تراكب متعدد المسارات بـconform وترتيب z ونافذة زمنية (بكسل) ---
def solid(name, color, fps, dur=2):
    path = os.path.join(tmp, name)
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi",
         "-i", f"color={color}:s=320x180:r={fps}:d={dur}",
         "-f", "lavfi", "-i",
         f"sine=frequency=440:sample_rate=48000:duration={dur}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", path],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return path


def frame_mean(path, t):
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", path,
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    assert r.returncode == 0 and len(r.stdout) == 320 * 180 * 3, r.stderr
    px = r.stdout
    return tuple(sum(px[i::3]) / (320 * 180) for i in range(3))


main2 = solid("main2.mp4", "black", 30)
red24 = solid("red24.mp4", "red", 24)
blue60 = solid("blue60.mp4", "blue", 60)
ov_proj = project(
    [clip("M", main2, 0, 2, 0, 2)],
    extra_tracks=[
        {"id": "تراكب-أحمر", "kind": "video", "z_order": 10,
         "hidden": False, "clips": [clip("RED", red24, 0.5, 0.5)]},
        {"id": "تراكب-أزرق", "kind": "video", "z_order": 20,
         "hidden": False, "clips": [clip("BLUE", blue60, 0.75, 0.5)]},
        {"id": "تراكب-مخفي", "kind": "video", "z_order": 30,
         "hidden": True, "clips": [clip("HID", red24, 1.5, 0.5)]}])
ov_out = os.path.join(tmp, "preview-overlay.mp4")
ov_rep = m.render_project_conform_preview(ov_proj, ov_out, tmp)
print("Q5LINK-OVERLAY:", json.dumps(ov_rep["overlay_clips"],
                                     ensure_ascii=False),
      "measured:", json.dumps(ov_rep["measured"]))
check("تراكبان ظاهران بترتيب z وconform لكل منهما والمخفي خارج",
      [(o["clip_id"], o["conform_method"]) for o in ov_rep["overlay_clips"]]
      == [("RED", "fps_filter"), ("BLUE", "drop_frames")]
      and ov_rep["fps_ok"] and ov_rep["duration_ok"],
      str(ov_rep["overlay_clips"]))
m25, m60, m90, m150 = (frame_mean(ov_out, t)
                       for t in (0.25, 0.6, 0.9, 1.5))
print("Q5LINK-OVERLAY-PIXELS 0.25/0.6/0.9/1.5:",
      [tuple(round(v, 1) for v in x) for x in (m25, m60, m90, m150)])
check("بكسل: قبل النافذة أسود وداخلها أحمر",
      max(m25) < 40 and m60[0] > 180 and m60[2] < 80,
      f"{m25} {m60}")
check("بكسل: الأزرق الأعلى z يغطي الأحمر عند التداخل",
      m90[2] > 180 and m90[0] < 80, str(m90))
check("بكسل: بعد النافذتين والمخفي لا أحمر",
      max(m150) < 40, str(m150))

dup_proj = project(
    [clip("M", main2, 0, 1, 0, 1)],
    extra_tracks=[{"id": "تراكب", "kind": "video", "z_order": 10,
                   "hidden": False, "clips": [clip("M", red24, 0, 0.5)]}])
try:
    m.render_project_conform_preview(
        dup_proj, os.path.join(tmp, "dup.mp4"), tmp)
    check("معرّف تراكب مكرر مرفوض صراحة", False, "لم يرفع")
except m.Q5Rejected as e:
    check("معرّف تراكب مكرر مرفوض صراحة", "مكررة" in str(e), str(e))
bad_ov = project(
    [clip("M", main2, 0, 1, 0, 1)],
    extra_tracks=[{"id": "تراكب", "kind": "video", "z_order": 10,
                   "hidden": False,
                   "clips": [clip("BAD", red24, 0, None)]}])
try:
    m.render_project_conform_preview(
        bad_ov, os.path.join(tmp, "bad.mp4"), tmp)
    check("مدة تراكب فاسدة محجوبة لا انهيار", False, "لم يرفع")
except m.Q5Rejected as e:
    check("مدة تراكب فاسدة محجوبة لا انهيار",
          "غير صالحة" in str(e), str(e))

# --- استمرار split من نفس المصدر + فجوة + تداخل ---
split = project([clip("A1", a24, 0, 0.5, 0, 0.5),
                 clip("A2", a24, 0.5, 0.5, 0.5, 1.0)])
d = m.build_cuts_from_project(split, tmp)["decisions"][0]
check("split متواصل none_continuation R0-project",
      d["transition"] == "none_continuation" and d["rule"] == "R0-project",
      d["reason"])
gapped = project([clip("A", a24, 0, 1, 0, 1), clip("C", c30, 1.5, 1, 0, 1)])
d = m.build_cuts_from_project(gapped, tmp)["decisions"][0]
check("فجوة 0.5ث مسجلة وافتراضي R5", d["gap_s"] == 0.5
      and d["rule"] == "R5" and "فجوة" in d["reason"], d["reason"])
overlap = project([clip("A", a24, 0, 1, 0, 1), clip("C", c30, 0.5, 1, 0, 1)])
oc = m.build_cuts_from_project(overlap, tmp)
check("تداخل مسار رئيسي blocked صريح",
      oc["verdict"] == "blocked" and oc["decisions"][0]["blocks"])

# --- قفل إيقاع معلن + انعكاس حركة مقاس من مشروع ---
beat = project([clip("A", a24, 0, 1.03, 0, 1.03),
                clip("C", c30, 1.03, 1, 0, 1)],
               house={"q5": {"beat_grid": {"bpm": 60, "offset_s": 0}}})
d = m.build_cuts_from_project(beat, tmp)["decisions"][0]
check("قفل إيقاع 1.03->1.0 من house_spec",
      d["beat_lock"]["applied"] and d["beat_lock"]["snapped_time_s"] == 1.0,
      str(d["beat_lock"]))
rev_proj = project([clip("R", right30, 0, 1, 0, 1),
                    clip("L", left30, 1, 1, 0, 1)])
d = m.build_cuts_from_project(rev_proj, tmp, measure_motion=True)["decisions"][0]
print("Q5LINK-REVERSAL:", json.dumps(d["motion_reversal"], ensure_ascii=False))
check("انعكاس حركة يمين->يسار من المشروع محجوب",
      d["motion_reversal"]["reversal"] and d["blocks"]
      and d["motion_cosine"] <= -0.5)

# --- حجب: بلا conform، مصدر مفقود، فلتر unconformed ---
noconf = project([clip("A", a24, 0, 1, 0, 1)],
                 house={"q5": {"conform": False}})
try:
    m.q5_gate_for_project(noconf, tmp)
    check("بلا conform معلن محجوب", False, "لم يرفع")
except m.Q5Rejected as e:
    check("بلا conform معلن محجوب", "بلا conform" in str(e), str(e))
missing = project([clip("X", os.path.join(tmp, "غير-موجود.mp4"), 0, 1)])
mp = m.conform_plan_for_project(missing, tmp)
check("مصدر مفقود خطأ مسجل blocked",
      mp["verdict"] == "blocked" and mp["errors"], str(mp["errors"]))
try:
    m.conform_filter({"clip_id": "A", "method": "unconformed",
                      "timeline_fps": 30, "source_fps": 24})
    check("فلتر unconformed خطأ صريح", False, "لم يرفع")
except ValueError:
    check("فلتر unconformed خطأ صريح", True)

# --- كائن UnifiedProject الشكل + بوابة تكتب سجلًا + CLI ---
obj_clip = SimpleNamespace(id="A", kind="video", source=a24,
                           timeline_start=0.0, length=1.0, source_in=0.0,
                           source_out=1.0, text="")
obj_track = SimpleNamespace(id="رئيسي", kind="video", z_order=0,
                            hidden=False, clips=[obj_clip])
obj = SimpleNamespace(
    timeline=SimpleNamespace(width=320, height=180, fps=30,
                             sorted_tracks=lambda: [obj_track]),
    house_spec={})
gate = m.q5_gate_for_project(obj, tmp, out_dir=tmp)
check("بوابة على كائن مشروع + سجل مكتوب",
      gate["verdict"] == "pass" and os.path.isfile(gate["log"])
      and gate["fps_conform"]["plans"][0]["method"] == "fps_filter")
proj_path = os.path.join(tmp, "مشروع.json")
with open(proj_path, "w", encoding="utf-8") as f:
    json.dump(proj, f, ensure_ascii=False)
r = subprocess.run([sys.executable, os.path.join(HERE, "ربط-انتقالات-Q5.py"),
                    proj_path, "--out-dir", tmp],
                   capture_output=True, text=True)
check("CLI بوابة خروج 0 وتقرير pass",
      r.returncode == 0 and json.loads(r.stdout)["verdict"] == "pass",
      r.stderr[:200])

print(f"Q5LINK-RESULT {passed} ناجح {failed} فاشل")
raise SystemExit(1 if failed else 0)
