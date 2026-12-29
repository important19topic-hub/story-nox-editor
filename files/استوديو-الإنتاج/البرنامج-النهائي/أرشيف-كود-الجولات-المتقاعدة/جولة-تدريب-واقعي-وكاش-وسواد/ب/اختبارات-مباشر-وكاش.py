#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسار ب: تراكب مباشر بلا رندر تسلسلي قبله + سقف/تنظيف كاش qtrle.

الاستخدام:
  python3 اختبارات-مباشر-وكاش.py قبل     # قياس قبل التعديل (نفس المشروع)
  python3 اختبارات-مباشر-وكاش.py اختبار  # اختبارات بعد التعديل + قياس بعد
"""
from __future__ import annotations
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "مصادر")
PROG = os.path.abspath(os.path.join(
    HERE, "..", "..", "البرنامج-النهائي", "برنامج.py"))
RESULTS = {"checks": []}
FAILED = []


def check(name, ok, detail=None):
    RESULTS["checks"].append({"name": name, "ok": bool(ok),
                              "detail": detail})
    print(("✓" if ok else "✗"), name, "" if ok else detail)
    if not ok:
        FAILED.append(name)


def ff(args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args,
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-500:])


def curve(prop, pts):
    return {"property": prop, "points": [
        {"t": t, "value": v, "interp": "linear"} for t, v in pts]}


def make_sources():
    os.makedirs(SRC, exist_ok=True)
    if not os.path.isfile(os.path.join(SRC, "قاعدة.mp4")):
        ff(["-f", "lavfi", "-i", "testsrc2=s=360x640:r=24:d=4",
            "-f", "lavfi", "-i", "sine=frequency=220:d=4",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", os.path.join(SRC, "قاعدة.mp4")])
    if not os.path.isfile(os.path.join(SRC, "طبقة.mp4")):
        ff(["-f", "lavfi", "-i", "smptebars=s=360x640:r=24:d=3",
            "-f", "lavfi", "-i", "sine=frequency=440:d=3",
            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", os.path.join(SRC, "طبقة.mp4")])
    if not os.path.isfile(os.path.join(SRC, "سرد.wav")):
        ff(["-f", "lavfi", "-i", "sine=frequency=330:d=4",
            "-c:a", "pcm_s16le", os.path.join(SRC, "سرد.wav")])
    mid = {"scale": curve("scale", [(0, 0.85), (2.5, 0.6)]),
           "opacity": curve("opacity", [(0, 0.9), (2.5, 0.5)]),
           "x": curve("x", [(0, -30), (2.5, 30)])}

    def clip(cid, kind, source, start, dur, **kw):
        return {"id": cid, "kind": kind, "source": source,
                "timeline_start": start, "source_in": 0.0,
                "source_out": dur if kind != "text" else None,
                "duration": dur, "text": kw.get("text", ""),
                "opacity": 1.0, "gain_db": kw.get("gain_db", 0.0),
                "scale": 1.0}

    def project(overlap):
        tracks = [{"id": "رئيسي", "kind": "video", "z_order": 0,
                   "muted": False, "hidden": False,
                   "clips": [clip("قاعدة", "video", "قاعدة.mp4", 0, 4)]}]
        if overlap:
            tracks.append({"id": "تراكب", "kind": "video", "z_order": 10,
                           "muted": False, "hidden": False, "clips": [
                               clip("وسطى", "video", "طبقة.mp4", 0.5, 2.5),
                               clip("عليا", "video", "طبقة.mp4", 1.0, 2.5)]})
        else:
            tracks[0]["clips"].append(
                clip("ثانٍ", "video", "طبقة.mp4", 4, 2))
        tracks += [
            {"id": "سرد", "kind": "audio", "z_order": 0, "muted": False,
             "hidden": False,
             "clips": [clip("سرد-1", "audio", "سرد.wav", 0,
                            4 if overlap else 6, gain_db=-6.0)]},
            {"id": "كابشن", "kind": "caption", "z_order": 20,
             "muted": False, "hidden": False, "clips": [
                 clip("ك1", "text", "", 0.3, 1.8, text="لا تفتح **الباب**"),
                 clip("ك2", "text", "", 2.3, 1.5, text="**الطرقة** لا ترد")]}]
        return {"schema": "story-nox-unified/2",
                "name": "عينة-ب-متراكب" if overlap else "عينة-ب-متسلسل",
                "timeline": {"width": 360, "height": 640, "fps": 24,
                             "tracks": tracks},
                "style": "horror_cold", "captions": {"font_scale": 1.0},
                "audio": {}, "export": {"targets": ["draft"]}, "notes": [],
                "broll": [],
                "house_spec": {"graph_curves": {"وسطى": mid, "عليا": mid}}
                if overlap else {},
                "edit_requests": [], "approvals": {}, "provenance": {}}

    for overlap, name in ((True, "مشروع-متراكب.json"),
                          (False, "مشروع-متسلسل.json")):
        with open(os.path.join(SRC, name), "w", encoding="utf-8") as f:
            json.dump(project(overlap), f, ensure_ascii=False, indent=1)


def export_cli(proj, out, extra=()):
    if os.path.isdir(out):
        shutil.rmtree(out)
    t0 = time.time()
    r = subprocess.run(
        [sys.executable, PROG, "تصدير", os.path.join(SRC, proj),
         "--out", out, "--base", SRC, "--preset", "veryfast",
         "--crf", "23", *extra],
        capture_output=True, text=True)
    elapsed = round(time.time() - t0, 3)
    try:
        summary = json.loads(r.stdout)
    except Exception:
        summary = {"raw_stdout": r.stdout[-2000:], "stderr": r.stderr[-2000:]}
    return elapsed, r.returncode, summary


def load_prog():
    spec = importlib.util.spec_from_file_location("final_program_b", PROG)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["final_program_b"] = mod
    spec.loader.exec_module(mod)
    return mod


def probe(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height:format=duration",
         "-of", "json", path], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else {}


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "اختبار"
    make_sources()
    if mode == "قبل":
        elapsed, code, summary = export_cli(
            "مشروع-متراكب.json", os.path.join(HERE, "قبل-ناتج"))
        data = {"mode": "before", "seconds": elapsed, "exit": code,
                "ok": summary.get("ok"),
                "overlay_mode": (summary.get("overlay_graph") or {}).get("mode"),
                "stages": summary.get("stages"),
                "proof": (summary.get("proof") or {}).get("verdict")}
        with open(os.path.join(HERE, "قبل.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0 if code == 0 else 1

    prog = load_prog()

    # ---------- 1) تصدير متراكب مباشر: لا مرحلة رندر تسلسلي ----------
    elapsed, code, s = export_cli(
        "مشروع-متراكب.json", os.path.join(HERE, "بعد-ناتج"))
    ov = s.get("overlay_graph") or {}
    stage_names = [st.get("name") for st in (s.get("stages") or [])]
    check("تصدير متراكب ينجح + proof", code == 0 and s.get("ok")
          and (s.get("proof") or {}).get("verdict") == "pass",
          {"code": code, "ok": s.get("ok"), "proof": s.get("proof")})
    check("وضع مباشر معلن وتخطي التسلسلي",
          ov.get("direct") is True
          and ov.get("sequential_render_skipped") is True, ov.get("mode"))
    check("لا مرحلة رندر-هرمي في المراحل",
          "رندر-هرمي" not in stage_names
          and any("تراكب" in (n or "") for n in stage_names), stage_names)
    final = s.get("final") or ""
    info = probe(final)
    kinds = [st.get("codec_type") for st in info.get("streams", [])]
    check("نهائي 360x640 بصوت ومدة ~4ث",
          kinds == ["video", "audio"]
          and abs(float(info["format"]["duration"]) - 4) < 0.25, info)
    check("كابشن ثابت أخيرًا (حرق معلن)",
          ov.get("caption_fixed_on_top") is True
          and bool(ov.get("caption_burn")), ov.get("caption_burn"))
    check("صوت الخط من مسار السرد (pipeline لا mix)",
          ov.get("audio_mode") == "pipeline", ov.get("audio_mode"))
    before = {}
    if os.path.isfile(os.path.join(HERE, "قبل.json")):
        before = read_json(os.path.join(HERE, "قبل.json"))

    def before_reconstructed(out):
        """المسار القديم بمكوناته: رندر تسلسلي+حرق+بوابات (المشغّل)
        ثم تراكب بكاش طازج ودمج صوت وحرق كابشن وproof كاملة."""
        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(out)
        project, _, _ = prog.load_project(
            os.path.join(SRC, "مشروع-متراكب.json"))
        t0 = time.time()
        prog.runner().run_project(project, out, base_dir=SRC)
        ovd = prog.detect_overlay_overlap(project, SRC)
        raw = os.path.join(out, prog.RAW_NAME)
        stats = prog.render_overlay_accelerated(
            ovd["layers"], os.path.join(out, "تراكب.mp4"),
            os.path.join(out, "عمل"), cache_dir=os.path.join(out, "كاش"),
            width=ovd["width"], height=ovd["height"], fps=ovd["fps"],
            duration=ovd["duration"], audio_mode="pipeline",
            crf=23, preset="veryfast")
        muxed = os.path.join(out, "تراكب-بصوت.mp4")
        prog._mux_pipeline_audio(os.path.join(out, "تراكب.mp4"), raw,
                                 muxed, ovd["duration"])
        shutil.copyfile(muxed, raw)
        final_b = os.path.join(out, prog.FINAL_NAME)
        prog._burn_caption_fixed(
            raw, os.path.join(out, "كابشن-هرمي.ass"), final_b,
            "veryfast", 23)
        prog.proof_mod().proof(final_b, outdir=out, contact=True,
                               write=True)
        return round(time.time() - t0, 3)

    # قياس متداخل جولتين داخل العملية بزمن CPU (ذاتي+أبناء ffmpeg):
    # زمن الحائط على جهاز مشترك متذبذب بأضعاف الفرق على عينة 4 ثوانٍ
    # (قيس فعليًا 9-25ث لنفس التصدير)، وزمن CPU يقيس العمل نفسه.
    import resource
    import statistics

    def cpu_now():
        a = resource.getrusage(resource.RUSAGE_SELF)
        b = resource.getrusage(resource.RUSAGE_CHILDREN)
        return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime

    before_runs, after_runs, before_cpu, after_cpu = [], [], [], []
    for i in range(2):
        c0 = cpu_now()
        before_runs.append(before_reconstructed(
            os.path.join(HERE, f"قياس-قبل-{i}")))
        before_cpu.append(round(cpu_now() - c0, 3))
        out_i = os.path.join(HERE, f"قياس-بعد-{i}")
        if os.path.isdir(out_i):
            shutil.rmtree(out_i)
        c0, t0 = cpu_now(), time.time()
        s_i = prog.export_project_file(
            os.path.join(SRC, "مشروع-متراكب.json"), out_i, SRC,
            preset="veryfast", crf=23)
        assert s_i["ok"]
        after_runs.append(round(time.time() - t0, 3))
        after_cpu.append(round(cpu_now() - c0, 3))
    RESULTS["timing"] = {
        "before_single_pre_edit_wall_seconds": before.get("seconds"),
        "before_reconstructed_wall_runs": before_runs,
        "after_wall_runs": after_runs,
        "before_cpu_runs": before_cpu, "after_cpu_runs": after_cpu,
        "before_cpu_median": statistics.median(before_cpu),
        "after_cpu_median": statistics.median(after_cpu),
        "after_first_wall_seconds": elapsed,
        "before_stages": before.get("stages"),
        "after_stages": stage_names,
        "note": "الحائط متذبذب تحت حمل متوازٍ؛ الحكم على وسيط CPU"}
    check("وسيط CPU بعد أقل من قبل على نفس المشروع (جولتان متداخلتان)",
          RESULTS["timing"]["after_cpu_median"]
          < RESULTS["timing"]["before_cpu_median"], RESULTS["timing"])

    # إعادة تصدير: كاش تركيب يصيب ولا رندر تسلسلي أيضًا
    t0 = time.time()
    r = subprocess.run(
        [sys.executable, PROG, "تصدير",
         os.path.join(SRC, "مشروع-متراكب.json"), "--out",
         os.path.join(HERE, "بعد-ناتج"), "--base", SRC,
         "--preset", "veryfast", "--crf", "23"],
        capture_output=True, text=True)
    s2 = json.loads(r.stdout)
    check("إعادة تصدير تصيب كاش التركيب",
          ((s2.get("overlay_graph") or {}).get("render") or {})
          .get("composition_cache_hit") is True,
          (s2.get("overlay_graph") or {}).get("render"))
    RESULTS["timing"]["repeat_seconds"] = round(time.time() - t0, 3)

    # ---------- 2) بلا تداخل: المسار المتسلسل حرفيًا ----------
    e3, c3, s3 = export_cli("مشروع-متسلسل.json",
                            os.path.join(HERE, "متسلسل-ناتج"))
    names3 = [st.get("name") for st in (s3.get("stages") or [])]
    check("متسلسل: رندر-هرمي موجود والتراكب غير مطبق",
          c3 == 0 and "رندر-هرمي" in names3
          and (s3.get("overlay_graph") or {}).get("applied") is False
          and (s3.get("overlay_graph") or {}).get("mode")
          == "sequential_no_overlap", {"code": c3, "stages": names3})
    RESULTS["timing"]["sequential_seconds"] = e3

    # ---------- 3) كاش: سقف + عمر + LRU + حماية ----------
    cache = os.path.join(HERE, "كاش-اختبار")
    if os.path.isdir(cache):
        shutil.rmtree(cache)
    os.makedirs(cache)
    outside = os.path.join(HERE, "خارج-الكاش.mov")
    with open(outside, "wb") as f:
        f.write(b"x" * 5000)
    now = time.time()
    # 5 طبقات qtrle وهمية 100KB لكل، أعمار/استخدام متدرجة (الأقدم أولًا)
    seeded = []
    for i in range(5):
        p = os.path.join(cache, f"طبقة-{'%032d' % i}.mov")
        with open(p, "wb") as f:
            f.write(b"q" * 100_000)
        old = now - (10 - i) * 86400          # i=0 الأقدم استخدامًا
        os.utime(p, (old, old))
        seeded.append(p)
    # ملف غريب داخل الكاش + رابط رمزي لخارجه: لا يُلمسان
    alien = os.path.join(cache, "ملف-غريب.txt")
    with open(alien, "w") as f:
        f.write("لا تحذفني")
    link = os.path.join(cache, "طبقة-رابط.mov")
    os.symlink(outside, link)
    # ملف قيد الاستخدام: مفتوح فعليًا + محمي صراحة
    in_use = seeded[0]
    fh = open(in_use, "rb")
    try:
        rep = prog.cleanup_overlay_cache(
            cache, max_bytes=350_000, max_age_days=None,
            protected=[seeded[1]], grace_seconds=0)
    finally:
        fh.close()
    remaining = sorted(os.listdir(cache))
    check("سقف 350KB: الحجم المتبقي ≤ السقف",
          rep["remaining_bytes"] == 300_000, rep)
    check("LRU: حُذفت الأقدم غير المحمية أولًا",
          not os.path.exists(seeded[2]) and not os.path.exists(seeded[3])
          and os.path.exists(seeded[4]), remaining)
    check("المحمي صراحة والمفتوح لم يُحذفا رغم قدمهما",
          os.path.exists(seeded[0]) and os.path.exists(seeded[1]),
          rep.get("skipped"))
    check("خارج الكاش والغريب والرابط لم يُلمسوا",
          os.path.isfile(outside) and os.path.isfile(alien)
          and os.path.islink(link), remaining)
    RESULTS["cache_cap"] = rep

    # عمر: كل ما تجاوز يومين يُحذف (عدا المحمي/المفتوح/الغريب)
    rep2 = prog.cleanup_overlay_cache(
        cache, max_bytes=None, max_age_days=2, grace_seconds=0,
        protected=[seeded[0], seeded[1]])
    check("سقف عمر يومين يحذف المنتهي",
          not os.path.exists(seeded[4]) and rep2["deleted_count"] >= 1,
          rep2)
    RESULTS["cache_age"] = rep2

    # فحص بلا حذف + CLI
    insp = prog.inspect_overlay_cache(cache)
    check("فحص كاش يعدّ ملفات الكاش فقط",
          insp["files"] == 2 and insp["bytes"] == 200_000, insp)
    r = subprocess.run([sys.executable, PROG, "كاش-تراكب", "--dir", cache],
                       capture_output=True, text=True)
    cli = json.loads(r.stdout)
    check("CLI كاش-تراكب فحص افتراضي بلا حذف",
          r.returncode == 0 and cli.get("dry_run") is True
          and os.path.exists(seeded[0]), cli)
    r = subprocess.run([sys.executable, PROG, "كاش-تراكب", "--dir", cache,
                        "--clean", "--max-mb", "0.05",
                        "--grace-seconds", "0"],
                       capture_output=True, text=True)
    cli2 = json.loads(r.stdout)
    check("CLI تنظيف بسقف 0.05MB يفرّغ طبقات الكاش",
          r.returncode == 0 and cli2["remaining_bytes"] <= 52_428
          and os.path.isfile(alien) and os.path.isfile(outside), cli2)
    RESULTS["cache_cli"] = cli2

    # رندر حقيقي مع سقف صغير مزروع بملفات قديمة: التنظيف داخل الرندر
    cache2 = os.path.join(HERE, "كاش-رندر")
    if os.path.isdir(cache2):
        shutil.rmtree(cache2)
    os.makedirs(cache2)
    for i in range(3):
        p = os.path.join(cache2, f"طبقة-{'f' * 31}{i}.mov")
        with open(p, "wb") as f:
            f.write(b"q" * 300_000)
        os.utime(p, (now - 86400, now - 86400))
    layers = [
        {"id": "قاعدة", "kind": "video",
         "source": os.path.join(SRC, "قاعدة.mp4"), "source_start": 0,
         "source_end": 2, "timeline_start": 0, "timeline_duration": 2,
         "on_short": "freeze", "curves": {}, "volume": 1.0},
        {"id": "وسطى", "kind": "video",
         "source": os.path.join(SRC, "طبقة.mp4"), "source_start": 0,
         "source_end": 1.5, "timeline_start": 0.5,
         "timeline_duration": 1.5, "on_short": "freeze",
         "curves": {"opacity": curve("opacity", [(0, 0.9), (1.5, 0.5)])},
         "volume": 1.0}]
    stats = prog.render_overlay_accelerated(
        layers, os.path.join(HERE, "رندر-كاش-محدود.mp4"),
        os.path.join(HERE, "عمل-كاش"), cache_dir=cache2,
        width=360, height=640, fps=24, duration=2, audio_mode="pipeline",
        crf=23, preset="veryfast",
        cache_max_bytes=400_000, cache_max_age_days=None,
        cache_grace_seconds=0)
    clean = stats.get("cache_cleanup") or {}
    check("تنظيف داخل الرندر يزيل المزروع القديم ويبقي قيد الاستخدام",
          clean.get("deleted_count", 0) >= 2
          and os.path.isfile(stats["output"]), clean)
    RESULTS["render_cache_cleanup"] = clean

    # انحدار: كابشن كلمة + بروكسي معاينة على متراكب، وتشغيل مباشر
    e4, c4, s4 = export_cli("مشروع-متراكب.json",
                            os.path.join(HERE, "كلمة-ومعاينة-ناتج"),
                            extra=("--word-captions", "--overlay-preview"))
    ov4 = s4.get("overlay_graph") or {}
    check("كابشن كلمة+معاينة: مباشر بلا حرق ثابت مزدوج",
          c4 == 0 and s4.get("ok") and ov4.get("direct") is True
          and (ov4.get("caption_burn") or {}).get("burned") is False
          and bool(ov4.get("preview")) and bool(s4.get("word_caption")),
          {"code": c4, "burn": ov4.get("caption_burn")})
    out5 = os.path.join(HERE, "تشغيل-ناتج")
    if os.path.isdir(out5):
        shutil.rmtree(out5)
    r = subprocess.run([sys.executable, PROG, "تشغيل",
                        os.path.join(SRC, "مشروع-متراكب.json"),
                        "--out", out5, "--base", SRC],
                       capture_output=True, text=True)
    s5 = json.loads(r.stdout)
    check("أمر تشغيل على متراكب مباشر أيضًا بلا تسلسلي",
          r.returncode == 0 and s5.get("ok")
          and (s5.get("overlay_graph") or {}).get("direct") is True
          and "_overlay_layers" not in s5,
          {"code": r.returncode,
           "stages": [st.get("name") for st in s5.get("stages") or []]})
    if final and os.path.isfile(final):
        shutil.copyfile(final, os.path.join(HERE, "عينة-نهائية.mp4"))

    RESULTS["passed"] = len(RESULTS["checks"]) - len(FAILED)
    RESULTS["failed"] = len(FAILED)
    with open(os.path.join(HERE, "نتائج-الاختبارات.json"), "w",
              encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=1, default=str)
    print(f"\n{RESULTS['passed']}/{len(RESULTS['checks'])} ناجح")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
