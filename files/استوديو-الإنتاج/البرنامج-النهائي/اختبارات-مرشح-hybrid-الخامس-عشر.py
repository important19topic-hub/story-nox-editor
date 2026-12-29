#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرشح الخامس عشر: ذاتية على مكشوف (متوسط
مقلّم لأربع عائلات محاذاة يحسّن أسوأ/متوسط MAE خطط
بوابتي الثالث عشر والرابع عشر المكشوفتين، أزواج كل
البوابات المكشوفة مطابقة للرابع عشر حرفيًا فلا كسر
مو X/قرابة/لون/طقس، تفويض حرفي للمراسي والهمس) +
اتساق بوابته المحتجزة (بصمة مجمدة قبل التشغيل وبصمة
مرشح/حكم موثق/لا حذف آلي) + بذور جديدة غير مستخدمة
في ملفات أخرى + واجهة اقتراحات فقط. مهما كانت نتيجة
البوابة لا فرض افتراضي لكون البيانات مركبة؛ الدمج
--opt-in صريح فقط بمساعدة تذكر النتيجة بصدق."""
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
    fifteenth = _load("tests_fifteenth",
                      "مرشح-hybrid-الخامس-عشر.py")
    gate = _load("tests_fifteenth_gate",
                 "بوابة-مرشح-hybrid-الخامس-عشر.py")
    cand = fifteenth.run_tests()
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
    own = {"بوابة-مرشح-hybrid-الخامس-عشر.py",
           "اختبارات-مرشح-hybrid-الخامس-عشر.py",
           "بصمة-بوابة-مرشح-hybrid-الخامس-عشر-قبل-التشغيل.txt",
           "نتائج-بوابة-مرشح-hybrid-الخامس-عشر.json",
           "تقرير-بوابة-مرشح-hybrid-الخامس-عشر.txt"}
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

    det = fifteenth.detect_retakes_fifteenth(sents([
        "كنت أظن الصوت من السطح",
        "طلع الصوت من القبو مو من السطح",
        "لقيت كوخا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي"]))
    checks.append({
        "name": "proposals_only_dwelling_mo_x_safe",
        "pass": det["auto_delete"] is False
        and det["auto_apply"] is False
        and [p["first_index"] for p in det["proposals"]] == [2]
        and all(p["auto_delete"] is False
                and p["auto_apply"] is False
                for p in det["proposals"]),
        "detail": str([p["first_index"]
                       for p in det["proposals"]])})
    h = fifteenth.pair_similarity_fifteenth(
        "كان جو السهل ضبابي والهواء بارد",
        "كان جو السهل مغبر والهواء حار")
    checks.append({
        "name": "weather_guard_kept",
        "pass": h["score"] < 0.55,
        "detail": str(h["score"])})
    passed = sum(c["pass"] for c in checks)
    print(json.dumps({"passed": passed, "total": len(checks),
                      "all_pass": passed == len(checks),
                      "checks": checks,
                      "candidate": {"passed": cand["passed"],
                                    "total": cand["total"],
                                    "exposed_align":
                                        cand["exposed_align"]},
                      "gate_consistency": cons},
                     ensure_ascii=False, indent=1))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
