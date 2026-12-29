#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid الرابع والعشرين
(اتفاق جنس عن بُعد فوق الثالث والعشرين: صفة متفقة
الجنس مفصولة عن قيمة المكان بمادة مطابقة).
جمل مكشوفة فقط، لا بيانات بوابة، مع قياس قبل/بعد على
نفس الجمل: الثالث والعشرون مقابل الرابع والعشرين.
تشغيل: python3 اختبارات-مرشح-hybrid-الرابع-والعشرون.py"""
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


prev = _load("twenty_fourth_tests_prev",
             "مرشح-hybrid-الثالث-والعشرون.py")
cand = _load("twenty_fourth_tests",
             "مرشح-hybrid-الرابع-والعشرون.py")

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# فئة مفصولة (مكشوفة): سلبية شديدة لا تُقترح
DISTANT_NEG = [
    ("مفصولة في آخر القرية",
     "وصلت لمصنع في آخر القرية متهدم",
     "وصلت لمدرسة في آخر القرية متهدمة"),
    ("مفصولة عند الطريق",
     "رجعت لمخزن عند الطريق قديم",
     "رجعت لورشة عند الطريق قديمة"),
    ("ملكية مفصولة", "رجعت لبيتي في آخر الحارة قديم",
     "رجعت لشقتي في آخر الحارة قديمة"),
    ("صفتان إحداهما مفصولة",
     "وصلت لمصنع كبير في القرية متهدم",
     "وصلت لمدرسة كبيرة في القرية متهدمة"),
    ("ذيل مطابق", "مررت بمخزن ورا السوق متهدم بالليل",
     "مررت بورشة ورا السوق متهدمة بالليل"),
    ("عكس مؤنث مذكر",
     "وصلت لمدرسة في آخر القرية متهدمة",
     "وصلت لمصنع في آخر القرية متهدم"),
    ("معرفة مفصولة",
     "دخلت المصنع في آخر القرية المتهدم",
     "دخلت المدرسة في آخر القرية المتهدمة"),
    ("رأس مكاني باب",
     "وقفت عند باب مصنع في القرية متهدم",
     "وقفت عند باب مدرسة في القرية متهدمة"),
]
for name, a, b in DISTANT_NEG:
    r = cand.pair_similarity_twenty_fourth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("twenty_fourth_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
POS = [
    ("سكن عام مفصول", "رجعت لبيت في آخر القرية متهدم",
     "رجعت لدار في آخر القرية متهدمة"),
    ("مسجد/جامع مرادف",
     "وصلت المسجد في آخر القرية قبل الفجر",
     "وصلت الجامع في آخر القرية قبل الفجر"),
    ("تصحيح مو X مفصول",
     "دخلت الورشة في آخر القرية متهدمة",
     "لا دخلت المخزن في آخر القرية متهدم مو الورشة"),
    ("ضمير فيه/فيها", "دخلت مصنع شفت فيه رجل طويل",
     "دخلت مدرسة شفت فيها رجل طويلة"),
    ("قيمة واحدة وحال",
     "رجعت للبيت في الليل ماشيا بسرعة",
     "رجعت للبيت في الليل ماشية بسرعة"),
    ("حيوان بلا إطار", "شفت حصان عند البئر طويل",
     "شفت فرس عند البئر طويلة"),
    ("اسم علم معي", "كان معي ناصر عند باب الضيعة",
     "كان معي فهد عند باب الضيعة"),
    ("حال ب بسرعة/بهدوء", "مشيت بسرعة نحو مدخل النفق",
     "مشيت بهدوء نحو مدخل النفق"),
    ("محاولة ناقصة حقيقية", "فتحت الباب وشفت",
     "فتحت الباب وشفت ظلا واقفا"),
    ("مرادف فعل", "سكرت باب المخزن ورقدت",
     "أغلقت بوابة المخزن ونمت"),
]
for name, a, b in POS:
    r = cand.pair_similarity_twenty_fourth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("twenty_fourth_guard"), r["score"])

# حراس القائمة لا تنكسر
GUARDED = [
    ("خانة مجاورة ثالث وعشرون", "وصلت لمصنع متهدم",
     "وصلت لمدرسة متهدمة"),
    ("جمع غير عاقل مجاور", "مررت بالبيوت القديمة",
     "مررت بالشقق القديمة"),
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
    r = cand.pair_similarity_twenty_fourth(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])


# قياس قبل/بعد مكشوف على نفس الجمل
def _metrics(fn):
    fp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in DISTANT_NEG + GUARDED)
    tp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in POS)
    return {"tp": tp, "fp": fp,
            "pos_n": len(POS),
            "neg_n": len(DISTANT_NEG) + len(GUARDED)}


before = _metrics(prev.pair_similarity_twenty_third)
after = _metrics(cand.pair_similarity_twenty_fourth)
chk("مكشوفة: FP تنزل ولا TP ينكسر",
    after["fp"] < before["fp"]
    and after["tp"] == before["tp"],
    {"before_twenty_third": before,
     "after_twenty_fourth": after})

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks),
     "disclosed_before_twenty_third": before,
     "disclosed_after_twenty_fourth": after,
     "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
