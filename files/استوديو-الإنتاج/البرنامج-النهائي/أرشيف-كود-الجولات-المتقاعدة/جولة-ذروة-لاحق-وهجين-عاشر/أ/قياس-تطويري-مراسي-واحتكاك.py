#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس تطويري فقط على حالات البوابة المكشوفة 8851xxx + طقس
تطويري 5519201+: سمات المراسي (مدة/ذروة/f0/توافقية/تعديل سعة/
تسطّح) مقابل الحقيقة، وأرضية احتكاك محلية داخل قص مقترح.
لا علاقة له ببذور البوابة الجديدة."""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(os.path.dirname(HERE))
SR = 16000


def load(key, fn):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(BASE, fn))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


gate = load("dev_gate_old", "بوابة-مرشح-ذروة-ضجيج-وهمس.py")
peak = load("dev_peak_old", "مرشح-ذروة-ضجيج-وهمس.py")
synth = load("dev_synth", "بوابة-محتجزة-vad-إنقاذ.py")


def bandpass(x, lo, hi):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, len(x))


def f0_harm(seg):
    """f0 وتوافقية بالارتباط الذاتي على نطاق 70-400 بعد تمرير منخفض."""
    y = bandpass(seg, 70, 450)
    y = y - y.mean()
    if np.sqrt(np.mean(y ** 2)) < 1e-6:
        return None, 0.0
    # إطارات 60ms كل 30ms
    f0s, harms = [], []
    win, hop = int(0.06 * SR), int(0.03 * SR)
    for i in range(0, max(1, len(y) - win), hop):
        fr = y[i:i + win] * np.hanning(win)
        ac = np.correlate(fr, fr, "full")[len(fr) - 1:]
        if ac[0] <= 0:
            continue
        lo_lag, hi_lag = int(SR / 400), int(SR / 70)
        seg_ac = ac[lo_lag:hi_lag] / ac[0]
        k = int(np.argmax(seg_ac))
        harms.append(float(seg_ac[k]))
        if seg_ac[k] > 0.35:
            f0s.append(SR / (lo_lag + k))
    return (float(np.median(f0s)) if f0s else None,
            float(np.median(harms)) if harms else 0.0)


def am_peak(seg):
    """ذروة تعديل سعة مغلف النطاق المنخفض 0.8-8Hz."""
    y = bandpass(seg, 80, 1200)
    hop = 160
    env = np.array([np.sqrt(np.mean(y[i:i + hop] ** 2))
                    for i in range(0, len(y) - hop, hop)])
    if len(env) < 32 or env.mean() <= 0:
        return None, 0.0
    env = env / env.mean() - 1.0
    sp = np.abs(np.fft.rfft(env * np.hanning(len(env))))
    fr = np.fft.rfftfreq(len(env), hop / SR)
    m = (fr >= 0.8) & (fr <= 8.0)
    if not m.any():
        return None, 0.0
    k = int(np.argmax(sp[m]))
    return float(fr[m][k]), float(sp[m][k] / (np.sum(sp[m]) + 1e-9))


def flatness_low(seg):
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / SR)
    p = spec[(f >= 100) & (f < 900)] + 1e-12
    return float(np.exp(np.mean(np.log(p))) / np.mean(p))


def anchor_feats(x, anchors, truth):
    rows = []
    for z in anchors:
        a, b = int(z["start"] * SR), int(z["end"] * SR)
        seg = x[a:b]
        f0, harm = f0_harm(seg)
        amf, ams = am_peak(seg)
        kinds = [k for ta, tb, k in truth
                 if min(tb, z["end"]) - max(ta, z["start"]) > 0.3]
        rows.append({
            "start": z["start"], "dur": round(z["end"] - z["start"], 2),
            "peak": z["peak_excess_db"], "mean": z["mean_excess_db"],
            "f0": round(f0) if f0 else None, "harm": round(harm, 2),
            "am_hz": round(amf, 1) if amf else None,
            "am_str": round(ams, 2), "flat": round(flatness_low(seg), 3),
            "truth": kinds})
    return rows


for spec in gate.CASES:
    name, seed, cat, color, level, wdb, extras = spec
    if cat not in ("peak_events", "peak", "moderate", "stationary",
                   "clean", "variable"):
        continue
    x, truth, dur, lvl_max = gate.build_case(spec)
    anchors, _ = peak.resistant_anchors(x)
    pa = peak.analyze_peak(x)
    print("\n== %s %s lvlmax=%.1f fric_floor=%.2f anchors=%d truth=%s"
          % (name, cat, lvl_max, pa["fric_floor_p50_db"],
             len(anchors),
             [(round(a, 1), k) for a, b, k in truth]))
    if cat in ("peak_events",) or name in ("peak_w_osc13",):
        for r in anchor_feats(x, anchors, truth):
            print("  ", r)

# طقس تطويري: رياح (هدير منخفض منتفخ) ومطر (احتكاك) في فجوات ذروة
print("\n== طقس تطويري 5519201/2 فوق ذروة بيضاء ==")
for seed, kind in ((5519201, "wind"), (5519202, "rain")):
    rng = np.random.default_rng(seed)
    spec = ("dev_weather", seed, "peak", "white", "osc13_-4pm6",
            -38, [])
    x, truth, dur, _ = gate.build_case(spec)
    # هبة في فجوة 14.0-16.6 (بين جملة 10 وجملة 18)
    n = int(2.6 * SR)
    seg = synth._colored(n, rng, "white")
    if kind == "wind":
        seg = bandpass(seg, 60, 500)
    else:
        seg = bandpass(seg, 1500, 6500)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / (n / SR)) ** 1.5
    seg = seg * env
    seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) \
        * 0.22 * 10 ** (-3 / 20)
    x[int(14.0 * SR):int(14.0 * SR) + n] += seg
    truth = sorted(truth + [(14.0, 16.6, kind)])
    anchors, _ = peak.resistant_anchors(x)
    print(kind, "anchors", len(anchors))
    for r in anchor_feats(x, anchors, truth):
        print("  ", r)
