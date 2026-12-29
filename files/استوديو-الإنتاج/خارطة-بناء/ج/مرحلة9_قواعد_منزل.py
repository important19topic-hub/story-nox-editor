# -*- coding: utf-8 -*-
"""المرحلة 9 — قواعد منزل مستخرجة من أعمال سابقة، في ملف نسخي
(قواعد-منزل-نسخي.json) يُستشار فعليًا عند إنشاء أي مشروع جديد:
المشروع المخالف لقاعدة حاجبة لا يُنشأ، والمطابق يحمل نسخة القواعد
والقواعد المطبقة داخل ملفه. المصادر قراءة فقط."""
import json, os
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "قواعد-منزل-نسخي.json")
RIYADH = timezone(timedelta(hours=3))

# (id, القاعدة, مصدرها من عمل سابق, تنطبق على, مفتاح فحص, شرط النجاح, شدة)
SEED = [
 ("H01","انتقالات قصيرة ≤0.6ث؛ الطويل يسرق زمن القصة","قواعد-متعلمة.json: وصلات_قصيرة_ثواني","مونتاج/موشن","transition_s","<=0.6","حاجبة"),
 ("H02","الجرافيك والنص بعيدان عن وجه الراوي","قواعد-متعلمة.json: جرافيك_بعيد_عن_الوجه","موشن/كابشن","graphics_over_face","==False","حاجبة"),
 ("H03","لا صوت صاخب فوق الكلام؛ الضربة في وقفة الراوي","قواعد-متعلمة.json + أسلوب إنتاج Story Nox","صوت","hit_over_speech","==False","حاجبة"),
 ("H04","لا جرافيك ثابت؛ كل عنصر يتحرك أو يخرج","قواعد-متعلمة.json + بوابة جودة تحسين-ب","موشن","static_graphics","==0","حاجبة"),
 ("H05","proof بعد كل تصدير؛ لا اعتماد من المعاينة","proof.py + قواعد-متعلمة.json","تصدير","proof_planned","==True","حاجبة"),
 ("H06","الأحمر لكلمة صدمة واحدة فقط","قواعد-متعلمة.json: أحمر_لكلمة_صدمة_واحدة","موشن/كابشن/غلاف","shock_words","<=1","حاجبة"),
 ("H07","ستايل واحد لكل عمل؛ لا دمج ستايلات","حكم المستخدم 19 ديسمبر على نسخة كاميرا الثري دي","موشن/مونتاج","styles","==1","حاجبة"),
 ("H08","لقطة تحت 6/10 تُعاد أو يتغير إفكتها","قواعد-متعلمة.json: لقطة_تحت_6_تُعاد + روبريك تحسين-ج","مراجعة","min_shot_score",">=6","حاجبة"),
 ("H09","لا حركة خطية افتراضيًا؛ easing لكل حركة","تحسين-مكتبة/ج senior_motion.py","موشن","linear_unjustified","==0","تحذير"),
 ("H10","كل حركة كاميرا لها مبرر سردي مكتوب","تحسين-مكتبة/ج senior_motion.py","موشن/مونتاج","camera_unjustified","==0","تحذير"),
 ("H11","مهمة تمر بدورين على الأقل قبل الاعتماد النهائي","تحسين-مكتبة/ج team.py","إنتاج","roles_planned",">=2","حاجبة"),
 ("H12","لا نشر دون إذن صريح من المستخدم","تفضيل موثق للمستخدم","نشر","publish_permission","==True","حاجبة"),
 ("H13","لا موسيقى/هواء مستمر تحت السرد؛ نبضات عند الحاجة فقط","أسلوب إنتاج Story Nox الموثق","صوت","continuous_music_bed","==False","تحذير"),
 ("H14","خطاف من قلب القصة ≤7 كلمات دون حرق النهاية","أسلوب إنتاج Story Nox الموثق","مونتاج","hook_words","<=7","تحذير"),
 ("H15","فحص استمرارية الضوء/السرعة عبر القطع قبل الرندر","درس عينة تحسين-مكتبة/ج R13","موشن/مراجعة","continuity_checked","==True","تحذير"),
]

def _now():
    return datetime.now(RIYADH).isoformat(timespec="seconds")

