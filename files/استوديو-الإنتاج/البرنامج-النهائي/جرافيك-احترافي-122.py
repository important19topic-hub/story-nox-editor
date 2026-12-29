#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GRAPHICS122 — محرك قرارات جرافيك/موشن احترافي بأسلوب المستخدم.

توجيه المستخدم: «كمل شغل وتعديل في الجرافيك بذات لا تتوقف» +
«مهارات كلود كلها ضيفها في الاجنتات بتاعت الجرافيكس والموشن».

خمسة تحسينات قابلة للقياس، بلا ثري دي وبلا زخرفة:
1) عنوان حركي عربي RTL: كلمات كاملة لا تقسيم حروف (الحروف العربية
   متصلة)، ترتيب يمين→يسار، ≤7 كلمات، أحمر لكلمة صدمة واحدة،
   هوامش أمان وتباين محسوب.
2) كي فريم/easing سلس: منحنيات cubic-bezier معلنة، فحص استمرارية
   السرعة (لا قفز)، قمة سرعة واحدة، استقرار عند النهاية، وحد
   سرعة زوم 12%/ث من بوابة QUALITY121.
3) بطاقات مشهد من الكلمات: استعارة مادية واحدة لكل جملة، ستايل
   واحد، انتقال دلالي (زوم على البطاقة/ويب) فقط — لا وميض ولا
   شريط تقدم ولا قطع صلب متكرر.
4) تحقق غراف عقد Fusion: DAG بلا دورات، لا عقد يتيمة، مخرج واحد
   متصل، وكل عقدة لها مالك من مكتب الإيجنتس.
5) تصنيف مهارات Claude للجرافيك/الموشن: ذات صلة/مستبعدة بسبب
   معلن (ثري دي، هوية علامة أخرى، سكربتات غير مشغّلة، موسيقى
   مستمرة) وتعيينها لإيجنت مالك وأداة مرتبطة — معرفة مفحوصة
   كنص فقط، لا تثبيت ولا تشغيل كود غير مفحوص.

