#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح VAD ثمن حماية.

المعايير ومواصفات الحالات مجمدة في CRITERIA/CASES وبصمتها
تُكتب بـ --freeze قبل أي توليد/تقييم. البذور 7749001-7749029
تحققنا بالبحث في ملفات البرنامج النهائي أنها غير مستخدمة
قط (لا أي ظهور لـ7749 قبل هذه الجولة) ولم تُستخدم في ضبط
المرشح (التطوير: مكشوفتا اللاحق 7741xxx وحماية الهمس
6647xxx وتطوير 5553xxx). مقارنة قبل/بعد لكل حالة: مرشح
حماية الهمس مقابل ثمن الحماية.
تعديلان معلنان عن معايير بوابة حماية الهمس، مجمدان قبل
التشغيل: (1) اقتراحات الصمت تُقاس على الحالات المؤهلة
لصمت آمن (adaptive غير variable_hard) بنسبة >=0.80 لحالات
>=3 اقتراحات، مع شرط ألا ينقص مجموع الاقتراحات عن مرشح
الحماية؛ لأن داخل أبيض/أزرق متغير لا يوجد قص صادق آمن
(احتكاك الضجيج فوق همس -33 دائمًا) فمطالبته باقتراحات
مطالبة بأكل همس، وثمنه يُعلن لا يُخفى. (2) حالات
music_speech بأرضية وردية -46 إلى -48 هي نظام v5 الأصلي
(حارس نغمي لموسيقى+كلام) لاختبار بقائه حيث لا انهيار،
مع حالة موسيقى بأرضية -40 ينهار فيها فيجب ألا يبقى.
إن فشلت تُعلن مكشوفة ولا يُعاد ضبط المرشح عليها.
اقتراحات فقط: لا حذف آلي ولا نشر ولا فرض افتراضي.
تشغيل: python3 بوابة-محتجزة-vad-ثمن-حماية.py --freeze | --run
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
    "silence_proposals_safe_eligible_frac_min": 0.80,
    "silence_proposals_total_vs_guard_min_ratio": 1.0,
    "proposals_only_required": True,
    "runtime_per_case_max_s": 30.0,
}

