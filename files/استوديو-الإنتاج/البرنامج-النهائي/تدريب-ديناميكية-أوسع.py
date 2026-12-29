#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تدريب-ديناميكية-أوسع.py — تدريب ديناميكية حادة أوسع (مسار ج):
حالات أصعب وأوسع من تدريب-ديناميكية-حادة.py (v4) على خام مركّب
مولّد ببذور جديدة لم تُستخدم قبلًا:
  همس أخف (-26/-27dB بدل -20/-18)، صراخ مقصوص + ضحك + بكاء
  (أحداث غير كلامية في الوقفات)، موسيقى أعلى (-18/-16dB بدل
  -27/-24) بإيقاع وأربيجو متحرك لا باد ثابت فقط، تصحيح اسم
  ورقم مركّب وتاريخ (إدخال كلمة + اعتراض قصير بين المحاولتين)،
  تداخل صوتين (صوت ثانٍ فوق نصف جملة)، وصدى منفصل
  (نقرتان 170/340ms) على الخام كله.

قبل = v4 القائم كما هو (تدريب-ديناميكية-حادة.py)، بعد = v5 هنا
بقواعد عامة فقط. اقتراحات فقط دائمًا: auto_delete=False و
auto_apply=False، لا B-roll، لا حذف آلي، اعتماد بشري صريح.
لا يعدّل هذا الملف برنامج.py ولا حالة البناء؛ الدمج قرار المنسق.

واجهة:
  build_wider(plan_name, seed) / evaluate_plan(plan_name, seed)
  speech_islands_v5(samples) / propose_silence_cuts_v5(samples)
  align_wider(script, samples) / detect_corrections_v5(sentences)
  dynamics_proposals_v5(samples, islands) / run_tests()
  make_sample(outdir)
CLI: اختبار | عينة <مجلد> | قياس [dev|heldout]
حدود: كل شيء مركّب (فورمانت/ضحك/بكاء/موسيقى مولّدة) لا راوٍ
بشري؛ الأرقام دليل اتجاه. لا سماع بشري ولا فحص هاتف، غير جاهز
لاعتماد نشر.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["build_wider", "evaluate_plan", "speech_islands_v5",
           "propose_silence_cuts_v5", "align_wider",
           "detect_corrections_v5", "dynamics_proposals_v5",
           "run_tests", "make_sample", "PLANS"]


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _v4():
    return _load("wider_v4", "تدريب-ديناميكية-حادة.py")


def _realistic():
    return _load("wider_realistic", "محاذاة-راوي-واقعي.py")


def _harder():
    return _load("wider_harder", "تدريب-واقعي-أصعب.py")


# =====================================================================
# 1) خام مركّب موسوم أوسع ببذور جديدة
# =====================================================================
# (نص، نوع، وقفة بعد) — ضحك/بكاء أحداث في وقفات لا نص لها،
# والتداخل صوت ثانٍ فوق جملة overlap_main، والصدى على الكل.
PLAN_DEV = [
    ("قال أبو راشد إن الصوت بدأ بعد نص الليل بشوي", "normal", 3.2),
    ("لا تلتفت وراك مهما سمعت صوتك", "whisper", 3.4),
    ("اطلع من الغرفة الحين بسرعة", "shout", 1.3),
    ("ناديت ماجد عند باب المخزن ثلاث مرات", "name_first", 0.7),
    ("ناديت طلال عند باب المخزن ثلاث مرات", "name_corr", 1.0),
    ("كان عمره خمسة وعشرين سنة ذيك الليلة", "num_first", 0.7),
    ("كان عمره ستة وعشرين سنة ذيك الليلة", "num_corr", 1.0),
    ("صارت الحادثة في عام ألفين وعشرين بالضبط", "date_first", 0.55),
    ("لا لحظة غلطت في السنة", "interjection", 0.5),
    ("صارت الحادثة في عام ألفين وواحد وعشرين بالضبط",
     "date_corr", 2.8),
    ("وكنت أمشي في الحوش وأسمع خطوات ثانية تمشي معي",
     "overlap_main", 1.6),
    ("وظليت واقف عند باب المخزن وأنا أسمع صوت حديد يتحرك "
     "داخل الظلام خطوة خطوة ويقرب مني أكثر مع كل نفس أخذه "
     "لين صار الصوت عند الباب نفسه وما عاد بيني وبينه إلا "
     "خشب رقيق يهتز", "long", 1.0),
    ("رجعت للبيت وما نمت ذيك الليلة", "normal", 0.0),
]
PLAN_HELDOUT = [
    ("حكت أم سعد إن الباب انفتح وحده آخر الليل", "normal", 3.0),
    ("الصوت يعرف اسمك لا ترد عليه", "whisper", 3.2),
    ("سكّر الباب واجلس مكانك الحين", "shout", 1.2),
    ("سألت بدر عن السلم اللي فوق السطح", "name_first", 0.8),
    ("سألت سعد عن السلم اللي فوق السطح", "name_corr", 1.1),
    ("سمعنا الطرق سبعة وثلاثين مرة على الجدار", "num_first", 0.8),
    ("سمعنا الطرق ثمانية وثلاثين مرة على الجدار", "num_corr", 1.1),
    ("بدأت القصة ليلة الجمعة في شهر مارس الماضي", "date_first", 0.6),
    ("لا أقصد شهر أبريل", "interjection", 0.55),
    ("بدأت القصة ليلة الجمعة في شهر أبريل الماضي",
     "date_corr", 2.6),
    ("وبعدها صرت أسمع صوت ثاني يردد كلامي وراي",
     "overlap_main", 1.5),
    ("ومشيت على الدرج درجة درجة وأنا أعد الخطوات اللي وراي "
     "وأحاول ما ألتفت لين وصلت آخر درجة وسمعت الباب تحت "
     "ينفتح ببطء كأن أحد توه دخل البيت", "long", 1.0),
    ("طلعنا الصبح وما رجعنا أبدا", "normal", 0.0),
]
PLANS = {"dev": PLAN_DEV, "heldout": PLAN_HELDOUT}
# بذور جديدة لم ترد في أي جولة سابقة (السابق: 20261224/20270112)
SEEDS = {"dev": 20270131, "heldout": 20270214}
LAYER = {
    "dev": {"whisper_db": -26.0, "shout_db": 14.0, "music_db": -18.0,
            "laugh_db": 7.0, "cry_db": -2.0, "overlap_db": -5.0,
            "room_db": -32.0, "echo": [(0.170, -13.0), (0.340, -19.0)],
            "chords": [(110.0, 164.8, 261.6), (98.0, 146.8, 246.9),
                       (87.3, 130.8, 220.0), (130.8, 196.0, 329.6)]},
    "heldout": {"whisper_db": -27.0, "shout_db": 12.0,
                "music_db": -16.0, "laugh_db": 6.0, "cry_db": -3.0,
                "overlap_db": -6.0, "room_db": -31.0,
                "echo": [(0.190, -12.0), (0.380, -18.0)],
                "chords": [(130.8, 196.0, 329.6), (110.0, 164.8, 261.6),
                           (146.8, 220.0, 293.7), (98.0, 146.8, 246.9)]},
}


def _harmonic_stack(n, f0_track, formants, rng):
    """مكدس توافقيات بفورمانت وتردد أساسي متغير (ضحك/بكاء)."""
    harm = np.arange(1, 31)
    phase = np.zeros(len(harm))
    out = np.zeros(n)
    hop = 80
    for s in range(0, n, hop):
        idx = np.arange(s, min(s + hop, n))
        f0 = float(f0_track[min(s, n - 1)])
        freqs = harm * f0
        amp = np.zeros(len(harm))
        for f_c, bw, g in zip(formants, (110, 180, 280),
                              (1.0, 0.55, 0.3)):
            amp += g * np.exp(-0.5 * (np.log(freqs / f_c)
                                      / (bw / f_c)) ** 2)
        amp /= (1.0 + harm * 0.10)
        inc = 2 * np.pi * freqs / SR
        ph = phase[:, None] + inc[:, None] * np.arange(len(idx))[None, :]
        out[idx] = (amp[:, None] * np.sin(ph)).sum(axis=0)
        phase = (phase + inc * len(idx)) % (2 * np.pi)
    peak = np.abs(out).max() or 1.0
    return out / peak


def _synth_laugh(rng, dur=1.35):
    """ضحك: دفعات مصوّتة قصيرة بتعديل سعة ~5.5Hz وf0 هابط."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = 210.0 - 60.0 * (t / dur) + 12.0 * np.sin(2 * np.pi * 5.5 * t)
    sig = _harmonic_stack(n, f0, (730, 1090, 2440), rng)
    bursts = np.clip(np.sin(2 * np.pi * 5.5 * t - 0.6), 0, None) ** 1.4
    env = bursts * np.minimum(1.0, np.minimum(t / 0.06,
                                              (dur - t) / 0.15 + 0.001))
    noise = rng.normal(0, 1, n)
    noise = np.convolve(noise, np.ones(4) / 4, mode="same")
    return (sig * env + 0.18 * noise * bursts * env)


def _synth_cry(rng, dur=1.7):
    """بكاء: f0 عالٍ منزلق مع اهتزاز وشهقات بتعديل ~2.8Hz."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = (330.0 - 130.0 * (t / dur)
          + 18.0 * np.sin(2 * np.pi * 5.0 * t))
    sig = _harmonic_stack(n, f0, (530, 1840, 2480), rng)
    sob = 0.45 + 0.55 * np.clip(np.sin(2 * np.pi * 2.8 * t), 0, None)
    env = sob * np.minimum(1.0, np.minimum(t / 0.12,
                                           (dur - t) / 0.25 + 0.001))
    return sig * env


