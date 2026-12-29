#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""سلامة بوابة مرشح ذروة ضجيج لاحق: بصمة/بذور/نتائج/حكم.
فحص الاحتفاظ الفاشل انعكاس لفشل البوابة نفسه لا خلل سلامة."""
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, detail))


def sha(fn):
    with open(os.path.join(HERE, fn), "rb") as _f2_file:
        return hashlib.sha256(
                _f2_file.read()).hexdigest()


spec = importlib.util.spec_from_file_location(
    "gate_later_integrity", os.path.join(
        HERE, "بوابة-مرشح-ذروة-ضجيج-لاحق.py"))
gate = importlib.util.module_from_spec(spec)
sys.modules["gate_later_integrity"] = gate
spec.loader.exec_module(gate)

with open(os.path.join(
    HERE, "بصمة-بوابة-مرشح-ذروة-ضجيج-لاحق-قبل-التشغيل.txt"),
    encoding="utf-8") as _f2_file:
    fp = _f2_file.read()
with open(os.path.join(
    HERE, "نتائج-بوابة-مرشح-ذروة-ضجيج-لاحق.json"),
    encoding="utf-8") as _json_file:
    res = json.load(_json_file)

check("fingerprint_matches_freeze",
      gate.fingerprint() in fp
      and res["fingerprint_sha256"] == gate.fingerprint(),
      gate.fingerprint()[:16])
check("candidate_sha_unchanged_after_run",
      sha("مرشح-ذروة-ضجيج-لاحق.py") in fp
      and res["candidate_sha256"]
      == sha("مرشح-ذروة-ضجيج-لاحق.py"),
      sha("مرشح-ذروة-ضجيج-لاحق.py")[:16])
check("gate_sha_unchanged_after_run",
      sha("بوابة-مرشح-ذروة-ضجيج-لاحق.py") in fp
      and res["gate_sha256"] == sha("بوابة-مرشح-ذروة-ضجيج-لاحق.py"),
      sha("بوابة-مرشح-ذروة-ضجيج-لاحق.py")[:16])
seeds = [c[1] for c in gate.CASES]
check("seeds_new_range_28",
      seeds == list(range(9931001, 9931029)), str(seeds[:2]))
check("rows_28_verdict_29_of_30",
      len(res["rows"]) == 28
      and res["verdict"]["passed"] == 29
      and res["verdict"]["total"] == 30,
      "%d/%d" % (res["verdict"]["passed"],
                  res["verdict"]["total"]))
fails = [c["name"] for c in res["verdict"]["checks"]
         if not c["pass"]]
check("only_retention_failed",
      fails == ["safe_regime_retention"], str(fails))
eaten_after = sum(r["after"]["eaten_s"] for r in res["rows"])
eaten_before = sum(r["before"]["eaten_s"] for r in res["rows"])
check("eaten_zero_vs_incumbent",
      eaten_after == 0 and eaten_before > 0,
      "قائم %.3f مرشح %.3f" % (eaten_before, eaten_after))
check("proposals_only_all_rows",
      all(r["after"]["proposals_only"] for r in res["rows"]), "")

passed = sum(1 for _, ok in results if ok)
print("سلامة بوابة: %d/%d" % (passed, len(results)))
sys.exit(0 if passed == len(results) else 1)
