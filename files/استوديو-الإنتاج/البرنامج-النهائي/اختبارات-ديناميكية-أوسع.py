#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تدريب ديناميكية أوسع: وحدة v5 + تعميم بذرة ثالثة
لم تُضبط عليها القواعد + حارس صدى على خام نظيف.
تشغيل: python3 اختبارات-ديناميكية-أوسع.py"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def _load():
    spec = importlib.util.spec_from_file_location(
        "wider", os.path.join(HERE, "تدريب-ديناميكية-أوسع.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    m = _load()
    checks = []

    def chk(name, cond, detail=""):
        checks.append((name, bool(cond), str(detail)[:260]))

    res = m.run_tests()
    chk(f"اختبارات الوحدة الداخلية {res['passed']}/{res['total']}",
        res["ok"],
        [c["name"] for c in res["checks"] if not c["pass"]])

    # تعميم: خطة dev ببذرة ثالثة جديدة لم تُستخدم في الضبط
    ev = m.evaluate_plan("dev", seed=20270303)
    ev.pop("_data"), ev.pop("_new")
    chk("بذرة ثالثة: تغطية همس >=0.80",
        ev["whisper_coverage_after"] >= 0.80,
        ev["whisper_coverage_after"])
    chk("بذرة ثالثة: أكل كلام قص صمت =0",
        ev["silence_after"]["speech_eaten_s"] <= 0.05,
        ev["silence_after"])
    chk("بذرة ثالثة: MAE محاذاة <=0.15",
        ev["alignment_after"]["mae_start_s"] <= 0.15,
        ev["alignment_after"]["mae_start_s"])
    chk("بذرة ثالثة: تصحيحات TP3 FP0 FN0",
        ev["retakes_after"]["tp"] == 3
        and ev["retakes_after"]["fp"] == 0
        and ev["retakes_after"]["fn"] == 0,
        ev["retakes_after"])
    chk("بذرة ثالثة: ضحك/بكاء/تداخل معلّمة",
        all(ev["nonverbal"][k]["after_flagged"]
            for k in ("laugh", "cry", "overlap_voice")),
        ev["nonverbal"])
    chk("بذرة ثالثة: لا حذف/تطبيق آلي",
        not ev["auto_delete_any"] and not ev["auto_apply_any"])

    # حارس صدى: فورمانت نظيف بلا صدى لا يُلغى منه شيء
    real = m._realistic()
    words, _utts, total = real._build_hard_words(
        4242, lead=0.5,
        plan=[("قال الراوي إن الباب كان مقفلا من الداخل",
               "normal", 0.8),
              ("ثم سمع صوتا يقترب من آخر الممر", "normal", 0.0)])
    clean = real.synth_formant(words, total, 4242)
    clean = np.concatenate([clean, np.zeros(2 * m.SR)])
    _y, taps = m.estimate_echo(clean)
    chk("خام نظيف بلا صدى: لا إلغاء مطبق",
        not any(t.get("applied") for t in taps), taps)

    # كل اقتراحات الديناميكية باعتماد بشري وبلا تطبيق آلي
    data = m.build_wider("heldout")
    isl, _bur, _meta = m.speech_islands_v5(data["raw"])
    dyn = m.dynamics_proposals_v5(data["raw"], isl)
    chk("ديناميكية: كل اقتراح اعتماد بشري وauto_apply=False",
        dyn["proposals"] and all(
            p["needs_human_approval"] and not p["auto_apply"]
            and not p["auto_delete"] for p in dyn["proposals"]),
        len(dyn["proposals"]))
    chk("ديناميكية: اقتراحات همس وصراخ وضحك موجودة",
        {"whisper", "shout", "laugh"} <=
        {p["kind"] for p in dyn["proposals"]},
        sorted({p["kind"] for p in dyn["proposals"]}))

    ok = 0
    for name, passed, detail in checks:
        print(("✓" if passed else "✗"), name,
              ("— " + detail) if detail else "")
        ok += passed
    print(f"\n{ok}/{len(checks)} ناجح")
    return 0 if ok == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
