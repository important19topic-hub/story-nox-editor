#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مكشوفة لمرشح hybrid التاسع والعشرين
(انكماش انجراف داخلي لجملة طويلة فوق الثامن
والعشرين). بيانات مكشوفة/اصطناعية فقط، لا بيانات
بوابة محتجزة.
تشغيل: python3 اختبارات-مرشح-hybrid-التاسع-والعشرون.py"""
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


cand = _load("twenty_ninth_tests",
             "مرشح-hybrid-التاسع-والعشرون.py")
prev = _load("twenty_ninth_tests_prev",
             "مرشح-hybrid-الثامن-والعشرون.py")

checks = []


def chk(name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok),
                   "detail": str(detail)})


res = cand.run_tests()
chk("ذاتية المرشح كلها", res["all_pass"],
    "%d/%d" % (res["passed"], res["total"]))

# أزواج: تفويض حرفي الدرجة عن الثامن والعشرين
for a, b in [
        ("وصلت لمصنع في آخر القرية أبيض",
         "وصلت لشقق في آخر القرية بيضاء"),
        ("فتحت الباب وشفت", "فتحت الباب وشفت ظلا واقفا"),
        ("كان معي سالم عند سلم البرج",
         "كان معي ماجد عند سلم البرج")]:
    r29 = cand.pair_similarity_twenty_ninth(a, b)
    r28 = prev.pair_similarity_twenty_eighth(a, b)
    chk("زوج تفويض حرفي: " + a[:24],
        r29["score"] == r28["score"]
        and r29["auto_delete"] is False
        and r29["auto_apply"] is False, r29["score"])

# CLI بلا --opt-in على مسار غير موجود: لا تشغيل
for argv in (["محاولات", "/nonexistent-29.json"],
             ["retakes", "/nonexistent-29.json"],
             ["صمت", "/nonexistent-29.wav"],
             ["silence", "/nonexistent-29.wav"]):
    p = subprocess.run(
        [sys.executable,
         os.path.join(
             HERE, "مرشح-hybrid-التاسع-والعشرون.py")] + argv,
        capture_output=True, text=True, timeout=120)
    out = json.loads(p.stdout)
    chk("CLI بلا opt-in %s" % argv[0],
        p.returncode == 0
        and out["candidate_ran"] is False
        and out["auto_delete"] is False, out)

passed = sum(c["ok"] for c in checks)
print(json.dumps(
    {"all_pass": passed == len(checks), "passed": passed,
     "total": len(checks), "checks": checks},
    ensure_ascii=False, indent=1))
raise SystemExit(0 if passed == len(checks) else 1)
