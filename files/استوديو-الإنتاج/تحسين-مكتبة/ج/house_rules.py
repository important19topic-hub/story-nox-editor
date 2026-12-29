#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
house_rules.py — Prompt10 (دروس 40+ فيديو) كقواعد منزل نسخية تنفيذية.
الأصل قواعد-متعلمة.json يُقرأ فقط ولا يُعدَّل أبدًا من هنا؛ السجل الحي نسخة
موسعة في هذا المجلد (قواعد-منزل.json) تُستشار آليًا قبل كل مشروع وتُحدَّث
بعد كل تصدير (عدّاد + درس جديد بلا تكرار + نسخة).
"""
import json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ORIGINAL = os.path.join(os.path.dirname(os.path.dirname(HERE)), "قواعد-متعلمة.json")
LEDGER = os.path.join(HERE, "قواعد-منزل.json")

SEED_RULES = [
    {"id": "R01", "قاعدة": "وصلات وانتقالات قصيرة؛ الطويل يسرق زمن القصة",
     "ينطبق": ["مونتاج", "موشن"], "فحص": "transition_s<=0.6"},
    {"id": "R02", "قاعدة": "الجرافيك والنص بعيدان عن وجه الراوي دائمًا",
     "ينطبق": ["موشن", "كابشن"], "فحص": "graphics_over_face==False"},
    {"id": "R03", "قاعدة": "لا صوت صاخب فوق الكلام؛ الضربة في وقفة الراوي",
     "ينطبق": ["صوت"], "فحص": "hit_over_speech==False"},
    {"id": "R04", "قاعدة": "لا جرافيك ثابت؛ كل عنصر يتحرك أو يخرج",
     "ينطبق": ["موشن"], "فحص": "static_graphics==0"},
    {"id": "R05", "قاعدة": "proof بعد كل تصدير، لا اعتماد من المعاينة",
     "ينطبق": ["تصدير"], "فحص": "proof_verdict==pass"},
    {"id": "R06", "قاعدة": "الأحمر لكلمة صدمة واحدة فقط",
     "ينطبق": ["موشن", "كابشن", "غلاف"], "فحص": "shock_words<=1"},
    {"id": "R07", "قاعدة": "ستايل واحد لكل عمل، لا دمج ستايلات",
     "ينطبق": ["موشن", "مونتاج", "غلاف"], "فحص": "styles==1"},
    {"id": "R08", "قاعدة": "أي لقطة تحت 6/10 تُعاد أو يتغير إفكتها",
     "ينطبق": ["مراجعة"], "فحص": "min_shot>=6"},
    {"id": "R09", "قاعدة": "لا حركة خطية افتراضيًا؛ منحنى easing لكل حركة",
     "ينطبق": ["موشن"], "فحص": "linear_unjustified==0"},
    {"id": "R10", "قاعدة": "كل حركة كاميرا لها مبرر سردي مكتوب",
     "ينطبق": ["موشن", "مونتاج"], "فحص": "camera_unjustified==0"},
    {"id": "R11", "قاعدة": "مهمة تمر بدورين على الأقل قبل الاعتماد النهائي",
     "ينطبق": ["إنتاج"], "فحص": "roles>=2"},
    {"id": "R12", "قاعدة": "لا نشر دون إذن صريح من المستخدم",
     "ينطبق": ["نشر"], "فحص": "publish_permission==True"},
]

def _now():
    return datetime.now(ZoneInfo("Asia/Riyadh")).isoformat(timespec="seconds")

def load_ledger(path=LEDGER):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as _json_file:
            return json.load(_json_file)
    original = {}
    try:
        with open(ORIGINAL, encoding="utf-8") as _json_file:
            original = json.load(_json_file)  # قراءة فقط
    except Exception:
        pass
    led = {"نسخة": 1, "أُنشئ": _now(), "أصل_مقروء_فقط": original,
           "قواعد": list(SEED_RULES), "فيديوهات_منجزة_بالمراجعة": 0,
           "دروس_بعد_التصدير": []}
    save_ledger(led, path)
    return led

def save_ledger(led, path=LEDGER):
    with open(path, "w", encoding="utf-8") as _f2_file:
        json.dump(led, _f2_file, ensure_ascii=False, indent=1)

def consult(project, path=LEDGER):
    """استشارة آلية قبل أي مشروع: يعيد القواعد المنطبقة والمخالفات المكتشفة
    من حقائق المشروع المعلنة. project مفاتيح اختيارية:
    types:[...], transition_s, graphics_over_face, hit_over_speech,
    static_graphics, proof_verdict, shock_words, styles, min_shot,
    linear_unjustified, camera_unjustified, roles, publish_permission"""
    led = load_ledger(path)
    types = set(project.get("types", []))
    applicable = [r for r in led["قواعد"] if not types or types & set(r["ينطبق"])]
    checks = {
        "R01": lambda p: p.get("transition_s", 0) <= 0.6,
        "R02": lambda p: not p.get("graphics_over_face", False),
        "R03": lambda p: not p.get("hit_over_speech", False),
        "R04": lambda p: p.get("static_graphics", 0) == 0,
        "R05": lambda p: p.get("proof_verdict", "pass") == "pass",
        "R06": lambda p: p.get("shock_words", 0) <= 1,
        "R07": lambda p: p.get("styles", 1) == 1,
        "R08": lambda p: p.get("min_shot", 10) >= 6,
        "R09": lambda p: p.get("linear_unjustified", 0) == 0,
        "R10": lambda p: p.get("camera_unjustified", 0) == 0,
        "R11": lambda p: p.get("roles", 2) >= 2,
        "R12": lambda p: p.get("publish_permission", True) is True,
    }
    violations = [{"id": r["id"], "قاعدة": r["قاعدة"]}
                  for r in applicable if r["id"] in checks and not checks[r["id"]](project)]
    return {"نسخة_القواعد": led["نسخة"], "قواعد_منطبقة": [r["id"] for r in applicable],
            "مخالفات": violations, "مسموح_بالبدء": not violations}

def _norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())

def update_after_export(export_name, lesson=None, weakness=None, path=LEDGER):
    """تحديث إلزامي بعد كل تصدير: عدّاد +1، درس جديد يُضاف مرة واحدة فقط
    (تكرار نفس الدرس يُسجَّل كتكرار ضعف لا كقاعدة مكررة)، ورفع النسخة عند إضافة."""
    led = load_ledger(path)
    led["فيديوهات_منجزة_بالمراجعة"] += 1
    entry = {"تصدير": export_name, "وقت_الرياض": _now(),
             "درس": lesson, "ضعف": weakness, "مكرر": False}
    if lesson:
        seen = {_norm(d.get("درس")) for d in led["دروس_بعد_التصدير"] if d.get("درس")}
        if _norm(lesson) in seen:
            entry["مكرر"] = True
        else:
            led["نسخة"] += 1
            nid = f"R{len(led['قواعد'])+1:02d}"
            led["قواعد"].append({"id": nid, "قاعدة": lesson,
                                 "ينطبق": ["موشن", "مونتاج", "مراجعة"],
                                 "فحص": "يدوي — راجع عند الاستشارة", "مصدر": export_name})
            entry["قاعدة_جديدة"] = nid
    led["دروس_بعد_التصدير"].append(entry)
    save_ledger(led, path)
    return {"نسخة": led["نسخة"], "منجزة": led["فيديوهات_منجزة_بالمراجعة"],
            "قواعد_الآن": len(led["قواعد"]), "إدخال": entry}