# (اسم، بذرة، فئة، ضجيج، مستوى/نمط، إضافات)
CASES = [
    ("osc13_white_c",   7749001, "variable_hard", "white", "osc13_-24pm6", ["events"]),
    ("osc19_white_c",   7749002, "variable_hard", "white", "osc19_-22pm7", ["events"]),
    ("jump_white_c",    7749003, "variable_hard", "white", "jump_-28_-17_-23", ["events"]),
    ("ramp_blue_c",     7749004, "variable_hard", "blue",  "ramp_-27_-16", ["events"]),
    ("osc15_blue_c",    7749005, "variable_hard", "blue",  "osc15_-25pm6", ["events"]),
    ("jump_blue_c",     7749006, "variable_hard", "blue",  "jump_-27_-16_-22", ["events"]),
    ("osc13_fan_c",     7749007, "variable", "fan",   "osc13_-25pm7", ["events"]),
    ("jump_pink_c",     7749008, "variable", "pink",  "jump_-27_-18_-24", ["events"]),
    ("ramp_pink_c",     7749009, "variable", "pink",  "ramp_-17_-28", ["events"]),
    ("osc17_brown_c",   7749010, "variable", "brown", "osc17_-22pm6", ["events"]),
    ("fan15_c",         7749011, "high_fan", "fan",   -15, ["events"]),
    ("fan17_c",         7749012, "high_fan", "fan",   -17, ["events"]),
    ("white27_c",       7749013, "stationary", "white", -27, ["events"]),
    ("blue26_c",        7749014, "stationary", "blue",  -26, ["events"]),
    ("pink24_hum_c",    7749015, "stationary", "pink",  -24, ["events", "hum"]),
    ("clean_c",         7749016, "clean_music", "pink", -48, ["events"]),
    ("music_v5_c1",     7749017, "clean_music", "pink", -47, ["events", "music"]),
    ("music_v5_c2",     7749018, "clean_music", "pink", -48, ["events", "music"]),
    ("music_v5_c3",     7749019, "clean_music", "pink", -46, ["events", "music"]),
    ("music_hard_c",    7749020, "clean_music", "pink", -40, ["events", "music"]),
    ("music_only_c",    7749021, "clean_music", "pink", -47, ["music_loud", "no_speech"]),
    ("noise_fan_c",     7749022, "noise_only", "fan",   -20, []),
    ("noise_pink_c",    7749023, "noise_only", "pink",  -23, []),
    ("noise_osc_fan_c", 7749024, "noise_only", "fan",   "osc13_-24pm7", []),
    ("noise_osc_pink_c", 7749025, "noise_only", "pink", "osc17_-25pm6", []),
    ("noise_jump_white_c", 7749026, "noise_only", "white", "jump_-28_-17_-23", []),
    ("noise_osc_blue_c", 7749027, "noise_only", "blue", "osc13_-24pm6", []),
    ("burst_c",         7749028, "burst", "burst", -19, ["events"]),
    ("whisper_only_c",  7749029, "whisper_only", "fan", -25, ["whisper_only"]),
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
    grd = _load("gate_cost_candidate", "مرشح-vad-ثمن-حماية.py")
    lat = _load("gate_cost_guard", "مرشح-vad-حماية-همس.py")
    lat2 = _load("gate_cost_later", "مرشح-vad-لاحق.py")
    synth = _load("gate_cost_synth", "بوابة-محتجزة-vad-لاحق.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, extras = spec
        x, truth, dur = synth.build_case(spec)
        t0 = time.time()
        sel = grd.select_vad_cost(x)
        spans, sel2 = grd.propose_silence_cuts_cost(x, sel=sel)
        runtime = time.time() - t0
        sel0 = lat.select_vad_guard(x)
        spans0, _ = lat.propose_silence_cuts_guard(x, sel=sel0)
        selL = lat2.select_vad_later(x)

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
            "demoted_uncertain_whisper": len(
                sel.get("demoted_uncertain_whisper", [])),
            "safe_silence": sel2.get("safe_silence"),
            "later_false_flags": metrics(selL, [])["false_flags"],
            "after": metrics(sel, spans),
            "before_guard_candidate": metrics(sel0, spans0),
            "runtime_s": round(runtime, 2),
        }
        rows.append(row)
        print("%s seed=%d %s state=%s false %.2f->%.2f wprot=%s "
              "eaten=%.2f props=%d ff %d->%d low=%d" % (
                  name, seed, cat, sel["state"],
                  row["before_guard_candidate"]["false_island_s"],
                  row["after"]["false_island_s"],
                  row["after"]["whisper_protected_cov"],
                  row["after"]["silence_eaten_s"],
                  row["after"]["silence_proposals"],
                  row["before_guard_candidate"]["false_flags"],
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
              and r["case"] != "music_only_c"]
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
    mo = [r for r in rows if r["case"] == "music_only_c"]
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
    before_tot = sum(r["before_guard_candidate"]["false_island_s"]
                     for r in rows)
    after_tot = sum(r["after"]["false_island_s"] for r in rows)
    check("false_not_worse_than_guard",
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
    ff0 = sum(r["later_false_flags"] for r in rows)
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
    eligible = [r for r in speech
                if r["state"] == "adaptive"
                and r["category"] != "variable_hard"]
    prop_frac = (float(np.mean(
        [r["after"]["silence_proposals"] >= 3
         for r in eligible])) if eligible else 0)
    hard_props = [r["after"]["silence_proposals"] for r in speech
                  if r["category"] == "variable_hard"]
    check("silence_proposals_safe_eligible",
          prop_frac >= c["silence_proposals_safe_eligible_frac_min"],
          "frac=%.3f n=%d eligible_props=%s hard_props=%s "
          "(hard price disclosed, not counted)"
          % (prop_frac, len(eligible),
             [r["after"]["silence_proposals"] for r in eligible],
             hard_props))
    props_after = sum(r["after"]["silence_proposals"] for r in rows)
    props_before = sum(
        r["before_guard_candidate"]["silence_proposals"]
        for r in rows)
    check("silence_proposals_total_vs_guard",
          props_after >= c["silence_proposals_total_vs_guard_min_ratio"]
          * props_before,
          "before_guard=%d after_cost=%d" % (props_before,
                                             props_after))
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
                "false_s_before_guard": round(before_tot, 3),
                "false_s_after_cost": round(after_tot, 3),
                "false_flags_before_later": ff0,
                "false_flags_after_cost": ff,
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
            HERE, "نتائج-بوابة-محتجزة-vad-ثمن-حماية.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print(json.dumps(verdict, ensure_ascii=False, indent=1))
        print("wrote", path)
        return 0 if verdict["gate_pass"] else 1
    print("استعمال: --freeze | --run", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
