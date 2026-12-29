#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات انتقالات Q5: قاعدة قرار + conform + انعكاس من فريمات/فيديو مولد + إيقاع."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "q5", os.path.join(HERE, "انتقالات-Q5.py"))
q5 = importlib.util.module_from_spec(spec)
sys.modules["q5"] = q5
spec.loader.exec_module(q5)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def blob_frames(dx, n=6, w=80, h=45, x0=30, y0=18, size=10):
    """فريمات رمادية مولدة: مربع أبيض يتحرك dx بكسل/فريم أفقيًا."""
    frames = []
    for i in range(n):
        frame = [[0] * w for _ in range(h)]
        x = x0 + dx * i
        for y in range(y0, y0 + size):
            for xx in range(x, x + size):
                frame[y][xx] = 255
        frames.append(frame)
    return frames


# --- قياس حركة من فريمات مولدة وانعكاس عبر القطع ---
right = q5.measure_motion_vector(blob_frames(+4))
left = q5.measure_motion_vector(blob_frames(-4, x0=45))
print("Q5-MOTION right:", json.dumps(right), "left:", json.dumps(left))
check("حركة يمين مقاسة من فريمات", right["vector"][0] > 0 and abs(right["vector"][1]) < 0.01,
      str(right))
check("حركة يسار مقاسة من فريمات", left["vector"][0] < 0, str(left))
rev = q5.detect_motion_reversal(right, left)
print("Q5-REVERSAL:", json.dumps(rev, ensure_ascii=False))
check("انعكاس يمين->يسار مكشوف ومحجوب بلا تبرير",
      rev["reversal"] and rev["blocks"] and rev["cosine"] <= -0.5, rev["reason"])
same = q5.detect_motion_reversal(right, q5.measure_motion_vector(blob_frames(+3)))
check("اتجاه واحد لا انعكاس", not same["reversal"] and not same["blocks"],
      same["reason"])
just = q5.detect_motion_reversal(right, left, justification="انعكاس مقصود معلن للاختبار")
check("انعكاس مبرر معلن يمر مع بقاء العلم",
      just["reversal"] and not just["blocks"], just["reason"])
still = q5.measure_motion_vector(blob_frames(0))
check("ثبات: لا متجه مخترع", still["vector"] is None, still["reason"])

# --- قياس حركة من فيديو مولد فعليًا بـffmpeg ---
with tempfile.TemporaryDirectory() as td:
    vid = os.path.join(td, "حركة.mp4")
    raw = bytearray()
    for i in range(10):  # مربع أبيض 20x20 يتحرك +6px/فريم عند 10fps
        frame = bytearray(160 * 90)
        for y in range(35, 55):
            for x in range(10 + 6 * i, 30 + 6 * i):
                frame[y * 160 + x] = 255
        raw += frame
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo",
         "-pix_fmt", "gray", "-s", "160x90", "-r", "10", "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", vid],
        input=bytes(raw), check=True)
    mv = q5.measure_motion_from_video(vid, 0.0, 1.0)
    print("Q5-VIDEO-MOTION:", json.dumps(mv, ensure_ascii=False))
    check("حركة فيديو مولد مقاسة يمينًا من فريمات مفكوكة",
          mv["vector"] is not None and mv["vector"][0] > 0
          and mv["frames_decoded"] >= 2, str(mv))

# --- قاعدة القرار: كل قاعدة بحالتها وسببها ---
cases = [
    ("R1 صدمة", {"id": "c1", "shock": True, "scene_change": True},
     "hard_cut", "R1"),
    ("R2 مطابقة", {"id": "c2", "same_subject": True, "action_continuous": True,
                   "subject_pos_a": (0.50, 0.50), "subject_pos_b": (0.55, 0.52),
                   "motion_before": right, "motion_after": right},
     "match_cut", "R2"),
    ("R3 قفزة زمن", {"id": "c3", "scene_change": True, "time_jump_s": 3600},
     "dissolve", "R3"),
    ("R4 حوار متصل", {"id": "c4", "scene_change": True,
                      "dialogue_continuous": True},
     "hard_cut", "R4"),
    ("R5 افتراضي", {"id": "c5"}, "hard_cut", "R5"),
    ("مطابقة مرفوضة لبعد الموضوع",
     {"id": "c6", "same_subject": True, "action_continuous": True,
      "subject_pos_a": (0.10, 0.50), "subject_pos_b": (0.90, 0.50)},
     "hard_cut", "R5"),
]
for name, cut, want_t, want_r in cases:
    d = q5.decide_transition(cut)
    print(f"Q5-DECIDE {name}:", json.dumps(
        {k: d[k] for k in ("transition", "rule", "reason", "duration_s")},
        ensure_ascii=False))
    check(f"قرار {name}", d["transition"] == want_t and d["rule"] == want_r
          and bool(d["reason"]), d["reason"])

