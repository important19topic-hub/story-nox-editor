#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات دمج خط لون Q1 في مسار تصدير برنامج.py فعليًا.

مشاريع صغيرة مولدة محليًا (709 موسوم/مجهول/log/601/HDR/مختلط/
upscale/تراكب مباشر): حجب المجهول وlog بلا LUT برسالة واضحة،
تصريح صريح يفتح ويُسجل، تحويل ووسم setparams لناتج bt709/tv،
سلم maxrate، لا upscale، صوت 48k، و709 السليم بلا تمريرة إضافية.
التشغيل: python3 اختبارات-دمج-خط-لون-Q1.py"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "final_program_q1", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_q1"] = prog
spec.loader.exec_module(prog)
q1 = prog.q1_color_mod()

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def make_src(path, vf, tags, pix="yuv420p", audio_rate=44100):
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=1",
           "-f", "lavfi", "-i",
           f"sine=frequency=440:sample_rate={audio_rate}:duration=1",
           "-vf", vf, "-c:v", "libx264", "-crf", "18", "-pix_fmt", pix]
    cmd += tags + ["-c:a", "aac", "-shortest", path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


TAGS709 = ["-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-color_range", "tv"]
VF709 = ("format=yuv420p,setparams=range=limited:color_primaries=bt709"
         ":color_trc=bt709:colorspace=bt709")


def project(path, clips, width=320, height=240, export=None, house=None):
    tracks = [{"id": "رئيسي", "kind": "video", "z_order": 0,
               "muted": False, "hidden": False, "clips": clips},
              {"id": "كابشن", "kind": "caption", "z_order": 20,
               "muted": False, "hidden": False, "clips": [
                   {"id": "ك1", "kind": "text", "source": "",
                    "timeline_start": 0.1, "source_in": 0.0,
                    "source_out": None, "duration": 0.8,
                    "text": "لا تفتح", "opacity": 1.0,
                    "gain_db": 0.0, "scale": 1.0}]}]
    data = {"schema": "story-nox-unified/2", "name": "اختبار-Q1",
            "timeline": {"width": width, "height": height, "fps": 25,
                         "tracks": tracks},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": export or {"targets": ["draft"]}, "notes": [],
            "broll": [], "house_spec": house or {},
            "edit_requests": [], "approvals": {}, "provenance": {}}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return path


def vclip(cid, source, start=0.0, dur=1.0, kind="video"):
    return {"id": cid, "kind": kind, "source": source,
            "timeline_start": start, "source_in": 0.0,
            "source_out": dur if kind == "video" else None,
            "duration": dur, "text": "", "opacity": 1.0,
            "gain_db": 0.0, "scale": 1.0}


def tags_of(path):
    m = q1.probe_color(path)
    return (m["color_space"], m["color_transfer"],
            m["color_primaries"], m["color_range"], m["audio_rate"],
            m["width"], m["height"])


def main():
    td = tempfile.mkdtemp(prefix="q1-دمج-")
    try:
        # سلم بت ريت/وسوم في وسائط الترميز النهائي
        args = prog._q1_encoder_args(1920, 1080, 30, "medium", 18)
        check("سلم 1080p30: maxrate 8M وHigh ووسوم 709",
              "8.0M" in args and "high" in args
              and args[-8:] == prog.Q1_COLOR_TAGS, str(args))

        # 1) 709 موسوم سليم: بلا تمريرة Q1 إضافية، ناتج موسوم وصوت 48k
        src = os.path.join(td, "709.mp4")
        make_src(src, VF709, TAGS709)
        proj = project(os.path.join(td, "p709.json"), [vclip("v1", src)])
        out = os.path.join(td, "out709")
        r = prog.run_project_file(proj, out, td)
        check("709 متسلسل: نجاح وتصنيف tags",
              r["ok"] and r["q1_color"]["kinds"] == ["rec709"]
              and r["q1_color"]["sources"][0]["basis"] == "tags",
              str(r.get("q1_color")))
        check("709 سليم: لا تمريرة إضافية على النهائي",
              r["q1_color"]["finalize"]["final"]["applied"] is False,
              str(r["q1_color"]["finalize"]))
        check("709 ناتج bt709/tv وصوت 48k ومقاس المصدر",
              tags_of(r["final"]) == ("bt709", "bt709", "bt709", "tv",
                                      48000, 320, 240),
              str(tags_of(r["final"])))

        # 2) مجهول الوسوم: محجوب بلا تصريح، مقبول بتصريح مسجل
        srcu = os.path.join(td, "untagged.mp4")
        make_src(srcu, "format=yuv420p", [])
        proju = project(os.path.join(td, "pu.json"), [vclip("v1", srcu)])
        try:
            prog.run_project_file(proju, os.path.join(td, "outu"), td)
            blocked = ""
        except ValueError as e:
            blocked = str(e)
        check("مجهول الوسوم محجوب برسالة Q1 واضحة وطريق التصريح",
              "Q1 حجب التصدير" in blocked
              and "--color-declared-source" in blocked
              and "لا افتراض" in blocked, blocked[:200])
        r = prog.run_project_file(
            proju, os.path.join(td, "outu2"), td,
            color_declared_source="rec709")
        check("تصريح rec709 صريح: نجاح وbasis=declared وناتج موسوم",
              r["ok"] and r["q1_color"]["sources"][0]["basis"] == "declared"
              and tags_of(r["final"])[:5]
              == ("bt709", "bt709", "bt709", "tv", 48000),
              str(r["q1_color"]["sources"]))

        # 3) log معلن: بلا LUT محجوب، بـLUT هوية يمر ويُوسم
        try:
            prog.run_project_file(
                proju, os.path.join(td, "outlog"), td,
                color_declared_source="log")
            blocked = ""
        except ValueError as e:
            blocked = str(e)
        check("log بلا LUT محجوب برسالة واضحة",
              "log" in blocked and "LUT" in blocked, blocked[:200])
        lut = os.path.join(td, "identity.cube")
        with open(lut, "w", encoding="utf-8") as f:
            f.write('TITLE "identity"\nLUT_3D_SIZE 2\n'
                    "0 0 0\n1 0 0\n0 1 0\n1 1 0\n"
                    "0 0 1\n1 0 1\n0 1 1\n1 1 1\n")
        r = prog.run_project_file(
            proju, os.path.join(td, "outlog2"), td,
            color_declared_source="log", color_lut_path=lut)
        check("log مع LUT: نجاح وناتج bt709/tv",
              r["ok"] and tags_of(r["final"])[:4]
              == ("bt709", "bt709", "bt709", "tv"),
              str(tags_of(r["final"])))

        # 4) 601 موسوم: تحويل فعلي في التصدير وناتج 709
        src601 = os.path.join(td, "601.mp4")
        make_src(src601,
                 "format=yuv420p,setparams=range=limited"
                 ":color_primaries=bt470bg:color_trc=bt470bg"
                 ":colorspace=bt470bg",
                 ["-color_primaries", "bt470bg", "-color_trc", "bt470bg",
                  "-colorspace", "bt470bg", "-color_range", "tv"])
        proj601 = project(os.path.join(td, "p601.json"),
                          [vclip("v1", src601)])
        r = prog.run_project_file(proj601, os.path.join(td, "out601"), td)
        check("601: تصنيف وتحويل iall صريح في الخطة",
              r["q1_color"]["kinds"] == ["rec601"]
              and "iall=bt601-6-625" in
              (r["q1_color"]["sequential_conversion_filter"] or ""),
              str(r["q1_color"]))
        check("601 ناتج bt709/tv وصوت 48k بعد التحويل",
              tags_of(r["final"])[:5]
              == ("bt709", "bt709", "bt709", "tv", 48000),
              str(tags_of(r["final"])))

        # 5) HDR PQ: tonemap معلن وناتج SDR 709
        srchdr = os.path.join(td, "hdr.mp4")
        make_src(srchdr,
                 "format=yuv420p10le,setparams=range=limited"
                 ":color_primaries=bt2020:color_trc=smpte2084"
                 ":colorspace=bt2020nc",
                 ["-color_primaries", "bt2020", "-color_trc", "smpte2084",
                  "-colorspace", "bt2020nc", "-color_range", "tv"],
                 pix="yuv420p10le")
        projhdr = project(os.path.join(td, "phdr.json"),
                          [vclip("v1", srchdr)])
        r = prog.run_project_file(projhdr, os.path.join(td, "outhdr"), td)
        check("HDR PQ: تصنيف hdr-pq وناتج SDR bt709/tv",
              r["q1_color"]["kinds"] == ["hdr-pq"]
              and tags_of(r["final"])[:4]
              == ("bt709", "bt709", "bt709", "tv"),
              str(tags_of(r["final"])))

        # 6) لا upscale + مختلط فضاء متسلسل: حجب صريح
        projbig = project(os.path.join(td, "pbig.json"),
                          [vclip("v1", src)], width=640, height=480)
        try:
            prog.run_project_file(projbig, os.path.join(td, "outbig"), td)
            blocked = ""
        except ValueError as e:
            blocked = str(e)
        check("upscale محجوب صراحة", "لا upscale" in blocked,
              blocked[:200])
        projmix = project(os.path.join(td, "pmix.json"),
                          [vclip("v1", src, 0.0), vclip("v2", src601, 1.0)])
        try:
            prog.run_project_file(projmix, os.path.join(td, "outmix"), td)
            blocked = ""
        except ValueError as e:
            blocked = str(e)
        check("مختلط 709/601 متسلسل محجوب لا إزاحة صامتة",
              "مختلطة فضاء اللون" in blocked, blocked[:200])

        # 7) تراكب مباشر: قاعدة 601 + صورة متداخلة تُحوَّل لكل طبقة
        img = os.path.join(td, "card.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                        "-i", "color=c=red:s=80x80", "-frames:v", "1", img],
                       check=True, capture_output=True)
        projov = project(os.path.join(td, "pov.json"),
                         [vclip("v1", src601),
                          vclip("img", img, 0.2, 0.6, kind="image")])
        r = prog.run_project_file(projov, os.path.join(td, "outov"), td)
        check("تراكب مباشر 601: نجاح وناتج bt709/tv وصوت 48k",
              r["ok"] and tags_of(r["final"])[:5]
              == ("bt709", "bt709", "bt709", "tv", 48000),
              str(tags_of(r["final"])))
    finally:
        shutil.rmtree(td, ignore_errors=True)
    print(f"\nدمج خط لون Q1: {passed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
