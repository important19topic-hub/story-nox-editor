#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح VAD حماية همس — مكشوفة/تطوير فقط
(حالات بوابة اللاحق المكشوفة 7741xxx وبذور تطوير 5553xxx)،
لا بذور بوابة حماية الهمس. اقتراحات فقط."""
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


grd = _load("vad_guard_tests", "مرشح-vad-حماية-همس.py")
gate = _load("vad_guard_gate_synth", "بوابة-محتجزة-vad-لاحق.py")


def _cov(islands, a, b):
    return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
               for z in islands) / max(b - a, 1e-9)


def _case(spec):
    x, truth, _dur = gate.build_case(spec)
    sel = grd.select_vad_guard(x)
    spans, sel2 = grd.propose_silence_cuts_guard(x, sel=sel)
    return x, truth, sel, spans, sel2


def _false_flags(sel, truth):
    ev = [(a, b) for a, b, k in truth
          if k in ("laugh", "cry", "overlap")]
    return sum(1 for f in sel["review_flags"]
               if f["type"] in ("nonverbal_review",
                                "overlap_review")
               and not any(min(f["end"], b) - max(f["start"], a)
                           >= 0.3 for a, b in ev))


def run_tests():
    checks = {}

    # وحدة أعلام: مطلق زائف يُلغى، نسبي شاذ يبقى، همس f0 عالٍ لا علم
    def isl(start, per, flat, f0=115):
        return {"start": start, "end": start + 2.5,
                "kind": "normal", "per_median": per,
                "flat_window_max": flat, "flat_median": 0.03,
                "f0_median": f0, "f0_strong_frac": 0.95}
    islands = [isl(0, 0.62, 0.045), isl(4, 0.60, 0.040),
               isl(8, 0.64, 0.038), isl(12, 0.44, 0.050),
               isl(16, 0.50, 0.420, f0=390)]
    inherited = [{"type": "overlap_review", "start": 0,
                  "end": 2.5},
                 {"type": "nonverbal_review", "start": 20,
                  "end": 21}]
    flags, _info = grd._prune_flags(islands, inherited)
    ov = [f for f in flags if f["type"] == "overlap_review"]
    checks["flag_relative_only"] = (
        len(ov) == 1 and ov[0]["start"] == 12
        and any(f["type"] == "nonverbal_review" for f in flags))

    # أبيض متغير مكشوف: همس محمي بلا ادعاء كشف، أكل صفر
    _x, truth, sel, spans, _s2 = _case(
        ("osc13_white", 7741007, "variable_hard", "white",
         "osc13_-24pm6", ["events"]))
    wprot = [_cov(sel["islands"] + sel["bursts"], a, b)
             for a, b, k in truth if k == "whisper"]
    low = sel["low_sensitivity_gaps"]
    checks["white_variable_whisper_protected"] = (
        bool(wprot) and float(np.mean(wprot)) >= 0.8
        and gate._eaten(spans, truth) <= 0.05
        and len(low) >= 1
        and all(g["detection_claim"] is False
                and g["auto_delete"] is False
                and g["auto_apply"] is False for g in low))
    checks["white_variable_false_flags_low"] = (
        _false_flags(sel, truth) <= 1)

    # أزرق متغير مكشوف: أكل صفر تقريبًا وحماية عالية
    _x, truth, sel, spans, _s2 = _case(
        ("osc13_blue", 7741008, "variable_hard", "blue",
         "osc13_-25pm6", ["events"]))
    wprot = [_cov(sel["islands"] + sel["bursts"], a, b)
             for a, b, k in truth if k == "whisper"]
    checks["blue_variable_whisper_protected"] = (
        bool(wprot) and float(np.mean(wprot)) >= 0.8
        and gate._eaten(spans, truth) <= 0.05)

    # أبيض مستقر: لا حجب شامل، اقتراحات صمت تبقى
    _x, truth, sel, spans, _s2 = _case(
        ("white25", 7741013, "stationary", "white", -25,
         ["events"]))
    checks["stationary_white_not_blocked"] = (
        len(spans) >= 3 and gate._eaten(spans, truth) <= 0.05)

    # مروحة عالية: اقتراحات تبقى وأكل صفر
    _x, truth, sel, spans, _s2 = _case(
        ("fan14_whisper", 7741009, "high_fan", "fan", -14,
         ["events"]))
    checks["high_fan_proposals_kept"] = (
        len(spans) >= 4 and gate._eaten(spans, truth) <= 0.05)

    # ضجيج متغير وحده تطوير: no_speech/review صفر قص
    ok = True
    seed = 5553401
    for color in ("white", "blue", "pink", "fan"):
        _x, _t, sel, spans, _s2 = _case(
            ("dev_noise", seed, "noise_only", color,
             "osc11_-23pm7", []))
        seed += 1
        ok = ok and sel["state"] in ("no_speech", "review") \
            and spans == []
    checks["variable_noise_only_safe"] = ok

    # موسيقى + كلام تطوير: v5 يبقى بالتأييد مع سبب صريح
    _x, _t, sel, _sp, _s2 = _case(
        ("dev_music_speech", 5552002, "clean_music", "pink",
         -46, ["events", "music"]))
    checks["v5_stays_when_corroborated"] = (
        sel["state"] == "v5"
        and "تأييد" in sel["v5_decision_reason"])

    # صمت رقمي واقتراحات فقط وحجب review/no_speech
    sel = grd.select_vad_guard(np.zeros(SR * 5))
    spans, _ = grd.propose_silence_cuts_guard(np.zeros(SR * 5))
    checks["digital_silence_safe"] = (
        sel["state"] in ("no_speech", "review")
        and sel["islands"] == [] and spans == [])
    checks["proposals_only"] = (
        sel["auto_delete"] is False
        and sel["auto_apply"] is False
        and sel["needs_human_approval"] is True)
    blocked = {}
    for state in ("review", "no_speech"):
        sp, _ = grd.propose_silence_cuts_guard(
            np.zeros(SR), sel={"state": state, "islands": [],
                               "bursts": [], "review_flags": []})
        blocked[state] = sp == []
    checks["review_no_speech_no_cuts"] = all(blocked.values())

    passed = sum(1 for v in checks.values() if v)
    return {"passed": passed, "total": len(checks),
            "checks": checks}


if __name__ == "__main__":
    res = run_tests()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] == res["total"] else 1)
