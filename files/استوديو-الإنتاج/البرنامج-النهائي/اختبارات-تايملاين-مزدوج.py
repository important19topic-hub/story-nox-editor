#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات التايملاين المزدوج (مثل صورة المرجع) + المصدّر الممتلئ.

يثبت: Overview مصغر V3/V2/V1 فوق تفصيلي V4/V3/V2/A2/V1/A1، رؤوس
قفل/صوت/عين، كليبات عنوان T بيج، مصغرات متكررة، موجة خضراء في A1،
مسطرة تايم كود، playhead أحمر يعبر الكل، ظاهر في الصفحات الثمانية،
وظائف التحرير وGlass 3D وpreset الموشن باقية، وHTML المصدّر نفسه
يحمل بيانات مشروع العينة مضمّنة (JSON + رسم ثابت + موجة + مصغرات)
بأعداد حرفية لا فارغًا بانتظار خادم. بلا لقط بصري (R7 unverified).
التشغيل: python3 اختبارات-تايملاين-مزدوج.py"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "مؤقت-اختبار-تايملاين-مزدوج")
spec = importlib.util.spec_from_file_location(
    "final_program_dual", os.path.join(HERE, "برنامج.py"))
prog = importlib.util.module_from_spec(spec)
sys.modules["final_program_dual"] = prog
spec.loader.exec_module(prog)

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    print(("✓ " if cond else "✗ ") + name
          + (f" — {detail}" if detail and not cond else ""))


