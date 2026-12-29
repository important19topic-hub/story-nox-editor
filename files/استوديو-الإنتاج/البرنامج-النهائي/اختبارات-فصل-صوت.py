#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات فصل الصوت عن الصورة فعليًا (unlink_audio/relink_audio).

يثبت: الفصل يحوّل المضمّن كليبَ صوت حقيقيًا بنفس المصدر والتوقيت
وsource_in/out وgain ويُحفظ ويُتراجع؛ قص/نقل/حذف المفصول لا يمس
الفيديو والعكس؛ العرض لا يشتق مكررًا ولا يربط المفصول؛ الرندر
_pipeline_audio بمشروع كليبي فيديو بصوت وفصل واحد وقص صوته يبقي
صوت الآخر (عكس فجوة غير المفصول) ويُسقط المقصوص قياس طاقة نوافذ،
والفحص القبلي fix يجسّد غير المفصول فقط فلا مضاعفة؛ رفض صريح
(مفصول أصلًا/غير فيديو/بلا مضمّن/مقترن حقيقي/ربط معدّل)؛ split
يرث العلامة؛ زر واجهة عبر HTTP فعلي؛ ورندر run_project_file
كاملًا (لا _pipeline_audio وحده) بمشروع كليبين فُصل صوت أولهما
وقُصّ ونُقل مستقلًا حتى الناتج وبوابات ما بعد التصدير، بتحقق
ffprobe وقياس نوافذ: الصمت قبل/بعد المنقول المقصوص، ومستوى
المفصول ≈ مستوى الثاني (لا مضاعفة مضمّن ولا إسقاط سرد).
حدّان معلنان سابقًا: (أ) preflight report مع مفصول محذوف في
المسار المتسلسل لا يُسكت غير المفصول (الحارس يجسّده في نسخة
الرندر وحدها) ولا يُحيي المفصول؛ (ب) مفصول محذوف+منحنى سرعة
في التراكب المباشر لا يفرض pipeline: mix يعيد توقيت مضمّن غير
المفصول (نغمتان متعاقبتان تثبتان التمديد) ويكتم المفصول،
وكليب الفحص القبلي fix المضاف لا يضاعف؛ (ج) مفصول موجود
(مقصوص/منقول/مكتوم)+سرعة على كليب آخر: هجين mix_pipeline —
مضمّن الآخر معاد التوقيت بالسرعة وكليب المفصول الصريح وحده
فوقه، بلا مضاعفة مضاف fix ولا إحياء مضمّن المفصول، وكاش
التركيب لا يخبز الصريح (نقله يظهر مع إصابة الكاش)، وfix
وreport معًا، وصريح مقترن كامل بكليب السرعة يكتم مضمّنه
والجزئي يرجع pipeline معلنًا بلا مضاعفة.
التشغيل: python3 اختبارات-فصل-صوت.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import copy
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-فصل-صوت")
spec = importlib.util.spec_from_file_location(
    "final_program_unlink", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_unlink"] = prog
spec.loader.exec_module(prog)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def clip(cid, kind, source, start, dur, gain=0.0, text=""):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "source_in": 0.0,
            "source_out": dur if kind != "text" else None,
            "duration": dur, "text": text, "opacity": 1.0,
            "gain_db": gain, "scale": 1.0}


def project_dict(name, tracks):
    return {"schema": "story-nox-unified/2", "name": name,
            "timeline": {"width": 320, "height": 240, "fps": 24,
                         "tracks": tracks},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": {}, "edit_requests": [], "approvals": {},
            "provenance": {}}


def track(tid, kind, z, clips):
    return {"id": tid, "kind": kind, "z_order": z, "muted": False,
            "hidden": False, "clips": clips}


def two_clip_tracks():
    return [track("رئيسي", "video", 0, [
                clip("أ", "video", "أ.mp4", 0.0, 2.0, gain=-6.0),
                clip("ب", "video", "ب.mp4", 2.0, 2.0)]),
            track("كابشن", "caption", 20, [
                clip("ك1", "text", "", 0.2, 1.0, text="باب")])]


def write_project(fname, name, tracks):
    path = os.path.join(TMP, fname)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(project_dict(name, tracks), f, ensure_ascii=False)
    return path


def make_media(fname, freq=None):
    path = os.path.join(TMP, fname)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
           "-i", "color=c=0x202020:s=320x240:r=24:d=2"]
    if freq:
        cmd += ["-f", "lavfi", "-i",
                f"sine=frequency={freq}:sample_rate=48000:duration=2",
                "-af", "volume=0.5", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", path]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return path


def make_bright_media(fname, freq, color):
    """مصدر مضيء موسوم bt709 بصوت -13dB لرندر run_project_file
    الكامل (بوابة 15 لا تحجب الظلمة، وLUFS يدخل النطاق بكسب +18)."""
    path = os.path.join(TMP, fname)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
         "-i", f"color=c={color}:s=320x240:r=24:d=2",
         "-f", "lavfi", "-i",
         f"sine=frequency={freq}:sample_rate=48000:duration=2",
         "-vf", "format=yuv420p,setparams=range=limited:"
                "color_primaries=bt709:color_trc=bt709:colorspace=bt709",
         "-af", "volume=-13dB", "-c:v", "libx264", "-preset", "veryfast",
         "-c:a", "aac", "-ar", "48000", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-colorspace", "bt709",
         "-color_range", "tv", "-shortest", path],
        check=True, capture_output=True, text=True)
    return path


