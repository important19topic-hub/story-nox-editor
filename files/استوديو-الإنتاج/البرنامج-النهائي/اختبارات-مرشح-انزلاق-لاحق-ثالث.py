#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح انزلاق لاحق ثالث (بلا بوابة محتجزة).

صوت مركب محلي: سليمة طويلة متصلة f0/طاقة لا تُقص رأسها،
مدمجة رأسها f0 مختلف تُقص، كثيفة بنفس f0 أهدأ تُقص، ذيل
مدمج يُقص، وغامضة مبكرة بلا انقطاع تُعلَّم مراجعة لا قص.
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


cand = load("ut_slip3", "مرشح-انزلاق-لاحق-ثالث.py")
checks = {}


def check(name, cond):
    checks[name] = bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


def anchor(start, dur=3.1, harm=0.85, pk=16.0, label="normal"):
    return {"start": float(start), "end": float(start + dur),
            "peak_excess_db": pk, "mean_excess_db": 11.0,
            "event_suspect": False, "rescued_suspect": False,
            "features": {"harmonicity": harm,
                         "f0_ratio_to_median": 1.0,
                         "am_strength": 0.40},
            "extra_anchor": {
                "dur_s": dur, "f0_ratio_to_median": 1.0,
                "am_strength": 0.40, "extra_suspect": False,
                "merged_suspect": label == "merged_suspect",
                "label": label}}


def voice(x, a, b, f0, rms=0.22, seed=1):
    rng = np.random.default_rng(seed)
    n = int((b - a) * SR)
    t = np.arange(n) / SR
    f0t = f0 * (1 + 0.05 * np.sin(2 * np.pi * 0.7 * t))
    phase = 2 * np.pi * np.cumsum(f0t) / SR
    y = np.zeros(n)
    for k in range(1, 25):
        fk = f0 * k
        form = (np.exp(-0.5 * ((fk - 600) / 350) ** 2)
                + 0.7 * np.exp(-0.5 * ((fk - 1500) / 500) ** 2))
        y += form / k * np.sin(k * phase + rng.uniform(0, 6))
    y *= 0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 2.2 * t)) ** 0.8
    y = y / (np.sqrt(np.mean(y ** 2)) + 1e-12) * rms
    i = int(a * SR)
    x[i:i + n] += y[:max(0, len(x) - i)]


def scene(modify):
    """12 سطرًا شبكيًا؛ modify(x, pool) يعدل سطر 7 وصوته."""
    N, DUR = 12, 96.0
    starts = [2 + 7.6 * i for i in range(N)]
    pool = [anchor(s) for s in starts]
    x = np.random.default_rng(7).normal(0, 0.002, int(DUR * SR))
    for i, s in enumerate(starts):
        if i != 7:
            voice(x, s, s + 3.1, 112, seed=10 + i)
    modify(x, pool, starts[7])
    pairs = [(i, i) for i in range(N)]
    return x, pool, pairs, N, DUR, starts[7]


spans, sel = cand.propose_silence_cuts_slip_later3(
    np.zeros(48000), SR)
check("silence_no_cuts", spans == [])
check("whisper_claim_false",
      sel["whisper_detection_claim"] is False)
check("proposals_only_flags", sel["auto_delete"] is False
      and sel["auto_apply"] is False)
words, meta = cand.align_slip_later3(
    [{"text": "جملة عادية هنا الآن", "kind": "normal"},
     {"text": "همس خافت جدا", "kind": "whisper"}],
    np.zeros(48000), SR)
check("silence_align_rejected",
      meta["alignment_rejected"] is True and words == [])
check("whisper_unplaced_no_claim", any(
    u["kind"] == "whisper" and u["status"] == "unplaced_review"
    and u["detection_claim"] is False
    for u in meta["unplaced_lines"]))

# سليمة طويلة: بداية حقيقية مبكرة عن الشبكة وذيل ضجيج طويل،
# جسم متصل f0/طاقة من البداية => لا قص رأس أبدًا
def healthy(x, pool, s7):
    pool[7] = anchor(s7 - 0.6, dur=4.7)
    voice(x, s7 - 0.6, s7 + 3.1, 110, seed=77)
    voice(x, s7 + 3.1, s7 + 4.1, 175, rms=0.10, seed=78)

