#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسح تطويري بذور 5519210+: أكل قص القائم وحماية الهمس عبر
مستوى ضجيج متوسط/مستقر ولون وهمس، لتحديد عتبة أرضية احتكاك
فيزيائية لحرس الأكل. ليس بوابة."""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(os.path.dirname(HERE))


def load(key, fn):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(BASE, fn))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


gate = load("sweep_gate", "بوابة-مرشح-ذروة-ضجيج-وهمس.py")
peak = load("sweep_peak", "مرشح-ذروة-ضجيج-وهمس.py")
cost = load("sweep_cost", "مرشح-vad-ثمن-حماية.py")

seed = 5519210
print("color level whisper fric_floor state spans eaten "
      "whisper_prot_cov normal_cov")
for color in ("white", "blue"):
    for level in (-18, -20, -22, -24, -26, -28, -30):
        for wdb in (-33, -36, -39):
            seed += 1
            spec = ("sweep", seed, "moderate", color, level, wdb, [])
            x, truth, dur, _ = gate.build_case(spec)
            pa = peak.analyze_peak(x)
            sel = cost.select_vad_cost(x)
            spans, _ = cost.propose_silence_cuts_cost(x, sel=sel)
            eaten = gate._eaten(spans, truth)
            prot = [gate._cov(sel["islands"] + sel["bursts"], a, b)
                    for a, b, k in truth if k == "whisper"]
            ncov = [gate._cov(sel["islands"], a, b)
                    for a, b, k in truth if k == "normal"]
            print("%s %d %d %.2f %s %d %.3f %.3f %.3f" % (
                color, level, wdb, pa["fric_floor_p50_db"],
                sel["state"], len(spans), eaten,
                float(np.mean(prot)), float(np.mean(ncov))))
