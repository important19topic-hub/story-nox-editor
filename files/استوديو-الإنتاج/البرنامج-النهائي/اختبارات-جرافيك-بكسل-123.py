#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات GRAPHICS123: بكسل عنوان/بطاقة + قواعد مهارات + تصدير opt-in."""
import importlib.util, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "graphics123", os.path.join(HERE, "جرافيك-بكسل-123.py"))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)

CLEAN = {"title": {"text": "تسعة طلاب ولا واحد رجع", "shock_word": "رجع",
                   "fg": "#FFFFFF", "bg": "#0B0B10"},
         "styles": ["story-nox-vertical-horror-9x16-v1"],
         "hierarchy_ratio": 2.0, "safe_margin_ratio": 0.06,
         "focal_elements_per_card": 1, "easings": ["expo-out"],
         "transitions": [{"type": "whip", "duration_s": 0.45}],
         "duration_s": 60, "cards": [{}] * 4, "audio": {}, "broll": {},
         "effects": {}}

def main():
    checks = []
    def ck(name, cond):
        checks.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)
    with tempfile.TemporaryDirectory() as td:
        t = M.render_title_card("تسعة طلاب ولا واحد رجع", "رجع",
                                out_png=os.path.join(td, "t.png"))
        ck("عنوان RTL يرندر بلا مشاكل", t["problems"] == [])
        ck("أول كلمة أقصى اليمين وآخرها أقصى اليسار",
           t["slots_rtl"][0]["x0"] > t["slots_rtl"][-1]["x0"])
        ck("أحمر داخل خانة كلمة الصدمة فقط",
           t["red_only_shock_slot"] and t["metrics"]["red_pixels"] >= 50)
        ck("لا شريط تقدم بكسلًا", not t["metrics"]["progress_bar_detected"])
        ck("ملف PNG فعلي", os.path.getsize(os.path.join(td, "t.png")) > 1000)
        t2 = M.render_title_card("لا تفتح الباب", None)
        ck("بلا صدمة صفر أحمر", t2["metrics"]["red_pixels"] == 0
           and t2["problems"] == [])
        bad = M.render_title_card("كلمة " * 9, None, y_ratio=0.02)
        ck("عنوان طويل وموضع علوي مرفوض", len(bad["problems"]) >= 2)
        c = M.render_scene_card("قطع الخيمة بسكين في الليل", keyword="سكين",
                                out_png=os.path.join(td, "c.png"))
        ck("بطاقة استعارة خيمة بلا مشاكل",
           c["problems"] == [] and "خيمة" in c["metaphor"])
        c2 = M.render_scene_card("لا تفتح الباب في الظلام")
        ck("بطاقة باب", "باب" in c2["metaphor"] and c2["problems"] == [])
    a = M.audit_skill_rules(CLEAN)
    ck("قواعد مهارات: خطة نظيفة 12/12", a["passed"] == 12 and not a["failed"])
    ck("صفر تثبيت/تشغيل مهارات", a["installed"] == 0 and a["executed"] == 0)
    h = M.heldout()
    ck("بوابة محتجزة بذور M كشف 12/12",
       h["detected"] == 12 and h["clean_plan_passes"])
    e0 = M.export_overlay_spec(CLEAN)
    ck("تصدير بلا opt-in لا يشتغل", e0["candidate_ran"] is False
       and e0["applied"] is False)
    e1 = M.export_overlay_spec(CLEAN, opt_in=True, human_approval=False)
    ck("opt-in بلا اعتماد لا يشتغل", e1["candidate_ran"] is False)
    e2 = M.export_overlay_spec(CLEAN, opt_in=True, human_approval=True)
    ck("opt-in+اعتماد ينتج مواصفة مبصومة بلا تطبيق/نشر",
       e2["candidate_ran"] and not e2["applied"] and not e2["published"]
       and len(e2["export_spec"]["fingerprint"]) == 64)
    dirty = {**CLEAN, "styles": ["a", "b"]}
    e3 = M.export_overlay_spec(dirty, opt_in=True, human_approval=True)
    ck("خطة مخالفة تُرفض رغم opt-in", e3["candidate_ran"]
       and "one-style" in e3["failed_rules"])
    m = M.measure_tool_control()
    ck("قياس تحكم جرافيك: الكل تحسن بتمرين موسوم",
       m["all_improved"] and len(m["agents"]) == 5
       and m["official_grades_unchanged"] and m["level"] == "L1")
    # أمر القانوني
    r = subprocess.run([sys.executable, os.path.join(HERE, "برنامج.py"),
                        "جرافيك-بكسل", "heldout", "{}"],
                       capture_output=True, text=True, timeout=120)
    ok = r.returncode == 0 and json.loads(r.stdout)["result"]["detected"] == 12
    ck("أمر جرافيك-بكسل في برنامج.py القانوني", ok)
    passed = sum(1 for _, c in checks if c)
    print(f"GRAPHICS123: {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
