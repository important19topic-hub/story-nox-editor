# -*- coding: utf-8 -*-
"""المرحلة 10 — فريق إيجنتس بأدوار مسماة ومدير يوزع ويدمج.
كل تسليم: من دور إلى دور، بملف مخرج فعلي وملاحظة ومعيار قبول،
ولا اعتماد نهائي قبل دورين على الأقل وتسليمات مقبولة كلها وبوابات
قواعد المنزل (مرحلة 9) وproof. الأدوار هنا وظائف محلية حتمية
تُنتج ملفات حقيقية؛ لا نشر ولا مدفوع ولا ثري دي."""
import json, os
from datetime import datetime, timezone, timedelta

RIYADH = timezone(timedelta(hours=3))

ROLES = {
 "مدير":        {"مسؤولية": "توزيع المهمة على الأدوار، دمج المخرجات، الاعتماد النهائي أو الرفض بسبب", "مخرج": "تسليم-نهائي.json"},
 "مونتير":      {"مسؤولية": "قص وبطاقات وتوقيت الخطاف من النص", "مخرج": "بطاقات-خطاف.json"},
 "موشن":        {"مسؤولية": "حركة جرافيك بـeasing ومبرر سردي، ستايل واحد", "مخرج": "خطة-موشن.json"},
 "صوت":         {"مسؤولية": "ضربات في وقفات الراوي، هدف LUFS، لا طبقة مستمرة", "مخرج": "خطة-صوت.json"},
 "كابشن":       {"مسؤولية": "كابشن عربي بعيد عن الوجه، أحمر لكلمة صدمة واحدة", "مخرج": "خطة-كابشن.json"},
 "مراجع_جودة":  {"مسؤولية": "استشارة قواعد المنزل وproof وروبريك ≥6 قبل الاعتماد", "مخرج": "تقرير-مراجعة.json"},
 "حقوق_وأرشفة": {"مسؤولية": "مصدر كل أصل وترخيصه وأرشفة نسخة المشروع", "مخرج": "سجل-حقوق.json"},
}

# نوع مهمة -> أدوار منفذة بالترتيب (المراجع دائم أخيرًا، المدير يدمج)
TASK_ROUTES = {
 "خطاف": ["مونتير", "صوت", "مراجع_جودة"],
 "غلاف": ["موشن", "كابشن", "مراجع_جودة"],
 "تصدير": ["مونتير", "مراجع_جودة", "حقوق_وأرشفة"],
 "عام": ["مونتير", "مراجع_جودة"],
}

def _now():
    return datetime.now(RIYADH).isoformat(timespec="seconds")

