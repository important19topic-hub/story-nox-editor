#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""واجهة دمج محروسة لمنتقي VAD — اختيارية فقط، ليست افتراضية.

حكم البوابة المحتجزة (بوابة-محتجزة-vad-إنقاذ.py، بصمة f88e3eeb…):
فشلت 12/19، فلا يُفرض المنتقًى افتراضيًا. هذه الواجهة جاهزة للدمج
الاختياري الصريح فقط (opt_in=True من المستخدم/المنسق)، وبدونها
تبقى v5. لا تغيّر منطق select_vad_mode القائم ولا تدّعي إصلاح
أعطال البوابة (ضجيج وحده/ضجيج متقطع/همس تحت مروحة -15dB)؛ بل
تعلّمها needs_review حتى لا تُبنى عليها اقتراحات صامتة.
اقتراحات فقط: auto_delete/auto_apply=False دائمًا.
"""
import importlib.util
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GATE_PASSED = False
GATE_FINGERPRINT = ("f88e3eebbe07fea9f3c2408360516443e5977047ac4a6"
                    "fe19920c5d4fa257d60")
GATE_VERDICT = "failed 12/19 — optional explicit opt-in only, never default"


def _load_vad():
    spec = importlib.util.spec_from_file_location(
        "vad_guarded", os.path.join(HERE, "vad-متكيف-ضجيج.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def select_vad_mode_guarded(samples, sr=16000, opt_in=False):
    """بدون opt_in صريح: v5 دائمًا. معه: المنتقًى القائم + أعلام مراجعة."""
    base = {"gate_passed": GATE_PASSED,
            "gate_fingerprint": GATE_FINGERPRINT,
            "gate_verdict": GATE_VERDICT,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}
    if not opt_in:
        return {**base, "mode": "v5", "opt_in": False,
                "warning": "بوابة الإنقاذ فشلت؛ المنتقًى اختياري صريح فقط"}
    vad = _load_vad()
    sel = vad.select_vad_mode(np.asarray(samples, dtype=np.float64), sr)
    warning = ""
    needs_review = False
    # أنماط فشل البوابة المعلّمة، بلا تغيير اختيار:
    if sel["v5_collapsed"] and sel["adaptive_islands"] == 0:
        needs_review = True
        warning = ("v5 منهار والمتكيف صفر جزر (ضجيج وحده غالبًا): "
                   "لا تثق بجزر v5 ولا تقترح قصًا دون مراجعة")
    elif sel["v5_collapsed"] and not sel["adaptive_plausible"]:
        needs_review = True
        warning = ("v5 منهار والمتكيف غير معقول التغطية (ضجيج متقطع "
                   "غالبًا): مراجعة بشرية قبل أي اقتراح")
    return {**base, "mode": sel["mode"], "opt_in": True,
            "selector": sel, "needs_review": needs_review,
            "warning": warning}


def main(argv=None):
    """CLI اختياري صريح: اختيار <wav> [--opt-in] | اختبار."""
    import json
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "tests"):
        silence = np.zeros(16000 * 2)
        no_opt = select_vad_mode_guarded(silence, 16000, opt_in=False)
        checks = {
            "gate_failed_declared": GATE_PASSED is False,
            "no_opt_in_stays_v5": no_opt["mode"] == "v5"
            and no_opt["opt_in"] is False,
            "proposals_only": no_opt["auto_delete"] is False
            and no_opt["auto_apply"] is False
            and no_opt["needs_human_approval"] is True,
        }
        res = {"passed": sum(checks.values()), "total": len(checks),
               "checks": checks, "gate_verdict": GATE_VERDICT}
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["passed"] == res["total"] else 1
    if argv[0] in ("اختيار", "select") and len(argv) >= 2:
        vad = _load_vad()
        x, sr = vad.read_wav(argv[1])
        opt_in = "--opt-in" in argv[2:] or "opt-in" in argv[2:]
        print(json.dumps(select_vad_mode_guarded(x, sr, opt_in=opt_in),
                         ensure_ascii=False, indent=1))
        return 0
    print("استعمال: اختبار | اختيار <wav> [--opt-in]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