def _music_track(n, layer, rng):
    """موسيقى أعلى وأصعب: باد أكوردات 2ث + نبض إيقاع + أربيجو
    نغمات منقورة متحركة (لا ثابتة، فكبت النغمي وحده لا يكفي)."""
    t = np.arange(n) / SR
    music = np.zeros(n)
    chords = layer["chords"]
    for i in range(int(n / SR // 2) + 1):
        ch = chords[i % len(chords)]
        a, b = int(i * 2 * SR), min(n, int((i + 1) * 2 * SR))
        if a >= n:
            break
        tt = t[a:b]
        env = np.minimum(1.0, np.minimum((tt - tt[0]) / 0.35,
                                         (tt[-1] - tt) / 0.35 + 0.001))
        music[a:b] += sum(np.sin(2 * np.pi * f * tt)
                          + 0.4 * np.sin(4 * np.pi * f * tt)
                          for f in ch) * env * 0.55
        # أربيجو: نغمة منقورة كل 0.5ث تدور على نغمات الأكورد ×2
        for k in range(4):
            f = ch[k % len(ch)] * 2.0
            s0 = a + int(k * 0.5 * SR)
            m = min(int(0.45 * SR), n - s0)
            if m <= 0:
                continue
            tt2 = np.arange(m) / SR
            music[s0:s0 + m] += (np.sin(2 * np.pi * f * tt2)
                                 + 0.3 * np.sin(4 * np.pi * f * tt2)) \
                * np.exp(-tt2 / 0.16) * 0.8
    # نبض إيقاع منخفض كل 0.5ث
    for s0 in range(0, n, int(0.5 * SR)):
        m = min(int(0.18 * SR), n - s0)
        tt2 = np.arange(m) / SR
        music[s0:s0 + m] += np.sin(2 * np.pi * 55.0 * tt2) \
            * np.exp(-tt2 / 0.06) * 1.1
    music /= (np.sqrt(np.mean(music ** 2)) + 1e-12)
    return music


def build_wider(plan_name="dev", seed=None):
    """يبني الخام الموسوم الأوسع + أحداثه؛ كل شيء للقياس."""
    real = _realistic()
    seed = SEEDS[plan_name] if seed is None else seed
    plan, layer = PLANS[plan_name], LAYER[plan_name]
    words, utts, total = real._build_hard_words(
        seed, lead=1.4, plan=plan, word_gap=(0.0, 0.012))
    clean = real.synth_formant(words, total, seed)
    rng = np.random.default_rng(seed + 9917)
    y = clean.copy()
    events = []
    for u in utts:
        a, b = int(u["start"] * SR), int(u["end"] * SR)
        seg = y[a:b].copy()
        if u["kind"] == "whisper":
            env = np.convolve(np.abs(seg), np.ones(800) / 800,
                              mode="same")
            env /= (env.max() + 1e-9)
            noise = real._band_noise(len(seg), rng, 400, 4000)
            rms = np.sqrt(np.mean(seg ** 2) + 1e-12)
            seg = (0.25 * seg + 0.75 * noise * env * rms * 2.2) \
                * 10 ** (layer["whisper_db"] / 20)
            events.append({"type": "whisper", "start": u["start"],
                           "end": u["end"],
                           "rel_db": layer["whisper_db"]})
        elif u["kind"] == "shout":
            seg = np.clip(seg * 10 ** (layer["shout_db"] / 20),
                          -0.98, 0.98)
            events.append({"type": "shout_clipped", "start": u["start"],
                           "end": u["end"],
                           "rel_db": layer["shout_db"],
                           "clip_ratio": round(float(np.mean(
                               np.abs(seg) >= 0.979)), 4)})
        y[a:b] = seg
    normal_mask = np.zeros(len(y), bool)
    for u in utts:
        if u["kind"] in ("normal", "long", "overlap_main"):
            normal_mask[int(u["start"] * SR):int(u["end"] * SR)] = True
    ref_rms = float(np.sqrt(np.mean(y[normal_mask] ** 2))) or 0.1

    def place(sig, start_s, rel_db, etype):
        sig = sig / (np.sqrt(np.mean(sig ** 2)) + 1e-12) \
            * ref_rms * 10 ** (rel_db / 20)
        real._add_event(y, sig, start_s)
        events.append({"type": etype, "start": round(start_s, 3),
                       "end": round(start_s + len(sig) / SR, 3),
                       "rel_db": rel_db})

    # ضحك في وقفة الجملة الأولى، بكاء في وقفة الهمس
    place(_synth_laugh(rng), utts[0]["end"] + 0.7,
          layer["laugh_db"], "laugh")
    place(_synth_cry(rng), utts[1]["end"] + 0.8,
          layer["cry_db"], "cry")
    # تداخل صوتين: صوت ثانٍ (نص مختلف، طبقة أعلى) فوق النصف
    # الثاني من جملة overlap_main وحتى بعد نهايتها بقليل
    main = next(u for u in utts if u["kind"] == "overlap_main")
    o_words, _o_utts, o_total = real._build_hard_words(
        seed + 5150, lead=0.0,
        plan=[("انتظر اسمع الصوت جاي من عندك", "normal", 0.0)],
        word_gap=(0.0, 0.01))
    o_clean = real.synth_formant(o_words, o_total, seed + 5150)
    # رفع طبقة الصوت الثاني بإعادة عيّنة ثم قص/حشو لنفس الطول
    up = np.interp(np.arange(len(o_clean)) * 1.32,
                   np.arange(len(o_clean)), o_clean,
                   left=0.0, right=0.0)
    o_start = main["start"] + 0.45 * (main["end"] - main["start"])
    place(up, o_start, layer["overlap_db"], "overlap_voice")
    # موسيقى أعلى طوال الخام
    music = _music_track(len(y), layer, rng) \
        * ref_rms * 10 ** (layer["music_db"] / 20)
    events.append({"type": "background_music", "start": 0.0,
                   "end": round(total, 3),
                   "rel_db": layer["music_db"],
                   "note": "باد+إيقاع+أربيجو متحرك"})
    y = y + music + real._pink_room_noise(len(y), rng) \
        * ref_rms * 10 ** (layer["room_db"] / 20)
    # صدى منفصل على الكل (غرفة صدى): نقرتان متناقصتان
    dry = y.copy()
    for delay, gdb in layer["echo"]:
        d = int(delay * SR)
        y[d:] += dry[:-d] * 10 ** (gdb / 20)
    events.append({"type": "echo", "start": 0.0,
                   "end": round(total, 3),
                   "taps": [{"delay_s": d, "gain_db": g}
                            for d, g in layer["echo"]]})
    peak = np.abs(y).max()
    if peak > 0.99:
        y *= 0.99 / peak
    return {"plan": plan_name, "seed": seed, "words_ref": words,
            "utterances": utts, "duration": total, "clean": clean,
            "raw": y.astype(np.float64), "events": events,
            "layer": {k: v for k, v in layer.items()
                      if k not in ("chords", "echo")},
            "echo_taps": layer["echo"],
            "ref_rms_db": round(20 * math.log10(ref_rms + 1e-12), 2)}


# =====================================================================
# قياس قبل/بعد على نفس الخام الموسوم
# =====================================================================
def _coverage(islands, a, b):
    dur = max(b - a, 1e-9)
    return round(sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
                     for z in islands) / dur, 3)


def _false_island_seconds(islands, utts, events):
    """ثواني جزر خارج الكلام والأحداث غير الكلامية المعلنة."""
    spans = [(u["start"], u["end"]) for u in utts] + \
        [(e["start"], e["end"]) for e in events
         if e["type"] in ("laugh", "cry", "overlap_voice")]
    total = 0.0
    for z in islands:
        inside = sum(max(0.0, min(z["end"], b) - max(z["start"], a))
                     for a, b in spans)
        total += max(0.0, (z["end"] - z["start"]) - inside)
    return round(total, 3)


def _speech_eaten(spans, utts):
    return round(sum(max(0.0, min(p["proposed_cut"]["end"], u["end"])
                         - max(p["proposed_cut"]["start"], u["start"]))
                     for p in spans for u in utts), 3)


def _event_flagged(flags, ev, kinds=None):
    """هل غطّى علم/جزيرة مصنفة >=40% من الحدث؟"""
    for f in flags:
        if kinds and f.get("kind") not in kinds \
                and f.get("type") not in kinds:
            continue
        ov = max(0.0, min(ev["end"], f["end"])
                 - max(ev["start"], f["start"]))
        if ov >= 0.4 * (ev["end"] - ev["start"]):
            return True
    return False


def _retake_metrics(det, utts):
    expected = {u["index"] for u in utts
                if u["kind"] in ("name_first", "num_first",
                                 "date_first")}
    proposed = {p["first_index"] for p in det["proposals"]
                if p.get("action") == "propose_cut"
                and p.get("first_index") != p.get("second_index")}
    corr_flags = sum(1 for f in det.get("review_flags", [])
                     if f.get("type") == "correction_review")
    kinds = sorted({(p.get("correction_flag") or {})
                    .get("correction", {}).get("kind", "?")
                    for p in det["proposals"]
                    if p.get("correction_flag")})
    return {"expected": sorted(expected), "proposed": sorted(proposed),
            "tp": len(expected & proposed),
            "fp": len(proposed - expected),
            "fn": len(expected - proposed),
            "correction_flags": corr_flags, "kinds": kinds}


def evaluate_plan(plan_name="dev", seed=None):
    """قبل = v4 القائم، بعد = v5 هنا، على نفس الخام الموسوم."""
    real, v4 = _realistic(), _v4()
    data = build_wider(plan_name, seed)
    utts, ref, raw = data["utterances"], data["words_ref"], data["raw"]
    events = data["events"]
    script = "\n".join(u["text"] for u in utts)
    sents = [{"start": u["start"], "end": u["end"], "text": u["text"]}
             for u in utts]
    # ---- قبل: v4 كما هو ----
    isl_b, bur_b, _m_b = v4.speech_islands_v4(raw)
    sil_b, _ = v4.propose_silence_cuts_v4(raw)
    words_b, _am_b = v4.align_extreme(script, raw)
    det_b = v4.detect_corrections_v4(sents)
    dyn_b = v4.dynamics_proposals(raw, isl_b)
    # ---- بعد: v5 ----
    isl_a, bur_a, meta_a = speech_islands_v5(raw)
    meta_a = {k: v for k, v in meta_a.items() if k != "_clean"}
    sil_a, _sm_a = propose_silence_cuts_v5(raw)
    words_a, am_a = align_wider(script, raw)
    det_a = detect_corrections_v5(sents)
    dyn_a = dynamics_proposals_v5(raw, isl_a)
    whisper = next(u for u in utts if u["kind"] == "whisper")
    ev = {e["type"]: e for e in events}
    flags_b = isl_b + bur_b
    flags_a = isl_a + bur_a + meta_a.get("review_flags", [])
    nonverbal = {}
    for kind in ("laugh", "cry", "overlap_voice"):
        e = ev[kind]
        nonverbal[kind] = {
            "before_flagged": _event_flagged(
                flags_b, e, kinds=(kind, "nonverbal_review",
                                   "overlap_review")),
            "after_flagged": _event_flagged(
                flags_a, e, kinds=(kind, "nonverbal_review",
                                   "overlap_review")),
            "before_island_coverage": _coverage(isl_b, e["start"],
                                                e["end"]),
            "after_island_coverage": _coverage(isl_a, e["start"],
                                               e["end"])}
    return {
        "plan": plan_name, "seed": data["seed"],
        "duration_s": round(data["duration"], 2),
        "layer": data["layer"], "echo_taps": data["echo_taps"],
        "events": events,
        "whisper_coverage_before": _coverage(isl_b, whisper["start"],
                                             whisper["end"]),
        "whisper_coverage_after": _coverage(isl_a, whisper["start"],
                                            whisper["end"]),
        "false_island_s_before": _false_island_seconds(isl_b, utts,
                                                       events),
        "false_island_s_after": _false_island_seconds(isl_a, utts,
                                                      events),
        "silence_before": {"proposals": len(sil_b),
                           "speech_eaten_s": _speech_eaten(sil_b, utts)},
        "silence_after": {"proposals": len(sil_a),
                          "speech_eaten_s": _speech_eaten(sil_a, utts)},
        "alignment_before": real.timing_metrics(words_b, ref),
        "alignment_after": real.timing_metrics(words_a, ref),
        "retakes_before": _retake_metrics(det_b, utts),
        "retakes_after": _retake_metrics(det_a, utts),
        "nonverbal": nonverbal,
        "dynamics_before": {"range_db": dyn_b["range_before_db"],
                            "proposals": len(dyn_b["proposals"])},
        "dynamics_after": {"range_before_db": dyn_a["range_before_db"],
                           "range_after_simulated_db":
                               dyn_a["range_after_db"],
                           "proposals": dyn_a["proposals"]},
        "islands_before": isl_b, "islands_after": isl_a,
        "bursts_after": bur_a, "vad_meta_after": meta_a,
        "auto_delete_any": any(
            p.get("auto_delete") for p in
            det_a["proposals"] + sil_a + dyn_a["proposals"]),
        "auto_apply_any": any(p.get("auto_apply")
                              for p in dyn_a["proposals"]),
        "_data": data,
        "_new": {"det": det_a, "silence": sil_a, "words": words_a,
                 "align_meta": am_a}}


# =====================================================================
# 2) v5: إلغاء صدى تحليلي + جزر أوسع (همس أخف/موسيقى أعلى/غير كلامي)
# =====================================================================
def estimate_echo(samples, sr=SR):
    """يقدّر صدى منفصلًا من ذروة سيبسترم (quefrency 80-550ms).

    الكلام/الموسيقى دوريتها <12.5ms أو إيقاعها أطول، فذروة
    سيبسترم بارزة عند تأخر ثابت = انعكاس غرفة. الإلغاء طرح
    نسخة مؤخرة بكسب مربعات صغرى، لإشارة التحليل فقط لا للنشر.
    بلا ذروة بارزة لا يُلمس شيء (حارس ضد إفساد خام نظيف)."""
    x = np.asarray(samples, dtype=np.float64)
    if len(x) < 32768:
        return x.copy(), []
    nfft = 16384
    ceps = []
    for s in range(0, len(x) - nfft, 8000):
        fr = x[s:s + nfft] * np.hanning(nfft)
        ceps.append(np.fft.irfft(
            np.log(np.abs(np.fft.rfft(fr)) + 1e-6)))
    cep = np.median(np.array(ceps), axis=0)
    q = np.arange(len(cep)) / sr
    band = (q >= 0.08) & (q <= 0.55)
    d1 = int(np.argmax(np.where(band, cep, -9.0)))
    prominence = float(cep[d1] - np.median(cep[band]))
    if prominence < 0.02:
        return x.copy(), [{"applied": False,
                           "prominence": round(prominence, 4)}]
    taps, y = [], x.copy()
    for d in (d1, 2 * d1):
        if d >= len(y):
            break
        g = float(np.dot(y[d:], y[:-d])
                  / max(np.dot(y[:-d], y[:-d]), 1e-12))
        g = max(0.0, min(g, 0.45))
        if g < 0.03:
            continue
        taps.append({"delay_s": round(d / sr, 3), "gain": round(g, 3),
                     "cepstrum": round(float(cep[d]), 4),
                     "applied": True,
                     "note": "إلغاء صدى لإشارة التحليل فقط"})
        z = y.copy()
        z[d:] -= g * y[:-d]
        y = z
    return y, taps


def _pitch_track(x, sr=SR):
    """f0 ودورية بإطارات 20ms (ارتباط ذاتي 80-400Hz)."""
    hop, win = int(0.02 * sr), int(0.04 * sr)
    out = []
    for s in range(0, max(1, len(x) - win), hop):
        fr = x[s:s + win] * np.hanning(win)
        ac = np.fft.irfft(np.abs(np.fft.rfft(fr, n=2048)) ** 2,
                          n=2048)[:win]
        ac = ac / (ac[0] + 1e-12)
        lo, hi = int(sr / 400), int(sr / 80)
        seg = ac[lo:hi]
        k = int(np.argmax(seg))
        out.append((sr / (lo + k), float(seg[k])))
    return np.array(out) if out else np.zeros((0, 2))


def _clip_plateau90(seg):
    """هضبة قصّ عند >=90% من ذروة الجزيرة (أحسّ من 95% بعد
    خلط موسيقى/صدى وتطبيع: صراخ مقصوص ~0.007-0.015 مقابل
    كلام عادي <=0.0007 مقاسًا على خطط موسومة)."""
    if not len(seg):
        return 0.0
    peak = float(np.abs(seg).max())
    if peak < 0.15:
        return 0.0
    return float(np.mean(np.abs(seg) >= 0.90 * peak))


def _runs_of(mask):
    runs, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j + 1 < len(mask) and mask[j + 1]:
                j += 1
            runs.append([i, j])
            i = j + 1
        else:
            i += 1
    return runs


def speech_islands_v5(samples, sr=SR):
    """جزر v5 مصنفة normal/whisper/shout/laugh/cry + أعلام مراجعة.

    فوق v4 بقواعد عامة:
    أ) إلغاء صدى تحليلي قبل كل شيء (ذيل الصدى كان يمدّ الجزر
       ~0.4ث في الوقفات ويلحم الضحك بالجملة).
    ب) حارس موسيقى نغمية: إطار مصوّت تسطّحه <0.004 وليس عاليًا
       (db < ref-14) = بقايا باد/أربيجو لا كلام (كلام p10
       تسطّحه ~0.0065 وبقايا موسيقى وسيطها ~0.001 مقاسًا)؛
       البكاء العالي الدوري يمر بشرط العلو.
    ج) إنقاذ همس أخف: بصمة عريضة الطيف ملساء (تسطّح>=0.04
       ودورية<=0.55 في >=50% من نافذة 0.3ث) بعتبة طاقة أرضية
       +0.5dB فقط، وتوسيع هستيريسيس على البصمة نفسها، فالهمس
       -26/-27dB تحت موسيقى -18/-16dB يُلتقط من تسطّحه لا
       من طاقته. الاستدامة والتعديل المقطعي يميزانه عن نَفَس.
    د) قصّ حواف الجزر إلى نواة فوق p60-15dB (ذيل صدى/موسيقى).
    هـ) تصنيف غير كلامي: بكاء = f0 وسيط>=165 ودورية>=0.62
       وتسطّح<=0.012 مستدام؛ ضحك = دورة سعة منخفضة (duty
       <=0.62) وقمم مغلف>=4 وf0>=140. تصنيف لعلم مراجعة
       وحماية من قص الصمت، لا حذف: المحاذاة تستطيع إسناده
       عند الحاجة بعقوبة تخطٍّ منخفضة.
    و) علم تداخل صوتين: نافذة 0.6ث داخل جزيرة عادية (بعد
       0.4ث من بدايتها) وسيط تسطّحها>=0.033 (صوتان يفلطحان
       الطيف؛ كلام وحده <=~0.032 مقاسًا) = overlap_review.
    """
    v4, hard = _v4(), _harder()
    x = np.asarray(samples, dtype=np.float64)
    y, echo_taps = estimate_echo(x, sr)
    clean, smeta = v4.suppress_stationary_tonal(y, sr)
    f = hard._frame_features(clean, sr)
    db, per, flat, hop = f["db"], f["periodicity"], f["flatness"], \
        f["hop_s"]
    if len(db) == 0:
        return [], [], {"error": "صوت قصير جدًا", "suppress": smeta}
    floor = float(np.percentile(db, 10))
    ref = float(np.percentile(db, 90))
    thr = max(floor + 6.0, ref - 26.0)
    voiced = ((per >= 0.30) & (flat <= 0.09)) \
        | ((per >= 0.25) & (flat <= 0.12) & (db >= thr + 3.0))
    tonal_guard = (flat >= 0.004) | (db >= ref - 14.0)
    speech = ((db >= thr) & voiced & tonal_guard) \
        | ((db >= thr - 1.5) & (per >= 0.55) & (flat <= 0.6)
           & tonal_guard)
    s = speech.copy()
    for i in range(1, len(s) - 1):
        if s[i - 1] and s[i + 1]:
            s[i] = True
    merged = []
    for r in _runs_of(s):
        a, b = r[0] * hop, (r[1] + 1) * hop
        if merged and a - merged[-1][1] < 0.40:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    total = len(x) / sr
    islands, bursts = [], []
    for k, (a, b) in enumerate(merged):
        gap_l = a - (merged[k - 1][1] if k else 0.0)
        gap_r = (merged[k + 1][0] if k + 1 < len(merged)
                 else total) - b
        if b - a < 0.12 or (b - a < 0.35 and gap_l > 0.6
                            and gap_r > 0.6):
            bursts.append({"start": round(a, 3), "end": round(b, 3),
                           "type": "pause_burst_review",
                           "action": "propose_review",
                           "auto_delete": False,
                           "needs_human_approval": True,
                           "note": "دفقة قصيرة معزولة: مراجعة لا قص"})
        else:
            islands.append({"start": round(a, 3), "end": round(b, 3)})
    # إنقاذ همس أخف ببصمة عريضة ملساء + هستيريسيس
    score = ((flat >= 0.04) & (per <= 0.55)).astype(float)
    smm = np.convolve(score, np.ones(15) / 15, mode="same")
    dbsm = np.convolve(db, np.ones(15) / 15, mode="same")
    core = (smm >= 0.5) & (dbsm >= floor + 0.5)
    inside = np.zeros(len(db), bool)
    for isl in islands:
        inside[int(isl["start"] / hop):int(isl["end"] / hop) + 1] = True
    cand_runs = []
    for r in _runs_of(core & ~inside):
        if cand_runs and (r[0] - cand_runs[-1][1]) * hop < 0.45:
            cand_runs[-1][1] = r[1]
        else:
            cand_runs.append(list(r))
    whisper_islands, rejected = [], []
    for a_i, b_i in cand_runs:
        lo = a_i
        while lo > 0 and smm[lo - 1] >= 0.35 and not inside[lo - 1] \
                and (a_i - lo) * hop < 1.2:
            lo -= 1
        hi = b_i
        while hi < len(db) - 1 and smm[hi + 1] >= 0.35 \
                and not inside[hi + 1] and (hi - b_i) * hop < 1.2:
            hi += 1
        a, b = lo * hop, (hi + 1) * hop
        seg_db = db[lo:hi + 1]
        peaks = v4._envelope_peaks(seg_db, hop)
        mod = v4._modulation_ratio(seg_db, hop)
        info = {"start": round(a, 3), "end": round(b, 3),
                "envelope_peaks": peaks,
                "modulation_ratio": round(mod, 3)}
        if b - a >= 0.70 and (peaks >= 3 or mod >= 0.30):
            whisper_islands.append(
                {**info, "kind": "whisper",
                 "protected_from_silence_cut": True})
        elif b - a >= 0.15:
            rejected.append(
                {**info, "type": "breath_or_noise_review",
                 "action": "propose_review", "auto_delete": False,
                 "needs_human_approval": True,
                 "note": "عريض قصير/بلا تعديل مقطعي: نَفَس محتمل"})
    all_isl = sorted(islands + whisper_islands,
                     key=lambda z: z["start"])
    fused = []
    for isl in all_isl:
        if fused and isl["start"] - fused[-1]["end"] < 0.25:
            fused[-1]["end"] = max(fused[-1]["end"], isl["end"])
            if isl.get("kind") == "whisper":
                fused[-1]["kind"] = "whisper"
                fused[-1]["protected_from_silence_cut"] = True
        else:
            fused.append(dict(isl))
    # قصّ حواف إلى نواة (ذيل صدى/موسيقى أخفت من p60 بـ15dB)
    for isl in fused:
        if isl.get("kind") == "whisper":
            continue
        i0, i1 = int(isl["start"] / hop), int(isl["end"] / hop)
        seg_db = db[i0:i1]
        if len(seg_db) < 10:
            continue
        core_idx = np.flatnonzero(
            seg_db >= max(thr + 2.5, np.percentile(seg_db, 60) - 15.0))
        if len(core_idx) and (core_idx[-1] - core_idx[0]) * hop \
                >= 0.5 * (isl["end"] - isl["start"]):
            isl["start"] = round(max(isl["start"],
                                     isl["start"] + core_idx[0] * hop
                                     - 0.04), 3)
            isl["end"] = round(min(isl["end"],
                                   (i0 + core_idx[-1] + 1) * hop
                                   + 0.04), 3)
            isl["edge_trimmed_to_core"] = True
    # تصنيف مستوى/قصّ/غير كلامي + علم تداخل
    pt = _pitch_track(y, sr)
    stats = []
    for isl in fused:
        seg = x[int(isl["start"] * sr):int(isl["end"] * sr)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        stats.append((rms, _clip_plateau90(seg)))
    med_rms = (float(np.median([s_[0] for s_ in stats]))
               if stats else 1e-9) or 1e-9
    review_flags = []
    for isl, (rms, clip) in zip(fused, stats):
        rel = 20 * math.log10(max(rms, 1e-12) / med_rms)
        isl["rms_db_rel_median"] = round(rel, 2)
        isl["clip_plateau90"] = round(clip, 4)
        i0, i1 = int(isl["start"] / hop), int(isl["end"] / hop)
        seg_db, seg_per, seg_flat = db[i0:i1], per[i0:i1], flat[i0:i1]
        pseg = pt[i0:i1]
        strong = pseg[pseg[:, 1] >= 0.35] if len(pseg) else pseg
        f0med = float(np.median(strong[:, 0])) if len(strong) else 0.0
        duty = float(np.mean(seg_db >= np.percentile(seg_db, 90) - 12)) \
            if len(seg_db) else 1.0
        isl["f0_median"] = round(f0med)
        isl["duty"] = round(duty, 2)
        isl["per_median"] = round(float(np.median(seg_per)), 2) \
            if len(seg_per) else 0.0
        isl["flat_median"] = round(float(np.median(seg_flat)), 4) \
            if len(seg_flat) else 0.0
        dur = isl["end"] - isl["start"]
        if isl.get("kind") == "whisper":
            pass
        elif f0med >= 165 and isl["per_median"] >= 0.62 \
                and isl["flat_median"] <= 0.012 and dur >= 0.8:
            isl["kind"] = "cry"
        elif duty <= 0.62 and dur >= 0.8 and f0med >= 140 \
                and v4._envelope_peaks(seg_db, hop) >= 4:
            isl["kind"] = "laugh"
        elif isl["flat_median"] <= 0.005:
            # جزيرة نغمية صافية (تسطّح وسيط <=0.005 مقابل كلام
            # >=~0.012): موسيقى/همهمة لا كلام، علم مراجعة
            isl["kind"] = "music_like"
        elif rel >= 7.0 or clip >= 0.005:
            isl["kind"] = "shout"
        else:
            isl["kind"] = "normal"
        isl.setdefault("protected_from_silence_cut",
                       isl["kind"] in ("whisper", "laugh", "cry",
                                "music_like"))
        if isl["kind"] in ("laugh", "cry", "music_like"):
            review_flags.append({
                "type": "nonverbal_review", "kind": isl["kind"],
                "start": isl["start"], "end": isl["end"],
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "note": "حدث غير كلامي/موسيقي محتمل (%s): حماية من قص "
                        "الصمت ومراجعة، لا حذف آلي" % isl["kind"]})
        if isl["kind"] == "normal" and dur >= 1.2:
            win = int(0.6 / hop)
            best_flat, best_i = 0.0, None
            for i in range(i0 + int(0.4 / hop), max(i0, i1 - win)):
                fm = float(np.median(flat[i:i + win]))
                if fm > best_flat:
                    best_flat, best_i = fm, i
            if best_i is not None and best_flat >= 0.033:
                review_flags.append({
                    "type": "overlap_review",
                    "start": round(best_i * hop, 3),
                    # منطقة مراجعة حتى نهاية الجزيرة: التداخل
                    # غالبًا يستمر لنهاية الجملة لا يقف عند النافذة
                    "end": isl["end"],
                    "flat_median_window": round(best_flat, 4),
                    "action": "propose_review", "auto_delete": False,
                    "needs_human_approval": True,
                    "note": "تسطّح طيفي عالٍ مستدام داخل جزيرة: "
                            "تداخل صوتين محتمل، ثقة محاذاة أقل "
                            "ومراجعة سماعية، لا قص آلي"})
    # دفقات داخل جزيرة همس (نبض موسيقى) ليست مراجعة مستقلة
    bursts = [b for b in bursts + rejected
              if not any(b["start"] < z["end"] and b["end"] > z["start"]
                         for z in fused if z["kind"] == "whisper")]
    bursts.sort(key=lambda z: z["start"])
    return fused, bursts, {
        "floor_db": round(floor, 2), "ref_db": round(ref, 2),
        "islands": len(fused),
        "kinds": {k: sum(1 for z in fused if z["kind"] == k)
                  for k in ("normal", "whisper", "shout", "laugh",
                            "cry")},
        "echo_taps": echo_taps, "suppress": smeta,
        "review_flags": review_flags,
        "method": "echo_cancel+tonal_guard+broadband_whisper"
                  "+nonverbal_pitch_am+overlap_flatness",
        "_clean": clean}


def propose_silence_cuts_v5(samples, sr=SR, min_silence=0.9,
                            keep=0.25):
    """قص صمت مقترح بين كل الجزر (همس/ضحك/بكاء محمية كجزر،
    فلا تُؤكل ولا تُقص بلا اعتماد). اقتراح فقط."""
    islands, bursts, meta = speech_islands_v5(samples, sr)
    total = len(samples) / sr
    bounds = [(0.0, islands[0]["start"])] if islands else [(0.0, total)]
    bounds += [(a["end"], b["start"])
               for a, b in zip(islands, islands[1:])]
    if islands:
        bounds.append((islands[-1]["end"], total))
    spans = []
    for a, b in bounds:
        if b - a >= min_silence:
            inside = [z for z in bursts + meta.get("review_flags", [])
                      if z["start"] < b and z["end"] > a]
            spans.append({
                "type": "silence_trim", "start": round(a, 3),
                "end": round(b, 3), "duration": round(b - a, 3),
                "proposed_cut": {"start": round(a + keep, 3),
                                 "end": round(max(a + keep, b - keep), 3)},
                "keep_each_side_s": keep, "bursts_inside": inside,
                "auto_delete": False, "needs_human_approval": True,
                "action": "propose_cut",
                "note": "وقفة بين جزر v5 (قد تحوي موسيقى أعلى/"
                        "صدى: اعتماد صريح قبل القص)"})
    meta = {k: v for k, v in meta.items() if k != "_clean"}
    return spans, {**meta, "islands_list": islands,
                   "bursts_list": bursts}


def _word_bounds_v5(toks, a, b, flux, hop_s):
    """حدود كلمات DP بمدة متوقعة من مقاطع عربية تقديرية لا حروف.

    مدة الكلمة العربية تتبع مقاطعها لا عدد حروفها (حروف مدّ
    صامتة نسبيًا)، وتدفق الطيف تحت موسيقى/صدى أقل موثوقية
    فيُخفَّض وزنه (4 بدل 9) ويُرفع وزن الانحراف عن المتوقع
    (6 بدل 3). مقاس على 3 بذور: متوسط MAE ‏0.121←0.110ث."""
    n = len(toks)
    if n == 1:
        return [a, b]
    lens = np.array([max(1, min(4, round(
        len([c for c in t if c.isalpha()]) / 2.3))) for t in toks],
        float)
    exp_dur = lens / lens.sum() * (b - a)
    exp_edge = a + np.concatenate([[0], np.cumsum(exp_dur)])
    cand = np.arange(a, b + 1e-9, hop_s)
    if len(cand) < n + 1:
        return list(exp_edge)
    fi = np.clip((cand / hop_s).astype(int), 0, len(flux) - 1)
    fl = np.maximum(flux[fi], np.roll(flux[fi], 1))
    INF = float("inf")
    dp = np.full((n + 1, len(cand)), INF)
    back = np.full((n + 1, len(cand)), -1, int)
    dp[0, 0] = 0.0
    for i in range(1, n + 1):
        edge_cost = (6.0 * np.abs(cand - exp_edge[i]) - 4.0 * fl) \
            if i < n else np.zeros(len(cand))
        for j in range(len(cand)):
            if i == n and j != len(cand) - 1:
                continue
            lo = np.searchsorted(cand, cand[j] - 1.4)
            hi = np.searchsorted(cand, cand[j] - 0.09)
            if hi <= lo:
                continue
            prev = dp[i - 1, lo:hi] + 0.6 * np.abs(np.log(
                np.maximum(cand[j] - cand[lo:hi], 0.03)
                / max(exp_dur[i - 1], 0.03)))
            k = int(np.argmin(prev))
            if prev[k] < INF:
                dp[i, j] = prev[k] + edge_cost[j]
                back[i, j] = lo + k
    j = len(cand) - 1
    if not np.isfinite(dp[n, j]):
        return list(exp_edge)
    edges = [0.0] * (n + 1)
    for i in range(n, 0, -1):
        edges[i] = float(cand[j])
        j = back[i, j]
        if j < 0 and i > 1:
            return list(exp_edge)
    edges[0], edges[-1] = a, b
    return edges


def align_wider(script_text, samples, sr=SR):
    """محاذاة بجزر v5 على إشارة ملغاة الصدى مكبوتة الموسيقى.

    الضحك/البكاء يُمرَّران كدفقات (تخطٍّ رخيص في DP لكن قابلة
    للإسناد عند الحاجة فلا ينهار إسناد جملة حقيقية أُسيء
    تصنيفها)، والهمس جزيرة مسندة، وحدود كلمات بتدفق طيفي."""
    hard = _harder()
    sentences = [ln.strip() for ln in str(script_text).splitlines()
                 if ln.strip()] or [str(script_text)]
    islands, bursts, meta = speech_islands_v5(samples, sr)
    clean = meta.pop("_clean")
    speech_isl = [z for z in islands
                  if z["kind"] not in ("laugh", "cry", "music_like")]
    nonverbal = [{"start": z["start"], "end": z["end"]}
                 for z in islands
                 if z["kind"] in ("laugh", "cry", "music_like")]
    chunks = hard._assign_sentences(sentences, speech_isl,
                                    bursts + nonverbal)
    if not chunks:
        return [], {"method": "failed_no_islands", "vad": meta}
    flux, hop_s = hard._spectral_flux(clean, sr)
    words, per_sent = [], []
    for chunk in chunks:
        toks_all = []
        for si in chunk["sentences"]:
            toks_all += [(si, w) for w in sentences[si].split()]
        edges = _word_bounds_v5(
            [w for _si, w in toks_all], chunk["start"], chunk["end"],
            flux, hop_s)
        for idx, (si, w) in enumerate(toks_all):
            words.append({"word": w, "start": round(edges[idx], 3),
                          "end": round(edges[idx + 1], 3), "sent": si,
                          "confidence": 0.8,
                          "source": "island_v5_flux"})
        per_sent += [{"sent": si,
                      "window": [chunk["start"], chunk["end"]]}
                     for si in chunk["sentences"]]
    words.sort(key=lambda w: w["start"])
    for a_w, b_w in zip(words, words[1:]):
        if b_w["start"] - a_w["end"] < 0.02 \
                and a_w["end"] - a_w["start"] > 0.12:
            a_w["end"] = round(b_w["start"] - 0.02, 3)
    return words, {"method": "island_v5_flux_echo_music_suppressed",
                   "vad": meta, "islands": islands, "bursts": bursts,
                   "chunks": chunks, "per_sentence": per_sent,
                   "note": "بلا نموذج فونيمي؛ ضحك/بكاء لا يسرقان جملة"}


def dynamics_proposals_v5(samples, islands, sr=SR):
    """اقتراحات ديناميكية v5: همس/صراخ/ضحك/بكاء + محدِّد بهضبة
    قصّ 90% + خفض موسيقى مقترح إن علت في الوقفات. اقتراح فقط."""
    x = np.asarray(samples, dtype=np.float64)
    rows = []
    for isl in islands:
        seg = x[int(isl["start"] * sr):int(isl["end"] * sr)]
        if not len(seg):
            continue
        rows.append({"start": isl["start"], "end": isl["end"],
                     "kind": isl.get("kind", "normal"),
                     "rms_db": round(20 * math.log10(
                         float(np.sqrt(np.mean(seg ** 2))) + 1e-12), 2),
                     "peak_db": round(20 * math.log10(
                         float(np.abs(seg).max()) + 1e-12), 2),
                     "clip_plateau90": round(_clip_plateau90(seg), 4)})
    if not rows:
        return {"proposals": [], "range_before_db": None,
                "range_after_db": None}
    speech_rows = [r for r in rows
                   if r["kind"] in ("normal", "whisper", "shout")]
    target = float(np.median([r["rms_db"] for r in speech_rows])) \
        if speech_rows else float(np.median(
            [r["rms_db"] for r in rows]))
    proposals = []
    for r in rows:
        gain = max(-14.0, min(18.0, target - r["rms_db"]))
        loud_nonverbal = r["kind"] in ("laugh", "cry") \
            and abs(gain) >= 3.0
        if abs(gain) >= 3.0 or r["clip_plateau90"] >= 0.005 \
                or loud_nonverbal:
            proposals.append({
                **r, "target_rms_db": round(target, 2),
                "proposed_gain_db": round(gain, 2),
                "limiter_ceiling_dbtp": -1.0
                if r["kind"] in ("shout", "laugh")
                or r["clip_plateau90"] >= 0.005 else None,
                "action": "propose_gain_ride", "auto_apply": False,
                "auto_delete": False, "needs_human_approval": True,
                "note": ("همس أخف: الرفع يرفع موسيقى أعلى معه، "
                         "سقف +18dB ومراجعة سماعية"
                         if r["kind"] == "whisper" else
                         "ضحك عالٍ: خفض + محدِّد باعتماد"
                         if r["kind"] == "laugh" else
                         "بكاء: تسوية لطيفة لا تسطيح انفعال"
                         if r["kind"] == "cry" else
                         "صراخ مقصوص: خفض + محدِّد، والقصّ الأصلي "
                         "لا يُسترد" if r["clip_plateau90"] >= 0.005
                         else "تسوية مستوى نحو وسيط جزر الكلام")})
    # موسيقى الوقفات: RMS خارج الجزر مقابل هدف الكلام
    mask = np.ones(len(x), bool)
    for isl in islands:
        mask[int(isl["start"] * sr):int(isl["end"] * sr)] = False
    if mask.sum() > sr:
        pause_rms_db = 20 * math.log10(
            float(np.sqrt(np.mean(x[mask] ** 2))) + 1e-12)
        if pause_rms_db > target - 22.0:
            proposals.append({
                "start": None, "end": None, "kind": "background_music",
                "pause_rms_db": round(pause_rms_db, 2),
                "target_rms_db": round(target, 2),
                "proposed_gain_db": -6.0,
                "limiter_ceiling_dbtp": None,
                "action": "propose_music_duck", "auto_apply": False,
                "auto_delete": False, "needs_human_approval": True,
                "note": "موسيقى وقفات عالية نسبيًا: خفض/ducking "
                        "مقترح تحت الكلام باعتماد، لا تطبيق آلي"})
    before = [r["rms_db"] for r in speech_rows] or \
        [r["rms_db"] for r in rows]
    gain_by_span = {(p["start"], p["end"]): p["proposed_gain_db"]
                    for p in proposals if p["start"] is not None}
    after = [r["rms_db"] + gain_by_span.get((r["start"], r["end"]), 0.0)
             for r in (speech_rows or rows)]
    return {"proposals": proposals, "islands": rows,
            "target_rms_db": round(target, 2),
            "range_before_db": round(max(before) - min(before), 2),
            "range_after_db": round(max(after) - min(after), 2),
            "note": "مدى بعد = محاكاة حسابية للاقتراح فقط؛ "
                    "ضحك/بكاء خارج مدى الكلام"}


# =====================================================================
# 3) تصحيح اسم/رقم/تاريخ v5: إدخال/حذف + اعتراض قصير بين المحاولتين
# =====================================================================
import difflib

DATE_WORDS = {
    "يناير", "فبراير", "مارس", "أبريل", "ابريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "اغسطس", "سبتمبر", "أكتوبر", "اكتوبر",
    "نوفمبر", "ديسمبر", "محرم", "صفر", "ربيع", "جمادى", "رجب",
    "شعبان", "رمضان", "شوال", "ذو", "الجمعة", "السبت", "الأحد",
    "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "عام", "سنة",
    "شهر", "ليلة", "يوم", "تاريخ", "هجري", "ميلادي"}
EXTRA_NUMBER_WORDS = {
    "ألفين": 2000, "الفين": 2000, "ألفان": 2000, "ثلاثطعش": 13,
    "أربعتعش": 14, "اربعتعش": 14, "خمستعش": 15, "ستعش": 16,
    "سبعتعش": 17, "ثمانتعش": 18, "تسعتعش": 19, "إحدعش": 11,
    "اثنعش": 12, "واحد": 1, "واحدة": 1}
CORRECTION_CUES = {"لا", "لحظة", "غلطت", "أقصد", "اقصد", "يعني",
                   "انتظر", "عفوا", "عفوًا", "تصحيح", "أعني"}


def _number_value_v5(tok):
    # «وواحد/وعشرين»: و العطف لا تغيّر قيمة الرقم
    cand = tok[1:] if tok.startswith("و") and len(tok) > 2 else tok
    if cand in EXTRA_NUMBER_WORDS:
        return EXTRA_NUMBER_WORDS[cand]
    if tok in EXTRA_NUMBER_WORDS:
        return EXTRA_NUMBER_WORDS[tok]
    v = _v4()._number_value(cand)
    return v if v is not None else _v4()._number_value(tok)


def _correction_between_v5(text_a, text_b):
    """فرق رمزي بمحاذاة تسلسل يسمح إدخال/حذف كلمة (تاريخ:
    «ألفين وعشرين»←«ألفين وواحد وعشرين») لا استبدالًا فقط."""
    a, b = text_a.split(), text_b.split()
    if len(a) < 4 or len(b) < 4:
        return None
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    changes, frame = [], 0
    for tag, i0, i1, j0, j1 in sm.get_opcodes():
        if tag == "equal":
            frame += i1 - i0
        else:
            changes.append({"from": " ".join(a[i0:i1]) or "∅",
                            "to": " ".join(b[j0:j1]) or "∅",
                            "op": tag,
                            "from_tokens": a[i0:i1],
                            "to_tokens": b[j0:j1]})
    if not changes or frame < 4:
        return None
    changed_tokens = sum(max(len(c["from_tokens"]),
                             len(c["to_tokens"])) for c in changes)
    if changed_tokens > 3 or len(changes) > 2:
        return None
    containment = frame / max(len(a), len(b))
    if containment < 0.60:
        return None
    flat_changed = [t for c in changes
                    for t in c["from_tokens"] + c["to_tokens"]]
    context = set(a) | set(b)
    if any(t in DATE_WORDS for t in flat_changed) or (
            context & DATE_WORDS
            and any(_number_value_v5(t) is not None
                    for t in flat_changed)):
        kind = "date"
    elif any(_number_value_v5(t) is not None for t in flat_changed):
        kind = "number"
    elif all(t in _v4()._FRAME_WORDS for t in flat_changed):
        kind = "frame_noun"
    else:
        kind = "name_or_word"
    return {"kind": kind, "frame_tokens": frame,
            "changes": [{"from": c["from"], "to": c["to"],
                         "op": c["op"]} for c in changes],
            "containment": round(containment, 3)}


def detect_corrections_v5(sentences, max_gap=3.0):
    """v4 + تصحيح تاريخ/إدخال واعتراض قصير بين المحاولتين.

    زوج متجاور أو بينه اعتراض قصير (<=5 كلمات فيه علامة تصحيح
    أو <=3 كلمات) وفجوة كلية <=6ث وإطار متماثل >=5 رموز =
    اقتراح قص الأولى + علم صريح (اسم/رقم/تاريخ من/إلى) وثقة
    <=0.82. إطار أقصر/اسم شيء/فجوة طويلة = علم مراجعة فقط،
    فالتقدّم السردي بتاريخ جديد بعد فاصل لا يُقترح قصًّا."""
    v4 = _v4()
    base = v4.detect_corrections_v4(sentences, max_gap)
    proposals = [dict(p) for p in base["proposals"]]
    flags = [dict(f) for f in base["review_flags"]]
    sents = sorted(sentences, key=lambda s: s.get("start", 0))
    proposed_first = {p.get("first_index") for p in proposals}
    flagged_pairs = {(f.get("first_index"), f.get("second_index"))
                     for f in flags
                     if f.get("type") == "correction_review"}
    kind_ar = {"date": "تاريخ", "number": "رقم",
               "name_or_word": "اسم/كلمة", "frame_noun": "اسم شيء"}
    for i in range(len(sents)):
        for step in (1, 2):
            j = i + step
            if j >= len(sents):
                continue
            a, b = sents[i], sents[j]
            gap = float(b.get("start", 0)) - float(a.get("end", 0))
            interjection = None
            if step == 2:
                mid = sents[i + 1]
                mid_toks = mid["text"].split()
                if not (len(mid_toks) <= 3
                        or (len(mid_toks) <= 5
                            and set(mid_toks) & CORRECTION_CUES)):
                    continue
                interjection = {"index": i + 1, "text": mid["text"],
                                "start": mid["start"],
                                "end": mid["end"]}
                if gap > 6.0:
                    continue
            elif gap > max_gap:
                # فجوة طويلة: علم مراجعة فقط إن وُجد تصحيح شكلي
                if gap > 30.0:
                    continue
            corr = _correction_between_v5(a["text"], b["text"])
            if not corr or (i, j) in flagged_pairs:
                continue
            flag = {"type": "correction_review", "first_index": i,
                    "second_index": j, "correction": corr,
                    "interjection": interjection,
                    "action": "propose_review", "auto_delete": False,
                    "needs_human_approval": True,
                    "note": "تغيّر %s بين محاولتين بنفس الإطار: %s%s؛ "
                            "تأكد أنه تصحيح لا تقدّم سردي مقصود"
                            % (kind_ar[corr["kind"]],
                               "، ".join(f"{c['from']}←{c['to']}"
                                         for c in corr["changes"]),
                               " (بينهما اعتراض قصير يحتاج قرارًا)"
                               if interjection else "")}
            flags.append(flag)
            flagged_pairs.add((i, j))
            if i in proposed_first:
                for p in proposals:
                    if p.get("first_index") == i \
                            and not p.get("correction_flag"):
                        p["correction_flag"] = flag
                        p["confidence"] = min(
                            float(p.get("confidence", 0.8)), 0.82)
                continue
            if corr["frame_tokens"] >= 5 \
                    and corr["kind"] in ("date", "number",
                                         "name_or_word") \
                    and gap <= (6.0 if step == 2 else max_gap):
                proposals.append({
                    "first_index": i, "second_index": j,
                    "type": "تصحيح " + kind_ar[corr["kind"]],
                    "action": "propose_cut",
                    "cut": {"start": round(float(a["start"]), 3),
                            "end": round(float(a["end"]), 3)},
                    "first": {"start": a["start"], "end": a["end"],
                              "text": a["text"]},
                    "second": {"start": b["start"], "end": b["end"],
                               "text": b["text"]},
                    "gap_seconds": round(gap, 3),
                    "interjection": interjection,
                    "correction_flag": flag, "confidence": 0.78,
                    "reason": "نفس الإطار مع تصحيح %s%s؛ تُبقى "
                              "الأخيرة باعتماد بشري"
                              % (kind_ar[corr["kind"]],
                                 " وبينهما اعتراض قصير"
                                 if interjection else ""),
                    "keep": "الأخيرة", "auto_delete": False,
                    "needs_human_approval": True})
                proposed_first.add(i)
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "note": "اقتراحات فقط؛ تصحيح اسم/رقم/تاريخ بعلم صريح "
                    "وثقة مقصوصة، تُبقى الأخيرة"}


# =====================================================================
# 4) عينة قصيرة + اختبارات + CLI
# =====================================================================
def _read_wav(path):
    with wave.open(path, "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        raw = wf.readframes(n)
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        x = np.interp(np.linspace(0, len(x) - 1, int(len(x) * SR / sr)),
                      np.arange(len(x)), x)
    return x


def make_sample(outdir):
    """بيان+نتائج للخطتين وعينة فيديو قصيرة (~24ث من dev: جملة/
    ضحك/همس/بكاء/صراخ) خامًا ومحاكاة اقتراح، مع proof القائم."""
    os.makedirs(outdir, exist_ok=True)
    real = _realistic()
    report_plans, wavs = {}, {}
    for plan in ("dev", "heldout"):
        ev = evaluate_plan(plan)
        data, new = ev.pop("_data"), ev.pop("_new")
        wav = os.path.join(outdir, f"خام-ديناميكية-أوسع-{plan}.wav")
        real.write_wav(wav, data["raw"])
        wavs[plan] = wav
        manifest = {"plan": plan, "seed": data["seed"],
                    "duration_s": ev["duration_s"],
                    "utterances": data["utterances"],
                    "words_ref": [{k: w[k] for k in
                                   ("word", "start", "end", "utt")}
                                  for w in data["words_ref"]],
                    "events": data["events"], "layer": data["layer"],
                    "evaluation": ev, "proposals_v5": new["det"],
                    "silence_proposals_v5": new["silence"],
                    "aligned_words_v5": new["words"],
                    "note": "بيان موسوم مركّب؛ كل الاقتراحات "
                            "auto_delete=False بلا تطبيق آلي"}
        with open(os.path.join(
                outdir, f"بيان-خام-ديناميكية-أوسع-{plan}.json"),
                "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=1)
        report_plans[plan] = ev
    # عينة قصيرة: أول 24ث من dev
    excerpt = os.path.join(outdir, "مقتطف-أوسع-dev.wav")
    x = _read_wav(wavs["dev"])[:24 * SR]
    real.write_wav(excerpt, x)
    proof = {}
    for label, afilter in (
            ("raw", "aresample=48000"),
            ("simulated_proposal",
             "aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11,"
             "alimiter=limit=0.78:level=false")):
        video = os.path.join(outdir, f"عينة-أوسع-{label}.mp4")
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
               "-i", "testsrc2=size=640x360:rate=30:duration=24",
               "-i", excerpt, "-t", "24", "-af", afilter,
               "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-c:a", "aac", video]
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=300)
        if r.returncode != 0:
            proof[label] = {"error": (r.stderr or "")[:300]}
            continue
        pr = subprocess.run(
            [sys.executable, os.path.join(HERE, "برنامج.py"), "proof",
             video, "--outdir", outdir],
            capture_output=True, text=True, timeout=600)
        summary = {}
        pj = os.path.join(outdir, f"عينة-أوسع-{label}-proof.json")
        if os.path.isfile(pj):
            with open(pj, encoding="utf-8") as fh:
                d = json.load(fh)
            summary = {"verdict": d.get("verdict"),
                       "score": d.get("درجة_من_10"),
                       "LUFS": d.get("علو", {}).get("LUFS"),
                       "peak_dbtp": d.get("علو", {}).get("ذروة_dBTP"),
                       "failures": d.get("أسباب_الفشل")}
        proof[label] = {"video": video, "proof_exit": pr.returncode,
                        **summary}
    report = {"plans": report_plans, "proof": proof,
              "note": "قبل=v4، بعد=v5؛ اقتراحات فقط بلا حذف/تطبيق آلي"}
    with open(os.path.join(outdir, "نتائج-تدريب-ديناميكية-أوسع.json"),
              "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    lines = ["تقرير تدريب ديناميكية حادة أوسع (قبل=v4 / بعد=v5، "
             "اقتراحات فقط)", "=" * 60]
    for name, ev in report_plans.items():
        ab, aa = ev["alignment_before"], ev["alignment_after"]
        rb, ra = ev["retakes_before"], ev["retakes_after"]
        nv = ev["nonverbal"]
        lines += [
            f"[{name}] بذرة {ev['seed']} مدة {ev['duration_s']}ث "
            f"همس {ev['layer']['whisper_db']}dB موسيقى "
            f"{ev['layer']['music_db']}dB صدى {ev['echo_taps']}",
            f"  تغطية همس: {ev['whisper_coverage_before']} ← "
            f"{ev['whisper_coverage_after']}",
            f"  جزر زائفة: {ev['false_island_s_before']}ث ← "
            f"{ev['false_island_s_after']}ث",
            f"  قص صمت يأكل كلامًا: "
            f"{ev['silence_before']['speech_eaten_s']}ث ← "
            f"{ev['silence_after']['speech_eaten_s']}ث",
            f"  محاذاة MAE: {ab.get('mae_start_s')}ث ← "
            f"{aa.get('mae_start_s')}ث (داخل100ms "
            f"{ab.get('within_100ms')} ← {aa.get('within_100ms')})",
            f"  تصحيح اسم/رقم/تاريخ: TP{rb['tp']} FP{rb['fp']} "
            f"FN{rb['fn']} ← TP{ra['tp']} FP{ra['fp']} FN{ra['fn']} "
            f"أنواع {ra['kinds']}",
            f"  ضحك/بكاء/تداخل معلّمة: "
            f"{[nv[k]['before_flagged'] for k in nv]} ← "
            f"{[nv[k]['after_flagged'] for k in nv]}",
            f"  مدى ديناميكية كلام: "
            f"{ev['dynamics_after']['range_before_db']}dB ← محاكاة "
            f"{ev['dynamics_after']['range_after_simulated_db']}dB "
            f"({len(ev['dynamics_after']['proposals'])} اقتراح)",
            f"  حذف آلي {ev['auto_delete_any']} / تطبيق آلي "
            f"{ev['auto_apply_any']} (يجب False/False)"]
    lines += [f"proof عينة قصيرة: {proof}",
              "حدود: مركّب كاملًا لا راوٍ بشري، لا سماع بشري ولا "
              "فحص هاتف، غير جاهز لاعتماد نشر."]
    with open(os.path.join(outdir, "تقرير-تدريب-ديناميكية-أوسع.txt"),
              "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return report


# سلبيات: تقدّم سردي/تاريخ بعد فاصل/إطار قصير — لا اقتراح قص
NEGATIVE_CASES = [
    ([("وصلنا القرية في شهر مارس ذيك السنة", 0.0, 2.5),
      ("طلعنا من القرية في شهر أبريل بعدها", 3.2, 5.7)], "تقدم تاريخي"),
    ([("فتح الباب يوم الجمعة بهدوء تام", 0.0, 2.2),
      ("فتح الباب يوم السبت بهدوء تام", 20.0, 22.2)], "تاريخ بعد فاصل طويل"),
    ([("فتحت الباب بهدوء", 0.0, 1.5),
      ("فتحت النافذة بهدوء", 2.0, 3.5)], "إطار قصير/شيء"),
    ([("كانوا سبعة في المجلس ذيك الليلة", 0.0, 2.4),
      ("صاروا تسعة بعد ما وصل الجيران", 3.0, 5.4)], "تقدم عددي"),
    ([("سمعت صوت أمي تناديني من المطبخ", 0.0, 2.4),
      ("سمعت صوت أبوي يناديني من الحوش", 3.0, 5.4)], "متحدث آخر"),
]
POSITIVE_CASES = [
    ([("صارت الحادثة في عام ألفين وعشرين بالضبط", 0.0, 3.0),
      ("لا لحظة غلطت", 3.5, 4.5),
      ("صارت الحادثة في عام ألفين وواحد وعشرين بالضبط", 5.0, 8.4)],
     "تاريخ إدخال+اعتراض", 0),
    ([("بدأت القصة ليلة الجمعة في شهر مارس الماضي", 0.0, 3.0),
      ("بدأت القصة ليلة الجمعة في شهر أبريل الماضي", 3.6, 6.6)],
     "تصحيح شهر", 0),
    ([("كان عمره خمسة وعشرين سنة ذيك الليلة", 0.0, 2.8),
      ("كان عمره ستة وعشرين سنة ذيك الليلة", 3.4, 6.2)],
     "رقم مركب", 0),
]


def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:300]})

    for plan in ("dev", "heldout"):
        ev = evaluate_plan(plan)
        ev.pop("_data"), ev.pop("_new")
        chk(f"{plan}: ضعف قبل موثق (همس 0 وتاريخ FN)",
            ev["whisper_coverage_before"] <= 0.05
            and ev["retakes_before"]["fn"] >= 1,
            f"{ev['whisper_coverage_before']}/"
            f"{ev['retakes_before']}")
        chk(f"{plan}: تغطية همس أخف بعد >=0.85",
            ev["whisper_coverage_after"] >= 0.85,
            ev["whisper_coverage_after"])
        chk(f"{plan}: جزر زائفة بعد <=0.60ث وأقل من قبل",
            ev["false_island_s_after"] <= 0.60
            and ev["false_island_s_after"]
            < ev["false_island_s_before"],
            f"{ev['false_island_s_before']}->"
            f"{ev['false_island_s_after']}")
        chk(f"{plan}: قص الصمت لا يأكل كلامًا بعد",
            ev["silence_after"]["speech_eaten_s"] <= 0.05,
            ev["silence_after"])
        chk(f"{plan}: MAE محاذاة بعد <=0.13 ويتحسن",
            ev["alignment_after"]["mae_start_s"] <= 0.13
            and ev["alignment_after"]["mae_start_s"]
            < ev["alignment_before"]["mae_start_s"],
            f"{ev['alignment_before']['mae_start_s']}->"
            f"{ev['alignment_after']['mae_start_s']}")
        chk(f"{plan}: تصحيح اسم/رقم/تاريخ TP3 FP0 FN0",
            ev["retakes_after"]["tp"] == 3
            and ev["retakes_after"]["fp"] == 0
            and ev["retakes_after"]["fn"] == 0
            and "date" in ev["retakes_after"]["kinds"],
            ev["retakes_after"])
        chk(f"{plan}: ضحك وبكاء وتداخل معلّمة بعد لا قبل",
            all(ev["nonverbal"][k]["after_flagged"]
                and not ev["nonverbal"][k]["before_flagged"]
                for k in ("laugh", "cry", "overlap_voice")),
            ev["nonverbal"])
        chk(f"{plan}: أنواع جزر همس/صراخ/ضحك/بكاء موجودة",
            all(any(z["kind"] == k for z in ev["islands_after"])
                for k in ("whisper", "shout", "laugh", "cry")),
            [z["kind"] for z in ev["islands_after"]])
        chk(f"{plan}: مدى ديناميكية محاكى أضيق",
            ev["dynamics_after"]["range_after_simulated_db"]
            < ev["dynamics_after"]["range_before_db"],
            ev["dynamics_after"]["range_before_db"])
        chk(f"{plan}: لا حذف ولا تطبيق آلي",
            not ev["auto_delete_any"] and not ev["auto_apply_any"])
    for sents, label in NEGATIVE_CASES:
        det = detect_corrections_v5(
            [{"text": t, "start": a, "end": b} for t, a, b in sents])
        chk(f"سلبي لا قص: {label}",
            not any(p.get("action") == "propose_cut"
                    for p in det["proposals"]),
            [p.get("type") for p in det["proposals"]])
    for sents, label, first in POSITIVE_CASES:
        det = detect_corrections_v5(
            [{"text": t, "start": a, "end": b} for t, a, b in sents])
        chk(f"إيجابي قص مقترح+علم: {label}",
            any(p.get("action") == "propose_cut"
                and p.get("first_index") == first
                and p.get("correction_flag")
                and not p.get("auto_delete")
                for p in det["proposals"]),
            [(p.get("type"), p.get("first_index"))
             for p in det["proposals"]])
    # موسيقى أعلى وحدها: لا جزر كلام؛ صدى وحده على نظيف: لا إفساد
    rng = np.random.default_rng(7)
    music = _music_track(8 * SR, LAYER["heldout"], rng) * 0.05
    isl, _b, _m = speech_islands_v5(music)
    chk("موسيقى بإيقاع وأربيجو وحدها بلا جزر كلام",
        not any(z["kind"] in ("normal", "whisper") for z in isl),
        [(z["start"], z["end"], z["kind"]) for z in isl])
    ok = sum(1 for c in checks if c["pass"])
    return {"checks": checks, "passed": ok, "total": len(checks),
            "ok": ok == len(checks)}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "test"):
        res = run_tests()
        for c in res["checks"]:
            print(("✓" if c["pass"] else "✗"), c["name"],
                  ("— " + c["detail"]) if c["detail"] else "")
        print(f"\n{res['passed']}/{res['total']} ناجح")
        return 0 if res["ok"] else 1
    if argv[0] in ("عينة", "sample") and len(argv) > 1:
        rep = make_sample(argv[1])
        print(json.dumps({"plans": list(rep["plans"]),
                          "proof": rep["proof"]},
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("قياس", "evaluate"):
        plan = argv[1] if len(argv) > 1 else "dev"
        ev = evaluate_plan(plan)
        ev.pop("_data"), ev.pop("_new")
        print(json.dumps(ev, ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | عينة <مجلد> | قياس [dev|heldout]")
    return 2


if __name__ == "__main__":
    sys.exit(main())
