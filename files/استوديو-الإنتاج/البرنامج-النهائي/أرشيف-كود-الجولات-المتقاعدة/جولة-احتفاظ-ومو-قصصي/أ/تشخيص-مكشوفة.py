#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تشخيص مكشوفة 9931: لماذا فقد حرس اللاحق اقتراحات النظام الآمن؟"""
import importlib.util, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "..", "..", "البرنامج-النهائي")

def load(key, fn):
    spec = importlib.util.spec_from_file_location(key, os.path.join(PROG, fn))
    m = importlib.util.module_from_spec(spec); sys.modules[key] = m
    spec.loader.exec_module(m); return m

gate = load("diag_gate", "بوابة-مرشح-ذروة-ضجيج-لاحق.py")
later = load("diag_later", "مرشح-ذروة-ضجيج-لاحق.py")
prev = later._prevmod()

for spec in gate.CASES:
    name, seed, cat, color, level, wdb, extras = spec
    if cat not in ("clean", "variable", "stationary", "moderate", "moderate_weather"):
        continue
    x, truth, dur, lvlmax = gate.build_case(spec)
    sel = later.select_vad_peak_later(x)
    fric50 = sel["peak_analysis"]["fric_floor_p50_db"]
    spans0, _ = prev._costmod().propose_silence_cuts_cost(x, 16000, sel=sel)
    spans1, sel2 = later.propose_silence_cuts_peak_later(x, sel=sel)
    anchors, _ = prev.resistant_anchors(x, 16000)
    cells, cell_s = later._fric_cells(x, 16000)
    print(f"\n== {name} cat={cat} fric50={fric50} medium={sel.get('medium_whisper_risk')} "
          f"spans {len(spans0)}->{len(spans1)} anchors={[(round(a['start'],2),round(a['end'],2)) for a in anchors]}")
    print("truth", truth)
    for sp in spans0:
        a, b = sp["proposed_cut"]["start"], sp["proposed_cut"]["end"]
        # cells overlapping
        ci = [i for i in range(len(cells)) if i*cell_s < b and (i+1)*cell_s > a]
        cellinfo = [(round(i*cell_s,2), round(float(cells[i]),1)) for i in ci]
        anch = [(round(z["start"],2), round(z["end"],2)) for z in anchors
                if min(b, z["end"]+0.10)-max(a, z["start"]-0.10) > 0]
        kept = [k for k in spans1 if abs(k["proposed_cut"]["start"]-a) < 1.0]
        print(f" span {a:.2f}-{b:.2f} dur={b-a:.2f} tier={sp.get('tier')} cells={cellinfo} anchor_overlap={anch} kept_near={[(k['proposed_cut'],k.get('guard')) for k in kept]}")
    gm = sel2.get("silence_guard", {})
    for bl in gm.get("blocked_spans", []):
        print("  BLOCKED", bl["proposed_cut"], bl.get("guard_block_reason","")[:60])
