#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark موسوم: مواصفة Deliver بتمريرة واحدة مقابل المسار القائم
(نهائي وسيط ثم apply_render_job_spec إعادة ترميز).

بيانات مولّدة موسومة فقط (testsrc2 + sine، غراف قصّ/تلوين/صوت) —
ليست خام راوٍ حقيقيًا ولا حكم نشر. العتبات معلنة هنا قبل أي
تشغيل ولا تُعدَّل بعد رؤية النتائج:
  T1: PSNR التمريرة الواحدة >= PSNR المسار الثنائي - 0.05dB
      (مقابل مرجع بلا فقد من الغراف نفسه بأبعاد/FPS المواصفة).
  T2: استدعاءات ffmpeg للترميز: واحدة = 1، ثنائي = 2.
  T3: زمن التمريرة الواحدة الجداري < مجموع زمني الوسيط+المشتق.
  T4: الناتجان verified بتحقق المواصفة الذاتي نفسه.
الوسيط بإعدادات مشروع معلنة: h264 2500kbps بأبعاد الغراف 1120x630
@30 + aac 128k. المواصفة: 640x360@15، فيديو 1200k، صوت 96k.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "audio_tools_tasks", os.path.join(HERE, "أدوات-صوت-ومهام.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

THRESHOLDS = {
    "T1_psnr_single_gte_two_minus_db": 0.05,
    "T2_invocations": {"single": 1, "two_pass": 2},
    "T3_single_wall_lt_two_pass_wall": True,
    "T4_both_verified": True,
}
INPUTS = ["-f", "lavfi", "-i",
          "testsrc2=size=1280x720:rate=30:duration=4",
          "-f", "lavfi", "-i",
          "sine=frequency=440:sample_rate=48000:duration=4"]
GRAPH = ("[0:v]crop=1120:630,eq=brightness=-0.05:saturation=1.1[vout];"
         "[1:a]volume=0.1[aout]")
SPEC = {"name": "benchmark-مواصفة.mp4", "format": "mp4",
        "codec": "h264", "width": 640, "height": 360, "fps": 15,
        "videoKbps": 1200, "audioKbps": 96, "range": "full"}


def psnr_db(candidate, reference):
    """PSNR متوسط عبر مرشح psnr في ffmpeg (فك ترميز فقط)."""
    p = subprocess.run(
        [M.FFMPEG, "-nostdin", "-v", "info", "-i", candidate,
         "-i", reference, "-filter_complex",
         "[0:v][1:v]psnr", "-f", "null", "-"],
        capture_output=True, text=True, timeout=300)
    m = re.search(r"PSNR .*average:([0-9.]+|inf)", p.stderr or "")
    if not m:
        return None
    return 99.0 if m.group(1) == "inf" else float(m.group(1))


def main():
    print("عتبات معلنة قبل التشغيل:", json.dumps(THRESHOLDS,
                                                 ensure_ascii=False))
    tmp = tempfile.mkdtemp(prefix="single-pass-bench-")
    # مرجع بلا فقد: الغراف نفسه + سلسلة المواصفة، ffv1/pcm
    reference = os.path.join(tmp, "reference.mkv")
    ref_graph = GRAPH + (";[vout]scale=640:360:flags=lanczos,"
                         "setsar=1,fps=15[vfinal]")
    p = subprocess.run(
        [M.FFMPEG, "-nostdin", "-v", "error", "-n"] + INPUTS
        + ["-filter_complex", ref_graph, "-map", "[vfinal]",
           "-map", "[aout]", "-c:v", "ffv1", "-c:a", "pcm_s16le",
           reference], capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        print("FAIL reference_render", (p.stderr or "")[-300:])
        return 1
    # مسار التمريرة الواحدة
    t0 = time.perf_counter()
    single = M.render_single_pass_job_spec(
        INPUTS, GRAPH, tmp, {**SPEC, "name": "single.mp4"},
        expected_duration_s=4.0)
    single_wall = time.perf_counter() - t0
    # المسار الثنائي القائم: وسيط بإعدادات مشروع ثم مشتق بالمواصفة
    intermediate = os.path.join(tmp, "intermediate.mp4")
    t0 = time.perf_counter()
    p = subprocess.run(
        [M.FFMPEG, "-nostdin", "-v", "error", "-n"] + INPUTS
        + ["-filter_complex", GRAPH, "-map", "[vout]",
           "-map", "[aout]", "-c:v", "libx264", "-preset", "medium",
           "-b:v", "2500k", "-maxrate", "2500k", "-bufsize", "5000k",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
           intermediate], capture_output=True, text=True, timeout=300)
    inter_wall = time.perf_counter() - t0
    if p.returncode != 0:
        print("FAIL intermediate_render", (p.stderr or "")[-300:])
        return 1
    t0 = time.perf_counter()
    two = M.apply_render_job_spec(
        intermediate, tmp, {**SPEC, "name": "two-pass.mp4"})
    two_wall = inter_wall + (time.perf_counter() - t0)
    single_psnr = psnr_db(single.get("output", ""), reference)
    two_psnr = psnr_db(two.get("output", ""), reference)
    checks = {
        "T1_psnr": bool(single_psnr is not None
                        and two_psnr is not None
                        and single_psnr >= two_psnr
                        - THRESHOLDS["T1_psnr_single_gte_two_minus_db"]),
        "T2_invocations": bool(
            single.get("ffmpeg_invocations") == 1),
        "T3_wall": bool(single_wall < two_wall),
        "T4_verified": bool(single.get("verified")
                            and two.get("verified")),
    }
    result = {
        "label": "generated_testsrc2_sine_not_real_raw",
        "thresholds_declared_before_run": THRESHOLDS,
        "spec": SPEC,
        "intermediate_settings": "h264 2500kbps 1120x630@30 aac128k",
        "single_pass": {
            "ok": single.get("ok"), "verified": single.get("verified"),
            "ffmpeg_invocations": single.get("ffmpeg_invocations"),
            "wall_s": round(single_wall, 3),
            "psnr_db_vs_lossless_reference": single_psnr,
            "size_bytes": (single.get("measured") or {}).get(
                "size_bytes")},
        "two_pass_existing": {
            "ok": two.get("ok"), "verified": two.get("verified"),
            "ffmpeg_invocations": 2,
            "wall_s": round(two_wall, 3),
            "psnr_db_vs_lossless_reference": two_psnr,
            "size_bytes": (two.get("measured") or {}).get(
                "size_bytes")},
        "checks": checks,
        "all_pass": all(checks.values()),
        "limits": "مولّد موسوم 4ث؛ لا خام راوٍ ولا مشاهدة بشرية؛ "
                  "الوسيط بإعدادات معلنة واحدة لا كل إعدادات مشروع",
    }
    out_json = os.path.join(HERE, "benchmark-تمريرة-واحدة-Deliver.json")
    out_txt = os.path.join(HERE, "benchmark-تمريرة-واحدة-Deliver.txt")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    lines = [
        "Benchmark تمريرة واحدة Deliver — مولّد موسوم لا خام حقيقي",
        f"عتبات معلنة قبل التشغيل: {THRESHOLDS}",
        f"تمريرة واحدة: PSNR={single_psnr}dB زمن={single_wall:.3f}ث "
        f"استدعاءات=1 verified={single.get('verified')}",
        f"مسار ثنائي قائم: PSNR={two_psnr}dB زمن={two_wall:.3f}ث "
        f"استدعاءات=2 verified={two.get('verified')}",
        f"فحوص: {checks} — الكل ناجح: {result['all_pass']}",
        f"حدود: {result['limits']}",
    ]
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if result["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
