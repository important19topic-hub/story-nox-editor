#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات دمج كابشن الكلمة والتصدير المقسّم في البرنامج النهائي.

CLI فعلي (تصدير --chunked --word-captions --words) + HTTP فعلي
(POST /api/export بخيارات) + استئناف صفر ترميز على نفس المصدر +
رفض ملف كلمات لا يطابق المشروع وخيارات غير صالحة. كل العمل على نسخة
مؤقتة من عينة المشروع الصغير؛ لا يُمسّ ناتج العينة القائم.
التشغيل: python3 اختبارات-دمج-كابشن-وتصدير.py"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "عينة")

spec = importlib.util.spec_from_file_location(
    "final_program", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program"] = prog
spec.loader.exec_module(prog)

passed = failed = 0
results = []


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
    results.append({"name": name, "ok": bool(cond),
                    "detail": str(detail)[:300]})
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def require(step, cond, payload):
    """حارس مبكر: عند فشل خطوة تعتمد عليها خطوات لاحقة، توقّف فورًا
    برسالة الخطأ الأصلي بدل إخفائها بـKeyError لاحق (مثل s["variant"]
    بعد فشل التصدير بسبب فونت مفقود)."""
    if cond:
        return
    if isinstance(payload, dict):
        orig = (payload.get("error") or payload.get("stderr")
                or payload.get("stdout") or payload)
    else:
        orig = payload
    raise RuntimeError(
        f"توقف مبكر — فشلت خطوة «{step}»؛ الخطأ الأصلي: {orig}")


def cli(*args):
    r = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                        *args], capture_output=True, text=True, timeout=600)
    try:
        return r.returncode, json.loads(r.stdout)
    except ValueError:
        return r.returncode, {"stdout": r.stdout[-500:],
                              "stderr": r.stderr[-500:]}


