#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس مكشوفة فقط: مرشح انزلاق لاحق ثاني على حالات بوابة
انزلاق لاحق الأولى المكشوفة (بذور 8642001-8642036) مقارنة
بأرقام تقريرها المنشور. لا بوابة محتجزة هنا ولا ضبط عليها
بعد هذا القياس إلا بمبدأ عام موثق."""
import importlib.util
import json
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(k, f):
    s = importlib.util.spec_from_file_location(
        k, os.path.join(HERE, f))
    m = importlib.util.module_from_spec(s)
    sys.modules[k] = m
    s.loader.exec_module(m)
    return m


gate = load("exp_gate", "بوابة-مرشح-انزلاق-لاحق.py")
cand = load("exp_cand", "مرشح-انزلاق-لاحق-ثاني.py")

rows = []
for spec in gate.CASES:
    name, seed, cat, color, level, wdb, extras = spec
    lines = gate.LINES96 if cat == "global" else gate.LINES52
    x, truth, dur = gate.build_case(spec)
    t0 = time.time()
    wc, mc = cand.align_slip_later2(lines, x, 16000)
    sc, selc = cand.propose_silence_cuts_slip_later2(x, 16000)
    runtime = time.time() - t0
    ac = gate._align_metrics(wc, lines, truth)
    total = 12 if cat == "global" else 6
    silent_bad = (not mc.get("alignment_rejected")
                  and ac["normal_placed"] >= 0.4 * total
                  and ac["normal_mae_s"] is not None
                  and (ac["normal_mae_s"] > 0.35
                       or (ac["normal_max_err_s"] or 0) > 1.0))
    succ = (not mc.get("alignment_rejected")
            and ac["normal_mae_s"] is not None
            and ac["normal_mae_s"] <= 0.35
            and ac["normal_placed"] >= 0.8 * total)
    row = {"name": name, "category": cat,
           "masked": any(e.startswith("masked") for e in extras),
           "mae_s": ac["normal_mae_s"],
           "placed": ac["normal_placed"],
           "rejected": bool(mc.get("alignment_rejected")),
           "partial": bool(mc.get("partial_alignment")),
           "max_err_s": ac["normal_max_err_s"],
           "action": mc.get("slip_action"),
           "trims": len(mc.get("slip_trims") or []),
           "silent_bad": bool(silent_bad), "success": bool(succ),
           "whisper_placed": ac["whisper_placed"],
           "eaten_s": round(gate._eaten(sc, truth), 4),
           "proposals": len(sc),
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
    "silent_bad_masked": sum(r["silent_bad"] for r in speech
                             if r["masked"]),
    "speech_placed": sum(r["placed"] for r in speech),
    "mae_mean_s": round(float(np.mean(maes)), 4) if maes else None,
    "max_err_s": max([r["max_err_s"] for r in speech
                      if r["max_err_s"] is not None], default=None),
    "eaten_total_s": round(sum(r["eaten_s"] for r in rows), 4),
    "proposals_total": sum(r["proposals"] for r in rows),
    "clean_proposals": sum(r["proposals"] for r in clean),
    "whisper_placed": sum(r["whisper_placed"] for r in rows),
    "actions": {a: sum(1 for r in rows if r["action"] == a)
                for a in sorted({r["action"] for r in rows})},
    "prev_slip_report": {"speech_success": 27,
                         "global_success": 9, "silent_bad": 4,
                         "silent_bad_masked": 1,
                         "speech_placed": 209,
                         "mae_mean_s": 0.1089, "max_err_s": 1.453},
}
lines_out = [
    "قياس مكشوفة مرشح انزلاق لاحق ثاني على بوابة انزلاق "
    "لاحق الأولى المكشوفة (8642001-8642036)",
    "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
    "همس unplaced بلا ادعاء؛ مركب فورمانت لا راوٍ بشري؛ "
    "لا فرض افتراضي ولا opt-in من المرشح.",
]
for r in rows:
    lines_out.append(
        "%s %s محجوب%s MAE %s موضوع %d رفض %s جزئي %s "
        "أقصى %s فعل %s قص-مدمج %d انزلاق-صامت %s أكل %s قص %d"
        % (r["name"], r["category"], r["masked"], r["mae_s"],
           r["placed"], r["rejected"], r["partial"],
           r["max_err_s"], r["action"], r["trims"],
           r["silent_bad"], r["eaten_s"], r["proposals"]))
with open(os.path.join(
        HERE, "قياس-مكشوفة-مرشح-انزلاق-لاحق-ثاني.txt"),
        "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines_out) + "\n")
print("\n".join(lines_out[:3]))
