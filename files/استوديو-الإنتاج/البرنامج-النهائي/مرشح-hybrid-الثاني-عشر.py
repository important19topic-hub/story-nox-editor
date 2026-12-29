#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الثاني-عشر.py — مرشح ثانٍ عشر فوق الحادي عشر.
يصلح فشل بوابة الحادي عشر المحتجزة المكشوفة (28/29) الوحيد:
أكل صمت 0.579ث في خطة واحدة، من مسار الصمت المفوّض حرفيًا
للعاشر (فالتاسع فالثامن... فحارس الدفقات فقص v3 بين الجزر).
كشف «مو X» القصصي بانتقال الموقف المعرفي (إصلاح الحادي
عشر) لا يُمس: الأزواج والمحاولات والمحاذاة وVAD تفويض
حرفي للحادي عشر بنفس مسار الكود.

تشخيص عام (لا حفظ حالة): قص الصمت القائم يُرسم من فجوة
بين جزيرتي كلام منقوصًا منها keep ثابت من الطرفين، ثم
يُقلَّم حول دفقات مكتشفة، وفحصه الثاني للكلام المجهور
يستثني 0.2ث من كل حافة ويشترط دورية/تسطّحًا بحدود VAD
الجزر نفسها تقريبًا. فأي كلام فات الجزرَ أصلًا — ذيل
جملة خافت متلاشٍ، بداية منخفضة الكسب، جملة قصيرة صُنّفت
دفقة فحُمي قلبها الصاخب فقط وبقي رأسها/ذيلها الخافت خارج
حارس الدفقة، أو كلام احتكاكي/همسي لا دورية له — يقع داخل
القص المقترح ويُؤكل، لأن «الفجوة بين جزيرتين» ليست دليل
هدوء، وkeep الثابت لا يعرف عدم يقين حدود الجزيرة.

المبدأ العام (قصٌّ مُتحقق من هدوئه، لا فجوة مفترضة الهدوء):
كل قص مقترح من الحادي عشر يُعاد مسحه إطارًا إطارًا (20ms)
قبل اعتماده اقتراحًا، شاملًا حوافه بلا استثناء، بأدلة نشاط
أحسّ من VAD الجزر لأن مهمته الحماية لا الكشف:
- مجهور خافت: فائض طاقة >= 2.5dB فوق أرضية الملف (p10)
  مع دورية >= 0.20 وتسطّح <= 0.20؛
- ذيل متلاشٍ: فائض >= 1.8dB مع دورية >= 0.30
  وتسطّح <= 0.35؛
- مجهور صاخب: فائض >= 8dB مع دورية >= 0.15؛
وكلها بشرط حصة نطاق الكلام الأوسط (300-3400Hz) >= 0.55
من طاقة 100-4000Hz: همهمة/ضجيج وردي/نَفَس حصتها أدنى
بكثير من كلام فورمانت، فلا تفيتو قصًا، ودفقة النشاط
مستدامة >= 0.10ث لا وميض ضجيج.
نشاط غير مجهور وحده (نَفَس/ابتلاع/طقطقة في وقفة) لا
يفيتو القص كله: حارس دفقات القائم قلّم حوله أصلًا،
والاقتراح باعتماد بشري؛ فيتو كل نشاط أسقط على المكشوفة
اقتراح الوقفة القيادية في خطط كثيرة (إصابة صمت طويل
168←151) بلا أكل يقابله، فالحماية الصلبة للشبيه
بالكلام فقط، وكلام احتكاكي صرف بلا دورية حدّ معلن.
دفقة نشاط مستدامة >= 0.10ث (تُسد فجوات إطارين) داخل القص
أو ملامسة حافته تُحمى بهامش 0.18ث حولها، ويُشطر القص
حولها: لا تبقى إلا قطع مُتحقق من هدوئها طولها >= 0.35ث،
والقطع الأقصر تُنزَّل لمراجعة معلنة في meta بلا قص مقترح
(لا تبقى span بقص قصير آكل). قص بلا أي نشاط يمر حرفيًا
كما اقترحه الحادي عشر. الثمن المعلن: اقتراحات أقصر أو
منشطرة حول نَفَس/ذيل، وربما اقتراح أقل في فجوة مزدحمة —
حماية كلام قبل طول قص، وكلها اقتراحات باعتماد بشري.
نظام الأرضية غير الآمنة للهمس (حظر قص العاشر) يبقى كما
هو: صفر اقتراحات أصلًا فلا مسح ولا قص.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، إبقاء الأخيرة عند التصحيح الحقيقي،
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
لا فرض افتراضي أبدًا حتى لو نجح بوابته (بيانات مركبة)؛
الدمج --opt-in صريح فقط بمساعدة تذكر نتيجة البوابة
بصدق، وفاشل البوابة لا يُفرض من مركّب.
حدود: كلام أخفت من فائض ~1.8dB فوق الأرضية بلا دورية
قد يبقى داخل قص (لا كشف صادق عندها؛ حظر العاشر يغطي
الأرضيات العالية فقط)، نشاط ضجيجي مستدام فوق الأرضية
في صمت حقيقي يقلّم اقتراحات بلا أكل، معجم موقف الحادي
عشر اليدوي كما هو، فورمانت مركب لا راوٍ بشري موسوم،
لا سماع بشري ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_twelfth / detect_retakes_twelfth /
propose_silence_twelfth / align_twelfth / select_vad_twelfth /
analyze_twelfth / run_tests.
CLI: اختبار | محاولات <تفريغ.json> | صمت <wav>
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_twelfth",
           "detect_retakes_twelfth",
           "propose_silence_twelfth", "align_twelfth",
           "select_vad_twelfth", "analyze_twelfth",
           "run_tests", "main"]

