#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات تحسين-كابشن-محاذاة.py (عامل أ): Q7 هامشية + محاذاة طيفية.
تشغيل: python3 اختبارات-كابشن-محاذاة.py  (يخرج 1 عند أي فشل)"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util
import json
import os
import sys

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


new = load("t_new", os.path.join(FINAL, "تحسين-كابشن-محاذاة.py"))
qi = load("t_qi", os.path.join(FINAL, "تحسين-جودة.py"))
fix = load("t_fix", os.path.join(FINAL, "إصلاح-صوت-وكابشن.py"))

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("✓" if cond else "✗"), name, detail if not cond else "")


def q7(rep):
    return next(g for g in rep["gates"] if g["id"] == "Q7")


# ---------- Q7 على عينات حقيقية قائمة ----------
marginal = os.path.join(STUDIO, "جولة-مميزات-تحسين", "عينة-نهائية-مميزات.mp4")
before = qi.measure_quality_improved(
    marginal, intent={"dark_horror": True, "caption_mode": "sparse"})
after = new.measure_quality_improved_v2(
    marginal, intent={"dark_horror": True, "caption_mode": "sparse"})
check("Q7 الهامشية قبل: فاشلة 5.96<6",
      not q7(before)["pass"] and any(
          a["metric"] == "caption_score_present_only" and a["value"] == 5.96
          and not a["pass"] for a in q7(before)["acceptance"]))
check("Q7 الهامشية بعد: ناجحة بدرجة أحداث في نطاقها الفعلي",
      q7(after)["pass"] and after["overall_pass"],
      str(q7(after)["acceptance"]))
diag = after["improvements"]["q7_v2"]
check("تشخيص: حدثان، الأول خارج منطقة القياس (0.901..0.932)",
      len(diag["events"]) == 2
      and diag["events"][0]["band_inside_assumed_zone"] is False
      and diag["events"][1]["band_inside_assumed_zone"] is True
      and diag["caption_score_events_weighted"] >= 6.0,
      json.dumps(diag["events"], ensure_ascii=False))
check("عتبة الدرجة لم تُخفَّف (6.0 في نص البند)",
      any(">=6.0" in a["threshold"] for a in q7(after)["acceptance"]))

samples = os.path.join(STUDIO, "جولة-مميزات-تحسين", "ب", "عينات")
leak = os.path.join(samples, "تسرّب-كابشن-دائم.mp4")
for intent in (None, {"caption_mode": "sparse"}):
    rep = new.measure_quality_improved_v2(leak, intent=intent)
    check(f"تسرّب دائم يبقى فاشلًا (intent={intent})",
          not q7(rep)["pass"] and any(
              a["metric"] == "permanent_caption_leak" and not a["pass"]
              for a in q7(rep)["acceptance"]))
sparse = os.path.join(samples, "كابشن-متفرق.mp4")
rep = new.measure_quality_improved_v2(sparse)
check("متفرق غير معلن يبقى فاشلًا بالحضور",
      not q7(rep)["pass"] and any(
          a["metric"] == "caption_present_ratio" and not a["pass"]
          for a in q7(rep)["acceptance"]))
rep = new.measure_quality_improved_v2(
    sparse, intent={"caption_mode": "sparse",
                    "expected_caption_present_ratio": 0.25})
check("متفرق معلن ينجح", q7(rep)["pass"])
rep = new.measure_quality_improved_v2(
    os.path.join(samples, "محتوى-هامش-مشهدي.mp4"))
check("محتوى هامش مشهدي لا يُدان تسرّبًا", q7(rep)["pass"])
rep = new.measure_quality_improved_v2(
    os.path.join(FINAL, "عينة", "نهائي-صغير.mp4"))
check("عينة صغيرة عادية: Q7 تبقى ناجحة (Q2 تباين هامشي سابق خارج النطاق)", q7(rep)["pass"])


# ---------- Q7 على فريمات مركبة: موضع هامش + أسوأ حدث ----------
def fake_gate():
    return {"id": "Q7", "name": "كابشن آمن", "pass": False, "score": 0,
            "measured": {}, "proof": {},
            "acceptance": [
                {"metric": "caption_score", "value": 0,
                 "threshold": ">=6.0", "pass": False},
                {"metric": "caption_present_ratio", "value": 0,
                 "threshold": ">=0.5", "pass": False},
                {"metric": "caption_spill_bottom_margin", "value": 0,
                 "threshold": "لا تسرّب", "pass": True}]}


