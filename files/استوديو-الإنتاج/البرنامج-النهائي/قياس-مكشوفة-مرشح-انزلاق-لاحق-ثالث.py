#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس مرشح انزلاق لاحق ثالث على بوابة الثاني المكشوفة.

تشخيص فقط قبل بوابة محتجزة جديدة تمامًا؛ لا ضبط على محتجزة
جديدة ولا فرض افتراضي ولا opt-in من المرشح.
"""
import importlib.util
import json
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


def main():
    gate = load("meas3_gate2", "بوابة-مرشح-انزلاق-لاحق-ثاني.py")
    cand = load("meas3_cand", "مرشح-انزلاق-لاحق-ثالث.py")
    rows = []
    for spec in gate.CASES:
        name, seed, cat, color, level, wdb, extras = spec
        lines = gate.LINES96 if cat == "global" else gate.LINES52
        x, truth, dur = gate.build_case(spec)
        w, m = cand.align_slip_later3(lines, x, SR)
        spans, _sel = cand.propose_silence_cuts_slip_later3(x, SR)
        a = gate._align_metrics(w, lines, truth)
        total = 12 if cat == "global" else 6
        silent = (not m.get("alignment_rejected")
                  and a["normal_placed"] >= 0.4 * total
                  and a["normal_mae_s"] is not None
                  and (a["normal_mae_s"] > 0.35
                       or (a["normal_max_err_s"] or 0) > 1.0))
        rows.append({
            "name": name, "category": cat,
            "masked": any(e.startswith("masked") for e in extras),
            "mae_s": a["normal_mae_s"],
            "placed": a["normal_placed"],
            "max_err_s": a["normal_max_err_s"],
            "rejected": bool(m.get("alignment_rejected")),
            "action": m.get("slip_action"),
            "trims": len(m.get("slip_trims") or []),
            "silent_bad": bool(silent),
            "eaten_s": round(gate._eaten(spans, truth), 4),
            "proposals": len(spans),
            "whisper_placed": a["whisper_placed"]})
        print(rows[-1], flush=True)
    speech = [r for r in rows if r["category"]
              not in ("noise_only", "whisper_only")]
    glob = [r for r in rows if r["category"] == "global"]
    masked = [r for r in speech if r["masked"]]
    clean = [r for r in rows if r["category"] == "clean"]

    def succ(r):
        total = 12 if r["category"] == "global" else 6
        return (not r["rejected"] and r["mae_s"] is not None
                and r["mae_s"] <= 0.35
                and r["placed"] >= 0.8 * total)

    summary = {
        "speech_success": sum(succ(r) for r in speech),
        "speech_total": len(speech),
        "global_success": sum(succ(r) for r in glob),
        "global_total": len(glob),
        "silent_bad": sum(r["silent_bad"] for r in speech),
        "silent_bad_masked": sum(r["silent_bad"] for r in masked),
        "speech_placed": sum(r["placed"] for r in speech),
        "mae_mean_s": round(float(np.mean(
            [r["mae_s"] for r in speech
             if r["mae_s"] is not None])), 4),
        "max_err_s": max([r["max_err_s"] for r in speech
                          if r["max_err_s"] is not None],
                         default=None),
        "eaten_total_s": round(sum(r["eaten_s"] for r in rows), 4),
        "proposals_total": sum(r["proposals"] for r in rows),
        "clean_proposals": sum(r["proposals"] for r in clean),
        "whisper_placed": sum(r["whisper_placed"] for r in rows),
        "actions": {a: sum(1 for r in rows if r["action"] == a)
                    for a in sorted({r["action"] for r in rows})},
        "prev2_gate_report": {
            "speech_success": 24, "global_success": 10,
            "silent_bad": 4, "silent_bad_masked": 0,
            "speech_placed": 227, "mae_mean_s": 0.1218,
            "max_err_s": 1.408}}
    lines = [
        "قياس مكشوفة مرشح انزلاق لاحق ثالث على بوابة انزلاق "
        "لاحق ثاني المكشوفة (7531001-7531036)",
        "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
        "همس unplaced بلا ادعاء؛ مركب فورمانت لا راوٍ بشري؛ "
        "لا فرض افتراضي ولا opt-in من المرشح."]
    for r in rows:
        lines.append(
            "%s %s محجوب%s MAE %s موضوع %d رفض %s أقصى %s فعل "
            "%s قص-مشروط %d انزلاق-صامت %s أكل %s قص %d" % (
                r["name"], r["category"], r["masked"], r["mae_s"],
                r["placed"], r["rejected"], r["max_err_s"],
                r["action"], r["trims"], r["silent_bad"],
                r["eaten_s"], r["proposals"]))
    with open(os.path.join(
            HERE, "قياس-مكشوفة-مرشح-انزلاق-لاحق-ثالث.txt"),
            "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[:2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
