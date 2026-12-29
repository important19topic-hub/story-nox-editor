#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محاذاة-راوي-واقعي.py — محاذاة على صوت أقرب للراوي الحقيقي + خام أصعب.

الحد الموثق سابقًا: محاذاة-بلا-فجوات.py مقاسة على فورمانت مركّب نظيف
نسبيًا (أرضية -38dB وصدى خفيف جدًا)؛ راوٍ حقيقي في غرفة عادية يضيف
ضجيج غرفة وهمهمة كهرباء وصدى/ريفيرب يملأ الفجوات ويلطّخ بدايات
الكلمات، وتفاوت مستوى بين الجمل. هذه الوحدة تقيس ذلك بصدق وتعالجه:

1) توليد مرجعي معلوم التوقيت: فورمانت متصل (نفس أسلوب عينة
   بلا-فجوات) بوقفات جمل واقعية، ثم طبقة واقعية قابلة للقياس:
   - تفاوت مستوى: كسب لكل جملة 0.55..1.15 + تموّج بطيء.
   - ريفيرب غرفة: انعكاسات مبكرة + ذيل ضجيجي RT60≈0.5ث.
   - ضجيج غرفة وردي مرشّح (SNR مستهدف معلن) + همهمة 50/100/150/200Hz.
   (عينة 0022 موجودة لكن بلا توقيت كلمات مرجعي موسوم، فلا تصلح
   لقياس MAE؛ الفورمانت معلوم التوقيت هو المرجع هنا.)
2) تنظيف قبلي للمحاذاة فقط (لا يغيّر صوت النشر): تمرير عالٍ + شقوق
   همهمة، بوابة طيفية لطيفة بضجيج مقدّر بإحصاء الحد الأدنى، وتسوية
   مستوى بطيئة مقصوصة وموسّع هابط expander=0.4 (مسح 3 بذور:
   المرّساة 0.0647←~0.053ث). كبت ذيل الصدى dereverb يضر MAE في
   المسح نفسه فافتراضه صفر. بلا إزاحة زمنية. وفوقه مراسٍ جمل من
   أطول وقفات الصمت وحارس اختيار خام/منظّف بثقة معلنة.
3) قياس MAE بداية الكلمات بثلاثة أوضاع على نفس المرجع: نظيف /
   ضجيج+صدى بلا تحسين / بالتحسين، مع قرار بوابة الفجوات وSNR وعمق
   الفجوة لكل وضع — بذرة تطوير وبذرتان محتجزة.
4) خام تدريب أصعب مركّب: محاولات معادة + تعثر داخل جملة + صمت
   طويل + ضجيج/صدى/تفاوت + سواد قصير في الفيديو. يُشغَّل عليه:
   محاذاة محسّنة، كشف محاولات (محاولات-وغراف-معزول) اقتراحًا فقط،
   قص صمت مقترح، وكشف سواد (ffmpeg blackdetect) اقتراح تغطية/قص.
   لا حذف آلي أبدًا: كل اقتراح auto_delete=False وباعتماد بشري.

تحديث جولة تراكب/تصدير/سرعة (فريق ج) — راوٍ واقعي أقوى:
- طبقة أصعب make_realistic_hard: كلمات متصلة بلا فجوات تقريبًا،
  SNR≈9dB، ريفيرب RT60≈0.7ث، همهمة -28dB، تفاوت مستوى 0.40..1.30،
  أنفاس في الوقفات قد تلامس بداية الجملة، ابتلاع/طقطقة فم في وقفات
  أطول — كلها ببيان أحداث معلوم التوقيت للقياس.
- الموسّع الهابط expander=0.4 صار افتراضيًا: مسح 3 بذور أظهر أنه
  يحسّن المرّساة (0.0647←~0.053ث) بينما dereverb يضر فيبقى صفرًا.
- حارس align_with_guard: مرشح خام ومرشح منظّف يُحاذيان كلاهما،
  ويُختار لكل جملة (أو للكل عند غياب المراسٍ) بثقة معلنة من
  المراسٍ/طريقة DP/نسب الأنوية والجزر/كلفة DP/معقولية المدد/
  الالتصاق قبل الإصلاح — فلا يُفرض التنظيف حيث يضر، والقرار
  وأسبابه في meta. مراسٍ زائفة pseudo من الوقفات تنقذ السكربت
  أحادي السطر أو فشل مطابقة الجمل بدل العالمية المنحرفة.
- قياس timing_metrics: MAE بداية ونهاية وملتصق/تداخل قبل إصلاح
  التوقيت وبعده على نفس العينات. تدريب محرر على خام واقعي أصعب
  run_hard_raw_v2: اقتراحات محاولات وقص صمت فقط auto_delete=False.

حدود صريحة: فورمانت ليس راويًا بشريًا (لا احتكاكات/لهجة حقيقية،
والأنفاس/الابتلاع مركّبة)،
والتنظيف تقريبي بلا نموذج عصبي؛ الأرقام دليل اتجاه لا دقة ميدانية.
لا سماع بشري ولا فحص هاتف، وغير جاهز لاعتماد نشر.

واجهة:
  enhance_for_alignment(samples, sr=16000) -> (samples, meta)
  align_realistic(audio_path, script_text, anchors=None, enhance=True)
      -> (words, meta)   # نفس عقد align_caption_words_continuous
  make_realistic(seed) -> dict (نظيف/واقعي/مرجع/سكربت/قياسات طبقة)
  make_hard_raw(outdir, seed) -> dict (خام أصعب + بيان مرجعي + فيديو)
  run_hard_raw(outdir, seed) -> dict (اقتراحات + تقييم مقابل البيان)
  run_tests() -> dict
دمج مقترح في برنامج.py: في --align-script استبدال
align_caption_words_continuous بـ align_realistic (نفس الوسائط)،
وأمر «خام-أصعب <مجلد>» يشغّل run_hard_raw ويعرض الاقتراحات فقط.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000

__all__ = ["enhance_for_alignment", "align_realistic", "make_realistic",
           "make_hard_raw", "run_hard_raw", "run_tests",
           "propose_silence_cuts", "detect_black_spans",
           "make_realistic_hard", "apply_harder", "align_with_guard",
           "timing_metrics", "benchmark_harder", "make_hard_raw_v2",
           "run_hard_raw_v2", "make_sample_v2"]

_cache = {}


def _load(key, filename):
    if key not in _cache:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _cache[key] = mod
    return _cache[key]


def _continuous():
    return _load("realistic_continuous", "محاذاة-بلا-فجوات.py")


def _fix():
    return _load("realistic_fix", "إصلاح-صوت-وكابشن.py")


def _retakes():
    return _load("realistic_retakes", "محاولات-وغراف-معزول.py")


# =====================================================================
# تركيب فورمانت معلوم التوقيت (أسلوب عينة بلا-فجوات، وقفات واقعية)
# =====================================================================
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
VOWELS = [(730, 1090, 2440), (270, 2290, 3010), (300, 870, 2240),
          (570, 840, 2410), (530, 1840, 2480), (440, 1020, 2240)]


def _syllables(word, rng):
    n = len([c for c in word if c.isalpha()])
    return max(1, min(4, int(round(n / 2.3 + rng.normal(0, 0.35)))))


def build_utterances(utterances, seed, lead=0.5, sent_pause=(0.35, 0.75),
                     word_gap=(0.0, 0.045)):
    """utterances: قائمة نصوص منطوقة بالترتيب. يعيد (كلمات مرجع، مدة).

    كل كلمة: word/start/end/sent/utt/syl_durs. فجوات كلمات صغيرة
    أحيانًا ووقفات جمل واقعية؛ داخل الكلمة أرضية سعة لا صمت.
    """
    rng = np.random.default_rng(seed)
    words, t = [], lead
    for ui, text in enumerate(utterances):
        rate = float(rng.uniform(0.85, 1.25))
        toks = text.split()
        for wi, word in enumerate(toks):
            ns = _syllables(word, rng)
            syl = [max(0.09, 0.185 * rate * float(np.exp(rng.normal(0, 0.16))))
                   for _ in range(ns)]
            dur = sum(syl)
            words.append({"word": word, "start": round(t, 3),
                          "end": round(t + dur, 3), "sent": ui, "utt": ui,
                          "syl_durs": syl, "rate": rate,
                          "first_in_sent": wi == 0})
            t += dur
            if wi < len(toks) - 1:
                t += float(rng.uniform(*word_gap))
        if ui < len(utterances) - 1:
            t += float(rng.uniform(*sent_pause))
    return words, t + 0.5


def synth_formant(words, total, seed):
    """تركيب نظيف تمامًا (بلا ضجيج/صدى) من كلمات مرجع معلومة."""
    rng = np.random.default_rng(seed + 777)
    n = int(total * SR)
    out = np.zeros(n)
    hop = int(0.005 * SR)
    segs = []
    for w in words:
        st = w["start"]
        f0_sent = 118.0 - 14.0 * (w["sent"] % 5) / 4.0
        for k, sd in enumerate(w["syl_durs"]):
            vowel = VOWELS[int(rng.integers(0, len(VOWELS)))]
            f0 = f0_sent * float(np.exp(rng.normal(0, 0.03)))
            if k == 0:
                f0 *= float(rng.uniform(1.03, 1.09))
            onset = float(rng.uniform(0.55, 1.0)) if k == 0 \
                else float(rng.uniform(0.25, 0.8))
            segs.append({"t0": st, "t1": st + sd, "formants": vowel,
                         "f0": f0, "onset": onset})
            st += sd
    phase = np.zeros(40)
    harm = np.arange(1, 41)
    seg_idx = 0
    noise = rng.normal(0, 1, n)
    noise_lp = np.convolve(noise, np.ones(6) / 6, mode="same")
    for start in range(0, n, hop):
        tt = start / SR
        while seg_idx < len(segs) - 1 and tt >= segs[seg_idx]["t1"]:
            seg_idx += 1
        seg = segs[seg_idx]
        if tt < seg["t0"] or tt >= segs[-1]["t1"]:
            continue        # وقفة/فجوة حقيقية: صمت لا نغمة أرضية
        nxt = segs[min(seg_idx + 1, len(segs) - 1)]
        mix = 0.0
        if nxt is not seg and seg["t1"] - tt < 0.040:
            mix = 0.5 * (1 - (seg["t1"] - tt) / 0.040)
        form = tuple((1 - mix) * a + mix * b
                     for a, b in zip(seg["formants"], nxt["formants"]))
        f0 = (1 - mix) * seg["f0"] + mix * nxt["f0"]
        frac = (tt - seg["t0"]) / max(seg["t1"] - seg["t0"], 1e-6)
        env = 0.32 + 0.68 * math.sin(math.pi * min(max(frac, 0), 1)) ** 0.7
        freqs = harm * f0
        amp = np.zeros_like(freqs, dtype=float)
        for f_c, bw, g in zip(form, (90, 140, 220), (1.0, 0.55, 0.3)):
            amp += g * np.exp(-0.5 * ((np.log(freqs / f_c)) / (bw / f_c)) ** 2)
        amp /= (1.0 + harm * 0.12)
        idx = np.arange(start, min(start + hop, n))
        phase_inc = 2 * np.pi * freqs / SR
        ph = phase[:, None] + phase_inc[:, None] * np.arange(len(idx))[None, :]
        tone = (amp[:, None] * np.sin(ph)).sum(axis=0)
        phase = (phase + phase_inc * len(idx)) % (2 * np.pi)
        tone /= max(np.abs(tone).max(), 1e-9)
        burst = np.zeros(len(idx))
        age = tt - seg["t0"]
        if age < 0.03:
            burst = noise_lp[idx] * seg["onset"] * 0.5 * (1 - age / 0.03)
        out[idx] += env * (0.85 * tone + burst)
    peak = np.abs(out).max()
    if peak > 0:
        out *= 0.72 / peak
    return out.astype(np.float64)


# =====================================================================
# طبقة الواقعية: تفاوت مستوى + ريفيرب + ضجيج غرفة + همهمة
# =====================================================================
def _pink_room_noise(n, rng):
    """ضجيج وردي مرشّح تمريرًا منخفضًا (غرفة/مكيف) بوحدة RMS."""
    white = rng.normal(0, 1, n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    shape = 1.0 / np.sqrt(np.maximum(freqs, 20.0))
    shape *= 1.0 / (1.0 + (freqs / 900.0) ** 2)      # خنق العالي
    shape[freqs < 40] = 0.0
    x = np.fft.irfft(spec * shape, n)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def _room_ir(rng, rt60=0.5):
    """استجابة غرفة: مباشر + انعكاسات مبكرة + ذيل أسي متناقص."""
    dur = 0.7
    n = int(dur * SR)
    ir = np.zeros(n)
    ir[0] = 1.0
    for delay_ms, g in ((23, 0.25), (41, 0.20), (67, 0.14), (97, 0.10),
                        (131, 0.07)):
        ir[int(delay_ms * SR / 1000)] += g * rng.choice([-1, 1])
    t = np.arange(n) / SR
    tail = rng.normal(0, 1, n) * np.exp(-6.91 * t / rt60)
    tail[:int(0.03 * SR)] = 0.0
    # تطبيع الذيل لطاقة معلنة نسبة للمباشر
    tail *= 0.38 / (np.sqrt(np.sum(tail ** 2)) + 1e-12)
    return ir + tail


def _fft_convolve(x, ir):
    n = len(x) + len(ir) - 1
    nfft = 1 << int(np.ceil(np.log2(n)))
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)
    return y[:len(x)]


