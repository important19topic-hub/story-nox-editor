#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح VAD ثمن حماية — مكشوفة فقط (بوابتا
اللاحق 7741xxx وحماية الهمس 6647xxx)، لا بذور البوابة
الجديدة 7749xxx. اقتراحات فقط."""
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


cst = _load("vad_cost_tests", "مرشح-vad-ثمن-حماية.py")
synth = _load("vad_cost_synth", "بوابة-محتجزة-vad-لاحق.py")


def _cov(islands, a, b):
    return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
               for z in islands) / max(b - a, 1e-9)


def _case(spec):
    x, truth, _dur = synth.build_case(spec)
    sel = cst.select_vad_cost(x)
    spans, sel2 = cst.propose_silence_cuts_cost(x, sel=sel)
    return x, truth, sel, spans, sel2


def run_tests():
    checks = {}

    # وحدة تخفيض: منخفض مهيمن ونمط مشترك عالٍ يُخفَّضان،
    # همس احتكاكي خافت وعادي لا يُمسان، والحماية باقية
    isl = [
        {"start": 0.0, "end": 1.5, "kind": "whisper",
         "fric_minus_low_db": -19.0, "band_dispersion_db": 19.0,
         "rms_db_rel_median": -16.5, "per_median": 0.22,
         "peak_score_db": 22.0},
        {"start": 2.0, "end": 3.6, "kind": "whisper",
         "fric_minus_low_db": 0.4, "band_dispersion_db": 0.7,
         "rms_db_rel_median": -22.0, "per_median": 0.18,
         "peak_score_db": 7.0},
        {"start": 4.0, "end": 6.2, "kind": "whisper",
         "fric_minus_low_db": 0.8, "band_dispersion_db": 0.8,
         "rms_db_rel_median": -31.0, "per_median": 0.21,
         "peak_score_db": 8.0},
        {"start": 7.0, "end": 9.5, "kind": "normal",
         "fric_minus_low_db": -20.0, "band_dispersion_db": 20.0,
         "rms_db_rel_median": 0.0, "per_median": 0.6,
         "peak_score_db": 30.0},
    ]
    kept, bursts, demoted = cst._demote_uncertain_whisper(isl, [])
    checks["demote_uncertain_only_protected"] = (
        len(kept) == 2 and len(demoted) == 2
        and all(b["protected_from_silence_cut"]
                and b["detection_claim"] is False
                and b["auto_delete"] is False
                and b["auto_apply"] is False for b in demoted))

    # burst مكشوفة: زائفة قصوى موروثة 3.116 تنخفض، أكل صفر،
    # اقتراحات صمت آمنة تُسترجع من قلب ضجيج مُعرَّف
    _x, truth, sel, spans, sel2 = _case(
        ("burst_g", 6647026, "burst", "burst", -18, ["events"]))
    checks["burst_false_max_reduced"] = (
        synth._false_s(sel["islands"], truth) <= 0.6
        and len(sel["demoted_uncertain_whisper"]) >= 2)
    checks["burst_safe_proposals_recovered"] = (
        len(spans) >= 3 and synth._eaten(spans, truth) <= 0.05
        and sel2["safe_silence"]["safe_noise_interior"] >= 1)

    # أزرق متغير مكشوف: زائفة 3.062 تنخفض وهمس محمي وأكل صفر
    _x, truth, sel, spans, _s2 = _case(
        ("osc11_blue_g", 6647005, "variable_hard", "blue",
         "osc11_-24pm6", ["events"]))
    wprot = [_cov(sel["islands"] + sel["bursts"], a, b)
             for a, b, k in truth if k == "whisper"]
    checks["blue_false_reduced_whisper_protected"] = (
        synth._false_s(sel["islands"], truth) <= 0.6
        and float(np.mean(wprot)) >= 0.9
        and synth._eaten(spans, truth) <= 0.05)

    # أبيض متغير مكشوف: حماية همس بلا ادعاء كشف وأكل صفر،
    # ولا قص داخل فجوات عدم اليقين
    _x, truth, sel, spans, _s2 = _case(
        ("osc11_white_g", 6647001, "variable_hard", "white",
         "osc11_-23pm6", ["events"]))
    wprot = [_cov(sel["islands"] + sel["bursts"], a, b)
             for a, b, k in truth if k == "whisper"]
    low = sel.get("low_sensitivity_gaps", [])
    checks["white_variable_protected_no_eaten"] = (
        float(np.mean(wprot)) >= 0.9
        and synth._eaten(spans, truth) <= 0.05
        and all(g["detection_claim"] is False for g in low))

    # وردي قافز مكشوف: اقتراحات آمنة >=4 وأكل صفر
    _x, truth, sel, spans, _s2 = _case(
        ("jump_pink_up_g", 6647008, "variable", "pink",
         "jump_-26_-17_-23", ["events"]))
    checks["pink_safe_proposals"] = (
        len(spans) >= 4 and synth._eaten(spans, truth) <= 0.05
        and all(s["tier"] in ("safe_bound",
                              "safe_noise_interior")
                and s["auto_delete"] is False
                and s["auto_apply"] is False for s in spans))

    # موسيقى+كلام نظام v5 مكشوف: يبقى بالتأييد مع سبب،
    # وموسيقى بأرضية أعلى ينهار فيها فلا يبقى قسرًا
    _x, _t, sel, _sp, _s2 = _case(
        ("music_speech2", 7741017, "clean_music", "pink", -46,
         ["events", "music"]))
    checks["v5_stays_in_home_regime"] = (
        sel["state"] == "v5"
        and sel["v5_corroborated_frac"] >= 0.85
        and "تأييد" in sel["v5_decision_reason"])
    _x, _t, sel, _sp, _s2 = _case(
        ("music_speech_g1", 6647017, "clean_music", "pink", -44,
         ["events", "music"]))
    checks["v5_not_forced_when_collapsed"] = (
        sel["state"] != "v5" and bool(sel["v5_decision_reason"]))

    # ضجيج متغير وحده مكشوف: no_speech/review صفر قص
    ok = True
    for spec in [("noise_osc_white_g", 6647025, "noise_only",
                  "white", "osc11_-23pm6", []),
                 ("noise_jump_white_g", 6647024, "noise_only",
                  "white", "jump_-27_-16_-22", [])]:
        _x, _t, sel, spans, _s2 = _case(spec)
        ok = ok and sel["state"] in ("no_speech", "review") \
            and spans == []
    checks["variable_noise_only_safe"] = ok

    # صمت رقمي واقتراحات فقط وحجب review/no_speech
    sel = cst.select_vad_cost(np.zeros(SR * 5))
    spans, _ = cst.propose_silence_cuts_cost(np.zeros(SR * 5))
    checks["digital_silence_safe"] = (
        sel["state"] in ("no_speech", "review")
        and sel["islands"] == [] and spans == [])
    checks["proposals_only"] = (
        sel["auto_delete"] is False
        and sel["auto_apply"] is False
        and sel["needs_human_approval"] is True
        and sel["proposals_only"] is True)
    blocked = {}
    for state in ("review", "no_speech"):
        sp, _ = cst.propose_silence_cuts_cost(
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
