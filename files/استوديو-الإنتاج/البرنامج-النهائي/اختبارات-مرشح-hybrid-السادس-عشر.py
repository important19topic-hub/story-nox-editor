#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid السادس عشر (امتناع مرجع
مجهول-مجهول فوق حيوان-لاحق). جمل مكشوفة فقط، لا بيانات
بوابة. تشغيل: python3 اختبارات-مرشح-hybrid-السادس-عشر.py"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "sixteenth_tests", os.path.join(
        HERE, "مرشح-hybrid-السادس-عشر.py"))
cand = importlib.util.module_from_spec(spec)
sys.modules["sixteenth_tests"] = cand
spec.loader.exec_module(cand)

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# مجهول-مجهول بأطر مرجع مختلفة (مكشوفة)
for name, a, b in [
        ("إدراك+تنوين", "لمحت ضبعا صغيرا عند الصخور",
         "لمحت وعلا صغيرا عند الصخور"),
        ("صوت+مجهول", "سمعت صوت بومة عند النخلة",
         "سمعت صوت قمري عند النخلة"),
        ("معرّف", "رفعت المجداف فوق سطح القارب",
         "رفعت الشراع فوق سطح القارب"),
        ("مع+اسم", "مشيت مع سالم نحو السوق القديم",
         "مشيت مع خالد نحو السوق القديم")]:
    r = cand.pair_similarity_sixteenth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50, r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
for name, a, b in [
        ("مرادف مدمج معرّف", "علقت المصباح فوق باب المخزن",
         "علقت الفانوس فوق باب المخزن"),
        ("صفة اتفاق تنوين", "سمعت صوتا بعيدا ورا السور",
         "سمعت صوتا قريبا ورا السور"),
        ("فعل أوسط بلا إطار", "وقفت عند السور أطالع الطريق",
         "وقفت عند السور أنظر الطريق"),
        ("طقس مرادف", "كان الجو ملبد فوق الوادي",
         "كان الجو غائم فوق الوادي")]:
    r = cand.pair_similarity_sixteenth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("sixteenth_guard"), r["score"])

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks), "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
