#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق ثاني (بلا بوابة محتجزة)."""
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


cand = load("ut_slip2", "مرشح-انزلاق-لاحق-ثاني.py")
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


spans, sel = cand.propose_silence_cuts_slip_later2(
    np.zeros(48000), 16000)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_slip_later2(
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
starts = [2 + 7.6 * i for i in range(N)]
pool = [anchor(s) for s in starts]
pairs = [(i, i) for i in range(N)]
a = cand.verify_slip_v2(pairs, pool, N, DUR)
check("good_full_passes", a["passed"] and a["points"] == 0)

# زائفة قوية كثيفة بين السطور لا تُفشل تعيينًا متماسكًا
pool_d = []
for s in starts:
    pool_d.append(anchor(s))
    pool_d.append(anchor(s + 3.9, dur=2.4))
pool_d.sort(key=lambda z: z["start"])
pairs_d = [(i, 2 * i) for i in range(N)]
a = cand.verify_slip_v2(pairs_d, pool_d, N, DUR)
check("dense_unused_strong_soft_only",
      a["passed"] and len(a["unexplained_strong_unused"]) >= 5)

# مدمجة رأسها ملوث: بداية مبكرة 1.1 ونهاية محاذية
pool_h = [anchor(s) for s in starts]
pool_h[7] = anchor(starts[7] - 1.1, dur=4.2,
                   label="merged_suspect")
a = cand.verify_slip_v2(pairs, pool_h, N, DUR)
check("head_merged_residual_detected", not a["passed"])
adj, trims = cand.decontaminate(pairs, pool_h, N, DUR)
check("head_merged_trimmed_to_lattice",
      len(trims) == 1 and trims[0]["kind"] == "head_merged_trim"
      and abs(adj[7]["start"] - starts[7]) <= 0.15
      and cand.verify_slip_v2(pairs, adj, N, DUR)["passed"])

# مدمجة ذيلها ملوث: بداية محاذية ومدة طويلة
pool_t = [anchor(s) for s in starts]
pool_t[4] = anchor(starts[4], dur=5.2, label="merged_suspect")
adj, trims = cand.decontaminate(pairs, pool_t, N, DUR)
check("tail_merged_trimmed",
      len(trims) == 1 and trims[0]["kind"] == "tail_merged_trim"
      and adj[4]["end"] - adj[4]["start"] <= 3.7)

# سطر محجوب أُسند لمرساة ببقية 1.28: الإصلاح يتخطاه
pool_m = [anchor(s) for i, s in enumerate(starts) if i != 4]
pool_m.insert(4, anchor(starts[4] + 1.28, dur=3.9))
pool_m.sort(key=lambda z: z["start"])
pairs_m = [(i, i) for i in range(N)]
a = cand.verify_slip_v2(pairs_m, pool_m, N, DUR)
check("offset_anchor_residual_detected", not a["passed"])
rep = cand.repair_assignment_v2(pairs_m, pool_m, N, DUR)
check("repair_skips_offset_line",
      rep is not None and all(i != 4 for i, _j in rep[0])
      and len(rep[0]) == 11
      and cand.verify_slip_v2(rep[0], pool_m, N, DUR)["passed"])

# انزلاق شامل: كل سطر على مرساة التالي
pool_u = [anchor(s) for s in starts]
pool_u.append(anchor(93.2, dur=1.5, label="extra_suspect"))
pairs_u = [(i, i + 1) for i in range(N)]
a = cand.verify_slip_v2(pairs_u, pool_u, N, DUR)
check("uniform_shift_detected", not a["passed"])
rep = cand.repair_assignment_v2(pairs_u, pool_u, N, DUR)
check("uniform_shift_repair",
      rep is not None and len(rep[0]) >= 11
      and cand.verify_slip_v2(rep[0], pool_u, N, DUR)["passed"])

# جزئي صحيح بذيل مفقود (ضجيج آخر الملف) مع زائفة قوية
pool_p = [anchor(s) for s in starts[:10]]
pool_p += [anchor(starts[i] + 3.9, dur=2.4) for i in range(6)]
pool_p.sort(key=lambda z: z["start"])
pairs_p = [(i, pool_p.index(anchor(starts[i])))
           if False else (i, [j for j, z in enumerate(pool_p)
                              if abs(z["start"] - starts[i]) < 0.01][0])
           for i in range(10)]
a = cand.verify_slip_v2(pairs_p, pool_p, N, DUR)
check("correct_partial_tail_missing_passes", a["passed"])

# تعيين ضئيل يفشل
a = cand.verify_slip_v2([(0, 0), (1, 1)], pool, N, DUR)
check("tiny_assignment_fails", not a["passed"])

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
