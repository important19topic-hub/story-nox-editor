#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid الخامس والعشرين
(اتفاق جنس غير قياسي أفعل/فعلاء وفعلى فوق الرابع
والعشرين: صفة متفقة الجنس لا تنقلب بـة).
جمل مكشوفة فقط، لا بيانات بوابة، مع قياس قبل/بعد على
نفس الجمل: الرابع والعشرون مقابل الخامس والعشرين.
تشغيل: python3 اختبارات-مرشح-hybrid-الخامس-والعشرون.py"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


prev = _load("twenty_fifth_tests_prev",
             "مرشح-hybrid-الرابع-والعشرون.py")
cand = _load("twenty_fifth_tests",
             "مرشح-hybrid-الخامس-والعشرون.py")

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# فئة غير قياسية (مكشوفة): سلبية شديدة لا تُقترح
IRREG_NEG = [
    ("أبيض/بيضاء مجاورة",
     "وصلت لمصنع أبيض", "وصلت لمدرسة بيضاء"),
    ("أبيض/بيضاء مفصولة",
     "وصلت لمصنع في آخر القرية أبيض",
     "وصلت لمدرسة في آخر القرية بيضاء"),
    ("أسود/سوداء مفصولة",
     "رجعت لمخزن ورا السوق أسود",
     "رجعت لورشة ورا السوق سوداء"),
    ("أخضر/خضراء مجاورة",
     "وصلت لمعمل أخضر", "وصلت لمكتبة خضراء"),
    ("معرفة الأزرق/الزرقاء",
     "دخلت المصنع الأزرق", "دخلت المدرسة الزرقاء"),
    ("ملكية أصفر/صفراء مفصولة",
     "رجعت لمخزني في الحارة أصفر",
     "رجعت لورشتي في الحارة صفراء"),
    ("مختلطة ة + غير قياسي",
     "وصلت لمصنع كبير في القرية أبيض",
     "وصلت لمدرسة كبيرة في القرية بيضاء"),
    ("عكس مؤنث مذكر مفصول",
     "وصلت لمدرسة في آخر القرية بيضاء",
     "وصلت لمصنع في آخر القرية أبيض"),
]
for name, a, b in IRREG_NEG:
    r = cand.pair_similarity_twenty_fifth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("twenty_fifth_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
POS = [
    ("سكن عام أبيض/بيضاء",
     "رجعت لبيت أبيض", "رجعت لدار بيضاء"),
    ("سكن عام أسود/سوداء",
     "رجعت لبيت أسود", "رجعت لدار سوداء"),
    ("تصحيح لون مو X",
     "شفت مصنع أبيض", "لا شفت مصنع أسود مو أبيض"),
    ("ضمير فيه/فيها مع لون",
     "دخلت مصنع شفت فيه باب أبيض",
     "دخلت مدرسة شفت فيها باب بيضاء"),
    ("مرادف مسجد/جامع",
     "وصلت المسجد في آخر القرية قبل الفجر",
     "وصلت الجامع في آخر القرية قبل الفجر"),
    ("قيمة واحدة وحال",
     "رجعت للبيت في الليل ماشيا بسرعة",
     "رجعت للبيت في الليل ماشية بسرعة"),
    ("اسم علم معي",
     "كان معي ناصر عند باب الضيعة",
     "كان معي فهد عند باب الضيعة"),
    ("حال ب بسرعة/بهدوء",
     "مشيت بسرعة نحو مدخل النفق",
     "مشيت بهدوء نحو مدخل النفق"),
    ("محاولة ناقصة حقيقية",
     "فتحت الباب وشفت", "فتحت الباب وشفت ظلا واقفا"),
    ("مرادف فعل",
     "سكرت باب المخزن ورقدت",
     "أغلقت بوابة المخزن ونمت"),
]
for name, a, b in POS:
    r = cand.pair_similarity_twenty_fifth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("twenty_fifth_guard"), r["score"])

# حراس القائمة لا تنكسر
GUARDED = [
    ("خانة مجاورة بـة", "وصلت لمصنع متهدم",
     "وصلت لمدرسة متهدمة"),
    ("خانة مفصولة بـة",
     "وصلت لمصنع في آخر القرية متهدم",
     "وصلت لمدرسة في آخر القرية متهدمة"),
    ("جمع غير عاقل مجاور", "مررت بالبيوت القديمة",
     "مررت بالشقق القديمة"),
    ("حشو إدراكي", "وقفت عند الباب",
     "شفت قطا واقفا عند الباب"),
    ("حيوان بطة/بجعة", "شفت بطة رمادية عند الساقية",
     "شفت بجعة رمادية عند الساقية"),
    ("كشف مو X", "كنت أظنها بطة عند البئر",
     "طلعت بجعة عند البئر مو بطة"),
]
for name, a, b in GUARDED:
    r = cand.pair_similarity_twenty_fifth(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])


# قياس قبل/بعد مكشوف على نفس الجمل
def _metrics(fn):
    fp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in IRREG_NEG + GUARDED)
    tp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in POS)
    return {"tp": tp, "fp": fp,
            "pos_n": len(POS),
            "neg_n": len(IRREG_NEG) + len(GUARDED)}


before = _metrics(prev.pair_similarity_twenty_fourth)
after = _metrics(cand.pair_similarity_twenty_fifth)
chk("مكشوفة: FP تنزل ولا TP ينكسر",
    after["fp"] < before["fp"]
    and after["tp"] == before["tp"],
    {"before_twenty_fourth": before,
     "after_twenty_fifth": after})

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks),
     "disclosed_before_twenty_fourth": before,
     "disclosed_after_twenty_fifth": after,
     "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
