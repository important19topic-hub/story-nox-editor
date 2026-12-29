#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق عاشر (بلا بوابة محتجزة).

قصير عند حافة بلا جار بعدي/قبلي محاذٍ لخانة مستقرأة يُسقط
إلى مراجعة ولو بلا وسم زائدة، وكامل المدة عند الحافة وقصير
محصور بين جارين وقصير حافة بعيد عن الخانة لا يُمس، وحد
الموضوع الأدنى ونواة ناقصة، صمت/همس/اقتراحات فقط.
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


cand = load("ut_slip10", "مرشح-انزلاق-لاحق-عاشر.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur=3.1, harm=0.85, pk=16.0, extra=False, **kw):
    z = {"start": float(start), "end": float(start + dur),
         "peak_excess_db": pk, "mean_excess_db": 11.0,
         "event_suspect": False, "rescued_suspect": False,
         "features": {"harmonicity": harm,
                      "f0_ratio_to_median": 1.0,
                      "am_strength": 0.40},
         "extra_anchor": {
             "dur_s": dur, "f0_ratio_to_median": 1.0,
             "am_strength": 0.40, "extra_suspect": extra,
             "merged_suspect": False,
             "label": "extra_suspect" if extra else "normal"}}
    z.update(kw)
    return z


spans, sel = cand.propose_silence_cuts_slip_later10(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later10(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# أساس: 6 سطور بفواصل 9، أقران ~3.1، خانة سطر5 المستقرأة 47
N, DUR = 6, 58.0
starts = [2.0, 11.0, 20.0, 29.0, 38.0, 47.0]


def base_pool():
    return [anchor(s) for s in starts]


# 1) قصير زائدة عند آخر سطر محاذٍ للخانة: إسقاط (آلية التاسع)
pool = base_pool()
pool[5] = anchor(46.8, dur=1.65, extra=True)  # 0.53×الأقران
cur, dropped = cand.guard_edge_short_v10(
    [(i, i) for i in range(6)], pool, N, DUR)
check("edge_short_extra_dropped",
      [d["line"] for d in dropped] == [5]
      and dropped[0]["side"] == "no_after"
      and 5 not in dict(cur) and len(cur) == 5)

# 2) قصير بلا أي وسم عند الحافة: إسقاط أيضًا (نفس الطبقة)
pool = base_pool()
pool[5] = anchor(47.1, dur=1.7)
cur, dropped = cand.guard_edge_short_v10(
    [(i, i) for i in range(6)], pool, N, DUR)
check("edge_short_untagged_dropped",
      [d["line"] for d in dropped] == [5]
      and dropped[0]["extra_suspect"] is False)

# 3) قصير عند أول سطر بلا جار قبلي: إسقاط
pool = base_pool()
pool[0] = anchor(2.1, dur=1.6)
cur, dropped = cand.guard_edge_short_v10(
    [(i, i) for i in range(6)], pool, N, DUR)
check("edge_short_first_dropped",
      [d["line"] for d in dropped] == [0]
      and dropped[0]["side"] == "no_before")

# 4) كامل المدة عند الحافة: لا مساس
pool = base_pool()
cur, dropped = cand.guard_edge_short_v10(
    [(i, i) for i in range(6)], pool, N, DUR)
check("edge_full_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 5) قصير محصور بين جارين (استيفاء لا استقراء): لا مساس
pool = base_pool()
pool[3] = anchor(29.0, dur=1.6, extra=True)
cur, dropped = cand.guard_edge_short_v10(
    [(i, i) for i in range(6)], pool, N, DUR)
check("interior_short_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 6) قصير حافة بعيد عن الخانة المستقرأة >0.40: لا مساس هنا
pool = base_pool()
pool[5] = anchor(44.0, dur=1.6, extra=True)
cur, dropped = cand.guard_edge_short_v10(
    [(i, i) for i in range(6)], pool, N, DUR)
check("edge_short_far_from_slot_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 7) حدّي فوق عتبة القصير بقليل (0.68×): لا مساس
pool = base_pool()
pool[5] = anchor(46.9, dur=2.1, extra=True)
cur, dropped = cand.guard_edge_short_v10(
    [(i, i) for i in range(6)], pool, N, DUR)
check("above_short_frac_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 8) حافة موضوع جزئي: آخر موضوع سطر4 من 6 وقصير محاذٍ
pool = base_pool()
pool[4] = anchor(38.1, dur=1.6)
cur, dropped = cand.guard_edge_short_v10(
    [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)], pool, N, DUR)
check("partial_edge_short_dropped",
      [d["line"] for d in dropped] == [4] and len(cur) == 4)

# 9) نواة ناقصة <4: لا مساس
pool = base_pool()
pool[5] = anchor(46.8, dur=1.65, extra=True)
cur, dropped = cand.guard_edge_short_v10(
    [(3, 3), (4, 4), (5, 5)], pool, N, DUR)
check("insufficient_core_no_touch",
      dropped == [] and len(cur) == 3)

# 10) الإسقاط لا ينزل تحت حد الموضوع الأدنى
pool = [anchor(s) for s in
        [2.0, 9.6, 17.2, 24.8, 32.4, 40.0, 47.6, 55.2,
         62.8, 70.4, 78.0, 85.6]]
pool[11] = anchor(85.4, dur=1.65, extra=True)
# حد أدنى لـ12 سطرًا = 5، والإسقاط من 5 ينزل إلى 4 فيُمنع
cur, dropped = cand.guard_edge_short_v10(
    [(7, 7), (8, 8), (9, 9), (10, 10), (11, 11)],
    pool, 12, 96.0)
check("drop_respects_min_placed",
      dropped == [] and len(cur) == 5)

passed = sum(checks.values())
print("وحدة عاشر %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
