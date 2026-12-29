#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس مكشوفة 9931: قائم بلا حرس / لاحق / احتفاظ آمن."""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
def load(k, fn):
    s = importlib.util.spec_from_file_location(k, os.path.join(PROG, fn))
    m = importlib.util.module_from_spec(s); sys.modules[k] = m
    s.loader.exec_module(m); return m
gate = load("dev_gate", "بوابة-مرشح-ذروة-ضجيج-لاحق.py")
later = load("dev_later", "مرشح-ذروة-ضجيج-لاحق.py")
cand = load("dev_cand", "مرشح-ذروة-احتفاظ-آمن.py")
prev = later._prevmod()
safe = [0,0,0]; tot_eaten=[0,0,0]
for spec in gate.CASES:
    name,seed,cat,color,level,wdb,extras = spec
    x,truth,dur,lvl = gate.build_case(spec)
    sel0 = prev.select_vad_peak(x); sp0,_ = prev.propose_silence_cuts_peak(x, sel=sel0)
    sel1 = later.select_vad_peak_later(x); sp1,_ = later.propose_silence_cuts_peak_later(x, sel=sel1)
    sel2 = cand.select_vad_peak_safe_retention(x); sp2,s2 = cand.propose_silence_cuts_peak_safe_retention(x, sel=sel2)
    e = [gate._eaten(sp, truth) for sp in (sp0,sp1,sp2)]
    for i in range(3): tot_eaten[i]+=e[i]
    fric = sel2["peak_analysis"]["fric_floor_p50_db"]
    is_safe = fric is not None and fric < -38 and cat in ("clean","variable","stationary")
    if is_safe:
        safe[0]+=len(sp0); safe[1]+=len(sp1); safe[2]+=len(sp2)
    print(f"{name} {cat} fric={fric} state={sel2['state']} spans {len(sp0)}->{len(sp1)}->{len(sp2)} eaten {e[0]:.3f}->{e[1]:.3f}->{e[2]:.3f} safe={is_safe}")
print(f"SAFE retention unguarded={safe[0]} later={safe[1]} ({safe[1]/max(safe[0],1):.3f}) new={safe[2]} ({safe[2]/max(safe[0],1):.3f})")
print(f"EATEN total {tot_eaten}")
