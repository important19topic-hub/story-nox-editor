#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
توليد-عينة-بلا-فجوات.py — عينة مركّبة واقعية لمحاذاة كلام متصل.

لا TTS محلي على الجهاز (فحص: لا espeak/festival/flite/piper/pyttsx3)
ولا تنزيل/مدفوع، فالتركيب صوتي موثق ببيان مرجعي معلوم التوقيت:

- كل كلمة 1..4 مقاطع (من طولها بالحروف مع عشوائية)، وكل مقطع صائت
  بفورمانتات (F1/F2/F3 من مجموعة صوائت) فوق مصدر توافقي F0 بمنحنى
  هبوط جملة + إعادة ضبط خفيفة عند بداية الكلمة + اهتزاز مقطع.
- **بلا فجوات صمت بين الكلمات**: غلاف السعة داخل الكلام لا ينزل عن
  أرضية ~0.30 من الذروة (انخفاض مقطع/تضييق صامت، لا صمت)، والانتقال
  الطيفي بين المقاطع/الكلمات متدرج 30..50ms (تآلف نطقي coarticulation)
  لا قطع حاد. بدايات المقاطع داخل الكلمة لها انفجار ضجيج قصير منافس
  لبداية الكلمة (أضعف غالبًا لا دائمًا) حتى لا تكون الحدود تافهة.
- مدة الكلمة: أساس مقطعي × معدل جملة متغير (0.85..1.25) × اهتزاز
  لوغاريتمي σ=0.18 — ارتباط بالطول حقيقي لكن غير حتمي.
- نسخة «بفجوات» من نفس الكلمات/المدد مع صمت 70..130ms بين الكلمات
  (نوع عينة الجزر السابقة) لقياس عدم التراجع.
- ضجيج أرضية -38dB تقريبًا وصدى غرفة خفيف (نقرتان متأخرتان ضعيفتان).
ليست صوت راوٍ حقيقي ولا توقيت ASR؛ مرجعها بيان التوليد نفسه.

يولّد في مجلده: عينة-بلا-فجوات.wav + عينة-بفجوات.wav + مرجع-*.json
+ سكربت.txt. بذرة ثابتة؛ --seed و--suffix لعينة محتجزة (held-out).
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

SENTENCES = [
    "في تلك الليلة سمعت صوتا غريبا خلف الباب القديم",
    "اقتربت ببطء وقلبي يدق بسرعة لم أعهدها من قبل",
    "كان الممر مظلما تماما إلا من ضوء خافت بعيد",
    "ناديت باسم أخي مرتين فلم يجبني أحد أبدا",
    "ثم تحرك الظل الطويل قرب النافذة المكسورة ببطء شديد",
    "تراجعت خطوة واحدة واصطدم ظهري بالجدار البارد خلفي",
    "سمعت همسا خفيفا يردد اسمي من داخل الغرفة المغلقة",
    "حاولت فتح الباب فوجدته مقفلا من الداخل بإحكام",
    "وفجأة انطفأ الضوء كله وساد صمت ثقيل مخيف",
    "ركضت نحو الدرج وأنا أتعثر في الظلام الدامس",
    "خلفني كانت الخطوات تقترب أكثر فأكثر دون توقف",
    "وعندما وصلت إلى الشارع نظرت خلفي فلم أر شيئا",
    "لكن الصوت ما زال يعود كل ليلة في الموعد نفسه",
    "ومنذ ذلك اليوم لم أعد أنام والباب مفتوح أبدا",
]

# صوائت: (F1, F2, F3) تقريبية
VOWELS = [(730, 1090, 2440), (270, 2290, 3010), (300, 870, 2240),
          (570, 840, 2410), (530, 1840, 2480), (440, 1020, 2240)]


def _syllables(word, rng):
    n_letters = len([c for c in word if c.isalpha()])
    est = int(round(n_letters / 2.3 + rng.normal(0, 0.35)))
    return max(1, min(4, est))


