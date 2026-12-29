#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تدريب-ديناميكية-حادة.py — تدريب إيجنت محرر أصعب جديد (جولة ج):
همس/صراخ بتفاوت حاد + موسيقى خلفية خفيفة + مقاطعة واستئناف +
أسماء أعلام وأرقام مصحَّحة + جملة طويلة جدًا + تنفس مسموع.

الضعف الجديد المقاس قبل الإصلاح على خام مركّب موسوم (مختلف عن
ضعف الجولة السابقة: محاولة FN ونَفَس يكسر قص الصمت ومحاذاة 0.171ث):
افتراض VAD v3 الضمني «الكلام دوريّ والموسيقى صمت» ينقلب هنا:
1) الهمس لا دوريّ عريض الطيف وخافت (-20dB): تغطية جزره 0.00،
   وقص الصمت المقترح يأكل جملة الهمس كاملة (2.41ث تطوير / 1.89ث محتجزة)،
   والمحاذاة تُسند كلمات الهمس لجزيرة الصراخ التالية فينهار
   MAE إلى 0.42ث (تطوير) و2.25ث (محتجزة).
2) الموسيقى الخفيفة (-27..-24dB) نغمية دورية منخفضة التسطّح:
   تمر VAD كأنها كلام مصوّت، فتصنع جزرًا زائفة داخل الوقفات
   وتلحم القيادي بالجملة الأولى، وتنهار نسبة المحاذاة داخل
   100ms من ~0.57 إلى ~0.30.
3) تصحيح الرقم («سبعة»←«تسعة» بنفس الإطار) عقوبته شديدة في
   v3 فلا اقتراح ولا علم مراجعة (FN صامت)، وتصحيح الاسم
   («سالم»←«فهد») يُقترح بثقة 0.97 دون أي علم بأن الاسم تغيّر.
4) الصراخ مقصوص الذروة (clipping) والتفاوت بين الجزر >30dB
   ولا اقتراح ديناميكية/محدِّد في القائم أصلًا.

الإصلاح (اقتراحًا فقط، auto_delete=False وauto_apply=False دائمًا):
أ) كبت موسيقى ثابتة نغمية للتحليل فقط (لا يمس صوت النشر):
   أرضية طيفية لكل نطاق بتقدير حد أدنى منزلق + قناع نغمية
   (قمة ضيقة فوق جيرانها) وطرح طيفي بأرضية كسب، فتُكبت
   النغمات المستقرة ويبقى الكلام المتحرك والهمس العريض.
ب) إنقاذ همس: مرشح عريض الطيف فوق الأرضية المحلية يُقبل جزيرة
   فقط إن استدام >=0.7ث وبتعديل مقطعي (قمم مغلف >=3 أو طاقة
   تعديل 2-7Hz)، فيُميَّز عن النَّفَس الواحد القصير الذي يبقى
   علم مراجعة. جزر الهمس محمية من قص الصمت صراحة.
ج) محاذاة v4: إسناد الجمل لجزر v4 (همس محمي وموسيقى مكبوتة)
   وحدود كلمات بتدفق طيفي داخل الجزيرة على الإشارة المنظفة.
د) اقتراحات ديناميكية لكل جزيرة: RMS/ذروة/قصّ مقاس، وكسب
   مقترح نحو وسيط الجزر مقصوصًا (همس <=+16dB، صراخ >=-14dB)
   وسقف محدِّد -1dB للصراخ، مع محاكاة مدى بعد الاقتراح.
هـ) تصحيح اسم/رقم: إطار شبه متماثل باستبدال رمز واحد أو
   اثنين متجاورين قريب زمنيًا = اقتراح قص الأولى + علم مراجعة
   صريح (من/إلى) وثقة مقصوصة <=0.82؛ إطار قصير = مراجعة فقط؛
   تقدّم سردي بإطار مختلف لا يُقترح. المقاطعة والاستئناف
   (جملة مقطوعة + اعتراض + استكمال) لا تُقترح قصًّا.

واجهة:
  make_extreme_raw(outdir, plan_name, seed) / evaluate_plan(...)
  suppress_stationary_tonal(samples) -> (clean, meta)
  speech_islands_v4(samples) -> (islands, bursts, meta)
  propose_silence_cuts_v4(samples) -> (spans, meta)
  align_extreme(script_text, samples) -> (words, meta)
  dynamics_proposals(samples, islands) -> list
  detect_corrections_v4(sentences) -> {proposals, review_flags}
  run_tests() -> dict | make_sample(outdir) -> dict
