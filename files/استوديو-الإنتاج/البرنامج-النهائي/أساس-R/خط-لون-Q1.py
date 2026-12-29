#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
خط-لون-Q1.py — وحدة معزولة لسدّ فجوة Q1 في مكتبة البرومبتات:
«Correct color pipeline: ingest in source color space (Rec.709 / Rec.2020 /
log), process through one defined pipeline, export in the target platform's
expected space — never a silent clip or color shift.»

قبل هذه الوحدة: grep على استوديو-الإنتاج كله (خارج الأرشيف/المرشحين) عن
rec709|bt709|color_primaries|colorspace|color_trc = صفر ملفات؛ التصدير في
برنامج.py يضع -pix_fmt yuv420p فقط بلا وسوم لون ولا تحويل، فيرث الناتج
تفسير المنصة الافتراضي — إزاحة لون صامتة محتملة خصوصًا من 601/2020/HDR.

ما تفعله الوحدة (بلا لمس برنامج.py؛ الدمج قرار لاحق صريح):
1. probe_color: قراءة وسوم اللون الفعلية من ffprobe (space/transfer/
   primaries/range/pix_fmt) + مقاس/fps/صوت.
2. classify: تصنيف المصدر rec709-sdr / rec601-sdr / rec2020-sdr /
   hdr-pq / hdr-hlg / unknown. المجهول (بلا وسوم أو log غير معلن) يُحجب:
   لا افتراض صامت. يُقبل فقط بتصريح declared_source صريح يُسجَّل في الخطة.
3. plan_export: خطة واحدة معرّفة لكل هدف:
   - youtube/shorts/tiktok: Rec.709 limited، libx264 High، سلم maxrate
     حسب المقاس/fps، صوت AAC 48kHz ستيريو، مقاس المصدر كما هو (لا upscale).
   - archive: ProRes 422 HQ (prores_ks profile 3) + PCM 24-bit/48kHz،
     بلا تحويل لون إن كان المصدر SDR موسومًا (وسومه تُحفظ صراحة)،
     وHDR يُحجب للأرشيف هنا (يحتاج قرار حفظ HDR منفصلًا).
   - تحويل SDR مختلف (601/2020) بـcolorspace filter صريح المدخل/المخرج.
   - HDR PQ/HLG إلى SDR بـzscale+tonemap hable (سلسلة معلنة).
   - full range إلى limited بتحويل صريح لا قصّ صامت.
4. apply_plan: تنفيذ ffmpeg واحد (ترميز نهائي مرة واحدة من المصدر مباشرة)
   ووسم الناتج صراحة (-color_primaries/-color_trc/-colorspace/-color_range).
5. compare_source_export: برهان جنبًا لجنب رقمي — تطابق مقاس، وسوم ناتج
   = الهدف، PSNR/SSIM من ffmpeg (للمصدر SDR نفسه الفضاء)، ومعدل صوت.

