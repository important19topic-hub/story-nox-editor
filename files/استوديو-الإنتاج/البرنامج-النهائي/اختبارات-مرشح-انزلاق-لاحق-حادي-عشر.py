#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق حادٍ عشر (بلا محتجزة).

قصير مشتبه الوسم (زائدة/منقذة/حدث) عند آخر الموضوع بلا
جار بعدي يُسقط ولو بعد عن الخانة المستقرأة >0.40ث،
وقصير بلا وسم بعيد وكامل مشتبه ومحصور بين جارين وأول
الموضوع البعيد لا يُمس بهذا الحارس، وحد الموضوع الأدنى
ونواة ناقصة، صمت/همس/اقتراحات فقط.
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


cand = load("ut_slip11", "مرشح-انزلاق-لاحق-حادي-عشر.py")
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


spans, sel = cand.propose_silence_cuts_slip_later11(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later11(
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


# 1) قصير منقذة/حدث بعيد عن الخانة عند آخر سطر: إسقاط
# (آلية صامتة العاشر: بعد 0.775ث لم يمسها حارس المحاذاة)
pool = base_pool()
pool[5] = anchor(46.2, dur=1.48, rescued_suspect=True,
                 event_suspect=True)  # 0.48×الأقران، بعد 0.8
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("trailing_short_rescued_event_far_dropped",
      [d["line"] for d in dropped] == [5]
      and dropped[0]["side"] == "no_after"
      and dropped[0]["slot_dist_s"] > 0.40
      and dropped[0]["rescued_suspect"] is True
      and dropped[0]["event_suspect"] is True
      and 5 not in dict(cur) and len(cur) == 5)

# 2) قصير زائدة بعيد جدًا عن الخانة: إسقاط (لا حد للبعد)
pool = base_pool()
pool[5] = anchor(43.5, dur=1.6, extra=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("trailing_short_extra_very_far_dropped",
      [d["line"] for d in dropped] == [5]
      and dropped[0]["slot_dist_s"] > 3.0)

# 3) قصير مشتبه محاذٍ للخانة: إسقاط أيضًا (أي بعد)
pool = base_pool()
pool[5] = anchor(47.1, dur=1.6, event_suspect=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("trailing_short_suspect_aligned_dropped",
      [d["line"] for d in dropped] == [5]
      and dropped[0]["slot_dist_s"] <= 0.40)

# 4) قصير بلا أي وسم بعيد عن الخانة: لا مساس بهذا الحارس
pool = base_pool()
pool[5] = anchor(44.0, dur=1.6)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("trailing_short_untagged_far_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 5) كامل المدة مشتبه الوسم عند الذيل: لا مساس
pool = base_pool()
pool[5] = anchor(44.0, dur=3.1, rescued_suspect=True,
                 event_suspect=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("trailing_full_suspect_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 6) قصير مشتبه محصور بين جارين: لا مساس
pool = base_pool()
pool[3] = anchor(27.0, dur=1.6, extra=True,
                 rescued_suspect=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("interior_short_suspect_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 7) قصير مشتبه عند أول الموضوع بعيد عن الخانة: لا مساس
# بهذا الحارس (ذيل بلا جار بعدي فقط كما وُثّق الخيط)
pool = base_pool()
pool[0] = anchor(4.5, dur=1.6, extra=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("leading_short_suspect_far_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 8) حدّي فوق عتبة القصير بقليل (0.68×) مشتبه: لا مساس
pool = base_pool()
pool[5] = anchor(44.0, dur=2.1, extra=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, N, DUR)
check("above_short_frac_suspect_no_touch",
      cur == [(i, i) for i in range(6)] and dropped == [])

# 9) ذيل موضوع جزئي: آخر موضوع سطر4 من 6 وقصير مشتبه بعيد
pool = base_pool()
pool[4] = anchor(36.0, dur=1.6, rescued_suspect=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)], pool, N, DUR)
check("partial_trailing_short_suspect_dropped",
      [d["line"] for d in dropped] == [4] and len(cur) == 4)

# 10) نواة ناقصة <4: لا مساس
pool = base_pool()
pool[5] = anchor(44.0, dur=1.6, extra=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(3, 3), (4, 4), (5, 5)], pool, N, DUR)
check("insufficient_core_no_touch",
      dropped == [] and len(cur) == 3)

# 11) الإسقاط لا ينزل تحت حد الموضوع الأدنى
pool = [anchor(s) for s in
        [2.0, 9.6, 17.2, 24.8, 32.4, 40.0, 47.6, 55.2,
         62.8, 70.4, 78.0, 85.6]]
pool[11] = anchor(83.0, dur=1.6, extra=True)
# حد أدنى لـ12 سطرًا = 5، والإسقاط من 5 ينزل إلى 4 فيُمنع
cur, dropped = cand.guard_edge_suspect_v11(
    [(7, 7), (8, 8), (9, 9), (10, 10), (11, 11)],
    pool, 12, 96.0)
check("drop_respects_min_placed",
      dropped == [] and len(cur) == 5)

# 12) بلا تنبؤ خانة (خطوة غير سليمة) ما يزال يُسقط:
# البعد مبلغ None ولا يُشترط
pool = [anchor(s) for s in
        [2.0, 11.0, 20.0, 29.0, 38.0, 47.0]]
pool[5] = anchor(44.0, dur=1.6, extra=True)
cur, dropped = cand.guard_edge_suspect_v11(
    [(i, i) for i in range(6)], pool, 12, 58.0)
check("no_slot_prediction_still_dropped",
      [d["line"] for d in dropped] == [5]
      and dropped[0]["slot_dist_s"] is None)

passed = sum(checks.values())
print("وحدة حادٍ عشر %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
