#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid الثالث والعشرين
(اتفاق جنس صرفي فوق الثاني والعشرين: صفة غير معجمية
وقيمة مكان بضمير ملكية وجمع غير عاقل).
جمل مكشوفة فقط، لا بيانات بوابة، مع قياس قبل/بعد على
نفس الجمل: الثاني والعشرون مقابل الثالث والعشرين.
تشغيل: python3 اختبارات-مرشح-hybrid-الثالث-والعشرون.py"""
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


prev = _load("twenty_third_tests_prev",
             "مرشح-hybrid-الثاني-والعشرون.py")
cand = _load("twenty_third_tests",
             "مرشح-hybrid-الثالث-والعشرون.py")

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# فئة صرفية (مكشوفة): سلبية شديدة لا تُقترح
MORPH_NEG = [
    ("صفة غير معجمية متهدم/متهدمة",
     "وصلت لمصنع متهدم", "وصلت لمدرسة متهدمة"),
    ("ملكية بيتي/شقتي", "رجعت لبيتي القديم",
     "رجعت لشقتي القديمة"),
    ("جمع بيوت/شقق", "مررت بالبيوت القديمة",
     "مررت بالشقق القديمة"),
    ("ملكية مصنعي/مدرستي", "رحت لمصنعي المتهدم",
     "رحت لمدرستي المتهدمة"),
    ("ب ملكية ببيتي/بشقتي", "سكنت ببيتي القديم",
     "سكنت بشقتي القديمة"),
    ("معرفة غير معجمية", "دخلت المصنع المتهدم",
     "دخلت المدرسة المتهدمة"),
    ("عكس مؤنث مذكر", "وصلت لمدرسة متهدمة",
     "وصلت لمصنع متهدم"),
    ("ذيل مرة", "رجعت لمخزن متهدم",
     "رجعت لورشة متهدمة مرة"),
]
for name, a, b in MORPH_NEG:
    r = cand.pair_similarity_twenty_third(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("twenty_third_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
POS = [
    ("سكن عام غير معجمية", "رجعت لبيت متهدم",
     "رجعت لدار متهدمة"),
    ("سكن عام جمع", "مررت بالبيوت القديمة",
     "مررت بالمنازل القديمة"),
    ("مسجد/جامع مرادف", "وصلت المسجد قبل الفجر",
     "وصلت الجامع قبل الفجر"),
    ("تصحيح مو X مكان", "دخلت الورشة قبل الليل",
     "لا دخلت المزرعة مو الورشة"),
    ("اسم علم معي", "كان معي ناصر عند باب الضيعة",
     "كان معي فهد عند باب الضيعة"),
    ("حال ب بسرعة/بهدوء", "مشيت بسرعة نحو مدخل النفق",
     "مشيت بهدوء نحو مدخل النفق"),
    ("محاولة ناقصة حقيقية", "فتحت الباب وشفت",
     "فتحت الباب وشفت ظلا واقفا"),
    ("بادئة مكان ناقصة", "رجعت لمخيم",
     "رجعت لمخيم قديم"),
    ("مرادف فعل", "سكرت باب المخزن ورقدت",
     "أغلقت بوابة المخزن ونمت"),
]
for name, a, b in POS:
    r = cand.pair_similarity_twenty_third(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("twenty_third_guard"), r["score"])

# حراس القائمة لا تنكسر
GUARDED = [
    ("خانة معجمية ثانٍ وعشرون", "وصلت لمصنع مهجور",
     "وصلت لمدرسة مهجورة"),
    ("حشو إدراكي", "وقفت عند الباب",
     "شفت قطا واقفا عند الباب"),
    ("حيوان بطة/بجعة", "شفت بطة رمادية عند الساقية",
     "شفت بجعة رمادية عند الساقية"),
    ("قرابة ابن عمي/خالي", "ناديت ابن عمي من عند السوق",
     "ناديت ابن خالي من عند السوق"),
    ("كشف مو X", "كنت أظنها بطة عند البئر",
     "طلعت بجعة عند البئر مو بطة"),
]
for name, a, b in GUARDED:
    r = cand.pair_similarity_twenty_third(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])


# قياس قبل/بعد مكشوف على نفس الجمل
def _metrics(fn):
    fp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in MORPH_NEG + GUARDED)
    tp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in POS)
    return {"tp": tp, "fp": fp,
            "pos_n": len(POS),
            "neg_n": len(MORPH_NEG) + len(GUARDED)}


before = _metrics(prev.pair_similarity_twenty_second)
after = _metrics(cand.pair_similarity_twenty_third)
chk("مكشوفة: FP تنزل ولا TP ينكسر",
    after["fp"] < before["fp"]
    and after["tp"] == before["tp"],
    {"before_twenty_second": before,
     "after_twenty_third": after})

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks),
     "disclosed_before_twenty_second": before,
     "disclosed_after_twenty_third": after,
     "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
