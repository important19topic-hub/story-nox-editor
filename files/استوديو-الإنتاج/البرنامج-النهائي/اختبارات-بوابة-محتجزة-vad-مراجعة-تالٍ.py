#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات بوابة مرشح VAD التالي — بلا إعادة توليد/تشغيل بوابة:
تتحقق من البصمة المجمدة والنتائج المسجلة وحكمها الصادق فقط."""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN = ("9f49eec20fe90ce7725abefd30c747b34d4d69a6aa281a9f10f81"
          "a14d322f339")


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_tests():
    gate = _load("gate_next_tests", "بوابة-محتجزة-vad-مراجعة-تالٍ.py")
    with open(os.path.join(
            HERE, "نتائج-بوابة-محتجزة-vad-مراجعة-تالٍ.json"),
            encoding="utf-8") as fh:
        res = json.load(fh)
    seeds = [c[1] for c in gate.CASES]
    checks = {
        "fingerprint_matches_frozen": gate.fingerprint() == FROZEN
        and res["fingerprint_sha256"] == FROZEN,
        "fresh_seeds_unique": len(seeds) == len(set(seeds)) == 22
        and all(9932001 <= s <= 9932022 for s in seeds),
        "verdict_recorded_honestly": res["verdict"]["passed"] == 17
        and res["verdict"]["total"] == 23
        and res["verdict"]["gate_pass"] is False,
        "rows_complete": len(res["rows"]) == 22,
        "proposals_only_all": all(
            r["after"]["proposals_only"] for r in res["rows"]),
        "noise_only_stationary_no_speech": all(
            r["state"] == "no_speech" for r in res["rows"]
            if r["case"] in ("noise_fan21", "noise_pink24")),
    }
    passed = sum(1 for v in checks.values() if v)
    return {"passed": passed, "total": len(checks), "checks": checks}


if __name__ == "__main__":
    res = run_tests()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] == res["total"] else 1)