x, pool, pairs, N, DUR, s7 = scene(healthy)
adj, trims = cand.decontaminate_v3(pairs, pool, N, DUR, x, SR)
check("healthy_long_head_not_trimmed",
      all("head" not in t["kind"] for t in trims)
      and abs(adj[7]["start"] - pool[7]["start"]) < 0.01)

# مدمجة رأسها f0 مختلف: قص إلى حد الجملة
def merged_f0(x, pool, s7):
    pool[7] = anchor(s7 - 1.1, dur=4.2, label="merged_suspect")
    voice(x, s7 - 1.1, s7, 172, rms=0.14, seed=81)
    voice(x, s7, s7 + 3.1, 110, seed=82)

x, pool, pairs, N, DUR, s7 = scene(merged_f0)
adj, trims = cand.decontaminate_v3(pairs, pool, N, DUR, x, SR)
check("merged_head_f0_trimmed",
      len(trims) == 1 and "head" in trims[0]["kind"]
      and abs(adj[7]["start"] - s7) <= 0.35
      and trims[0]["evidence"]["head"]["evidence"])

# كثيفة بنفس f0 لكن أهدأ بخطوة طاقة: قص
def merged_same(x, pool, s7):
    pool[7] = anchor(s7 - 0.9, dur=4.0, label="merged_suspect")
    voice(x, s7 - 0.9, s7, 112, rms=0.11, seed=83)
    voice(x, s7, s7 + 3.1, 112, rms=0.22, seed=84)

x, pool, pairs, N, DUR, s7 = scene(merged_same)
adj, trims = cand.decontaminate_v3(pairs, pool, N, DUR, x, SR)
check("merged_head_same_f0_quieter_trimmed",
      len(trims) == 1 and "head" in trims[0]["kind"]
      and abs(adj[7]["start"] - s7) <= 0.35)

# ذيل مدمج: بداية سليمة وذيل f0 مختلف => قص ذيل لا رأس
def merged_tail(x, pool, s7):
    pool[7] = anchor(s7, dur=5.2, label="merged_suspect")
    voice(x, s7, s7 + 3.1, 110, seed=85)
    voice(x, s7 + 3.2, s7 + 5.2, 178, rms=0.13, seed=86)

x, pool, pairs, N, DUR, s7 = scene(merged_tail)
adj, trims = cand.decontaminate_v3(pairs, pool, N, DUR, x, SR)
check("merged_tail_trimmed_head_kept",
      len(trims) == 1 and "tail" in trims[0]["kind"]
      and abs(adj[7]["start"] - s7) < 0.01
      and adj[7]["end"] <= s7 + 3.8)

# غامضة: مبكرة 1.1 متصلة تمامًا بلا انقطاع => لا قص،
# وتدقيق v3 يعلّمها مراجعة (نقاط) بدل مرور/قص صامت
def ambiguous(x, pool, s7):
    pool[7] = anchor(s7 - 1.1, dur=4.2)
    voice(x, s7 - 1.1, s7 + 3.1, 110, seed=87)

x, pool, pairs, N, DUR, s7 = scene(ambiguous)
adj, trims = cand.decontaminate_v3(pairs, pool, N, DUR, x, SR)
a = cand.verify_slip_v3(pairs, pool, N, DUR, x, SR)
check("ambiguous_early_no_trim_flagged_review",
      trims == [] and not a["passed"]
      and len(a["ambiguous_long_early"]) == 1)

# تعيين سليم كامل يمر
def clean(x, pool, s7):
    voice(x, s7, s7 + 3.1, 112, seed=88)

x, pool, pairs, N, DUR, s7 = scene(clean)
a = cand.verify_slip_v3(pairs, pool, N, DUR, x, SR)
adj, trims = cand.decontaminate_v3(pairs, pool, N, DUR, x, SR)
check("clean_full_passes_no_trim", a["passed"] and trims == [])

passed = sum(checks.values())
print("وحدة: %d/%d" % (passed, len(checks)))
raise SystemExit(0 if passed == len(checks) else 1)
