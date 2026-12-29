#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-العاشر.py — مرشح عاشر فوق التاسع + مرشح الذروة.
يعالج أضعف نقاط التدريب الأقسى المكشوف (بذرة 20330719:
همس -36..-40 تغطية 0.248، محاذاة MAE 4.02ث منهارة عند
ذروة، محاولات TP3/FP1/FN6) وفشلي بوابة الذروة المكشوفة
(22/25: أكل همس متوسط 0.460ث، مراسي أحداث تخدع DP)
بمبادئ عامة لا بحفظ حالات:

1) تصحيح ذاتي صريح في المحاولات: FN التدريب أغلبها
   تصحيح معلن «لا ... مو X» / «مو X» حيث X من المحاولة
   الأولى (اسم/رقم/وقت/مكان) فيحرسه حارس الخانة كأنه
   حدث مختلف، بينما هو إعلان الراوي نفسه أن الأولى
   خطأ. المبدأ: إن حملت الثانية عبارة تصحيح (مو/مش/
   ليس/ماهو + 1-3 كلمات موجودة في الأولى) قُصّت العبارة
   و«لا» الافتتاحية وأُعيد تقييم الإطار بالتاسع؛ درجة
   الإطار العالية + التصحيح الصريح = محاولة معادة رغم
   حارس الخانة. اعتراض تصحيحي قصير بين محاولتين
   («لا لحظة مو راكان») يفتح فحص التخطي بنفس المنطق.
   بالمقابل فخ التقدم الزمني («بعد ساعة/بعدها/لاحقًا» +
   حارس استبدال وبلا تصحيح) يُسقّف عند 0.50: تغيّر
   الحدث عبر الزمن ليس إعادة محاولة.
2) حارس أكل همس تحت أرضية الاحتكاك لا الذروة فقط:
   أرضية احتكاك وسيطة >= -34dB نسبة لمرجع الكلام تعني
   همس -36..-40 عند الأرضية أو تحتها، فأي قص صمت قد
   يأكله بلا إمكان كشف صادق. عندها: اقتراحات قص صفر،
   state=review، whisper_detection_claim=False صراحة،
   علم حماية على الملف. تحت -34: صمت التاسع كما هو.
   هذا يعمم حماية الذروة (-22) إلى المتوسط الذي أكل
   0.460ث، وثمنه المعلن صفر اقتراحات في ضجيج متوسط.
3) محاذاة مراسي برفض الغموض: في نظام غير آمن للهمس
   (أرضية >= -34) تُسند السطور العادية لمراسي مقاومة
   النمط المشترك باختيار مجموعة جزئية واعية بالمدة
   المتوقعة من عدد الكلمات (أحداث ضحك/بكاء أقصر عادة
   من جملة) وبدرجة ذروة مقصوصة، مع هامش بين أفضل
   إسناد وثاني أفضل إسناد مختلف؛ هامش ضعيف أو مراسي
   ناقصة/زائدة جدًا = alignment_rejected معلن بلا
   توقيت مختلق، وسطور الهمس unplaced_review دائمًا في
   هذا النظام. خارج النظام: محاذاة التاسع كما هي،
   وبمراسٍ مطابقة محاذاة التاسع المرّساة كما هي.
كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، إبقاء الأخيرة، لا حذف آلي ولا B-roll
ولا ثري دي ولا نشر ولا مدفوع. لا فرض افتراضي أبدًا حتى
لو نجح بوابته (بيانات مركبة)؛ الدمج --opt-in صريح فقط
بمساعدة تذكر نتيجة البوابة بصدق.
حدود: الهمس تحت الأرضية غير مكشوف إطلاقًا (حماية قص
شاملة وreview فقط، تغطية كشف صفر صادقة لا حماية
موضعية)، ثمن الحماية صفر اقتراحات صمت وصفر توقيت همس
في المتوسط فأعلى، مراسي الأحداث قد تُرفض معها محاذاة
صحيحة (رفض معلن خير من انهيار صامت)، كلمات داخل
المرساة تناسبية لا فونيمية، تصحيح بلا «مو/مش» صريحة
قد يبقى FN، معجم يدوي، فورمانت مركب لا راوٍ بشري
موسوم، لا سماع بشري ولا فحص هاتف، غير جاهز لنشر.
واجهة: pair_similarity_tenth / detect_retakes_tenth /
propose_silence_tenth / align_tenth / select_vad_tenth /
analyze_tenth / run_tests.
CLI: اختبار | محاولات <تفريغ.json> | صمت <wav>
"""
from __future__ import annotations

import importlib.util
import itertools
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
UNSAFE_FRIC_FLOOR_DB = -34.0
__all__ = ["pair_similarity_tenth", "detect_retakes_tenth",
           "propose_silence_tenth", "align_tenth",
           "select_vad_tenth", "analyze_tenth", "run_tests",
           "main"]

_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _ninth():
    return _load("tenth_ninth", "مرشح-hybrid-التاسع.py")


def _peak():
    return _load("tenth_peak", "مرشح-ذروة-ضجيج-وهمس.py")


# =====================================================================
# 1) تصحيح ذاتي صريح + فخ تقدم زمني
# =====================================================================
_CORRECTION_MARKERS = {"مو", "مش", "ليس", "ماهو", "ماهي",
                       "موو", "لاا"}
_PROGRESSION = ("بعد ساعه", "بعد ساعات", "بعد دقائق",
                "بعد دقيقه", "بعدها", "بعدين", "لاحقا",
                "في اليوم التالي", "ثاني يوم", "بعد اسبوع",
                "بعد شهر", "مع الوقت", "بالتدريج")


def _norm_toks(text):
    ninth = _ninth()
    eighth = ninth._eighth()
    return [re.sub(r"[\u064b-\u0652]", "",
                   eighth._norm_raw(t))
            for t in eighth._tokens(text)]


def _correction_clause(text_a, text_b):
    """عبارة تصحيح في ب تشير لكلمات من أ.

    يرجع dict فيه corrected (كلمات مصححة من أ) وframe_b
    (ب بلا عبارة التصحيح وبلا «لا» افتتاحية) أو None.
    """
    ta, tb = _norm_toks(text_a), _norm_toks(text_b)
    raw_b = _ninth()._eighth()._tokens(text_b)
    if len(tb) < 3 or len(ta) < 2:
        return None
    set_a = set(ta)
    for i, t in enumerate(tb):
        if t not in _CORRECTION_MARKERS or i == 0:
            continue
        # كلمات مصححة: 1-3 كلمات بعد العلامة موجودة في أ
        corrected = []
        for k in range(i + 1, min(len(tb), i + 4)):
            if tb[k] in set_a and tb[k] not in (
                    "في", "من", "علي", "الي", "عند", "مع"):
                corrected.append(tb[k])
            elif corrected:
                break
            elif tb[k] in ("في", "من", "علي", "الي", "عند"):
                continue
            else:
                break
        if not corrected:
            continue
        frame = [raw_b[j] for j in range(len(raw_b))
                 if j < i or j >= i + 1 + len(corrected)
                 + (1 if i + 1 < len(tb) and tb[i + 1] in
                    ("في", "من", "علي", "الي", "عند") else 0)]
        # قص «لا» افتتاحية من الإطار
        nt = _norm_toks(" ".join(frame))
        if nt and nt[0] == "لا":
            frame = frame[1:]
        if len(frame) < 2:
            continue
        return {"marker": t, "corrected": corrected,
                "frame_b": " ".join(frame)}
    return None


def _is_correction_interjection(text, first_text):
    """اعتراض قصير «لا لحظة مو X» يشير لكلمة في الأولى."""
    toks = _norm_toks(text)
    if not (2 <= len(toks) <= 6):
        return False
    if not any(t in _CORRECTION_MARKERS for t in toks):
        return False
    set_first = set(_norm_toks(first_text))
    return any(t in set_first and t not in _CORRECTION_MARKERS
               and t not in ("لا", "لحظه", "دقيقه", "ثانيه")
               for t in toks)


def _has_progression(text_b):
    joined = " " + " ".join(_norm_toks(text_b)) + " "
    return any(" " + p + " " in joined or
               " " + p in joined for p in _PROGRESSION)


def pair_similarity_tenth(text_a, text_b):
    ninth = _ninth()
    base = ninth.pair_similarity_ninth(text_a, text_b)
    score = base["score"]
    guards = list(base.get("guards", []))
    notes = list(base.get("notes", []))
    correction = _correction_clause(text_a, text_b)
    progression = _has_progression(text_b)
    frame_score = None
    if correction:
        frame = ninth.pair_similarity_ninth(
            text_a, correction["frame_b"])
        frame_score = frame["score"]
        # إطار مشترك قوي + تصحيح صريح يشير للأولى:
        # إعلان الراوي أن الأولى خطأ، لا حدث مختلف
        # الإطار نفسه ما يزال محروسًا بالخانة المصححة،
        # فالحاسم احتواء المفاهيم لا الدرجة المحروسة
        contain = base.get("containment_sixth", 0.0)
        shared = base.get("shared_concepts", [])
        if contain >= 0.60 and len(shared) >= 2 \
                and score < 0.92:
            boosted = min(0.92, max(score, 0.68 + 0.24 * contain))
            if boosted > score:
                notes.append(
                    "تصحيح ذاتي صريح (عاشر): «%s %s» يشير "
                    "للمحاولة الأولى وإطار مشترك %.3f — "
                    "المصححة تُبقى والأولى تُقترح للقص"
                    % (correction["marker"],
                       " ".join(correction["corrected"]),
                       frame_score))
                score = boosted
    elif progression and score > 0.50 and (
            guards or base.get("diff_a") or base.get("diff_b")):
        # تقدم زمني معلن + استبدال خانة وبلا تصحيح:
        # تغيّر عبر الزمن لا إعادة محاولة
        if not base.get("incomplete_first") and not base.get(
                "prefix_incomplete"):
            score = 0.50
            guards.append(
                "تقدم زمني معلن مع استبدال (عاشر): حدث "
                "يتغير عبر الزمن لا محاولة معادة")
    return {**base, "score": round(score, 4),
            "score_ninth": base["score"],
            "guards": guards, "notes": notes,
            "correction": correction,
            "correction_frame_score": frame_score,
            "progression_marker": progression,
            "severe_penalty": bool(guards) and not correction,
            "tenth_candidate": True,
            "component": "pair_similarity_ninth"
                         "+explicit_self_correction"
                         "+temporal_progression_guard",
            "auto_delete": False, "auto_apply": False}


def detect_retakes_tenth(sentences, max_gap=6.0, likely=0.55,
                         review=0.42):
    ninth = _ninth()
    eighth = ninth._eighth()
    fifth = eighth._seventh()._sixth()._fifth()
    hyb = fifth._after()._hybrid()
    v3, ret = hyb._v3(), hyb._retakes()
    sents = ret._clean_sentences(sentences)
    proposals, flags, proposed = [], [], set()

    def entry(i, j, sim, gap, kind, conf, reason):
        a, b = sents[i], sents[j]
        return {"first_index": i, "second_index": j,
                "type": kind, "action": "propose_cut",
                "cut": {"start": round(a["start"], 3),
                        "end": round(a["end"], 3)},
                "first": {"start": round(a["start"], 3),
                          "end": round(a["end"], 3),
                          "text": a["text"]},
                "second": {"start": round(b["start"], 3),
                           "end": round(b["end"], 3),
                           "text": b["text"]},
                "gap_seconds": round(gap, 3),
                "similarity": sim,
                "confidence": round(conf, 3),
                "reason": reason, "keep": "الأخيرة",
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True,
                "tenth_candidate": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    correction_skip = set()
    for i in range(len(sents) - 2):
        mid = sents[i + 1]["text"]
        if ninth._is_interjection_ninth(mid) \
                or v3._is_interjection(mid, ret):
            pairs.append((i, i + 2))
        elif _is_correction_interjection(mid, sents[i]["text"]):
            pairs.append((i, i + 2))
            correction_skip.add((i, i + 2))
        elif len(ret.tokens(mid)) <= 3:
            sim = pair_similarity_tenth(sents[i]["text"],
                                        sents[i + 2]["text"])
            if sim["incomplete_first"] \
                    or sim["prefix_incomplete"]:
                pairs.append((i, i + 2))
    for i, j in sorted(set(pairs)):
        if i in proposed:
            continue
        a, b = sents[i], sents[j]
        if len(ret.content_stems(a["text"])) < 2:
            continue
        gap = b["start"] - a["end"]
        sim = pair_similarity_tenth(a["text"], b["text"])
        skip = j - i - 1
        # اعتراض تصحيحي يشير للأولى + إطار مشترك بين
        # المحاولتين (تشابه ولو محروسًا بالخانة المصححة)
        if (i, j) in correction_skip \
                and sim["score"] >= review:
            sim = {**sim, "score": max(sim["score"], 0.80)}
            sim.setdefault("notes", []).append(
                "اعتراض تصحيحي بين المحاولتين يشير للأولى "
                "(عاشر): إعلان خطأ صريح")
        if gap <= max_gap and (sim["score"] >= likely or (
                sim["prefix_incomplete"]
                and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0)
                       - 0.03 * skip)
            if sim["prefix_incomplete"] \
                    or sim["incomplete_first"] \
                    or sim.get("correction"):
                conf = max(conf, 0.85)
            kind = ("محاولة ناقصة"
                    if sim["incomplete_first"] else
                    "محاولة مصححة صراحة"
                    if sim.get("correction")
                    or (i, j) in correction_skip else
                    "محاولة معادة باعتراض" if skip else
                    "محاولة معادة")
            proposals.append(entry(
                i, j, sim, gap, kind, conf,
                "نفس المعنى/تصحيح صريح في محاولة تالية "
                "قريبة (مرشح عاشر)؛ تُبقى الأخيرة"
                + ("؛ بينهما اعتراض يُراجع مع القص"
                   if skip else "")))
            proposed.add(i)
        elif j == i + 1 and gap <= max_gap \
                and sim["score"] >= review:
            e = entry(i, j, sim, gap, "تشابه يستحق مراجعة",
                      sim["score"],
                      "تشابه متوسط أو حارس استبدال/تقدم "
                      "زمني؛ قد تكون تكملة أو حدثًا مختلفًا")
            e["action"] = "review"
            e.pop("cut", None)
            flags.append(e)
    try:
        old = ret.detect_retakes(sents, max_gap=max_gap)
        old_props = old[0] if isinstance(old, tuple) \
            else old.get("proposals", [])
        for p in old_props:
            if p.get("first_index") == p.get("second_index") \
                    and p.get("action") == "propose_cut" \
                    and p["first_index"] not in proposed:
                p = dict(p)
                p["auto_delete"] = False
                p["auto_apply"] = False
                p["needs_human_approval"] = True
                p["tenth_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "tenth_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


# =====================================================================
# 2+3) حارس أكل همس تحت الأرضية + محاذاة مراسي برفض الغموض
# =====================================================================
def analyze_tenth(samples, sr=SR):
    peak = _peak()
    info = peak.analyze_peak(samples, sr)
    floor = info.get("fric_floor_p50_db")
    unsafe = floor is not None and floor >= UNSAFE_FRIC_FLOOR_DB
    return {**info, "unsafe_whisper_floor": bool(unsafe),
            "unsafe_threshold_db": UNSAFE_FRIC_FLOOR_DB,
            "whisper_detection_claim": False if unsafe else None,
            "reason_tenth": (
                "أرضية احتكاك %.2fdB >= %.0f: همس -36..-40 "
                "عندها أو تحتها فلا كشف ولا قص صمت صادق"
                % (floor, UNSAFE_FRIC_FLOOR_DB)) if unsafe else
            ("أرضية احتكاك %s < %.0f: نظام آمن نسبيًا "
             "لصمت/محاذاة التاسع" % (floor,
                                      UNSAFE_FRIC_FLOOR_DB))}


def select_vad_tenth(samples, sr=SR):
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    info = analyze_tenth(x, sr)
    if not info["unsafe_whisper_floor"]:
        sel = dict(_peak().select_vad_peak(x, sr))
        sel["candidate"] = "hybrid_tenth"
        sel["tenth_analysis"] = info
        sel["auto_delete"] = sel["auto_apply"] = False
        sel["needs_human_approval"] = True
        return sel
    anchors, ameta = _peak().resistant_anchors(x, sr)
    return {"candidate": "hybrid_tenth", "state": "review",
            "islands": anchors,
            "islands_source": "resistant_anchors_cm_rejection",
            "anchors": anchors, "anchor_meta": ameta,
            "tenth_analysis": info,
            "peak_analysis": info,
            "whisper_detection_claim": False,
            "whisper_status": "undetectable_below_fric_floor_review",
            "review_flags": [{
                "type": "whisper_below_fric_floor_review",
                "start": 0.0, "end": round(dur, 3),
                "action": "propose_review",
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True,
                "protected_from_silence_cut": True,
                "detection_claim": False,
                "evidence": info,
                "note": "همس -36..-40 تحت أرضية الاحتكاك: "
                        "حماية شاملة بحظر قص الصمت ومراجعة "
                        "بشرية، بلا ادعاء كشف أو موضع"}],
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "proposals_only": True, "tenth_candidate": True}


def propose_silence_tenth(samples, sr=SR, min_silence=0.9,
                          keep=0.25):
    x = np.asarray(samples, dtype=np.float64)
    info = analyze_tenth(x, sr)
    if info["unsafe_whisper_floor"]:
        sel = select_vad_tenth(x, sr)
        return [], {**sel,
                    "silence_proposals_blocked":
                        "whisper_below_fric_floor_review",
                    "silence_block_reason": info["reason_tenth"],
                    "tenth_candidate": True,
                    "auto_delete": False, "auto_apply": False}
    spans, meta = _ninth().propose_silence_ninth(
        x, sr=sr, min_silence=min_silence, keep=keep)
    # حماية جزر ثمن الحماية (همس نظيف/مستقر) من قص التاسع:
    # تُقص الاقتراحات حول الجزر بهامش، لا تُحذف الجزر
    try:
        islands = _peak()._costmod().select_vad_cost(
            x, sr)["islands"]
    except Exception:
        islands = []
    clipped = []
    for span in spans:
        pieces = [(span["proposed_cut"]["start"],
                   span["proposed_cut"]["end"])]
        for isl in islands:
            a, b = isl["start"] - 0.15, isl["end"] + 0.15
            nxt = []
            for ps, pe in pieces:
                if b <= ps or a >= pe:
                    nxt.append((ps, pe))
                else:
                    if a - ps >= 0.30:
                        nxt.append((ps, a))
                    if pe - b >= 0.30:
                        nxt.append((b, pe))
            pieces = nxt
        for ps, pe in pieces:
            clipped.append({**span,
                            "start": round(ps, 3),
                            "end": round(pe, 3),
                            "proposed_cut": {
                                "start": round(ps, 3),
                                "end": round(pe, 3)},
                            "auto_delete": False,
                            "auto_apply": False,
                            "needs_human_approval": True,
                            "tenth_candidate": True})
    spans = clipped
    return spans, {**meta, "tenth_analysis": info,
                   "protected_islands": len(islands),
                   "tenth_candidate": True,
                   "component": "propose_silence_ninth_safe_floor",
                   "auto_delete": False, "auto_apply": False}


def _match_anchors_tenth(normal_lines, anchors):
    """اختيار إسناد واعٍ بالمدة + هامش غموض أو رفض معلن."""
    n, m = len(normal_lines), len(anchors)
    if n == 0:
        return [], "لا سطور عادية", None
    if m < n:
        return None, "مراسي %d < سطور عادية %d" % (m, n), None
    if m > n + 4:
        return None, ("مراسي زائدة %d مقابل %d سطرًا: غموض "
                      "أحداث لا يُحسم" % (m, n)), None
    expected = [min(7.0, max(1.2, 0.55 * len(z["text"].split())))
                for z in normal_lines]

    def combo_score(idxs):
        total = 0.0
        for line_i, ai in enumerate(idxs):
            z = anchors[ai]
            if z["peak_excess_db"] < 8.0:
                return None
            dur = z["end"] - z["start"]
            # ذروة مقصوصة: حدث صاخب قصير لا يغلب مدة جملة
            total += min(z["peak_excess_db"], 12.0) \
                + 0.3 * min(z.get("mean_excess_db", 0.0), 12.0)
            total -= 9.0 * abs(math.log(
                max(dur, 0.05) / expected[line_i]))
            if dur < 0.7:
                total -= 6.0
        # تباعد: مراسي متلاصقة جدًا لخطين متتاليين مريبة
        for k in range(1, len(idxs)):
            gap = anchors[idxs[k]]["start"] \
                - anchors[idxs[k - 1]]["end"]
            if gap < 0.15:
                total -= 3.0
        return total

    scored = []
    for idxs in itertools.combinations(range(m), n):
        s = combo_score(idxs)
        if s is not None:
            scored.append((s, idxs))
    if not scored:
        return None, "لا إسناد مراسي بأدلة كافية", None
    scored.sort(reverse=True)
    best_s, best = scored[0]
    second = next((s for s, idxs in scored[1:]
                   if idxs != best), None)
    margin = None if second is None else round(best_s - second, 3)
    # غموض: إسناد بديل شبه مساوٍ مع مراسي زائدة = أحداث
    # قد تكون بدلت جملة؛ الرفض المعلن خير من اختيار خاطئ
    if m > n and margin is not None and margin < 0.75:
        return None, ("هامش غموض %.3f < 0.75 مع %d مراسي "
                      "زائدة: رفض بدل إسناد خاطئ محتمل"
                      % (margin, m - n)), margin
    return [anchors[i] for i in best], (
        "إسناد واعٍ بالمدة درجة %.1f هامش %s"
        % (best_s, margin)), margin


def align_tenth(lines, samples, anchors=None, sr=SR):
    """lines: نص بأسطر أو [{text,kind}]؛ بمراسٍ مطابقة = تاسع."""
    if isinstance(lines, str):
        norm = [{"text": z, "kind": "normal"}
                for z in lines.splitlines() if z.strip()]
        script = lines
    else:
        norm = [{"text": z["text"],
                 "kind": z.get("kind", "normal")}
                if isinstance(z, dict) else
                {"text": str(z), "kind": "normal"}
                for z in lines]
        script = "\n".join(z["text"] for z in norm)
    x = np.asarray(samples, dtype=np.float64)
    info = analyze_tenth(x, sr)
    if not anchors and not info["unsafe_whisper_floor"] \
            and any(z["kind"] == "whisper" for z in norm):
        words, meta = _peak().align_peak(norm, x, sr)
        return words, {**meta, "tenth_analysis": info,
                       "tenth_candidate": True,
                       "auto_delete": False,
                       "auto_apply": False}
    if anchors or not info["unsafe_whisper_floor"]:
        words, meta = _ninth().align_ninth(
            script, x, anchors=anchors, sr=sr)
        for w in words:
            if "sent" in w and w["sent"] < len(norm):
                w.setdefault("kind", norm[w["sent"]]["kind"])
        return words, {**meta, "tenth_analysis": info,
                       "tenth_candidate": True,
                       "alignment_rejected": False,
                       "unplaced_lines": [],
                       "auto_delete": False,
                       "auto_apply": False}
    peak = _peak()
    anchors_found, ameta = peak.resistant_anchors(x, sr)
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    unplaced = [{"sent": i, "kind": "whisper",
                 "status": "unplaced_review",
                 "detection_claim": False,
                 "note": "سطر همس تحت أرضية الاحتكاك: لا "
                         "توقيت مختلق، مراجعة بشرية"}
                for i, z in enumerate(norm)
                if z["kind"] == "whisper"]
    chosen, why, margin = _match_anchors_tenth(
        [norm[i] for i in normal_idx], anchors_found)
    if chosen is None:
        return [], {
            "method": "alignment_rejected_ambiguous_anchors",
            "alignment_rejected": True,
            "rejection_reason": why, "match_margin": margin,
            "tenth_analysis": info, "anchors": anchors_found,
            "anchor_meta": ameta,
            "unplaced_lines": unplaced + [
                {"sent": i, "kind": norm[i]["kind"],
                 "status": "unplaced_review",
                 "detection_claim": False}
                for i in normal_idx],
            "whisper_detection_claim": False,
            "tenth_candidate": True,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "proposals_only": True,
            "note": "رفض محاذاة معلن بدل انهيار صامت"}
    words = []
    for sent_i, anchor in zip(normal_idx, chosen):
        toks = norm[sent_i]["text"].split()
        weights = np.array([max(2, len(t)) for t in toks],
                           dtype=float)
        edges = anchor["start"] + np.concatenate(
            [[0], np.cumsum(weights) / weights.sum()]) \
            * (anchor["end"] - anchor["start"])
        for k, tok in enumerate(toks):
            words.append({
                "word": tok, "sent": sent_i, "kind": "normal",
                "start": round(float(edges[k]), 3),
                "end": round(float(edges[k + 1]), 3),
                "confidence": 0.55,
                "source": "resistant_anchor_duration_aware",
                "anchor_peak_excess_db":
                    anchor["peak_excess_db"]})
    words.sort(key=lambda w: w["start"])
    return words, {
        "method": "resistant_anchor_duration_aware_alignment",
        "alignment_rejected": False, "match_note": why,
        "match_margin": margin, "tenth_analysis": info,
        "anchors": anchors_found, "chosen_anchors": chosen,
        "anchor_meta": ameta, "unplaced_lines": unplaced,
        "whisper_detection_claim": False,
        "tenth_candidate": True,
        "auto_delete": False, "auto_apply": False,
        "needs_human_approval": True, "proposals_only": True,
        "note": "عادي داخل مراسي مقاومة واعية بالمدة بثقة "
                "0.55؛ همس بلا توقيت ولا ادعاء كشف"}


# =====================================================================
# اختبارات ذاتية على بيانات مكشوفة فقط (تدريب أقسى + بوابات سابقة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # تصحيحات التدريب الأقسى المكشوفة تُنقَذ بمبدأ عام
    for a, b in (
            ("وصلنا الرصيف الساعة تسعة بالليل",
             "لا وصلنا الرصيف الساعة تسعة الصبح مو بالليل"),
            ("كان الصوت يجي من السطح",
             "كان الصوت يجي من القبو مو من السطح"),
            ("ناديته باسم سالم ثلاث مرات",
             "لا ناديته باسم سليم ثلاث مرات مو سالم"),
            ("كان رقم الخزانة أربعة عشر",
             "كان رقم الخزانة أربعة وعشرين مو أربعة عشر")):
        h = pair_similarity_tenth(a, b)
        chk("correction_rescue:" + a[:16],
            h["score"] >= 0.55, h)
    # فخ التقدم الزمني المكشوف لا يُقترح
    h = pair_similarity_tenth(
        "كان المطر ينزل خفيف على السطح المعدني",
        "صار المطر ينزل غزير على السطح المعدني بعد ساعة")
    chk("progression_trap_not_retake", h["score"] < 0.55, h)
    # تعميم تصحيح/تقدم ورفض إشارة لغير موجود في الأولى
    for a, b, want in (
            ("وصلت المكتبة الساعة ثمانية الصبح",
             "لا وصلت المكتبة الساعة تسعة مو ثمانية", True),
            ("كان الباب مفتوحا على مصراعيه",
             "كان الباب مقفلا مو مفتوحا", True),
            ("شفت الرجل عند البوابة الشرقية",
             "شفت الرجل عند البوابة الغربية بعد ساعة", False),
            ("كان الجو باردا عند الفجر",
             "صار الجو حارا عند الظهر بعدها", False),
            ("دخلت المخزن ووقفت عند الرف",
             "دخلت المخزن ووقفت عند الباب مو عند الرف", True),
            # رقم مختلف بلا علامة تصحيح: غامض يبقى مراجعة
            ("عدينا الصناديق سبعة وثلاثين صندوقا قبل الفجر",
             "عدينا الصناديق ثمانية وثلاثين صندوقا قبل الفجر",
             False)):
        h = pair_similarity_tenth(a, b)
        chk("correction_general:" + a[:16],
            (h["score"] >= 0.55) == want, h)
    # اعتراض تصحيحي بين محاولتين
    sents = [
        {"start": 0.0, "end": 2.5,
         "text": "كان معي راكان عند باب المخزن الخلفي"},
        {"start": 3.0, "end": 4.0, "text": "لا لحظة مو راكان"},
        {"start": 4.5, "end": 7.0,
         "text": "كان معي فيصل عند باب المخزن الخلفي"}]
    det = detect_retakes_tenth(sents)
    chk("correction_interjection_skip",
        [p["first_index"] for p in det["proposals"]] == [0]
        and not det["auto_delete"], det["proposals"])
    # بوابات مكشوفة: أزواج سابقة بلا تراجع عن التاسع
    ninth = _ninth()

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
            ("ninth", "بوابة-مرشح-hybrid-التاسع.py")):
        gate = _load("tenth_exposed_" + name, fn_)
        before = metrics(gate.GATE_PAIRS,
                         ninth.pair_similarity_ninth)
        after = metrics(gate.GATE_PAIRS, pair_similarity_tenth)
        exposed[name] = {"before_ninth": before,
                         "after_tenth": after}
        chk("exposed_pairs_no_regression:" + name,
            after["tp"] >= before["tp"]
            and after["fp"] <= before["fp"]
            and after["fn"] <= before["fn"]
            and after["severe_fp"] <= before["severe_fp"],
            exposed[name])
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
        print(json.dumps(detect_retakes_tenth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _peak()._adaptivemod()
        x, sr = base.read_wav(argv[1])
        spans, meta = propose_silence_tenth(x, sr)
        print(json.dumps({"spans": spans,
                          "blocked": meta.get(
                              "silence_proposals_blocked"),
                          "analysis": meta.get("tenth_analysis")},
                         ensure_ascii=False, indent=1,
                         default=str))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> | صمت <wav>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