def probe_streams(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,sample_rate",
         "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def window_db(path, a, b):
    """RMS dBFS لنافذة [a,b] بفك فعلي mono 16k."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
         "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True, check=True)
    import array
    s = array.array("f")
    s.frombytes(r.stdout[:len(r.stdout) // 4 * 4])
    seg = s[int(a * 16000):int(b * 16000)]
    rms = math.sqrt(sum(x * x for x in seg) / max(len(seg), 1) + 1e-12)
    return round(20 * math.log10(rms + 1e-9), 2)


def tone_db(path, a, b, freq):
    """قدرة Goertzel عند freq في نافذة [a,b] dBFS تقريبيًا."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1",
         "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True, check=True)
    import array
    s = array.array("f")
    s.frombytes(r.stdout[:len(r.stdout) // 4 * 4])
    seg = s[int(a * 16000):int(b * 16000)]
    if not seg:
        return -120.0
    w = 2 * math.pi * freq / 16000
    cw, coeff = math.cos(w), 2 * math.cos(w)
    s0 = s1 = s2 = 0.0
    for x in seg:
        s0 = x + coeff * s1 - s2
        s2, s1 = s1, s0
    power = s1 * s1 + s2 * s2 - coeff * s1 * s2
    amp = 2 * math.sqrt(max(power, 0.0)) / len(seg)
    return round(20 * math.log10(amp / math.sqrt(2) + 1e-9), 2)


def make_two_tone_media(fname, color="0xB8B8B8"):
    """مصدر مضيء bt709: 440Hz ثانية ثم 1320Hz ثانية، -13dB."""
    path = os.path.join(TMP, fname)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
         "-i", f"color=c={color}:s=320x240:r=24:d=2",
         "-f", "lavfi", "-i",
         "sine=frequency=440:sample_rate=48000:duration=1",
         "-f", "lavfi", "-i",
         "sine=frequency=1320:sample_rate=48000:duration=1",
         "-filter_complex",
         "[0:v]format=yuv420p,setparams=range=limited:"
         "color_primaries=bt709:color_trc=bt709:colorspace=bt709[v];"
         "[1:a][2:a]concat=n=2:v=0:a=1,volume=-13dB[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
         "-preset", "veryfast", "-c:a", "aac", "-ar", "48000",
         "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-color_range", "tv", path],
        check=True, capture_output=True, text=True)
    return path


def duration_of(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())


def rejects(state, body, needle):
    try:
        state.edit(body)
        return False, "لم يُرفض"
    except ValueError as e:
        return needle in str(e), str(e)


def display_clips(state):
    view = state.timeline(validation_errors=[])
    return view, [c for t in view["display_tracks"] for c in t["clips"]]


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    make_media("أ.mp4", 440)
    make_media("ب.mp4", 880)
    make_media("صامت.mp4")
    path = write_project("مشروع-كليبين.json", "فصل-صوت", two_clip_tracks())
    state = prog.UiState(path, os.path.join(TMP, "ناتج"), base_dir=TMP)

    # --- قبل الفصل: مشتقان مرتبطان
    _v, clips = display_clips(state)
    derived = [c for c in clips if c.get("derived")]
    check("قبل الفصل: مشتقان مرتبطان (أ،ب)",
          sorted(c["derived_from"] for c in derived) == ["أ", "ب"]
          and all(c["link_id"] for c in derived), derived)

    # --- الفصل الفعلي
    r = state.edit({"op": "unlink_audio", "clip_id": "أ"})
    check("unlink يرجع كليب صوت حقيقيًا بنفس التوقيت والمصدر والكسب",
          r["audio_clip_id"] == "صوت-أ" and r["start"] == 0.0
          and r["duration"] == 2.0 and r["source_in"] == 0.0
          and r["source_out"] == 2.0 and r["gain_db"] == -6.0, r)
    saved = read_json(path)
    saved_clips = [c for t in saved["timeline"]["tracks"]
                   for c in t["clips"]]
    saved_audio = next((c for c in saved_clips if c["id"] == "صوت-أ"),
                       None)
    check("الفصل محفوظ على القرص: كليب صوت + علامة audio_unlinked",
          saved_audio is not None and saved_audio["kind"] == "audio"
          and saved_audio["source"] == "أ.mp4"
          and saved["house_spec"].get("audio_unlinked")
          == {"أ": "صوت-أ"}, saved.get("house_spec"))
    _v, clips = display_clips(state)
    by_id = {}
    for c in clips:
        by_id.setdefault(c["id"], []).append(c)
    derived = [c for c in clips if c.get("derived")]
    check("العرض بعد الفصل: مشتق ب وحده، والمفصولان بلا link_id",
          [c["derived_from"] for c in derived] == ["ب"]
          and by_id["أ"][0]["link_id"] is None
          and by_id["أ"][0]["unlinked"] is True
          and by_id["صوت-أ"][0]["link_id"] is None
          and by_id["صوت-أ"][0]["unlinked"] is True
          and by_id["صوت-أ"][0]["derived"] is False, clips)

    # --- رفض صريح
    ok, msg = rejects(state, {"op": "unlink_audio", "clip_id": "أ"},
                      "مفصول أصلًا")
    check("رفض فصل المفصول أصلًا", ok, msg)
    ok, msg = rejects(state, {"op": "unlink_audio", "clip_id": "صوت-أ"},
                      "مفصول أصلًا")
    check("رفض فصل كليب الصوت المفصول نفسه", ok, msg)
    ok, msg = rejects(state, {"op": "unlink_audio", "clip_id": "ك1"},
                      "لكليب فيديو فقط")
    check("رفض فصل كليب غير فيديو (نص)", ok, msg)
    ok, msg = rejects(state, {"op": "relink_audio", "clip_id": "ب"},
                      "غير مفصول أصلًا")
    check("رفض ربط غير المفصول", ok, msg)

    # --- قص الصوت المفصول مستقلًا + رندر صوت الخط بقياس نوافذ
    r = state.edit({"op": "trim", "clip_id": "صوت-أ", "edge": "end",
                    "delta": -1.0})
    _tr, vclip = state.project.timeline.find_clip("أ")
    check("قص صوت المفصول -1ث لا يمس كليب الفيديو",
          r["duration"] == 1.0 and vclip.length == 2.0
          and vclip.source_out == 2.0, r)
    out1 = os.path.join(TMP, "صوت-خط-1.m4a")
    info = prog._pipeline_audio(state.project, TMP, 4.0, out1)
    db_a, db_gap, db_b = (window_db(out1, 0.2, 0.8),
                          window_db(out1, 1.2, 1.8),
                          window_db(out1, 2.2, 3.8))
    check("رندر: صوت أ الباقي مسموع، المقصوص صامت، صوت ب باقٍ",
          db_a > -40 and db_gap < -50 and db_b > -40,
          f"أ={db_a} مقصوص={db_gap} ب={db_b}")
    check("رندر: مدة 4ث وكليبان (حقيقي+عكس فجوة ب) بلا إسقاط",
          abs(duration_of(out1) - 4.0) < 0.15
          and info["clips"] == 2 and info["real_audio_clips"] == 1
          and info["embedded_audio_mirrored"] == 1
          and info["audio_unlinked"] == ["أ"], info)

    # --- الفحص القبلي fix: يجسّد ب فقط، ولا مضاعفة بعده
    fixed, pre = prog.fix_audio_caption_mod().preflight_before_render(
        state.project, mode="fix", base_dir=TMP)
    check("preflight fix: أضيف صوت ب وحده والمفصول معفى معلن",
          pre["added_audio_clips"] == ["صوت-سرد-مصلح-ب-1"]
          and pre["before"]["audio_unlinked"] == ["أ"]
          and not pre["after"]["narration_drop_risk"], pre)
    fixed_proj = prog.runner().schema.UnifiedProject.from_dict(
        copy.deepcopy(fixed))
    out2 = os.path.join(TMP, "صوت-خط-2.m4a")
    info2 = prog._pipeline_audio(fixed_proj, TMP, 4.0, out2)
    db_b2 = window_db(out2, 2.2, 3.8)
    check("بعد fix لا مضاعفة: عكس 0 وبنفس مستوى ب (±3dB)",
          info2["embedded_audio_mirrored"] == 0
          and info2["real_audio_clips"] == 2
          and abs(db_b2 - db_b) <= 3.0, f"{info2} ب={db_b}->{db_b2}")

    # --- نقل مستقل + undo/redo
    state.edit({"op": "move", "clip_id": "صوت-أ", "start": 0.25})
    _tr, vclip = state.project.timeline.find_clip("أ")
    _tr, aclip = state.project.timeline.find_clip("صوت-أ")
    check("نقل الصوت المفصول لا يمس الفيديو",
          aclip.timeline_start == 0.25 and vclip.timeline_start == 0.0)
    state.edit({"op": "undo"})
    _tr, aclip = state.project.timeline.find_clip("صوت-أ")
    check("undo يعيد نقل الصوت", aclip.timeline_start == 0.0)
    state.edit({"op": "redo"})
    _tr, aclip = state.project.timeline.find_clip("صوت-أ")
    check("redo يعيد النقل", aclip.timeline_start == 0.25)
    state.edit({"op": "undo"})
    # قص الفيديو ب لا يمس صوت أ المفصول
    state.edit({"op": "trim", "clip_id": "ب", "edge": "end",
                "delta": -0.5})
    _tr, aclip = state.project.timeline.find_clip("صوت-أ")
    check("قص فيديو آخر لا يمس الصوت المفصول",
          aclip.length == 1.0 and aclip.timeline_start == 0.0)
    state.edit({"op": "undo"})

    # --- حذف الصوت المفصول: صمت مقصود لا يُحيا
    state.edit({"op": "delete", "clip_id": "صوت-أ"})
    _v, clips = display_clips(state)
    derived = [c for c in clips if c.get("derived")]
    check("حذف المفصول: لا اشتقاق لأ، ومشتق ب وحده",
          [c["derived_from"] for c in derived] == ["ب"], derived)
    out3 = os.path.join(TMP, "صوت-خط-3.m4a")
    info3 = prog._pipeline_audio(state.project, TMP, 4.0, out3)
    check("رندر بعد حذف المفصول: أ صامت وب مسموع (لا إحياء)",
          window_db(out3, 0.2, 1.8) < -50
          and window_db(out3, 2.2, 3.8) > -30
          and info3["embedded_audio_mirrored"] == 1, info3)
    guard_proj = prog.runner().schema.UnifiedProject.from_dict(
        copy.deepcopy(state.project.to_dict()))
    check("حارس الصمت المتسلسل يحقن مرة واحدة عند غياب كليبات صوت",
          prog._ensure_unlinked_silence_guard(guard_proj) is True
          and prog._ensure_unlinked_silence_guard(guard_proj) is False)

    # --- relink بعد الحذف ثم undo/redo، وفصل جديد وربط آمن/مرفوض
    r = state.edit({"op": "relink_audio", "clip_id": "أ"})
    _v, clips = display_clips(state)
    derived = sorted(c["derived_from"] for c in clips
                     if c.get("derived"))
    check("relink بعد حذف الصوت يعيد المضمّن المشتق",
          r["restored_embedded"] is True and derived == ["أ", "ب"], r)
    state.edit({"op": "undo"})
    check("undo الربط يعيد العلامة بلا كليب صوت",
          prog._audio_unlinked_map(state.project) == {"أ": ["صوت-أ"]}
          and state.project.timeline.find_clip("صوت-أ") is None)
    state.edit({"op": "redo"})
    state.edit({"op": "unlink_audio", "clip_id": "أ"})
    state.edit({"op": "trim", "clip_id": "صوت-أ", "edge": "end",
                "delta": -0.5})
    ok, msg = rejects(state, {"op": "relink_audio", "clip_id": "صوت-أ"},
                      "عُدّل")
    check("رفض ربط صوت مفصول معدّل (مقصوص)", ok, msg)
    state.edit({"op": "undo"})
    r = state.edit({"op": "relink_audio", "clip_id": "صوت-أ"})
    check("relink المطابق حرفيًا يحذف الكليب والعلامة",
          r["audio_clip_id"] == "صوت-أ" and r["unlinked"] is False
          and state.project.timeline.find_clip("صوت-أ") is None
          and prog._audio_unlinked_map(state.project) == {}, r)

    # --- رفض: بلا مضمّن / مقترن حقيقي أصلًا
    p2 = write_project("مشروع-صامت.json", "صامت", [
        track("رئيسي", "video", 0, [
            clip("س", "video", "صامت.mp4", 0.0, 2.0)])])
    st2 = prog.UiState(p2, os.path.join(TMP, "ناتج2"), base_dir=TMP)
    ok, msg = rejects(st2, {"op": "unlink_audio", "clip_id": "س"},
                      "بلا مسار صوت مضمّن")
    check("رفض فصل مصدر بلا صوت مضمّن", ok, msg)
    p3 = write_project("مشروع-مقترن.json", "مقترن", [
        track("رئيسي", "video", 0, [
            clip("أ", "video", "أ.mp4", 0.0, 2.0)]),
        track("صوت", "audio", 0, [
            clip("صوت-حقيقي", "audio", "أ.mp4", 0.0, 2.0)])])
    st3 = prog.UiState(p3, os.path.join(TMP, "ناتج3"), base_dir=TMP)
    ok, msg = rejects(st3, {"op": "unlink_audio", "clip_id": "أ"},
                      "مقترن أصلًا")
    check("رفض فصل له صوت حقيقي مقترن (لا مضاعفة)", ok, msg)

    # --- split يرث العلامة (فيديو وصوت)
    p4 = write_project("مشروع-تقسيم.json", "تقسيم", two_clip_tracks())
    st4 = prog.UiState(p4, os.path.join(TMP, "ناتج4"), base_dir=TMP)
    st4.edit({"op": "unlink_audio", "clip_id": "أ"})
    st4.edit({"op": "split", "clip_id": "أ", "at": 1.0})
    st4.edit({"op": "split", "clip_id": "صوت-أ", "at": 1.0})
    _v, clips = display_clips(st4)
    derived = [c for c in clips if c.get("derived")]
    linked = [c["id"] for c in clips if c.get("link_id")
              and c["id"] != "ب"]
    check("split المفصول: لا مشتق لأ وشطراه ولا ربط لصوته المقسّم",
          [c["derived_from"] for c in derived] == ["ب"]
          and linked == []
          and set(prog._audio_unlinked_map(st4.project))
          == {"أ", "أ-ب"}, (derived, linked))

    # --- رندر run_project_file كاملًا بمشروع صوت مفصول فعليًا
    # كليبان مضيئان بكسب +18 (يعوّض تدرج الخط): فصل أ وقص صوته
    # 2ث→1ث ونقله 0→0.5ث، فيُسمع 0.5–1.5 فقط وصمت قبلها وبعدها
    # حتى ب (2–4)؛ أي إحياء/مضاعفة للمضمّن يكسر الصمت أو يرفع
    # مستوى أ نحو +6dB فوق ب، وأي إسقاط لب يكسر نافذته.
    make_bright_media("رندر-أ.mp4", 440, "0xC0C0C0")
    make_bright_media("رندر-ب.mp4", 880, "0xB8B8B8")
    p6 = write_project("مشروع-رندر-كامل.json", "رندر-مفصول", [
        track("رئيسي", "video", 0, [
            clip("أ", "video", "رندر-أ.mp4", 0.0, 2.0, gain=18.0),
            clip("ب", "video", "رندر-ب.mp4", 2.0, 2.0, gain=18.0)]),
        track("كابشن", "caption", 20, [
            clip("ك1", "text", "", 0.2, 1.0, text="باب")])])
    st6 = prog.UiState(p6, os.path.join(TMP, "ناتج6"), base_dir=TMP)
    st6.edit({"op": "unlink_audio", "clip_id": "أ"})
    st6.edit({"op": "trim", "clip_id": "صوت-أ", "edge": "end",
              "delta": -1.0})
    st6.edit({"op": "move", "clip_id": "صوت-أ", "start": 0.5})
    _tr, vclip = st6.project.timeline.find_clip("أ")
    _tr, aclip = st6.project.timeline.find_clip("صوت-أ")
    check("رندر كامل/تحضير: الصوت المفصول 0.5–1.5 والفيديو 0–2 كما هو",
          aclip.timeline_start == 0.5 and aclip.length == 1.0
          and vclip.timeline_start == 0.0 and vclip.length == 2.0
          and prog._audio_unlinked_map(st6.project)
          == {"أ": ["صوت-أ"]})
    out6 = os.path.join(TMP, "ناتج-رندر-كامل")
    s = prog.run_project_file(p6, out6, TMP)
    final = s.get("final") or ""
    check("run_project_file كامل: ok ونهائي موجود ومراحل الخط كلها ok",
          s.get("ok") is True and os.path.isfile(final)
          and os.path.dirname(os.path.abspath(final)) == out6
          and [x["name"] for x in s.get("stages") or []]
          == ["تحقق-وقواعد", "كابشن-ass", "رندر-هرمي",
              "حرق-كابشن", "بوابات-وproof"]
          and all(x["ok"] for x in s["stages"]),
          str(s.get("stages")))
    pre = s.get("preflight") or {}
    check("رندر كامل/preflight: جسّد ب وحده والمفصول أ معفى بلا خطر إسقاط",
          pre.get("added_audio_clips") == ["صوت-سرد-مصلح-ب-1"]
          and (pre.get("before") or {}).get("audio_unlinked") == ["أ"]
          and (pre.get("before") or {}).get("uncovered_video_clips")
          == ["ب"]
          and not (pre.get("after") or {}).get("narration_drop_risk"),
          str(pre.get("added_audio_clips")))
    g = s.get("export_gates_08_14_15") or {}
    q3 = s.get("q3_loudness_gate") or {}
    report_paths = [g.get("report_path"),
                    (s.get("q1_banding_gate") or {}).get("report_path"),
                    (s.get("q_integration") or {}).get("report_path")]
    report_paths += list(q3.get("report_paths") or [])
    check("رندر كامل/بوابات: ما بعد التصدير مطبقة وتقاريرها بجانب الناتج",
          (s.get("post_export_gates") or {}).get("applied") is True
          and g.get("verdict") == "warn" and g.get("blocks_ok") is False
          and (g.get("prompt08_loudness") or {}).get("verdict")
          == "pass"
          and q3.get("verdict") == "pass_with_not_applicable"
          and q3.get("blocked") is False
          and bool((s.get("q_integration") or {}).get("dimensions"))
          and len(report_paths) >= 5
          and all(p and os.path.isfile(p)
                  and os.path.dirname(os.path.abspath(p)) == out6
                  for p in report_paths),
          f"08={g.get('verdict')} q3={q3.get('verdict')} "
          f"تقارير={report_paths}")
    check("رندر كامل/proof: pass وLUFS داخل [-18,-14] وبلا حجب تسليم",
          (s.get("proof_gate") or {}).get("pass") is True
          and -18.0 <= (s.get("proof_gate") or {}).get("lufs", 0)
          <= -14.0
          and not s.get("delivery_blocked"),
          str(s.get("proof_gate")))
    # الاعتماد الكامل يبقى محجوبًا لغياب stems الحوار/السرير وحده
    # (not_applicable معلن في Q3) — لا ادعاء جاهزية نشر من عينة مركبة
    check("رندر كامل/حدّ معلن: sign_off محجوب بـstems غير مقدمة فقط",
          s.get("sign_off_blocked") is True
          and q3.get("fully_verified") is False
          and q3.get("sign_off_blocked") is True
          and all(x.get("kind") == "stem_not_provided"
                  for x in q3.get("not_applicable") or []),
          str(q3.get("not_applicable")))
    pr = probe_streams(final)
    streams = pr.get("streams") or []
    vids = [x for x in streams if x["codec_type"] == "video"]
    auds = [x for x in streams if x["codec_type"] == "audio"]
    check("رندر كامل/ffprobe: فيديو h264 320x240 واحد وصوت aac 48k واحد ومدة ~4ث",
          len(vids) == 1 and vids[0]["codec_name"] == "h264"
          and (vids[0]["width"], vids[0]["height"]) == (320, 240)
          and len(auds) == 1 and auds[0]["codec_name"] == "aac"
          and auds[0]["sample_rate"] == "48000"
          and abs(float(pr["format"]["duration"]) - 4.0) < 0.15,
          str(pr))
    db_pre, db_a6, db_post, db_b6 = (
        window_db(final, 0.05, 0.4), window_db(final, 0.7, 1.3),
        window_db(final, 1.65, 1.95), window_db(final, 2.2, 3.8))
    check("رندر كامل/قياس: قص+نقل المفصول انعكس (صمت قبل/بعد، أ وب مسموعان)",
          db_pre < -50 and db_a6 > -25 and db_post < -50
          and db_b6 > -25,
          f"قبل={db_pre} أ={db_a6} بعد={db_post} ب={db_b6}")
    check("رندر كامل/قياس: لا مضاعفة ولا إسقاط (مستوى أ ≈ ب ضمن 3dB)",
          abs(db_a6 - db_b6) <= 3.0, f"أ={db_a6} ب={db_b6}")

    # --- حدّ (أ): preflight report + مفصول محذوف، مسار متسلسل
    # بلا تجسيد قبلي (report) كان الحارس الصامت وحده يمنع عكس
    # المضمّن الشامل فيُسكت ب غير المفصول مع أ المحذوف عمدًا.
    p7 = write_project("مشروع-report-متسلسل.json", "report-مفصول", [
        track("رئيسي", "video", 0, [
            clip("أ", "video", "رندر-أ.mp4", 0.0, 2.0, gain=18.0),
            clip("ب", "video", "رندر-ب.mp4", 2.0, 2.0, gain=18.0)]),
        track("كابشن", "caption", 20, [
            clip("ك1", "text", "", 0.2, 1.0, text="باب")])])
    st7 = prog.UiState(p7, os.path.join(TMP, "ناتج7"), base_dir=TMP)
    st7.edit({"op": "unlink_audio", "clip_id": "أ"})
    st7.edit({"op": "delete", "clip_id": "صوت-أ"})
    guard7 = prog.runner().schema.UnifiedProject.from_dict(
        read_json(p7))
    injected = prog._ensure_unlinked_silence_guard(
        guard7, base_dir=TMP)
    injected_clips = [c for t in guard7.timeline.tracks
                      if t.kind == "audio" for c in t.clips]
    check("حدّ أ/حارس: يجسّد مضمّن ب وحده (لا صامت وحده ولا أ) مرة واحدة",
          injected is True
          and [c.id for c in injected_clips] == ["صوت-مضمّن-ب"]
          and injected_clips[0].timeline_start == 2.0
          and injected_clips[0].gain_db == 18.0
          and prog._ensure_unlinked_silence_guard(
              guard7, base_dir=TMP) is False,
          str([c.id for c in injected_clips]))
    only_dict = project_dict("مفصول-وحده", [
        track("رئيسي", "video", 0, [
            clip("أ", "video", "رندر-أ.mp4", 0.0, 2.0)])])
    only_dict["house_spec"] = {"audio_unlinked": {"أ": "صوت-أ"}}
    only_proj = prog.runner().schema.UnifiedProject.from_dict(
        only_dict)
    check("حدّ أ/حارس: مفصول وحده يبقى صامتًا -60 (لا إحياء)",
          prog._ensure_unlinked_silence_guard(
              only_proj, base_dir=TMP) is True
          and [(c.id, c.gain_db) for t in only_proj.timeline.tracks
               if t.kind == "audio" for c in t.clips]
          == [("صمت-مفصول-أ", -60.0)])
    out7 = os.path.join(TMP, "ناتج-report-متسلسل")
    s7 = prog.run_project_file(p7, out7, TMP,
                               preflight_mode="report")
    pre7 = s7.get("preflight") or {}
    check("حدّ أ/report: التقرير كما هو (بلا إضافة، خطر ب معلن، أ معفى)",
          pre7.get("mode") == "report"
          and pre7.get("added_audio_clips") == []
          and (pre7.get("before") or {}).get(
              "narration_drop_risk") is True
          and (pre7.get("before") or {}).get(
              "uncovered_video_clips") == ["ب"]
          and (pre7.get("before") or {}).get("audio_unlinked")
          == ["أ"], str(pre7.get("before")))
    final7 = s7.get("final") or ""
    db_a7, db_b7 = window_db(final7, 0.2, 1.8), \
        window_db(final7, 2.2, 3.8)
    check("حدّ أ/قياس: أ المحذوف صامت وب غير المفصول مسموع (لا إسكات)",
          s7.get("ok") is True and os.path.isfile(final7)
          and db_a7 < -50 and db_b7 > -25,
          f"أ={db_a7} ب={db_b7}")
    check("حدّ أ/قياس: مستوى ب ≈ رندر fix (±3dB، لا مضاعفة ولا إسقاط)",
          abs(db_b7 - db_b6) <= 3.0, f"ب report={db_b7} fix={db_b6}")
    saved7 = read_json(p7)
    check("حدّ أ: حقن الحارس ذاكري فقط، ملف المشروع بلا كليبات صوت",
          not [c for t in saved7["timeline"]["tracks"]
               if t["kind"] == "audio" for c in t["clips"]]
          and saved7["house_spec"].get("audio_unlinked")
          == {"أ": "صوت-أ"})

    # --- حدّ (ب): مفصول محذوف + سرعة 0.5 في تراكب مباشر
    # أ (220Hz) 0–2 مفصول محذوف، ب متداخل 1–3 بسرعة 0.5 ومصدره
    # 440Hz ثم 1320Hz: mix الممدّد يبقي 440 طوال 1–3 ولا 1320
    # ولا 220؛ pipeline القديم كان سيشغّل ب 1x فيظهر 1320 عند 2–3.
    make_bright_media("سرعة-أ.mp4", 220, "0xC0C0C0")
    make_two_tone_media("سرعة-ب.mp4")
    p8_dict = project_dict("مفصول-وسرعة", [
        track("رئيسي", "video", 0, [
            clip("أ", "video", "سرعة-أ.mp4", 0.0, 2.0, gain=18.0)]),
        track("تراكب", "video", 1, [
            clip("ب", "video", "سرعة-ب.mp4", 1.0, 2.0, gain=18.0)]),
        track("كابشن", "caption", 20, [
            clip("ك1", "text", "", 0.2, 1.0, text="باب")])])
    p8_dict["house_spec"] = {"graph_curves": {"ب": {"speed": {
        "property": "speed", "points": [
            {"t": 0.0, "value": 0.5, "interp": "linear"},
            {"t": 2.0, "value": 0.5, "interp": "linear"}]}}}}
    p8 = os.path.join(TMP, "مشروع-مفصول-وسرعة.json")
    with open(p8, "w", encoding="utf-8") as f:
        json.dump(p8_dict, f, ensure_ascii=False)
    st8 = prog.UiState(p8, os.path.join(TMP, "ناتج8"), base_dir=TMP)
    st8.edit({"op": "unlink_audio", "clip_id": "أ"})
    st8.edit({"op": "delete", "clip_id": "صوت-أ"})
    ov8 = prog.detect_overlay_overlap(st8.project, TMP)
    check("حدّ ب/كشف: تداخل+سرعة وطبقة أ موسومة مفصولة وب لا",
          bool(ov8["overlaps"]) and ov8["has_speed_curve"] is True
          and {layer["id"]: layer["audio_unlinked"]
               for layer in ov8["layers"]} == {"أ": True, "ب": False},
          str(ov8["overlaps"]))
    out8 = os.path.join(TMP, "ناتج-مفصول-وسرعة")
    s8 = prog.run_project_file(p8, out8, TMP)
    og8 = s8.get("overlay_graph") or {}
    check("حدّ ب: audio_mode=mix لا pipeline، ومضاف fix مُتجاهل معلنًا",
          s8.get("ok") is True and og8.get("applied") is True
          and og8.get("audio_mode") == "mix"
          and og8.get("pipeline_audio") is None
          and og8.get("audio_unlinked") == ["أ"]
          and og8.get("preflight_added_ignored_in_mix")
          == ["صوت-سرد-مصلح-ب-1"],
          f"mode={og8.get('audio_mode')} "
          f"ignored={og8.get('preflight_added_ignored_in_mix')}")
    final8 = s8.get("final") or ""
    db_pre8 = window_db(final8, 0.2, 0.8)
    t440_early = tone_db(final8, 1.2, 1.8, 440)
    t220_overlap = tone_db(final8, 1.2, 1.8, 220)
    t440_late = tone_db(final8, 2.2, 2.8, 440)
    t1320_late = tone_db(final8, 2.2, 2.8, 1320)
    check("حدّ ب/قياس: قبل ب صمت، والمفصول 220 غائب في التداخل",
          db_pre8 < -50 and t440_early > -25
          and t220_overlap < t440_early - 20,
          f"قبل={db_pre8} 440={t440_early} 220={t220_overlap}")
    check("حدّ ب/قياس: سرعة 0.5 مدّدت 440 لآخر النافذة و1320 غائب",
          t440_late > -25 and t1320_late < t440_late - 20,
          f"440 متأخر={t440_late} 1320 متأخر={t1320_late}")
    check("حدّ ب/قياس: لا مضاعفة من مضاف fix (مستوى 440 ثابت ±3dB)",
          abs(t440_late - t440_early) <= 3.0,
          f"440 مبكر={t440_early} متأخر={t440_late}")

    # --- حدّ (ج): مفصول موجود + سرعة على كليب آخر (هجين)
    # نفس عينة حدّ ب لكن صوت أ المفصول باقٍ: قُصّ 2ث→1ث ونُقل
    # 0→0.25 فيُسمع 220Hz في 0.25–1.25 وحده، وب بسرعة 0.5
    # يبقي 440Hz حتى 3ث بلا 1320. pipeline القديم كان سيشغّل
    # مضاف fix لب بسرعة 1x فيظهر 1320 عند 2–3.
    def speed_project(fname, name):
        d = project_dict(name, [
            track("رئيسي", "video", 0, [
                clip("أ", "video", "سرعة-أ.mp4", 0.0, 2.0,
                     gain=18.0)]),
            track("تراكب", "video", 1, [
                clip("ب", "video", "سرعة-ب.mp4", 1.0, 2.0,
                     gain=18.0)]),
            track("كابشن", "caption", 20, [
                clip("ك1", "text", "", 0.2, 1.0, text="باب")])])
        d["house_spec"] = {"graph_curves": {"ب": {"speed": {
            "property": "speed", "points": [
                {"t": 0.0, "value": 0.5, "interp": "linear"},
                {"t": 2.0, "value": 0.5, "interp": "linear"}]}}}}
        p = os.path.join(TMP, fname)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        return p

    p9 = speed_project("مشروع-مفصول-موجود-وسرعة.json", "هجين-مفصول")
    st9 = prog.UiState(p9, os.path.join(TMP, "ناتج9"), base_dir=TMP)
    st9.edit({"op": "unlink_audio", "clip_id": "أ"})
    st9.edit({"op": "trim", "clip_id": "صوت-أ", "edge": "end",
              "delta": -1.0})
    st9.edit({"op": "move", "clip_id": "صوت-أ", "start": 0.25})
    cache9 = os.path.join(TMP, "كاش-هجين")
    out9 = os.path.join(TMP, "ناتج-مفصول-موجود-وسرعة")
    s9 = prog.run_project_file(p9, out9, TMP,
                               overlay_cache_dir=cache9)
    og9 = s9.get("overlay_graph") or {}
    pa9 = og9.get("pipeline_audio") or {}
    check("حدّ ج: audio_mode=mix_pipeline وصريح المفصول وحده بلا عكس",
          s9.get("ok") is True and og9.get("applied") is True
          and og9.get("audio_mode") == "mix_pipeline"
          and og9.get("audio_unlinked") == ["أ"]
          and og9.get("explicit_audio_clips") == ["صوت-أ"]
          and og9.get("preflight_added_ignored_in_mix")
          == ["صوت-سرد-مصلح-ب-1"]
          and pa9.get("explicit_only") is True
          and pa9.get("explicit_clip_ids") == ["صوت-أ"]
          and pa9.get("embedded_audio_mirrored") == 0,
          f"mode={og9.get('audio_mode')} pa={pa9}")
    final9 = s9.get("final") or ""
    db_pre9 = window_db(final9, 0.02, 0.2)
    t220_9 = tone_db(final9, 0.4, 0.9, 220)
    t440_early9 = tone_db(final9, 1.35, 1.85, 440)
    t220_late9 = tone_db(final9, 1.35, 1.85, 220)
    t440_late9 = tone_db(final9, 2.3, 2.85, 440)
    t1320_late9 = tone_db(final9, 2.3, 2.85, 1320)
    check("حدّ ج/قياس: نقل+قص المفصول انعكسا (صمت قبل، 220 ثم غيابه)",
          db_pre9 < -50 and t220_9 > -25
          and t220_late9 < t440_early9 - 20,
          f"قبل={db_pre9} 220={t220_9} 220متأخر={t220_late9}")
    check("حدّ ج/قياس: سرعة ب مدّدت 440 و1320 غائب رغم المفصول الموجود",
          t440_early9 > -25 and t440_late9 > -25
          and t1320_late9 < t440_late9 - 20,
          f"440مبكر={t440_early9} 440متأخر={t440_late9} "
          f"1320={t1320_late9}")
    check("حدّ ج/قياس: لا مضاعفة مضاف fix (مستوى 440 ثابت ±3dB)",
          abs(t440_late9 - t440_early9) <= 3.0,
          f"440 مبكر={t440_early9} متأخر={t440_late9}")
    # كاش التركيب لا يخبز الصريح: نقل المفصول وحده مع نفس الكاش
    # يصيب التركيب ويظهر النقل الجديد في الناتج
    st9.edit({"op": "move", "clip_id": "صوت-أ", "start": 0.5})
    out9b = os.path.join(TMP, "ناتج-هجين-كاش")
    s9b = prog.run_project_file(p9, out9b, TMP,
                                overlay_cache_dir=cache9)
    og9b = s9b.get("overlay_graph") or {}
    final9b = s9b.get("final") or ""
    check("حدّ ج/كاش: إصابة تركيب ونقل المفصول الجديد ظاهر لا مخبوز",
          s9b.get("ok") is True
          and og9b.get("audio_mode") == "mix_pipeline"
          and (og9b.get("render") or {}).get(
              "composition_cache_hit") is True
          and window_db(final9b, 0.05, 0.4) < -50
          and tone_db(final9b, 0.65, 0.95, 220) > -25
          and tone_db(final9b, 2.3, 2.85, 440) > -25
          and tone_db(final9b, 2.3, 2.85, 1320)
          < tone_db(final9b, 2.3, 2.85, 440) - 20,
          f"hit={(og9b.get('render') or {}).get('composition_cache_hit')}")

    # حدّ ج/report: بلا تجسيد fix أصلًا يبقى الهجين (لا عكس 1x لب)
    p10 = speed_project("مشروع-هجين-report.json", "هجين-report")
    st10 = prog.UiState(p10, os.path.join(TMP, "ناتج10"),
                        base_dir=TMP)
    st10.edit({"op": "unlink_audio", "clip_id": "أ"})
    out10 = os.path.join(TMP, "ناتج-هجين-report")
    s10 = prog.run_project_file(p10, out10, TMP,
                                preflight_mode="report")
    og10 = s10.get("overlay_graph") or {}
    final10 = s10.get("final") or ""
    t220_10 = tone_db(final10, 0.2, 0.8, 220)
    t440_late10 = tone_db(final10, 2.3, 2.85, 440)
    t1320_late10 = tone_db(final10, 2.3, 2.85, 1320)
    check("حدّ ج/report: هجين بلا مضاف، المفصول مسموع وب معاد التوقيت",
          s10.get("ok") is True
          and og10.get("audio_mode") == "mix_pipeline"
          and og10.get("preflight_added_ignored_in_mix") == []
          and og10.get("explicit_audio_clips") == ["صوت-أ"]
          and t220_10 > -25 and t440_late10 > -25
          and t1320_late10 < t440_late10 - 20,
          f"mode={og10.get('audio_mode')} 220={t220_10} "
          f"440={t440_late10} 1320={t1320_late10}")

    # حدّ ج/كتم: كتم مسار المفصول يُسكته ولا يُحيي مضمّنه،
    # وسرعة ب تبقى معادة التوقيت
    p11 = speed_project("مشروع-هجين-مكتوم.json", "هجين-مكتوم")
    st11 = prog.UiState(p11, os.path.join(TMP, "ناتج11"),
                        base_dir=TMP)
    r11 = st11.edit({"op": "unlink_audio", "clip_id": "أ"})
    st11.edit({"op": "track_state", "track_id": r11["track_id"],
               "muted": True})
    out11 = os.path.join(TMP, "ناتج-هجين-مكتوم")
    s11 = prog.run_project_file(p11, out11, TMP)
    og11 = s11.get("overlay_graph") or {}
    final11 = s11.get("final") or ""
    check("حدّ ج/كتم: المفصول المكتوم صامت وب معاد التوقيت (mix)",
          s11.get("ok") is True and og11.get("audio_mode") == "mix"
          and window_db(final11, 0.2, 0.8) < -50
          and tone_db(final11, 2.3, 2.85, 440) > -25
          and tone_db(final11, 2.3, 2.85, 1320)
          < tone_db(final11, 2.3, 2.85, 440) - 20,
          f"mode={og11.get('audio_mode')} "
          f"قبل-ب={window_db(final11, 0.2, 0.8)}")

    # خطة الصوت وحدها: صريح مقترن كامل بكليب السرعة يكتم مضمّنه
    # في الهجين (لا مضاعفة)، والجزئي يرجع pipeline معلنًا
    def plan_for(paired_dur):
        d = project_dict("خطة-صوت", [
            track("رئيسي", "video", 0, [
                clip("أ", "video", "سرعة-أ.mp4", 0.0, 2.0)]),
            track("تراكب", "video", 1, [
                clip("ب", "video", "سرعة-ب.mp4", 1.0, 2.0)]),
            track("صوت", "audio", 0, [
                clip("صوت-أ", "audio", "سرعة-أ.mp4", 0.0, 2.0),
                clip("صوت-ب", "audio", "سرعة-ب.mp4", 1.0,
                     paired_dur)])])
        d["house_spec"] = {
            "audio_unlinked": {"أ": "صوت-أ"},
            "graph_curves": {"ب": {"speed": {
                "property": "speed", "points": [
                    {"t": 0.0, "value": 0.5, "interp": "linear"},
                    {"t": 2.0, "value": 0.5,
                     "interp": "linear"}]}}}}
        proj = prog.runner().schema.UnifiedProject.from_dict(d)
        ov = prog.detect_overlay_overlap(proj, TMP)
        return prog._overlay_audio_plan(proj, ov, TMP, [])

    plan_full = plan_for(2.0)
    check("حدّ ج/خطة: مقترن كامل بب يكتم مضمّنه ويبقى الهجين",
          plan_full["mode"] == "mix_pipeline"
          and plan_full["embedded_suppressed_layers"] == ["ب"]
          and plan_full["explicit_clip_ids"] == ["صوت-أ", "صوت-ب"],
          str(plan_full))
    plan_part = plan_for(1.0)
    check("حدّ ج/خطة: مقترن جزئي بب يرجع pipeline بسبب معلن لا مضاعفة",
          plan_part["mode"] == "pipeline"
          and "جزئي" in (plan_part.get("fallback_reason") or ""),
          str(plan_part))

    # --- HTTP فعلي: زر الواجهة + فصل وقص عبر /api/edit
    p5 = write_project("مشروع-واجهة.json", "واجهة", two_clip_tracks())
    st5 = prog.UiState(p5, os.path.join(TMP, "ناتج5"), base_dir=TMP)
    srv = prog.make_server(st5, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def http(path_, body=None):
        req = urllib.request.Request(
            base + path_,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json"},
            method="POST" if body is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    try:
        code, raw = http("/")
        html = raw.decode("utf-8")
        check("الواجهة فيها زر فصل/ربط الصوت مربوط بـunlink_audio",
              code == 200 and 'id="bUnlink"' in html
              and "فصل/ربط الصوت" in html
              and "unlink_audio" in html and "relink_audio" in html)
        scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
        rnode = subprocess.run(
            ["node", "-e",
             "let d='';process.stdin.on('data',c=>d+=c).on('end',()=>{"
             "let bad=0;JSON.parse(d).forEach(x=>{try{new Function(x)}"
             "catch(e){bad++;console.log(e.message)}});"
             "console.log('bad='+bad)})"],
            input=json.dumps(scripts), capture_output=True, text=True)
        check("كل كتل JS تُحلَّل بلا خطأ بعد الزر",
              "bad=0" in rnode.stdout, rnode.stdout + rnode.stderr)
        code, raw = http("/api/edit",
                         {"op": "unlink_audio", "clip_id": "أ"})
        r = json.loads(raw)
        check("HTTP unlink ناجح ومحفوظ",
              code == 200 and r["audio_clip_id"] == "صوت-أ", r)
        code, raw = http("/api/edit",
                         {"op": "trim", "clip_id": "صوت-أ",
                          "edge": "end", "delta": -1.0})
        r = json.loads(raw)
        vclip = next(c for t in r["timeline"]["tracks"]
                     for c in t["clips"] if c["id"] == "أ")
        check("HTTP قص الصوت المفصول لا يمس الفيديو في الرد",
              code == 200 and r["duration"] == 1.0
              and vclip["duration"] == 2.0, r)
    finally:
        srv.shutdown()

    if not failed:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{passed}/{passed + failed} ناجح")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
