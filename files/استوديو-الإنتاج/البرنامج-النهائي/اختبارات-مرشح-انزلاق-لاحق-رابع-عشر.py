#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق رابع عشر (بلا محتجزة).

استرداد بإجماع متنبئَي خانة (محلية + شبكة عامة): كاملة
المدة موسومة منقذة/حدث بتوافقية حدّية وقطعة انقسام
وقوية عادية تُسترد، وقصيرة زائفة/عالية نغمة/طويلة
شاذة/بعيدة محليًا/زائدة/منخفضة توافقية/منافسة/مستبعدة
بحارس سابق/متنبئان مختلفان لا تُسترد، صمت/همس/اقتراحات.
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


cand = load("ut_slip14", "مرشح-انزلاق-لاحق-رابع-عشر.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur=3.1, harm=0.85, pk=16.0, extra=False,
           f0r=1.0, **kw):
    z = {"start": float(start), "end": float(start + dur),
         "peak_excess_db": pk, "mean_excess_db": 11.0,
         "event_suspect": False, "rescued_suspect": False,
         "suspect_reasons": [],
         "features": {"harmonicity": harm,
                      "f0_ratio_to_median": f0r,
                      "am_strength": 0.40},
         "extra_anchor": {
             "dur_s": dur, "f0_ratio_to_median": f0r,
             "am_strength": 0.40, "extra_suspect": extra,
             "merged_suspect": False,
             "label": "extra_suspect" if extra else "normal"}}
    z.update(kw)
    return z


spans, sel = cand.propose_silence_cuts_slip_later14(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later14(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

N, DUR = 6, 58.0
starts = [2.0, 11.0, 20.0, 29.0, 38.0, 47.0]
X = np.zeros(int(DUR * SR))


def recover(pool, missing, **kw):
    pairs = [(i, i) for i in range(N) if i != missing]
    return cand.recover_consensus_v14(
        pairs, pool, N, DUR, X, SR, **kw)


def base_pool():
    return [anchor(s) for s in starts]


# 1) كاملة موسومة منقذة/حدث بتوافقية حدّية عند الخانة
pool = base_pool()
pool[2] = anchor(20.05, dur=2.9, harm=0.52, pk=7.4,
                 rescued_suspect=True, event_suspect=True,
                 suspect_reasons=["توافقية 0.52"])
cur, pool2, added, trims = recover(pool, 2)
check("tagged_full_consensus_recovered",
      [d["line"] for d in added] == [2]
      and added[0]["class"] == "consensus_tagged_full"
      and len(cur) == 6 and trims == []
      and added[0]["local_slot_dist_s"] <= 0.60
      and added[0]["lattice_slot_dist_s"] <= 0.85)

# 2) قطعة انقسام كاملة المدة عند الخانة
pool = base_pool()
pool[3] = anchor(29.1, dur=3.2, split_piece=True)
cur, pool2, added, trims = recover(pool, 3)
check("split_piece_consensus_recovered",
      [d["line"] for d in added] == [3]
      and added[0]["class"] == "consensus_split_piece")

# 3) قوية عادية عند الخانة (كلفة تدقيق محدودة)
pool = base_pool()
pool[2] = anchor(20.4, dur=3.5)
cur, pool2, added, trims = recover(pool, 2)
check("strong_full_consensus_recovered",
      [d["line"] for d in added] == [2]
      and added[0]["points_after"]
      <= added[0]["points_before"] + 2)

# 4) عالية النغمة: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, f0r=1.46)
cur, pool2, added, trims = recover(pool, 2)
check("false_pitch_no_recover", added == []
      and pool2 is pool)

# 5) قصيرة زائفة الحجم عند الخانة: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, dur=1.5)
cur, pool2, added, trims = recover(pool, 2)
check("short_falseburst_no_recover", added == [])

# 6) طويلة شاذة المدة: شأن الثالث عشر، لا مساس هنا
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0)
cur, pool2, added, trims = recover(pool, 2)
check("long_anomalous_no_touch", added == [])

# 7) بعيدة عن الخانة المحلية >0.60: لا استرداد
pool = base_pool()
pool[2] = anchor(20.8)
cur, pool2, added, trims = recover(pool, 2)
check("far_local_no_recover", added == [])

# 8) زائدة الوسم: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, extra=True)
cur, pool2, added, trims = recover(pool, 2)
check("extra_suspect_no_recover", added == [])

# 9) منخفضة التوافقية: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, harm=0.40)
cur, pool2, added, trims = recover(pool, 2)
check("low_harm_no_recover", added == [])

# 10) سطر مستبعد بحارس سابق: لا نقض
pool = base_pool()
cur, pool2, added, trims = recover(
    pool, 2, excluded_lines={2})
check("guard_excluded_line_no_recover", added == [])

# 11) منافستان كاملتان قرب الخانة: لا استرداد
pool = base_pool()
pool[2] = anchor(20.1)
pool = pool[:3] + [anchor(19.7, dur=3.0)] + pool[3:]
pairs = [(0, 0), (1, 1), (3, 4), (4, 5), (5, 6)]
cur, pool2, added, trims = cand.recover_consensus_v14(
    pairs, pool, N, DUR, X, SR)
check("rival_full_anchors_no_recover", added == [])

# 12) متنبئان مختلفان: محلية بعيدة عن الشبكة، لا استرداد
pool = [anchor(2.0), anchor(11.0), anchor(23.0),
        anchor(35.0), anchor(44.0), anchor(53.0)]
cur, pool2, added, trims = recover(pool, 2)
check("predictor_disagreement_no_recover", added == [])

# 13) نواة ناقصة <4: لا مساس
pool = base_pool()
cur, pool2, added, trims = cand.recover_consensus_v14(
    [(0, 0), (1, 1), (3, 3)], pool, N, DUR, X, SR)
check("insufficient_core_no_touch", added == []
      and len(cur) == 3)

passed = sum(checks.values())
print("وحدة رابع عشر %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
