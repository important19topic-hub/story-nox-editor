#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح محاذاة شاملة وهمس أخفت (بلا بوابة محتجزة)."""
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


cand = load("ut_global", "مرشح-محاذاة-شاملة-وهمس-أخفت.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


# صمت تام: no_speech/review بلا قص ولا ادعاء همس
spans, sel = cand.propose_silence_cuts_global_whisper(
    np.zeros(48000), 16000)
check("silence_no_cuts", spans == [])
check("silence_state_review_or_no_speech",
      sel["state"] in ("review", "no_speech"))
check("whisper_claim_false", sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)

# محاذاة صمت: رفض معلن وهمس unplaced بلا توقيت
words, meta = cand.align_global_whisper(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), 16000)
check("silence_align_rejected", meta["alignment_rejected"] is True)
check("silence_no_words", words == [])
check("whisper_unplaced", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# حرس أخفت: قص فوق ضجيج أبيض عالٍ يُحظر كليًا
rng = np.random.default_rng(7)
noise = rng.normal(0, 0.2, 16000 * 6)
span = [{"proposed_cut": {"start": 1.0, "end": 4.0},
         "tier": "safe", "auto_delete": False,
         "auto_apply": False}]
kept, gmeta = cand.guard_silence_spans_faintest(noise, span, [])
check("faintest_guard_blocks_loud_noise", kept == [])
check("guard_threshold_minus50",
      gmeta["guard_fric_threshold_db"] == -50.0)

# تدقيق جزر: بنية واتساق قابلية القياس
audit = cand.audit_islands(noise, 16000)
check("audit_claim_false",
      audit["whisper_detection_claim"] is False)
check("audit_measurable_consistent",
      (not audit["coverage_deception_risk"])
      or audit["whisper_coverage_measurable"] is False)

# DP شامل: مراسي زائفة كثيرة، اختيار ترتيبي صحيح الموضع
pool = []
for i in range(30):
    pool.append({"start": float(i * 3), "end": float(i * 3 + 2.8),
                 "peak_excess_db": 12.0, "mean_excess_db": 8.0,
                 "features": {"harmonicity": 0.8}})
chosen, score = cand._dp_global([5, 5, 5, 5, 5, 5], pool, 90.0)
check("dp_global_picks_spread", chosen is not None
      and chosen[0] <= 3 and chosen[-1] >= 26
      and chosen == sorted(chosen))

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
