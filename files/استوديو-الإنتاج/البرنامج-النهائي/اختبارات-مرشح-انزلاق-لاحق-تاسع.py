#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق تاسع (بلا بوابة محتجزة).

مدمجة طويلة بمكوّن قوي وحيد وشظية تُفكَّك لرأسًا كان أو ذيلًا،
غموض مكوّنين قويين يُحسم بالخانة المحلية إن وضحت وإلا يُسقط،
نسبة مدة <=1.35 أو مكوّنات لا تبلّط أو فجوة جار غير معقولة
لا استبدال صامت، صمت/همس/اقتراحات فقط.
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


cand = load("ut_slip9", "مرشح-انزلاق-لاحق-تاسع.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur=3.1, harm=0.85, pk=16.0, **kw):
    z = {"start": float(start), "end": float(start + dur),
         "peak_excess_db": pk, "mean_excess_db": 11.0,
         "event_suspect": False, "rescued_suspect": False,
         "features": {"harmonicity": harm,
                      "f0_ratio_to_median": 1.0,
                      "am_strength": 0.40},
         "extra_anchor": {
             "dur_s": dur, "f0_ratio_to_median": 1.0,
             "am_strength": 0.40, "extra_suspect": False,
             "merged_suspect": False, "label": "normal"}}
    z.update(kw)
    return z


spans, sel = cand.propose_silence_cuts_slip_later9(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later9(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# أساس: 6 سطور بفواصل 9، أقران ~3.1
N, DUR = 6, 58.0
starts = [2.0, 11.0, 20.0, 29.0, 38.0, 47.0]


def base_pool():
    return [anchor(s) for s in starts]


# 1) شظية رأس + مكوّن قوي وحيد: بداية المدمجة قبل الحقيقة
pool = base_pool()
pool[5] = anchor(45.2, dur=5.0)          # مدمجة 45.2-50.2
pool += [anchor(45.2, dur=1.8),          # شظية رأس
         anchor(47.0, dur=3.2)]          # قوي عند الحقيقة
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, DUR)
check("head_fragment_refines_to_strong",
      dict(cur)[5] == 7 and len(refined) == 1
      and refined[0]["how"] == "unique_strong_component"
      and dropped == [])

# 2) مكوّن قوي أول + شظية ذيل: قص ذيل والبداية ثابتة
pool = base_pool()
pool[5] = anchor(47.0, dur=5.0)
pool += [anchor(47.0, dur=3.2), anchor(50.2, dur=1.8)]
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, DUR)
check("tail_fragment_refines_same_start",
      dict(cur)[5] == 6 and dropped == [])

# 3) نسبة مدة <=1.35: لا تفكيك ولو بلّطت المكوّنات
pool = base_pool()
pool[5] = anchor(46.2, dur=4.0)          # 1.29×الأقران
pool += [anchor(46.2, dur=1.2), anchor(47.4, dur=2.8)]
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, DUR)
check("not_long_no_refine",
      cur == [(i, i) for i in range(6)]
      and refined == [] and dropped == [])

# 4) مكوّنات لا تبلّط المدى (فجوة داخلية كبيرة): لا مساس
pool = base_pool()
pool[5] = anchor(45.2, dur=5.0)
pool += [anchor(45.2, dur=1.0), anchor(47.6, dur=2.6)]
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, DUR)
check("non_tiling_no_touch",
      cur == [(i, i) for i in range(6)]
      and refined == [] and dropped == [])

# 5) قوي وحيد لكن مكوّن آخر غير شظية ضعيف التوافقية: غامض
pool = base_pool()
pool[5] = anchor(43.9, dur=6.3)
pool += [anchor(43.9, dur=2.5, harm=0.45),
         anchor(46.4, dur=3.8)]
# خانة محلية للسطر5 ~47: القوي عند 46.4 ضمن 0.85 وحيد
# القويين فيُحسم بالخانة لا بالإسقاط
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, DUR)
check("slot_clears_single_strong",
      dict(cur).get(5) == 7 and dropped == []
      and refined and refined[0]["how"]
      == "slot_cleared_strong_component")

# 6) مكوّنان قويان والخانة المحلية تحسم الأقرب بوضوح
starts_b = [11.0, 19.0, 27.0, 35.0, 43.0]
pool = [anchor(s) for s in starts_b] + [anchor(48.4, dur=6.6),
                                        anchor(48.4, dur=3.3),
                                        anchor(51.7, dur=3.3)]
# خانة سطر5 باستقراء خطوة 8 من 43 = 51: بعدا القويين
# 2.6 و0.7 فيُحسم الثاني ضمن تسامح القوية وبهامش واضح
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, 62.0)
check("two_strong_slot_picks_nearer",
      dict(cur).get(5) == 7 and dropped == [])

# 7) غموض بلا حسم خانة: مكوّنان قويان بعيدان عن الخانة معًا
pool = base_pool()
pool[5] = anchor(41.0, dur=6.6)
pool += [anchor(41.0, dur=3.3), anchor(44.3, dur=3.3)]
# خانة ~47: البعدان 6 و2.7، لا حسم ضمن 0.85 فيُسقط
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, DUR)
check("ambiguous_two_strong_dropped",
      dropped == [5] and 5 not in dict(cur)
      and len(cur) == 5)

# 8) قوي وحيد وشظية لكن فجوة جار غير معقولة: إسقاط لا قبول
pool = base_pool()
pool[5] = anchor(50.0, dur=5.0)
pool += [anchor(50.0, dur=1.8), anchor(51.8, dur=3.2)]
# فجوة من سطر4 (38) إلى 51.8 = 13.8 مقابل وسيط 9 (1.53)
# ضمن النطاق؛ نبعده أكثر
pool[5] = anchor(52.0, dur=5.0)
pool[6] = anchor(52.0, dur=1.8)
pool[7] = anchor(53.8, dur=3.2)
cur, refined, dropped = cand.refine_merged_v9(
    [(i, i) for i in range(6)], pool, N, 62.0)
check("implausible_gap_dropped_not_refined",
      dropped == [5] and refined == [])

# 9) نواة ناقصة <4: لا مساس
pool = base_pool()
pool[5] = anchor(45.2, dur=5.0)
pool += [anchor(45.2, dur=1.8), anchor(47.0, dur=3.2)]
cur, refined, dropped = cand.refine_merged_v9(
    [(0, 0), (1, 1), (5, 5)], pool, N, DUR)
check("insufficient_core_no_touch",
      refined == [] and dropped == [] and len(cur) == 3)

# 10) إسقاط الغموض لا ينزل تحت حد الموضوع الأدنى
pool = base_pool()
pool[5] = anchor(41.0, dur=6.6)
pool += [anchor(41.0, dur=3.3), anchor(44.3, dur=3.3)]
# حد أدنى لـ12 سطرًا = 5، والإسقاط من 4 ينزل إلى 3 فيُمنع
cur, refined, dropped = cand.refine_merged_v9(
    [(3, 3), (4, 4), (5, 5), (0, 0)], pool, 12, 96.0)
check("drop_respects_min_placed",
      dropped == [] and len(cur) == 4)

passed = sum(checks.values())
print("وحدة تاسع %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
