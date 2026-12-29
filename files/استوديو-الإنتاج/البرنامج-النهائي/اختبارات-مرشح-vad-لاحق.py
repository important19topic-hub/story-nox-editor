#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح VAD اللاحق — بذور تطوير/مكشوفة فقط
(5551xxx/5552xxx/5553xxx وحالات بوابة التالي المكشوفة)،
لا بذور بوابة لاحقة. اقتراحات فقط."""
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


lat = _load("vad_later_tests", "مرشح-vad-لاحق.py")
gate = _load("vad_later_gate_synth", "بوابة-محتجزة-vad-مراجعة-تالٍ.py")


def _cov(islands, a, b):
    return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
               for z in islands) / max(b - a, 1e-9)


def _case(spec):
    x, truth, _dur = gate.build_case(spec)
    sel = lat.select_vad_later(x)
    spans, sel2 = lat.propose_silence_cuts_later(x, sel=sel)
    return x, truth, sel, spans, sel2


def run_tests():
    checks = {}

    # وحدة شكل: نمط مشترك يُخفَّض، وهمس سياقي خافت يُحمى
    isl = {"start": 0.0, "end": 2.0, "kind": "whisper",
           "peak_score_db": 7.0, "low_ratio_db": 6.0,
           "mid_ratio_db": 5.6, "high_ratio_db": 5.8,
           "fric_ratio_db": 5.7, "per_median": 0.25,
           "f0_strong_frac": 0.1, "f0_median": 250,
           "rms_db_rel_median": -15.0}
    checks["common_mode_demoted"] = lat._is_common_mode_noise(
        isl, has_reference=True)[0] is True
    quiet = dict(isl, rms_db_rel_median=-26.0)
    checks["quiet_whisper_context_kept"] = lat._is_common_mode_noise(
        quiet, has_reference=True)[0] is False
    shaped = dict(isl, fric_ratio_db=12.0)
    checks["shaped_whisper_kept"] = lat._is_common_mode_noise(
        shaped, has_reference=True)[0] is False

    # ضجيج متغير وحده بألوان متعددة: no_speech/review، صفر قص
    ok = True
    seed = 5553001
    for color in ("fan", "pink", "white", "blue", "brown"):
        for level in ("osc11_-22pm7", "jump_-27_-16_-23"):
            _x, _t, sel, spans, _s2 = _case(
                ("dev_noise", seed, "noise_only", color, level, []))
            seed += 1
            false_s = sum(z["end"] - z["start"]
                          for z in sel["islands"])
            ok = ok and sel["state"] in ("no_speech", "review") \
                and spans == [] and false_s <= 1.1
    checks["variable_noise_only_safe"] = ok

    # موسيقى وحده: لا جزر زائفة ولا قص
    _x, _t, sel, spans, _s2 = _case(
        ("dev_music_only", 5553201, "clean_music", "pink", -48,
         ["music_loud", "no_speech"]))
    checks["music_only_safe"] = (
        sel["state"] in ("no_speech", "review") and spans == []
        and sel["islands"] == [])

    # موسيقى + كلام وv5 غير منهار مؤيَّد: v5 يبقى
    _x, _t, sel, _sp, _s2 = _case(
        ("dev_music_speech", 5552002, "clean_music", "pink", -46,
         ["events", "music"]))
    checks["v5_stays_when_corroborated"] = sel["state"] == "v5"

    # همس -33 تحت أبيض مستقر: لا يُخفَّض كنمط مشترك
    _x, truth, sel, _sp, _s2 = _case(
        ("dev_white", 5553202, "stationary", "white", -26,
         ["events"]))
    w = [_cov(sel["islands"], a, b) for a, b, k in truth
         if k == "whisper"]
    checks["white_whisper_kept"] = bool(w) and min(w) >= 0.5

    # وردي قافز نزولًا (مكشوفة التالي): أكل صمت صفر
    _x, truth, sel, spans, _s2 = _case(
        ("jump_pink_down", 9932004, "variable", "pink",
         "jump_-15_-26", ["events"]))
    checks["jump_pink_no_eaten"] = gate._eaten(spans, truth) <= 0.05

    # ضجيج متموج وحده مكشوف: no_speech صفر زائفة صفر قص
    _x, _t, sel, spans, _s2 = _case(
        ("noise_osc_fan", 9932019, "noise_only", "fan",
         "osc11_-22pm7", []))
    checks["exposed_osc_noise_no_speech"] = (
        sel["state"] == "no_speech" and sel["islands"] == []
        and spans == [])

    # همس وحده: ليست no_speech
    _x, truth, sel, _sp, _s2 = _case(
        ("dev_whisper_only", 5553203, "whisper_only", "fan", -24,
         ["whisper_only"]))
    w = [_cov(sel["islands"], a, b) for a, b, k in truth
         if k == "whisper"]
    checks["whisper_only_detected"] = (
        sel["state"] != "no_speech" and bool(w)
        and float(np.mean(w)) >= 0.7)

    # صمت رقمي واقتراحات فقط
    sel = lat.select_vad_later(np.zeros(SR * 5))
    spans, _ = lat.propose_silence_cuts_later(np.zeros(SR * 5))
    checks["digital_silence_safe"] = (
        sel["state"] in ("no_speech", "review")
        and sel["islands"] == [] and spans == [])
    checks["proposals_only"] = (
        sel["auto_delete"] is False and sel["auto_apply"] is False
        and sel["needs_human_approval"] is True)
    blocked = {}
    for state in ("review", "no_speech"):
        sp, _ = lat.propose_silence_cuts_later(
            np.zeros(SR), sel={"state": state, "islands": [],
                               "bursts": [], "review_flags": []})
        blocked[state] = sp == []
    checks["review_no_speech_no_cuts"] = all(blocked.values())

    passed = sum(1 for v in checks.values() if v)
    return {"passed": passed, "total": len(checks), "checks": checks}


if __name__ == "__main__":
    res = run_tests()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] == res["total"] else 1)