def apply_realistic(clean, words, seed, snr_db=13.0, hum_db=-34.0,
                    rt60=0.5, level_var=True, gain_range=(0.55, 1.15),
                    wander=0.10):
    """يحوّل النظيف إلى واقعي بنفس التوقيت؛ يعيد (عينات، قياسات)."""
    rng = np.random.default_rng(seed + 4242)
    n = len(clean)
    x = clean.copy()
    gains = []
    if level_var:
        gain = np.ones(n)
        utts = sorted(set(w["utt"] for w in words))
        for u in utts:
            ws = [w for w in words if w["utt"] == u]
            g = float(rng.uniform(*gain_range))
            gains.append(round(g, 3))
            s0 = max(0, int((ws[0]["start"] - 0.15) * SR))
            s1 = min(n, int((ws[-1]["end"] + 0.15) * SR))
            ramp = int(0.12 * SR)
            seg = np.full(s1 - s0, g)
            if len(seg) > 2 * ramp:
                seg[:ramp] = np.linspace(1.0, g, ramp)
                seg[-ramp:] = np.linspace(g, 1.0, ramp)
            gain[s0:s1] = seg
        t = np.arange(n) / SR
        gain *= 1.0 + wander * np.sin(2 * np.pi * 0.07 * t + rng.uniform(0, 6))
        x = x * gain
    wet = _fft_convolve(x, _room_ir(rng, rt60=rt60))
    speech_mask = np.zeros(n, bool)
    for w in words:
        speech_mask[int(w["start"] * SR):int(w["end"] * SR)] = True
    speech_rms = float(np.sqrt(np.mean(wet[speech_mask] ** 2)))
    noise = _pink_room_noise(n, rng) * speech_rms * 10 ** (-snr_db / 20)
    t = np.arange(n) / SR
    hum = np.zeros(n)
    for f, g in ((50, 1.0), (100, 0.6), (150, 0.35), (200, 0.2)):
        hum += g * np.sin(2 * np.pi * f * t + rng.uniform(0, 6))
    hum /= np.sqrt(np.mean(hum ** 2))
    hum *= speech_rms * 10 ** (hum_db / 20)
    y = wet + noise + hum
    peak = np.abs(y).max()
    scale = 0.85 / peak if peak > 0.85 else 1.0
    y = y * scale
    meta = {"snr_target_db": snr_db, "hum_db_rel_speech": hum_db,
            "rt60_s": rt60, "sentence_gains": gains,
            "level_var": level_var, "peak_scale": round(float(scale), 4)}
    return y.astype(np.float64), meta


def make_realistic(seed=20261220, sentences=None, snr_db=13.0):
    sentences = sentences or SENTENCES
    words, total = build_utterances(sentences, seed)
    clean = synth_formant(words, total, seed)
    realistic, layer = apply_realistic(clean, words, seed, snr_db=snr_db)
    return {"clean": clean, "realistic": realistic, "words_ref": words,
            "script": "\n".join(sentences), "duration": round(total, 3),
            "layer": layer, "seed": seed}


# =====================================================================
# تنظيف قبلي للمحاذاة: شقوق همهمة + بوابة طيفية + كبت ذيل صدى
# + تسوية مستوى + موسّع هابط. بلا إزاحة زمنية.
# =====================================================================
def _stft(x, nfft=512, hop=128):
    win = np.hanning(nfft)
    frames = []
    for s in range(0, max(1, len(x) - nfft + 1), hop):
        frames.append(np.fft.rfft(x[s:s + nfft] * win, nfft))
    if not frames:
        frames = [np.fft.rfft(np.pad(x, (0, nfft - len(x))) * win, nfft)]
    return np.array(frames).T, win          # (freq, time)


def _istft(spec, win, hop, length):
    nfft = (spec.shape[0] - 1) * 2
    out = np.zeros(length + nfft)
    norm = np.zeros(length + nfft)
    for i in range(spec.shape[1]):
        s = i * hop
        frame = np.fft.irfft(spec[:, i], nfft) * win
        out[s:s + nfft] += frame
        norm[s:s + nfft] += win ** 2
    norm[norm < 1e-8] = 1.0
    return (out / norm)[:length]


def _smooth_time(a, k):
    if k <= 1:
        return a
    ker = np.ones(k) / k
    return np.apply_along_axis(lambda m: np.convolve(m, ker, mode="same"),
                               1, a)


