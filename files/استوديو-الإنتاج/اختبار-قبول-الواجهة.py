#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار قبول الواجهة: يشغّل البرنامج ويستخدمه من متصفح Chrome حقيقي.

الاستعمال (من أي مكان):
    python3 اختبار-قبول-الواجهة.py --repo /path/to/story-nox-editor
    ... --group bugs   (الأعطال فقط، الافتراضي)
    ... --group ui     (معايير الشكل الاحترافي)
    ... --group all
يحتاج: ffmpeg و playwright و Google Chrome. رمز الخروج 0 = مقبول.
"""
import argparse, contextlib, glob, json, os, socket, subprocess
import sys, tempfile, time, urllib.request
from playwright.sync_api import sync_playwright

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(("[ناجح] " if ok else "[فاشل] ") + name + (f" — {detail}" if detail else ""))


def make_video(path):
    """8 ثوانٍ: أحمر ثم أزرق مع نغمة، ووسوم ألوان bt709."""
    bt709 = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y",
         "-f", "lavfi", "-i", "color=red:s=640x360:r=30:d=4",
         "-f", "lavfi", "-i", "color=blue:s=640x360:r=30:d=4",
         "-f", "lavfi", "-i", "sine=f=440:d=8",
         "-filter_complex",
         "[0][1]concat=n=2:v=1:a=0,format=yuv420p,"
         "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]",
         "-map", "[v]", "-map", "2:a", "-c:v", "libx264", *bt709, "-c:a", "aac", path],
        check=True)


def clip(cid, kind, start, src_in, src_out):
    return {"id": cid, "kind": kind, "source": "src.mp4", "timeline_start": start,
            "source_in": src_in, "source_out": src_out, "duration": None, "text": "",
            "opacity": 1.0, "gain_db": 0.0, "scale": 1.0, "zoom": 1.0}


def make_project():
    def track(tid, kind, z, clips):
        return {"id": tid, "kind": kind, "z_order": z, "muted": False,
                "hidden": False, "clips": clips}
    return {"schema": "story-nox-unified/2", "name": "قبول", "style": "horror_cold",
            "timeline": {"width": 1280, "height": 720, "fps": 30, "tracks": [
                track("فيديو-رئيسي", "video", 0,
                      [clip("c1", "video", 0.0, 0.0, 4.0), clip("c2", "video", 4.0, 4.0, 8.0)]),
                track("صوت", "audio", 1,
                      [clip("a1", "audio", 0.0, 0.0, 4.0), clip("a2", "audio", 4.0, 4.0, 8.0)])]},
            "captions": {}, "audio": {}, "export": {"targets": ["draft"]}, "notes": [],
            "broll": [], "house_spec": {}, "edit_requests": [], "approvals": {},
            "provenance": {}}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def app(program, browser, size=(1366, 768)):
    """مشروع جديد + خادم جديد + صفحة جديدة، حتى لا يؤثر سيناريو على آخر."""
    with tempfile.TemporaryDirectory() as td:
        make_video(os.path.join(td, "src.mp4"))
        project = os.path.join(td, "project.json")
        with open(project, "w", encoding="utf-8") as f:
            json.dump(make_project(), f, ensure_ascii=False)
        port = free_port()
        url = f"http://127.0.0.1:{port}"
        log = open(os.path.join(td, "server.log"), "w")
        server = subprocess.Popen(
            [sys.executable, program, "واجهة", "--project", project, "--out",
             os.path.join(td, "out"), "--base", td, "--port", str(port)],
            cwd=os.path.dirname(program), stdout=log, stderr=log,
            env={**os.environ, "HOME": td})
        page = None
        try:
            for _ in range(120):
                with contextlib.suppress(OSError):
                    urllib.request.urlopen(url, timeout=2).close()
                    break
                if server.poll() is not None:
                    raise RuntimeError("الخادم توقف عند التشغيل")
                time.sleep(0.5)
            page = browser.new_page(viewport={"width": size[0], "height": size[1]})
            page.errors = []
            page.on("pageerror", lambda e: page.errors.append(str(e)[:150]))
            page.route("**/*", lambda r: r.continue_()
                       if r.request.url.startswith(url) else r.abort())
            page.goto(url, timeout=90000)
            page.wait_for_selector('#tlDetail .clip[data-clip-id="c2"]', timeout=60000)
            page.wait_for_function(
                "()=>document.getElementById('vid').readyState>=2", timeout=60000)
            page.wait_for_timeout(2500)

            def saved():
                with open(project, encoding="utf-8") as f:
                    data = json.load(f)
                return {c["id"]: c for t in data["timeline"]["tracks"] for c in t["clips"]}

            yield page, saved
        finally:
            if page:
                page.close()
            server.terminate()
            server.wait(timeout=20)
            log.close()


def the_clip(page, cid):
    return page.locator(f'#tlDetail .clip[data-clip-id="{cid}"]').first


def set_zoom(page, value):
    page.evaluate(
        "v=>{const e=document.getElementById('rzZoom');if(e.disabled)return;e.value=v;"
        "e.dispatchEvent(new Event('input',{bubbles:true}));"
        "e.dispatchEvent(new Event('change',{bubbles:true}))}", str(value))
    page.wait_for_timeout(3500)


def zooms(saved):
    return {k: v["zoom"] for k, v in saved().items() if v["kind"] == "video"}


def starts(saved):
    return {k: v["timeline_start"] for k, v in saved().items()}


def bugs(program, browser):
    with app(program, browser) as (page, saved):
        check("الزوم معطل بلا كليب محدد",
              page.evaluate("()=>document.getElementById('rzZoom').disabled"))
        set_zoom(page, 200)
        check("بلا تحديد لا يتغير أي كليب", set(zooms(saved).values()) == {1.0}, str(zooms(saved)))

    with app(program, browser) as (page, saved):
        the_clip(page, "c2").click()
        page.wait_for_timeout(1500)
        set_zoom(page, 200)
        check("الزوم يطبق على الكليب المحدد c2 فقط",
              zooms(saved) == {"c1": 1.0, "c2": 2.0}, str(zooms(saved)))

    with app(program, browser) as (page, saved):
        box = the_clip(page, "c2").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x - 150, y, steps=15)
        page.mouse.up()
        page.wait_for_timeout(3500)
        s = starts(saved)
        check("السحب ينقل الصورة وصوتها معا", s["c2"] != 4.0 and s["c2"] == s["a2"], str(s))
        page.keyboard.press("Control+z")
        page.wait_for_timeout(3000)
        s = starts(saved)
        check("تراجع واحد يعيد الصورة والصوت", s["c2"] == 4.0 and s["a2"] == 4.0, str(s))

    with app(program, browser) as (page, saved):
        t0 = page.evaluate("()=>document.getElementById('vid').currentTime")
        page.evaluate("()=>document.getElementById('vid').play()")
        page.wait_for_timeout(2000)
        t1, audio = page.evaluate(
            "()=>{const v=document.getElementById('vid');"
            "return [v.currentTime,v.webkitAudioDecodedByteCount]}")
        check("التشغيل يتقدم", t1 - t0 > 1.0, f"{t0:.2f} -> {t1:.2f}")
        check("المعاينة فيها صوت", audio > 0, f"{audio} bytes")
        check("لا أخطاء JavaScript", not page.errors, "; ".join(page.errors[:3]))


def ui(program, browser):
    for size in ((1366, 768), (1920, 1080)):
        tag = f"{size[0]}x{size[1]}"
        with app(program, browser, size) as (page, _):
            dock = page.locator("#rzTimelineDock").bounding_box()
            check(f"{tag}: التايملاين داخل الشاشة",
                  dock["y"] + dock["height"] <= size[1] + 1, f"ينتهي عند {dock['y']+dock['height']:.0f}")
            for cid, minimum in (("c1", 40), ("a1", 32)):
                h = the_clip(page, cid).bounding_box()["height"]
                check(f"{tag}: ارتفاع {cid} لا يقل عن {minimum}px", h >= minimum, f"{h:.0f}px")
            small = page.evaluate(
                "()=>[...document.querySelectorAll('button')].filter(b=>{"
                "const r=b.getBoundingClientRect();return r.width&&r.height&&r.top<innerHeight&&"
                "(r.height<24||parseFloat(getComputedStyle(b).fontSize)<11)}).length")
            check(f"{tag}: لا أزرار أصغر من 24px أو خط أصغر من 11px", small == 0, f"{small} زر")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--group", choices=("bugs", "ui", "all"), default="bugs")
    args = ap.parse_args()
    found = glob.glob(os.path.join(os.path.abspath(args.repo), "files", "*",
                                   "البرنامج-النهائي", "برنامج.py"))
    if not found:
        sys.exit("لم أجد برنامج.py تحت --repo")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        for name, group in (("bugs", bugs), ("ui", ui)):
            if args.group in (name, "all"):
                print(f"===== {name} =====")
                try:
                    group(found[0], browser)
                except Exception as e:
                    check(f"مجموعة {name} اكتملت", False, f"{type(e).__name__}: {str(e)[:200]}")
        browser.close()
    print(f"المجموع: {sum(results)}/{len(results)}")
    sys.exit(0 if results and all(results) else 1)


if __name__ == "__main__":
    main()
