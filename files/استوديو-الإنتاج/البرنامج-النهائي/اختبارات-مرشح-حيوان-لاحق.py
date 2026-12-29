#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات-مرشح-حيوان-لاحق.py — وحدة مكشوفة لمرشح
حيوان-لاحق (لا بيانات بوابته المحتجزة). تغطي: استبدال
أنواع، نفس نوع/مرادف، تصحيح صريح، كشف قصصي، امتناع
مجهول، عدم كسر سكن/مو X/قرابة/لون، تنزيل اقتراحات
لمراجعة بقص صفري، تفويض صمت، وCLI opt-in.
CLI: تشغيل (افتراضي)
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    cand = _load("tests_animal_later", "مرشح-حيوان-لاحق.py")
    fifteenth = _load("tests_animal_fifteenth",
                      "مرشح-hybrid-الخامس-عشر.py")
    checks = []

    def chk(name, ok, detail=""):
        checks.append((name, bool(ok), str(detail)))
        print("[%s] %s %s" % ("ناجح" if ok else "فاشل",
                              name, detail))

    def score(a, b):
        return cand.pair_similarity_animal_later(a, b)

    # استبدال أنواع مكشوفة/عامة: لا اقتراح
    for a, b in [
            ("شفت بطة بيضاء فوق الماء",
             "شفت إوزة بيضاء فوق الماء"),
            ("شفت بجعة بيضاء عند البحيرة",
             "شفت بطة بيضاء عند البحيرة"),
            ("سمعت حمامة فوق السطح بالليل",
             "سمعت غرابا فوق السطح بالليل"),
            ("كان فيه ثعبان طويل ورا الباب",
             "كان فيه عقرب طويل ورا الباب")]:
        r = score(a, b)
        chk("نوع مختلف يُحرس: %s" % a, r["score"] < 0.55,
            r["score"])
    # نفس نوع/مرادف/إعادة صياغة: يبقى مقترحًا
    for a, b in [
            ("شفت وزة بيضاء فوق الماء",
             "شفت إوزة بيضاء فوق الماء"),
            ("شفت بطة بيضاء فوق الماء",
             "لمحت بطة بيضاء فوق الماء"),
            ("شفت هرا أسود عند الباب",
             "شفت قطا أسود عند الباب")]:
        r = score(a, b)
        chk("نفس نوع يبقى: %s" % a, r["score"] >= 0.55,
            r["score"])
    # تصحيح صريح مقابل كشف قصصي
    r = score("شفت بطة بيضاء فوق الماء",
              "لا شفت إوزة بيضاء فوق الماء مو بطة")
    chk("تصحيح صريح مقترح", r["score"] >= 0.55, r["score"])
    r = score("كنت أظنها بطة عند البركة",
              "طلعت إوزة عند البركة مو بطة")
    chk("كشف قصصي محروس", r["score"] < 0.55, r["score"])
    # امتناع مرجع مجهول مقابل حيوان معروف
    r = score("شفت بطة بيضاء فوق الماء",
              "شفت شرشيرة بيضاء فوق الماء")
    chk("مجهول مقابل بطة امتناع/مراجعة",
        r["score"] < 0.55
        and r.get("animal_guard_kind")
        == "animal_unknown_referent_abstain",
        (r["score"], r.get("animal_guard_kind")))
    r = score("كان معي سالم عند رصيف الميناء",
              "كان معي فهد عند رصيف الميناء")
    chk("اسم علم بلفظ حيوان لا يُحرس (بوابة1 مكشوفة)",
        r["score"] >= 0.55
        and not r.get("animal_guard"), r["score"])
    # عدم كسر حراس/إعفاءات قائمة
    r = score("لقيت كوخا مهجورا آخر الوادي",
              "وجدت بيتا مهجورا آخر الوادي")
    chk("سكن عام لا ينكسر", r["score"] >= 0.55, r["score"])
    r = score("كنت أظن الصوت من العربة",
              "طلع الصوت من الشق مو من العربة")
    chk("مو X قصصي يبقى محروسًا", r["score"] < 0.55,
        r["score"])
    r = score("ناديت ابن عمي من عند الباب",
              "ناديت ابن خالي من عند الباب")
    chk("قرابة تبقى محروسة", r["score"] < 0.55, r["score"])
    # تسلسل: تنزيل لمراجعة بقص صفري + بقاء محاولة حقيقية
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "شفت بطة بيضاء فوق الماء"},
        {"start": 2.5, "end": 4.5,
         "text": "شفت إوزة بيضاء فوق الماء"},
        {"start": 5.0, "end": 7.0, "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب ولمحت ظلا واقفا"},
    ]
    det = cand.detect_retakes_animal_later(sents)
    chk("تنزيل بطة/إوزة لمراجعة صفرية القص",
        det["animal_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["animal_demoted_proposals"])
    chk("محاولة ناقصة حقيقية باقية",
        any(p["first_index"] == 2
            for p in det["proposals"]))
    # تفويض صمت حرفي على صمت مركب بذرة مكشوفة 6623001
    rng = np.random.default_rng(6623001)
    x = rng.normal(0, 0.001, 16000 * 6)
    x[16000:16000 * 2] += rng.normal(0, 0.2, 16000)
    a_spans, _ = cand.propose_silence_animal_later(x)
    b_spans, _ = fifteenth.propose_silence_fifteenth(x)
    chk("صمت مفوّض حرفيًا للخامس عشر",
        [(s["proposed_cut"]["start"],
          s["proposed_cut"]["end"]) for s in a_spans]
        == [(s["proposed_cut"]["start"],
             s["proposed_cut"]["end"]) for s in b_spans],
        len(a_spans))
    # CLI: بلا opt-in لا تشغيل حتى على مسار غير موجود،
    # وبـopt-in يعمل على تفريغ حقيقي
    exe = [sys.executable,
           os.path.join(HERE, "مرشح-حيوان-لاحق.py")]
    out = subprocess.run(
        exe + ["محاولات", "/nonexistent-حيوان.json"],
        capture_output=True, text=True)
    chk("CLI بلا opt-in candidate_ran=False",
        out.returncode == 0
        and json.loads(out.stdout)["candidate_ran"]
        is False, out.returncode)
    with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False,
            encoding="utf-8") as f:
        json.dump(sents, f, ensure_ascii=False)
        path = f.name
    try:
        out = subprocess.run(
            exe + ["محاولات", path, "--opt-in"],
            capture_output=True, text=True)
        payload = json.loads(out.stdout)
        chk("CLI بـopt-in يعمل وينزّل FP",
            out.returncode == 0
            and payload["candidate_ran"] is True
            and payload["animal_demoted_proposals"] == 1
            and payload["auto_delete"] is False,
            payload.get("animal_demoted_proposals"))
    finally:
        os.unlink(path)
    chk("ذاتية المرشح كاملة", cand.run_tests()["all_pass"])
    passed = sum(ok for _, ok, _ in checks)
    print("وحدة حيوان-لاحق: %d/%d" % (passed, len(checks)))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
