#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid التاسع عشر (امتناع تحوّل
موضوع وتقديم مرجع فوق الثامن عشر: حشو أحادي الفرق أو
عالي الاحتواء). جمل مكشوفة فقط، لا بيانات بوابة.
تشغيل: python3 اختبارات-مرشح-hybrid-التاسع-عشر.py"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "nineteenth_tests", os.path.join(
        HERE, "مرشح-hybrid-التاسع-عشر.py"))
cand = importlib.util.module_from_spec(spec)
sys.modules["nineteenth_tests"] = cand
spec.loader.exec_module(cand)

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# حشو أحادي الفرق/عالي الاحتواء قبل مرجع جديد (مكشوفة)
for name, a, b in [
        ("حشو قصير محتوًى كليًا",
         "وقفت عند رصيف المحطة",
         "نيص صغير واقف عند رصيف المحطة"),
        ("حشو عالي الاحتواء يطالع",
         "وقفت عند باب الحوش أطالع الطريق",
         "ظبي صغير واقف عند باب الحوش يطالع الطريق"),
        ("حشو جلست قبل جالسة",
         "جلست عند الساقية",
         "بطة بيضاء جالسة عند الساقية")]:
    r = cand.pair_similarity_nineteenth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("nineteenth_guard"), r["score"])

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
    r = cand.pair_similarity_nineteenth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("nineteenth_guard"), r["score"])

# حراس القائمة لا تنكسر
for name, a, b in [
        ("مرجع عارٍ", "لقيت سنجاب صغير عند فتحة المخزن",
         "لقيت قنفذ صغير عند فتحة المخزن"),
        ("حيوان", "شفت بطة رمادية عند الساقية",
         "شفت بجعة رمادية عند الساقية"),
        ("قرابة", "ناديت ابن عمي من عند السوق",
         "ناديت ابن خالي من عند السوق"),
        ("لون", "كان لون باب المخزن أخضر",
         "كان لون باب المخزن أصفر"),
        ("طقس", "كان جو الميناء ضبابي والهواء بارد",
         "كان جو الميناء مغبر والهواء حار"),
        ("كشف مو X", "كنت أظنها بطة عند البئر",
         "طلعت بجعة عند البئر مو بطة")]:
    r = cand.pair_similarity_nineteenth(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks), "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
