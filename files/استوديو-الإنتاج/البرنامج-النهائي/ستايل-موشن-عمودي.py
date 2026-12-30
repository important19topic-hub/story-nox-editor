# -*- coding: utf-8 -*-
"""Preset «موشن عمودي» — ستايل ريل مرجعي محلل فريم بفريم، قابل للتنفيذ.

المستخلص من المرجع هو منطق التحريك وبناء المشاهد فقط، لا هويته ولا
ألوانه: عمودي 9:16، ثلاث بيئات وظيفية بهوية Story Nox القائمة
(داكن دافئ من design-tokens / مخاطبة كاملة / لوحة رسومية داكنة)، بطاقة متحدث
بحواف دائرية وإطار أبيض، عنوان كلمة كلمة وكلمة مفتاحية برتقالية أكبر،
شرائح تتراكم، كاراوكي، وانتقالات ويب/زوم/شريط لوني — بلا قطع صلب
وبلا موسيقى مفروضة وبلا اختراع أحداث: النص من تفريغ/مشروع المستخدم.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

PRESET = {
    "name": "موشن-عمودي",
    "aspect": "9:16", "width": 720, "height": 1280, "fps": 24,
    "envs": ["explain-card", "full", "graphic-panel"],
    "identity": "Story Nox — design-tokens.json القائمة، لا هوية المرجع",
    "colors": {"bg": "#14100C", "panel": "#2C2318",
               "keyword": "#FFD700", "shock": "#FF4040",
               "white": "#FFFFFF", "warm": "#3A2410"},
    "font_chain": ["Cairo", "Tajawal", "Almarai ExtraBold",
                   "Noto Kufi Arabic"],
    "title_max_lines": 2, "keyword_scale": 1.45,
    "card": {"radius_frac": 0.06, "border_px": 5,
             "sizes": {"mini": 0.35, "medium": 0.75, "full": 1.0}},
    "transitions": {"whip_s": [0.2, 0.3], "zoom_s": [0.4, 0.6],
                    "hard_cut": False,
                    "only": ["whip-motion-blur", "card-zoom"]},
    "pop": {"from": 0.80, "overshoot": 1.05, "to": 1.0,
            "dur_s": [0.25, 0.4], "easing": "back-out"},
    "stagger_ms": [20, 40],
    "karaoke": {"current_opacity": 1.0, "next_opacity": 0.35},
    "rhythm": {"scene_s": [2, 4], "visual_change_s": [0.5, 1.5],
               "max_static_s": 1.5},
    "music": None, "auto_delete": False, "auto_apply": False,
    "scene_ideas": ["خريطة-مرقمة", "رسم-بياني", "بطاقة-كامل-تناوب",
                    "شرائح-محاصرة", "شبكة-كمية", "مؤشر-يد-سحب",
                    "خانة-تعليق", "زوم-أوت-ختامي", "يد-تمسك-البطاقة",
                    "شريحة-تنبثق-للأمام", "رسم-ضربتين", "مؤشر-شرائح-دائم",
                    "شارة-زمن-حلقة", "شريط-لاصق-يُسحب", "مسار-توقع-ينكسر",
                    "محادثة-تُكتب", "منتج-يرث-المشاهد"],
    # إعادة مشاهدة بالصوت: كل جملة ثلاث طبقات متزامنة على كلماتها.
    "sentence_layers": ["keyword_grows", "material_metaphor_moves",
                        "progress_indicator"],
    "transition_kinds": {"mode_change": "whip-motion-blur",
                         "proximity_change": "card-zoom"},
    "hand_cursor_from_first_frame": True,
    "progress_chips_always_visible": True,
    # أنماط مرندرة فعليًا (8): تُختار من الكلمات المنطوقة، بياناتها
    # من التفريغ نفسه (لا أحداث/أرقام مخترعة)، وكل مشهد يبقى
    # pending_human_approval وبلا موسيقى مفروضة.
    "pattern_render": {
        "شبكة-كمية": {"cols": 5, "rows": 4, "stagger_ms": 30,
                       "wave": "diagonal", "pop_s": 0.3,
                       "data_source": "spoken_words_only"},
        "رسم-ضربتين": {"hit1_frac": [0.05, 0.45],
                        "hit2_frac": [0.55, 0.95],
                        "bar_height": "spoken_word_duration_normalized",
                        "data_source": "spoken_words_only"},
        "محادثة-تُكتب": {"typing": "char_by_char_over_spoken_span",
                         "cursor_blink_s": 0.5,
                         "data_source": "spoken_words_only"},
        "مؤشر-يد-سحب": {"drag_frac": [0.10, 0.75], "path": "quadratic_bezier",
                         "hold_at_target": True,
                         "data_source": "spoken_words_only"},
        "شريط-لاصق-يُسحب": {"cover_frac": [0.15, 0.80],
                             "direction": "rtl_right_to_left",
                             "data_source": "spoken_words_only"},
        "مسار-توقع-ينكسر": {"break_at": "surprise_word_start",
                             "expected": "dashed_continuation",
                             "data_source": "spoken_words_only"},
        "خانة-تعليق": {"slide_frac": [0.05, 0.35], "from": "bottom",
                       "cursor_blink_s": 0.5,
                       "data_source": "spoken_words_only"},
        "زوم-أوت-ختامي": {"scale_from": 1.0, "scale_to": 0.60,
                           "reveals": "scene_strip",
                           "only_last_scene": True,
                           "data_source": "spoken_words_only"},
    },
}

# لكل نمط مشهد: كلمة/معنى منطوق ← فكرة بصرية ← حركة ← لماذا.
# الفكرة تُبنى من الكلمة المنطوقة نفسها، لا تُفرض على النص.
SCENE_RULES = [
    {"pattern": "خريطة-مرقمة", "trigger": "عدد أو أجزاء أو خطوات منطوقة",
     "visual": "تقسيم الإطار خانات مرقمة تُضاء خانة مع كل جزء",
     "motion": "pop لكل رقم متزامنًا مع نطقه، وإضاءة الخانة الحالية",
     "why": "يحوّل التعداد السمعي لخريطة مكانية يتتبعها المشاهد"},
    {"pattern": "رسم-بياني", "trigger": "تصاعد أو مقارنة أو نسبة",
     "visual": "أعمدة/منحنى ينمو بقدر المعنى المنطوق",
     "motion": "نمو متدرج ease-in-out ينتهي مع نهاية الجملة",
     "why": "يجسّد الكمية المجردة فتُرى لا تُسمع فقط"},
    {"pattern": "بطاقة-كامل-تناوب", "trigger": "انتقال شرح ← مخاطبة مباشرة",
     "visual": "بطاقة متحدث للشرح، وكامل شاشة للمخاطبة",
     "motion": "زوم على البطاقة نفسها 35%←75%←100% بلا قطع صلب",
     "why": "تغير الحجم وحده يعلن تغير وضع الكلام دون كسر الاستمرارية"},
    {"pattern": "شرائح-محاصرة", "trigger": "تعداد صفات أو أسماء متتالية",
     "visual": "شريحة صغيرة لكل كلمة تتراكم حول وجه المتحدث",
     "motion": "pop 80%←105%←100% على نطق كل كلمة",
     "why": "كل كلمة تترك أثرًا مرئيًا فلا يضيع التعداد"},
    {"pattern": "شبكة-كمية", "trigger": "كمية كبيرة أو تكرار واسع",
     "visual": "شبكة أيقونات/نقاط بعدد محسوس",
     "motion": "stagger 20-40ms بموجة عبر الشبكة",
     "why": "الكثرة تُحس بالعين أسرع من سماع الرقم"},
    {"pattern": "مؤشر-يد-سحب", "trigger": "دعوة تفاعل أو إشارة لعنصر",
     "visual": "مؤشر يد يسحب بطاقة/يشير لموضع",
     "motion": "سحب بمسار منحني وتوقف قصير عند الهدف",
     "why": "يحاكي فعل المشاهد المطلوب فيفهمه بلا شرح"},
    {"pattern": "خانة-تعليق", "trigger": "سؤال موجه للجمهور",
     "visual": "خانة تعليق منزلقة أسفل الإطار",
     "motion": "انزلاق من الأسفل مع pop خفيف عند السؤال",
     "why": "يربط السؤال بمكانه الفعلي في المنصة"},
    {"pattern": "كلمة-صدمة", "trigger": "كلمة خطر أو مفاجأة واحدة",
     "visual": "الكلمة وحدها أكبر بلون الصدمة في هوية Story Nox",
     "motion": "pop أسرع وزوم رقمي قصير بلا اهتزاز",
     "why": "الاستثناء البصري الواحد يصنع الذروة؛ تكراره يلغيه"},
    {"pattern": "زوم-أوت-ختامي", "trigger": "خلاصة أو نهاية مقطع",
     "visual": "ابتعاد يكشف شريط المشاهد السابقة",
     "motion": "زوم-أوت بطيء ease-in-out حتى النهاية",
     "why": "يجمع ما تفرق في صورة واحدة تختم وتدعو للإعادة"},
    {"pattern": "يد-تمسك-البطاقة", "trigger": "أول فريم/افتتاح المشهد",
     "visual": "مؤشر يد يمسك حافة بطاقة المتحدث من أول فريم",
     "motion": "قبضة ثابتة ثم سحب/إمالة خفيفة مع أول كلمة",
     "why": "يعلن أن الشاشة سطح عمل يُحرَّك باليد لا صورة ثابتة"},
    {"pattern": "شريحة-تنبثق-للأمام", "trigger": "شريحة أهم من أخواتها",
     "visual": "الشريحة المهمة تتقدم للأمام أكبر وأوضح من البقية",
     "motion": "pop بزوم إضافي وظل أعمق على كلمتها ثم تستقر",
     "why": "الأهمية تُرى بالحجم والقرب لا بشرح إضافي"},
    {"pattern": "رسم-ضربتين", "trigger": "مقارنة أو نتيجة على مرحلتين",
     "visual": "رسم بياني يكتمل على ضربتين متتاليتين",
     "motion": "الضربة الأولى تبني الأساس والثانية تكشف النتيجة على كلمتها",
     "why": "تقسيم الكشف يصنع توقعًا ثم مكافأة بصرية"},
    {"pattern": "مؤشر-شرائح-دائم", "trigger": "طوال المقطع",
     "visual": "مؤشر شرائح مصغر دائم يبين الموضع من الكل",
     "motion": "تتقدم خانته مع كل مشهد بلا اختفاء",
     "why": "يعرف المشاهد أين هو وكم بقي فيقل الخروج"},
    {"pattern": "شارة-زمن-حلقة", "trigger": "مدة أو عدّ أو مهلة منطوقة",
     "visual": "شارة زمن بحلقة تقدم حول الرقم",
     "motion": "الحلقة تمتلئ/تفرغ متزامنة مع الزمن المنطوق",
     "why": "الزمن المجرد يصبح مقدارًا يُرى وهو يمر"},
    {"pattern": "شريط-لاصق-يُسحب", "trigger": "كلمة نص/عنوان تُثبَّت أو تُخفى",
     "visual": "شريط لاصق يُسحب فوق كلمة النص",
     "motion": "سحب باليد على الكلمة بالضبط مع صوت الحركة البصري",
     "why": "التثبيت/الإخفاء فعل مادي يؤدي معنى الكلمة"},
    {"pattern": "مسار-توقع-ينكسر", "trigger": "كلمة مفاجأة تكسر التوقع",
     "visual": "مخطط مسار توقع يسير ثم ينكسر عند المفاجأة",
     "motion": "خط متوقع سلس ينكسر/ينحرف حادًا على كلمة المفاجأة",
     "why": "كسر المسار بصريًا هو المفاجأة نفسها لا وصفها"},
    {"pattern": "محادثة-تُكتب", "trigger": "رسالة أو حوار أو رد منطوق",
     "visual": "واجهة محادثة تُكتب حرفًا حرفًا",
     "motion": "كتابة متتابعة بإيقاع النطق ومؤشر كتابة نابض",
     "why": "المشاهد يقرأ بالسرعة نفسها التي يسمع بها فيبقى معلقًا"},
    {"pattern": "منتج-يرث-المشاهد", "trigger": "كتاب/منتج/عنصر ختامي",
     "visual": "الكتاب/المنتج يحمل لغة المشاهد السابقة وعناصرها",
     "motion": "عناصر المشاهد تتجمع/تستقر على المنتج في الختام",
     "why": "يربط النهاية بكل ما سبق فيبدو المنتج خلاصة الرحلة"},
]
# قاعدة عامة من إعادة المشاهدة بالصوت: ثلاث طبقات لكل جملة، وانتقالان فقط.
GENERAL_RULE = {
    "sentence": "كل جملة ثلاث طبقات متزامنة: كلمة مفتاحية تكبر + "
                "استعارة مادية تتحرك تؤدي المعنى + مؤشر تقدم",
    "transitions_only": "ويب بموشن بلر لتغيير الوضع، وزوم بطاقة لتغيير القرب",
    "identity": "هوية Story Nox فقط، لا هوية/ألوان المرجع"}

def pick_rule(scene_words, index, total_hint=0):
    text = " ".join(w["text"] for w in scene_words)
    if any(w.get("keyword") for w in scene_words):
        return SCENE_RULES[7]
    if any(ch.isdigit() for ch in text) or "أجزاء" in text:
        return SCENE_RULES[0]
    if "؟" in text or "?" in text:
        return SCENE_RULES[6]
    if any(k in text for k in ("لكن", "فجأة", "المفاجأة", "انكسر")):
        return SCENE_RULES[15]  # مسار-توقع-ينكسر
    if any(k in text for k in ("رسالة", "قال لي", "رد علي")):
        return SCENE_RULES[16]  # محادثة-تُكتب
    if any(k in text for k in ("ثانية", "دقيقة", "عدّ")):
        return SCENE_RULES[13]  # شارة-زمن-حلقة
    if any(k in text for k in ("قبل وبعد", "على مرحلتين", "ضربتين")):
        return SCENE_RULES[11]  # رسم-ضربتين
    if any(k in text for k in ("كل ليلة", "كل مرة", "مرة بعد مرة",
                               "مرات كثيرة", "تتكرر", "تكرار")):
        return SCENE_RULES[4]  # شبكة-كمية
    if any(k in text for k in ("اسحب", "شارك", "تابعنا", "اضغط")):
        return SCENE_RULES[5]  # مؤشر-يد-سحب
    if any(k in text for k in ("مخفي", "أخفي", "الشريط", "ثبّت", "مغطى")):
        return SCENE_RULES[14]  # شريط-لاصق-يُسحب
    if any(k in text for k in ("الخلاصة", "في النهاية", "أخيرًا")) and \
            (total_hint == 0 or index == total_hint - 1):
        return SCENE_RULES[8]  # زوم-أوت-ختامي (آخر مشهد فقط)
    if len(scene_words) >= 4:
        return SCENE_RULES[3]
    return SCENE_RULES[2]

def back_out(t):
    t = min(1.0, max(0.0, t)); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def ease_in_out(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)

def pop_scale(t):
    """80% -> 105% -> 100% خلال مدة pop."""
    if t <= 0: return 0.80
    if t >= 1: return 1.0
    return 0.80 + 0.20 * back_out(t) + 0.05 * math.sin(math.pi * t)

# ---------- أنماط مرندرة: حالة نقية من الكلمات المنطوقة فقط ----------
RENDER_PATTERNS = ("شبكة-كمية", "رسم-ضربتين", "مؤشر-يد-سحب",
                   "شريط-لاصق-يُسحب", "مسار-توقع-ينكسر",
                   "محادثة-تُكتب", "خانة-تعليق", "زوم-أوت-ختامي")

def _clamp01(x):
    return min(1.0, max(0.0, x))

def grid_wave_cells(cols=5, rows=4, stagger_ms=30):
    """خلايا شبكة بتأخير موجة قطرية: delay=(col+row)*stagger."""
    lo, hi = PRESET["stagger_ms"]
    if not lo <= stagger_ms <= hi:
        raise ValueError(f"stagger_ms {stagger_ms} outside {lo}-{hi}")
    return [{"col": c, "row": r, "index": r * cols + c,
             "delay_s": round((c + r) * stagger_ms / 1000.0, 4)}
            for r in range(rows) for c in range(cols)]

def grid_wave_state(elapsed_s, cols=5, rows=4, stagger_ms=30, pop_s=0.3):
    cells = []
    for cell in grid_wave_cells(cols, rows, stagger_ms):
        p = _clamp01((elapsed_s - cell["delay_s"]) / pop_s)
        cells.append({**cell, "progress": round(p, 4),
                      "scale": round(pop_scale(p), 4) if p > 0 else 0.0,
                      "alpha": int(255 * ease_in_out(p)),
                      "lit": p >= 1.0})
    return {"cells": cells,
            "visible": sum(1 for c in cells if c["progress"] > 0),
            "lit": sum(1 for c in cells if c["lit"]),
            "total": len(cells)}

def chart_two_hits_state(elapsed_s, scene_s, scene_words):
    """ضربتان: الأولى تبني بارات النصف الأول من الكلمات المنطوقة،
    والثانية تكشف بقيتها وخط النتيجة. ارتفاع البار = مدة كلمته
    المنطوقة مطبّعة، وتسميته الكلمة نفسها — لا بيانات مخترعة."""
    cfg = PRESET["pattern_render"]["رسم-ضربتين"]
    h1 = [f * scene_s for f in cfg["hit1_frac"]]
    h2 = [f * scene_s for f in cfg["hit2_frac"]]
    words = list(scene_words)
    split = (len(words) + 1) // 2
    durs = [max(0.01, float(w["end"]) - float(w["start"])) for w in words]
    peak = max(durs) if durs else 1.0
    bars = []
    for i, w in enumerate(words):
        hit = 1 if i < split else 2
        win = h1 if hit == 1 else h2
        within = i if hit == 1 else i - split
        count = split if hit == 1 else max(1, len(words) - split)
        start = win[0] + (win[1] - win[0]) * within / count
        grow = ease_in_out(_clamp01((elapsed_s - start) /
                                    max(0.05, (win[1] - win[0]) / count)))
        bars.append({"text": w["text"], "hit": hit,
                     "height_frac": round(durs[i] / peak, 4),
                     "grow": round(grow, 4)})
    return {"bars": bars, "split": split,
            "hit_phase": 0 if elapsed_s < h1[0] else
                         (1 if elapsed_s < h2[0] else 2),
            "hit1_window_s": [round(x, 3) for x in h1],
            "hit2_window_s": [round(x, 3) for x in h2],
            "result_line": round(ease_in_out(_clamp01(
                (elapsed_s - h2[0]) / max(0.05, h2[1] - h2[0]))), 4)}

def chat_typed_state(t_abs, scene_words):
    """محادثة تُكتب حرفًا حرفًا على امتداد زمن نطق كلمات المشهد.
    النص الكامل هو الكلمات المنطوقة نفسها بلا أي إضافة."""
    words = list(scene_words)
    full = " ".join(w["text"] for w in words)
    if not words:
        return {"full_text": "", "typed": "", "char_count": 0,
                "typed_count": 0, "done": True, "cursor_on": False}
    start = float(words[0]["start"]); end = float(words[-1]["end"])
    frac = _clamp01((t_abs - start) / max(0.05, end - start))
    n = int(round(len(full) * frac))
    blink = PRESET["pattern_render"]["محادثة-تُكتب"]["cursor_blink_s"]
    return {"full_text": full, "typed": full[:n],
            "char_count": len(full), "typed_count": n,
            "done": n >= len(full),
            "cursor_on": (t_abs % (2 * blink)) < blink}

def hand_drag_state(elapsed_s, scene_s):
    """يد تسحب بطاقة بمسار منحني ثم تثبت عند الهدف. إحداثيات كسرية
    داخل لوحة النمط؛ البطاقة تتبع اليد بلا أي نص مخترع."""
    cfg = PRESET["pattern_render"]["مؤشر-يد-سحب"]
    lo, hi = cfg["drag_frac"]
    frac = elapsed_s / max(0.05, scene_s)
    p = ease_in_out(_clamp01((frac - lo) / max(0.05, hi - lo)))
    p0, p1, p2 = (0.78, 0.34), (0.52, 0.06), (0.24, 0.34)
    x = (1-p)**2*p0[0] + 2*(1-p)*p*p1[0] + p*p*p2[0]
    y = (1-p)**2*p0[1] + 2*(1-p)*p*p1[1] + p*p*p2[1]
    return {"progress": round(p, 4), "x_frac": round(x, 4),
            "y_frac": round(y, 4), "at_target": p >= 1.0,
            "card_dx_frac": round(x - p0[0], 4),
            "card_dy_frac": round(y - p0[1], 4),
            "start_frac": list(p0), "target_frac": list(p2)}

def tape_state(elapsed_s, scene_s, scene_words):
    """شريط لاصق يُسحب RTL فوق سطر النص المنطوق حتى يغطيه؛ اليد عند
    الحافة المتقدمة. الهدف آخر كلمة منطوقة تُغطى أخيرًا."""
    cfg = PRESET["pattern_render"]["شريط-لاصق-يُسحب"]
    lo, hi = cfg["cover_frac"]
    frac = elapsed_s / max(0.05, scene_s)
    cover = ease_in_out(_clamp01((frac - lo) / max(0.05, hi - lo)))
    target = scene_words[-1]["text"] if scene_words else ""
    return {"cover_frac": round(cover, 4),
            "hand_x_frac": round(1.0 - cover, 4),
            "target_word": target,
            "target_covered": cover >= 1.0}

def expectation_break_state(elapsed_s, scene_s, scene_words,
                            scene_start=0.0):
    """مسار توقع سلس ينكسر حادًا عند بداية كلمة المفاجأة المنطوقة؛
    الخط المتوقع المتقطع يكمل، والفعلي يهبط بلون الصدمة."""
    surprise = ("لكن", "فجأة", "المفاجأة", "انكسر")
    bw = next((w for w in scene_words
               if any(k in w["text"] for k in surprise)), None)
    if bw is not None:
        bf = _clamp01((float(bw["start"]) - scene_start) /
                      max(0.05, scene_s))
        bf = min(0.85, max(0.15, bf))
    else:
        bf = 0.5
    draw = _clamp01((elapsed_s / max(0.05, scene_s)) / 0.95)
    def y_at(x):
        if x <= bf:
            return 0.78 - 0.48 * x
        u = (x - bf) / max(0.05, 1.0 - bf)
        return (0.78 - 0.48 * bf) + 0.52 * u ** 1.5
    pts = []
    for i in range(26):
        x = i / 25.0
        if x > draw: break
        pts.append([round(x, 4), round(y_at(x), 4)])
    return {"break_frac": round(bf, 4),
            "break_word": bw["text"] if bw else None,
            "draw_frac": round(draw, 4),
            "broken": draw > bf,
            "points": pts,
            "expected_end": [1.0, round(0.78 - 0.48, 4)]}

def comment_box_state(elapsed_s, scene_s):
    """خانة تعليق تنزلق من الأسفل مع pop خفيف عند السؤال المنطوق."""
    cfg = PRESET["pattern_render"]["خانة-تعليق"]
    lo, hi = cfg["slide_frac"]
    frac = elapsed_s / max(0.05, scene_s)
    p = ease_in_out(_clamp01((frac - lo) / max(0.05, hi - lo)))
    blink = cfg["cursor_blink_s"]
    return {"progress": round(p, 4),
            "offset_y_frac": round((1.0 - p) * 0.9, 4),
            "alpha": int(255 * p),
            "scale": round(pop_scale(p), 4) if p > 0 else 0.0,
            "settled": p >= 1.0,
            "cursor_on": (elapsed_s % (2 * blink)) < blink}

def zoom_out_state(elapsed_s, scene_s, total_scenes):
    """زوم-أوت ختامي: الإطار كاملًا يصغر 100%←60% ويكشف شريط
    المشاهد السابقة تدريجيًا حتى النهاية."""
    cfg = PRESET["pattern_render"]["زوم-أوت-ختامي"]
    p = ease_in_out(_clamp01(elapsed_s / max(0.05, scene_s)))
    scale = cfg["scale_from"] + (cfg["scale_to"] - cfg["scale_from"]) * p
    return {"progress": round(p, 4), "scale": round(scale, 4),
            "strip_reveal_frac": round(p, 4),
            "strip_chips": int(total_scenes),
            "revealed_chips": min(int(total_scenes),
                                  int(math.ceil(p * total_scenes)))}


def pattern_plan(scene_words, scene_start, scene_end, index=0,
                 total_hint=0):
    """مواصفة رندر النمط لمشهد، أو None إن لم تختره قاعدة الخطة.
    قاعدة خطة فقط: pending دائمًا، بلا موسيقى، بلا تطبيق/حذف آلي."""
    pattern = pick_rule(scene_words, index, total_hint)["pattern"]
    if pattern not in RENDER_PATTERNS:
        return None
    cfg = PRESET["pattern_render"][pattern]
    spec = {"pattern": pattern, "status": "pending_human_approval",
            "music": None, "auto_apply": False, "auto_delete": False,
            "data_source": "spoken_words_only",
            "identity": PRESET["identity"],
            "spoken_text": " ".join(w["text"] for w in scene_words)}
    if pattern == "شبكة-كمية":
        spec.update({"cols": cfg["cols"], "rows": cfg["rows"],
                     "stagger_ms": cfg["stagger_ms"], "wave": cfg["wave"],
                     "cells": grid_wave_cells(cfg["cols"], cfg["rows"],
                                              cfg["stagger_ms"])})
    elif pattern == "رسم-ضربتين":
        st = chart_two_hits_state(0.0, scene_end - scene_start,
                                  scene_words)
        spec.update({"hit1_window_s": st["hit1_window_s"],
                     "hit2_window_s": st["hit2_window_s"],
                     "bars": [{"text": b["text"], "hit": b["hit"],
                               "height_frac": b["height_frac"]}
                              for b in st["bars"]]})
    elif pattern == "مؤشر-يد-سحب":
        spec.update({"drag_frac": cfg["drag_frac"], "path": cfg["path"],
                     "hold_at_target": cfg["hold_at_target"]})
    elif pattern == "شريط-لاصق-يُسحب":
        spec.update({"cover_frac": cfg["cover_frac"],
                     "direction": cfg["direction"],
                     "target_word": scene_words[-1]["text"]
                     if scene_words else ""})
    elif pattern == "مسار-توقع-ينكسر":
        st = expectation_break_state(0.0, scene_end - scene_start,
                                     scene_words, scene_start)
        spec.update({"break_frac": st["break_frac"],
                     "break_word": st["break_word"],
                     "expected": cfg["expected"]})
    elif pattern == "خانة-تعليق":
        spec.update({"slide_frac": cfg["slide_frac"], "from": cfg["from"]})
    elif pattern == "زوم-أوت-ختامي":
        spec.update({"scale_from": cfg["scale_from"],
                     "scale_to": cfg["scale_to"],
                     "reveals": cfg["reveals"],
                     "scene_index": index, "total_scenes": total_hint})
    else:
        st = chat_typed_state(scene_start, scene_words)
        spec.update({"full_text": st["full_text"],
                     "char_count": st["char_count"],
                     "typing_window_s": [
                         round(float(scene_words[0]["start"]), 3)
                         if scene_words else round(scene_start, 3),
                         round(float(scene_words[-1]["end"]), 3)
                         if scene_words else round(scene_end, 3)]})
    return spec

def build_plan(words, duration, scene_s=3.0):
    """words: [{text,start,end,keyword?}] من تفريغ فعلي. خطة مشاهد."""
    if duration <= 0: raise ValueError("duration must be > 0")
    scenes, t, i = [], 0.0, 0
    total_scenes = int(math.ceil((duration - 0.01) / scene_s))
    trans = ["whip-motion-blur", "card-zoom"]  # انتقالان فقط
    while t < duration - 0.01:
        end = min(duration, t + scene_s)
        env = PRESET["envs"][i % 3]
        sw = [w for w in words if t <= float(w["start"]) < end]
        scenes.append({
            "index": i, "start": round(t, 3), "end": round(end, 3),
            "env": env,
            "card_size": "full" if env == "full" else
                         ("mini" if i == 0 else "medium"),
            "transition_in": None if i == 0 else trans[(i - 1) % len(trans)],
            "transition_s": 0.25 if i else 0,
            "words": sw,
            "chips": [{"text": w["text"], "at": float(w["start"])}
                      for w in sw],
            "rule": pick_rule(sw, i, total_scenes),
            "pattern_render": pattern_plan(sw, t, end, i, total_scenes),
            "layers": {"keyword_grows": [w["text"] for w in sw
                                          if w.get("keyword")] or
                        ([sw[-1]["text"]] if sw else []),
                       "material_metaphor_moves":
                           pick_rule(sw, i, total_scenes)["pattern"],
                       "progress_indicator": {"scene": i + 1,
                                              "chips_always_visible": True,
                                              "hand_cursor": i == 0}},
            "status": "pending_human_approval"})
        t, i = end, i + 1
    return {"preset": PRESET["name"], "duration": duration,
            "scenes": scenes, "music": None,
            "auto_delete": False, "auto_apply": False}

# ---------- رندر ----------
def _font(size):
    from PIL import ImageFont
    cands = [os.path.normpath(os.path.join(HERE, "..", "..", "مكتبة-ملحقات-Story-Nox", "04-النصوص-والفونتات", "Cairo", "Cairo-ExtraBold.ttf")),
        os.path.expanduser(
        "~/.local/share/fonts/Almarai/Almarai-ExtraBold.ttf"),
        "/usr/share/fonts/truetype/noto/NotoKufiArabic-Black.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-ExtraBold.ttf"]
    for c in cands:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    raise FileNotFoundError("لا خط عربي متاح للرندر — أوقف بدل تصدير عربي مكسور؛ المرشحات: " + "، ".join(cands))

def _hex(h):
    return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))

def _bg(env, W, H):
    from PIL import Image
    top = _hex(PRESET["colors"]["panel"] if env == "graphic-panel"
               else PRESET["colors"]["bg"])
    bot = _hex(PRESET["colors"]["warm"])
    img = Image.new("RGB", (1, H))
    for y in range(H):
        f = y / H
        img.putpixel((0, y), tuple(int(top[i] + (bot[i]-top[i]) * f)
                                   for i in range(3)))
    return img.resize((W, H))

def _rounded(img, radius):
    from PIL import Image, ImageDraw
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(
        [0, 0, img.width-1, img.height-1], radius, fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), m)
    return out

def _fit_font(d, text, max_w, size):
    while size > 18 and d.textlength(text, font=_font(size)) > max_w:
        size -= 2
    return _font(size)

def _draw_hand(d, hx, hy, scale=1.0):
    """يد مبسطة أصلية بهوية Story Nox (ذهبية بإطار أبيض)."""
    r = 27 * scale
    d.ellipse([hx - r, hy - r, hx + r, hy + r],
              fill=_hex(PRESET["colors"]["keyword"]) + (235,),
              outline=(255, 255, 255, 255), width=max(2, int(4 * scale)))
    for fi2 in range(4):
        fx = hx - r + (6 + fi2 * 12) * scale
        d.rounded_rectangle([fx, hy - r - 24 * scale, fx + 9 * scale,
                             hy - r + 10 * scale], max(2, int(5 * scale)),
                            fill=_hex(PRESET["colors"]["keyword"]) + (235,))

def _draw_pattern(d, scene, t, W, H, proof_label=False):
    """يرسم نمط المشهد (الأنماط الثمانية) بهوية Story Nox فقط.
    لا نص إلا الكلمات المنطوقة في المشهد؛ proof_label للعينة فقط.
    زوم-أوت الختامي يُركَّب على الإطار كاملًا في render لا في لوحة."""
    spec = scene.get("pattern_render")
    if not spec:
        return None
    pattern = spec["pattern"]
    if pattern == "زوم-أوت-ختامي":
        return pattern
    gold = _hex(PRESET["colors"]["keyword"]) + (255,)
    white = _hex(PRESET["colors"]["white"]) + (255,)
    x0, x1 = 44, W - 44
    y0, y1 = int(H * 0.585), int(H * 0.865)
    d.rounded_rectangle([x0, y0, x1, y1], 36,
                        fill=_hex(PRESET["colors"]["bg"]) + (225,),
                        outline=gold, width=3)
    elapsed = t - scene["start"]
    scene_s = scene["end"] - scene["start"]
    if pattern == "شبكة-كمية":
        f = _fit_font(d, spec["spoken_text"],
                      x1 - x0 - 56 - (320 if proof_label else 0), 34)
        tw = d.textlength(spec["spoken_text"], font=f)
        d.text((x1 - 28 - tw, y0 + 18), spec["spoken_text"], font=f,
               fill=white, direction="rtl", language="ar")
        st = grid_wave_state(elapsed, spec["cols"], spec["rows"],
                             spec["stagger_ms"])
        gx0, gy0 = x0 + 70, y0 + 104
        dx = (x1 - x0 - 140) / max(1, spec["cols"] - 1)
        dy = (y1 - gy0 - 52) / max(1, spec["rows"] - 1)
        for c in st["cells"]:
            cx, cy = gx0 + c["col"] * dx, gy0 + c["row"] * dy
            r = 25 * c["scale"]
            if r <= 1:
                d.ellipse([cx - 25, cy - 25, cx + 25, cy + 25],
                          outline=(255, 255, 255, 60), width=2)
            else:
                col = gold if c["lit"] else white[:3] + (c["alpha"],)
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    elif pattern == "رسم-ضربتين":
        st = chart_two_hits_state(elapsed, scene_s, scene["words"])
        base_y, top_y = y1 - 62, y0 + 52
        d.line([x0 + 36, base_y, x1 - 36, base_y], fill=white, width=3)
        bars = st["bars"]; slot = (x1 - x0 - 72) / max(1, len(bars))
        tops = []
        for i, b in enumerate(bars):
            bh = (base_y - top_y) * b["height_frac"] * b["grow"]
            bx0 = x1 - 36 - (i + 1) * slot + slot * 0.18  # RTL أول كلمة يمينًا
            bx1 = bx0 + slot * 0.64
            if bh > 2:
                d.rounded_rectangle(
                    [bx0, base_y - bh, bx1, base_y], 10,
                    fill=gold if b["hit"] == 2 else white)
            tops.append(((bx0 + bx1) / 2, base_y - bh))
            f = _fit_font(d, b["text"], slot - 6, 26)
            tw = d.textlength(b["text"], font=f)
            d.text(((bx0 + bx1 - tw) / 2, base_y + 10), b["text"],
                   font=f, fill=white, direction="rtl", language="ar")
        if len(tops) > 1 and st["result_line"] > 0:
            n_seg = (len(tops) - 1) * st["result_line"]
            for i in range(len(tops) - 1):
                if n_seg <= i: break
                f = min(1.0, n_seg - i)
                ex = tops[i][0] + (tops[i+1][0] - tops[i][0]) * f
                ey = tops[i][1] + (tops[i+1][1] - tops[i][1]) * f
                d.line([tops[i], (ex, ey)],
                       fill=_hex(PRESET["colors"]["shock"]) + (255,),
                       width=5)
    elif pattern == "محادثة-تُكتب":
        st = chat_typed_state(t, scene["words"])
        bx0, by0, bx1, by1 = x0 + 34, y0 + 58, x1 - 34, y1 - 58
        d.rounded_rectangle([bx0, by0, bx1, by1], 34,
                            fill=_hex(PRESET["colors"]["warm"]) + (255,),
                            outline=gold, width=3)
        d.polygon([(bx1 - 70, by1), (bx1 - 34, by1 + 34),
                   (bx1 - 110, by1)],
                  fill=_hex(PRESET["colors"]["warm"]) + (255,))
        text = st["typed"]
        if text:
            f = _fit_font(d, st["full_text"], bx1 - bx0 - 72, 40)
            tw = d.textlength(text, font=f)
            tx = bx1 - 36 - tw
            d.text((tx, (by0 + by1) / 2 - 26), text, font=f, fill=white,
                   direction="rtl", language="ar")
            if st["cursor_on"] and not st["done"]:
                d.rectangle([tx - 16, (by0 + by1) / 2 - 22,
                             tx - 10, (by0 + by1) / 2 + 24], fill=gold)
        else:
            for i in range(3):
                cx = bx1 - 70 - i * 44
                d.ellipse([cx - 11, (by0 + by1) / 2 - 11,
                           cx + 11, (by0 + by1) / 2 + 11], fill=gold)
    elif pattern == "مؤشر-يد-سحب":
        st = hand_drag_state(elapsed, scene_s)
        iw, ih = x1 - x0, y1 - y0
        # مسار منحني منقط من البداية للهدف
        for i in range(25):
            q = hand_drag_state(
                scene_s * (0.10 + 0.65 * i / 24.0), scene_s)
            px, py = x0 + q["x_frac"] * iw, y0 + 70 + q["y_frac"] * (ih - 110)
            d.ellipse([px - 4, py - 4, px + 4, py + 4],
                      fill=(255, 255, 255, 110))
        tx, ty = x0 + 0.24 * iw, y0 + 70 + 0.34 * (ih - 110)
        d.ellipse([tx - 34, ty - 34, tx + 34, ty + 34], outline=gold,
                  width=4)
        hx = x0 + st["x_frac"] * iw
        hy = y0 + 70 + st["y_frac"] * (ih - 110)
        cw2, ch2 = int(iw * 0.52), 118
        cx0 = max(x0 + 16, min(hx - cw2 + 30, x1 - cw2 - 16))
        cy0 = hy + 26
        d.rounded_rectangle([cx0, cy0, cx0 + cw2, cy0 + ch2], 26,
                            fill=_hex(PRESET["colors"]["warm"]) + (255,),
                            outline=gold, width=3)
        f = _fit_font(d, spec["spoken_text"], cw2 - 40, 36)
        tw = d.textlength(spec["spoken_text"], font=f)
        d.text((cx0 + (cw2 - tw) / 2, cy0 + ch2 / 2 - 26),
               spec["spoken_text"], font=f, fill=white,
               direction="rtl", language="ar")
        _draw_hand(d, hx, hy, 1.0)
    elif pattern == "شريط-لاصق-يُسحب":
        st = tape_state(elapsed, scene_s, scene["words"])
        f = _fit_font(d, spec["spoken_text"], x1 - x0 - 90, 46)
        tw = d.textlength(spec["spoken_text"], font=f)
        tx0, ty = (W - tw) / 2, (y0 + y1) / 2 - 30
        d.text((tx0, ty), spec["spoken_text"], font=f, fill=white,
               direction="rtl", language="ar")
        cover_w = tw * st["cover_frac"]
        if cover_w > 4:
            sx1, sx0 = tx0 + tw + 14, tx0 + tw + 14 - cover_w
            d.rounded_rectangle([sx0, ty - 16, sx1, ty + 78], 10,
                                fill=gold[:3] + (215,))
            for i in range(int(cover_w // 34) + 1):
                lx = sx0 + 12 + i * 34
                d.line([lx, ty + 74, lx + 20, ty - 12],
                       fill=_hex(PRESET["colors"]["panel"]) + (160,),
                       width=5)
            _draw_hand(d, sx0, ty + 30, 0.9)
    elif pattern == "مسار-توقع-ينكسر":
        st = expectation_break_state(elapsed, scene_s, scene["words"],
                                     scene["start"])
        f = _fit_font(d, spec["spoken_text"],
                      x1 - x0 - 56 - (320 if proof_label else 0), 34)
        tw = d.textlength(spec["spoken_text"], font=f)
        d.text((x1 - 28 - tw, y0 + 18), spec["spoken_text"], font=f,
               fill=white, direction="rtl", language="ar")
        gx0, gx1 = x0 + 48, x1 - 48
        gy0, gy1 = y0 + 92, y1 - 44
        def gp(px, py):
            return (gx0 + px * (gx1 - gx0), gy0 + py * (gy1 - gy0))
        d.line([gp(0, 1), gp(1, 1)], fill=white, width=3)
        # المتوقع: متقطع أبيض يكمل صعوده بعد نقطة الكسر
        bf = st["break_frac"]
        for i in range(12):
            xa = bf + (1 - bf) * i / 12.0
            xb = bf + (1 - bf) * (i + 0.55) / 12.0
            d.line([gp(xa, 0.78 - 0.48 * xa), gp(xb, 0.78 - 0.48 * xb)],
                   fill=(255, 255, 255, 150), width=4)
        pts = [gp(px, py) for px, py in st["points"]]
        for i in range(len(pts) - 1):
            col = (_hex(PRESET["colors"]["shock"]) + (255,)
                   if st["points"][i][0] >= bf else gold)
            d.line([pts[i], pts[i + 1]], fill=col, width=6)
        bx, by = gp(bf, 0.78 - 0.48 * bf)
        d.ellipse([bx - 13, by - 13, bx + 13, by + 13],
                  fill=_hex(PRESET["colors"]["shock"]) + (255,),
                  outline=white, width=3)
    elif pattern == "خانة-تعليق":
        st = comment_box_state(elapsed, scene_s)
        bh = 132
        by1 = y1 - 40 + st["offset_y_frac"] * bh
        by0 = by1 - bh
        bx0, bx1 = x0 + 30, x1 - 30
        d.rounded_rectangle([bx0, by0, bx1, by1], 40,
                            fill=_hex(PRESET["colors"]["warm"]) +
                            (st["alpha"],), outline=gold, width=3)
        d.ellipse([bx1 - 104, by0 + 26, bx1 - 24, by0 + 106], fill=gold)
        f = _fit_font(d, spec["spoken_text"], bx1 - bx0 - 210, 38)
        tw = d.textlength(spec["spoken_text"], font=f)
        tx = bx1 - 130 - tw
        d.text((tx, by0 + 42), spec["spoken_text"], font=f,
               fill=white[:3] + (st["alpha"],), direction="rtl",
               language="ar")
        if st["cursor_on"] and st["settled"]:
            d.rectangle([tx - 18, by0 + 42, tx - 12, by0 + 92], fill=gold)
        # سهم إرسال مثلث بلا نص مخترع
        d.polygon([(bx0 + 34, by0 + 42), (bx0 + 34, by0 + 92),
                   (bx0 + 82, by0 + 67)], fill=gold)
    if proof_label:
        tag = f"{pattern} | pending_human_approval"
        d.rounded_rectangle([x0 + 14, y0 + 12, x0 + 14 +
                             d.textlength(tag, font=_font(21)) + 24,
                             y0 + 50], 12,
                            fill=_hex(PRESET["colors"]["panel"]) + (255,))
        d.text((x0 + 26, y0 + 17), tag, font=_font(21), fill=gold)
    return pattern

def render(video, out, words, title_words=None, fps=24, scene_s=None,
           proof_label=False):
    """يرندر الستايل على خام فعلي؛ الصوت من الخام نفسه بلا موسيقى."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = PRESET["width"], PRESET["height"]
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", video], capture_output=True, text=True)
    dur = float(probe.stdout.strip())
    plan = build_plan(words, dur,
                      scene_s=scene_s or max(2.0, dur / 2))
    src = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", video, "-vf",
         f"scale={W}:{H}:force_original_aspect_ratio=increase,"
         f"crop={W}:{H},fps={fps}", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
         "-i", "-", "-i", video, "-map", "0:v", "-map", "1:a?",
         "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
    frame_bytes = W * H * 3
    title_words = title_words or [w["text"] for w in words[:4]]
    n = int(dur * fps)
    for fi in range(n):
        raw = src.stdout.read(frame_bytes)
        if len(raw) < frame_bytes: break
        t = fi / fps
        speaker = Image.frombytes("RGB", (W, H), raw)
        scene = next((s for s in plan["scenes"]
                      if s["start"] <= t < s["end"]),
                     plan["scenes"][-1])
        env = scene["env"]
        # انتقال ويب عمودي عند حد المشهد: إزاحة + بلر اتجاهي تقريبي
        whip = 0.0
        if scene["transition_in"] and t - scene["start"] < 0.25:
            whip = 1 - ease_in_out((t - scene["start"]) / 0.25)
        if env == "full":
            canvas = speaker.copy()
            card_frac = 1.0
        else:
            canvas = _bg(env, W, H)
            base = PRESET["card"]["sizes"][scene["card_size"]]
            grow = ease_in_out(min(1.0, (t - scene["start"]) / 0.5))
            card_frac = base + (0.75 - base) * grow if base < 0.75 else base
            cw, ch = int(W * 0.86 * card_frac / 0.75), int(H * 0.52)
            cw, ch = min(cw, int(W * 0.94)), ch
            card = speaker.resize((cw, ch))
            # زوم رقمي هادئ على المتحدث بلا اهتزاز
            z = 1.0 + 0.04 * ((t - scene["start"]) /
                              max(0.1, scene["end"] - scene["start"]))
            card = card.resize((int(cw*z), int(ch*z))).crop(
                (int(cw*(z-1)/2), int(ch*(z-1)/2),
                 int(cw*(z-1)/2)+cw, int(ch*(z-1)/2)+ch))
            card = _rounded(card, int(48 * card_frac))
            x, y = (W - cw)//2, int(H * 0.34) + int(whip * H * 0.6)
            border = Image.new("RGBA", (cw+10, ch+10), (255, 255, 255, 255))
            border = _rounded(border.convert("RGB"), 52)
            canvas.paste(border, (x-5, y-5), border)
            canvas.paste(card, (x, y), card)
        if whip > 0.3:
            canvas = canvas.filter(ImageFilter.GaussianBlur(whip * 6))
        d = ImageDraw.Draw(canvas, "RGBA")
        dark = False
        base_col = _hex(PRESET["colors"]["white"])
        # عنوان كلمة كلمة pop، المفتاحية أخيرة برتقالية أكبر
        shown = []
        for wi, wtext in enumerate(title_words):
            wt = wi * 0.35
            if t >= wt:
                s = pop_scale((t - wt) / 0.35)
                shown.append((wtext, s, wi == len(title_words) - 1))
        if shown:
            sizes = [int((64 if kw else 46) * s) for _, s, kw in shown]
            fonts = [_font(s) for s in sizes]
            widths = [d.textlength(w, font=f) for (w, _, _), f
                      in zip(shown, fonts)]
            total = sum(widths) + 18 * (len(shown) - 1)
            x = (W + total) / 2  # RTL: أول كلمة يمينًا
            for (wtext, s, kw), f, wd in zip(shown, fonts, widths):
                x -= wd
                col = _hex(PRESET["colors"]["keyword"]) if kw else base_col
                d.text((x, int(H*0.13)), wtext, font=f, fill=col + (255,),
                       direction="rtl", language="ar")
                x -= 18
        # شرائح تتراكم حول البطاقة على كل كلمة منطوقة
        spoken = [w for w in words if float(w["start"]) <= t]
        for ci, w in enumerate(spoken[-4:]):
            s = pop_scale((t - float(w["start"])) / 0.3)
            f = _font(int(30 * s))
            tw = d.textlength(w["text"], font=f)
            cx = int(W*0.08) if ci % 2 == 0 else int(W*0.92 - tw - 36)
            cy = int(H*0.30) + ci * int(H*0.11)
            d.rounded_rectangle([cx, cy, cx+tw+36, cy+56],
                                max(4, min(28, int((tw+36)//2)-1)),
                                fill=(255, 255, 255, 235))
            d.text((cx+18, cy+8), w["text"], font=f,
                   fill=_hex(PRESET["colors"]["bg"]) + (255,),
                   direction="rtl", language="ar")
        # نمط المشهد المرندر (شبكة/ضربتين/محادثة) إن اختارته الخطة
        _draw_pattern(d, scene, t, W, H, proof_label=proof_label)
        # كاراوكي أسفل: الحالية 100% والتالية 35%
        cur = next((w for w in words
                    if float(w["start"]) <= t < float(w["end"])), None)
        nxt = next((w for w in words if float(w["start"]) > t), None)
        ky = int(H * 0.90)
        if cur:
            f = _font(44)
            tw = d.textlength(cur["text"], font=f)
            d.rounded_rectangle([(W-tw)/2-24, ky-10, (W+tw)/2+24, ky+62],
                                20, fill=(20, 16, 12, 200))
            d.text(((W-tw)/2, ky), cur["text"], font=f,
                   fill=(255, 255, 255, 255), direction="rtl",
                   language="ar")
        if nxt:
            f = _font(34)
            tw = d.textlength(nxt["text"], font=f)
            d.text(((W-tw)/2, ky+74), nxt["text"], font=f,
                   fill=base_col + (int(255*0.35),), direction="rtl",
                   language="ar")
        # مؤشر يد يمسك البطاقة من أول فريم (في مشهد السحب يد السحب هي اليد)
        if (scene.get("pattern_render") or {}).get("pattern") != \
                "مؤشر-يد-سحب":
            hx, hy = int(W*0.80), int(H*0.335) + int(whip * H * 0.6)
            _draw_hand(d, hx + 27, hy + 27, 1.0)
        # مؤشر شرائح مصغر دائم + شارة زمن بحلقة تقدم
        total_sc = len(plan["scenes"])
        for si in range(total_sc):
            cx = int(W*0.5 + (si - (total_sc-1)/2) * 34)
            col = (255, 215, 0, 255) if si == scene["index"] else (255,255,255,110)
            d.ellipse([cx-7, int(H*0.055), cx+7, int(H*0.055)+14], fill=col)
        frac = t / max(0.1, dur)
        d.arc([W-92, 34, W-34, 92], -90, -90 + 360*frac,
              fill=(255, 215, 0, 255), width=6)
        d.text((W-78, 52), f"{int(t)}", font=_font(26),
               fill=(255,255,255,255))
        # زوم-أوت ختامي: الإطار كاملًا يصغر ويكشف شريط المشاهد
        if (scene.get("pattern_render") or {}).get("pattern") == \
                "زوم-أوت-ختامي":
            st = zoom_out_state(t - scene["start"],
                                scene["end"] - scene["start"],
                                len(plan["scenes"]))
            outer = _bg(env, W, H)
            sw, sh = int(W * st["scale"]), int(H * st["scale"])
            outer.paste(canvas.resize((sw, sh)),
                        ((W - sw) // 2, int(H * 0.035)))
            d2 = ImageDraw.Draw(outer, "RGBA")
            gold = _hex(PRESET["colors"]["keyword"]) + (255,)
            total_sc2 = len(plan["scenes"])
            chip_w = min(76, (W - 88 - 6 * (total_sc2 - 1)) // total_sc2)
            strip_w = chip_w * total_sc2 + 6 * (total_sc2 - 1)
            sx = (W - strip_w) // 2
            sy = int(H * 0.705)
            for si2, sc2 in enumerate(plan["scenes"]):
                if si2 >= st["revealed_chips"]:
                    break
                cx0 = sx + (total_sc2 - 1 - si2) * (chip_w + 6)  # RTL
                cur2 = si2 == scene["index"]
                d2.rounded_rectangle(
                    [cx0, sy, cx0 + chip_w, sy + 92], 16,
                    fill=_hex(PRESET["colors"]["warm"]) + (255,),
                    outline=gold if cur2 else (255, 255, 255, 140),
                    width=3 if cur2 else 2)
                label = (sc2["words"][0]["text"] if sc2["words"]
                         else str(si2 + 1))
                f2 = _fit_font(d2, label, chip_w - 12, 24)
                tw2 = d2.textlength(label, font=f2)
                d2.text((cx0 + (chip_w - tw2) / 2, sy + 30), label,
                        font=f2, fill=(255, 255, 255, 255),
                        direction="rtl", language="ar")
            spoken2 = " ".join(w["text"] for w in scene["words"])
            if spoken2:
                f3 = _fit_font(d2, spoken2, W - 120, 44)
                tw3 = d2.textlength(spoken2, font=f3)
                d2.text(((W - tw3) / 2, int(H * 0.80)), spoken2, font=f3,
                        fill=gold, direction="rtl", language="ar")
            if proof_label:
                tag = "زوم-أوت-ختامي | pending_human_approval"
                d2.rounded_rectangle(
                    [44, int(H * 0.885),
                     44 + d2.textlength(tag, font=_font(21)) + 24,
                     int(H * 0.885) + 38], 12,
                    fill=_hex(PRESET["colors"]["panel"]) + (255,))
                d2.text((56, int(H * 0.885) + 5), tag, font=_font(21),
                        fill=gold)
            canvas = outer
        enc.stdin.write(canvas.convert("RGB").tobytes())
    src.stdout.close(); enc.stdin.close()
    enc.wait(); src.wait()
    if enc.returncode != 0:
        raise RuntimeError(f"ffmpeg encode failed rc={enc.returncode}")
    return {"ok": True, "out": out, "duration": dur, "plan": plan,
            "patterns": [(s["pattern_render"] or {}).get("pattern")
                         for s in plan["scenes"]],
            "music": None}

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("ستايل-موشن preset|plan <تفريغ.json> <مدة>|"
              "render <خام> <ناتج> <تفريغ.json> [--scene-s N] "
              "[--proof-label]")
        return 0
    cmd = argv[0]
    if cmd == "preset":
        print(json.dumps(PRESET, ensure_ascii=False, indent=1)); return 0
    if cmd == "plan":
        words = read_json(argv[1])
        print(json.dumps(build_plan(words, float(argv[2])),
                         ensure_ascii=False, indent=1)); return 0
    if cmd == "render":
        words = read_json(argv[3])
        rest = argv[4:]
        scene_s = (float(rest[rest.index("--scene-s") + 1])
                   if "--scene-s" in rest else None)
        r = render(argv[1], argv[2], words, scene_s=scene_s,
                   proof_label="--proof-label" in rest)
        print(json.dumps({k: r[k] for k in ("ok", "out", "duration",
                                            "patterns", "music")},
                         ensure_ascii=False)); return 0
    print(f"أمر غير معروف: {cmd}", file=sys.stderr); return 2

if __name__ == "__main__":
    raise SystemExit(main())
