#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق رابع (بلا بوابة محتجزة).

تعيين جزئي منزلق بخطوة كاملة يُعلَّم غموضًا، وطوره الصحيح
يمر، وجزئي سليم بمقدمة/ذيل لا يُعلَّم، وكامل لا يُختبر
للإزاحة، وغامض فعلًا بلا دليل طرفي يُرفض تدقيقيًا.
"""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))


def load(k, f):
    s = importlib.util.spec_from_file_location(
        k, os.path.join(HERE, f))
    m = importlib.util.module_from_spec(s)
    sys.modules[k] = m
    s.loader.exec_module(m)
    return m


cand = load("ut_slip4", "مرشح-انزلاق-لاحق-رابع.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur=3.1, harm=0.85, pk=16.0):
    return {"start": float(start), "end": float(start + dur),
            "peak_excess_db": pk, "mean_excess_db": 11.0,
            "event_suspect": False, "rescued_suspect": False,
            "features": {"harmonicity": harm,
                         "f0_ratio_to_median": 1.0,
                         "am_strength": 0.40},
            "extra_anchor": {
                "dur_s": dur, "f0_ratio_to_median": 1.0,
                "am_strength": 0.40, "extra_suspect": False,
                "merged_suspect": False, "label": "normal"}}


spans, sel = cand.propose_silence_cuts_slip_later4(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_slip_later4(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# مشهد peak_fan_long المجرّد: 6 سطور، مراسي حقيقية عند
# 2/10.8/19.6/28.4/37.2/46 (فاصل 8.8)، مرساة مدمجة قوية
# عند 2.9 بديلة عن الأولى، والمنزلق يضع سطور1-3 على
# مراسي الحقيقية 2-4 (19.6/28.4/37.2) فيمر v2/v3 نسبيًا
N, DUR = 6, 52.0
pool = [anchor(2.92, dur=4.84), anchor(9.75, dur=0.77),
        anchor(17.68, dur=3.45), anchor(26.75, dur=2.91),
        anchor(35.66, dur=3.27), anchor(47.07, dur=1.07),
        anchor(51.01, dur=0.93)]
pool[1]["rescued_suspect"] = True
pool[6]["rescued_suspect"] = True
slipped = [(1, 2), (2, 3), (3, 4)]
correct = [(2, 2), (3, 3), (4, 4)]
a_slip = cand.verify_slip_v4(slipped, pool, N, DUR)
a_corr = cand.verify_slip_v4(correct, pool, N, DUR)
check("step_slipped_partial_flagged_ambiguous",
      not a_slip["passed"] and a_slip["step_shift_ambiguous"])
check("correct_phase_partial_passes",
      a_corr["passed"]
      and not a_corr["step_shift_ambiguous"])
check("explain_prefers_correct_phase",
      a_corr["explain"]["score"]
      > a_slip["explain"]["score"] + 3.0)
check("slipped_leaves_unexplained_strong",
      len(a_slip["explain"]["unexplained_strong"]) >= 1
      and len(a_corr["explain"]["unexplained_strong"]) == 0)

# جزئي سليم بادئة: سطور0-2 على مراسيها، بديل +1 يبدأ
# متأخرًا طوريًا فلا غموض
pool2 = [anchor(2.0), anchor(10.8), anchor(19.6),
         anchor(28.4), anchor(37.2), anchor(46.0)]
a_pre = cand.verify_slip_v4(
    [(0, 0), (1, 1), (2, 2)], pool2, N, DUR)
check("healthy_prefix_partial_passes", a_pre["passed"])

# جزئي سليم لاحقة: سطور3-5 على مراسيها
a_suf = cand.verify_slip_v4(
    [(3, 3), (4, 4), (5, 5)], pool2, N, DUR)
check("healthy_suffix_partial_passes", a_suf["passed"])

# كامل سليم يمر ولا يُختبر للإزاحة
a_full = cand.verify_slip_v4(
    [(i, i) for i in range(N)], pool2, N, DUR)
check("full_assignment_passes_no_shift_test",
      a_full["passed"]
      and a_full["shift_alternatives_passing"] == [])

# غامض فعلًا: جزئي أوسط بلا مراسي طرفية تفسر الطور
# وطوره عند نصف فاصل، بديلاه يمران بتفسير متقارب
pool3 = [anchor(22.0), anchor(30.8), anchor(39.6)]
a_amb = cand.verify_slip_v4(
    [(2, 0), (3, 1), (4, 2)], pool3, N, DUR)
check("truly_ambiguous_partial_flagged",
      a_amb["step_shift_ambiguous"] and not a_amb["passed"])

# بدائل الإزاحة تحترم الحدود وعدم التكرار
alts = cand.shift_alternatives([(0, 0), (1, 1), (2, 2)], N)
check("shift_alternatives_bounded_unique",
      all(0 <= i < N for _n, c in alts for i, _j in c)
      and len({tuple(c) for _n, c in alts}) == len(alts))

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
