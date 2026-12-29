#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: محاذاة-بلا-فجوات.py.

كلام متصل مركّب من مولّد محاذاة-راوي-واقعي.py (مرجع معلوم):
محاذاة كاملة مرتبة بخطأ بداية محدود، بنية فجوات، مقاطع متوقعة،
ورفض الصمت/غياب الصوت صراحة بدل توقيت مخترع.
"""
import importlib.util
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name} {detail}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def raises(fn, exc=Exception):
    try:
        fn()
    except exc:
        return True
    except Exception:
        return False
    return False


g = load("paired_gapless", "محاذاة-بلا-فجوات.py")
r = load("paired_gapless_gen", "محاذاة-راوي-واقعي.py")
check("استيراد وواجهة معلنة",
      all(hasattr(g, f) for f in ("align_caption_words_continuous",
                                  "align_words_nuclei", "gap_structure",
                                  "predicted_syllables",
                                  "detect_syllable_nuclei")))

check("مقاطع متوقعة: الأطول أكثر مقاطع والفارغ حد أدنى",
      g.predicted_syllables("مرحبا") > g.predicted_syllables("باب")
      >= g.predicted_syllables("") >= 1,
      f"{g.predicted_syllables('مرحبا'):.2f}/{g.predicted_syllables('باب'):.2f}")

sil_gap = g.gap_structure(["مرحبا"], np.zeros(16000))
check("بنية فجوات الصمت: لا جزر ولا أنوية",
      sil_gap["islands"] == 0 and sil_gap["nuclei"] == 0, str(sil_gap)[:160])
words_sil, meta_sil = g.align_words_nuclei(["مرحبا", "عالم"], np.zeros(32000))
check("صمت كامل يُرفض صراحة (None + سبب)",
      words_sil is None and bool(meta_sil.get("rejected")),
      str(meta_sil.get("rejected")))
check("بلا صوت/نص خطأ صريح",
      raises(lambda: g.align_caption_words_continuous(script_text="مرحبا"),
             ValueError)
      and raises(lambda: g.align_caption_words_continuous(
          audio_path="/tmp/nope-xyz.wav"), ValueError))

made = r.make_realistic(seed=777,
                        sentences=["فتح الباب ببطء شديد", "ثم سمع صوتا غريبا"])
gap = g.gap_structure(made["script"].split(), made["realistic"])
check("بنية فجوات كلام حقيقي الشكل: أنوية لكل كلمة تقريبًا",
      gap["nuclei"] >= len(made["words_ref"])
      and gap["decision"] in ("nuclei", "islands", "spectral"),
      f"nuclei={gap['nuclei']} decision={gap['decision']}")

with tempfile.TemporaryDirectory() as td:
    wav = os.path.join(td, "a.wav")
    r.write_wav(wav, made["realistic"])
    aligned, meta = g.align_caption_words_continuous(
        audio_path=wav, script_text=made["script"])
    starts = [w["start"] for w in aligned]
    check("محاذاة متصلة: كل الكلمات مرتبة بلا تداخل",
          len(aligned) == len(made["words_ref"])
          and starts == sorted(starts)
          and all(aligned[i]["end"] <= aligned[i + 1]["start"] + 0.05
                  for i in range(len(aligned) - 1)),
          f"words={len(aligned)} method={meta.get('method')}")
    mae = float(np.mean([abs(a["start"] - b["start"])
                         for a, b in zip(aligned, made["words_ref"])]))
    check("محاذاة متصلة: خطأ بداية متوسط ضمن 0.4ث مقابل المرجع",
          mae <= 0.4, f"mae_start={mae:.3f}s")
    check("محاذاة متصلة: ثقة لكل كلمة في [0,1]",
          all(0.0 <= w["confidence"] <= 1.0 for w in aligned))

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
