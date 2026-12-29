#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انهيار أعمق لاحق (بلا بوابة محتجزة)."""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(k, f):
    s = importlib.util.spec_from_file_location(
        k, os.path.join(HERE, f))
    m = importlib.util.module_from_spec(s)
    sys.modules[k] = m
    s.loader.exec_module(m)
    return m


cand = load("ut_deeper", "مرشح-انهيار-أعمق-لاحق.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur, suspect=False, ratio=1.0, am=0.40,
           harm=0.85, pk=16.0, label="normal"):
    return {"start": float(start), "end": float(start + dur),
            "peak_excess_db": pk, "mean_excess_db": 11.0,
            "event_suspect": suspect,
            "suspect_reasons": ["اختبار"] if suspect else [],
            "features": {"harmonicity": harm,
                         "f0_ratio_to_median": ratio,
                         "am_strength": am},
            "extra_anchor": {
                "dur_s": dur, "f0_ratio_to_median": ratio,
                "am_strength": am, "extra_suspect": False,
                "merged_suspect": label == "merged_suspect",
                "label": label}}


# صمت: بلا قص/ادعاء، محاذاة مرفوضة وهمس unplaced
spans, sel = cand.propose_silence_cuts_collapse_deeper(
    np.zeros(48000), 16000)
check("silence_no_cuts", spans == [])
check("silence_state_review_or_no_speech",
      sel["state"] in ("review", "no_speech"))
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_collapse_deeper(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), 16000)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# تدقيق خداع v2: ذروة+جزر كثيفة = غير قابلة للقياس وحظر قص
pool_many = [anchor(i * 4, 3.0) for i in range(20)]
da = cand.deception_audit_v2(
    {"island_coverage_frac": 0.60,
     "anchor_coverage_frac": 0.20,
     "coverage_deception_risk": True,
     "fric_floor_p50_db": -10.0}, pool_many, 8, 12)
check("deception_v2_unmeasurable",
      da["deception_score_v2"] >= 4
      and da["whisper_coverage_measurable"] is False
      and da["whisper_detection_claim"] is False)
check("deception_v2_cut_block", da["deception_cut_block"] is True)
da2 = cand.deception_audit_v2(
    {"island_coverage_frac": 0.30,
     "anchor_coverage_frac": 0.28,
     "coverage_deception_risk": False,
     "fric_floor_p50_db": -55.0},
    [anchor(i * 8, 3.1) for i in range(12)], 0, 12)
check("clean_deception_low",
      da2["deception_score_v2"] < 4
      and da2["whisper_coverage_measurable"] is True
      and da2["deception_cut_block"] is False)

# تقسيم وادٍ: قطعتان صاخبتان بينهما صمت عميق
rng = np.random.default_rng(11)
x = np.zeros(16000 * 10)
x[0:int(1.4 * 16000)] = rng.normal(0, 0.25, int(1.4 * 16000))
x[int(1.7 * 16000):int(4.8 * 16000)] = rng.normal(
    0, 0.25, int(3.1 * 16000))
z = anchor(0, 4.8, am=0.15, label="merged_suspect")
pieces = cand._valley_split(z, x, 16000)
check("valley_split_two_pieces",
      pieces is not None and len(pieces) == 2
      and pieces[1]["start"] > 1.2)
x2 = rng.normal(0, 0.25, int(4.8 * 16000))
check("no_valley_no_split",
      cand._valley_split(z, np.pad(x2, (0, 16000 * 6)),
                         16000) is None)

# DP جزئي: 5 مراسي منتظمة لـ6 سطور يضع 5 لا صفر
pool5 = [anchor(i * 8, 3.1) for i in range(5)]
pairs, _total = cand._partial_dp([6] * 6, pool5, 52.0)
check("partial_places_five_of_six", len(pairs) == 5)
ok, reasons, verify = cand.verify_partial(pairs, pool5, 52.0, 6)
check("partial_verify_ok", ok is True and reasons == [])
# ضجيج بلا مراسي: لا وضع
pairs0, _t0 = cand._partial_dp([6] * 6, [], 52.0)
check("partial_empty_pool_no_place", pairs0 == [])
# مراسي ضعيفة الدرجة لا توضع
pool_weak = [anchor(i * 8, 1.0, harm=0.3, pk=3.0)
             for i in range(6)]
pairs_w, _tw = cand._partial_dp([6] * 6, pool_weak, 52.0)
check("partial_weak_anchors_not_placed", len(pairs_w) < 3)
# تحقق جزئي يرفض نسبة موضوع ضئيلة
ok2, reasons2, _v2 = cand.verify_partial(
    [(0, 0)], pool5, 52.0, 12)
check("partial_verify_rejects_tiny", ok2 is False and reasons2)

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
