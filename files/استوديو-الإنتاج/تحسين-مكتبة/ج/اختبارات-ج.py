#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ج: بوابات 09-11 والميتا — كلها على ملفات مؤقتة لا تلوث السجلات."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import senior_motion as sm, house_rules as hr, team, meta

n = 0
def ok(cond, msg):
    global n; assert cond, msg; n += 1; print("✓", msg)

# 09 easing
ok(len(sm.EASING) >= 14, f"مكتبة easing {len(sm.EASING)} منحنى")
ok("linear" not in sm.DEFAULT_EASING.values(), "لا افتراضي خطي لأي استخدام")
try:
    sm.get_easing("linear"); ok(False, "linear بلا مبرر يجب أن يُرفض")
except ValueError: ok(True, "linear بلا مبرر مرفوض")
f, _ = sm.get_easing("linear", justification="حركة ميكانيكية مقصودة لمؤشر")
ok(f(0.5) == 0.5, "linear بمبرر صريح مسموح")
for name, fn in sm.EASING.items():
    assert abs(fn(0)) < 0.01 and abs(fn(1) - 1) < 0.01, name
ok(True, "كل المنحنيات تبدأ 0 وتنتهي 1")
ok(sm.get_easing(use="camera_push")[1] == "ease_inout_sine", "افتراضي دفع الكاميرا sine")

# 09 كاميرا مبررة
ok(sm.validate_camera_move({"kind": "push_in", "motive": "تصعيد",
   "easing": "ease_inout_sine", "amplitude": .12, "duration_s": 2.6}) == [],
   "حركة مبررة سليمة تمر")
ok(sm.validate_camera_move({"kind": "push_in", "motive": None,
   "easing": "linear", "amplitude": .5, "duration_s": .2}) != [],
   "حركة بلا مبرر وخطية وسعة مفرطة تُرفض")
ok(sm.validate_camera_move({"kind": "static", "motive": "ثبات_مقصود",
   "easing": "ease_out_cubic", "amplitude": 0, "duration_s": 2}) == [],
   "ثبات مقصود للترقب مسموح")

# 09 استمرارية + روبريك
bad = sm.continuity_check([
    {"name": "أ", "screen_dir": "يمين", "light_dir": "يمين", "style": "داكن",
     "shock_words": 2, "exit_velocity": .9},
    {"name": "ب", "screen_dir": "يسار", "light_dir": "يسار", "style": "فاتح",
     "shock_words": 1, "entry_velocity": .1}])
ok(not bad["ناجح"] and len(bad["مشاكل"]) >= 4, f"استمرارية مكسورة تُكشف ({len(bad['مشاكل'])} مشاكل)")
weak = {"تكوين": 7, "حركة_وكاميرا": 3, "استمرارية": 3, "نص_وقراءة": 7,
        "صوت_ومزامنة": 6, "وحدة_ستايل": 7}
card = sm.evaluate_shot("ضعيفة", weak)
ok(card["درجة_من_10"] < 6 and card["حكم"] == "إعادة", f"لقطة {card['درجة_من_10']}/10 → إعادة")
strong = dict.fromkeys(sm.RUBRIC, 8)
ok(sm.evaluate_shots([{"name": "قوية", "scores": strong}])["قابل_للاعتماد"],
   "لقطة 8/10 قابلة للاعتماد")
try:
    sm.evaluate_shot("ناقصة", {"تكوين": 9}); ok(False, "روبريك جزئي يجب أن يُرفض")
except ValueError: ok(True, "روبريك جزئي مرفوض")

with tempfile.TemporaryDirectory() as td:
    # 10 قواعد منزل: استشارة + تحديث بلا تكرار + الأصل لا يُمس
    led = os.path.join(td, "قواعد.json")
    if os.path.exists(hr.ORIGINAL):
        with open(hr.ORIGINAL, encoding="utf-8") as _f2_file:
            before = _f2_file.read()
    else:
        before = None
    c = hr.consult({"types": ["موشن"], "shock_words": 3, "linear_unjustified": 2}, path=led)
    ok(not c["مسموح_بالبدء"] and len(c["مخالفات"]) == 2, "استشارة تحجب مخالفتين")
    c2 = hr.consult({"types": ["موشن"], "shock_words": 1}, path=led)
    ok(c2["مسموح_بالبدء"], "مشروع نظيف مسموح")
    u1 = hr.update_after_export("أ.mp4", lesson="درس جديد للاختبار", path=led)
    u2 = hr.update_after_export("ب.mp4", lesson="درس جديد للاختبار", path=led)
    ok(u1["منجزة"] == 1 and u2["منجزة"] == 2, "عدّاد ما بعد التصدير يزيد")
    ok(u2["إدخال"]["مكرر"] and u2["قواعد_الآن"] == u1["قواعد_الآن"],
       "نفس الدرس لا يُضاف قاعدة مكررة")
    if before is not None:
        with open(hr.ORIGINAL, encoding="utf-8") as _f2_file:
            ok(_f2_file.read() == before, "قواعد-متعلمة.json الأصل لم يُعدَّل")

    # ميتا: تصعيد عند التكرار
    log = os.path.join(td, "ميتا.json")
    meta.review_task("م1", weakness="ضعف س", fix_applied="أُصلح", path=log)
    r2 = meta.review_task("م2", weakness="ضعف س", fix_proposed="قاعدة", path=log)
    ok(r2["إدخال"]["تصعيد_لقاعدة_منزل"], "ضعف مكرر يتصعّد لقاعدة منزل")
    try:
        meta.review_task("م3", weakness="بلا إصلاح", path=log); ok(False, "بلا إصلاح يجب أن يُرفض")
    except ValueError: ok(True, "مراجعة ميتا بلا إصلاح مرفوضة")

# 11 فريق
mgr = team.Manager()
t = mgr.assign("مهمة", "موشن كاميرا وانتقال مع كابشن")
ok(len(t["أدوار"]) >= 2 and "مراجعة_proof" in t["أدوار"], f"توزيع بدورين+ ومراجع: {t['أدوار']}")
a = mgr.approve_final("مهمة", "pass", 8)
ok(not a["اعتماد"], "اعتماد محجوب بلا تسليم فعلي بين دورين")
mgr.handoff("مهمة", "موشن_كاميرا", "مراجعة_proof", "x.mp4")
ok(mgr.approve_final("مهمة", "pass", 8)["اعتماد"], "اعتماد بعد تسليم وproof ولقطات ≥6")
ok(not mgr.approve_final("مهمة", "pass", 5.5)["اعتماد"], "لقطة تحت 6 تحجب الاعتماد")
ok(team.Manager.propose_missing_role("فحص ترخيص وأرشفة")["دور_مقترح"] == "حقوق_وأرشفة",
   "دور مفقود يُقترح عند مهمة حقوق/أرشفة")
ok(team.standing_missing_role()["playbook"], "دور مفقود دائم مقترح بـplaybook")

print(f"\nالكل ناجح: {n} فحصًا")