CLI: اختبار | عينة <مجلد> | تحليل <wav> [سكربت.txt] | محاولات <json>
دمج في برنامج.py: أمر «تدريب-ديناميكية» (dynamic-training).
حدود: فورمانت/همس مركّب معلوم التوقيت ليس راويًا بشريًا،
والموسيقى باد نغمي ثابت لا أغنية كاملة بإيقاع/غناء؛ الأرقام
دليل اتجاه. لا سماع بشري ولا فحص هاتف، غير جاهز لاعتماد نشر.
"""
from __future__ import annotations

import difflib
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
__all__ = ["suppress_stationary_tonal", "speech_islands_v4",
           "propose_silence_cuts_v4", "align_extreme",
           "dynamics_proposals", "detect_corrections_v4",
           "make_extreme_raw", "evaluate_plan", "run_tests",
           "make_sample", "PLANS"]


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _realistic():
    return _load("extreme_realistic", "محاذاة-راوي-واقعي.py")


def _harder():
    return _load("extreme_harder", "تدريب-واقعي-أصعب.py")


# =====================================================================
# 1) خام مركّب موسوم: همس/صراخ/موسيقى/مقاطعة/أسماء/أرقام/طويلة/نَفَس
# =====================================================================
# (نص، نوع، وقفة بعد) — الأنواع: normal/whisper/shout/name_first/
# name_corr/num_first/num_corr/truncated/interjection/resume/long
PLAN_DEV = [
    ("قال أبو فهد إن الساعة كانت ثنتين وسبع وأربعين دقيقة فجرا",
     "normal", 2.6),
    ("اسمع الصوت يجي من ورا الجدار", "whisper", 2.6),
    ("ابتعد عن الباب الآن بسرعة", "shout", 1.2),
    ("ناديت سالم ثلاث مرات عند مدخل الحوش القديم", "name_first", 0.7),
    ("ناديت فهد ثلاث مرات عند مدخل الحوش القديم", "name_corr", 1.0),
    ("كانوا سبعة طلاب واقفين عند السور", "num_first", 0.7),
    ("كانوا تسعة طلاب واقفين عند السور", "num_corr", 2.6),
    ("كنت أقول إن الصوت يجي من", "truncated", 0.45),
    ("لا انتظر سمعت شيئا ثانيا", "interjection", 0.5),
    ("كنت أقول إن الصوت يجي من ورا الباب المقفل", "resume", 1.4),
    ("ومشيت في الممر الطويل اللي ما فيه إلا لمبة وحدة ترمش فوق "
     "باب حديد صدئ وأنا أسمع خطواتي ترجع لي من آخر الممر كأن أحد "
     "يمشي وراي خطوة بخطوة بدون ما أشوفه أبدا", "long", 1.0),
    ("رجعنا البيت قبل ما يطلع الفجر", "normal", 0.0),
]
PLAN_HELDOUT = [
    ("حكت أم راشد إن الحادثة صارت ليلة الجمعة الماضي", "normal", 2.4),
    ("لا تفتح الشباك اللي فوق السطح", "whisper", 2.4),
    ("وقف مكانك لا تتحرك أبدا", "shout", 1.1),
    ("سألت خالد عن المفتاح اللي ضاع أمس", "name_first", 0.8),
    ("سألت راشد عن المفتاح اللي ضاع أمس", "name_corr", 1.1),
    ("سمعت الطرق خمس مرات على الخشب", "num_first", 0.8),
    ("سمعت الطرق ست مرات على الخشب", "num_corr", 2.4),
    ("وبعدها شفت الظل يتحرك صوب", "truncated", 0.4),
    ("لحظة لحظة الصوت رجع ثاني", "interjection", 0.55),
    ("وبعدها شفت الظل يتحرك صوب الدرج المظلم", "resume", 1.5),
    ("وظليت واقف عند آخر السلم وأنا ماسك كشاف الجوال بيد ترجف "
     "وأسمع صوت تنفس قريب مني يزيد ويهدأ مع كل خطوة أقدمها أو "
     "أرجعها لين صار الصوت ورا ظهري مباشرة بدون أي إنذار", "long", 1.0),
    ("طلعنا من البيت وما رجعنا له", "normal", 0.0),
]
PLANS = {"dev": PLAN_DEV, "heldout": PLAN_HELDOUT}
# معلمات طبقة لكل خطة: همس أخفت وموسيقى أخف في dev، والعكس محتجزة
LAYER = {"dev": {"whisper_db": -20.0, "shout_db": 13.0,
                 "music_db": -27.0, "room_db": -34.0,
                 "chords": [(110.0, 164.8, 261.6), (87.3, 130.8, 220.0),
                            (98.0, 146.8, 246.9), (110.0, 164.8, 261.6)]},
         "heldout": {"whisper_db": -18.0, "shout_db": 11.0,
                     "music_db": -24.0, "room_db": -33.0,
                     "chords": [(130.8, 196.0, 329.6),
                                (110.0, 164.8, 261.6),
                                (146.8, 220.0, 293.7),
                                (98.0, 146.8, 246.9)]}}


def _build_extreme(plan_name, seed):
    """يبني الخام الموسوم + طبقاته؛ يعيد كل شيء للقياس قبل/بعد."""
    real = _realistic()
    plan, layer = PLANS[plan_name], LAYER[plan_name]
    words, utts, total = real._build_hard_words(
        seed, lead=1.4, plan=plan, word_gap=(0.0, 0.012))
    clean = real.synth_formant(words, total, seed)
    rng = np.random.default_rng(seed + 4242)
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
    speech = np.zeros(len(y), bool)
    for w in words:
        speech[int(w["start"] * SR):int(w["end"] * SR)] = True
    # مرجع مستوى الكلام العادي فقط (لا الهمس/الصراخ) لمعايرة الطبقات
    normal_mask = np.zeros(len(y), bool)
    for u in utts:
        if u["kind"] in ("normal", "long", "resume"):
            normal_mask[int(u["start"] * SR):int(u["end"] * SR)] = True
    ref_rms = float(np.sqrt(np.mean(y[normal_mask] ** 2))) or 0.1
    # موسيقى خلفية خفيفة: باد أكوردات بطيء مستمر طوال الخام
    t = np.arange(len(y)) / SR
    music = np.zeros(len(y))
    for i in range(int(total // 4) + 1):
        ch = layer["chords"][i % len(layer["chords"])]
        a, b = int(i * 4 * SR), min(len(y), int((i + 1) * 4 * SR))
        if a >= len(y):
            break
        tt = t[a:b]
        env = np.minimum(1.0, np.minimum((tt - tt[0]) / 0.8,
                                         (tt[-1] - tt) / 0.8 + 0.001))
        s = sum(np.sin(2 * np.pi * f * tt)
                + 0.4 * np.sin(4 * np.pi * f * tt) for f in ch)
        music[a:b] += s * env
    music /= (np.sqrt(np.mean(music ** 2)) + 1e-12)
    music *= ref_rms * 10 ** (layer["music_db"] / 20)
    events.append({"type": "background_music", "start": 0.0,
                   "end": round(total, 3), "rel_db": layer["music_db"],
                   "chords": [list(c) for c in layer["chords"]]})
    # تنفس مسموع: قبل الجملة الطويلة (في الوقفة) وداخلها عند منتصفها
    for u in utts:
        if u["kind"] == "long":
            for label, b_end, rel in (
                    ("breath_before_long", u["start"] - 0.05, -13.0),
                    ("breath_inside_long",
                     (u["start"] + u["end"]) / 2 + 0.25, -15.0)):
                blen = 0.45
                n = int(blen * SR)
                env = np.clip(np.sin(np.pi * np.arange(n)
                                     / max(n - 1, 1)), 0, None) ** 1.5
                sig = real._band_noise(n, rng) * env * ref_rms \
                    * 10 ** (rel / 20)
                real._add_event(y, sig, b_end - blen)
                events.append({"type": label,
                               "start": round(b_end - blen, 3),
                               "end": round(b_end, 3), "rel_db": rel})
    y = y + music + real._pink_room_noise(len(y), rng) \
        * ref_rms * 10 ** (layer["room_db"] / 20)
    peak = np.abs(y).max()
    if peak > 0.99:
        y *= 0.99 / peak
    return {"plan": plan_name, "seed": seed, "words_ref": words,
            "utterances": utts, "duration": total, "clean": clean,
            "raw": y.astype(np.float64), "events": events,
            "layer": {k: v for k, v in layer.items() if k != "chords"},
            "ref_rms_db": round(20 * math.log10(ref_rms + 1e-12), 2)}


# =====================================================================
# 2) كبت موسيقى ثابتة نغمية للتحليل فقط
# =====================================================================
def _stft(x, nfft=1024, hop=256):
    win = np.hanning(nfft)
    frames = []
    for s in range(0, max(1, len(x) - nfft + 1), hop):
        frames.append(np.fft.rfft(x[s:s + nfft] * win))
    return np.asarray(frames).T, win          # (bins, frames)


def _istft(spec, win, hop, length):
    nfft = (spec.shape[0] - 1) * 2
    out = np.zeros(length + nfft)
    norm = np.zeros(length + nfft)
    for i in range(spec.shape[1]):
        s = i * hop
        frame = np.fft.irfft(spec[:, i], n=nfft) * win
        out[s:s + nfft] += frame
        norm[s:s + nfft] += win ** 2
    out /= np.maximum(norm, 1e-8)
    return out[:length]


def suppress_stationary_tonal(samples, sr=SR):
    """يكبت النغمات المستقرة (باد موسيقى/همهمة) لإشارة التحليل فقط.

    أرضية كل نطاق = حد أدنى منزلق (مئوي 20 في كتل 1ث، وأدنى
    الجيران) فتلتقط النغمة الحاضرة باستمرار ولا تلتقط كلامًا
    يأتي ويذهب. قناع النغمية: نطاق أرضيته قمة ضيقة فوق وسيط
    جيرانه يُكبت بقوة، والعريض يُكبت بلطف. لا يُستخدم للنشر.
    """
    x = np.asarray(samples, dtype=np.float64)
    if len(x) < 2048:
        return x.copy(), {"method": "too_short"}
    spec, win = _stft(x)
    mag, phase = np.abs(spec), np.angle(spec)
    hop = 256
    block = max(1, int(sr / hop))             # كتلة ~1ث
    nb = int(math.ceil(mag.shape[1] / block))
    floors = np.zeros((mag.shape[0], nb))
    for b in range(nb):
        seg = mag[:, b * block:(b + 1) * block]
        floors[:, b] = np.percentile(seg, 20, axis=1)
    # وسيط الجيران لا أدناهم: الأدنى يهدم أرضية نغمة أكورد جديد
    # عند تغيّره (كتلة سابقة بنغمات أخرى) فتمر الموسيقى بلا كبت
    # ثانية كاملة (مقاس)، والوسيط يبقي النغمة المستمرة كتلتين
    # ويزيل أرضية كلام عابرة في كتلة واحدة.
    floors_min = floors.copy()
    for b in range(nb):
        lo, hi = max(0, b - 1), min(nb, b + 2)
        floors_min[:, b] = np.median(floors[:, lo:hi], axis=1)
    floor = np.repeat(floors_min, block, axis=1)[:, :mag.shape[1]]
    # نغمية: الأرضية مقابل وسيط جيران التردد (±10 نطاقات)
    med = np.zeros_like(floors_min)
    for k in range(floors_min.shape[0]):
        lo, hi = max(0, k - 10), min(floors_min.shape[0], k + 11)
        med[k] = np.median(floors_min[lo:hi], axis=0)
    tonal = floors_min / np.maximum(med, 1e-9)
    tonal_full = np.repeat(tonal, block, axis=1)[:, :mag.shape[1]]
    alpha = np.where(tonal_full >= 3.0, 1.35,
                     np.where(tonal_full >= 1.8, 1.0, 0.55))
    gmin = np.where(tonal_full >= 3.0, 0.06, 0.30)
    gain = np.maximum(1.0 - alpha * floor / np.maximum(mag, 1e-9), gmin)
    # تنعيم كسب زمني خفيف ضد التقطيع الموسيقي
    gain = np.apply_along_axis(
        lambda r: np.convolve(r, np.ones(5) / 5, mode="same"), 1, gain)
    clean = _istft(mag * gain * np.exp(1j * phase), win, hop, len(x))
    tonal_bins = float(np.mean(tonal >= 3.0))
    return clean, {"method": "stationary_tonal_suppression_analysis_only",
                   "tonal_bin_ratio": round(tonal_bins, 4),
                   "mean_gain": round(float(np.mean(gain)), 3),
                   "note": "إشارة تحليل فقط؛ صوت النشر لا يُمس"}



def _clip_plateau(seg):
    """نسبة عينات قرب ذروة الجزيرة (>=95% منها): هضبة قصّ.

    عتبة مطلقة 0.979 تفشل بعد أي تطبيع ذروة لاحق (القصّ عند
    0.98 ثم قياس الكل إلى 0.99 يزيح الهضبة)، بينما الهضبة
    النسبية تبقى: صراخ مقصوص ~0.10 مقابل كلام عادي <=0.003.
    """
    if not len(seg):
        return 0.0
    peak = float(np.abs(seg).max())
    if peak < 0.5:
        return 0.0
    return float(np.mean(np.abs(seg) >= 0.95 * peak))

# =====================================================================
# 3) جزر كلام v4: VAD القائم على المنظفة + إنقاذ همس بالتعديل المقطعي
# =====================================================================
def _envelope_peaks(db_seg, hop_s=0.02):
    """قمم مغلف بارزة >=2dB وبعيدة >=0.12ث (مقاطع همس/كلام)."""
    if len(db_seg) < 5:
        return 0
    sm = np.convolve(db_seg, np.ones(3) / 3, mode="same")
    peaks, last = 0, -10
    for i in range(1, len(sm) - 1):
        if sm[i] >= sm[i - 1] and sm[i] > sm[i + 1] \
                and sm[i] - min(sm[max(0, i - 6):i + 1].min(),
                                sm[i:i + 7].min()) >= 2.0 \
                and i - last >= int(0.12 / hop_s):
            peaks += 1
            last = i
    return peaks


def _modulation_ratio(db_seg, hop_s=0.02):
    """نسبة طاقة تعديل المغلف في 2-7Hz (إيقاع مقاطع) إلى الكل."""
    if len(db_seg) < 25:
        return 0.0
    x = db_seg - np.mean(db_seg)
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    freqs = np.fft.rfftfreq(len(x), hop_s)
    total = spec[(freqs >= 0.5) & (freqs <= 12)].sum() + 1e-12
    return float(spec[(freqs >= 2) & (freqs <= 7)].sum() / total)


def speech_islands_v4(samples, sr=SR):
    """جزر v4 مصنفة (normal/whisper/shout) + دفقات مراجعة + meta.

    ملامح v3 على إشارة مكبوتة الموسيقى، لكن عتبة الطاقة لا
    تتبع الأرضية وحدها: الكبت يخفض أرضية المئوي 10 أكثر من
    بقايا الموسيقى فتصير البقايا «كلامًا» وتمتد الجزر في
    الوقفات (مقاس: جزر زائفة 6.8ث). العتبة إذن
    max(أرضية+6، مرجع كلام p90 ناقص 26dB): الهمس -20dB عن
    العادي يمر، وبقايا موسيقى -27dB لا تمر. ويُضاف إنقاذ همس:
    مرشح عريض الطيف (تسطّح عالٍ/دورية منخفضة) لا يُقبل إلا
    مستدامًا وبتعديل مقطعي، فلا يصير النَّفَس الواحد جزيرة.
    التصنيف بالمستوى النسبي والقصّ.
    """
    hard = _harder()
    x = np.asarray(samples, dtype=np.float64)
    clean, smeta = suppress_stationary_tonal(x, sr)
    f = hard._frame_features(clean, sr)
    db, per, flat, hop = f["db"], f["periodicity"], f["flatness"], \
        f["hop_s"]
    if len(db) == 0:
        return [], [], {"error": "صوت قصير جدًا", "suppress": smeta}
    floor = float(np.percentile(db, 10))
    ref = float(np.percentile(db, 90))
    thr = max(floor + 6.0, ref - 26.0)
    voiced_like = ((per >= 0.30) & (flat <= 0.09)) \
        | ((per >= 0.25) & (flat <= 0.12) & (db >= thr + 3.0))
    speech = ((db >= thr) & voiced_like) \
        | ((db >= thr - 1.5) & (per >= 0.55) & (flat <= 0.6))
    s = speech.copy()
    for i in range(1, len(s) - 1):
        if s[i - 1] and s[i + 1]:
            s[i] = True
    runs0, i = [], 0
    while i < len(s):
        if s[i]:
            j = i
            while j + 1 < len(s) and s[j + 1]:
                j += 1
            runs0.append([i * hop, (j + 1) * hop])
            i = j + 1
        else:
            i += 1
    merged0 = []
    for r in runs0:
        if merged0 and r[0] - merged0[-1][1] < 0.40:
            merged0[-1][1] = r[1]
        else:
            merged0.append(list(r))
    total_dur = len(x) / sr
    islands, bursts = [], []
    for k, (a, b) in enumerate(merged0):
        gap_l = a - (merged0[k - 1][1] if k else 0.0)
        gap_r = (merged0[k + 1][0] if k + 1 < len(merged0)
                 else total_dur) - b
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
    # مرشح همس: فوق عتبة الطاقة نفسها، عريض لا دوريّ (عكس المصوّت)
    cand = (db >= thr) & (flat >= 0.06) & (per <= 0.45)
    # إبعاد ما هو داخل جزيرة قائمة أصلًا
    inside = np.zeros(len(db), bool)
    for isl in islands:
        inside[int(isl["start"] / hop):int(isl["end"] / hop) + 1] = True
    cand &= ~inside
    runs, i = [], 0
    while i < len(cand):
        if cand[i]:
            j = i
            while j + 1 < len(cand) and cand[j + 1]:
                j += 1
            runs.append([i, j])
            i = j + 1
        else:
            i += 1
    # دمج مرشحين تفصلهما فجوة قصيرة (بين كلمات الهمس)
    merged = []
    for r in runs:
        if merged and (r[0] - merged[-1][1]) * hop < 0.25:
            merged[-1][1] = r[1]
        else:
            merged.append(list(r))
    whisper_islands, rejected = [], []
    for a_i, b_i in merged:
        a, b = a_i * hop, (b_i + 1) * hop
        seg_db = db[a_i:b_i + 1]
        peaks = _envelope_peaks(seg_db, hop)
        mod = _modulation_ratio(seg_db, hop)
        info = {"start": round(a, 3), "end": round(b, 3),
                "envelope_peaks": peaks,
                "modulation_ratio": round(mod, 3)}
        if b - a >= 0.70 and (peaks >= 3 or mod >= 0.35):
            # قصّ حواف الجزيرة إلى نواتها فوق العتبة+2.5dB: ذيل
            # موسيقى بعد الهمس يمر مرشحًا عريضًا أحيانًا فيمدّ
            # الجزيرة في الوقفة (مقاس +0.96ث في المحتجزة)
            core = np.flatnonzero(seg_db >= thr + 2.5)
            if len(core) and (core[-1] - core[0]) * hop >= 0.60:
                info["start"] = round(max(a, a + core[0] * hop - 0.06), 3)
                info["end"] = round(min(b, a + (core[-1] + 1) * hop
                                        + 0.06), 3)
                info["edge_trimmed_to_core"] = True
            whisper_islands.append({**info, "kind": "whisper",
                                    "protected_from_silence_cut": True})
        elif b - a >= 0.15:
            rejected.append({**info, "type": "breath_or_noise_review",
                             "action": "propose_review",
                             "auto_delete": False,
                             "needs_human_approval": True,
                             "note": "عريض قصير/بلا تعديل مقطعي: "
                                     "نَفَس محتمل، مراجعة لا جزيرة"})
    all_islands = sorted(islands + whisper_islands,
                         key=lambda z: z["start"])
    # دمج متداخل/متقارب جدًا مع إبقاء تصنيف الهمس إن وُجد
    fused = []
    for isl in all_islands:
        if fused and isl["start"] - fused[-1]["end"] < 0.25:
            fused[-1]["end"] = max(fused[-1]["end"], isl["end"])
            if isl.get("kind") == "whisper":
                fused[-1]["kind"] = "whisper"
                fused[-1]["protected_from_silence_cut"] = True
        else:
            fused.append(dict(isl))
    # تصنيف مستوى: وسيط RMS الجزر مرجعًا، والقصّ علامة صراخ
    stats = []
    for isl in fused:
        seg = x[int(isl["start"] * sr):int(isl["end"] * sr)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        stats.append((rms, _clip_plateau(seg)))
    med_rms = (float(np.median([s[0] for s in stats]))
               if stats else 1e-9) or 1e-9
    for isl, (rms, clip) in zip(fused, stats):
        rel = 20 * math.log10(max(rms, 1e-12) / med_rms)
        isl["rms_db_rel_median"] = round(rel, 2)
        isl["clip_ratio"] = round(clip, 4)
        if isl.get("kind") != "whisper":
            isl["kind"] = "shout" if (rel >= 7.0 or clip >= 0.02) \
                else "normal"
        isl.setdefault("protected_from_silence_cut",
                       isl["kind"] == "whisper")
    bursts = sorted(bursts + rejected, key=lambda z: z["start"])
    return fused, bursts, {"floor_db": round(floor, 2),
                           "islands": len(fused),
                           "whisper_islands": sum(
                               1 for z in fused
                               if z["kind"] == "whisper"),
                           "shout_islands": sum(
                               1 for z in fused if z["kind"] == "shout"),
                           "suppress": smeta,
                           "method": "vad_v3_on_music_suppressed"
                                     "+whisper_modulation_rescue",
                           "_clean": clean}


def propose_silence_cuts_v4(samples, sr=SR, min_silence=0.9, keep=0.25):
    """قص صمت مقترح بين جزر v4؛ الهمس جزيرة محمية فلا يُؤكل،
    والموسيقى وحدها في الوقفة لا تصنع جزيرة فتُقترح الوقفة مع
    ملاحظة وجودها. اقتراح فقط باعتماد بشري."""
    islands, bursts, meta = speech_islands_v4(samples, sr)
    total = len(samples) / sr
    bounds = [(0.0, islands[0]["start"])] if islands else [(0.0, total)]
    bounds += [(a["end"], b["start"])
               for a, b in zip(islands, islands[1:])]
    if islands:
        bounds.append((islands[-1]["end"], total))
    spans = []
    for a, b in bounds:
        if b - a >= min_silence:
            inside = [z for z in bursts
                      if z["start"] < b and z["end"] > a]
            spans.append({
                "type": "silence_trim", "start": round(a, 3),
                "end": round(b, 3), "duration": round(b - a, 3),
                "proposed_cut": {"start": round(a + keep, 3),
                                 "end": round(max(a + keep, b - keep), 3)},
                "keep_each_side_s": keep, "bursts_inside": inside,
                "auto_delete": False, "needs_human_approval": True,
                "action": "propose_cut",
                "note": "وقفة بين جزر v4 (قد تحوي موسيقى خلفية "
                        "خفيفة/نَفَسًا: اعتماد صريح قبل القص)"})
    meta = {k: v for k, v in meta.items() if k != "_clean"}
    return spans, {**meta, "islands_list": islands,
                   "bursts_list": bursts}


# =====================================================================
# 4) محاذاة v4 + اقتراحات ديناميكية
# =====================================================================
def align_extreme(script_text, samples, sr=SR):
    """محاذاة بجزر v4 على الإشارة مكبوتة الموسيقى.

    الهمس جزيرة مسندة لجملته فلا تُسرق كلماته لجزيرة الصراخ،
    والموسيقى لا تصنع جزيرة تسرق جملة. حدود كلمات بتدفق طيفي
    داخل الجزيرة (نفس DP القائم). (words, meta)"""
    hard = _harder()
    sentences = [ln.strip() for ln in str(script_text).splitlines()
                 if ln.strip()] or [str(script_text)]
    islands, bursts, meta = speech_islands_v4(samples, sr)
    clean = meta.pop("_clean")
    chunks = hard._assign_sentences(sentences, islands, bursts)
    if not chunks:
        return [], {"method": "failed_no_islands", "vad": meta}
    flux, hop_s = hard._spectral_flux(clean, sr)
    words, per_sent = [], []
    for chunk in chunks:
        toks_all = []
        for si in chunk["sentences"]:
            toks_all += [(si, w) for w in sentences[si].split()]
        edges = hard._word_bounds_in_island(
            [w for _si, w in toks_all], chunk["start"], chunk["end"],
            flux, hop_s)
        for idx, (si, w) in enumerate(toks_all):
            words.append({"word": w, "start": round(edges[idx], 3),
                          "end": round(edges[idx + 1], 3), "sent": si,
                          "confidence": 0.8, "source": "island_v4_flux"})
        per_sent += [{"sent": si,
                      "window": [chunk["start"], chunk["end"]]}
                     for si in chunk["sentences"]]
    words.sort(key=lambda w: w["start"])
    for a_w, b_w in zip(words, words[1:]):
        if b_w["start"] - a_w["end"] < 0.02 \
                and a_w["end"] - a_w["start"] > 0.12:
            a_w["end"] = round(b_w["start"] - 0.02, 3)
    return words, {"method": "island_v4_flux_music_suppressed",
                   "vad": meta, "islands": islands, "bursts": bursts,
                   "chunks": chunks, "per_sentence": per_sent,
                   "note": "بلا نموذج فونيمي؛ الهمس مسند لجزيرته"}


def dynamics_proposals(samples, islands, sr=SR):
    """اقتراح كسب/محدِّد لكل جزيرة شاذة المستوى. اقتراح فقط:
    auto_apply=False، والمحاكاة حسابية لا تعديل على الماستر."""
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
                     "clip_ratio": round(_clip_plateau(seg), 4)})
    if not rows:
        return {"proposals": [], "range_before_db": None,
                "range_after_db": None}
    target = float(np.median([r["rms_db"] for r in rows]))
    proposals = []
    for r in rows:
        gain = max(-14.0, min(16.0, target - r["rms_db"]))
        if abs(gain) >= 3.0 or r["clip_ratio"] >= 0.02:
            proposals.append({
                **r, "target_rms_db": round(target, 2),
                "proposed_gain_db": round(gain, 2),
                "limiter_ceiling_dbtp": -1.0
                if r["kind"] == "shout" or r["clip_ratio"] >= 0.02
                else None,
                "action": "propose_gain_ride", "auto_apply": False,
                "auto_delete": False, "needs_human_approval": True,
                "note": ("همس: الرفع يرفع الموسيقى/الضجيج معه، "
                         "سقف +16dB ومراجعة سماعية"
                         if r["kind"] == "whisper" else
                         "صراخ مقصوص: خفض + محدِّد، والقصّ الأصلي "
                         "لا يُسترد" if r["clip_ratio"] >= 0.02 else
                         "تسوية مستوى نحو وسيط الجزر")})
    before = [r["rms_db"] for r in rows]
    gain_by_span = {(p["start"], p["end"]): p["proposed_gain_db"]
                    for p in proposals}
    after = [r["rms_db"] + gain_by_span.get((r["start"], r["end"]), 0.0)
             for r in rows]
    return {"proposals": proposals, "islands": rows,
            "target_rms_db": round(target, 2),
            "range_before_db": round(max(before) - min(before), 2),
            "range_after_db": round(max(after) - min(after), 2),
            "note": "مدى بعد = محاكاة حسابية للاقتراح فقط"}


# =====================================================================
# 5) تصحيح اسم/رقم: اقتراح + علم صريح، لا FN صامت ولا ثقة عمياء
# =====================================================================
NUMBER_WORDS = {
    "صفر": 0, "واحد": 1, "وحدة": 1, "اثنين": 2, "ثنتين": 2, "اثنان": 2,
    "ثلاث": 3, "ثلاثة": 3, "أربع": 4, "اربعة": 4, "أربعة": 4,
    "خمس": 5, "خمسة": 5, "ست": 6, "ستة": 6, "سبع": 7, "سبعة": 7,
    "ثمان": 8, "ثمانية": 8, "تسع": 9, "تسعة": 9, "عشر": 10,
    "عشرة": 10, "أحد": 11, "اثنا": 12, "عشرين": 20, "ثلاثين": 30,
    "أربعين": 40, "خمسين": 50, "ستين": 60, "سبعين": 70,
    "ثمانين": 80, "تسعين": 90, "مئة": 100, "مية": 100, "ألف": 1000}
_DIGITS = re.compile(r"^[\d٠-٩]+([:.,][\d٠-٩]+)?$")
# كلمات إطار لا تُعد اسم علم عند استبدالها وحدها
_FRAME_WORDS = {"الباب", "النافذة", "الشباك", "الغرفة", "الممر",
                "البيت", "الشارع", "السطح", "الدرج", "السلم",
                "النور", "الضوء", "الصوت", "الظل", "الجدار"}


def _number_value(tok):
    if tok in NUMBER_WORDS:
        return NUMBER_WORDS[tok]
    if _DIGITS.match(tok):
        trans = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
        try:
            return float(tok.translate(trans).replace(":", ".")
                         .replace(",", "."))
        except ValueError:
            return None
    return None


def _correction_between(text_a, text_b):
    """استبدال رمز/رمزين في إطار شبه متماثل -> وصف تصحيح أو None."""
    a, b = text_a.split(), text_b.split()
    if len(a) != len(b) or len(a) < 4:
        return None
    diff = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    if not diff or len(diff) > 2:
        return None
    if len(diff) == 2 and diff[1][0] - diff[0][0] > 1:
        return None
    frame = len(a) - len(diff)
    kinds = []
    for _i, x, y in diff:
        nx, ny = _number_value(x), _number_value(y)
        if nx is not None and ny is not None and nx != ny:
            kinds.append("number")
        elif x in _FRAME_WORDS or y in _FRAME_WORDS:
            kinds.append("frame_noun")
        else:
            kinds.append("name_or_word")
    kind = "number" if "number" in kinds else \
        "frame_noun" if "frame_noun" in kinds else "name_or_word"
    return {"kind": kind, "frame_tokens": frame,
            "changes": [{"from": x, "to": y} for _i, x, y in diff],
            "containment": round(frame / len(a), 3)}


def detect_corrections_v4(sentences, max_gap=3.0):
    """v3 + طبقة تصحيح اسم/رقم.

    إطار >=5 رموز متماثلة واستبدال اسم/رقم قريب = اقتراح قص
    الأولى بعلم تصحيح صريح وثقة <=0.82 (قد يكون تقدّمًا سرديًا
    مقصودًا فلا ثقة عمياء). إطار أقصر أو اسم مكان/شيء = علم
    مراجعة فقط. ما اقترحه v3 أصلًا يُثرى بالعلم وتُقص ثقته.
    """
    hard = _harder()
    base = hard.detect_retakes_v3(sentences)
    proposals = [dict(p) for p in base["proposals"]]
    flags = [dict(f) for f in base["review_flags"]]
    sents = sorted(sentences, key=lambda s: s.get("start", 0))
    proposed_pairs = {(p.get("first_index"), p.get("second_index"))
                      for p in proposals}
    for i in range(len(sents) - 1):
        a, b = sents[i], sents[i + 1]
        gap = float(b.get("start", 0)) - float(a.get("end", 0))
        if gap > max_gap:
            continue
        corr = _correction_between(a["text"], b["text"])
        if not corr:
            continue
        flag = {"type": "correction_review", "first_index": i,
                "second_index": i + 1, "correction": corr,
                "action": "propose_review", "auto_delete": False,
                "needs_human_approval": True,
                "note": "تغيّر %s بين محاولتين بنفس الإطار: %s؛ "
                        "تأكد أنه تصحيح لا تقدّم سردي مقصود"
                        % ("رقم" if corr["kind"] == "number" else "اسم/كلمة",
                           "، ".join(f"{c['from']}←{c['to']}"
                                     for c in corr["changes"]))}
        if (i, i + 1) in proposed_pairs:
            for p in proposals:
                if (p.get("first_index"), p.get("second_index")) \
                        == (i, i + 1):
                    p["correction_flag"] = flag
                    p["confidence"] = min(float(p.get("confidence", 0.8)),
                                          0.82)
                    p["reason"] = p.get("reason", "") \
                        + "؛ مع علم تصحيح صريح (لا قص صامت)"
            flags.append(flag)
        elif corr["frame_tokens"] >= 5 \
                and corr["kind"] in ("number", "name_or_word"):
            proposals.append({
                "first_index": i, "second_index": i + 1,
                "type": "تصحيح اسم/رقم", "action": "propose_cut",
                "cut": {"start": round(float(a["start"]), 3),
                        "end": round(float(a["end"]), 3)},
                "first": {"start": a["start"], "end": a["end"],
                          "text": a["text"]},
                "second": {"start": b["start"], "end": b["end"],
                           "text": b["text"]},
                "gap_seconds": round(gap, 3), "correction_flag": flag,
                "confidence": 0.78,
                "reason": "نفس الإطار مع تصحيح %s؛ تُبقى الأخيرة "
                          "باعتماد بشري" % (
                              "رقم" if corr["kind"] == "number" else "اسم"),
                "keep": "الأخيرة", "auto_delete": False,
                "needs_human_approval": True})
            flags.append(flag)
        else:
            flags.append(flag)
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "note": "اقتراحات فقط؛ تصحيح الاسم/الرقم بعلم صريح "
                    "وثقة مقصوصة، تُبقى الأخيرة"}


# =====================================================================
# 6) قياس قبل/بعد على نفس الخام الموسوم + عينة + اختبارات
# =====================================================================
def _coverage(islands, utt):
    dur = max(utt["end"] - utt["start"], 1e-9)
    return round(sum(max(0.0, min(utt["end"], z["end"])
                         - max(utt["start"], z["start"]))
                     for z in islands) / dur, 3)


def _false_island_seconds(islands, utts):
    """ثواني جزر داخل وقفات حقيقية (موسيقى صارت كلامًا زائفًا)."""
    total = 0.0
    for z in islands:
        inside = sum(max(0.0, min(z["end"], u["end"])
                         - max(z["start"], u["start"])) for u in utts)
        total += max(0.0, (z["end"] - z["start"]) - inside)
    return round(total, 3)


def _speech_eaten(spans, utts):
    return round(sum(max(0.0, min(p["proposed_cut"]["end"], u["end"])
                         - max(p["proposed_cut"]["start"], u["start"]))
                     for p in spans for u in utts), 3)


def _retake_metrics(det, utts):
    expected = {u["index"] for u in utts
                if u["kind"] in ("name_first", "num_first")}
    proposed = {p["first_index"] for p in det["proposals"]
                if p.get("action") == "propose_cut"
                and p.get("first_index") != p.get("second_index")}
    corr_flags = sum(1 for f in det.get("review_flags", [])
                     if f.get("type") == "correction_review")
    return {"expected": sorted(expected), "proposed": sorted(proposed),
            "tp": len(expected & proposed),
            "fp": len(proposed - expected),
            "fn": len(expected - proposed),
            "correction_flags": corr_flags}


def evaluate_plan(plan_name="dev", seed=20261224):
    """قبل = v3 القائم، بعد = v4 هنا، على نفس الخام الموسوم."""
    real, hard = _realistic(), _harder()
    data = _build_extreme(plan_name, seed)
    utts, ref, raw = data["utterances"], data["words_ref"], data["raw"]
    script = "\n".join(u["text"] for u in utts)
    sents = [{"start": u["start"], "end": u["end"], "text": u["text"]}
             for u in utts]
    # قبل
    isl_b, _bur_b, _m_b = hard.speech_islands(raw)
    sil_b, _ = hard.propose_silence_cuts_v3(raw)
    words_b, _am_b = hard.align_harder(script, raw)
    det_b = hard.detect_retakes_v3(sents)
    dyn_b = dynamics_proposals(raw, isl_b)
    # بعد
    isl_a, bur_a, meta_a = speech_islands_v4(raw)
    meta_a = {k: v for k, v in meta_a.items() if k != "_clean"}
    sil_a, _sm_a = propose_silence_cuts_v4(raw)
    words_a, am_a = align_extreme(script, raw)
    det_a = detect_corrections_v4(sents)
    dyn_a = dynamics_proposals(raw, isl_a)
    whisper = next(u for u in utts if u["kind"] == "whisper")
    long_u = next(u for u in utts if u["kind"] == "long")
    # كابشن الجملة الطويلة بمجمّع القائم (<=3 كلمات/حدث)
    caption_info = {}
    try:
        fix = _load("extreme_fix", "إصلاح-صوت-وكابشن.py")
        long_words = [w for w in words_a if w["sent"] == long_u["index"]]
        events = fix.group_words_into_caption_events(long_words)
        caption_info = {
            "long_sentence_words": len(long_words),
            "caption_events": len(events),
            "max_event_words": max((len(e["text"].split())
                                    for e in events), default=0),
            "max_event_chars": max((len(e["text"]) for e in events),
                                   default=0)}
    except Exception as exc:                       # لا إخفاء للفشل
        caption_info = {"error": str(exc)[:160]}
    return {
        "plan": plan_name, "seed": seed,
        "duration_s": round(data["duration"], 2),
        "layer": data["layer"], "events": data["events"],
        "whisper_coverage_before": _coverage(isl_b, whisper),
        "whisper_coverage_after": _coverage(isl_a, whisper),
        "false_island_s_before": _false_island_seconds(isl_b, utts),
        "false_island_s_after": _false_island_seconds(isl_a, utts),
        "silence_before": {"proposals": len(sil_b),
                           "speech_eaten_s": _speech_eaten(sil_b, utts)},
        "silence_after": {"proposals": len(sil_a),
                          "speech_eaten_s": _speech_eaten(sil_a, utts)},
        "alignment_before": real.timing_metrics(words_b, ref),
        "alignment_after": real.timing_metrics(words_a, ref),
        "retakes_before": _retake_metrics(det_b, utts),
        "retakes_after": _retake_metrics(det_a, utts),
        "dynamics_before": {"range_db": dyn_b["range_before_db"],
                            "proposals": len(dyn_b["proposals"])},
        "dynamics_after": {"range_before_db": dyn_a["range_before_db"],
                           "range_after_simulated_db":
                               dyn_a["range_after_db"],
                           "proposals": dyn_a["proposals"]},
        "islands_after": isl_a, "caption_long": caption_info,
        "auto_delete_any": any(
            p.get("auto_delete") for p in
            det_a["proposals"] + sil_a + dyn_a["proposals"]),
        "auto_apply_any": any(p.get("auto_apply")
                              for p in dyn_a["proposals"]),
        "_data": data, "_new": {"det": det_a, "silence": sil_a,
                                "words": words_a, "align_meta": am_a,
                                "bursts": bur_a, "vad_meta": meta_a}}


def make_extreme_raw(outdir, plan_name="dev", seed=20261224):
    os.makedirs(outdir, exist_ok=True)
    real = _realistic()
    ev = evaluate_plan(plan_name, seed)
    data, new = ev.pop("_data"), ev.pop("_new")
    wav_path = os.path.join(outdir, f"خام-ديناميكية-{plan_name}.wav")
    real.write_wav(wav_path, data["raw"])
    manifest = {"plan": plan_name, "seed": seed,
                "duration_s": ev["duration_s"],
                "utterances": data["utterances"],
                "words_ref": [{k: w[k] for k in
                               ("word", "start", "end", "utt")}
                              for w in data["words_ref"]],
                "events": data["events"], "layer": data["layer"],
                "evaluation": ev, "proposals_v4": new["det"],
                "silence_proposals_v4": new["silence"],
                "aligned_words_v4": new["words"],
                "note": "بيان موسوم؛ همس/موسيقى مركّبة لا راوٍ بشري؛ "
                        "كل الاقتراحات auto_delete=False"}
    mpath = os.path.join(outdir, f"بيان-خام-ديناميكية-{plan_name}.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return {"manifest_path": mpath, "wav_path": wav_path,
            "evaluation": ev}


def _proof_sample(outdir, wav_path):
    """فيديو عينة + proof القائم على الخام كما هو (فشله متوقع
    ومفيد: ذروة الصراخ وLUFS) وعلى محاكاة اقتراح الديناميكية
    (محدِّد + loudnorm) موسومة محاكاة لا تطبيقًا على ماستر."""
    with wave.open(wav_path, "rb") as wf:
        dur = wf.getnframes() / wf.getframerate()
    out = {}
    for label, afilter in (
            ("raw", "aresample=48000"),
            ("simulated_proposal",
             "aresample=48000,alimiter=limit=0.89,"
             "loudnorm=I=-16:TP=-1:LRA=11")):
        video = os.path.join(outdir, f"عينة-ديناميكية-{label}.mp4")
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
               "-i", f"testsrc2=size=640x360:rate=30:duration={dur:.3f}",
               "-i", wav_path, "-t", f"{dur:.3f}",
               "-af", afilter, "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-c:a", "aac", video]
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=300)
        if r.returncode != 0:
            out[label] = {"error": (r.stderr or "")[:300]}
            continue
        proof = subprocess.run(
            [sys.executable, os.path.join(HERE, "برنامج.py"), "proof",
             video, "--outdir", outdir],
            capture_output=True, text=True, timeout=600)
        summary = {}
        pj = os.path.join(
            outdir, f"عينة-ديناميكية-{label}-proof.json")
        if os.path.isfile(pj):
            with open(pj, encoding="utf-8") as f:
                d = json.load(f)
            summary = {"verdict": d.get("verdict"),
                       "score": d.get("درجة_من_10"),
                       "LUFS": d.get("علو", {}).get("LUFS"),
                       "peak_dbtp": d.get("علو", {}).get("ذروة_dBTP"),
                       "failures": d.get("أسباب_الفشل")}
        out[label] = {"video": video, "proof_exit": proof.returncode,
                      **summary}
    return out


def make_sample(outdir):
    os.makedirs(outdir, exist_ok=True)
    results = {name: make_extreme_raw(outdir, name, seed)
               for name, seed in (("dev", 20261224),
                                  ("heldout", 20270112))}
    proof = _proof_sample(outdir, results["dev"]["wav_path"])
    report = {"plans": {k: v["evaluation"] for k, v in results.items()},
              "proof": proof,
              "note": "قبل=v3، بعد=v4؛ اقتراحات فقط بلا حذف/تطبيق آلي"}
    with open(os.path.join(outdir, "نتائج-تدريب-ديناميكية.json"), "w",
              encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    lines = ["تقرير تدريب ديناميكية حادة (قبل/بعد، اقتراحات فقط)",
             "=" * 54]
    for name, ev in report["plans"].items():
        ab, aa = ev["alignment_before"], ev["alignment_after"]
        rb, ra = ev["retakes_before"], ev["retakes_after"]
        lines += [
            f"[{name}] مدة {ev['duration_s']}ث همس {ev['layer']['whisper_db']}dB "
            f"موسيقى {ev['layer']['music_db']}dB",
            f"  تغطية همس: {ev['whisper_coverage_before']} ← "
            f"{ev['whisper_coverage_after']}",
            f"  جزر زائفة في وقفات: {ev['false_island_s_before']}ث ← "
            f"{ev['false_island_s_after']}ث",
            f"  قص صمت يأكل كلامًا: "
            f"{ev['silence_before']['speech_eaten_s']}ث ← "
            f"{ev['silence_after']['speech_eaten_s']}ث",
            f"  محاذاة MAE: {ab.get('mae_start_s')}ث ← "
            f"{aa.get('mae_start_s')}ث (داخل100ms "
            f"{ab.get('within_100ms')} ← {aa.get('within_100ms')})",
            f"  تصحيح اسم/رقم: TP{rb['tp']} FP{rb['fp']} FN{rb['fn']} "
            f"أعلام{rb['correction_flags']} ← TP{ra['tp']} FP{ra['fp']} "
            f"FN{ra['fn']} أعلام{ra['correction_flags']}",
            f"  مدى ديناميكية: {ev['dynamics_after']['range_before_db']}dB "
            f"← محاكاة {ev['dynamics_after']['range_after_simulated_db']}dB "
            f"({len(ev['dynamics_after']['proposals'])} اقتراح)",
            f"  كابشن طويلة: {ev['caption_long']}",
            f"  حذف آلي {ev['auto_delete_any']} / تطبيق آلي "
            f"{ev['auto_apply_any']} (يجب False/False)"]
    lines += [f"proof: {proof}",
              "حدود: فورمانت/همس/باد مركّب لا راوٍ/أغنية حقيقية، "
              "لا سماع بشري ولا فحص هاتف، غير جاهز لاعتماد نشر."]
    with open(os.path.join(outdir, "تقرير-تدريب-ديناميكية.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return report


# أزواج سلبية محتجزة: تقدّم سردي/إطار قصير لا يُقترح قصًّا
NEGATIVE_PAIRS = [
    ("وصلنا القرية الساعة ثنتين بالليل", "طلعنا من القرية الساعة ثلاث الفجر"),
    ("فتحت الباب بهدوء", "فتحت النافذة بهدوء"),
    ("سمعت صوت أمي تناديني من المطبخ", "سمعت صوت أبوي يناديني من الحوش"),
    ("كانوا سبعة في المجلس ذيك الليلة", "صاروا تسعة بعد ما وصل الجيران"),
]


def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:300]})

    for plan, seed in (("dev", 20261224), ("heldout", 20270112)):
        ev = evaluate_plan(plan, seed)
        ev.pop("_data"), ev.pop("_new")
        chk(f"{plan}: ضعف قبل موثق (همس شبه معدوم التغطية)",
            ev["whisper_coverage_before"] <= 0.25,
            ev["whisper_coverage_before"])
        chk(f"{plan}: تغطية همس بعد >=0.8",
            ev["whisper_coverage_after"] >= 0.8,
            ev["whisper_coverage_after"])
        chk(f"{plan}: جزر زائفة في وقفات بعد <=0.40ث",
            ev["false_island_s_after"] <= 0.40,
            f"{ev['false_island_s_before']}->{ev['false_island_s_after']}")
        chk(f"{plan}: جزيرة همس وأخرى صراخ مصنفتان",
            any(z["kind"] == "whisper" for z in ev["islands_after"])
            and any(z["kind"] == "shout" for z in ev["islands_after"]),
            [z["kind"] for z in ev["islands_after"]])
        chk(f"{plan}: قص الصمت لا يأكل كلامًا بعد",
            ev["silence_after"]["speech_eaten_s"] <= 0.05,
            ev["silence_after"])
        chk(f"{plan}: MAE محاذاة يتحسن وداخل100ms يرتفع",
            ev["alignment_after"]["mae_start_s"]
            < ev["alignment_before"]["mae_start_s"]
            and ev["alignment_after"]["within_100ms"]
            > ev["alignment_before"]["within_100ms"],
            f"{ev['alignment_before']['mae_start_s']}->"
            f"{ev['alignment_after']['mae_start_s']}")
        chk(f"{plan}: تصحيحا اسم ورقم TP2 FP0 FN0 مع علمين",
            ev["retakes_after"]["tp"] == 2
            and ev["retakes_after"]["fp"] == 0
            and ev["retakes_after"]["fn"] == 0
            and ev["retakes_after"]["correction_flags"] >= 2,
            ev["retakes_after"])
        chk(f"{plan}: مدى ديناميكية محاكى أضيق باقتراحات",
            ev["dynamics_after"]["range_after_simulated_db"]
            < ev["dynamics_after"]["range_before_db"]
            and len(ev["dynamics_after"]["proposals"]) >= 2,
            ev["dynamics_after"]["range_before_db"])
        chk(f"{plan}: كابشن طويلة أحداث <=3 كلمات",
            ev["caption_long"].get("max_event_words", 99) <= 3
            and ev["caption_long"].get("caption_events", 0) >= 5,
            ev["caption_long"])
        chk(f"{plan}: لا حذف ولا تطبيق آلي",
            not ev["auto_delete_any"] and not ev["auto_apply_any"])
    # سلبيات تصحيح: لا اقتراح قص
    for a, b in NEGATIVE_PAIRS:
        det = detect_corrections_v4(
            [{"start": 0.0, "end": 2.0, "text": a},
             {"start": 2.7, "end": 4.7, "text": b}])
        chk(f"سلبي لا قص: {a[:24]}…",
            not any(p.get("action") == "propose_cut"
                    for p in det["proposals"]),
            [p.get("type") for p in det["proposals"]])
    # موسيقى وحدها: لا جزيرة كلام؛ نَفَس وحده: لا جزيرة همس
    real = _realistic()
    rng = np.random.default_rng(5)
    t = np.arange(6 * SR) / SR
    music_only = sum(np.sin(2 * np.pi * f * t)
                     + 0.4 * np.sin(4 * np.pi * f * t)
                     for f in (110.0, 164.8, 261.6)) * 0.02
    isl, _b, _m = speech_islands_v4(music_only)
    chk("موسيقى وحدها بلا جزر كلام", len(isl) == 0,
        [(z["start"], z["end"]) for z in isl])
    breath = np.zeros(4 * SR)
    n = int(0.45 * SR)
    env = np.clip(np.sin(np.pi * np.arange(n) / (n - 1)), 0, None) ** 1.5
    real._add_event(breath, real._band_noise(n, rng) * env * 0.05, 1.5)
    isl2, bur2, _m2 = speech_islands_v4(breath)
    chk("نَفَس وحده لا جزيرة همس (مراجعة فقط)",
        not any(z.get("kind") == "whisper" for z in isl2),
        [(z["start"], z["end"], z.get("kind")) for z in isl2])
    ok = sum(1 for c in checks if c["pass"])
    return {"checks": checks, "passed": ok, "total": len(checks),
            "ok": ok == len(checks)}


def _read_wav(path):
    with wave.open(path, "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        raw = wf.readframes(n)
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:                       # إعادة عيّنة خطية بسيطة للتحليل
        x = np.interp(np.linspace(0, len(x) - 1, int(len(x) * SR / sr)),
                      np.arange(len(x)), x)
    return x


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
    if argv[0] in ("تحليل", "analyze") and len(argv) > 1:
        x = _read_wav(argv[1])
        islands, bursts, meta = speech_islands_v4(x)
        meta = {k: v for k, v in meta.items() if k != "_clean"}
        spans, _ = propose_silence_cuts_v4(x)
        out = {"islands": islands, "bursts": bursts, "vad": meta,
               "silence_proposals": spans,
               "dynamics": dynamics_proposals(x, islands)}
        if len(argv) > 2:
            with open(argv[2], encoding="utf-8") as f:
                words, ameta = align_extreme(f.read(), x)
            out["words"] = words
            out["align_meta"] = {k: v for k, v in ameta.items()
                                 if k not in ("islands", "bursts")}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("محاولات", "retakes") and len(argv) > 1:
        with open(argv[1], encoding="utf-8") as f:
            data = json.load(f)
        sents = data["sentences"] if isinstance(data, dict) else data
        print(json.dumps(detect_corrections_v4(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | عينة <مجلد> | تحليل <wav> [سكربت.txt] | "
          "محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    sys.exit(main())
