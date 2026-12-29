#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محاذاة-بلا-فجوات.py — محاذاة كلام متصل بلا فجوات صمت بين الكلمات.

الحد الموثق سابقًا: جزر الطاقة (محاذاة-نهائي-ملتصق.py) تعمل حين بين
الكلمات فجوات (MAE 0.0196ث على نهائي التدريب الملتصق)، لكن راويًا
حقيقيًا بكلام متصل بلا فجوات قد يُرجعها لـv2 الطيفية. القياس على
عينة مركّبة متصلة موثقة (121 كلمة، فورمانتات متداخلة الانتقال،
أرضية سعة بلا صمت، بدايات مقاطع داخل الكلمة منافسة؛ توليدها في
جولة-غراف-كليب-ومحاذاة/ب/توليد-عينة-بلا-فجوات.py):
  جزر حالية MAE بداية 3.74ث / v2 ‏1.49ث (بذرة تطوير)
  جزر حالية 1.17ث / v2 ‏0.21ث (بذرة محتجزة)
  جزر حالية 1.25ث / v2 ‏0.98ث (بذرة ثالثة لم تُمس أثناء الضبط)
بعد هذه الوحدة على المتصل: 0.092 / 0.157 / 0.089ث بنفس الترتيب،
وعلى مركّب بفجوات 0.015ث بالبذور الثلاث، والسابقة 0.0196ث كما هي.
السبب: لا فجوات طاقة تثبّت الحدود، وحدّ الكلمة يشبه حدّ المقطع
طيفيًا (AUC تدفق/جدة ~0.5 على المركّب)، فتنجرف المحاذاة تراكميًا.

الخوارزمية (numpy فقط، بلا نموذج/تنزيل/مدفوع):
1) بوابة بنية فجوات قابلة للقياس: عمق الفجوة بين جزر الطاقة
   (وسيط dB داخل الجزر − وسيط dB بينها). بفجوات حقيقية >=10dB
   (مقاس 23..48) ومتصل ~4dB، فلا تخمين: >=10 ونسبة جزر معقولة
   ← مسار جزر؛ غير ذلك ← مسار مقاطع؛ وإن فشل المساران ← v2 معلن.
2) مسار مقاطع (بلا فجوات): كشف أنوية مقاطع (قمم غلاف طاقة ممهّد
   ببروز >=1.2dB ومسافة >=90ms، طريقة أنوية المقاطع الكلاسيكية)
   ثم DP إسناد كلمات↔أنوية: كل كلمة 1..6 أنوية بكلفة عدد مقاطع
   متوقع من حروفها (مطبّعًا على مجموع الأنوية المكشوفة صوتيًا،
   فيرسّي الانحراف التراكمي) + كلفة مدة حول المتوقع من عدد
   المقاطع × مدة مقطع محلية (وسيط فواصل الأنوية حول الموضع
   المتوقع، فيتبع تغير معدل الجملة) − درجة حدّ عند نهاية الكلمة
   (تدفق طيفي + جدة طيفية ثنائية الجانب + قفزة F0 مقصوصة:
   إعادة ضبط نبرة بداية الكلمة). حدّ الكلمة بين نواتين يُوضع عند
   ذروة جدة/تدفق في وادي الطاقة بينهما. تخطي نواة زائفة مكلف.
3) مسار جزر مُصلح الإسناد: نفس جزر الوحدة القائمة لكن عقوبات
   تخطي/دمج/قسم أعلى (4.0/2.5 بدل 1.5/0.8) وأولوية مدة لكل كلمة
   من طولها — الإسناد القديم كان ينجرف حين تتباين مدد الكلمات
   (MAE 0.69ث على مركّب بفجوات رغم حواف جزر صحيحة)؛ المُصلح
   0.015ث، وعلى عينة الملتصق السابقة 0.0196ث كما هي بلا تراجع.
4) فك التصاق/تداخل الوحدة القائمة دائمًا مع تقرير في meta.

حدود صريحة: المركّب أنويته أنظف من راوٍ حقيقي وإشارات حدّه
(انفجار بداية/قفزة F0) أقوى مما في كلام طبيعي غالبًا؛ الأرقام
ليست دقة على راوٍ حقيقي ولا توقيت ASR. عند شك البوابة/الأنوية
يُرجع لـv2 معلنًا في meta بدل ادعاء دقة.

