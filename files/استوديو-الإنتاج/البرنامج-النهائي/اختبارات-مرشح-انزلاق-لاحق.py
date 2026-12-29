#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق (بلا بوابة محتجزة)."""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(k, f):
    s = importlib.util.spec_from_file_location(
        k, os.path.join(HERE, f))
    m = importlib.util.module_from_spec(s)
    sys.modules[k] = m
    s.loader.exec_module(m)
    return m


cand = load("ut_slip", "مرشح-انزلاق-لاحق.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur=3.1, harm=0.85, pk=16.0, label="normal",
           rescued=False):
    return {"start": float(start), "end": float(start + dur),
            "peak_excess_db": pk, "mean_excess_db": 11.0,
            "event_suspect": rescued,
            "rescued_suspect": rescued,
            "features": {"harmonicity": harm,
                         "f0_ratio_to_median": 1.0,
                         "am_strength": 0.40},
            "extra_anchor": {
                "dur_s": dur, "f0_ratio_to_median": 1.0,
                "am_strength": 0.40,
                "extra_suspect": label == "extra_suspect",
                "merged_suspect": label == "merged_suspect",
                "label": label}}


# صمت: رفض وهمس unplaced بلا ادعاء ولا قص
spans, sel = cand.propose_silence_cuts_slip_later(
    np.zeros(48000), 16000)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_slip_later(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), 16000)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

N, DUR = 12, 96.0
true_starts = [2 + 7.6 * i for i in range(N)]

# تعيين سليم كامل يجتاز
pool = [anchor(s) for s in true_starts]
pairs = [(i, i) for i in range(N)]
a = cand.verify_absolute_slip(pairs, pool, N, DUR)
check("good_full_passes", a["passed"] and a["points"] < 3)

# جزئي صحيح: سطر 5 غير موضوع ومرساته القوية غير مستخدمة في موضعه
pairs_p = [(i, i) for i in range(N) if i != 5]
a = cand.verify_absolute_slip(pairs_p, pool, N, DUR)
check("correct_partial_unused_explained", a["passed"])

# انزلاق محجوب: سطر 3 أخذ مرساة 4 وتزحزح الباقي وذيل زائف قصير
pool_m = [anchor(s) for i, s in enumerate(true_starts) if i != 3]
pool_m.append(anchor(93.0, dur=1.4, label="extra_suspect"))
pairs_m = [(i, i) for i in range(N)]  # إسناد تسلسلي منزلق
a = cand.verify_absolute_slip(pairs_m, pool_m, N, DUR)
check("masked_slip_detected", not a["passed"]
      and a["first_anomaly_line"] is not None)
rep = cand.repair_assignment(pairs_m, pool_m, N, DUR)
check("masked_slip_repair_skips_line3",
      rep is not None and len(rep[0]) == 11
      and all(i != 3 for i, _j in rep[0])
      and cand.verify_absolute_slip(
          rep[0], pool_m, N, DUR)["passed"])

# مرساة زائفة مدخلة تضغط فاصلًا وتزحزح الباقي للخلف
pool_e = [anchor(s) for s in true_starts]
pool_e.insert(3, anchor(true_starts[2] + 3.5, dur=1.6,
                        label="merged_suspect"))
pairs_e = [(i, i) for i in range(N)]
a = cand.verify_absolute_slip(pairs_e, pool_e, N, DUR)
check("extra_anchor_slip_detected", not a["passed"])
rep = cand.repair_assignment(pairs_e, pool_e, N, DUR)
check("extra_anchor_repair_skips_anchor",
      rep is not None and len(rep[0]) == 12
      and all(j != 3 for _i, j in rep[0])
      and cand.verify_absolute_slip(
          rep[0], pool_e, N, DUR)["passed"])

# انزلاق شامل موحد: كل سطر على مرساة التالي ومرساة قوية عند الرأس
pool_u = [anchor(s) for s in true_starts]
pool_u.append(anchor(93.2, dur=1.5, label="extra_suspect"))
pairs_u = [(i, i + 1) for i in range(N)]
a = cand.verify_absolute_slip(pairs_u, pool_u, N, DUR)
check("uniform_shift_detected", not a["passed"]
      and len(a["unexplained_strong_unused"]) >= 1)
rep = cand.repair_assignment(pairs_u, pool_u, N, DUR)
check("uniform_shift_repair",
      rep is not None and len(rep[0]) >= 11
      and cand.verify_absolute_slip(
          rep[0], pool_u, N, DUR)["passed"])

# مرساة ضعيفة منقذة محليًا وباقي السطور سليمة
pool_w = [anchor(s) for s in true_starts]
pool_w[2] = anchor(true_starts[2] + 4.3, dur=1.57, harm=0.36,
                   label="rescued_suspect", rescued=True)
a = cand.verify_absolute_slip(pairs, pool_w, N, DUR)
check("weak_chosen_detected", not a["passed"]
      and len(a["weak_chosen"]) == 1)
rep = cand.repair_assignment(pairs, pool_w, N, DUR)
check("weak_chosen_repair_drops_line",
      rep is not None and len(rep[0]) == 11
      and cand.verify_absolute_slip(
          rep[0], pool_w, N, DUR)["passed"])

# ذيل طويل + فواصل مضغوطة (صورة ramp المكشوفة)
starts_r = [2.0, 9.77, 17.27, 20.72, 24.72, 32.52, 35.92,
            40.19, 47.43, 55.32, 62.53, 70.54]
pool_r = [anchor(s, dur=3.0) for s in starts_r]
a = cand.verify_absolute_slip(pairs, pool_r, N, DUR)
check("ramp_like_tail_compressed_detected",
      not a["passed"] and a["tail_gap_s"] > 15)

# تعيين ضئيل لا يجتاز
a = cand.verify_absolute_slip([(0, 0), (1, 1)], pool, N, DUR)
check("tiny_assignment_fails", not a["passed"])

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
