#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات مقترنة: تحسين-جودة.py + تحسين-كابشن-محاذاة.py.

حارس ضد تبييض الفشل: سواد ميت لا يُنقذ Q1/Q2، داكن حي ببنية/حركة
يُصحح بقياس معلن، المدخل لا يُمس، وبوابة أخرى لا تُلمس. كابشن:
محاذاة طيفية على نغمة، رفض الصمت، تشخيص Q7، وأخطاء محاذاة.
"""
import copy
import importlib.util
import os
import sys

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


q = load("paired_quality", "تحسين-جودة.py")
c = load("paired_caption_align", "تحسين-كابشن-محاذاة.py")
check("استيراد الوحدتين وواجهتهما",
      all(hasattr(q, f) for f in ("analyze_dark", "correct_q1_q2",
                                  "correct_report"))
      and all(hasattr(c, f) for f in ("align_words_spectral_dp",
                                      "diagnose_q7_caption",
                                      "alignment_errors")))

dead = np.full((30, 160, 90, 3), 5, np.uint8)
bright = np.full((30, 160, 90, 3), 200, np.uint8)
alive = np.full((30, 160, 90, 3), 8, np.uint8)
for i in range(30):
    alive[i, 20:60, 10 + i:30 + i] = 90

d_dead = q.analyze_dark(rgb_frames=dead)
d_bright = q.analyze_dark(rgb_frames=bright)
d_alive = q.analyze_dark(rgb_frames=alive)
check("جودة: سواد ميت داكن غير حي",
      d_dead["is_dark"] is True and not d_dead["alive_strong"],
      d_dead["verdict"])
check("جودة: مضيء ليس داكنًا", d_bright["is_dark"] is False)
check("جودة: داكن بحركة/بنية حي قوي",
      d_alive["is_dark"] is True and d_alive["alive_strong"] is True,
      d_alive["verdict"])
check("جودة: بلا فريمات خطأ صريح",
      raises(lambda: q.analyze_dark(), ValueError))


def gates():
    return [{"id": "Q1", "pass": False, "acceptance": [
                {"metric": "black_frame_ratio", "value": 1.0,
                 "threshold": "<=0.2", "pass": False},
                {"metric": "sharpness_lap_var_median", "value": 0,
                 "threshold": ">=80", "pass": False}]},
            {"id": "Q3", "pass": True, "acceptance": [
                {"metric": "lufs", "value": -16, "threshold": "-16±1",
                 "pass": True}]}]


g_in = gates()
snapshot = copy.deepcopy(g_in)
out_dead, _ = q.correct_q1_q2(g_in, rgb_frames=dead)
check("جودة: سواد ميت لا يُنقذ Q1 (الفشل يبقى فشلًا)",
      out_dead[0]["pass"] is False
      and out_dead[0]["proof"]["dark_rescue"]["applied"] is False)
check("جودة: المدخل الأصلي لا يُمس", g_in == snapshot)
check("جودة: بوابة Q3 لا تُلمس بالتصحيح",
      out_dead[1]["acceptance"] == snapshot[1]["acceptance"]
      and out_dead[1]["pass"] is True)

out_alive, _ = q.correct_q1_q2(gates(), rgb_frames=alive)
metrics = [a["metric"] for a in out_alive[0]["acceptance"]]
check("جودة: داكن حي يُصحح بقياس سواد حقيقي معلن لا حذف صامت",
      out_alive[0]["proof"]["dark_rescue"]["applied"] is True
      and "true_black_frame_ratio" in metrics, str(metrics))

gray_dark = np.full((20, 160, 90), 10, np.uint8)
leak = q.detect_permanent_caption_leak(gray_dark)
check("جودة: بلا كابشن لا تسرب دائم مخترع",
      leak["margin_text_present_ratio"] == 0.0, str(leak)[:160])
pres = q.caption_presence_metrics(gray_dark)
check("جودة: حضور كابشن على سواد صفر",
      pres["present_ratio"] == 0.0 and pres["present_frames"] == 0,
      str(pres)[:160])

# ---- تحسين-كابشن-محاذاة ----
check("كابشن: تشخيص بلا فريمات خطأ صريح",
      raises(lambda: c.diagnose_q7_caption(), ValueError))
diag = c.diagnose_q7_caption(gray_frames=gray_dark)
check("كابشن: تشخيص سواد بلا أحداث كابشن",
      diag["events"] == [] and diag["present_ratio_band_or_zone"] == 0.0)

sr = 16000
tone = np.zeros(sr)
tone[4000:12000] = 0.5 * np.sin(2 * np.pi * 300 * np.arange(8000) / sr)
check("كابشن: تدفق طيفي صفر على صمت وموجب عند بداية نغمة",
      float(np.max(c.spectral_flux_onset(np.zeros(sr)))) == 0.0
      and float(np.max(c.spectral_flux_onset(tone))) > 0.5)
aligned = c.align_words_spectral_dp(["مرحبا", "بالعالم"], tone)
check("كابشن: محاذاة كلمتين داخل مجال النغمة مرتبة",
      len(aligned) == 2 and 0.1 <= aligned[0]["start"] <= 0.45
      and aligned[0]["end"] <= aligned[1]["end"] <= 1.0, str(aligned))
check("كابشن: صمت كامل رفض صريح لا توقيت مخترع",
      raises(lambda: c.align_words_spectral_dp(["مرحبا"], np.zeros(sr)),
             ValueError))
check("كابشن: بلا كلمات رفض صريح",
      raises(lambda: c.align_words_spectral_dp([], tone), ValueError))
err = c.alignment_errors([{"start": 0.0, "end": 1.0}],
                         [{"start": 0.2, "end": 1.1}])
check("كابشن: أخطاء محاذاة محسوبة بدقة",
      abs(err["start_mae"] - 0.2) < 1e-9 and err["start_within_100ms"] == 0.0)
check("كابشن: عدد كلمات مختلف مرفوض",
      raises(lambda: c.alignment_errors([{"start": 0, "end": 1}], []),
             ValueError))

print(f"\nالمجموع: {passed} ناجح، {failed} فاشل")
sys.exit(1 if failed else 0)