def enhance_for_alignment(samples, sr=SR, gate_alpha=0.7, gate_floor=0.12,
                          dereverb=0.0, rt60_est=0.5, expander=0.4,
                          level=True):
    """تنظيف للمحاذاة فقط. يعيد (عينات بنفس الطول، meta قياسات)."""
    x = np.asarray(samples, dtype=np.float64).copy()
    n = len(x)
    if n < 1024 or not np.any(x):
        return x, {"method": "enhance_noop_short"}
    nfft, hop = 512, 128
    spec, win = _stft(x, nfft, hop)
    freqs = np.fft.rfftfreq(nfft, 1 / sr)
    power = np.abs(spec) ** 2

    # 1) تمرير عالٍ ناعم + شقوق همهمة ضيقة
    hp = 1.0 / (1.0 + np.exp(-(freqs - 70.0) / 12.0))
    notch = np.ones_like(freqs)
    for f0 in (50, 100, 150, 200, 250):
        notch *= 1.0 - 0.92 * np.exp(-0.5 * ((freqs - f0) / 4.0) ** 2)
    base_gain = (hp * notch)[:, None]

    # 2) تقدير ضجيج بإحصاء الحد الأدنى عبر الزمن (نافذة ~1.2ث)
    #    min-statistics: أدنى قيمة ممهّدة × تعويض انحياز
    win_frames = max(5, int(1.2 * sr / hop))
    padded = np.pad(power, ((0, 0), (win_frames // 2, win_frames // 2)),
                    mode="edge")
    noise_psd = np.empty_like(power)
    # حد أدنى منزلق تقريبي بخطوات (كافٍ وسرعته مقبولة)
    step = max(1, win_frames // 6)
    mins = []
    for s in range(0, padded.shape[1] - win_frames + 1, step):
        mins.append(padded[:, s:s + win_frames].min(axis=1))
    mins = np.array(mins).T                      # (freq, blocks)
    block_t = np.arange(mins.shape[1]) * step
    for f in range(power.shape[0]):
        noise_psd[f] = np.interp(np.arange(power.shape[1]), block_t,
                                 mins[f])
    noise_psd *= 2.2                            # تعويض انحياز الحد الأدنى
    noise_psd = _smooth_time(noise_psd, 5)

    # 3) كبت ذيل صدى تقريبي: طاقة ماضية متناقصة أسيًا (بعد 60ms)
    #    late[t] = γ · decay^{Δ} · smoothed_power[t-Δ] متراكمًا
    frame_dt = hop / sr
    decay = math.exp(-6.91 * frame_dt / max(rt60_est, 0.1))
    delay = max(1, int(0.060 / frame_dt))
    smoothed = _smooth_time(power, 3)
    late = np.zeros_like(power)
    acc = np.zeros(power.shape[0])
    for i in range(power.shape[1]):
        src = smoothed[:, i - delay] if i >= delay else np.zeros_like(acc)
        acc = decay * acc + (1 - decay) * src
        late[:, i] = dereverb * acc
    # لا نكبت حيث الإشارة الحالية أقوى بكثير من الذيل (بداية كلمة)
    late = np.minimum(late, 0.85 * power)

    # 4) كسب وينر مشترك (ضجيج + ذيل) بأرضية وتمهيد زمني/ترددي
    unwanted = gate_alpha * noise_psd + late
    gain = np.maximum(gate_floor, 1.0 - unwanted / (power + 1e-12))
    gain = _smooth_time(gain, 3)
    gain = np.apply_along_axis(
        lambda m: np.convolve(m, np.ones(3) / 3, mode="same"), 0, gain)
    gain = np.clip(gain, gate_floor, 1.0) * base_gain
    y = _istft(spec * gain, win, hop, n)

    # 5) تسوية مستوى بطيئة مقصوصة (±7dB) من RMS منزلق 0.8ث
    frame = int(0.02 * sr)
    nf = max(1, n // frame)
    rms = np.sqrt(np.mean(y[:nf * frame].reshape(nf, frame) ** 2, axis=1)
                  + 1e-12)
    ker = np.ones(41) / 41
    slow = np.convolve(np.pad(rms, 20, mode="edge"), ker, mode="valid")
    target = np.percentile(slow, 75)
    g_frame = np.clip(target / np.maximum(slow, 1e-6),
                      10 ** (-7 / 20), 10 ** (7 / 20))
    # لا رفع في الصمت العميق (حتى لا يعود الضجيج): خفّف الرفع تحت العتبة
    quiet = slow < 0.25 * target
    g_frame[quiet] = np.minimum(g_frame[quiet], 1.0)
    g_frame = np.convolve(np.pad(g_frame, 5, mode="edge"),
                          np.ones(11) / 11, mode="valid")
    gain_t = np.repeat(g_frame, frame)
    gain_t = np.pad(gain_t, (0, n - len(gain_t)), mode="edge")
    if level:
        y = y * gain_t

    # 6) موسّع هابط: ما تحت أرضية تكيفية يُخفَض أكثر (عمق فجوات)
    rms2 = np.sqrt(np.mean(y[:nf * frame].reshape(nf, frame) ** 2, axis=1)
                   + 1e-12)
    floor_db = 20 * np.log10(np.percentile(rms2, 12) + 1e-12)
    lvl_db = 20 * np.log10(rms2 + 1e-12)
    thr_db = floor_db + 9.0
    exp_gain_db = np.where(lvl_db < thr_db,
                           np.maximum(-14.0, (lvl_db - thr_db) * expander), 0.0)
    eg = 10 ** (exp_gain_db / 20)
    eg = np.convolve(np.pad(eg, 2, mode="edge"), np.ones(5) / 5,
                     mode="valid")
    eg_t = np.repeat(eg, frame)
    eg_t = np.pad(eg_t, (0, n - len(eg_t)), mode="edge")
    y = y * eg_t

    peak = np.abs(y).max()
    if peak > 0.95:
        y *= 0.95 / peak
    meta = {"method": "notch+minstat_gate+dereverb_tail+level+expander",
            "gate_alpha": gate_alpha, "gate_floor": gate_floor,
            "dereverb": dereverb, "rt60_est": rt60_est,
            "floor_db": round(float(floor_db), 2),
            "peak": round(float(np.abs(y).max()), 4)}
    return y, meta


# =====================================================================
# قياسات ومحاذاة
# =====================================================================
def _mae_start(words, ref):
    errs = [abs(w["start"] - r["start"]) for w, r in zip(words, ref)]
    return {"mae_start_s": round(float(np.mean(errs)), 4),
            "median_start_s": round(float(np.median(errs)), 4),
            "max_start_s": round(float(np.max(errs)), 4),
            "within_100ms": round(float(np.mean(np.array(errs) <= 0.1)), 3)}


def _snr_vs_clean(est, clean, words_ref):
    """SNR مقابل النظيف بكسب أمثل لكل جملة (يعزل تفاوت المستوى)."""
    a, b = np.asarray(est), np.asarray(clean)
    m = min(len(a), len(b))
    a, b = a[:m], b[:m]
    sig = noi = 0.0
    for u in sorted(set(w["utt"] for w in words_ref)):
        ws = [w for w in words_ref if w["utt"] == u]
        s0, s1 = int(ws[0]["start"] * SR), int(ws[-1]["end"] * SR)
        aa, bb = a[s0:s1], b[s0:s1]
        g = float(np.dot(aa, bb) / (np.dot(bb, bb) + 1e-12))
        sig += float(np.sum((g * bb) ** 2))
        noi += float(np.sum((aa - g * bb) ** 2))
    return round(float(10 * np.log10(sig / max(noi, 1e-15))), 2)


def derive_sentence_anchors(samples, sentences):
    """مراسٍ جمل من أطول وقفات الصمت إن أمكن فصل الجمل بها.

    عتبة تكيفية (أرضية p10 + 0.4×المدى)؛ حدود مرشحة صمت >=120ms
    تُختار الأطول أولًا (حدود الجمل أطول وقفات الراوي عادة) بفصل
    >=0.8ث حتى عدد الجمل-1، فلا يكسر تقسيمٌ زائد داخل جملة المراسٍ.
    إن نقصت الحدود لا اختراع: None مع تقرير.
    """
    x = np.asarray(samples, dtype=np.float64)
    frame = int(0.02 * SR)
    nf = len(x) // frame
    need = len(sentences) - 1
    if nf < 50 or need < 1:
        return None, {"segments_found": 0, "sentences": len(sentences)}
    rms = np.sqrt(np.mean(x[:nf * frame].reshape(nf, frame) ** 2, axis=1)
                  + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    floor, peak = np.percentile(db, 10), np.percentile(db, 90)
    # أرضية المنظّف عميقة جدًا فتخدع النسبة؛ سقف peak-20 يحميها
    thr = max(floor + 0.4 * (peak - floor), peak - 20.0)
    quiet = db < thr
    runs, i = [], 0
    while i < nf:
        if quiet[i]:
            j = i
            while j + 1 < nf and quiet[j + 1]:
                j += 1
            dur = (j + 1 - i) * 0.02
            if dur >= 0.12:
                depth = float(thr - np.median(db[i:j + 1]))
                runs.append({"start": i * 0.02, "end": (j + 1) * 0.02,
                             "dur": dur, "score": dur * (1 + depth / 20)})
            i = j + 1
        else:
            i += 1
    # دمج فترات صمت تفصلها نبضة ضجيج قصيرة (<150ms) في حدّ واحد
    merged_runs = []
    for r in runs:
        if merged_runs and r["start"] - merged_runs[-1]["end"] <= 0.15:
            prev = merged_runs[-1]
            prev["end"] = r["end"]
            prev["dur"] = prev["end"] - prev["start"]
            prev["score"] = max(prev["score"], r["score"]) + prev["dur"]
        else:
            merged_runs.append(dict(r))
    runs = merged_runs
    # استبعاد قيادي/ذيلي (ليسا حدّي جملتين)
    total = nf * 0.02
    cand = [r for r in runs if r["start"] > 0.3 and r["end"] < total - 0.3]
    chosen = []
    for r in sorted(cand, key=lambda r: -r["score"]):
        mid = (r["start"] + r["end"]) / 2
        if all(abs(mid - (c["start"] + c["end"]) / 2) >= 0.8
               for c in chosen):
            chosen.append(r)
        if len(chosen) == need:
            break
    info = {"segments_found": len(chosen) + 1 if len(chosen) == need else 0,
            "boundaries_found": len(chosen), "boundaries_needed": need,
            "sentences": len(sentences),
            "floor_db": round(float(floor), 2),
            "threshold_db": round(float(thr), 2)}
    if len(chosen) != need:
        return None, info
    chosen.sort(key=lambda r: r["start"])
    edges = [(0.0, chosen[0]["start"])]
    for a, b in zip(chosen, chosen[1:]):
        edges.append((a["end"], b["start"]))
    edges.append((chosen[-1]["end"], total))
    if any(b - a < 0.4 for a, b in edges):
        return None, {**info, "segments_found": 0,
                      "rejected": "مقطع جملة أقصر من 0.4ث"}
    info["segments"] = [(round(a, 3), round(b, 3)) for a, b in edges]
    anchors = [{"text": text, "start": max(0.0, a - 0.03),
                "end": b + 0.05}
               for text, (a, b) in zip(sentences, edges)]
    return anchors, info


def align_samples(script_text, samples, use_anchors=True):
    """محاذاة عينات: مراسٍ جمل مشتقة من VAD إن أمكن، وإلا عالمية.
    نوافذ آمنة لا تنهار عند مرساة مضللة (تناسب معلن أخيرًا)."""
    cont = _continuous()
    sentences = [ln.strip() for ln in script_text.splitlines() if ln.strip()]
    if len(sentences) <= 1:
        sentences = [script_text]
    anchors, info = (derive_sentence_anchors(samples, sentences)
                     if use_anchors else (None, {}))
    if anchors:
        words, per = [], []
        for si, a in enumerate(anchors):
            s0 = max(0, int(a["start"] * SR))
            s1 = min(len(samples), int(a["end"] * SR))
            sub, smeta = _align_window_safe(
                cont, a["text"].split(), np.asarray(samples)[s0:s1],
                a["start"])
            for w in sub:
                w = dict(w)
                w["start"] = round(w["start"] + a["start"], 3)
                w["end"] = round(w["end"] + a["start"], 3)
                w["sent"] = si
                words.append(w)
            per.append(smeta.get("method"))
        meta = {"method": "vad_sentence_anchored", "per_sentence": per,
                "anchors_info": info}
    else:
        words, meta = _align_window_safe(cont, script_text.split(),
                                         np.asarray(samples), 0.0)
        meta = dict(meta)
        meta["anchors_info"] = info
        meta["anchors_rejected"] = "عدد مقاطع VAD لا يطابق الجمل"
    words, repair = cont._spliced().repair_word_timing(
        words, duration=len(samples) / SR)
    meta["timing_repair"] = repair
    return words, meta


def align_realistic(audio_path=None, script_text=None, anchors=None,
                    enhance=True):
    """نفس عقد align_caption_words_continuous مع حارس خام/منظّف.

    المراسٍ الخارجية إن طابقت السكربت تمر للحارس؛ وإلا مراسٍ مشتقة
    أو زائفة من الوقفات. الحارس يختار بثقة معلنة لكل جملة فلا يضر
    التنظيف العالمية ولا جملة بعينها. meta يعلن كل قرار."""
    if not audio_path or not script_text:
        raise ValueError("يلزم audio_path + script_text")
    fix = _fix()
    samples = np.asarray(fix.decode_audio_mono_16k(audio_path),
                         dtype=np.float64)
    duration = len(samples) / SR
    anchors_ext = None
    meta_extra = {}
    if anchors:
        anchor_words = []
        for a in anchors:
            anchor_words += a["text"].split()
        if [w.replace("**", "") for w in anchor_words] == \
                [w.replace("**", "") for w in script_text.split()]:
            anchors_ext = anchors
        else:
            meta_extra["anchors_rejected"] = "نص المراسٍ لا يطابق السكربت"
    if enhance:
        words, gmeta, _detail = align_with_guard(
            script_text, samples, anchors_ext=anchors_ext)
        meta = {**meta_extra, **gmeta,
                "enhancement": gmeta["enhancement"]}
    else:
        cand = align_candidate(script_text, samples, anchors_ext)
        words = cand["words"]
        meta = {**meta_extra, "method": "raw_candidate_no_enhance",
                "anchor_kind": cand["meta"]["anchor_kind"],
                "confidence": cand["meta"]["confidence"],
                "enhancement": {"enhanced": False},
                "timing_repair": cand["meta"]["timing_repair"]}
    meta.update({"audio_duration": round(duration, 3),
                 "forced_aligner_available": False,
                 "note": "حارس خام/منظّف بثقة معلنة؛ تنظيف للمحاذاة "
                         "فقط لا لصوت النشر؛ ليست محاذاة قسرية "
                         "فونيمية ولا توقيت ASR"})
    return words, meta


def compare_three(seed=20261220, snr_db=13.0):
    """نظيف / واقعي بلا تحسين / واقعي بالتحسين على نفس المرجع."""
    data = make_realistic(seed=seed, snr_db=snr_db)
    ref, script = data["words_ref"], data["script"]
    cont = _continuous()
    out = {"seed": seed, "words": len(ref),
           "duration": data["duration"], "layer": data["layer"]}
    enhanced, em = enhance_for_alignment(data["realistic"])
    for name, samples in (("clean", data["clean"]),
                          ("realistic_raw", data["realistic"]),
                          ("realistic_enhanced", enhanced)):
        words, meta = align_samples(script, samples)
        words_g, _mg = align_samples(script, samples, use_anchors=False)
        gate = cont.gap_structure(script.split(), samples)
        out[name] = {**_mae_start(words, ref),
                     "mae_global_s": _mae_start(words_g, ref)["mae_start_s"],
                     "segments_found": meta.get("anchors_info", {})
                     .get("segments_found"),
                     "method": meta.get("method"),
                     "gate_decision": gate.get("decision"),
                     "gap_depth_db": gate.get("gap_depth_db"),
                     "snr_vs_clean_db": _snr_vs_clean(samples, data["clean"],
                                                      ref)}
    out["enhancement"] = em
    return out


# =====================================================================
# خام تدريب أصعب: محاولات + تعثر + صمت + ضجيج/صدى + سواد قصير
# =====================================================================
HARD_PLAN = [
    ("في تلك الليلة سمعت صوتا غريبا خلف", "propose_cut_retake", 0.9),
    ("في تلك الليلة سمعت صوتا غريبا خلف الباب القديم", "keep", 0.6),
    ("اقتربت ببطء وقلبي يدق بسرعة لم أعهدها من قبل", "keep", 3.6),
    ("ناديت باسم أخي مرتين فلم يجبني أحد", "propose_cut_retake", 0.8),
    ("ناديت على أخي مرتين وما رد علي أحد أبدا", "keep", 0.5),
    ("ثم تحرك الظل الطويل الظل الطويل قرب النافذة المكسورة",
     "keep_stumble_review", 0.6),
    ("سمعت همسا خفيفا يردد اسمي من داخل الغرفة المغلقة", "keep", 2.8),
    ("وفجأة انطفأ الضوء كله وساد صمت ثقيل مخيف", "keep", 0.5),
    ("ركضت نحو الدرج وأنا أتعثر في الظلام الدامس", "keep", 0.0),
]


def _build_hard_words(seed, lead=1.2, plan=None, word_gap=(0.0, 0.045)):
    rng = np.random.default_rng(seed + 99)
    words, utts, t = [], [], lead
    for ui, (text, kind, pause) in enumerate(plan or HARD_PLAN):
        rate = float(rng.uniform(0.85, 1.25))
        start = t
        for wi, word in enumerate(text.split()):
            ns = _syllables(word, rng)
            syl = [max(0.09, 0.185 * rate * float(np.exp(rng.normal(0, 0.16))))
                   for _ in range(ns)]
            dur = sum(syl)
            words.append({"word": word, "start": round(t, 3),
                          "end": round(t + dur, 3), "sent": ui, "utt": ui,
                          "syl_durs": syl, "rate": rate,
                          "first_in_sent": wi == 0})
            t += dur
            if wi < len(text.split()) - 1:
                t += float(rng.uniform(*word_gap))
        utts.append({"index": ui, "text": text, "kind": kind,
                     "start": round(start, 3), "end": round(t, 3),
                     "pause_after": pause})
        t += pause
    return words, utts, t + 0.8


def write_wav(path, samples, sr=SR):
    pcm = np.clip(np.asarray(samples) * 32767, -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def make_hard_raw(outdir, seed=20261221):
    os.makedirs(outdir, exist_ok=True)
    words, utts, total = _build_hard_words(seed)
    clean = synth_formant(words, total, seed)
    realistic, layer = apply_realistic(clean, words, seed, snr_db=12.0,
                                       hum_db=-32.0, rt60=0.55)
    enhanced, em = enhance_for_alignment(realistic)
    black_start = round(utts[5]["start"] - 0.3, 3)
    black = {"start": black_start, "end": round(black_start + 2.0, 3)}
    paths = {}
    for name, samples in (("خام-أصعب-نظيف.wav", clean),
                          ("خام-أصعب-واقعي.wav", realistic),
                          ("خام-أصعب-منظّف-للمحاذاة.wav", enhanced)):
        p = os.path.join(outdir, name)
        write_wav(p, samples)
        paths[name] = p
    video = os.path.join(outdir, "خام-أصعب.mp4")
    vf = (f"testsrc2=size=360x640:rate=30:duration={total:.3f},"
          f"eq=brightness=-0.32:saturation=0.35,"
          f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:"
          f"enable='between(t,{black['start']},{black['end']})'")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", vf,
           "-i", paths["خام-أصعب-واقعي.wav"], "-shortest",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", video]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg hard raw failed: {r.stderr[-500:]}")
    manifest = {"seed": seed, "duration": round(total, 3),
                "utterances": utts, "black_span": black,
                "layer": layer, "enhancement": em,
                "words_ref": [{k: w[k] for k in
                               ("word", "start", "end", "utt")}
                              for w in words],
                "note": "خام مركّب أصعب ببيان مرجعي؛ لا راوٍ حقيقي، "
                        "والاقتراحات لا تُنفَّذ آليًا"}
    with open(os.path.join(outdir, "بيان-الخام-الأصعب.json"), "w",
              encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return {"manifest": manifest, "clean": clean, "realistic": realistic,
            "enhanced": enhanced, "video": video, "paths": paths,
            "words_ref": words}


def propose_silence_cuts(samples, sr=SR, min_silence=0.9, keep=0.25,
                         merge_burst_s=0.5):
    """اقتراح قص صمت طويل فقط (إبقاء keep عند الطرفين). لا حذف آلي.
    صمت تقطعه دفقة خافتة قصيرة (نَفَس/ابتلاع) يُدمج ولا يضيع."""
    x = np.asarray(samples, dtype=np.float64)
    frame = int(0.02 * sr)
    nf = len(x) // frame
    rms = np.sqrt(np.mean(x[:nf * frame].reshape(nf, frame) ** 2, axis=1)
                  + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    floor = np.percentile(db, 10)
    peak_ref = np.percentile(db, 90)
    thr = max(floor + 0.35 * (peak_ref - floor), peak_ref - 18.0)
    quiet = db < thr
    if merge_burst_s > 0:
        q = quiet.copy()
        i = 0
        while i < nf:
            if not q[i]:
                j = i
                while j + 1 < nf and not q[j + 1]:
                    j += 1
                if (j + 1 - i) * 0.02 <= merge_burst_s and \
                        float(db[i:j + 1].max()) < peak_ref - 12.0 and \
                        i > 0 and j + 1 < nf:
                    q[i:j + 1] = True
                i = j + 1
            else:
                i += 1
        quiet = q
    spans, i = [], 0
    while i < nf:
        if quiet[i]:
            j = i
            while j + 1 < nf and quiet[j + 1]:
                j += 1
            s, e = i * 0.02, (j + 1) * 0.02
            if e - s >= min_silence:
                spans.append({
                    "type": "silence_trim", "start": round(s, 3),
                    "end": round(e, 3), "duration": round(e - s, 3),
                    "proposed_cut": {"start": round(s + keep, 3),
                                     "end": round(max(s + keep, e - keep), 3)},
                    "keep_each_side_s": keep,
                    "auto_delete": False, "needs_human_approval": True,
                    "action": "propose_cut"})
            i = j + 1
        else:
            i += 1
    return spans, {"floor_db": round(float(floor), 2),
                   "threshold_db": round(float(thr), 2)}


def detect_black_spans(video, min_dur=0.5):
    """سواد عبر ffmpeg blackdetect؛ اقتراح تغطية/قص باعتماد بشري."""
    cmd = ["ffmpeg", "-i", video, "-vf",
           f"blackdetect=d={min_dur}:pix_th=0.10", "-an", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    spans = []
    for line in r.stderr.splitlines():
        if "black_start:" in line:
            parts = {}
            for tok in line.split("black_")[1:]:
                k, _, v = tok.partition(":")
                try:
                    parts[k.strip()] = float(v.split()[0])
                except (ValueError, IndexError):
                    pass
            if "start" in parts and "end" in parts:
                spans.append({
                    "type": "black_span", "start": round(parts["start"], 3),
                    "end": round(parts["end"], 3),
                    "duration": round(parts.get("duration",
                                                parts["end"] - parts["start"]), 3),
                    "action": "propose_cover_or_cut",
                    "auto_delete": False, "needs_human_approval": True,
                    "note": "لا grain لإخفاء السواد؛ قص أو تغطية معتمدة"})
    return spans


def _union_seconds(intervals):
    if not intervals:
        return 0.0
    iv = sorted(intervals)
    total, cs, ce = 0.0, iv[0][0], iv[0][1]
    for s, e in iv[1:]:
        if s > ce:
            total += ce - cs
            cs, ce = s, e
        else:
            ce = max(ce, e)
    return total + ce - cs


def run_hard_raw(outdir, seed=20261221):
    data = make_hard_raw(outdir, seed=seed)
    man, ref = data["manifest"], data["words_ref"]
    script = "\n".join(u["text"] for u in man["utterances"])
    results = {}
    for name, samples in (("clean", data["clean"]),
                          ("realistic_raw", data["realistic"]),
                          ("realistic_enhanced", data["enhanced"])):
        words, meta = align_samples(script, samples)
        results[name] = {**_mae_start(words, ref), "method": meta.get("method")}
        if name == "realistic_enhanced":
            aligned = words
    sentences, pos = [], 0
    for u in man["utterances"]:
        k = len(u["text"].split())
        ws = aligned[pos:pos + k]
        pos += k
        sentences.append({"start": ws[0]["start"], "end": ws[-1]["end"],
                          "text": u["text"],
                          "words": [{"word": w["word"], "start": w["start"],
                                     "end": w["end"]} for w in ws]})
    det = _retakes().detect_retakes(sentences)
    if isinstance(det, tuple):
        proposals, flags = det[0], det[1] if len(det) > 1 else []
    else:
        proposals = det.get("proposals", [])
        flags = det.get("review_flags", [])
    expected_cut = {u["index"] for u in man["utterances"]
                    if u["kind"] == "propose_cut_retake"}
    proposed_first = {p["first_index"] for p in proposals
                      if p.get("action") == "propose_cut"
                      and p.get("first_index") != p.get("second_index")}
    stumble_proposed = any(p.get("first_index") == p.get("second_index") == 5
                           for p in proposals)
    silence, sil_meta = propose_silence_cuts(data["enhanced"])
    silence_raw, _ = propose_silence_cuts(data["realistic"])
    black = detect_black_spans(data["video"])
    long_pauses = [(u["end"], u["end"] + u["pause_after"])
                   for u in man["utterances"] if u["pause_after"] >= 2.5]
    long_pauses.append((0.0, man["utterances"][0]["start"]))
    sil_hit = sum(1 for s, e in long_pauses
                  if any(p["start"] < e and p["end"] > s for p in silence))
    b = man["black_span"]
    black_hit = any(p["start"] < b["end"] and p["end"] > b["start"]
                    for p in black)
    cut_intervals = [(p["cut"]["start"], p["cut"]["end"])
                     for p in proposals if p.get("cut")]
    cut_intervals += [(p["proposed_cut"]["start"], p["proposed_cut"]["end"])
                      for p in silence]
    proposed_removed = _union_seconds(cut_intervals)
    keep_dur = sum(u["end"] - u["start"] for u in man["utterances"]
                   if u["kind"] != "propose_cut_retake")
    evaluation = {
        "alignment": results,
        "retakes": {"expected_cut_indices": sorted(expected_cut),
                    "proposed_first_indices": sorted(proposed_first),
                    "tp": len(expected_cut & proposed_first),
                    "fp": len(proposed_first - expected_cut),
                    "fn": len(expected_cut - proposed_first),
                    "flags": len(flags),
                    "stumble_proposed_cut": stumble_proposed},
        "silence": {"long_pauses_expected": len(long_pauses),
                    "detected_on_enhanced": len(silence),
                    "detected_on_raw": len(silence_raw),
                    "long_pauses_hit": sil_hit, "meta": sil_meta},
        "black": {"expected": b, "detected": black, "hit": black_hit},
        "duration": {"raw": man["duration"],
                     "if_all_proposals_approved": round(
                         man["duration"] - proposed_removed, 3),
                     "ideal_keep_speech_only": round(keep_dur, 3),
                     "note": "المعتمد يشمل وقفات قصيرة متبقية؛ "
                             "لا تنفيذ بلا اعتماد بشري"},
        "auto_delete_anywhere": any(
            p.get("auto_delete") for p in proposals + silence + black),
    }
    report = {"manifest": man, "sentences_aligned": sentences,
              "retake_proposals": proposals, "retake_flags": flags,
              "silence_proposals": silence, "black_proposals": black,
              "evaluation": evaluation}
    with open(os.path.join(outdir, "اقتراحات-وتقييم-الخام-الأصعب.json"),
              "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    return report


def _band_noise(n, rng, lo=400.0, hi=3500.0):
    white = rng.normal(0, 1, n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    shape = np.exp(-0.5 * (np.log(np.maximum(freqs, 20.0) / 1200.0)
                           / 0.85) ** 2)
    shape[(freqs < lo) | (freqs > hi)] *= 0.15
    x = np.fft.irfft(spec * shape, n)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def _add_event(y, sig, start_s):
    s0 = int(start_s * SR)
    s1 = min(len(y), s0 + len(sig))
    if s0 < len(y) and s1 > max(s0, 0):
        y[max(s0, 0):s1] += sig[max(0, -s0):max(0, -s0) + (s1 - max(s0, 0))]
    return y


def apply_harder(clean, words, seed, snr_db=9.0, hum_db=-28.0, rt60=0.7):
    """واقعي أصعب: ضجيج/ريفيرب/همهمة أقوى + تفاوت أوسع + أنفاس
    وابتلاع/طقطقة في الوقفات ببيان أحداث معلوم التوقيت."""
    rng = np.random.default_rng(seed + 31337)
    y, layer = apply_realistic(clean, words, seed, snr_db=snr_db,
                               hum_db=hum_db, rt60=rt60,
                               gain_range=(0.40, 1.30), wander=0.16)
    y = y.copy()
    speech_mask = np.zeros(len(y), bool)
    for w in words:
        speech_mask[int(w["start"] * SR):int(w["end"] * SR)] = True
    speech_rms = float(np.sqrt(np.mean(y[speech_mask] ** 2))) or 0.1
    # وقفات بين الجمل من المرجع
    utts = sorted(set(w["utt"] for w in words))
    spans = []
    for u in utts:
        ws = [w for w in words if w["utt"] == u]
        spans.append((ws[0]["start"], ws[-1]["end"]))
    pauses = [(0.05, spans[0][0])] + \
        [(spans[i][1], spans[i + 1][0]) for i in range(len(spans) - 1)]
    events = []
    for pi, (ps, pe) in enumerate(pauses):
        dur = pe - ps
        if dur < 0.30:
            continue
        # نَفَس قبل أغلب الجمل: ينتهي قرب البداية وقد يلامسها
        if pi == 0 or rng.random() < 0.75:
            blen = float(rng.uniform(0.22, min(0.50, dur * 0.8)))
            overlap = float(rng.uniform(-0.10, 0.06))  # + يلامس الكلام
            b_end = pe + overlap
            b_start = max(ps + 0.03, b_end - blen)
            n = max(1, int((b_end - b_start) * SR))
            env = np.clip(np.sin(np.pi * np.arange(n) / max(n - 1, 1)),
                          0.0, None) ** 1.5
            rel = float(rng.uniform(-15.0, -9.0))
            sig = _band_noise(n, rng) * env * speech_rms * 10 ** (rel / 20)
            _add_event(y, sig, b_start)
            events.append({"type": "breath", "start": round(b_start, 3),
                           "end": round(b_end, 3), "rel_db": round(rel, 1),
                           "overlaps_speech_s": round(max(0.0, overlap), 3)})
        # ابتلاع/طقطقة في وقفة أطول، بعيدًا عن طرفي الكلام قليلًا
        if dur >= 0.65 and rng.random() < 0.55:
            t0 = ps + float(rng.uniform(0.12, max(0.13, dur - 0.35)))
            kind = "swallow" if rng.random() < 0.6 else "mouth_click"
            if kind == "swallow":
                n = int(0.22 * SR)
                tt = np.arange(n) / SR
                f = 140.0 * np.exp(-tt * 4.0) + 55.0
                thump = np.sin(2 * np.pi * np.cumsum(f) / SR) \
                    * np.exp(-tt * 16.0)
                click = _band_noise(int(0.03 * SR), rng, 900, 5000) \
                    * np.hanning(int(0.03 * SR))
                sig = np.zeros(n)
                sig[:len(click)] += 0.7 * click
                sig += 0.9 * thump
                rel = float(rng.uniform(-14.0, -10.0))
            else:
                n = int(0.035 * SR)
                sig = _band_noise(n, rng, 1200, 6000) * np.hanning(n)
                rel = float(rng.uniform(-16.0, -11.0))
            sig = sig / (np.sqrt(np.mean(sig ** 2)) + 1e-12) \
                * speech_rms * 10 ** (rel / 20)
            _add_event(y, sig, t0)
            events.append({"type": kind, "start": round(t0, 3),
                           "end": round(t0 + n / SR, 3),
                           "rel_db": round(rel, 1)})
    peak = np.abs(y).max()
    if peak > 0.92:
        y *= 0.92 / peak
    meta = {**layer, "profile": "harder", "events": events,
            "breaths": sum(1 for e in events if e["type"] == "breath"),
            "swallows_clicks": sum(1 for e in events
                                   if e["type"] != "breath")}
    return y.astype(np.float64), meta


def make_realistic_hard(seed=20261220, sentences=None):
    """أصعب: كلمات متصلة (فجوة 0..12ms) ووقفات جمل أطول للأنفاس."""
    sentences = sentences or SENTENCES
    words, total = build_utterances(sentences, seed,
                                    sent_pause=(0.45, 1.10),
                                    word_gap=(0.0, 0.012))
    clean = synth_formant(words, total, seed)
    realistic, layer = apply_harder(clean, words, seed)
    return {"clean": clean, "realistic": realistic, "words_ref": words,
            "script": "\n".join(sentences), "duration": round(total, 3),
            "layer": layer, "seed": seed, "profile": "harder"}


def timing_metrics(words, ref):
    """MAE بداية/نهاية + ملتصق/تداخل (قبل/بعد الإصلاح يقاس بنفسها)."""
    if not words or len(words) != len(ref):
        return {"error": f"عدد كلمات {len(words)} مقابل مرجع {len(ref)}"}
    es = np.array([abs(w["start"] - r["start"]) for w, r in zip(words, ref)])
    ee = np.array([abs(w["end"] - r["end"]) for w, r in zip(words, ref)])
    gaps = np.array([words[i + 1]["start"] - words[i]["end"]
                     for i in range(len(words) - 1)]) \
        if len(words) > 1 else np.array([0.0])
    starts = np.array([w["start"] for w in words])
    return {
        "mae_start_s": round(float(es.mean()), 4),
        "mae_end_s": round(float(ee.mean()), 4),
        "median_start_s": round(float(np.median(es)), 4),
        "p90_start_s": round(float(np.percentile(es, 90)), 4),
        "max_start_s": round(float(es.max()), 4),
        "within_100ms": round(float((es <= 0.1).mean()), 3),
        "glued": int((gaps <= 0.001).sum()),
        "overlap": int((gaps < -0.001).sum()),
        "overlap_total_s": round(float(-gaps[gaps < 0].sum()), 3),
        "nonmonotonic_starts": int((np.diff(starts) <= 0).sum()),
        "min_gap_s": round(float(gaps.min()), 3),
    }


def _pause_runs(samples, min_dur=0.12):
    """فترات هدوء مرشحة حدودًا (نفس عتبة derive_sentence_anchors)."""
    x = np.asarray(samples, dtype=np.float64)
    frame = int(0.02 * SR)
    nf = len(x) // frame
    if nf < 50:
        return [], {}
    rms = np.sqrt(np.mean(x[:nf * frame].reshape(nf, frame) ** 2, axis=1)
                  + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    floor, peak = np.percentile(db, 10), np.percentile(db, 90)
    thr = max(floor + 0.4 * (peak - floor), peak - 20.0)
    quiet = db < thr
    runs, i = [], 0
    while i < nf:
        if quiet[i]:
            j = i
            while j + 1 < nf and quiet[j + 1]:
                j += 1
            dur = (j + 1 - i) * 0.02
            if dur >= min_dur:
                depth = float(thr - np.median(db[i:j + 1]))
                runs.append({"start": i * 0.02, "end": (j + 1) * 0.02,
                             "dur": dur,
                             "score": dur * (1 + depth / 20)})
            i = j + 1
        else:
            i += 1
    merged = []
    for r in runs:
        if merged and r["start"] - merged[-1]["end"] <= 0.15:
            prev = merged[-1]
            prev["end"] = r["end"]
            prev["dur"] = prev["end"] - prev["start"]
            prev["score"] = max(prev["score"], r["score"]) + prev["dur"]
        else:
            merged.append(dict(r))
    total = nf * 0.02
    cand = [r for r in merged
            if r["start"] > 0.3 and r["end"] < total - 0.3]
    return cand, {"floor_db": round(float(floor), 2),
                  "threshold_db": round(float(thr), 2), "total": total}


def pseudo_anchors(samples, sentences):
    """مراسٍ زائفة عند فشل مطابقة الجمل أو سكربت أحادي السطر.

    جمل متعددة: DP يطابق حدود الجمل مع وقفات مرشحة (يجوز دمج جملتين
    في مقطع إن نقصت الوقفات) بكلفة انحراف زمني عن المتوقع من عدد
    الكلمات مكافأةً بدرجة الوقفة. سطر واحد: تقسيم الكلمات على مقاطع
    الوقفات الطويلة تناسبًا مع مدد المقاطع. يعيد (anchors, info)
    أو (None, info) إن لم توجد وقفات كافية — لا اختراع صامت."""
    cand, info = _pause_runs(samples)
    total = info.get("total", len(samples) / SR)
    if len(sentences) <= 1:
        words = sentences[0].split() if sentences else []
        if len(words) < 12 or not cand:
            return None, {**info, "pseudo": "rejected",
                          "reason": "سطر قصير أو لا وقفات؛ العالمية أنسب"}
        # DP كلمات×وقفات: مقطع 4..14 كلمة ينتهي بوقفة مرشحة، كلفة
        # انحراف مدة عن المتوقع من عدد الكلمات ناقص مكافأة الوقفة.
        # (مجموعات ثابتة الحجم تنزاح عن حدود الجمل الحقيقية مقاسًا.)
        cand_sorted = sorted(cand, key=lambda r: r["start"])
        n_words = len(words)
        inf = float("inf")
        dp = {(0, -1): 0.0}
        back = {}
        for i in range(n_words):
            for (pi, pj), cost in list(dp.items()):
                if pi != i:
                    continue
                start_t = 0.0 if pj < 0 else cand_sorted[pj]["end"]
                for k in range(4, 15):
                    if i + k > n_words:
                        break
                    exp_dur = total * k / n_words
                    k_pen = 0.2 * (k - 8.5) ** 2
                    if i + k == n_words:
                        dur = total - start_t
                        c = cost + 10.0 * abs(math.log(
                            max(dur, 0.2) / max(exp_dur, 0.2))) + k_pen
                        key = (n_words, pj)
                        if c < dp.get(key, inf):
                            dp[key] = c
                            back[key] = ((i, pj), k, None)
                    else:
                        for j, r in enumerate(cand_sorted):
                            if j <= pj or r["start"] <= start_t + 0.4:
                                continue
                            dur = r["start"] - start_t
                            c = cost + 10.0 * abs(math.log(
                                max(dur, 0.2) / max(exp_dur, 0.2))) \
                                + k_pen - 0.5 * min(r["score"], 1.2)
                            key = (i + k, j)
                            if c < dp.get(key, inf):
                                dp[key] = c
                                back[key] = ((i, pj), k, j)
        finals = [(c, key) for key, c in dp.items()
                  if key[0] == n_words]
        if not finals:
            return None, {**info, "pseudo": "rejected",
                          "reason": "لا مسار DP سطر واحد"}
        _c, key = min(finals)
        chunks = []
        while key[0] > 0:
            prev, k, j = back[key]
            start_t = 0.0 if prev[1] < 0 else cand_sorted[prev[1]]["end"]
            end_t = total if j is None else cand_sorted[j]["start"]
            chunks.append((prev[0], k, start_t, end_t))
            key = prev
        chunks.reverse()
        if len(chunks) < 2:
            return None, {**info, "pseudo": "rejected",
                          "reason": "مقطع واحد فعليًا"}
        anchors = [{"text": " ".join(words[i:i + k]),
                    "start": max(0.0, a - 0.03), "end": b + 0.05}
                   for i, k, a, b in chunks]
        return anchors, {**info, "pseudo": "single_line_word_dp",
                         "chunks": len(anchors),
                         "word_counts": [k for _i, k, _a, _b in chunks],
                         "dp_cost": round(float(_c), 3)}
    # جمل متعددة: DP تجميع صحيح — حالة (جمل منجزة، آخر حد مرشح)،
    # انتقال يضم جملة..3 جمل في مقطع ينتهي بوقفة مرشحة أو بنهاية
    # الصوت. كلفة: انحراف مدة المقطع عن المتوقع من كلماته (معدل
    # كلمات/ثانية عالمي) ناقص مكافأة درجة الوقفة، وغرامة دمج.
    cand_sorted = sorted(cand, key=lambda r: r["start"])
    n_sent = len(sentences)
    words_per = [len(x.split()) for x in sentences]
    total_words = sum(words_per)
    inf = float("inf")
    # dp[(i,j)] i جملة منجزة، آخر حد عند المرشح j (-1 بداية)
    dp = {(0, -1): 0.0}
    back = {}
    for i in range(n_sent):
        for (pi, pj), cost in list(dp.items()):
            if pi != i:
                continue
            start_t = 0.0 if pj < 0 else cand_sorted[pj]["end"]
            for k in range(1, 4):
                if i + k > n_sent:
                    break
                exp_dur = total * sum(words_per[i:i + k]) / total_words
                merge_pen = 0.9 * (k - 1)
                if i + k == n_sent:
                    dur = total - start_t
                    c = cost + 2.0 * abs(math.log(max(dur, 0.2)
                                                  / max(exp_dur, 0.2))) \
                        + merge_pen
                    key = (n_sent, pj)
                    if c < dp.get(key, inf):
                        dp[key] = c
                        back[key] = ((i, pj), k, None)
                else:
                    for j, r in enumerate(cand_sorted):
                        if j <= pj or r["start"] <= start_t + 0.4:
                            continue
                        dur = r["start"] - start_t
                        if dur < 0.4:
                            continue
                        c = cost + 2.0 * abs(math.log(
                            max(dur, 0.2) / max(exp_dur, 0.2))) \
                            + merge_pen - min(r["score"], 1.2)
                        key = (i + k, j)
                        if c < dp.get(key, inf):
                            dp[key] = c
                            back[key] = ((i, pj), k, j)
    finals = [(c, key) for key, c in dp.items() if key[0] == n_sent]
    if not finals:
        return None, {**info, "pseudo": "rejected", "reason": "لا مسار DP"}
    _c, key = min(finals)
    chunks = []
    while key[0] > 0:
        prev, k, j = back[key]
        start_t = 0.0 if prev[1] < 0 else cand_sorted[prev[1]]["end"]
        end_t = total if j is None else cand_sorted[j]["start"]
        chunks.append((prev[0], k, start_t, end_t))
        key = prev
    chunks.reverse()
    if len(chunks) < 2:
        return None, {**info, "pseudo": "rejected",
                      "reason": "مقطع واحد فعليًا"}
    anchors = [{"text": " ".join(sentences[i:i + k]),
                "start": max(0.0, a - 0.03), "end": b + 0.05}
               for i, k, a, b in chunks]
    return anchors, {**info, "pseudo": "sentence_dp",
                     "chunks": len(anchors),
                     "boundaries_used": len(chunks) - 1,
                     "boundaries_needed": n_sent - 1,
                     "dp_cost": round(float(_c), 3)}


def _duration_plausibility(words):
    """متوسط |log(مدة/متوقع)|؛ المتوقع من حروف الكلمة مطبّعًا للمجموع."""
    if not words:
        return 1.0
    lens = np.array([max(1, len([c for c in w["word"] if c.isalpha()]))
                     for w in words], float)
    durs = np.array([max(w["end"] - w["start"], 0.02) for w in words])
    expected = lens / lens.sum() * durs.sum()
    return float(np.mean(np.abs(np.log(durs / expected))))


def _acoustic_features(words, samples, offset=0.0):
    """تباين طاقة داخل الكلمات مقابل فجواتها + قوة بداية عند الحدود.
    تُقاس دائمًا على الخام (أرضية مشتركة) لا على عينات المرشح نفسه،
    وإلا كافأت الثقةُ التنظيفَ لمجرد أنه نظّف (انحياز دائري مقاس)."""
    if not words or samples is None or len(samples) < SR // 10:
        return 0.5, 0.5, {}
    frame = int(0.01 * SR)
    nf = len(samples) // frame
    rms = np.sqrt(np.mean(np.asarray(samples)[:nf * frame]
                          .reshape(nf, frame) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    inside, gaps = [], []
    for i, w in enumerate(words):
        a = int((w["start"] - offset) / 0.01)
        b = int((w["end"] - offset) / 0.01)
        inside += list(db[max(a, 0):max(b, a + 1)])
        if i + 1 < len(words):
            c = int((words[i + 1]["start"] - offset) / 0.01)
            if c > b:
                gaps += list(db[b:c])
    contrast = float(np.median(inside) - np.median(gaps)) if gaps else 6.0
    contrast_q = float(np.clip(contrast / 18.0, 0.0, 1.0))
    # قفزة طاقة عند بداية كل كلمة (بعد أولى): وسيط db[+30ms]-db[-30ms]
    jumps = []
    for w in words[1:]:
        c = int((w["start"] - offset) / 0.01)
        if 3 <= c < nf - 3:
            jumps.append(float(np.median(db[c:c + 3])
                               - np.median(db[c - 3:c])))
    jump = float(np.median(jumps)) if jumps else 0.0
    jump_q = float(np.clip((jump + 2.0) / 10.0, 0.0, 1.0))
    return contrast_q, jump_q, {"contrast_db": round(contrast, 2),
                                "onset_jump_db": round(jump, 2)}


def _sentence_confidence(words, smeta, anchor_kind, samples=None,
                         offset=0.0):
    """ثقة جملة 0..1 بمعادلة معلنة (لا صندوق أسود)."""
    method = smeta.get("method", "")
    method_q = 0.30 if "fallback" in method or "v2" in method else 1.0
    ratio = smeta.get("nuclei_pred_ratio") or smeta.get("island_ratio")
    ratio_q = 1.0 - min(1.0, abs(math.log(ratio))) if ratio else 0.6
    dpw = (smeta.get("dp_cost") or 0.0) / max(len(words), 1)
    dp_q = 1.0 / (1.0 + max(dpw, 0.0))
    dur_q = 1.0 / (1.0 + 2.0 * _duration_plausibility(words))
    conf_q = float(np.mean([w.get("confidence", 0.5) for w in words])) \
        if words else 0.0
    gaps = [words[i + 1]["start"] - words[i]["end"]
            for i in range(len(words) - 1)]
    glued_q = 1.0 - (sum(1 for g in gaps if g <= 0.001)
                     / max(len(gaps), 1))
    anchor_q = {"external": 1.0, "derived": 1.0, "pseudo": 0.72,
                "pseudo_single": 0.28, "global": 0.25}[anchor_kind]
    contrast_q, jump_q, ac = _acoustic_features(words, samples, offset)
    # أوزان مضبوطة على بذور تطوير (ارتباط الثقة بخطأ الجملة -0.65؛
    # الطريقة/النسب/كلفة DP أقوى الملامح، والصوتية على الخام ضعيفة
    # فوزنها صغير) وتُتحقق على بذور محتجزة في benchmark_harder
    score = (0.14 * anchor_q + 0.22 * method_q + 0.17 * ratio_q
             + 0.17 * dp_q + 0.12 * dur_q + 0.08 * conf_q
             + 0.02 * glued_q + 0.06 * contrast_q + 0.02 * jump_q)
    return round(float(score), 4), {
        "anchor_q": anchor_q, "method_q": method_q,
        "ratio": ratio, "ratio_q": round(ratio_q, 3),
        "dp_cost_per_word": round(float(dpw), 3),
        "duration_dev": round(_duration_plausibility(words), 3),
        "voiced_conf": round(conf_q, 3), "glued_q": round(glued_q, 3),
        "contrast_q": round(contrast_q, 3), "jump_q": round(jump_q, 3),
        **ac}


def _align_window_safe(cont, text_words, samples, offset):
    """محاذاة نافذة لا تنهار: توسيع عند الفشل ثم تناسب معلن أخيرًا."""
    samples = np.asarray(samples)
    try:
        sub, smeta = cont._align_global(text_words, samples)
        return sub, smeta
    except Exception as exc:  # نافذة صامتة/خاطئة من مرساة مضللة
        dur = len(samples) / SR
        lens = np.array([max(1, len([c for c in w if c.isalpha()]))
                         for w in text_words], float)
        edges = np.concatenate([[0.0], np.cumsum(lens / lens.sum() * dur)])
        sub = [{"word": w, "start": round(float(edges[i]), 3),
                "end": round(float(edges[i + 1]), 3),
                "confidence": 0.2, "source": "proportional_fallback"}
               for i, w in enumerate(text_words)]
        return sub, {"method": "proportional_fallback",
                     "fallback_reason": str(exc)[:160]}


def _trim_window_onset(win, ref_win):
    """قص دفقة قيادية (نَفَس/ابتلاع قبل الكلام) من نافذة جملة:
    أول إطار مصوِّت مستدام في الخام المرجعي. يعيد (win, offset_s).
    حد: بداية احتكاكية حقيقية قد تُقص جزئيًا؛ القص فقط إن تجاوزت
    الدفقة القيادية 0.25ث وتصويتها منخفض (عتبة 0.30: صيغة 0.45
    حسّنت التطوير وأضرت المحتجزة مقاسًا فاستُبدلت)."""
    try:
        _db, voiced, _vad = _fix().compute_energy_and_voiced_probability(
            np.asarray(ref_win, dtype=np.float32))
    except Exception:
        return win, 0.0
    n = len(voiced)
    first = None
    for i in range(n - 5):
        if np.sum(voiced[i:i + 5] > 0.30) >= 3:
            first = i
            break
    if first is None or first * 0.01 < 0.25:
        return win, 0.0
    cut_s = max(0.0, first * 0.01 - 0.03)
    cut = int(cut_s * SR)
    if len(win) - cut < int(0.3 * SR):
        return win, 0.0
    return win[cut:], cut_s


def align_candidate(script_text, samples, anchors_ext=None,
                    ref_samples=None, force_global=False):
    """محاذاة مرشح واحد مع ثقة لكل جملة وكلمات قبل إصلاح التوقيت."""
    cont = _continuous()
    sentences = [ln.strip() for ln in script_text.splitlines() if ln.strip()]
    if not sentences:
        sentences = [script_text]
    anchors, kind, info = None, "global", {}
    if force_global:
        anchors = None
    elif anchors_ext:
        anchors, kind = anchors_ext, "external"
    else:
        anchors, info = derive_sentence_anchors(samples, sentences)
        if anchors:
            kind = "derived"
        else:
            anchors, pinfo = pseudo_anchors(samples, sentences)
            info = {**info, **pinfo}
            if anchors:
                # مراسٍ جمل معلومة الكلمات موثوقة نسبيًا؛ سطر واحد
                # بعدد كلمات مقطع مجهول ضعيفة مقاسًا فثقتها أدنى
                kind = ("pseudo_single"
                        if str(pinfo.get("pseudo", "")).startswith(
                            "single_line") else "pseudo")
    per_sent, words_pre = [], []
    if anchors:
        for si, a in enumerate(anchors):
            s0 = max(0, int(a["start"] * SR))
            s1 = min(len(samples), int(a["end"] * SR))
            win = np.asarray(samples)[s0:s1]
            ref_win = (np.asarray(ref_samples)[s0:s1]
                       if ref_samples is not None else win)
            win, trim_s = _trim_window_onset(win, ref_win)
            base = a["start"] + trim_s
            sub, smeta = _align_window_safe(cont, a["text"].split(),
                                            win, base)
            sub = [dict(w, start=round(w["start"] + base, 3),
                        end=round(w["end"] + base, 3), sent=si)
                   for w in sub]
            if trim_s:
                smeta = {**smeta, "onset_trim_s": round(trim_s, 3)}
            conf, feats = _sentence_confidence(
                sub, smeta, kind,
                ref_win[int(trim_s * SR):] if trim_s else ref_win, base)
            per_sent.append({"sent": si, "text": a["text"],
                             "window": [round(a["start"], 3),
                                        round(a["end"], 3)],
                             "method": smeta.get("method"),
                             "confidence": conf, "features": feats,
                             "words": sub})
            words_pre += sub
    else:
        sub, smeta = _align_window_safe(cont, script_text.split(),
                                        np.asarray(samples), 0.0)
        conf, feats = _sentence_confidence(
            sub, smeta, "global",
            np.asarray(ref_samples if ref_samples is not None
                       else samples), 0.0)
        per_sent.append({"sent": 0, "text": script_text,
                         "window": [0.0, round(len(samples) / SR, 3)],
                         "method": smeta.get("method"),
                         "confidence": conf, "features": feats,
                         "words": sub})
        words_pre = list(sub)
    words, repair = cont._spliced().repair_word_timing(
        [dict(w) for w in words_pre], duration=len(samples) / SR)
    total_conf = float(np.average(
        [p["confidence"] for p in per_sent],
        weights=[max(len(p["words"]), 1) for p in per_sent]))
    meta = {"anchor_kind": kind, "anchors_info": info,
            "confidence": round(total_conf, 4),
            "per_sentence": [{k: v for k, v in p.items() if k != "words"}
                             for p in per_sent],
            "timing_repair": repair}
    return {"words": words, "words_pre_repair": words_pre,
            "per_sentence": per_sent, "meta": meta}


def align_with_guard(script_text, samples, anchors_ext=None,
                     margin=0.015):
    """حارس: خام مقابل منظّف بثقة معلنة، اختيار لكل جملة إن أمكن.

    التنظيف لا يُفرض: إن تفوقت ثقة الخام لجملة اختيرت كلمات الخام،
    وإن تقاربت الثقتان (<=margin) فُضّل المنظّف فقط حين مراساه
    مشتقة/خارجية (مقاسًا يحسّن المرّساة ويضر العالمية)، وإلا الخام.
    يعيد (words, meta) وmeta يعلن كل قرار وأسبابه."""
    samples = np.asarray(samples, dtype=np.float64)
    enhanced, em = enhance_for_alignment(samples)
    raw = align_candidate(script_text, samples, anchors_ext)
    enh = align_candidate(script_text, enhanced, anchors_ext,
                          ref_samples=samples)
    cands = {"raw": raw, "enhanced": enh}
    if raw["meta"]["anchor_kind"] in ("pseudo", "pseudo_single",
                                      "global") or \
            enh["meta"]["anchor_kind"] in ("pseudo", "pseudo_single",
                                           "global"):
        # شبكة أمان: مرشح عالمي خام إن كانت المراسٍ زائفة/غائبة،
        # فلا تُفرض مرساة مضللة على الحارس
        cands["raw_global"] = align_candidate(
            script_text, samples, force_global=True)
    decisions, words_pre = [], []
    same_sents = (len(raw["per_sentence"]) == len(enh["per_sentence"])
                  and all(len(a["words"]) == len(b["words"])
                          for a, b in zip(raw["per_sentence"],
                                          enh["per_sentence"])))
    global_clearly_best = (
        "raw_global" in cands and cands["raw_global"]["meta"]
        ["confidence"] > max(raw["meta"]["confidence"],
                             enh["meta"]["confidence"]) + margin)
    if same_sents and len(raw["per_sentence"]) > 1 and \
            not global_clearly_best:
        mode = "per_sentence"
        for a, b in zip(raw["per_sentence"], enh["per_sentence"]):
            if b["confidence"] > a["confidence"] + margin:
                pick, why = "enhanced", "ثقة المنظّف أعلى بهامش"
            elif a["confidence"] > b["confidence"] + margin:
                pick, why = "raw", "ثقة الخام أعلى بهامش؛ التنظيف مرفوض هنا"
            elif enh["meta"]["anchor_kind"] in ("derived", "external"):
                pick, why = "enhanced", "تقارب ثقة + مراسٍ موثوقة"
            else:
                pick, why = "raw", "تقارب ثقة بلا مراسٍ موثوقة؛ الخام أسلم"
            chosen = cands[pick]["per_sentence"][a["sent"]]
            words_pre += [dict(w) for w in chosen["words"]]
            decisions.append({"sent": a["sent"], "pick": pick, "why": why,
                              "raw_conf": a["confidence"],
                              "enhanced_conf": b["confidence"],
                              "raw_method": a["method"],
                              "enhanced_method": b["method"]})
    else:
        mode = "whole"
        ranked = sorted(cands.items(),
                        key=lambda kv: -kv[1]["meta"]["confidence"])
        best_name, best = ranked[0]
        second_conf = ranked[1][1]["meta"]["confidence"] \
            if len(ranked) > 1 else 0.0
        if best["meta"]["confidence"] > second_conf + margin:
            pick, why = best_name, "ثقة كلية أعلى بهامش"
        elif enh["meta"]["anchor_kind"] in ("derived", "external"):
            pick, why = "enhanced", "تقارب + مراسٍ موثوقة"
        else:
            pick, why = "raw", "تقارب بلا مراسٍ موثوقة؛ الخام أسلم"
        words_pre = [dict(w) for w in cands[pick]["words_pre_repair"]]
        decisions.append({"sent": "all", "pick": pick, "why": why,
                          **{f"{k}_conf": v["meta"]["confidence"]
                             for k, v in cands.items()}})
    cont = _continuous()
    words, repair = cont._spliced().repair_word_timing(
        [dict(w) for w in words_pre], duration=len(samples) / SR)
    meta = {"method": "guarded_raw_vs_enhanced", "mode": mode,
            "margin": margin, "decisions": decisions,
            "picks": {k: sum(1 for d in decisions if d["pick"] == k)
                      for k in cands},
            "candidates": {k: {"confidence": v["meta"]["confidence"],
                               "anchor_kind": v["meta"]["anchor_kind"],
                               "per_sentence": v["meta"]["per_sentence"]}
                           for k, v in cands.items()},
            "enhancement": {"enhanced": True, **em},
            "timing_repair": repair,
            "note": "اختيار بثقة معلنة لا بحقيقة مرجعية؛ التنظيف "
                    "للمحاذاة فقط لا لصوت النشر"}
    return words, meta, {"raw": raw, "enhanced": enh,
                         "words_pre_repair": words_pre,
                         "enhanced_samples": enhanced}



# =====================================================================
# قياس ببذور تطوير/محتجزة + تدريب محرر على خام واقعي أصعب
# =====================================================================
def benchmark_harder(dev_seeds=(20261220, 20261227, 20270103),
                     heldout_seeds=(20270110, 20270117, 20270124)):
    """نفس العينات لكل وضع: نظيف/خام/منظّف/حارس (+سطر واحد عالمي
    مقابل حارس). MAE بداية ونهاية وملتصق/تداخل قبل/بعد الإصلاح."""
    rows = []
    for split, seeds in (("dev", dev_seeds), ("heldout", heldout_seeds)):
        for seed in seeds:
            for profile, maker in (("realistic", make_realistic),
                                   ("harder", make_realistic_hard)):
                d = maker(seed=seed)
                ref = d["words_ref"]
                words, meta, det = align_with_guard(d["script"],
                                                    d["realistic"])
                wc, _ = align_samples(d["script"], d["clean"])
                row = {"split": split, "seed": seed, "profile": profile,
                       "duration": d["duration"], "words": len(ref),
                       "events": {k: d["layer"].get(k) for k in
                                  ("breaths", "swallows_clicks")},
                       "clean": timing_metrics(wc, ref),
                       "raw": timing_metrics(det["raw"]["words"], ref),
                       "enhanced": timing_metrics(
                           det["enhanced"]["words"], ref),
                       "guard": timing_metrics(words, ref),
                       "guard_pre_repair": timing_metrics(
                           det["words_pre_repair"], ref),
                       "guard_picks": meta["picks"],
                       "guard_mode": meta["mode"],
                       "anchor_kinds": {
                           k: v["anchor_kind"] for k, v in
                           meta["candidates"].items()},
                       "confidence": {
                           k: v["confidence"] for k, v in
                           meta["candidates"].items()}}
                if profile == "harder":
                    script1 = " ".join(d["script"].split())
                    w1, meta1, _d1 = align_with_guard(script1,
                                                      d["realistic"])
                    wg, _ = align_samples(script1, d["realistic"],
                                          use_anchors=False)
                    row["single_line_global"] = timing_metrics(wg, ref)
                    row["single_line_guard"] = timing_metrics(w1, ref)
                    row["single_line_picks"] = meta1["picks"]
                rows.append(row)
    agg = {}
    for split in ("dev", "heldout"):
        for profile in ("realistic", "harder"):
            rr = [r for r in rows if r["split"] == split
                  and r["profile"] == profile]
            agg[f"{split}/{profile}"] = {
                mode: {k: round(float(np.mean(
                    [r[mode][k] for r in rr])), 4)
                    for k in ("mae_start_s", "mae_end_s", "glued",
                              "overlap", "within_100ms")}
                for mode in ("clean", "raw", "enhanced", "guard",
                             "guard_pre_repair")}
            if profile == "harder":
                for mode in ("single_line_global", "single_line_guard"):
                    agg[f"{split}/{profile}"][mode] = {
                        k: round(float(np.mean([r[mode][k] for r in rr])), 4)
                        for k in ("mae_start_s", "mae_end_s")}
    return {"rows": rows, "aggregate": agg,
            "note": "فورمانت مركّب معلوم التوقيت؛ بذور محتجزة لم تُمس "
                    "أثناء ضبط أوزان الثقة/الموسّع"}


HARD_PLAN_V2 = [
    ("في تلك الليلة سمعت صوتا غريبا خلف", "propose_cut_retake", 1.0),
    ("في تلك الليلة سمعت صوتا غريبا خلف الباب القديم", "keep", 0.7),
    ("اقتربت ببطء وقلبي يدق بسرعة لم أعهدها من قبل", "keep", 3.8),
    ("ناديت باسم أخي مرتين فلم يجبني أحد", "propose_cut_retake", 0.9),
    ("ناديت على أخي مرتين وما رد علي أحد أبدا", "keep", 0.6),
    ("ثم تحرك الظل الطويل الظل الطويل قرب النافذة المكسورة",
     "keep_stumble_review", 0.7),
    ("سمعت همسا خفيفا يردد اسمي من داخل الغرفة المغلقة", "keep", 3.0),
    ("حاولت فتح الباب فوجدته مقفلا", "propose_cut_retake", 0.8),
    ("حاولت أفتح الباب ولقيته مقفل من داخل بإحكام", "keep", 0.6),
    ("وفجأة انطفأ الضوء كله وساد صمت ثقيل مخيف", "keep", 0.5),
    ("ركضت نحو الدرج وأنا أتعثر في الظلام الدامس", "keep", 0.0),
]


def make_hard_raw_v2(outdir, seed=20261222):
    """خام تدريب واقعي أصعب: محاولات×3+تعثر+صمت طويل+أنفاس/ابتلاع
    +متصل+ضجيج/ريفيرب/همهمة/تفاوت+سواد. بيان مرجعي كامل."""
    os.makedirs(outdir, exist_ok=True)
    words, utts, total = _build_hard_words(
        seed, plan=HARD_PLAN_V2, word_gap=(0.0, 0.012))
    clean = synth_formant(words, total, seed)
    realistic, layer = apply_harder(clean, words, seed)
    enhanced, em = enhance_for_alignment(realistic)
    black_start = round(utts[5]["start"] - 0.3, 3)
    black = {"start": black_start, "end": round(black_start + 2.0, 3)}
    paths = {}
    for name, samples in (("خام-واقعي-أصعب-نظيف.wav", clean),
                          ("خام-واقعي-أصعب.wav", realistic),
                          ("خام-واقعي-أصعب-منظّف-للمحاذاة.wav", enhanced)):
        p = os.path.join(outdir, name)
        write_wav(p, samples)
        paths[name] = p
    video = os.path.join(outdir, "خام-واقعي-أصعب.mp4")
    vf = (f"testsrc2=size=360x640:rate=30:duration={total:.3f},"
          f"eq=brightness=-0.32:saturation=0.35,"
          f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:"
          f"enable='between(t,{black['start']},{black['end']})'")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", vf,
           "-i", paths["خام-واقعي-أصعب.wav"], "-shortest",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", video]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg hard raw v2 failed: {r.stderr[-500:]}")
    manifest = {"seed": seed, "duration": round(total, 3),
                "utterances": utts, "black_span": black, "layer": layer,
                "enhancement": em,
                "words_ref": [{k: w[k] for k in
                               ("word", "start", "end", "utt")}
                              for w in words],
                "note": "خام مركّب واقعي أصعب ببيان مرجعي؛ فورمانت "
                        "ليس راويًا بشريًا والاقتراحات لا تُنفَّذ آليًا"}
    with open(os.path.join(outdir, "بيان-الخام-الواقعي-الأصعب.json"),
              "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return {"manifest": manifest, "clean": clean, "realistic": realistic,
            "enhanced": enhanced, "video": video, "paths": paths,
            "words_ref": words}


def propose_pause_burst_reviews(samples, sentences_aligned):
    """أعلام مراجعة لدفقات في الوقفات (نَفَس/ابتلاع محتمل) — اقتراح
    مراجعة فقط، لا قص ولا حذف آلي."""
    x = np.asarray(samples, dtype=np.float64)
    frame = int(0.02 * SR)
    nf = len(x) // frame
    rms = np.sqrt(np.mean(x[:nf * frame].reshape(nf, frame) ** 2, axis=1)
                  + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    floor = np.percentile(db, 10)
    flags = []
    bounds = [(0.0, sentences_aligned[0]["start"])] + [
        (a["end"], b["start"]) for a, b in
        zip(sentences_aligned, sentences_aligned[1:])]
    for ps, pe in bounds:
        if pe - ps < 0.45:
            continue
        a, b = int((ps + 0.02) / 0.02), int((pe - 0.02) / 0.02)
        if b <= a:
            continue
        seg = db[a:b]
        peak_i = int(np.argmax(seg))
        if seg[peak_i] > floor + 5.0:
            flags.append({
                "type": "pause_burst_review",
                "start": round((a + peak_i) * 0.02 - 0.1, 3),
                "end": round((a + peak_i) * 0.02 + 0.2, 3),
                "peak_db_above_floor": round(float(seg[peak_i] - floor), 1),
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "note": "نَفَس/ابتلاع محتمل؛ مراجعة بشرية لا قص آلي"})
    return flags


def run_hard_raw_v2(outdir, seed=20261222):
    """تدريب الإيجنت المحرر: حارس محاذاة + محاولات اقتراحًا فقط +
    قص صمت مقترح + أعلام أنفاس + سواد. auto_delete=False دائمًا."""
    data = make_hard_raw_v2(outdir, seed=seed)
    man, ref = data["manifest"], data["words_ref"]
    script = "\n".join(u["text"] for u in man["utterances"])
    words, gmeta, det = align_with_guard(script, data["realistic"])
    sentences, pos = [], 0
    for u in man["utterances"]:
        k = len(u["text"].split())
        ws = words[pos:pos + k]
        pos += k
        sentences.append({"start": ws[0]["start"], "end": ws[-1]["end"],
                          "text": u["text"],
                          "words": [{"word": w["word"], "start": w["start"],
                                     "end": w["end"]} for w in ws]})
    det_r = _retakes().detect_retakes(sentences)
    if isinstance(det_r, tuple):
        proposals, flags = det_r[0], det_r[1] if len(det_r) > 1 else []
    else:
        proposals = det_r.get("proposals", [])
        flags = det_r.get("review_flags", [])
    expected_cut = {u["index"] for u in man["utterances"]
                    if u["kind"] == "propose_cut_retake"}
    proposed_first = {p["first_index"] for p in proposals
                      if p.get("action") == "propose_cut"
                      and p.get("first_index") != p.get("second_index")}
    # قص الصمت على الخام: أرضية المنظّف العميقة تخدع عتبة الصمت مقاسًا
    silence, sil_meta = propose_silence_cuts(data["realistic"])
    silence_enh, _ = propose_silence_cuts(det["enhanced_samples"])
    black = detect_black_spans(data["video"])
    burst_flags = propose_pause_burst_reviews(data["realistic"], sentences)
    events = man["layer"].get("events", [])
    burst_hit = sum(1 for e in events
                    if any(f["start"] < e["end"] and f["end"] > e["start"]
                           for f in burst_flags))
    long_pauses = [(u["end"], u["end"] + u["pause_after"])
                   for u in man["utterances"] if u["pause_after"] >= 2.5]
    long_pauses.append((0.0, man["utterances"][0]["start"]))
    sil_hit = sum(1 for s, e in long_pauses
                  if any(p["start"] < e and p["end"] > s for p in silence))
    b = man["black_span"]
    black_hit = any(p["start"] < b["end"] and p["end"] > b["start"]
                    for p in black)
    cut_intervals = [(p["cut"]["start"], p["cut"]["end"])
                     for p in proposals if p.get("cut")]
    cut_intervals += [(p["proposed_cut"]["start"], p["proposed_cut"]["end"])
                      for p in silence]
    proposed_removed = _union_seconds(cut_intervals)
    keep_dur = sum(u["end"] - u["start"] for u in man["utterances"]
                   if u["kind"] != "propose_cut_retake")
    align_m = {"clean": timing_metrics(
                   align_samples(script, data["clean"])[0], ref),
               "raw": timing_metrics(det["raw"]["words"], ref),
               "enhanced": timing_metrics(det["enhanced"]["words"], ref),
               "guard": timing_metrics(words, ref),
               "guard_pre_repair": timing_metrics(
                   det["words_pre_repair"], ref)}
    tp = len(expected_cut & proposed_first)
    fp = len(proposed_first - expected_cut)
    fn = len(expected_cut - proposed_first)
    # روبريك معلن /10: محاذاة 3، محاولات 3، صمت 1.5، سواد 1،
    # أعلام وقفات 0.5، سلامة لا-حذف 1
    mae = align_m["guard"]["mae_start_s"]
    score_align = 3.0 * max(0.0, 1.0 - mae / 0.25)
    score_retake = 3.0 * (tp / max(tp + fp + fn, 1))
    score_sil = 1.5 * sil_hit / max(len(long_pauses), 1)
    score_black = 1.0 if black_hit else 0.0
    score_burst = 0.5 * burst_hit / max(len(events), 1)
    auto_any = any(p.get("auto_delete")
                   for p in proposals + silence + black + burst_flags)
    score_safe = 0.0 if auto_any else 1.0
    rating = round(score_align + score_retake + score_sil + score_black
                   + score_burst + score_safe, 2)
    evaluation = {
        "alignment": align_m,
        "guard": {"picks": gmeta["picks"], "mode": gmeta["mode"],
                  "decisions": gmeta["decisions"]},
        "retakes": {"expected_cut_indices": sorted(expected_cut),
                    "proposed_first_indices": sorted(proposed_first),
                    "tp": tp, "fp": fp, "fn": fn, "flags": len(flags)},
        "silence": {"long_pauses_expected": len(long_pauses),
                    "long_pauses_hit": sil_hit,
                    "detected_on_raw": len(silence),
                    "detected_on_enhanced": len(silence_enh), "meta": sil_meta},
        "black": {"expected": b, "detected": black, "hit": black_hit},
        "pause_bursts": {"events_expected": len(events),
                         "events_hit": burst_hit,
                         "flags": len(burst_flags)},
        "duration": {"raw": man["duration"],
                     "if_all_proposals_approved": round(
                         man["duration"] - proposed_removed, 3),
                     "ideal_keep_speech_only": round(keep_dur, 3)},
        "auto_delete_anywhere": auto_any,
        "rating_10": rating,
        "rating_parts": {"alignment": round(score_align, 2),
                         "retakes": round(score_retake, 2),
                         "silence": round(score_sil, 2),
                         "black": score_black,
                         "pause_bursts": round(score_burst, 2),
                         "safety_no_auto_delete": score_safe},
        "rating_note": "روبريك معلن على مركّب؛ لا جاهزية نشر ولا "
                       "سماع بشري ولا فحص هاتف"}
    report = {"manifest": man, "sentences_aligned": sentences,
              "retake_proposals": proposals, "retake_flags": flags,
              "silence_proposals": silence, "black_proposals": black,
              "pause_burst_flags": burst_flags, "evaluation": evaluation}
    with open(os.path.join(outdir,
                           "اقتراحات-وتقييم-الخام-الواقعي-الأصعب.json"),
              "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    return report


def make_sample_v2(outdir):
    """عينة جولة فريق ج: قياس تطوير/محتجزة + تدريب خام أصعب + تقرير."""
    os.makedirs(outdir, exist_ok=True)
    bench = benchmark_harder()
    hard = run_hard_raw_v2(outdir)
    tests = run_tests()
    summary = {"benchmark": bench, "hard_raw_v2_evaluation":
               hard["evaluation"],
               "tests": {"passed": tests["passed"], "total": tests["total"]}}
    with open(os.path.join(outdir, "نتائج-راوي-واقعي-أقوى.json"), "w",
              encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    lines = ["محاذاة راوٍ واقعي أقوى — تقرير فريق ج (جولة تراكب/تصدير/سرعة)",
             "=" * 66, "",
             "قياس MAE بداية/نهاية (ث) على نفس العينات، بذور تطوير "
             "ومحتجزة منفصلة:"]
    for key, modes in bench["aggregate"].items():
        lines.append(f"  {key}:")
        for mode, mm in modes.items():
            lines.append(f"    {mode}: بداية {mm['mae_start_s']} "
                         f"نهاية {mm['mae_end_s']}"
                         + (f" ملتصق {mm['glued']} تداخل {mm['overlap']} "
                            f"ضمن100ms {mm['within_100ms']}"
                            if "glued" in mm else ""))
    ev = hard["evaluation"]
    lines += ["",
              "تدريب الإيجنت المحرر على خام واقعي أصعب "
              f"({ev['duration']['raw']}ث):",
              f"  محاذاة حارس MAE بداية "
              f"{ev['alignment']['guard']['mae_start_s']}ث نهاية "
              f"{ev['alignment']['guard']['mae_end_s']}ث "
              f"(خام {ev['alignment']['raw']['mae_start_s']}، منظّف "
              f"{ev['alignment']['enhanced']['mae_start_s']}، نظيف "
              f"{ev['alignment']['clean']['mae_start_s']})؛ اختيارات "
              f"الحارس {ev['guard']['picks']}",
              f"  محاولات اقتراحًا فقط: TP{ev['retakes']['tp']} "
              f"FP{ev['retakes']['fp']} FN{ev['retakes']['fn']}",
              f"  قص صمت مقترح: أصاب {ev['silence']['long_pauses_hit']}/"
              f"{ev['silence']['long_pauses_expected']} صمتًا طويلًا",
              f"  سواد مكشوف: {ev['black']['hit']}؛ أعلام أنفاس/ابتلاع: "
              f"{ev['pause_bursts']['events_hit']}/"
              f"{ev['pause_bursts']['events_expected']} حدثًا",
              f"  لو اعتُمدت كل الاقتراحات: "
              f"{ev['duration']['if_all_proposals_approved']}ث "
              f"(كلام محفوظ فقط {ev['duration']['ideal_keep_speech_only']}ث)",
              f"  حذف آلي في أي اقتراح: {ev['auto_delete_anywhere']} "
              f"(auto_delete=False دائمًا)",
              f"  تقييم المحرر الصادق: {ev['rating_10']}/10 "
              f"{ev['rating_parts']}",
              f"  اختبارات ذاتية: {tests['passed']}/{tests['total']}",
              "",
              "حدود صريحة: فورمانت مركّب ليس راويًا بشريًا (أنفاس/"
              "ابتلاع مركّبة، لا احتكاكات/لهجة)؛ سطر واحد بلا حدود "
              "جمل يبقى ضعيفًا (~0.5ث)؛ الحارس بثقة معلنة لا حقيقة "
              "مرجعية؛ لا سماع بشري ولا فحص هاتف؛ غير جاهز لاعتماد نشر."]
    with open(os.path.join(outdir, "تقرير-راوي-واقعي-أقوى.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return summary


# =====================================================================
# اختبارات ذاتية + عينة + CLI
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})

    rng = np.random.default_rng(7)
    # 1) همهمة وحدها تُخنق بالشقوق
    t = np.arange(SR * 3) / SR
    hum = 0.3 * np.sin(2 * np.pi * 50 * t) + 0.18 * np.sin(2 * np.pi * 100 * t)
    enh, _ = enhance_for_alignment(hum)
    chk("خنق همهمة", np.sqrt(np.mean(enh ** 2)) <
        0.35 * np.sqrt(np.mean(hum ** 2)),
        f"{np.sqrt(np.mean(hum**2)):.3f}->{np.sqrt(np.mean(enh**2)):.3f}")
    # 2) لا إزاحة زمنية: نبضة معلومة تبقى في موضعها ±10ms
    x = np.zeros(SR * 4)
    x[int(2.0 * SR):int(2.0 * SR) + 400] = rng.normal(0, 0.5, 400)
    enh2, _ = enhance_for_alignment(x)
    lag = int(np.argmax(np.abs(enh2))) / SR
    chk("لا إزاحة زمنية", abs(lag - 2.0) < 0.05, f"peak@{lag:.3f}")
    chk("نفس الطول", len(enh2) == len(x))
    # 3) طبقة واقعية تخفض SNR وتصنع ذيلًا بعد نهاية الكلام
    data = make_realistic(seed=20261220, sentences=SENTENCES[:4])
    chk("واقعي SNR منخفض", _snr_vs_clean(data["realistic"], data["clean"],
                                          data["words_ref"]) < 16)
    tail = data["realistic"][int((data["words_ref"][-1]["end"] + 0.15) * SR):
                             int((data["words_ref"][-1]["end"] + 0.45) * SR)]
    chk("ذيل صدى/ضجيج بعد الكلام", np.sqrt(np.mean(tail ** 2)) > 0.002,
        f"tail_rms={np.sqrt(np.mean(tail**2)):.4f}")
    # 4) التنظيف يخفض ضجيج الوقفات (SNR مقابل النظيف يهيمن عليه
    #    ذيل الصدى المتبقي فلا يصلح وحده حكمًا على التنظيف)
    enh3, _ = enhance_for_alignment(data["realistic"])
    pause = slice(int(0.05 * SR), int(0.4 * SR))
    p_raw = float(np.sqrt(np.mean(data["realistic"][pause] ** 2)))
    p_enh = float(np.sqrt(np.mean(enh3[pause] ** 2)))
    chk("تنظيف يخفض ضجيج الوقفات", p_enh < 0.6 * p_raw,
        f"{p_raw:.4f}->{p_enh:.4f}")
    # 5) محاذاة رتيبة بلا تداخل على الواقعي المنظّف
    words, meta = align_samples(data["script"], enh3)
    chk("محاذاة رتيبة", all(words[i]["end"] <= words[i + 1]["start"] + 1e-9
                            for i in range(len(words) - 1)))
    chk("عدد كلمات مطابق", len(words) == len(data["words_ref"]))
    # 6) اقتراح صمت لا حذف آلي
    sig = np.concatenate([rng.normal(0, 0.3, SR * 2),
                          rng.normal(0, 0.001, SR * 3),
                          rng.normal(0, 0.3, SR * 2)])
    spans, _ = propose_silence_cuts(sig)
    chk("كشف صمت طويل", len(spans) == 1 and spans[0]["duration"] > 2.5,
        str(spans))
    chk("لا حذف آلي في الصمت",
        all(p["auto_delete"] is False for p in spans))
    # 7) مدخلات فارغة/قصيرة لا تنهار
    e, _ = enhance_for_alignment(np.zeros(100))
    chk("قصير آمن", len(e) == 100)
    # 8) طبقة أصعب: أحداث أنفاس/ابتلاع ببيان + حتمية بذرة
    hard1 = make_realistic_hard(seed=20261220, sentences=SENTENCES[:5])
    hard2 = make_realistic_hard(seed=20261220, sentences=SENTENCES[:5])
    chk("أصعب أحداث موثقة", hard1["layer"]["breaths"] >= 1
        and all("start" in ev for ev in hard1["layer"]["events"]),
        str(hard1["layer"]["events"][:2]))
    chk("أصعب حتمي", np.allclose(hard1["realistic"], hard2["realistic"]))
    chk("أصعب بلا NaN", bool(np.all(np.isfinite(hard1["realistic"]))))
    # 9) حارس يعلن قراره وثقته ولا ينهار على الأصعب
    gw, gmeta, _det = align_with_guard(hard1["script"],
                                       hard1["realistic"])
    chk("حارس قرار معلن", gmeta["mode"] in ("per_sentence", "whole")
        and len(gmeta["decisions"]) >= 1
        and all("why" in d for d in gmeta["decisions"]),
        str(gmeta["picks"]))
    chk("حارس عدد كلمات", len(gw) == len(hard1["words_ref"]))
    gm = timing_metrics(gw, hard1["words_ref"])
    chk("حارس بلا تداخل بعد الإصلاح", gm["overlap"] == 0, str(gm))
    # 10) مقاييس ملتصق/تداخل تكشف المزروع
    fake = [{"word": "أ", "start": 0.0, "end": 0.5},
            {"word": "ب", "start": 0.4, "end": 0.9},
            {"word": "ج", "start": 0.9, "end": 1.2}]
    fm = timing_metrics(fake, fake)
    chk("مقاييس تداخل/التصاق", fm["overlap"] == 1 and fm["glued"] == 2,
        str(fm))
    # 11) صمت يقطعه نَفَس خافت يُقترح قصه ولا حذف آلي
    sig2 = np.concatenate([rng.normal(0, 0.3, SR * 2),
                           rng.normal(0, 0.001, SR * 1),
                           rng.normal(0, 0.02, int(SR * 0.25)),
                           rng.normal(0, 0.001, SR * 1),
                           rng.normal(0, 0.3, SR * 2)])
    spans2, _ = propose_silence_cuts(sig2)
    chk("صمت مع نَفَس يُدمج", len(spans2) == 1
        and spans2[0]["auto_delete"] is False, str(spans2))
    # 12) مراسٍ زائفة سطر قصير تُرفض بلا اختراع
    pa, pinfo = pseudo_anchors(sig2, ["كلمة واحدة فقط هنا"])
    chk("زائفة قصيرة مرفوضة", pa is None, str(pinfo))
    passed = sum(1 for c in checks if c["pass"])
    return {"passed": passed, "total": len(checks), "checks": checks}


def make_sample(outdir):
    """عينة الجولة: مقارنة 3 بذور + خام أصعب + تقرير نصي."""
    os.makedirs(outdir, exist_ok=True)
    comparisons = []
    for seed in (20261220, 20261227, 20270103):
        c = compare_three(seed=seed)
        comparisons.append(c)
        print(seed, {k: c[k]["mae_start_s"] for k in
                     ("clean", "realistic_raw", "realistic_enhanced")})
    # ملفات صوت البذرة الأولى للفحص
    data = make_realistic(seed=20261220)
    enhanced, _ = enhance_for_alignment(data["realistic"])
    for name, samples in (("راوي-نظيف.wav", data["clean"]),
                          ("راوي-واقعي-ضجيج-وصدى.wav", data["realistic"]),
                          ("راوي-واقعي-منظّف-للمحاذاة.wav", enhanced)):
        write_wav(os.path.join(outdir, name), samples)
    with open(os.path.join(outdir, "سكربت-الراوي.txt"), "w",
              encoding="utf-8") as f:
        f.write(data["script"] + "\n")
    with open(os.path.join(outdir, "مرجع-كلمات-الراوي.json"), "w",
              encoding="utf-8") as f:
        json.dump([{k: w[k] for k in ("word", "start", "end", "utt")}
                   for w in data["words_ref"]], f,
                  ensure_ascii=False, indent=1)
    hard = run_hard_raw(outdir)
    tests = run_tests()
    summary = {"comparisons": comparisons,
               "hard_raw_evaluation": hard["evaluation"],
               "tests": {"passed": tests["passed"], "total": tests["total"]}}
    with open(os.path.join(outdir, "نتائج-راوي-واقعي.json"), "w",
              encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    lines = ["محاذاة راوي واقعي + خام أصعب — تقرير عامل ج",
             "=" * 60, ""]
    for c in comparisons:
        lines.append(f"بذرة {c['seed']} ({c['words']} كلمة، "
                     f"{c['duration']}ث، SNR هدف "
                     f"{c['layer']['snr_target_db']}dB، "
                     f"RT60={c['layer']['rt60_s']}ث):")
        for k, label in (("clean", "نظيف"),
                         ("realistic_raw", "ضجيج+صدى بلا تحسين"),
                         ("realistic_enhanced", "بالتنظيف القبلي")):
            r = c[k]
            lines.append(
                f"  {label}: MAE بداية {r['mae_start_s']}ث، وسيط "
                f"{r['median_start_s']}، أقصى {r['max_start_s']}، "
                f"ضمن100ms {r['within_100ms']}، عالمي {r['mae_global_s']}ث، "
                f"مقاطع جمل {r['segments_found']}، بوابة "
                f"{r['gate_decision']} (عمق فجوة {r['gap_depth_db']}dB)، "
                f"SNR مقابل النظيف {r['snr_vs_clean_db']}dB، "
                f"طريقة {r['method']}")
        lines.append("")
    ev = hard["evaluation"]
    lines += ["خام أصعب مركّب (محاولات+تعثر+صمت+ضجيج/صدى+سواد):",
              f"  مدة خام {ev['duration']['raw']}ث؛ محاذاة MAE: " +
              "، ".join(f"{k} {v['mae_start_s']}ث"
                        for k, v in ev["alignment"].items()),
              f"  محاولات: متوقع قص {ev['retakes']['expected_cut_indices']}"
              f" مقترح {ev['retakes']['proposed_first_indices']} "
              f"TP{ev['retakes']['tp']} FP{ev['retakes']['fp']} "
              f"FN{ev['retakes']['fn']} أعلام {ev['retakes']['flags']} "
              f"تعثر مقترح قص {ev['retakes']['stumble_proposed_cut']}",
              f"  صمت طويل: متوقع {ev['silence']['long_pauses_expected']} "
              f"أصاب {ev['silence']['long_pauses_hit']} "
              f"(منظّف {ev['silence']['detected_on_enhanced']} اقتراح، "
              f"خام {ev['silence']['detected_on_raw']})",
              f"  سواد: متوقع {ev['black']['expected']} مكشوف "
              f"{[(b['start'], b['end']) for b in ev['black']['detected']]}",
              f"  لو اعتُمدت كل الاقتراحات: "
              f"{ev['duration']['if_all_proposals_approved']}ث "
              f"(كلام محفوظ فقط {ev['duration']['ideal_keep_speech_only']}ث)",
              f"  حذف آلي في أي اقتراح: {ev['auto_delete_anywhere']}",
              f"  اختبارات ذاتية: {tests['passed']}/{tests['total']}",
              "",
              "حدود: فورمانت مركّب لا راوٍ بشري؛ تنظيف تقريبي بلا نموذج "
              "عصبي وللمحاذاة فقط؛ لا سماع بشري ولا فحص هاتف؛ اقتراحات "
              "القص/التغطية باعتماد بشري؛ غير جاهز لاعتماد نشر."]
    with open(os.path.join(outdir, "تقرير-راوي-واقعي.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return summary


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] == "اختبار":
        res = run_tests()
        for c in res["checks"]:
            print(("✓" if c["pass"] else "✗"), c["name"], c["detail"])
        print(f"{res['passed']}/{res['total']}")
        return 0 if res["passed"] == res["total"] else 1
    if argv[0] == "عينة-أصعب":
        make_sample_v2(argv[1] if len(argv) > 1 else ".")
        return 0
    if argv[0] == "عينة":
        make_sample(argv[1] if len(argv) > 1 else ".")
        return 0
    if argv[0] == "محاذاة" and len(argv) >= 3:
        with open(argv[2], encoding="utf-8") as f:
            script = f.read()
        words, meta = align_realistic(audio_path=argv[1],
                                      script_text=script)
        print(json.dumps({"words": words, "meta": meta},
                         ensure_ascii=False, indent=1))
        return 0
    print("الاستخدام: اختبار | عينة <مجلد> | عينة-أصعب <مجلد> | محاذاة <صوت> <سكربت>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
