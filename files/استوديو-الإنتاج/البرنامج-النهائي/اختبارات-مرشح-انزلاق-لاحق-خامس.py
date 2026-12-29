#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق خامس (بلا بوابة محتجزة).

مشتبه قصير منحرف يُعلَّم، سليم يمر، فائض مدة بحدّ داخلي
يُقص وسليم طويل متصل لا يُقص، استكمال خانة من مرساة قوية
لا من زائفة قصيرة، تعيين من الصفر يستعيد تعيينًا قمامة،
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


cand = load("ut_slip5", "مرشح-انزلاق-لاحق-خامس.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur=3.1, harm=0.85, pk=16.0):
    return {"start": float(start), "end": float(start + dur),
            "peak_excess_db": pk, "mean_excess_db": 11.0,
            "event_suspect": False, "rescued_suspect": False,
            "features": {"harmonicity": harm,
                         "f0_ratio_to_median": 1.0,
                         "am_strength": 0.40},
            "extra_anchor": {
                "dur_s": dur, "f0_ratio_to_median": 1.0,
                "am_strength": 0.40, "extra_suspect": False,
                "merged_suspect": False, "label": "normal"}}


spans, sel = cand.propose_silence_cuts_slip_later5(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_slip_later5(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# سليم كامل يمر؛ قصير منحرف (بداية متأخرة 1.6، مدة 2.44
# مقابل أقران 3.1-3.45) يُعلَّم مشتبهًا رغم بقية ~0.74
N, DUR = 6, 52.0
pool_ok = [anchor(2.0), anchor(10.8), anchor(19.6),
           anchor(28.4), anchor(37.2), anchor(46.0)]
a_ok = cand.verify_slip_v5(
    [(i, i) for i in range(N)], pool_ok, N, DUR)
check("healthy_full_passes", a_ok["passed"]
      and a_ok["suspect_lines"] == [])
pool_short = [anchor(2.19, 3.0), anchor(10.01, 3.46),
              anchor(19.66, 2.44), anchor(27.05, 3.41),
              anchor(36.06, 3.33), anchor(44.68, 3.45)]
a_short = cand.verify_slip_v5(
    [(i, i) for i in range(N)], pool_short, N, DUR)
check("short_deviant_flagged_suspect",
      not a_short["passed"]
      and any(s["line"] == 2 and s["kind"] == "short_deviant"
              for s in a_short["suspect_lines"]))
# قصير لكن محاذٍ لا يُعلَّم (مدة وحدها لا تكفي)
pool_short_ok = [anchor(2.0), anchor(10.8), anchor(19.6, 2.44),
                 anchor(28.4), anchor(37.2), anchor(46.0)]
a_sok = cand.verify_slip_v5(
    [(i, i) for i in range(N)], pool_short_ok, N, DUR)
check("short_aligned_not_suspect",
      not any(s["line"] == 2 for s in a_sok["suspect_lines"]))
# فائض طويل بلا قص يُعلَّم
pool_long = [anchor(2.0), anchor(10.8), anchor(18.2, 4.9),
             anchor(28.4), anchor(37.2), anchor(46.0)]
a_long = cand.verify_slip_v5(
    [(i, i) for i in range(N)], pool_long, N, DUR)
check("long_untrimmed_flagged_suspect",
      any(s["line"] == 2 and s["kind"] == "long_untrimmed"
          for s in a_long["suspect_lines"]))

# حدّ داخلي: رأس f0=180 أهدأ 1.4ث + جسم f0=110 3.1ث داخل
# مرساة فائضة؛ وسليمة طويلة f0=110 متصلة 4.5ث لا تُقص
rng = np.random.default_rng(7)


def tone(f0, dur_s, amp):
    t = np.arange(int(dur_s * SR)) / SR
    x = sum(np.sin(2 * np.pi * f0 * k * t) / k
            for k in (1, 2, 3, 4))
    x = x * (0.75 + 0.25 * np.sin(2 * np.pi * 4.5 * t))
    return amp * x / (np.abs(x).max() + 1e-9)


x = rng.normal(0, 0.004, int(DUR * SR))
starts = [2.0, 10.8, 19.6, 28.4, 37.2, 43.0]
for s in starts[:5]:
    seg = tone(110, 3.1, 0.30)
    x[int(s * SR):int(s * SR) + len(seg)] += seg
# سطر5: رأس غريب 43.0-44.4 ثم جسم 44.4-47.5
seg = tone(180, 1.4, 0.16)
x[int(43.0 * SR):int(43.0 * SR) + len(seg)] += seg
seg = tone(110, 3.1, 0.30)
x[int(44.4 * SR):int(44.4 * SR) + len(seg)] += seg
pool_merged = [anchor(s) for s in starts[:5]] \
    + [anchor(43.0, 4.5)]
adj, trims = cand.decontaminate_v5(
    [(i, i) for i in range(N)], pool_merged, N, DUR, x, SR)
check("excess_boundary_head_trimmed",
      any(t["line"] == 5 for t in trims)
      and abs(adj[5]["start"] - 44.4) <= 0.35)
# سليمة طويلة متصلة: جسم واحد 4.5ث بلا حدّ
x2 = rng.normal(0, 0.004, int(DUR * SR))
for s in starts[:5]:
    seg = tone(110, 3.1, 0.30)
    x2[int(s * SR):int(s * SR) + len(seg)] += seg
seg = tone(110, 4.5, 0.30)
x2[int(43.0 * SR):int(43.0 * SR) + len(seg)] += seg
_adj2, trims2 = cand.decontaminate_v5(
    [(i, i) for i in range(N)], pool_merged, N, DUR, x2, SR)
check("healthy_long_continuous_not_trimmed",
      not any(t["line"] == 5 for t in trims2))

# استكمال خانة: سطر2 مفقود ومرساته القوية غير مستخدمة
pool_fill = [anchor(2.0), anchor(10.8), anchor(19.6),
             anchor(28.4), anchor(37.2), anchor(46.0)]
filled = cand.complete_assignment(
    [(0, 0), (1, 1), (3, 3), (4, 4), (5, 5)],
    pool_fill, N, DUR)
check("completion_fills_missing_slot",
      filled is not None and (2, 2) in filled
      and len(filled) == 6)
# زائفة قصيرة عند الخانة لا تملأ
pool_false = [anchor(2.0), anchor(10.8), anchor(19.6, 1.5),
              anchor(28.4), anchor(37.2), anchor(46.0)]
filled_f = cand.complete_assignment(
    [(0, 0), (1, 1), (3, 3), (4, 4), (5, 5)],
    pool_false, N, DUR)
check("completion_rejects_short_falseburst",
      filled_f is None or (2, 2) not in filled_f)
# مدمجة الرأس عند الخانة (بداية مبكرة، نهاية متسقة) تملأ
pool_mfill = [anchor(2.0), anchor(10.8), anchor(18.4, 4.3),
              anchor(28.4), anchor(37.2), anchor(46.0)]
filled_m = cand.complete_assignment(
    [(0, 0), (1, 1), (3, 3), (4, 4), (5, 5)],
    pool_mfill, N, DUR)
check("completion_fills_merged_head_slot",
      filled_m is not None and (2, 2) in filled_m)

# تعيين من الصفر يستعيد الكل رغم زوائف بينية
pool_fresh = []
for s in starts[:5] + [46.0]:
    pool_fresh.append(anchor(s))
    pool_fresh.append(anchor(s + 4.4, 1.5))
pool_fresh.sort(key=lambda z: z["start"])
fresh = cand.fresh_assignments(pool_fresh, N, DUR)
check("fresh_dp_recovers_full",
      any(len(cd) == 6 for _nm, cd, _sc in fresh)
      and any(all(abs(pool_fresh[j]["start"]
                      - (starts[:5] + [46.0])[i]) < 0.01
                  for i, j in cd)
              for _nm, cd, _sc in fresh if len(cd) == 6))

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
