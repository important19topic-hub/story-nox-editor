#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح VAD حماية همس.

المعايير ومواصفات الحالات مجمدة في CRITERIA/CASES وبصمتها
تُكتب بـ --freeze قبل أي توليد/تقييم. البذور 6647001-6647027
لم تُستخدم في ضبط المرشح (التطوير: مكشوفة اللاحق
7741001-7741026 ومكشوفة التالي 9932xxx وتطوير 5553xxx).
مقارنة قبل/بعد لكل حالة: مرشح VAD لاحق مقابل حماية همس.
معيار بقاء v5 بالتأييد المتكيف شبه الكامل لا بالتغطية
وحدها (تغطية <0.80 مع تأييد جزئي تعني جزر v5 زائفة في
وقفات ضجيج متغير، فإبقاؤه ضرر لا نجاح)، مع إعلان كسر
المعيار القديم في النتائج للصدق. إن فشلت تُعلن مكشوفة
ولا يُعاد ضبط المرشح عليها. اقتراحات فقط: لا حذف آلي
ولا نشر ولا فرض افتراضي.
تشغيل: python3 بوابة-محتجزة-vad-حماية-همس.py --freeze | --run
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

CRITERIA = {
    "noise_only_state_in": ["no_speech", "review"],
    "noise_only_false_max_s": 0.5,
    "noise_only_silence_proposals_max": 0,
    "music_only_false_max_s": 0.5,
    "variable_no_collapse": True,
    "selected_false_mean_max_s": 1.0,
    "selected_false_max_s": 3.0,
    "false_not_worse_than_later_s": 0.5,
    "normal_cov_mean_min": 0.92,
    "normal_cov_case_mean_min": 0.80,
    "whisper_protected_mean_min": 0.85,   # بلا variable_hard
    "whisper_protected_ge_half_frac_min": 0.85,
    "variable_whisper_protected_mean_min": 0.80,
    "high_fan_whisper_protected_mean_min": 0.80,
    "variable_hard_whisper_protected_mean_min": 0.70,
    "breath_island_cov_mean_max": 0.35,
    "breath_protected_cov_mean_min": 0.70,
    "silence_eaten_total_max_s": 0.35,
    "nonverbal_flag_recall_min": 0.75,
    "overlap_flag_recall_min": 0.60,
    "false_flags_total_max": 8,
    "false_flags_reduction_vs_later_min": 0.40,
    "v5_stays_when_corroborated_frac_min": 0.80,
    "v5_corroborated_pool_min": 2,
    "variable_hard_not_v5": True,
    "whisper_only_not_no_speech": True,
    "silence_proposals_adaptive_frac_min": 0.70,
    "proposals_only_required": True,
    "runtime_per_case_max_s": 30.0,
}

