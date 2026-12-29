#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح الرابع عشر: ذاتية على مكشوف (إكمال فئة السكن العام كوخ/بيت/منزل/دار/
مسكن دون كسر مو X/قرابة/لون/طقس/مكان مميز، أزواج
البوابات المكشوفة بلا تراجع FP عن الثالث عشر وإصلاح FN) + اتساق بوابته
المحتجزة (بصمة مجمدة قبل التشغيل وبصمة مرشح/حكم موثق/لا
حذف آلي) + بذور جديدة غير مستخدمة في ملفات أخرى + واجهة
اقتراحات فقط. مهما كانت نتيجة البوابة لا فرض افتراضي لكون
البيانات مركبة؛ الدمج --opt-in صريح فقط بمساعدة تذكر
النتيجة بصدق."""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    fourteenth = _load("tests_fourteenth",
                       "مرشح-hybrid-الرابع-عشر.py")
    gate = _load("tests_fourteenth_gate",
                 "بوابة-مرشح-hybrid-الرابع-عشر.py")
    cand = fourteenth.run_tests()
    cons = gate.run_consistency_tests()
    checks = [
        {"name": "candidate_self_tests_exposed",
         "pass": cand["all_pass"],
         "detail": f"{cand['passed']}/{cand['total']}"},
        {"name": "gate_consistency",
         "pass": cons["all_pass"],
         "detail": f"{cons['passed']}/{cons['total']} "
                   f"gate_passed={cons.get('gate_passed')}"},
    ]
    # بذور البوابة لا تظهر في ملفات أخرى
    seeds = [str(v["seed"]) for v in gate.GATE_PLANS.values()] \
        + [str(c[1]) for c in gate.AUDIO_CASES]
    own = {"بوابة-مرشح-hybrid-الرابع-عشر.py",
           "اختبارات-مرشح-hybrid-الرابع-عشر.py",
           "بصمة-بوابة-مرشح-hybrid-الرابع-عشر-قبل-التشغيل.txt",
           "نتائج-بوابة-مرشح-hybrid-الرابع-عشر.json",
           "تقرير-بوابة-مرشح-hybrid-الرابع-عشر.txt"}
    hits = []
    for fn in os.listdir(HERE):
        if fn in own or not fn.endswith((".py", ".txt", ".json")):
            continue
        try:
            with open(os.path.join(HERE, fn),
                        encoding="utf-8", errors="ignore") as _f2_file:
                body = _f2_file.read()
        except OSError:
            continue
        for seed in seeds:
            if seed in body:
                hits.append((fn, seed))
    checks.append({"name": "gate_seeds_unused_elsewhere",
                   "pass": not hits, "detail": str(hits)[:300]})

    def sents(rows):
        return [{"start": i * 3.0, "end": i * 3.0 + 2.0,
                 "text": t} for i, t in enumerate(rows)]

    det = fourteenth.detect_retakes_fourteenth(sents([
        "كنت أظن الصوت من السطح",
        "لا لحظة مو القبو",
        "طلع الصوت من القبو مو من السطح",
        "لقيت كوخا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي"]))
    checks.append({
        "name": "proposals_only_fn_fixed_mo_x_safe",
        "pass": det["auto_delete"] is False
        and det["auto_apply"] is False
        and [p["first_index"] for p in det["proposals"]] == [3]
        and all(p["auto_delete"] is False
                and p["auto_apply"] is False
                for p in det["proposals"]),
        "detail": str([p["first_index"]
                       for p in det["proposals"]])})
    h = fourteenth.pair_similarity_fourteenth(
        "لقيت قصرا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي")
    checks.append({
        "name": "palace_place_still_guarded",
        "pass": h["score"] < 0.55
        and not h.get("dwelling_exemption"),
        "detail": str(h["score"])})
    passed = sum(c["pass"] for c in checks)
    print(json.dumps({"passed": passed, "total": len(checks),
                      "all_pass": passed == len(checks),
                      "checks": checks,
                      "candidate": {"passed": cand["passed"],
                                    "total": cand["total"]},
                      "gate_consistency": cons},
                     ensure_ascii=False, indent=1))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
