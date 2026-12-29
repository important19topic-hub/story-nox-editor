#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة ب على عينة صغيرة مولّدة محليًا بحدود أرضية معروفة.
قبل/بعد رقميًا في الثلاثة: سقوط السرد، خطأ المحاذاة، تصادم الكابشن.
التشغيل: python3 اختبارات-ب.py  (يولّد عينة/ ونتائج-اختبارات-ب.json)"""
import copy
import importlib.util
import json
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "عينة")
os.makedirs(SAMPLE, exist_ok=True)
_spec = importlib.util.spec_from_file_location(
    "fix_audio_caption", os.path.join(HERE, "إصلاح-صوت-وكابشن.py"))
M = importlib.util.module_from_spec(_spec); sys.modules[_spec.name] = M
_spec.loader.exec_module(M)

# حدود أرضية معروفة: 8 كلمات، صمت بينها، مؤثر بعد السرد
TRUTH = [("الطرقة", 0.50, 1.00), ("جت", 1.25, 1.55), ("من", 1.75, 2.05),
         ("**داخل**", 2.30, 2.90), ("البيت", 3.15, 3.65),
         ("وسمعت", 3.95, 4.50), ("اسمي", 4.75, 5.20),
         ("يناديني", 5.45, 6.10)]
DURATION, SR = 8.0, 48000
SCRIPT = " ".join(w for w, _, _ in TRUTH)
RESULTS = {"checks": [], "numbers": {}}


def check(name, cond, detail=""):
    RESULTS["checks"].append({"name": name, "pass": bool(cond),
                              "detail": str(detail)})
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not cond:
        RESULTS["failed"] = True


def write_wav(path, x, sr=SR):
    pcm = np.clip(x, -1, 1)
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((pcm * 32767).astype(np.int16).tobytes())


def synth_narration():
    rng = np.random.default_rng(7)
    x = rng.normal(0, 0.001, int(DURATION * SR))      # أرضية ضجيج -60dB
    for i, (_, s, e) in enumerate(TRUTH):
        n = int((e - s) * SR); t = np.arange(n) / SR
        f0 = 115 + 9 * i
        tone = (np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * 2 * f0 * t)
                + 0.25 * np.sin(2 * np.pi * 3.01 * f0 * t))
        env = np.minimum(1, np.minimum(t / 0.04, (e - s - t) / 0.06))
        env = np.clip(env, 0, 1) ** 0.7
        x[int(s * SR):int(s * SR) + n] += 0.42 * tone / 1.75 * env \
            + rng.normal(0, 0.012, n) * env
    return x


def synth_sfx():
    rng = np.random.default_rng(11)
    n = int(0.8 * SR); t = np.arange(n) / SR
    noise = np.convolve(rng.normal(0, 1, n), np.ones(240) / 240, mode="same")
    env = np.sin(np.pi * t / 0.8) ** 2
    return 0.55 * noise / (np.abs(noise).max() + 1e-9) * env


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]}: {r.stderr[-1200:]}")
    return r


def rms_db(path, start, end):
    x = M.decode_audio_mono_16k(path)
    seg = x[int(start * 16000):int(end * 16000)]
    # سقف -90: الصمت الرقمي لا يُقاس أدق من ذلك بصدق
    return round(max(-90.0, float(
        20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9))), 2)


def make_sample():
    narration = synth_narration()
    narr_path = os.path.join(SAMPLE, "خام-سرد.wav")
    write_wav(narr_path, narration)
    sfx_path = os.path.join(SAMPLE, "هبة-هواء.wav")
    write_wav(sfx_path, synth_sfx())
    master_src = os.path.join(SAMPLE, "خام-عينة.mp4")
    # ماستر: خلفية داكنة + بطاقة عائق في منطقة الكابشن الافتراضية أولًا
    # (0.3-3.8ث، صندوق [60,900,600,220]) ثم عائق علوي (3.9-6.3ث)
    run(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i",
         "color=c=0x14181f:s=720x1280:r=24:d=8,"
         "drawbox=x=60:y=900:w=600:h=220:color=0x7a1f1f@0.95:t=fill:"
         "enable='between(t,0.3,3.8)',"
         "drawbox=x=60:y=120:w=600:h=200:color=0x1f3a5f@0.95:t=fill:"
         "enable='between(t,3.9,6.3)'",
         "-i", narr_path, "-i", sfx_path,
         "-filter_complex",
         "[2:a]adelay=6600|6600[sfx];[1:a][sfx]amix=inputs=2:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
         master_src])
    return narr_path, sfx_path, master_src


def trap_project():
    clip = lambda **kw: {"text": "", "opacity": 1.0, "gain_db": 0.0,
                         "scale": 1.0, **kw}
    return {"schema": "story-nox-unified/2", "name": "عينة-فخ-sfx",
            "timeline": {"width": 720, "height": 1280, "fps": 24, "tracks": [
                {"id": "رئيسي", "kind": "video", "z_order": 0, "muted": False,
                 "hidden": False, "clips": [clip(
                     id="خام-1", kind="video", source="خام-عينة.mp4",
                     timeline_start=0.0, source_in=0.0, source_out=8.0,
                     duration=8.0)]},
                {"id": "مؤثرات", "kind": "audio", "z_order": 0, "muted": False,
                 "hidden": False, "clips": [clip(
                     id="هبة", kind="audio", source="هبة-هواء.wav",
                     timeline_start=6.6, source_in=0.0, source_out=0.8,
                     duration=0.8, gain_db=-8.0)]},
                {"id": "كابشن", "kind": "caption", "z_order": 20,
                 "muted": False, "hidden": False, "clips": [clip(
                     id="ك1", kind="text", source="", timeline_start=0.5,
                     source_in=0.0, source_out=None, duration=5.6,
                     text=SCRIPT.replace("**", ""))]}]},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": {}, "edit_requests": [], "approvals": {},
            "provenance": {"converted_from": "اختبارات-ب"}}


def test_preflight(narr_path, sfx_path):
    proj = trap_project()
    before = M.analyze_narration_drop_risk(proj, base_dir=SAMPLE)
    check("1أ رصد فخ SFX فقط", before["narration_drop_risk"]
          and before["sfx_only_trap"], before["explanation"])
    check("1ب ثواني مكشوفة = مدة الكليب كاملة",
          before["uncovered_narration_seconds"] == 8.0,
          before["uncovered_narration_seconds"])
    fixed, rep = M.preflight_before_render(proj, mode="fix", base_dir=SAMPLE)
    check("1ج الإصلاح يغلق الخطر", rep["ok"]
          and rep["after"]["uncovered_narration_seconds"] == 0.0,
          rep["added_audio_clips"])
    _, rep2 = M.preflight_before_render(fixed, mode="fix", base_dir=SAMPLE)
    check("1د الإصلاح ثابت عند التكرار (لا كليبات مكررة)",
          rep2["added_audio_clips"] == [], rep2["added_audio_clips"])
    try:
        M.preflight_before_render(proj, mode="block", base_dir=SAMPLE)
        check("1هـ وضع block يحجب قبل الرندر", False, "لم يُرفع استثناء")
    except M.NarrationDropBlocked as e:
        check("1هـ وضع block يحجب قبل الرندر", True,
              f"مكشوف {e.report['uncovered_narration_seconds']}ث")
    # حالات لا خطر: بلا مسار صوت / مؤثر مكتوم / تغطية كاملة / صمت مقصود
    p = copy.deepcopy(proj); p["timeline"]["tracks"] = [
        t for t in p["timeline"]["tracks"] if t["kind"] != "audio"]
    check("1و بلا مسار صوت: عكس ضمني، لا خطر",
          not M.analyze_narration_drop_risk(p, SAMPLE)["narration_drop_risk"])
    p = copy.deepcopy(proj); p["timeline"]["tracks"][1]["muted"] = True
    check("1ز مسار مؤثرات مكتوم: لا خطر",
          not M.analyze_narration_drop_risk(p, SAMPLE)["narration_drop_risk"])
    p = copy.deepcopy(proj)
    p["timeline"]["tracks"][0]["clips"][0]["gain_db"] = -70.0
    check("1ح صمت مقصود gain=-70: معفى",
          not M.analyze_narration_drop_risk(p, SAMPLE)["narration_drop_risk"])
    # تغطية جزئية: صوت صريح 0-3ث فقط → مكشوف 5ث، والإصلاح يضيف 3-8 فقط
    p = copy.deepcopy(proj)
    p["timeline"]["tracks"].append(
        {"id": "سرد-جزئي", "kind": "audio", "z_order": 0, "muted": False,
         "hidden": False, "clips": [
             {"id": "سرد-0-3", "kind": "audio", "source": "خام-عينة.mp4",
              "timeline_start": 0.0, "source_in": 0.0, "source_out": 3.0,
              "duration": 3.0, "text": "", "opacity": 1.0, "gain_db": 0.0,
              "scale": 1.0}]})
    part = M.analyze_narration_drop_risk(p, SAMPLE)
    fixed_p, rep_p = M.preflight_before_render(p, mode="fix", base_dir=SAMPLE)
    added = [c for t in fixed_p["timeline"]["tracks"]
             if t["id"] == "صوت-سرد-مصلح" for c in t["clips"]]
    check("1ط تغطية جزئية: مكشوف 5ث وإصلاح للفجوة فقط",
          part["uncovered_narration_seconds"] == 5.0 and len(added) == 1
          and added[0]["timeline_start"] == 3.0
          and added[0]["source_in"] == 3.0 and rep_p["ok"],
          f"مكشوف={part['uncovered_narration_seconds']} مضاف={added}")
    # برهان سمعي رقمي: مزج قبل (مؤثر فقط) مقابل بعد (سرد+مؤثر)
    before_wav = os.path.join(SAMPLE, "قبل-مؤثر-فقط.wav")
    after_wav = os.path.join(SAMPLE, "بعد-سرد-ومؤثر.wav")
    run(["ffmpeg", "-y", "-v", "error", "-i", sfx_path,
         "-af", "adelay=6600|6600,apad=whole_dur=8", before_wav])
    run(["ffmpeg", "-y", "-v", "error", "-i", narr_path, "-i", sfx_path,
         "-filter_complex",
         "[1:a]adelay=6600|6600[s];[0:a][s]amix=inputs=2:normalize=0[a]",
         "-map", "[a]", "-t", "8", after_wav])
    b_db, a_db = rms_db(before_wav, 0.5, 6.1), rms_db(after_wav, 0.5, 6.1)
    RESULTS["numbers"]["narration_window_rms_db"] = {
        "before_sfx_only": b_db, "after_fix": a_db}
    check("1ي RMS نافذة السرد: قبل صمت وبعد مسموع",
          b_db < -50 and a_db > -25, f"قبل {b_db}dB ← بعد {a_db}dB")
    with open(os.path.join(SAMPLE, "مشروع-فخ-sfx.json"), "w",
              encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False, indent=1)
    with open(os.path.join(SAMPLE, "مشروع-مصلح-قبلي.json"), "w",
              encoding="utf-8") as f:
        json.dump(fixed, f, ensure_ascii=False, indent=1)
    return before, rep


def test_alignment(narr_path):
    words, meta = M.align_caption_words_acoustically(
        audio_path=narr_path, script_text=SCRIPT)
    mae_s = float(np.mean([abs(w["start"] - s)
                           for w, (_, s, _) in zip(words, TRUTH)]))
    mae_e = float(np.mean([abs(w["end"] - e)
                           for w, (_, _, e) in zip(words, TRUTH)]))
    span = TRUTH[-1][2] - TRUTH[0][1]
    base = M.proportional_timing_baseline(
        [w.replace("**", "") for w, _, _ in TRUTH], span)
    base = [{**b, "start": b["start"] + TRUTH[0][1],
             "end": b["end"] + TRUTH[0][1]} for b in base]
    mae_base = float(np.mean([abs(b["start"] - s)
                              for b, (_, s, _) in zip(base, TRUTH)]))
    RESULTS["numbers"]["alignment"] = {
        "method": meta["method"], "start_mae_s": round(mae_s, 3),
        "end_mae_s": round(mae_e, 3),
        "proportional_start_mae_s": round(mae_base, 3),
        "speech_segments": meta["speech_segments"],
        "words": words}
    check("2أ محاذاة طاقة/صمت: خطأ بداية صغير",
          mae_s < 0.18, f"MAE بداية {mae_s:.3f}ث، نهاية {mae_e:.3f}ث")
    check("2ب أفضل من تناسب طول الكلمة (حتى بعد ضبطه على مدى الكلام)",
          mae_s < mae_base, f"صوتية {mae_s:.3f}ث مقابل تناسب {mae_base:.3f}ث")
    check("2ج مصدر كل كلمة معلَّم energy_silence_dp",
          all(w["source"] == "energy_silence_dp" for w in words))
    # كلمات موقوتة من تفريغ: تُحترم كما هي
    timed = os.path.join(SAMPLE, "كلمات-موقوتة-تفريغ.json")
    with open(timed, "w", encoding="utf-8") as f:
        json.dump({"words": [{"word": w.replace("**", ""), "start": s,
                              "end": e} for w, s, e in TRUTH]}, f,
                  ensure_ascii=False)
    tw, tmeta = M.align_caption_words_acoustically(
        audio_path=narr_path, timed_words_path=timed)
    check("2د كلمات التفريغ الموقوتة تُحترم + تحقق طاقة متقاطع",
          tw[0]["start"] == TRUTH[0][1]
          and tmeta["timed_words_mean_voiced"] > 0.7,
          f"mean_voiced={tmeta['timed_words_mean_voiced']}")
    # صمت فقط: خطأ صريح لا توقيت مخترع
    silence = os.path.join(SAMPLE, "صمت.wav")
    write_wav(silence, np.zeros(SR * 2))
    try:
        M.align_caption_words_acoustically(audio_path=silence,
                                           script_text="كلمة واحدة هنا")
        check("2هـ صمت فقط يرفع خطأ صريحًا", False, "لم يُرفع")
    except ValueError as e:
        check("2هـ صمت فقط يرفع خطأ صريحًا", True, str(e)[:80])
    with open(os.path.join(SAMPLE, "كلمات-محاذاة-صوتية.json"), "w",
              encoding="utf-8") as f:
        json.dump({"meta": meta, "words": words}, f, ensure_ascii=False,
                  indent=1)
    return words


def test_layered_caption(master_src, words):
    events = M.group_words_into_caption_events(words, max_words=3)
    obstacles = [
        {"name": "بطاقة-سفلية", "start": 0.3, "end": 3.8,
         "box": [60, 900, 600, 220]},
        {"name": "جرافيك-علوي", "start": 3.9, "end": 6.3,
         "box": [60, 120, 600, 200]}]
    # قبل: موضع افتراضي ثابت (cy=1010) يصادم البطاقة
    naive = [{**ev, "box": [50, 1010 - 46, 620, 92]} for ev in events]
    naive_col = M.measure_caption_collision(naive, obstacles)
    out = M.export_master_and_captioned(master_src, events, obstacles, SAMPLE)
    RESULTS["numbers"]["layered_caption"] = {
        "naive_default_max_overlap_px": naive_col["max_overlap_px"],
        "solved_max_overlap_px": out["max_overlap_px"],
        "events": [{"text": e["text"], "start": e["start"], "end": e["end"],
                    "box": e["box"], "moved": e["moved_from_default"],
                    "overlap_px": e["overlap_px"]} for e in out["events"]],
        "pixel_proof": out["pixel_proof"],
        "master_byte_identical": out["master_is_byte_identical_to_source"]}
    check("3أ قبل: الموضع الافتراضي يصادم فعليًا",
          naive_col["max_overlap_px"] > 0,
          f"{naive_col['max_overlap_px']}px²")
    check("3ب بعد: حلّال الطبقة تصادم 0px مقاس",
          out["max_overlap_px"] == 0
          and any(e["moved_from_default"] for e in out["events"]),
          f"max={out['max_overlap_px']}px²")
    check("3ج ماستر بلا كابشن مطابق بايتًا للمصدر (الإطفاء = الماستر)",
          out["master_is_byte_identical_to_source"])
    pp = out["pixel_proof"]
    check("3د برهان بكسل: داخل الصندوق يختلف وخارجه يطابق",
          pp["mean_abs_diff_inside_caption_box"] > 5
          and pp["mean_abs_diff_outside_caption_box"] < 3,
          f"داخل {pp['mean_abs_diff_inside_caption_box']} "
          f"خارج {pp['mean_abs_diff_outside_caption_box']}")
    check("3هـ نسختان بنفس المدة والصوت + جانبيات ASS/SRT/VTT",
          abs(out["video"]["duration"]
              - out["captioned_video"]["duration"]) < 0.15
          and out["captioned_video"]["has_audio"]
          and all(os.path.isfile(p) for p in out["sidecars"].values()),
          f"مدة {out['video']['duration']}←"
          f"{out['captioned_video']['duration']}")
    check("3و كلمة الصدمة معلَّمة في حدثها",
          any(e.get("shock") for e in out["events"]))
    # استحالة صادقة: عائق يغطي الإطار كله → رقم حقيقي لا صفر مدّعى
    full = [{"name": "كل-الإطار", "start": 0, "end": 99,
             "box": [0, 0, 720, 1280]}]
    placed = M.solve_caption_layer_positions(events[:1], full)
    check("3ز عند الاستحالة يُصرَّح بالتصادم لا يُدّعى الصفر",
          placed[0]["overlap_px"] > 0, f"{placed[0]['overlap_px']}px²")
    return out


def main():
    narr_path, sfx_path, master_src = make_sample()
    before, rep = test_preflight(narr_path, sfx_path)
    words = test_alignment(narr_path)
    out = test_layered_caption(master_src, words)
    RESULTS["numbers"]["preflight"] = {
        "uncovered_before_s": before["uncovered_narration_seconds"],
        "uncovered_after_s": rep["after"]["uncovered_narration_seconds"],
        "added_audio_clips": rep["added_audio_clips"]}
    RESULTS["sample"] = {"master": out["master_no_caption"],
                         "captioned": out["captioned"]}
    passed = sum(c["pass"] for c in RESULTS["checks"])
    RESULTS["summary"] = f"{passed}/{len(RESULTS['checks'])}"
    with open(os.path.join(HERE, "نتائج-اختبارات-ب.json"), "w",
              encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=1)
    print(f"\nالنتيجة: {RESULTS['summary']}")
    return 1 if RESULTS.get("failed") else 0


if __name__ == "__main__":
    sys.exit(main())
