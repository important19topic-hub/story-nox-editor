#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات سلامة بوابة مرشح ذروة ضجيج وهمس المحتجزة: بصمة
مجمدة قبل التشغيل، بذور جديدة فريدة 8851001-8851024،
ونتائج مسجلة بلا إعادة تشغيل البوابة ولا ضبط المرشح عليها."""
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def run_tests():
    gate = _load("peak_gate_tests",
                 "بوابة-مرشح-ذروة-ضجيج-وهمس.py")
    checks = {}
    with open(os.path.join(
        HERE, "بصمة-بوابة-مرشح-ذروة-ضجيج-وهمس-قبل-التشغيل.txt"),
        encoding="utf-8") as _f2_file:
        fp_text = _f2_file.read()
    checks["fingerprint_matches_frozen_file"] = \
        gate.fingerprint() in fp_text
    with open(os.path.join(
        HERE, "مرشح-ذروة-ضجيج-وهمس.py"), "rb") as _f2_file:
        cand_sha = hashlib.sha256(_f2_file.read()).hexdigest()
    checks["candidate_unchanged_since_freeze"] = cand_sha in fp_text
    seeds = [c[1] for c in gate.CASES]
    checks["seeds_unique_new_range"] = (
        len(seeds) == len(set(seeds))
        and all(8851001 <= s <= 8851024 for s in seeds))
    checks["cases_24"] = len(gate.CASES) == 24
    res_path = os.path.join(
        HERE, "نتائج-بوابة-مرشح-ذروة-ضجيج-وهمس.json")
    checks["results_exist"] = os.path.isfile(res_path)
    if checks["results_exist"]:
        with open(res_path, encoding="utf-8") as _json_file:
            res = json.load(_json_file)
        checks["results_fingerprint_matches"] = (
            res["fingerprint_sha256"] == gate.fingerprint())
        checks["results_candidate_matches"] = (
            res["candidate_sha256"] == cand_sha)
        checks["verdict_recorded"] = (
            res["verdict"]["passed"]
            == sum(1 for c in res["verdict"]["checks"]
                   if c["pass"]))
        checks["rows_24"] = len(res["rows"]) == 24
        checks["proposals_only_all_rows"] = all(
            r["after"]["proposals_only"] for r in res["rows"])
        checks["eaten_zero_all_rows"] = all(
            r["after"]["eaten_s"] == 0 for r in res["rows"])
    passed = sum(1 for v in checks.values() if v)
    return {"passed": passed, "total": len(checks),
            "checks": checks}


if __name__ == "__main__":
    res = run_tests()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] == res["total"] else 1)
