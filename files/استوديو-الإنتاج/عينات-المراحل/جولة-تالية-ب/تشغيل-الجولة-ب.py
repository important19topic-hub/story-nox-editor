#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تشغيل جولة تالية ب — اختبار شامل بلا أي استهلاك مدفوع:
 1) HTTP: واجهة تايملاين + ترتيب/حذف/استبدال/إضافة/تحديث لقطات + حفظ
    تلقائي على القرص (+.bak) + ملاحظة M بمعرّف لقطة + بروكسي Range
 2) بناء التايملاين المحرَّر بانتقالات xfade وتلوين لكل لقطة
 3) B-roll فوق الخام يتجنب صندوق الوجه ومنطقة الكابشن + كابشن ASS أسفل
 4) عنوان حركي عربي (motion.py، منطقة آمنة فوق الكابشن) فوق الناتج
 5) Auto Frame منعم من مصدر أفقي + تلوين قبل/بعد + لوحة presets
 6) انتقالات motion الأربعة + بوابة الدفع في موصلات.py + proof نهائي
المخرجات كلها في هذا المجلد، والملخص ملخص-الجولة-ب.json.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, socket, subprocess, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
LIB = "../مكتبة-ملحقات-Story-Nox/03-الصور-وB-roll/فيديو-B-roll"
CHECKS = []


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(STUDIO, fname))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def check(name, cond, detail=""):
    CHECKS.append({"فحص": name, "ناجح": bool(cond), "تفصيل": str(detail)})
    print(("✓" if cond else "✗"), name, detail)
    if not cond:
        raise AssertionError(f"فشل فحص: {name} {detail}")


def http(port, path, body=None, headers=None):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if b"json" in
                              r.headers.get("Content-Type", "").encode()
                              else raw)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw


