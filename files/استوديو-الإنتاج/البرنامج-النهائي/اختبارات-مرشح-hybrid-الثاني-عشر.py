#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح الثاني عشر: ذاتية على مكشوف (كشف مو X
القصصي لا ينكسر، حارس هدوء صمت يشطر/يقلّم حول نشاط شبيه
بالكلام شاملًا الحواف، أزواج البوابات المكشوفة قبل/بعد
الحادي عشر) + اتساق بوابته المحتجزة (بصمة مجمدة قبل
التشغيل وبصمة مرشح/حكم موثق/لا حذف آلي) + بذور جديدة غير
مستخدمة في ملفات أخرى + واجهة اقتراحات فقط. مهما كانت
نتيجة البوابة لا فرض افتراضي لكون البيانات مركبة؛ الدمج
--opt-in صريح فقط بمساعدة تذكر النتيجة بصدق."""
from __future__ import annotations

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


def main():
    twelfth = _load("tests_twelfth",
                    "مرشح-hybrid-الثاني-عشر.py")
    gate = _load("tests_twelfth_gate",
                 "بوابة-مرشح-hybrid-الثاني-عشر.py")
    cand = twelfth.run_tests()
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
    # بذور البوابة لا تظهر في ملفات أخرى
    seeds = [str(v["seed"]) for v in gate.GATE_PLANS.values()] \
        + [str(c[1]) for c in gate.AUDIO_CASES]
    own = {"بوابة-مرشح-hybrid-الثاني-عشر.py",
           "اختبارات-مرشح-hybrid-الثاني-عشر.py",
           "بصمة-بوابة-مرشح-hybrid-الثاني-عشر-قبل-التشغيل.txt",
           "نتائج-بوابة-مرشح-hybrid-الثاني-عشر.json",
           "تقرير-بوابة-مرشح-hybrid-الثاني-عشر.txt"}
    hits = []
    for fn in os.listdir(HERE):
        if fn in own or not fn.endswith((".py", ".txt", ".json")):
            continue
        try:
            with open(os.path.join(HERE, fn),
                        encoding="utf-8", errors="ignore") as _f2_file:
                body = _f2_file.read()
        except OSError:
            continue
        for seed in seeds:
            if seed in body:
                hits.append((fn, seed))
    checks.append({"name": "gate_seeds_unused_elsewhere",
                   "pass": not hits, "detail": str(hits)[:300]})
    det = twelfth.detect_retakes_twelfth([
        {"start": 0.0, "end": 2.0,
         "text": "كنت أظن الصوت من السطح"},
        {"start": 2.5, "end": 4.5,
         "text": "طلع الصوت من القبو مو من السطح"},
        {"start": 5.0, "end": 7.0,
         "text": "كان الصوت من السطح"},
        {"start": 7.5, "end": 9.5,
         "text": "كان الصوت من القبو مو من السطح"}])
    checks.append({
        "name": "proposals_only_mo_x_interface",
        "pass": det["auto_delete"] is False
        and det["auto_apply"] is False
        and [p["first_index"] for p in det["proposals"]] == [2]
        and all(p["auto_delete"] is False
                and p["auto_apply"] is False
                for p in det["proposals"]),
        "detail": str([p["first_index"]
                       for p in det["proposals"]])})
    pieces, prot = twelfth._verified_quiet_pieces(
        1.0, 5.0, [(2.5, 3.1, 9.0)])
    checks.append({
        "name": "quiet_guard_unit",
        "pass": len(pieces) == 2 and bool(prot),
        "detail": str(pieces)})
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