واجهة (نفس عقد align_caption_words_spliced):
  align_caption_words_continuous(audio_path, script_text, anchors=None)
      -> (words, meta)
  align_words_nuclei(words, samples) -> (words, meta) | (None, meta)
  align_words_islands_fixed(words, samples) -> (words, meta) | (None, meta)
  gap_structure(words, samples) -> dict (إحصاء البوابة وقرارها)
دمج مقترح في برنامج.py: استبدال استدعاء align_caption_words_spliced
بـ align_caption_words_continuous بنفس الوسائط (anchors تمر كما هي).
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE_RATE = 16000
HOP = 0.010

# بوابة الفجوات ومسار المقاطع (مقاسة على مركّب بذرتين + عينة سابقة)
GAP_DEPTH_ISLANDS_DB = 10.0
ISLAND_RATIO_RANGE = (0.8, 1.25)
NUCLEI_PER_WORD_RANGE = (1.05, 3.4)
NUCLEI_PRED_RATIO_RANGE = (0.65, 1.45)
NUCLEUS_PROMINENCE_DB = 1.2
NUCLEUS_MIN_DIST_FRAMES = 9        # 90ms بين نواتين
W_SYL, W_DUR = 2.2, 1.0
W_FLUX, W_F0, W_NOV = 0.7, 1.4, 0.25
SKIP_NUCLEUS_COST = 3.0

__all__ = ["align_caption_words_continuous", "align_words_nuclei",
           "align_words_islands_fixed", "gap_structure",
           "detect_syllable_nuclei", "predicted_syllables"]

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


def _fix():
    return _load("continuous_fix", "إصلاح-صوت-وكابشن.py")


def _v2():
    return _load("continuous_v2", "تحسين-كابشن-محاذاة.py")


def _spliced():
    return _load("continuous_spliced", "محاذاة-نهائي-ملتصق.py")


