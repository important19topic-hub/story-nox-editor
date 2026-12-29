#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات التايملاين في كل الصفحات — HTTP فعلي على نسخة مؤقتة.

يثبت: display_tracks تفصيلي V4/V3/V2/A2/V1/A1 (V3 عناوين T)، فصل
الصوت المضمّن كليبًا مشتقًا مرتبطًا، اقتران صوت حقيقي بلا اشتقاق،
تفاصيل (كي فريم/مؤثرات/انتقال) من بيانات فعلية فقط، موجة لكل كليب
من قمم مصدره، رؤوس مسارات قفل/كتم/إخفاء محفوظة وقفل يرفض التحرير،
وMAP/SLOTS/grid تحمل timeline في الصفحات الثمانية بعقدة #tl واحدة
تنتقل (نفس البيانات والplayhead). اللقط البصري الحي unverified (R7).
التشغيل: python3 اختبارات-تايملاين-كل-الصفحات.py"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import copy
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
TMP = os.path.join(HERE, "مؤقت-اختبار-تايملاين-كل-الصفحات")
spec = importlib.util.spec_from_file_location(
    "final_program_tlall", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_tlall"] = prog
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
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def jhttp(base, path, body=None):
    code, raw = http(base, path, body)
    return code, json.loads(raw)


PAGES = ["media", "photo", "cut", "edit", "fusion", "color",
         "fairlight", "deliver"]


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    for f in ("مشروع-صغير.json", "خام-صغير.mp4", "بطاقة-باب.png"):
        shutil.copy(os.path.join(HERE, "عينة", f), os.path.join(TMP, f))
    state = prog.UiState(os.path.join(TMP, "مشروع-صغير.json"),
                         os.path.join(TMP, "ناتج"), base_dir=TMP)
    srv = prog.make_server(state, port=0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        code, raw = http(base, "/")
        html = raw.decode("utf-8")
        check("الواجهة 200", code == 200)
        # --- التايملاين في الصفحات الثمانية: MAP + SLOTS + grid + عقدة واحدة
        check("MAP: timeline في الصفحات الثمانية",
              html.count("timeline:['timeline']") == 8,
              html.count("timeline:['timeline']"))
        slots = dict(re.findall(
            r"(media|photo|cut|edit|fusion|color|fairlight|deliver):"
            r"\[([^\]]*)\]", html.split("var SLOTS=")[1].split("};")[0]))
        check("SLOTS: كل صفحة فيها خانة timeline",
              set(slots) == set(PAGES)
              and all("'timeline'" in v for v in slots.values()), slots)
        for page in PAGES:
            m = re.search(r'\.rzPage\[data-rz-page="' + page
                          + r'"\]\{[^}]*grid-template-areas:([^}]*)\}', html)
            check(f"grid {page}: صف timeline أسفل مساحة العمل",
                  bool(m) and '"timeline' in m.group(1)
                  and m.group(1).index('"timeline')
                  < m.group(1).index('"out'), m.group(1) if m else "لا grid")
        check("عقدة #tl واحدة تنتقل بين الصفحات (نفس البيانات/playhead)",
              html.count('id="tl"') == 1 and "timeline:cardOf('tl')" in html
              and "syncPlayhead()" in html)
        check("playhead أحمر + مسطرة تايم كود + مقابض قص",
              "#playhead{background:#e33" in html and "__tlTc" in html
              and "handle hstart" in html and "handle hend" in html)
        check("رؤوس مسارات بأزرار حالة + شارات + ربط + موجة كليب",
              "trackHead" in html and "data-track-state" in html
              and "dataset.trackState=field" in html
              and "trackButtons:function(kind){" in html
              and "track_state" in html and "clipBadges" in html
              and "markLinked" in html and "waveClip" in html
              and "/api/waveform?clip_id=" in html)
        # JS كل الكتل تُحلَّل في node (لا خطأ صياغة يقتل الواجهة)
        scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
        r = subprocess.run(
            ["node", "-e",
             "let d='';process.stdin.on('data',c=>d+=c).on('end',()=>{"
             "let bad=0;JSON.parse(d).forEach(x=>{try{new Function(x)}"
             "catch(e){bad++;console.log(e.message)}});"
             "console.log('bad='+bad)})"],
            input=json.dumps(scripts), capture_output=True, text=True)
        check("كل كتل JS تُحلَّل بلا خطأ", "bad=0" in r.stdout,
              r.stdout + r.stderr)
        # --- نموذج العرض من الخادم
        code, tl = jhttp(base, "/api/timeline")
        disp = tl["display_tracks"]
        check("display_tracks تفصيلي V4,V3,V2,A2,V1,A1",
              [t["slot"] for t in disp]
              == ["V4", "V3", "V2", "A2", "V1", "A1"],
              [t["slot"] for t in disp])
        by_slot = {t["slot"]: t for t in disp}
        check("V1=رئيسي وV2=تراكب وV3=كابشن عناوين (مسارات حقيقية)",
              by_slot["V1"]["name"] == "رئيسي" and by_slot["V1"]["real"]
              and by_slot["V2"]["name"] == "تراكب"
              and by_slot["V3"]["name"] == "كابشن"
              and by_slot["V3"]["role"] == "caption")
        check("V4/A2 فارغة معلنة scaffold بلا كليبات مدّعاة",
              all(not by_slot[s]["real"] and not by_slot[s]["clips"]
                  for s in ("V4", "A2")))
        a1 = by_slot["A1"]
        check("A1 صوت مشتق مرتبط منفصل عن صورة V1",
              a1["derived"] and len(a1["clips"]) == 1
              and a1["clips"][0]["kind"] == "audio"
              and a1["clips"][0]["derived"] is True
              and a1["clips"][0]["link_id"] == "link:خام-1"
              and by_slot["V1"]["clips"][0]["link_id"] == "link:خام-1"
              and a1["clips"][0]["start"]
              == by_slot["V1"]["clips"][0]["start"])
        door = by_slot["V2"]["clips"][0]
        check("تفاصيل فعلية فقط: باب شفافية/حجم، بلا انتقال/كي فريم مدّعى",
              door["details"]["effects"] == ["شفافية 0.96", "حجم 0.62"]
              and door["details"]["transition"] is None
              and door["details"]["keyframes"] == 0, door["details"])
        # موجة الكليب المشتق من مصدر الفيديو نفسه
        code, w = jhttp(base, "/api/waveform?clip_id="
                        + urllib.request.quote("خام-1"))
        check("موجة كليب الصوت من قمم فعلية لمصدره",
              code == 200 and len(w["peaks"]) > 10
              and max(w["peaks"]) > 0 and w["clip_id"] == "خام-1",
              f"{code} peaks={len(w.get('peaks', []))}")
        code, w2 = jhttp(base, "/api/waveform?clip_id="
                         + urllib.request.quote("غير-موجود"))
        check("موجة كليب مجهول خطأ معلن", code in (400, 500), code)
        code, w3 = jhttp(base, "/api/waveform")
        check("موجة بلا clip_id كما كانت (توافق)", code == 200
              and "peaks" in w3)
        # --- رؤوس المسارات: كتم/إخفاء/قفل محفوظة + قفل يرفض التحرير
        code, r = jhttp(base, "/api/edit",
                        {"op": "track_state", "track_id": "رئيسي",
                         "muted": True, "locked": True})
        check("track_state كتم+قفل يُحفظ",
              code == 200 and r["muted"] and r["locked"], r)
        code, tl = jhttp(base, "/api/timeline")
        main_tr = next(t for t in tl["tracks"] if t["id"] == "رئيسي")
        check("الحالة ظاهرة في timeline (muted/locked)",
              main_tr["muted"] and main_tr["locked"])
        code, r = jhttp(base, "/api/edit",
                        {"op": "move", "clip_id": "خام-1", "start": 0.5})
        check("تحرير كليب على مسار مقفل مرفوض صراحة",
              code in (400, 500) and "مقفل" in str(r), r)
        code, r = jhttp(base, "/api/edit",
                        {"op": "track_state", "track_id": "رئيسي",
                         "locked": False, "muted": False, "hidden": True})
        check("فك قفل + إخفاء", code == 200 and r["hidden"]
              and not r["locked"], r)
        code, r = jhttp(base, "/api/edit", {"op": "undo"})
        code, tl = jhttp(base, "/api/timeline")
        main_tr = next(t for t in tl["tracks"] if t["id"] == "رئيسي")
        check("undo يعيد حالة المسار السابقة (قفل+كتم، بلا إخفاء)",
              main_tr["locked"] and main_tr["muted"]
              and not main_tr["hidden"], main_tr)
        jhttp(base, "/api/edit",
              {"op": "track_state", "track_id": "رئيسي",
               "locked": False, "muted": False})
        code, r = jhttp(base, "/api/edit",
                        {"op": "track_state", "track_id": "وهمي",
                         "muted": True})
        check("track_state مسار مجهول مرفوض", code in (400, 500), code)
        # --- وظائف التحرير القائمة ما تزال شغالة
        code, r = jhttp(base, "/api/edit",
                        {"op": "move", "clip_id": "باب", "start": 0.4})
        check("move بعد فك القفل شغال", code == 200, r)
        code, r = jhttp(base, "/api/edit",
                        {"op": "trim", "clip_id": "باب", "edge": "end",
                         "delta": -0.2})
        check("trim شغال", code == 200, r)
        code, r = jhttp(base, "/api/edit",
                        {"op": "split", "clip_id": "خام-1", "at": 2.0})
        check("split شغال", code == 200, r)
        code, r = jhttp(base, "/api/edit",
                        {"op": "caption_text", "clip_id": "ك1",
                         "text": "لا تفتح **الباب** أبدًا"})
        check("تحرير كابشن شغال", code == 200, r)
        code, r = jhttp(base, "/api/edit", {"op": "undo"})
        check("undo شغال", code == 200, r)
        saved = read_json(os.path.join(TMP, "مشروع-صغير.json"))
        check("الحفظ على القرص بعد التحريرات",
              saved["schema"] == "story-nox-unified/2")
    finally:
        srv.shutdown()
    # --- اقتران صوت حقيقي + كي فريم/انتقال مسمّى (مباشرة على النموذج)
    proj, _, _ = prog.load_project(os.path.join(HERE, "عينة",
                                                "مشروع-صغير.json"))
    d = proj.to_dict()
    d["timeline"]["tracks"].append({
        "id": "صوت", "kind": "audio", "z_order": 5, "muted": False,
        "hidden": False, "clips": [{
            "id": "صوت-1", "kind": "audio", "source": "خام-صغير.mp4",
            "timeline_start": 0.0, "source_in": 0.0, "source_out": 4.0,
            "duration": 4.0, "text": "", "opacity": 1.0,
            "gain_db": -3.0, "scale": 1.0}]})
    d["house_spec"] = {
        "graph_curves": {"خام-1": {"scale": {"points": [
            {"t": 0, "value": 1.0}, {"t": 2, "value": 1.2}]}}},
        "transitions": [{"clip_id": "خام-1", "name": "dissolve",
                         "duration_s": 0.4},
                        {"name": "بلا-كليب", "duration_s": 9}]}
    proj2 = prog.runner().schema.UnifiedProject.from_dict(copy.deepcopy(d))
    disp = prog.timeline_view(proj2, validation_errors=[])["display_tracks"]
    by_slot = {t["slot"]: t for t in disp}
    check("صوت حقيقي مقترن: A1 حقيقي بلا اشتقاق وربط متبادل",
          by_slot["A1"]["real"] and by_slot["A1"]["name"] == "صوت"
          and by_slot["A1"]["clips"][0]["link_id"] == "link:خام-1"
          and by_slot["A1"]["clips"][0]["linked_id"] == "خام-1"
          and not any(t["derived"] for t in disp))
    v1 = by_slot["V1"]["clips"][0]
    check("كي فريم وانتقال مسمّى يظهران، وبلا-اسم لا يُنسب",
          v1["details"]["keyframes"] == 2
          and v1["details"]["transition"]["name"] == "dissolve"
          and by_slot["A1"]["clips"][0]["details"]["effects"]
          == ["صوت -3dB"], v1["details"])
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{passed}/{passed + failed} ناجح")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
