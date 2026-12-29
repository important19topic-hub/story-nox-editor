#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: تحسين-رؤية-وصوت.py + مميزات-رؤية.py
+ إصلاح-صوت-وكابشن.py (كان مقترنًا بحلّال موضع كابشن فقط؛ هنا فخ
سقوط السرد وإصلاحه وتجميع أحداث وطاقة صمت فعليًا).

رفض آمن عند غياب دليل (سواد/شكل خاطئ) بدل صندوق مخمّن، عوائق
كابشن ومسار متابعة من تتبع مركّب، تحليل همهمة 50Hz وتنظيف صوت
فعلي بقياس LUFS قبل/بعد. لا نموذج وجوه ولا تعرّف هوية.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile

import numpy as np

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


v2 = load("paired_vision2", "تحسين-رؤية-وصوت.py")
v1 = load("paired_vision1", "مميزات-رؤية.py")
check("استيراد الوحدتين وواجهتهما",
      all(hasattr(v2, f) for f in ("detect_in_frame_v2", "clean_audio",
                                   "analyze_audio", "measure_loudness"))
      and all(hasattr(v1, f) for f in ("detect_in_frame", "skin_mask",
                                       "plan_follow_path",
                                       "obstacles_from_track")))

st = v2.detector_status_v2()
check("رؤية: حالة معلنة بلا مدفوع/تنزيل/تعرّف هوية",
      st["paid_or_download"] is False and st["identity_recognition"] is False
      and st["face_model_on_disk"] is False, st["backend_v2"][:60])
st1 = v1.detector_status()
check("مميزات: حالة معلنة بلا مدفوع/تعرّف هوية",
      st1["paid_or_download"] is False
      and st1["identity_recognition"] is False)

black = np.zeros((160, 90, 3), np.uint8)
for label, fn in (("رؤية v2", v2.detect_in_frame_v2),
                  ("مميزات v1", v1.detect_in_frame)):
    det = fn(black)
    check(f"{label}: سواد كامل رفض آمن best=None لا صندوق مخمّن",
          det["refused"] is True and det["best"] is None
          and det["detections"] == [], det["reason"])
    check(f"{label}: إطار بشكل خاطئ خطأ صريح",
          raises(lambda fn=fn: fn(np.zeros((10, 10), np.uint8)), ValueError))

check("مميزات: قناع بشرة على سواد صفر",
      float(v1.skin_mask(black).mean()) == 0.0)

track = {"sample_fps": 5, "samples": [
    {"t": i / 5, "box_rel": [0.4, 0.2, 0.6, 0.5], "conf": 0.9,
     "accepted": True, "kind": "face_like", "cx": 0.5, "cy": 0.35}
    for i in range(10)]}
obs = v1.obstacles_from_track(track, 720, 1280)
check("مميزات: عوائق كابشن من تتبع واثق داخل الإطار بعرض حقيقي",
      bool(obs) and obs[0]["box"][2] > 100 and obs[0]["box"][3] > 300
      and 0 <= obs[0]["box"][0] and obs[0]["box"][0] + obs[0]["box"][2] <= 720,
      str(obs)[:160])
empty_track = {"sample_fps": 5, "samples": []}
check("مميزات: تتبع فارغ بلا عوائق وبلا مسار متابعة مخترع",
      v1.obstacles_from_track(empty_track, 720, 1280) == []
      and v1.plan_follow_path(empty_track, 0.5) == []
      and v1.autoframe_subjects(empty_track) == [])
path = v1.plan_follow_path(track, 0.5)
check("مميزات: مسار متابعة بخطوات محدودة",
      bool(path), str(path)[:160])
check("رؤية: تتبع فيديو مفقود يفشل صراحة",
      raises(lambda: v1.track_video("/tmp/nope-xyz-123.mp4")))

with tempfile.TemporaryDirectory() as td:
    wav = os.path.join(td, "hum.wav")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
         "-f", "lavfi", "-i", "sine=frequency=50:duration=2",
         "-filter_complex", "[0][1]amix=inputs=2:weights=1 2",
         "-ar", "48000", wav], check=True)
    ana = v2.analyze_audio(wav)
    check("صوت: كشف همهمة 50Hz وتوافقياتها",
          ana["hum"]["fundamental"] == 50
          and 100 in ana["hum"]["harmonics_hz"], str(ana["hum"]))
    out = os.path.join(td, "clean.wav")
    rep = v2.clean_audio(wav, out, target_lufs=-16.0)
    loud = v2.measure_loudness(out)
    check("صوت: تنظيف فعلي يقترب من LUFS الهدف",
          os.path.isfile(out) and abs(loud["lufs"] - (-16.0)) <= 1.0,
          f"lufs={loud['lufs']}")
    check("صوت: تقرير التنظيف يعلن الطريقة والهدف",
          "spectral-gate" in rep["chain_info"]["method"]
          and rep["target_lufs"] == -16.0)
    check("صوت: قياس ملف مفقود يفشل صراحة",
          raises(lambda: v2.measure_loudness(os.path.join(td, "nope.wav"))))
    check("صوت: تنظيف مصدر مفقود يفشل ولا يخترع ناتجًا",
          raises(lambda: v2.clean_audio(os.path.join(td, "nope.wav"),
                                        os.path.join(td, "x.wav"))))

