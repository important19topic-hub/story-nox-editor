#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid السابع عشر (امتناع مرجع
مجهول عارٍ فوق السادس عشر). جمل مكشوفة فقط، لا بيانات
بوابة. تشغيل: python3 اختبارات-مرشح-hybrid-السابع-عشر.py"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "seventeenth_tests", os.path.join(
        HERE, "مرشح-hybrid-السابع-عشر.py"))
cand = importlib.util.module_from_spec(spec)
sys.modules["seventeenth_tests"] = cand
spec.loader.exec_module(cand)

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# مرجع عارٍ بأطر مختلفة (مكشوفة)
for name, a, b in [
        ("مفعول بعد فعل غير إدراكي",
         "لقيت سنجاب صغير عند فتحة المخزن",
         "لقيت قنفذ صغير عند فتحة المخزن"),
        ("فاعل أول الجملة",
         "سنجاب صغير واقف عند باب الحوش",
         "قنفذ صغير واقف عند باب الحوش"),
        ("مضاف إليه عارٍ",
         "دخلت من باب قبو مظلم",
         "دخلت من باب سرداب مظلم"),
        ("اسم عارٍ بعد لبيت",
         "مشيت لبيت سالم بعد صلاة العشاء",
         "مشيت لبيت خالد بعد صلاة العشاء")]:
    r = cand.pair_similarity_seventeenth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("seventeenth_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
for name, a, b in [
        ("مسند مضارع", "وقفت عند السور أطالع الطريق",
         "وقفت عند السور أنظر الطريق"),
        ("خبر صفة بعد معرّف", "كان الصوت غريب ورا الجدار",
         "كان الصوت عجيب ورا الجدار"),
        ("اسم فاعل خبري", "كنت واقف عند باب الحوش",
         "كنت جالس عند باب الحوش"),
        ("طقس مرادف", "كان الجو ملبد فوق الوادي",
         "كان الجو غائم فوق الوادي")]:
    r = cand.pair_similarity_seventeenth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("seventeenth_guard"), r["score"])

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks), "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
