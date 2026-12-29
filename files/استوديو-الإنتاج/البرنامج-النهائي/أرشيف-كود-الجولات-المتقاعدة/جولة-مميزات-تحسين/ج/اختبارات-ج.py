#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة ج: إصلاح سحب DOM/HTTP + فصول من كابشن + منصات دفعة.
بلا متصفح مستخدم: node --check + DOM وهمي + HTTP محلي على نسخة مشروع."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")
SAMPLES = os.path.join(HERE, "عينات")
os.makedirs(SAMPLES, exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "features", os.path.join(FINAL, "مميزات-تحرير.py"))
feat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(feat)

CHECKS = []


def ok(name, cond, extra=""):
    CHECKS.append({"name": name, "ok": bool(cond), "extra": str(extra)[:300]})
    print(("✓ " if cond else "✗ ") + name + (f" — {extra}" if extra and not cond else ""))


# ------------------------------------------------ 1) عيب HTML الأصلي وإصلاحه
prog_src = open(os.path.join(FINAL, "برنامج.py"), encoding="utf-8").read()
import re
html = re.search(r'HTML = """(.*?)"""', prog_src, re.S).group(1)
ok("HTML القائم فيه <script> متداخل (2 فتح/1 إغلاق)",
   html.count("<script>") == 2 and html.count("</script>") == 1,
   f"{html.count('<script>')}/{html.count('</script>')}")
before = feat.validate_js(html)
ok("JS القائم يفشل تحليلًا بـnode --check (الواجهة ميتة فعليًا)",
   before["ok"] is False, before)
patched, rep = feat.patch_html(html)
ok("patch_html أزال المتداخل واستبدل السحب",
   rep["nested_script_removed"] == 1 and rep["drag_replaced"]
   and rep["script_open"] == 1 and not rep["has_old_lane_at_point"], rep)
after = feat.validate_js(patched)
ok("JS بعد الإصلاح يمر node --check", after["ok"] is True, after)
again, rep2 = feat.patch_html(patched)
ok("patch_html idempotent", again == patched and rep2["already_patched"])
with open(os.path.join(SAMPLES, "واجهة-بعد-الإصلاح.html"), "w",
          encoding="utf-8") as f:
    f.write(patched)

# ------------------------------------------------ 2) محاكاة أحداث DOM
p = subprocess.run(["node", os.path.join(HERE, "اختبار-سحب-dom.js"),
                    os.path.join(FINAL, "مميزات-تحرير.py")],
                   capture_output=True, text=True, timeout=60)
dom = json.loads(p.stdout or "{}")
ok(f"محاكاة DOM للسحب/القص ({dom.get('passed')}/{dom.get('total')})",
   p.returncode == 0 and dom.get("ok"),
   [c for c in dom.get("checks", []) if not c["ok"]])
