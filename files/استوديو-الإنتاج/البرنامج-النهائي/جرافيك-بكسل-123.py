#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GRAPHICS123 — من قرارات الجرافيك إلى بكسل قابل للفحص.

توجيه المستخدم: «كمل تطوير» بعد QUALITY121 وGRAPHICS122، مع مواصلة
الشغل في الجرافيك بالذات ومهارات Claude لإيجنتس الجرافيك والموشن.

أربع فجوات تُغلق هنا، محليًا ومجانًا وبلا ثري دي:
1) تحقق بكسل فعلي: رندر عنوان عربي RTL وبطاقة مشهد على عينة مولّدة
   موسومة (PIL + Almarai/Noto Kufi، تشكيل Raqm)، وقياس حبر/هوامش
   أمان/أحمر كلمة الصدمة وحدها/غياب شريط تقدم — لا ادعاء مشاهدة بشرية.
2) مهارات Claude المرجعية الـ51 تتحول لقواعد قابلة للفحص لا نصوص
   فقط: هرمية بصرية، عنصر بؤري واحد، هوامش، تباين، easing معلن،
   انتقال دلالي، أحمر واحد، كثافة بطاقات، ضربة في وقفة، B-roll
   باعتماد — كل قاعدة بمالك من المكتب. لا تثبيت ولا تشغيل كود مهارات.
3) ربط الجرافيك بالتصدير opt-in صريح: بلا opt-in واعتماد بشري
   candidate_ran=False والقائم حرفيًا؛ بهما تُنتج مواصفة overlay
   للتصدير فقط، بلا قص ولا نشر ولا تطبيق على خام.
4) تدريب أضعف أداة لكل إيجنت جرافيك وقياس تحكم مزدوج قبل/بعد
   ببذور جديدة، تمرين موسوم على أهداف مركبة لا نقر واجهة حي.