كل خطة pending_human_approval: لا تطبيق آلي ولا قص ولا نشر.
حكم المستخدم البصري هو الفيصل، لا درجة هذا المحرك.
"""
import hashlib, json, math, sys

CRITERIA = {
    "title_max_words": 7,
    "safe_margin_ratio": 0.06,
    "contrast_min": 4.5,
    "zoom_max_speed_pct_s": 12.0,
    "velocity_jump_max": 0.35,      # نسبة تغير سرعة بين عينتين متجاورتين
    "transition_s_range": [0.25, 0.9],
    "card_max_per_minute": 10.0,
    "styles_max": 1,
}
OWNERS = {
    "motion": "محرّك نوكس — الموشن",
    "caption": "خطّاط نوكس — الكابشن/الفونت",
    "color": "ملوّن نوكس — التلوين",
    "broll": "لاقط نوكس — B-roll/الأصول",
    "audio": "صدى نوكس — الصوت",
    "qc": "فاحص نوكس — QC/proof",
}
EASINGS = {  # cubic-bezier(x1,y1,x2,y2) — دخول ناعم واستقرار، بلا ارتداد مبالغ
    "expo-out": (0.16, 1.0, 0.30, 1.0),
    "ease-out-cubic": (0.33, 1.0, 0.68, 1.0),
    "ease-in-out": (0.65, 0.0, 0.35, 1.0),
    "settle": (0.22, 1.0, 0.36, 1.0),
}
METAPHORS = [  # كلمة مفتاحية → استعارة مادية تؤدي المعنى
    (("باب", "يفتح", "فتح"), "باب يُفتح ببطء"),
    (("صوت", "ينادي", "ناداني"), "موجة صوت تقترب"),
    (("جبل", "ثلج", "عاصفة"), "قمة جبل وثلج يتراكم"),
    (("سكين", "قطع"), "شقّ في قماش الخيمة"),
    (("ظلام", "ليل"), "مصباح يخفت"),
    (("اختفى", "رجع", "ضاع"), "أثر أقدام ينقطع"),
    (("ماء", "بحر", "غرق"), "سطح ماء يرتفع"),
    (("نار", "حريق"), "لهب يقترب من الحافة"),
]

def criteria_fingerprint():
    return hashlib.sha256(json.dumps(
        CRITERIA, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

# ---------- 2) easing / كي فريم ----------
def _bezier(p, t):
    x1, y1, x2, y2 = p
    # حل x(u)=t بنيوتن ثم y(u)
    u = t
    for _ in range(24):
        x = 3*(1-u)**2*u*x1 + 3*(1-u)*u*u*x2 + u**3
        dx = 3*(1-u)**2*x1 + 6*(1-u)*u*(x2-x1) + 3*u*u*(1-x2)
        if abs(dx) < 1e-9: break
        u -= (x - t) / dx
        u = min(1.0, max(0.0, u))
    return 3*(1-u)**2*u*y1 + 3*(1-u)*u*u*y2 + u**3

def ease(name, t):
    if name not in EASINGS:
        raise ValueError(f"easing غير معلن: {name} — المعلن: {sorted(EASINGS)}")
    return _bezier(EASINGS[name], min(1.0, max(0.0, t)))

def sample_curve(name, frames=25):
    return [round(ease(name, i/(frames-1)), 6) for i in range(frames)]

def curve_quality(name, frames=49):
    """استمرارية سرعة + قمة واحدة + استقرار نهاية."""
    ys = sample_curve(name, frames)
    v = [ys[i+1]-ys[i] for i in range(len(ys)-1)]
    peak = max(range(len(v)), key=lambda i: v[i])
    jumps = [abs(v[i+1]-v[i]) / max(v[i], 1e-9) for i in range(len(v)-1)
             if v[i] > 0.2 * v[peak]]
    return {"easing": name, "monotonic": all(x >= -1e-9 for x in v),
            "peak_frame": peak, "peak_velocity": round(v[peak], 6),
            "max_velocity_jump_ratio": round(max(jumps) if jumps else 0.0, 4),
            "end_value": ys[-1], "settles": abs(ys[-1]-1.0) < 1e-6,
            "smooth": (all(x >= -1e-9 for x in v)
                       and (max(jumps) if jumps else 0) <= CRITERIA["velocity_jump_max"]
                       and abs(ys[-1]-1.0) < 1e-6)}

def keyframe_plan(start_s, end_s, from_scale, to_scale, easing="expo-out",
                  shock_word=None):
    dur = end_s - start_s
    if dur <= 0:
        raise ValueError("مدة الكي فريم يجب أن تكون موجبة")
    speed = abs(to_scale-from_scale) / dur * 100.0
    q = curve_quality(easing)
    problems = []
    if speed > CRITERIA["zoom_max_speed_pct_s"]:
        problems.append(f"سرعة زوم {speed:.1f}%/ث > 12%/ث")
    if not shock_word:
        problems.append("زوم بلا كلمة صدمة معلنة")
    if not q["smooth"]:
        problems.append("منحنى غير سلس/لا يستقر")
    return {"start_s": start_s, "end_s": end_s, "easing": easing,
            "from_scale": from_scale, "to_scale": to_scale,
            "speed_pct_s": round(speed, 2), "shock_word": shock_word,
            "curve": q, "problems": problems,
            "status": "pending_human_approval", "applied": False}

# ---------- 1) عنوان عربي RTL ----------
def _luminance(hex_color):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i+2], 16)/255.0 for i in (0, 2, 4)]
    rgb = [c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4 for c in rgb]
    return 0.2126*rgb[0] + 0.7152*rgb[1] + 0.0722*rgb[2]

def contrast_ratio(fg, bg):
    l1, l2 = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return round((l1+0.05)/(l2+0.05), 2)

def plan_arabic_title(text, shock_word=None, start_s=0.0, duration_s=2.5,
                      fg="#FFFFFF", bg="#0B0B10", frame_w=720, frame_h=1280):
    words = str(text).split()
    problems = []
    if not words:
        problems.append("عنوان فارغ")
    if len(words) > CRITERIA["title_max_words"]:
        problems.append(f"العنوان {len(words)} كلمات > 7")
    if shock_word and shock_word not in words:
        problems.append("كلمة الصدمة ليست في العنوان")
    ratio = contrast_ratio(fg, bg)
    if ratio < CRITERIA["contrast_min"]:
        problems.append(f"تباين {ratio} < 4.5")
    margin = CRITERIA["safe_margin_ratio"]
    # RTL: الكلمة الأولى أقصى اليمين؛ كلمات كاملة بلا تقسيم حروف
    n = max(len(words), 1)
    slot = (1 - 2*margin) / n
    items = []
    for i, w in enumerate(words):
        x_center = 1 - margin - slot*(i + 0.5)
        items.append({"word": w, "order_rtl": i,
                      "x_center_ratio": round(x_center, 4),
                      "x_px": round(x_center*frame_w),
                      "red": bool(shock_word and w == shock_word),
                      "letter_split": False,
                      "enter_s": round(start_s + duration_s*0.35*i/n, 3),
                      "easing": "expo-out"})
    return {"text": text, "words": items, "word_count": len(words),
            "direction": "rtl", "letter_split": False,
            "red_words": [i["word"] for i in items if i["red"]],
            "contrast_ratio": ratio, "safe_margin_ratio": margin,
            "y_ratio": 0.18, "frame": [frame_w, frame_h],
            "problems": problems, "owner": OWNERS["caption"],
            "status": "pending_human_approval", "applied": False}

# ---------- 3) بطاقات مشهد من الكلمات ----------
def plan_scene_cards(sentences, style="story-nox-vertical-horror-9x16-v1"):
    cards, prev_end = [], None
    for i, s in enumerate(sentences):
        text = str(s.get("text", ""))
        metaphor = next((m for keys, m in METAPHORS
                         if any(k in text for k in keys)), "عنصر واحد يكبر بهدوء")
        start, end = float(s.get("start", 0)), float(s.get("end", 0))
        transition = None
        if i > 0:
            # ربط بحركة: زوم على البطاقة نفسها عند القرب، ويب عند تغيير الوضع
            transition = {"type": "zoom-into-card" if metaphor == cards[-1]["metaphor"]
                          else "whip", "duration_s": 0.45,
                          "easing": "ease-in-out", "flash": False,
                          "progress_bar": False}
        cards.append({"index": i, "text": text, "start_s": start, "end_s": end,
                      "metaphor": metaphor, "style": style,
                      "keyword_grows": True, "transition_in": transition,
                      "owner": OWNERS["motion"],
                      "status": "pending_human_approval", "applied": False})
        prev_end = end
    return {"style": style, "cards": cards, "card_count": len(cards),
            "status": "pending_human_approval", "applied": False}

# ---------- 4) غراف عقد Fusion ----------
def validate_node_graph(nodes, edges):
    ids = [n.get("id") for n in nodes]
    problems = []
    if len(ids) != len(set(ids)):
        problems.append("معرفات عقد مكررة")
    idset = set(ids)
    adj = {i: [] for i in idset}
    indeg = {i: 0 for i in idset}
    for a, b in edges:
        if a not in idset or b not in idset:
            problems.append(f"حافة لعقدة مجهولة: {a}->{b}")
            continue
        adj[a].append(b); indeg[b] += 1
    # دورات بكشف DFS
    state, cycle = {}, []
    def dfs(u, path):
        state[u] = 1
        for w in adj.get(u, []):
            if state.get(w) == 1:
                cycle.append(path + [w]); return True
            if state.get(w, 0) == 0 and dfs(w, path+[w]):
                return True
        state[u] = 2; return False
    for i in ids:
        if state.get(i, 0) == 0 and dfs(i, [i]):
            break
    if cycle:
        problems.append(f"دورة في الغراف: {'->'.join(map(str, cycle[0]))}")
    outputs = [n["id"] for n in nodes if n.get("type") == "output"]
    if len(outputs) != 1:
        problems.append(f"عدد المخارج {len(outputs)} ≠ 1")
    connected = set()
    for a, b in edges:
        connected.add(a); connected.add(b)
    orphans = [i for i in ids if i not in connected and len(ids) > 1]
    if orphans:
        problems.append(f"عقد يتيمة: {orphans}")
    no_owner = [n["id"] for n in nodes if not n.get("owner")]
    if no_owner:
        problems.append(f"عقد بلا مالك: {no_owner}")
    return {"nodes": len(nodes), "edges": len(edges), "problems": problems,
            "valid": not problems, "owner": OWNERS["motion"],
            "status": "pending_human_approval", "applied": False}

# ---------- 5) تصنيف مهارات Claude ----------
_EXCLUDE = [
    (("3d", "threejs", "glass-3d"), "ثري دي — المستخدم منع الثري دي في هذا البرنامج"),
    (("alive-senses",), "حواس جهاز وسكربتات تثبيت ومفتاح API — خارج نطاق الجرافيك ومخاطر تشغيل"),
    (("almoasser", "halai", "brand-reveal", "02-editorial-art", "motion-design"),
     "هوية/علامة مشروع آخر — تُستخلص الفكرة فقط لا تُنسخ الهوية"),
    (("music-cue", "licensed-music", "seamless-music", "music-editing",
      "story-music", "music-video"), "موسيقى مستمرة — أسلوب المستخدم بلا موسيقى تحت السرد"),
    (("character-consistency", "character-acting"), "شخصية مولّدة — خارج أسلوب راوي ملثم حقيقي"),
    (("frontend-design", "design-system", "ui-product", "11-minimal-ui",
      "04-ui-motion", "06-ui-interaction", "12-interaction"),
     "واجهة منتج/UI — لا تخدم جرافيك القصة مباشرة"),
    (("educational-motion", "whiteboard", "manim", "animated-infographics",
      "flat-explainer", "neo-brutalist", "vhs-retro", "collage-motion",
      "flat-design"), "ستايل آخر — المستخدم: ستايل واحد بلا دمج"),
]
_AGENT_RULES = [
    (("caption", "typograph", "type-engineering", "arabic-kinetic",
      "kinetic-type"), "caption", "زر كابشن متحرك / عنوان حركي عربي"),
    (("color-grading",), "color", "عجلات التلوين / LUT"),
    (("broll", "visual-asset", "collage-cutout"), "broll", "اقتراحات B-roll باعتماد"),
    (("sound", "sfx", "voice", "sync"), "audio", "فحص العلو والجودة / ضربات الوقفة"),
]
_RELEVANT = ("motion", "graphic", "typograph", "caption", "transition",
             "easing", "kinetic", "animation", "layout", "visual", "color",
             "blur", "isolation", "broll", "asset", "parallax", "camera",
             "scene", "editorial", "cinematic", "sound", "sfx", "voice",
             "sync", "render-qa", "ffmpeg", "remotion", "after-effects",
             "anime", "gsap", "hyperframe", "reel", "hook", "shape-morph",
             "choreography", "curves", "physics", "arabic", "minimal",
             "character", "brand", "design", "collage", "infographic",
             "whiteboard", "manim", "music", "alive", "almoasser", "halai")

def classify_skill(filename, has_scripts=False):
    name = filename.lower()
    if not any(k in name for k in _RELEVANT):
        return {"file": filename, "relevant": False, "added": False,
                "reason": "خارج الجرافيك/الموشن/التصميم/الفونت/الكابشن/صوت المشهد"}
    for keys, reason in _EXCLUDE:
        if any(k in name for k in keys):
            return {"file": filename, "relevant": True, "added": False,
                    "reason": reason}
    if has_scripts:
        return {"file": filename, "relevant": True, "added": False,
                "reason": "تحمل سكربتات — فُحصت كنص ولم تُشغّل؛ لا إضافة قبل فحص كود أعمق"}
    agent, tool = "motion", "أمر جرافيك-احترافي / كي فريم ◆"
    for keys, a, t in _AGENT_RULES:
        if any(k in name for k in keys):
            agent, tool = a, t; break
    return {"file": filename, "relevant": True, "added": True,
            "agent": OWNERS[agent], "agent_key": agent, "tool": tool,
            "reason": "نص SKILL.md مفحوص بلا سكربتات — معرفة مرجعية لا تثبيت",
            "installed": False, "executed": False,
            "status": "pending_human_approval"}

# ---------- تدقيق خطة جرافيك كاملة ----------
def audit_graphics(plan):
    if not isinstance(plan, dict):
        raise ValueError("خطة الجرافيك يجب أن تكون كائن JSON")
    problems = []
    def add(rule, owner, detail, fix):
        problems.append({"rule": rule, "owner": OWNERS[owner],
                         "detail": detail, "fix": fix, "applied": False,
                         "status": "pending_human_approval"})
    fx = plan.get("effects") or {}
    if fx.get("progress_bar"): add("no-progress-bar", "motion", "شريط تقدم", "احذفه")
    if int(fx.get("flash_count") or 0) > 0: add("no-flash", "motion", "وميض", "احذفه")
    if fx.get("letter_split"): add("no-letter-split", "caption",
                                   "تقسيم حروف عربية يكسر الاتصال", "كلمات كاملة RTL")
    styles = plan.get("styles") or []
    if len(set(styles)) > CRITERIA["styles_max"]:
        add("one-style", "motion", f"{len(set(styles))} ستايلات مدموجة", "ستايل واحد")
    title = plan.get("title")
    if title:
        t = plan_arabic_title(title.get("text", ""), title.get("shock_word"),
                              fg=title.get("fg", "#FFFFFF"),
                              bg=title.get("bg", "#0B0B10"))
        for p in t["problems"]:
            add("arabic-title", "caption", p, "عنوان ≤7 كلمات بتباين ≥4.5 وأحمر واحد")
    for kf in plan.get("keyframes") or []:
        k = keyframe_plan(float(kf["start_s"]), float(kf["end_s"]),
                          float(kf.get("from_scale", 1.0)),
                          float(kf.get("to_scale", 1.0)),
                          kf.get("easing", "expo-out"), kf.get("shock_word"))
        for p in k["problems"]:
            add("keyframe-smooth", "motion", p, "easing معلن وسرعة ≤12%/ث عند كلمة صدمة")
    for tr in plan.get("transitions") or []:
        if tr.get("type") not in ("zoom-into-card", "whip", "match-cut", "cut"):
            add("semantic-transition", "motion",
                f"انتقال غير دلالي: {tr.get('type')}", "زوم على البطاقة أو ويب فقط")
        d = float(tr.get("duration_s", 0.45))
        lo, hi = CRITERIA["transition_s_range"]
        if not lo <= d <= hi:
            add("transition-duration", "motion", f"مدة انتقال {d}ث", f"{lo}–{hi}ث")
    graph = plan.get("node_graph")
    if graph:
        g = validate_node_graph(graph.get("nodes") or [], graph.get("edges") or [])
        for p in g["problems"]:
            add("fusion-graph", "motion", p, "DAG بمخرج واحد وعقد بمالك")
    dur = float(plan.get("duration_s") or 0)
    cards = plan.get("cards") or []
    if dur > 0 and len(cards) / (dur/60.0) > CRITERIA["card_max_per_minute"]:
        add("card-density", "motion", "بطاقات مزدحمة", "بطاقة لكل فكرة فقط")
    return {"verdict": "rejected_returned_to_owners" if problems
            else "accepted_pending_human_review",
            "problems": problems, "problem_count": len(problems),
            "criteria_fingerprint": criteria_fingerprint(),
            "human_approval_required": True, "applied": False,
            "published": False}

def main(argv):
    if len(argv) < 2:
        print(json.dumps({"ok": False, "error":
              "الاستخدام: جرافيك-احترافي audit|title|ease|cards|nodes|classify <json|ملف>"},
              ensure_ascii=False)); return 2
    cmd, arg = argv[0], argv[1]
    try:
        data = json.loads(arg)
    except Exception:
        with open(arg, encoding="utf-8") as f:
            data = json.load(f)
    if cmd == "audit": out = audit_graphics(data)
    elif cmd == "title": out = plan_arabic_title(**data)
    elif cmd == "ease": out = curve_quality(data.get("easing", "expo-out"))
    elif cmd == "cards": out = plan_scene_cards(data.get("sentences") or [])
    elif cmd == "nodes": out = validate_node_graph(data.get("nodes") or [],
                                                   data.get("edges") or [])
    elif cmd == "classify": out = classify_skill(data["file"],
                                                 bool(data.get("has_scripts")))
    else:
        print(json.dumps({"ok": False, "error": f"أمر مجهول: {cmd}"},
                         ensure_ascii=False)); return 2
    print(json.dumps({"ok": True, "result": out}, ensure_ascii=False, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
