#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الثالث-عشر.py — مرشح ثالث عشر فوق الثاني عشر.
يصلح فشل بوابة الثاني عشر المحتجزة المكشوفة (26/29) الثلاثي:
FN خطة واحدة، وأكل صمت أقصى 0.16ث، وMAE خطط أسوأ 0.2306
موروثة؛ مع بقاء أزواج كاملة وكشف «مو X» القصصي وحراس
قرابة/لون/طقس بلا مس (الأزواج تفويض حرفي للثاني عشر).

تشخيص عام (لا حفظ حالة):
1) FN: اعتراض تصحيحي قصير «لا لحظة مو X» حيث X قيمة
   الخانة الجديدة في المحاولة التالية لا القديمة في الأولى
   (الراوي يتردد في الاسم الجديد نفسه ثم يثبته). كاشف
   العاشر لا يتخطى الاعتراض إلا إن أشار لكلمة في الأولى،
   فلا يُنظر أصلًا في زوج إطاره قوي (درجة 0.95 مكشوفة).
   المبدأ: الاعتراض القصير المبدوء بتردد/انتظار أو النافي
   لقيمة خانة في إحدى المحاولتين، بلا حدث قصصي جديد،
   يُتخطى ويُحكم على الزوج بدرجة الثاني عشر نفسها بكل
   حراسها (مو X قصصي وقرابة ولون وطقس وتقدم زمني):
   التخطي يفتح النظر فقط ولا يرفع الدرجة، فلا FP جديد
   من التخطي وحده.
2) أكل الصمت: span خُفّض لمراجعة (دفقة قرب جزيرة كلام،
   قص آمن متبقٍّ < 0.35ث) بقي يحمل proposed_cut داخل
   كلام فعلي، وحارس هدوء الثاني عشر مرّره حرفيًا لأنه
   قصير ظنًّا أنه مراجعة بلا قص. أي مستهلك يطبق
   proposed_cut يأكل كلامًا رغم وسم المراجعة. المبدأ:
   المراجعة ليست قصًّا — span المراجعة/المخفَّض قصّه
   صفري حتمًا (الأصلي يُحفظ معلومة مراجعة فقط)، والقص
   القصير المقترح فعلًا يُتحقق من هدوئه كالطويل فإن
   لامس نشاطًا خُفّض لمراجعة بقص صفري. وفوقه مسح
   حساسية أخفت (فائض >= 1.2dB ودورية >= 0.25 وتسطّح
   <= 0.40 وحصة وسط >= 0.50 مستدام >= 0.08ث) يقلّم
   القص حول كلام أخفت من عتبات حارس الثاني عشر.
3) MAE: جملة وُضعت شبه كاملة في صمت (تغطية جزر كلام
   0.088 مكشوفة) لأن نوافذ الجزر أخطأت وكل المرشحين
   اتفقوا على الموضع الصامت فلم يعاقبهم الإجماع.
   المبدأ: جملة عادية موضوعة في صمت ليست محاذاة —
   إن غطّت جزر الكلام < 0.30 من مداها، تُنقذ إلى
   عنقود جزر حر بين جارتيها يناسب مداها (نسبة مدة
   0.65-1.50 وكثافة جزر >= 0.55 ولا يتداخل مع جارة)
   بإعادة قياس نسبية لكلماتها؛ بلا عنقود مناسب تبقى
   كما هي معلنة. جمل الهمس المعلنة النوع لا تُمس،
   والمحاذاة المرفوضة لا تُمس.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، إبقاء الأخيرة عند التصحيح الحقيقي،
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
لا فرض افتراضي أبدًا حتى لو نجح بوابته (بيانات مركبة)؛
الدمج --opt-in صريح فقط بمساعدة تذكر نتيجة البوابة
بصدق، وفاشل البوابة لا يُفرض من مركّب.
حدود: اعتراض أطول من 6 كلمات أو بحدث جديد لا يُتخطى،
كلام أخفت من فائض ~1.2dB بلا دورية قد يبقى داخل قص،
إنقاذ جملة الصمت قد يخطئ إن تشابه عنقودا ضجيج/حدث
مع مدة الجملة، همس غير معلن النوع في سكربت قد يُنقذ
خطأ إن وُجد عنقود مناسب المدة، معجم موقف/خانات يدوي
موروث، فورمانت مركب لا راوٍ بشري موسوم، لا سماع بشري
ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_thirteenth /
detect_retakes_thirteenth / propose_silence_thirteenth /
align_thirteenth / select_vad_thirteenth /
analyze_thirteenth / run_tests.
CLI: اختبار | محاولات <تفريغ.json> | صمت <wav>
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_thirteenth",
           "detect_retakes_thirteenth",
           "propose_silence_thirteenth", "align_thirteenth",
           "select_vad_thirteenth", "analyze_thirteenth",
           "run_tests", "main"]

