#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid الثامن عشر (امتناع تقدّم
سردي ثنائي المحتوى فوق السابع عشر: حشو قبل مرجع عارٍ).
جمل مكشوفة فقط، لا بيانات بوابة.
تشغيل: python3 اختبارات-مرشح-hybrid-الثامن-عشر.py"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "eighteenth_tests", os.path.join(
        HERE, "مرشح-hybrid-الثامن-عشر.py"))
cand = importlib.util.module_from_spec(spec)
sys.modules["eighteenth_tests"] = cand
spec.loader.exec_module(cand)

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# حشو/تمهيد مشهد قبل مرجع عارٍ جديد (مكشوفة)
for name, a, b in [
        ("حشو محطة أصل الفشل",
         "وقفت على رصيف المحطة أطالع السكة",
         "نيص صغير واقف عند رصيف المحطة"),
        ("حشو باب الحوش",
         "وقفت عند باب الحوش أطالع الطريق",
         "ظبي صغير واقف عند باب الحوش"),
        ("حشو حافة البئر",
         "وقفت على حافة البئر أطالع الماء",
         "غراب صغير واقف عند حافة البئر")]:
    r = cand.pair_similarity_eighteenth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("eighteenth_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
for name, a, b in [
        ("مسند مضارع", "وقفت على سطح الدار أطالع الوادي",
         "وقفت على سطح الدار أنظر الوادي"),
        ("إعادة طويلة عالية الاحتواء",
         "رجعت إلى البيت القديم بعد منتصف الليل وأنا تعبان",
         "رجعت إلى البيت القديم بعد منتصف الليل وأنا مرهق جدا"),
        ("تصحيح مو X", "سمعت صوت بطة عند الماء",
         "لا سمعت صوت إوزة عند الماء مو بطة"),
        ("اسم علم معي", "كان معي ناصر عند باب الضيعة",
         "كان معي فهد عند باب الضيعة")]:
    r = cand.pair_similarity_eighteenth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("eighteenth_guard"), r["score"])

# حراس القائمة لا تنكسر
for name, a, b in [
        ("مرجع عارٍ", "لقيت سنجاب صغير عند فتحة المخزن",
         "لقيت قنفذ صغير عند فتحة المخزن"),
        ("حيوان", "شفت بطة رمادية عند الساقية",
         "شفت بجعة رمادية عند الساقية"),
        ("كشف مو X", "كنت أظنها بطة عند البئر",
         "طلعت بجعة عند البئر مو بطة")]:
    r = cand.pair_similarity_eighteenth(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks), "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
