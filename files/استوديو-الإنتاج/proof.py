#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
proof.py — وحدة فحص موحدة بعد كل تصدير (Story Nox، Linux، بالكود فقط)
=====================================================================
توحّد الفحوص المكررة سابقًا في برنامج-المونتاج.py ومحرر.py وحلول-العوائق.py
وتفريغ-وقص.py في مكان واحد، دون تعديل تلك الملفات.

الفحص:
 1) وجود الملف ومساراته (فيديو/صوت، مقاس، fps، مدة، حجم)
 2) فك ترميز كامل حتى النهاية (أي خطأ = fail) + كشف سواد وتجميد في نفس المرور
 3) قياس الصوت: LUFS متكامل + ذروة حقيقية dBTP (loudnorm print)
 4) كونتاكت شيت 12 فريمًا موزعة بالتساوي (مونتاج PIL، لا يعتمد على tile)
 5) حكم pass/fail صريح مع أسباب الفشل وتحذيرات منفصلة، وقراءة قواعد-متعلمة.json
    قراءة فقط (لا تُعدَّل أبدًا من هنا).
 6) جولة تالية ج: فترات السواد/التجميد/الصمت الصوتي كقوائم [بداية,نهاية] قابلة
    للتنفيذ (تغطية/قص)، إصلاح تجميد ممتد لنهاية الملف، فحص مواصفات متوقعة
    (مقاس/fps/مدة) عند الطلب، درجة رقمية من 10، وكونتاكت موسوم بالتوقيت.

الاستخدام:
  python3 proof.py فيديو.mp4                 # يكتب -proof.json و-كونتاكت.jpg بجانبه
  python3 proof.py فيديو.mp4 --outdir مجلد   # يكتب المخرجات في مجلد آخر
  python3 proof.py فيديو.mp4 --no-contact
  python3 proof.py فيديو.mp4 --expect 1080x1920 --fps 30 --dur 55:70
