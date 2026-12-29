#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس مكشوفة الثالث عشر على بوابة الثاني عشر المكشوفة.

بذور 7394201-7394236 مكشوفة أصلًا (نجحت 21/21 بحارس
ذيل قصير مشتبه، وحدّها الموثق قصير مشتبه عند أول
الموضوع بعيد عن الخانة قد يمر)؛ هذا قياس قبل/بعد فقط
لا بوابة ولا ضبط محتجزة: يُشغَّل الثالث عشر (حارس رأس
مرآتي) على الحالات نفسها وتُقارن أرقامه بصفوف الحادي
عشر المحفوظة في نتائج بوابته، بتعريفات النجاح/الصامتة
نفسها. لا فرض افتراضي ولا opt-in من قياس مكشوف.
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


gate = load("exposed13_gate",
            "بوابة-مرشح-انزلاق-لاحق-ثاني-عشر.py")
cand = load("exposed13_cand",
            "مرشح-انزلاق-لاحق-ثالث-عشر.py")
with open(
    os.path.join(
        HERE, "نتائج-بوابة-مرشح-انزلاق-لاحق-ثاني-عشر.json"),
    encoding="utf-8") as _json_file:
    prev_rows = {r["name"]: r for r in json.load(_json_file)["rows"]}

rows = []
for spec in gate.CASES:
    name, seed, cat, color, level, wdb, extras = spec
    lines = gate.LINES96 if cat == "global" else gate.LINES52
    x, truth, dur = gate.build_case(spec)
    t0 = time.time()
    w, m = cand.align_slip_later13(lines, x, SR)
    spans, _sel = cand.propose_silence_cuts_slip_later13(x, SR)
    runtime = time.time() - t0
    a = gate._align_metrics(w, lines, truth)
    rows.append({
        "name": name, "category": cat,
        "masked": any(e.startswith("masked") for e in extras),
        "mae_s": a["normal_mae_s"], "placed": a["normal_placed"],
        "max_err_s": a["normal_max_err_s"],
        "rejected": bool(m.get("alignment_rejected")),
        "partial": bool(m.get("partial_alignment")),
        "action": m.get("slip_action"),
        "v13_added": m.get("slip_v13_added"),
        "v11_dropped": m.get("slip_v11_dropped"),
        "whisper_placed": a["whisper_placed"],
        "eaten_s": round(gate._eaten(spans, truth), 4),
        "proposals": len(spans),
        "runtime_s": round(runtime, 2)})
    print(rows[-1], flush=True)

speech = [r for r in rows if r["category"]
          not in ("noise_only", "whisper_only")]
total = lambda r: 12 if r["category"] == "global" else 6


def succ(r):
    return (not r["rejected"] and r["mae_s"] is not None
            and r["mae_s"] <= 0.35
            and r["placed"] >= 0.8 * total(r))


def silent(r):
    return (not r["rejected"]
            and r["placed"] >= 0.4 * total(r)
            and r["mae_s"] is not None
            and (r["mae_s"] > 0.35
                 or (r["max_err_s"] or 0) > 1.0))


maes = [r["mae_s"] for r in speech if r["mae_s"] is not None]
summary = {
    "speech_success": sum(succ(r) for r in speech),
    "speech_total": len(speech),
    "global_success": sum(succ(r) for r in speech
                          if r["category"] == "global"),
    "global_total": 12,
    "silent_bad": sum(silent(r) for r in speech),
    "silent_bad_masked": sum(silent(r) for r in speech
                             if r["masked"]),
    "speech_placed": sum(r["placed"] for r in speech),
    "mae_mean_s": round(float(np.mean(maes)), 4),
    "max_err_s": max(r["max_err_s"] for r in speech
                     if r["max_err_s"] is not None),
    "eaten_total_s": round(sum(r["eaten_s"] for r in rows), 4),
    "proposals_total": sum(r["proposals"] for r in rows),
    "clean_proposals": sum(r["proposals"] for r in rows
                           if r["category"] == "clean"),
    "whisper_placed": sum(r["whisper_placed"] for r in rows),
    "runtime_max_s": max(r["runtime_s"] for r in rows),
    "v13_changed": [r["name"] for r in rows if r["v13_added"]],
    "v13_adds_total": sum(len(r["v13_added"] or [])
                           for r in rows),
    "prev11_gate_report": {
        "speech_success": 28, "global_success": 11,
        "silent_bad": 0, "silent_bad_masked": 0,
        "speech_placed": 226,
        "mae_mean_s": 0.0791, "max_err_s": 0.558,
        "eaten_total_s": 0.0, "clean_proposals": 32,
        "runtime_max_s": 20.95},
}
lines = [
    "قياس مكشوفة مرشح انزلاق لاحق ثالث عشر على بوابة "
    "الثاني عشر المكشوفة (= الحادي عشر) (7394201-7394236)",
    "ملخص: %s" % json.dumps(summary, ensure_ascii=False)]
for r in rows:
    p = prev_rows[r["name"]]
    lines.append(
        "%s %s محجوب%s حادي عشر MAE %s موضوع %d أقصى %s ← "
        "ثالث عشر MAE %s موضوع %d أقصى %s رفض %s جزئي %s "
        "فعل %s استرداد شاذ المدة %s صامتة %s نجاح %s "
        "أكل %s قص %d زمن %.2f" % (
            r["name"], r["category"], r["masked"],
            p["cand_mae_s"], p["cand_placed"],
            p["cand_max_err_s"], r["mae_s"], r["placed"],
            r["max_err_s"], r["rejected"], r["partial"],
            r["action"], r["v13_added"],
            silent(r) if r in speech else False,
            succ(r) if r in speech else False,
            r["eaten_s"], r["proposals"], r["runtime_s"]))
lines.append("همس unplaced بلا ادعاء؛ مركب فورمانت لا راوٍ "
             "بشري؛ لا فرض افتراضي ولا opt-in من القياس المكشوف.")
with open(os.path.join(
        HERE, "قياس-مكشوفة-مرشح-انزلاق-لاحق-ثالث-عشر.txt"),
        "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines[:2]))
