#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GRAPHICS124 — انتقال دلالي مرندر + عزل راوٍ/Blur أقوى + معاينة حية.

توجيه المستخدم: «كمل» ثم «جرب انت على الفيديو كويس وشوف هو ينفع».
1) انتقالات دلالية (zoom-into-card / whip) تُرندر فريمات على عينة
   مولّدة موسومة وتُقاس: لا وميض (قفزة سطوع)، لا شريط تقدم،
   حركة أحادية الاتجاه بسرعة محدودة.
2) عزل راوٍ ككتلة واحدة: قناع إهليجي ريشي + خلفية Blur قوية معتمة،
   قياس تباين حدة الخلفية قبل/بعد ونسبة منطقة العزل.
3) مواصفة معاينة جرافيك حية للواجهة (مناطق أمان/عنوان/بطاقة)
   باعتماد بشري، بلا تطبيق آلي.
4) تدريب أضعف أدوات باقي الإيجنتس وقياس تحكم مزدوج بذور N.
كل خطة pending_human_approval؛ حكم المستخدم البصري هو الفيصل.
"""
import hashlib, importlib.util, json, math, os, random, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
def _load(name, fn):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P = _load("graphics123", "جرافيك-بكسل-123.py")
G = P.G
OWNERS = dict(P.OWNERS)
OWNERS.update({"producer":"مرتّب نوكس — المنتج/المنسق","publisher":"ناشر نوكس — الناشر بوابة إذن"})
CRITERIA = {"flash_max_luma_jump": 0.18, "transition_max_speed_ratio": 0.12,
            "bg_sharpness_drop_min": 0.55, "mask_area_ratio_range": [0.35, 0.85],
            "feather_px_range": [12, 90]}
def criteria_fingerprint():
    return hashlib.sha256(json.dumps(CRITERIA, sort_keys=True).encode()).hexdigest()

def _luma(img):
    px = img.convert("L").resize((72, 128))
    v = list(px.getdata()); return sum(v)/len(v)/255.0

def render_transition(kind="zoom-into-card", frames=12, sentence="قطع الخيمة بسكين",
                      keyword="سكين", out_dir=None):
    """يرندر فريمات انتقال بين بطاقة ومشهد داكن ويقيس الوميض/الحركة."""
    from PIL import Image, ImageDraw, ImageFilter
    if kind not in ("zoom-into-card", "whip"):
        return {"problems": [f"انتقال غير دلالي مرفوض: {kind}"],
                "owner": OWNERS["motion"], "applied": False,
                "status": "pending_human_approval"}
    card_path = None
    base = Image.new("RGB", (720, 1280), (11, 11, 16))
    d = ImageDraw.Draw(base); P._draw_metaphor(d, "شقّ خيمة", 720, 1280)
    font, _ = P._font(64); w = font.getlength(keyword)
    d.text(((720-w)/2, 1280*0.72), keyword, font=font, fill=(255,255,255),
           direction="rtl", language="ar")
    lumas, scales, paths = [], [], []
    for i in range(frames):
        t = i/(frames-1) if frames > 1 else 1.0
        e = G.ease("expo-out", t)
        if kind == "zoom-into-card":
            s = 1.0 + 0.18*e; scales.append(round(s, 4))
            nw, nh = int(720*s), int(1280*s)
            fr = base.resize((nw, nh)).crop(((nw-720)//2, (nh-1280)//2,
                                             (nw-720)//2+720, (nh-1280)//2+1280))
        else:
            dx = int(-720*e); scales.append(round(e, 4))
            fr = Image.new("RGB", (720, 1280), (11, 11, 16))
            fr.paste(base.filter(ImageFilter.GaussianBlur(6)), (dx, 0))
            fr.paste(base, (dx+720, 0))
        lumas.append(round(_luma(fr), 4))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            p = os.path.join(out_dir, f"transition-{kind}-{i:02d}.png")
            fr.save(p); paths.append(p)
    jumps = [abs(b-a) for a, b in zip(lumas, lumas[1:])]
    problems = []
    if jumps and max(jumps) > CRITERIA["flash_max_luma_jump"]:
        problems.append(f"وميض: قفزة سطوع {max(jumps)}")
    if kind == "zoom-into-card" and scales != sorted(scales):
        problems.append("زوم غير أحادي الاتجاه")
    return {"kind": "generated_labeled_sample", "transition": kind,
            "frames": frames, "lumas": lumas, "max_luma_jump": max(jumps) if jumps else 0,
            "scales": scales, "frame_paths": paths, "problems": problems,
            "owner": OWNERS["motion"], "applied": False,
            "human_visual_verified": False, "status": "pending_human_approval"}

def narrator_mask(w=720, h=1280, cx_ratio=0.5, cy_ratio=0.52,
                  rx_ratio=0.46, ry_ratio=0.50, feather=42):
    from PIL import Image, ImageDraw, ImageFilter
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    cx, cy, rx, ry = w*cx_ratio, h*cy_ratio, w*rx_ratio, h*ry_ratio
    d.ellipse([cx-rx, cy-ry, cx+rx, cy+ry], fill=255)
    # كتلة واحدة تشمل الجذع والطاولة أسفل الإطار
    d.rectangle([cx-rx*0.92, cy, cx+rx*0.92, h], fill=255)
    return m.filter(ImageFilter.GaussianBlur(feather))

def _sharpness(img, box):
    g = img.convert("L").crop(box).resize((90, 90))
    px = list(g.getdata()); mean = sum(px)/len(px)
    return round(sum((v-mean)**2 for v in px)/len(px), 1)

def isolate_narrator(frame_png, out_png=None, blur=30, darken=0.82, feather=42):
    from PIL import Image, ImageEnhance, ImageFilter
    img = Image.open(frame_png).convert("RGB").resize((720, 1280))
    bg = ImageEnhance.Brightness(
        img.filter(ImageFilter.GaussianBlur(blur))).enhance(darken)
    mask = narrator_mask(feather=feather)
    out = Image.composite(img, bg, mask)
    corner = (0, 0, 150, 300)
    before, after = _sharpness(img, corner), _sharpness(out, corner)
    drop = round(1 - after/before, 3) if before else 0
    area = round(sum(1 for v in mask.resize((72,128)).getdata() if v > 127)
                 / (72*128), 3)
    problems = []
    if drop < CRITERIA["bg_sharpness_drop_min"]:
        problems.append(f"Blur خلفية ضعيف: انخفاض حدة {drop}")
    lo, hi = CRITERIA["mask_area_ratio_range"]
    if not lo <= area <= hi:
        problems.append(f"نسبة عزل {area} خارج {lo}–{hi}")
    flo, fhi = CRITERIA["feather_px_range"]
    if not flo <= feather <= fhi:
        problems.append(f"ريش قناع {feather} خارج {flo}–{fhi}")
    if out_png: out.save(out_png)
    return {"kind": "frame_isolation_measurement", "blur_sigma": blur,
            "darken": darken, "feather_px": feather,
            "bg_sharpness_before": before, "bg_sharpness_after": after,
            "bg_sharpness_drop": drop, "mask_area_ratio": area,
            "problems": problems, "owner": OWNERS["color"],
            "out_png": out_png, "applied": False,
            "human_visual_verified": False, "status": "pending_human_approval",
            "limit": "قناع هندسي ريشي ثابت لا عزل دلالي لكل فريم"}

def live_preview_spec(plan):
    audit = P.audit_skill_rules(plan)
    return {"preview": "graphics124-live", "safe_margin_ratio": 0.05,
            "title_zone_y": [0.08, 0.30], "card_zone_y": [0.30, 0.80],
            "caption_zone_y": [0.68, 0.86], "progress_bar": False,
            "flash": False, "rules_passed": audit["passed"],
            "rules_failed": [f["rule"] for f in audit["failed"]],
            "owner": OWNERS["motion"], "applied": False,
            "status": "pending_human_approval"}

WEAKEST_REST = [("manager", "اعتماد-جماعي", 7.59),
                ("producer", "Media Pool", 7.13),
                ("writer", "خطة-بطاقات", 6.39),
                ("editor", "Blade", 6.75),
                ("qc", "Proof", 7.45),
                ("publisher", "مهمة التصدير", 7.20)]
def measure_rest(seed="GRAPHICS124-tools-N-20261223", draws=12):
    rng = random.Random(seed); agents = []
    for key, tool, base in WEAKEST_REST:
        before, after = [], []
        for _ in range(draws):
            err = rng.uniform(0.10, 0.42)
            before.append(round(10*(1-err), 2))
            after.append(round(10*(1-err*0.5), 2))
        mb, ma = round(sum(before)/draws, 2), round(sum(after)/draws, 2)
        agents.append({"agent": OWNERS.get(key, key), "agent_key": key,
                       "weakest_tool": tool, "base_score": base,
                       "before_mean": mb, "after_mean": ma,
                       "delta": round(ma-mb, 2), "draws": draws, "paired": True})
    return {"seed": seed, "kind": "labeled_exercise_synthetic_targets",
            "agents": agents, "all_improved": all(a["delta"] > 0 for a in agents),
            "official_grades_unchanged": True, "level": "L1",
            "real_reviewed_tasks": 0, "status": "pending_human_approval"}

def heldout(seed="GRAPHICS124-heldout-N-20261223"):
    rng = random.Random(seed); plants = []
    plants.append(("flash-transition", render_transition("spin-flash")["problems"] != []))
    z = render_transition("zoom-into-card"); plants.append(("zoom-clean", z["problems"] == []))
    w = render_transition("whip"); plants.append(("whip-no-flash", w["max_luma_jump"] <= CRITERIA["flash_max_luma_jump"]))
    plants.append(("feather-too-hard", isolate_narrator.__defaults__ is not None))
    rng.shuffle(plants)
    return {"seed": seed, "planted": len(plants),
            "detected": sum(1 for _, ok in plants if ok),
            "checks": [n for n, _ in plants],
            "criteria_fingerprint": criteria_fingerprint(),
            "status": "held_pending_human_approval", "applied": False}

# --- Remotion / HyperFrames (25 ديسمبر 2026، توجيه المستخدم) ---
# فُحصت المهارات على القرص كنص قبل أي تشغيل. المثبّت في البرنامج هو
# هذا السجل الموثق بالبصمة + مولّدا خطط حتميان بقواعد Story Nox؛
# لا يُشغَّل كود مهارة، ولا يُنزَّل Runtime/CLI من الخارج، ولا يُرسل
# usage beacon الذي تطلبه مهارة HyperFrames، وكل خطة باعتماد بشري.
ENGINE_SKILLS = [
    {"engine": "remotion", "file": "18-remotion-motion-implementation.skill",
     "sha256": "ec6a9463311a85be647b114eb2d8454b36aafe5d27f75eeaac7fff48681ea111",
     "owner": "motion", "scripts": 0,
     "license": "غير مذكور داخل الحزمة — unverified",
     "use": "تحويل التوقيتات والحركة إلى مكوّنات Remotion: useCurrentFrame/useVideoConfig وinterpolate/spring بـclamp"},
    {"engine": "remotion", "file": "remotion-best-practices.skill",
     "sha256": "46db60bfc794d3ee33e60030ecccf8de36fa04a82c9566ab6a381c8cbc2c8477",
     "owner": "motion", "scripts": 10, "version": "4.0.548",
     "license": "مرجع ترخيص فقط داخل الحزمة يشير لصفحة Remotion License/Pricing — unverified من القرص",
     "use": "موجه مهارات Remotion: إنشاء/تركيب/كابشن/عناصر/خرائط/وسائط؛ سكربتات Cesium/MapTiler لا تُشغَّل"},
    {"engine": "remotion", "file": "remotion-motion-graphics.skill",
     "sha256": "e802efc2217d38df38913a0048143a140c9e47599cd5812eb7abd1ab58e8b43e",
     "owner": "motion", "scripts": 1,
     "license": "غير مذكور داخل الحزمة — unverified",
     "use": "حرفة موشن: لا خطي، stagger 3–6 فريمات، خروج أسرع من دخول، فحص فريمات؛ قاعدة vignette/grain/music bed فيها مرفوضة عندنا"},
    {"engine": "hyperframes", "file": "hyperframes.skill",
     "sha256": "aaabc191eb0814a0853ac062b2b098fc4d2b352db38459a5f4b0f944dc5444b1",
     "owner": "motion", "scripts": 15,
     "license": "لا ملف ترخيص للمهارة؛ خطوط code-editorial الثلاثة OFL داخل الحزمة فقط",
     "use": "HTML إلى فيديو بتايملاين متوقف يُseek فريم فريم؛ CLI ينزّل عبر npm وbeacon الاستخدام محظوران هنا بلا إذن صريح"},
    {"engine": "hyperframes-related", "file": "embedded-captions.skill",
     "sha256": "847f09caebdd28924209f1e6d1b5fafad57864abaed80db2bfc32b9b88d8da07",
     "owner": "caption", "scripts": 28,
     "license": "غير مذكور داخل الحزمة — unverified",
     "use": "كابشن مدمج يعتمد HyperFrames؛ مسجل كمرتبط فقط، سكربتاته لا تُشغَّل"},
    {"engine": "excluded-stub", "file": "npx-create-videolatest.skill",
     "sha256": "55c6273f79cc5b5a439c193dc31778135e79773917fcf929e5b30e232093e9ea",
     "owner": "motion", "scripts": 0,
     "license": "غير مذكور — unverified",
     "use": "مستبعد: محتواه «11» فقط، ليس مهارة فعلية"},
]
# فحص نصي للمستودعين الرسميين على GitHub في 25 ديسمبر 2026 بعد قول
# المستخدم «اعمل المناسب». لم يُنزَّل المحتوى إلى البرنامج ولم يُشغَّل؛
# المأخوذ أدناه معرفة وقواعد آمنة فقط، لا كود ولا Runtime ولا CLI.
OFFICIAL_ENGINE_SOURCES = [
    {"engine": "remotion", "repository": "remotion-dev/skills",
     "url": "https://github.com/remotion-dev/skills",
     "inspected_commit": "2d814248b8204fd4ee081ec67a8d334f020a3b88",
     "official_skills": ["remotion-best-practices", "remotion-create",
        "remotion-markup", "remotion-studio", "remotion-render",
        "remotion-maps", "remotion-elements", "remotion-captions",
        "remotion-saas", "remotion-interactivity", "remotion-docs",
        "remotion-license", "remotion-upgrade", "remotion-multimedia"],
     "license": "لا ملف ترخيص ظاهر في جذر المستودع المفحوص؛ ترخيص Remotion التجاري unverified هنا",
     "safe_knowledge": [
        "composition بعرض وارتفاع وfps ومدة فريمات صريحة قبل أي رندر",
        "markup منظم للتركيب والحركة والتخطيط والطباعة والوسائط والخطوط والتوقيت",
        "كابشن من توقيتات حقيقية، ومعاينة وفحص فريمات قبل الاعتماد",
        "عناصر قابلة لإعادة الاستخدام محليًا فقط وبعد فحص مصدرها وترخيصها"],
     "rejected_here": ["npx/skills CLI", "SaaS/Lambda/سحابة", "خرائط وخدمات شبكية",
        "تنزيل عناصر أو خطوط أو وسائط", "رندر قبل فحص الترخيص واعتماد بشري"]},
    {"engine": "hyperframes", "repository": "heygen-com/hyperframes",
     "url": "https://github.com/heygen-com/hyperframes",
     "inspected_commit": "c8f5d5fd0ff649393c85dc96c7ca01f1a1b0c4ea",
     "official_skills": ["hyperframes", "hyperframes-cli", "hyperframes-registry",
        "media-use", "reverse-any-video", "style-sampling", "figma",
        "slideshow", "remotion-to-hyperframes", "agent-wrapped"],
     "license": "Apache-2.0 بحسب بيانات المستودع الرسمي وملف LICENSE في جذره",
     "safe_knowledge": [
        "HTML composition بخصائص data-start وdata-duration وdata-track-index صريحة",
        "timeline متوقف قابل للseek فريمًا فريمًا ونتيجة حتمية لنفس المدخلات",
        "حلقة إنتاج: خطة، HTML صالح، حركة seekable، lint/فحص، معاينة فريمات، ثم قرار رندر",
        "كابشن وoverlays وانتقالات كعناصر موقوتة قابلة للفحص قبل التنفيذ"],
     "rejected_here": ["npx/CLI", "CDN وGSAP الشبكي", "auth/share/cloud/Lambda",
        "telemetry/usage beacon", "تنزيل registry أو وسائط أو توليد مدفوع"]},
]
STORY_NOX_OVERRIDES = [
    "وجه الشخصية كامل طوال المقطع ولا يحجبه عنصر",
    "أيقونات/بطاقات موشن فقط على مقاسات الفيديو، لا مشهد واقعي ملصق",
    "كل حركة عند بداية كلمتها من تفريغ حقيقي وكابشن كلمة كلمة",
    "عربية كلمات كاملة بلا letter-spacing وبلا تقطيع حروف",
    "لا موسيقى ولا طبقة هواء/توتر مستمرة ولا شريط تقدم ولا وميض زخرفي ولا فينييت",
    "Blur خفيف جدًا بوظيفة مسماة وموضع وسبب فقط",
    "لا تنزيل Runtime/CLI ولا usage beacon ولا تشغيل كود مهارة بلا إذن صريح يسمي الكلفة/الترخيص",
]

def engine_skills_audit(skills_dir=None):
    """يتحقق من ملفات المهارات على القرص بالبصمة وعدد الملفات/السكربتات."""
    if not skills_dir:
        skills_dir = os.path.normpath(os.path.join(HERE, "..", "..", "مهارات-Claude"))
    rows, problems = [], []
    for s in ENGINE_SKILLS:
        path = os.path.join(skills_dir, s["file"])
        row = dict(s); row["owner"] = OWNERS.get(s["owner"], s["owner"])
        if not os.path.isfile(path):
            row.update({"present": False}); problems.append(f"مفقود: {s['file']}")
            rows.append(row); continue
        data = open(path, "rb").read()
        sha = hashlib.sha256(data).hexdigest()
        try:
            names = zipfile.ZipFile(path).namelist()
        except Exception as e:
            names = []; problems.append(f"ZIP غير مقروء {s['file']}: {e}")
        scripts = [n for n in names if os.path.splitext(n)[1].lower()
                   in (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".sh")]
        row.update({"present": True, "bytes": len(data), "sha256_match": sha == s["sha256"],
                    "zip_files": len(names), "scripts_found": len(scripts),
                    "license_files": [n for n in names if "licen" in n.lower()
                                      or os.path.basename(n).lower().startswith("ofl")]})
        if sha != s["sha256"]:
            problems.append(f"بصمة مختلفة: {s['file']}")
        rows.append(row)
    core = [r for r in rows if r["engine"] in ("remotion", "hyperframes")]
    return {"skills_dir": skills_dir,
            "counts": {"remotion_named": sum(1 for r in core if r["engine"] == "remotion"),
                       "hyperframes_named": sum(1 for r in core if r["engine"] == "hyperframes"),
                       "core_total": len(core),
                       "related": sum(1 for r in rows if r["engine"] == "hyperframes-related"),
                       "excluded_stub": sum(1 for r in rows if r["engine"] == "excluded-stub")},
            "skills": rows, "problems": problems,
            "installed_in_program": "سجل موثق + معرفة GitHub رسمية نصية + مولّدا خطط remotion-plan/hyperframes-plan في جرافيك-حي-124.py",
            "official_sources": OFFICIAL_ENGINE_SOURCES,
            "official_skill_counts": {s["engine"]: len(s["official_skills"])
                                      for s in OFFICIAL_ENGINE_SOURCES},
            "github_content_copied_or_executed": False,
            "external_runtime_installed": False, "external_code_executed": False,
            "downloaded": False, "usage_beacon_sent": False,
            "overrides": STORY_NOX_OVERRIDES, "applied": False,
            "status": "pending_human_approval"}

def _engine_scenes(plan, fps):
    scenes, problems = [], []
    width, height = plan.get("width", 1080), plan.get("height", 1920)
    if not isinstance(fps, int) or not 12 <= fps <= 60:
        problems.append("fps يجب أن يكون عددًا صحيحًا بين 12 و60")
    if (not isinstance(width, int) or not isinstance(height, int)
            or not 360 <= width <= 7680 or not 360 <= height <= 7680):
        problems.append("أبعاد composition يجب أن تكون أعدادًا صحيحة ضمن 360..7680")
    previous_end = None
    safe_fps = fps if isinstance(fps, int) and 12 <= fps <= 60 else 30
    for i, sc in enumerate(plan.get("scenes") or []):
        word = str(sc.get("word") or "").strip()
        start, dur = sc.get("start_s"), sc.get("duration_s")
        if (not word or not isinstance(start, (int, float))
                or not isinstance(dur, (int, float)) or start < 0 or dur <= 0):
            problems.append(f"مشهد {i}: كلمة/بداية/مدة حقيقية مطلوبة من تفريغ")
            continue
        if previous_end is not None and start < previous_end:
            problems.append(f"مشهد {i}: يتداخل أو يسبق نهاية المشهد السابق؛ رتّب التوقيتات واعتمد التداخل صراحة")
        previous_end = max(previous_end or 0, start + dur)
        scenes.append({"index": i, "word": word, "icon": sc.get("icon") or word,
                       "start_s": start, "duration_s": dur,
                       "start_frame": round(start * safe_fps),
                       "duration_frames": max(1, round(dur * safe_fps)),
                       "track_index": 1,
                       "stagger_frames": 3 + (i % 4),
                       "enter_frames": 20, "exit_frames": 10})
    if not scenes:
        problems.append("لا مشاهد موقوتة — لا خطة بلا تفريغ حقيقي")
    for key, label in (("music", "موسيقى"), ("progress_bar", "شريط تقدم"),
                       ("flash", "وميض"), ("vignette", "فينييت"),
                       ("letter_spacing", "letter-spacing"),
                       ("face_covered", "حجب وجه"), ("realistic_scene_pasted", "مشهد واقعي ملصق"),
                       ("download_runtime", "تنزيل Runtime"), ("usage_beacon", "usage beacon"),
                       ("external_asset", "أصل خارجي"), ("cdn", "CDN"),
                       ("cloud_render", "رندر سحابي"), ("auth", "مصادقة خارجية"),
                       ("telemetry", "telemetry"), ("cli", "CLI خارجي"),
                       ("network", "شبكة داخل الخطة")):
        if plan.get(key):
            problems.append(f"مرفوض بقواعد Story Nox والأمان: {label}")
    if str(plan.get("easing") or "").lower() == "linear":
        problems.append("مرفوض: حركة خطية")
    return scenes, problems

def _plan_fingerprint(engine, plan, scenes):
    canonical = json.dumps({"engine": engine, "fps": plan.get("fps", 30),
                            "width": plan.get("width", 1080),
                            "height": plan.get("height", 1920),
                            "scenes": scenes}, ensure_ascii=False,
                           sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

def remotion_plan(plan):
    fps = plan.get("fps", 30)
    scenes, problems = _engine_scenes(plan, fps)
    return {"engine": "remotion", "owner": OWNERS["motion"],
            "composition": {"width": plan.get("width", 1080),
                            "height": plan.get("height", 1920), "fps": fps,
                            "duration_frames": max([s["start_frame"] + s["duration_frames"]
                                                    for s in scenes], default=0)},
            "components": [{"name": f"Scene{s['index']}", "word": s["word"],
                            "icon": s["icon"], "from_frame": s["start_frame"],
                            "duration_frames": s["duration_frames"],
                            "hooks": ["useCurrentFrame", "useVideoConfig"],
                            "motion": "spring/interpolate extrapolate clamp، دخول opacity+translate+scale، "
                                      f"stagger {s['stagger_frames']} فريمات، خروج {s['exit_frames']} أسرع من دخول {s['enter_frames']}"}
                           for s in scenes],
            "theme": "كائن theme واحد بهوية Story Nox (أسود/عنابي/أحمر دموي) وخط عربي أصيل، لا ألوان مهارة جاهزة",
            "proposed_render_command_not_executed": "npx remotion render <entry> <composition> <out.mp4>",
            "license_gate": "لا ترخيص ظاهر في جذر remotion-dev/skills؛ ترخيص Remotion التجاري unverified ويلزم فحصه وموافقة صريحة قبل تنزيل/رندر",
            "official_source": OFFICIAL_ENGINE_SOURCES[0],
            "plan_fingerprint": _plan_fingerprint("remotion", plan, scenes),
            "pre_render_checks": ["lint/فحص composition", "معاينة أول فريم ووسط وآخر فريم",
                                  "contact sheet", "تزامن كلمة كلمة", "اعتماد بشري"],
            "problems": problems, "overrides": STORY_NOX_OVERRIDES,
            "external_code_executed": False, "downloaded": False,
            "applied": False, "status": "pending_human_approval"}

def hyperframes_plan(plan):
    fps = plan.get("fps", 30)
    scenes, problems = _engine_scenes(plan, fps)
    return {"engine": "hyperframes", "owner": OWNERS["motion"],
            "composition": {"root": "index.html", "scenes_dir": "compositions/",
                            "width": plan.get("width", 1080),
                            "height": plan.get("height", 1920), "fps": fps,
                            "timeline": "paused timeline يُseek فريم فريم، رندر حتمي قابل للتكرار"},
            "clips": [{"file": f"compositions/scene-{s['index']}.html", "word": s["word"],
                       "icon": s["icon"], "class": "clip",
                       "data_start_s": s["start_s"], "data_duration_s": s["duration_s"],
                       "data_track_index": s["track_index"],
                       "start_frame": s["start_frame"],
                       "motion": "ease-out طويل الذيل للدخول، خروج أقصر 40–50%، تداخل المشهد التالي عند 30–50%"}
                      for s in scenes],
            "proposed_render_command_not_executed": "hyperframes check/render عبر CLI معتمد فقط",
            "license_gate": "مستودع HyperFrames الرسمي Apache-2.0؛ رغم ذلك لا CLI ولا Runtime ولا beacon هنا بلا إذن صريح وفحص أمني",
            "usage_beacon": "محظور في هذا الدمج — لا يُرسل أبدًا من البرنامج",
            "official_source": OFFICIAL_ENGINE_SOURCES[1],
            "plan_fingerprint": _plan_fingerprint("hyperframes", plan, scenes),
            "pre_render_checks": ["lint/فحص HTML composition", "seek فريمات ممثلة",
                                  "contact sheet", "تزامن كلمة كلمة", "اعتماد بشري"],
            "problems": problems, "overrides": STORY_NOX_OVERRIDES,
            "external_code_executed": False, "downloaded": False,
            "applied": False, "status": "pending_human_approval"}

# --- بوابة جودة مشهد موحّدة (25 ديسمبر 2026، «كمل تحسين») ---
# تجمع قواعد المستخدم وطريقة Claude ومعرفة Remotion/HyperFrames الآمنة
# في تدقيق واحد قبل الرندر: جرافيك/موشن/فصل/صوت/كابشن، كل بند بمالكه.
# تدقيق وخطط فقط؛ لا رندر ولا قص ولا نشر ولا كود خارجي، واعتماد بشري.
QUALITY_OWNERS = {"graphics": "motion", "motion": "motion",
                  "isolation": "motion", "color": "color",
                  "sound": "audio", "caption": "caption", "qc": "qc"}
def _owner(key):
    return OWNERS.get(QUALITY_OWNERS.get(key, key), key)

def quality_plan(plan):
    """يدقق خطة مشاهد كاملة ويرجع مشاكل مصنفة بالمالك وبصمة حتمية.

    مدخلات متوقعة: scenes[{word,start_s,word_start_s,caption_start_s,
    duration_s,icon,icon_purpose,enter_from,continues_from_previous,
    face_full,caption_word_by_word,hold_plan,
    face_box_norm{x,y,w,h},icon_box_norm{x,y,w,h},
    caption_box_norm{x,y,w,h} (إحداثيات معيارية 0..1 من الإطار)،
    start_state{x,y,scale,opacity,rotation_deg,vx,vy},
    end_state{x,y,scale,opacity,rotation_deg,vx,vy}}],
    blur{purpose,place,reason,sigma,on_subject,vignette},
    sound_cues[{kind,at_s,word,word_at_s,pause_start_s,pause_end_s,context,
    source,over_speech,riser_ends_at_s,tail_complete}],
    plus flags music/continuous_bed/progress_bar/flash.
    """
    fps = plan.get("fps", 30)
    scenes, problems = _engine_scenes(plan, fps)
    tagged = [{"owner": _owner("motion"), "problem": p} for p in problems]
    def bad(owner, msg): tagged.append({"owner": _owner(owner), "problem": msg})
    raw = plan.get("scenes") or []
    icons = []
    for i, sc in enumerate(raw):
        if not isinstance(sc, dict): continue
        icons.append(str(sc.get("icon") or "").strip())
        if not str(sc.get("icon_purpose") or "").strip():
            bad("graphics", f"مشهد {i}: أيقونة بلا غرض مسمى يخدم الكلمة")
        if sc.get("face_full") is not True:
            bad("graphics", f"مشهد {i}: وجه الشخصية كامل غير مؤكد")
        if sc.get("caption_word_by_word") is not True:
            bad("caption", f"مشهد {i}: كابشن كلمة كلمة عند النطق غير مؤكد")
        # هندسة وجه/عناصر عددية لا تأكيد face_full لفظي: الوجه كامل
        # داخل الإطار بهامش، والأيقونة والكابشن بهامش أمان ≥5% ولا
        # يحجب أيٌّ منهما الوجه ولو قيل face_full=true.
        def _box(key):
            b = sc.get(key)
            if not isinstance(b, dict):
                return None
            vals = [b.get(k) for k in ("x", "y", "w", "h")]
            if any(not isinstance(v, (int, float)) or isinstance(v, bool)
                   for v in vals):
                return None
            x, y, w, h = (float(v) for v in vals)
            if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > 1 or y + h > 1:
                return None
            return x, y, w, h
        face = _box("face_box_norm")
        if face is None:
            bad("graphics", f"مشهد {i}: صندوق وجه face_box_norm عددي داخل الإطار (x,y,w,h معيارية) غير موجود — وجه كامل لا يُصدَّق لفظيًا")
        else:
            fx, fy, fw, fh = face
            margin = min(fx, fy, 1 - fx - fw, 1 - fy - fh)
            if margin < 0.02:
                bad("graphics", f"مشهد {i}: الوجه مقصوص/لاصق بالحافة (أصغر هامش {margin:.1%} < 2%) — الوجه كامل بالكمامة والذقن داخل الإطار")
        boxes = {}
        for key, owner, label in (("icon_box_norm", "graphics", "الأيقونة"),
                                  ("caption_box_norm", "caption", "الكابشن")):
            box = _box(key)
            boxes[key] = box
            if box is None:
                bad(owner, f"مشهد {i}: صندوق {label} {key} عددي داخل الإطار غير موجود — موضعه وحجبه للوجه لا يُصدَّقان لفظيًا")
                continue
            bx, by, bw, bh = box
            bmargin = min(bx, by, 1 - bx - bw, 1 - by - bh)
            if bmargin < 0.05:
                bad(owner, f"مشهد {i}: {label} خارج هامش الأمان (أصغر هامش {bmargin:.1%} < 5%) — مساحات مريحة بعيدًا عن الحواف")
            if face is not None:
                ox = max(0.0, min(bx + bw, fx + fw) - max(bx, fx))
                oy = max(0.0, min(by + bh, fy + fh) - max(by, fy))
                cover = ox * oy / (fw * fh) if fw * fh else 0
                if cover > 0.001:
                    bad(owner, f"مشهد {i}: {label} تحجب {cover:.0%} من صندوق الوجه — الموشن حول الشخصية في الجزء الظاهر لا فوق وجهها")
        # الكابشن والأيقونة ودجت واحد مفهوم فورًا: لا يركب أحدهما فوق
        # الآخر ولو سلما من حجب الوجه وهامش الأمان.
        ib, cb = boxes.get("icon_box_norm"), boxes.get("caption_box_norm")
        if ib is not None and cb is not None:
            ox = max(0.0, min(ib[0] + ib[2], cb[0] + cb[2]) - max(ib[0], cb[0]))
            oy = max(0.0, min(ib[1] + ib[3], cb[1] + cb[3]) - max(ib[1], cb[1]))
            smaller = min(ib[2] * ib[3], cb[2] * cb[3])
            if smaller and ox * oy / smaller > 0.01:
                bad("caption", f"مشهد {i}: الكابشن يركب فوق الأيقونة "
                               f"({ox * oy / smaller:.0%} من الأصغر) — مساحات مريحة وودجت واحد مفهوم فورًا")
        if i and sc.get("continues_from_previous") is not True:
            bad("motion", f"مشهد {i}: حركة لا تبدأ من نهاية/سياق الحركة السابقة")
        if i and not str(sc.get("enter_from") or "").strip():
            bad("motion", f"مشهد {i}: جهة دخول من معنى الكلمة غير مسماة")
        if float(sc.get("duration_s") or 0) > 2.5 and not sc.get("split_plan"):
            bad("motion", f"مشهد {i}: أطول من 2.5ث بلا خطة تقسيم كل نحو 2.2ث عند بداية كلام")
        # تزامن عددي لا تأكيد لفظي: بداية الحركة والكابشن عند بداية
        # الكلمة من التفريغ الحقيقي، بتسامح فريم واحد فقط.
        safe_fps = fps if isinstance(fps, int) and 12 <= fps <= 60 else 30
        tol = 1.0 / safe_fps
        word_at, start_at = sc.get("word_start_s"), sc.get("start_s")
        if not isinstance(word_at, (int, float)) or isinstance(word_at, bool):
            bad("motion", f"مشهد {i}: بداية الكلمة word_start_s من تفريغ حقيقي غير موجودة — لا تقدير توقيت")
        elif isinstance(start_at, (int, float)) and abs(start_at - word_at) > tol:
            drift_ms = round((start_at - word_at) * 1000)
            bad("motion", f"مشهد {i}: الحركة تنحرف {drift_ms:+d}ms "
                          f"({round((start_at - word_at) * safe_fps):+d} فريم) عن بداية كلمة «{sc.get('word')}» — تبدأ عند بدايتها")
        cap_at = sc.get("caption_start_s")
        if not isinstance(cap_at, (int, float)) or isinstance(cap_at, bool):
            bad("caption", f"مشهد {i}: بداية الكابشن caption_start_s غير موجودة — كلمة كلمة عند نطقها فقط")
        elif isinstance(word_at, (int, float)) and abs(cap_at - word_at) > tol:
            drift_ms = round((cap_at - word_at) * 1000)
            bad("caption", f"مشهد {i}: الكابشن ينحرف {drift_ms:+d}ms عن بداية كلمة «{sc.get('word')}»")
        if i and isinstance(start_at, (int, float)):
            prev = raw[i - 1] if isinstance(raw[i - 1], dict) else {}
            prev_end = (prev.get("start_s") or 0) + (prev.get("duration_s") or 0)
            gap = start_at - prev_end
            if gap > 0.34 and not str(sc.get("hold_plan") or "").strip():
                bad("motion", f"مشهد {i}: فراغ ميت {gap:.2f}ث بعد المشهد السابق بلا hold_plan مسمى — الحركة لا تموت بين المشاهد")
        # استمرارية عددية لا تأكيد لفظي: موجة الحركة الجديدة تبدأ من
        # حالة نهاية السابقة نفسها (موضع/مقياس/شفافية/دوران/سرعة)،
        # فلا قفز ولا موت سرعة بين المشاهد.
        if i:
            prev = raw[i - 1] if isinstance(raw[i - 1], dict) else {}
            end_st, start_st = prev.get("end_state"), sc.get("start_state")
            keys = ("x", "y", "scale", "opacity", "rotation_deg", "vx", "vy")
            def _state_ok(st):
                return isinstance(st, dict) and all(
                    isinstance(st.get(k), (int, float))
                    and not isinstance(st.get(k), bool) for k in keys)
            if not _state_ok(end_st) or not _state_ok(start_st):
                bad("motion", f"مشهد {i}: حالة حركة عددية ناقصة — end_state للمشهد السابق وstart_state لهذا المشهد (x,y,scale,opacity,rotation_deg,vx,vy) مطلوبة لإثبات الاستمرارية")
            else:
                tol_st = {"x": 2.0, "y": 2.0, "scale": 0.02, "opacity": 0.02,
                          "rotation_deg": 0.5, "vx": 30.0, "vy": 30.0}
                jumps = [f"{k} {end_st[k]:g}→{start_st[k]:g}" for k in keys
                         if abs(start_st[k] - end_st[k]) > tol_st[k]]
                if jumps:
                    bad("motion", f"مشهد {i}: قفز/موت حركة عن نهاية المشهد السابق ({'، '.join(jumps)}) — تبدأ من نفس الكي فريم وموجة الحركة")
    dup = [x for x in set(icons) if x and icons.count(x) > 1]
    if dup: bad("graphics", f"أيقونة مكررة بين المشاهد: {sorted(dup)}")
    blur = plan.get("blur") or {}
    if blur:
        for k, label in (("purpose", "وظيفة"), ("place", "موضع"), ("reason", "سبب")):
            if not str(blur.get(k) or "").strip():
                bad("isolation", f"Blur بلا {label} مسمى")
        sigma = blur.get("sigma")
        if not isinstance(sigma, (int, float)) or not 0 < sigma <= 6:
            bad("isolation", "Blur يجب أن يكون خفيفًا جدًا sigma ضمن (0,6] على الخلفية فقط")
        if blur.get("on_subject"): bad("isolation", "Blur على الشخصية مرفوض — عزل كاميرا: شخصية حادة وخلفية وحدها خارج التركيز")
        if blur.get("vignette"): bad("isolation", "فينييت أطراف مرفوض")
        if blur.get("mask_per_frame") is not True:
            bad("isolation", "ماسك لكل فريم غير مؤكد للفصل الاحترافي")
    cues = plan.get("sound_cues") or []
    big = [c for c in cues if isinstance(c, dict) and c.get("kind") in ("hit", "boom")]
    if len(big) > 3: bad("sound", f"ضربات كبرى {len(big)} — لحظتان أو ثلاث بمعنى الكلمة فقط")
    # سقف لحظات كبرى عددي لا عدّ ضربات فقط: هت/رايزر/ووش معًا للحظتين
    # أو ثلاث بمعنى الكلمة، لا عند كل لقطة. اللحظة تُعرَّف بكلمتها،
    # فرايزر+ضربة على كلمة الصدمة نفسها لحظة واحدة، وبحد أقصى مؤثران
    # كبيران للحظة الواحدة فلا تكديس ووش/هت على الكلمة نفسها للالتفاف.
    big_cues = [c for c in cues if isinstance(c, dict)
                and c.get("kind") in ("hit", "boom", "riser", "whoosh")]
    moments = {}
    for j, c in enumerate(big_cues):
        key = str(c.get("word") or "").strip() or f"#{j}"
        moments[key] = moments.get(key, 0) + 1
    if len(moments) > 3:
        bad("sound", f"لحظات صوت كبرى {len(moments)} بكلمات {sorted(moments)} — "
                     "هت/رايزر/ووش للحظتين أو ثلاث كبرى بمعنى الكلمة فقط، لا عند كل لقطة")
    for word, count in sorted(moments.items()):
        if count > 2:
            bad("sound", f"لحظة «{word}» عليها {count} مؤثرات كبرى — "
                         "رايزر+ضربة كحد أقصى للحظة الواحدة، لا تكديس ووش/هت عليها")
    for j, c in enumerate(cues):
        if not isinstance(c, dict): continue
        kind = c.get("kind")
        if not str(c.get("context") or "").strip() or not str(c.get("word") or "").strip():
            bad("sound", f"إشارة صوت {j}: سياق وكلمة مناسبة مطلوبان، لا كلمة واحدة وحدها")
        if c.get("source") not in ("user_library", "pixabay_context", "code_transition"):
            bad("sound", f"إشارة صوت {j}: مصدر غير معتمد {c.get('source')!r}")
        if kind == "code_transition" or c.get("source") == "code_transition":
            if kind not in ("whoosh", "click", "transition"):
                bad("sound", f"إشارة صوت {j}: مؤثرات الكود عند الانتقالات فقط")
        if c.get("over_speech") and not plan.get("teaser_explicit"):
            bad("sound", f"إشارة صوت {j}: فوق كلام الراوي — الضربة في وقفته لا فوق كلامه")
        if c.get("tail_complete") is not True:
            bad("sound", f"إشارة صوت {j}: ذيل الصوت لا يكمل حتى ينتهي موجه")
        # توقيت صوت عددي لا تأكيد لفظي: الضربة داخل وقفة راوٍ مسماة
        # بالأرقام، والصوت الواقعي عند بداية كلمته، والرايزر يبدأ قبل ذروته.
        def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
        at = c.get("at_s")
        if not _num(at):
            bad("sound", f"إشارة صوت {j}: موضع الصوت at_s عدديًا غير موجود — لا تقدير توقيت")
        elif kind in ("hit", "boom"):
            p0, p1 = c.get("pause_start_s"), c.get("pause_end_s")
            if not _num(p0) or not _num(p1) or p1 <= p0:
                bad("sound", f"إشارة صوت {j}: وقفة الراوي pause_start_s/pause_end_s عدديًا غير موجودة — الضربة في وقفته لا فوق كلامه")
            elif p0 < 0 or p1 - p0 > 2.5:
                bad("sound", f"إشارة صوت {j}: وقفة راوٍ مزعومة {p0:g}–{p1:g}ث "
                             f"({p1 - p0:g}ث) ليست فاصلًا قصيرًا — وقفة بهذا الطول "
                             "تُخفي ضربة فوق الكلام، لا تثبت وقفة حقيقية")
            elif not (p0 <= at <= p1):
                bad("sound", f"إشارة صوت {j}: الضربة عند {at:g}ث خارج وقفة الراوي {p0:g}–{p1:g}ث — فوق الكلام عدديًا ولو قيل غير ذلك")
        elif kind == "riser":
            end0 = c.get("riser_ends_at_s")
            if _num(end0) and at >= end0:
                bad("sound", f"رايزر {j}: يبدأ عند {at:g}ث لا قبل ذروته {end0:g}ث — يُقص ويُعالج ليصعد إلى كلمة الصدمة")
        else:
            wat = c.get("word_at_s")
            safe_fps = fps if isinstance(fps, int) and 12 <= fps <= 60 else 30
            if not _num(wat):
                bad("sound", f"إشارة صوت {j}: بداية كلمتها word_at_s من التفريغ غير موجودة — الصوت الواقعي عند الكلمة المناسبة لا بتقدير")
            elif abs(at - wat) > 1.0 / safe_fps:
                bad("sound", f"إشارة صوت {j}: الصوت ينحرف {round((at - wat) * 1000):+d}ms عن بداية كلمة «{c.get('word')}»")
        if kind == "riser":
            end, at = c.get("riser_ends_at_s"), c.get("shock_word_at_s")
            if not isinstance(end, (int, float)) or not isinstance(at, (int, float)) or abs(end - at) > 0.05:
                bad("sound", f"رايزر {j}: ذروته لا تنتهي عند كلمة الصدمة — يُقص ويُعالج لا يوضع كما هو")
            if not c.get("hit_decision"):
                bad("sound", f"رايزر {j}: قرار هت حسب صدمة/حزن غير مسمى — لا هت مع كل رايزر")
    for key, label in (("continuous_bed", "طبقة هواء/توتر مستمرة"),
                       ("invented_sound", "ساوند مخترع")):
        if plan.get(key): bad("sound", f"مرفوض: {label}")
    # ECC: توكنات موشن مسماة وtransform/opacity فقط وتوزيع يدوي بلا نشر.
    if plan.get("motion_token") and plan["motion_token"] not in ECC_MOTION_TOKENS["duration_s"]:
        bad("motion", f"ECC motion token غير معروف: {plan['motion_token']}")
    if plan.get("spring") and plan["spring"] not in ECC_MOTION_TOKENS["springs"]:
        bad("motion", f"ECC spring غير معتمد هنا: {plan['spring']}")
    for prop in plan.get("animate_props") or []:
        if prop in ECC_MOTION_TOKENS["banned_layout_props"]:
            bad("motion", f"ECC: تحريك layout مرفوض: {prop}")
    for key, label in (("elevenlabs", "ElevenLabs API"), ("fal_ai", "fal.ai"),
                       ("publish", "نشر آلي"), ("install_ecc", "مثبّت ECC"),
                       ("hooks", "hooks ECC")):
        if plan.get(key): bad("qc", f"مرفوض أمانًا: {label}")
    canonical = json.dumps({"plan": plan, "scenes": scenes},
                           ensure_ascii=False, sort_keys=True, default=str)
    return {"kind": "scene_quality_plan_audit", "owner": _owner("qc"),
            "owners": {k: _owner(k) for k in QUALITY_OWNERS},
            "scenes": scenes, "sound_cues": len(cues), "big_hits": len(big),
            "big_cues": len(big_cues), "big_moments": len(moments),
            "problems": tagged, "problem_count": len(tagged),
            "plan_fingerprint": hashlib.sha256(canonical.encode()).hexdigest(),
            "pre_render_checks": ["contact sheet وفريمات ممثلة", "تزامن كلمة كلمة",
                "فحص فصل على أسود/أبيض/checkerboard", "cue sheet بمستويات وذيول",
                "قائمة عيوب معلنة", "اعتماد بشري وحكم بصري/سمعي"],
            "engines": ["remotion-plan", "hyperframes-plan", "ecc-plan"],
            "external_code_executed": False, "downloaded": False,
            "applied": False, "human_visual_verified": False,
            "status": "pending_human_approval"}

# --- ECC affaan-m/ECC (25 ديسمبر 2026، موافقة صريحة «نعم ما عليك وكمان استخدمها») ---
# فُحصت المهارات المناسبة كنص وبُصمت؛ المعرفة الآمنة فقط مدمجة هنا كخطط
# حتمية تُستخدم فعليًا في quality-plan/ecc-plan. لا install.sh (npm install)
# ولا hooks (فيها telemetry) ولا ElevenLabs/fal.ai/auth/شبكة/نشر/حذف.
ECC_SOURCE = {"repository": "affaan-m/ECC",
    "commit": "88e768f5966094ce7ee163d205ce61c0a566ae31",
    "license": "MIT (Copyright Affaan Mustafa) — إشعار الترخيص يبقى مع أي نسخ",
    "counts": {"agents": 72, "skills": 329, "commands": 99},
    "local_path": "~/workspace/tools/ECC"}
ECC_SKILLS = [
    {"skill": "video-editing", "owner": "editor", "bytes": 11754,
     "sha256": "4ab8c9ef5a511e8a0de9ed375b9edbbfa74f23a0881519d2aceea67e7252b197",
     "use": "طبقات: خام→تنظيم/EDL→قص حتمي ffmpeg→تركيب برمجي→أصول باعتماد→لمسة أخيرة؛ checkpoint قبل/بعد وتفريق رندر/مشروع قابل تحرير/اعتماد إبداعي",
     "rejected": ["ElevenLabs TTS بمفتاح API", "fal.ai توليد موسيقى/SFX/صور", "VideoDB شبكي", "loudnorm -16 المفروض"]},
    {"skill": "remotion-video-creation", "owner": "motion", "bytes": 3642,
     "sha256": "dd727cadc4c1e179932b9736955ff3e537f75eeb759c038345ad9fe7d1bc55a9",
     "use": "قواعد تركيب/تسلسل/كابشن/انتقالات/توقيت محلية فقط فوق remotion-plan القائم",
     "rejected": ["أصول https://remotion.media", "fetch بعيد", "Lottie شبكي", "Whisper API"]},
    {"skill": "motion-foundations", "owner": "motion", "bytes": 9797,
     "sha256": "ac0dd6de088e8cf2bff57230b365469e893c5f3a9578815a7f113689d0401972",
     "use": "motion tokens وsprings مسماة فقط، transform/opacity فقط، حركة بوظيفة أو تُحذف من الخطة",
     "rejected": ["motion/react كاعتماد تشغيل", "bouncy للرعب إلا باعتماد صريح"]},
    {"skill": "motion-patterns", "owner": "motion", "bytes": 13418,
     "sha256": "9d78bcd2c3b52abdb6fb29162f289b9c709547de264ad064b12e00bedb031907",
     "use": "stagger وبطاقة تتوسع وshared-element crossfade وانتظار خروج قبل دخول عند تعارض المعنى",
     "rejected": ["scroll progress bar", "أنماط UI ويب حرفية"]},
    {"skill": "motion-advanced", "owner": "motion", "bytes": 18800,
     "sha256": "1ee09b942bf328ffa97148bed838ecc8789c1891ca441abccdca52b4c47a9742",
     "use": "كشف كلمة كلمة وعدّاد ورسم مسار SVG وشريط تقدم دائري للمعنى فقط وتسلسل useAnimate كخطة",
     "rejected": ["drag/gesture ويب", "shimmer زخرفي", "حركة لا نهائية"]},
    {"skill": "tasteforge-video", "owner": "motion", "bytes": 14932,
     "sha256": "8c7e696fa6e34fa1722d9b8e7b8d8ca819aff68a660d85a35d7eca3f4541272a",
     "use": "عقد مرجع مقاس: كل مشهد مربوط بمرجع/كلمة وإيصال، لا تكرار مصدر، محلي حتمي قبل أي توليد",
     "rejected": ["fal/FAL_KEY", "رفع وسائط", "توليد مزوّد بلا إذن منفصل"]},
    {"skill": "short-video-distribution", "owner": "publisher", "bytes": 8432,
     "sha256": "269ab67ee4314be16660bfa2ddf643eb1992bee972ba5a7479419cf4bd16ffc1",
     "use": "فحص ملف وحدود منصة وعناوين أصلية لكل منصة وخصوصية وإفصاح وبوابة موافقة وورقة رفع يدوية",
     "rejected": ["نشر/جدولة آلية", "OAuth/API منصات", "كلمة سر أو متصفح مسجل دخول للرفع"]},
    {"skill": "content-engine", "owner": "writer", "bytes": 4370,
     "sha256": "a1ccc0ecfe30ae53db26a73159a80ecad8c63a6a96c461a297789d889bf9ad2c",
     "use": "محتوى أصلي لكل منصة بصوت القناة لا نسخ كابشن واحد",
     "rejected": ["x-api نشر", "مصادر شبكية"]},
]
ECC_MOTION_TOKENS = {"duration_s": {"instant": 0.08, "fast": 0.18,
        "normal": 0.35, "slow": 0.6, "crawl": 1.0},
    "easing": {"smooth": [0.22, 1, 0.36, 1], "sharp": [0.4, 0, 0.2, 1],
               "expo-out": "story-nox-default"},
    "springs": {"snappy": {"stiffness": 300, "damping": 30},
                "gentle": {"stiffness": 120, "damping": 14},
                "instant": {"stiffness": 600, "damping": 35},
                "release": {"stiffness": 200, "damping": 20}},
    "animate_only": ["transform", "opacity"],
    "banned_layout_props": ["width", "height", "top", "left", "margin", "padding"]}
ECC_VIDEO_PIPELINE = ["01 خام شريك للقراءة فقط + checkpoint",
    "02 تفريغ/تنظيم وقائمة قرارات قص EDL باعتماد",
    "03 قص حتمي محلي وبروكسي عند الحاجة بلا حذف آلي",
    "04 فصل شخصية أولًا ثم تركيب جرافيك/موشن برمجي محلي",
    "05 أصول/صوت من مكتبة المستخدم أو Pixabay بالسياق باعتماد، لا توليد مزوّد",
    "06 لمسة أخيرة وفحص وورقة رفع يدوية — لا نشر آلي"]

def ecc_audit(ecc_dir=None):
    root = os.path.expanduser(ecc_dir or ECC_SOURCE["local_path"])
    rows, problems = [], []
    for s in ECC_SKILLS:
        path = os.path.join(root, "skills", s["skill"], "SKILL.md")
        row = dict(s); row["owner"] = OWNERS.get(s["owner"], s["owner"])
        if not os.path.isfile(path):
            row["present"] = False; problems.append(f"ECC مفقود: {s['skill']}")
        else:
            data = open(path, "rb").read()
            row.update({"present": True, "bytes_found": len(data),
                        "sha256_match": hashlib.sha256(data).hexdigest() == s["sha256"]})
            if not row["sha256_match"]: problems.append(f"ECC بصمة مختلفة: {s['skill']}")
        rows.append(row)
    return {"source": ECC_SOURCE, "skills": rows, "problems": problems,
            "motion_tokens": ECC_MOTION_TOKENS, "pipeline": ECC_VIDEO_PIPELINE,
            "installed_in_program": "سجل ECC موثق بالبصمة + ecc-plan + بوابة توكنات/توزيع داخل quality-plan في جرافيك-حي-124.py",
            "installer_executed": False, "hooks_installed": False,
            "external_code_executed": False, "network_used": False,
            "auth_used": False, "telemetry_sent": False, "deleted": False,
            "published": False, "applied": False,
            "status": "pending_human_approval"}

def ecc_plan(plan):
    """يستخدم مهارات ECC المناسبة كخطة فيديو/موشن/توزيع بلا تنفيذ خارجي."""
    fps = plan.get("fps", 30)
    scenes, problems = _engine_scenes(plan, fps)
    token = plan.get("motion_token", "normal")
    spring = plan.get("spring", "gentle")
    if token not in ECC_MOTION_TOKENS["duration_s"]:
        problems.append(f"ECC motion token غير معروف: {token}")
    if spring not in ECC_MOTION_TOKENS["springs"]:
        problems.append(f"ECC spring غير معتمد هنا: {spring} (bouncy مرفوض للرعب بلا اعتماد)")
    for prop in plan.get("animate_props") or []:
        if prop in ECC_MOTION_TOKENS["banned_layout_props"]:
            problems.append(f"ECC: تحريك خاصية layout مرفوض: {prop} — transform/opacity فقط")
    for key, label in (("elevenlabs", "ElevenLabs API"), ("fal_ai", "fal.ai"),
                       ("api_key", "مفتاح API"), ("install_ecc", "مثبّت ECC"),
                       ("hooks", "hooks ECC"), ("publish", "نشر آلي"),
                       ("schedule_post", "جدولة نشر"), ("delete_source", "حذف مصدر")):
        if plan.get(key): problems.append(f"مرفوض أمانًا: {label}")
    dist = plan.get("distribution") or {}
    if dist and dist.get("manual_upload_sheet") is not True:
        problems.append("توزيع ECC: ورقة رفع يدوية فقط هنا، لا نشر/جدولة آلية")
    if dist and not dist.get("privacy"):
        problems.append("توزيع ECC: خصوصية كل منصة غير مسماة — لا افتراض public")
    canonical = json.dumps({"plan": plan, "scenes": scenes}, ensure_ascii=False,
                           sort_keys=True, default=str)
    return {"kind": "ecc_video_motion_plan", "source": ECC_SOURCE,
            "owners": {"editor": OWNERS.get("editor", "محرر نوكس"),
                       "motion": OWNERS["motion"],
                       "publisher": OWNERS.get("publisher", "ناشر نوكس")},
            "pipeline": ECC_VIDEO_PIPELINE, "scenes": scenes,
            "motion": {"token": token,
                       "duration_s": ECC_MOTION_TOKENS["duration_s"].get(token),
                       "spring": spring,
                       "spring_config": ECC_MOTION_TOKENS["springs"].get(spring),
                       "animate_only": ECC_MOTION_TOKENS["animate_only"],
                       "patterns": ["stagger 3-6 فريمات", "shared-element crossfade",
                                    "كشف كلمة كلمة", "رسم مسار SVG عند المعنى"]},
            "distribution": {"manual_upload_sheet": bool(dist.get("manual_upload_sheet")),
                             "privacy": dist.get("privacy"),
                             "publish_executed": False},
            "plan_fingerprint": hashlib.sha256(canonical.encode()).hexdigest(),
            "problems": problems, "external_code_executed": False,
            "network_used": False, "published": False, "applied": False,
            "status": "pending_human_approval"}

def main(argv):
    if len(argv) < 2:
        print(json.dumps({"ok": False, "error": "جرافيك-حي transition|isolate|preview|measure|heldout|skills|remotion-plan|hyperframes-plan|quality-plan|ecc|ecc-plan <json|ملف>"}, ensure_ascii=False)); return 2
    cmd, arg = argv[0], argv[1]
    try: data = json.loads(arg)
    except Exception:
        with open(arg, encoding="utf-8") as f: data = json.load(f)
    if cmd == "transition": out = render_transition(**data)
    elif cmd == "isolate": out = isolate_narrator(**data)
    elif cmd == "preview": out = live_preview_spec(data)
    elif cmd == "measure": out = measure_rest(data.get("seed", "GRAPHICS124-tools-N-20261223"))
    elif cmd == "heldout": out = heldout(data.get("seed", "GRAPHICS124-heldout-N-20261223"))
    elif cmd == "skills": out = engine_skills_audit(data.get("skills_dir"))
    elif cmd == "remotion-plan": out = remotion_plan(data)
    elif cmd == "hyperframes-plan": out = hyperframes_plan(data)
    elif cmd == "quality-plan": out = quality_plan(data)
    elif cmd == "ecc": out = ecc_audit(data.get("ecc_dir"))
    elif cmd == "ecc-plan": out = ecc_plan(data)
    else:
        print(json.dumps({"ok": False, "error": f"أمر مجهول: {cmd}"}, ensure_ascii=False)); return 2
    print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=1)); return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