def embedded(html, var):
    m = re.search(r"window\." + var + r"=(.*?);\n", html, re.S)
    return json.loads(m.group(1)) if m else None


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP)
    out = os.path.join(TMP, "واجهة.html")
    r = prog.export_ui_html(out)
    html = open(out, encoding="utf-8").read()
    print("export:", json.dumps(r, ensure_ascii=False))

    # --- الشكل المزدوج في HTML نفسه
    check("حاويات مزدوجة: dualTl + Overview + تفصيلي + playhead واحد",
          html.count('id="dualTl"') == 1
          and html.count('id="tlOverview"') == 1
          and html.count('id="tlDetail"') == 1
          and html.count('id="playhead"') == 1)
    check("Overview فوق التفصيلي وبينهما مسطرة التايم كود",
          html.index('id="tlOverview"') < html.index('id="ruler"')
          < html.index('id="tlDetail"'))
    check("Overview V3/V2/V1 في الباني الحي",
          "[['V3',pick(['V3'])]," in html
          and "['V2',pick(['V2','V4'])]" in html
          and "['V1',pick(['V1'])]]" in html)
    check("playhead أحمر يعبر المزدوج كله (top/bottom 0)",
          "#dualTl #playhead{top:0;bottom:0" in html
          and "background:#e33" in html)
    check("عنوان T بيج + مصغرات متكررة + موجة خضراء CSS",
          ".role-caption .clip{background:#e8dcc3" in html
          and ".ovClip.title" in html and "#e8dcc3" in html
          and ".filmstrip{" in html and "background-repeat:repeat-x" in html
          and "#37d67a" in html and "titleBadge" in html
          and "clipFx" in html)
    check("رؤوس مسارات قفل/صوت/عين",
          all(x in html for x in ("🔒", "🔇", "👁", "trackHead",
                                  "dataset.trackState=field")))

    # --- بيانات العينة مضمّنة في الملف المصدّر ذاته (لا خادم)
    tl = embedded(html, "__EMBEDDED_TIMELINE__")
    wave = embedded(html, "__EMBEDDED_WAVE__")
    thumbs = embedded(html, "__EMBEDDED_THUMBS__")
    check("JSON مضمّن: timeline + wave + thumbs داخل الملف",
          tl is not None and wave is not None and thumbs is not None)
    disp = tl["display_tracks"]
    check("مسارات تفصيلية مضمّنة V4/V3/V2/A2/V1/A1 حرفيًا",
          [t["slot"] for t in disp]
          == ["V4", "V3", "V2", "A2", "V1", "A1"],
          [t["slot"] for t in disp])
    by_slot = {t["slot"]: t for t in disp}
    n_clips = sum(len(t["clips"]) for t in disp)
    check("كليبات مضمّنة: 5 (V3 عنوانان، V2 واحد، V1 واحد، A1 واحد)",
          n_clips == 5 and len(by_slot["V3"]["clips"]) == 2
          and len(by_slot["V2"]["clips"]) == 1
          and len(by_slot["V1"]["clips"]) == 1
          and len(by_slot["A1"]["clips"]) == 1, n_clips)
    check("V3 كابشن حقيقي وA1 صوت مشتق مرتبط بـV1",
          by_slot["V3"]["role"] == "caption" and by_slot["V3"]["real"]
          and by_slot["A1"]["derived"]
          and by_slot["A1"]["clips"][0]["link_id"] == "link:خام-1")
    check("موجة مضمّنة: 120 قمة فعلية بقيم موجبة",
          len(wave["peaks"]) == 120 and max(wave["peaks"]) > 0,
          len(wave["peaks"]))
    check("مصغرات مضمّنة data URI لكليبين مرئيين",
          len(thumbs) == 2
          and all(v.startswith("data:image/") for v in thumbs.values()),
          list(thumbs))

    # --- رسم ثابت داخل المصدّر (يظهر قبل/بلا JS)
    ov_static = html.count('data-static-overview-clip="1"')
    det_static = html.count('data-static-detail-clip="1"')
    check("رسم ثابت Overview: 4 كليبات على V3/V2/V1",
          ov_static == 4
          and all(f'class="ovRow" data-slot="{s}"' in html
                  for s in ("V3", "V2", "V1")), ov_static)
    check("رسم ثابت تفصيلي: 5 كليبات على 6 مسارات بترتيب المرجع",
          det_static == 5
          and [m for m in re.findall(
              r'class="track role-\w+" data-slot="(\w+)"', html)]
          == ["V4", "V3", "V2", "A2", "V1", "A1"], det_static)
    check("رسم ثابت: شارتا T + موجة SVG خضراء 120 نقطة في A1",
          html.count('<span class="titleBadge">T</span>') == 2
          and 'stroke="#37d67a"' in html
          and len(re.search(r'<polyline points="([^"]+)"', html)
                  .group(1).split()) == 120)
    check("أعداد التصدير المعلنة تطابق الملف حرفيًا",
          r["overview_tracks"] == 3 and r["overview_clips"] == ov_static
          and r["detail_tracks"] == 6
          and r["detail_clips"] == det_static == n_clips
          and r["wave_peaks"] == r["wave_svg_points"] == 120
          and r["thumbs"] == 2, r)
    check("fallback بلا خادم: load يستخدم المضمّن عند فشل api",
          "window.__EMBEDDED_TIMELINE__" in html
          and "__applyEmbeddedTimeline" in html
          and "بيانات عيّنة مضمّنة في الملف" in html)

    # --- الصفحات الثمانية + وظائف باقية
    check("timeline في الصفحات الثمانية (MAP)",
          html.count("timeline:['timeline']") == 8)
    check("تحرير باقٍ: سحب/قص/split/كابشن/undo/redo/إضافة",
          all(x in html for x in ("attachDragX", "bSplit", "bCapText",
                                  "bUndo", "bRedo", "bAddClip",
                                  "move_track", "track_state")))
    check("Glass 3D وpreset الموشن باقيان",
          "__GLASS_3D_MOTION__" in html
          and "Preset موشن عمودي" in html
          and "rzMotionStyleBtn" in html)
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    rr = subprocess.run(
        ["node", "-e",
         "let d='';process.stdin.on('data',c=>d+=c).on('end',()=>{"
         "let bad=0;JSON.parse(d).forEach(x=>{try{new Function(x)}"
         "catch(e){bad++;console.log(e.message)}});"
         "console.log('bad='+bad)})"],
        input=json.dumps(scripts), capture_output=True, text=True)
    check("كل كتل JS في المصدّر تُحلَّل بلا خطأ", "bad=0" in rr.stdout,
          rr.stdout + rr.stderr)

    # --- نموذج الخادم الحي نفسه (بلا فقدان عند تعدد المسارات)
    proj, _, _ = prog.load_project(os.path.join(HERE, "عينة",
                                                "مشروع-صغير.json"))
    d = proj.to_dict()
    for i in range(3):
        d["timeline"]["tracks"].append({
            "id": f"فيديو-زائد-{i}", "kind": "video", "z_order": 30 + i,
            "muted": False, "hidden": False, "clips": [{
                "id": f"ز{i}", "kind": "video", "source": "خام-صغير.mp4",
                "timeline_start": 0.0, "source_in": 0.0,
                "source_out": 1.0, "duration": 1.0, "text": "",
                "opacity": 1.0, "gain_db": 0.0, "scale": 1.0}]})
    proj2 = prog.runner().schema.UnifiedProject.from_dict(d)
    disp2 = prog.timeline_view(proj2, validation_errors=[])["display_tracks"]
    slots2 = [t["slot"] for t in disp2]
    check("مسارات زائدة لا تُفقد (V4+V5 فوق التفصيلي)",
          slots2[-6:] == ["V4", "V3", "V2", "A2", "V1", "A1"]
          and "V5" in slots2
          and sum(len(t["clips"]) for t in disp2) >= 8, slots2)
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{passed}/{passed + failed} ناجح")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
