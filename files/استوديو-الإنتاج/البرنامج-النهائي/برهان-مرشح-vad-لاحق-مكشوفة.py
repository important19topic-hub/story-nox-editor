#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""برهان قبل/بعد على مكشوفة فقط: حالات بوابة مرشح مراجعة
تالٍ (9932001-9932022، صارت مكشوفة) وبذرة التدريب الأقسى
20280119 بنفس wav/البيان. قبل = مرشح مراجعة تالٍ،
بعد = مرشح VAD اللاحق. لا بذور بوابة لاحقة هنا.
اقتراحات فقط auto_delete/auto_apply=False."""
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, ".."))
OLD = os.path.join(STUDIO, "جولة-بوابة-vad-وهجين-جديدة", "ج")


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _metrics(gate, sel, spans, truth):
    w = [gate._cov(sel["islands"], a, b)
         for a, b, k in truth if k == "whisper"]
    nv = [gate._flagged(sel["review_flags"], a, b,
                        ("nonverbal_review",))
          for a, b, k in truth if k in ("laugh", "cry")]
    ov = [gate._flagged(sel["review_flags"], a, b,
                        ("overlap_review",))
          for a, b, k in truth if k == "overlap"]
    fe = [(a, b) for a, b, k in truth
          if k in ("laugh", "cry", "overlap")]
    ff = sum(1 for f in sel["review_flags"]
             if f["type"] in ("nonverbal_review", "overlap_review")
             and not any(min(f["end"], b) - max(f["start"], a) >= 0.3
                         for a, b in fe))
    return {"state": sel["state"],
            "false_island_s": round(gate._false_s(
                sel["islands"], truth), 3),
            "whisper_cov": [round(v, 3) for v in w],
            "silence_eaten_s": round(gate._eaten(spans, truth), 3),
            "silence_proposals": len(spans),
            "nonverbal_flagged": nv, "overlap_flagged": ov,
            "false_flags": ff}


def _agg(rows, key):
    w = [v for r in rows for v in r[key]["whisper_cov"]]
    nv = [v for r in rows for v in r[key]["nonverbal_flagged"]]
    ov = [v for r in rows for v in r[key]["overlap_flagged"]]
    return {
        "false_island_s": round(sum(
            r[key]["false_island_s"] for r in rows), 3),
        "whisper_cov_mean": round(float(np.mean(w)), 3) if w else None,
        "whisper_n": len(w),
        "silence_eaten_s": round(sum(
            r[key]["silence_eaten_s"] for r in rows), 3),
        "nonverbal": "%d/%d" % (sum(nv), len(nv)),
        "overlap": "%d/%d" % (sum(ov), len(ov)),
        "false_flags": sum(r[key]["false_flags"] for r in rows),
        "states": {s: sum(1 for r in rows if r[key]["state"] == s)
                   for s in ("v5", "adaptive", "review",
                             "no_speech")},
    }


def main():
    gate = _load("proof_later_gate", "بوابة-محتجزة-vad-مراجعة-تالٍ.py")
    prev = _load("proof_later_prev", "مرشح-vad-مراجعة-تالٍ.py")
    lat = _load("proof_later_cand", "مرشح-vad-لاحق.py")
    rows = []
    for spec in gate.CASES:
        x, truth, _dur = gate.build_case(spec)
        sel0 = prev.select_vad_next(x)
        sp0, _ = prev.propose_silence_cuts_next(x, sel=sel0)
        sel = lat.select_vad_later(x)
        sp, sel2 = lat.propose_silence_cuts_later(x, sel=sel)
        rows.append({
            "case": spec[0], "seed": spec[1], "category": spec[2],
            "before_prev_candidate": _metrics(gate, sel0, sp0, truth),
            "after_later": _metrics(gate, sel, sp, truth),
            "demoted_common_mode": sel["demoted_common_mode"],
            "low_sensitivity_gaps": len(
                sel2.get("low_sensitivity_gaps", [])),
        })
        print(rows[-1]["case"],
              rows[-1]["before_prev_candidate"]["state"], "->",
              rows[-1]["after_later"]["state"], "false",
              rows[-1]["before_prev_candidate"]["false_island_s"],
              "->", rows[-1]["after_later"]["false_island_s"],
              "eaten",
              rows[-1]["before_prev_candidate"]["silence_eaten_s"],
              "->", rows[-1]["after_later"]["silence_eaten_s"],
              flush=True)
    exposed = {"before_prev_candidate": _agg(
                   rows, "before_prev_candidate"),
               "after_later": _agg(rows, "after_later"),
               "rows": rows}

    # بذرة 20280119: نفس wav والبيان، تعريفات تقرير إعادة البذرة
    base = prev._basemod()
    v5 = base._v5mod()
    x, sr = base.read_wav(os.path.join(OLD, "خام-أقسى-جديد.wav"))
    with open(os.path.join(
        OLD, "بيان-خام-أقسى-جديد.json"), encoding="utf-8") as _json_file:
        man = json.load(_json_file)
    utts, events = man["utterances"], man["events"]
    speech = [(u["start"], u["end"]) for u in utts]
    long_pauses = [(0.0, 5.0)] + [
        (u["end"], u["end"] + u["pause_after"]) for u in utts
        if u["pause_after"] >= 2.4]

    def cov(isl, a, b):
        return round(sum(max(0.0, min(b, z["end"])
                             - max(a, z["start"]))
                         for z in isl) / max(b - a, 1e-9), 3)

    def seed_metrics(sel, spans):
        whisper = {e["type"]: cov(sel["islands"], e["start"],
                                  e["end"])
                   for e in events
                   if e["type"] in ("whisper", "whisper2",
                                    "whisper3")}
        eaten = sum(max(0.0, min(p["proposed_cut"]["end"], b)
                        - max(p["proposed_cut"]["start"], a))
                    for p in spans for a, b in speech)
        hit = sum(1 for a, b in long_pauses
                  if any(p["proposed_cut"]["start"] < b
                         and p["proposed_cut"]["end"] > a
                         for p in spans))
        return {
            "state": sel["state"], "islands": len(sel["islands"]),
            "whisper_cov": whisper,
            "whisper_cov_mean": round(float(np.mean(
                list(whisper.values()))), 3),
            "false_island_s": round(v5._false_island_seconds(
                sel["islands"], utts, events), 3),
            "silence_proposals": len(spans),
            "silence_hit": "%d/%d" % (hit, len(long_pauses)),
            "speech_eaten_s": round(eaten, 3),
            "review_flags": len(sel["review_flags"]),
        }

    sel0 = prev.select_vad_next(x, sr)
    sp0, _ = prev.propose_silence_cuts_next(x, sr, sel=sel0)
    sel = lat.select_vad_later(x, sr)
    sp, sel2 = lat.propose_silence_cuts_later(x, sr, sel=sel)
    seed = {"seed": 20280119,
            "before_prev_candidate": seed_metrics(sel0, sp0),
            "after_later": {**seed_metrics(sel, sp),
                            "demoted_common_mode":
                                sel["demoted_common_mode"],
                            "low_sensitivity_gaps": len(
                                sel2.get("low_sensitivity_gaps",
                                         []))}}
    out = {"exposed_prev_gate_cases": exposed,
           "seed_20280119": seed,
           "auto_delete": False, "auto_apply": False,
           "proposals_only": True}
    path = os.path.join(HERE, "نتائج-برهان-مرشح-vad-لاحق-مكشوفة.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"exposed_before": exposed[
        "before_prev_candidate"],
        "exposed_after": exposed["after_later"],
        "seed_20280119": seed}, ensure_ascii=False, indent=1))
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
