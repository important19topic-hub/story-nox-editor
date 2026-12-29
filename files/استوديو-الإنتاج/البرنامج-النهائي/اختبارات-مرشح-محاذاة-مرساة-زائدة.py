#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح محاذاة مرساة زائدة (بلا بوابة محتجزة)."""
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


cand = load("ut_extra", "مرشح-محاذاة-مرساة-زائدة.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur, ratio=1.0, am=0.40, pk=16.0, mn=11.0):
    return {"start": float(start), "end": float(start + dur),
            "peak_excess_db": pk, "mean_excess_db": mn,
            "features": {"harmonicity": 0.85,
                         "f0_ratio_to_median": ratio,
                         "am_strength": am}}


# صمت تام: بلا قص ولا ادعاء همس، محاذاة مرفوضة وهمس unplaced
spans, sel = cand.propose_silence_cuts_extra_anchor(
    np.zeros(48000), 16000)
check("silence_no_cuts", spans == [])
check("silence_state_review_or_no_speech",
      sel["state"] in ("review", "no_speech"))
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_extra_anchor(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), 16000)
check("silence_align_rejected",
      meta["alignment_rejected"] is True)
check("silence_no_words", words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# تصنيف: زائدة نقية قصيرة+حدة منحرفة، مدمجة طويلة+am منخفض،
# حقيقية عادية، وقصيرة بنفس الحدة ليست زائدة
pool = [anchor(0, 3.1), anchor(4, 1.5, ratio=1.36, am=0.45),
        anchor(8, 3.0), anchor(12, 5.1, ratio=1.05, am=0.15),
        anchor(20, 3.2), anchor(24, 1.6, ratio=1.02, am=0.42),
        anchor(28, 3.0), anchor(32, 3.1)]
ann, audit = cand.classify_extra_anchors(pool, [6] * 6)
labels = [z["extra_anchor"]["label"] for z in ann]
check("extra_pure_classified", labels[1] == "extra_suspect")
check("merged_classified", labels[3] == "merged_suspect")
check("true_normal", labels[0] == "normal"
      and labels[2] == "normal")
check("short_same_pitch_not_extra", labels[5] != "extra_suspect")
check("audit_counts", audit["extra_suspect_count"] == 1
      and audit["merged_suspect_count"] == 1)

# استبعاد فقط إن بقيت مراسي كافية وليست أغلبية
kept, excluded = cand._dp_pool_selection(ann, 6)
check("extra_excluded_when_enough",
      len(excluded) == 1 and len(kept) == 7)
kept2, excluded2 = cand._dp_pool_selection(ann, 8)
check("extra_kept_when_needed",
      excluded2 == [] and len(kept2) == 8)

# DP يختار المدمجة الحقيقية لا الزائدة النقية
pool2 = [anchor(0, 3.1), anchor(7.6, 3.0),
         anchor(11.0, 1.5, ratio=1.36, am=0.45),
         anchor(15.2, 5.1, ratio=1.0, am=0.15),
         anchor(22.8, 3.1)]
ann2, _ = cand.classify_extra_anchors(pool2, [6] * 4)
dp_pool, exc2 = cand._dp_pool_selection(ann2, 4)
chosen, _best = cand._dp_extra([6] * 4, dp_pool, 30.0)
starts = [dp_pool[i]["start"] for i in chosen]
check("dp_picks_merged_not_extra",
      15.2 in starts and 11.0 not in starts)

# رفض غموض باقٍ: بديلان متماثلان تمامًا هامشهما صغير
pool3 = [anchor(0, 3.1), anchor(7.6, 3.1), anchor(15.2, 3.1)]
ann3, _ = cand.classify_extra_anchors(pool3, [6, 6])
ch3, best3 = cand._dp_extra([6, 6], ann3, 20.0)
alts = [cand._dp_extra([6, 6], ann3, 20.0, forbidden=i)[1]
        for i in ch3]
margin3 = best3 - max(alts)
check("ambiguity_margin_small_for_twins",
      margin3 < cand.AMBIGUITY_MARGIN)

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
