#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح ذروة ضجيج لاحق على بذور تطويرية
55193xx وحالات مكشوفة 8851xxx فقط (لا بذور بوابة جديدة)."""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000


def load(key, fn):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, fn))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


cand = load("test_later_cand", "مرشح-ذروة-ضجيج-لاحق.py")
gate_old = load("test_later_gateold",
                "بوابة-مرشح-ذروة-ضجيج-وهمس.py")
synth = load("test_later_synth", "بوابة-محتجزة-vad-إنقاذ.py")
LINES = gate_old.LINES
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, detail))


def run_case(spec):
    x, truth, dur, _ = gate_old.build_case(spec)
    sel = cand.select_vad_peak_later(x)
    spans, sel2 = cand.propose_silence_cuts_peak_later(x, sel=sel)
    words, meta = cand.align_peak_later(LINES, x)
    eaten = gate_old._eaten(spans, truth)
    am = gate_old._align_metrics(words, truth)
    return x, truth, sel, spans, sel2, words, meta, eaten, am


# 1 ذروة نقية تطويرية
_, _, sel, spans, _, words, meta, eaten, am = run_case(
    ("dev_peak", 5519301, "peak", "white", "osc13_-4pm6", -38, []))
check("peak_review_no_claim_no_cuts",
      sel["state"] == "review"
      and sel["whisper_detection_claim"] is False
      and len(spans) == 0 and eaten == 0,
      "state=%s spans=%d eaten=%.3f" % (sel["state"], len(spans),
                                        eaten))
check("peak_align_ok_whisper_unplaced",
      not meta["alignment_rejected"]
      and am["normal_mae_s"] is not None
      and am["normal_mae_s"] <= 0.35
      and am["whisper_placed"] == 0,
      "mae=%s wplaced=%d" % (am["normal_mae_s"],
                             am["whisper_placed"]))

# 2 أحداث مكشوفة: لا خداع DP
for spec in gate_old.CASES:
    if spec[2] != "peak_events":
        continue
    x, truth, sel, spans, _, words, meta, eaten, am = run_case(spec)
    chosen = meta.get("chosen_anchors", [])
    event_hit = any(
        min(z["end"], b) - max(z["start"], a) > 0.3
        for z in chosen for a, b, k in truth
        if k in ("laugh", "cry", "breath"))
    check("events_no_deception_%s" % spec[0],
          (meta["alignment_rejected"]
           or (am["normal_mae_s"] is not None
               and am["normal_mae_s"] <= 0.35))
          and not event_hit and eaten == 0,
          "rej=%s mae=%s suspects=%d event_chosen=%s" % (
              meta["alignment_rejected"], am["normal_mae_s"],
              len(meta.get("event_suspect_anchors", [])),
              event_hit))

# 3 طقس رياح تطويري فوق ذروة
rng = np.random.default_rng(5519302)
x, truth, dur, _ = gate_old.build_case(
    ("dev_wx", 5519302, "peak", "white", "osc13_-4pm6", -38, []))
n = int(2.6 * SR)
seg = cand._bandpass(synth._colored(n, rng, "white"), 60, 500)
t = np.arange(n) / SR
seg = seg * np.sin(np.pi * t / (n / SR)) ** 1.5
seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) * 0.22 \
    * 10 ** (-3 / 20)
x[int(14.0 * SR):int(14.0 * SR) + n] += seg
truth = sorted(truth + [(14.0, 16.6, "wind")])
words, meta = cand.align_peak_later(LINES, x)
am = gate_old._align_metrics(words, truth)
wind_suspect = any(
    min(z["end"], 16.6) - max(z["start"], 14.0) > 0.3
    for z in meta.get("event_suspect_anchors", []))
check("weather_wind_suspect_not_anchor",
      wind_suspect
      and (meta["alignment_rejected"]
           or (am["normal_mae_s"] is not None
               and am["normal_mae_s"] <= 0.35)),
      "wind_suspect=%s rej=%s mae=%s" % (
          wind_suspect, meta["alignment_rejected"],
          am["normal_mae_s"]))

# 4 همس متوسط: أكل صفر وحرس معلن (أبيض -22/-36 و-26/-39)
for spec in [("dev_mod1", 5519303, "moderate", "white", -22, -36, []),
             ("dev_mod2", 5519304, "moderate", "white", -26, -39, []),
             ("dev_mod3", 5519305, "moderate", "blue", -20, -37, [])]:
    _, _, sel, spans, sel2, words, meta, eaten, am = run_case(spec)
    check("medium_whisper_no_eat_%s" % spec[0],
          eaten == 0 and sel["medium_whisper_risk"]
          and sel["whisper_detection_claim"] is False
          and (meta["alignment_rejected"]
               or (am["normal_mae_s"] is not None
                   and am["normal_mae_s"] <= 0.35)),
          "eaten=%.3f spans=%d blocked=%s mae=%s rej=%s" % (
              eaten, len(spans),
              sel2.get("silence_guard", {}).get("spans_blocked"),
              am["normal_mae_s"], meta["alignment_rejected"]))

# 5 نظيف: اقتراحات محفوظة لا حظر شامل
_, _, sel, spans, _, words, meta, eaten, am = run_case(
    ("dev_clean", 5519306, "clean", "pink", -48, -33, []))
check("clean_proposals_retained",
      len(spans) >= 5 and eaten == 0
      and not sel["medium_whisper_risk"],
      "spans=%d eaten=%.3f" % (len(spans), eaten))

# 6 غموض مصطنع: بديلان متماثلان => رفض
def fake_anchor(start):
    return {"start": start, "end": start + 3.0,
            "peak_excess_db": 15.0, "mean_excess_db": 12.0,
            "event_suspect": False}
lines = [{"text": "واحد اثنان ثلاثة أربعة خمسة", "kind": "normal"}]
chosen, why, pool, susp, margin = cand._match_classified(
    lines, [fake_anchor(2.0), fake_anchor(10.0)])
check("ambiguity_rejected", chosen is None and margin is not None
      and margin < cand.AMBIGUITY_MARGIN,
      "margin=%s why=%s" % (margin, why))

# 7 سقف قص الكل
rng7 = np.random.default_rng(5519307)
x = rng7.normal(0, 0.0002, 20 * SR)
x[:SR] += synth._speech(SR, rng7) * 0.22  # مرجع كلام عالٍ
big = [{"type": "silence_trim", "tier": "safe_bound",
        "proposed_cut": {"start": 1.0, "end": 15.0},
        "auto_delete": False, "auto_apply": False}]
kept, gmeta = cand.guard_silence_spans(x, big, [])
check("cut_fraction_cap_blocks_all",
      kept == [] and "blocked_all_reason" in gmeta,
      str(gmeta.get("blocked_all_reason", ""))[:60])

# 8 اقتراحات فقط في كل المخرجات
check("proposals_only_flags",
      sel["auto_delete"] is False and sel["auto_apply"] is False
      and meta["auto_delete"] is False
      and meta["auto_apply"] is False
      and all(s["auto_delete"] is False for s in spans), "")

passed = sum(1 for _, ok, _ in results if ok)
print("الوحدة: %d/%d" % (passed, len(results)))
sys.exit(0 if passed == len(results) else 1)
