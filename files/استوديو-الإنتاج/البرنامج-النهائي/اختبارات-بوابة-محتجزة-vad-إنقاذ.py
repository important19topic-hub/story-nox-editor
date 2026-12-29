#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة لبوابة VAD المحتجزة والواجهة المحروسة.

لا تعيد تشغيل حالات البوابة (صارت مكشوفة بعد الحكم) ولا تضبط شيئًا؛
تفحص البصمة والبذور ومنطق الحكم على صفوف اصطناعية وحارس الدمج.
"""
import importlib.util
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
USED_SEEDS = {1, 2, 3, 4, 5, 7, 20271207, 20271220, 20270131, 20270214}
FROZEN_FP = "f88e3eebbe07fea9f3c2408360516443e5977047ac4a6fe19920c5d4fa257d60"


def load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    gate = load("gate_tests", "بوابة-محتجزة-vad-إنقاذ.py")
    guard = load("guard_tests", "واجهة-دمج-vad-منتقى-محروسة.py")
    checks = []

    def check(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)})

    check("fingerprint_frozen", gate.fingerprint() == FROZEN_FP,
          gate.fingerprint()[:12])
    seeds = [c[1] for c in gate.CASES]
    check("seeds_unique_and_unused",
          len(seeds) == len(set(seeds))
          and not (set(seeds) & USED_SEEDS), seeds)
    check("whisper33_collapse_cases_present",
          sum(1 for c in gate.CASES if c[2] == "collapse"
              and "whisper" in c[5]) >= 8)
    check("kinds_present",
          {c[2] for c in gate.CASES} == {"collapse", "clean", "noise_only"})
    # حتمية التوليد لنفس البذرة (فحص مولد لا ضبط)
    x1, t1, _ = gate.build_case(gate.CASES[0])
    x2, t2, _ = gate.build_case(gate.CASES[0])
    check("generator_deterministic",
          np.allclose(x1, x2) and t1 == t2 and np.abs(x1).max() <= 0.98)
    # منطق الحكم: صفوف اصطناعية كاملة النجاح يجب أن تنجح، وكسر واحد يفشل
    def row(kind, mode, collapsed, false, whisper=0.9):
        modes = {}
        for m in ("v5", "adaptive", "selected"):
            modes[m] = {"false_island_s": false if m != "v5" else 25.0,
                        "normal_cov": 1.0, "whisper33_cov": whisper,
                        "breath_island_cov": 0.0, "overlap_cov": 1.0,
                        "silence_proposals": 5, "silence_eaten_s": 0.0,
                        "proposals_only": True}
        return {"kind": kind, "selected_mode": mode,
                "v5_collapsed": collapsed, "modes": modes,
                "runtime_s": 1.0}
    good = ([row("collapse", "adaptive", True, 0.5) for _ in range(10)]
            + [row("clean", "v5", False, 0.1) for _ in range(5)]
            + [row("noise_only", "adaptive", True, 0.0) for _ in range(2)])
    check("judge_all_good_passes", gate.judge(good)["gate_pass"])
    bad = [dict(r) for r in good]
    bad[0] = row("collapse", "adaptive", True, 0.5, whisper=0.0)
    check("judge_whisper_zero_fails", not gate.judge(bad)["gate_pass"])
    # الواجهة المحروسة: البوابة فشلت => لا افتراضي، opt-in صريح فقط
    check("gate_not_passed_flag", guard.GATE_PASSED is False)
    rng = np.random.default_rng(424242)
    x = gate._colored(20 * gate.SR, rng, "fan") * 0.05
    off = guard.select_vad_mode_guarded(x, opt_in=False)
    check("guard_default_off_stays_v5",
          off["mode"] == "v5" and off["gate_passed"] is False
          and off["auto_delete"] is False and off["auto_apply"] is False)
    on = guard.select_vad_mode_guarded(x, opt_in=True)
    check("guard_optin_flags_review",
          on["needs_human_approval"] is True
          and "selector" in on and on["auto_apply"] is False,
          on.get("warning", ""))
    passed = sum(1 for c in checks if c["pass"])
    print(json.dumps({"passed": passed, "total": len(checks),
                      "checks": checks}, ensure_ascii=False, indent=1))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
