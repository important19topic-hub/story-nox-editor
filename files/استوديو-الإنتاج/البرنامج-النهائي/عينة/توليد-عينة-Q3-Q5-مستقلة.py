#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""عينة Q3-Q5 مستقلة فعلًا (إصلاح بند Q5 في تدقيق-Q-و01-16).

المشكلة: نهائي-Q3-Q5-مربوط.mp4 كانت بصمتها مطابقة حرفيًا لعينة
Q1-Q2-Q7 فلا تصلح برهانًا مستقلًا. هنا تُبنى عينة مختلفة المحتوى
والبنية من الخام المركب القائم (خام-صغير.mp4) عبر مسار الانتقالات
القائم نفسه: بوابة Q5 (ربط-انتقالات-Q5.q5_gate_for_project) قبل
الرندر، ثم render_project_conform_preview (conform + xfade/acrossfade
بقرار مسجل)، ثم بوابة علو Q3 (تقرير-علو-Q3.run_q3_export_gate)،
ثم proof فك ترميز كامل/سواد/صمت بـffmpeg على الناتج نفسه.

الفرق البنيوي عن عينة Q1-Q2-Q7: كليبان رئيسيان غير متواصلين
مصدريًا (0.0-1.6 ثم 2.4-4.0) بقطع معلن تغيير مشهد/قفزة زمن
(house_spec.q5.cuts) => إذابة R3 ‏0.4ث، مدة متوقعة 2.8ث لا 4.0ث،
بلا تراكب/كابشن (معاينة مسار رئيسي Q5 بحدها المعلن). لا نشر،
لا مدفوع، لا B-roll، لا حذف آلي. عتبات Q3 مقترحة بانتظار تأكيد
المستخدم، وغياب مساري حوار/سرير not_applicable معلن يحجب الاعتماد
الكامل. التشغيل: python3 عينة/توليد-عينة-Q3-Q5-مستقلة.py"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))          # عينة/
ROOT = os.path.dirname(HERE)                               # البرنامج-النهائي/
OUT_DIR = os.path.join(HERE, "ناتج-q3q5-مستقل")
RAW = os.path.join(HERE, "خام-صغير.mp4")
OLD_Q3Q5 = os.path.join(HERE, "نهائي-Q3-Q5-مربوط.mp4")
Q1_SAMPLE = os.path.join(HERE, "نهائي-Q1-Q2-Q7-مربوط.mp4")
RENDERED = os.path.join(OUT_DIR, "نهائي-Q3-Q5-مستقل.mp4")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def hashes(path):
    h_md5, h_sha = hashlib.md5(), hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h_md5.update(chunk)
            h_sha.update(chunk)
    return {"path": path, "bytes": os.path.getsize(path),
            "md5": h_md5.hexdigest(), "sha256": h_sha.hexdigest()}