رمز الخروج: 0 = pass، 1 = fail، 2 = خطأ استخدام/ملف مفقود.
برمجيًا: from proof import proof; rep = proof(path, outdir=...)
"""
import argparse, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "قواعد-متعلمة.json")

# حدود الحكم (قابلة للتجاوز برمجيًا عبر thresholds=)
DEFAULT_THRESHOLDS = {
    "peak_max_dbtp": -1.0,        # فوقها fail: قاعدة «لا صوت صاخب»
    "peak_warn_dbtp": -1.5,
    "lufs_target": -16.0,         # هدف loudnorm المعتمد في البرنامج
    "lufs_warn_range": (-19.0, -13.0),
    "lufs_fail_above": -9.0,
    "lufs_silent_below": -50.0,   # تحتها يعدّ الصوت صامتًا = fail
    "black_fail_ratio": 0.50,     # نسبة زمن السواد من المدة
    "black_warn_ratio": 0.20,
    "freeze_warn_ratio": 0.40,    # تحذير فقط: مشهد ثابت قد يكون مقصودًا
    "min_duration": 0.5,
    "silence_warn_longest": 2.0,  # أطول صمت صوتي متصل (ث) فوقه تحذير
    "silence_fail_ratio": 0.60,   # نسبة الصمت من المدة فوقها fail
    "silence_db": -40,            # عتبة كشف الصمت الصوتي
}


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = _run(["ffprobe", "-v", "error", "-show_entries",
              "format=duration,size:stream=codec_type,codec_name,width,height,duration,"
              "r_frame_rate,sample_rate,channels", "-of", "json", path])
    if r.returncode != 0:
        return None
    return json.loads(r.stdout)


def load_rules():
    """قراءة فقط؛ غياب الملف لا يوقف الفحص."""
    try:
        with open(RULES_PATH, encoding="utf-8") as _json_file:
            return json.load(_json_file)
    except Exception:
        return {}


def _intervals(starts, ends, dur):
    """أزواج [بداية,نهاية]؛ بداية بلا نهاية = ممتدة لنهاية الملف."""
    out = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else dur
        if e > s:
            out.append([round(s, 2), round(min(e, dur), 2)])
    return out


def _decode_pass(path, dur=0.0, silence_db=-40):
    """فك ترميز كامل + blackdetect + freezedetect + silencedetect في مرور واحد."""
    r = _run(["ffmpeg", "-v", "info", "-i", path,
              "-vf", "blackdetect=d=0.5:pix_th=0.10,freezedetect=n=-60dB:d=2",
              "-af", f"silencedetect=noise={silence_db}dB:d=0.5",
              "-f", "null", "-"])
    err = r.stderr
    black_iv = [[round(float(a), 2), round(float(b), 2)] for a, b in
                re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)]
    freeze_iv = _intervals(
        [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", err)],
        [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", err)], dur)
    silence_iv = _intervals(
        [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)],
        [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)], dur)
    total = lambda iv: round(sum(e - s for s, e in iv), 2)
    errors = [ln for ln in err.splitlines()
              if re.search(r"(error|invalid|corrupt)", ln, re.I)
              and not re.search(r"(blackdetect|freezedetect|silencedetect)", ln)]
    return {"ok": r.returncode == 0, "black_s": total(black_iv),
            "freeze_s": total(freeze_iv), "silence_s": total(silence_iv),
            "black_intervals": black_iv, "freeze_intervals": freeze_iv,
            "silence_intervals": silence_iv,
            "longest_silence": round(max((e - s for s, e in silence_iv),
                                         default=0.0), 2),
            "errors": errors[:5]}


def _loudness(path):
    r = _run(["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
              "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    j = json.loads(m.group(0))
    def f(v):
        v = float(v)
        return None if v == float("-inf") else round(v, 2)
    return {"LUFS": f(j["input_i"]), "ذروة_dBTP": f(j["input_tp"]),
            "LRA": f(j.get("input_lra", "-inf"))}


def contact_sheet(path, out, dur, cols=4, rows=3, thumb_w=270):
    """12 فريمًا عند مراكز شرائح متساوية، مونتاج PIL.
    غياب PIL (بيئة asr-venv مثلًا) يعيد None فيتحول لتحذير، لا ينهار proof كله."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    n = cols * rows
    thumbs = []
    with tempfile.TemporaryDirectory() as td:
        for i in range(n):
            t = dur * (i + 0.5) / n
            fp = os.path.join(td, f"{i}.jpg")
            _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", path,
                  "-frames:v", "1", "-vf", f"scale={thumb_w}:-2,format=yuvj420p", fp])
            if os.path.exists(fp):
                im = Image.open(fp).convert("RGB")
                d = ImageDraw.Draw(im)  # وسم التوقيت لربط الملاحظة باللقطة
                label = f"{int(t // 60)}:{t % 60:05.2f}"
                d.rectangle([0, 0, 8 + 7 * len(label), 18], fill=(0, 0, 0))
                d.text((4, 3), label, fill=(255, 220, 120))
                thumbs.append(im)
    if not thumbs:
        return None
    th = max(t.height for t in thumbs)
    sheet = Image.new("RGB", (cols * thumb_w, rows * th), (10, 10, 10))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * thumb_w, (i // cols) * th))
    sheet.save(out, quality=85)
    return out


def measure_ebur128(path):
    """قياس EBU R128 بـpeak=true: LUFS متكامل وtrue peak فعلي، لا sample peak."""
    import re as _re
    r = _run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true",
              "-f", "null", "-"])
    txt = r.stderr or ""
    mi = _re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)
    mp = _re.findall(r"Peak:\s+(-?[\d.]+) dBFS", txt)
    if not mi or not mp:
        return None
    return {"LUFS": float(mi[-1]), "ذروة_dBTP": float(mp[-1])}


def _score(fails, warns, br, fr, sr, loud, th):
    """درجة صريحة من 10: خصم معلن لكل عيب، لا حكم ذوقي."""
    s, why = 10.0, []
    for f in fails:
        s -= 2.5; why.append(f"-2.5 فشل: {f}")
    for w in warns:
        s -= 0.5; why.append(f"-0.5 تحذير: {w}")
    for name, ratio, free in (("سواد", br, 0.05), ("تجميد", fr, 0.10),
                              ("صمت", sr, 0.10)):
        if ratio > free:
            cut = round(min(2.0, (ratio - free) * 4), 2)
            s -= cut; why.append(f"-{cut} نسبة {name} {ratio:.0%}")
    if loud and loud.get("LUFS") is not None:
        dev = abs(loud["LUFS"] - th["lufs_target"])
        if dev > 2:
            cut = round(min(1.5, (dev - 2) * 0.25), 2)
            s -= cut; why.append(f"-{cut} انحراف LUFS {dev:.1f} عن الهدف")
    return max(0.0, round(s, 1)), why


