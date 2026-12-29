#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات overlay سحب الكابشن فوق المعاينة (#capoverlay).

HTTP فعلي على نسخة مؤقتة من العينة بمنفذ 0: وجود العنصر داخل
#previewWrap فوق الفيديو RTL، أحداث pointer وroute الحي في HTML،
منطق الإلجام/نسبة السحب منفذًا بـnode من كتلة JS نفسها، حفظ
caption_y_ratio في house_spec المشروع النشط على القرص، عودته في
/api/timeline وإعادة فتح UiState جديد (±2% معيار التدقيق)، رفض
خارج الحدود الآمنة 0.05–0.95 بلا تغيير، undo/redo، قفل 409،
وعدم إنشاء ملف مشروع legacy المنفصل.
التشغيل: python3 اختبارات-overlay-سحب-كابشن.py"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-overlay-كابشن")
spec = importlib.util.spec_from_file_location(
    "final_program_capoverlay", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_capoverlay"] = prog
spec.loader.exec_module(prog)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def http(base, path, body=None):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def jhttp(base, path, body=None):
    code, raw = http(base, path, body)
    return code, json.loads(raw)


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    for f in ("مشروع-صغير.json", "خام-صغير.mp4", "بطاقة-باب.png"):
        shutil.copy(os.path.join(HERE, "عينة", f), os.path.join(TMP, f))
    proj_path = os.path.join(TMP, "مشروع-صغير.json")
    legacy_path = os.path.join(TMP, "legacy-منفصل.json")
    state = prog.UiState(proj_path, os.path.join(TMP, "ناتج"), base_dir=TMP,
                         legacy_project_path=legacy_path)
    srv = prog.make_server(state, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        code, raw = http(base, "/")
        html = raw.decode("utf-8")
        check("الواجهة 200 وRTL", code == 200 and 'dir="rtl"' in html)
        i_wrap = html.find('id="previewWrap"')
        i_vid = html.find('id="vid"')
        i_cap = html.find('id="capoverlay"')
        check("#capoverlay داخل #previewWrap فوق الفيديو",
              -1 < i_wrap < i_vid < i_cap,
              f"wrap={i_wrap} vid={i_vid} cap={i_cap}")
        check("overlay منزلق RTL قابل للتركيز بحدود 5–95",
              'id="capoverlay" dir="rtl" tabindex="0" role="slider"' in html
              and 'aria-valuemin="5"' in html
              and 'aria-valuemax="95"' in html)
        check("أحداث pointer كاملة + route الحي في HTML",
              all(m in html for m in (
                  "__CAPOVERLAY__", "pointerdown", "pointermove",
                  "pointerup", "pointercancel", "setPointerCapture",
                  "/api/project/caption-pos")))
        check("CSS سحب: absolute وtouch-action none وgrab",
              "#capoverlay{position:absolute" in html
              and "touch-action:none" in html
              and "cursor:grab" in html)

        # منطق JS نفسه منفذًا بـnode (بلا DOM: الحارس يوقف الربط فقط)
        blocks = re.findall(r"<script>(.*?)</script>", html, re.S)
        cap_js = next((b for b in blocks if "__CAPOVERLAY__" in b), "")
        check("كتلة JS overlay واحدة", bool(cap_js)
              and html.count("__CAPOVERLAY__") == 1)
        js_path = os.path.join(TMP, "capoverlay.js")
        with open(js_path, "w", encoding="utf-8") as f:
            f.write("globalThis.document={getElementById:()=>null};\n")
            f.write(cap_js)
            f.write("\nconst L=globalThis.CapOverlayLogic;"
                    "console.log(JSON.stringify({"
                    "lo:L.clampY(-1),hi:L.clampY(2),mid:L.clampY(0.5),"
                    "drag:L.ratioFromDrag(0.82,-320,640),"
                    "dragLo:L.ratioFromDrag(0.1,-640,640),"
                    "dragHi:L.ratioFromDrag(0.9,640,640),"
                    "noH:L.ratioFromDrag(0.5,100,0)}));\n")
        node = shutil.which("node")
        if node:
            chk = subprocess.run([node, "--check", js_path],
                                 capture_output=True, text=True)
            check("كتلة overlay سليمة syntax (node --check)",
                  chk.returncode == 0, chk.stderr[:200])
            run = subprocess.run([node, js_path],
                                 capture_output=True, text=True)
            logic = json.loads(run.stdout) if run.returncode == 0 else {}
            check("منطق إلجام/سحب منفذ: حدود ونسبة من الارتفاع",
                  {k: round(v, 3) for k, v in logic.items()} == {
                      "lo": 0.05, "hi": 0.95, "mid": 0.5, "drag": 0.32,
                      "dragLo": 0.05, "dragHi": 0.95, "noH": 0.5},
                  str(logic))
        else:
            check("node متاح لتنفيذ منطق JS", False, "node غير موجود")

        code, tl = jhttp(base, "/api/timeline")
        check("timeline افتراضي caption_y_ratio=0.82",
              code == 200 and tl.get("caption_y_ratio") == 0.82,
              str(tl.get("caption_y_ratio")))
        check("timeline يحمل كابشن للعرض فوق المعاينة",
              bool(tl.get("captions")) and bool(tl["captions"][0]["text"]))

        code, r = jhttp(base, "/api/project/caption-pos", {"y_ratio": 0.35})
        check("POST caption-pos يحفظ 0.35 في المشروع النشط",
              code == 200 and r.get("caption_y_ratio") == 0.35
              and r.get("saved") == proj_path, f"{code} {str(r)[:200]}")
        with open(proj_path, encoding="utf-8") as f:
            disk = json.load(f)
        check("الموضع على القرص house_spec.caption_y_ratio + .bak",
              (disk.get("house_spec") or {}).get("caption_y_ratio") == 0.35
              and os.path.isfile(proj_path + ".bak"))
        check("ملف legacy المنفصل لم يُنشأ ولم يُمس",
              not os.path.exists(legacy_path))

        code, tl = jhttp(base, "/api/timeline")
        check("timeline بعد الحفظ يعيد 0.35",
              tl.get("caption_y_ratio") == 0.35)
        reopened = prog.UiState(proj_path, os.path.join(TMP, "ناتج2"),
                                base_dir=TMP,
                                legacy_project_path=legacy_path)
        check("إعادة الفتح: الموضع يطابق المحفوظ ±2% (معيار التدقيق)",
              abs(reopened.timeline()["caption_y_ratio"] - 0.35) <= 0.02)

        for bad in (0.01, 0.99, "0.5", True, None):
            code, r = jhttp(base, "/api/project/caption-pos",
                            {"y_ratio": bad})
            check(f"رفض y_ratio={bad!r} خارج الحدود/غير رقمي 400",
                  code == 400 and "error" in r, f"{code} {str(r)[:120]}")
        code, r = jhttp(base, "/api/project/caption-pos", {})
        check("رفض غياب y_ratio ‏400", code == 400)
        with open(proj_path, encoding="utf-8") as f:
            disk = json.load(f)
        check("الرفض لم يغيّر المحفوظ على القرص",
              (disk.get("house_spec") or {}).get("caption_y_ratio") == 0.35)

        code, r = jhttp(base, "/api/edit", {"op": "undo"})
        check("undo يعيد الموضع الافتراضي 0.82",
              code == 200
              and r["timeline"]["caption_y_ratio"] == 0.82,
              f"{code} {str(r)[:200]}")
        code, r = jhttp(base, "/api/edit", {"op": "redo"})
        check("redo يعيد الموضع المحفوظ 0.35",
              code == 200
              and r["timeline"]["caption_y_ratio"] == 0.35)

        state.lock.acquire()
        try:
            code, r = jhttp(base, "/api/project/caption-pos",
                            {"y_ratio": 0.5})
        finally:
            state.lock.release()
        check("أثناء تنفيذ آخر: caption-pos ‏409 بلا حفظ",
              code == 409 and "error" in r, f"{code}")
        code, tl = jhttp(base, "/api/timeline")
        check("بعد 409 الموضع باقٍ 0.35", tl.get("caption_y_ratio") == 0.35)
    finally:
        srv.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"\noverlay سحب كابشن: {passed} ناجح، {failed} فاشل")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
