#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid العشرين (امتناع تقديم
إدراكي فوق التاسع عشر: حشو بفعل إدراك مصرّف). جمل
مكشوفة فقط، لا بيانات بوابة.
تشغيل: python3 اختبارات-مرشح-hybrid-العشرون.py"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "twentieth_tests", os.path.join(
        HERE, "مرشح-hybrid-العشرون.py"))
cand = importlib.util.module_from_spec(spec)
sys.modules["twentieth_tests"] = cand
spec.loader.exec_module(cand)

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# حشو تقديم إدراكي (مكشوفة)
for name, a, b in [
        ("حشو شفت قطا واقفا",
         "وقفت عند الباب", "شفت قطا واقفا عند الباب"),
        ("حشو لمحت بطة جالسة",
         "جلست عند الساقية",
         "لمحت بطة بيضاء جالسة عند الساقية"),
        ("حشو بلا مسند وضعية",
         "وقفت عند الباب", "شفت قط عند الباب"),
        ("حشو سمعت صوت خطوات",
         "وقفت عند باب المخزن",
         "سمعت صوت خطوات عند باب المخزن")]:
    r = cand.pair_similarity_twentieth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("twentieth_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
for name, a, b in [
        ("إدراكان نفس المرجع", "شفت قطا أسود عند الباب",
         "لمحت قطا أسود عند الباب"),
        ("مرجع مذكور", "شفت قط عند الباب",
         "شفت قط واقف عند الباب"),
        ("مسند مضارع", "وقفت على سطح الدار أطالع الوادي",
         "وقفت على سطح الدار أنظر الوادي"),
        ("تصحيح مو X", "سمعت صوت بطة عند الماء",
         "لا سمعت صوت إوزة عند الماء مو بطة"),
        ("اسم علم معي", "كان معي ناصر عند باب الضيعة",
         "كان معي فهد عند باب الضيعة")]:
    r = cand.pair_similarity_twentieth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("twentieth_guard"), r["score"])

# حراس القائمة لا تنكسر
for name, a, b in [
        ("تحوّل موضوع", "وقفت عند رصيف المحطة",
         "نيص صغير واقف عند رصيف المحطة"),
        ("مرجع عارٍ", "لقيت سنجاب صغير عند فتحة المخزن",
         "لقيت قنفذ صغير عند فتحة المخزن"),
        ("حيوان إدراكي", "شفت بطة رمادية عند الساقية",
         "شفت بجعة رمادية عند الساقية"),
        ("قرابة", "ناديت ابن عمي من عند السوق",
         "ناديت ابن خالي من عند السوق"),
        ("لون", "كان لون باب المخزن أخضر",
         "كان لون باب المخزن أصفر"),
        ("كشف مو X", "كنت أظنها بطة عند البئر",
         "طلعت بجعة عند البئر مو بطة")]:
    r = cand.pair_similarity_twentieth(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks), "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