def ffprobe(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,avg_frame_rate,"
         "sample_rate,channels", "-show_entries", "format=duration,size",
         "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"ffprobe فشل: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def proof(path, expected_duration_s):
    """proof على الناتج نفسه: فك ترميز كامل + سواد + صمت مقاسة."""
    dec = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", path,
         "-f", "null", "-"], capture_output=True, text=True)
    filt = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "info", "-i", path,
         "-vf", "blackdetect=d=0.1:pix_th=0.10",
         "-af", "silencedetect=noise=-40dB:d=0.5",
         "-f", "null", "-"], capture_output=True, text=True)
    log = filt.stderr
    black = [{"start": float(a), "end": float(b), "duration": float(c)}
             for a, b, c in re.findall(
                 r"black_start:([\d.]+) black_end:([\d.]+) "
                 r"black_duration:([\d.]+)", log)]
    silence = [{"start": float(a), "end": float(b), "duration": float(c)}
               for a, b, c in re.findall(
                   r"silence_start: ([\d.]+).*?silence_end: ([\d.]+) \| "
                   r"silence_duration: ([\d.]+)", log, re.S)]
    probe = ffprobe(path)
    streams = probe["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    duration = float(probe["format"]["duration"])
    num, den = (video["avg_frame_rate"].split("/") if video else ("0", "1"))
    fps = float(num) / float(den) if float(den) else 0.0
    checks = {
        "full_decode_ok": dec.returncode == 0 and not dec.stderr.strip(),
        "video_h264_720x1280": bool(video) and video["codec_name"] == "h264"
        and video["width"] == 720 and video["height"] == 1280,
        "fps_24_measured": abs(fps - 24.0) <= 0.02,
        "audio_aac_48000": bool(audio) and audio["codec_name"] == "aac"
        and audio["sample_rate"] == "48000",
        "duration_matches_transition_plan":
            abs(duration - expected_duration_s) <= 0.2,
        "no_black_segment": not black,
        "no_silence_segment": not silence,
    }
    return {"file": path, "duration_s": duration,
            "expected_duration_s": expected_duration_s,
            "video": video, "audio": audio, "fps_measured": fps,
            "black_segments": black, "silence_segments": silence,
            "decode_stderr": dec.stderr.strip()[:300],
            "checks": checks, "ok": all(checks.values()),
            "limits": ["proof آلي ffmpeg على خام مركب؛ لا مشاهدة/سماع بشري",
                       "لا فحص هاتف؛ ليست اعتماد نشر"]}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    before = {"q3q5_before": hashes(OLD_Q3Q5),
              "q1q2q7": hashes(Q1_SAMPLE), "raw": hashes(RAW)}
    project = {
        "schema": "story-nox-unified/2",
        "name": "عينة-Q3-Q5-مستقلة",
        "timeline": {"width": 720, "height": 1280, "fps": 24, "tracks": [
            {"id": "رئيسي", "kind": "video", "z_order": 0, "hidden": False,
             "clips": [
                 {"id": "ق3ق5-أ", "kind": "video", "source": "خام-صغير.mp4",
                  "timeline_start": 0.0, "source_in": 0.0,
                  "source_out": 1.6, "duration": 1.6, "text": ""},
                 {"id": "ق3ق5-ب", "kind": "video", "source": "خام-صغير.mp4",
                  "timeline_start": 1.6, "source_in": 2.4,
                  "source_out": 4.0, "duration": 1.6, "text": ""}]}]},
        "house_spec": {"q5": {"cuts": {"ق3ق5-أ->ق3ق5-ب": {
            "scene_change": True, "time_jump_s": 3600}}}},
        "notes": ["عينة مركبة مستقلة لبرهان Q3/Q5؛ السمات الدلالية معلنة "
                  "في house_spec.q5.cuts لا مستنتجة من الخام"],
    }
    proj_path = os.path.join(OUT_DIR, "مشروع-Q3-Q5-مستقل.json")
    with open(proj_path, "w", encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False, indent=1)

    q5 = load("q5_link_independent", "ربط-انتقالات-Q5.py")
    gate = q5.q5_gate_for_project(project, base_dir=HERE, out_dir=OUT_DIR)
    print("Q5-GATE:", json.dumps(
        {"verdict": gate["verdict"], "decisions": gate["decisions"],
         "conform": [(e["clip_id"], e["method"], e["video_filter"])
                     for e in gate["fps_conform"]["plans"]]},
        ensure_ascii=False))
    render = q5.render_project_conform_preview(
        project, RENDERED, base_dir=HERE)
    print("Q5-RENDER:", json.dumps(
        {k: render[k] for k in ("verdict", "output", "main_clips",
                                "measured", "expected_duration_s",
                                "fps_ok", "duration_ok")},
        ensure_ascii=False))

    q3 = load("q3_independent", "تقرير-علو-Q3.py")
    q3r = q3.run_q3_export_gate(RENDERED, report_dir=OUT_DIR)
    print("Q3-GATE:", json.dumps(
        {k: q3r[k] for k in ("ok", "blocked", "verdict", "fully_verified",
                             "sign_off_blocked", "measured",
                             "not_applicable", "report_paths")},
        ensure_ascii=False))

    pf = proof(RENDERED, render["expected_duration_s"])
    print("PROOF:", json.dumps(pf, ensure_ascii=False))
    if not pf["ok"] or q3r["blocked"] or render["verdict"] != "pass":
        print("BLOCKED: لم تُستبدل العينة القديمة")
        return 1

    after_render = hashes(RENDERED)
    if after_render["md5"] in (before["q1q2q7"]["md5"],
                               before["q3q5_before"]["md5"]):
        print("BLOCKED: البصمة ما تزال مطابقة لعينة سابقة")
        return 1
    # الاستبدال بعد نجاح كل الفحوص فقط؛ القديمة كانت نسخة Q1 حرفيًا
    shutil.copyfile(RENDERED, OLD_Q3Q5)
    after = {"q3q5_after": hashes(OLD_Q3Q5), "rendered": after_render}
    assert after["q3q5_after"]["sha256"] == after_render["sha256"]
    assert after["q3q5_after"]["md5"] != before["q1q2q7"]["md5"]

    record = {"before": before, "after": after, "project": proj_path,
              "q5_gate_log": gate.get("log"),
              "q5_decisions": gate["decisions"],
              "q5_render": {k: render[k] for k in
                            ("verdict", "measured", "expected_duration_s",
                             "fps_ok", "duration_ok", "limits")},
              "q3": {k: q3r[k] for k in
                     ("ok", "blocked", "verdict", "fully_verified",
                      "sign_off_blocked", "measured", "not_applicable",
                      "thresholds_status", "report_paths")},
              "proof": pf,
              "difference_from_q1_sample": [
                  "كليبان رئيسيان غير متواصلين مصدريًا (0.0-1.6 ثم 2.4-4.0) "
                  "بدل كليب واحد 0.0-4.0",
                  "قطع واحد بقرار Q5 مسجل: إذابة R3 ‏0.4ث (xfade+acrossfade) "
                  "لسمة تغيير مشهد/قفزة زمن معلنة",
                  "مدة متوقعة/مقاسة نحو 2.8ث بدل 4.0ث",
                  "بلا تراكب صورة/كابشن: معاينة مسار رئيسي Q5 بحدها المعلن، "
                  "لا التصدير القانوني الكامل",
                  "بصمة md5/sha256 مختلفة عن Q1-Q2-Q7 وعن Q3-Q5 السابقة"],
              "limits": ["خام مركب (تدرج+نغمة) لا خام راوٍ حقيقي",
                         "عتبات Q3 مقترحة بانتظار تأكيد المستخدم",
                         "حوار/سرير not_applicable معلن: اعتماد كامل محجوب",
                         "لا مشاهدة/سماع بشري ولا فحص هاتف؛ لا اعتماد نشر"]}
    rec_path = os.path.join(OUT_DIR, "نهائي-Q3-Q5-مستقل-proof.json")
    with open(rec_path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=1)
    doc = os.path.join(OUT_DIR, "توثيق-عينة-Q3-Q5-المستقلة.txt")
    with open(doc, "w", encoding="utf-8") as f:
        f.write("عينة Q3-Q5 مستقلة — توثيق الفرق والبرهان\n")
        f.write(f"قبل: Q3-Q5 md5={before['q3q5_before']['md5']} "
                f"مطابقة Q1-Q2-Q7 md5={before['q1q2q7']['md5']}\n")
        f.write(f"بعد: Q3-Q5 md5={after['q3q5_after']['md5']} "
                f"sha256={after['q3q5_after']['sha256']} "
                f"bytes={after['q3q5_after']['bytes']}\n")
        f.write(f"Q1-Q2-Q7 باقية md5={before['q1q2q7']['md5']} "
                f"sha256={before['q1q2q7']['sha256']}\n")
        for line in record["difference_from_q1_sample"]:
            f.write(f"- {line}\n")
        f.write(f"Q5: {json.dumps(gate['decisions'], ensure_ascii=False)}\n")
        f.write(f"Q3 verdict={q3r['verdict']} measured="
                f"{json.dumps(q3r['measured'], ensure_ascii=False)}\n")
        f.write(f"proof ok={pf['ok']} checks="
                f"{json.dumps(pf['checks'], ensure_ascii=False)}\n")
        for line in record["limits"]:
            f.write(f"حد: {line}\n")
    print("HASHES:", json.dumps(
        {"before_q3q5_md5": before["q3q5_before"]["md5"],
         "q1q2q7_md5": before["q1q2q7"]["md5"],
         "after_q3q5_md5": after["q3q5_after"]["md5"],
         "after_q3q5_sha256": after["q3q5_after"]["sha256"],
         "after_bytes": after["q3q5_after"]["bytes"],
         "record": rec_path, "doc": doc}, ensure_ascii=False))
    print("Q3Q5-INDEPENDENT-OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
