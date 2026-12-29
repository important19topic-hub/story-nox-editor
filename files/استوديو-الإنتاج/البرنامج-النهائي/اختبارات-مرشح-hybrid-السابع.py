#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح السابع: اختباراته الذاتية على بيانات
مكشوفة (تشخيص/إصلاح انهيار محاذاة بوابة السادس المكشوفة
+ محاولاتها بلا تراجع) + اتساق بوابته المحتجزة الجديدة
(بصمة مجمدة قبل التشغيل/حكم فشل 15/18 موثق/لا حذف آلي)
+ لا تقاطع جمل مع بوابات hybrid/التالي/اللاحق/بعد
اللاحق/الخامس/السادس/v3 المكشوفة + دمج برنامج.py لمسار ج
(مسار ب لم يعدّله): أمر هجين-سابع اختياري صريح --opt-in
فقط، بلا opt-in لا يُشغَّل المرشح. لا يُفرض افتراضيًا مهما كانت نتيجة
بوابته، وبوابته فشلت فلا فرض أصلًا."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile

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
    seventh = _load("tests_seventh", "مرشح-hybrid-السابع.py")
    gate = _load("tests_seventh_gate",
                 "بوابة-مرشح-hybrid-السابع.py")
    cand = seventh.run_tests()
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
                     ("v3", "بوابة-تعميم-v3.py")):
        overlaps[name] = sorted(
            new_sents & _sents(_load(f"tests7_old_{name}", fn)))
    with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False,
            encoding="utf-8") as tf:
        json.dump([{"start": 0, "end": 2,
                    "text": "شفت حصانا أبيض عند البئر"},
                   {"start": 2.5, "end": 4.5,
                    "text": "شفت حمارا أبيض عند البئر"}],
                  tf, ensure_ascii=False)
        tf_path = tf.name
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "برنامج.py"),
         "هجين-سابع", "محاولات", tf_path],
        capture_output=True, text=True, timeout=120)
    os.unlink(tf_path)
    try:
        prog_out = json.loads(proc.stdout)
    except Exception:
        prog_out = {}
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
         "detail": str({k: v for k, v in overlaps.items() if v})},
        {"name": "program_merge_opt_in_guarded",
         "pass": prog_out.get("candidate_ran") is False
         and prog_out.get("proposals") == [],
         "detail": str({k: prog_out.get(k) for k in
                        ("candidate_ran", "opt_in",
                         "gate_passed", "candidate")})},
    ]
    passed = sum(c["pass"] for c in checks)
    result = {"passed": passed, "total": len(checks),
              "all_pass": passed == len(checks),
              "checks": checks,
              "candidate_tests": f"{cand['passed']}/{cand['total']}",
              "gate_consistency": f"{cons['passed']}/{cons['total']}",
              "gate_passed": cons.get("gate_passed"),
              "exposed_collapse_mae": cand["exposed_collapse_mae"]}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if result["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
