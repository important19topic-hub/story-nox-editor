#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح التالي: اختباراته الذاتية على بيانات مكشوفة
+ اتساق بوابته المحتجزة الجديدة (بصمة/حكم/لا حذف آلي).
لا يعدّل برنامج.py ولا ملفات غيره؛ الدمج للمنسق."""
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


def main():
    nxt = _load("tests_next", "مرشح-hybrid-تالٍ.py")
    gate = _load("tests_next_gate", "بوابة-مرشح-hybrid-تالٍ.py")
    cand = nxt.run_tests()
    cons = gate.run_consistency_tests()
    # لا تقاطع جمل/أزواج مع بوابة hybrid المكشوفة
    old_gate = _load("tests_old_gate", "بوابة-تعميم-hybrid.py")
    old_sents = {s for spec in old_gate.GATE_PLANS.values()
                 for s, _k, _g in spec["plan"]}
    old_sents |= {x for a, b, _t, _s in old_gate.GATE_PAIRS
                  for x in (a, b)}
    new_sents = {s for spec in gate.GATE_PLANS.values()
                 for s, _k, _g in spec["plan"]}
    new_sents |= {x for a, b, _t, _s in gate.GATE_PAIRS
                  for x in (a, b)}
    overlap = sorted(old_sents & new_sents)
    checks = [
        {"name": "candidate_tests_all_pass",
         "pass": cand["all_pass"],
         "detail": f"{cand['passed']}/{cand['total']}"},
        {"name": "gate_consistency_all_pass",
         "pass": cons["all_pass"],
         "detail": f"{cons['passed']}/{cons['total']} "
                   f"gate_passed={cons.get('gate_passed')}"},
        {"name": "no_sentence_overlap_with_hybrid_gate",
         "pass": not overlap, "detail": str(overlap)[:300]},
        {"name": "gate_fingerprint_declared",
         "pass": len(gate.fingerprint()) == 64,
         "detail": gate.fingerprint()},
    ]
    passed = sum(c["pass"] for c in checks)
    res = {"passed": passed, "total": len(checks),
           "all_pass": passed == len(checks), "checks": checks,
           "candidate": {"passed": cand["passed"],
                         "total": cand["total"],
                         "exposed_gate_pairs":
                             cand["exposed_gate_pairs"],
                         "tuning_pairs": cand["tuning_pairs"]},
           "gate_passed": cons.get("gate_passed")}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