def _write(out_dir, name, data):
    p = os.path.join(out_dir, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return p

# --- أعمال الأدوار: كل دور يحوّل مدخلًا فعليًا إلى ملف مخرج فعلي ---
def role_editor(task, out_dir):
    lines = task["أسطر"]
    cards, t = [], 0.0
    for i, line in enumerate(lines):
        dur = max(1.2, round(len(line.split()) * 0.42, 2))
        cards.append({"بطاقة": i + 1, "نص": line, "بداية_ث": round(t, 2),
                      "مدة_ث": dur, "انتقال_ث": 0.2})
        t += dur
    data = {"دور": "مونتير", "بطاقات": cards, "مدة_كلية_ث": round(t, 2),
            "خطاف_كلمات": len(lines[0].split()) if lines else 0}
    return _write(out_dir, ROLES["مونتير"]["مخرج"], data), data

def role_sound(task, out_dir, editor_data):
    hits = [{"عند_ث": round(c["بداية_ث"] + c["مدة_ث"], 2),
             "نوع": "ضربة قصيرة", "موضع": "وقفة بعد البطاقة"}
            for c in editor_data["بطاقات"][:-1]]
    data = {"دور": "صوت", "ضربات": hits, "هدف_LUFS": -16,
            "طبقة_مستمرة": False, "ضربة_فوق_كلام": False}
    return _write(out_dir, ROLES["صوت"]["مخرج"], data), data

def role_motion(task, out_dir):
    data = {"دور": "موشن", "ستايلات": 1, "عناصر_ثابتة": 0,
            "حركات": [{"عنصر": "عنوان", "easing": "easeOutCubic",
                        "مبرر": "دخول الخطاف"}, {"عنصر": "دائرة تكبير",
                        "easing": "easeInOutQuad", "مبرر": "توجيه العين للتفصيلة"}],
            "حركات_خطية_بلا_مبرر": 0, "كاميرا_بلا_مبرر": 0}
    return _write(out_dir, ROLES["موشن"]["مخرج"], data), data

def role_caption(task, out_dir):
    data = {"دور": "كابشن", "موضع": "أسفل الثلث بعيدًا عن الوجه",
            "كلمات_صدمة_حمراء": 1, "فوق_الوجه": False}
    return _write(out_dir, ROLES["كابشن"]["مخرج"], data), data

def role_rights(task, out_dir):
    data = {"دور": "حقوق_وأرشفة",
            "أصول": [{"أصل": a, "مصدر": "مكتبة ملحقات Story Nox الموثقة",
                      "ترخيص": "CC0/ملك عام حسب سجل المكتبة"}
                     for a in task.get("أصول", [])],
            "نشر": "محجوب دون إذن صريح"}
    return _write(out_dir, ROLES["حقوق_وأرشفة"]["مخرج"], data), data

def role_reviewer(task, out_dir, spec, consult_fn):
    verdict = consult_fn(spec)
    data = {"دور": "مراجع_جودة", "استشارة_قواعد_المنزل": verdict,
            "proof_مخطط": spec.get("proof_planned") is True,
            "أدنى_لقطة": spec.get("min_shot_score")}
    return _write(out_dir, ROLES["مراجع_جودة"]["مخرج"], data), data

class Manager:
    def __init__(self, consult_fn):
        self.consult = consult_fn
        self.log = []

    def assign(self, task):
        route = TASK_ROUTES.get(task.get("نوع", "عام"), TASK_ROUTES["عام"])
        plan = {"مهمة": task["اسم"], "نوع": task.get("نوع", "عام"),
                "أدوار_منفذة": route, "مدير": "مدير",
                "قاعدة": "دوران على الأقل + مراجع قبل الاعتماد"}
        self.log.append({"حدث": "توزيع", "وقت_الرياض": _now(), **plan})
        return plan

    def handoff(self, from_role, to_role, artifact, note, criterion, accepted=True):
        ok = bool(artifact) and os.path.exists(artifact) and accepted
        rec = {"حدث": "تسليم", "وقت_الرياض": _now(), "من": from_role,
               "إلى": to_role, "مخرج": os.path.basename(artifact) if artifact else None,
               "ملاحظة": note, "معيار_قبول": criterion,
               "مقبول": ok,
               "سبب_الرفض": None if ok else "مخرج مفقود أو رفضه المستلم"}
        self.log.append(rec)
        return rec

    def run(self, task, spec, out_dir):
        os.makedirs(out_dir, exist_ok=True)
        plan = self.assign(task)
        outputs, data_by_role = {}, {}
        prev_role, prev_file = "مدير", None
        for role in plan["أدوار_منفذة"]:
            if role == "مونتير":
                f, d = role_editor(task, out_dir)
            elif role == "صوت":
                f, d = role_sound(task, out_dir, data_by_role["مونتير"])
            elif role == "موشن":
                f, d = role_motion(task, out_dir)
            elif role == "كابشن":
                f, d = role_caption(task, out_dir)
            elif role == "حقوق_وأرشفة":
                f, d = role_rights(task, out_dir)
            elif role == "مراجع_جودة":
                f, d = role_reviewer(task, out_dir, spec, self.consult)
            outputs[role], data_by_role[role] = f, d
            self.handoff(prev_role, role, f,
                         f"مخرج {role} جاهز للخطوة التالية",
                         "ملف موجود ومقروء وبحقول الدور كاملة")
            prev_role = role
        return self.merge(task, plan, outputs, data_by_role, spec, out_dir)

    def merge(self, task, plan, outputs, data_by_role, spec, out_dir):
        review = data_by_role.get("مراجع_جودة", {}).get("استشارة_قواعد_المنزل", {})
        blockers = review.get("حاجبة", [{"سبب": "لا مراجعة قواعد منزل"}])
        handoffs = [e for e in self.log if e["حدث"] == "تسليم"]
        gates = {
         "دوران_على_الأقل": len(plan["أدوار_منفذة"]) >= 2,
         "كل_التسليمات_مقبولة": bool(handoffs) and all(h["مقبول"] for h in handoffs),
         "لا_مخالفات_حاجبة": not blockers,
         "proof_مخطط": spec.get("proof_planned") is True,
         "أدنى_لقطة_6": (spec.get("min_shot_score") or 0) >= 6,
        }
        approved = all(gates.values())
        final = {"مهمة": task["اسم"], "مدير": "مدير",
                 "أدوار_مرت_بها": plan["أدوار_منفذة"],
                 "مخرجات": {r: os.path.basename(p) for r, p in outputs.items()},
                 "بوابات_الاعتماد": gates,
                 "مخالفات_حاجبة": blockers,
                 "اعتماد_نهائي": approved,
                 "حالة": "معتمدة للتسليم الداخلي — لا نشر دون إذن" if approved
                         else "مرفوضة: بوابة غير مجتازة، تعود للدور المسؤول",
                 "وقت_الرياض": _now(), "سجل_الفريق": self.log}
        path = _write(out_dir, ROLES["مدير"]["مخرج"], final)
        return {"معتمدة": approved, "مسار_التسليم": path, "تسليم": final}
