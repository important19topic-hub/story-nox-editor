#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""سلامة بوابة مرشح ذروة احتفاظ آمن: بصمة/بذور/نتائج/حكم."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
PASS = []


def check(name, cond, detail=""):
    PASS.append(bool(cond))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, detail))


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


spec = importlib.util.spec_from_file_location(
    "gate_safe_safety",
    os.path.join(HERE, "بوابة-مرشح-ذروة-احتفاظ-آمن.py"))
gate = importlib.util.module_from_spec(spec)
sys.modules["gate_safe_safety"] = gate
spec.loader.exec_module(gate)

fp_text = open(gate.FP_PATH, encoding="utf-8").read() \
    if os.path.exists(gate.FP_PATH) else ""
check("fingerprint_frozen_present",
      gate.fingerprint() in fp_text, gate.fingerprint()[:16])
check("candidate_hash_matches_frozen",
      sha(gate.CAND_PATH) in fp_text)
check("gate_hash_matches_frozen", sha(gate.GATE_PATH) in fp_text)
seeds = [c[1] for c in gate.CASES]
check("seeds_new_range_32",
      seeds == list(range(9942001, 9942033)), str(seeds[:3]))
check("criteria_retention_frozen",
      gate.CRITERIA["safe_regime_retention_frac_min"] == 0.80
      and gate.CRITERIA["eaten_total_max_s"] == 0.0)

res = read_json(gate.RESULTS_PATH) \
    if os.path.exists(gate.RESULTS_PATH) else {}
check("results_fingerprint_matches",
      res.get("fingerprint_sha256") == gate.fingerprint())
check("results_candidate_hash_matches",
      res.get("candidate_sha256") == sha(gate.CAND_PATH))
verd = res.get("verdict", {})
check("results_verdict_complete",
      verd.get("total") == len(gate.CRITERIA)
      and len(res.get("rows", [])) == 32,
      "%s/%s rows=%d" % (verd.get("passed"), verd.get("total"),
                         len(res.get("rows", []))))
fails = [c["name"] for c in verd.get("checks", [])
         if not c["pass"]]
print("فشل البوابة:", fails if fails else "لا شيء")
print("سلامة البوابة: %d/%d" % (sum(PASS), len(PASS)))
raise SystemExit(0 if all(PASS) else 1)
