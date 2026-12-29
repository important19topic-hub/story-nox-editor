#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح السادس: اختباراته الذاتية على بيانات
مكشوفة (بوابة الخامس المكشوفة وبوابات سابقة وأمثلة
تنوين نصب) + اتساق بوابته المحتجزة الجديدة (بصمة مجمدة
قبل التشغيل/حكم فشل 16/18 بمحاذاة موروثة/لا حذف آلي) +
لا تقاطع جمل مع بوابات hybrid/التالي/اللاحق/بعد
اللاحق/الخامس/v3 المكشوفة + دمج عبر برنامج.py (مساعدة
تذكر فشل البوابة، بلا --opt-in لا يُشغَّل المرشح، وبـ
--opt-in اقتراحات قص فقط auto_delete/auto_apply=False).
لا يعدّل حالة البناء؛ المرشح اختياري صريح فقط ولا يُفرض
افتراضيًا مهما كانت نتيجة بوابته."""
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


def _run_program(*args):
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "برنامج.py"), *args],
        capture_output=True, text=True, timeout=120)
    return proc


def main():
    sixth = _load("tests_sixth", "مرشح-hybrid-السادس.py")
    gate = _load("tests_sixth_gate",
                 "بوابة-مرشح-hybrid-السادس.py")
    cand = sixth.run_tests()
    cons = gate.run_consistency_tests()
    new_sents = _sents(gate)
    overlaps = {}
    for name, fn in (("hybrid", "بوابة-تعميم-hybrid.py"),
                     ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
                     ("later", "بوابة-مرشح-hybrid-لاحق.py"),
                     ("after",
                      "بوابة-مرشح-hybrid-بعد-اللاحق.py"),
                     ("fifth", "بوابة-مرشح-hybrid-الخامس.py"),
                     ("v3", "بوابة-تعميم-v3.py")):
        overlaps[name] = sorted(
            new_sents & _sents(_load(f"tests_old_{name}", fn)))

    # دمج عبر برنامج.py نفسه
    help_proc = _run_program("--help")
    help_ok = ("هجين-سادس" in help_proc.stdout
               and "16/18" in help_proc.stdout
               and "--opt-in" in help_proc.stdout)
    sents = [
        {"start": 0, "end": 2,
         "text": "شفت حصانا أبيض عند البئر"},
        {"start": 2.5, "end": 4.5,
         "text": "شفت حمارا أبيض عند البئر"},
        {"start": 6, "end": 8,
         "text": "قفلت باب الحوش ورجعت البيت"},
        {"start": 8.5, "end": 10.5,
         "text": "سكرت باب الحوش وعدت إلى المنزل"}]
    with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False,
            encoding="utf-8") as f:
        json.dump(sents, f, ensure_ascii=False)
        tmp = f.name
    try:
        noopt = _run_program("هجين-سادس", "محاولات", tmp)
        noopt_res = json.loads(noopt.stdout)
        opt = _run_program("هجين-سادس", "محاولات", tmp,
                           "--opt-in")
        opt_res = json.loads(opt.stdout)
    finally:
        os.unlink(tmp)
    noopt_ok = (noopt.returncode == 0
                and noopt_res.get("candidate_ran") is False
                and noopt_res.get("opt_in") is False
                and noopt_res.get("proposals") == []
                and noopt_res.get("gate_passed") is False
                and noopt_res.get("gate_score") == "16/18")
    props = opt_res.get("proposals", [])
    opt_ok = (opt.returncode == 0
              and opt_res.get("candidate_ran") is True
              and opt_res.get("opt_in") is True
              and [(p["first_index"], p["second_index"])
                   for p in props] == [(2, 3)]
              and all(p["auto_delete"] is False
                      and p["auto_apply"] is False
                      and p["needs_human_approval"] is True
                      for p in props
                      + opt_res.get("review_flags", []))
              and opt_res.get("auto_delete") is False
              and opt_res.get("auto_apply") is False)

    checks = [
        {"name": "candidate_tests_all_pass",
         "pass": cand["all_pass"],
         "detail": f"{cand['passed']}/{cand['total']}"},
        {"name": "gate_consistency_all_pass",
         "pass": cons["all_pass"],
         "detail": f"{cons['passed']}/{cons['total']} "
                   f"gate_passed={cons.get('gate_passed')}"},
        {"name": "gate_failed_declared_honestly",
         "pass": cons.get("gate_passed") is False,
         "detail": "بوابة محتجزة جديدة فشلت 16/18 بمحاذاة "
                   "موروثة؛ لا ضبط عليها بعد رؤيتها"},
        {"name": "no_sentence_overlap_with_exposed_gates",
         "pass": not any(overlaps.values()),
         "detail": str(overlaps)[:300]},
        {"name": "gate_fingerprint_declared",
         "pass": len(gate.fingerprint()) == 64,
         "detail": gate.fingerprint()},
        {"name": "program_help_mentions_gate_failure",
         "pass": help_ok,
         "detail": "هجين-سادس في مساعدة برنامج.py مع 16/18 "
                   "و--opt-in"},
        {"name": "program_no_opt_in_candidate_not_run",
         "pass": noopt_ok,
         "detail": str({k: noopt_res.get(k) for k in (
             "candidate_ran", "opt_in", "gate_score")})},
        {"name": "program_opt_in_proposals_only",
         "pass": opt_ok,
         "detail": str([(p["first_index"], p["second_index"])
                        for p in props])},
    ]
    passed = sum(c["pass"] for c in checks)
    res = {"passed": passed, "total": len(checks),
           "all_pass": passed == len(checks), "checks": checks,
           "candidate": {"passed": cand["passed"],
                         "total": cand["total"],
                         "exposed_fifth_gate_pairs":
                             cand["exposed_fifth_gate_pairs"],
                         "exposed_fifth_gate_plans":
                             cand["exposed_fifth_gate_plans"],
                         "exposed_prev_gates":
                             cand["exposed_prev_gates"],
                         "tuning_pairs": cand["tuning_pairs"]},
           "gate_passed": cons.get("gate_passed"),
           "gate_fingerprint": gate.fingerprint()}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