def main():
    prog = load("prog", "برنامج-المونتاج.py")
    motion = load("motion", "motion.py")
    proofmod = load("proof", "proof.py")
    connectors = load("connectors", "موصلات.py")

    # ---------- بذرة مشروع: 4 لقطات (واحدة مكررة للحذف، وواحدة للاستبدال)
    seed = {"name": "عينة-جولة-ب", "width": 720, "height": 1280, "fps": 24,
            "revision": 0, "saved_at": None, "clips": [
        {"id": "c1", "src": f"{LIB}/ممر-وميض-أضواء-عمودي_pexels-15365457.mp4",
         "label": "ممر وميض", "start": 0, "end": 2.4,
         "color": "رعب-بارد-محسّن", "transition": "fade"},
        {"id": "c2", "src": f"{LIB}/غابة-ضباب-عمودي_pexels-30762716.mp4",
         "label": "غابة ضباب", "start": 2, "end": 4.4,
         "color": "سينمائي", "transition": "whip"},
        {"id": "c3", "src": f"{LIB}/شموع-في-الظلام_pexels-855640.mp4",
         "label": "شموع", "start": 1, "end": 3.4,
         "color": "دافئ", "transition": "zoom"},
        {"id": "c4", "src": f"{LIB}/ممر-وميض-أضواء-عمودي_pexels-15365457.mp4",
         "label": "مكررة للحذف", "start": 5, "end": 7.4,
         "color": "أصل", "transition": "slide"}]}
    proj_path = os.path.join(HERE, "مشروع-العينة.json")
    notes_path = os.path.join(HERE, "ملاحظات-العينة.json")
    for p in (proj_path, proj_path + ".bak", notes_path):
        if os.path.exists(p):
            os.remove(p)
    json.dump(seed, open(proj_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # ---------- خادم الواجهة على منفذ حر
    s = socket.socket(); s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]; s.close()
    server = subprocess.Popen(
        [sys.executable, os.path.join(STUDIO, "البرنامج-النهائي", "برنامج.py"), "واجهة",
         "--port", str(port), "--legacy-project", proj_path,
         "--legacy-notes", notes_path,
         "--video", os.path.join(STUDIO, "عينة-المحرر", "خام-تجريبي.mp4")],
        cwd=STUDIO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(60):
            try:
                code, _h = http(port, "/api/health"); break
            except Exception:
                time.sleep(0.25)
        code, page = http(port, "/")
        check("HTTP الصفحة", code == 200 and "مكتبة وقدرات محلية" in page.decode()
              and "تايملاين" in page.decode(), f"code={code}")
        code, tl = http(port, "/api/sample-timeline")
        check("HTTP مسارات التايملاين", code == 200 and len(tl["tracks"]) == 5,
              [t["id"] for t in tl["tracks"]])
        code, p = http(port, "/api/project")
        check("HTTP المشروع الأولي", [c["id"] for c in p["clips"]] ==
              ["c1", "c2", "c3", "c4"] and p["revision"] == 0, p["revision"])

        code, p = http(port, "/api/project/move", {"id": "c2", "to": 0})
        disk = read_json(proj_path)
        bak = read_json(proj_path + ".bak")
        check("ترتيب + حفظ تلقائي على القرص",
              [c["id"] for c in p["clips"]] == ["c2", "c1", "c3", "c4"]
              and disk["revision"] == 1 and bak["revision"] == 0
              and disk["saved_at"], f"rev={disk['revision']} bak={bak['revision']}")

        code, p = http(port, "/api/project/delete", {"id": "c4"})
        check("حذف لقطة", [c["id"] for c in p["clips"]] == ["c2", "c1", "c3"]
              and p["revision"] == 2)

        code, p = http(port, "/api/project/replace",
                       {"id": "c3", "src": f"{LIB}/هاتف-قديم-يرن_pexels-1721320.mp4",
                        "label": "هاتف يرن", "start": 0, "end": 2.4,
                        "color": "رعب-بارد"})
        c3 = p["clips"][2]
        check("استبدال لقطة بموضعها",
              c3["label"] == "هاتف يرن" and "شموع" in c3["replaced_from"]
              and p["revision"] == 3, c3["replaced_from"])

        code, p = http(port, "/api/project/add",
                       {"clip": {"id": "c5", "src": f"{LIB}/قمر-كامل-غيوم_pexels-8064154.mp4",
                                 "label": "قمر", "start": 0, "end": 2.4,
                                 "color": "أبيض-وأسود", "transition": "slide"}})
        check("إضافة لقطة", code == 201 and p["clips"][-1]["id"] == "c5"
              and abs(p["total_duration"] - 8.4) < 0.01, p["total_duration"])

        for cid, trans in (("c2", "whip"), ("c1", "zoom"), ("c3", "slide")):
            code, p = http(port, "/api/project/update",
                           {"id": cid, "fields": {"transition": trans}})
        check("تحديث انتقالات", [c["transition"] for c in p["clips"]] ==
              ["whip", "zoom", "slide", "slide"], p["revision"])

        rev_before = p["revision"]
        for path, body in (("/api/project/move", {"id": "c1", "to": 99}),
                           ("/api/project/delete", {"id": "غير-موجود"}),
                           ("/api/project/replace",
                            {"id": "c1", "src": "x.mp4", "color": "بنفسجي"}),
                           ("/api/legacy/notes", {"time": 1, "text": "  "})):
            code, _e = http(port, path, body)
            check(f"رفض عملية غير صالحة {path}", code == 400, code)
        code, p = http(port, "/api/project")
        check("لا حفظ عند الفشل", p["revision"] == rev_before, p["revision"])

        code, note = http(port, "/api/legacy/notes",
                          {"time": 3.0, "text": "هنا الطرقة — راجع الصوت"})
        check("ملاحظة M بمعرّف لقطة", code == 201 and note["clip_id"] == "c1",
              note)
        code, raw = http(port, "/proxy.mp4", headers={"Range": "bytes=0-99"})
        check("بروكسي Range", code == 206 and len(raw) == 100, code)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()

    # ---------- بناء التايملاين المحرَّر
    project = read_json(proj_path)
    timeline_out = os.path.join(HERE, "تايملاين-محرر.mp4")
    built = prog.render_timeline_project(project, timeline_out, base_dir=STUDIO)
    check("بناء تايملاين بانتقالات",
          abs(built["actual_duration_s"] - built["expected_duration_s"]) < 0.15
          and built["transitions"] == ["whip", "zoom", "slide"], built)

    # ---------- B-roll يتجنب الوجه والكابشن + كابشن أسفل + صوت الخام
    ass_path = os.path.join(HERE, "كابشن-العينة.ass")
    open(ass_path, "w", encoding="utf-8").write(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n"
        "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,"
        "SecondaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,"
        "Shadow,Alignment,MarginL,MarginR,MarginV\n"
        "Style: Cap,Noto Kufi Arabic,54,&H00FFFFFF,&H0000D7FF,&H00000000,"
        "&H64000000,-1,1,3,1,2,40,40,90\n"
        "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,"
        "MarginV,Effect,Text\n"
        "Dialogue: 0,0:00:00.50,0:00:08.00,Cap,,0,0,0,,اسمع الطرقة… ولا ترد\n")
    face_box = (230, 180, 490, 520)  # صندوق وجه الراوي المُعلن (مدخل صريح)
    broll_out = os.path.join(HERE, "مع-broll.mp4")
    placed = prog.overlay_broll(
        timeline_out,
        os.path.join(STUDIO, LIB, "ظل-شخص-على-جدار_pexels-12298877.mp4"),
        broll_out, start=1.0, end=4.2, broll_start=2.0,
        caption_ass=ass_path,
        audio=os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3"),
        seconds=8.4, color="أصل", face_box=face_box)
    pl = placed["placement"]
    check("B-roll بلا تقاطع وجه/كابشن",
          pl["face_overlap_px"] == 0 and pl["gap_to_caption_px"] >= 24, pl)

    # ---------- عنوان حركي فوق الكابشن بعد انتهاء B-roll
    title_mov = os.path.join(HERE, "عنوان-حركي-شفاف.mov")
    motion.title_overlay_mov(["لا", "تفتح", "الباب"], title_mov, seconds=2.6,
                             shock="الباب", caption_safe=True)
    final_out = os.path.join(HERE, "عينة-جولة-ب-نهائية.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", broll_out, "-i", title_mov,
         "-filter_complex",
         "[1:v]setpts=PTS+4.6/TB[title];[0:v][title]overlay=0:0:enable='between(t,4.6,7.2)':eof_action=pass[v]",
         "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset",
         "veryfast", "-pix_fmt", "yuv420p", "-c:a", "copy", final_out],
        check=True)
    check("عنوان حركي مركّب", os.path.getsize(final_out) > 10000,
          os.path.getsize(final_out))

    # ---------- انتقالات motion الأربعة (موشن بسيط بلا ثري دي)
    from PIL import Image
    a = Image.new("RGB", (720, 1280), (200, 30, 30))
    b = Image.new("RGB", (720, 1280), (30, 30, 200))
    for kind in motion.TRANSITIONS:
        mid = motion.transition(a, b, kind, 0.5)
        check(f"انتقال {kind}", mid.getpixel((60, 640)) != (200, 30, 30)
              or mid.getpixel((660, 640)) != (200, 30, 30), kind)

    # ---------- Auto Frame منعم من مصدر أفقي
    af_out = os.path.join(HERE, "autoframe-منعم.mp4")
    af = prog.autoframe(os.path.join(STUDIO, LIB, "مطر-على-نافذة-ليلًا_pexels-4458845.mp4"),
                        af_out, seconds=4.0, start=1.0, return_stats=True)
    check("Auto Frame منعم (خطوة قصوى محدودة)",
          af["max_step_per_frame"] <= 0.0121, af)
    # صوت مصدر المطر صامت؛ كما في المونتاج الحقيقي يُركَّب سرد الخام فوقه
    af_mux = af_out + ".tmp.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", af_out, "-i",
         os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3"),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.70:level=false,aresample=48000",
         "-c:a", "aac", "-t", "4", af_mux], check=True)
    os.replace(af_mux, af_out)

    # ---------- تلوين قبل/بعد + لوحة presets
    src_color = os.path.join(STUDIO, LIB, "ممر-وميض-أضواء-عمودي_pexels-15365457.mp4")
    ba = prog.color_before_after(src_color, os.path.join(HERE, "تلوين-قبل-بعد.jpg"),
                                 preset="رعب-بارد-محسّن", t=1.2)
    sheet = prog.color_preset_sheet(src_color, os.path.join(HERE, "لوحة-التلوين.jpg"),
                                    t=1.2)
    check("تلوين قبل/بعد ولوحة presets",
          ba["قبل"]["mean_saturation"] != ba["بعد"]["mean_saturation"]
          and len(sheet["presets"]) == 6,
          {"قبل": ba["قبل"], "بعد": ba["بعد"]})

    # ---------- بوابة الدفع: لا استهلاك مدفوع في هذه الجولة
    try:
        connectors.guard("runway")
        check("بوابة دفع Runway", False, "مرّ بلا إذن!")
    except connectors.PaidCallBlocked:
        check("بوابة دفع Runway محظورة افتراضيًا", True)

    # ---------- proof نهائي
    rep = proofmod.proof(final_out, outdir=HERE,
                         expect={"width": 720, "height": 1280})
    check("proof العينة النهائية", rep["verdict"] == "pass",
          {"verdict": rep["verdict"], "fails": rep.get("أسباب_الفشل"),
           "warns": rep.get("تحذيرات")})
    rep_af = proofmod.proof(af_out, outdir=HERE,
                            expect={"width": 720, "height": 1280})
    check("proof Auto Frame", rep_af["verdict"] == "pass",
          {"verdict": rep_af["verdict"], "fails": rep_af.get("أسباب_الفشل"),
           "warns": rep_af.get("تحذيرات")})

    summary = {
        "الجولة": "تالية ب — تايملاين وواجهة، B-roll وتلوين وAuto Frame، موشن بسيط",
        "فحوص": CHECKS,
        "كلها_ناجحة": all(c["ناجح"] for c in CHECKS),
        "المشروع": {"ملف": proj_path, "revision": project["revision"],
                    "ترتيب": built["order"], "تلوين": built["colors"],
                    "انتقالات": built["transitions"]},
        "بناء_التايملاين": built,
        "broll": placed,
        "autoframe": af,
        "تلوين_قبل_بعد": ba,
        "proof_نهائي": {k: rep.get(k) for k in
                        ("verdict", "حكم", "أسباب_الفشل", "تحذيرات")},
        "proof_autoframe": {k: rep_af.get(k) for k in
                            ("verdict", "حكم", "أسباب_الفشل", "تحذيرات")},
        "استهلاك_مدفوع": "لا شيء — كل التنفيذ محلي ffmpeg/PIL",
    }
    json.dump(summary, open(os.path.join(HERE, "ملخص-الجولة-ب.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nانتهت الجولة: {len(CHECKS)} فحصًا، كلها ناجحة")
    return 0


if __name__ == "__main__":
    sys.exit(main())
