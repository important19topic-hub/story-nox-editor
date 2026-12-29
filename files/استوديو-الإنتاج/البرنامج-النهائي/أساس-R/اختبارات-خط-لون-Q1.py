#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات خط-لون-Q1 على مقاطع موسومة مولّدة محليًا (709/601/2020-PQ/بلا وسوم).
تشغيل: python3 اختبارات-خط-لون-Q1.py"""
import importlib.util
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("q1", os.path.join(HERE, "خط-لون-Q1.py"))
q1 = importlib.util.module_from_spec(spec)
sys.modules["q1"] = q1
spec.loader.exec_module(q1)

results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(f"{'✓' if cond else '✗'} {name} {detail}")


def make(path, vf, tags, pix="yuv420p", audio_rate=44100):
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=1",
           "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate={audio_rate}:duration=1",
           "-vf", vf, "-c:v", "libx264", "-crf", "18", "-pix_fmt", pix]
    cmd += tags + ["-c:a", "aac", "-shortest", path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


with tempfile.TemporaryDirectory() as td:
    # 1) Rec.709 موسوم: خطة بلا فلتر تحويل، ناتج موسوم 709/tv، مقاس مطابق، صوت 48k
    src = os.path.join(td, "709.mp4")
    make(src, "format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
         ["-color_primaries", "bt709", "-color_trc", "bt709",
          "-colorspace", "bt709", "-color_range", "tv"])
    meta = q1.probe_color(src)
    plan = q1.plan_export(meta, "youtube")
    check("709 يُصنف من الوسوم", plan["classification"]["kind"] == "rec709"
          and plan["classification"]["basis"] == "tags", str(plan["classification"]))
    check("709 لا تحويل لون، وسم setparams فقط", "colorspace=" not in plan["video_filter"].split("setparams")[0] and "setparams" in plan["video_filter"], plan["video_filter"])
    out = os.path.join(td, "709-out.mp4")
    q1.apply_plan(src, out, plan)
    cmp_ = q1.compare_source_export(src, out, "youtube")
    check("709 ناتج: مقاس/وسوم/48k", cmp_["pass"], str(cmp_["checks"]))
    check("709 PSNR محسوب", cmp_["metrics"]["psnr"] is not None, str(cmp_["metrics"]))

    # 2) Rec.601 موسوم: فلتر colorspace صريح المدخل، ناتج 709
    src601 = os.path.join(td, "601.mp4")
    make(src601, "format=yuv420p,setparams=range=limited:color_primaries=bt470bg:color_trc=bt470bg:colorspace=bt470bg",
         ["-color_primaries", "bt470bg", "-color_trc", "bt470bg",
          "-colorspace", "bt470bg", "-color_range", "tv"])
    plan601 = q1.plan_export(q1.probe_color(src601), "tiktok")
    check("601 يُصنف ويُحوَّل صراحة", plan601["classification"]["kind"] == "rec601"
          and "iall=bt601-6-625" in (plan601["video_filter"] or ""),
          str(plan601["video_filter"]))
    out601 = os.path.join(td, "601-out.mp4")
    q1.apply_plan(src601, out601, plan601)
    d = q1.probe_color(out601)
    check("601 ناتج موسوم bt709/tv", (d["color_space"], d["color_range"]) == ("bt709", "tv"),
          str({k: d[k] for k in ("color_space", "color_transfer", "color_range")}))

    # 3) HDR PQ (2020/smpte2084/10-bit): tonemap معلن، ناتج SDR 709
    srchdr = os.path.join(td, "hdr.mp4")
    make(srchdr, "format=yuv420p10le,setparams=range=limited:color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc",
         ["-color_primaries", "bt2020", "-color_trc", "smpte2084",
          "-colorspace", "bt2020nc", "-color_range", "tv"], pix="yuv420p10le")
    planhdr = q1.plan_export(q1.probe_color(srchdr), "youtube")
    check("HDR PQ يُصنف وtonemap معلن", planhdr["classification"]["kind"] == "hdr-pq"
          and "tonemap=hable" in (planhdr["video_filter"] or ""))
    outhdr = os.path.join(td, "hdr-out.mp4")
    q1.apply_plan(srchdr, outhdr, planhdr)
    d = q1.probe_color(outhdr)
    check("HDR ناتج SDR bt709", d["color_space"] == "bt709"
          and d["color_transfer"] == "bt709", str(d["color_transfer"]))
    check("أرشيف HDR محجوب لا مسطّح صامتًا",
          q1.plan_export(q1.probe_color(srchdr), "archive")["blocked"])

    # 4) بلا وسوم: محجوب بلا تصريح، مقبول بتصريح مسجل، مناقضة تصريح/وسوم محجوبة
    srcu = os.path.join(td, "untagged.mp4")
    make(srcu, "format=yuv420p", [])
    mu = q1.probe_color(srcu)
    # بعض المشفرات تكتب وسومًا افتراضية؛ إن حدث فالاختبار يتحقق من المنطق مباشرة
    fake = dict(mu, color_space="unknown", color_transfer="unknown",
                color_primaries="unknown", color_range="unknown")
    check("مجهول الوسوم محجوب (لا افتراض صامت)",
          q1.plan_export(fake, "youtube")["blocked"])
    declared = q1.plan_export(fake, "youtube", declared_source="rec709")
    check("تصريح صريح يفتح ويُسجَّل تحذيرًا", not declared["blocked"]
          and declared["classification"]["basis"] == "declared"
          and declared["warnings"])
    check("تصريح يناقض الوسوم محجوب",
          q1.plan_export(meta, "youtube", declared_source="rec601")["blocked"])
    check("log بلا LUT محجوب",
          q1.plan_export(fake, "youtube", declared_source="log")["blocked"])

    # 5) أرشيف SDR: ProRes + PCM24/48k ووسوم مصدر محفوظة
    plana = q1.plan_export(meta, "archive")
    outa = os.path.join(td, "arch.mov")
    q1.apply_plan(src, outa, plana)
    da = q1.probe_color(outa)
    check("أرشيف ProRes بوسوم 709 وصوت 48k",
          da["codec"] == "prores" and da["color_space"] == "bt709"
          and da["audio_rate"] == 48000, str(da["codec"]))

    # 6) سلم بت ريت ولا upscale: مقاس الناتج = المصدر دائمًا في الخطة
    check("لا upscale في أي خطة",
          all(q1.plan_export(m, t)["output_size"] == [m["width"], m["height"]]
              for m in (meta, fake) for t in ("youtube", "archive")
              if not q1.plan_export(m, t)["blocked"]))
    check("سلم 1080p30 = 8Mbps/CRF18", q1._ladder(1920, 1080, 30) == (8.0, 18))
    check("سلم 4K60 = 53Mbps", q1._ladder(3840, 2160, 60)[0] == 53.0)

print(f"\n{sum(results)}/{len(results)} ناجح")
sys.exit(0 if all(results) else 1)
