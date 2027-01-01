#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""متصفح حقيقي (Playwright): تحديد الكليب الثاني وزوم Inspector
وسحب المرتبط وتراجع واحد، مع فحص project.json.
- بلا تحديد: منزلق الزوم معطّل (بلا fallback لأول كليب).
- نقر c2 ثم 200%: zoom يتغير في c2 فقط، والمنزلق يعرض قيمته.
- سحب c2: c2 وa2 ينتقلان معًا، وCtrl+Z واحدة تعيدهما معًا.
- Position/Rotation/Crop معطلة وبجانبها «قريباً».
- خادميًا: move_linked عملية واحدة ذرية (قفل شريك = لا تغيير).
في CI بلا Playwright/Chrome يُعلن التخطي (الفحص الخادمي يبقى)؛
محليًا غيابهما فشل صريح لا تخطٍّ صامت."""
import glob, importlib.util, json, os, socket, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "البرنامج-النهائي", "برنامج.py")
fails = []
def check(name, cond, detail=""):
    print(("[ناجح] " if cond else "[فاشل] ") + name + (f" — {detail}" if detail else ""), flush=True)
    if not cond:
        fails.append(name)

def clip_dict(cid, kind, start, zoom=1.0):
    return {"id": cid, "kind": kind, "source": "مصدر.mp4",
            "timeline_start": start, "source_in": start,
            "source_out": start + 2.0, "duration": None, "text": "",
            "opacity": 1.0, "gain_db": 0.0, "scale": 1.0, "zoom": zoom}

def project_dict(locked_audio=False):
    return {"schema": "story-nox-unified/2", "name": "اختبار-تحديد-وسحب",
            "timeline": {"width": 320, "height": 240, "fps": 30, "tracks": [
                {"id": "فيديو", "kind": "video", "z_order": 0, "muted": False,
                 "hidden": False, "clips": [clip_dict("c1", "video", 0.0, 1.5),
                                            clip_dict("c2", "video", 3.0)]},
                {"id": "صوت", "kind": "audio", "z_order": 0, "muted": False,
                 "hidden": False, "clips": [clip_dict("a1", "audio", 0.0),
                                            clip_dict("a2", "audio", 3.0)]}]},
            "style": "horror_cold", "captions": {}, "audio": {},
            "export": {"targets": ["draft"]}, "notes": [], "broll": [],
            "house_spec": ({"track_locks": {"صوت": True}} if locked_audio else {}),
            "edit_requests": [], "approvals": {}, "provenance": {}}

def read_proj(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def starts_zooms(path):
    d = read_proj(path)
    out = {}
    for tr in d["timeline"]["tracks"]:
        for c in tr["clips"]:
            out[c["id"]] = (c["timeline_start"], c.get("zoom"))
    return out

def make_media(td):
    media = os.path.join(td, "مصدر.mp4")
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "color=c=darkred:s=320x240:r=30:d=6",
         "-f", "lavfi", "-i", "sine=frequency=440:d=6",
         "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-c:a", "aac", media], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg fixture: " + r.stderr[-500:])
    return media

def server_checks(td):
    spec = importlib.util.spec_from_file_location("prog_sel_drag", PROG)
    prog = importlib.util.module_from_spec(spec)
    sys.modules["prog_sel_drag"] = prog
    spec.loader.exec_module(prog)
    # عملية واحدة تنقل الشريكين، وتراجع واحد يعيدهما
    ppath = os.path.join(td, "project.json")
    with open(ppath, "w", encoding="utf-8") as f:
        json.dump(project_dict(), f, ensure_ascii=False)
    state = prog.UiState(ppath, td, td)
    try:
        out = state.edit({"op": "move_linked", "clip_id": "c2", "start": 3.6})
        err = ""
    except Exception as e:
        out, err = {}, str(e)
    sz = starts_zooms(ppath)
    check("move_linked ينقل c2 وa2 معًا بعملية واحدة",
          sz.get("c2", (None,))[0] == 3.6 and sz.get("a2", (None,))[0] == 3.6
          and sz.get("c1", (None,))[0] == 0.0, err or str(sz))
    if not err:
        state.edit({"op": "undo"})
        sz = starts_zooms(ppath)
        check("تراجع واحد يعيد c2 وa2 معًا",
              sz["c2"][0] == 3.0 and sz["a2"][0] == 3.0, str(sz))
    # ذرية: مسار الشريك مقفل = فشل ولا يتغير شيء
    ppath2 = os.path.join(td, "project-locked.json")
    with open(ppath2, "w", encoding="utf-8") as f:
        json.dump(project_dict(locked_audio=True), f, ensure_ascii=False)
    state2 = prog.UiState(ppath2, td, td)
    try:
        state2.edit({"op": "move_linked", "clip_id": "c2", "start": 3.6})
        err = ""
    except Exception as e:
        err = str(e)
    sz = starts_zooms(ppath2)
    check("move_linked مع قفل الشريك يفشل بلا أي تغيير",
          bool(err) and sz["c2"][0] == 3.0 and sz["a2"][0] == 3.0,
          err or str(sz))

def load_playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError:
        pass
    # بلا اعتماد على HOME (فحوص قبل الدفع تعمل بـHOME فارغ):
    # مساحة العمل نسبةً لموضع هذا الملف داخل الريبو المحلي
    ws = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
    home = os.path.expanduser("~")
    roots = [ws, os.path.join(home, "workspace")]
    cands = []
    for root in roots:
        cands += sorted(glob.glob(os.path.join(
            root, "tools", "ui-test", "venv", "lib",
            "python*", "site-packages")))
    for cand in cands:
        if cand not in sys.path:
            sys.path.insert(0, cand)
        try:
            from playwright.sync_api import sync_playwright
            return sync_playwright
        except ImportError:
            continue
    return None

def chrome_path():
    ws = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
    home = os.path.expanduser("~")
    for cand in [os.environ.get("CHROME_PATH") or "",
                 os.path.join(ws, "tools", "ui-test",
                              "chrome-headless-shell-linux64",
                              "chrome-headless-shell"),
                 os.path.join(home, "workspace", "tools", "ui-test",
                              "chrome-headless-shell-linux64",
                              "chrome-headless-shell"),
                 "/opt/meta-chromium/chrome"]:
        if cand and os.path.isfile(cand):
            return cand
    return None

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]; s.close(); return port

def wait_for(fn, timeout=30.0, step=0.25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            v = fn()
        except Exception:
            v = None
        if v:
            return v
        time.sleep(step)
    return None

def browser_checks(td):
    sync_playwright = load_playwright()
    exe = chrome_path()
    if sync_playwright is None or exe is None:
        if os.environ.get("CI"):
            print("[تخطي معلن] لا Playwright/Chrome في CI — "
                  "فحص المتصفح يعمل محليًا قبل الدفع", flush=True)
            return
        check("Playwright وChrome متاحان محليًا", False,
              f"playwright={bool(sync_playwright)} chrome={exe}")
        return
    ppath = os.path.join(td, "project.json")
    with open(ppath, "w", encoding="utf-8") as f:
        json.dump(project_dict(), f, ensure_ascii=False)
    port = free_port()
    server = subprocess.Popen(
        [sys.executable, PROG, "واجهة", "--project", ppath,
         "--out", td, "--base", td, "--port", str(port)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        ok = wait_for(lambda: urllib.request.urlopen(
            f"http://127.0.0.1:{port}/", timeout=3).status == 200, 60)
        check("خادم الواجهة يعمل للاختبار", bool(ok))
        if not ok:
            return
        errors = []
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=exe,
                args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
            page = browser.new_page(viewport={"width": 1366, "height": 768})
            page.on("console", lambda m: errors.append(f"{m.type}: {m.text}")
                    if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
            page.wait_for_selector('#tlDetail .clip[data-clip-id="c2"]',
                                   timeout=60000)
            page.wait_for_timeout(1500)
            # بلا تحديد: المنزلق معطل، وPosition/Rotation/Crop معطلة+قريباً
            st = page.evaluate("""() => {
              const z = document.getElementById('rzZoom');
              const soon = ['rzPosX','rzPosY','rzRot','rzCropRatio',
                'rzCropL','rzCropR','rzCropT','rzCropB'].map(id => {
                  const e = document.getElementById(id);
                  const row = e ? e.closest('.rzSliderRow') : null;
                  return {id, disabled: !!(e && e.disabled),
                          soon: !!(row && row.textContent.includes('قريباً'))}});
              return {zoomDisabled: !!(z && z.disabled),
                      zoomValue: z ? z.value : null, soon,
                      sel: (typeof SEL !== 'undefined' && SEL) ? SEL.id : null}}""")
            check("بلا تحديد منزلق الزوم معطّل (بلا fallback)",
                  st["zoomDisabled"] and st["sel"] is None, str(st))
            check("Position/Rotation/Crop معطلة وبجانبها قريباً",
                  all(x["disabled"] and x["soon"] for x in st["soon"]),
                  str(st["soon"]))
            # اختيار الكليب الثاني في التفصيلي
            clip = page.locator('#tlDetail .clip[data-clip-id="c2"]').first
            box = clip.bounding_box()
            page.mouse.click(box["x"] + box["width"] / 2,
                             box["y"] + box["height"] / 2)
            page.wait_for_timeout(800)
            st = page.evaluate("""() => {
              const z = document.getElementById('rzZoom');
              return {sel: (typeof SEL !== 'undefined' && SEL) ? SEL.id : null,
                      av: window.__rzAvSelectState
                        ? window.__rzAvSelectState().clipId : null,
                      zoomDisabled: !!(z && z.disabled),
                      zoomValue: z ? z.value : null}}""")
            check("نقر c2 يضبط مصدر التحديد الواحد SEL=c2",
                  st["sel"] == "c2" and st["av"] == "c2", str(st))
            check("المنزلق مفعّل ويعرض قيمة c2 (100 لا قيمة c1)",
                  not st["zoomDisabled"] and st["zoomValue"] == "100", str(st))
            # زوم 200% يعدّل c2 فقط
            page.evaluate("""() => {const e = document.getElementById('rzZoom');
              e.value = '200';
              e.dispatchEvent(new Event('change', {bubbles: true}))}""")
            ok = wait_for(lambda: starts_zooms(ppath)["c2"][1] == 2.0, 30)
            sz = starts_zooms(ppath)
            check("زوم Inspector 200% كتب zoom=2 في c2 فقط",
                  bool(ok) and sz["c1"][1] == 1.5, str(sz))
            page.wait_for_timeout(1000)
            # سحب c2 ثم تراجع واحد
            clip = page.locator('#tlDetail .clip[data-clip-id="c2"]').first
            box = clip.bounding_box()
            cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(cx, cy); page.mouse.down()
            page.wait_for_timeout(250)
            page.mouse.move(cx - 120, cy, steps=20)
            page.wait_for_timeout(300); page.mouse.up()
            ok = wait_for(lambda: starts_zooms(ppath)["c2"][0] != 3.0
                          and starts_zooms(ppath)["a2"][0]
                          == starts_zooms(ppath)["c2"][0], 30)
            sz = starts_zooms(ppath)
            check("سحب c2 نقل c2 وa2 معًا لنفس البداية",
                  bool(ok) and sz["c1"][0] == 0.0 and sz["a1"][0] == 0.0,
                  str(sz))
            page.wait_for_timeout(800)
            page.evaluate("() => {if (document.activeElement) "
                          "document.activeElement.blur()}")
            page.keyboard.press("Control+z")
            ok = wait_for(lambda: starts_zooms(ppath)["c2"][0] == 3.0
                          and starts_zooms(ppath)["a2"][0] == 3.0, 30)
            sz = starts_zooms(ppath)
            check("Ctrl+Z واحدة أعادت c2 وa2 معًا",
                  bool(ok), str(sz))
            check("بلا أخطاء console في المتصفح", not errors, str(errors[:5]))
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()

def main():
    with tempfile.TemporaryDirectory() as td:
        make_media(td)
        server_checks(td)
        browser_checks(td)
    print("المجموع:", "الكل ناجح" if not fails else f"{len(fails)} فاشل: {fails}")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
