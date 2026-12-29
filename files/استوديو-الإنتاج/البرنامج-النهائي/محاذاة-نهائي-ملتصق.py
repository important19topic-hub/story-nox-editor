#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محاذاة-نهائي-ملتصق.py — إصلاح ضعف محاذاة الكلمات على النهائي الملتصق.

التشخيص المقاس (نهائي تدريب 81.96ث، 129 كلمة، بيان مرجعي معلوم):
المحاذاة الطيفية v2 على النهائي كله أعطت MAE بداية 1.0504ث (وسيط
0.714، أقصى 2.157) و34 زوج كلمات ملتصقًا (فجوة <20ms). السبب:
قصّ الصمت ألصق الجمل فصار الصوت مقطع كلام واحدًا 0.05..81.94 بلا
فجوات جمل تثبّت المحاذاة، ومعدل الكلمات يختلف من جملة لأخرى
(7..10 كلمات في ~4.85ث) بينما أولوية مدة DP العالمية معدل واحد
(امتداد/عدد الكلمات)، فيتراكم انحراف منهجي لا يصفّره أي مرساة.

الإصلاح (بلا نموذج/تنزيل/مدفوع، numpy + الوحدتان القائمتان):
1) جزر كلمات: عتبة طاقة تكيفية أعلى من عتبة VAD (التي تدمج كل شيء
   في مقطع واحد) تُمسح على مدى كسر من المدى الديناميكي، وتُختار
   العتبة التي يقترب عدد جزرها من عدد كلمات السكربت المعلوم — كل
   كلمة تُرسى على جزيرتها فلا انحراف متراكم عبر الجمل الملتصقة.
   إسناد كلمات↔جزر بـDP يسمح كلمة=جزيرتين (مقاطع) وكلمتين=جزيرة
   (بلا فجوة، تُقسم عند وادي طاقة/ذروة onset) وتخطي جزيرة ضجيج.
   بداية/نهاية كل جزيرة تُنقَّح نزولًا لعتبة قدم أخفض (حافة الصوت).
2) مراسٍ جمل: إن توفرت حدود جمل/كليبات مع نص كل جملة (سكربت بسطر
   لكل جملة + كليبات رئيسية، أو كليبات كابشن تغطي السكربت كله)
   تُحاذى كل جملة داخل نافذتها وحدها فيتصفّر الانحراف عند كل حدّ.
3) فكّ التصاق/تداخل حتمي على أي توقيت كلمات (محاذاة أو ملف):
   لا تداخل، فجوة عرض دنيا 20ms بين الكلمات، مدة دنيا 80ms،
   بلا تحريك بدايات سليمة (يُقصّ ذيل السابق أولًا) ومع تقرير إصلاح.
4) بوابة قبول: إن لم تكن الجزر معقولة العدد (خارج 0.6..1.5× عدد
   الكلمات) أو تغطيتها ضعيفة يُرجع لمحاذاة v2 الطيفية كما هي ثم
   يُفكّ التصاقها — لا اختراع توقيت ولا ادعاء دقة بلا دليل.

واجهة:
  align_caption_words_spliced(audio_path, script_text, anchors=None)
      -> (words, meta)   # نفس عقد align_caption_words_v2
  align_words_islands(words, samples) -> (words, meta) | (None, meta)
  repair_word_timing(words, duration=None) -> (words, report)
  timing_stats(words) -> overlaps/glued/min_gap/min_dur
  sentence_anchors_from_project(project, script_text) -> anchors | None
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FIX_PATH = os.path.join(HERE, "إصلاح-صوت-وكابشن.py")
ALIGN_V2_PATH = os.path.join(HERE, "تحسين-كابشن-محاذاة.py")

SAMPLE_RATE = 16000
HOP = 0.010
MIN_GAP = 0.02            # فجوة عرض دنيا بين كلمتين (فك التصاق)
MIN_DUR = 0.08            # مدة كلمة دنيا للعرض
ISLAND_RATIO_RANGE = (0.6, 1.5)
MERGE_GAP_FRAMES = 5      # دمج جزر يفصلها <50ms (داخل الكلمة)
MIN_ISLAND_FRAMES = 6     # جزيرة أقصر من 60ms ضجيج/نقرة

__all__ = ["align_caption_words_spliced", "align_words_islands",
           "repair_word_timing", "timing_stats",
           "sentence_anchors_from_project", "detect_word_islands"]

_cache = {}


def _load(key, path):
    if key not in _cache:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _cache[key] = mod
    return _cache[key]


def _fix():
    return _load("spliced_fix_audio_caption", FIX_PATH)


def _v2():
    return _load("spliced_caption_align_v2", ALIGN_V2_PATH)