json.dump(dom, open(os.path.join(SAMPLES, "نتائج-سحب-dom.json"), "w",
                    encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------ 3) HTTP: خادم البرنامج نفسه
# نسخة مشروع العينة في مجلدنا (لا نلمس الأصل) + مصادرها
for name in ("مشروع-صغير.json", "خام-صغير.mp4", "بطاقة-باب.png"):
    shutil.copyfile(os.path.join(FINAL, "عينة", name),
                    os.path.join(SAMPLES, name))
sock = socket.socket(); sock.bind(("127.0.0.1", 0))
port = sock.getsockname()[1]; sock.close()
server = subprocess.Popen(
    [sys.executable, os.path.join(FINAL, "برنامج.py"), "واجهة",
     "--project", os.path.join(SAMPLES, "مشروع-صغير.json"),
     "--out", os.path.join(SAMPLES, "ناتج-واجهة"), "--port", str(port)],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
base = f"http://127.0.0.1:{port}"


def req(path, body=None):
    r = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw.startswith("{") else raw)


try:
    for _ in range(50):
        try:
            req("/api/health"); break
        except Exception:
            time.sleep(0.2)
    _, served = req("/")
    ok("HTTP: الصفحة المقدَّمة تحمل عيب <script> المتداخل نفسه",
       served.count("<script>") == 2, served.count("<script>"))
    _, tl = req("/api/timeline")
    tracks = {t["id"]: [c["id"] for c in t["clips"]] for t in tl["tracks"]}
    ok("HTTP: تايملاين العينة (رئيسي/تراكب/كابشن)",
       tracks.get("رئيسي") == ["خام-1"] and "باب" in tracks.get("تراكب", []),
       tracks)
    # سحب بين المسارات كما يرسله attachDragX المصلح: صورة باب تراكب->رئيسي
    code, r = req("/api/edit", {"op": "move_track", "clip_id": "باب",
                                "track_id": "رئيسي", "start": 0.3})
    ok("HTTP move_track صورة إلى مسار فيديو آخر", code == 200 and r["ok"], r)
    # قص حافة كما يرسله السحب: نهاية خام-1 delta=-0.5
    code, r = req("/api/edit", {"op": "trim", "clip_id": "خام-1",
                                "edge": "end", "delta": -0.5})
    ok("HTTP trim نهاية applied=-0.5 ومدة 3.5",
       code == 200 and r["applied_delta"] == -0.5 and r["duration"] == 3.5, r)
    code, r = req("/api/edit", {"op": "undo"})
    ok("HTTP undo يعيد القص", code == 200 and r["ok"], r)
    _, tl = req("/api/timeline")
    main = next(t for t in tl["tracks"] if t["id"] == "رئيسي")
    ok("HTTP: باب على رئيسي وخام-1 عاد 4ث بعد undo",
       {c["id"]: c["duration"] for c in main["clips"]} ==
       {"خام-1": 4.0, "باب": 3.4}, main["clips"])
finally:
    server.terminate()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        server.kill()

# ------------------------------------------------ 4) فصول من كابشن
caps = [
    {"start": 0.2, "end": 3.0, "text": "لا تفتح **الباب** مهما سمعت"},
    {"start": 3.4, "end": 6.0, "text": "الطرقة تعرف اسمك الليلة"},
    {"start": 6.4, "end": 9.5, "text": "كنت وحدي في البيت القديم"},
    {"start": 12.0, "end": 15.0, "text": "بعدها سمعت خطوات في الممر"},   # صمت 2.5
    {"start": 15.4, "end": 19.0, "text": "الخطوات وقفت عند باب غرفتي"},
    {"start": 19.4, "end": 23.0, "text": "ثم طرقة واحدة بطيئة جدًا"},
    {"start": 23.6, "end": 27.0, "text": "# من يقف خلف الباب"},          # صريح
    {"start": 27.4, "end": 31.0, "text": "الصوت قال اسمي بصوت أمي"},
    {"start": 31.4, "end": 35.0, "text": "لكن أمي نائمة في الغرفة الثانية"},
    {"start": 37.5, "end": 41.0, "text": "فجأة انطفأ نور الممر كله"},   # صمت 2.5
    {"start": 41.4, "end": 45.0, "text": "ورأيت ظلًا أطول من الباب"},
    {"start": 45.4, "end": 49.0, "text": "الظل تحرك قبل أن أتحرك"},
    {"start": 49.4, "end": 53.0, "text": "هربت إلى الشارع حافيًا"},
]
res = feat.write_chapters(caps, SAMPLES, duration=54.0)
ch = res["chapters"]
ok("فصول: 4 فصول (بداية/صمت/صريح/صمت)",
   len(ch) == 4 and [c["reason"] for c in ch] ==
   ["بداية", "صمت 2.5ث", "عنوان صريح", "صمت 2.5ث"], ch)
ok("فصول: أول فصل 0 وعنوان صريح محفوظ وكل فصل ≥10ث",
   ch[0]["start"] == 0 and ch[2]["title"] == "من يقف خلف الباب"
   and all(c["duration"] >= 10 for c in ch), ch)
ok("فصول يوتيوب نصية تبدأ 00:00",
   res["youtube_text"].startswith("00:00 ") and "00:23 من يقف" in res["youtube_text"],
   res["youtube_text"])
ok("لا تحذيرات فصول على عينة سليمة", res["warnings"] == [], res["warnings"])
short = feat.build_chapters(caps[:3], duration=9.5)
ok("فصول قصيرة: تحذير <3 فصول صريح لا إخفاء",
   any("3 فأكثر" in w for w in short["warnings"]), short["warnings"])
proj = read_json(os.path.join(FINAL, "عينة", "مشروع-صغير.json"))
from_proj = feat.captions_from(proj)
ok("كابشن من dict مشروع موحّد (كليبان نصيان)",
   len(from_proj) == 2 and from_proj[0]["text"] == "لا تفتح الباب", from_proj)
master = os.path.join(FINAL, "عينة", "نهائي-صغير.mp4")
emb = feat.embed_chapters(master, res,
                          os.path.join(SAMPLES, "نهائي-بفصول.mp4"))
ok("دمج فصول ffmetadata في mp4 والتحقق ffprobe (4 عناوين)",
   emb["embedded"] == 4 and emb["titles"][2] == "من يقف خلف الباب", emb)

# ------------------------------------------------ 5) منصات دفعة واحدة
small = {"يوتيوب": (640, 360), "شورتس": (360, 640),
         "تيك-توك": (360, 640), "مربع": (480, 480)}
man = feat.export_platforms(master, os.path.join(SAMPLES, "منصات"),
                            mode="blurpad", size_override=small)
ok("منصات blurpad: 4 نسخ ok بمقاسات مطابقة",
   man["ok"] and len(man["results"]) == 4
   and all((r["width"], r["height"]) == small[r["platform"]]
           for r in man["results"]), man["results"])
man2 = feat.export_platforms(master, os.path.join(SAMPLES, "منصات"),
                             mode="blurpad", size_override=small)
ok("منصات إعادة تشغيل: الكل skipped بالبصمة",
   all(r.get("skipped") for r in man2["results"]), man2["results"])
crop = feat.export_platforms(master, os.path.join(SAMPLES, "منصات-قص"),
                             presets=("شورتس",), mode="crop",
                             size_override={"شورتس": (360, 640)})
ok("منصات crop: نسخة واحدة ok", crop["ok"], crop["results"])
try:
    feat.export_platforms(master, SAMPLES, presets=("منصة-وهمية",))
    ok("منصة مجهولة تُرفض", False)
except ValueError:
    ok("منصة مجهولة تُرفض", True)
try:
    feat.feature_op({"op": "platforms"}, master=None)
    ok("feature_op بلا ماستر يُرفض", False)
except ValueError:
    ok("feature_op بلا ماستر يُرفض", True)

failed = [c for c in CHECKS if not c["ok"]]
summary = {"total": len(CHECKS), "passed": len(CHECKS) - len(failed),
           "failed": failed, "checks": CHECKS}
json.dump(summary, open(os.path.join(SAMPLES, "نتائج-اختبارات-ج.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"\n{summary['passed']}/{summary['total']} ناجحة")
sys.exit(1 if failed else 0)
