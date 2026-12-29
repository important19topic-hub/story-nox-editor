#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات سلامة بوابة VAD اللاحق المحتجزة: بصمة مجمدة قبل
التشغيل، بذور جديدة فريدة، ونتائج مسجلة بلا إعادة تشغيل
البوابة ولا ضبط المرشح عليها."""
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
    gate = _load("vad_later_gate_tests", "بوابة-محتجزة-vad-لاحق.py")
    checks = {}
    with open(os.path.join(
        HERE, "بصمة-بوابة-محتجزة-vad-لاحق-قبل-التشغيل.txt"),
        encoding="utf-8") as _f2_file:
        fp_text = _f2_file.read()
    checks["fingerprint_matches_frozen_file"] = \
        gate.fingerprint() in fp_text
    seeds = [c[1] for c in gate.CASES]
    checks["seeds_unique_new_range"] = (
        len(seeds) == len(set(seeds))
        and all(7741001 <= s <= 7741026 for s in seeds))
    checks["cases_26"] = len(gate.CASES) == 26
    res_path = os.path.join(HERE, "نتائج-بوابة-محتجزة-vad-لاحق.json")
    checks["results_exist"] = os.path.isfile(res_path)
    if checks["results_exist"]:
        with open(res_path, encoding="utf-8") as _json_file:
            res = json.load(_json_file)
        checks["results_fingerprint_matches"] = (
            res["fingerprint_sha256"] == gate.fingerprint())
        checks["verdict_recorded"] = (
            res["verdict"]["total"] == 26
            and res["verdict"]["passed"]
            == sum(1 for c in res["verdict"]["checks"] if c["pass"]))
        checks["rows_26"] = len(res["rows"]) == 26
    passed = sum(1 for v in checks.values() if v)
    return {"passed": passed, "total": len(checks), "checks": checks}


if __name__ == "__main__":
    res = run_tests()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] == res["total"] else 1)