# =====================================================================
# فك التصاق/تداخل + إحصاء توقيت
# =====================================================================
def timing_stats(words):
    """تداخل (نهاية > بداية التالية) والتصاق (فجوة <20ms) ورتابة."""
    overlaps = glued = nonmono = 0
    gaps, durs = [], []
    for a, b in zip(words, words[1:]):
        gap = float(b["start"]) - float(a["end"])
        gaps.append(gap)
        if gap < -1e-9:
            overlaps += 1
        if gap < MIN_GAP - 1e-9:
            glued += 1
        if float(b["start"]) < float(a["start"]) - 1e-9:
            nonmono += 1
    durs = [float(w["end"]) - float(w["start"]) for w in words]
    return {"count": len(words), "overlaps": overlaps, "glued_lt_20ms": glued,
            "nonmonotonic_starts": nonmono,
            "min_gap_s": round(min(gaps), 3) if gaps else None,
            "min_dur_s": round(min(durs), 3) if durs else None}


def repair_word_timing(words, duration=None, min_gap=MIN_GAP,
                       min_dur=MIN_DUR):
    """فك تداخل/التصاق بلا تحريك بداية سليمة: يُقصّ ذيل الكلمة
    السابقة إلى (بداية التالية − فجوة) إن بقيت مدتها كافية، وإلا
    تُزاح التالية للأمام. مدة دنيا وفجوة دنيا مضمونتان في الناتج،
    وكل إصلاح معدود في التقرير. المدخل لا يُمسّ."""
    before = timing_stats(words)
    out, repairs = [], {"trimmed_tail": 0, "shifted_start": 0,
                        "extended_dur": 0, "capped_end": 0}
    for w in words:
        s, e = float(w["start"]), float(w["end"])
        if out:
            prev = out[-1]
            if s < prev["end"] + min_gap:
                trimmed = s - min_gap
                if trimmed - prev["start"] >= min_dur:
                    if trimmed < prev["end"] - 1e-9:
                        repairs["trimmed_tail"] += 1
                    prev["end"] = round(trimmed, 3)
                else:
                    shift = prev["end"] + min_gap - s
                    s += shift
                    e = max(e + shift, s + min_dur)
                    repairs["shifted_start"] += 1
            if s < prev["start"]:
                s = prev["end"] + min_gap
                e = max(e, s + min_dur)
                repairs["shifted_start"] += 1
        if e - s < min_dur:
            e = s + min_dur
            repairs["extended_dur"] += 1
        if duration is not None and e > duration:
            e = float(duration)
            repairs["capped_end"] += 1
            if e - s < min_dur:      # بداية بعد النهاية عمليًا: لا صمت
                s = max(0.0, e - min_dur)
        nw = dict(w)
        nw["start"], nw["end"] = round(s, 3), round(e, 3)
        out.append(nw)
    # قصّ ذيل قد يترك فجوة سالبة بعد التقريب: مرّة أخيرة صارمة
    for a, b in zip(out, out[1:]):
        if a["end"] > b["start"] - min_gap + 1e-9 \
                and b["start"] - min_gap - a["start"] >= min_dur:
            a["end"] = round(b["start"] - min_gap, 3)
    report = {"before": before, "after": timing_stats(out),
              "repairs": repairs, "min_gap_s": min_gap,
              "min_dur_s": min_dur}
    return out, report


# =====================================================================
# جزر كلمات بعتبة تكيفية
# =====================================================================
def _islands_at(db, thr):
    idx = np.where(db > thr)[0]
    if len(idx) == 0:
        return []
    runs, start, prev = [], int(idx[0]), int(idx[0])
    for j in idx[1:]:
        j = int(j)
        if j - prev > MERGE_GAP_FRAMES + 1:
            runs.append((start, prev)); start = j
        prev = j
    runs.append((start, prev))
    return [(a, b) for a, b in runs if b - a + 1 >= MIN_ISLAND_FRAMES]


def detect_word_islands(db, target_count):
    """مسح عتبة على كسر من المدى الديناميكي واختيار الأقرب لعدد
    الكلمات المعلوم (أولوية عدد، لا ضبط على عينة): العتبة المنخفضة
    تدمج الجمل الملتصقة في مقطع واحد، والعالية تفتّت الكلمة مقاطع.
    يرجع (islands[(frame_a,frame_b)], info)."""
    floor = float(np.percentile(db, 15))
    peak = float(np.percentile(db, 97))
    if peak - floor < 6.0:
        return [], {"reason": "مدى ديناميكي ضعيف", "floor_db": round(floor, 2),
                    "peak_db": round(peak, 2)}
    best = None
    for frac in np.arange(0.20, 0.801, 0.025):
        thr = floor + frac * (peak - floor)
        isl = _islands_at(db, thr)
        if not isl:
            continue
        # كلفة: بُعد العدد عن الهدف + تفضيل خفيف لوسط المدى
        cost = abs(len(isl) - target_count) + 2.0 * abs(frac - 0.5)
        if best is None or cost < best[0]:
            best = (cost, isl, float(thr), float(frac))
    if best is None:
        return [], {"reason": "لا جزر فوق أي عتبة"}
    _, isl, thr, frac = best
    return isl, {"threshold_db": round(thr, 2), "threshold_frac": round(frac, 3),
                 "floor_db": round(floor, 2), "peak_db": round(peak, 2),
                 "islands": len(isl), "target_words": target_count}