# (اسم، بذرة، فئة، ضجيج، مستوى/نمط، إضافات)
CASES = [
    ("osc11_white_g",   6647001, "variable_hard", "white", "osc11_-23pm6", ["events"]),
    ("osc17_white_g",   6647002, "variable_hard", "white", "osc17_-25pm7", ["events"]),
    ("jump_white_g",    6647003, "variable_hard", "white", "jump_-27_-16_-22", ["events"]),
    ("ramp_white_g",    6647004, "variable_hard", "white", "ramp_-27_-16", ["events"]),
    ("osc11_blue_g",    6647005, "variable_hard", "blue",  "osc11_-24pm6", ["events"]),
    ("jump_blue_g",     6647006, "variable_hard", "blue",  "jump_-26_-15_-21", ["events"]),
    ("osc15_fan_g",     6647007, "variable", "fan",   "osc15_-24pm7", ["events"]),
    ("jump_pink_up_g",  6647008, "variable", "pink",  "jump_-26_-17_-23", ["events"]),
    ("ramp_pink_down_g", 6647009, "variable", "pink", "ramp_-16_-27", ["events"]),
    ("osc19_brown_g",   6647010, "variable", "brown", "osc19_-21pm6", ["events"]),
    ("fan14_g",         6647011, "high_fan", "fan",   -14, ["events"]),
    ("fan16_g",         6647012, "high_fan", "fan",   -16, ["events"]),
    ("white26_g",       6647013, "stationary", "white", -26, ["events"]),
    ("blue25_g",        6647014, "stationary", "blue",  -25, ["events"]),
    ("pink23_hum_g",    6647015, "stationary", "pink",  -23, ["events", "hum"]),
    ("clean_g",         6647016, "clean_music", "pink", -47, ["events"]),
    ("music_speech_g1", 6647017, "clean_music", "pink", -44, ["events", "music"]),
    ("music_speech_g2", 6647018, "clean_music", "pink", -38, ["events", "music"]),
    ("music_only_g",    6647019, "clean_music", "pink", -47, ["music_loud", "no_speech"]),
    ("noise_fan_g",     6647020, "noise_only", "fan",   -19, []),
    ("noise_pink_g",    6647021, "noise_only", "pink",  -22, []),
    ("noise_osc_fan_g", 6647022, "noise_only", "fan",   "osc11_-23pm7", []),
    ("noise_osc_pink_g", 6647023, "noise_only", "pink", "osc15_-24pm6", []),
    ("noise_jump_white_g", 6647024, "noise_only", "white", "jump_-27_-16_-22", []),
    ("noise_osc_white_g", 6647025, "noise_only", "white", "osc11_-23pm6", []),
    ("burst_g",         6647026, "burst", "burst", -18, ["events"]),
    ("whisper_only_g",  6647027, "whisper_only", "fan", -24, ["whisper_only"]),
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


def evaluate():
    grd = _load("gate_guard_candidate", "مرشح-vad-حماية-همس.py")
    lat = _load("gate_guard_later", "مرشح-vad-لاحق.py")
    synth = _load("gate_guard_synth", "بوابة-محتجزة-vad-لاحق.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, extras = spec
        x, truth, dur = synth.build_case(spec)
        t0 = time.time()
        sel = grd.select_vad_guard(x)
        spans, sel2 = grd.propose_silence_cuts_guard(x, sel=sel)
        runtime = time.time() - t0
        sel0 = lat.select_vad_later(x)
        spans0, _ = lat.propose_silence_cuts_later(x, sel=sel0)

        def metrics(sel_, sp):
            by = {}
            for kind in ("normal", "whisper", "breath", "laugh",
                         "cry", "overlap"):
                ev = [(a, b) for a, b, k in truth if k == kind]
                by[kind + "_cov"] = [
                    round(synth._cov(sel_["islands"], a, b), 3)
                    for a, b in ev]
            by["whisper_protected_cov"] = [
                round(synth._cov(sel_["islands"] + sel_["bursts"],
                                 a, b), 3)
                for a, b, k in truth if k == "whisper"]
            by["breath_protected_cov"] = [
                round(synth._cov(sel_["islands"] + sel_["bursts"],
                                 a, b), 3)
                for a, b, k in truth if k == "breath"]
            nv = [(a, b) for a, b, k in truth
                  if k in ("laugh", "cry")]
            ov = [(a, b) for a, b, k in truth if k == "overlap"]
            flag_events = nv + ov
            false_flags = sum(
                1 for f in sel_["review_flags"]
                if f["type"] in ("nonverbal_review",
                                 "overlap_review")
                and not any(min(f["end"], b) - max(f["start"], a)
                            >= 0.3 for a, b in flag_events))
            return {
                **by,
                "state": sel_["state"],
                "false_island_s": round(
                    synth._false_s(sel_["islands"], truth), 3),
                "silence_proposals": len(sp),
                "silence_eaten_s": round(
                    synth._eaten(sp, truth), 3),
                "nonverbal_flagged": [
                    synth._flagged(sel_["review_flags"], a, b,
                                   ("nonverbal_review",))
                    for a, b in nv],
                "overlap_flagged": [
                    synth._flagged(sel_["review_flags"], a, b,
                                   ("overlap_review",))
                    for a, b in ov],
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
            "v5_decision_reason": sel.get("v5_decision_reason"),
            "adaptive_coverage": sel["adaptive_coverage"],
            "low_sensitivity_gaps": len(
                sel.get("low_sensitivity_gaps", [])),
            "after": metrics(sel, spans),
            "before_later_candidate": metrics(sel0, spans0),
            "runtime_s": round(runtime, 2),
        }
        rows.append(row)
        print("%s seed=%d %s state=%s false %.2f->%.2f wprot=%s "
              "eaten=%.2f props=%d ff %d->%d low=%d" % (
                  name, seed, cat, sel["state"],
                  row["before_later_candidate"]["false_island_s"],
                  row["after"]["false_island_s"],
                  row["after"]["whisper_protected_cov"],
                  row["after"]["silence_eaten_s"],
                  row["after"]["silence_proposals"],
                  row["before_later_candidate"]["false_flags"],
                  row["after"]["false_flags"],
                  row["low_sensitivity_gaps"]), flush=True)
    return rows


def judge(rows):
    c = CRITERIA
    checks = []

    def check(name, cond, detail):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)})

    noise = [r for r in rows if r["category"] == "noise_only"]
    speech = [r for r in rows if r["category"] != "noise_only"
              and r["case"] != "music_only_g"]
    variable = [r for r in rows if r["category"] == "variable"]
    var_all = [r for r in rows if r["category"] in
               ("variable", "variable_hard")]
    var_hard = [r for r in rows
                if r["category"] == "variable_hard"]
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
              <= c["noise_only_silence_proposals_max"]
              for r in noise),
          [r["after"]["silence_proposals"] for r in noise])
    mo = [r for r in rows if r["case"] == "music_only_g"]
    check("music_only_safe",
          bool(mo) and all(
              r["state"] in ("no_speech", "review")
              and r["after"]["false_island_s"]
              <= c["music_only_false_max_s"]
              and r["after"]["silence_proposals"] == 0
              for r in mo),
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
    before_tot = sum(r["before_later_candidate"]["false_island_s"]
                     for r in rows)
    after_tot = sum(r["after"]["false_island_s"] for r in rows)
    check("false_not_worse_than_later",
          after_tot <= before_tot
          + c["false_not_worse_than_later_s"],
          "before=%.3f after=%.3f" % (before_tot, after_tot))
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
    wprot = [v for r in main_speech
             for v in r["after"]["whisper_protected_cov"]]
    check("whisper_protected_mean",
          bool(wprot) and float(np.mean(wprot))
          >= c["whisper_protected_mean_min"],
          "mean=%.3f n=%d values=%s"
          % (np.mean(wprot), len(wprot), wprot))
    frac_half = (float(np.mean([v >= 0.5 for v in wprot]))
                 if wprot else 0)
    check("whisper_protected_ge_half_frac",
          frac_half >= c["whisper_protected_ge_half_frac_min"],
          "frac=%.3f" % frac_half)
    vw = [v for r in variable
          for v in r["after"]["whisper_protected_cov"]]
    check("variable_whisper_protected_mean",
          bool(vw) and float(np.mean(vw))
          >= c["variable_whisper_protected_mean_min"],
          "mean=%.3f values=%s" % (np.mean(vw), vw))
    hw = [v for r in high_fan
          for v in r["after"]["whisper_protected_cov"]]
    check("high_fan_whisper_protected_mean",
          bool(hw) and float(np.mean(hw))
          >= c["high_fan_whisper_protected_mean_min"],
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
          "mean=%.3f" % np.mean(br))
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
    ff0 = sum(r["before_later_candidate"]["false_flags"]
              for r in rows)
    check("false_flags_total",
          ff <= c["false_flags_total_max"],
          "false_flags=%d before=%d" % (ff, ff0))
    red = 1 - ff / ff0 if ff0 else 0.0
    check("false_flags_reduction_vs_later",
          red >= c["false_flags_reduction_vs_later_min"],
          "before=%d after=%d reduction=%.3f" % (ff0, ff, red))
    corroborated_pool = [
        r for r in speech if not r["v5_collapsed"]
        and r["v5_corroborated_frac"] >= 0.85]
    frac_v5 = (float(np.mean([r["state"] == "v5"
                              for r in corroborated_pool]))
               if corroborated_pool else 0.0)
    old_pool = [r for r in speech if r["v5_coverage"] < 0.80]
    old_frac = (float(np.mean([r["state"] == "v5"
                               for r in old_pool]))
                if old_pool else 0.0)
    check("v5_stays_when_corroborated",
          len(corroborated_pool) >= c["v5_corroborated_pool_min"]
          and frac_v5 >= c["v5_stays_when_corroborated_frac_min"],
          "frac=%.3f pool=%d cases=%s | old_coverage_pool "
          "frac=%.3f pool=%d cases=%s" % (
              frac_v5, len(corroborated_pool),
              [(r["case"], r["state"],
                r["v5_corroborated_frac"])
               for r in corroborated_pool],
              old_frac, len(old_pool),
              [(r["case"], r["state"], r["v5_coverage"],
                r["v5_corroborated_frac"]) for r in old_pool]))
    check("variable_hard_not_v5",
          all(r["state"] != "v5" for r in var_hard),
          [(r["case"], r["state"]) for r in var_hard])
    wo = [r for r in rows if r["category"] == "whisper_only"]
    check("whisper_only_not_no_speech",
          bool(wo) and all(r["state"] != "no_speech" for r in wo),
          [r["state"] for r in wo])
    adaptive_speech = [r for r in speech
                       if r["state"] == "adaptive"]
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
            "totals": {
                "false_s_before_later": round(before_tot, 3),
                "false_s_after_guard": round(after_tot, 3),
                "false_flags_before_later": ff0,
                "false_flags_after_guard": ff,
                "silence_eaten_s": round(eaten, 3)}}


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
        path = os.path.join(
            HERE, "نتائج-بوابة-محتجزة-vad-حماية-همس.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print(json.dumps(verdict, ensure_ascii=False, indent=1))
        print("wrote", path)
        return 0 if verdict["gate_pass"] else 1
    print("استعمال: --freeze | --run", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