# انعكاس داخل قرار يحجب الخطة كلها
plan = q5.plan_transitions([{"id": "rev", "same_subject": True,
                             "action_continuous": True,
                             "subject_pos_a": (0.5, 0.5),
                             "subject_pos_b": (0.52, 0.5),
                             "motion_before": right, "motion_after": left}])
check("خطة بانعكاس غير مبرر محجوبة",
      plan["verdict"] == "blocked" and plan["blocks_delivery"]
      and plan["decisions"][0]["transition"] != "match_cut",
      plan["decisions"][0]["motion_reversal"]["reason"])

# --- conform fps مختلط المعدل ---
conf = q5.plan_fps_conform(
    [{"id": "a", "fps": 30, "duration_s": 2},
     {"id": "b", "fps": 60, "duration_s": 2},
     {"id": "c", "fps": 24, "duration_s": 2},
     {"id": "d", "fps": 25, "duration_s": 2}], timeline_fps=30)
print("Q5-CONFORM:", json.dumps(conf, ensure_ascii=False))
methods = {p["clip_id"]: p["method"] for p in conf["plans"]}
check("conform: مطابق none و60->30 حذف منتظم",
      methods["a"] == "none" and methods["b"] == "drop_frames", str(methods))
check("conform: 24 و25 على 30 بـfps_filter مع سبب judder",
      methods["c"] == "fps_filter" and methods["d"] == "fps_filter"
      and all(p["reason"] for p in conf["plans"]), str(methods))
conf25 = q5.plan_fps_conform([{"id": "e", "fps": 24, "duration_s": 2}],
                             timeline_fps=25)
print("Q5-CONFORM-RETIME:", json.dumps(conf25, ensure_ascii=False))
check("conform: 24->25 retime ضمن 5% يحفظ الفريمات",
      conf25["plans"][0]["method"] == "retime_speed"
      and conf25["plans"][0]["frames_delta"] == 0
      and abs(conf25["plans"][0]["speed_factor"] - 25 / 24) < 0.001,
      conf25["plans"][0]["reason"])
bad = q5.plan_fps_conform([{"id": "f", "fps": 24, "duration_s": 2}],
                          timeline_fps=30, conform=False)
check("مخالف بلا conform محجوب صراحة",
      bad["verdict"] == "blocked" and bad["errors"], "; ".join(bad["errors"]))
bad2 = q5.plan_fps_conform([{"id": "g", "duration_s": 2}], timeline_fps=30)
check("fps مفقود خطأ صريح لا افتراض",
      bad2["verdict"] == "blocked" and bad2["errors"], "; ".join(bad2["errors"]))

# --- قفل إيقاع عند شبكة معلنة فقط ---
snap = q5.snap_to_beat(1.03, {"bpm": 120, "offset_s": 0.0})
print("Q5-BEAT:", json.dumps(snap, ensure_ascii=False))
check("قفل نبضة 120bpm: 1.03->1.0",
      snap["applied"] and snap["snapped_time_s"] == 1.0
      and snap["shift_s"] == -0.03, snap["reason"])
far = q5.snap_to_beat(1.25, {"bpm": 120, "offset_s": 0.0})
check("بعيد عن نبضة: لا فرض صامت ومحجوب",
      not far["applied"] and far["blocks"], far["reason"])
none_grid = q5.snap_to_beat(1.25, None)
check("بلا شبكة معلنة: not_applicable بلا إزاحة",
      not none_grid["applied"] and not none_grid["blocks"]
      and none_grid["shift_s"] == 0.0, none_grid["reason"])
explicit = q5.snap_to_beat(2.05, {"beat_times_s": [0.0, 1.0, 2.0, 3.0]})
check("شبكة نبضات صريحة تقفل", explicit["applied"]
      and explicit["snapped_time_s"] == 2.0, explicit["reason"])

# خطة مجمعة سليمة: قرار + conform + إيقاع
plan = q5.plan_transitions(
    [{"id": "ok", "shock": True, "cut_time_s": 1.03,
      "beat_grid": {"bpm": 120, "offset_s": 0.0}}],
    clips=[{"id": "a", "fps": 60, "duration_s": 2}], timeline_fps=30)
check("خطة مجمعة سليمة pass بأسباب مسجلة",
      plan["verdict"] == "pass"
      and plan["decisions"][0]["beat_lock"]["applied"]
      and plan["fps_conform"]["plans"][0]["method"] == "drop_frames",
      plan["decisions"][0]["reason"])

print(f"Q5: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