# =====================================================================
# ملامح: log-mel + جدة ثنائية الجانب + F0
# =====================================================================
def _logmel(samples, sample_rate=SAMPLE_RATE):
    hop = int(sample_rate * HOP)
    win = int(sample_rate * 0.025)
    n_fft = 512
    samples = np.asarray(samples, dtype=np.float64)
    n = max(1, (len(samples) - win) // hop + 1)
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    frames = samples[np.minimum(idx, len(samples) - 1)] \
        * np.hanning(win)[None, :]
    spec = np.abs(np.fft.rfft(frames, n=n_fft, axis=1)) ** 2
    mel = spec @ _v2()._mel_filterbank(sample_rate, n_fft).T
    lm = np.log(mel + 1e-10)
    return lm - np.median(lm, axis=0, keepdims=True)


def _novelty(lm, half=7):
    """مسافة طيفية بين متوسط log-mel قبل الحد وبعده (60..70ms)،
    مطبّعة روبستيًا: ترصد تغير مقطع حتى بلا صمت قبله."""
    n = len(lm)
    cs = np.concatenate([np.zeros((1, lm.shape[1])), np.cumsum(lm, axis=0)])

    def mean(a, b):
        a = np.clip(a, 0, n); b = np.clip(b, 0, n)
        return (cs[b] - cs[a]) / np.maximum(b - a, 1)[:, None]

    t = np.arange(n)
    d = np.sqrt(((mean(t + 1, t + half + 1)
                  - mean(t - half, t - 1)) ** 2).mean(axis=1))
    med = float(np.median(d))
    p90 = float(np.percentile(d, 90))
    return np.clip((d - med) / max(p90 - med, 1e-9), -0.5, 2.0)


def _log_f0(samples, sample_rate=SAMPLE_RATE):
    """log F0 لكل 10ms بارتباط ذاتي (55..220Hz)؛ للقفزة النسبية فقط."""
    hop, win = int(sample_rate * HOP), int(sample_rate * 0.025)
    samples = np.asarray(samples, dtype=np.float64)
    n = max(1, (len(samples) - win) // hop + 1)
    idx = np.arange(n)[:, None] * hop + np.arange(win)[None, :]
    frames = samples[np.minimum(idx, len(samples) - 1)]
    frames = frames - frames.mean(axis=1, keepdims=True)
    spec = np.fft.rfft(frames, n=1024, axis=1)
    ac = np.fft.irfft(spec * np.conj(spec), axis=1)[:, :win]
    lo, hi = int(sample_rate / 220), int(sample_rate / 55)
    lag = lo + np.argmax(ac[:, lo:hi], axis=1)
    return np.log(sample_rate / lag)


# =====================================================================
# أنوية مقاطع + DP كلمات↔أنوية
# =====================================================================
def detect_syllable_nuclei(db, voiced):
    """قمم غلاف الطاقة الممهّد (50ms) ببروز ومسافة دنيا، داخل
    امتداد الكلام القوي. numpy فقط (بديل find_peaks)."""
    env = np.convolve(db, np.ones(5) / 5, mode="same")
    strong = np.where(voiced > 0.5)[0]
    if len(strong) == 0:
        return env, np.array([], dtype=int), strong
    cand = [i for i in range(2, len(env) - 2)
            if env[i] >= env[i - 1] and env[i] >= env[i + 1]
            and env[i] > env[i - 2] and env[i] > env[i + 2]
            and strong[0] - 10 <= i <= strong[-1] + 10]
    peaks = []
    for i in sorted(cand, key=lambda i: -env[i]):
        if any(abs(i - p) < NUCLEUS_MIN_DIST_FRAMES for p in peaks):
            continue
        left_min = env[max(0, i - 30):i + 1].min()
        right_min = env[i:min(len(env), i + 31)].min()
        if env[i] - max(left_min, right_min) >= NUCLEUS_PROMINENCE_DB:
            peaks.append(i)
    return env, np.array(sorted(peaks), dtype=int), strong


def predicted_syllables(word):
    """تقدير مقاطع كلمة عربية من حروفها (أولوية فقط، تُطبّع على
    مجموع الأنوية المكشوفة فلا يحكم انحيازها المطلق)."""
    letters = len([c for c in word if c.isalpha()])
    return max(1.0, min(5.0, letters / 2.3))


def align_words_nuclei(words, samples, sample_rate=SAMPLE_RATE):
    """محاذاة كلام متصل بإسناد كلمات↔أنوية مقاطع. يرجع (words, meta)
    أو (None, meta) إن لم تكن الأنوية معقولة — القرار للمستدعي."""
    words = [w for w in words if w.strip()]
    if not words:
        raise ValueError("لا كلمات للمحاذاة")
    fix, v2 = _fix(), _v2()
    db, voiced, vad = fix.compute_energy_and_voiced_probability(
        np.asarray(samples, dtype=np.float32))
    env, peaks, strong = detect_syllable_nuclei(db, voiced)
    preds_raw = np.array([predicted_syllables(w) for w in words])
    meta = {"method": "syllable_nuclei_dp", "vad": vad,
            "nuclei": int(len(peaks)),
            "nuclei_per_word": round(len(peaks) / len(words), 3),
            "predicted_syllables": round(float(preds_raw.sum()), 1)}
    if len(strong) == 0 or len(peaks) < len(words):
        meta["rejected"] = "أنوية أقل من الكلمات أو لا كلام قوي"
        return None, meta
    ratio = len(peaks) / preds_raw.sum()
    meta["nuclei_pred_ratio"] = round(float(ratio), 3)
    if not (NUCLEI_PER_WORD_RANGE[0] <= meta["nuclei_per_word"]
            <= NUCLEI_PER_WORD_RANGE[1]
            and NUCLEI_PRED_RATIO_RANGE[0] <= ratio
            <= NUCLEI_PRED_RATIO_RANGE[1]):
        meta["rejected"] = (f"أنوية {len(peaks)} لـ{len(words)} كلمة "
                            f"(متوقع {preds_raw.sum():.0f} مقطعًا) "
                            "خارج نطاق المعقول")
        return None, meta
    nov = _novelty(_logmel(samples, sample_rate))
    onset = v2.spectral_flux_onset(samples, sample_rate)
    lf = _log_f0(samples, sample_rate)
    n = min(len(db), len(nov), len(onset), len(lf))
    m_total = len(peaks)
    bnd = np.zeros(m_total + 1, dtype=int)
    bnd[0] = max(0, int(strong[0]) - 2)
    bnd[m_total] = min(n - 1, int(strong[-1]) + 3)
    bscore = np.zeros(m_total + 1)
    for j in range(1, m_total):
        a, b = int(peaks[j - 1]) + 3, int(peaks[j]) - 3
        if b <= a:
            bnd[j] = (int(peaks[j - 1]) + int(peaks[j])) // 2
            continue
        seg = nov[a:b] + 0.7 * onset[a:b] \
            - 0.06 * (env[a:b] - env[a:b].min())
        k = a + int(np.argmax(seg))
        bnd[j] = k
        jump = float(np.median(lf[k + 2:k + 7])
                     - np.median(lf[max(0, k - 7):k - 2]))
        bscore[j] = (W_FLUX * float(onset[k]) + W_NOV * float(nov[k])
                     + W_F0 * float(np.clip(jump / 0.05, -1.5, 1.5)))
    preds = preds_raw * (m_total / preds_raw.sum())
    # مدة متوقعة بمعدل مقطع محلي (وسيط فواصل الأنوية حول الموضع
    # التراكمي المتوقع للكلمة): معدل الجملة يتغير، ومتوسط عالمي
    # واحد يعاقب كلمات الجمل البطيئة فيدفع DP لتقليل أنويتها وانجراف
    intervals = np.diff(bnd).astype(float)
    cum_pred = np.concatenate([[0.0], np.cumsum(preds)])
    local_syl_dur = np.array([
        np.median(intervals[max(0, int(cum_pred[i]) - 15):
                            int(cum_pred[i]) + 16])
        for i in range(len(words))])
    expected = preds * local_syl_dur
    n_words, inf = len(words), float("inf")
    dp = {(0, 0): 0.0}
    back = {}
    for i in range(n_words + 1):
        for j in range(m_total + 1):
            cur = dp.get((i, j))
            if cur is None:
                continue
            if j < m_total:                       # تخطي نواة زائفة
                c = cur + SKIP_NUCLEUS_COST
                if c < dp.get((i, j + 1), inf):
                    dp[(i, j + 1)] = c
                    back[(i, j + 1)] = ((i, j), 0)
            if i < n_words:
                for m in range(1, 7):             # كلمة = m أنوية
                    if j + m > m_total:
                        break
                    dur = float(bnd[j + m] - bnd[j])
                    c = cur + W_SYL * (m - preds[i]) ** 2 \
                        + W_DUR * (math.log(max(dur, 6.0)
                                            / expected[i]) ** 2) \
                        - (bscore[j + m] if j + m < m_total else 0.0)
                    if c < dp.get((i + 1, j + m), inf):
                        dp[(i + 1, j + m)] = c
                        back[(i + 1, j + m)] = ((i, j), m)
    if (n_words, m_total) not in dp:
        meta["rejected"] = "لا مسار إسناد كلمات↔أنوية"
        return None, meta
    spans, state = [], (n_words, m_total)
    while state != (0, 0):
        prev, m = back[state]
        if m:
            spans.append((int(bnd[prev[1]]), int(bnd[state[1]])))
        state = prev
    spans.reverse()
    if len(spans) != n_words:
        meta["rejected"] = f"إسناد أعطى {len(spans)} فترة لـ{n_words} كلمة"
        return None, meta
    out = []
    for word, (a, b) in zip(words, spans):
        inside = voiced[a:b]
        out.append({"word": word, "start": round(a * HOP, 3),
                    "end": round(max(b * HOP, a * HOP + 0.05), 3),
                    "confidence": round(float(np.clip(
                        inside.mean() if len(inside) else 0, 0, 1)), 3),
                    "source": "syllable_nuclei_dp"})
    meta["dp_cost"] = round(float(dp[(n_words, m_total)]), 3)
    return out, meta


# =====================================================================
# جزر بإسناد مُصلح + بوابة بنية الفجوات
# =====================================================================
def align_words_islands_fixed(words, samples, sample_rate=SAMPLE_RATE):
    """جزر الطاقة القائمة بإسناد لا ينجرف مع تباين مدد الكلمات:
    عقوبات تخطي/دمج/قسم أعلى وأولوية مدة لكل كلمة من طولها."""
    words = [w for w in words if w.strip()]
    if not words:
        raise ValueError("لا كلمات للمحاذاة")
    fix, v2, sp = _fix(), _v2(), _spliced()
    db, voiced, vad = fix.compute_energy_and_voiced_probability(
        np.asarray(samples, dtype=np.float32))
    isl, info = sp.detect_word_islands(db, len(words))
    meta = {"method": "word_islands_dp_fixed", "vad": vad, **info}
    ratio = len(isl) / len(words) if isl else 0.0
    meta["island_ratio"] = round(ratio, 3)
    if not (sp.ISLAND_RATIO_RANGE[0] <= ratio <= sp.ISLAND_RATIO_RANGE[1]):
        meta["rejected"] = f"جزر {len(isl)} مقابل {len(words)} كلمة"
        return None, meta
    floor, peak = info["floor_db"], info["peak_db"]
    isl = sp._refine_edges(db, isl, floor + 0.18 * (peak - floor))
    onset = v2.spectral_flux_onset(samples, sample_rate)
    total = (isl[-1][1] - isl[0][0] + 1) * HOP
    lens = np.array([max(1, len(w.strip("*"))) for w in words], float)
    factors = np.clip((lens / lens.mean()) ** 0.6, 0.65, 1.5)
    factors /= factors.mean()
    expected = total / len(words) * factors

    def dcost(d, i):
        return 3.0 * (math.log(max(d, 0.03) / expected[i]) ** 2)

    def orew(fr):
        return -0.6 * float(onset[max(0, fr - 2):fr + 3].max())

    n, m = len(words), len(isl)
    inf = float("inf")
    band = max(12, int(0.3 * n) + 4)
    dp, back = {(0, 0): 0.0}, {}
    for i in range(n + 1):
        for j in range(max(0, i - band), min(m, i + band) + 1):
            cur = dp.get((i, j))
            if cur is None:
                continue
            moves = []
            if i < n and j < m:
                a, b = isl[j]
                moves.append((i + 1, j + 1,
                              dcost((b - a + 1) * HOP, i) + orew(a),
                              ("1w1i", j)))
            if i < n and j + 1 < m:
                a, b = isl[j][0], isl[j + 1][1]
                moves.append((i + 1, j + 2,
                              dcost((b - a + 1) * HOP, i) + orew(a) + 2.5,
                              ("1w2i", j)))
            if i + 1 < n and j < m:
                a, b = isl[j]
                half = (b - a + 1) * HOP / 2
                moves.append((i + 2, j + 1,
                              dcost(half, i) + dcost(half, i + 1)
                              + orew(a) + 2.5, ("2w1i", j)))
            if j < m:
                moves.append((i, j + 1, 4.0, ("skip", j)))
            for ni, nj, c, how in moves:
                if abs(nj - ni) > band:
                    continue
                if cur + c < dp.get((ni, nj), inf):
                    dp[(ni, nj)] = cur + c
                    back[(ni, nj)] = ((i, j), how)
    if (n, m) not in dp:
        meta["rejected"] = "لا مسار إسناد كلمات↔جزر ضمن النطاق"
        return None, meta
    spans, state = [], (n, m)
    while state != (0, 0):
        prev, (kind, j) = back[state]
        if kind == "1w1i":
            spans.append((isl[j][0], isl[j][1]))
        elif kind == "1w2i":
            spans.append((isl[j][0], isl[j + 1][1]))
        elif kind == "2w1i":
            a, b = isl[j]
            lo = a + int(0.3 * (b - a))
            hi = a + int(0.7 * (b - a))
            seg = db[lo:hi + 1] - 8.0 * onset[lo:hi + 1]
            cut = lo + int(np.argmin(seg)) if len(seg) else (a + b) // 2
            spans.append((cut, b))
            spans.append((a, cut - 1))
        state = prev
    spans.reverse()
    if len(spans) != n:
        meta["rejected"] = f"إسناد أعطى {len(spans)} فترة لـ{n} كلمة"
        return None, meta
    out = []
    for word, (a, b) in zip(words, spans):
        inside = voiced[a:b + 1]
        out.append({"word": word, "start": round(a * HOP, 3),
                    "end": round((b + 1) * HOP, 3),
                    "confidence": round(float(np.clip(
                        inside.mean() if len(inside) else 0, 0, 1)), 3),
                    "source": "word_islands_dp_fixed"})
    meta["dp_cost"] = round(float(dp[(n, m)]), 3)
    return out, meta


def gap_structure(words, samples):
    """إحصاء بوابة الفجوات: عمق ما بين الجزر ونسبتها وعدد الأنوية،
    وقرار المسار. عمق كبير = فجوات صمت حقيقية بين الكلمات."""
    fix, sp = _fix(), _spliced()
    db, voiced, vad = fix.compute_energy_and_voiced_probability(
        np.asarray(samples, dtype=np.float32))
    isl, info = sp.detect_word_islands(db, len(words))
    depth = None
    if len(isl) >= 2:
        gap_db = [float(np.median(db[b + 1:c]))
                  for (a, b), (c, _d) in zip(isl, isl[1:]) if c > b + 1]
        isl_db = [float(np.median(db[a:b + 1])) for a, b in isl]
        if gap_db:
            depth = round(float(np.median(isl_db)
                                - np.median(gap_db)), 2)
    _env, peaks, _strong = detect_syllable_nuclei(db, voiced)
    ratio = len(isl) / len(words) if words else 0.0
    use_islands = bool(depth is not None
                       and depth >= GAP_DEPTH_ISLANDS_DB
                       and ISLAND_RATIO_RANGE[0] <= ratio
                       <= ISLAND_RATIO_RANGE[1])
    return {"islands": len(isl), "island_ratio": round(ratio, 3),
            "gap_depth_db": depth,
            "dynamic_range_db": round(info.get("peak_db", 0)
                                      - info.get("floor_db", 0), 2)
            if info else None,
            "nuclei": int(len(peaks)),
            "nuclei_per_word": round(len(peaks) / len(words), 3)
            if words else None,
            "decision": "islands" if use_islands else "nuclei",
            "vad": vad}


def _align_global(words, samples):
    """بوابة فجوات ← جزر مُصلحة أو أنوية مقاطع، ورجوع معلن لـv2."""
    gate = gap_structure(words, samples)
    order = ([align_words_islands_fixed, align_words_nuclei]
             if gate["decision"] == "islands"
             else [align_words_nuclei, align_words_islands_fixed])
    rejected = []
    for fn in order:
        out, meta = fn(words, samples)
        if out is not None:
            return out, {**meta, "gate": gate, "rejected_paths": rejected}
        rejected.append({"path": meta["method"],
                         "reason": meta.get("rejected")})
    v2_words = _v2().align_words_spectral_dp(words, samples)
    return v2_words, {"method": "spectral_flux_dp_v2_fallback",
                      "gate": gate, "rejected_paths": rejected}


def align_caption_words_continuous(audio_path=None, script_text=None,
                                   anchors=None):
    """نفس عقد align_caption_words_spliced: مراسٍ جمل إن طابقت
    السكربت (محاذاة كل جملة داخل نافذتها بالبوابة نفسها)، وإلا
    محاذاة عالمية ببوابة الفجوات، ثم فك التصاق دائمًا مع تقرير."""
    if not audio_path or not script_text:
        raise ValueError("يلزم audio_path + script_text")
    fix, sp = _fix(), _spliced()
    samples = fix.decode_audio_mono_16k(audio_path)
    duration = len(samples) / SAMPLE_RATE
    script_words = script_text.split()
    words, meta = None, {}
    if anchors:
        anchor_words = []
        for a in anchors:
            anchor_words += a["text"].split()
        if [w.replace("**", "") for w in anchor_words] == \
                [w.replace("**", "") for w in script_words]:
            words, per = [], []
            for si, a in enumerate(anchors):
                s0 = max(0, int(a["start"] * SAMPLE_RATE))
                s1 = min(len(samples), int(a["end"] * SAMPLE_RATE))
                sub, smeta = _align_global(a["text"].split(),
                                           samples[s0:s1])
                for w in sub:
                    w = dict(w)
                    w["start"] = round(w["start"] + a["start"], 3)
                    w["end"] = round(w["end"] + a["start"], 3)
                    w["sent"] = si
                    words.append(w)
                per.append({"sent": si, "start": a["start"],
                            "end": a["end"], "method": smeta["method"],
                            "gate": smeta.get("gate")})
            meta = {"method": "sentence_anchored_continuous",
                    "anchors": len(anchors), "per_sentence": per}
        else:
            meta = {"anchors_rejected": "نص المراسٍ لا يطابق السكربت"}
    if words is None:
        words, gmeta = _align_global(script_words, samples)
        meta = {**meta, **gmeta}
    _db, voiced, vad = fix.compute_energy_and_voiced_probability(samples)
    meta.update({"vad": vad, "audio_duration": round(duration, 3),
                 "speech_segments": fix.detect_speech_segments(voiced),
                 "forced_aligner_available": False})
    words, repair = sp.repair_word_timing(words, duration=duration)
    meta["timing_repair"] = repair
    meta["note"] = ("بوابة عمق فجوات: جزر مُصلحة الإسناد بفجوات، "
                    "وأنوية مقاطع+DP بلا فجوات، ورجوع v2 معلن عند "
                    "الشك؛ ليست محاذاة قسرية فونيمية ولا توقيت ASR")
    return words, meta


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="محاذاة كلمات بلا فجوات")
    ap.add_argument("audio")
    ap.add_argument("script")
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(a.script, encoding="utf-8") as f:
        script = f.read()
    words, meta = align_caption_words_continuous(audio_path=a.audio,
                                                 script_text=script)
    print(json.dumps({"words": words, "meta": meta},
                     ensure_ascii=False, indent=1))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"words": words, "meta": meta}, f,
                      ensure_ascii=False, indent=1)
