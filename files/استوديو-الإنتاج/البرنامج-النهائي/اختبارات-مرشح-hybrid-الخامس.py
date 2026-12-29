#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح الخامس: اختباراته الذاتية على بيانات
مكشوفة + اتساق بوابته المحتجزة الجديدة (بصمة مجمدة قبل
التشغيل/حكم/لا حذف آلي) + لا تقاطع جمل مع بوابات
hybrid/التالي/اللاحق/بعد اللاحق/v3 المكشوفة.
لا يعدّل برنامج.py ولا حالة البناء؛ الدمج للمنسق اختياريًا
فقط إن نجحت البوابة."""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    path = os.path.join(HERE, filename)
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def _sents(gate):
    out = {s for spec in gate.GATE_PLANS.values()
           for s, _k, _g in spec["plan"]}
    out |= {x for a, b, _t, _s in gate.GATE_PAIRS
            for x in (a, b)}
    return out


def main():
    fifth = _load("tests_fifth", "مرشح-hybrid-الخامس.py")
    gate = _load("tests_fifth_gate",
                 "بوابة-مرشح-hybrid-الخامس.py")
    cand = fifth.run_tests()
    cons = gate.run_consistency_tests()
    new_sents = _sents(gate)
    overlaps = {}
    for name, fn in (("hybrid", "بوابة-تعميم-hybrid.py"),
                     ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
                     ("later", "بوابة-مرشح-hybrid-لاحق.py"),
                     ("after",
                      "بوابة-مرشح-hybrid-بعد-اللاحق.py"),
                     ("v3", "بوابة-تعميم-v3.py")):
        overlaps[name] = sorted(
            new_sents & _sents(_load(f"tests_old_{name}", fn)))
    checks = [
        {"name": "candidate_tests_all_pass",
         "pass": cand["all_pass"],
         "detail": f"{cand['passed']}/{cand['total']}"},
        {"name": "gate_consistency_all_pass",
         "pass": cons["all_pass"],
         "detail": f"{cons['passed']}/{cons['total']} "
                   f"gate_passed={cons.get('gate_passed')}"},
        {"name": "no_sentence_overlap_with_exposed_gates",
         "pass": not any(overlaps.values()),
         "detail": str(overlaps)[:300]},
        {"name": "gate_fingerprint_declared",
         "pass": len(gate.fingerprint()) == 64,
         "detail": gate.fingerprint()},
    ]
    passed = sum(c["pass"] for c in checks)
    res = {"passed": passed, "total": len(checks),
           "all_pass": passed == len(checks), "checks": checks,
           "candidate": {"passed": cand["passed"],
                         "total": cand["total"],
                         "exposed_after_gate_pairs":
                             cand["exposed_after_gate_pairs"],
                         "exposed_after_gate_plans":
                             cand["exposed_after_gate_plans"],
                         "tuning_pairs": cand["tuning_pairs"]},
           "gate_passed": cons.get("gate_passed"),
           "gate_fingerprint": gate.fingerprint()}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
