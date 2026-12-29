#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات فريق أ: تراكب غراف داخل export_project_file + كاش/بروكسي.

يولّد عينات مركبة 720x1280، يقيس قبل (render_overlay المباشر) وبعد
(render_overlay_accelerated بارد/دافئ/إعادة) على نفس العينة، ويصدّر
مشروعًا متراكبًا وآخر متسلسلًا عبر CLI برنامج.py نفسه.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL_DIR = os.path.join(STUDIO, "البرنامج-النهائي")
PROG = os.path.join(FINAL_DIR, "برنامج.py")
SRC = os.path.join(HERE, "مصادر")
RESULTS = {"checks": [], "benchmark": {}}


def check(name, cond, detail=""):
    RESULTS["checks"].append({"name": name, "ok": bool(cond),
                              "detail": str(detail)})
    print(("PASS " if cond else "FAIL ") + name + f" :: {detail}",
          flush=True)
    return bool(cond)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[:3]} فشل: {r.stderr[-600:]}")
    return r


def curve(prop, pts):
    return {"property": prop, "points": [
        {"t": t, "value": v, "interp": "linear"} for t, v in pts]}


def make_sources():
    os.makedirs(SRC, exist_ok=True)
    specs = {
        "قاعدة.mp4": ("testsrc2=s=720x1280:r=30:d=6", 220),
        "طبقة.mp4": ("gradients=s=720x1280:r=30:d=6:c0=red:c1=blue:"
                      "c2=green:c3=yellow", 330),
        "أحمر.mp4": ("color=c=red:s=720x1280:r=30:d=3", 440),
        "أزرق.mp4": ("color=c=blue:s=720x1280:r=30:d=3", 550),
        "سرد.wav": (None, 880),
    }
    for name, (vf, freq) in specs.items():
        dst = os.path.join(SRC, name)
        if os.path.isfile(dst):
            continue
        if vf:
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", vf,
                 "-f", "lavfi", "-i", f"sine=frequency={freq}:d=6",
                 "-shortest", "-c:v", "libx264", "-preset", "veryfast",
                 "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac",
                 "-ar", "48000", dst])
        else:
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                 f"sine=frequency={freq}:d=4", "-ar", "48000", dst])


def frame_pixel(path, t, x, y):
    import numpy as np
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", path,
         "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True)
    info = prog.graph_render_mod().probe(path)
    img = np.frombuffer(r.stdout, dtype=np.uint8).reshape(
        info["height"], info["width"], 3)
    return [int(v) for v in img[y, x]], img


def bench_layers():
    mid_curves = {"scale": curve("scale", [(0, 0.85), (4, 0.6)]),
                  "opacity": curve("opacity", [(0, 0.9), (4, 0.5)]),
                  "x": curve("x", [(0, -40), (4, 40)])}
    return [
        {"id": "قاعدة", "kind": "video",
         "source": os.path.join(SRC, "قاعدة.mp4"), "source_start": 0,
         "source_end": 6, "timeline_start": 0, "timeline_duration": 6,
         "on_short": "freeze", "curves": {}, "volume": 1.0},
        {"id": "وسطى", "kind": "video",
         "source": os.path.join(SRC, "طبقة.mp4"), "source_start": 0,
         "source_end": 4, "timeline_start": 1, "timeline_duration": 4,
         "on_short": "freeze", "curves": mid_curves, "volume": 0.5},
        {"id": "عليا-مكررة", "kind": "video",
         "source": os.path.join(SRC, "طبقة.mp4"), "source_start": 0,
         "source_end": 4, "timeline_start": 2, "timeline_duration": 4,
         "on_short": "freeze", "curves": mid_curves, "volume": 0.5},
    ]