def proof(path, outdir=None, contact=True, thresholds=None, write=True,
          expect=None):
    """expect اختياري: {"width":1080,"height":1920,"fps":30,
    "dur_min":55,"dur_max":70} — مخالفتها fail صريح."""
    th = dict(DEFAULT_THRESHOLDS, **(thresholds or {}))
    path = os.path.abspath(path)
    base = os.path.splitext(os.path.basename(path))[0]
    od = os.path.abspath(outdir) if outdir else os.path.dirname(path)
    os.makedirs(od, exist_ok=True)
    fails, warns = [], []

    if not os.path.exists(path):
        rep = {"ملف": path, "verdict": "fail", "حكم": "فاشل",
               "أسباب_الفشل": ["الملف غير موجود"], "تحذيرات": []}
        return rep
    info = probe(path)
    if not info or "format" not in info:
        return {"ملف": path, "verdict": "fail", "حكم": "فاشل",
                "أسباب_الفشل": ["ffprobe لم يقرأ الملف"], "تحذيرات": []}

    dur = float(info["format"].get("duration", 0))
    streams = info.get("streams", [])
    v = next((s for s in streams if s["codec_type"] == "video"), None)
    a = next((s for s in streams if s["codec_type"] == "audio"), None)
    fps = None
    if v and "/" in str(v.get("r_frame_rate", "")):
        num, den = v["r_frame_rate"].split("/")
        fps = round(float(num) / float(den), 2) if float(den) else None

    if not v:
        fails.append("لا مسار فيديو")
    if not a:
        fails.append("لا مسار صوت")
    elif str(a.get("sample_rate")) not in ("48000", "44100"):
        warns.append(f"معدل عينة غير معتاد: {a.get('sample_rate')}Hz (المتوقع 48000)")
    if v and a and v.get("duration") and a.get("duration"):
        av_diff = abs(float(v["duration"]) - float(a["duration"]))
        if av_diff > 0.5:
            fails.append(f"عدم تزامن مدد المسارات: فيديو {v['duration']}ث "
                         f"مقابل صوت {a['duration']}ث")
        elif av_diff > 0.25:
            warns.append(f"فرق مدة فيديو/صوت {av_diff:.2f}ث")
    if dur < th["min_duration"]:
        fails.append(f"مدة قصيرة جدًا: {dur:.2f}ث")
    if expect:
        if v and expect.get("width") and (
                int(v.get("width", 0)) != expect["width"]
                or int(v.get("height", 0)) != expect.get("height")):
            fails.append(f"مقاس {v.get('width')}x{v.get('height')} "
                         f"لا يطابق المتوقع {expect['width']}x{expect.get('height')}")
        if expect.get("fps") and fps and abs(fps - expect["fps"]) > 0.6:
            fails.append(f"fps {fps} لا يطابق المتوقع {expect['fps']}")
        if expect.get("dur_min") is not None and dur < expect["dur_min"]:
            fails.append(f"مدة {dur:.2f}ث دون الحد المتوقع {expect['dur_min']}ث")
        if expect.get("dur_max") is not None and dur > expect["dur_max"]:
            fails.append(f"مدة {dur:.2f}ث فوق الحد المتوقع {expect['dur_max']}ث")

    dec = _decode_pass(path, dur, th["silence_db"]) if v else {
        "ok": False, "black_s": 0, "freeze_s": 0, "silence_s": 0,
        "black_intervals": [], "freeze_intervals": [], "silence_intervals": [],
        "longest_silence": 0, "errors": []}
    if not dec["ok"]:
        fails.append("فشل فك الترميز الكامل")
    if dec["errors"]:
        warns.append(f"رسائل خطأ أثناء الفك: {dec['errors'][:2]}")
    if dur > 0:
        br, fr = dec["black_s"] / dur, dec["freeze_s"] / dur
        if br > th["black_fail_ratio"]:
            fails.append(f"سواد {br:.0%} من المدة")
        elif br > th["black_warn_ratio"]:
            warns.append(f"سواد {br:.0%} من المدة")
        if fr > th["freeze_warn_ratio"]:
            warns.append(f"تجميد صورة {fr:.0%} من المدة (قد يكون مقصودًا)")
        sr = dec["silence_s"] / dur if a else 0.0
        if a and sr > th["silence_fail_ratio"]:
            fails.append(f"صمت صوتي {sr:.0%} من المدة")
        elif a and dec["longest_silence"] > th["silence_warn_longest"]:
            warns.append(f"أطول صمت متصل {dec['longest_silence']}ث "
                         f"(فترات: {dec['silence_intervals'][:4]})")
    else:
        br = fr = sr = 0.0

    loud = _loudness(path) if a else None
    if a:
        if not loud or loud["LUFS"] is None or loud["LUFS"] < th["lufs_silent_below"]:
            fails.append("الصوت صامت أو غير قابل للقياس")
        else:
            if loud["LUFS"] > th["lufs_fail_above"]:
                fails.append(f"علو مفرط {loud['LUFS']} LUFS")
            elif not (th["lufs_warn_range"][0] <= loud["LUFS"] <= th["lufs_warn_range"][1]):
                warns.append(f"LUFS {loud['LUFS']} خارج نطاق التحذير "
                             f"{th['lufs_warn_range']} (الهدف {th['lufs_target']})")
            if loud["ذروة_dBTP"] is not None:
                if loud["ذروة_dBTP"] > th["peak_max_dbtp"]:
                    fails.append(f"ذروة {loud['ذروة_dBTP']} dBTP فوق {th['peak_max_dbtp']}")
                elif loud["ذروة_dBTP"] > th["peak_warn_dbtp"]:
                    warns.append(f"ذروة قريبة من الحد: {loud['ذروة_dBTP']} dBTP")

    sheet = None
    if contact and v and dur > 0:
        sheet = contact_sheet(path, os.path.join(od, base + "-كونتاكت.jpg"), dur)
        if not sheet:
            warns.append("تعذر بناء الكونتاكت شيت")

    verdict = "fail" if fails else "pass"
    score, score_why = _score(fails, warns, br, fr, sr, loud, th)
    rep = {
        "ملف": path, "verdict": verdict,
        "حكم": "ناجح" if verdict == "pass" else "فاشل",
        "درجة_من_10": score, "خصومات_الدرجة": score_why,
        "متوقع": expect,
        "مدة_ثانية": round(dur, 2),
        "حجم_بايت": int(info["format"].get("size", 0)),
        "فيديو": ({"codec": v["codec_name"], "مقاس": f"{v.get('width')}x{v.get('height')}",
                   "fps": fps} if v else None),
        "صوت_مسار": ({"codec": a["codec_name"],
                      "sample_rate": a.get("sample_rate")} if a else None),
        "فك_ترميز_كامل": dec["ok"],
        "سواد_ثانية": dec["black_s"], "نسبة_السواد": round(br, 3),
        "فترات_السواد": dec["black_intervals"],
        "تجميد_ثانية": dec["freeze_s"], "نسبة_التجميد": round(fr, 3),
        "فترات_التجميد": dec["freeze_intervals"],
        "صمت_ثانية": dec["silence_s"], "نسبة_الصمت": round(sr, 3),
        "أطول_صمت_ثانية": dec["longest_silence"],
        "فترات_الصمت": dec["silence_intervals"],
        "علو": loud, "كونتاكت": sheet,
        "أسباب_الفشل": fails, "تحذيرات": warns,
        "حدود": {k: v for k, v in th.items()},
        "قواعد_متعلمة_مقروءة": load_rules(),
    }
    if write:
        rp = os.path.join(od, base + "-proof.json")
        with open(rp, "w", encoding="utf-8") as _f2_file:
            json.dump(rep, _f2_file, ensure_ascii=False, indent=1)
        rep["تقرير"] = rp
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="فحص proof موحد بعد التصدير")
    ap.add_argument("path")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--no-contact", action="store_true")
    ap.add_argument("--expect", default=None, help="مقاس متوقع مثل 1080x1920")
    ap.add_argument("--fps", type=float, default=None)
    ap.add_argument("--dur", default=None, help="مدى مدة متوقع مثل 55:70")
    args = ap.parse_args()
    expect = {}
    if args.expect:
        w, h = args.expect.lower().split("x")
        expect.update(width=int(w), height=int(h))
    if args.fps:
        expect["fps"] = args.fps
    if args.dur:
        lo, hi = args.dur.split(":")
        expect.update(dur_min=float(lo), dur_max=float(hi))
    if not os.path.exists(args.path):
        print(json.dumps({"verdict": "fail", "حكم": "فاشل",
                          "أسباب_الفشل": ["الملف غير موجود"]}, ensure_ascii=False))
        sys.exit(2)
    rep = proof(args.path, outdir=args.outdir, contact=not args.no_contact,
                expect=expect or None)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(0 if rep["verdict"] == "pass" else 1)
