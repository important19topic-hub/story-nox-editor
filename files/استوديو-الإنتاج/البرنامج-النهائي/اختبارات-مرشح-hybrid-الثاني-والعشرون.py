#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid الثاني والعشرين
(امتناع خانة مكان متفقة الجنس فوق الحادي والعشرين:
ل/ب+مكان+صفة متفقة الجنس مع incomplete_first زائفة).
جمل مكشوفة فقط، لا بيانات بوابة، مع قياس قبل/بعد على
نفس الجمل: الحادي والعشرون مقابل الثاني والعشرين.
تشغيل: python3 اختبارات-مرشح-hybrid-الثاني-والعشرون.py"""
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


prev = _load("twenty_second_tests_prev",
             "مرشح-hybrid-الحادي-والعشرون.py")
cand = _load("twenty_second_tests",
             "مرشح-hybrid-الثاني-والعشرون.py")

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# خانة مكان متفقة الجنس (مكشوفة): سلبية شديدة لا تُقترح
PLACE_GENDER_NEG = [
    ("ل مصنع مهجور/مدرسة مهجورة", "وصلت لمصنع مهجور",
     "وصلت لمدرسة مهجورة"),
    ("ب جسر طويل/قناة طويلة", "مررت بجسر طويل",
     "مررت بقناة طويلة"),
    ("ل طريق طويل/سكة طويلة", "مشيت لطريق طويل",
     "مشيت لسكة طويلة"),
    ("ب بعد نمت معسكر/خيمة", "نمت بمعسكر قديم",
     "نمت بخيمة قديمة"),
    ("ب بعد سكنت بيت/شقة", "سكنت ببيت قديم",
     "سكنت بشقة قديمة"),
    ("إلى حصن قديم/قلعة قديمة", "رحت إلى حصن قديم",
     "رحت إلى قلعة قديمة"),
    ("باب مصنع/مدرسة", "وقفت عند باب مصنع قديم",
     "وقفت عند باب مدرسة قديمة"),
    ("مفعول حركة بيت/شقة", "دخلت بيت قديم",
     "دخلت شقة قديمة"),
    ("ذيل مرة", "رجعت لمعسكر قديم",
     "رجعت لخيمة قديمة مرة"),
    ("عكس مؤنث←مذكر", "رجعت لخيمة قديمة",
     "رجعت لمعسكر قديم"),
]
for name, a, b in PLACE_GENDER_NEG:
    r = cand.pair_similarity_twenty_second(a, b)
    chk("امتناع " + name, r["score"] <= 0.50
        and (r.get("twenty_second_guard")
             or r.get("twenty_first_guard")), r["score"])

# محاولات قابلة للفصل تبقى (مكشوفة)
POS = [
    ("كوخ/بيت سكن عام", "لقيت كوخ مهجور آخر الوادي",
     "لقيت بيت مهجور آخر الوادي"),
    ("بيت/دار سكن عام متفقة", "رجعت لبيت قديم",
     "رجعت لدار قديمة"),
    ("مسجد/جامع مرادف", "وصلت المسجد قبل الفجر",
     "وصلت الجامع قبل الفجر"),
    ("حديقة/جنينة مرادف", "دخلت الحديقة قبل المغرب",
     "دخلت الجنينة قبل المغرب"),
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
    ("صفة بعد رأس", "باب ضيق مرة", "باب واسع مرة"),
]
for name, a, b in POS:
    r = cand.pair_similarity_twenty_second(a, b)
    chk("يبقى " + name,
        r["score"] >= 0.55
        and not r.get("twenty_second_guard"), r["score"])

# حراس القائمة لا تنكسر
GUARDED = [
    ("خانة مكان حادي وعشرون", "دخلت من باب ورشة ضيق",
     "دخلت من باب مزرعة ضيق"),
    ("حشو إدراكي", "وقفت عند الباب",
     "شفت قطا واقفا عند الباب"),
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
    r = cand.pair_similarity_twenty_second(a, b)
    chk("محروس " + name, r["score"] <= 0.50, r["score"])


# قياس قبل/بعد مكشوف على نفس الجمل
def _metrics(fn):
    fp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in PLACE_GENDER_NEG + GUARDED)
    tp = sum(fn(a, b)["score"] >= 0.55
             for _, a, b in POS)
    return {"tp": tp, "fp": fp,
            "pos_n": len(POS),
            "neg_n": len(PLACE_GENDER_NEG) + len(GUARDED)}


before = _metrics(prev.pair_similarity_twenty_first)
after = _metrics(cand.pair_similarity_twenty_second)
chk("مكشوفة: FP تنزل ولا TP ينكسر",
    after["fp"] < before["fp"]
    and after["tp"] == before["tp"],
    {"before_twenty_first": before,
     "after_twenty_second": after})

print(json.dumps(
    {"all_pass": all(c["ok"] for c in checks),
     "passed": sum(c["ok"] for c in checks),
     "total": len(checks),
     "disclosed_before_twenty_first": before,
     "disclosed_after_twenty_second": after,
     "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if all(c["ok"] for c in checks) else 1)
