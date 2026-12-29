#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس مرشح انزلاق لاحق رابع على بوابتي الثاني والثالث المكشوفتين.

تشخيص فقط قبل بوابة محتجزة جديدة تمامًا؛ لا ضبط على محتجزة
جديدة ولا فرض افتراضي ولا opt-in من المرشح. أرقام الثالث
للمقارنة من تقارير بوابتيه المكشوفتين.
"""
import importlib.util
import json
import os
import sys
import time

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


def measure(gate_file, cand):
    gate = load("meas4_" + gate_file, gate_file)
    rows = []
    for spec in gate.CASES:
        name, seed, cat, color, level, wdb, extras = spec
        lines = gate.LINES96 if cat == "global" else gate.LINES52
        x, truth, dur = gate.build_case(spec)
        t0 = time.time()
        w, m = cand.align_slip_later4(lines, x, SR)
        spans, _sel = cand.propose_silence_cuts_slip_later4(x, SR)
        runtime = time.time() - t0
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
            "shift_rescue": m.get("shift_rescue_candidates"),
            "silent_bad": bool(silent),
            "eaten_s": round(gate._eaten(spans, truth), 4),
            "proposals": len(spans),
            "whisper_placed": a["whisper_placed"],
            "runtime_s": round(runtime, 2)})
        print(gate_file, rows[-1], flush=True)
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
        "runtime_max_s": max(r["runtime_s"] for r in rows),
        "actions": {a: sum(1 for r in rows if r["action"] == a)
                    for a in sorted({r["action"] for r in rows})}}
    return summary, rows


def main():
    cand = load("meas4_cand", "مرشح-انزلاق-لاحق-رابع.py")
    out = []
    for gate_file, label, prev3 in (
            ("بوابة-مرشح-انزلاق-لاحق-ثالث.py",
             "بوابة الثالث المكشوفة (6192701-6192736)",
             {"speech_success": 25, "global_success": 9,
              "silent_bad": 1, "silent_bad_masked": 0,
              "speech_placed": 210, "mae_mean_s": 0.3989,
              "max_err_s": 9.003}),
            ("بوابة-مرشح-انزلاق-لاحق-ثاني.py",
             "بوابة الثاني المكشوفة (7531001-7531036)",
             {"speech_success": 26, "global_success": 11,
              "silent_bad": 1, "silent_bad_masked": 0,
              "speech_placed": 225, "mae_mean_s": 0.0803,
              "max_err_s": 1.012,
              "note": "أرقام الثالث عليها من قياسه المكشوف"})):
        summary, rows = measure(gate_file, cand)
        summary["prev3_report"] = prev3
        out.append("قياس مكشوفة مرشح انزلاق لاحق رابع على %s"
                   % label)
        out.append("ملخص: %s" % json.dumps(
            summary, ensure_ascii=False))
        for r in rows:
            out.append(
                "%s %s محجوب%s MAE %s موضوع %d رفض %s أقصى %s "
                "فعل %s إزاحة-مرشحة %s انزلاق-صامت %s أكل %s "
                "قص %d زمن %s" % (
                    r["name"], r["category"], r["masked"],
                    r["mae_s"], r["placed"], r["rejected"],
                    r["max_err_s"], r["action"], r["shift_rescue"],
                    r["silent_bad"], r["eaten_s"], r["proposals"],
                    r["runtime_s"]))
    out.append("همس unplaced بلا ادعاء؛ مركب فورمانت لا راوٍ "
               "بشري؛ لا فرض افتراضي ولا opt-in من المرشح.")
    with open(os.path.join(
            HERE, "قياس-مكشوفة-مرشح-انزلاق-لاحق-رابع.txt"),
            "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print("\n".join(out[:2] + out[38:40]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