def frames_with_caption(band_top, n=16, dim=False, present_until=16):
    """مشهد متحرك داكن + ضربات نص بيضاء رفيعة في نطاق معطى."""
    h, w = 384, 216
    frames = np.zeros((n, h, w), dtype=np.float32)
    for i in range(n):
        frames[i] = 40 + (np.arange(h)[:, None] / h * 25) \
            + ((np.arange(w)[None, :] + i * 7) % 60) * 0.15
        if i < present_until:
            a = int(h * band_top)
            val = 120 if dim else 245   # dim: نص خافت بلا سطوع كافٍ
            for r in range(a, a + 12, 3):
                for c in range(40, 176, 9):
                    frames[i, r:r + 2, c:c + 5] = val
    return frames


# كابشن كله في الهامش السفلي 0.96.. : بند الموضع يجب أن يُفشِل
g, d = new.correct_q7_v2(fake_gate(), gray_frames=frames_with_caption(0.96),
                         fps=4.0)
check("كابشن في هامش 0.95..1.0 يفشل بشرط الموضع في بند الدرجة",
      not g["pass"] and d["max_band_bottom"] > 0.95 and any(
          a["metric"] == "caption_score_events_in_actual_band"
          and not a["pass"] for a in g["acceptance"]),
      json.dumps(d["events"], ensure_ascii=False))
# كابشن خافت غير مقروء في موضعه الصحيح: الدرجة نفسها تُفشِل (لا إنقاذ)
g, d = new.correct_q7_v2(fake_gate(),
                         gray_frames=frames_with_caption(0.78, dim=True),
                         fps=4.0)
check("كابشن خافت لا يُنقَذ بتغيير القياس",
      not g["pass"] and (d["caption_score_events_weighted"] or 0) < 6.0,
      str(d["caption_score_events_weighted"]))


# ---------- محاذاة مركبة معلومة التوقيت ----------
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


for seed in (0, 1, 2):
    words, x, ref = synth(seed)
    pred = new.align_words_spectral_dp(words, x)
    err = new.alignment_errors(pred, ref)
    check(f"محاذاة مركبة بذرة {seed}: MAE بداية <0.13ث ورتابة",
          err["start_mae"] < 0.13
          and all(pred[i]["start"] < pred[i]["end"] <= pred[i + 1]["end"]
                  for i in range(len(pred) - 1))
          and all(p["source"] == "spectral_flux_dp_v2" for p in pred),
          str(err))

# صمت رقمي: خطأ صريح لا توقيت مخترع
try:
    new.align_words_spectral_dp(["باب", "ليل"], np.zeros(SR * 3, np.float32))
    check("صمت رقمي يُرفض صراحة", False)
except ValueError:
    check("صمت رقمي يُرفض صراحة", True)

# كلمات موقوتة من تفريغ تُحترم كما هي عبر الواجهة الموحدة
timed_path = os.path.join(HERE, "_كلمات-موقوتة-اختبار.json")
with open(timed_path, "w", encoding="utf-8") as f:
    json.dump({"words": [{"word": "باب", "start": 0.1, "end": 0.5},
                         {"word": "ليل", "start": 0.6, "end": 1.0}]}, f,
              ensure_ascii=False)
words, meta = new.align_caption_words_v2(timed_words_path=timed_path)
os.remove(timed_path)
check("كلمات موقوتة تُحترم حرفيًا",
      words[0]["start"] == 0.1 and words[1]["end"] == 1.0
      and meta["method"] == "timed_transcript")

# 0022 الحقيقي مقابل مرجع ASR المباشر: أفضل من الحالية 0.601ث بهامش
ref = read_json(os.path.join(
    STUDIO, "تطوير-كابشن-وتصدير", "كلمات", "كلمات-0022-موقوتة.json"))["words"]
pred, meta = new.align_caption_words_v2(
    audio_path=os.path.join(STUDIO, "تطوير-كابشن-وتصدير",
                            "قاعدة-نظيفة-0022.mp4"),
    script_text=" ".join(w["word"] for w in ref))
idx = [i for i, w in enumerate(ref) if w["source"] == "asr"]
err = new.alignment_errors([pred[i] for i in idx], [ref[i] for i in idx])
check("0022 مقابل ASR: MAE بداية <0.30ث (الحالية 0.601)",
      err["start_mae"] < 0.30, str(err))

failed = [r for r in RESULTS if not r[1]]
print(f"\nالاختبارات: {len(RESULTS) - len(failed)}/{len(RESULTS)} ناجحة")
with open(os.path.join(HERE, "نتائج-الاختبارات.json"), "w",
          encoding="utf-8") as f:
    json.dump([{"name": n, "pass": p, "detail": d}
               for n, p, d in RESULTS], f, ensure_ascii=False, indent=1)
sys.exit(1 if failed else 0)
