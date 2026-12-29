#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق سادس (بلا بوابة محتجزة).

قص ذيلي لا يعفي رأسًا طويلًا وقص رأس يعفي، قص رأس على
الأصلية رغم ذيل مدمج، شطر مدمجة في الحوض، شظية محاذية
مؤيدة ومنحرفة محجوبة، استكمال بشظية، دمج شظايا متجاورة،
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


cand = load("ut_slip6", "مرشح-انزلاق-لاحق-سادس.py")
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


spans, sel = cand.propose_silence_cuts_slip_later6(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False
      and sel["needs_human_approval"] is True)
words, meta = cand.align_slip_later6(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

N, DUR = 6, 52.0
starts = [2.0, 10.8, 19.6, 28.4, 37.2, 46.0]
pool_ok = [anchor(s) for s in starts]
a_ok = cand.verify_slip_v6([(i, i) for i in range(N)],
                           pool_ok, N, DUR)
check("healthy_full_passes", a_ok["passed"])

# قص ذيلي وحده لا يعفي طويلًا؛ قص رأس يعفي
pool_tail = [anchor(s) for s in starts[:5]] + [
    anchor(44.2, 4.5, decontaminated="tail_merged_trim_v3")]
a_tail = cand.verify_slip_v6([(i, i) for i in range(N)],
                             pool_tail, N, DUR)
check("tail_trim_no_head_exemption",
      not a_tail["passed"] and any(
          s["line"] == 5 and s["kind"] == "long_no_head_trim"
          for s in a_tail["suspect_lines"]))
pool_head = [anchor(s) for s in starts[:5]] + [
    anchor(44.2, 4.5,
           decontaminated="head_boundary_trim_v6")]
a_head = cand.verify_slip_v6([(i, i) for i in range(N)],
                             pool_head, N, DUR)
check("head_trim_exempts_long",
      not any(s["line"] == 5
              for s in a_head["suspect_lines"]))

# شظية محاذية مؤيدة تمر معلنة؛ منحرفة لا تُعفى
pool_frag = [anchor(s) for s in starts]
pool_frag[2] = anchor(19.6, 1.2)
a_frag = cand.verify_slip_v6([(i, i) for i in range(N)],
                             pool_frag, N, DUR)
check("aligned_fragment_corroborated",
      a_frag["passed"]
      and a_frag["corroborated_fragments"] == [2])
pool_frag_dev = [anchor(s) for s in starts]
pool_frag_dev[2] = anchor(21.1, 1.2)
a_dev = cand.verify_slip_v6([(i, i) for i in range(N)],
                            pool_frag_dev, N, DUR)
check("deviant_fragment_not_forgiven",
      not a_dev["passed"]
      and 2 not in a_dev["corroborated_fragments"])
# شظية ضعيفة توافقية لا تُعفى
pool_frag_weak = [anchor(s) for s in starts]
pool_frag_weak[2] = anchor(19.6, 1.2, harm=0.40)
a_weak = cand.verify_slip_v6([(i, i) for i in range(N)],
                             pool_frag_weak, N, DUR)
check("weak_harm_fragment_not_forgiven",
      not a_weak["passed"]
      and 2 not in a_weak["corroborated_fragments"])

# صوت: رأس غريب + جسم داخل مرساة فائضة (نموذج صامتة الذروة)
rng = np.random.default_rng(11)


def tone(f0, dur_s, amp):
    t = np.arange(int(dur_s * SR)) / SR
    x = sum(np.sin(2 * np.pi * f0 * k * t) / k
            for k in (1, 2, 3, 4))
    x = x * (0.75 + 0.25 * np.sin(2 * np.pi * 4.5 * t))
    return amp * x / (np.abs(x).max() + 1e-9)


x = rng.normal(0, 0.004, int(DUR * SR))
for s in starts[:5]:
    seg = tone(110, 3.1, 0.30)
    x[int(s * SR):int(s * SR) + len(seg)] += seg
seg = tone(180, 1.88, 0.16)
x[int(42.9 * SR):int(42.9 * SR) + len(seg)] += seg
seg = tone(110, 2.99, 0.30)
x[int(44.78 * SR):int(44.78 * SR) + len(seg)] += seg
pool_merged = [anchor(s) for s in starts[:5]] \
    + [anchor(42.9, 4.87)]
adj, trims = cand.decontaminate_v6(
    [(i, i) for i in range(N)], pool_merged, N, DUR, x, SR)
check("head_trim_on_original_before_tail",
      any(t["kind"] == "head_boundary_trim_v6"
          and t["line"] == 5 for t in trims)
      and abs(adj[5]["start"] - 44.78) <= 0.40)
# سليمة طويلة متصلة لا تُقص رأسها
x2 = rng.normal(0, 0.004, int(DUR * SR))
for s in starts[:5]:
    seg = tone(110, 3.1, 0.30)
    x2[int(s * SR):int(s * SR) + len(seg)] += seg
seg = tone(110, 4.87, 0.30)
x2[int(42.9 * SR):int(42.9 * SR) + len(seg)] += seg
_adj2, trims2 = cand.decontaminate_v6(
    [(i, i) for i in range(N)], pool_merged, N, DUR, x2, SR)
check("healthy_long_no_head_trim",
      not any(t["kind"] == "head_boundary_trim_v6"
              for t in trims2))

# شطر المدمجة في الحوض: جسم بديل عند الحد
pool_exp, pairs_exp = cand.expand_pool(
    pool_merged, [(i, i) for i in range(N)], x, SR)
check("expand_pool_split_body",
      any(z.get("split_body")
          and abs(float(z["start"]) - 44.78) <= 0.40
          for z in pool_exp)
      and len(pairs_exp) == N
      and all(pool_exp[j]["start"] == pool_merged[i]["start"]
              for i, j in pairs_exp))

# استكمال بشظية عند الخانة؛ زائفة منحرفة لا تملأ
pool_fill = [anchor(s) for s in starts]
pool_fill[2] = anchor(19.6, 1.2)
filled = cand.complete_assignment_v6(
    [(0, 0), (1, 1), (3, 3), (4, 4), (5, 5)],
    pool_fill, N, DUR)
check("completion_fills_fragment_slot",
      filled is not None and (2, 2) in filled)
pool_fill_dev = [anchor(s) for s in starts]
pool_fill_dev[2] = anchor(21.3, 1.2)
filled_d = cand.complete_assignment_v6(
    [(0, 0), (1, 1), (3, 3), (4, 4), (5, 5)],
    pool_fill_dev, N, DUR)
check("completion_rejects_deviant_fragment",
      filled_d is None or (2, 2) not in filled_d)

# دمج شظايا متجاورة في الحوض الموسع
pool_frags = [anchor(2.0), anchor(10.8), anchor(19.6, 1.3),
              anchor(21.4, 1.3), anchor(28.4), anchor(37.2),
              anchor(46.0)]
pool_mg, _pairs_mg = cand.expand_pool(pool_frags, [], None, SR)
check("expand_pool_merges_adjacent_fragments",
      any(z.get("fragment_merged")
          and abs(float(z["start"]) - 19.6) < 0.01
          and abs(float(z["end"]) - 22.7) < 0.01
          for z in pool_mg))

# DP شظايا يستعيد سطورًا شظاياها قوية محاذية
pool_dp = [anchor(2.0), anchor(10.8, 1.2), anchor(19.6, 1.1),
           anchor(28.4), anchor(37.2, 1.3), anchor(46.0)]
fresh6 = cand.fresh_assignments_v6(pool_dp, N, DUR)
check("fresh_frag_dp_recovers_fragments",
      any(len(cd) == 6 for _nm, cd, _sc in fresh6))

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
