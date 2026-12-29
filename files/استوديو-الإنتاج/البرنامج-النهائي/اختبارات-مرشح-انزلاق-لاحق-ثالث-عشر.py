#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق ثالث عشر (بلا محتجزة).

استرداد سطر مفقود من مرساة شاذة المدة عند خانته: طويلة
مدمجة الذيل تُقص ذيليًا وشظية قصيرة شبيهة بالراوي توضع،
وزائفة نغمة/مدة عادية/بعيدة عن الخانة/زائدة/قطعة انقسام/
منافسة/مستبعدة بحارس سابق لا تُسترد، صمت/همس/اقتراحات.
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


cand = load("ut_slip13", "مرشح-انزلاق-لاحق-ثالث-عشر.py")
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


spans, sel = cand.propose_silence_cuts_slip_later13(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later13(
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
    return cand.recover_anomalous_v13(
        pairs, pool, N, DUR, X, SR, **kw)


def base_pool():
    return [anchor(s) for s in starts]


# 1) طويلة مدمجة الذيل عند خانة سطر مفقود: استرداد وقص ذيلي
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0)
cur, pool2, added, trims = recover(pool, 2)
check("long_tail_merged_recovered_trimmed",
      [d["line"] for d in added] == [2]
      and added[0]["class"] == "long_tail_merged"
      and len(cur) == 6 and len(trims) == 1
      and abs(pool2[2]["end"] - (20.0 + 1.15 * 3.1)) < 0.01
      and pool2[2]["original_end"] == 25.0
      and pool[2]["end"] == 25.0)

# 2) شظية قصيرة شبيهة بالراوي عند الخانة: استرداد موسوم
pool = base_pool()
pool[3] = anchor(29.3, dur=0.66, pk=6.0,
                 rescued_suspect=True, event_suspect=True,
                 suspect_reasons=["مدة 0.66ث قصيرة جدًا"])
cur, pool2, added, trims = recover(pool, 3)
check("short_fragment_recovered",
      [d["line"] for d in added] == [3]
      and added[0]["class"] == "short_fragment"
      and pool2[3].get("recovered_fragment") is True
      and trims == [])

# 3) شظية بنغمة زائفة (f0 عالٍ): لا استرداد
pool = base_pool()
pool[3] = anchor(29.1, dur=0.66, pk=8.0, f0r=1.46,
                 rescued_suspect=True, event_suspect=True)
cur, pool2, added, trims = recover(pool, 3)
check("false_pitch_fragment_no_recover", added == []
      and len(cur) == 5)

# 4) طويلة بنغمة زائفة: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0, f0r=1.40)
cur, pool2, added, trims = recover(pool, 2)
check("false_pitch_long_no_recover", added == [])

# 5) مدة عادية عند الخانة: شأن v8، لا مساس هنا
pool = base_pool()
cur, pool2, added, trims = recover(pool, 2)
check("normal_duration_no_touch", added == []
      and pool2 is pool)

# 6) طويلة بعيدة عن الخانة >0.85: لا استرداد
pool = base_pool()
pool[2] = anchor(21.3, dur=5.0)
cur, pool2, added, trims = recover(pool, 2)
check("long_far_from_slot_no_recover", added == [])

# 7) طويلة زائدة الوسم: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0, extra=True)
cur, pool2, added, trims = recover(pool, 2)
check("long_extra_suspect_no_recover", added == [])

# 8) طويلة بوسم حدث: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0, event_suspect=True)
cur, pool2, added, trims = recover(pool, 2)
check("long_event_suspect_no_recover", added == [])

# 9) قطعة انقسام طويلة: لا استرداد
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0, split_piece=True)
cur, pool2, added, trims = recover(pool, 2)
check("split_piece_no_recover", added == [])

# 10) سطر مستبعد بحارس سابق: لا نقض
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0)
cur, pool2, added, trims = recover(
    pool, 2, excluded_lines={2})
check("guard_excluded_line_no_recover", added == [])

# 11) شظية منخفضة التوافقية: لا استرداد
pool = base_pool()
pool[3] = anchor(29.1, dur=0.66, harm=0.40, pk=8.0)
cur, pool2, added, trims = recover(pool, 3)
check("low_harm_fragment_no_recover", added == [])

# 12) منافستان طويلتان قرب الخانة: لا استرداد
pool = base_pool()
pool[2] = anchor(20.1, dur=5.0)
pool = pool[:3] + [anchor(19.7, dur=4.8)] + pool[3:]
pairs = [(0, 0), (1, 1), (3, 4), (4, 5), (5, 6)]
cur, pool2, added, trims = cand.recover_anomalous_v13(
    pairs, pool, N, DUR, X, SR)
check("rival_long_anchors_no_recover", added == [])

# 13) نواة ناقصة <4: لا مساس
pool = base_pool()
pool[2] = anchor(20.0, dur=5.0)
cur, pool2, added, trims = cand.recover_anomalous_v13(
    [(0, 0), (1, 1), (3, 3)], pool, N, DUR, X, SR)
check("insufficient_core_no_touch", added == []
      and len(cur) == 3)

passed = sum(checks.values())
print("وحدة ثالث عشر %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