def build_plan(seed):
    """خطة كلمات/مقاطع بمدد معلومة (بلا صوت بعد)."""
    rng = np.random.default_rng(seed)
    plan, t = [], 0.35                      # صمت قيادي
    for si, sent in enumerate(SENTENCES):
        rate = float(rng.uniform(0.85, 1.25))       # معدل الجملة
        words = sent.split()
        for wi, word in enumerate(words):
            ns = _syllables(word, rng)
            syl_durs = []
            for _ in range(ns):
                d = 0.185 * rate * float(np.exp(rng.normal(0, 0.16)))
                syl_durs.append(max(0.09, d))
            dur = sum(syl_durs)
            plan.append({"word": word, "sent": si, "start": t,
                         "end": t + dur, "syl_durs": syl_durs,
                         "rate": rate, "first_in_sent": wi == 0})
            t += dur
        t += float(rng.uniform(0.05, 0.11))  # وقفة جملة: انخفاض لا صمت
    return plan, t + 0.35


def synth(plan, total, seed, gaps=False):
    """تركيب صوتي؛ gaps=True يدخل صمتًا بين الكلمات ويزيح التوقيت."""
    rng = np.random.default_rng(seed + 777)
    # إعادة حساب التوقيت إن وُجدت فجوات
    words_ref, t = [], 0.35
    for p in plan:
        dur = p["end"] - p["start"]
        words_ref.append({**p, "start": round(t, 3),
                          "end": round(t + dur, 3)})
        t += dur
        if gaps:
            t += float(rng.uniform(0.07, 0.13))
    total = t + 0.35
    n = int(total * SR)
    out = np.zeros(n)
    hop = int(0.005 * SR)                    # 5ms
    # معاملات مقاطع: (زمن بداية، فورمانتات، F0 أساس، قوة بداية)
    segs = []
    for w in words_ref:
        st = w["start"]
        f0_sent = 118.0 - 14.0 * (w["sent"] % 5) / 4.0
        for k, sd in enumerate(w["syl_durs"]):
            vowel = VOWELS[int(rng.integers(0, len(VOWELS)))]
            f0 = f0_sent * float(np.exp(rng.normal(0, 0.03)))
            if k == 0:
                f0 *= float(rng.uniform(1.03, 1.09))   # إعادة ضبط كلمة
            onset = float(rng.uniform(0.55, 1.0)) if k == 0 \
                else float(rng.uniform(0.25, 0.8))
            segs.append({"t0": st, "t1": st + sd, "formants": vowel,
                         "f0": f0, "onset": onset, "word_start": k == 0})
            st += sd
    # تركيب بهوب 5ms: استيفاء فورمانت/F0 عبر انتقال 40ms عند الحدود
    gap_spans = [(a["end"], b["start"]) for a, b in
                 zip(words_ref, words_ref[1:]) if b["start"] > a["end"] + 0.01]
    phase = np.zeros(40)
    harm = np.arange(1, 41)
    seg_idx = 0
    noise = rng.normal(0, 1, n)
    # ضجيج بداية مرشح بسيط (متوسط متحرك = تمرير منخفض خشن)
    noise_lp = np.convolve(noise, np.ones(6) / 6, mode="same")
    for start in range(0, n, hop):
        tt = start / SR
        while seg_idx < len(segs) - 1 and tt >= segs[seg_idx]["t1"]:
            seg_idx += 1
        seg = segs[seg_idx]
        if tt < segs[0]["t0"] or tt >= segs[-1]["t1"]:
            continue
        # مزج مع المقطع التالي في آخر 40ms (تآلف نطقي)
        nxt = segs[min(seg_idx + 1, len(segs) - 1)]
        trans = 0.040
        mix = 0.0
        if nxt is not seg and seg["t1"] - tt < trans:
            mix = 0.5 * (1 - (seg["t1"] - tt) / trans)
        form = tuple((1 - mix) * a + mix * b
                     for a, b in zip(seg["formants"], nxt["formants"]))
        f0 = (1 - mix) * seg["f0"] + mix * nxt["f0"]
        # غلاف: أرضية 0.32 داخل الكلام، قمة وسط المقطع، انخفاض حدّ
        frac = (tt - seg["t0"]) / max(seg["t1"] - seg["t0"], 1e-6)
        env = 0.32 + 0.68 * math.sin(math.pi * min(max(frac, 0), 1)) ** 0.7
        if gaps and not (words_ref[0]["start"] <= tt < words_ref[-1]["end"]
                         and not any(a <= tt < b for a, b in gap_spans)):
            env = 0.0
        freqs = harm * f0
        amp = np.zeros_like(freqs, dtype=float)
        for f_c, bw, g in zip(form, (90, 140, 220), (1.0, 0.55, 0.3)):
            amp += g * np.exp(-0.5 * ((np.log(freqs / f_c)) /
                                      (bw / f_c)) ** 2)
        amp /= (1.0 + harm * 0.12)
        idx = np.arange(start, min(start + hop, n))
        phase_inc = 2 * np.pi * freqs / SR
        ph = phase[:, None] + phase_inc[:, None] * np.arange(len(idx))[None, :]
        tone = (amp[:, None] * np.sin(ph)).sum(axis=0)
        phase = (phase + phase_inc * len(idx)) % (2 * np.pi)
        tone /= max(np.abs(tone).max(), 1e-9)
        # انفجار بداية مقطع/كلمة: ضجيج 30ms متناقص
        burst = np.zeros(len(idx))
        age = tt - seg["t0"]
        if age < 0.03:
            burst = noise_lp[idx] * seg["onset"] * 0.5 * (1 - age / 0.03)
        out[idx] += env * (0.85 * tone + burst)
    # صدى غرفة خفيف + ضجيج أرضية
    for delay_ms, g in ((47, 0.10), (89, 0.05)):
        d = int(delay_ms * SR / 1000)
        out[d:] += g * out[:-d]
    out += rng.normal(0, 0.004, n)
    peak = np.abs(out).max()
    if peak > 0:
        out *= 0.72 / peak
    return out.astype(np.float32), words_ref, total


