#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid الحادي والعشرين
(امتناع خانة مكان إضافية/حركية فوق العشرين). جمل
مكشوفة فقط، لا بيانات بوابة، مع قياس قبل/بعد على
نفس الجمل: العشرون مقابل الحادي والعشرون.
تشغيل: python3 اختبارات-مرشح-hybrid-الحادي-والعشرون.py"""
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


prev = _load("twenty_first_tests_prev",
             "مرشح-hybrid-العشرون.py")
cand = _load("twenty_first_tests",
             "مرشح-hybrid-الحادي-والعشرون.py")

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# خانة مكان (مكشوفة): سلبية شديدة يجب ألا تُقترح
PLACE_NEG = [
    ("باب ورشة/مزرعة", "دخلت من باب ورشة ضيق",
     "دخلت من باب مزرعة ضيق"),
    ("سور حديقة/ورشة", "وقفت عند سور حديقة عالي",
     "وقفت عند سور ورشة عالي"),
    ("مدخل استراحة/مزرعة", "جلست عند مدخل استراحة صغير",
     "جلست عند مدخل مزرعة صغير"),
    ("سطح ورشة/مزرعة", "وقفت تحت سطح ورشة عال",
     "وقفت تحت سطح مزرعة عال"),
    ("طريق ورشة/مزرعة", "مشيت على طريق ورشة طويل",
     "مشيت على طريق مزرعة طويل"),
    ("قصير دخلت ورشة/مزرعة", "دخلت ورشة", "دخلت مزرعة"),
    ("قصير رحت إلى ورشة/مزرعة", "رحت إلى ورشة",
     "رحت إلى مزرعة"),
    ("ل ملتصقة", "رجعت لورشة قديمة", "رجعت لمزرعة قديمة"),
    ("ب ملتصقة", "مررت بورشة قديمة", "مررت بمزرعة قديمة"),
    ("مكان+صفة", "دخلت من باب ورشة قديم",
     "دخلت من باب مزرعة عتيق"),
]
for name, a, b in PLACE_NEG:
    r = cand.pair_similarity_twenty_first(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and r.get("twenty_first_guard"), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
POS = [
    ("كوخ/بيت سكن عام", "لقيت كوخ مهجور آخر الوادي",
     "لقيت بيت مهجور آخر الوادي"),
    ("مسجد/جامع مرادف", "وصلت المسجد قبل الفجر",
     "وصلت الجامع قبل الفجر"),
    ("دكان/محل مرادف", "رحت إلى الدكان القريب",
     "رحت إلى المحل القريب"),
    ("حديقة/جنينة مرادف", "دخلت الحديقة قبل المغرب",
     "دخلت الجنينة قبل المغرب"),
    ("باب الحوش/الفناء مرادف", "وقفت عند باب الحوش",
     "وقفت عند باب الفناء"),
    ("تصحيح مو X مكان", "دخلت الورشة قبل الليل",
     "لا دخلت المزرعة مو الورشة"),
    ("اسم علم معي", "كان معي ناصر عند باب الضيعة",
     "كان معي فهد عند باب الضيعة"),
    ("صفة بعد رأس", "باب ضيق مرة", "باب واسع مرة"),
    ("صفة مؤنثة", "نافذة ضيقة مرة", "نافذة واسعة مرة"),
    ("حال ب بسرعة/بهدوء", "مشيت بسرعة نحو مدخل النفق",
     "مشيت بهدوء نحو مدخل النفق"),
    ("محاولة ناقصة", "فتحت الباب وشفت",
     "فتحت الباب وشفت ظلا واقفا"),
]
for name, a, b in POS:
    r = cand.pair_similarity_twenty_first(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("twenty_first_guard"), r["score"])

# حراس القائمة لا تنكسر
GUARDED = [
    ("حشو إدراكي", "وقفت عند الباب",
     "شفت قطا واقفا عند الباب"),
    ("تحوّل موضوع", "وقفت عند رصيف المحطة",
     "نيص صغير واقف عند رصيف المحطة"),
    ("مرجع عارٍ", "لقيت سنجاب صغير عند فتحة المخزن",
     "لقيت قنفذ صغير عند فتحة المخزن"),
    ("حيوان", "شفت بطة رمادية عند الساقية",
     "شفت بجعة رمادية عند الساقية"),
    ("قرابة", "ناديت ابن عمي من عند السوق",
     "ناديت ابن خالي من عند السوق"),
    ("لون", "كان لون باب المخزن أخضر",
     "كان لون باب المخزن أصفر"),
    ("طقس", "كان الجو ضبابي والهواء بارد",
     "كان الجو مغبر والهواء حار"),
    ("كشف مو X", "كنت أظنها بطة عند البئر",
     "طلعت بجعة عند البئر مو بطة"),
]
for name, a, b in GUARDED:
    r = cand.pair_similarity_twenty_first(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])

# قياس قبل/بعد مكشوف على نفس الجمل
def _metrics(fn):
    fp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in PLACE_NEG + GUARDED)
    tp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in POS)
    return {"tp": tp, "fp": fp,
            "pos_n": len(POS),
            "neg_n": len(PLACE_NEG) + len(GUARDED)}


before = _metrics(prev.pair_similarity_twentieth)
after = _metrics(cand.pair_similarity_twenty_first)
chk("مكشوفة: FP تنزل ولا TP ينكسر",
    after["fp"] < before["fp"]
    and after["tp"] == before["tp"],
    {"before_twentieth": before,
     "after_twenty_first": after})

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks),
     "disclosed_before_twentieth": before,
     "disclosed_after_twenty_first": after,
     "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