حدود صريحة: log حقيقي (S-Log/V-Log) لا يُكشف من الوسوم غالبًا؛ إن صرّح
به المستخدم declared_source='log' تُحجب الخطة حتى يقدَّم LUT (لا تحويل
تخميني). لا حكم بصري بشري هنا؛ PSNR/SSIM برهان رقمي لا بديل مشاهدة.
"""
from __future__ import annotations

import json
import os
import re
import subprocess

# ثوابت مسماة قابلة للضبط (Q3/Q7: لا أرقام سحرية مدفونة)
TARGETS = {
    "youtube": {"space": "bt709", "transfer": "bt709", "primaries": "bt709",
                "range": "tv", "codec": "libx264", "profile": "high",
                "audio_codec": "aac", "audio_rate": 48000, "audio_bitrate": "192k"},
    "shorts": {"space": "bt709", "transfer": "bt709", "primaries": "bt709",
               "range": "tv", "codec": "libx264", "profile": "high",
               "audio_codec": "aac", "audio_rate": 48000, "audio_bitrate": "192k"},
    "tiktok": {"space": "bt709", "transfer": "bt709", "primaries": "bt709",
               "range": "tv", "codec": "libx264", "profile": "high",
               "audio_codec": "aac", "audio_rate": 48000, "audio_bitrate": "192k"},
    "archive": {"space": None, "transfer": None, "primaries": None,
                "range": None, "codec": "prores_ks", "profile": "3",
                "audio_codec": "pcm_s24le", "audio_rate": 48000,
                "audio_bitrate": None},
}
# سلم بت ريت (maxrate Mbps) حسب عدد البكسلات وfps>30 — سقف لا هدف إجباري،
# مع CRF جودة ثابتة؛ القيم بمرتبة توصيات يوتيوب المعلنة تقريبًا.
BITRATE_LADDER = [  # (max_pixels, maxrate<=30fps, maxrate>30fps, crf)
    (854 * 480, 2.5, 4.0, 20),
    (1280 * 720, 5.0, 7.5, 19),
    (1920 * 1080, 8.0, 12.0, 18),
    (2560 * 1440, 16.0, 24.0, 17),
    (3840 * 2160, 35.0, 53.0, 17),
]
DECLARED_SOURCES = {"rec709", "rec601", "rec2020-sdr", "hdr-pq", "hdr-hlg", "log"}


def probe_color(path: str) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,"
         "color_space,color_transfer,color_primaries,color_range,"
         "sample_rate,channels,bits_per_raw_sample",
         "-of", "json", path], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"ffprobe فشل على {path}: {r.stderr.strip()[:200]}")
    streams = json.loads(r.stdout).get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not v:
        raise ValueError("لا مسار فيديو")
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    num, _, den = (v.get("r_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den) if den and float(den) else 0.0
    return {
        "path": os.path.abspath(path), "codec": v.get("codec_name"),
        "width": int(v["width"]), "height": int(v["height"]),
        "fps": round(fps, 3), "pix_fmt": v.get("pix_fmt"),
        "color_space": v.get("color_space") or "unknown",
        "color_transfer": v.get("color_transfer") or "unknown",
        "color_primaries": v.get("color_primaries") or "unknown",
        "color_range": v.get("color_range") or "unknown",
        "audio_rate": int(a["sample_rate"]) if a and a.get("sample_rate") else None,
        "audio_channels": int(a["channels"]) if a and a.get("channels") else None,
    }


def classify(meta: dict, declared_source: str | None = None) -> dict:
    """تصنيف المصدر. المجهول لا يُخمَّن: يحتاج تصريحًا صريحًا مسجلًا."""
    if declared_source is not None and declared_source not in DECLARED_SOURCES:
        raise ValueError(f"declared_source غير معروف: {declared_source!r} "
                         f"(المسموح: {sorted(DECLARED_SOURCES)})")
    sp, tr, pr = meta["color_space"], meta["color_transfer"], meta["color_primaries"]
    tagged = None
    if tr == "smpte2084":
        tagged = "hdr-pq"
    elif tr == "arib-std-b67":
        tagged = "hdr-hlg"
    elif sp == "bt709" and pr in ("bt709", "unknown"):
        tagged = "rec709"
    elif sp in ("bt470bg", "smpte170m") or pr in ("bt470bg", "smpte170m", "bt470m"):
        tagged = "rec601"
    elif sp in ("bt2020nc", "bt2020c") or pr == "bt2020":
        tagged = "rec2020-sdr"
    if tagged and declared_source and tagged != declared_source:
        return {"kind": tagged, "basis": "tags", "blocked": True,
                "reason": f"تصريح المستخدم ({declared_source}) يناقض وسوم الملف "
                          f"({tagged}: {sp}/{tr}/{pr}) — لا اختيار صامت"}
    if tagged:
        return {"kind": tagged, "basis": "tags", "blocked": False, "reason": None}
    if declared_source:
        return {"kind": declared_source, "basis": "declared", "blocked": False,
                "reason": None}
    return {"kind": "unknown", "basis": "none", "blocked": True,
            "reason": f"وسوم لون غائبة/غير حاسمة ({sp}/{tr}/{pr}) — "
                      "صرّح بـdeclared_source صراحة؛ لا افتراض Rec.709 صامت"}


def _ladder(width: int, height: int, fps: float) -> tuple[float, int]:
    px = width * height
    for max_px, lo, hi, crf in BITRATE_LADDER:
        if px <= max_px:
            return (hi if fps > 30 else lo), crf
    return BITRATE_LADDER[-1][2 if fps > 30 else 1], BITRATE_LADDER[-1][3]


def _sdr_filter(kind: str, color_range: str) -> str | None:
    """فلتر تحويل SDR→Rec.709 limited، أو None إن كان مطابقًا أصلًا."""
    irange = "pc" if color_range == "pc" else "tv"
    if kind == "rec709":
        if irange == "tv":
            return None
        return ("colorspace=all=bt709:range=tv:iall=bt709:irange=pc"
                ":format=yuv420p:dither=fsb")
    iall = {"rec601": "bt601-6-625", "rec2020-sdr": "bt2020"}[kind]
    return (f"colorspace=all=bt709:range=tv:iall={iall}:irange={irange}"
            ":format=yuv420p:dither=fsb:clipgamut=rgb")


def _hdr_filter() -> str:
    return ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
            "tonemap=tonemap=hable:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def plan_export(meta: dict, target: str = "youtube",
                declared_source: str | None = None,
                lut_path: str | None = None) -> dict:
    if target not in TARGETS:
        raise ValueError(f"هدف غير معروف: {target!r} (المسموح: {sorted(TARGETS)})")
    cls = classify(meta, declared_source)
    plan = {"target": target, "source": {k: meta[k] for k in
            ("width", "height", "fps", "pix_fmt", "color_space",
             "color_transfer", "color_primaries", "color_range",
             "audio_rate", "audio_channels")},
            "classification": cls, "blocked": cls["blocked"],
            "block_reason": cls["reason"], "warnings": [],
            "output_size": [meta["width"], meta["height"]],  # لا upscale أبدًا
            "video_filter": None, "encoder_args": [], "audio_args": [],
            "color_tags_args": []}
    if cls["blocked"]:
        return plan
    kind = cls["kind"]
    if kind == "log" and not lut_path:
        plan.update(blocked=True, block_reason=(
            "مصدر log معلن بلا LUT: التحويل التخميني ممنوع — قدّم lut_path"))
        return plan
    if cls["basis"] == "declared":
        plan["warnings"].append(
            f"التصنيف ({kind}) بتصريح المستخدم لا بوسوم الملف — مسجل في الخطة")
    t = TARGETS[target]
    if target == "archive":
        if kind in ("hdr-pq", "hdr-hlg"):
            plan.update(blocked=True, block_reason=(
                "أرشيف HDR يحتاج قرار حفظ HDR (10-bit/وسوم PQ-HLG) منفصلًا؛ "
                "هذه الوحدة لا تسطّحه SDR صامتًا"))
            return plan
        # حفظ فضاء المصدر كما هو مع وسم صريح؛ range كما هو
        tags = {"rec709": ("bt709", "bt709", "bt709"),
                "rec601": ("smpte170m", "smpte170m", "smpte170m"),
                "rec2020-sdr": ("bt2020", "bt2020-10", "bt2020nc")}[kind] \
            if kind != "log" else ("bt709", "bt709", "bt709")
        # وسم صريح بـsetparams: أعلام المشفر وحدها لا تكتب primaries/trc
        # في ffmpeg هذا (قيس: تبقى unknown) — الوسم جزء من الفلتر دائمًا.
        rng = "full" if meta["color_range"] == "pc" else "limited"
        tagf = (f"setparams=range={rng}:color_primaries={tags[0]}"
                f":color_trc={tags[1]}:colorspace={tags[2]}")
        if kind == "log":
            plan["video_filter"] = f"lut3d=file='{lut_path}',format=yuv422p10le,{tagf}"
        else:
            plan["video_filter"] = f"format=yuv422p10le,{tagf}"
        plan["color_tags_args"] = ["-color_primaries", tags[0],
                                   "-color_trc", tags[1],
                                   "-colorspace", tags[2],
                                   "-color_range", meta["color_range"]
                                   if meta["color_range"] in ("tv", "pc") else "tv"]
        plan["encoder_args"] = ["-c:v", "prores_ks", "-profile:v", "3",
                                "-vendor", "apl0"]
        plan["audio_args"] = ["-c:a", "pcm_s24le", "-ar", "48000", "-ac", "2"]
        return plan
    # أهداف منصة SDR Rec.709
    if kind == "log":
        plan["video_filter"] = (f"lut3d=file='{lut_path}',"
                                "colorspace=all=bt709:range=tv:format=yuv420p")
    elif kind in ("hdr-pq", "hdr-hlg"):
        plan["video_filter"] = _hdr_filter()
        plan["warnings"].append("HDR→SDR بـtonemap hable معلن؛ مراجعة بصرية بشرية لازمة")
    else:
        plan["video_filter"] = _sdr_filter(kind, meta["color_range"])
    tagf = ("setparams=range=limited:color_primaries=bt709"
            ":color_trc=bt709:colorspace=bt709")
    plan["video_filter"] = (f"{plan['video_filter']},{tagf}"
                            if plan["video_filter"]
                            else f"format=yuv420p,{tagf}")
    maxrate, crf = _ladder(meta["width"], meta["height"], meta["fps"])
    plan["encoder_args"] = ["-c:v", "libx264", "-profile:v", "high",
                            "-preset", "medium", "-crf", str(crf),
                            "-maxrate", f"{maxrate}M",
                            "-bufsize", f"{maxrate * 2}M",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    plan["audio_args"] = ["-c:a", "aac", "-b:a", t["audio_bitrate"],
                          "-ar", "48000", "-ac", "2"]
    plan["color_tags_args"] = ["-color_primaries", "bt709", "-color_trc", "bt709",
                               "-colorspace", "bt709", "-color_range", "tv"]
    if meta["audio_rate"] and meta["audio_rate"] != 48000:
        plan["warnings"].append(
            f"صوت المصدر {meta['audio_rate']}Hz يُعاد أخذه مرة واحدة إلى 48000 "
            "في الترميز النهائي (لا سلسلة إعادة أخذ)")
    return plan


def apply_plan(src: str, dst: str, plan: dict) -> dict:
    """ترميز نهائي واحد مباشرة من المصدر (لا جيل وسيط خاسر)."""
    if plan["blocked"]:
        raise ValueError(f"خطة محجوبة: {plan['block_reason']}")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src]
    if plan["video_filter"]:
        cmd += ["-vf", plan["video_filter"]]
    cmd += plan["encoder_args"] + plan["color_tags_args"] + plan["audio_args"]
    cmd += [dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg فشل: {r.stderr.strip()[:400]}")
    return {"output": os.path.abspath(dst), "command": cmd,
            "probe": probe_color(dst)}


def compare_source_export(src: str, dst: str, target: str = "youtube") -> dict:
    """برهان Q1 الرقمي: مقاس مطابق، وسوم = الهدف، PSNR/SSIM، معدل صوت."""
    s, d = probe_color(src), probe_color(dst)
    t = TARGETS[target]
    checks = {
        "same_resolution": [s["width"], s["height"]] == [d["width"], d["height"]],
        "no_upscale": d["width"] <= s["width"] and d["height"] <= s["height"],
        "audio_48k": d["audio_rate"] in (48000, None),
    }
    if t["space"]:
        checks["color_tags_match_target"] = (
            d["color_space"] == t["space"] and d["color_transfer"] == t["transfer"]
            and d["color_primaries"] == t["primaries"]
            and d["color_range"] == t["range"])
    # PSNR/SSIM صالحان كمقارنة جيل فقط إن كان الفضاء واحدًا؛ يُحسبان دائمًا
    # ويُفسَّران في التقرير لا كحكم مطلق عند اختلاف الفضاء.
    metrics = {}
    for name in ("psnr", "ssim"):
        r = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", dst, "-i", src,
             "-lavfi", f"[0:v][1:v]{name}", "-f", "null", "-"],
            capture_output=True, text=True)
        m = re.search(rf"{name.upper()}.*?(?:average|All):([0-9.]+|inf)",
                      r.stderr, re.I)
        metrics[name] = m.group(1) if m else None
    return {"source": s, "export": d, "checks": checks, "metrics": metrics,
            "pass": all(checks.values())}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="خطة/تنفيذ خط لون Q1")
    ap.add_argument("src")
    ap.add_argument("--target", default="youtube", choices=sorted(TARGETS))
    ap.add_argument("--declared-source", choices=sorted(DECLARED_SOURCES))
    ap.add_argument("--lut")
    ap.add_argument("--out", help="إن أُعطي نُفّذ الترميز وقورن")
    a = ap.parse_args()
    meta = probe_color(a.src)
    plan = plan_export(meta, a.target, a.declared_source, a.lut)
    print(json.dumps(plan, ensure_ascii=False, indent=1))
    if a.out and not plan["blocked"]:
        print(json.dumps(apply_plan(a.src, a.out, plan),
                         ensure_ascii=False, indent=1, default=str))
        print(json.dumps(compare_source_export(a.src, a.out, a.target),
                         ensure_ascii=False, indent=1, default=str))
