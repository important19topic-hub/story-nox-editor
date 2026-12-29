#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح VAD اللاحق.

المعايير ومواصفات الحالات مجمدة في CRITERIA/CASES وبصمتها
تُكتب بـ --freeze قبل أي توليد/تقييم. البذور 7741001-7741026
لم تُستخدم في ضبط المرشح (التطوير: مكشوفة التالي
9932001-9932022 وبذرة 20280119 وتطوير 5551xxx-5553xxx).
مقارنة قبل/بعد لكل حالة: مرشح مراجعة تالٍ مقابل اللاحق.
إن فشلت تُعلن مكشوفة ولا يُعاد ضبط المرشح عليها.
اقتراحات فقط: لا حذف آلي ولا نشر ولا فرض افتراضي.
تشغيل: python3 بوابة-محتجزة-vad-لاحق.py --freeze | --run
"""
import hashlib
import importlib.util
import json
import os
import sys
import time

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
SPEECH_RMS = 0.22

CRITERIA = {
    "noise_only_state_in": ["no_speech", "review"],
    "noise_only_false_max_s": 0.5,
    "noise_only_silence_proposals_max": 0,
    "music_only_false_max_s": 0.5,
    "variable_no_collapse": True,
    "selected_false_mean_max_s": 1.0,
    "selected_false_max_s": 3.0,
    "false_reduction_vs_prev_min": 0.40,
    "normal_cov_mean_min": 0.92,
    "normal_cov_case_mean_min": 0.80,
    "whisper_cov_mean_min": 0.75,          # بلا variable_hard
    "whisper_events_cov_ge_half_frac_min": 0.80,
    "variable_whisper_cov_mean_min": 0.70,
    "high_fan_whisper_cov_mean_min": 0.70,
    "variable_hard_whisper_protected_mean_min": 0.70,
    "breath_island_cov_mean_max": 0.35,
    "breath_protected_cov_mean_min": 0.70,
    "silence_eaten_total_max_s": 0.35,
    "nonverbal_flag_recall_min": 0.75,
    "overlap_flag_recall_min": 0.60,
    "false_flags_total_max": 14,
    "v5_stays_speech_not_collapsed_frac_min": 0.80,
    "v5_stays_pool_min": 2,
    "whisper_only_not_no_speech": True,
    "silence_proposals_adaptive_frac_min": 0.80,
    "proposals_only_required": True,
    "runtime_per_case_max_s": 30.0,
}

# (اسم، بذرة، فئة، ضجيج، مستوى/نمط، إضافات)
CASES = [
    ("osc9_fan",        7741001, "variable", "fan",   "osc9_-23pm8",   ["events"]),
    ("osc21_pink",      7741002, "variable", "pink",  "osc21_-25pm7",  ["events"]),
    ("jump_fan_up2",    7741003, "variable", "fan",   "jump_-26_-17_-22", ["events"]),
    ("jump_pink_down2", 7741004, "variable", "pink",  "jump_-16_-27",  ["events"]),
    ("ramp_fan_up2",    7741005, "variable", "fan",   "ramp_-28_-15",  ["events"]),
    ("ramp_brown_down2", 7741006, "variable", "brown", "ramp_-15_-27", ["events"]),
    ("osc13_white",     7741007, "variable_hard", "white", "osc13_-24pm6", ["events"]),
    ("osc13_blue",      7741008, "variable_hard", "blue",  "osc13_-25pm6", ["events"]),
    ("fan14_whisper",   7741009, "high_fan", "fan",   -14, ["events"]),
    ("fan15_breath2",   7741010, "high_fan", "fan",   -15, ["events"]),
    ("fan17_overlap",   7741011, "high_fan", "fan",   -17, ["events"]),
    ("pink22_hum",      7741012, "stationary", "pink", -22, ["events", "hum"]),
    ("white25",         7741013, "stationary", "white", -25, ["events"]),
    ("blue24",          7741014, "stationary", "blue", -24, ["events"]),
    ("brown18",         7741015, "stationary", "brown", -18, ["events"]),
    ("clean_speech2",   7741016, "clean_music", "pink", -48, ["events"]),
    ("music_speech2",   7741017, "clean_music", "pink", -46, ["events", "music"]),
    ("music_speech3",   7741018, "clean_music", "pink", -40, ["events", "music"]),
    ("music_only2",     7741019, "clean_music", "pink", -48, ["music_loud", "no_speech"]),
    ("noise_fan20",     7741020, "noise_only", "fan", -20, []),
    ("noise_pink23",    7741021, "noise_only", "pink", -23, []),
    ("noise_osc_fan2",  7741022, "noise_only", "fan", "osc9_-23pm8", []),
    ("noise_osc_pink2", 7741023, "noise_only", "pink", "osc13_-24pm7", []),
    ("noise_jump_white", 7741024, "noise_only", "white", "jump_-28_-17_-23", []),
    ("burst_pauses2",   7741025, "burst", "burst", -19, ["events"]),
    ("whisper_only2",   7741026, "whisper_only", "fan", -23, ["whisper_only"]),
]


def fingerprint():
    payload = json.dumps({"criteria": CRITERIA, "cases": CASES},
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _level_curve(level, t, rng):
    n = len(t)
    if isinstance(level, (int, float)):
        return np.full(n, float(level))
    if level.startswith("osc"):
        head, rest = level[3:].split("_", 1)
        period = float(head)
        center, amp = rest.split("pm")
        return float(center) + float(amp) * np.sin(
            2 * np.pi * t / period + rng.uniform(0, 6))
    if level.startswith("jump"):
        vals = [float(v) for v in level.split("_")[1:]]
        if len(vals) == 2:
            return np.where(t < 24, vals[0], vals[1])
        lvl = np.where(t < 21, vals[0], vals[1])
        return np.where(t > 39, vals[2], lvl)
    if level.startswith("ramp"):
        _r, lo, hi = level.split("_")
        return np.linspace(float(lo), float(hi), n)
    raise ValueError(level)


def build_case(spec):
    """مركّب موسوم بنفس مولدات المكشوفة: جمل + همس×2 + نَفَس +
    ضحك + بكاء + تداخل حقيقي فوق جملة، مواضع بالبذرة."""
    name, seed, cat, color, level, extras = spec
    synth = _load("gate_later_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_later_v5synth", "تدريب-ديناميكية-أوسع.py")
    rng = np.random.default_rng(seed)
    dur = 52.0
    n = int(dur * SR)
    voice = np.zeros(n)
    truth = []

    def place(seg, at, kind, rms_db=0.0):
        seg = np.asarray(seg, dtype=np.float64)
        seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) \
            * SPEECH_RMS * 10 ** (rms_db / 20)
        a = int(at * SR)
        voice[a:a + len(seg)] += seg[:max(0, n - a)]
        truth.append((round(at, 3), round(at + len(seg) / SR, 3), kind))

    if "no_speech" not in extras and cat != "noise_only":
        if "whisper_only" in extras:
            for at in (4.0, 14.0, 24.0, 34.0):
                place(synth._whisper(int(2.2 * SR), rng),
                      at + rng.uniform(-0.4, 0.4), "whisper", -33)
        else:
            starts = [2.0, 10.0, 18.0, 27.0, 36.0, 45.0]
            sent = []
            for s in starts:
                length = float(rng.uniform(2.8, 3.4))
                at = s + rng.uniform(-0.3, 0.3)
                place(synth._speech(int(length * SR), rng,
                                    f0=float(rng.uniform(98, 132))),
                      at, "normal")
                sent.append((at, at + length))
            for at in (6.2, 32.2):
                place(synth._whisper(int(2.2 * SR), rng),
                      at + rng.uniform(-0.4, 0.4), "whisper", -33)
            seg = synth._colored(int(0.55 * SR), rng, "white")
            sp = np.fft.rfft(seg)
            fr = np.fft.rfftfreq(len(seg), 1 / SR)
            sp[(fr < 500) | (fr > 3200)] *= 0.1
            place(np.fft.irfft(sp, len(seg)),
                  41.3 + rng.uniform(-0.3, 0.3), "breath", -14)
            place(v5._synth_laugh(rng, 1.35),
                  14.5 + rng.uniform(-0.3, 0.3), "laugh", -3)
            place(v5._synth_cry(rng, 1.7),
                  22.5 + rng.uniform(-0.3, 0.3), "cry", -2)
            place(synth._speech(int(2.4 * SR), rng, f0=168.0),
                  sent[3][0] + 0.8, "overlap", -2)
    t = np.arange(n) / SR
    if color == "burst":
        noise = synth._colored(n, rng, "fan") * SPEECH_RMS \
            * 10 ** (level / 20)
        mask = np.ones(n)
        for a, b, _k in truth:
            mask[int(max(0, a - 0.3) * SR):int((b + 0.3) * SR)] = 0
        x = voice + noise * mask
    else:
        lvl = _level_curve(level, t, rng)
        x = voice + synth._colored(n, rng, color) * SPEECH_RMS \
            * 10 ** (lvl / 20)
    if "hum" in extras:
        x = x + SPEECH_RMS * 10 ** (-30 / 20) * np.sqrt(2) \
            * np.sin(2 * np.pi * 50 * t)
    if "music" in extras or "music_loud" in extras:
        lvl_m = -18 if "music_loud" in extras else -20
        music = np.zeros(n)
        for i, root in enumerate((110.0, 98.0, 87.3, 130.8) * 4):
            a, b = i * 3.7, min(dur, (i + 1) * 3.7)
            seg_t = t[int(a * SR):int(b * SR)]
            music[int(a * SR):int(b * SR)] += sum(
                np.sin(2 * np.pi * root * m * seg_t) / m
                for m in (1, 1.5, 2, 3))
        music /= (np.sqrt(np.mean(music ** 2)) + 1e-12)
        x = x + music * SPEECH_RMS * 10 ** (lvl_m / 20)
    peak = np.abs(x).max()
    if peak > 0.98:
        x = x / peak * 0.98
    return x, truth, dur


def _cov(islands, a, b):
    return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
               for z in islands) / max(b - a, 1e-9)


def _false_s(islands, truth):
    speech = [(a, b) for a, b, k in truth if k != "breath"]
    out = 0.0
    for z in islands:
        covered = sum(max(0.0, min(z["end"], b) - max(z["start"], a))
                      for a, b in speech)
        out += max(0.0, (z["end"] - z["start"]) - covered)
    return out


def _eaten(spans, truth):
    return sum(max(0.0, min(p["proposed_cut"]["end"], b)
                   - max(p["proposed_cut"]["start"], a))
               for p in spans for a, b, k in truth if k != "breath")


def _flagged(flags, a, b, types):
    return any(f["type"] in types
               and min(f["end"], b) - max(f["start"], a) >= 0.3
               for f in flags)


def evaluate():
    lat = _load("gate_later_candidate", "مرشح-vad-لاحق.py")
    prev = _load("gate_later_prev", "مرشح-vad-مراجعة-تالٍ.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, extras = spec
        x, truth, dur = build_case(spec)
        t0 = time.time()
        sel = lat.select_vad_later(x)
        spans, sel2 = lat.propose_silence_cuts_later(x, sel=sel)
        runtime = time.time() - t0
        sel0 = prev.select_vad_next(x)
        spans0, _ = prev.propose_silence_cuts_next(x, sel=sel0)

        def metrics(sel_, sp):
            by = {}
            for kind in ("normal", "whisper", "breath", "laugh",
                         "cry", "overlap"):
                ev = [(a, b) for a, b, k in truth if k == kind]
                by[kind + "_cov"] = [round(_cov(sel_["islands"], a, b), 3)
                                     for a, b in ev]
            by["whisper_protected_cov"] = [
                round(_cov(sel_["islands"] + sel_["bursts"], a, b), 3)
                for a, b, k in truth if k == "whisper"]
            by["breath_protected_cov"] = [
                round(_cov(sel_["islands"] + sel_["bursts"], a, b), 3)
                for a, b, k in truth if k == "breath"]
            nv = [(a, b) for a, b, k in truth if k in ("laugh", "cry")]
            ov = [(a, b) for a, b, k in truth if k == "overlap"]
            flag_events = nv + ov
            false_flags = sum(
                1 for f in sel_["review_flags"]
                if f["type"] in ("nonverbal_review", "overlap_review")
                and not any(min(f["end"], b) - max(f["start"], a) >= 0.3
                            for a, b in flag_events))
            return {
                **by,
                "state": sel_["state"],
                "false_island_s": round(_false_s(sel_["islands"], truth), 3),
                "silence_proposals": len(sp),
                "silence_eaten_s": round(_eaten(sp, truth), 3),
                "nonverbal_flagged": [
                    _flagged(sel_["review_flags"], a, b,
                             ("nonverbal_review",)) for a, b in nv],
                "overlap_flagged": [
                    _flagged(sel_["review_flags"], a, b,
                             ("overlap_review",)) for a, b in ov],
                "false_flags": false_flags,
                "proposals_only": all(
                    p.get("auto_delete") is False
                    and p.get("auto_apply", False) is False
                    and p.get("needs_human_approval", True)
                    for p in sp),
            }

        row = {
            "case": name, "seed": seed, "category": cat,
            "noise": color, "level": str(level), "extras": extras,
            "duration_s": dur, "truth": truth,
            "state": sel["state"], "needs_review": sel["needs_review"],
            "v5_coverage": sel["v5_coverage"],
            "v5_collapsed": sel["v5_collapsed"],
            "v5_corroborated_frac": sel["v5_corroborated_frac"],
            "adaptive_coverage": sel["adaptive_coverage"],
            "demoted_common_mode": sel["demoted_common_mode"],
            "low_sensitivity_gaps": len(
                sel2.get("low_sensitivity_gaps", [])),
            "floor_spread_db": (sel["floor"] or {}).get(
                "floor_spread_p10_p90_db"),
            "after": metrics(sel, spans),
            "before_prev_candidate": metrics(sel0, spans0),
            "runtime_s": round(runtime, 2),
        }
        rows.append(row)
        print("%s seed=%d %s state=%s false %.2f->%.2f whisper=%s "
              "eaten=%.2f props=%d nv=%s ov=%s ff=%d" % (
                  name, seed, cat, sel["state"],
                  row["before_prev_candidate"]["false_island_s"],
                  row["after"]["false_island_s"],
                  row["after"]["whisper_cov"],
                  row["after"]["silence_eaten_s"],
                  row["after"]["silence_proposals"],
                  row["after"]["nonverbal_flagged"],
                  row["after"]["overlap_flagged"],
                  row["after"]["false_flags"]), flush=True)
    return rows


def judge(rows):
    c = CRITERIA
    checks = []

    def check(name, cond, detail):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)})

    noise = [r for r in rows if r["category"] == "noise_only"]
    speech = [r for r in rows if r["category"] != "noise_only"
              and r["case"] != "music_only2"]
    variable = [r for r in rows if r["category"] == "variable"]
    var_all = [r for r in rows if r["category"] in
               ("variable", "variable_hard")]
    var_hard = [r for r in rows if r["category"] == "variable_hard"]
    high_fan = [r for r in rows if r["category"] == "high_fan"]
    check("noise_only_state",
          all(r["state"] in c["noise_only_state_in"] for r in noise),
          [r["state"] for r in noise])
    check("noise_only_false",
          max(r["after"]["false_island_s"] for r in noise)
          <= c["noise_only_false_max_s"],
          [r["after"]["false_island_s"] for r in noise])
    check("noise_only_no_silence_proposals",
          all(r["after"]["silence_proposals"]
              <= c["noise_only_silence_proposals_max"] for r in noise),
          [r["after"]["silence_proposals"] for r in noise])
    mo = [r for r in rows if r["case"] == "music_only2"]
    check("music_only_safe",
          bool(mo) and all(
              r["state"] in ("no_speech", "review")
              and r["after"]["false_island_s"]
              <= c["music_only_false_max_s"]
              and r["after"]["silence_proposals"] == 0 for r in mo),
          [(r["state"], r["after"]["false_island_s"],
            r["after"]["silence_proposals"]) for r in mo])
    check("variable_no_collapse",
          all(r["adaptive_coverage"] <= 0.85
              and r["state"] in ("adaptive", "review", "v5")
              for r in var_all),
          [(r["state"], r["adaptive_coverage"]) for r in var_all])
    falses = [r["after"]["false_island_s"] for r in speech]
    check("selected_false_mean",
          float(np.mean(falses)) <= c["selected_false_mean_max_s"],
          "mean=%.3f" % np.mean(falses))
    check("selected_false_max",
          max(falses) <= c["selected_false_max_s"],
          "max=%.3f" % max(falses))
    before_tot = sum(r["before_prev_candidate"]["false_island_s"]
                     for r in rows)
    after_tot = sum(r["after"]["false_island_s"] for r in rows)
    red = 1 - after_tot / before_tot if before_tot else 0
    check("false_reduction_vs_prev",
          red >= c["false_reduction_vs_prev_min"],
          "before=%.2f after=%.2f reduction=%.3f"
          % (before_tot, after_tot, red))
    ncov = [v for r in speech for v in r["after"]["normal_cov"]]
    check("normal_cov_mean",
          bool(ncov) and float(np.mean(ncov))
          >= c["normal_cov_mean_min"], "mean=%.3f" % np.mean(ncov))
    case_means = [float(np.mean(r["after"]["normal_cov"]))
                  for r in speech if r["after"]["normal_cov"]]
    check("normal_cov_case_min",
          bool(case_means)
          and min(case_means) >= c["normal_cov_case_mean_min"],
          "min=%.3f" % min(case_means))
    main_speech = [r for r in speech
                   if r["category"] != "variable_hard"]
    wcov = [v for r in main_speech for v in r["after"]["whisper_cov"]]
    check("whisper_cov_mean",
          bool(wcov) and float(np.mean(wcov))
          >= c["whisper_cov_mean_min"],
          "mean=%.3f n=%d values=%s" % (np.mean(wcov), len(wcov), wcov))
    frac_half = float(np.mean([v >= 0.5 for v in wcov])) if wcov else 0
    check("whisper_events_ge_half_frac",
          frac_half >= c["whisper_events_cov_ge_half_frac_min"],
          "frac=%.3f" % frac_half)
    vw = [v for r in variable for v in r["after"]["whisper_cov"]]
    check("variable_whisper_cov_mean",
          bool(vw) and float(np.mean(vw))
          >= c["variable_whisper_cov_mean_min"],
          "mean=%.3f values=%s" % (np.mean(vw), vw))
    hw = [v for r in high_fan for v in r["after"]["whisper_cov"]]
    check("high_fan_whisper_cov_mean",
          bool(hw) and float(np.mean(hw))
          >= c["high_fan_whisper_cov_mean_min"],
          "mean=%.3f values=%s" % (np.mean(hw), hw))
    vhp = [v for r in var_hard
           for v in r["after"]["whisper_protected_cov"]]
    check("variable_hard_whisper_protected",
          bool(vhp) and float(np.mean(vhp))
          >= c["variable_hard_whisper_protected_mean_min"],
          "mean=%.3f values=%s" % (np.mean(vhp), vhp))
    br = [v for r in speech for v in r["after"]["breath_cov"]]
    check("breath_not_island",
          bool(br) and float(np.mean(br))
          <= c["breath_island_cov_mean_max"],
          "mean=%.3f values=%s" % (np.mean(br), br))
    brp = [v for r in speech
           for v in r["after"]["breath_protected_cov"]]
    check("breath_protected",
          bool(brp) and float(np.mean(brp))
          >= c["breath_protected_cov_mean_min"],
          "mean=%.3f" % np.mean(brp))
    eaten = sum(r["after"]["silence_eaten_s"] for r in rows)
    check("silence_eaten_total",
          eaten <= c["silence_eaten_total_max_s"],
          "eaten=%.3f per_case=%s" % (
              eaten, [r["after"]["silence_eaten_s"] for r in rows]))
    nv = [v for r in rows for v in r["after"]["nonverbal_flagged"]]
    check("nonverbal_flag_recall",
          bool(nv) and float(np.mean(nv))
          >= c["nonverbal_flag_recall_min"],
          "recall=%.3f n=%d" % (np.mean(nv), len(nv)))
    ov = [v for r in rows for v in r["after"]["overlap_flagged"]]
    check("overlap_flag_recall",
          bool(ov) and float(np.mean(ov))
          >= c["overlap_flag_recall_min"],
          "recall=%.3f n=%d" % (np.mean(ov), len(ov)))
    ff = sum(r["after"]["false_flags"] for r in rows)
    check("false_flags_total", ff <= c["false_flags_total_max"],
          "false_flags=%d" % ff)
    not_collapsed = [r for r in speech if r["v5_coverage"] < 0.80]
    frac_v5 = (float(np.mean([r["state"] == "v5"
                              for r in not_collapsed]))
               if not_collapsed else 0.0)
    check("v5_stays_speech_not_collapsed",
          len(not_collapsed) >= c["v5_stays_pool_min"]
          and frac_v5 >= c[
              "v5_stays_speech_not_collapsed_frac_min"],
          "frac=%.3f pool=%d cases=%s" % (
              frac_v5, len(not_collapsed),
              [(r["case"], r["state"], r["v5_coverage"])
               for r in not_collapsed]))
    wo = [r for r in rows if r["category"] == "whisper_only"]
    check("whisper_only_not_no_speech",
          bool(wo) and all(r["state"] != "no_speech" for r in wo),
          [r["state"] for r in wo])
    adaptive_speech = [r for r in speech if r["state"] == "adaptive"]
    prop_frac = (float(np.mean(
        [r["after"]["silence_proposals"] >= 3
         for r in adaptive_speech])) if adaptive_speech else 0)
    check("silence_proposals_adaptive",
          prop_frac >= c["silence_proposals_adaptive_frac_min"],
          "frac=%.3f n=%d" % (prop_frac, len(adaptive_speech)))
    check("proposals_only",
          all(r["after"]["proposals_only"] for r in rows), "")
    check("runtime",
          max(r["runtime_s"] for r in rows)
          <= c["runtime_per_case_max_s"],
          "max=%.2fs" % max(r["runtime_s"] for r in rows))
    passed = sum(1 for ch in checks if ch["pass"])
    return {"passed": passed, "total": len(checks),
            "gate_pass": passed == len(checks), "checks": checks,
            "totals_false_s": {
                "before_prev_candidate": round(before_tot, 3),
                "after_later": round(after_tot, 3)}}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--freeze":
        print(json.dumps({"fingerprint_sha256": fingerprint(),
                          "criteria": CRITERIA, "cases": CASES},
                         ensure_ascii=False, indent=1))
        return 0
    if argv and argv[0] == "--run":
        rows = evaluate()
        verdict = judge(rows)
        out = {"fingerprint_sha256": fingerprint(),
               "criteria": CRITERIA, "cases_spec": CASES,
               "rows": rows, "verdict": verdict}
        path = os.path.join(HERE, "نتائج-بوابة-محتجزة-vad-لاحق.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print(json.dumps(verdict, ensure_ascii=False, indent=1))
        print("wrote", path)
        return 0 if verdict["gate_pass"] else 1
    print("استعمال: --freeze | --run", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