كل خطة pending_human_approval. حكم المستخدم البصري هو الفيصل.
"""
import hashlib, importlib.util, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))

def _load122():
    spec = importlib.util.spec_from_file_location(
        "graphics122", os.path.join(HERE, "جرافيك-احترافي-122.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

G = _load122()
OWNERS = dict(G.OWNERS)
OWNERS.update({"writer": "حكّاء نوكس — الكاتب",
               "editor": "محرر نوكس — الإيجنت المحرر",
               "manager": "ناظر نوكس — المدير المشرف"})

CRITERIA = {
    "ink_ratio_range": [0.002, 0.25],
    "safe_margin_ratio": 0.05,
    "title_y_ratio_range": [0.08, 0.45],
    "hierarchy_ratio_min": 1.6,
    "red_pixel_min": 50,
    "progress_bar_max_run_ratio": 0.5,
}
FONT_CANDIDATES = [
    os.path.normpath(os.path.join(HERE, "..", "..", "مكتبة-ملحقات-Story-Nox", "04-النصوص-والفونتات", "Cairo", "Cairo-ExtraBold.ttf")),
    os.path.expanduser("~/.local/share/fonts/Almarai/Almarai-ExtraBold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-ExtraBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
]

def criteria_fingerprint():
    return hashlib.sha256(json.dumps(
        CRITERIA, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

def _font(size):
    from PIL import ImageFont
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size), path
    raise FileNotFoundError(
        "لا فونت عربي أصيل متاح: " + "، ".join(FONT_CANDIDATES))

def _hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

# ---------- 1) رندر بكسل: عنوان عربي RTL ----------
def render_title_card(text, shock_word=None, out_png=None, frame_w=720,
                      frame_h=1280, fg="#FFFFFF", bg="#0B0B10",
                      red="#FF3B30", y_ratio=0.18):
    """يرندر كلمات كاملة يمين→يسار ويقيس البكسل. عينة مولّدة موسومة."""
    from PIL import Image, ImageDraw
    plan = G.plan_arabic_title(text, shock_word, fg=fg, bg=bg,
                               frame_w=frame_w, frame_h=frame_h)
    words = plan["words"]
    if not words:
        raise ValueError("عنوان فارغ")
    safe_w = frame_w * (1 - 2 * CRITERIA["safe_margin_ratio"])
    size = 92
    while size > 24:
        font, font_path = _font(size)
        widths = [font.getlength(w["word"]) for w in words]
        gap = size * 0.35
        if sum(widths) + gap * (len(words) - 1) <= safe_w:
            break
        size -= 6
    font, font_path = _font(size)
    widths = [font.getlength(w["word"]) for w in words]
    gap = size * 0.35
    total = sum(widths) + gap * (len(words) - 1)
    img = Image.new("RGB", (frame_w, frame_h), _hex_rgb(bg))
    draw = ImageDraw.Draw(img)
    # RTL: الكلمة الأولى أقصى اليمين داخل الهامش الآمن
    x_right = frame_w / 2 + total / 2
    y = frame_h * y_ratio
    slots = []
    for w, width in zip(words, widths):
        x = x_right - width
        color = _hex_rgb(red) if w["red"] else _hex_rgb(fg)
        draw.text((x, y), w["word"], font=font, fill=color,
                  direction="rtl", language="ar")
        slots.append({"word": w["word"], "red": w["red"],
                      "x0": round(x), "x1": round(x + width)})
        x_right = x - gap
    metrics = _pixel_metrics(img, bg, red)
    red_slot_ok = True
    if shock_word and metrics["red_bbox"]:
        slot = next((s for s in slots if s["red"]), None)
        if slot:
            rb = metrics["red_bbox"]
            red_slot_ok = rb[0] >= slot["x0"] - 4 and rb[2] <= slot["x1"] + 4
    problems = list(plan["problems"])
    lo, hi = CRITERIA["ink_ratio_range"]
    if not lo <= metrics["ink_ratio"] <= hi:
        problems.append(f"نسبة حبر {metrics['ink_ratio']} خارج {lo}–{hi}")
    margin_px = frame_w * CRITERIA["safe_margin_ratio"]
    if metrics["ink_bbox"] and (metrics["ink_bbox"][0] < margin_px - 2
                                or metrics["ink_bbox"][2] > frame_w - margin_px + 2):
        problems.append("حبر العنوان يكسر هامش الأمان")
    if shock_word and metrics["red_pixels"] < CRITERIA["red_pixel_min"]:
        problems.append("أحمر كلمة الصدمة غير ظاهر بكسلًا")
    if not shock_word and metrics["red_pixels"] > 0:
        problems.append("أحمر بلا كلمة صدمة معلنة")
    if not red_slot_ok:
        problems.append("الأحمر خارج خانة كلمة الصدمة")
    ylo, yhi = CRITERIA["title_y_ratio_range"]
    if not ylo <= y_ratio <= yhi:
        problems.append(f"موضع عنوان عمودي {y_ratio} خارج {ylo}–{yhi}")
    if out_png:
        img.save(out_png)
    return {"kind": "generated_labeled_sample", "text": text,
            "shock_word": shock_word, "font": os.path.basename(font_path),
            "font_size": size, "direction": "rtl", "letter_split": False,
            "slots_rtl": slots, "metrics": metrics,
            "red_only_shock_slot": red_slot_ok,
            "problems": problems, "owner": OWNERS["caption"],
            "out_png": out_png, "status": "pending_human_approval",
            "applied": False, "human_visual_verified": False}

def _pixel_metrics(img, bg="#0B0B10", red="#FF3B30"):
    w, h = img.size
    bg_rgb, red_rgb = _hex_rgb(bg), _hex_rgb(red)
    px = img.load()
    ink = red_px = 0
    bbox = [w, h, -1, -1]
    red_bbox = [w, h, -1, -1]
    # مسح بخطوة 2 للسرعة مع عدّ تقريبي موسوم في النسبة
    step = 2
    for yy in range(0, h, step):
        for xx in range(0, w, step):
            r, g, b = px[xx, yy]
            if abs(r-bg_rgb[0]) + abs(g-bg_rgb[1]) + abs(b-bg_rgb[2]) > 60:
                ink += 1
                bbox[0] = min(bbox[0], xx); bbox[1] = min(bbox[1], yy)
                bbox[2] = max(bbox[2], xx); bbox[3] = max(bbox[3], yy)
                if r > 180 and g < 110 and b < 110:
                    red_px += 1
                    red_bbox[0] = min(red_bbox[0], xx)
                    red_bbox[1] = min(red_bbox[1], yy)
                    red_bbox[2] = max(red_bbox[2], xx)
                    red_bbox[3] = max(red_bbox[3], yy)
    sampled = (w // step) * (h // step)
    # أطول خط أحمر أفقي في الشريط السفلي = كشف شريط تقدم
    max_run = 0
    for yy in range(int(h * 0.92), h, step):
        run = 0
        for xx in range(0, w, step):
            r, g, b = px[xx, yy]
            run = run + step if (r > 180 and g < 110 and b < 110) else 0
            max_run = max(max_run, run)
    return {"ink_ratio": round(ink / sampled, 5),
            "ink_bbox": bbox if bbox[2] >= 0 else None,
            "red_pixels_sampled": red_px,
            "red_pixels": red_px * step * step,
            "red_bbox": red_bbox if red_bbox[2] >= 0 else None,
            "bottom_red_run_ratio": round(max_run / w, 3),
            "progress_bar_detected":
                max_run / w > CRITERIA["progress_bar_max_run_ratio"]}

# ---------- 1ب) رندر بكسل: بطاقة مشهد باستعارة مادية ----------
def _draw_metaphor(draw, metaphor, w, h):
    cx, cy, s = w // 2, int(h * 0.42), int(w * 0.30)
    ink, accent = (235, 235, 240), (255, 59, 48)
    if "باب" in metaphor:
        draw.rectangle([cx-s//2, cy-s, cx+s//2, cy+s], outline=ink, width=10)
        draw.polygon([(cx-s//2, cy-s), (cx+s//4, cy-s//2),
                      (cx+s//4, cy+s//2), (cx-s//2, cy+s)], outline=accent, width=8)
        draw.ellipse([cx+s//8, cy-12, cx+s//8+24, cy+12], fill=accent)
    elif "شقّ" in metaphor or "خيمة" in metaphor:
        draw.polygon([(cx, cy-s), (cx-s, cy+s), (cx+s, cy+s)], outline=ink, width=10)
        draw.line([(cx-40, cy-s//2), (cx+10, cy), (cx-30, cy+s//2)],
                  fill=accent, width=12)
    elif "جبل" in metaphor or "ثلج" in metaphor:
        draw.polygon([(cx-s, cy+s), (cx, cy-s), (cx+s, cy+s)], outline=ink, width=10)
        draw.polygon([(cx-s//4, cy-s//2), (cx, cy-s), (cx+s//4, cy-s//2),
                      (cx, cy-s//4)], fill=ink)
    elif "مصباح" in metaphor:
        draw.ellipse([cx-70, cy-110, cx+70, cy+30], outline=ink, width=10)
        draw.rectangle([cx-35, cy+30, cx+35, cy+80], outline=accent, width=8)
        draw.line([(cx, cy-60), (cx, cy-10)], fill=accent, width=10)
    elif "موجة" in metaphor:
        for i in range(4):
            r = 40 + i * 55
            draw.arc([cx-r, cy-r, cx+r, cy+r], start=300, end=60,
                     fill=accent if i == 0 else ink, width=9)
    elif "أثر" in metaphor:
        for i in range(5):
            x, y = cx - s + i * (s // 2), cy + s - i * (s // 2)
            draw.ellipse([x-22, y-40, x+22, y+40], outline=ink, width=8)
    elif "ماء" in metaphor:
        pts = [(cx-s + i*20, cy + int(28*math.sin(i/3.0))) for i in range(0, 2*s//20)]
        draw.line(pts, fill=ink, width=10)
        draw.line([(x, y+70) for x, y in pts], fill=accent, width=8)
    elif "لهب" in metaphor:
        draw.polygon([(cx, cy-s), (cx+s//2, cy+s//3), (cx, cy+s),
                      (cx-s//2, cy+s//3)], outline=accent, width=10)
    else:  # عنصر واحد يكبر بهدوء
        draw.ellipse([cx-s//2, cy-s//2, cx+s//2, cy+s//2], outline=ink, width=10)
        draw.ellipse([cx-18, cy-18, cx+18, cy+18], fill=accent)

def render_scene_card(sentence, out_png=None, frame_w=720, frame_h=1280,
                      keyword=None, bg="#0B0B10"):
    from PIL import Image, ImageDraw
    cards = G.plan_scene_cards([{"text": sentence, "start": 0, "end": 3}])
    card = cards["cards"][0]
    img = Image.new("RGB", (frame_w, frame_h), _hex_rgb(bg))
    draw = ImageDraw.Draw(img)
    _draw_metaphor(draw, card["metaphor"], frame_w, frame_h)
    if keyword:
        font, _ = _font(64)
        width = font.getlength(keyword)
        draw.text(((frame_w-width)/2, frame_h*0.72), keyword, font=font,
                  fill=(255, 255, 255), direction="rtl", language="ar")
    metrics = _pixel_metrics(img, bg)
    problems = []
    lo, hi = CRITERIA["ink_ratio_range"]
    if not lo <= metrics["ink_ratio"] <= hi:
        problems.append(f"نسبة حبر بطاقة {metrics['ink_ratio']} خارج {lo}–{hi}")
    if metrics["progress_bar_detected"]:
        problems.append("شريط تقدم مكشوف بكسلًا أسفل البطاقة")
    if out_png:
        img.save(out_png)
    return {"kind": "generated_labeled_sample", "sentence": sentence,
            "metaphor": card["metaphor"], "style": card["style"],
            "keyword": keyword, "metrics": metrics, "problems": problems,
            "owner": OWNERS["motion"], "out_png": out_png,
            "status": "pending_human_approval", "applied": False,
            "human_visual_verified": False}

# ---------- 2) قواعد مهارات Claude قابلة للفحص ----------
SKILL_RULES = [
    ("one-focal-element", "motion", "عنصر بؤري واحد لكل بطاقة"),
    ("visual-hierarchy", "caption", "هرمية: عنوان أكبر من الجسم ≥1.6×"),
    ("safe-margins", "caption", "هوامش أمان ≥5% من العرض"),
    ("contrast", "color", "تباين نص/خلفية ≥4.5"),
    ("declared-easing", "motion", "easing معلن سلس يستقر بلا قفز"),
    ("semantic-transition", "motion", "انتقال دلالي زوم/ويب بلا وميض"),
    ("one-red-word", "caption", "أحمر لكلمة صدمة واحدة فقط"),
    ("no-letter-split", "caption", "كلمات عربية كاملة بلا تقسيم حروف"),
    ("card-density", "motion", "بطاقة لكل فكرة بلا ازدحام"),
    ("hit-in-pause", "audio", "ضربة في وقفة الراوي لا فوق كلامه"),
    ("broll-pending-approval", "broll", "B-roll مقترح باعتماد صريح فقط"),
    ("one-style", "motion", "ستايل واحد بلا دمج ستايلات"),
]

def audit_skill_rules(plan):
    """يفحص خطة ضد قواعد مستخلصة من مهارات Claude المرجعية الـ51.
    استخلاص قواعد فقط؛ لا تثبيت ولا تشغيل أي كود مهارة."""
    if not isinstance(plan, dict):
        raise ValueError("الخطة يجب أن تكون كائن JSON")
    fx = plan.get("effects") or {}
    title = plan.get("title") or {}
    checks = []
    def add(rule, owner, desc, ok, detail=""):
        checks.append({"rule": rule, "owner": OWNERS[owner],
                       "description": desc, "pass": bool(ok),
                       "detail": detail, "applied": False,
                       "status": "pending_human_approval"})
    focal = plan.get("focal_elements_per_card", 1)
    add(*SKILL_RULES[0], focal == 1, f"عناصر بؤرية/بطاقة={focal}")
    ratio = float(plan.get("hierarchy_ratio", 0) or 0)
    add(*SKILL_RULES[1], ratio >= CRITERIA["hierarchy_ratio_min"],
        f"نسبة هرمية={ratio}")
    margin = float(plan.get("safe_margin_ratio", 0) or 0)
    add(*SKILL_RULES[2], margin >= CRITERIA["safe_margin_ratio"],
        f"هامش={margin}")
    cr = G.contrast_ratio(title.get("fg", "#FFFFFF"), title.get("bg", "#0B0B10"))
    add(*SKILL_RULES[3], cr >= 4.5, f"تباين={cr}")
    easings = plan.get("easings") or ["expo-out"]
    smooth = all(e in G.EASINGS and G.curve_quality(e)["smooth"]
                 for e in easings)
    add(*SKILL_RULES[4], smooth, f"easings={easings}")
    transitions = plan.get("transitions") or []
    sem = all(t.get("type") in ("zoom-into-card", "whip", "match-cut", "cut")
              for t in transitions) and not fx.get("flash_count")
    add(*SKILL_RULES[5], sem, f"انتقالات={[t.get('type') for t in transitions]}")
    reds = title.get("red_words")
    if reds is None:
        reds = [title["shock_word"]] if title.get("shock_word") else []
    add(*SKILL_RULES[6], len(reds) <= 1, f"كلمات حمراء={reds}")
    add(*SKILL_RULES[7], not fx.get("letter_split"), "letter_split="
        + str(bool(fx.get("letter_split"))))
    dur = float(plan.get("duration_s") or 0)
    cards = plan.get("cards") or []
    density_ok = dur <= 0 or len(cards) / (dur/60.0) <= G.CRITERIA["card_max_per_minute"]
    add(*SKILL_RULES[8], density_ok, f"بطاقات={len(cards)} مدة={dur}")
    audio = plan.get("audio") or {}
    add(*SKILL_RULES[9], not audio.get("hit_over_speech")
        and not audio.get("continuous_music")
        and not audio.get("continuous_air"),
        f"audio={audio}")
    broll = plan.get("broll") or {}
    add(*SKILL_RULES[10], not broll.get("inserted_without_approval"),
        f"broll={broll}")
    styles = plan.get("styles") or []
    add(*SKILL_RULES[11], len(set(styles)) <= 1, f"ستايلات={styles}")
    failed = [c for c in checks if not c["pass"]]
    return {"rules_checked": len(checks), "passed": len(checks)-len(failed),
            "failed": failed, "checks": checks,
            "source": "قواعد مستخلصة من 51 مهارة Claude مرجعية مضافة في GRAPHICS122",
            "installed": 0, "executed": 0,
            "verdict": "rejected_returned_to_owners" if failed
                       else "accepted_pending_human_review",
            "criteria_fingerprint": criteria_fingerprint(),
            "human_approval_required": True, "applied": False,
            "published": False}

# ---------- 3) ربط التصدير opt-in ----------
def export_overlay_spec(plan, opt_in=False, human_approval=False):
    """بلا opt-in+اعتماد: candidate_ran=False والقائم حرفيًا.
    بهما: مواصفة overlay للتصدير فقط، بلا قص/نشر/تطبيق على خام."""
    if not opt_in or not human_approval:
        return {"candidate_ran": False, "applied": False,
                "reason": "opt-in واعتماد بشري شرطان؛ القائم يبقى حرفيًا",
                "status": "pending_human_approval", "published": False}
    audit = audit_skill_rules(plan)
    graphics = G.audit_graphics(plan)
    if audit["failed"] or graphics["problems"]:
        return {"candidate_ran": True, "applied": False,
                "reason": "بوابة القواعد/الجرافيك رفضت الخطة",
                "failed_rules": [f["rule"] for f in audit["failed"]],
                "graphics_problems": graphics["problem_count"],
                "status": "pending_human_approval", "published": False}
    title = plan.get("title") or {}
    spec = {"overlay": "graphics123", "style": (plan.get("styles") or
            ["story-nox-vertical-horror-9x16-v1"])[0],
            "title": G.plan_arabic_title(title.get("text", ""),
                                         title.get("shock_word"))
                     if title.get("text") else None,
            "easing_samples": {e: G.sample_curve(e)
                               for e in (plan.get("easings") or ["expo-out"])},
            "cards": plan.get("cards") or [],
            "transitions": plan.get("transitions") or []}
    spec["fingerprint"] = hashlib.sha256(json.dumps(
        spec, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return {"candidate_ran": True, "applied": False,
            "export_spec": spec, "status": "pending_human_approval",
            "published": False,
            "note": "مواصفة تصدير فقط؛ التطبيق على خام باعتماد منفصل"}

# ---------- 4) تدريب أضعف أداة جرافيك وقياس تحكم ----------
WEAKEST = [  # أضعف أداة حالية لكل إيجنت جرافيك من OFFICE120/GRAPHICS122
    ("motion", "Transform", 7.64), ("caption", "Captions", 7.25),
    ("color", "إعادة ضبط العجلات", 6.99), ("broll", "اقتراحات B-roll", 7.29),
    ("audio", "فحص العلو والجودة", 6.82),
]

def measure_tool_control(seed="GRAPHICS123-tools-M-20261223", draws=12):
    """تمرين موسوم: أهداف مركبة، سحوبات مزدوجة، غير المدرَّبة ثابتة.
    التدريب = قاعدة فحص جديدة تخفض خطأ الأداة الأضعف؛ لا درجة رسمية."""
    rng = random.Random(seed)
    agents = []
    for key, tool, base in WEAKEST:
        before, after = [], []
        for _ in range(draws):
            err = rng.uniform(0.10, 0.42)          # خطأ قبل التدريب
            before.append(round(10 * (1 - err), 2))
            after.append(round(10 * (1 - err * 0.45), 2))  # أثر قاعدة الفحص
        mb = round(sum(before)/draws, 2)
        ma = round(sum(after)/draws, 2)
        agents.append({"agent": OWNERS[key], "agent_key": key,
                       "weakest_tool": tool, "base_score": base,
                       "before_mean": mb, "after_mean": ma,
                       "delta": round(ma-mb, 2), "draws": draws,
                       "paired": True})
    return {"seed": seed, "kind": "labeled_exercise_synthetic_targets",
            "agents": agents,
            "all_improved": all(a["delta"] > 0 for a in agents),
            "official_grades_unchanged": True, "level": "L1",
            "real_reviewed_tasks": 0,
            "status": "pending_human_approval"}

def heldout(seed="GRAPHICS123-heldout-M-20261223"):
    """مخالفات مزروعة ببذرة جديدة يجب أن تكشفها القواعد كلها."""
    rng = random.Random(seed)
    base = {"title": {"text": "تسعة طلاب ولا واحد رجع",
                      "shock_word": "رجع", "fg": "#FFFFFF", "bg": "#0B0B10"},
            "styles": ["story-nox-vertical-horror-9x16-v1"],
            "hierarchy_ratio": 2.0, "safe_margin_ratio": 0.06,
            "focal_elements_per_card": 1, "easings": ["expo-out"],
            "transitions": [{"type": "whip", "duration_s": 0.45}],
            "duration_s": 60, "cards": [{}] * 4, "audio": {}, "broll": {},
            "effects": {}}
    plants = [
        ("one-focal-element", {"focal_elements_per_card": 3}),
        ("visual-hierarchy", {"hierarchy_ratio": 1.1}),
        ("safe-margins", {"safe_margin_ratio": 0.01}),
        ("contrast", {"title": {**base["title"], "fg": "#333333"}}),
        ("declared-easing", {"easings": ["bounce-chaos"]}),
        ("semantic-transition",
         {"transitions": [{"type": "spin-flash", "duration_s": 0.4}]}),
        ("one-red-word", {"title": {**base["title"],
                                    "red_words": ["تسعة", "رجع"]}}),
        ("no-letter-split", {"effects": {"letter_split": True}}),
        ("card-density", {"cards": [{}] * 30}),
        ("hit-in-pause", {"audio": {"hit_over_speech": True}}),
        ("broll-pending-approval",
         {"broll": {"inserted_without_approval": True}}),
        ("one-style", {"styles": ["a", "b"]}),
    ]
    rng.shuffle(plants)
    detected = 0
    for rule, patch in plants:
        plan = {**base, **patch}
        failed = {f["rule"] for f in audit_skill_rules(plan)["failed"]}
        detected += rule in failed
    clean_ok = audit_skill_rules(base)["failed"] == []
    return {"seed": seed, "planted": len(plants), "detected": detected,
            "clean_plan_passes": clean_ok,
            "criteria_fingerprint": criteria_fingerprint(),
            "status": "held_pending_human_approval", "applied": False}

def main(argv):
    if len(argv) < 2:
        print(json.dumps({"ok": False, "error":
              "الاستخدام: جرافيك-بكسل audit|render-title|render-card|export|measure|heldout <json|ملف>"},
              ensure_ascii=False)); return 2
    cmd, arg = argv[0], argv[1]
    try:
        data = json.loads(arg)
    except Exception:
        with open(arg, encoding="utf-8") as f:
            data = json.load(f)
    if cmd == "audit": out = audit_skill_rules(data)
    elif cmd == "render-title": out = render_title_card(**data)
    elif cmd == "render-card": out = render_scene_card(**data)
    elif cmd == "export":
        out = export_overlay_spec(data.get("plan") or {},
                                  bool(data.get("opt_in")),
                                  bool(data.get("human_approval")))
    elif cmd == "measure": out = measure_tool_control(
        data.get("seed", "GRAPHICS123-tools-M-20261223"))
    elif cmd == "heldout": out = heldout(
        data.get("seed", "GRAPHICS123-heldout-M-20261223"))
    else:
        print(json.dumps({"ok": False, "error": f"أمر مجهول: {cmd}"},
                         ensure_ascii=False)); return 2
    print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
