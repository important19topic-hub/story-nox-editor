#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات VAD المتكيف مع أرضية الضجيج (مركبة، بلا نشر/حذف).

تشغيل: python3 اختبارات-vad-متكيف-ضجيج.py
يعيد 0 عند نجاح الكل. إعادة بذرة التدريب الأقسى 20271207 في
استوديو-الإنتاج/جولة-vad-وداكن-وهجين/أ/إعادة-بذرة-20271207.py
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    vad = load("vad_tests", "vad-متكيف-ضجيج.py")
    checks = []

    def check(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)})

    # اختبارات الوحدة الذاتية (ضجيج وحده/همس -33/نَفَس/انجراف/
    # صراخ مقصوص/محاذاة/إزالة ضجيج/اقتراحات فقط)
    inner = vad.run_tests()
    for c in inner["checks"]:
        check("unit:" + c["name"], c["pass"], c["detail"])

    # ضجيج مستمر وحده ببذور متعددة: صفر جزر كلام
    for seed in (1, 2, 3, 4, 5):
        rng = np.random.default_rng(seed)
        noise = vad._band_noise(30 * vad.SR, rng, 120, 900) * 0.09
        t = np.arange(len(noise)) / vad.SR
        noise = noise + 0.02 * np.sin(2 * np.pi * 50 * t)
        isl, bur, meta = vad.speech_islands_adaptive(noise)
        check("noise_only_seed%d" % seed, len(isl) == 0,
              "islands=%d bursts=%d dyn=%.1f"
              % (len(isl), len(bur),
                 meta["floor"]["dynamic_range_db"]))

    # WAV ذهاب/عودة + CLI جزر
    rng = np.random.default_rng(7)
    x = vad._band_noise(12 * vad.SR, rng, 120, 900) * 10 ** (-21 / 20)
    x[2 * vad.SR:5 * vad.SR] += vad._tone_speech(3 * vad.SR, rng)
    x[8 * vad.SR:11 * vad.SR] += vad._tone_speech(3 * vad.SR, rng,
                                                  f0=108.0)
    x = x / np.abs(x).max() * 0.9
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "عينة.wav")
        vad.write_wav(wav, x)
        back, sr = vad.read_wav(wav)
        check("wav_roundtrip", sr == vad.SR
              and abs(len(back) - len(x)) <= 1
              and np.max(np.abs(back - x)) < 1e-3)
        r = subprocess.run(
            [sys.executable, os.path.join(HERE, "vad-متكيف-ضجيج.py"),
             "جزر", wav], capture_output=True, text=True, timeout=300)
        ok = r.returncode == 0
        isl = json.loads(r.stdout)["islands"] if ok else []
        check("cli_islands", ok and len(isl) >= 2,
              "exit=%d islands=%d" % (r.returncode, len(isl)))

    # صمت مقترح لا يأكل همسًا محميًا ولا نَفَسًا
    spans, meta = vad.propose_silence_cuts_adaptive(x)
    eaten = sum(max(0.0, min(p["proposed_cut"]["end"], b)
                    - max(p["proposed_cut"]["start"], a))
                for p in spans for a, b in [(2, 5), (8, 11)])
    check("silence_no_speech_eaten", eaten == 0 and len(spans) >= 1,
          "spans=%d eaten=%.3f" % (len(spans), eaten))
    check("silence_proposals_only",
          all(p["auto_delete"] is False and p["auto_apply"] is False
              and p["needs_human_approval"] for p in spans))

    # منتقي الوضع: v5 افتراضي ومتكيف عند انهيار v5 فقط
    sel = vad.select_vad_mode(x)
    words_sel, meta_sel = vad.align_selected(
        "قال الحارس افتح الباب\nلا تفتح الباب الحين", x)
    check("selector_dispatch",
          sel["mode"] in ("v5", "adaptive") and len(words_sel) == 8
          and meta_sel["vad_selection"]["mode"] == sel["mode"],
          "mode=%s v5cov=%.3f acov=%.3f" % (
              sel["mode"], sel["v5_coverage"],
              sel["adaptive_coverage"]))

    passed = sum(1 for c in checks if c["pass"])
    print(json.dumps({"passed": passed, "total": len(checks),
                      "checks": checks}, ensure_ascii=False, indent=1))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
