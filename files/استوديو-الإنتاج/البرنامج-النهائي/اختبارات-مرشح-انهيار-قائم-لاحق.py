#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انهيار قائم لاحق (بلا بوابة محتجزة)."""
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


cand = load("ut_collapse", "مرشح-انهيار-قائم-لاحق.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur, suspect=False, ratio=1.0, am=0.40,
           harm=0.85, pk=16.0):
    return {"start": float(start), "end": float(start + dur),
            "peak_excess_db": pk, "mean_excess_db": 11.0,
            "event_suspect": suspect,
            "suspect_reasons": ["اختبار"] if suspect else [],
            "features": {"harmonicity": harm,
                         "f0_ratio_to_median": ratio,
                         "am_strength": am}}


# صمت: بلا قص/ادعاء، محاذاة مرفوضة وهمس unplaced
spans, sel = cand.propose_silence_cuts_collapse_later(
    np.zeros(48000), 16000)
check("silence_no_cuts", spans == [])
check("silence_state_review_or_no_speech",
      sel["state"] in ("review", "no_speech"))
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_collapse_later(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), 16000)
check("silence_align_rejected", meta["alignment_rejected"] is True)
check("silence_no_words", words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# تدقيق انهيار: خداع+ندرة = شديد وتغطية غير قابلة للقياس
ca = cand.collapse_audit(
    {"island_coverage_frac": 0.58, "anchor_coverage_frac": 0.09,
     "coverage_deception_risk": True,
     "fric_floor_p50_db": -17.7}, 8, 22, 46)
check("collapse_severe_flagged", ca["collapse_severe"] is True)
check("collapse_whisper_unmeasurable",
      ca["whisper_coverage_measurable"] is False
      and ca["whisper_detection_claim"] is False)
ca2 = cand.collapse_audit(
    {"island_coverage_frac": 0.30, "anchor_coverage_frac": 0.28,
     "coverage_deception_risk": False,
     "fric_floor_p50_db": -48.0}, 14, 1, 12)
check("clean_no_collapse", ca2["collapse_risk"] is False
      and ca2["whisper_coverage_measurable"] is True)

# إنقاذ عند الندرة فقط: نظيفة كافية => مشتبهة لا تدخل
pool_ok = [anchor(i * 8, 3.1) for i in range(6)] + [
    anchor(50, 1.4, suspect=True, harm=0.35)]
pool, audit = cand.build_dp_pool(pool_ok, [6] * 4,
                                 np.zeros(16000 * 60), 16000)
check("no_rescue_when_enough",
      audit["scarcity"] is False
      and audit["rescued_suspect_count"] == 0)
pool_scarce = [anchor(0, 3.1), anchor(8, 3.0),
               anchor(16, 3.2, suspect=True, harm=0.48),
               anchor(24, 3.0, suspect=True, harm=0.50)]
pool2, audit2 = cand.build_dp_pool(pool_scarce, [6] * 4,
                                   np.zeros(16000 * 40), 16000)
check("rescue_when_scarce",
      audit2["scarcity"] is True
      and audit2["rescued_suspect_count"] == 2
      and len(pool2) == 4)
check("suspect_penalty_positive", all(
    z.get("suspect_penalty", 0) > 0 for z in pool2
    if z.get("rescued_suspect")))

# تقسيم مدمجة طويلة عند الندرة
rng = np.random.default_rng(7)
x = rng.normal(0, 0.01, 16000 * 40)
x[0:int(9.5 * 16000)] += rng.normal(0, 0.2, int(9.5 * 16000))
pool_long = [anchor(0, 9.5), anchor(16, 3.0)]
pool3, audit3 = cand.build_dp_pool(pool_long, [6] * 4, x, 16000)
check("long_anchor_split_when_scarce",
      audit3["split_extra_pieces"] >= 1
      and any(z.get("split_piece") for z in pool3))

# DP فجوات: يختار المنتظمة لا المكدسة في ذروة
pool_gap = [anchor(0, 3.1), anchor(7.6, 3.0), anchor(15.2, 3.1),
            anchor(16.0, 3.0), anchor(22.8, 3.1)]
ann, _ = cand._prevmod().classify_extra_anchors(pool_gap, [6] * 4)
chosen, _best = cand._dp_gap([6] * 4, ann, 30.0)
starts = [ann[i]["start"] for i in chosen]
check("gap_dp_picks_regular", starts == [0.0, 7.6, 15.2, 22.8])

# غموض توأم: هامش صغير يبقى
pool_twin = [anchor(0, 3.1), anchor(7.6, 3.1), anchor(15.2, 3.1)]
ann_t, _ = cand._prevmod().classify_extra_anchors(
    pool_twin, [6, 6])
ch, best = cand._dp_gap([6, 6], ann_t, 20.0)
alts = [cand._dp_gap([6, 6], ann_t, 20.0, forbidden=i)[1]
        for i in ch]
check("ambiguity_margin_small_for_twins",
      best - max(alts) < cand.AMBIGUITY_MARGIN)

# تحقق انهيار: مشتبهة أغلبية أو توافقية منهارة ترفض
bad = [dict(anchor(i * 8, 3.0, harm=0.30), rescued_suspect=True)
       for i in range(6)]
ok, reasons, _v = cand.verify_chosen(bad, 52.0)
check("verify_rejects_suspect_majority", ok is False and reasons)
good = [anchor(i * 8, 3.0) for i in range(6)]
for z in good:
    z["extra_anchor"] = {"extra_suspect": False}
ok2, reasons2, _v2 = cand.verify_chosen(good, 52.0)
check("verify_accepts_regular", ok2 is True and reasons2 == [])

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