_CACHE = {}

# ثوابت حارس الهدوء المعلنة (حماية لا كشف؛ ضُبطت على
# مبادئ عامة وخطط مكشوفة فقط، والحكم لبوابة محتجزة جديدة)
_GUARD_S = 0.18        # هامش حماية حول أي نشاط داخل القص
_MIN_QUIET_PIECE_S = 0.35
_MIN_ACTIVITY_S = 0.10


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _eleventh():
    return _load("twelfth_eleventh",
                 "مرشح-hybrid-الحادي-عشر.py")


# =====================================================================
# أزواج/محاولات/محاذاة/VAD: تفويض حرفي للحادي عشر
# (إصلاح كشف «مو X» القصصي لا يُمس إطلاقًا)
# =====================================================================
def pair_similarity_twelfth(text_a, text_b):
    base = _eleventh().pair_similarity_eleventh(text_a, text_b)
    return {**base, "twelfth_candidate": True,
            "component": "pair_similarity_eleventh_delegated",
            "auto_delete": False, "auto_apply": False}


def detect_retakes_twelfth(sentences, max_gap=6.0,
                           likely=0.55, review=0.42):
    det = _eleventh().detect_retakes_eleventh(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    for p in det["proposals"] + det["review_flags"]:
        p["twelfth_candidate"] = True
        p["auto_delete"] = False
        p["auto_apply"] = False
        p["needs_human_approval"] = True
    return {**det, "twelfth_candidate": True,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def analyze_twelfth(samples, sr=SR):
    info = dict(_eleventh().analyze_eleventh(samples, sr))
    info["twelfth_candidate"] = True
    return info


def select_vad_twelfth(samples, sr=SR):
    sel = dict(_eleventh().select_vad_eleventh(samples, sr))
    sel["candidate"] = "hybrid_twelfth"
    sel["twelfth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def align_twelfth(lines, samples, anchors=None, sr=SR):
    words, meta = _eleventh().align_eleventh(
        lines, samples, anchors=anchors, sr=sr)
    return words, {**meta, "twelfth_candidate": True,
                   "auto_delete": False, "auto_apply": False}


# =====================================================================
# صمت: قص الحادي عشر + إعادة مسح هدوء شاملة للحواف
# =====================================================================
def _frame_features(samples, sr=SR, hop_s=0.02, win_s=0.032):
    """إطارات 20ms: طاقة dB، دورية توافقية، تسطّح طيفي."""
    x = np.asarray(samples, dtype=np.float64)
    hop, win = int(hop_s * sr), int(win_s * sr)
    nf = max(0, (len(x) - win) // hop + 1)
    if nf == 0:
        return {"db": np.zeros(0), "periodicity": np.zeros(0),
                "flatness": np.zeros(0), "mid_share": np.zeros(0),
                "hop_s": hop_s}
    idx = np.arange(win)[None, :] + hop * np.arange(nf)[:, None]
    frames = x[idx] * np.hanning(win)[None, :]
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    spec = np.abs(np.fft.rfft(frames, n=1024, axis=1)) ** 2 + 1e-12
    freqs = np.fft.rfftfreq(1024, 1 / sr)
    band = (freqs >= 100) & (freqs <= 4000)
    sb = spec[:, band]
    mid = (freqs >= 300) & (freqs <= 3400)
    mid_share = spec[:, mid].sum(axis=1) / \
        (sb.sum(axis=1) + 1e-12)
    flat = np.exp(np.mean(np.log(sb), axis=1)) / np.mean(sb, axis=1)
    ac = np.fft.irfft(spec, n=1024, axis=1)[:, :win]
    ac = ac / (ac[:, :1] + 1e-12)
    lo, hi = int(sr / 400), int(sr / 80)
    periodicity = np.max(ac[:, lo:hi], axis=1) if hi > lo \
        else np.zeros(nf)
    return {"db": db, "periodicity": np.clip(periodicity, 0, 1),
            "flatness": np.clip(flat, 0, 1),
            "mid_share": np.clip(mid_share, 0, 1),
            "hop_s": hop_s}


def _activity_runs(samples, sr=SR):
    """دفقات نشاط شبيه بالكلام بأدلة حماية أحسّ من VAD.

    يعيد (runs, floor_db): runs قائمة (بداية, نهاية, ذروة
    فائض dB) لدفقات مستدامة >= 0.10ث بعد سد فجوات إطارين.
    """
    f = _frame_features(samples, sr)
    db, per, flat, hop = (f["db"], f["periodicity"],
                          f["flatness"], f["hop_s"])
    mid = f["mid_share"]
    if len(db) == 0:
        return [], None
    floor = float(np.percentile(db, 10))
    excess = db - floor
    # شبيه بالكلام المجهور فقط: نَفَس/ابتلاع غير مجهور لا
    # يفيتو قصًا كاملًا (حارس الدفقات + اعتماد بشري لهما)
    active = (mid >= 0.55) & (
        ((excess >= 2.5) & (per >= 0.20) & (flat <= 0.20))
        | ((excess >= 1.8) & (per >= 0.30) & (flat <= 0.35))
        | ((excess >= 8.0) & (per >= 0.15)))
    # سد فجوات إطارين داخل دفقة واحدة
    a = active.copy()
    for i in range(1, len(a) - 2):
        if a[i - 1] and a[i + 2]:
            a[i] = a[i + 1] = True
    runs, i = [], 0
    min_frames = max(1, int(round(_MIN_ACTIVITY_S / hop)))
    while i < len(a):
        if a[i]:
            j = i
            while j + 1 < len(a) and a[j + 1]:
                j += 1
            if j - i + 1 >= min_frames:
                runs.append((round(i * hop, 3),
                             round((j + 1) * hop, 3),
                             round(float(np.max(
                                 excess[i:j + 1])), 2)))
            i = j + 1
        else:
            i += 1
    return runs, round(floor, 2)


def _verified_quiet_pieces(cut_start, cut_end, runs):
    """شطر قص حول نشاط محمي بهامش؛ قطع هادئة >= الحد فقط.

    يعيد (pieces, protected): pieces قائمة (a, b) مُتحقق من
    هدوئها، وprotected قائمة دفقات النشاط التي قلّمت القص.
    """
    protected = [(max(cut_start, s - _GUARD_S),
                  min(cut_end, e + _GUARD_S), (s, e, peak))
                 for s, e, peak in runs
                 if e + _GUARD_S > cut_start
                 and s - _GUARD_S < cut_end]
    pieces = [(cut_start, cut_end)]
    for pa, pb, _run in protected:
        nxt = []
        for a, b in pieces:
            if pb <= a or pa >= b:
                nxt.append((a, b))
            else:
                if pa - a >= _MIN_QUIET_PIECE_S:
                    nxt.append((a, pa))
                if b - pb >= _MIN_QUIET_PIECE_S:
                    nxt.append((pb, b))
        pieces = nxt
    return pieces, [r for _pa, _pb, r in protected]


def propose_silence_twelfth(samples, sr=SR, min_silence=0.9,
                            keep=0.25):
    x = np.asarray(samples, dtype=np.float64)
    spans, meta = _eleventh().propose_silence_eleventh(
        x, sr=sr, min_silence=min_silence, keep=keep)
    if not spans:
        # حظر أرضية غير آمنة أو لا صمت: حرفيًا كما هو
        return spans, {**meta, "twelfth_candidate": True,
                       "quiet_guard_ran": False,
                       "component": "propose_silence_eleventh"
                                    "_delegated_no_spans",
                       "auto_delete": False,
                       "auto_apply": False}
    runs, floor = _activity_runs(x, sr)
    out, review_pieces = [], []
    trimmed = split = dropped = 0
    for span in spans:
        cut = span.get("proposed_cut") or {}
        a, b = cut.get("start"), cut.get("end")
        if a is None or b is None or b - a < _MIN_QUIET_PIECE_S:
            # مخفَّض لمراجعة أصلًا عند القائم (قص صفري/قصير):
            # يمر حرفيًا كمراجعة لا قص، فلا يخسر الحارس
            # إشارة مراجعة لم تكن قصًا أصلًا
            out.append({**span, "twelfth_candidate": True,
                        "quiet_verified": False,
                        "action": span.get("action",
                                           "propose_review"),
                        "auto_delete": False,
                        "auto_apply": False,
                        "needs_human_approval": True})
            continue
        pieces, protected = _verified_quiet_pieces(a, b, runs)
        if not protected:
            out.append({**span, "twelfth_candidate": True,
                        "quiet_verified": True,
                        "auto_delete": False,
                        "auto_apply": False,
                        "needs_human_approval": True})
            continue
        trimmed += 1
        if len(pieces) > 1:
            split += 1
        if not pieces:
            dropped += 1
        for pa, pb in pieces:
            out.append({
                **span,
                "start": round(pa, 3), "end": round(pb, 3),
                "duration": round(pb - pa, 3),
                "proposed_cut": {"start": round(pa, 3),
                                 "end": round(pb, 3)},
                "action": "propose_cut",
                "quiet_verified": True,
                "quiet_guard_protected_activity": [
                    {"start": s, "end": e,
                     "peak_excess_db": peak}
                    for s, e, peak in protected],
                "note": ((span.get("note", "") + " | حارس هدوء "
                          "ثانٍ عشر: قُلّم القص حول نشاط "
                          "داخله/عند حافته فلا يُؤكل كلام "
                          "فات الجزر").strip(" |")),
                "twelfth_candidate": True,
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True})
        # بقايا أقصر من الحد حول النشاط: مراجعة معلنة
        review_pieces.append({
            "start": a, "end": b,
            "action": "propose_review",
            "reason": "نشاط داخل القص المقترح حُمي بهامش؛ "
                      "البقايا القصيرة حوله مراجعة لا قص",
            "protected_activity": [
                {"start": s, "end": e, "peak_excess_db": peak}
                for s, e, peak in protected],
            "kept_quiet_pieces": [
                {"start": round(pa, 3), "end": round(pb, 3)}
                for pa, pb in pieces],
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True})
    return out, {**meta, "twelfth_candidate": True,
                 "quiet_guard_ran": True,
                 "quiet_guard_floor_db": floor,
                 "quiet_guard_activity_runs": len(runs),
                 "quiet_guard_trimmed_spans": trimmed,
                 "quiet_guard_split_spans": split,
                 "quiet_guard_dropped_spans": dropped,
                 "silence_review_pieces": review_pieces,
                 "component": "propose_silence_eleventh"
                              "+verified_quiet_guard",
                 "auto_delete": False, "auto_apply": False}


# =====================================================================
# اختبارات ذاتية على بيانات مكشوفة فقط
# =====================================================================
def _synth_speech(dur, f0=120.0, gain=0.25, sr=SR):
    t = np.arange(int(dur * sr)) / sr
    y = sum((gain / k) * np.sin(2 * np.pi * f0 * k * t)
            for k in (1, 2, 3, 4))
    env = np.clip(np.sin(np.pi * np.arange(len(t))
                         / max(len(t) - 1, 1)), 0, None) ** 0.5
    return y * env


def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # كشف «مو X» القصصي (إصلاح الحادي عشر) لا ينكسر
    h = pair_similarity_twelfth(
        "كنت أظن الصوت من السطح",
        "طلع الصوت من القبو مو من السطح")
    chk("narrative_mo_x_still_fixed",
        h["score"] < 0.55 and h["narrative_revelation"], h)
    for a, b in (
            ("حسبت الخطوات من الممر",
             "اتضح أن الخطوات من الدرج مو من الممر"),
            ("الظل كان جاي من الشباك",
             "طلع الظل جاي من الباب مو من الشباك")):
        h = pair_similarity_twelfth(a, b)
        chk("narrative_stance:" + a[:14],
            h["score"] < 0.55
            and h["narrative_revelation"], h)
    # نفس الموقف = تصحيح محاولة يبقى مقترحًا
    for a, b in (
            ("كان الصوت يجي من السطح",
             "كان الصوت يجي من القبو مو من السطح"),
            ("وصلت الرصيف الساعة تسعة بالليل",
             "لا وصلت الرصيف الساعة تسعة الصبح مو بالليل")):
        h = pair_similarity_twelfth(a, b)
        chk("same_stance_correction:" + a[:14],
            h["score"] >= 0.55
            and not h["narrative_revelation"], h)
    det = detect_retakes_twelfth([
        {"start": 0.0, "end": 2.0,
         "text": "كنت أظن الصوت من السطح"},
        {"start": 2.5, "end": 4.5,
         "text": "طلع الصوت من القبو مو من السطح"},
        {"start": 5.0, "end": 7.0,
         "text": "كان الباب مفتوحا على مصراعيه"},
        {"start": 7.5, "end": 9.5,
         "text": "كان الباب مقفلا مو مفتوحا"}])
    chk("detect_narrative_review_not_cut",
        [p["first_index"] for p in det["proposals"]] == [2]
        and not det["auto_delete"]
        and not det["auto_apply"], det)

    # حارس الهدوء: نشاط داخل قص يُشطر حوله بهامش
    pieces, prot = _verified_quiet_pieces(
        1.0, 5.0, [(2.5, 3.1, 9.0)])
    chk("quiet_guard_splits_around_activity",
        len(pieces) == 2 and prot
        and pieces[0][1] <= 2.5 - _GUARD_S + 1e-9
        and pieces[1][0] >= 3.1 + _GUARD_S - 1e-9, pieces)
    # نشاط ملامس للحافة (ذيل/بداية فاتت الجزيرة) يُقلّم
    pieces, prot = _verified_quiet_pieces(
        1.0, 4.0, [(0.6, 1.45, 7.0)])
    chk("quiet_guard_trims_edge_tail",
        len(pieces) == 1
        and pieces[0][0] >= 1.45 + _GUARD_S - 1e-9, pieces)
    pieces, prot = _verified_quiet_pieces(
        1.0, 4.0, [(3.55, 4.4, 7.0)])
    chk("quiet_guard_trims_edge_onset",
        len(pieces) == 1
        and pieces[0][1] <= 3.55 - _GUARD_S + 1e-9, pieces)
    # قص هادئ تمامًا يمر حرفيًا بلا تقليم
    pieces, prot = _verified_quiet_pieces(1.0, 4.0, [])
    chk("quiet_guard_passes_quiet",
        pieces == [(1.0, 4.0)] and not prot, pieces)
    # نشاط يبتلع القص كله: لا قطع، مراجعة فقط
    pieces, prot = _verified_quiet_pieces(
        1.0, 2.0, [(1.1, 1.9, 9.0)])
    chk("quiet_guard_drops_swallowed_cut",
        pieces == [] and prot, pieces)

    # صوت مركب مكشوف: كلام خافت قصير داخل وقفة طويلة
    # بين جملتين صاخبتين — لا قص يعبره
    rng = np.random.default_rng(7)
    sr = SR
    x = rng.normal(0, 0.004, sr * 14)  # أرضية هادئة
    x[sr * 1:sr * 3] += _synth_speech(2.0, 115, 0.30)
    quiet_at = (5.6, 6.3)  # جملة خافتة فاتت الجزر غالبًا
    x[int(quiet_at[0] * sr):int(quiet_at[1] * sr)] += \
        _synth_speech(0.7, 140, 0.045)
    x[sr * 10:sr * 12] += _synth_speech(2.0, 105, 0.30)
    spans11, _m11 = _eleventh().propose_silence_eleventh(x, sr)
    spans12, meta12 = propose_silence_twelfth(x, sr)

    def eaten(spans):
        return round(sum(
            max(0.0, min(s["proposed_cut"]["end"], quiet_at[1])
                - max(s["proposed_cut"]["start"], quiet_at[0]))
            for s in spans), 3)

    chk("synthetic_quiet_speech_not_eaten",
        eaten(spans12) <= 0.05
        and eaten(spans12) <= eaten(spans11),
        {"eleventh_eaten": eaten(spans11),
         "twelfth_eaten": eaten(spans12),
         "spans12": [s["proposed_cut"] for s in spans12]})
    chk("synthetic_silence_still_proposed",
        len(spans12) >= 1
        and all(not s["auto_delete"] and not s["auto_apply"]
                for s in spans12), spans12)
    # صوت صفري: لا اقتراحات ولا حذف
    spans, meta = propose_silence_twelfth(np.zeros(SR * 3))
    chk("silence_zero_safe",
        meta["auto_delete"] is False
        and all(not s["auto_delete"] for s in spans), meta)

    # بوابات مكشوفة: أزواج بلا تراجع عن الحادي عشر
    eleventh = _eleventh()

    def metrics(pairs, fn):
        tp = fp = fn_ = tn = sev = 0
        for row in pairs:
            p = fn(row[0], row[1])["score"] >= 0.55
            t, s = row[2], row[3] if len(row) > 3 else False
            tp += p and t
            fp += p and not t
            sev += p and not t and s
            fn_ += (not p) and t
            tn += (not p) and not t
        return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
                "severe_fp": sev}

    exposed = {}
    for name, fn_ in (
            ("hybrid", "بوابة-تعميم-hybrid.py"),
            ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
            ("later", "بوابة-مرشح-hybrid-لاحق.py"),
            ("after", "بوابة-مرشح-hybrid-بعد-اللاحق.py"),
            ("fifth", "بوابة-مرشح-hybrid-الخامس.py"),
            ("sixth", "بوابة-مرشح-hybrid-السادس.py"),
            ("seventh", "بوابة-مرشح-hybrid-السابع.py"),
            ("v3", "بوابة-تعميم-v3.py"),
            ("eighth", "بوابة-مرشح-hybrid-الثامن.py"),
            ("ninth", "بوابة-مرشح-hybrid-التاسع.py"),
            ("tenth", "بوابة-مرشح-hybrid-العاشر.py")):
        gate = _load("twelfth_exposed_" + name, fn_)
        before = metrics(gate.GATE_PAIRS,
                         eleventh.pair_similarity_eleventh)
        after = metrics(gate.GATE_PAIRS,
                        pair_similarity_twelfth)
        exposed[name] = {"before_eleventh": before,
                         "after_twelfth": after}
        chk("exposed_pairs_no_regression:" + name,
            after == before, exposed[name])
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_pairs": exposed}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "test"):
        res = run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if argv[0] in ("محاولات", "retakes") and len(argv) >= 2:
        with open(argv[1], encoding="utf-8") as f:
            sents = json.load(f)
        if isinstance(sents, dict):
            sents = sents.get("sentences") \
                or sents.get("utterances") or []
        print(json.dumps(detect_retakes_twelfth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _eleventh()._tenth()._peak()._adaptivemod()
        x, sr = base.read_wav(argv[1])
        spans, meta = propose_silence_twelfth(x, sr)
        print(json.dumps(
            {"spans": spans,
             "blocked": meta.get("silence_proposals_blocked"),
             "quiet_guard_trimmed_spans": meta.get(
                 "quiet_guard_trimmed_spans"),
             "silence_review_pieces": meta.get(
                 "silence_review_pieces")},
            ensure_ascii=False, indent=1, default=str))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> | صمت <wav>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
