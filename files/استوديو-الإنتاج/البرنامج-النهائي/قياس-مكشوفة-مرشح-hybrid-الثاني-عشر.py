#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس قبل/بعد على المكشوفة فقط للمرشح الثاني عشر:
خطط كل بوابات hybrid السابقة المكشوفة (40 خطة) صمتًا
(حادي عشر مقابل ثانٍ عشر على نفس الخام الموسوم)، وأزواجها
(تفويض حرفي فيجب تطابقها). لا بيانات محتجزة هنا؛ الحكم
للبوابة المحتجزة الجديدة. اقتراحات فقط، لا حذف آلي.
CLI: تشغيل
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATES = ["بوابة-تعميم-hybrid.py", "بوابة-مرشح-hybrid-تالٍ.py",
         "بوابة-مرشح-hybrid-لاحق.py",
         "بوابة-مرشح-hybrid-بعد-اللاحق.py",
         "بوابة-مرشح-hybrid-الخامس.py",
         "بوابة-مرشح-hybrid-السادس.py",
         "بوابة-مرشح-hybrid-السابع.py",
         "بوابة-تعميم-v3.py",
         "بوابة-مرشح-hybrid-الثامن.py",
         "بوابة-مرشح-hybrid-التاسع.py",
         "بوابة-مرشح-hybrid-العاشر.py"]
OUT_JSON = os.path.join(
    HERE, "نتائج-قياس-مكشوفة-مرشح-hybrid-الثاني-عشر.json")
OUT_TXT = os.path.join(
    HERE, "تقرير-قياس-مكشوفة-مرشح-hybrid-الثاني-عشر.txt")

_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def main():
    v3 = _load("exp12_v3", "تدريب-واقعي-أصعب.py")
    eleventh = _load("exp12_el", "مرشح-hybrid-الحادي-عشر.py")
    twelfth = _load("exp12_tw", "مرشح-hybrid-الثاني-عشر.py")
    rows, lines = [], []
    tot = {"plans": 0, "hit11": 0, "hit12": 0, "long": 0,
           "eaten11": 0.0, "eaten12": 0.0, "eaten11_max": 0.0,
           "eaten12_max": 0.0, "prop11": 0, "prop12": 0,
           "trimmed": 0}
    for gf in GATES:
        gate = _load("exp12_" + gf, gf)
        plans = getattr(gate, "GATE_PLANS", None)
        if not plans:
            continue
        for name, spec in plans.items():
            data = v3._build_plan_audio(
                spec["plan"], spec["seed"], lead=spec["lead"])
            utts = data["utterances"]
            s11, _ = eleventh.propose_silence_eleventh(
                data["realistic"])
            s12, m12 = twelfth.propose_silence_twelfth(
                data["realistic"])
            a = v3._silence_metrics(s11, utts, spec["lead"])
            b = v3._silence_metrics(s12, utts, spec["lead"])
            row = {"gate": gf, "plan": name,
                   "seed": spec["seed"],
                   "eleventh": a, "twelfth": b,
                   "quiet_guard_trimmed_spans": m12.get(
                       "quiet_guard_trimmed_spans")}
            rows.append(row)
            tot["plans"] += 1
            tot["hit11"] += a["hit"]
            tot["hit12"] += b["hit"]
            tot["long"] += a["long_pauses"]
            tot["eaten11"] += a["speech_eaten_s"]
            tot["eaten12"] += b["speech_eaten_s"]
            tot["eaten11_max"] = max(tot["eaten11_max"],
                                     a["speech_eaten_s"])
            tot["eaten12_max"] = max(tot["eaten12_max"],
                                     b["speech_eaten_s"])
            tot["prop11"] += a["proposals"]
            tot["prop12"] += b["proposals"]
            tot["trimmed"] += m12.get(
                "quiet_guard_trimmed_spans") or 0
            line = (f"{gf} {name} بذرة {spec['seed']}: صمت "
                    f"{a['hit']}/{a['long_pauses']}←"
                    f"{b['hit']}/{b['long_pauses']} أكل "
                    f"{a['speech_eaten_s']}←"
                    f"{b['speech_eaten_s']} اقتراحات "
                    f"{a['proposals']}←{b['proposals']}")
            lines.append(line)
            print(line, flush=True)
    for k in ("eaten11", "eaten12"):
        tot[k] = round(tot[k], 3)
    summary = {"exposed_plans": tot,
               "eleventh_gate_heldout_exposed_now": {
                   "silence_plans_hit": "16/16",
                   "silence_plans_eaten_max_s": 0.579,
                   "note": "بوابة الحادي عشر صارت مكشوفة؛ "
                           "أكل 0.579ث في خطة بيت الطين "
                           "هو الفشل المستهدف"},
               "auto_delete_any": False}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "rows": rows}, f,
                  ensure_ascii=False, indent=1)
    body = ("قياس مكشوفة المرشح الثاني عشر (خطط بوابات "
            "سابقة مكشوفة، قبل حادي عشر / بعد ثانٍ عشر)\n"
            + "=" * 64 + "\n" + "\n".join(lines)
            + "\nملخص: " + json.dumps(summary,
                                       ensure_ascii=False)
            + "\nحدود: فورمانت مركب لا راوٍ بشري موسوم؛ "
              "المكشوفة لا تحسم الفرض، الحكم لبوابة "
              "محتجزة جديدة، ولا فرض افتراضي من مركب؛ "
              "اقتراحات فقط باعتماد بشري.\n")
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write(body)
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
