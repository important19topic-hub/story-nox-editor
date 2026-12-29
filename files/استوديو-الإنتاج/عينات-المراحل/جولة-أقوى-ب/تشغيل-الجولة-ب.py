#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جولة أقوى ب: عينة + فحوص عبر النواة/المحرك/البوابات مع استئناف.
مراحل Pipeline بنفس مفاتيح نواة-البرنامج (broll/color_frame/motion/proof)
وبوابات قابلة للقياس؛ إعادة التشغيل تتخطى الناجح ببصمة المدخلات."""
import importlib.util, json, os, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(os.path.dirname(HERE))
LIB = os.path.join(os.path.dirname(STUDIO), "مكتبة-ملحقات-Story-Nox")
sys.path.insert(0, STUDIO)


def load(name, fname):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(STUDIO, fname))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m  # @dataclass في النواة يحتاج الوحدة مسجلة
    spec.loader.exec_module(m)
    return m


visual = load("بصري", "بصري.py")
motion = load("motion", "motion.py")
core = load("نواة", "نواة-البرنامج.py")
engine = load("محرك", "محرك-داخلي.py")
proofmod = load("proof", "proof.py")

CHECKS, PROBLEMS = [], []


def check(name, ok, detail=""):
    CHECKS.append({"فحص": name, "ناجح": bool(ok), "تفصيل": str(detail)[:400]})
    print(("✓" if ok else "✗"), name, str(detail)[:160])
    return bool(ok)


def problem(title, cause, fix):
    PROBLEMS.append({"مشكلة": title, "السبب": cause, "الحل_أو_الحد": fix})


# ------------------------------------------------------------- فحوص نقية
def pure_checks():
    problem("تحميل نواة-البرنامج بـimportlib كسر @dataclass",
            "الوحدة لم تكن مسجلة في sys.modules قبل exec_module",
            "حُلّ: تسجيل الوحدة في sys.modules قبل التنفيذ في محمّل الجولة")
    problem("صندوق الحركة يلتقط الأجزاء المتحركة فقط لا الجسد كله",
            "في العينة صندوق الموضوع غطى الرأس المتحرك (y292-464) "
            "فجاءت نافذة B-roll فوق الجذع/الطاولة لا الوجه",
            "مقبول لقاعدة «بعيد عن الوجه» وموثق كحدّ؛ تجنب الجسد كله "
            "يحتاج صندوقًا يدويًا أو كشف شخص. وبطاقة الفصل رُفعت "
            "إلى y=13% بعد أن لامست الرأس بصريًا في الكونتاكت")
    problem("تتبع Auto Frame لموضوع أسرع من حد خطوة الكاميرا",
            "موضوع اختبار يتحرك 0.025/إطار وحد الخطوة 0.010/إطار: "
            "فيزيائيًا لا يبقى داخل القص دائمًا دون اهتزاز",
            "أُضيفت قيادة تنبؤية (هدف متقدم 6 إطارات) واختُبر بسرعة "
            "راوٍ واقعية؛ الحركة السريعة جدًا حدّ معروف يفضّل فيه الثبات")
    import numpy as np
    st = visual.face_detector_status()
    check("كشف وجه محلي: حالة موثقة بلا تنزيل", True, st)
    if not st["usable"]:
        problem("لا كشف وجوه Haar على الجهاز",
                "cv2 غير مثبت ولا ملفات haarcascade على القرص (فحص فعلي)",
                "بديل حركة motion_subject_boxes؛ الراوي ملثم أصلًا فصندوق "
                "الموضوع أنسب. تثبيت OpenCV قرار لاحق بإذن، لا تنزيل صامت")
    # صندوق حركة يتبع مربعًا متحركًا
    frames = []
    for i in range(20):
        a = np.zeros((240, 320)); x = 40 + i * 3
        a[60:150, x:x + 60] = 200
        frames.append(a)
    boxes = visual.motion_subject_boxes(frames)
    check("بديل حركة: المركز يتحرك يمينًا مع الموضوع",
          boxes[-1]["cx"] > boxes[3]["cx"] + 0.12,
          f"{boxes[3]['cx']} -> {boxes[-1]['cx']}")
    check("بديل حركة: صندوق وسيط موجود",
          visual.median_subject_box(boxes) is not None,
          visual.median_subject_box(boxes))
    p = visual.broll_placement_v2(720, 1280, avoid_boxes=[(230, 180, 490, 520)])
    check("B-roll v2: صفر تقاطع وجه/كابشن",
          p["overlap_px"] == 0 and p["gap_to_caption_px"] >= 24, p)
    p2 = visual.broll_placement_v2(720, 1280, avoid_boxes=[(0, 0, 720, 850)])
    check("B-roll v2: استحالة النافذة -> cutaway لا خطأ",
          p2["mode"] == "cutaway", p2["strategy"])
    path, step, inside = visual.plan_autoframe_path(boxes, crop_frac=0.45)
    check("Auto Frame مسار: خطوة مقيدة", step <= 0.0101, step)
    check("Auto Frame مسار: الموضوع داخل القص غالبًا", inside >= 0.8, inside)
    # قفزة مفاجئة لا تكسر حد السرعة
    jump = [{"box": (0.05, .2, .25, .6), "cx": .15, "cy": .4, "conf": 1}] * 5 + \
           [{"box": (0.75, .2, .95, .6), "cx": .85, "cy": .4, "conf": 1}] * 30
    _, step2, _ = visual.plan_autoframe_path(jump, crop_frac=0.45)
    check("Auto Frame: قفزة موضوع لا تصنع قفزة كاميرا", step2 <= 0.0101, step2)
    f1, i1 = visual.adaptive_color_filter_v2(
        {"mean_luma": .2, "white_clip_pct": 6, "black_clip_pct": 0,
         "mean_saturation": .3})
    check("تلوين v2: قص أبيض عالٍ يمنع الرفع ويخفف التشبع",
          i1["brightness"] <= -0.02 and i1["extra_saturation"] < 1, i1)
    f2, i2 = visual.adaptive_color_filter_v2(
        {"mean_luma": .18, "white_clip_pct": 0, "black_clip_pct": 12,
         "mean_saturation": .05})
    check("تلوين v2: قص أسود عالٍ يرفع الظلال بالغاما",
          i2["gamma"] > 1.1 and i2["brightness"] <= 0.02, i2)
    from PIL import Image
    base = Image.new("RGB", (360, 640), (90, 80, 70))
    card = visual.draw_chapter_card(base, 2, "الطرقة الأخيرة", 1.2)
    vig = visual.apply_vignette_grain(base, t=1.0)
    check("موشن: بطاقة فصل ترسم فعلًا",
          list(card.getdata()) != list(base.getdata()))
    check("موشن: فينييت/حبيبات يغيّر الأطراف أكثر من المركز",
          vig.getpixel((2, 2))[0] < vig.getpixel((180, 320))[0])
    check("نواة: خط المعالجة صالح وبواباته موجودة",
          core.validate_pipeline() == [], core.validate_pipeline())
    check("نواة: استئناف next_stage",
          core.next_stage(["ingest", "transcribe"]) == "sentence_review")


# ------------------------------------------------------------- بناء العينة
W, H, FPS, SEC = 720, 1280, 24, 8.0
BASE = os.path.join(HERE, "قاعدة-راوٍ-متحرك.mp4")
FINAL = os.path.join(HERE, "عينة-جولة-أقوى-ب.mp4")
AF = os.path.join(HERE, "autoframe-v2.mp4")
BROLL = os.path.join(LIB, "03-الصور-وB-roll", "فيديو-B-roll",
                     "باب-رعب-يفتح-دخان_pexels-27239437.mp4")
SPEECH = os.path.join(STUDIO, "عينات-المراحل", "تفريغ-وقص", "خام-كلام.mp3")
PLAN = os.path.join(HERE, "خطة-broll.json")


def render_base():
    """راوٍ ملثم رمزي يتحرك أفقيًا + بطاقة فصل + عنوان حركي + فينييت."""
    import numpy as np
    from PIL import Image, ImageDraw
    grays = []
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt",
           "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", SPEECH, "-map", "0:v", "-map", "1:a",
           "-af", "atrim=0:8,aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11,"
                  "alimiter=limit=0.70:level=false,aresample=48000",
           "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-t", str(SEC), BASE]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    yy = np.linspace(0, 1, H)[:, None]
    bg = np.zeros((H, W, 3))
    bg[:, :, 0] = 26 + 30 * (1 - yy); bg[:, :, 1] = 22 + 22 * (1 - yy)
    bg[:, :, 2] = 30 + 26 * (1 - yy)
    for i in range(int(SEC * FPS)):
        t = i / FPS
        frame = Image.fromarray(bg.astype("uint8"))
        d = ImageDraw.Draw(frame)
        cx = int(W * (0.38 + 0.24 * motion.ease_inout(min(1, t / 6))))
        # طاولة + جسد + رأس ملثم (كتلة واحدة كما في طريقة المستخدم)
        d.rectangle([cx - 230, 820, cx + 230, 860], fill=(52, 40, 30))
        d.ellipse([cx - 150, 470, cx + 150, 900], fill=(38, 36, 44))
        d.ellipse([cx - 95, 250, cx + 95, 480], fill=(24, 22, 28))
        d.ellipse([cx - 60, 330, cx - 18, 362], fill=(150, 140, 125))
        d.ellipse([cx + 18, 330, cx + 60, 362], fill=(150, 140, 125))
        if t < 2.4:
            frame = visual.draw_chapter_card(frame, 2, "الطرقة الأخيرة", t, y_ratio=0.13)
        if t > 4.6:
            frame = motion.draw_kinetic_title(
                frame, ["من", "يطرق", "الباب؟"], t - 4.6, shock="يطرق",
                caption_safe=True)
        frame = visual.apply_vignette_grain(frame, t=t, grain=3.0)
        grays.append(np.asarray(frame.convert("L").resize((320, 568)),
                                dtype=float))
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("فشل رندر القاعدة")
    subjects = visual.motion_subject_boxes(grays)
    med = visual.median_subject_box(subjects)
    return {"median_subject_box_rel": med,
            "mean_conf": round(sum(s["conf"] for s in subjects)
                               / len(subjects), 3)}


def stage_broll_plan(base_info):
    med = base_info["median_subject_box_rel"]
    box_px = (int(med[0] * W), int(med[1] * H),
              int(med[2] * W), int(med[3] * H)) if med else None
    place = visual.broll_placement_v2(
        W, H, avoid_boxes=[box_px] if box_px else [],
        title_zone=(0, int(H * 0.16), W, int(H * 0.42)))
    if place["overlap_px"] != 0:  # بوابة: لا B-roll فوق الموضوع/الكابشن
        raise RuntimeError(f"بوابة B-roll رفضت الموضع: {place}")
    plan = {"subject_box_px": box_px, "placement": place,
            "window_s": [1.2, 4.4], "caption_zone_top": place["caption_zone_top"],
            "face_detector": visual.face_detector_status()}
    with open(PLAN, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    return plan


def stage_color_and_final(plan):
    stats = visual.multi_frame_stats(BASE)
    grade, info = visual.adaptive_color_filter_v2(stats)
    place = plan["placement"]
    ass = os.path.join(HERE, "كابشن-العينة.ass")
    with open(ass, "w", encoding="utf-8") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 720\n"
                "PlayResY: 1280\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, "
                "OutlineColour, Bold, Alignment, MarginV\n"
                "Style: Default,Cairo,44,&H00E8E0CD,&H00000000,1,2,90\n"
                "[Events]\nFormat: Layer, Start, End, Style, Text\n"
                "Dialogue: 0,0:00:01.20,0:00:04.40,Default,"
                "سمعت الطرقة… وما فتحت الباب\n"
                "Dialogue: 0,0:00:04.60,0:00:07.60,Default,"
                "من يطرق الباب في هذا الوقت؟\n")
    if place["mode"] == "window":
        fc = (f"[0:v]{grade},ass='{ass}'[base];"
              f"[1:v]trim=duration=3.9,setpts=PTS-STARTPTS+1.2/TB,"
              f"scale={place['width']}:{place['height']},"
              f"pad={place['width'] + 8}:{place['height'] + 8}:4:4:"
              f"color=white@0.85,format=rgba,"
              f"fade=t=in:st=1.2:d=0.35:alpha=1,"
              f"fade=t=out:st=4.05:d=0.35:alpha=1[br];"
              f"[base][br]overlay={place['x'] - 4}:{place['y'] - 4}:"
              f"enable='between(t,1.2,4.4)'[v]")
    else:
        fc = f"[0:v]{grade},ass='{ass}'[v]"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", BASE,
         "-stream_loop", "-1", "-ss", "1.0", "-i", BROLL,
         "-filter_complex", fc, "-map", "[v]", "-map", "0:a",
         "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-t", str(SEC), FINAL], check=True)
    # قبل/بعد من نفس الإطار
    from PIL import Image, ImageDraw
    sheet_path = os.path.join(HERE, "تلوين-قبل-بعد-v2.jpg")
    imgs = []
    for vf in (None, grade):
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", "3", "-i", BASE,
             "-frames:v", "1", "-vf",
             "scale=360:640" + (f",{vf}" if vf else ""),
             "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True, check=True)
        import io
        imgs.append(Image.open(io.BytesIO(r.stdout)).convert("RGB"))
    sheet = Image.new("RGB", (720, 690), (14, 14, 16))
    sheet.paste(imgs[0], (0, 50)); sheet.paste(imgs[1], (360, 50))
    d = ImageDraw.Draw(sheet)
    d.text((180, 25), "قبل", font=motion.font(32), anchor="mm",
           fill=(235, 230, 220))
    d.text((540, 25), "بعد v2", font=motion.font(32), anchor="mm",
           fill=(235, 230, 220))
    sheet.save(sheet_path, quality=90)
    return {"stats_median": stats, "grade": grade, "grade_info": info,
            "before_after": sheet_path}


def build_sample():
    pipe = engine.Pipeline(HERE, resume=True)
    info = pipe.stage("motion", render_base, inputs=[SPEECH],
                      outputs=[BASE], extra="base-v3-8s")
    plan = pipe.stage("broll", lambda: stage_broll_plan(info),
                      inputs=[BASE], outputs=[PLAN], extra="placement-v2")
    color = pipe.stage("color_frame", lambda: stage_color_and_final(plan),
                       inputs=[BASE, BROLL], outputs=[FINAL],
                       extra="grade-v2")
    af = pipe.stage("autoframe", lambda: visual.autoframe_v2(
        BROLL, AF, seconds=3.0, start=1.0),
        inputs=[BROLL], outputs=[AF], extra="autoframe-v2")
    def gate_proof():
        r = proofmod.proof(FINAL, outdir=HERE, contact=True)
        if r.get("verdict") != "pass":
            raise RuntimeError(f"بوابة proof رفضت العينة: {r}")
        return {"verdict": r["verdict"], "fails": r.get("fails", []),
                "warns": r.get("warns", [])}
    pr = pipe.stage("proof", gate_proof, inputs=[FINAL],
                    outputs=[os.path.join(HERE, "عينة-جولة-أقوى-ب-proof.json")],
                    extra="proof-gate")
    state = pipe.finish()
    check("محرك: مراحل broll/color/motion/proof ناجحة",
          state["ok"], [s["name"] for s in state["stages"]])
    check("B-roll: موضع آمن من صندوق حركة حقيقي",
          plan["placement"]["overlap_px"] == 0, plan["placement"])
    check("تلوين v2: إحصاء وسيط متعدد الإطارات",
          color["stats_median"]["frames_sampled"] == 3, color["grade_info"])
    check("Auto Frame v2 على B-roll أفقي: خطوة مقيدة",
          af["max_step_per_frame"] <= 0.0101, af)
    check("بوابة proof العينة", pr["verdict"] == "pass", pr)
    # استئناف: تشغيل ثانٍ يجب أن يتخطى المراحل ببصمة المدخلات
    pipe2 = engine.Pipeline(HERE, resume=True)
    pipe2.stage("motion", render_base, inputs=[SPEECH], outputs=[BASE],
                extra="base-v3-8s")
    skipped = pipe2.state["stages"][0].get("skipped_resume")
    check("محرك: استئناف يتخطى المرحلة الناجحة ببصمتها", skipped is True)
    return {"base": info, "plan": plan, "color": color, "autoframe": af,
            "proof": pr}


# ------------------------------------------------------------- واجهة HTTP
def ui_checks():
    proj = os.path.join(HERE, "مشروع-واجهة-الاختبار.json")
    notes = os.path.join(HERE, "ملاحظات-واجهة-الاختبار.json")
    for p in (proj, proj + ".bak", notes):
        if os.path.exists(p):
            os.remove(p)
    proc = subprocess.Popen(
        [sys.executable, os.path.join(STUDIO, "البرنامج-النهائي", "برنامج.py"), "واجهة",
         "--port", "8877", "--legacy-project", proj,
         "--legacy-notes", notes],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = "http://127.0.0.1:8877"

    def get(path):
        with urllib.request.urlopen(base + path, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")

    def post(path, obj):
        req = urllib.request.Request(
            base + path, data=json.dumps(obj).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")
    try:
        for _ in range(50):
            try:
                get("/api/health"); break
            except Exception:
                time.sleep(0.2)
        code, html = get("/")
        for token in ("wave", "capsearch", "libsearch", "selInfo",
                      "داكن/فاتح", "bProof", "مكتبة وقدرات محلية",
                      "قوالب جاهزة", "templates"):
            check(f"واجهة HTML فيها: {token}", token in html)
        _, wave = get("/api/waveform")
        check("موجة صوتية API", len(json.loads(wave)["peaks"]) == 120)
        _, lib = get("/api/library?q=" + urllib.request.quote("باب"))
        check("بحث مكتبة B-roll", len(json.loads(lib)) >= 1,
              json.loads(lib)[:1])
        _, tp = get("/api/templates")
        check("قوالب جاهزة API", len(json.loads(tp)) >= 1, tp[:80])
        _, vis = get("/api/visual")
        check("حالة بصرية API (كشف وجه+موضع)",
              "face_detector" in vis and "broll_example" in vis)
        _, es = get("/api/export-status")
        check("حالة تصدير API", "exporting" in es)
        _, pr = get("/api/proof")
        check("زر proof API يفحص البروكسي (حكم صريح لا صمت)",
          json.loads(pr).get("verdict") in ("pass", "fail"), pr[:160])
        if json.loads(pr).get("verdict") == "fail":
            problem("زر proof على بروكسي المعاينة يعطي fail (سواد)",
                    "البروكسي الافتراضي صورة كونتاكت داكنة فوق صوت، لا تصدير حقيقي؛ "
                    "بوابة proof تقيسه بصدق فترفضه",
                    "حدّ موثق: الزر يفحص البروكسي الحالي؛ الحكم النهائي على "
                    "التصدير الفعلي عبر مرحلة proof في المحرك (ناجح على العينة)")
        _, p0 = get("/api/project"); p0 = json.loads(p0)
        n0, rev0 = len(p0["clips"]), p0["revision"]
        code, p1 = post("/api/project/split",
                        {"id": p0["clips"][0]["id"], "at": 1.0})
        check("قص S: لقطة تنقسم وحفظ تلقائي",
              code == 200 and len(p1["clips"]) == n0 + 1
              and p1["revision"] > rev0, f"rev {rev0}->{p1.get('revision')}")
        code, p2 = post("/api/project/undo", {})
        check("تراجع: يعود عدد اللقطات", len(p2["clips"]) == n0)
        code, p3 = post("/api/project/caption-pos", {"y_ratio": 0.82})
        check("سحب كابشن: موضع محفوظ في المشروع",
              p3.get("caption_y_ratio") == 0.82)
        code, dup = post("/api/project/duplicate", {})
        check("نسخ مشروع", os.path.exists(dup.get("duplicated_to", "")),
              dup)
        code, bad = post("/api/project/split",
                         {"id": p0["clips"][0]["id"], "at": 0.05})
        check("بوابة قص: رفض قص عند الطرف", code == 400, bad)
        code, note = post("/api/legacy/notes", {"time": 2.0, "text": "فحص جولة ب"})
        check("ملاحظة M بمعرّف لقطة", code == 201 and note.get("clip_id"),
              note)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


FEATURES = [
    ("ميزة 2 كابشن عربي", "تم+تحسين", "رقائق/بحث/سحب موضع؛ كابشن ASS في العينة"),
    ("ميزة 3 بطاقات تايملاين", "تم+تحسين", "قص S/تراجع/زوم/عدّاد؛ HTTP"),
    ("ميزة 4 B-roll", "تم+تحسين", "v2 متعدد العوائق+cutaway؛ بوابة صفر تقاطع"),
    ("ميزة 5 تصدير", "تم (سابق)", "عينة MP4 + حالة تصدير API"),
    ("ميزة 6 proof بعد التصدير", "تم+تحسين", "بوابة Pipeline + زر proof واحد"),
    ("ميزة 7 مشاريع متعددة المقاطع", "تم+تحسين", "نسخ مشروع API"),
    ("ميزة 8 واجهة ويب محلية", "جزئي->أقوى", "HTTP كل الفحوص؛ لا متصفح حي في هذه الجولة"),
    ("ميزة 14 انتقالات Whip/Push", "تم (سابق)", "مفتش انتقال لكل لقطة"),
    ("ميزة 15 جرافيك متحرك قوالب", "تم+تحسين", "بطاقة فصل+عنوان حركي+فينييت"),
    ("ميزة 16 تلوين وقبل/بعد", "تم+تحسين", "v2 وسيط+حماية قص؛ صورة قبل/بعد"),
    ("ميزة 17 ملاحظات M", "تم", "HTTP ملاحظة بمعرّف لقطة"),
    ("ميزة 19 تصدير منصات", "تم (سابق)", "تبديل طولي/عرضي معاينة؛ لم يُعاد بناؤه هنا"),
]
IMPROVEMENTS = [
    ("تحسين 1 معاينة حية", "تم", "بروكسي فيديو + Range (سابق)"),
    ("تحسين 2 عدّاد بناء بطاقات", "تم جديد", "cardcount في الواجهة"),
    ("تحسين 3 اختصارات قص وتراجع", "تم جديد", "S قص، Ctrl+Z تراجع، J/K/L، I/O"),
    ("تحسين 4 سحب كابشن للموضع", "تم جديد", "capoverlay + حفظ caption_y_ratio"),
    ("تحسين 5 بحث في المكتبة", "تم جديد", "/api/library?q=باب"),
    ("تحسين 6 زر proof واحد", "تم جديد", "/api/proof"),
    ("تحسين 7 مكتبة مشاريع", "جزئي", "قائمة/اختيار في واجهة-الاستوديو سابقًا؛ هنا نسخ فقط"),
    ("تحسين 8 نسخ مشروع", "تم جديد", "/api/project/duplicate"),
    ("تحسين 9 حفظ تلقائي", "تم", "revision+.bak بعد كل عملية"),
    ("تحسين 10 موجة صوتية", "تم جديد", "/api/waveform قمم 120"),
    ("تحسين 11 رقائق كابشن", "تم جديد", "capchips تنقل بالضغط"),
    ("تحسين 12 مفتش لون وصوت وإطار", "جزئي", "لون/انتقال/إطار زمني؛ صوت اللقطة غير معروض بعد"),
    ("تحسين 13 قبل/بعد لون", "جزئي", "معاينة CSS تقريبية + صورة قبل/بعد ffmpeg حقيقية"),
    ("تحسين 14 قائمة ملاحظات M", "تم", "قائمة+علامات تايملاين"),
    ("تحسين 15 حالة تصدير", "تم جديد", "/api/export-status (لا تصدير خلفي بعد)"),
    ("تحسين 16 قوالب جاهزة", "جزئي", "عرض أسماء قوالب؛ تطبيق قالب بضغطة غير مبني"),
    ("تحسين 17 تبديل طولي/عرضي", "جزئي", "تبديل نسبة معاينة؛ إعادة تأطير عند التصدير عبر Auto Frame"),
    ("تحسين 18 بحث نصي في الكابشن", "تم جديد", "capsearch يفلتر الرقائق"),
    ("تحسين 19 سجل فيدباك", "تم", "ملاحظات M المحفوظة هي السجل"),
    ("تحسين 20 وضع داكن/فاتح", "تم جديد", "body.light toggle"),
]
OUT_OF_SCOPE = ("ميزات 1 قص صمت، 9 مزامنة كاميرات، 10 تفريغ، 11 مكرر، "
                "12 صوت، 13 موصلات، 18 خطة مرجع، 20 ذاكرة قواعد: "
                "خارج نطاق صورة/B-roll/واجهة/موشن في هذه الجولة، لم تُمس")


def main():
    pure_checks()
    sample = build_sample()
    ui_checks()
    ok = all(c["ناجح"] for c in CHECKS)
    report = {"الجولة": "أقوى ب — صورة وB-roll وواجهة وموشن",
              "كلها_ناجحة": ok, "فحوص": CHECKS, "مشاكل_جديدة": PROBLEMS,
              "بنود_الميزات_ذات_الصلة": [
                  {"بند": a, "حالة": b, "دليل": c} for a, b, c in FEATURES],
              "بنود_تحسينات_الواجهة": [
                  {"بند": a, "حالة": b, "دليل": c} for a, b, c in IMPROVEMENTS],
              "خارج_النطاق": OUT_OF_SCOPE, "عينة": sample,
              "استهلاك_مدفوع": "لا شيء — محلي ffmpeg/PIL/numpy فقط",
              "نشر": "لا نشر"}
    with open(os.path.join(HERE, "ملخص-الجولة-ب.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "تقرير-الجولة-ب.txt"), "w",
              encoding="utf-8") as f:
        f.write("جولة أقوى ب — صورة وB-roll وواجهة وموشن\n")
        f.write(f"فحوص: {sum(c['ناجح'] for c in CHECKS)}/{len(CHECKS)}\n\n")
        for a, b, c in FEATURES + IMPROVEMENTS:
            f.write(f"[{b}] {a} — {c}\n")
        f.write("\n" + OUT_OF_SCOPE + "\n\nمشاكل جديدة:\n")
        for p in PROBLEMS:
            f.write(f"- {p['مشكلة']}: {p['السبب']} ← {p['الحل_أو_الحد']}\n")
    print("كلها ناجحة:", ok, f"{sum(c['ناجح'] for c in CHECKS)}/{len(CHECKS)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
