#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات أدوات-صوت-ومهام.py — عينات مولدة محليًا، بلا حذف ملفات.
التشغيل: python3 اختبارات-أدوات-صوت-ومهام.py
"""
import array
import importlib.util
import json
import math
import os
import random
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "audio_tools_tasks", os.path.join(HERE, "أدوات-صوت-ومهام.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

TMP = tempfile.mkdtemp(prefix="audio-tools-tasks-test-")
PASS = FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name} {detail}")
    else:
        FAIL += 1
        print(f"FAIL {name} {detail}")


def write_wav(name, samples, rate=16000):
    path = os.path.join(TMP, name)
    a = array.array("h", [max(-32767, min(32767, int(s * 32767)))
                          for s in samples])
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(a.tobytes())
    return path


def sine(freq, dur, amp, rate=16000):
    return [amp * math.sin(2 * math.pi * freq * i / rate)
            for i in range(int(dur * rate))]


def segment_rms_dbfs(path, from_s, to_s=None):
    with wave.open(path, "rb") as w:
        rate, n = w.getframerate(), w.getnframes()
        w.setpos(int(from_s * rate))
        count = n - int(from_s * rate) if to_s is None \
            else int((to_s - from_s) * rate)
        raw = w.readframes(count)
    a = array.array("h")
    a.frombytes(raw)
    rms = math.sqrt(sum(int(s) ** 2 for s in a) / len(a)) / 32768
    return 20 * math.log10(rms) if rms > 0 else -999


# ---------------------------------------------------------- 1) الإضافات
reg = M.list_audio_plugins()
check("registry_five_plugins",
      reg["ok"] and [p["id"] for p in reg["plugins"]] ==
      ["eq", "compressor", "deesser", "gate", "reverb_light"],
      str([p["id"] for p in reg["plugins"]]))
check("registry_ffmpeg_filters_declared",
      all(p["ffmpeg_filter"] for p in reg["plugins"]))
unk = M.describe_audio_plugin("vst_magic")
check("unknown_plugin_rejected", not unk["ok"]
      and unk["code"] == "unknown_plugin", unk.get("error", ""))

tone = write_wav("tone.wav", sine(1000, 1.0, 0.3))
r = M.apply_audio_plugin(tone, os.path.join(TMP, "eq.wav"), "eq",
                         {"frequency_hz": 1000, "gain_db": 9})
check("eq_boosts_measured_rms", r["ok"] and r["delta"]["rms_dbfs"] > 3,
      f"delta={r.get('delta')}")
r2 = M.apply_audio_plugin(tone, os.path.join(TMP, "eq.wav"), "eq", {})
check("output_exists_refused_no_overwrite",
      not r2["ok"] and r2["code"] == "output_exists")
r3 = M.apply_audio_plugin(tone, os.path.join(TMP, "x.wav"), "nope", {})
check("apply_unknown_plugin_rejected",
      not r3["ok"] and r3["code"] == "unknown_plugin"
      and not os.path.exists(os.path.join(TMP, "x.wav")))
r4 = M.apply_audio_plugin(tone, os.path.join(TMP, "y.wav"), "eq",
                          {"gain_db": 99})
check("param_out_of_range_rejected",
      not r4["ok"] and r4["code"] == "param_out_of_range")
r5 = M.apply_audio_plugin(tone, os.path.join(TMP, "y.wav"), "eq",
                          {"shell": "rm -rf"})
check("unknown_param_rejected", not r5["ok"]
      and r5["code"] == "unknown_param")

loud = write_wav("loud.wav", sine(440, 1.0, 0.95))
r = M.apply_audio_plugin(loud, os.path.join(TMP, "comp.wav"), "compressor",
                         {"threshold": 0.1, "ratio": 10, "attack_ms": 1,
                          "makeup_gain": 1})
check("compressor_lowers_peak", r["ok"] and r["delta"]["peak_dbfs"] < -3,
      f"delta={r.get('delta')}")

gated_src = write_wav("gate-src.wav",
                      sine(440, 0.5, 0.8) + sine(440, 1.0, 0.01))
gate_out = os.path.join(TMP, "gate.wav")
r = M.apply_audio_plugin(gated_src, gate_out, "gate",
                         {"threshold": 0.05, "ratio": 10, "range": 0.01})
# القياس على المقطع الهادئ نفسه (1.0-1.5ث) لا RMS الكلي الذي يهيمن عليه الصاخب
check("gate_lowers_quiet_segment",
      r["ok"] and segment_rms_dbfs(gate_out, 1.0, 1.5)
      < segment_rms_dbfs(gated_src, 1.0, 1.5) - 10,
      f"quiet {segment_rms_dbfs(gated_src, 1.0, 1.5):.1f} -> "
      f"{segment_rms_dbfs(gate_out, 1.0, 1.5):.1f} dBFS")

rng_hiss = random.Random(7)
hiss = write_wav("hiss.wav",
                 [0.5 * rng_hiss.uniform(-1, 1)
                  + 0.3 * math.sin(2 * math.pi * 150 * i / 48000)
                  for i in range(48000)], rate=48000)
r = M.apply_audio_plugin(hiss, os.path.join(TMP, "deess.wav"), "deesser",
                         {"intensity": 0.7, "reduction_floor": 0.3})
check("deesser_reduces_hiss_rms",
      r["ok"] and r["delta"]["rms_dbfs"] < -0.5,
      f"delta={r.get('delta')}")

burst = write_wav("burst.wav", sine(440, 0.1, 0.8) + [0.0] * 22400)
rev_out = os.path.join(TMP, "reverb.wav")
r = M.apply_audio_plugin(burst, rev_out, "reverb_light",
                         {"delay_ms": 80, "decay": 0.5,
                          "in_gain": 0.9, "out_gain": 0.9})
# الانعكاسان عند 80/160ms من دفقة تنتهي 0.1ث: الذيل في 0.12-0.28ث
check("reverb_adds_tail_energy",
      r["ok"] and segment_rms_dbfs(rev_out, 0.12, 0.28)
      > segment_rms_dbfs(burst, 0.12, 0.28) + 20,
      f"tail {segment_rms_dbfs(burst, 0.12, 0.28):.1f} -> "
      f"{segment_rms_dbfs(rev_out, 0.12, 0.28):.1f} dBFS")

r = M.apply_audio_chain(tone, os.path.join(TMP, "chain.wav"), [
    {"plugin": "eq", "params": {"frequency_hz": 1000, "gain_db": 3}},
    {"plugin": "compressor", "params": {"threshold": 0.2, "ratio": 4}}])
check("chain_two_plugins_one_pass",
      r["ok"] and len(r["applied"]) == 2
      and "equalizer" in r["filter_chain"]
      and "acompressor" in r["filter_chain"], r.get("filter_chain", ""))

# ---------------------------------------------------------- 2) Multicam
rng = random.Random(42)
rate = 16000
base = []
t = 0
while len(base) < 6 * rate:  # دفعات صوتية بأغلفة عشوائية حتمية
    dur = rng.uniform(0.08, 0.35)
    freq = rng.uniform(200, 1200)
    amp = rng.uniform(0.15, 0.85)
    seg = [amp * math.sin(2 * math.pi * freq * i / rate)
           * math.sin(math.pi * i / max(1, int(dur * rate)))
           for i in range(int(dur * rate))]
    base += seg + [0.0] * int(rng.uniform(0.02, 0.12) * rate)
    t += 1
base = base[:6 * rate]

cam_a = write_wav("cam-a.wav", base[:5 * rate])
# B متأخرة 0.37ث: صمت ثم نفس المحتوى
cam_b = write_wav("cam-b.wav", [0.0] * int(0.37 * rate)
                  + base[:int(4.63 * rate)])
sync = M.sync_multicam_by_audio(cam_a, cam_b, max_offset_s=3)
check("multicam_offset_positive_037",
      sync["ok"] and abs(sync["offset_b_relative_to_a_s"] - 0.37) <= 0.02
      and abs(sync["trim_b_s"] - 0.37) <= 0.02 and sync["trim_a_s"] == 0,
      f"offset={sync.get('offset_b_relative_to_a_s')} "
      f"conf={sync.get('confidence')}")
check("multicam_confidence_high", sync["ok"]
      and sync["confidence"] > 0.5 and not sync["low_confidence"],
      f"conf={sync.get('confidence')}")

# B متقدمة 0.23ث: تبدأ من داخل المحتوى
cam_b2 = write_wav("cam-b2.wav", base[int(0.23 * rate):int(5.23 * rate)])
sync2 = M.sync_multicam_by_audio(cam_a, cam_b2, max_offset_s=3)
check("multicam_offset_negative_023",
      sync2["ok"] and abs(sync2["offset_b_relative_to_a_s"] + 0.23) <= 0.02
      and abs(sync2["trim_a_s"] - 0.23) <= 0.02,
      f"offset={sync2.get('offset_b_relative_to_a_s')} "
      f"conf={sync2.get('confidence')}")

prop = M.propose_multicam_cuts(sync, segment_s=1.5)
check("multicam_proposal_pending_not_applied",
      prop["ok"] and prop["status"] == "pending_approval"
      and prop["applied"] is False and len(prop["cuts"]) >= 3
      and [c["camera"] for c in prop["cuts"][:2]] == ["a", "b"],
      f"cuts={len(prop.get('cuts', []))} usable={prop.get('usable_duration_s')}")
check("multicam_cut_source_includes_trim",
      prop["cuts"][1]["source_in_s"] ==
      round(prop["cuts"][1]["timeline_start_s"] + prop["cuts"][1]["source_in_s"]
            - prop["cuts"][1]["timeline_start_s"], 4)
      and abs(prop["cuts"][1]["source_in_s"]
              - (1.5 + sync["trim_b_s"])) < 0.001,
      str(prop["cuts"][1]))
no = M.approve_multicam_proposal(prop, approved=False)
check("multicam_no_auto_approval", not no["ok"]
      and no["status"] == "pending_approval" and no["applied"] is False)
yes = M.approve_multicam_proposal(prop, approved=True)
check("multicam_explicit_approval_still_not_applied",
      yes["ok"] and yes["status"] == "approved" and yes["applied"] is False)

# ------------------------------------------------------ 3) Render Queue
qpath = os.path.join(TMP, "queue.json")
q = M.RenderQueue(qpath)
out1, out2 = os.path.join(TMP, "q1.wav"), os.path.join(TMP, "q2.mp3")
j1 = q.add_job(tone, out1, "wav_pcm16", label="أولى")
j2 = q.add_job(tone, out2, "mp3_192k", {"bitrate_kbps": 128})
check("queue_add_two_pending", j1["ok"] and j2["ok"]
      and q.status()["counts"]["pending"] == 2)
check("queue_command_is_argv_no_shell",
      isinstance(j1["job"]["command"], list)
      and j1["job"]["command"][0].endswith("ffmpeg")
      and "-n" in j1["job"]["command"], str(j1["job"]["command"]))
bad = q.add_job(tone, os.path.join(TMP, "evil.mp3"), "mp3; rm -rf /")
check("queue_unknown_preset_rejected", not bad["ok"]
      and bad["code"] == "unknown_preset")
bad2 = q.add_job(tone, os.path.join(TMP, "evil2.mp3"), "mp3_192k",
                 {"bitrate_kbps": "128; id"})
check("queue_injection_param_rejected", not bad2["ok"])
bad3 = q.add_job(os.path.join(TMP, "missing.wav"),
                 os.path.join(TMP, "z.wav"), "wav_pcm16")
check("queue_missing_input_rejected", not bad3["ok"]
      and bad3["code"] == "input_missing")

cancel = q.cancel_job(j2["job"]["id"])
check("queue_cancel_pending", cancel["ok"]
      and cancel["job"]["status"] == "cancelled")
run = q.run()
st = M.render_queue_status(qpath)  # نسخة جديدة: إثبات الدوام على القرص
check("queue_run_sequential_skips_cancelled",
      run["ok"] and run["ran"] == 1 and os.path.isfile(out1)
      and not os.path.exists(out2)
      and st["counts"] == {"pending": 0, "running": 0, "done": 1,
                           "failed": 0, "cancelled": 1},
      f"counts={st['counts']}")

# إعادة مهمة ملغاة ثم تشغيلها
retry = q.retry_job(j2["job"]["id"])
run2 = M.run_render_queue(qpath)
check("queue_retry_cancelled_then_done",
      retry["ok"] and run2["ran"] == 1 and os.path.isfile(out2)
      and M.render_queue_status(qpath)["counts"]["done"] == 2)

# استئناف: مهمة running متروكة من انقطاع ترجع وتُنفذ
out3 = os.path.join(TMP, "q3.wav")
j3 = q.add_job(tone, out3, "wav_pcm16")
with open(qpath, encoding="utf-8") as fh:
    data = json.load(fh)
for j in data["jobs"]:
    if j["id"] == j3["job"]["id"]:
        j["status"] = "running"  # محاكاة انقطاع أثناء التشغيل
with open(qpath, "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False)
res = M.resume_render_queue(qpath)
check("queue_resume_recovers_running",
      res["ok"] and res["recovered"] ==
      [{"id": j3["job"]["id"], "status": "pending"}]
      and os.path.isfile(out3) and res["counts"]["done"] == 3,
      f"recovered={res.get('recovered')} counts={res.get('counts')}")

# إلغاء مطلوب أثناء running: الاستئناف يلغيها ولا ينفذها
out4 = os.path.join(TMP, "q4.wav")
j4 = q.add_job(tone, out4, "wav_pcm16")
with open(qpath, encoding="utf-8") as fh:
    data = json.load(fh)
for j in data["jobs"]:
    if j["id"] == j4["job"]["id"]:
        j["status"] = "running"
with open(qpath, "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False)
c4 = M.cancel_render_job(qpath, j4["job"]["id"])
res2 = M.resume_render_queue(qpath)
check("queue_cancel_running_then_resume_cancels",
      c4["ok"] and c4["job"]["cancel_requested"] is True
      and res2["recovered"] == [{"id": j4["job"]["id"],
                                 "status": "cancelled"}]
      and not os.path.exists(out4),
      f"recovered={res2.get('recovered')}")

# مخرج قائم لا يُضاف ولا يُكتب فوقه
dup = q.add_job(tone, out1, "wav_pcm16")
check("queue_existing_output_refused", not dup["ok"]
      and dup["code"] == "output_exists")
# تنفيذ فعلي لـpreset الفيديو على مصدر مولد بـlavfi
import subprocess
src_mp4 = os.path.join(TMP, "src.mp4")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n",
     "-f", "lavfi", "-i", "testsrc=duration=1:size=320x240:rate=15",
     "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
     "-c:v", "libx264", "-c:a", "aac", "-shortest", src_mp4],
    check=True, capture_output=True)
out_mp4 = os.path.join(TMP, "q5.mp4")
j5 = q.add_job(src_mp4, out_mp4, "mp4_h264_aac", {"crf": 28})
run5 = q.run()
check("queue_mp4_preset_actually_renders",
      j5["ok"] and run5["results"][-1]["status"] == "done"
      and os.path.getsize(out_mp4) > 1000,
      f"size={os.path.getsize(out_mp4) if os.path.exists(out_mp4) else 0}")

presets = M.list_render_presets()
check("queue_presets_declared", presets["ok"]
      and [p["id"] for p in presets["presets"]] ==
      ["wav_pcm16", "mp3_192k", "mp4_h264_aac", "copy"])

# ---- مواصفات مهمة رندر Deliver (opt-in): تطبيق فعلي + رفض صارم ----
# تسامح معلن قبل التشغيل: أبعاد دقيقة، FPS ±0.01، مدة ±max(0.15,2/fps)،
# بتريت فيديو ±40% (ABR على مقطع قصير)، بتريت صوت ±25%.
job_src = os.path.join(TMP, "job-src.mp4")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n",
     "-f", "lavfi", "-i", "testsrc2=duration=3:size=640x360:rate=30",
     "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
     "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "128k",
     "-shortest", job_src], check=True, capture_output=True)
job_out = os.path.join(TMP, "job-out")
job_spec = {"name": "مهمة-اختبار.mp4", "format": "mp4", "codec": "h264",
            "width": 320, "height": 240, "fps": 15, "videoKbps": 800,
            "audioKbps": 96, "range": "inout", "rangeIn": 0.5,
            "rangeOut": 2.0, "preset": "custom", "burnCaptions": True,
            "layeredCaptions": False, "chunked": False, "chunkSec": 6}
# بلا مواصفات: لا ملف يُنشأ والسلوك القائم حرفيًا (مقارنة مجلد)
before = sorted(os.listdir(job_out)) if os.path.isdir(job_out) else []
none_res = M.apply_render_job_spec(job_src, job_out, None)
after = sorted(os.listdir(job_out)) if os.path.isdir(job_out) else []
check("job_spec_none_no_file_behavior_unchanged",
      none_res["ok"] and none_res["applied"] is False
      and before == after == [], f"before={before} after={after}")
# بمواصفات: رندر فعلي بالأبعاد/FPS/النطاق/البتريت/الاسم
job_res = M.apply_render_job_spec(job_src, job_out, job_spec)
m = job_res.get("measured") or {}
check("job_spec_renders_dims_fps_range_bitrate_name",
      job_res["ok"] and job_res["verified"]
      and os.path.basename(job_res["output"]) == "مهمة-اختبار.mp4"
      and m["video"]["width"] == 320 and m["video"]["height"] == 240
      and abs(m["video"]["fps"] - 15) <= 0.01
      and abs(m["duration_s"] - 1.5) <= 0.15
      and abs(m["video"]["kbps"] - 800) <= 0.40 * 800
      and abs(m["audio"]["kbps"] - 96) <= 0.25 * 96,
      f"measured={m} checks={job_res.get('checks')}")
check("job_spec_aspect_change_declared_not_silent",
      any("نسبة أبعاد" in w for w in job_res["warnings"])
      and "بوابات" in job_res["gates_note"],
      f"warnings={job_res.get('warnings')}")
# ناتج قائم لا يُكتب فوقه
again = M.apply_render_job_spec(job_src, job_out, job_spec)
check("job_spec_existing_output_refused",
      not again["ok"] and again["code"] == "job_spec_output_exists")
# رفض صارم: سبب مسمّى + صفر ملف ناتج لكل حالة
bad_cases = [
    ("odd_width", {"width": 321}, "job_spec_odd_dimension"),
    ("fps_zero", {"fps": 0}, "job_spec_out_of_range"),
    ("fps_121", {"fps": 121}, "job_spec_out_of_range"),
    ("video_kbps_zero", {"videoKbps": 0}, "job_spec_out_of_range"),
    ("audio_above_aac_cap", {"audioKbps": 1536},
     "job_spec_audio_bitrate_above_codec_cap"),
    ("range_empty", {"rangeIn": 2.0, "rangeOut": 1.0},
     "job_spec_range_empty"),
    ("range_beyond_input", {"rangeIn": 0.5, "rangeOut": 9.0},
     "job_spec_range_beyond_input"),
    ("name_traversal", {"name": "../هرب.mp4"}, "job_spec_bad_name"),
    ("name_ext_mismatch", {"name": "مهمة.mov"},
     "job_spec_name_extension_mismatch"),
    ("codec_format_mismatch", {"codec": "vp9"},
     "job_spec_codec_format_mismatch"),
    ("unknown_key", {"crf": 18}, "job_spec_unknown_key"),
    ("missing_fps", {"fps": None}, "job_spec_missing_fields"),
    ("width_string", {"width": "320"}, "job_spec_bad_value"),
]
for label, patch, code in bad_cases:
    spec = {**job_spec, "name": f"رفض-{label}.mp4", **patch}
    if label == "name_traversal":
        spec["name"] = "../هرب.mp4"
    if label == "name_ext_mismatch":
        spec["name"] = "رفض-امتداد.mov"
    r = M.apply_render_job_spec(job_src, job_out, spec)
    created = os.path.exists(os.path.join(job_out, spec["name"])) \
        if "/" not in spec["name"] else \
        os.path.exists(os.path.join(TMP, "هرب.mp4"))
    check(f"job_spec_reject_{label}",
          not r["ok"] and r["code"] == code and not created,
          f"code={r.get('code')} created={created}")
# نطاق كامل + صوت MP3 فقط بمواصفتهما
full_res = M.apply_render_job_spec(
    job_src, job_out,
    {**job_spec, "name": "كامل.mp4", "range": "full",
     "rangeIn": 0.5, "rangeOut": 2.0})
check("job_spec_full_range_ignores_inout_declared",
      full_res["ok"] and abs(full_res["measured"]["duration_s"] - 3.0)
      <= 0.15 and any("range=full" in w
                      for w in full_res["warnings"]),
      f"measured={full_res.get('measured')}")
mp3_res = M.apply_render_job_spec(
    job_src, job_out,
    {"name": "صوت-مهمة.mp3", "format": "mp3", "codec": "mp3",
     "audioKbps": 128, "range": "inout", "rangeIn": 1.0,
     "rangeOut": 0})                     # Out=0: إلى النهاية (الواجهة)
check("job_spec_mp3_range_to_end",
      mp3_res["ok"] and mp3_res["measured"]["video"] is None
      and abs(mp3_res["measured"]["duration_s"] - 2.0) <= 0.15
      and abs(mp3_res["measured"]["audio"]["kbps"] - 128) <= 32,
      f"measured={mp3_res.get('measured')}")


# ---- برهان رندر كل تركيبة عقد لم تُبرهن + proof على المشتق ----
# تسامح معلن قبل التشغيل (نفس تسامح المحرك): كودك ffprobe حرفي،
# أبعاد دقيقة، FPS ±0.01، مدة ±max(0.15,2/fps)، بتريت فيديو ±40%،
# صوت ±25%؛ prores/wav بتريتهما معلن غير مطبَّق ويُقاس فقط.
import hashlib


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


codec_cases = [
    # (label, spec, probe video codec, probe audio codec)
    ("mp4_h265", {"name": "برهان-h265.mp4", "format": "mp4",
                  "codec": "h265", "width": 320, "height": 240,
                  "fps": 15, "videoKbps": 800, "audioKbps": 96,
                  "range": "full"}, "hevc", "aac"),
    ("mov_h264", {"name": "برهان-mov-h264.mov", "format": "mov",
                  "codec": "h264", "width": 320, "height": 240,
                  "fps": 15, "videoKbps": 800, "audioKbps": 96,
                  "range": "full"}, "h264", "aac"),
    ("mov_prores", {"name": "برهان-prores.mov", "format": "mov",
                    "codec": "prores", "width": 320, "height": 240,
                    "fps": 15, "videoKbps": 800, "audioKbps": 96,
                    "range": "full"}, "prores", "pcm_s16le"),
    ("webm_vp9", {"name": "برهان-vp9.webm", "format": "webm",
                  "codec": "vp9", "width": 320, "height": 240,
                  "fps": 15, "videoKbps": 800, "audioKbps": 96,
                  "range": "full"}, "vp9", "opus"),
    ("wav_pcm", {"name": "برهان-wav.wav", "format": "wav",
                 "codec": "pcm", "audioKbps": 96,
                 "range": "inout", "rangeIn": 0.5, "rangeOut": 2.0},
     None, "pcm_s16le"),
]
codec_results = {}
for label, spec, want_v, want_a in codec_cases:
    r = M.apply_render_job_spec(job_src, job_out, spec)
    codec_results[label] = r
    m = r.get("measured") or {}
    v, a = m.get("video"), m.get("audio") or {}
    dur_want = 1.5 if spec["range"] == "inout" else 3.0
    cond = (r["ok"] and r["verified"] and r["checks"].get("audio_codec")
            and a.get("codec") == want_a
            and abs(m["duration_s"] - dur_want) <= 0.15
            and os.path.isfile(r["output"]))
    if want_v:
        cond = cond and r["checks"].get("video_codec") \
            and v["codec"] == want_v and v["width"] == 320 \
            and v["height"] == 240 and abs(v["fps"] - 15) <= 0.01
        if spec["codec"] != "prores":
            cond = cond and abs(v["kbps"] - 800) <= 0.40 * 800 \
                and abs(a["kbps"] - 96) <= 0.25 * 96
    else:
        cond = cond and v is None \
            and any("WAV PCM" in w for w in r["warnings"])
    check(f"job_spec_codec_proof_{label}", cond,
          f"measured={m} checks={r.get('checks')} code={r.get('code')}")
# prores: البتريت المطلوب معلن غير مطبَّق والمقاس معروض لا مدّعى
pr = codec_results["mov_prores"]
check("job_spec_prores_bitrate_declared_not_claimed",
      any("ProRes" in w for w in pr["warnings"])
      and pr["measured"]["video"]["kbps"] > 800,
      f"kbps={pr['measured']['video']['kbps']} warnings={pr['warnings']}")
# مشفّر غائب: حقن فشل حقيقي بمسار ffmpeg غير موجود = رفض مسمّى صفر ناتج
_saved_ffmpeg = M.FFMPEG
M.FFMPEG = os.path.join(TMP, "ffmpeg-غير-موجود")
try:
    enc_r = M.apply_render_job_spec(
        job_src, job_out,
        {"name": "بلا-مشفّر.mp4", "format": "mp4", "codec": "h265",
         "width": 320, "height": 240, "fps": 15, "videoKbps": 800,
         "audioKbps": 96, "range": "full"})
finally:
    M.FFMPEG = _saved_ffmpeg
check("job_spec_encoder_missing_named_zero_output",
      not enc_r["ok"] and enc_r["code"] == "job_spec_encoder_missing"
      and enc_r["missing_encoders"]
      and not os.path.exists(os.path.join(job_out, "بلا-مشفّر.mp4")),
      f"code={enc_r.get('code')} missing={enc_r.get('missing_encoders')}")
check("job_spec_encoders_actually_available_locally",
      set().union(*[set(v) for v in M.JOB_SPEC_ENCODERS.values()])
      <= M._available_encoders(),
      f"required={sorted(set().union(*[set(v) for v in M.JOB_SPEC_ENCODERS.values()]))}")

# proof على المشتق: مصدر هادئ معلوم (testsrc2 متحرك + sine مخفّض)
quiet_src = os.path.join(TMP, "quiet-src.mp4")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n",
     "-f", "lavfi", "-i", "testsrc2=duration=3:size=640x360:rate=30",
     "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
     "-af", "volume=-16dB", "-c:v", "libx264", "-crf", "18",
     "-c:a", "aac", "-b:a", "128k", "-shortest", quiet_src],
    check=True, capture_output=True)
deriv_spec = {"name": "مشتق-proof.mp4", "format": "mp4", "codec": "h265",
              "width": 320, "height": 180, "fps": 15, "videoKbps": 800,
              "audioKbps": 96, "range": "full"}
# بلا علم proof: لا تقرير proof ولا مفتاح derivative_proof (كما كان)
plain = M.apply_render_job_spec(quiet_src, job_out, deriv_spec)
check("derivative_proof_off_by_default_no_files",
      plain["ok"] and "derivative_proof" not in plain
      and not os.path.exists(os.path.join(job_out, "مشتق-proof-proof.json")),
      f"ok={plain.get('ok')} measured={plain.get('measured')}")
deriv = plain["output"]
# بلا opt-in في الدالة نفسها: لا تشغيل ولا ملف
no_opt = M.prove_derived_output(deriv)
check("prove_derived_no_optin_no_run",
      no_opt["ok"] and no_opt["applied"] is False
      and not os.path.exists(os.path.join(job_out, "مشتق-proof-proof.json")))
# بـopt-in: proof القانونية على المشتق نفسه، منسوبة لاسمه وبصمته
sha_before = sha256_of(deriv)
proof_r = M.prove_derived_output(
    deriv, opt_in=True,
    expect={"width": 320, "height": 180, "fps": 15,
            "dur_min": 2.85, "dur_max": 3.15})
check("prove_derived_optin_passes_attributed",
      proof_r["ok"] and proof_r["verdict"] == "pass"
      and proof_r["derivative"]["name"] == "مشتق-proof.mp4"
      and proof_r["derivative"]["sha256"] == sha_before
      and proof_r["file_preserved"] and sha256_of(deriv) == sha_before
      and proof_r["proof"]["فك_ترميز_كامل"] is True
      and proof_r["proof"]["علو"]["LUFS"] is not None
      and os.path.isfile(proof_r["proof_report"])
      and "ليست بوابات النهائي" in proof_r["gates_note"],
      f"verdict={proof_r.get('verdict')} fails={proof_r.get('fails')} "
      f"loud={proof_r.get('proof', {}).get('علو')} "
      f"black={proof_r.get('proof', {}).get('نسبة_السواد')} "
      f"silence={proof_r.get('proof', {}).get('نسبة_الصمت')}")
# تكامل opt-in داخل apply: تقرير مضمّن وحكم ناجح
combo = M.apply_render_job_spec(
    quiet_src, job_out, {**deriv_spec, "name": "مشتق-مدمج.webm",
                         "format": "webm", "codec": "vp9"},
    proof_derivative=True)
check("apply_with_proof_derivative_vp9_passes",
      combo["ok"] and combo["derivative_proof"]["verdict"] == "pass"
      and combo["derivative_proof"]["derivative"]["name"]
      == "مشتق-مدمج.webm",
      f"ok={combo.get('ok')} code={combo.get('code')} "
      f"fails={combo.get('derivative_proof', {}).get('fails')}")
# فشل proof مسمّى والمشتق يبقى: أسود + صامت مولّد موسوم
black_src = os.path.join(TMP, "black-src.mp4")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n",
     "-f", "lavfi", "-i", "color=black:duration=3:size=320x240:rate=15",
     "-f", "lavfi", "-i", "anullsrc=channel_layout=mono:sample_rate=44100",
     "-t", "3", "-c:v", "libx264", "-c:a", "aac", black_src],
    check=True, capture_output=True)
black_deriv = M.apply_render_job_spec(
    black_src, job_out,
    {"name": "مشتق-أسود.mp4", "format": "mp4", "codec": "h264",
     "width": 320, "height": 240, "fps": 15, "videoKbps": 800,
     "audioKbps": 96, "range": "full"})
black_sha = sha256_of(black_deriv["output"])
black_proof = M.prove_derived_output(black_deriv["output"], opt_in=True)
check("prove_derived_failure_named_file_preserved",
      not black_proof["ok"]
      and black_proof["code"] == "derived_proof_failed"
      and black_proof["fails"]
      and os.path.isfile(black_deriv["output"])
      and sha256_of(black_deriv["output"]) == black_sha
      and black_proof["file_preserved"],
      f"fails={black_proof.get('fails')}")
# فشل proof داخل apply يقلب ok ولا يحذف المشتق (مصدر صاخب معلوم:
# يتحقق ffprobe ويفشل LUFS في proof؛ الأسود وحده يفشل تحقق البتريت
# أصلًا لأن محتواه لا يستهلك الهدف، فلا يصلح لعزل حكم proof)
loud_src = os.path.join(TMP, "loud-src.mp4")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n",
     "-f", "lavfi", "-i", "testsrc2=duration=3:size=640x360:rate=30",
     "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
     "-af", "volume=20dB", "-c:v", "libx264", "-crf", "18",
     "-c:a", "aac", "-b:a", "128k", "-shortest", loud_src],
    check=True, capture_output=True)
combo_fail = M.apply_render_job_spec(
    loud_src, job_out,
    {"name": "مشتق-صاخب-مدمج.mp4", "format": "mp4", "codec": "h264",
     "width": 320, "height": 240, "fps": 15, "videoKbps": 800,
     "audioKbps": 96, "range": "full"}, proof_derivative=True)
check("apply_proof_failure_flips_ok_preserves_derivative",
      not combo_fail["ok"]
      and combo_fail["code"] == "derived_proof_failed"
      and combo_fail["verified"]
      and os.path.isfile(combo_fail["output"]),
      f"code={combo_fail.get('code')} "
      f"fails={combo_fail.get('derivative_proof', {}).get('fails')}")
# مشتق صوتي وحده (wav من برهان الكودكات): proof صوتية فعلية تنجح،
# وفحوص الفيديو skipped معلنة «لا مسار فيديو» لا فشل ولا نجاح مدّعى
wav_deriv = codec_results["wav_pcm"]["output"]
wav_sha = sha256_of(wav_deriv)
wav_proof = M.prove_derived_output(wav_deriv, opt_in=True)
check("prove_derived_wav_audio_only_passes_skipped_declared",
      wav_proof["ok"] and wav_proof["verdict"] == "pass"
      and wav_proof["audio_only"] is True
      and wav_proof["derivative"]["name"] == os.path.basename(wav_deriv)
      and wav_proof["derivative"]["sha256_before"] == wav_sha
      and wav_proof["derivative"]["sha256_after"] == wav_sha
      and sha256_of(wav_deriv) == wav_sha
      and wav_proof["file_preserved"]
      and wav_proof["checks"]["decode"]["status"] == "pass"
      and wav_proof["checks"]["silence"]["status"] in ("pass", "warn")
      and wav_proof["checks"]["loudness_lufs"]["status"]
      in ("pass", "warn")
      and wav_proof["proof"]["علو"]["LUFS"] is not None
      and wav_proof["proof"]["نسبة_السواد"] is None
      and wav_proof["proof"]["نسبة_التجميد"] is None
      and {s["check"] for s in wav_proof["skipped_checks"]}
      == {"black", "freeze", "av_sync"}
      and all(s["status"] == "skipped"
              and s["reason"] == "لا مسار فيديو"
              for s in wav_proof["skipped_checks"])
      and os.path.isfile(wav_proof["proof_report"]),
      f"verdict={wav_proof.get('verdict')} "
      f"fails={wav_proof.get('fails')} "
      f"loud={wav_proof.get('proof', {}).get('علو')} "
      f"skipped={wav_proof.get('skipped_checks')}")
# mp3/wav سليمان مولّدان محليًا معلوما العلو (sine +8dB): يمران
# بفحوص صوتية وskipped معلن، وبصمة قبل=بعد، وكونتاكت مطلوب skipped
good_wav = os.path.join(TMP, "صوتي-سليم.wav")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
     "-i", "sine=frequency=440:duration=2:sample_rate=44100",
     "-af", "volume=8dB", "-c:a", "pcm_s16le", good_wav],
    check=True, capture_output=True)
good_mp3 = os.path.join(TMP, "صوتي-سليم.mp3")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n", "-i", good_wav,
     "-c:a", "libmp3lame", "-b:a", "128k", good_mp3],
    check=True, capture_output=True)
for _label, _path in (("wav", good_wav), ("mp3", good_mp3)):
    _sha = sha256_of(_path)
    _r = M.prove_derived_output(
        _path, opt_in=True, contact=True,
        expect={"dur_min": 1.85, "dur_max": 2.15})
    check(f"prove_derived_{_label}_generated_passes_audio_checks",
          _r["ok"] and _r["verdict"] == "pass" and _r["audio_only"]
          and _r["checks"]["audio_stream"]["status"] == "pass"
          and _r["checks"]["duration"]["status"] == "pass"
          and _r["checks"]["decode"]["status"] == "pass"
          and _r["checks"]["silence"]["status"] == "pass"
          and _r["checks"]["loudness_lufs"]["status"] == "pass"
          and _r["checks"]["peak_dbtp"]["status"] == "pass"
          and _r["proof"]["علو"]["LUFS"] is not None
          and _r["proof"]["علو"]["ذروة_dBTP"] is not None
          and _r["proof"]["نسبة_الصمت"] == 0.0
          and {s["check"] for s in _r["skipped_checks"]}
          == {"black", "freeze", "av_sync", "contact_sheet"}
          and all(s["reason"] == "لا مسار فيديو"
                  for s in _r["skipped_checks"])
          and _r["derivative"]["sha256_before"] == _sha
          and _r["derivative"]["sha256_after"] == _sha
          and sha256_of(_path) == _sha and _r["file_preserved"]
          and os.path.isfile(_r["proof_report"]),
          f"verdict={_r.get('verdict')} fails={_r.get('fails')} "
          f"loud={_r.get('proof', {}).get('علو')} "
          f"checks={ {k: v.get('status') for k, v in _r.get('checks', {}).items()} }")
# صامت مولّد: يفشل مسمّى (صمت + علو غير قابل للقياس) ويبقى ببصمته
silent_wav = os.path.join(TMP, "صوتي-صامت.wav")
subprocess.run(
    ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
     "-i", "anullsrc=channel_layout=mono:sample_rate=44100",
     "-t", "2", "-c:a", "pcm_s16le", silent_wav],
    check=True, capture_output=True)
silent_sha = sha256_of(silent_wav)
silent_proof = M.prove_derived_output(silent_wav, opt_in=True)
check("prove_derived_silent_wav_fails_named_preserved",
      not silent_proof["ok"]
      and silent_proof["code"] == "derived_proof_failed"
      and any("صمت صوتي 100%" in f for f in silent_proof["fails"])
      and any("صامت أو غير قابل للقياس" in f
              for f in silent_proof["fails"])
      and silent_proof["checks"]["silence"]["status"] == "fail"
      and silent_proof["checks"]["loudness_lufs"]["status"] == "fail"
      and {s["check"] for s in silent_proof["skipped_checks"]}
      >= {"black", "freeze", "av_sync"}
      and os.path.isfile(silent_wav)
      and sha256_of(silent_wav) == silent_sha
      and silent_proof["file_preserved"],
      f"fails={silent_proof.get('fails')}")
# فاسد بامتداد mp3: فشل مسمّى السبب، لا حذف، وتقرير منسوب ببصمته
corrupt_mp3 = os.path.join(TMP, "صوتي-فاسد.mp3")
with open(corrupt_mp3, "wb") as _fh:
    _fh.write(b"not audio at all " * 100)
corrupt_sha = sha256_of(corrupt_mp3)
corrupt_proof = M.prove_derived_output(corrupt_mp3, opt_in=True)
check("prove_derived_corrupt_mp3_fails_named_preserved",
      not corrupt_proof["ok"]
      and corrupt_proof["code"] == "derived_proof_failed"
      and any("فاسد أو غير قابل لفك الترميز" in f
              for f in corrupt_proof["fails"])
      and corrupt_proof["checks"]["decode"]["status"] == "fail"
      and corrupt_proof["derivative"]["sha256_before"] == corrupt_sha
      and corrupt_proof["derivative"]["sha256_after"] == corrupt_sha
      and os.path.isfile(corrupt_mp3)
      and sha256_of(corrupt_mp3) == corrupt_sha
      and corrupt_proof["file_preserved"]
      and os.path.isfile(corrupt_proof["proof_report"]),
      f"fails={corrupt_proof.get('fails')}")
# expect فيديو على صوتي ومدة خارج المتوقع: فشل مسمّى لا تخطٍّ صامت
exp_video = M.prove_derived_output(
    good_mp3, opt_in=True, expect={"width": 320, "height": 180})
exp_dur = M.prove_derived_output(
    good_mp3, opt_in=True, expect={"dur_min": 5.0})
check("prove_derived_audio_expect_mismatch_named",
      not exp_video["ok"]
      and any("expect فيديو" in f and "لا مسار فيديو" in f
              for f in exp_video["fails"])
      and not exp_dur["ok"]
      and any("دون الحد المتوقع" in f for f in exp_dur["fails"])
      and os.path.isfile(good_mp3),
      f"video_fails={exp_video.get('fails')} "
      f"dur_fails={exp_dur.get('fails')}")
# تكامل apply: مشتق mp3 من مهمة رندر + proof_derivative يمر صوتيًا
combo_mp3 = M.apply_render_job_spec(
    quiet_src, job_out,
    {"name": "مشتق-صوتي-مدمج.mp3", "format": "mp3", "codec": "mp3",
     "audioKbps": 128, "range": "full"},
    proof_derivative=True)
check("apply_mp3_with_proof_derivative_audio_passes",
      combo_mp3["ok"] and combo_mp3["verified"]
      and combo_mp3["derivative_proof"]["ok"]
      and combo_mp3["derivative_proof"]["audio_only"] is True
      and combo_mp3["derivative_proof"]["verdict"] == "pass"
      and {s["check"]
           for s in combo_mp3["derivative_proof"]["skipped_checks"]}
      == {"black", "freeze", "av_sync"}
      and "skipped معلنة" in combo_mp3["gates_note"]
      and os.path.isfile(combo_mp3["output"]),
      f"ok={combo_mp3.get('ok')} code={combo_mp3.get('code')} "
      f"fails={combo_mp3.get('derivative_proof', {}).get('fails')} "
      f"warns={combo_mp3.get('derivative_proof', {}).get('warns')}")
# مدخل مفقود/expect فاسد: رفض مسمّى بلا تشغيل
miss = M.prove_derived_output(os.path.join(TMP, "غائب.mp4"), opt_in=True)
badexp = M.prove_derived_output(deriv, opt_in=True, expect="320x180")
check("prove_derived_bad_inputs_named",
      not miss["ok"] and miss["code"] == "derived_proof_input_missing"
      and not badexp["ok"]
      and badexp["code"] == "derived_proof_bad_expect")


# تعدد مسارات الصوت + غلاف mp3: كل مسار يُقاس باسمه (مولّد موسوم)
def _gen(args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n"] + args,
                   check=True, capture_output=True)


multi_good = os.path.join(TMP, "صوتي-متعدد-سليم.m4a")
_gen(["-f", "lavfi", "-i",
      "sine=frequency=440:duration=2:sample_rate=44100",
      "-f", "lavfi", "-i",
      "sine=frequency=880:duration=1.5:sample_rate=48000",
      "-map", "0:a", "-map", "1:a",
      "-filter:a:0", "volume=8dB", "-filter:a:1", "volume=8dB",
      "-c:a", "aac", multi_good])
multi_good_sha = sha256_of(multi_good)
mg = M.prove_derived_output(multi_good, opt_in=True)
_mgt = mg.get("audio_tracks") or []
with open(mg["proof_report"], encoding="utf-8") as _fh:
    _mg_rep = json.load(_fh)
check("prove_derived_multi_audio_all_tracks_measured_pass",
      mg["ok"] and mg["verdict"] == "pass"
      and mg["checks"]["audio_tracks"]["measured_all"] is True
      and mg["checks"]["audio_tracks"]["count"] == 2
      and len(_mgt) == 2
      and [t["map"] for t in _mgt] == ["0:a:0", "0:a:1"]
      and [t["stream_index"] for t in _mgt] == [0, 1]
      and all(t["codec"] == "aac" and t["status"] == "pass"
              and t["decode"]["ok"] and t["silence"]["ratio"] == 0.0
              and t["loudness"]["LUFS"] is not None
              and t["peak_dbtp"] is not None
              for t in _mgt)
      and _mgt[0]["sample_rate"] == "44100"
      and _mgt[1]["sample_rate"] == "48000"
      and abs(_mgt[0]["duration_s"] - 2.0) < 0.1
      and abs(_mgt[1]["duration_s"] - 1.5) < 0.1
      and not any("قِيس الأول فقط" in w for w in mg["warns"])
      and len(_mg_rep["مسارات_الصوت"]) == 2
      and mg["cover_art"]["present"] is False
      and sha256_of(multi_good) == multi_good_sha
      and mg["file_preserved"],
      f"fails={mg.get('fails')} warns={mg.get('warns')} "
      f"tracks={[(t.get('map'), t.get('duration_s'), t.get('status')) for t in _mgt]}")
# مسار ثانٍ صامت: فشل مسمّى باسمه وكودكه، والملف يبقى ببصمته
multi_silent = os.path.join(TMP, "صوتي-متعدد-ثاني-صامت.m4a")
_gen(["-f", "lavfi", "-i",
      "sine=frequency=440:duration=2:sample_rate=44100",
      "-f", "lavfi", "-i",
      "anullsrc=channel_layout=mono:sample_rate=44100", "-t", "2",
      "-map", "0:a", "-map", "1:a",
      "-filter:a:0", "volume=8dB", "-c:a", "aac", multi_silent])
_ms_sha = sha256_of(multi_silent)
ms = M.prove_derived_output(multi_silent, opt_in=True)
check("prove_derived_multi_second_silent_fails_named_preserved",
      not ms["ok"] and ms["code"] == "derived_proof_failed"
      and any(f.startswith("مسار صوت 0:a:1 (stream #1, codec=aac):")
              and "صمت صوتي 100%" in f for f in ms["fails"])
      and any(f.startswith("مسار صوت 0:a:1")
              and "صامت أو غير قابل للقياس" in f for f in ms["fails"])
      and ms["audio_tracks"][0]["status"] == "pass"
      and ms["audio_tracks"][1]["status"] == "fail"
      and ms["audio_tracks"][1]["silence"]["ratio"] == 1.0
      and ms["checks"]["audio_tracks"]["measured_all"] is True
      and os.path.isfile(multi_silent)
      and sha256_of(multi_silent) == _ms_sha and ms["file_preserved"],
      f"fails={ms.get('fails')}")
# مسار أول صامت وثانٍ سليم: النسبة للأول باسمه أيضًا لا للثاني
multi_first_silent = os.path.join(TMP, "صوتي-متعدد-أول-صامت.m4a")
_gen(["-f", "lavfi", "-i",
      "anullsrc=channel_layout=mono:sample_rate=44100",
      "-f", "lavfi", "-i",
      "sine=frequency=880:duration=2:sample_rate=44100", "-t", "2",
      "-map", "0:a", "-map", "1:a",
      "-filter:a:1", "volume=8dB", "-c:a", "aac",
      multi_first_silent])
mfs = M.prove_derived_output(multi_first_silent, opt_in=True)
check("prove_derived_multi_first_silent_named_second_passes",
      not mfs["ok"]
      and any(f.startswith("مسار صوت 0:a:0 (stream #0, codec=aac):")
              and "صمت صوتي" in f for f in mfs["fails"])
      and not any(f.startswith("مسار صوت 0:a:1")
                  for f in mfs["fails"])
      and mfs["audio_tracks"][1]["status"] == "pass"
      and os.path.isfile(multi_first_silent),
      f"fails={mfs.get('fails')}")
# مسارات فاسدة (قلب بايتات الثلث الأوسط في m4a faststart مولّد):
# فشل فك مسمّى للمسار الثاني، بلا حذف
multi_src = os.path.join(TMP, "صوتي-متعدد-قبل-الفساد.m4a")
_gen(["-f", "lavfi", "-i",
      "sine=frequency=440:duration=3:sample_rate=44100",
      "-f", "lavfi", "-i",
      "sine=frequency=880:duration=3:sample_rate=44100",
      "-map", "0:a", "-map", "1:a",
      "-filter:a:0", "volume=8dB", "-filter:a:1", "volume=8dB",
      "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart",
      multi_src])
with open(multi_src, "rb") as _fh:
    _data = bytearray(_fh.read())
for _i in range(len(_data) // 3, 2 * len(_data) // 3):
    _data[_i] ^= 0xFF
multi_corrupt = os.path.join(TMP, "صوتي-متعدد-فاسد.m4a")
with open(multi_corrupt, "wb") as _fh:
    _fh.write(_data)
_mc_sha = sha256_of(multi_corrupt)
mc = M.prove_derived_output(multi_corrupt, opt_in=True)
check("prove_derived_multi_corrupt_track_fails_named_preserved",
      not mc["ok"] and mc["code"] == "derived_proof_failed"
      and any(f.startswith("مسار صوت 0:a:1 (stream #1, codec=aac):")
              and "فاسد" in f for f in mc["fails"])
      and mc["audio_tracks"][1]["status"] == "fail"
      and mc["audio_tracks"][1]["checks"]["decode"]["status"]
      == "fail"
      and os.path.isfile(multi_corrupt)
      and sha256_of(multi_corrupt) == _mc_sha
      and mc["file_preserved"],
      f"fails={mc.get('fails')}")
# معدل عينة غير معتاد في الثاني: تحذير منسوب باسمه لا فشل
multi_sr = os.path.join(TMP, "صوتي-متعدد-عينة.m4a")
_gen(["-f", "lavfi", "-i",
      "sine=frequency=440:duration=2:sample_rate=44100",
      "-f", "lavfi", "-i",
      "sine=frequency=880:duration=2:sample_rate=22050",
      "-map", "0:a", "-map", "1:a",
      "-filter:a:0", "volume=8dB", "-filter:a:1", "volume=8dB",
      "-c:a", "aac", multi_sr])
msr = M.prove_derived_output(multi_sr, opt_in=True)
check("prove_derived_multi_second_sample_rate_warn_named",
      msr["ok"] and msr["verdict"] == "pass"
      and any(w.startswith("مسار صوت 0:a:1")
              and "22050Hz" in w for w in msr["warns"])
      and msr["audio_tracks"][1]["sample_rate"] == "22050"
      and msr["audio_tracks"][1]["status"] == "warn"
      and msr["audio_tracks"][0]["status"] == "pass",
      f"warns={msr.get('warns')} fails={msr.get('fails')}")
# غلاف mp3 مرفق: وجود/أبعاد/كودك معلنة ffprobe، بلا فحص بصري
cover_mp3 = os.path.join(TMP, "صوتي-بغلاف.mp3")
_gen(["-f", "lavfi", "-i",
      "sine=frequency=440:duration=2:sample_rate=44100",
      "-f", "lavfi", "-i", "color=c=red:size=320x240:duration=0.04",
      "-map", "0:a", "-map", "1:v", "-filter:a", "volume=8dB",
      "-c:a", "libmp3lame", "-b:a", "128k", "-c:v", "mjpeg",
      "-disposition:v", "attached_pic", "-id3v2_version", "3",
      cover_mp3])
_cv_sha = sha256_of(cover_mp3)
cv = M.prove_derived_output(cover_mp3, opt_in=True)
_cv_art = cv.get("cover_art") or {}
check("prove_derived_mp3_cover_declared_not_visually_inspected",
      cv["ok"] and cv["verdict"] == "pass" and cv["audio_only"]
      and _cv_art.get("present") is True
      and _cv_art.get("visual_content_inspected") is False
      and len(_cv_art.get("covers") or []) == 1
      and _cv_art["covers"][0]["stream_index"] == 1
      and _cv_art["covers"][0]["codec"] == "mjpeg"
      and _cv_art["covers"][0]["width"] == 320
      and _cv_art["covers"][0]["height"] == 240
      and _cv_art["covers"][0]["visual_content_inspected"] is False
      and cv["checks"]["cover_art"]["status"] == "declared"
      and any("codec=mjpeg" in w and "320x240" in w
              and "لم تُفحص بصريًا" in w for w in cv["warns"])
      and {s["check"] for s in cv["skipped_checks"]}
      == {"black", "freeze", "av_sync"}
      and len(cv["audio_tracks"]) == 1
      and sha256_of(cover_mp3) == _cv_sha and cv["file_preserved"],
      f"cover={_cv_art} warns={cv.get('warns')} fails={cv.get('fails')}")
# المسار الواحد حرفيًا: لا تحذير تعدد/غلاف وأسبابه كما كانت
single_again = M.prove_derived_output(good_mp3, opt_in=True)
check("prove_derived_single_track_unchanged_additive_records",
      single_again["ok"] and single_again["fails"] == []
      and single_again["warns"] == []
      and len(single_again["audio_tracks"]) == 1
      and single_again["audio_tracks"][0]["status"] == "pass"
      and single_again["audio_tracks"][0]["named_fails"] == []
      and single_again["cover_art"]["present"] is False
      and single_again["checks"]["decode"]["status"] == "pass",
      f"warns={single_again.get('warns')} "
      f"fails={single_again.get('fails')}")
# بلا علم: لا proof ولا ملف تقرير للمتعدد/الغلاف (كما كان)
_off_dir = os.path.join(TMP, "proof-off")
os.makedirs(_off_dir, exist_ok=True)
_off1 = M.prove_derived_output(multi_good, out_dir=_off_dir)
_off2 = M.prove_derived_output(cover_mp3, out_dir=_off_dir)
check("prove_derived_multi_cover_off_by_default_no_files",
      _off1["ok"] and _off1["applied"] is False
      and _off2["ok"] and _off2["applied"] is False
      and os.listdir(_off_dir) == [],
      f"off={_off1.get('reason')}/{_off2.get('reason')} "
      f"files={os.listdir(_off_dir)}")


# ------------------------------------------ 6) مواصفة بتمريرة واحدة
# مدخلات مولّدة موسومة (testsrc2 + sine) وغراف مشروع مصغّر: قصّ
# وتلوين وخفض صوت — المواصفة تُرندر داخل الاستدعاء نفسه.
sp_dir = os.path.join(TMP, "single-pass")
os.makedirs(sp_dir, exist_ok=True)
sp_inputs = ["-f", "lavfi", "-i",
             "testsrc2=size=640x360:rate=30:duration=2",
             "-f", "lavfi", "-i",
             "sine=frequency=440:sample_rate=48000:duration=2"]
sp_graph = ("[0:v]crop=560:315,eq=brightness=-0.05[vout];"
            "[1:a]volume=0.1[aout]")
sp_spec = {"name": "تمريرة-واحدة.mp4", "format": "mp4",
           "codec": "h264", "width": 320, "height": 180, "fps": 15,
           "videoKbps": 800, "audioKbps": 96, "range": "full"}
sp_none_b = M.build_single_pass_job_argv(sp_inputs, sp_graph,
                                         "x.mp4", None)
sp_none_r = M.render_single_pass_job_spec(sp_inputs, sp_graph,
                                          sp_dir, None)
check("single_pass_none_noop_zero_files",
      sp_none_b["applied"] is False and sp_none_b["argv"] is None
      and sp_none_r["applied"] is False
      and os.listdir(sp_dir) == [],
      f"dir={os.listdir(sp_dir)}")
sp_built = M.build_single_pass_job_argv(
    sp_inputs, sp_graph, os.path.join(sp_dir, "x.mp4"), sp_spec)
sp_argv = sp_built.get("argv") or []
sp_norm, _ = M.validate_render_job_spec(sp_spec)
check("single_pass_argv_one_graph_spec_chain",
      sp_built["ok"] and sp_argv.count("-filter_complex") == 1
      and sp_argv.count("-i") == 2
      and "[vout]scale=320:180:flags=lanczos,setsar=1,fps=15[vfinal]"
      in sp_argv[sp_argv.index("-filter_complex") + 1]
      and "[vfinal]" in sp_argv and "[aout]" in sp_argv
      and all(a in sp_argv
              for a in M._job_spec_encode_args(sp_norm))
      and sp_built["ffmpeg_invocations"] == 1,
      f"argv={sp_argv}")
sp_refusals = [
    ("vp9", sp_inputs, sp_graph,
     {**sp_spec, "name": "x.webm", "format": "webm", "codec": "vp9"},
     "single_pass_vp9_two_pass_required"),
    ("clash", sp_inputs + ["-vf", "scale=1:1"], sp_graph, sp_spec,
     "single_pass_input_arg_clash"),
    ("no_input", ["-f", "lavfi"], sp_graph, sp_spec,
     "single_pass_no_input"),
    ("missing_label", sp_inputs, "[0:v]null[vout]", sp_spec,
     "single_pass_graph_missing_output_label"),
    ("collision", sp_inputs,
     "[0:v]null[vfinal];[1:a]anull[aout];[0:v]null[vout]", sp_spec,
     "single_pass_label_collision"),
    ("audio_video_label", sp_inputs, sp_graph,
     {"name": "x.mp3", "format": "mp3", "codec": "mp3",
      "audioKbps": 128, "range": "full"},
     "single_pass_audio_spec_video_label"),
    ("bad_spec", sp_inputs, sp_graph,
     {**sp_spec, "width": 321}, "job_spec_odd_dimension"),
]
sp_ref_ok = True
sp_ref_detail = []
for _name, _inp, _graph, _spec, _code in sp_refusals:
    _r = M.build_single_pass_job_argv(_inp, _graph, "x.mp4", _spec)
    sp_ref_ok = sp_ref_ok and not _r["ok"] \
        and _r.get("code") == _code and _r["argv"] is None
    sp_ref_detail.append(f"{_name}={_r.get('code')}")
sp_bad_label = M.build_single_pass_job_argv(
    sp_inputs, sp_graph, "x.mp4", sp_spec, video_label="v final")
check("single_pass_refusals_named_zero_argv",
      sp_ref_ok and not sp_bad_label["ok"]
      and sp_bad_label["code"] == "single_pass_bad_label"
      and os.listdir(sp_dir) == [],
      " ".join(sp_ref_detail))
sp_res = M.render_single_pass_job_spec(
    sp_inputs, sp_graph, sp_dir, sp_spec, expected_duration_s=2.0)
check("single_pass_render_verified_no_intermediate",
      sp_res["ok"] and sp_res["verified"]
      and sp_res["single_pass"] is True
      and sp_res["ffmpeg_invocations"] == 1
      and sp_res["measured"]["video"]["width"] == 320
      and sp_res["measured"]["video"]["height"] == 180
      and abs(sp_res["measured"]["video"]["fps"] - 15) <= 0.01
      and sp_res["checks"]["duration"] is True
      and sp_res["duration_check"] == "measured"
      and os.listdir(sp_dir) == ["تمريرة-واحدة.mp4"],
      f"measured={sp_res.get('measured')} dir={os.listdir(sp_dir)}")
sp_sha = sha256_of(sp_res["output"]) \
    if os.path.isfile(sp_res.get("output", "")) else None
sp_again = M.render_single_pass_job_spec(
    sp_inputs, sp_graph, sp_dir, sp_spec, expected_duration_s=2.0)
check("single_pass_output_exists_no_overwrite",
      not sp_again["ok"]
      and sp_again["code"] == "job_spec_output_exists"
      and sha256_of(sp_res["output"]) == sp_sha)
sp_range = M.render_single_pass_job_spec(
    sp_inputs, sp_graph, sp_dir,
    {**sp_spec, "name": "تمريرة-نطاق.mp4", "range": "inout",
     "rangeIn": 0.5, "rangeOut": 1.5})
check("single_pass_range_inout_duration",
      sp_range["ok"] and sp_range["checks"]["duration"] is True
      and abs(sp_range["measured"]["duration_s"] - 1.0) <= 0.15,
      f"dur={sp_range.get('measured', {}).get('duration_s')}")
sp_mp3 = M.render_single_pass_job_spec(
    sp_inputs, "[1:a]volume=0.1[aout]", sp_dir,
    {"name": "تمريرة-صوت.mp3", "format": "mp3", "codec": "mp3",
     "audioKbps": 128, "range": "full"}, expected_duration_s=2.0)
check("single_pass_audio_only_mp3",
      sp_mp3["ok"] and sp_mp3["verified"]
      and sp_mp3["measured"]["video"] is None
      and sp_mp3["measured"]["audio"]["codec"] == "mp3",
      f"measured={sp_mp3.get('measured')}")
sp_bad = M.render_single_pass_job_spec(
    sp_inputs, "[0:v]nosuchfilter[vout];[1:a]anull[aout]", sp_dir,
    {**sp_spec, "name": "تمريرة-فاشلة.mp4"})
check("single_pass_bad_graph_named_zero_output",
      not sp_bad["ok"]
      and sp_bad["code"] == "single_pass_render_failed"
      and not os.path.exists(os.path.join(sp_dir, "تمريرة-فاشلة.mp4"))
      and not [f for f in os.listdir(sp_dir) if f.endswith(".tmp.mp4")],
      f"code={sp_bad.get('code')} dir={os.listdir(sp_dir)}")
sp_mismatch = M.render_single_pass_job_spec(
    sp_inputs, sp_graph, sp_dir,
    {**sp_spec, "name": "تمريرة-مدة-خاطئة.mp4"},
    expected_duration_s=9.0)
check("single_pass_duration_mismatch_verify_failed_preserved",
      not sp_mismatch["ok"]
      and sp_mismatch["code"] == "job_spec_verify_failed"
      and sp_mismatch["checks"]["duration"] is False
      and os.path.isfile(sp_mismatch["output"]))
sp_skip = M.render_single_pass_job_spec(
    sp_inputs, sp_graph, sp_dir,
    {**sp_spec, "name": "تمريرة-بلا-مدة.mp4"})
check("single_pass_no_expected_duration_skipped_declared",
      sp_skip["ok"] and sp_skip["duration_check"] == "skipped_declared"
      and "duration" not in sp_skip["checks"]
      and sp_skip["measured"]["expected_duration_s"] is None)
sp_proof = M.render_single_pass_job_spec(
    sp_inputs, sp_graph, sp_dir,
    {**sp_spec, "name": "تمريرة-ببرهان.mp4"},
    expected_duration_s=2.0, proof_derivative=True)
check("single_pass_proof_opt_in_on_output_itself",
      sp_proof["ok"] and sp_proof["derivative_proof"]["ok"]
      and sp_proof["derivative_proof"]["derivative"]["sha256"]
      == sha256_of(sp_proof["output"])
      and "على هذا الناتج نفسه" in sp_proof["gates_note"],
      f"ok={sp_proof.get('ok')} code={sp_proof.get('code')} "
      f"fails={sp_proof.get('derivative_proof', {}).get('fails')}")


# --------------------------- 7) توصيل التمريرة الواحدة بالتصدير
# عقد export_single_pass_job: علم صريح، تعارضات معلنة، proof وبوابات
# 08/14/15 على الناتج نفسه، حجب مسمّى بلا حذف.
wire_dir = os.path.join(TMP, "single-pass-export")
os.makedirs(wire_dir, exist_ok=True)
wire_project = {"timeline": {"tracks": []}, "house_spec": {}}
wire_graph = ("[0:v]crop=560:315,eq=brightness=-0.05[vout];"
              "[1:a]volume=0.22[aout]")
wire_none = M.export_single_pass_job(sp_inputs, wire_graph, wire_dir)
check("wire_no_flag_no_spec_identical_zero_files",
      wire_none["ok"] and wire_none["applied"] is False
      and wire_none["reason"]
      == "single_pass_opt_in_absent_behavior_unchanged"
      and os.listdir(wire_dir) == [],
      f"dir={os.listdir(wire_dir)}")
wire_noflag = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir, sp_spec)
wire_flagonly = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir, None, opt_in=True)
wire_truthy = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir, sp_spec, opt_in=1)
check("wire_flag_spec_mismatch_named_zero_files",
      not wire_noflag["ok"]
      and wire_noflag["code"] == "single_pass_opt_in_required"
      and not wire_flagonly["ok"]
      and wire_flagonly["code"] == "single_pass_spec_required"
      and not wire_truthy["ok"]
      and wire_truthy["code"] == "single_pass_opt_in_required"
      and os.listdir(wire_dir) == [])
wire_conflict = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir, sp_spec, opt_in=True,
    project=wire_project,
    export_conflicts=[{"code": "word_caption", "detail": "كلمة"},
                      "chunked_export"])
wire_badconf = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir, sp_spec, opt_in=True,
    project=wire_project, export_conflicts=[{"detail": "بلا كود"}])
check("wire_declared_conflicts_named_fallback_zero_files",
      not wire_conflict["ok"]
      and wire_conflict["code"] == "single_pass_export_conflict"
      and [c["code"] for c in wire_conflict["conflicts"]]
      == ["word_caption", "chunked_export"]
      and wire_conflict["fallback"] == "apply_render_job_spec"
      and not wire_badconf["ok"]
      and wire_badconf["code"] == "single_pass_bad_export_conflicts"
      and os.listdir(wire_dir) == [])
wire_noproject = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir, sp_spec, opt_in=True)
check("wire_video_spec_without_project_named_zero_files",
      not wire_noproject["ok"]
      and wire_noproject["code"]
      == "single_pass_gates_project_required"
      and os.listdir(wire_dir) == [])
wire_res = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir,
    {**sp_spec, "name": "تصدير-تمريرة-واحدة.mp4"}, opt_in=True,
    project=wire_project, expected_duration_s=2.0)
wire_gates = wire_res.get("export_gates_08_14_15") or {}
check("wire_render_proof_gates_on_output_itself",
      wire_res["ok"] and wire_res["applied"] and wire_res["opt_in"]
      and wire_res["single_pass"] is True
      and wire_res["ffmpeg_invocations"] == 1
      and wire_res["publish_approval"] is False
      and wire_res["sign_off_blocked"] is False
      and wire_res["derivative_proof"]["ok"]
      and wire_res["derivative_proof"]["derivative"]["sha256"]
      == sha256_of(wire_res["output"])
      and wire_gates.get("applied") is True
      and wire_gates.get("final") == os.path.abspath(wire_res["output"])
      and wire_gates.get("blocks_ok") is False
      and wire_gates.get("report_path")
      and os.path.isfile(wire_gates["report_path"])
      and os.path.dirname(wire_gates["report_path"]) == wire_dir,
      f"ok={wire_res.get('ok')} code={wire_res.get('code')} "
      f"gates={wire_gates.get('verdict')} "
      f"lufs={(wire_gates.get('prompt08_loudness') or {}).get('measured_lufs')} "
      f"blocked={wire_res.get('delivery_blocked')}")
# حجب بوابات مقاس: هدف LUFS مستحيل في audio_cfg يجعل 08 fail حاجبًا.
# المقاس هنا ≈-34.95 وfail في 08 فوق الهدف+7 فقط (بين +3 و+7 warn
# لا يحجب، كما في الاختبار السابق)؛ هدف -40 انحرافه +5.05 = warn،
# فالهدف -45 حد رفضه -38 والمقاس فوقه بـ≈3dB = fail حاجب فعلًا.
wire_blocked = M.export_single_pass_job(
    sp_inputs, wire_graph, wire_dir,
    {**sp_spec, "name": "تصدير-محجوب-بوابات.mp4"}, opt_in=True,
    project=wire_project, audio_cfg={"target_lufs": -45.0},
    expected_duration_s=2.0)
check("wire_gates_block_named_ok_false_output_preserved",
      not wire_blocked["ok"]
      and wire_blocked["code"] == "single_pass_gates_blocked"
      and wire_blocked["verified"]
      and wire_blocked["derivative_proof"]["ok"]
      and wire_blocked["export_gates_08_14_15"]["blocks_ok"] is True
      and wire_blocked["sign_off_blocked"] is True
      and wire_blocked["delivery_blocked"]
      and os.path.isfile(wire_blocked["output"]),
      f"ok={wire_blocked.get('ok')} code={wire_blocked.get('code')} "
      f"gates={(wire_blocked.get('export_gates_08_14_15') or {}).get('verdict')} "
      f"lufs={((wire_blocked.get('export_gates_08_14_15') or {}).get('prompt08_loudness') or {}).get('measured_lufs')} "
      f"blocked={wire_blocked.get('delivery_blocked')}")
# فشل رندر: لا ناتج ولا بوابات مدّعاة على غائب
wire_fail = M.export_single_pass_job(
    sp_inputs, "[0:v]scale=abc:def[vout];[1:a]anull[aout]",
    wire_dir, {**sp_spec, "name": "تصدير-فاشل.mp4"}, opt_in=True,
    project=wire_project, expected_duration_s=2.0)
check("wire_render_failure_named_gates_not_run_no_output",
      not wire_fail["ok"]
      and wire_fail["code"] == "single_pass_render_failed"
      and wire_fail["export_gates_08_14_15"]["verdict"]
      == "not_run_no_output"
      and wire_fail["sign_off_blocked"] is True
      and not os.path.exists(os.path.join(wire_dir, "تصدير-فاشل.mp4")))
# صوتية وحدها: بوابات skipped_declared وproof صوتية على الناتج
wire_mp3 = M.export_single_pass_job(
    sp_inputs, "[1:a]volume=0.22[aout]", wire_dir,
    {"name": "تصدير-صوت.mp3", "format": "mp3", "codec": "mp3",
     "audioKbps": 128, "range": "full"},
    opt_in=True, expected_duration_s=2.0)
check("wire_audio_only_gates_skipped_declared_proof_on_output",
      wire_mp3["ok"] and wire_mp3["derivative_proof"]["ok"]
      and wire_mp3["export_gates_08_14_15"]["verdict"]
      == "skipped_declared"
      and "لا مسار فيديو"
      in wire_mp3["export_gates_08_14_15"]["reason"]
      and os.path.isfile(wire_mp3["output"]),
      f"ok={wire_mp3.get('ok')} code={wire_mp3.get('code')} "
      f"blocked={wire_mp3.get('delivery_blocked')}")


print(f"\n{PASS} passed, {FAIL} failed  (tmp={TMP})")
sys.exit(1 if FAIL else 0)