# ============================================================ إصلاح صوت وكابشن
capfix = load("paired_caption_fix", "إصلاح-صوت-وكابشن.py")
check("إصلاح-صوت-وكابشن: استيراد وواجهة معلنة",
      all(hasattr(capfix, n) for n in (
          "analyze_narration_drop_risk", "fix_narration_drop",
          "preflight_before_render", "uncovered_intervals",
          "group_words_into_caption_events",
          "compute_energy_and_voiced_probability", "detect_speech_segments")))

trap = {"timeline": {"tracks": [
    {"id": "V", "kind": "video", "clips": [
        {"id": "v1", "kind": "video", "source": "raw.mp4",
         "timeline_start": 0, "source_in": 10, "duration": 10}]},
    {"id": "A", "kind": "audio", "clips": [
        {"id": "sfx", "kind": "audio", "source": "hit.wav",
         "timeline_start": 2, "source_in": 0, "duration": 1}]}]}}
risk = capfix.analyze_narration_drop_risk(trap)
check("سقوط سرد: مسار مؤثرات وحده يكشف 10ث سرد مكشوفة (فخ صامت)",
      risk["narration_drop_risk"] is True and risk["sfx_only_trap"] is True
      and risk["uncovered_narration_seconds"] == 10.0
      and risk["uncovered_video_clips"] == ["v1"])
fixed, before, after, added = capfix.fix_narration_drop(trap)
check("سقوط سرد: الإصلاح يضيف صوت المصدر بنفس الإزاحة ويغلق الخطر",
      after["narration_drop_risk"] is False and len(added) == 1
      and added[0]["source"] == "raw.mp4"
      and added[0]["timeline_start"] == 0.0
      and added[0]["source_in"] == 10.0 and added[0]["source_out"] == 20.0)
check("سقوط سرد: بلا مسار صوت فعّال لا خطر (عكس ضمني) والأصل لا يُمس",
      capfix.analyze_narration_drop_risk(
          {"timeline": {"tracks": [trap["timeline"]["tracks"][0]]}}
      )["narration_drop_risk"] is False
      and len(trap["timeline"]["tracks"]) == 2)
muted = {"timeline": {"tracks": [
    {"id": "V", "kind": "video", "clips": [
        {"id": "v1", "kind": "video", "source": "raw.mp4",
         "timeline_start": 0, "source_in": 0, "duration": 5,
         "muted": True}]},
    trap["timeline"]["tracks"][1]]}}
check("سقوط سرد: كليب مكتوم صمت مقصود معفى صراحة لا خطر مخترع",
      capfix.analyze_narration_drop_risk(muted)["narration_drop_risk"]
      is False)
check("بوابة قبل رندر: block يحجب الخطر وreport يبلّغ بلا إصلاح ووضع مجهول مرفوض",
      raises(lambda: capfix.preflight_before_render(trap, mode="block"),
             capfix.NarrationDropBlocked)
      and capfix.preflight_before_render(trap, mode="report")[1]["ok"]
      is False
      and raises(lambda: capfix.preflight_before_render(trap, mode="؟"),
                 ValueError))
check("فترات مكشوفة: متمم حسابي دقيق داخل المجال",
      capfix.uncovered_intervals(0, 10, [(2, 4), (6, 7)])
      == [(0, 2), (4, 6), (7, 10)]
      and capfix.uncovered_intervals(0, 5, [(0, 5)]) == [])
events = capfix.group_words_into_caption_events([
    {"word": "مرحبا", "start": 0, "end": 0.4},
    {"word": "**صدمة**", "start": 0.5, "end": 0.9},
    {"word": "بعيد", "start": 3, "end": 3.4}])
check("تجميع كابشن: فجوة تفصل حدثًا وكلمة الصدمة تُعلَّم وتُجرَّد",
      len(events) == 2 and events[0]["text"] == "مرحبا صدمة"
      and events[0]["shock"] is True and events[1]["shock"] is False)
_db, voiced, vad = capfix.compute_energy_and_voiced_probability(
    np.zeros(16000, dtype=np.float32))
check("طاقة/تصويت: صمت رقمي احتمال صفر ومقاطع كلام فارغة لا توقيت مخترع",
      float(voiced.max()) == 0.0
      and capfix.detect_speech_segments(voiced) == [])
t = np.arange(16000, dtype=np.float32) / 16000.0
tone = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
tone[:4000] = 0
tone[12000:] = 0
_db, voiced, vad = capfix.compute_energy_and_voiced_probability(tone)
segs = capfix.detect_speech_segments(voiced)
check("طاقة/تصويت: نغمة وسط صمت تُكشف مقطعًا واحدًا في موضعها تقريبًا",
      len(segs) == 1 and abs(segs[0][0] - 0.25) < 0.15
      and abs(segs[0][1] - 0.75) < 0.15, str(segs))
check("محاذاة صوتية: بلا صوت ولا تفريغ خطأ صريح",
      raises(lambda: capfix.align_caption_words_acoustically(), ValueError))

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
