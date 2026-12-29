#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق ثامن (بلا بوابة محتجزة).

قوية كاملة عند خانة محلية بانحراف نموذج ~0.55 تُستكمل،
منافس/توافقية ضعيفة/زائدة/بعيدة >0.85 تحجب، حدّية مؤيدة
تُستكمل بقبول نسبي، طويلة مفاقمة للتدقيق تُحجب،
صمت/همس/اقتراحات فقط.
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


cand = load("ut_slip8", "مرشح-انزلاق-لاحق-ثامن.py")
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


spans, sel = cand.propose_silence_cuts_slip_later8(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later8(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# فواصل غير منتظمة 8,8,9,9,9: خانة شبكية تخطئ ~0.6 منتصفًا
N, DUR = 6, 52.0
starts = [1.9, 9.9, 17.9, 26.9, 35.9, 44.9]
pool = [anchor(s) for s in starts]
pairs4 = [(0, 0), (1, 1), (4, 4), (5, 5)]
slot2 = cand.slot_prediction(2, pairs4, pool, N, DUR)
check("local_slot_prediction", slot2 is not None
      and abs(slot2 - 18.57) < 0.05)
cur, added = cand.slot_complete_v8(pairs4, pool, N, DUR)
check("strong_full_posthoc_adds_both",
      sorted(added) == [2, 3] and len(cur) == 6)

# منافس قوي قرب الخانة يحجب القوية
rival = anchor(19.2, dur=3.0)
pool_r = [anchor(s) for s in starts[:3]] + [rival] \
    + [anchor(s) for s in starts[3:]]
# فهارس: 0,1,2(مفقود),3 منافس,4,5,6 ؛ موضوع 0,1,5,6
cur_r, added_r = cand.slot_complete_v8(
    [(0, 0), (1, 1), (4, 5), (5, 6)], pool_r, N, DUR)
check("strong_rival_blocks_line2", 2 not in added_r)

# توافقية ضعيفة: لا قوية ولا حدّية
pool_w = [anchor(s) for s in starts]
pool_w[2] = anchor(17.9, harm=0.45)
pool_w[3] = anchor(26.9, harm=0.45)
_cur_w, added_w = cand.slot_complete_v8(pairs4, pool_w, N, DUR)
check("weak_harm_blocks", added_w == [])

# زائدة-مشتبهة كاملة المدة: ليست قوية، وحدّية السابع ترفضها
# لبعدها عن خانة الشبكة >0.40
pool_x = [anchor(s) for s in starts]
zx = anchor(17.9)
zx["extra_anchor"] = dict(zx["extra_anchor"],
                          extra_suspect=True,
                          label="extra_suspect")
pool_x[2] = zx
pool_x[3] = anchor(26.9, harm=0.45)
_cur_x, added_x = cand.slot_complete_v8(pairs4, pool_x, N, DUR)
check("extra_suspect_not_strong", added_x == [])

# بعيدة عن الخانة المحلية >0.85: لا استكمال
pool_f = [anchor(s) for s in starts]
pool_f[2] = anchor(16.9)
pool_f[3] = anchor(26.9, harm=0.45)
_cur_f, added_f = cand.slot_complete_v8(pairs4, pool_f, N, DUR)
check("far_strong_blocked", added_f == [])

# حدّية زائدة قصيرة عند الخانة بلا منافس: قبول نسبي
pool_m = [anchor(s) for s in starts[:5]] + [anchor(44.9)]
zm = anchor(35.95, dur=1.8)
zm["extra_anchor"] = dict(zm["extra_anchor"],
                          extra_suspect=True,
                          label="extra_suspect")
pool_m[4] = zm
cur_m, added_m = cand.slot_complete_v8(
    [(i, i) for i in range(4)] + [(5, 5)], pool_m, N, DUR)
check("marginal_slot_adds_relative", added_m == [4])

# طويلة جدًا (رأس مدمج محتمل) تفاقم التدقيق: تُحجب نسبيًا
pool_l = [anchor(s) for s in starts]
pool_l[5] = anchor(44.9, dur=4.4)
audit5 = cand.verify_slip_v8(
    [(i, i) for i in range(5)], pool_l, N, DUR)
cur_l, added_l = cand.slot_complete_v8(
    [(i, i) for i in range(5)], pool_l, N, DUR)
check("long_worsening_audit_blocked",
      added_l == [] or audit5["points"] > 0)

# نواة ناقصة <4: لا استكمال
_cur_n, added_n = cand.slot_complete_v8(
    [(0, 0), (1, 1), (5, 5)], pool, N, DUR)
check("insufficient_core_no_add", added_n == [])

# ذاكرة الإطارات (تحسين زمن فقط): نفس قيم الأصل حرفيًا
_rng = np.random.default_rng(7)
_x = _rng.normal(0, 0.1, 16000 * 4)
_c3 = cand._c7mod()._c6mod()._c5mod()._c4mod()._c3mod()
_orig = _c3._slip8_frame_features_original
cand._FRAME_CACHE.clear()
_f1 = cand._cached_frame_features(_c3, _x, SR, 0.3, 3.7)
_f2 = cand._cached_frame_features(_c3, _x, SR, 0.3, 3.7)
check("frame_cache_identical_to_original",
      _f1 == _orig(_x, SR, 0.3, 3.7) and _f2 == _f1
      and len(cand._FRAME_CACHE) == len(_f1))
_x2 = _x.copy()
_x2[8000] += 0.5
check("frame_cache_other_array_not_stale",
      cand._cached_frame_features(_c3, _x2, SR, 0.3, 3.7)
      == _orig(_x2, SR, 0.3, 3.7))

passed = sum(checks.values())
print("وحدة ثامن %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