def _refine_edges(db, isl, foot_thr):
    """تنقيح حافتي كل جزيرة نزولًا لعتبة قدم أخفض ضمن 120ms، بلا
    تجاوز منتصف الفجوة مع الجارة (لا ابتلاع بداية الكلمة التالية)."""
    out = []
    for k, (a, b) in enumerate(isl):
        lo_bound = 0 if k == 0 else (isl[k - 1][1] + a) // 2
        hi_bound = len(db) - 1 if k == len(isl) - 1 else (b + isl[k + 1][0]) // 2
        s = a
        while s - 1 >= max(lo_bound, a - 12) and db[s - 1] > foot_thr:
            s -= 1
        e = b
        while e + 1 <= min(hi_bound, b + 12) and db[e + 1] > foot_thr:
            e += 1
        out.append((s, e))
    return out


def align_words_islands(words, samples, sample_rate=SAMPLE_RATE):
    """محاذاة بإسناد كلمات↔جزر طاقة (DP). يرجع (words, meta) أو
    (None, meta) إن لم تكن الجزر معقولة — القرار للمستدعي (رجوع v2)."""
    words = [w for w in words if w.strip()]
    if not words:
        raise ValueError("لا كلمات للمحاذاة")
    fix = _fix()
    db, voiced, vad = fix.compute_energy_and_voiced_probability(
        np.asarray(samples, dtype=np.float32))
    isl, info = detect_word_islands(db, len(words))
    meta = {"method": "word_islands_dp", "vad": vad, **info}
    ratio = len(isl) / len(words) if isl else 0.0
    meta["island_ratio"] = round(ratio, 3)
    if not (ISLAND_RATIO_RANGE[0] <= ratio <= ISLAND_RATIO_RANGE[1]):
        meta["rejected"] = (f"جزر {len(isl)} مقابل {len(words)} كلمة "
                            f"(نسبة {ratio:.2f} خارج "
                            f"{ISLAND_RATIO_RANGE}) — رجوع للمحاذاة الطيفية")
        return None, meta
    floor, peak = info["floor_db"], info["peak_db"]
    foot_thr = floor + 0.18 * (peak - floor)
    isl = _refine_edges(db, isl, foot_thr)
    onset = _v2().spectral_flux_onset(samples, sample_rate)
    durs = np.array([(b - a + 1) * HOP for a, b in isl])
    expected = float(np.median(durs)) * len(isl) / len(words)
    expected = max(expected, 0.12)
    meta["expected_word_dur_s"] = round(expected, 3)

    def dur_cost(d):
        return 2.0 * (math.log(max(d, 0.03) / expected) ** 2)

    def onset_reward(frame):
        lo, hi = max(0, frame - 2), min(len(onset), frame + 3)
        return -0.6 * float(onset[lo:hi].max()) if hi > lo else 0.0

    n, m = len(words), len(isl)
    INF = float("inf")
    # dp[(i,j)] i كلمات وj جزر مستهلكة؛ انحراف محدود يبقيها سريعة
    band = max(12, int(0.3 * n) + 4)
    dp = {(0, 0): 0.0}
    back = {}
    for i in range(n + 1):
        for j in range(max(0, i - band), min(m, i + band) + 1):
            cur = dp.get((i, j))
            if cur is None:
                continue
            moves = []
            if i < n and j < m:                    # كلمة = جزيرة
                a, b = isl[j]
                moves.append((i + 1, j + 1,
                              dur_cost((b - a + 1) * HOP) + onset_reward(a),
                              ("1w1i", j)))
            if i < n and j + 1 < m:                # كلمة = جزيرتين
                a, b = isl[j][0], isl[j + 1][1]
                moves.append((i + 1, j + 2,
                              dur_cost((b - a + 1) * HOP) + onset_reward(a)
                              + 0.8, ("1w2i", j)))
            if i + 1 < n and j < m:                # كلمتان = جزيرة
                a, b = isl[j]
                half = (b - a + 1) * HOP / 2
                moves.append((i + 2, j + 1,
                              2 * dur_cost(half) + onset_reward(a) + 0.8,
                              ("2w1i", j)))
            if j < m:                              # تخطي جزيرة ضجيج
                moves.append((i, j + 1, 1.5, ("skip", j)))
            for ni, nj, c, how in moves:
                if abs(nj - ni) > band:
                    continue
                if cur + c < dp.get((ni, nj), INF):
                    dp[(ni, nj)] = cur + c
                    back[(ni, nj)] = ((i, j), how)
    if (n, m) not in dp:
        meta["rejected"] = "لا مسار إسناد كلمات↔جزر ضمن النطاق"
        return None, meta
    # استرجاع الإسناد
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
            # نقطة القسم: أخفض طاقة (وادي) مع مكافأة onset
            seg = db[lo:hi + 1] - 8.0 * onset[lo:min(hi + 1, len(onset))]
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
                    "source": "word_islands_dp"})
    meta["dp_cost"] = round(dp[(n, m)], 3)
    return out, meta


