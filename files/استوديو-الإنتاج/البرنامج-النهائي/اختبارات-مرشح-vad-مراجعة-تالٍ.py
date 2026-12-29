#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح VAD التالي — مركّب مكشوف ببذور تطوير
5551xxx فقط، لا بذور بوابة. اقتراحات فقط."""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


nxt = _load("vad_next_tests", "مرشح-vad-مراجعة-تالٍ.py")
gate = _load("vad_next_gate_synth", "بوابة-محتجزة-vad-إنقاذ.py")


def _build(seed=5551001, noise="fan", level_db=-21, whisper=True,
           breath=True, variable=None, speech=True):
    rng = np.random.default_rng(seed)
    dur, n = 40.0, 40 * SR
    voice, truth = np.zeros(n), []
    if speech:
        for s in (2.0, 10.0, 18.0, 27.0, 34.0):
            length = float(rng.uniform(2.6, 3.4))
            seg = gate._speech(int(length * SR), rng,
                               f0=float(rng.uniform(98, 132))) * 0.22
            voice[int(s * SR):int(s * SR) + len(seg)] += seg
            truth.append((s, s + length, "normal"))
        if whisper:
            seg = gate._whisper(int(2.2 * SR), rng) * 0.22 \
                * 10 ** (-33 / 20)
            voice[int(14.2 * SR):int(14.2 * SR) + len(seg)] += seg
            truth.append((14.2, 16.4, "whisper"))
        if breath:
            seg = gate._colored(int(0.55 * SR), rng, "white")
            sp = np.fft.rfft(seg)
            fr = np.fft.rfftfreq(len(seg), 1 / SR)
            sp[(fr < 500) | (fr > 3200)] *= 0.1
            seg = np.fft.irfft(sp, len(seg))
            seg /= (np.sqrt(np.mean(seg ** 2)) + 1e-12)
            voice[int(23.4 * SR):int(23.4 * SR) + len(seg)] += \
                seg * 0.22 * 10 ** (-14 / 20)
            truth.append((23.4, 23.95, "breath"))
    t = np.arange(n) / SR
    if variable == "osc":
        lvl = -22 + 8 * np.sin(2 * np.pi * t / 13.0)
    elif variable == "jump":
        lvl = np.where(t < 20, -28.0, -15.0)
    else:
        lvl = np.full(n, float(level_db))
    x = voice + gate._colored(n, rng, noise) * 0.22 * 10 ** (lvl / 20)
    return x, truth


def _cov(islands, a, b):
    return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
               for z in islands) / (b - a)


def run_tests():
    checks = {}

    # ضجيج وحده: no_speech صريحة، صفر جزر، لا اقتراح قص
    x, _ = _build(5551002, speech=False)
    sel = nxt.select_vad_next(x)
    spans, _ = nxt.propose_silence_cuts_next(x)
    checks["noise_only_no_speech"] = (
        sel["state"] == "no_speech" and sel["islands"] == []
        and spans == [])
    checks["proposals_only"] = (
        sel["auto_delete"] is False and sel["auto_apply"] is False
        and sel["needs_human_approval"] is True)

    # ضجيج متغير متموج + همس -33: حالة متكيفة وتغطية همس
    x, truth = _build(5551003, variable="osc")
    sel = nxt.select_vad_next(x)
    w = [ _cov(sel["islands"], a, b) for a, b, k in truth
          if k == "whisper"]
    checks["osc_adaptive_whisper"] = (
        sel["state"] == "adaptive" and w and w[0] >= 0.5)
    checks["osc_floor_spread_measured"] = (
        sel["floor"]["floor_spread_p10_p90_db"] >= 4.0)

    # قفزة مستوى + همس: لا انهيار جزر عبر الوقفات
    x, truth = _build(5551004, variable="jump")
    sel = nxt.select_vad_next(x)
    checks["jump_not_collapsed"] = (
        sel["state"] in ("adaptive", "review")
        and sel["adaptive_coverage"] <= 0.85)

    # مروحة عالية -15 + همس -33
    x, truth = _build(5551005, level_db=-15)
    sel = nxt.select_vad_next(x)
    w = [_cov(sel["islands"] + sel["bursts"], a, b)
         for a, b, k in truth if k == "whisper"]
    checks["high_fan_whisper_protected"] = bool(w) and w[0] >= 0.5

    # نَفَس عالٍ: ليس جزيرة، لكنه محمي بدفقة
    x, truth = _build(5551006, level_db=-21)
    sel = nxt.select_vad_next(x)
    br = [(a, b) for a, b, k in truth if k == "breath"][0]
    checks["breath_not_island_but_protected"] = (
        _cov(sel["islands"], *br) <= 0.35
        and _cov(sel["islands"] + sel["bursts"], *br) >= 0.5)

    # صمت رقمي: no_speech/review بلا انهيار ولا قص
    sel = nxt.select_vad_next(np.zeros(SR * 5))
    checks["digital_silence_safe"] = (
        sel["state"] in ("no_speech", "review")
        and sel["islands"] == [])

    passed = sum(1 for v in checks.values() if v)
    return {"passed": passed, "total": len(checks), "checks": checks}


if __name__ == "__main__":
    import json
    res = run_tests()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] == res["total"] else 1)
