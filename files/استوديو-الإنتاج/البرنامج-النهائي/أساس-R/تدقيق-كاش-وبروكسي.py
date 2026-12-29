# -*- coding: utf-8 -*-
"""R4 — تدقيق بروكسي/كاش/render مقسّم بقياس صغير (لا إعادة بناء).

قياسات فعلية على فيديو مركب صغير في /tmp (قياس أدوات فقط، لا خام نشر):
1) ChunkedExport (تطوير-كابشن-وتصدير/وحدة-تصدير.py): تشغيل أول يرمّز أجزاء،
   تشغيل ثانٍ بنفس البصمة = صفر ترميز (استئناف/كاش أجزاء)، زمن كل تشغيل.
2) أمر كاش-موحد في برنامج.py على مجلد كاش مؤقت فارغ (فحص بلا --clean، بلا حذف).
3) بروكسي: فحص كود برنامج.py (بروكسي معاينة نصف مقاس + بروكسي صورة qtrle،
   والنهائي بالمقاس الكامل) — توثيق وجود لا قياس رندر كامل.
يكتب براهين/R4-كاش-وبروكسي.json. الفجوة تُوثَّق إن ظهرت.
"""
import importlib.util, json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE); STUDIO = os.path.dirname(BASE)

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

def main():
    tmp = tempfile.mkdtemp(prefix="r4-")
    src = os.path.join(tmp, "src.mp4")
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                    "testsrc2=size=320x180:rate=30:duration=7",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=7",
                    "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac",
                    "-shortest", src], capture_output=True, check=True)
    exp = load("r4_export", os.path.join(STUDIO, "تطوير-كابشن-وتصدير", "وحدة-تصدير.py"))
    kw = dict(chunk_s=2.0, workers=2, preset="ultrafast", crf=23)
    out, work = os.path.join(tmp, "out.mp4"), os.path.join(tmp, "work")
    t0 = time.time(); r1 = exp.ChunkedExport(src, out, work, **kw).run()
    t1 = time.time() - t0
    t0 = time.time(); r2 = exp.ChunkedExport(src, out, work, **kw).run()
    t2 = time.time() - t0
    cache_dir = os.path.join(tmp, "overlay-cache"); os.makedirs(cache_dir)
    r = subprocess.run([sys.executable, os.path.join(BASE, "برنامج.py"),
                        "كاش-موحد", "--dir", cache_dir],
                       capture_output=True, text=True, timeout=300)
    with open(os.path.join(BASE, "برنامج.py"), encoding="utf-8") as _f2_file:
        code = _f2_file.read()
    proxy = {
        "preview_proxy_half_size_code": "بروكسي معاينة نصف المقاس" in code,
        "image_proxy_qtrle_code": "_image_proxy" in code and "qtrle" in code,
        "proxy_not_in_final_note": "البروكسي لا يدخل النهائي" in code,
        "overlay_caption_cache_lru_code": "overlay-cache-max-mb" in code
                                          and "caption-cache-max-mb" in code,
    }
    gaps = []
    if not all(proxy.values()): gaps.append("علامة بروكسي/كاش ناقصة في الكود")
    if r2.get("encoded_this_run"): gaps.append("التشغيل الثاني رمّز رغم نفس البصمة")
    report = {
        "chunked_first": {**{k: r1.get(k) for k in
                          ("encoded_this_run", "chunks_total", "skipped_valid", "out_size")},
                          "seconds": round(t1, 2)},
        "chunked_second_same_fingerprint": {
            **{k: r2.get(k) for k in ("encoded_this_run", "chunks_total", "skipped_valid")},
            "seconds": round(t2, 2)},
        "cache_command_exit": r.returncode,
        "cache_command_tail": (r.stdout + r.stderr).strip().splitlines()[-8:],
        "proxy_code_audit": proxy, "gaps": gaps,
        "note": "قياس أدوات على مركب صغير في /tmp فقط — ليس خامًا ولا برهان جودة نشر",
    }
    os.makedirs(os.path.join(HERE, "براهين"), exist_ok=True)
    with open(os.path.join(HERE, "براهين", "R4-كاش-وبروكسي.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))
    ok = (not gaps and r.returncode == 0 and r1.get("encoded_this_run")
          and not r2.get("encoded_this_run"))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
