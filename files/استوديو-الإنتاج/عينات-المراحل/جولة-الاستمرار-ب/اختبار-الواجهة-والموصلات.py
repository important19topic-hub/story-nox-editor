#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار فعلي: خادم التايملاين عبر HTTP (صفحة 200 + حفظ ملاحظة + بروكسي Range)
وبوابة موصلات.py (حظر مدفوع افتراضيًا + fallback محلي). يكتب proof.json بجانبه."""
import importlib.util, json, os, subprocess, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
PORT = 8877
BASE = f"http://127.0.0.1:{PORT}"
NOTES = os.path.join(HERE, "ملاحظات-اختبار.json")
proof, failures = {}, []


def check(name, ok, detail=""):
    proof[name] = {"ok": bool(ok), "detail": detail}
    print(("✓" if ok else "✗"), name, detail)
    if not ok:
        failures.append(name)


def req(path, data=None, headers=None):
    r = urllib.request.Request(BASE + path,
                               data=json.dumps(data).encode() if data is not None else None,
                               headers={"Content-Type": "application/json", **(headers or {})},
                               method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def load_mod(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STUDIO, filename))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def main():
    if os.path.exists(NOTES):
        os.remove(NOTES)
    # F4: القانوني برنامج.py؛ قدرات التايملاين القديمة عبر routes منقولة
    srv = subprocess.Popen([sys.executable, os.path.join(STUDIO, "البرنامج-النهائي", "برنامج.py"), "واجهة",
                            "--port", str(PORT), "--legacy-notes", NOTES],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(60):
            try:
                code, _, _ = req("/api/health"); break
            except Exception:
                time.sleep(0.5)
        code, _, body = req("/")
        check("صفحة التايملاين HTTP 200", code == 200 and "تايملاين" in body.decode(),
              f"code={code} bytes={len(body)}")
        code, _, body = req("/api/sample-timeline")
        tl = json.loads(body)
        ids = [t["id"] for t in tl["tracks"]]
        counts = {t["id"]: len(t["clips"]) for t in tl["tracks"]}
        check("المسارات الخمسة", ids == ["caption", "broll", "video", "audio", "cut"],
              f"ids={ids} clips={counts} duration={tl['duration']}")
        check("كابشن وبروول وقص مقترح غير فارغة",
              counts["caption"] >= 1 and counts["broll"] >= 1 and counts["cut"] >= 1, str(counts))

        code, _, body = req("/api/legacy/notes", {"time": 6.54, "text": "ملاحظة اختبار M: راجع نبرة الخوف هنا"})
        note = json.loads(body)
        check("حفظ ملاحظة بتوقيت HTTP 201", code == 201 and note["time"] == 6.54,
              f"code={code} note={note}")
        code, _, body = req("/api/legacy/notes")
        saved = json.loads(body)
        with open(NOTES, encoding="utf-8") as _f:
            on_disk = json.load(_f)
        check("الملاحظة محفوظة JSON على القرص",
              len(saved) == 1 and on_disk[0]["text"].startswith("ملاحظة اختبار M"),
              f"api={len(saved)} disk={len(on_disk)} file={NOTES}")
        code, _, _ = req("/api/legacy/notes", {"time": 1, "text": "  "})
        check("رفض ملاحظة فارغة 400", code == 400, f"code={code}")

        code, headers, body = req("/proxy.mp4", headers={"Range": "bytes=0-99"})
        check("بروكسي Range 206", code == 206 and len(body) == 100
              and headers.get("Content-Range", "").startswith("bytes 0-99/"),
              f"code={code} range={headers.get('Content-Range')}")
        proxy = [f for f in os.listdir(HERE) if f.startswith("بروكسي-معاينة-")][0]
        probe = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
             "-show_entries", "stream=codec_type,width,height", "-of", "json",
             os.path.join(HERE, proxy)], capture_output=True, text=True).stdout)
        dur = float(probe["format"]["duration"])
        check("بروكسي قابل للفك ومحاذٍ للخام", abs(dur - tl["duration"]) < 0.3,
              f"proxy={proxy} duration={dur} size={probe['format']['size']} streams={probe['streams']}")
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except subprocess.TimeoutExpired:
            srv.kill()

    conn = load_mod("موصلات", "موصلات.py")
    st = {c["id"]: c for c in conn.status()}
    check("حالة الموصلات الستة", set(st) == {"runway", "vidiq", "canva", "descript", "krea", "woopsocial"}
          and st["runway"]["reserve_needs_explicit_permission"]
          and all(st[k]["awaiting_user_connection"] for k in st if k != "runway"),
          "; ".join(f"{k}={v['status']}" for k, v in st.items()))
    try:
        conn.guard("runway"); blocked = False
    except conn.PaidCallBlocked:
        blocked = True
    check("بوابة Runway تحظر المدفوع افتراضيًا", blocked)
    check("إذن صريح يمرّر Runway", conn.guard("runway", explicit_permission=True)["id"] == "runway")
    try:
        conn.guard("vidiq", explicit_permission=True); awaiting = False
    except conn.ConnectorNotConnected:
        awaiting = True
    check("vidIQ بانتظار ربط المستخدم حتى مع إذن", awaiting)
    r1 = conn.route("transcription")
    r2 = conn.route("video_generation")
    r3 = conn.route("video_generation", explicit_permission=True)
    check("fallback محلي عند غياب الربط/الإذن",
          r1["via"] == "local_fallback" and "faster-whisper" in r1["fallback"]
          and r2["via"] == "local_fallback", f"transcription={r1} video={r2}")
    check("توجيه للموصل عند الإذن الصريح", r3["via"] == "connector" and r3["connector"] == "runway", str(r3))
    bad = os.path.join(HERE, "موصلات-سرية-اختبار.json")
    json.dump({"connectors": [{"id": "x", "api_key": "لا"}], "policy": {}}, open(bad, "w"))
    try:
        conn.load_config(bad); rejected = False
    except ValueError:
        rejected = True
    os.remove(bad)
    check("رفض أي سر في ملف الموصلات", rejected)

    proof["all_ok"] = not failures
    with open(os.path.join(HERE, "proof.json"), "w", encoding="utf-8") as f:
        json.dump(proof, f, ensure_ascii=False, indent=1)
    print("النتيجة:", "كل الاختبارات ناجحة ✓" if not failures else f"فشل: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
