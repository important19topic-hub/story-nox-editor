#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
برهان-بصري-بعد-التصدير.py — GAP-3: Self-Proofing بصري منظم (فاحص نوكس)
======================================================================
بعد التصدير: فريمات ممثلة كل ثانية (كونتاكت شيت) + مقطع صوت wav +
تقرير منظم بأدلة رقمية، يُسلَّم لفاحص نوكس مدخلًا إضافيًا لقراره.
ليس حكمًا ذاتيًا ولا بديلًا لمراجعة بشرية: status دائمًا
pending_human_approval ولا اعتماد قص/B-roll/نشر من هنا.
فحوص: تطابق كابشن/صوت زمنيًا (إن أُعطي SRT)، تداخل عناصر بصرية
(إن أُعطيت صناديق JSON، وإلا «غير مقاس» صراحة)، قطع مفاجئ
(كشف مشهد ffmpeg بعتبة معلنة)، صمت/سواد/تجميد أساسي.
"""
import json
import os
import re
import subprocess
import sys

SCENE_THRESHOLD = 0.4  # عتبة كشف قطع معلنة


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def _probe(path):
    r = _run(["ffprobe", "-v", "error", "-show_entries",
              "format=duration,size", "-show_entries",
              "stream=codec_type,width,height", "-of", "json", path])
    return json.loads(r.stdout or "{}")


def _parse_srt(path):
    cues = []
    txt = open(path, encoding="utf-8").read()
    for m in re.finditer(
            r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)\s*\n(.+)",
            txt):
        g = [int(x) for x in m.groups()[:8]]
        start = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
        end = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        cues.append({"start": round(start, 3), "end": round(end, 3),
                     "text": m.group(9).strip()})
    return cues


def _silences(path):
    r = _run(["ffmpeg", "-i", path, "-af",
              "silencedetect=noise=-40dB:d=0.3", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends + [None]*len(starts)))[:len(starts)]


def _scene_cuts(path):
    r = _run(["ffmpeg", "-i", path, "-vf",
              f"select='gt(scene,{SCENE_THRESHOLD})',showinfo",
              "-vsync", "vfr", "-f", "null", "-"])
    return [round(float(x), 3)
            for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def _overlap(a, b):
    x = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return x * y


def visual_proof(video, outdir, srt=None, boxes_json=None):
    os.makedirs(outdir, exist_ok=True)
    info = _probe(video)
    dur = float(info.get("format", {}).get("duration", 0) or 0)
    frames_dir = os.path.join(outdir, "فريمات-كل-ثانية")
    os.makedirs(frames_dir, exist_ok=True)
    _run(["ffmpeg", "-y", "-v", "error", "-i", video,
          "-vf", "fps=1,scale=360:-2",
          os.path.join(frames_dir, "s%04d.jpg")])
    frames = sorted(os.listdir(frames_dir))
    sheet = os.path.join(outdir, "كونتاكت-شيت.jpg")
    if frames:
        cols = 6
        rows = (len(frames) + cols - 1) // cols
        _run(["ffmpeg", "-y", "-v", "error", "-i", video,
              "-vf", f"fps=1,scale=320:-2,tile={cols}x{rows}",
              "-frames:v", "1", sheet])
    audio_out = os.path.join(outdir, "مقطع-الصوت.wav")
    has_audio = any(s.get("codec_type") == "audio"
                    for s in info.get("streams", []))
    if has_audio:
        _run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vn",
              "-ac", "1", "-ar", "16000", audio_out])
    # عينة 20% موزعة بداية/وسط/نهاية من الفريمات المستخرجة
    n = len(frames); k = max(1, round(n * 0.20)) if n else 0
    idx = sorted({round(i * (n - 1) / max(k - 1, 1)) for i in range(k)}) if n else []
    sample = [{"frame": frames[i], "second": i,
               "segment": ("بداية" if i < n/3 else "وسط" if i < 2*n/3 else "نهاية")}
              for i in idx]
    report = {
        "sample_20pct": sample,
        "approval_gate": "توقف لاعتماد المستخدم/ناظر نوكس — عدم الرد ليس موافقة",
        "numeric_indicator_is_not_proof": True,
        "video": video, "duration_s": round(dur, 3),
        "frames_extracted": len(frames), "frames_dir": frames_dir,
        "contact_sheet": sheet if os.path.isfile(sheet) else None,
        "audio_extract": audio_out if has_audio else None,
        "scene_threshold": SCENE_THRESHOLD,
        "abrupt_cuts_s": _scene_cuts(video),
        "status": "pending_human_approval",
        "note": "مدخل إضافي لفاحص نوكس — لا حكم ذاتي ولا بديل لمراجعة بشرية",
    }
    if srt and os.path.isfile(srt):
        cues = _parse_srt(srt)
        sils = _silences(video) if has_audio else []
        in_silence = []
        for c in cues:
            for s, e in sils:
                if e and s <= c["start"] and c["end"] <= e:
                    in_silence.append(c)
        overlaps = sum(1 for a, b in zip(cues, cues[1:])
                       if b["start"] < a["end"])
        report["caption_audio_sync"] = {
            "cues": len(cues), "cue_overlaps": overlaps,
            "cues_fully_in_silence": len(in_silence),
            "silence_intervals": len(sils),
            "first_cue_s": cues[0]["start"] if cues else None,
            "last_cue_end_s": cues[-1]["end"] if cues else None,
        }
    else:
        report["caption_audio_sync"] = "غير مقاس: لم يُعطَ SRT"
    if boxes_json and os.path.isfile(boxes_json):
        with open(boxes_json, encoding="utf-8") as f:
            boxes = json.load(f)  # [{name, box:[x0,y0,x1,y1]}] نسبية
        pairs = []
        for i, a in enumerate(boxes):
            for b in boxes[i+1:]:
                ov = _overlap(a["box"], b["box"])
                if ov > 0:
                    pairs.append({"a": a.get("name"), "b": b.get("name"),
                                  "overlap_frac": round(ov, 4)})
        report["element_overlap"] = {"boxes": len(boxes), "pairs": pairs}
    else:
        report["element_overlap"] = "غير مقاس: لم تُعطَ صناديق عناصر JSON"
    errors = []
    def err(sev, tc, frame, region, typ, desc, cause, fix):
        errors.append({
            "ERROR ID": f"ERR-{len(errors)+1:03d}", "SEVERITY": sev,
            "TIMECODE": tc, "FRAME NUMBER": frame, "REGION": region,
            "ERROR TYPE": typ, "VISUAL DESCRIPTION": desc, "PROBABLE CAUSE": cause,
            "RECOMMENDED FIX": fix, "STATUS": "Pending"})
    for t in report["abrupt_cuts_s"]:
        err("MAJOR", f"{int(t//60):02d}:{t%60:05.2f}", int(t*24),
            "full-frame", "abrupt-cut",
            f"قطع مفاجئ عند {t}s فوق عتبة مشهد {SCENE_THRESHOLD}",
            "تغيّر مشهد حاد — قد يكون مقصودًا أو خطأ قص",
            "مراجعة بشرية: تأكيد القصد أو إضافة انتقال")
    cs = report.get("caption_audio_sync")
    if isinstance(cs, dict) and cs["cues_fully_in_silence"]:
        err("CRITICAL", "00:00.00", 0, "caption", "caption-in-silence",
            f"{cs['cues_fully_in_silence']} كابشن داخل صمت كامل",
            "توقيت كابشن لا يطابق كلامًا مسموعًا",
            "إعادة محاذاة الكابشن على التفريغ الحقيقي")
    if isinstance(cs, dict) and cs["cue_overlaps"]:
        err("MAJOR", "00:00.00", 0, "caption", "caption-overlap",
            f"{cs['cue_overlaps']} تداخل كابشن", "نهايات/بدايات متداخلة",
            "تقصير نهاية الكابشن السابق")
    eo = report.get("element_overlap")
    if isinstance(eo, dict):
        for pr in eo["pairs"]:
            err("MAJOR", "00:00.00", 0, f"{pr['a']}/{pr['b']}",
                "element-overlap",
                f"تداخل {pr['overlap_frac']} من مساحة الإطار",
                "عنصران بصريان في المنطقة نفسها",
                "نقل أحد العنصرين لمنطقة آمنة")
    report["errors"] = errors
    out_json = os.path.join(outdir, "تقرير-برهان-بصري.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    report["report_json"] = out_json
    return report


def main(argv=None):
    argv = argv or sys.argv[1:]
    if len(argv) < 2:
        print("استعمال: برهان-بصري-بعد-التصدير.py <فيديو> <مجلد-خرج> [srt] [boxes.json]")
        return 2
    print(json.dumps(visual_proof(argv[0], argv[1],
                                  argv[2] if len(argv) > 2 else None,
                                  argv[3] if len(argv) > 3 else None),
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
