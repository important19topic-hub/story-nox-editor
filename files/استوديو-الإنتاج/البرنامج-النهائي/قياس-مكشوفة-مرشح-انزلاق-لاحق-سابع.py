#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس مكشوفة مرشح انزلاق لاحق سابع على بوابة السادس المكشوفة.

بذور 6941701-6941736 صارت مكشوفة بعد تشغيل بوابة السادس؛
هذا قياس قبل/بعد فقط لا بوابة، والمقارنة بأرقام تقرير
السادس الموثقة. بوابة السابع المحتجزة ببذور جديدة تمامًا
في بوابة-مرشح-انزلاق-لاحق-سابع.py.
"""
import importlib.util
import json
import os
import sys
import time
from multiprocessing import Pool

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


def run_one(spec):
    gate = load("exposed7_gate6", "بوابة-مرشح-انزلاق-لاحق-سادس.py")
    cand = load("exposed7_cand", "مرشح-انزلاق-لاحق-سابع.py")
    name, seed, cat, color, level, wdb, extras = spec
    lines = gate.LINES96 if cat == "global" else gate.LINES52
    x, truth, dur = gate.build_case(spec)
    t0 = time.time()
    words, meta = cand.align_slip_later7(lines, x, SR)
    spans, _sel = cand.propose_silence_cuts_slip_later7(x, SR)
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
    return {"name": name, "category": cat,
            "masked": any(e.startswith("masked") for e in extras),
            "mae_s": mae, "placed": placed, "rejected": rejected,
            "partial": bool(meta.get("partial_alignment")),
            "max_err_s": mx, "action": meta.get("slip_action"),
            "v7_action": meta.get("slip_v7_action"),
            "v7_dropped": meta.get("slip_v7_dropped"),
            "v7_added": meta.get("slip_v7_added"),
            "success": success, "silent_bad": silent,
            "eaten_s": round(gate._eaten(spans, truth), 4),
            "proposals": len(spans),
            "whisper_placed": ac["whisper_placed"],
            "runtime_s": round(runtime, 2)}


if __name__ == "__main__":
    gate = load("exposed7_gate6_main",
                "بوابة-مرشح-انزلاق-لاحق-سادس.py")
    with Pool(3) as pool:
        rows = pool.map(run_one, gate.CASES)
    for row in rows:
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
        "mae_mean_s": round(float(np.mean(maes)), 4)
        if maes else None,
        "max_err_s": max([r["max_err_s"] for r in speech
                          if r["max_err_s"] is not None],
                         default=None),
        "eaten_total_s": round(sum(r["eaten_s"] for r in rows), 4),
        "proposals_total": sum(r["proposals"] for r in rows),
        "clean_proposals": sum(r["proposals"] for r in clean),
        "whisper_placed": sum(r["whisper_placed"] for r in rows),
        "runtime_max_s": max(r["runtime_s"] for r in rows),
        "v7_changed": [r["name"] for r in rows
                       if r["v7_dropped"] or r["v7_added"]],
        "prev6_gate_report": {
            "speech_success": 25, "global_success": 8,
            "silent_bad": 0, "silent_bad_masked": 0,
            "speech_placed": 210, "mae_mean_s": 0.0924,
            "max_err_s": 0.982, "eaten_total_s": 0.0,
            "clean_proposals": 29},
    }
    lines_out = [
        "قياس مكشوفة مرشح انزلاق لاحق سابع على بوابة السادس "
        "المكشوفة (6941701-6941736)",
        "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
    ]
    for r in rows:
        lines_out.append(
            "%s %s محجوب%s MAE %s موضوع %d رفض %s جزئي %s أقصى %s "
            "فعل %s v7 %s إسقاط %s إضافة %s انزلاق-صامت %s نجاح %s "
            "أكل %s قص %d زمن %.2f" % (
                r["name"], r["category"], r["masked"], r["mae_s"],
                r["placed"], r["rejected"], r["partial"],
                r["max_err_s"], r["action"], r["v7_action"],
                r["v7_dropped"], r["v7_added"], r["silent_bad"],
                r["success"], r["eaten_s"], r["proposals"],
                r["runtime_s"]))
    lines_out.append(
        "همس unplaced بلا ادعاء؛ مركب فورمانت لا راوٍ بشري؛ "
        "لا فرض افتراضي ولا opt-in من القياس المكشوف.")
    with open(os.path.join(
            HERE, "قياس-مكشوفة-مرشح-انزلاق-لاحق-سابع.txt"),
            "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines_out) + "\n")
    print("\n".join(lines_out[:2]))