def http(base, path, body=None):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main():
    tmp = tempfile.mkdtemp(prefix="دمج-كابشن-تصدير-")
    try:
        for name in ("مشروع-صغير.json", "خام-صغير.mp4", "بطاقة-باب.png"):
            require(f"وجود ملف العينة {name}",
                    os.path.isfile(os.path.join(SAMPLE, name)),
                    f"ملف عينة مفقود: {os.path.join(SAMPLE, name)}")
            shutil.copyfile(os.path.join(SAMPLE, name),
                            os.path.join(tmp, name))
        project = os.path.join(tmp, "مشروع-صغير.json")
        out = os.path.join(tmp, "ناتج")
        words = {"meta": {"المصدر": "اختبار دمج"},
                 "words": [
                     {"word": "لا", "start": 0.2, "end": 0.6, "sent": 0,
                      "source": "asr"},
                     {"word": "تفتح", "start": 0.6, "end": 1.1, "sent": 0,
                      "source": "asr"},
                     {"word": "الباب", "start": 1.1, "end": 1.9, "sent": 0,
                      "source": "asr"},
                     {"word": "الطرقة", "start": 2.1, "end": 2.9, "sent": 1,
                      "source": "interpolated"},
                     {"word": "تعرف", "start": 2.9, "end": 3.3, "sent": 1,
                      "source": "asr"},
                     {"word": "اسمك", "start": 3.3, "end": 3.9, "sent": 1,
                      "source": "asr"}]}
        words_path = os.path.join(tmp, "كلمات.json")
        with open(words_path, "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False)

        # ---- CLI: مقسّم + كابشن كلمة بملف كلمات
        code, s = cli("تصدير", project, "--out", out, "--chunked",
                      "--words", words_path, "--chunk-seconds", "2",
                      "--workers", "2", "--preset", "ultrafast",
                      "--crf", "23")
        enc, wc = s.get("encode") or {}, s.get("word_caption") or {}
        require("CLI مقسّم+كلمة", code == 0 and s.get("ok")
                and s.get("variant") and enc.get("workdir")
                and wc.get("track"), s)
        check("CLI مقسّم+كلمة: نجاح وproof pass",
              code == 0 and s.get("ok")
              and (s.get("proof") or {}).get("verdict") == "pass", s)
        check("CLI: نسخة مطوّرة + نهائي محدّث + manifest",
              os.path.isfile(s.get("variant") or "")
              and os.path.isfile(s.get("final") or "")
              and os.path.isfile(enc.get("manifest") or ""), enc)
        check("CLI: أجزاء ≥2 رُمّزت وبصمة موجودة",
              enc.get("mode") == "chunked"
              and enc.get("chunks_total", 0) >= 2
              and len(enc.get("encoded_this_run") or []) >= 2
              and bool(enc.get("fingerprint")), enc)
        check("CLI: كابشن كلمة من ملف (6 كلمات، مصادر معلّمة، ASS ومسار)",
              wc.get("count") == 6 and wc.get("timing") == "file"
              and wc.get("sources") == {"asr": 5, "interpolated": 1}
              and os.path.isfile(wc.get("ass") or "")
              and os.path.isfile(wc.get("track") or ""), wc)

        # ---- استئناف: نفس المصدر والإعدادات = صفر ترميز
        exp = prog.chunked_export_mod()
        base = os.path.join(out, prog.RAW_NAME)
        again = exp.ChunkedExport(
            base, s["variant"], enc["workdir"], overlay=wc["track"],
            chunk_s=2, workers=2, preset="ultrafast", crf=23).run()
        require("استئناف مقسّم", all(k in again for k in
                ("encoded_this_run", "skipped_valid", "chunks_total")),
                again)
        check("استئناف كامل الصلاحية: صفر ترميز وتخطي الكل",
              again["encoded_this_run"] == []
              and len(again["skipped_valid"]) == again["chunks_total"],
              again)

        # ---- رفض صريح: كلمات أطول من المشروع / خيار غير صالح
        bad_words = os.path.join(tmp, "كلمات-طويلة.json")
        with open(bad_words, "w", encoding="utf-8") as f:
            json.dump({"words": [{"word": "بعيد", "start": 90.0,
                                  "end": 91.0, "sent": 0}]}, f,
                      ensure_ascii=False)
        code, s2 = cli("تصدير", project, "--out", out,
                       "--words", bad_words)
        check("CLI كلمات لا تطابق المشروع: رفض صريح لا كابشن صامت",
              code != 0 and "لا يطابق" in str(s2.get("error", "")), s2)
        require("رفض كلمات لا تطابق المشروع",
                code != 0 and "لا يطابق" in str(s2.get("error", "")), s2)
        code, s3 = cli("تصدير", project, "--out", out, "--chunked",
                       "--preset", "خارق")
        check("CLI preset غير معروف: خروج 2", code == 2
              and s3.get("ok") is False, s3)
        require("رفض preset غير معروف",
                code == 2 and s3.get("ok") is False, s3)

        # ---- HTTP: خيارات من الواجهة (مقسّم + كلمة بتناسب معلن)
        state = prog.UiState(project, out)
        server = prog.make_server(state, 0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base_url = f"http://127.0.0.1:{port}"
        try:
            code, raw = http(base_url, "/")
            html = raw.decode()
            check("HTTP /: خانتا مقسّم وكابشن كلمة في الواجهة",
                  code == 200 and "optChunked" in html
                  and "optWordCap" in html)
            require("HTTP /", code == 200, raw[:500])
            code, raw = http(base_url, "/api/export",
                             {"chunked": True, "word_captions": True,
                              "chunk_seconds": 2, "workers": 2,
                              "preset": "ultrafast", "crf": 23})
            try:
                h = json.loads(raw)
            except ValueError:
                raise RuntimeError(
                    "توقف مبكر — فشلت خطوة «HTTP export»؛ "
                    f"الرد الأصلي (HTTP {code}): {raw[:500]!r}")
            hwc = h.get("word_caption") or {}
            require("HTTP export مقسّم+كلمة",
                    code == 200 and h.get("ok") and hwc, h)
            check("HTTP export مقسّم+كلمة: نجاح وproof pass",
                  code == 200 and h.get("ok")
                  and (h.get("proof") or {}).get("verdict") == "pass", h)
            check("HTTP: بلا ملف كلمات التوقيت تناسبي معلن لا مدّعى",
                  hwc.get("timing") == "proportional_from_caption_clips"
                  and hwc.get("sources") == {"proportional": hwc.get("count")}
                  and hwc.get("count", 0) >= 4, hwc)
            code, raw = http(base_url, "/api/export",
                             {"words_path": "/etc/passwd"})
            check("HTTP words_path خارج الاستوديو/المشروع: 400",
                  code == 400, raw[:200])
            require("رفض words_path خارجي", code == 400, raw[:500])
            code, raw = http(base_url, "/api/export",
                             {"chunked": True, "workers": 99})
            check("HTTP workers غير صالح: 400", code == 400, raw[:200])
            require("رفض workers غير صالح", code == 400, raw[:500])
        finally:
            server.shutdown()
            server.server_close()
    except RuntimeError as e:  # حارس مبكر: الخطأ الأصلي كما هو
        check("حارس مبكر أوقف التسلسل عند الخطأ الأصلي", False, e)
        print(f"✗ {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    summary = {"passed": passed, "failed": failed, "results": results}
    with open(os.path.join(HERE, "نتائج-اختبارات-دمج-كابشن-وتصدير.json"),
              "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\nدمج كابشن وتصدير: {passed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