def seed(path=LEDGER):
    if os.path.exists(path):
        return load(path)
    led = {"نسخة": "1.0", "أُنشئ_الرياض": _now(),
           "قواعد": [{"id": i, "قاعدة": r, "مصدر": s, "ينطبق": a,
                      "فحص": {"مفتاح": k, "شرط": c}, "شدة": sev}
                     for i, r, s, a, k, c, sev in SEED],
           "سجل_تغييرات": [{"نسخة": "1.0", "وقت_الرياض": _now(),
                             "تغيير": f"بذر {len(SEED)} قاعدة من أعمال سابقة موثقة المصدر"}]}
    save(led, path)
    return led

def load(path=LEDGER):
    with open(path, encoding="utf-8") as _json_file:
        return json.load(_json_file)

def save(led, path=LEDGER):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(led, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)

def _check(value, cond):
    op, raw = cond[:2], cond[2:]
    if raw in ("True", "False"):
        target = raw == "True"
    else:
        target = float(raw)
    return {"<=": value <= target, ">=": value >= target,
            "==": value == target}[op]

def consult(spec, path=LEDGER):
    """استشارة قبل إنشاء مشروع: يعيد المطبقة والمخالفات الحاجبة والتحذيرات.
    مفتاح فحص غائب = لم يُصرَّح به: تحذير «غير مصرّح» لا نجاح صامت."""
    led = seed(path) if not os.path.exists(path) else load(path)
    applied, blockers, warnings = [], [], []
    for rule in led["قواعد"]:
        key, cond = rule["فحص"]["مفتاح"], rule["فحص"]["شرط"]
        if key not in spec:
            warnings.append({"id": rule["id"], "قاعدة": rule["قاعدة"],
                             "سبب": f"غير مصرّح: {key} غائب من مواصفة المشروع"})
            continue
        applied.append(rule["id"])
        if not _check(spec[key], cond):
            item = {"id": rule["id"], "قاعدة": rule["قاعدة"],
                    "سبب": f"{key}={spec[key]} يخالف {cond}"}
            (blockers if rule["شدة"] == "حاجبة" else warnings).append(item)
    return {"نسخة_القواعد": led["نسخة"], "قواعد_مطبقة": applied,
            "حاجبة": blockers, "تحذيرات": warnings,
            "مسموح_بالإنشاء": not blockers}

def add_rule(rule_text, source, applies, key, cond, severity="تحذير", path=LEDGER):
    """درس جديد من عمل منجز: يرفع النسخة الفرعية، والتكرار لا يضاعف."""
    led = seed(path) if not os.path.exists(path) else load(path)
    if any(r["قاعدة"].strip() == rule_text.strip() for r in led["قواعد"]):
        return {"أُضيفت": False, "سبب": "قاعدة موجودة أصلًا", "نسخة": led["نسخة"]}
    major, minor = led["نسخة"].split(".")
    led["نسخة"] = f"{major}.{int(minor) + 1}"
    rid = f"H{len(led['قواعد']) + 1:02d}"
    led["قواعد"].append({"id": rid, "قاعدة": rule_text, "مصدر": source,
                         "ينطبق": applies, "فحص": {"مفتاح": key, "شرط": cond},
                         "شدة": severity})
    led["سجل_تغييرات"].append({"نسخة": led["نسخة"], "وقت_الرياض": _now(),
                                "تغيير": f"{rid}: {rule_text} (مصدر: {source})"})
    save(led, path)
    return {"أُضيفت": True, "id": rid, "نسخة": led["نسخة"]}

def create_project(name, spec, out_dir, path=LEDGER):
    """إنشاء مشروع جديد فعليًا بعد الاستشارة: الحاجبة تمنع كتابة الملف."""
    verdict = consult(spec, path)
    if not verdict["مسموح_بالإنشاء"]:
        return {"أُنشئ": False, "استشارة": verdict}
    os.makedirs(out_dir, exist_ok=True)
    proj = {"مشروع": name, "أُنشئ_الرياض": _now(), "مواصفة": spec,
            "استشارة_قواعد_المنزل": {"نسخة_القواعد": verdict["نسخة_القواعد"],
             "قواعد_مطبقة": verdict["قواعد_مطبقة"],
             "تحذيرات_عند_الإنشاء": verdict["تحذيرات"]}}
    p = os.path.join(out_dir, "مشروع.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(proj, f, ensure_ascii=False, indent=1)
    return {"أُنشئ": True, "مسار": p, "استشارة": verdict}
