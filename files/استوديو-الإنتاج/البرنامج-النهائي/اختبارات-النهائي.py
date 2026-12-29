#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات البرنامج النهائي: CLI + HTTP فعلي (تصدير/proof/جودة/ملاحظات/Range).
يستخدم عينة/مشروع-صغير.json وناتجها؛ التصدير عبر HTTP يعتمد استئناف الخط
إن وُجد ناتج سابق بنفس البصمة. التشغيل: python3 اختبارات-النهائي.py"""
import importlib.util
import json
import os
import subprocess
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
SAMPLE = os.path.join(HERE, "عينة")
PROJECT = os.path.join(SAMPLE, "مشروع-صغير.json")
OUT = os.path.join(SAMPLE, "ناتج")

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
    results.append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    print(("✓ " if cond else "✗ ") + name + (f" — {detail}" if detail and not cond else ""))


def cli(*args):
    r = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"), *args],
                       capture_output=True, text=True, timeout=600)
    try:
        return r.returncode, json.loads(r.stdout)
    except ValueError:
        return r.returncode, {"stdout": r.stdout[-500:], "stderr": r.stderr[-500:]}


def http(base, path, body=None, headers=None):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            raw = r.read()
            return r.status, dict(r.headers), raw
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def main():
    if not os.path.isfile(PROJECT):
        subprocess.run([sys.executable, os.path.join(SAMPLE, "توليد-العينة.py")],
                       check=True)

    # ---- CLI
    code, st = cli("حالة")
    check("CLI حالة: مراحل ومكتب وقوائم", code == 0 and len(st["pipeline_stages"]) >= 8
          and len(st["agents"]) >= 10 and len(st["features_20"]) == 20, st)
    code, view = cli("فحص", PROJECT)
    kinds = [t["kind"] for t in view.get("tracks", [])]
    check("CLI فحص: مسارات وكابشن وبطاقات بلا أخطاء",
          code == 0 and kinds == ["video", "video", "caption"]
          and len(view["captions"]) == 2 and len(view["cards"]) == 2
          and view["validation_errors"] == [], view.get("validation_errors"))
    legacy = os.path.join(STUDIO, "عينة-سكربت.json")
    converted = os.path.join(SAMPLE, "محول-من-سكربت.json")
    code, conv = cli("تحويل", legacy, converted)
    check("CLI تحويل: مخطط قديم ← موحّد محفوظ",
          code == 0 and conv.get("saved") and os.path.isfile(converted), conv)
    code, bad = cli("فحص", os.path.join(SAMPLE, "غير-موجود.json"))
    check("CLI فحص مفقود: خروج 2 وخطأ صريح", code == 2 and bad.get("ok") is False, bad)

    # ---- HTTP فعلي
    state = prog.UiState(PROJECT, OUT)
    server = prog.make_server(state, 0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        code, _, raw = http(base, "/")
        html = raw.decode()
        check("HTTP /: واجهة عربية RTL بأزرار تصدير وproof",
              code == 200 and 'dir="rtl"' in html and "تصدير" in html
              and "proof" in html and "الكابشن" in html)
        code, _, raw = http(base, "/api/health")
        health = json.loads(raw)
        check("HTTP health", code == 200 and health["ok"]
              and health["schema"] == "story-nox-unified/2", health)
        code, _, raw = http(base, "/api/timeline")
        tl = json.loads(raw)
        check("HTTP timeline: 3 مسارات/2 كابشن/بطاقات/مدة",
              code == 200 and len(tl["tracks"]) == 3 and len(tl["captions"]) == 2
              and len(tl["cards"]) == 2 and tl["duration"] == 4.0, tl.get("duration"))
        code, _, raw = http(base, "/api/waveform")
        wave = json.loads(raw)
        check("HTTP waveform: قمم من موجة-صوتية.py القانوني (F4)",
              code == 200 and len(wave.get("peaks", [])) > 50, wave.get("duration"))
        code, _, raw = http(base, "/api/notes", {"time": 1.2, "text": "ملاحظة اختبار"})
        check("HTTP notes POST", code == 201 and json.loads(raw)["text"] == "ملاحظة اختبار")
        code, _, raw = http(base, "/api/notes")
        check("HTTP notes GET محفوظة", code == 200
              and any(n["text"] == "ملاحظة اختبار" for n in json.loads(raw)))
        code, _, raw = http(base, "/api/notes", {"time": 0, "text": "  "})
        check("HTTP notes فارغة تُرفض 400", code == 400, code)
        code, _, raw = http(base, "/api/export", {})
        exp = json.loads(raw)
        check("HTTP export: خط موحّد + proof كاملة ناجحة",
              code == 200 and exp.get("ok") and exp["proof"]["verdict"] == "pass"
              and os.path.isfile(exp["final"]), exp.get("proof"))
        code, headers, raw = http(base, "/media/final.mp4",
                                  headers={"Range": "bytes=0-1023"})
        check("HTTP media Range 206", code == 206 and len(raw) == 1024
              and headers.get("Content-Range", "").startswith("bytes 0-1023/"), code)
        code, _, raw = http(base, "/api/proof", {})
        rep = json.loads(raw)
        check("HTTP proof: حكم ودرجة وكونتاكت",
              code == 200 and rep["verdict"] == "pass" and rep["درجة_من_10"] >= 8
              and os.path.isfile(rep["كونتاكت"]), rep.get("أسباب_الفشل"))
        code, _, raw = http(base, "/api/quality", {})
        q = json.loads(raw)
        gates = q.get("gates") or q.get("بوابات") or {}
        check("HTTP quality Q1-Q7 من دمج-موحد/ب",
              code == 200 and len(gates) == 7, list(q)[:8])
        code, _, _ = http(base, "/api/nope")
        check("HTTP مجهول 404", code == 404, code)
    finally:
        server.shutdown()
        server.server_close()

    # ---- CLI proof على الناتج
    code, rep = cli("proof", os.path.join(OUT, prog.FINAL_NAME),
                    "--outdir", OUT, "--expect", "720x1280", "--fps", "24")
    check("CLI proof بمقاس متوقع", code == 0 and rep["verdict"] == "pass",
          rep.get("أسباب_الفشل"))

    summary = {"passed": passed, "failed": failed, "results": results}
    with open(os.path.join(HERE, "نتائج-اختبارات-النهائي.json"), "w",
              encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\nالنهائي: {passed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