def project_dict(overlap=True):
    mid_curves = {"scale": curve("scale", [(0, 0.85), (2.5, 0.6)]),
                  "opacity": curve("opacity", [(0, 0.9), (2.5, 0.5)]),
                  "x": curve("x", [(0, -40), (2.5, 40)])}

    def clip(cid, kind, source, start, dur, **kw):
        d = {"id": cid, "kind": kind, "source": source,
             "timeline_start": start, "source_in": 0.0,
             "source_out": dur if kind != "text" else None,
             "duration": dur, "text": kw.get("text", ""),
             "opacity": 1.0, "gain_db": kw.get("gain_db", 0.0),
             "scale": 1.0}
        return d

    tracks = [
        {"id": "رئيسي", "kind": "video", "z_order": 0, "muted": False,
         "hidden": False,
         "clips": [clip("قاعدة", "video", "قاعدة.mp4", 0, 4)]},
    ]
    if overlap:
        tracks.append(
            {"id": "تراكب", "kind": "video", "z_order": 10,
             "muted": False, "hidden": False, "clips": [
                 clip("وسطى", "video", "طبقة.mp4", 0.5, 2.5),
                 clip("عليا-مكررة", "video", "طبقة.mp4", 1.0, 2.5)]})
    else:
        tracks[0]["clips"].append(
            clip("ثانٍ", "video", "طبقة.mp4", 4, 2))
    tracks += [
        {"id": "سرد", "kind": "audio", "z_order": 0, "muted": False,
         "hidden": False,
         "clips": [clip("سرد-1", "audio", "سرد.wav", 0, 4,
                        gain_db=-6.0)]},
        {"id": "كابشن", "kind": "caption", "z_order": 20,
         "muted": False, "hidden": False, "clips": [
             clip("ك1", "text", "", 0.3, 1.8, text="لا تفتح **الباب**"),
             clip("ك2", "text", "", 2.3, 1.5, text="**الطرقة** لا ترد")]},
    ]
    return {"schema": "story-nox-unified/2",
            "name": "عينة-تراكب-تصدير" if overlap else "عينة-متسلسل",
            "timeline": {"width": 720, "height": 1280, "fps": 30,
                         "tracks": tracks},
            "style": "horror_cold", "captions": {"font_scale": 1.0},
            "audio": {}, "export": {"targets": ["draft"]}, "notes": [],
            "broll": [],
            "house_spec": {"graph_curves": {"وسطى": mid_curves,
                                            "عليا-مكررة": mid_curves}}
            if overlap else {},
            "edit_requests": [], "approvals": {}, "provenance": {}}