# =====================================================================
# مراسٍ جمل من المشروع + الواجهة الموحدة
# =====================================================================
def sentence_anchors_from_project(project, script_text):
    """حدود جمل موثوقة من المشروع نفسه، أو None:
    أ) كليبات كابشن نصّها المجموع = السكربت كله → نافذة كل كليب.
    ب) سكربت بسطر لكل جملة وعدد أسطره = كليبات المسار الرئيسي
       (أول مسار فيديو) → نافذة كل كليب مع سطره. غير ذلك لا تخمين."""
    script_words = [w.replace("**", "") for w in script_text.split()]
    try:
        caps = sorted(project.caption_clips(), key=lambda c: c.timeline_start)
    except Exception:
        caps = []
    if caps:
        cap_words = []
        for c in caps:
            cap_words += [w.replace("**", "") for w in (c.text or "").split()]
        if cap_words == script_words:
            return [{"start": float(c.timeline_start),
                     "end": float(c.timeline_start + c.length),
                     "text": c.text or ""} for c in caps]
    lines = [ln.strip() for ln in script_text.splitlines() if ln.strip()]
    if len(lines) >= 2:
        try:
            tracks = project.timeline.sorted_tracks()
        except Exception:
            tracks = []
        for tr in tracks:
            if tr.kind != "video":
                continue
            clips = sorted([c for c in tr.clips if c.kind == "video"],
                           key=lambda c: c.timeline_start)
            if len(clips) == len(lines):
                return [{"start": float(c.timeline_start),
                         "end": float(c.timeline_start + c.length),
                         "text": ln} for c, ln in zip(clips, lines)]
            break
    return None


def _align_global(words, samples):
    """جزر أولًا، ورجوع معلن للمحاذاة الطيفية v2 عند رفض الجزر."""
    out, meta = align_words_islands(words, samples)
    if out is not None:
        return out, meta
    v2_words = _v2().align_words_spectral_dp(words, samples)
    meta = {**meta, "method": "spectral_flux_dp_v2_fallback",
            "fallback_from": "word_islands_dp"}
    return v2_words, meta


def align_caption_words_spliced(audio_path=None, script_text=None,
                                anchors=None):
    """نفس عقد align_caption_words_v2 مع إصلاح النهائي الملتصق:
    مراسٍ جمل إن توفرت وطابقت السكربت، وإلا جزر كلمات، ورجوع v2
    عند الحاجة، ثم فك التصاق/تداخل دائمًا مع تقرير في meta."""
    if not audio_path or not script_text:
        raise ValueError("يلزم audio_path + script_text")
    fix = _fix()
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
                            "islands": smeta.get("islands")})
            meta = {"method": "sentence_anchored_islands",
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
    words, repair = repair_word_timing(words, duration=duration)
    meta["timing_repair"] = repair
    meta["note"] = ("محاذاة نهائي ملتصق: جزر كلمات/مراسٍ جمل تمنع "
                    "تراكم الانحراف، وفك التصاق بفجوة دنيا 20ms؛ "
                    "ليست محاذاة قسرية فونيمية")
    return words, meta


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="محاذاة كلمات نهائي ملتصق")
    ap.add_argument("audio")
    ap.add_argument("script")
    ap.add_argument("--json")
    a = ap.parse_args()
    with open(a.script, encoding="utf-8") as f:
        script = f.read()
    words, meta = align_caption_words_spliced(audio_path=a.audio,
                                              script_text=script)
    print(json.dumps({"words": words, "meta": meta},
                     ensure_ascii=False, indent=1))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"words": words, "meta": meta}, f,
                      ensure_ascii=False, indent=1)
