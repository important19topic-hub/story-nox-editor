#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق سابع (بلا بوابة محتجزة).

قصير منحرف ببقية ترك-واحد يُرصد وكامل منحرف لا يُمس،
استكمال خانة مؤيدة زائدة/منقذة بلا منافس ومنافس يحجب،
إعفاء ضعف خانة، صمت/همس/اقتراحات فقط.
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


cand = load("ut_slip7", "مرشح-انزلاق-لاحق-سابع.py")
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


spans, sel = cand.propose_silence_cuts_slip_later7(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later7(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# شبكة 6 سطور خطوة 8.8: خمسة أقوياء + قصير منحرف أخير
N, DUR = 6, 52.0
starts = [2.0, 10.8, 19.6, 28.4, 37.2]
pool = [anchor(s) for s in starts] + [anchor(44.9, dur=1.7)]
pairs = [(i, i) for i in range(N)]
sus = cand.loo_suspects(pairs, pool, N, DUR)
check("short_deviant_loo_flagged",
      [s["line"] for s in sus] == [5]
      and abs(sus[0]["loo_residual_s"]) >= 0.65)
audit = cand.verify_slip_v7(pairs, pool, N, DUR)
check("verify_v7_blocks_short_deviant",
      not audit["passed"] and audit["loo_suspects"])
audit_drop = cand.verify_slip_v7(pairs[:5], pool, N, DUR)
check("drop_short_deviant_passes", audit_drop["passed"])

# كامل المدة منحرف بالمقدار نفسه: لا يُمس بحارس القصير
pool_full = [anchor(s) for s in starts] + [anchor(44.9, dur=3.1)]
check("full_dur_deviant_not_loo_suspect",
      cand.loo_suspects(pairs, pool_full, N, DUR) == [])

# قصير محاذٍ للخانة: لا مشتبه
pool_aligned = [anchor(s) for s in starts] \
    + [anchor(46.0, dur=1.7)]
check("short_aligned_not_suspect",
      cand.loo_suspects(pairs, pool_aligned, N, DUR) == [])

# استكمال خانة: سطر 5 مفقود ومرساة زائدة عند خانته بلا منافس
extra = anchor(46.1, dur=1.8)
extra["extra_anchor"] = dict(extra["extra_anchor"],
                             extra_suspect=True,
                             label="extra_suspect")
pool_slot = [anchor(s) for s in starts] + [extra]
cur, added = cand.slot_complete(
    [(i, i) for i in range(5)], pool_slot, N, DUR)
check("slot_complete_extra_no_rival",
      added == [5] and (5, 5) in cur)

# منافس بحجمها قرب الخانة يحجب الاستكمال
rival = anchor(45.7, dur=1.9)
pool_rival = [anchor(s) for s in starts] + [extra, rival]
# ترتيب زمني: المنافس قبل الزائدة
pool_rival = [anchor(s) for s in starts] + [rival, extra]
cur2, added2 = cand.slot_complete(
    [(i, i) for i in range(5)], pool_rival, N, DUR)
check("slot_complete_rival_blocks", added2 == [])

# مرساة عند خانة لكن توافقية ضعيفة: لا استكمال ولا إعفاء
weak_harm = anchor(46.1, dur=1.8, harm=0.40)
weak_harm["extra_anchor"] = dict(weak_harm["extra_anchor"],
                                 extra_suspect=True)
pool_wh = [anchor(s) for s in starts] + [weak_harm]
_cur3, added3 = cand.slot_complete(
    [(i, i) for i in range(5)], pool_wh, N, DUR)
check("slot_complete_weak_harm_blocked", added3 == [])

# بعيدة عن الخانة >0.40: لا استكمال
far = anchor(45.3, dur=1.8)
far["extra_anchor"] = dict(far["extra_anchor"],
                           extra_suspect=True)
pool_far = [anchor(s) for s in starts] + [far]
_cur4, added4 = cand.slot_complete(
    [(i, i) for i in range(5)], pool_far, N, DUR)
check("slot_complete_far_blocked", added4 == [])

# إعفاء ضعف خانة مؤيدة في التدقيق (زائدة محاذية بلا منافس)
audit_slot = cand.verify_slip_v7(
    [(i, i) for i in range(6)], pool_slot, N, DUR)
check("verify_v7_slot_forgives_extra",
      audit_slot["passed"]
      and audit_slot.get("slot_corroborated") == [5])

passed = sum(checks.values())
print("وحدة سابع %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