def write_wav(path, samples):
    import wave
    pcm = np.clip(samples * 32767, -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261220)
    ap.add_argument("--suffix", default="")
    a = ap.parse_args()
    plan, total = build_plan(a.seed)
    script = "\n".join(SENTENCES)
    for gaps, name in ((False, "بلا-فجوات"), (True, "بفجوات")):
        samples, ref, tot = synth(plan, total, a.seed, gaps=gaps)
        base = f"عينة-{name}{a.suffix}"
        write_wav(os.path.join(HERE, base + ".wav"), samples)
        # فحص صريح: أطول صمت داخل امتداد الكلام (عتبة -45dB من الذروة)
        thr = 0.72 * 10 ** (-45 / 20)
        inside = samples[int(ref[0]["start"] * SR):int(ref[-1]["end"] * SR)]
        quiet = np.abs(inside) < thr
        longest = cur = 0
        for q in quiet:
            cur = cur + 1 if q else 0
            longest = max(longest, cur)
        meta = {"kind": name, "seed": a.seed, "duration_s": round(tot, 3),
                "words": len(ref),
                "longest_quiet_inside_speech_ms": round(longest / SR * 1000, 1),
                "note": "مركّب فورمانت موثق، لا TTS ولا راوٍ حقيقي؛ "
                        "المرجع بيان التوليد"}
        with open(os.path.join(HERE, f"مرجع-{name}{a.suffix}.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"meta": meta,
                       "words": [{"word": w["word"], "start": w["start"],
                                  "end": w["end"], "sent": w["sent"]}
                                 for w in ref]}, f,
                      ensure_ascii=False, indent=1)
        print(base, meta)
    with open(os.path.join(HERE, f"سكربت{a.suffix}.txt"), "w",
              encoding="utf-8") as f:
        f.write(script + "\n")


if __name__ == "__main__":
    main()
