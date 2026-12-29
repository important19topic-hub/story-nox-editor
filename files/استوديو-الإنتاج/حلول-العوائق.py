#!/usr/bin/env python3
"""أول حلول خطة العوائق: بروكسي سريع، كاش ببصمة، تطبيع صوت،
فحص منطقة آمنة للكابشن، وبوابة proof قابلة للقياس.
يعمل على Linux بـffmpeg فقط، بلا أي برنامج مونتاج خارجي."""
import hashlib, json, os, subprocess, sys, time

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-800:])
    return r

def probe(path):
    r = run(["ffprobe","-v","error","-show_entries",
             "format=duration:stream=codec_type,width,height",
             "-of","json",path])
    return json.loads(r.stdout)

def fingerprint(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode())
        if os.path.isfile(str(p)):
            with open(p,"rb") as f:
                for chunk in iter(lambda: f.read(1<<20), b""):
                    h.update(chunk)
    return h.hexdigest()[:16]

def proxy(src, out, width=540):
    """معاينة منخفضة الدقة سريعة للمراجعة بدل رندر كامل كل مرة."""
    t0 = time.time()
    run(["ffmpeg","-y","-i",src,"-vf",f"scale={width}:-2",
         "-c:v","libx264","-preset","veryfast","-crf","28",
         "-c:a","aac","-b:a","96k",out])
    return {"proxy": out, "seconds": round(time.time()-t0,2)}

def cached_render(src, out, cache_dir, vf="null"):
    """كاش ببصمة المحتوى والإعدادات: تعديل بطاقة يعيد رندرها فقط."""
    os.makedirs(cache_dir, exist_ok=True)
    key = fingerprint(src, vf)
    cached = os.path.join(cache_dir, key + ".mp4")
    if os.path.isfile(cached):
        run(["cp", cached, out])
        return {"cache": "hit", "key": key}
    t0 = time.time()
    run(["ffmpeg","-y","-i",src,"-vf",vf,"-c:v","libx264",
         "-preset","medium","-crf","20","-c:a","aac",cached])
    run(["cp", cached, out])
    return {"cache": "miss", "key": key, "seconds": round(time.time()-t0,2)}

def loudnorm(src, out, target_lufs=-14.0):
    """تطبيع مستوى صوت لمنصة النشر مع سقف ذروة آمن."""
    run(["ffmpeg","-y","-i",src,"-af",
         f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
         "-c:v","copy","-c:a","aac","-b:a","160k",out])
    return {"loudnorm_target": target_lufs, "out": out}

def caption_safe(text, frame_w=1080, margin_ratio=0.06, font_px=54):
    """فحص منطقة آمنة تقريبي: يرفض نصًا يهدد بالقص عند الهوامش.
    عرض حرف عربي متوسط تقريبي 0.55 من حجم الخط."""
    usable = frame_w * (1 - 2*margin_ratio)
    est = len(text) * font_px * 0.55
    return {"text": text, "est_width": round(est), "usable": round(usable),
            "safe": est <= usable}

def measure_loudness(path):
    r = subprocess.run(["ffmpeg","-i",path,"-af","loudnorm=print_format=json",
                        "-f","null","-"], capture_output=True, text=True)
    i = r.stderr.rfind('"input_i"')
    start = r.stderr.rfind("{", 0, i)
    end = r.stderr.find("}", i)
    try:
        d = json.loads(r.stderr[start:end+1])
        return float(d["input_i"]), float(d["input_tp"])
    except Exception:
        return None, None

def proof_gate(path, captions=()):
    """بوابة تسليم قابلة للقياس: فك ترميز، صوت، كابشن آمن."""
    checks = {}
    r = subprocess.run(["ffmpeg","-v","error","-i",path,"-f","null","-"],
                       capture_output=True, text=True)
    checks["decode_ok"] = r.returncode == 0
    info = probe(path)
    checks["duration"] = round(float(info["format"]["duration"]),2)
    lufs, tp = measure_loudness(path)
    checks["lufs"], checks["true_peak"] = lufs, tp
    checks["loudness_ok"] = bool(lufs and -20 <= lufs <= -10 and tp <= -1.0)
    caps = [caption_safe(c) for c in captions]
    checks["captions_safe"] = all(c["safe"] for c in caps)
    checks["caption_details"] = caps
    checks["pass"] = checks["decode_ok"] and checks["loudness_ok"] \
        and checks["captions_safe"]
    return checks

if __name__ == "__main__":
    src = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else "/tmp/حلول-عوائق"
    os.makedirs(outdir, exist_ok=True)
    report = {}
    report["proxy"] = proxy(src, os.path.join(outdir,"proxy.mp4"))
    report["cache_first"] = cached_render(
        src, os.path.join(outdir,"cached.mp4"),
        os.path.join(outdir,"cache"))
    report["cache_second"] = cached_render(
        src, os.path.join(outdir,"cached2.mp4"),
        os.path.join(outdir,"cache"))
    report["loudnorm"] = loudnorm(src, os.path.join(outdir,"normalized.mp4"))
    report["proof_normalized"] = proof_gate(
        os.path.join(outdir,"normalized.mp4"),
        captions=["لا تفتح الباب", "الأحمر للصدمة فقط"])
    print(json.dumps(report, ensure_ascii=False, indent=1))
