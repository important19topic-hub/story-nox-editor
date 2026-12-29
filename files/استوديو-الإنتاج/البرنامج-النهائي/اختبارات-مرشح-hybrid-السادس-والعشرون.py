#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid السادس والعشرين
(اتفاق جنس مفصول طويلًا 7-12 كلمة مطابقة فوق الخامس
والعشرين: حدّا 24/25 المعلنان «فصل أطول من 6»).
جمل مكشوفة فقط، لا بيانات بوابة، مع قياس قبل/بعد على
نفس الجمل: الخامس والعشرون مقابل السادس والعشرين.
تشغيل: python3 اختبارات-مرشح-hybrid-السادس-والعشرون.py"""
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


prev = _load("twenty_sixth_tests_prev",
             "مرشح-hybrid-الخامس-والعشرون.py")
cand = _load("twenty_sixth_tests",
             "مرشح-hybrid-السادس-والعشرون.py")

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# فئة فصل طويل (مكشوفة): سلبية شديدة لا تُقترح
LONG_NEG = [
    ("أبيض/بيضاء فصل7",
     "وصلت لمصنع في آخر القرية ورا السوق الكبير بالليل أبيض",
     "وصلت لمدرسة في آخر القرية ورا السوق الكبير بالليل بيضاء"),
    ("أبيض/بيضاء فصل10",
     "وصلت لمصنع في آخر القرية ورا السوق الكبير بالليل "
     "بعد العشاء أبيض",
     "وصلت لمدرسة في آخر القرية ورا السوق الكبير بالليل "
     "بعد العشاء بيضاء"),
    ("متهدم/متهدمة ة فصل7",
     "وصلت لمصنع في آخر القرية ورا السوق الكبير بالليل متهدم",
     "وصلت لمدرسة في آخر القرية ورا السوق الكبير بالليل متهدمة"),
    ("مختلطة كبير/كبيرة + أبيض/بيضاء فصل7",
     "وصلت لمصنع كبير في آخر القرية ورا السوق الكبير بالليل أبيض",
     "وصلت لمدرسة كبيرة في آخر القرية ورا السوق الكبير بالليل بيضاء"),
    ("عكس مؤنث مذكر فصل8",
     "رجعت لورشة ورا السوق في آخر الحي بالليل بعد العشاء سوداء",
     "رجعت لمخزن ورا السوق في آخر الحي بالليل بعد العشاء أسود"),
    ("معرفة الأزرق/الزرقاء فصل7",
     "دخلت المصنع في آخر القرية ورا السوق الكبير بالليل الأزرق",
     "دخلت المدرسة في آخر القرية ورا السوق الكبير بالليل الزرقاء"),
]
for name, a, b in LONG_NEG:
    r = cand.pair_similarity_twenty_sixth(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("twenty_sixth_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
POS = [
    ("سكن عام أبيض/بيضاء فصل7",
     "رجعت لبيت في آخر القرية ورا السوق الكبير بالليل أبيض",
     "رجعت لدار في آخر القرية ورا السوق الكبير بالليل بيضاء"),
    ("تصحيح لون مو X",
     "شفت مصنع أبيض", "لا شفت مصنع أسود مو أبيض"),
    ("ضمير فيه/فيها مع لون فصل طويل",
     "دخلت مصنع شفت فيه باب في آخر الحي بالليل أبيض",
     "دخلت مدرسة شفت فيها باب في آخر الحي بالليل بيضاء"),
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
    r = cand.pair_similarity_twenty_sixth(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("twenty_sixth_guard"), r["score"])

# حراس القائمة لا تنكسر
GUARDED = [
    ("خانة مجاورة بـة", "وصلت لمصنع متهدم",
     "وصلت لمدرسة متهدمة"),
    ("خانة مفصولة <=6 بـة",
     "وصلت لمصنع في آخر القرية متهدم",
     "وصلت لمدرسة في آخر القرية متهدمة"),
    ("خانة غير قياسية مفصولة <=6",
     "وصلت لمصنع في آخر القرية أبيض",
     "وصلت لمدرسة في آخر القرية بيضاء"),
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
    r = cand.pair_similarity_twenty_sixth(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])


# قياس قبل/بعد مكشوف على نفس الجمل
def _metrics(fn):
    fp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in LONG_NEG + GUARDED)
    tp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in POS)
    return {"tp": tp, "fp": fp,
            "pos_n": len(POS),
            "neg_n": len(LONG_NEG) + len(GUARDED)}


before = _metrics(prev.pair_similarity_twenty_fifth)
after = _metrics(cand.pair_similarity_twenty_sixth)
chk("مكشوفة: FP تنزل ولا TP ينكسر",
    after["fp"] < before["fp"]
    and after["tp"] == before["tp"],
    {"before_twenty_fifth": before,
     "after_twenty_sixth": after})

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks),
     "disclosed_before_twenty_fifth": before,
     "disclosed_after_twenty_sixth": after,
     "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
