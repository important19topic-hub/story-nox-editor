#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح الثامن: اختباراته الذاتية على بيانات
مكشوفة (FP السابع الموروثان قرابة/ألوان + تعميم خانات
+ مرادفات لا تُحرس + خطط/أزواج بوابة السابع المكشوفة
+ محاذاة مراسٍ عليها) + اتساق بوابته المحتجزة الجديدة
(بصمة مجمدة قبل التشغيل/حكم فشل 16/18 موثق/لا حذف
آلي) + لا تقاطع جمل مع بوابات hybrid/التالي/اللاحق/
بعد اللاحق/الخامس/السادس/السابع/v3 المكشوفة + بذور
20400101 فأعلى غير مستخدمة في ملفات أخرى + واجهة
اقتراحات فقط. لا يُفرض افتراضيًا مهما كانت نتيجة
بوابته، وبوابته فشلت فلا فرض أصلًا؛ الدمج في
برنامج.py لمسار ج أمر اختياري صريح --opt-in فقط."""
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
    eighth = _load("tests_eighth", "مرشح-hybrid-الثامن.py")
    gate = _load("tests_eighth_gate",
                 "بوابة-مرشح-hybrid-الثامن.py")
    cand = eighth.run_tests()
    cons = gate.run_consistency_tests()
    new_sents = _sents(gate)
    overlaps = {}
    for name, fn in (("hybrid", "بوابة-تعميم-hybrid.py"),
                     ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
                     ("later", "بوابة-مرشح-hybrid-لاحق.py"),
                     ("after",
                      "بوابة-مرشح-hybrid-بعد-اللاحق.py"),
                     ("fifth", "بوابة-مرشح-hybrid-الخامس.py"),
                     ("sixth", "بوابة-مرشح-hybrid-السادس.py"),
                     ("seventh",
                      "بوابة-مرشح-hybrid-السابع.py"),
                     ("v3", "بوابة-تعميم-v3.py")):
        overlaps[name] = sorted(
            new_sents & _sents(_load(f"tests8_old_{name}", fn)))
    seeds = [str(v["seed"]) for v in gate.GATE_PLANS.values()]
    seed_elsewhere = []
    for fn in os.listdir(HERE):
        if "الثامن" in fn or not fn.endswith((".py", ".txt")):
            continue
        try:
            with open(os.path.join(HERE, fn),
                      encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        for seed in seeds:
            if seed in text:
                seed_elsewhere.append((seed, fn))
    det = eighth.detect_retakes_eighth([
        {"start": 0, "end": 2,
         "text": "سمعت صوت خالي يناديني من الحوش"},
        {"start": 2.5, "end": 4.5,
         "text": "سمعت صوت عمي يناديني من الحوش"}])
    checks = [
        {"name": "candidate_self_tests_all_pass",
         "pass": cand["all_pass"],
         "detail": f"{cand['passed']}/{cand['total']}"},
        {"name": "gate_consistency_all_pass",
         "pass": cons["all_pass"],
         "detail": f"{cons['passed']}/{cons['total']}"},
        {"name": "gate_failed_documented_not_forced",
         "pass": cons.get("gate_passed") is False,
         "detail": str(cons.get("gate_passed"))},
        {"name": "no_sentence_overlap_prev_gates",
         "pass": all(not v for v in overlaps.values()),
         "detail": str({k: v for k, v in overlaps.items()
                        if v})},
        {"name": "seeds_unused_elsewhere",
         "pass": not seed_elsewhere
         and all(int(s) >= 20400101 for s in seeds),
         "detail": str(seed_elsewhere)},
        {"name": "proposals_only_no_auto_delete",
         "pass": det["proposals"] == []
         and det["auto_delete"] is False
         and det["auto_apply"] is False,
         "detail": str({k: det.get(k) for k in
                        ("proposals", "auto_delete",
                         "auto_apply")})},
    ]
    passed = sum(c["pass"] for c in checks)
    result = {"passed": passed, "total": len(checks),
              "all_pass": passed == len(checks),
              "checks": checks,
              "candidate_tests": f"{cand['passed']}/"
                                 f"{cand['total']}",
              "gate_consistency": f"{cons['passed']}/"
                                  f"{cons['total']}",
              "gate_passed": cons.get("gate_passed"),
              "exposed_anchored_mean":
                  cand["exposed_anchored_mean"]}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if result["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
