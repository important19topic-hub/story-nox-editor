#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح الحادي عشر: ذاتية على مكشوف (فشل العاشر
القصصي + انتقالات موقف + تصحيح نفس الموقف + إصلاح صريح +
أزواج البوابات الإحدى عشرة المكشوفة قبل/بعد العاشر) +
اتساق بوابته المحتجزة (بصمة مجمدة قبل التشغيل وبصمتا
مرشح/بوابة وحكم موثق ولا حذف آلي) + بذور جديدة غير
مستخدمة في ملفات أخرى + واجهة اقتراحات فقط. مهما كانت
نتيجة البوابة لا فرض افتراضي لكون البيانات مركبة؛ الدمج
--opt-in صريح فقط بمساعدة تذكر النتيجة بصدق، وفاشل لا
يُفرض من مركّب."""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.normpath(os.path.join(
    HERE, "..", "..", "البرنامج-النهائي"))


def _load(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    eleventh = _load("tests_eleventh", os.path.join(
        FINAL, "مرشح-hybrid-الحادي-عشر.py"))
    gate = _load("tests_eleventh_gate", os.path.join(
        HERE, "بوابة-مرشح-hybrid-الحادي-عشر.py"))
    cand = eleventh.run_tests()
    cons = gate.run_consistency_tests()
    checks = [
        {"name": "candidate_self_tests_exposed",
         "pass": cand["all_pass"],
         "detail": f"{cand['passed']}/{cand['total']}"},
        {"name": "gate_consistency",
         "pass": cons["all_pass"],
         "detail": f"{cons['passed']}/{cons['total']} "
                   f"gate_passed={cons.get('gate_passed')}"},
    ]
    # بذور البوابة لا تظهر في ملفات أخرى (نهائي + أدلة ب)
    seeds = [str(v["seed"]) for v in gate.GATE_PLANS.values()] \
        + [str(c[1]) for c in gate.AUDIO_CASES]
    own = {"بوابة-مرشح-hybrid-الحادي-عشر.py",
           "اختبارات-مرشح-hybrid-الحادي-عشر.py",
           "بصمة-بوابة-مرشح-hybrid-الحادي-عشر-قبل-التشغيل.txt",
           "نتائج-بوابة-مرشح-hybrid-الحادي-عشر.json",
           "تقرير-بوابة-مرشح-hybrid-الحادي-عشر.txt",
           "ملخص-مسار-ب-مرشح-hybrid-الحادي-عشر.txt"}
    hits = []
    for base in (FINAL, HERE):
        for fn in os.listdir(base):
            if fn in own or not fn.endswith(
                    (".py", ".txt", ".json")):
                continue
            try:
                body = open(os.path.join(base, fn),
                            encoding="utf-8",
                            errors="ignore").read()
            except OSError:
                continue
            for seed in seeds:
                if seed in body:
                    hits.append((fn, seed))
    checks.append({"name": "gate_seeds_unused_elsewhere",
                   "pass": not hits,
                   "detail": str(hits)[:300]})
    det = eleventh.detect_retakes_eleventh([
        {"start": 0.0, "end": 2.0,
         "text": "كنت أظن الصوت من السطح"},
        {"start": 2.5, "end": 4.5,
         "text": "طلع الصوت من القبو مو من السطح"},
        {"start": 5.0, "end": 7.0,
         "text": "كان الصوت من السطح"},
        {"start": 7.5, "end": 9.5,
         "text": "كان الصوت من القبو مو من السطح"}])
    checks.append({
        "name": "proposals_only_interface",
        "pass": det["auto_delete"] is False
        and det["auto_apply"] is False
        and [p["first_index"] for p in det["proposals"]] == [2]
        and all(p["auto_delete"] is False
                and p["auto_apply"] is False
                and p["needs_human_approval"]
                for p in det["proposals"]),
        "detail": str([p["first_index"]
                       for p in det["proposals"]])})
    passed = sum(c["pass"] for c in checks)
    print(json.dumps({"passed": passed, "total": len(checks),
                      "all_pass": passed == len(checks),
                      "checks": checks,
                      "candidate": {"passed": cand["passed"],
                                    "total": cand["total"]},
                      "gate_consistency": cons},
                     ensure_ascii=False, indent=1))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
