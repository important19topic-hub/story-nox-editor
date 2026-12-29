#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
senior_motion.py — Prompt09 Senior Motion كطبقة تنفيذية فوق motion.py القائم
(لا تعديل عليه): مكتبة easing كاملة غير خطية افتراضيًا، حركة كاميرا مبررة
إلزاميًا، فحص استمرارية بين المشاهد، وروبريك تقييم لقطة /10 (تحت 6 = إعادة)
بمراسٍ مرجعية احترافية مكتوبة لكل درجة.
"""
import json
import math
import os

# ---------- مكتبة easing: الخطي ليس افتراضيًا أبدًا ----------
def _c(t): return min(1.0, max(0.0, t))

EASING = {
    "linear":            lambda t: _c(t),
    "ease_in_quad":      lambda t: _c(t) ** 2,
    "ease_out_quad":     lambda t: 1 - (1 - _c(t)) ** 2,
    "ease_inout_quad":   lambda t: 2*_c(t)**2 if t < .5 else 1 - (-2*_c(t)+2)**2/2,
    "ease_in_cubic":     lambda t: _c(t) ** 3,
    "ease_out_cubic":    lambda t: 1 - (1 - _c(t)) ** 3,
    "ease_inout_cubic":  lambda t: 4*_c(t)**3 if t < .5 else 1 - (-2*_c(t)+2)**3/2,
    "ease_out_quart":    lambda t: 1 - (1 - _c(t)) ** 4,
    "ease_inout_quart":  lambda t: 8*_c(t)**4 if t < .5 else 1 - (-2*_c(t)+2)**4/2,
    "ease_out_expo":     lambda t: 1.0 if t >= 1 else 1 - 2 ** (-10 * _c(t)),
    "ease_in_expo":      lambda t: 0.0 if t <= 0 else 2 ** (10 * _c(t) - 10),
    "ease_inout_sine":   lambda t: -(math.cos(math.pi * _c(t)) - 1) / 2,
    "ease_out_back":     lambda t: 1 + 2.70158*(_c(t)-1)**3 + 1.70158*(_c(t)-1)**2,
    "ease_out_elastic":  lambda t: (0.0 if t <= 0 else 1.0 if t >= 1 else
                                    2**(-10*_c(t)) * math.sin((_c(t)*10 - .75) * 2*math.pi/3) + 1),
    "anticipate":        lambda t: (2.70158*_c(t)**3 - 1.70158*_c(t)**2) if t < .35
                                    else 1 - (1-_c(t))**3,  # تراجع قصير ثم انطلاق
    "smoothstep":        lambda t: _c(t)**2 * (3 - 2*_c(t)),
}
# الافتراضي حسب الاستخدام — لا يوجد linear هنا قصدًا.
# Q4: القيم تُقرأ من ملف motion-config.json الواحد في البرنامج-النهائي
# متى وُجد (مطابقة للقيم أدناه حرفيًا)؛ غياب الملف (نسخ الوحدة وحدها)
# يبقي الافتراضيات المدمجة، وملف فاسد/linear بلا مبرر = خطأ صريح.
_FALLBACK_DEFAULT_EASING = {
    "camera_push": "ease_inout_sine",     # دفع بطيء: بداية ونهاية ناعمتان
    "camera_pan": "ease_inout_quart",
    "title_word": "ease_out_cubic",
    "title_pop": "ease_out_back",
    "transition": "ease_inout_cubic",
    "shock_hit": "ease_out_expo",
    "reveal": "anticipate",
}
MOTION_CONFIG_PATH = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "البرنامج-النهائي", "motion-config.json"))


def _load_default_easing():
    if not os.path.isfile(MOTION_CONFIG_PATH):
        return dict(_FALLBACK_DEFAULT_EASING)
    with open(MOTION_CONFIG_PATH, encoding="utf-8") as fh:
        cfg = json.load(fh)
    elements = cfg.get("elements") or {}
    out = {}
    for use in _FALLBACK_DEFAULT_EASING:
        easing = (elements.get(use) or {}).get("easing")
        if easing not in EASING:
            raise ValueError(
                f"motion-config: easing فاسد لعنصر {use}: {easing!r}")
        if easing == "linear" and len(
                str((elements[use]).get("justification") or "").strip()) < 8:
            raise ValueError(
                f"motion-config: linear لعنصر {use} بلا مبرر موثق")
        out[use] = easing
    return out


DEFAULT_EASING = _load_default_easing()


def _load_min_camera_duration():
    if not os.path.isfile(MOTION_CONFIG_PATH):
        return 0.4
    with open(MOTION_CONFIG_PATH, encoding="utf-8") as fh:
        cfg = json.load(fh)
    v = ((cfg.get("elements") or {}).get("camera_push") or {}).get(
        "min_duration_s")
    if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
        raise ValueError(f"motion-config: min_duration_s فاسد: {v!r}")
    return float(v)


MIN_CAMERA_DURATION_S = _load_min_camera_duration()

# Q4: مدد كل عنصر من motion-config نفسه (null = من المستدعي كما كان،
# بلا مدة مخترعة)؛ resolve_duration: المستدعي أولًا وإلا الكونفيج.
def _load_default_durations():
    if not os.path.isfile(MOTION_CONFIG_PATH):
        return {use: None for use in _FALLBACK_DEFAULT_EASING}
    with open(MOTION_CONFIG_PATH, encoding="utf-8") as fh:
        cfg = json.load(fh)
    elements = cfg.get("elements") or {}
    out = {}
    for use in _FALLBACK_DEFAULT_EASING:
        v = (elements.get(use) or {}).get("duration_s")
        if v is not None and (isinstance(v, bool)
                              or not isinstance(v, (int, float)) or v <= 0):
            raise ValueError(f"motion-config: duration_s فاسد لعنصر {use}: {v!r}")
        out[use] = float(v) if v is not None else None
    return out


DEFAULT_DURATIONS = _load_default_durations()


def resolve_duration(use="transition", caller_duration=None):
    """مدة العنصر: صريحة المستدعي أولًا، وإلا motion-config (قد تكون
    None معلنة لعناصر caller — لا رقم مخترع)."""
    if caller_duration is not None:
        if isinstance(caller_duration, bool) or \
                not isinstance(caller_duration, (int, float)) or \
                caller_duration <= 0:
            raise ValueError(f"مدة مستدعي فاسدة: {caller_duration!r}")
        return float(caller_duration)
    if use not in DEFAULT_DURATIONS:
        raise ValueError(f"عنصر موشن مجهول: {use!r}")
    return DEFAULT_DURATIONS[use]

def get_easing(name=None, use="transition", justification=None):
    """يعيد (الدالة, الاسم). linear مرفوض إلا بمبرر مكتوب (حركة ميكانيكية مقصودة)."""
    name = name or DEFAULT_EASING.get(use, "ease_inout_cubic")
    if name not in EASING:
        raise ValueError(f"easing غير معروف: {name} — المتاح: {sorted(EASING)}")
    if name == "linear" and not (justification and len(justification.strip()) >= 8):
        raise ValueError("linear ممنوع افتراضيًا: اكتب مبررًا صريحًا أو اختر منحنى من المكتبة")
    return EASING[name], name

def easing_audit(moves):
    """يفحص قائمة حركات: أي linear بلا مبرر = مخالفة."""
    bad = [m for m in moves if m.get("easing") == "linear"
           and not (m.get("justification") or "").strip()]
    return {"حركات": len(moves), "خطي_بلا_مبرر": len(bad), "مخالفات": bad}

# ---------- حركة كاميرا مبررة ----------
CAMERA_MOTIVES = {
    "كشف": "إظهار عنصر جديد في الإطار",
    "تصعيد": "دفع نحو الموضوع مع ارتفاع التوتر",
    "عزلة": "سحب للخلف لإظهار الفراغ حول الموضوع",
    "تتبع": "ملاحقة حركة الموضوع",
    "انتقال": "حركة تربط بمشهد تالٍ بنفس الاتجاه",
    "رد_فعل": "حركة قصيرة عند لحظة صدمة",
    "ثبات_مقصود": "ثبات لخلق ترقب/صمت بصري",
}

def validate_camera_move(move):
    """move: {kind: push_in/pull_out/pan_left/pan_right/static, motive, easing,
    amplitude (0-0.35 زوم أو كسر عرض), duration_s, justification?}
    يعيد قائمة مشاكل؛ فارغة = حركة مبررة سليمة."""
    p = []
    kind, motive = move.get("kind"), move.get("motive")
    if kind not in ("push_in", "pull_out", "pan_left", "pan_right", "static"):
        p.append(f"نوع حركة غير معروف: {kind}")
    if motive not in CAMERA_MOTIVES:
        p.append(f"حركة بلا مبرر سردي معتمد ({motive}) — اختر من {sorted(CAMERA_MOTIVES)}")
    if kind == "static" and motive != "ثبات_مقصود":
        p.append("ثبات بلا مبرر ترقب = جرافيك ثابت ممنوع")
    amp = move.get("amplitude", 0)
    if kind != "static" and not (0.02 <= amp <= 0.35):
        p.append(f"سعة حركة {amp} خارج 0.02-0.35 (أقل = غير محسوس، أكثر = دوار)")
    if move.get("duration_s", 0) < MIN_CAMERA_DURATION_S and kind != "static":
        p.append(f"حركة أقصر من {MIN_CAMERA_DURATION_S}ث تُقرأ قفزة لا كاميرا")
    try:
        get_easing(move.get("easing"), justification=move.get("justification"))
    except ValueError as e:
        p.append(str(e))
    return p

# ---------- فحص استمرارية المشاهد ----------
def continuity_check(scenes):
    """scenes: [{name, screen_dir: يمين/يسار/وسط, light_dir, palette:(r,g,b) متوسط,
    subject_x: 0-1, style, shock_words:int, exit_velocity, entry_velocity}]
    يفحص: اتجاه الشاشة، جهة الضوء، قفزة لوحة الألوان، قفزة موضع الموضوع،
    وحدة الستايل، كلمة صدمة واحدة، واستمرارية سرعة الحركة عبر القطع."""
    issues = []
    styles = {s.get("style") for s in scenes if s.get("style")}
    if len(styles) > 1:
        issues.append({"شدة": "عالية", "عيب": f"أكثر من ستايل في عمل واحد: {styles}"})
    for s in scenes:
        if s.get("shock_words", 0) > 1:
            issues.append({"شدة": "متوسطة", "مشهد": s.get("name"),
                           "عيب": f"{s['shock_words']} كلمات حمراء — واحدة فقط"})
    for a, b in zip(scenes, scenes[1:]):
        pair = f"{a.get('name')}→{b.get('name')}"
        if a.get("screen_dir") and b.get("screen_dir") and \
           {a["screen_dir"], b["screen_dir"]} == {"يمين", "يسار"}:
            issues.append({"شدة": "عالية", "مشهد": pair,
                           "عيب": "انعكاس اتجاه شاشة عبر القطع (كسر محور) بلا لقطة وسيطة"})
        if a.get("light_dir") and b.get("light_dir") and a["light_dir"] != b["light_dir"]:
            issues.append({"شدة": "متوسطة", "مشهد": pair,
                           "عيب": f"جهة الضوء انقلبت {a['light_dir']}→{b['light_dir']}"})
        if a.get("palette") and b.get("palette"):
            d = math.dist(a["palette"], b["palette"])
            if d > 90:
                issues.append({"شدة": "متوسطة", "مشهد": pair,
                               "عيب": f"قفزة لوحة ألوان Δ={d:.0f} (>90) — تحتاج تدرجًا أو مبررًا"})
        if a.get("subject_x") is not None and b.get("subject_x") is not None and \
           abs(a["subject_x"] - b["subject_x"]) > 0.45:
            issues.append({"شدة": "متوسطة", "مشهد": pair,
                           "عيب": "موضوع قفز أكثر من 45% من عرض الإطار عبر القطع"})
        ev, nv = a.get("exit_velocity"), b.get("entry_velocity")
        if ev is not None and nv is not None and abs(ev - nv) > 0.5:
            issues.append({"شدة": "عالية", "مشهد": pair,
                           "عيب": f"موت/قفزة حركة عند الربط: سرعة خروج {ev} مقابل دخول {nv}"})
    return {"مشاهد": len(scenes), "مشاكل": issues,
            "ناجح": not any(i["شدة"] == "عالية" for i in issues)}

# ---------- روبريك لقطة /10 بمراجع احترافية ----------
RUBRIC = {  # معيار: (وزن، مرسى 10، مرسى 6، مرسى 3)
    "تكوين":       (0.20, "موضوع يقرأ من نظرة على هاتف، إطار ممتلئ بلا فراغ ميت",
                    "موضوع واضح لكن فراغ/زحمة تنافسه", "موضوع ضائع أو مقصوص"),
    "حركة_وكاميرا": (0.25, "منحنى غير خطي، قمة سرعة واحدة، حركة مبررة سرديًا",
                    "حركة موجودة لكن آلية أو بلا مبرر واضح", "خطي/قفز/موت حركة"),
    "استمرارية":   (0.15, "اتجاه وضوء وسرعة متصلة عبر القطع",
                    "خلل صغير لا يربك المعنى", "كسر محور/قفزة تربك"),
    "نص_وقراءة":   (0.15, "عربي متصل، مقروء بسرعة، أحمر لكلمة واحدة، بعيد عن الوجه",
                    "مقروء بجهد أو يزاحم الموضوع", "مقصوص/منفصل الحروف/غير مقروء"),
    "صوت_ومزامنة": (0.15, "ضربة في وقفة، صمت مقصود مقاس، لا صوت فوق الكلام",
                    "تزامن مقبول مع ثقب أو زحمة خفيفة", "ضربة فوق كلام أو ثقب صوتي"),
    "وحدة_ستايل":  (0.10, "ستايل واحد من أول فريم لآخره",
                    "انحراف لوني/خطي بسيط", "دمج ستايلات متنافرة"),
}
assert abs(sum(v[0] for v in RUBRIC.values()) - 1.0) < 1e-9

def evaluate_shot(name, scores):
    """scores: {معيار: 0-10}. يعيد درجة مرجحة وحكمًا: <6 إعادة، 6-7.9 تحسين، ≥8 اعتماد."""
    missing = [k for k in RUBRIC if k not in scores]
    if missing:
        raise ValueError(f"روبريك ناقص معايير: {missing} — لا تقييم جزئي")
    for k, v in scores.items():
        if k in RUBRIC and not (0 <= v <= 10):
            raise ValueError(f"{k}={v} خارج 0-10")
    total = round(sum(scores[k] * RUBRIC[k][0] for k in RUBRIC), 2)
    weakest = min(RUBRIC, key=lambda k: scores[k])
    verdict = "إعادة" if total < 6 else "تحسين_قبل_الاعتماد" if total < 8 else "اعتماد"
    return {"لقطة": name, "درجة_من_10": total, "حكم": verdict,
            "أضعف_معيار": weakest, "درجته": scores[weakest],
            "مرسى_الهدف": RUBRIC[weakest][1],
            "تفصيل": {k: scores[k] for k in RUBRIC}}

def evaluate_shots(shots):
    """shots: [{name, scores}] → بطاقة كاملة؛ أي لقطة <6 تمنع الاعتماد النهائي."""
    cards = [evaluate_shot(s["name"], s["scores"]) for s in shots]
    redo = [c["لقطة"] for c in cards if c["درجة_من_10"] < 6]
    return {"بطاقات": cards, "لقطات_تُعاد": redo,
            "متوسط": round(sum(c["درجة_من_10"] for c in cards) / max(1, len(cards)), 2),
            "قابل_للاعتماد": not redo}
