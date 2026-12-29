#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس مكشوفة مرشح انزلاق لاحق سادس على بوابة الخامس المكشوفة.

بذور 5829101-5829136 صارت مكشوفة بعد تشغيل بوابة الخامس؛
هذا قياس قبل/بعد فقط لا بوابة، والمقارنة بأرقام تقرير
الخامس الموثقة. بوابة السادس المحتجزة ببذور جديدة تمامًا
في بوابة-مرشح-انزلاق-لاحق-سادس.py.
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


gate = load("exposed6_gate5", "بوابة-مرشح-انزلاق-لاحق-خامس.py")
cand = load("exposed6_cand", "مرشح-انزلاق-لاحق-سادس.py")

rows = []
for spec in gate.CASES:
    name, seed, cat, color, level, wdb, extras = spec
    lines = gate.LINES96 if cat == "global" else gate.LINES52
    x, truth, dur = gate.build_case(spec)
    t0 = time.time()
    words, meta = cand.align_slip_later6(lines, x, SR)
    spans, _sel = cand.propose_silence_cuts_slip_later6(x, SR)
    runtime = time.time() - t0
    ac = gate._align_metrics(words, lines, truth)
    total = 12 if cat == "global" else 6
    rejected = bool(meta.get("alignment_rejected"))
    placed = ac["normal_placed"]
    mae = ac["normal_mae_s"]
    mx = ac["normal_max_err_s"]
    success = (not rejected and mae is not None and mae <= 0.35
               and placed >= 0.8 * total)
    silent = (not rejected and placed >= 0.4 * total
              and mae is not None
              and (mae > 0.35 or (mx or 0) > 1.0))
    row = {"name": name, "category": cat,
           "masked": any(e.startswith("masked") for e in extras),
           "mae_s": mae, "placed": placed, "rejected": rejected,
           "partial": bool(meta.get("partial_alignment")),
           "max_err_s": mx, "action": meta.get("slip_action"),
           "success": success, "silent_bad": silent,
           "eaten_s": round(gate._eaten(spans, truth), 4),
           "proposals": len(spans),
           "whisper_placed": ac["whisper_placed"],
           "runtime_s": round(runtime, 2)}
    rows.append(row)
    print(row, flush=True)

speech = [r for r in rows if r["category"]
          not in ("noise_only", "whisper_only")]
glob = [r for r in rows if r["category"] == "global"]
clean = [r for r in rows if r["category"] == "clean"]
maes = [r["mae_s"] for r in speech if r["mae_s"] is not None]
summary = {
    "speech_success": sum(r["success"] for r in speech),
    "speech_total": len(speech),
    "global_success": sum(r["success"] for r in glob),
    "global_total": len(glob),
    "silent_bad": sum(r["silent_bad"] for r in speech),
    "silent_bad_masked": sum(
        r["silent_bad"] for r in speech if r["masked"]),
    "speech_placed": sum(r["placed"] for r in speech),
    "mae_mean_s": round(float(np.mean(maes)), 4) if maes else None,
    "max_err_s": max([r["max_err_s"] for r in speech
                      if r["max_err_s"] is not None], default=None),
    "eaten_total_s": round(sum(r["eaten_s"] for r in rows), 4),
    "proposals_total": sum(r["proposals"] for r in rows),
    "clean_proposals": sum(r["proposals"] for r in clean),
    "whisper_placed": sum(r["whisper_placed"] for r in rows),
    "runtime_max_s": max(r["runtime_s"] for r in rows),
    "actions": {a: sum(1 for r in rows if r["action"] == a)
                for a in sorted({r["action"] for r in rows})},
    "prev5_gate_report": {
        "speech_success": 21, "global_success": 7,
        "silent_bad": 1, "silent_bad_masked": 0,
        "speech_placed": 193, "mae_mean_s": 0.1047,
        "max_err_s": 1.882, "eaten_total_s": 0.0,
        "clean_proposals": 29},
}
lines_out = [
    "قياس مكشوفة مرشح انزلاق لاحق سادس على بوابة الخامس "
    "المكشوفة (5829101-5829136)",
    "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
]
for r in rows:
    lines_out.append(
        "%s %s محجوب%s MAE %s موضوع %d رفض %s جزئي %s أقصى %s "
        "فعل %s انزلاق-صامت %s نجاح %s أكل %s قص %d زمن %.2f" % (
            r["name"], r["category"], r["masked"], r["mae_s"],
            r["placed"], r["rejected"], r["partial"],
            r["max_err_s"], r["action"], r["silent_bad"],
            r["success"], r["eaten_s"], r["proposals"],
            r["runtime_s"]))
lines_out.append(
    "همس unplaced بلا ادعاء؛ مركب فورمانت لا راوٍ بشري؛ "
    "لا فرض افتراضي ولا opt-in من القياس المكشوف.")
with open(os.path.join(
        HERE, "قياس-مكشوفة-مرشح-انزلاق-لاحق-سادس.txt"),
        "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines_out) + "\n")
print("\n".join(lines_out[:2]))
