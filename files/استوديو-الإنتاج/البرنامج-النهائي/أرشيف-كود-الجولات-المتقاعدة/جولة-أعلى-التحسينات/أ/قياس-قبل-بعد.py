#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس قبل/بعد: Q7 الهامشية وحالات الحماية + محاذاة مركبة و0022.
يكتب تقرير-قبل-بعد.json/.txt وعينة-محاذاة-0022.json بجانبه."""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.normpath(os.path.join(HERE, "..", ".."))
FINAL = os.path.join(STUDIO, "البرنامج-النهائي")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


new = load("b_new", os.path.join(FINAL, "تحسين-كابشن-محاذاة.py"))
qi = load("b_qi", os.path.join(FINAL, "تحسين-جودة.py"))
fix = load("b_fix", os.path.join(FINAL, "إصلاح-صوت-وكابشن.py"))
SR = 16000
WORDS = "باب ليل خوف صوت ظل قصة رعب قرية جبل مطر نافذة صرخة همس ظلام".split()


def synth(seed, nwords=20):
    rng = np.random.default_rng(seed)
    words = [WORDS[i % len(WORDS)] for i in rng.permutation(nwords)]
    x = np.zeros(int(40 * SR)); ref = []; t = 0.3
    for w in words:
        nsyl = max(1, round(len(w) / 2))
        dur = float(np.clip(nsyl * rng.uniform(0.13, 0.19), 0.16, 0.75))
        gap = float(rng.choice([0.0, 0.05, 0.12, 0.25, 0.4],
                               p=[.4, .2, .2, .12, .08]))
        f0 = rng.uniform(95, 165)
        form = [rng.uniform(300, 900), rng.uniform(900, 2400)]
        a, b = int(t * SR), int((t + dur) * SR)
        tt = np.arange(b - a) / SR
        env = np.ones_like(tt)
        for k in range(nsyl):
            c = (k + 0.5) / nsyl * dur
            env *= 0.55 + 0.45 * np.exp(-((tt - c) ** 2)
                                        / (2 * (dur / nsyl * 0.32) ** 2))
        sig = np.zeros_like(tt)
        for harm in range(1, 14):
            f = f0 * harm
            amp = np.exp(-((f - form[0]) ** 2) / (2 * 350 ** 2)) \
                + 0.6 * np.exp(-((f - form[1]) ** 2) / (2 * 500 ** 2))
            sig += amp / harm * np.sin(2 * np.pi * f * tt
                                       + rng.uniform(0, 6.28))
        x[a:b] += 0.32 * env * np.minimum(1, tt / 0.015) \
            * np.minimum(1, (dur - tt) / 0.03) * sig / np.abs(sig).max()
        ref.append({"word": w, "start": round(t, 3), "end": round(t + dur, 3)})
        t += dur + gap
    x = x[:int((t + 0.4) * SR)] + rng.normal(0, 0.004, int((t + 0.4) * SR))
    return words, x.astype(np.float32), ref



report = {"q7": {}, "alignment": {}}


def q7(rep):
    g = next(x for x in rep["gates"] if x["id"] == "Q7")
    return {"pass": g["pass"], "score": g["score"],
            "acceptance": [(a["metric"], a["value"], a["pass"])
                           for a in g["acceptance"]]}


cases = [
    ("هامشية-مميزات", os.path.join(
        STUDIO, "جولة-مميزات-تحسين", "عينة-نهائية-مميزات.mp4"),
     {"dark_horror": True, "caption_mode": "sparse"}),
    ("تسرّب-دائم", os.path.join(
        STUDIO, "جولة-مميزات-تحسين", "ب", "عينات", "تسرّب-كابشن-دائم.mp4"),
     None),
    ("تسرّب-دائم-مع-إعلان-متفرق", os.path.join(
        STUDIO, "جولة-مميزات-تحسين", "ب", "عينات", "تسرّب-كابشن-دائم.mp4"),
     {"caption_mode": "sparse"}),
    ("متفرق-غير-معلن", os.path.join(
        STUDIO, "جولة-مميزات-تحسين", "ب", "عينات", "كابشن-متفرق.mp4"), None),
    ("متفرق-معلن", os.path.join(
        STUDIO, "جولة-مميزات-تحسين", "ب", "عينات", "كابشن-متفرق.mp4"),
     {"caption_mode": "sparse", "expected_caption_present_ratio": 0.25}),
    ("محتوى-هامش-مشهدي", os.path.join(
        STUDIO, "جولة-مميزات-تحسين", "ب", "عينات", "محتوى-هامش-مشهدي.mp4"),
     None),
    ("نهائي-صغير", os.path.join(FINAL, "عينة", "نهائي-صغير.mp4"), None),
]
for name, path, intent in cases:
    before = qi.measure_quality_improved(path, intent=intent)
    after = new.measure_quality_improved_v2(path, intent=intent)
    report["q7"][name] = {"before": q7(before), "after": q7(after),
                          "diagnosis": after["improvements"]["q7_v2"]}
    print(name, "قبل", q7(before)["pass"], q7(before)["score"],
          "← بعد", q7(after)["pass"], q7(after)["score"], flush=True)

# محاذاة مركبة معلومة التوقيت: 9 عينات (6 بطول مرتبط + 3 غير مرتبط)
# synth من الاختبارات بطول مرتبط؛ غير المرتبط يُبنى بنفس المولد ببذور أخرى
old_maes, new_maes = [], []
for seed in range(9):
    words, x, ref = synth(seed, nwords=24)
    db, v, vad = fix.compute_energy_and_voiced_probability(x)
    lo, hi = vad["noise_floor_db"] + 4.0, vad["peak_db"]
    boundary = np.clip((db - lo) / max(hi - lo, 1.0), 0, 1)
    t = time.time()
    pred_old = fix.align_words_by_energy_and_silence(words, v, boundary)
    old_t = time.time() - t
    t = time.time()
    pred_new = new.align_words_spectral_dp(words, x)
    new_t = time.time() - t
    old_maes.append(new.alignment_errors(pred_old, ref))
    new_maes.append(new.alignment_errors(pred_new, ref))
    print(f"مركبة بذرة {seed}: قديمة MAE {old_maes[-1]['start_mae']:.3f} "
          f"← جديدة {new_maes[-1]['start_mae']:.3f}", flush=True)


def agg(errs):
    return {k: round(float(np.mean([e[k] for e in errs])), 4)
            for k in ("start_mae", "start_median", "start_p90",
                      "start_within_50ms", "start_within_100ms", "end_mae")}


report["alignment"]["synthetic_9"] = {"old_energy_silence": agg(old_maes),
                                      "new_spectral_dp": agg(new_maes)}

# 0022 الحقيقي مقابل مرجع ASR المباشر (72 كلمة؛ المستوفاة مستبعدة)
ref = read_json(os.path.join(
    STUDIO, "تطوير-كابشن-وتصدير", "كلمات", "كلمات-0022-موقوتة.json"))["words"]
audio = os.path.join(STUDIO, "تطوير-كابشن-وتصدير", "قاعدة-نظيفة-0022.mp4")
script = " ".join(w["word"] for w in ref)
idx = [i for i, w in enumerate(ref) if w["source"] == "asr"]
t = time.time()
pred_old, _ = fix.align_caption_words_acoustically(
    audio_path=audio, script_text=script)
old_seconds = time.time() - t
t = time.time()
pred_new, meta = new.align_caption_words_v2(audio_path=audio,
                                            script_text=script)
new_seconds = time.time() - t
report["alignment"]["real_0022_vs_asr_direct_72"] = {
    "old_energy_silence": new.alignment_errors(
        [pred_old[i] for i in idx], [ref[i] for i in idx]),
    "new_spectral_dp": new.alignment_errors(
        [pred_new[i] for i in idx], [ref[i] for i in idx]),
    "old_seconds": round(old_seconds, 2),
    "new_seconds": round(new_seconds, 2),
    "note": "مرجع ASR نفسه تقريبي؛ المستوفاة 8 كلمات مستبعدة من القياس"}
print("0022 قديمة", report["alignment"]["real_0022_vs_asr_direct_72"]
      ["old_energy_silence"])
print("0022 جديدة", report["alignment"]["real_0022_vs_asr_direct_72"]
      ["new_spectral_dp"])

with open(os.path.join(HERE, "عينة-محاذاة-0022.json"), "w",
          encoding="utf-8") as f:
    json.dump({"words": pred_new, "meta": meta,
               "reference_asr": ref}, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "تقرير-قبل-بعد.json"), "w",
          encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)

lines = ["قياس قبل/بعد — عامل أ (Q7 هامشية + محاذاة كابشن)", ""]
for name, c in report["q7"].items():
    lines.append(f"Q7 {name}: قبل pass={c['before']['pass']} "
                 f"score={c['before']['score']} ← بعد "
                 f"pass={c['after']['pass']} score={c['after']['score']}")
d = report["q7"]["هامشية-مميزات"]["diagnosis"]
lines += ["", "تشخيص الهامشية: " + "؛ ".join(d["diagnosed_cause"]),
          f"أحداث: {json.dumps(d['events'], ensure_ascii=False)}",
          f"درجة أحداث مرجحة: {d['caption_score_events_weighted']} "
          f"(العتبة 6.0 لم تتغير)", ""]
s = report["alignment"]["synthetic_9"]
lines.append(f"محاذاة مركبة 9 عينات معلومة التوقيت: MAE بداية قديمة "
             f"{s['old_energy_silence']['start_mae']} ← جديدة "
             f"{s['new_spectral_dp']['start_mae']}؛ ضمن 100ms "
             f"{s['old_energy_silence']['start_within_100ms']} ← "
             f"{s['new_spectral_dp']['start_within_100ms']}")
r = report["alignment"]["real_0022_vs_asr_direct_72"]
lines.append(f"محاذاة 0022 حقيقي مقابل ASR مباشر (72): MAE بداية قديمة "
             f"{r['old_energy_silence']['start_mae']} ← جديدة "
             f"{r['new_spectral_dp']['start_mae']}؛ وسيط "
             f"{r['old_energy_silence']['start_median']} ← "
             f"{r['new_spectral_dp']['start_median']}؛ زمن "
             f"{r['old_seconds']}ث ← {r['new_seconds']}ث")
with open(os.path.join(HERE, "تقرير-قبل-بعد.txt"), "w",
          encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