def main():
    global prog
    make_sources()
    prog = load("final_program_overlay_test", PROG)
    ov = prog.overlay_graph_mod()
    work = os.path.join(HERE, "عمل")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)

    # 1) كشف تداخل فعلي / غيابه
    for overlap in (True, False):
        pth = os.path.join(SRC, "مشروع-متراكب.json" if overlap
                           else "مشروع-متسلسل.json")
        with open(pth, "w", encoding="utf-8") as f:
            json.dump(project_dict(overlap), f, ensure_ascii=False,
                      indent=2)
        project, _, _ = prog.load_project(pth)
        info = prog.detect_overlay_overlap(project, SRC)
        check(f"كشف تداخل={overlap}",
              bool(info["overlaps"]) == overlap,
              info["overlaps"])

    # 2) opacity فوق ما تحتها + كليب بلا منحنى بلا تغيير (crf0)
    layers = [
        {"id": "أحمر", "kind": "video",
         "source": os.path.join(SRC, "أحمر.mp4"), "source_start": 0,
         "source_end": 2, "timeline_start": 0, "timeline_duration": 2,
         "on_short": "freeze", "curves": {}, "volume": 1.0},
        {"id": "أزرق", "kind": "video",
         "source": os.path.join(SRC, "أزرق.mp4"), "source_start": 0,
         "source_end": 2, "timeline_start": 0, "timeline_duration": 2,
         "on_short": "freeze", "volume": 1.0,
         "curves": {"scale": curve("scale", [(0, 0.5), (2, 0.5)]),
                    "opacity": curve("opacity", [(0, 0.5), (2, 0.5)])}},
    ]
    out = os.path.join(work, "شفافية.mp4")
    prog.render_overlay_accelerated(
        layers, out, work, cache_dir=os.path.join(work, "كاش-شفافية"),
        width=720, height=1280, fps=30, duration=2, audio_mode="none",
        crf=0, preset="veryfast")
    center, _ = frame_pixel(out, 1.0, 360, 640)
    corner, _ = frame_pixel(out, 1.0, 20, 20)
    check("opacity 0.5 فوق الأحمر = بنفسجي تقريبي",
          abs(center[0] - 127) <= 12 and center[1] <= 12
          and abs(center[2] - 127) <= 12, center)
    check("خارج الطبقة المصغّرة يرى ما تحتها (أحمر)",
          corner[0] >= 240 and corner[1] <= 15 and corner[2] <= 15,
          corner)
    solo = os.path.join(work, "بلا-منحنى.mp4")
    prog.render_overlay_accelerated(
        [layers[0]], solo, work,
        cache_dir=os.path.join(work, "كاش-شفافية"),
        width=720, height=1280, fps=30, duration=2, audio_mode="none",
        crf=0, preset="veryfast")
    _, img_a = frame_pixel(os.path.join(SRC, "أحمر.mp4"), 1.0, 0, 0)
    _, img_b = frame_pixel(solo, 1.0, 0, 0)
    import numpy as np
    mean_diff = float(np.abs(img_a.astype(int)
                             - img_b.astype(int)).mean())
    check("كليب بلا منحنى مطابق للمصدر (crf0)", mean_diff <= 1.0,
          f"mean_diff={mean_diff:.4f}")

    # 3) قياس قبل/بعد على نفس عينة 720x1280 ‏6ث (طبقة منحنية مكررة)
    layers = bench_layers()
    t = time.time()
    ov.render_overlay(layers, os.path.join(HERE, "قبل-تراكب-مباشر.mp4"),
                      os.path.join(work, "قبل"), width=720, height=1280,
                      fps=30, duration=6, preset="medium", crf=18,
                      audio="mix")
    before = time.time() - t
    cache = os.path.join(work, "كاش-قياس")
    cold = prog.render_overlay_accelerated(
        layers, os.path.join(HERE, "بعد-تراكب-كاش.mp4"),
        os.path.join(work, "بعد"), cache_dir=cache, width=720,
        height=1280, fps=30, duration=6, audio_mode="mix", crf=18,
        preset="medium")
    # دافئ: تركيب جديد (إزاحة موضع) لكن مقاطع الطبقات من الكاش
    tweaked = [dict(l) for l in layers]
    tweaked[2] = dict(tweaked[2], timeline_start=1.5)
    warm = prog.render_overlay_accelerated(
        tweaked, os.path.join(work, "دافئ.mp4"),
        os.path.join(work, "بعد"), cache_dir=cache, width=720,
        height=1280, fps=30, duration=6, audio_mode="mix", crf=18,
        preset="medium")
    repeat = prog.render_overlay_accelerated(
        layers, os.path.join(work, "إعادة.mp4"),
        os.path.join(work, "بعد"), cache_dir=cache, width=720,
        height=1280, fps=30, duration=6, audio_mode="mix", crf=18,
        preset="medium")
    RESULTS["benchmark"] = {
        "sample": "720x1280/30fps/6s قاعدة + طبقة منحنية مكررة مرتين",
        "before_direct_seconds": round(before, 2),
        "after_cold_seconds": cold["total_seconds"],
        "after_warm_segment_hit_seconds": warm["total_seconds"],
        "after_repeat_composition_hit_seconds":
            repeat["total_seconds"],
        "cold": {k: cold[k] for k in (
            "segment_hits", "segment_misses", "unique_curved",
            "segment_seconds", "compose_seconds", "hash_seconds")},
        "warm_segment_hits": warm["segment_hits"],
        "repeat_composition_hit": repeat["composition_cache_hit"]}
    check("طبقة مكررة تُبنى مرة واحدة",
          cold["unique_curved"] == 1 and cold["segment_misses"] == 2
          and cold["segment_hits"] == 0, RESULTS["benchmark"]["cold"])
    check("إعادة نفس التركيب من كاش التركيب",
          repeat["composition_cache_hit"]
          and repeat["total_seconds"] < before * 0.2,
          f"{repeat['total_seconds']}s مقابل {before:.2f}s")
    check("تعديل موضع فقط يصيب كاش الطبقات",
          warm["segment_hits"] == 2
          and not warm["composition_cache_hit"],
          f"hits={warm['segment_hits']} {warm['total_seconds']}s")

    # 4) بروكسي معاينة نصف المقاس
    preview = prog.render_overlay_accelerated(
        prog._scaled_preview_layers(layers, 0.5),
        os.path.join(HERE, "معاينة-بروكسي.mp4"),
        os.path.join(work, "معاينة"), cache_dir=cache, width=360,
        height=640, fps=30, duration=6, audio_mode="mix", crf=23,
        preset="veryfast")
    pinfo = prog.graph_render_mod().probe(preview["output"])
    check("بروكسي معاينة 360x640",
          (pinfo["width"], pinfo["height"]) == (360, 640),
          f"{pinfo['width']}x{pinfo['height']} "
          f"{preview['total_seconds']}s")

    # 5) تصدير فعلي عبر CLI: متراكب + كابشن ثابت + بروكسي + إعادة
    if "--bench-only" in sys.argv:
        passed = sum(c["ok"] for c in RESULTS["checks"])
        print(f"\n{passed}/{len(RESULTS['checks'])} ناجحة (قياس فقط)")
        print(json.dumps(RESULTS["benchmark"], ensure_ascii=False,
                         indent=2))
        with open(os.path.join(HERE, "نتائج-قياس-فقط.json"), "w",
                  encoding="utf-8") as f:
            json.dump(RESULTS, f, ensure_ascii=False, indent=2,
                      default=str)
        return 0 if passed == len(RESULTS["checks"]) else 1
    for label, proj_name, expect_overlay in (
            ("متراكب", "مشروع-متراكب.json", True),
            ("متسلسل", "مشروع-متسلسل.json", False)):
        outdir = os.path.join(HERE, f"تصدير-{label}")
        shutil.rmtree(outdir, ignore_errors=True)
        cmd = [sys.executable, PROG, "تصدير",
               os.path.join(SRC, proj_name), "--out", outdir,
               "--base", SRC, "--overlay-preview"]
        t = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True)
        elapsed = round(time.time() - t, 2)
        summary = json.loads(r.stdout) if r.stdout.strip() else {}
        ov_info = summary.get("overlay_graph") or {}
        check(f"تصدير {label} عبر CLI",
              r.returncode == 0 and summary.get("ok"),
              f"rc={r.returncode} {elapsed}s "
              f"proof={(summary.get('proof') or {}).get('verdict')} "
              f"{r.stderr[-200:]}")
        check(f"مسار {label} الصحيح",
              ov_info.get("applied") is expect_overlay,
              ov_info.get("mode"))
        final = summary.get("final") or ""
        finfo = prog.graph_render_mod().probe(final)
        check(f"نهائي {label} 720x1280 بصوت",
              (finfo["width"], finfo["height"]) == (720, 1280)
              and finfo["has_audio"],
              f"{finfo['width']}x{finfo['height']} "
              f"{finfo['duration']:.2f}s")
        if expect_overlay:
            check("صوت سرد الخط محفوظ (pipeline)",
                  ov_info.get("audio_mode") == "pipeline",
                  ov_info.get("audio_mode"))
            check("بروكسي معاينة من التصدير",
                  bool((ov_info.get("preview") or {}).get("proxy"))
                  and os.path.isfile(
                      os.path.join(outdir, "معاينة-تراكب.mp4")),
                  (ov_info.get("preview") or {}).get("path"))
            raw = os.path.join(outdir, prog.RAW_NAME)
            capmod = prog.runner().capmod
            diff = capmod.caption_zone_diff(raw, final, at_s=1.0)
            check("كابشن ثابت مرئي فوق التراكب", diff["visible"], diff)
            # إعادة تصدير: كاش تركيب يصيب
            t = time.time()
            r2 = subprocess.run(cmd, capture_output=True, text=True)
            s2 = json.loads(r2.stdout)
            hit = ((s2.get("overlay_graph") or {}).get("render")
                   or {}).get("composition_cache_hit")
            check("إعادة تصدير متراكب تصيب كاش التركيب",
                  bool(hit) and r2.returncode == 0,
                  f"hit={hit} {round(time.time() - t, 2)}s")
            RESULTS["export_overlap"] = {
                "seconds_first": elapsed, "summary_overlay": ov_info,
                "proof": summary.get("proof")}
        else:
            RESULTS["export_sequential"] = {
                "seconds": elapsed, "proof": summary.get("proof")}

    passed = sum(c["ok"] for c in RESULTS["checks"])
    RESULTS["passed"] = passed
    RESULTS["total"] = len(RESULTS["checks"])
    with open(os.path.join(HERE, "نتائج-اختبارات-وقياس.json"), "w",
              encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n{passed}/{len(RESULTS['checks'])} ناجحة")
    print(json.dumps(RESULTS["benchmark"], ensure_ascii=False, indent=2))
    return 0 if passed == len(RESULTS["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