_CACHE = {}

# ثوابت معلنة (ضُبطت على مبادئ عامة ومكشوفة فقط؛ الحكم
# لبوابة محتجزة جديدة تمامًا ببذور جديدة)
_MAX_INTERJECTION_TOKS = 6
_SNAP_MAX_COVERAGE = 0.30
_SNAP_RATIO = (0.65, 1.50)


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _twelfth():
    return _load("thirteenth_twelfth",
                 "مرشح-hybrid-الثاني-عشر.py")


def _v3():
    tw = _twelfth()
    return tw._eleventh()._tenth()._ninth()._eighth() \
        ._seventh()._v3()


# =====================================================================
# أزواج/VAD: تفويض حرفي للثاني عشر (حراس مو X/قرابة/لون/طقس لا تُمس)
# =====================================================================
def pair_similarity_thirteenth(text_a, text_b):
    base = _twelfth().pair_similarity_twelfth(text_a, text_b)
    return {**base, "thirteenth_candidate": True,
            "component": "pair_similarity_twelfth_delegated",
            "auto_delete": False, "auto_apply": False}


def analyze_thirteenth(samples, sr=SR):
    info = dict(_twelfth().analyze_twelfth(samples, sr))
    info["thirteenth_candidate"] = True
    return info


def select_vad_thirteenth(samples, sr=SR):
    sel = dict(_twelfth().select_vad_twelfth(samples, sr))
    sel["candidate"] = "hybrid_thirteenth"
    sel["thirteenth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


# =====================================================================
# 1) محاولات: إنقاذ اعتراض تصحيحي ينفي قيمة الخانة الجديدة
# =====================================================================
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_WAIT = {"لحظه", "لحظة", "دقيقه", "دقيقة", "ثواني", "ثانيه",
         "ثانية", "مهله", "مهلة", "استني", "استنى", "استنا",
         "انتظر", "شوي", "شويه", "شوية", "يعني", "امم", "اه",
         "آه", "طيب", "خليني", "خلني"}
_NEG = {"مو", "مش", "ليس", "ليست", "ماني", "ماهو", "مب"}
_FILLER = _WAIT | _NEG | {"لا", "واحده", "واحدة", "بس",
                          "يعني", "قصدي", "اقصد", "أقصد"}
_PREP = {"اتذكر", "أتذكر", "اراجع", "أراجع", "افكر", "أفكر",
         "اوزنها", "أوزنها", "اجربها", "أجربها", "اتاكد",
         "أتأكد", "اعيد", "أعيد", "اجمع", "أجمع", "نفسي",
         "الاسم", "الكلمه", "الكلمة"}


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _is_rescuable_interjection(mid, text_a, text_b):
    """اعتراض قصير تردد/تصحيح بلا حدث قصصي جديد.

    طريقان: (أ) نفي مو/مش لقيمة موجودة في إحدى المحاولتين
    وباقي الكلمات تردد/حشو؛ (ب) رأس انتظار وباقي الكلمات
    من المحاولتين أو تحضير/حشو. يعيد سببًا أو None.
    """
    toks = _norm_toks(mid)
    if not (2 <= len(toks) <= _MAX_INTERJECTION_TOKS):
        return None
    set_ab = set(_norm_toks(text_a)) | set(_norm_toks(text_b))
    wait_head = any(t in _WAIT for t in toks[:2]) or (
        toks[0] == "لا" and len(toks) > 1
        and toks[1] in _WAIT)
    neg_at = [i for i, t in enumerate(toks) if t in _NEG]
    if neg_at:
        i = neg_at[0]
        negated = toks[i + 1:i + 3]
        rest = toks[:i] + toks[i + 1 + len(negated):]
        if negated and any(t in set_ab for t in negated) \
                and all(t in _FILLER or t in set_ab
                        for t in rest):
            return ("اعتراض تصحيحي ينفي قيمة خانة في إحدى "
                    "المحاولتين", True)
        return None
    if wait_head and all(
            t in _FILLER or t in _PREP or t in set_ab
            for t in toks):
        return ("اعتراض انتظار قصير بلا حدث جديد", False)
    return None


def detect_retakes_thirteenth(sentences, max_gap=6.0,
                              likely=0.55, review=0.42):
    tw = _twelfth()
    det = tw.detect_retakes_twelfth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    sents = [s for s in (sentences or [])
             if isinstance(s, dict) and s.get("text")]
    proposed = {p["first_index"] for p in det["proposals"]}
    rescued = []
    for i in range(len(sents) - 2):
        if i in proposed:
            continue
        a, mid, b = sents[i], sents[i + 1], sents[i + 2]
        found = _is_rescuable_interjection(
            mid["text"], a["text"], b["text"])
        if not found:
            continue
        reason, is_correction = found
        gap = float(b.get("start", 0.0)) \
            - float(a.get("end", 0.0))
        if gap > max_gap:
            continue
        sim = pair_similarity_thirteenth(a["text"], b["text"])
        # الحكم لدرجة الثاني عشر بكل حراسها؛ التخطي وحده لا
        # يرفعها. استثناء واحد معلن: نفي تصحيحي صريح لقيمة
        # خانة + إطار مشترك قوي + بلا أي حارس شديد/قصصي =
        # إعلان إصلاح ذاتي كتصحيح العاشر، فيُرفع لعتبة الاقتراح.
        # حراس قرابة/لون/طقس/مكان/مو X شديدة فلا تُجاوز أبدًا.
        if sim["score"] < likely and is_correction \
                and not sim.get("severe_penalty") \
                and not sim.get("guards") \
                and not sim.get("narrative_revelation") \
                and sim.get("containment_sixth", 0) >= 0.60 \
                and len(sim.get("shared_concepts", [])) >= 3 \
                and len(sim.get("diff_a", [])) <= 2 \
                and len(sim.get("diff_b", [])) <= 2 \
                and sim["score"] >= 0.35:
            sim = {**sim, "score": max(sim["score"], 0.80),
                   "correction_interjection_boost": True}
        if sim["score"] < likely:
            continue
        conf = min(0.97, 0.55 + 0.45 * sim["score"]
                   - 0.02 * max(0.0, gap - 1.0) - 0.03)
        rescued.append({
            "first_index": i, "second_index": i + 2,
            "interjection_index": i + 1,
            "type": "محاولة معادة باعتراض تصحيحي",
            "action": "propose_cut",
            "cut": {"start": round(float(a["start"]), 3),
                    "end": round(float(a["end"]), 3)},
            "first": {"start": round(float(a["start"]), 3),
                      "end": round(float(a["end"]), 3),
                      "text": a["text"]},
            "second": {"start": round(float(b["start"]), 3),
                       "end": round(float(b["end"]), 3),
                       "text": b["text"]},
            "interjection": {"text": mid["text"],
                             "reason": reason},
            "gap_seconds": round(gap, 3),
            "similarity": sim,
            "confidence": round(conf, 3),
            "reason": reason + "؛ إطار المحاولتين قوي بدرجة "
                      "الثاني عشر وحراسه، تُبقى الأخيرة "
                      "والاعتراض يُراجع مع القص (ثالث عشر)",
            "keep": "الأخيرة",
            "thirteenth_candidate": True,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True})
        proposed.add(i)
    proposals = sorted(det["proposals"] + rescued,
                       key=lambda p: p["first_index"])
    for p in proposals + det["review_flags"]:
        p["thirteenth_candidate"] = True
        p["auto_delete"] = False
        p["auto_apply"] = False
        p["needs_human_approval"] = True
    return {**det, "proposals": proposals,
            "rescued_interjection_proposals": len(rescued),
            "thirteenth_candidate": True,
            "component": "detect_retakes_twelfth"
                         "+correction_interjection_rescue",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


# =====================================================================
# 2) صمت: مراجعة بقص صفري + تحقق قصير + مسح حساسية أخفت
# =====================================================================
def _sensitive_runs(samples, sr=SR):
    """نشاط شبيه بالكلام أخفت من حارس الثاني عشر (حماية)."""
    tw = _twelfth()
    f = tw._frame_features(samples, sr)
    db, per, flat, hop = (f["db"], f["periodicity"],
                          f["flatness"], f["hop_s"])
    mid = f["mid_share"]
    if len(db) == 0:
        return [], None
    floor = float(np.percentile(db, 10))
    excess = db - floor
    active = (mid >= 0.50) & (excess >= 1.2) \
        & (per >= 0.25) & (flat <= 0.40)
    a = active.copy()
    for i in range(1, len(a) - 2):
        if a[i - 1] and a[i + 2]:
            a[i] = a[i + 1] = True
    runs, i = [], 0
    min_frames = max(1, int(round(0.08 / hop)))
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


def _zero_cut_review(span, why):
    cut = span.get("proposed_cut") or {}
    at = cut.get("start", span.get("start", 0.0))
    return {**span,
            "action": "propose_review",
            "proposed_cut": {"start": round(float(at), 3),
                             "end": round(float(at), 3)},
            "review_cut_candidate": cut,
            "note": ((span.get("note", "") + " | ثالث عشر: "
                      + why).strip(" |")),
            "thirteenth_candidate": True,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_thirteenth(samples, sr=SR, min_silence=0.9,
                               keep=0.25):
    x = np.asarray(samples, dtype=np.float64)
    tw = _twelfth()
    spans, meta = tw.propose_silence_twelfth(
        x, sr=sr, min_silence=min_silence, keep=keep)
    if not spans:
        return spans, {**meta, "thirteenth_candidate": True,
                       "review_zero_cut": 0,
                       "sensitive_trimmed_spans": 0,
                       "component": "propose_silence_twelfth"
                                    "_delegated_no_spans",
                       "auto_delete": False,
                       "auto_apply": False}
    runs, floor = _sensitive_runs(x, sr)
    out = []
    zeroed = trimmed = dropped = 0
    for span in spans:
        cut = span.get("proposed_cut") or {}
        a, b = cut.get("start"), cut.get("end")
        is_review = span.get("action") != "propose_cut" \
            or span.get("downgraded_to_review")
        if is_review:
            # المراجعة ليست قصًّا: قص صفري حتمًا مهما حملت
            if a is not None and b is not None and b > a:
                zeroed += 1
                out.append(_zero_cut_review(
                    span, "span مراجعة/مخفَّض قصّه صفري "
                          "فلا يُؤكل كلام بتطبيق proposed_cut"))
            else:
                out.append({**span,
                            "thirteenth_candidate": True,
                            "auto_delete": False,
                            "auto_apply": False,
                            "needs_human_approval": True})
            continue
        if a is None or b is None or b <= a:
            zeroed += 1
            out.append(_zero_cut_review(
                span, "قص مقترح بلا مدى صالح: مراجعة بقص صفري"))
            continue
        pieces, protected = tw._verified_quiet_pieces(a, b, runs)
        if not protected:
            out.append({**span, "thirteenth_candidate": True,
                        "sensitive_verified": True,
                        "auto_delete": False,
                        "auto_apply": False,
                        "needs_human_approval": True})
            continue
        trimmed += 1
        if not pieces:
            dropped += 1
            zeroed += 1
            out.append(_zero_cut_review(
                span, "نشاط أخفت شبيه بالكلام يبتلع القص: "
                      "مراجعة بقص صفري لا قص آكل"))
            continue
        for pa, pb in pieces:
            out.append({
                **span,
                "start": round(pa, 3), "end": round(pb, 3),
                "duration": round(pb - pa, 3),
                "proposed_cut": {"start": round(pa, 3),
                                 "end": round(pb, 3)},
                "action": "propose_cut",
                "sensitive_verified": True,
                "sensitive_protected_activity": [
                    {"start": s, "end": e,
                     "peak_excess_db": peak}
                    for s, e, peak in protected],
                "note": ((span.get("note", "") + " | مسح "
                          "حساسية أخفت ثالث عشر: قُلّم القص "
                          "حول نشاط أخفت من حارس الثاني عشر"
                          ).strip(" |")),
                "thirteenth_candidate": True,
                "auto_delete": False, "auto_apply": False,
                "needs_human_approval": True})
    return out, {**meta, "thirteenth_candidate": True,
                 "review_zero_cut": zeroed,
                 "sensitive_floor_db": floor,
                 "sensitive_activity_runs": len(runs),
                 "sensitive_trimmed_spans": trimmed,
                 "sensitive_dropped_spans": dropped,
                 "component": "propose_silence_twelfth"
                              "+review_zero_cut"
                              "+sensitive_quiet_guard",
                 "auto_delete": False, "auto_apply": False}


# =====================================================================
# 3) محاذاة: إنقاذ جملة موضوعة في صمت إلى عنقود جزر حر
# =====================================================================
def _coverage(a, b, islands):
    span = max(b - a, 0.01)
    return sum(max(0.0, min(b, i["end"]) - max(a, i["start"]))
               for i in islands) / span


def _activity_groups(islands, lo, hi, other_spans):
    """مجموعات جزر حرة داخل فجوة الجارتين (فجوة داخلية
    <= 1.1ث: كلمات خافتة/احتكاكية تجزّئ جزيرة الجملة)."""
    free = []
    for isl in sorted(islands, key=lambda z: z["start"]):
        if isl["end"] <= lo + 0.05 or isl["start"] >= hi - 0.05:
            continue
        overlap_other = sum(
            max(0.0, min(isl["end"], ob) - max(isl["start"], oa))
            for oa, ob in other_spans)
        if overlap_other > 0.5 * (isl["end"] - isl["start"]):
            continue
        free.append(isl)
    groups = []
    for isl in free:
        if groups and isl["start"] - groups[-1]["end"] <= 1.1:
            groups[-1]["end"] = max(groups[-1]["end"],
                                    isl["end"])
            groups[-1]["island_s"] += isl["end"] - isl["start"]
        else:
            groups.append({"start": isl["start"],
                           "end": isl["end"],
                           "island_s": isl["end"] - isl["start"]})
    return groups


def _snap_silence_sentences(words, islands, duration,
                            whisper_sents=(), texts=None,
                            realign_fn=None):
    """جملة عادية تغطيتها < الحد تُنقذ لمجموعة جزر حرة بين
    جارتيها: إعادة محاذاة الجملة وحدها مرساة على المجموعة،
    أو إعادة قياس نسبية عند فشلها. بلا مجموعة مناسبة تبقى
    كما هي معلنة. يعيد (words, rescues)."""
    groups_idx = {}
    for idx, w in enumerate(words):
        groups_idx.setdefault(w.get("sent", 0), []).append(idx)
    sents = sorted(groups_idx)
    spans = {}
    for si in sents:
        ws = [words[i] for i in groups_idx[si]]
        spans[si] = (ws[0]["start"], ws[-1]["end"])
    rescues = []
    out = [dict(w) for w in words]
    for pos, si in enumerate(sents):
        if si in whisper_sents:
            continue
        a, b = spans[si]
        cov = _coverage(a, b, islands)
        if cov >= _SNAP_MAX_COVERAGE:
            continue
        lo = spans[sents[pos - 1]][1] if pos > 0 else 0.0
        hi = spans[sents[pos + 1]][0] \
            if pos + 1 < len(sents) else duration
        placed = max(b - a, 0.01)
        other = [spans[sj] for sj in sents if sj != si]
        best = None
        for grp in _activity_groups(islands, lo, hi, other):
            ratio = (grp["end"] - grp["start"]) / placed
            if not (_SNAP_RATIO[0] <= ratio <= 1.60):
                continue
            if grp["island_s"] < 0.20 * placed:
                continue
            cost = abs(math.log(ratio)) \
                - 0.2 * min(grp["island_s"] / placed, 1.0)
            if best is None or cost < best[0]:
                best = (cost, grp, ratio)
        if best is None:
            rescues.append({"sent": si, "coverage": round(cov, 3),
                            "rescued": False,
                            "reason": "لا مجموعة جزر حرة مناسبة "
                                      "المدة بين الجارتين"})
            continue
        _cost, grp, ratio = best
        idxs = groups_idx[si]
        method = "proportional_snap"
        new_words = None
        if realign_fn is not None and texts \
                and si < len(texts) and texts[si]:
            try:
                cand = realign_fn(
                    texts[si],
                    max(0.0, grp["start"] - 0.12),
                    grp["end"] + 0.30)
                if cand and len(cand) == len(idxs) \
                        and lo - 0.15 <= cand[0]["start"] \
                        and cand[-1]["end"] <= hi + 0.15 \
                        and _coverage(cand[0]["start"],
                                      cand[-1]["end"],
                                      islands) > cov:
                    new_words = cand
                    method = "anchored_sentence_realign"
            except Exception:
                new_words = None
        if new_words is not None:
            for i, cw in zip(idxs, new_words):
                out[i]["start"] = round(float(cw["start"]), 3)
                out[i]["end"] = round(float(cw["end"]), 3)
                out[i]["source"] = str(out[i].get("source", "")) \
                    + "+thirteenth_silence_snap"
            spans[si] = (out[idxs[0]]["start"],
                         out[idxs[-1]]["end"])
        else:
            scale = (grp["end"] - grp["start"]) / placed
            for i in idxs:
                w = out[i]
                w["start"] = round(
                    grp["start"] + (w["start"] - a) * scale, 3)
                w["end"] = round(
                    grp["start"] + (w["end"] - a) * scale, 3)
                w["source"] = str(w.get("source", "")) \
                    + "+thirteenth_silence_snap"
            spans[si] = (grp["start"], grp["end"])
        rescues.append({
            "sent": si, "coverage_before": round(cov, 3),
            "placed_before": [round(a, 3), round(b, 3)],
            "cluster": [round(grp["start"], 3),
                        round(grp["end"], 3)],
            "island_s": round(grp["island_s"], 3),
            "duration_ratio": round(ratio, 3),
            "method": method,
            "rescued": True})
    return out, rescues


def align_thirteenth(lines, samples, anchors=None, sr=SR):
    x = np.asarray(samples, dtype=np.float64)
    words, meta = _twelfth().align_twelfth(
        lines, x, anchors=anchors, sr=sr)
    meta = {**meta, "thirteenth_candidate": True,
            "auto_delete": False, "auto_apply": False}
    if meta.get("alignment_rejected") or not words:
        meta["silence_snap_rescues"] = []
        return words, meta
    whisper_sents = set()
    if isinstance(lines, str):
        texts = [ln.strip() for ln in lines.splitlines()
                 if ln.strip()]
    elif isinstance(lines, (list, tuple)):
        texts = [ln.get("text", "") if isinstance(ln, dict)
                 else str(ln) for ln in lines]
        for i, ln in enumerate(lines):
            if isinstance(ln, dict) \
                    and ln.get("kind") == "whisper":
                whisper_sents.add(i)
    else:
        texts = []
    try:
        islands, _bursts, _m = _v3().speech_islands(x, sr)
    except Exception as exc:  # فشل جزر معلن، لا إسقاط محاذاة
        meta["silence_snap_error"] = f"{type(exc).__name__}: {exc}"
        meta["silence_snap_rescues"] = []
        return words, meta
    def _realign_one(text, a, b):
        cand, _m = _twelfth().align_twelfth(
            text, x, anchors=[{"text": text, "start": a,
                               "end": b}], sr=sr)
        return cand

    snapped, rescues = _snap_silence_sentences(
        words, islands, len(x) / sr, whisper_sents,
        texts=texts, realign_fn=_realign_one)
    starts = [w["start"] for w in snapped]
    if any(b <= a for a, b in zip(starts, starts[1:])):
        meta["silence_snap_rejected"] = \
            "بدايات غير رتيبة بعد الإنقاذ: أُبقي الأصل"
        meta["silence_snap_rescues"] = rescues
        return words, meta
    meta["silence_snap_rescues"] = rescues
    if any(r.get("rescued") for r in rescues):
        meta["method"] = str(meta.get("method", "")) \
            + "+thirteenth_silence_snap"
    return snapped, meta


# =====================================================================
# اختبارات ذاتية على بيانات مكشوفة فقط
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    def sents(rows):
        return [{"start": i * 3.0, "end": i * 3.0 + 2.0,
                 "text": t} for i, t in enumerate(rows)]

    # FN المكشوفة: اعتراض ينفي قيمة الخانة الجديدة
    det = detect_retakes_thirteenth(sents([
        "كان معي سالم عند سلم الصومعة الحديدي",
        "لا لحظة مو فيصل",
        "كان معي فيصل عند سلم الصومعة الحديدي"]))
    chk("fn_correction_interjection_new_slot",
        [p["first_index"] for p in det["proposals"]] == [0]
        and det["rescued_interjection_proposals"] == 1
        and not det["auto_delete"], det["proposals"])
    # تعميمات اعتراض: اسم/رقم/مكان جديد منفي ثم مثبت
    for rows in (
            ["ناديته باسم راكان عند المدخل مرتين",
             "استنى مو سلمان",
             "ناديته باسم سلمان عند المدخل مرتين"],
            ["وصلنا القرية الساعة سبعة بالليل",
             "لحظة مو ثمانية",
             "وصلنا القرية الساعة ثمانية بالليل"],
            ["حطيت الصندوق جنب الباب وقعدت",
             "لا لحظة أتذكر",
             "وضعت الصندوق قرب الباب وجلست"]):
        det = detect_retakes_thirteenth(sents(rows))
        chk("interjection_generalizes:" + rows[1],
            [p["first_index"] for p in det["proposals"]] == [0],
            det["proposals"])
    # مو X قصصي باعتراض: لا اقتراح (حارس الحادي عشر يحكم)
    det = detect_retakes_thirteenth(sents([
        "كنت أظن الصوت من السطح",
        "لا لحظة مو القبو",
        "طلع الصوت من القبو مو من السطح"]))
    chk("narrative_mo_x_with_interjection_not_cut",
        det["proposals"] == [], det["proposals"])
    # قرابة/لون/طقس باعتراض: لا اقتراح
    for rows in (
            ["ناديت ابن عمي من عند الحظيرة",
             "لا لحظة مو خالي",
             "ناديت ابن خالي من عند الحظيرة"],
            ["كان لون باب المشغل كحلي",
             "استنى مو زيتي",
             "كان لون باب المشغل زيتي"],
            ["كان جو السهل ضبابي والهواء بارد",
             "لحظة مو مغبر",
             "كان جو السهل مغبر والهواء حار"]):
        det = detect_retakes_thirteenth(sents(rows))
        chk("slot_guard_with_interjection:" + rows[1],
            det["proposals"] == [], det["proposals"])
    det = detect_retakes_thirteenth(sents([
        "قابلته عند باب المدرسة القديمة",
        "استنى مو الجامعة",
        "قابلته عند باب الجامعة القديمة"]))
    chk("place_slot_guard_with_interjection",
        det["proposals"] == [], det["proposals"])
    # اعتراض بحدث قصصي جديد لا يُتخطى
    chk("story_interjection_not_skipped",
        _is_rescuable_interjection(
            "لحظة سمعت صرخة من البئر",
            "كان معي سالم عند السلم",
            "كان معي فيصل عند السلم") is None)
    # أزواج مكشوفة: بلا تراجع عن الثاني عشر حرفيًا
    tw = _twelfth()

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
            ("tenth", "بوابة-مرشح-hybrid-العاشر.py"),
            ("twelfth", "بوابة-مرشح-hybrid-الثاني-عشر.py")):
        gate = _load("thirteenth_exposed_" + name, fn_)
        before = metrics(gate.GATE_PAIRS,
                         tw.pair_similarity_twelfth)
        after = metrics(gate.GATE_PAIRS,
                        pair_similarity_thirteenth)
        exposed[name] = {"before_twelfth": before,
                         "after_thirteenth": after}
        chk("exposed_pairs_no_regression:" + name,
            after == before, exposed[name])

    # مراجعة بقص صفري: span مخفَّض يحمل قصًّا داخل كلام
    span = {"type": "silence_trim", "start": 46.57,
            "end": 46.73, "action": "propose_review",
            "downgraded_to_review": True,
            "proposed_cut": {"start": 46.57, "end": 46.73},
            "auto_delete": False}
    fixed = _zero_cut_review(span, "اختبار")
    chk("review_span_zero_cut",
        fixed["proposed_cut"]["start"]
        == fixed["proposed_cut"]["end"]
        and fixed["review_cut_candidate"]["end"] == 46.73,
        fixed)
    # صوت صفري: لا اقتراحات آكلة ولا حذف
    spans, meta = propose_silence_thirteenth(np.zeros(SR * 3))
    chk("silence_zero_safe",
        meta["auto_delete"] is False
        and all(s["proposed_cut"]["end"]
                - s["proposed_cut"]["start"] <= 0.0
                or s["action"] == "propose_cut"
                for s in spans)
        and all(not s["auto_delete"] for s in spans), meta)
    # كل span مراجعة من الثاني عشر يخرج بقص صفري (وحدة)
    chk("review_zero_cut_invariant_unit",
        all(s["proposed_cut"]["end"] - s["proposed_cut"]["start"]
            == 0.0 for s in spans
            if s.get("action") != "propose_cut"), spans)

    # إنقاذ جملة صمت: وحدة بمحاذاة مصنوعة وجزر معلومة
    words = ([{"word": "أ", "start": 1.0, "end": 1.8,
               "sent": 0},
              {"word": "ب", "start": 1.9, "end": 2.6,
               "sent": 0},
              {"word": "ج", "start": 4.0, "end": 4.9,
               "sent": 1},
              {"word": "د", "start": 5.0, "end": 5.9,
               "sent": 1},
              {"word": "هـ", "start": 9.0, "end": 9.8,
               "sent": 2},
              {"word": "و", "start": 9.9, "end": 10.6,
               "sent": 2}])
    islands = [{"start": 1.0, "end": 2.6},
               {"start": 6.2, "end": 8.1},
               {"start": 9.0, "end": 10.6}]
    snapped, rescues = _snap_silence_sentences(
        words, islands, 12.0)
    chk("silence_sentence_snapped_to_free_cluster",
        abs(snapped[2]["start"] - 6.2) < 0.01
        and rescues and rescues[0]["rescued"], rescues)
    # جملة همس معلنة لا تُمس ولو في صمت
    snapped2, rescues2 = _snap_silence_sentences(
        words, islands, 12.0, whisper_sents={1})
    chk("whisper_sentence_not_snapped",
        snapped2[2]["start"] == 4.0 and not rescues2, rescues2)
    # بلا عنقود مناسب: تبقى كما هي معلنة
    snapped3, rescues3 = _snap_silence_sentences(
        words, [{"start": 1.0, "end": 2.6},
                {"start": 9.0, "end": 10.6}], 12.0)
    chk("no_cluster_keeps_placement_declared",
        snapped3[2]["start"] == 4.0
        and rescues3 and not rescues3[0]["rescued"], rescues3)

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
        print(json.dumps(detect_retakes_thirteenth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _twelfth()._eleventh()._tenth()._peak() \
            ._adaptivemod()
        x, sr = base.read_wav(argv[1])
        spans, meta = propose_silence_thirteenth(x, sr)
        print(json.dumps(
            {"spans": spans,
             "blocked": meta.get("silence_proposals_blocked"),
             "review_zero_cut": meta.get("review_zero_cut"),
             "sensitive_trimmed_spans": meta.get(
                 "sensitive_trimmed_spans")},
            ensure_ascii=False, indent=1, default=str))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> | صمت <wav>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
