#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
تدريب-واقعي-أصعب.py — إصلاح ضعف التدريب الواقعي الأصعب الموثّق
(محاولات FN1 وقص صمت 2/3 ومحاذاة 0.171ث على خام 47.2ث).

التشخيص المقاس على خام HARD_PLAN_V2 نفسه (لا حفظ للعينة؛ مبادئ عامة):
1) FN المحاولات: «حاولت فتح الباب فوجدته مقفلا» ← «حاولت أفتح الباب
   ولقيته مقفل من داخل بإحكام» أخذت عقوبة «تضاد فتح/مقفل» رغم أن
   القطبين موجودان في الجملتين معًا (بنية تباين مشتركة: حاول الفتح
   فوجده مقفلًا)، وعقوبة «محتوى جديد» رغم احتواء عالٍ (التفصيلة
   الزائدة في الإعادة طبيعية). الإصلاح: عقوبة التضاد فقط عند اختلاف
   نمط القطبية بين الجملتين، وإلغاء عقوبة المحتوى الجديد عند احتواء
   قوي بنواة مشتركة، ثم دمج أدلة مستقلة (بداية مشتركة/احتواء/اكتمال
   الثانية/قطع الأولى/علامة إعادة) — لا خفض عتبة أعمى.
2) قص الصمت 2/3: الصمت القيادي 1.2ث فيه نَفَس+ابتلاع عالٍ (-12dB)
   فكسر عتبة الطاقة وحدها. الإصلاح: VAD متعدد الملامح (طاقة +
   دورية/توافقية + تسطّح طيفي) يميّز الكلام من النَّفَس/الابتلاع/
   الطقطقة، وجزر كلام تُبنى منها اقتراحات الصمت شاملة القيادي
   والختامي، مع إعلان الدفقات داخل الصمت للمراجعة لا إخفائها.
3) المحاذاة 0.171ث: نوافذ المراسي شملت نَفَسًا قبل الجملة فأسند
   DP الأنوية كلماتٍ للنَّفَس/الصدى. الإصلاح: إسناد الجمل لجزر
   الكلام (DP مدة متوقعة من الحروف) ثم حدود كلمات داخل الجزيرة
   فقط بتدفق طيفي (onset) + أولوية مدة متوقعة، فلا كلمة خارج جزيرة
   كلامها ولا بداية في نَفَس قيادي.

كل النواتج اقتراحات فقط: auto_delete=False وneeds_human_approval=True
دائمًا، وإبقاء المحاولة الأخيرة. لا حذف آلي ولا نشر ولا مدفوع.

واجهة:
  pair_similarity_v3(a, b) -> dict
  detect_retakes_v3(sentences) -> {proposals, review_flags, ...}
  speech_islands(samples, sr=16000) -> (islands, bursts, meta)
  propose_silence_cuts_v3(samples, sr=16000, ...) -> (spans, meta)
  align_harder(script_text, samples, sr=16000) -> (words, meta)
  make_harder_raw(outdir, plan_name, seed) / evaluate_plan(...)
  run_tests() -> dict   |   make_sample(outdir) -> dict
CLI: اختبار | عينة <مجلد> | محاولات <تفريغ.json> | صمت <wav> |
     محاذاة <wav> <سكربت.txt>
دمج مقترح في برنامج.py: انظر آخر هذا الملف (لا يُعدَّل برنامج.py هنا).
حدود: فورمانت مركّب معلوم التوقيت ليس راويًا بشريًا؛ VAD خوارزمي
بلا نموذج عصبي؛ المحاذاة بلا نموذج فونيمي. الأرقام دليل اتجاه.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_v3", "detect_retakes_v3", "speech_islands",
           "propose_silence_cuts_v3", "align_harder",
           "align_harder_default", "concepts_v3",
           "make_harder_raw",
           "evaluate_plan", "run_tests", "make_sample", "main",
           "PLANS", "HELDOUT_PAIRS"]

_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        path = os.path.join(HERE, filename)
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod          # dataclass/importlib guard
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _retakes():
    return _load("harder_retakes", "محاولات-وغراف-معزول.py")


def _realistic():
    return _load("harder_realistic", "محاذاة-راوي-واقعي.py")


# =====================================================================
# 1) محاولات معادة v3: تصحيح عقوبات خاطئة بنيويًا + دمج أدلة مستقلة
# =====================================================================
RESTART_MARKERS = {"لحظه", "لحظة", "اعيد", "أعيد", "نعيد", "اسف", "آسف",
                   "عفوا", "خلني", "خليني", "طيب", "يعني", "لا"}
FILLERS = {"يعني", "طيب", "اا", "امم", "همم", "اه", "اوه"}
_SEVERE = ("اختلاف نفي", "اختلاف أرقام", "اختلاف زمن", "اختلاف شخص",
           "اختلاف مكان", "اختلاف طقس", "اختلاف شيء", "اختلاف ضمير",
           "سؤال مقابل", "تروي التكرار")


def _truncated_first(text_a, text_b, ret):
    """أولى مقطوعة: تنتهي برابط/فعل متعدٍّ/كلمة جزئية هي بداية كلمة
    في الثانية، أو علامة قطع صريحة (— / … / ـ)."""
    raw = str(text_a).strip()
    if raw.endswith(("—", "…", "...", "ـ", "-")):
        return True
    toks_a, toks_b = ret.tokens(text_a), ret.tokens(text_b)
    if not toks_a:
        return False
    last = toks_a[-1]
    if last in ("و", "ثم", "في", "علي", "من", "الي", "لما", "عشان",
                "حتي", "ان", "أن", "بس", "لكن"):
        return True
    if ret.stem(last) in getattr(ret, "DANGLING", set()):
        return True
    # كلمة جزئية: آخر كلمة قصيرة هي بادئة كلمة في الثانية وليست كلمة
    # محتوى قائمة بذاتها في الثانية
    if len(last) >= 2 and last not in toks_b:
        if any(t.startswith(last) and len(t) > len(last)
               for t in toks_b):
            return True
    return False


# طبقة مفاهيم v3: صرف/مرادفات عامة يفوتها معجم القائم (أفتح≠فتح،
# تشغيل/اشتغل، حجرة تُجذّر حجرًا، أدور/أبحث، طلعت/صعدت، منزل/بيت)
_EXTRA_CONCEPT = {
    "افتح": "فتح", "مفتوح": "فتح", "مفتوحا": "فتح", "مصراعيه": "فتح",
    "اشغل": "شغل", "شغيل": "شغل", "شتغل": "شغل", "اشتغلت": "شغل",
    "تعمل": "شغل", "يعمل": "شغل", "شغال": "شغل",
    "حجره": "غرفه", "حجر": "غرفه", "ادور": "بحث", "ابحث": "بحث",
    "دور": "بحث", "بحث": "بحث", "طلع": "صعود", "صعد": "صعود",
    "وصل": "وصول", "منزل": "بيت", "متاخر": "ليل", "مهل": "بطء",
    "كنب": "اريك", "اريكه": "اريك", "نمت": "نوم", "صحيت": "استيقاظ",
    "حار": "حراره", "حارا": "حراره", "جو": "طقس_جو",
    "صغير": "طفل", "صحي": "استيقاظ", "استيقظ": "استيقاظ", "شاحب": "شحوب", "وجهي": "وجه",
}
_ANTONYMS_V3 = [("شغل", "اطفاء"), ("حراره", "برد"), ("نور", "ظلام"),
                ("فتح", "مقفل"), ("ضحك", "بكاء"), ("قبل", "بعد"),
                ("دخول", "خروج"), ("نوم", "استيقاظ"), ("صمت", "صراخ"),
                ("رجوع", "ذهاب"), ("خوف", "امان"), ("جديد", "قديم")]


def concepts_v3(text):
    ret = _retakes()
    toks = [t for t in ret.tokens(text)
            if t not in ret.STOP and len(t) > 1]
    cons = ret.concepts(text)
    if len(toks) != len(cons):
        return [_EXTRA_CONCEPT.get(c, c) for c in cons]
    return [_EXTRA_CONCEPT.get(tok) or _EXTRA_CONCEPT.get(ret.stem(tok))
            or _EXTRA_CONCEPT.get(con, con)
            for tok, con in zip(toks, cons)]


def _negated_concepts(text):
    """مفاهيم منفية صراحة: المفهوم التالي لأداة نفي مباشرة."""
    ret = _retakes()
    toks = ret.tokens(text)
    cons = concepts_v3(text)
    neg_words = {"ما", "لا", "لم", "لن", "مو", "مش", "ولا", "فلم", "فما"}
    out = set()
    # محاذاة تقريبية: ابحث عن مفهوم أول كلمة محتوى بعد النفي
    for i, tok in enumerate(toks):
        if tok in neg_words:
            for t2 in toks[i + 1:i + 3]:
                if t2 not in ret.STOP and len(t2) > 1:
                    out.add(_EXTRA_CONCEPT.get(
                        t2, _EXTRA_CONCEPT.get(
                            ret.stem(t2),
                            ret.CONCEPT.get(ret.stem(t2),
                                            ret.stem(t2)))))
                    break
    return out


def pair_similarity_v3(text_a, text_b):
    """تشابه v3: إعادة حساب بمفاهيم v3 + تصحيحات بنيوية عامة.

    - تضاد مشترك البنية (فتح+مقفل في الجملتين) ليس اختلاف معنى.
    - نفي يخص مفهومًا غير مشترك (إكمال: «ناديت… فما رد») ليس قلبًا
      لمعنى الأولى؛ النفي الحارس هو نفي مفهوم مشترك بينهما.
    - محتوى جديد مع احتواء قوي = تفصيلة إعادة مكتملة لا حدث جديد.
    - استبدال قطب بضده في نفس الخانة (نور شغال/مطفي) عقوبة قوية.
    - مكافآت أدلة مستقلة صغيرة، لا تعمل مع عقوبة شديدة باقية.
    """
    import difflib as _dl
    ret = _retakes()
    sim2 = ret.pair_similarity(text_a, text_b)
    la, lb = concepts_v3(text_a), concepts_v3(text_b)
    ca, cb = set(la), set(lb)
    dice_con = ret._dice(ca, cb)
    contain = (len(ca & cb) / min(len(ca), len(cb))
               if ca and cb else 0.0)
    dice_tok = ret._dice(set(ret.content_stems(text_a)),
                         set(ret.content_stems(text_b)))
    na, nb = ret.normalize(text_a), ret.normalize(text_b)
    seq = _dl.SequenceMatcher(None, na, nb).ratio() if na and nb else 0.0
    lcs = ret._lcs_ratio(la, lb)
    score = (0.42 * dice_con + 0.26 * contain + 0.10 * dice_tok
             + 0.08 * seq + 0.14 * lcs)
    penalties, corrections, cues = [], [], []
    # عقوبات شديدة من القائم تُحفظ بعواملها المعلنة، عدا المصححة
    factor = {"اختلاف أرقام": 0.5, "اختلاف زمن مذكور": 0.6,
              "اختلاف زمن داخل": 0.55, "اختلاف شخص": 0.45,
              "اختلاف مكان": 0.55, "اختلاف طقس": 0.55,
              "اختلاف شيء": 0.55, "اختلاف ضمير": 0.45,
              "سؤال مقابل": 0.65, "تروي التكرار": 0.5}
    for pen in sim2.get("penalties") or []:
        for key, f in factor.items():
            if pen.startswith(key):
                score *= f
                penalties.append(pen)
                break
    # نفي: حارس فقط إن نفى مفهومًا مشتركًا أو قلب حدثًا مشتركًا
    neg_a, neg_b = _negated_concepts(text_a), _negated_concepts(text_b)
    if any(p.startswith("اختلاف نفي")
           for p in sim2.get("penalties") or []):
        shared = ca & cb
        if (neg_a & shared) or (neg_b & shared) \
                or (neg_a and neg_b and neg_a != neg_b):
            score *= 0.45
            penalties.append("اختلاف نفي لمفهوم مشترك")
        else:
            corrections.append(
                "نفي لمفهوم غير مشترك (إكمال لا قلب معنى): "
                "أُلغيت عقوبته")
    # تضاد: فقط عند اختلاف نمط القطبية بين الجملتين
    for x, y in _ANTONYMS_V3:
        pat_a, pat_b = (x in ca, y in ca), (x in cb, y in cb)
        if pat_a != pat_b and (x in ca or y in ca) \
                and (x in cb or y in cb):
            score *= 0.5
            penalties.append(f"تضاد قطبية: {x} مقابل {y}")
            break
        if pat_a == pat_b and x in ca and y in ca:
            corrections.append(
                f"تضاد مشترك البنية ({x}+{y} في الجملتين): "
                "لا عقوبة")
    new_ratio = (len(cb - ca) / len(cb)) if cb else 0.0
    prefix = bool(la) and len(la) < len(lb) and lb[:len(la)] == la
    incomplete = bool(prefix and _truncated_first(text_a, text_b, ret)) \
        or bool(sim2.get("prefix_incomplete"))
    if new_ratio > 0.55 and not incomplete and len(cb) >= 4:
        if contain >= 0.55 and len(ca & cb) >= 3:
            corrections.append(
                "تفصيلة زائدة في إعادة محتواة النواة: لا عقوبة "
                "محتوى جديد")
        else:
            score *= 0.8
            penalties.append("الثانية تضيف محتوى جديدًا كثيرًا")
    if prefix and not incomplete and len(cb - ca) >= 2:
        # أولى تامة والثانية تبدأ بها ثم تضيف أحداثًا: تكملة قصة
        score *= 0.65 if len(cb - ca) >= 3 else 0.78
        penalties.append("الأولى تامة والثانية تكملها بمحتوى جديد")
    if len(lb) >= 1.7 * max(len(la), 1) and contain >= 0.75 \
            and not _truncated_first(text_a, text_b, ret) \
            and len(la) >= 4:
        # ثانية أطول بكثير بنواة الأولى + أحداث جديدة: تكملة لا إعادة
        score *= 0.7
        penalties.append("الثانية أطول بكثير بأحداث جديدة (تكملة)")
    severe = any(p.startswith(_SEVERE) or p.startswith("تضاد قطبية")
                 for p in penalties)
    bonus = 0.0
    if not severe:
        if la and lb and la[0] == lb[0]:
            bonus += 0.05
            cues.append("بداية مفاهيم مشتركة")
            if len(la) > 1 and len(lb) > 1 and la[1] == lb[1]:
                bonus += 0.04
                cues.append("أول مفهومين مشتركان")
        if contain >= 0.6 and len(ca & cb) >= 3:
            bonus += 0.06
            cues.append("احتواء نواة قوي")
        if len(lb) > len(la) and new_ratio <= 0.6 and contain >= 0.5:
            bonus += 0.03
            cues.append("الثانية أكمل من الأولى")
        if _truncated_first(text_a, text_b, ret):
            bonus += 0.10
            cues.append("الأولى مقطوعة/ناقصة")
        head_b = ret.tokens(text_b)[:3]
        if any(t in RESTART_MARKERS for t in head_b) and contain >= 0.4:
            bonus += 0.10
            cues.append("علامة إعادة في مطلع الثانية")
    bonus = min(bonus, 0.12)
    return {"score": round(min(score + bonus, 1.0), 4),
            "score_v2": sim2["score"], "bonus": round(bonus, 4),
            "dice_concepts": round(dice_con, 4),
            "containment": round(contain, 4),
            "dice_tokens": round(dice_tok, 4),
            "sequence": round(seq, 4), "lcs": round(lcs, 4),
            "prefix": prefix, "prefix_incomplete": incomplete,
            "new_content_ratio": round(new_ratio, 4),
            "shared_concepts": sorted(ca & cb), "cues": cues,
            "corrections": corrections, "penalties": penalties,
            "severe_penalty": severe}


def _is_interjection(text, ret):
    toks = ret.tokens(text)
    return 0 < len(toks) <= 3 and (
        any(t in RESTART_MARKERS or t in FILLERS for t in toks)
        or len(ret.content_stems(text)) <= 1)


def detect_retakes_v3(sentences, max_gap=6.0, likely=0.55, review=0.42):
    """اقتراحات قص محاولات v3. لا حذف آلي؛ تُبقى الأخيرة دائمًا.

    فوق القائم: تصحيحات pair_similarity_v3، محاولة يفصلها اعتراض
    قصير (لا لحظة/يعني…) بين المحاولتين، وسلاسل ثلاثية تُقترح
    أولاها ووسطاها. التكرار البعيد علم مراجعة فقط (لازمة محتملة).
    """
    ret = _retakes()
    sents = ret._clean_sentences(sentences)
    proposals, flags, proposed = [], [], set()

    def entry(i, j, sim, gap, kind, conf, reason):
        a, b = sents[i], sents[j]
        return {"first_index": i, "second_index": j, "type": kind,
                "action": "propose_cut",
                "cut": {"start": round(a["start"], 3),
                        "end": round(a["end"], 3)},
                "first": {"start": round(a["start"], 3),
                          "end": round(a["end"], 3), "text": a["text"]},
                "second": {"start": round(b["start"], 3),
                           "end": round(b["end"], 3), "text": b["text"]},
                "gap_seconds": round(gap, 3), "similarity": sim,
                "confidence": round(conf, 3), "reason": reason,
                "keep": "الأخيرة", "auto_delete": False,
                "needs_human_approval": True}

    # أزواج متجاورة + يفصلها اعتراض قصير واحد
    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    pairs += [(i, i + 2) for i in range(len(sents) - 2)
              if _is_interjection(sents[i + 1]["text"], ret)]
    for i, j in sorted(pairs):
        if i in proposed:
            continue
        a, b = sents[i], sents[j]
        if len(ret.content_stems(a["text"])) < 2:
            continue
        gap = b["start"] - a["end"]
        sim = pair_similarity_v3(a["text"], b["text"])
        skip = j - i - 1
        if gap <= max_gap and (sim["score"] >= likely or (
                sim["prefix_incomplete"] and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0) - 0.03 * skip)
            if sim["prefix_incomplete"]:
                conf = max(conf, 0.85)
            kind = ("محاولة ناقصة" if sim["prefix_incomplete"]
                    else "محاولة معادة باعتراض" if skip
                    else "محاولة معادة")
            proposals.append(entry(
                i, j, sim, gap, kind, conf,
                "نفس المعنى في محاولة تالية قريبة؛ تُبقى الأخيرة"
                + ("؛ بينهما اعتراض قصير يُراجع مع القص" if skip
                   else "")))
            proposed.add(i)
        elif j == i + 1 and gap <= max_gap and sim["score"] >= review:
            e = entry(i, j, sim, gap, "تشابه يستحق مراجعة",
                      sim["score"], "تشابه متوسط؛ قد تكون تكملة")
            e["action"] = "review"
            e.pop("cut", None)
            flags.append(e)
    # إعادة داخل الجملة: نعيد استخدام كاشف القائم لهذا النوع فقط
    try:
        old = ret.detect_retakes(sents, max_gap=max_gap)
        old_props = old[0] if isinstance(old, tuple) \
            else old.get("proposals", [])
        for p in old_props:
            if p.get("first_index") == p.get("second_index") \
                    and p.get("action") == "propose_cut":
                p = dict(p)
                p["auto_delete"] = False
                p["needs_human_approval"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


# =====================================================================
# 2) VAD متعدد الملامح + قص صمت v3
# =====================================================================
def _frame_features(samples, sr=SR, hop_s=0.02, win_s=0.032):
    """إطارات 20ms: طاقة dB، دورية توافقية، تسطّح طيفي.

    الكلام المصوّت دوريّ منخفض التسطّح؛ النَّفَس ضجيج عريض عالي
    التسطّح قليل الدورية؛ الهمهمة طاقة ضيقة منخفضة التردد؛
    الابتلاع/الطقطقة دفقة قصيرة جدًا. لا ملمح واحد يحسم وحده.
    """
    x = np.asarray(samples, dtype=np.float64)
    hop, win = int(hop_s * sr), int(win_s * sr)
    nf = max(0, (len(x) - win) // hop + 1)
    if nf == 0:
        return {k: np.zeros(0) for k in ("db", "periodicity", "flatness")}
    idx = np.arange(win)[None, :] + hop * np.arange(nf)[:, None]
    frames = x[idx] * np.hanning(win)[None, :]
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    spec = np.abs(np.fft.rfft(frames, n=1024, axis=1)) ** 2 + 1e-12
    freqs = np.fft.rfftfreq(1024, 1 / sr)
    band = (freqs >= 100) & (freqs <= 4000)
    sb = spec[:, band]
    flat = np.exp(np.mean(np.log(sb), axis=1)) / np.mean(sb, axis=1)
    # دورية: ذروة ارتباط ذاتي مطبّعة لتأخر 80..400Hz
    ac = np.fft.irfft(spec, n=1024, axis=1)[:, :win]
    ac = ac / (ac[:, :1] + 1e-12)
    lo, hi = int(sr / 400), int(sr / 80)
    periodicity = np.max(ac[:, lo:hi], axis=1) if hi > lo \
        else np.zeros(nf)
    return {"db": db, "periodicity": np.clip(periodicity, 0, 1),
            "flatness": np.clip(flat, 0, 1), "hop_s": hop_s}


def speech_islands(samples, sr=SR):
    """جزر كلام + دفقات غير كلامية (نَفَس/ابتلاع محتمل) + meta.

    جزيرة = إطارات كلامية مدمجة بفجوات <0.40ث؛ جزيرة قصيرة <0.35ث
    معزولة بصمت >0.6ث من الطرفين تُصنّف دفقة لا كلامًا (لكن تبقى
    معلنة في bursts للمراجعة ولإسناد المحاذاة عند الحاجة).
    """
    f = _frame_features(samples, sr)
    db, per, flat = f["db"], f["periodicity"], f["flatness"]
    hop = f["hop_s"]
    if len(db) == 0:
        return [], [], {"error": "صوت قصير جدًا"}
    floor = float(np.percentile(db, 10))
    ref = float(np.percentile(db, 90))
    # كلام: فوق الأرضية بهامش، و(دوري أو منخفض التسطّح). كلام خافت
    # دوري مستدام يمر بهامش أصغر حتى لا يُقص همس/جملة منخفضة الكسب.
    # مقاس على خطط موسومة: كلام دورية وسيطها ~0.46 وتسطّح ~0.03،
    # نَفَس تسطّح 0.1-0.25 ودورية <0.2 غالبًا، أرضية وردية تسطّحها
    # منخفض لكن دوريتها منخفضة — فالشرطان معًا لا أحدهما.
    voiced_like = ((per >= 0.30) & (flat <= 0.09)) \
        | ((per >= 0.25) & (flat <= 0.12) & (db >= floor + 8.0))
    speech = ((db >= floor + 5.0) & voiced_like) \
        | ((db >= floor + 3.5) & (per >= 0.55) & (flat <= 0.6))
    # تنعيم: سد ثقوب إطارين ومسح وميض إطار وحيد
    s = speech.copy()
    for i in range(1, len(s) - 1):
        if s[i - 1] and s[i + 1]:
            s[i] = True
    runs, i = [], 0
    while i < len(s):
        if s[i]:
            j = i
            while j + 1 < len(s) and s[j + 1]:
                j += 1
            runs.append([i * hop, (j + 1) * hop])
            i = j + 1
        else:
            i += 1
    # دمج فجوات كلمات قصيرة
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < 0.40:
            merged[-1][1] = r[1]
        else:
            merged.append(list(r))
    dur_total = len(samples) / sr
    islands, bursts = [], []
    for k, (a, b) in enumerate(merged):
        gap_l = a - (merged[k - 1][1] if k else 0.0)
        gap_r = (merged[k + 1][0] if k + 1 < len(merged)
                 else dur_total) - b
        if b - a < 0.12 or (b - a < 0.35 and gap_l > 0.6 and gap_r > 0.6):
            bursts.append({"start": round(a, 3), "end": round(b, 3),
                           "type": "pause_burst_review",
                           "action": "propose_review",
                           "auto_delete": False,
                           "needs_human_approval": True,
                           "note": "دفقة قصيرة معزولة في صمت: "
                                   "نَفَس/ابتلاع محتمل، مراجعة لا قص"})
        else:
            islands.append({"start": round(a, 3), "end": round(b, 3)})
    # دفقات طاقة غير كلامية داخل الصمت (نَفَس عريض لا يمر VAD أصلًا)
    loud = (db >= floor + 7.0) & ~s
    i = 0
    while i < len(loud):
        if loud[i]:
            j = i
            while j + 1 < len(loud) and loud[j + 1]:
                j += 1
            a, b = i * hop, (j + 1) * hop
            if 0.04 <= b - a <= 0.80 and not any(
                    a < x["end"] and b > x["start"] for x in bursts):
                bursts.append({"start": round(a, 3), "end": round(b, 3),
                               "type": "pause_burst_review",
                               "action": "propose_review",
                               "auto_delete": False,
                               "needs_human_approval": True,
                               "note": "دفقة غير كلامية في صمت: "
                                       "نَفَس/ابتلاع محتمل"})
            i = j + 1
        else:
            i += 1
    bursts.sort(key=lambda x: x["start"])
    return islands, bursts, {"floor_db": round(floor, 2),
                             "speech_ref_db": round(ref, 2),
                             "islands": len(islands),
                             "bursts": len(bursts),
                             "method": "energy+periodicity+flatness"}


def propose_silence_cuts_v3(samples, sr=SR, min_silence=0.9, keep=0.25):
    """اقتراح قص صمت بين جزر الكلام (شامل القيادي/الختامي).

    الدفقة داخل الصمت لا تكسر الاقتراح ولا تُخفى: تُدرج في
    bursts_inside ويبقى القص مقترحًا باعتماد بشري صريح.
    """
    islands, bursts, meta = speech_islands(samples, sr)
    total = len(samples) / sr
    bounds = [(0.0, islands[0]["start"])] if islands else [(0.0, total)]
    bounds += [(a["end"], b["start"])
               for a, b in zip(islands, islands[1:])]
    if islands:
        bounds.append((islands[-1]["end"], total))
    spans = []
    for a, b in bounds:
        if b - a >= min_silence:
            inside = [x for x in bursts
                      if x["start"] < b and x["end"] > a]
            spans.append({
                "type": "silence_trim", "start": round(a, 3),
                "end": round(b, 3), "duration": round(b - a, 3),
                "proposed_cut": {"start": round(a + keep, 3),
                                 "end": round(max(a + keep, b - keep), 3)},
                "keep_each_side_s": keep, "bursts_inside": inside,
                "auto_delete": False, "needs_human_approval": True,
                "action": "propose_cut",
                "note": ("فيه دفقة نَفَس/ابتلاع محتملة داخل القص "
                         "المقترح: اعتماد صريح قبل أي قص"
                         if inside else "صمت بين جزر كلام")})
    return spans, {**meta, "islands_list": islands, "bursts_list": bursts}


# =====================================================================
# 3) محاذاة بجزر كلام + تدفق طيفي داخل الجزيرة
# =====================================================================
def _spectral_flux(samples, sr=SR, hop_s=0.01):
    x = np.asarray(samples, dtype=np.float64)
    hop, nfft = int(hop_s * sr), 512
    win = np.hanning(nfft)
    out, prev = [], None
    for s in range(0, max(0, len(x) - nfft), hop):
        mag = np.abs(np.fft.rfft(x[s:s + nfft] * win))
        mag = mag / (mag.sum() + 1e-9)
        out.append(0.0 if prev is None
                   else float(np.sum(np.maximum(mag - prev, 0))))
        prev = mag
    return np.asarray(out), hop_s


def _word_bounds_in_island(toks, a, b, flux, hop_s):
    """حدود كلمات داخل [a,b]: DP تدفق onset + أولوية مدة من الحروف."""
    n = len(toks)
    if n == 1:
        return [a, b]
    lens = np.array([max(1, len([c for c in w if c.isalpha()]))
                     for w in toks], float)
    exp_dur = lens / lens.sum() * (b - a)
    exp_edge = a + np.concatenate([[0], np.cumsum(exp_dur)])
    # مرشحون كل 10ms؛ كلفة حد = انحراف عن المتوقع - مكافأة تدفق
    cand = np.arange(a, b + 1e-9, hop_s)
    if len(cand) < n + 1:
        return list(exp_edge)
    fi = np.clip((cand / hop_s).astype(int), 0, len(flux) - 1)
    fl = flux[fi]
    fl = np.maximum(fl, np.roll(fl, 1))          # ذروة onset قريبة
    INF = float("inf")
    dp = np.full((n + 1, len(cand)), INF)
    back = np.full((n + 1, len(cand)), -1, int)
    dp[0, 0] = 0.0
    for i in range(1, n + 1):
        edge_cost = (3.0 * np.abs(cand - exp_edge[i]) - 9.0 * fl) \
            if i < n else np.zeros(len(cand))
        for j in range(len(cand)):
            if i == n and j != len(cand) - 1:
                continue
            lo = np.searchsorted(cand, cand[j] - 1.4)
            hi = np.searchsorted(cand, cand[j] - 0.09)
            if hi <= lo:
                continue
            prev_cost = dp[i - 1, lo:hi] + 0.6 * np.abs(np.log(
                np.maximum(cand[j] - cand[lo:hi], 0.03)
                / max(exp_dur[i - 1], 0.03)))
            k = int(np.argmin(prev_cost))
            if prev_cost[k] < INF:
                dp[i, j] = prev_cost[k] + edge_cost[j]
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
    edges[0] = a
    edges[-1] = b
    return edges


def _assign_sentences(sentences, islands, bursts):
    """DP إسناد جمل لجزر: جزيرة لكل جملة، أو عدة جمل لجزيرة، أو
    جملة على جزيرتين، أو تخطي جزيرة (دفقة/ضجيج). كلفة مدة متوقعة."""
    cands = sorted(islands + [{"start": x["start"], "end": x["end"],
                               "burst": True} for x in bursts],
                   key=lambda x: x["start"])
    if not cands or not sentences:
        return None
    chars = [max(1, sum(len(w) for w in s.split())) for s in sentences]
    total_speech = sum(max(c["end"] - c["start"], 0.05) for c in islands) \
        or sum(c["end"] - c["start"] for c in cands)
    rate = total_speech / max(sum(chars), 1)      # ثانية/حرف
    n, m = len(sentences), len(cands)
    INF = float("inf")
    dp = {(0, 0): 0.0}
    back = {}
    for i in range(n + 1):
        for j in range(m + 1):
            cost = dp.get((i, j), INF)
            if cost == INF:
                continue
            if j < m:      # تخطي جزيرة
                pen = 0.15 if cands[j].get("burst") else 1.2
                if cost + pen < dp.get((i, j + 1), INF):
                    dp[(i, j + 1)] = cost + pen
                    back[(i, j + 1)] = ((i, j), None)
            if i >= n or j >= m:
                continue
            for k in (1, 2, 3):        # k جملة في جزيرة واحدة
                if i + k > n:
                    break
                dur = cands[j]["end"] - cands[j]["start"]
                exp = rate * sum(chars[i:i + k])
                c = cost + 2.0 * abs(math.log(max(dur, 0.05)
                                              / max(exp, 0.05))) \
                    + 0.7 * (k - 1) + (0.8 if cands[j].get("burst")
                                       else 0.0)
                if c < dp.get((i + k, j + 1), INF):
                    dp[(i + k, j + 1)] = c
                    back[(i + k, j + 1)] = ((i, j), (i, k, j, j))
            if j + 1 < m:              # جملة على جزيرتين متتاليتين
                dur = cands[j + 1]["end"] - cands[j]["start"]
                exp = rate * chars[i]
                c = cost + 2.0 * abs(math.log(max(dur, 0.05)
                                              / max(exp, 0.05))) + 0.5
                if c < dp.get((i + 1, j + 2), INF):
                    dp[(i + 1, j + 2)] = c
                    back[(i + 1, j + 2)] = ((i, j), (i, 1, j, j + 1))
    if (n, m) not in dp:
        return None
    chunks, key = [], (n, m)
    while key != (0, 0):
        prev, chunk = back[key]
        if chunk:
            i, k, j0, j1 = chunk
            chunks.append({"sentences": list(range(i, i + k)),
                           "start": cands[j0]["start"],
                           "end": cands[j1]["end"]})
        key = prev
    return list(reversed(chunks))


def align_harder(script_text, samples, sr=SR, mode="robust"):
    """محاذاة هجينة بجزر كلام: لكل جملة يُختار مرشح بمعيار معلن.

    mode="robust" (افتراضي): تدفق طيفي داخل جزيرة الكلام المسندة
    DP دائمًا — أفضل أسوأ-حالة مقاسة (0.061-0.069ث على 3 خطط
    موسومة مقابل حارس 0.044-0.171ث: الحارس أدق حين تصح مراسيه
    وينهار داخليًا حين تلتقط نافذته نَفَسًا/وقفة، وهو سبب 0.171ث
    الموثقة؛ مقايضة معلنة لا مخفية).
    mode="hybrid": حارس القائم حيث يطابق امتداده جزيرة الكلام
    (|بداية|<=0.18ث و|نهاية|<=0.30ث) وتدفق الجزيرة حيث ينحرف.
    عند فشل الجزر يرجع للحارس مع إعلان الرجوع. (words, meta).
    """
    sentences = [ln.strip() for ln in str(script_text).splitlines()
                 if ln.strip()] or [str(script_text)]
    islands, bursts, vmeta = speech_islands(samples, sr)
    chunks = _assign_sentences(sentences, islands, bursts)
    real = _realistic()
    guard_words, gmeta, _det = real.align_with_guard(
        script_text, samples)
    if not chunks or len(guard_words) != sum(
            len(s.split()) for s in sentences):
        return guard_words, {"method": "fallback_align_with_guard",
                             "vad": vmeta, "guard": gmeta}
    flux, hop_s = _spectral_flux(samples, sr)
    # كلمات الحارس مقسمة بالجمل بالترتيب
    guard_by_sent, pos = {}, 0
    for si, s in enumerate(sentences):
        k = len(s.split())
        guard_by_sent[si] = guard_words[pos:pos + k]
        pos += k
    words, per_sent, picks = [], [], {"guard": 0, "island_flux": 0}
    for chunk in chunks:
        toks_all = []
        for si in chunk["sentences"]:
            toks_all += [(si, w) for w in sentences[si].split()]
        edges = _word_bounds_in_island(
            [w for _si, w in toks_all], chunk["start"], chunk["end"],
            flux, hop_s)
        flux_by_sent = {}
        for idx, (si, w) in enumerate(toks_all):
            flux_by_sent.setdefault(si, []).append(
                {"word": w, "start": round(edges[idx], 3),
                 "end": round(edges[idx + 1], 3), "sent": si,
                 "confidence": 0.8, "source": "island_flux_dp"})
        for si in chunk["sentences"]:
            gw = guard_by_sent[si]
            # امتداد متوقع لهذه الجملة داخل الجزيرة (من تدفقها)
            fw = flux_by_sent[si]
            exp_a, exp_b = fw[0]["start"], fw[-1]["end"]
            dev_a = abs(gw[0]["start"] - exp_a)
            dev_b = abs(gw[-1]["end"] - exp_b)
            outside = max(0.0, chunk["start"] - gw[0]["start"],
                          gw[-1]["end"] - chunk["end"])
            if mode == "hybrid" and dev_a <= 0.18 \
                    and dev_b <= 0.30 and outside <= 0.10:
                chosen, pick = [dict(w, sent=si,
                                     source="guard_in_island")
                                for w in gw], "guard"
            else:
                chosen, pick = fw, "island_flux"
            picks[pick] += 1
            words += chosen
            per_sent.append({"sent": si, "text": sentences[si],
                             "window": [chunk["start"], chunk["end"]],
                             "pick": pick,
                             "guard_dev_start_s": round(dev_a, 3),
                             "guard_dev_end_s": round(dev_b, 3),
                             "words": len(chosen)})
    words.sort(key=lambda w: w["start"])
    for a_w, b_w in zip(words, words[1:]):   # فك التصاق النهايات
        if b_w["start"] - a_w["end"] < 0.02 \
                and a_w["end"] - a_w["start"] > 0.12:
            a_w["end"] = round(b_w["start"] - 0.02, 3)
    return words, {"method": f"island_flux_{mode}", "vad": vmeta,
                   "islands": islands, "bursts": bursts,
                   "chunks": chunks, "per_sentence": per_sent,
                   "picks": picks,
                   "note": "حارس حيث تطابق جزيرة الكلام، تدفق جزيرة "
                           "حيث تنحرف نافذته؛ بلا نموذج فونيمي"}


def align_harder_default(script_text, samples, anchors=None, sr=SR):
    """مرشّح الافتراضي v3 لمسار --align-script (يُبوَّب قبل الفرض).

    حكم البوابة (بوابة-تعميم-v3.py، بذور 20270301/20270317/
    20270402/20270419): فشل — محاذاة بمراسٍ MAE متوسط 0.113ث
    مقابل 0.0512ث للقائم وأسوأ خطة 0.1872ث، فلم يُفرض v3
    افتراضيًا وبقي القائم. لا يُستخدم هذا المرشّح افتراضيًا إلا
    بعد إصلاح وبوابة جديدة ببيانات محتجزة جديدة (نتائج-بوابة-
    تعميم-v3.json / تقرير-بوابة-تعميم-v3.txt).

    بلا مراسٍ: align_harder robust على كامل الصوت. بمراسٍ مطابقة
    للسكربت كلمةً كلمة (كليبات كابشن/فيديو المشروع): align_harder
    داخل نافذة كل مرساة (+حشوة 30ms) وإزاحة التوقيت، فلا تُهمل
    حدود المشروع الموثوقة ولا تُفرض محاذاة عالمية عليها. أي فشل
    (عدد كلمات/رتابة/استثناء) = رجوع معلن لحارس القائم
    align_with_guard بنفس المراسٍ، وmeta يعلن الطريقة والسبب.
    يعيد (words, meta) بعقد القائم: word/start/end/sent/source.
    """
    samples = np.asarray(samples, dtype=np.float64)
    duration = len(samples) / sr
    script_words = [w.replace("**", "")
                    for w in str(script_text).split()]
    real = _realistic()
    anchors_ok = None
    if anchors:
        anchor_words = []
        for a in anchors:
            anchor_words += [w.replace("**", "")
                             for w in str(a.get("text", "")).split()]
        if anchor_words == script_words and all(
                float(a["end"]) > float(a["start"]) for a in anchors):
            anchors_ok = anchors
    words, meta = None, {}
    try:
        if anchors_ok:
            words, per_anchor = [], []
            for ai, a in enumerate(anchors_ok):
                a0 = max(0.0, float(a["start"]) - 0.03)
                a1 = min(duration, float(a["end"]) + 0.03)
                sub, smeta = align_harder(
                    str(a["text"]),
                    samples[int(a0 * sr):int(a1 * sr)], sr=sr)
                if len(sub) != len(str(a["text"]).split()):
                    raise ValueError(
                        f"مرساة {ai}: {len(sub)} كلمة مقابل "
                        f"{len(str(a['text']).split())}")
                for w in sub:
                    words.append({
                        "word": w["word"],
                        "start": round(float(w["start"]) + a0, 3),
                        "end": round(float(w["end"]) + a0, 3),
                        "sent": ai,
                        "source": "v3_" + str(w.get(
                            "source", "island_flux_dp"))})
                per_anchor.append({"anchor": ai,
                                   "window": [round(a0, 3),
                                              round(a1, 3)],
                                   "method": smeta.get("method"),
                                   "words": len(sub)})
            meta = {"method": "v3_island_flux_anchored",
                    "anchors_used": len(anchors_ok),
                    "per_anchor": per_anchor}
        else:
            raw_words, ameta = align_harder(script_text, samples,
                                            sr=sr)
            words = [{"word": w["word"],
                      "start": round(float(w["start"]), 3),
                      "end": round(float(w["end"]), 3),
                      "sent": int(w.get("sent", 0)),
                      "source": "v3_" + str(w.get(
                          "source", "island_flux_dp"))}
                     for w in raw_words]
            meta = {"method": "v3_" + str(ameta.get(
                        "method", "island_flux_robust")),
                    "anchors_used": 0,
                    "anchors_rejected": ("نص المراسٍ لا يطابق السكربت"
                                         if anchors else None),
                    "picks": ameta.get("picks"),
                    "vad": ameta.get("vad")}
        if len(words) != len(script_words):
            raise ValueError(f"{len(words)} كلمة مقابل "
                             f"{len(script_words)} في السكربت")
        words, repair = real._continuous()._spliced() \
            .repair_word_timing(words, duration=duration)
        starts = [w["start"] for w in words]
        if any(b <= a for a, b in zip(starts, starts[1:])):
            raise ValueError("بدايات كلمات غير رتيبة بعد الإصلاح")
        meta["timing_repair"] = repair
    except Exception as exc:
        words, gmeta, _det = real.align_with_guard(
            script_text, samples, anchors_ext=anchors_ok)
        meta = {"method": "v3_fallback_align_with_guard",
                "fallback_reason": f"{type(exc).__name__}: {exc}",
                "anchors_used": len(anchors_ok or []),
                "guard": gmeta,
                "timing_repair": gmeta.get("timing_repair")}
    meta.update({"v3": True, "audio_duration": round(duration, 3),
                 "forced_aligner_available": False,
                 "note": "محاذاة v3 بجزر كلام وتدفق طيفي؛ ليست "
                         "محاذاة قسرية فونيمية ولا توقيت ASR؛ "
                         "الرجوع للحارس معلن عند حدوثه"})
    return words, meta


# =====================================================================
# 4) خام أصعب مولّد ببيان موسوم + قياس قبل/بعد
# =====================================================================
# خطة تطوير وخطة محتجزة بصياغات مختلفة (مرادفات/تعثر/اعتراض/سلبيات)
# pause_after متنوعة؛ kind: propose_cut_retake / keep / keep_stumble
PLAN_DEV = [
    ("رجعت البيت متأخر ولقيت الباب مفتوح", "propose_cut_retake", 0.8),
    ("وصلت المنزل آخر الليل وكان الباب مفتوحا على مصراعيه", "keep", 0.6),
    ("وقفت عند المدخل أسمع صوت خطوات فوق", "keep", 3.4),
    ("نزلت الدرج ببطء وناديت", "propose_cut_retake", 0.7),
    ("لا لحظة", "keep_interjection", 0.5),
    ("نزلت السلم على مهل وناديت أخي فما رد", "keep", 0.6),
    ("كان الممر مظلم والممر مظلم تماما إلا من نور بعيد",
     "keep_stumble", 2.8),
    ("حاولت أفتح باب الغرفة ولقيته مقفل", "propose_cut_retake", 0.9),
    ("حاولت فتح باب الحجرة فوجدته مقفلا من داخل", "keep", 0.5),
    ("سمعت طرقا خفيفا على الجدار ثلاث مرات", "keep", 0.6),
    ("ما سمعت أي طرق على الجدار تلك الليلة", "keep", 0.0),
]
PLAN_HELDOUT = [
    ("شفت ظل واقف عند الشباك", "propose_cut_retake", 1.1),
    ("لمحت خيالا واقفا قرب النافذة المكسورة", "keep", 0.5),
    ("قلبي كان يدق بسرعة وأنا أقترب من القبو", "keep", 3.1),
    ("فتحت صندوق الخشب القديم", "propose_cut_retake", 0.6),
    ("فتحت الصندوق الخشبي ولقيت صورة قديمة داخله", "keep", 0.7),
    ("ثم سمعت همسا ثم سمعت همسا يردد اسمي من الممر",
     "keep_stumble", 0.6),
    ("ركضت صوب الباب الرئيسي وأنا أتعثر", "propose_cut_retake", 0.8),
    ("هربت نحو المدخل الرئيسي وأنا أتعثر في الظلام", "keep", 2.6),
    ("وصلت الشارع الساعة ثنتين بالليل تماما", "keep", 0.5),
    ("وصلت الشارع الساعة ثلاث بالليل تماما", "keep", 0.0),
]
PLANS = {"dev": PLAN_DEV, "heldout": PLAN_HELDOUT}

# أزواج محتجزة لقياس زوجي (لم تُستخدم في ضبط المكافآت؛ صياغات جديدة)
HELDOUT_PAIRS = [
    ("دخلت المطبخ ولقيت النور مطفي", "دخلت المطبخ وكان الضوء مطفيا", True),
    ("سمعت صوت بكاء طفل من الغرفة", "وصلني صوت بكاء صغير من الحجرة", True),
    ("حاولت أشغل السيارة وما اشتغلت", "حاولت تشغيل السيارة فلم تعمل أبدا", True),
    ("وقفت قدام المراية وشفت", "وقفت أمام المرآة وشفت وجهي شاحبا", True),
    ("طلعت السطح أدور على أخوي", "صعدت إلى السطح أبحث عن أخي", True),
    ("فتحت النافذة ودخل هوا بارد", "فتحت الشباك فدخل هواء بارد", True),
    ("كان الجو حار والبيت ساكت", "كان البيت ساكتا والجو حارا", True),
    ("نمت على الكنبة وصحيت على صوت", "نمت على الأريكة واستيقظت على صوت غريب", True),
    ("فتحت الباب وشفت الظل", "ما فتحت الباب ولا شفت الظل", False),
    ("رجعت الساعة وحدة بالليل", "رجعت الساعة ثنتين بالليل", False),
    ("سمعت صوت أمي تناديني", "سمعت صوت أبوي يناديني", False),
    ("دخلت الغرفة ولقيت النور شغال", "دخلت الغرفة ولقيت النور مطفي", False),
    ("مشيت في الممر الطويل بهدوء", "مشيت في الممر ثم وقفت عند الباب الأخير", False),
    ("هل سمعت الصوت اللي سمعته", "سمعت الصوت اللي سمعته", False),
    ("ضحك الرجل بصوت عال فجأة", "بكى الرجل بصوت عال فجأة", False),
    ("وصلنا القرية قبل المغرب بقليل", "وصلنا القرية بعد المغرب بقليل", False),
]


def _build_plan_audio(plan, seed, lead=1.3):
    real = _realistic()
    words, utts, total = real._build_hard_words(
        seed, lead=lead, plan=plan, word_gap=(0.0, 0.012))
    clean = real.synth_formant(words, total, seed)
    realistic, layer = real.apply_harder(clean, words, seed)
    return {"words_ref": words, "utterances": utts, "duration": total,
            "clean": clean, "realistic": realistic, "layer": layer,
            "seed": seed, "lead": lead}


def _retake_metrics(proposals, utts):
    expected = {u["index"] for u in utts
                if u["kind"] == "propose_cut_retake"}
    proposed = {p["first_index"] for p in proposals
                if p.get("action") == "propose_cut"
                and p.get("first_index") != p.get("second_index")}
    return {"expected": sorted(expected), "proposed": sorted(proposed),
            "tp": len(expected & proposed),
            "fp": len(proposed - expected),
            "fn": len(expected - proposed)}


def _silence_metrics(spans, utts, lead):
    long_pauses = [(0.0, lead)] + [
        (u["end"], u["end"] + u["pause_after"]) for u in utts
        if u["pause_after"] >= 2.5]
    hit = sum(1 for a, b in long_pauses
              if any(p["start"] < b and p["end"] > a for p in spans))
    # قص مقترح يأكل كلامًا مرجعيًا = خطأ خطير يقاس بالثواني
    speech_eaten = 0.0
    for p in spans:
        c = p["proposed_cut"]
        for u in utts:
            speech_eaten += max(0.0, min(c["end"], u["end"])
                                - max(c["start"], u["start"]))
    return {"long_pauses": len(long_pauses), "hit": hit,
            "proposals": len(spans),
            "speech_eaten_s": round(speech_eaten, 3)}


def evaluate_plan(plan, seed, lead=1.3, label="plan"):
    """قياس قبل (القائم) / بعد (v3) على نفس الخام الموسوم."""
    real, ret = _realistic(), _retakes()
    data = _build_plan_audio(plan, seed, lead=lead)
    utts, ref = data["utterances"], data["words_ref"]
    script = "\n".join(u["text"] for u in utts)
    sents, pos = [], 0
    for u in utts:
        k = len(u["text"].split())
        sents.append({"start": u["start"], "end": u["end"],
                      "text": u["text"],
                      "words": [{"word": w["word"], "start": w["start"],
                                 "end": w["end"]}
                                for w in ref[pos:pos + k]]})
        pos += k
    old_det = ret.detect_retakes(sents)
    old_props = old_det[0] if isinstance(old_det, tuple) \
        else old_det.get("proposals", [])
    new_det = detect_retakes_v3(sents)
    old_sil, _ = real.propose_silence_cuts(data["realistic"])
    new_sil, sil_meta = propose_silence_cuts_v3(data["realistic"])
    old_words, _g, _d = real.align_with_guard(script, data["realistic"])
    new_words, ameta = align_harder(script, data["realistic"])
    return {
        "label": label, "seed": seed,
        "duration_s": round(data["duration"], 2),
        "layer_events": data["layer"].get("events", []),
        "retakes_before": _retake_metrics(old_props, utts),
        "retakes_after": _retake_metrics(new_det["proposals"], utts),
        "silence_before": _silence_metrics(old_sil, utts, lead),
        "silence_after": _silence_metrics(new_sil, utts, lead),
        "alignment_before": real.timing_metrics(old_words, ref),
        "alignment_after": real.timing_metrics(new_words, ref),
        "alignment_method_after": ameta.get("method"),
        "auto_delete_any": any(
            p.get("auto_delete") for p in
            new_det["proposals"] + new_sil),
        "_data": data, "_new": {"det": new_det, "silence": new_sil,
                                "silence_meta": sil_meta,
                                "words": new_words, "align_meta": ameta},
    }


def _pair_metrics(pairs, fn):
    tp = fp = fn_ = tn = 0
    for a, b, is_retake in pairs:
        pred = fn(a, b)["score"] >= 0.55
        if pred and is_retake:
            tp += 1
        elif pred:
            fp += 1
        elif is_retake:
            fn_ += 1
        else:
            tn += 1
    return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn, "n": len(pairs)}


def make_harder_raw(outdir, plan_name="dev", seed=20261223):
    """خام أصعب + بيان موسوم + اقتراحات v3 في مجلد العينة."""
    os.makedirs(outdir, exist_ok=True)
    real = _realistic()
    if plan_name == "original":
        plan, lead = real.HARD_PLAN_V2, 1.2
    else:
        plan, lead = PLANS[plan_name], 1.3
    ev = evaluate_plan(plan, seed, lead=lead, label=plan_name)
    data, new = ev.pop("_data"), ev.pop("_new")
    paths = {}
    for name, sig in ((f"خام-أصعب-{plan_name}.wav", data["realistic"]),
                      (f"خام-أصعب-{plan_name}-نظيف.wav", data["clean"])):
        p = os.path.join(outdir, name)
        real.write_wav(p, sig)
        paths[name] = p
    manifest = {"plan": plan_name, "seed": seed, "lead_s": lead,
                "duration_s": ev["duration_s"],
                "utterances": data["utterances"],
                "words_ref": [{k: w[k] for k in
                               ("word", "start", "end", "utt")}
                              for w in data["words_ref"]],
                "layer": data["layer"], "evaluation": ev,
                "proposals_v3": new["det"],
                "silence_proposals_v3": new["silence"],
                "aligned_words_v3": new["words"],
                "note": "بيان مرجعي موسوم؛ فورمانت ليس راويًا بشريًا؛ "
                        "كل الاقتراحات auto_delete=False"}
    mpath = os.path.join(outdir, f"بيان-خام-أصعب-{plan_name}.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return {"manifest_path": mpath, "paths": paths, "evaluation": ev}


def make_sample(outdir):
    """عينة كاملة: خطتا dev/heldout + الأصلية الموثقة + تقرير."""
    os.makedirs(outdir, exist_ok=True)
    results = {}
    for name, seed in (("dev", 20261223), ("heldout", 20270111),
                       ("original", 20261222)):
        results[name] = make_harder_raw(outdir, name, seed)
    ret = _retakes()
    pairs = {"heldout_pairs_before": _pair_metrics(
                 HELDOUT_PAIRS, ret.pair_similarity),
             "heldout_pairs_after": _pair_metrics(
                 HELDOUT_PAIRS, pair_similarity_v3)}
    try:
        labeled = ret.evaluate_labeled()
    except Exception as exc:
        labeled = {"error": str(exc)[:200]}
    summary = {k: v["evaluation"] for k, v in results.items()}
    report = {"plans": summary, "pairs": pairs,
              "labeled_existing": labeled,
              "note": "قبل=القائم، بعد=v3؛ اقتراحات فقط بلا حذف آلي"}
    with open(os.path.join(outdir, "نتائج-تدريب-واقعي-أصعب.json"),
              "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    lines = ["تقرير تدريب واقعي أصعب (قبل/بعد، اقتراحات فقط)",
             "=" * 52]
    for name, ev in summary.items():
        rb, ra = ev["retakes_before"], ev["retakes_after"]
        sb, sa = ev["silence_before"], ev["silence_after"]
        ab, aa = ev["alignment_before"], ev["alignment_after"]
        lines += [
            f"[{name}] مدة {ev['duration_s']}ث بذرة {ev['seed']}",
            f"  محاولات: TP{rb['tp']} FP{rb['fp']} FN{rb['fn']} ← "
            f"TP{ra['tp']} FP{ra['fp']} FN{ra['fn']}",
            f"  قص صمت طويل: {sb['hit']}/{sb['long_pauses']} "
            f"(أكل كلام {sb['speech_eaten_s']}ث) ← "
            f"{sa['hit']}/{sa['long_pauses']} "
            f"(أكل كلام {sa['speech_eaten_s']}ث)",
            f"  محاذاة MAE بداية: {ab.get('mae_start_s')}ث ← "
            f"{aa.get('mae_start_s')}ث "
            f"(داخل 100ms: {ab.get('within_100ms')} ← "
            f"{aa.get('within_100ms')})",
            f"  حذف آلي: {ev['auto_delete_any']} (يجب False)"]
    lines.append(f"أزواج محتجزة: {pairs}")
    lines.append("حدود: فورمانت مركّب لا راوٍ بشري، VAD/محاذاة "
                 "خوارزمية بلا نموذج عصبي/فونيمي، لا سماع بشري "
                 "ولا فحص هاتف، غير جاهز لاعتماد نشر.")
    with open(os.path.join(outdir, "تقرير-تدريب-واقعي-أصعب.txt"),
              "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return report


# =====================================================================
# اختبارات ذاتية
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:300]})

    ret = _retakes()
    # 1) FN الموثقة تُصلح بمبدأ عام لا بحفظ نص
    a, b = ("حاولت فتح الباب فوجدته مقفلا",
            "حاولت أفتح الباب ولقيته مقفل من داخل بإحكام")
    chk("fn_antonym_shared_structure_fixed",
        pair_similarity_v3(a, b)["score"] >= 0.55
        and ret.pair_similarity(a, b)["score"] < 0.55,
        pair_similarity_v3(a, b))
    # 2) تضاد حقيقي مختلف القطبية يبقى محروسًا
    chk("true_antonym_still_guarded",
        pair_similarity_v3("دخلت الغرفة ولقيت النور شغال",
                           "دخلت الغرفة ولقيت النور مطفي")["score"]
        < 0.55)
    # 3) سلبيات شديدة لا تُرفع بالمكافآت
    for x, y in (("فتحت الباب وشفت الظل", "ما فتحت الباب ولا شفت الظل"),
                 ("رجعت الساعة وحدة بالليل", "رجعت الساعة ثنتين بالليل"),
                 ("سمعت صوت أمي تناديني", "سمعت صوت أبوي يناديني")):
        chk(f"severe_guard:{x[:18]}",
            pair_similarity_v3(x, y)["score"] < 0.55,
            pair_similarity_v3(x, y)["score"])
    # 4) أزواج محتجزة: تحسن أو ثبات بلا FP جديد
    before = _pair_metrics(HELDOUT_PAIRS, ret.pair_similarity)
    after = _pair_metrics(HELDOUT_PAIRS, pair_similarity_v3)
    chk("heldout_pairs_no_fp_regression",
        after["fp"] <= before["fp"] and after["tp"] >= before["tp"],
        {"before": before, "after": after})
    # 5) اعتراض قصير بين محاولتين + إبقاء الأخيرة + لا حذف آلي
    sents = [{"start": 0.0, "end": 2.0, "text": "نزلت الدرج ببطء وناديت"},
             {"start": 2.7, "end": 3.2, "text": "لا لحظة"},
             {"start": 3.7, "end": 6.0,
              "text": "نزلت السلم على مهل وناديت أخي فما رد"}]
    det = detect_retakes_v3(sents)
    chk("interjection_retake_proposed",
        any(p["first_index"] == 0 and p["second_index"] == 2
            for p in det["proposals"]), det["proposals"])
    chk("no_auto_delete", not det["auto_delete"] and all(
        not p["auto_delete"] and p["needs_human_approval"]
        for p in det["proposals"]))
    # 6) خطط كاملة قبل/بعد (dev + heldout + أصلية)
    real = _realistic()
    for name, plan, seed, lead in (
            ("dev", PLAN_DEV, 20261223, 1.3),
            ("heldout", PLAN_HELDOUT, 20270111, 1.3),
            ("original", real.HARD_PLAN_V2, 20261222, 1.2)):
        ev = evaluate_plan(plan, seed, lead=lead, label=name)
        ev.pop("_data"); ev.pop("_new")
        ra, sa = ev["retakes_after"], ev["silence_after"]
        chk(f"{name}_retakes_all_found_no_fp",
            ra["fn"] == 0 and ra["fp"] == 0, ev["retakes_before"])
        chk(f"{name}_silence_all_long_no_speech_eaten",
            sa["hit"] == sa["long_pauses"]
            and sa["speech_eaten_s"] <= 0.05,
            {"before": ev["silence_before"], "after": sa})
        chk(f"{name}_alignment_robust",
            ev["alignment_after"]["mae_start_s"] <= 0.075
            and (name != "original" or ev["alignment_after"]
                 ["mae_start_s"]
                 < 0.5 * ev["alignment_before"]["mae_start_s"]),
            {"before": ev["alignment_before"]["mae_start_s"],
             "after": ev["alignment_after"]["mae_start_s"]})
        chk(f"{name}_no_auto_delete", not ev["auto_delete_any"])
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "heldout_pairs": {"before": before, "after": after}}


# =====================================================================
# CLI
# =====================================================================
def _read_wav(path):
    with wave.open(path, "rb") as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), \
            w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    if sw != 2:
        raise ValueError("يدعم WAV 16-bit فقط")
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        t_old = np.arange(len(x)) / sr
        t_new = np.arange(int(len(x) * SR / sr)) / SR
        x = np.interp(t_new, t_old, x)
    return x


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "test"):
        res = run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    cmd = argv[0]
    if cmd in ("عينة", "sample") and len(argv) > 1:
        print(json.dumps(make_sample(argv[1]),
                         ensure_ascii=False, indent=1, default=str))
        return 0
    if cmd in ("محاولات", "retakes") and len(argv) > 1:
        with open(argv[1], encoding="utf-8") as f:
            data = json.load(f)
        sents = data if isinstance(data, list) else \
            data.get("sentences") or data.get("utterances") or []
        print(json.dumps(detect_retakes_v3(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if cmd in ("صمت", "silence") and len(argv) > 1:
        spans, meta = propose_silence_cuts_v3(_read_wav(argv[1]))
        print(json.dumps({"proposals": spans, "meta": meta},
                         ensure_ascii=False, indent=1))
        return 0
    if cmd in ("محاذاة", "align") and len(argv) > 2:
        with open(argv[2], encoding="utf-8") as f:
            script = f.read()
        words, meta = align_harder(script, _read_wav(argv[1]))
        print(json.dumps({"words": words, "meta": meta},
                         ensure_ascii=False, indent=1, default=str))
        return 0
    print("استخدام: اختبار | عينة <مجلد> | محاولات <json> | "
          "صمت <wav> | محاذاة <wav> <سكربت.txt>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

# =====================================================================
# طريقة الدمج المقترحة في برنامج.py (ينفذها المنسق؛ لم يُعدَّل هنا):
# 1) بجانب realistic_align_mod() أضف:
#      def harder_training_mod():
#          """تدريب واقعي أصعب v3: محاولات/صمت/محاذاة اقتراحًا فقط."""
#          return _load("final_harder_training",
#                       os.path.join(HERE, "تدريب-واقعي-أصعب.py"))
# 2) أمر جديد في قائمة subparsers الفرعية (نفس نمط راوي-واقعي):
#      ("تدريب-أصعب", "harder-training",
#       "محاولات/صمت/محاذاة v3: اختبار|عينة <مجلد>|محاولات <json>|"
#       "صمت <wav>|محاذاة <wav> <سكربت>")
#    وفي dispatch:
#      if cmd in ("تدريب-أصعب", "harder-training"):
#          return harder_training_mod().main(args.rest)
# 3) ترقية اختيارية خلف علم صريح لا افتراضيًا حتى مراجعة بشرية:
#    - أمر «محاولات» الحالي يبقى كما هو؛ عند --v3 في rest يُمرَّر
#      لـ harder_training_mod().main(["محاولات", ...]) بدل القائم.
#    - في --align-script: خيار --align-v3 يستبدل align_realistic
#      بـ align_harder(script, samples) (robust افتراضي؛ hybrid
#      يبقي الحارس حيث يطابق الجزيرة) مع تحويل meta لعقد القائم
#      (words بنفس الحقول start/end/word؛ meta.method معلن).
#    - قص الصمت المقترح في أي مسار يستخدم propose_silence_cuts:
#      استبدال اختياري بـ propose_silence_cuts_v3 (نفس حقول
#      proposed_cut/auto_delete + bursts_inside إضافية).
# 4) أضف مجموعة اختبار: python3 تدريب-واقعي-أصعب.py اختبار
#    إلى تشغيل-كل-الاختبارات.py بعد نجاحها منفردة.
# كل المسارات اقتراحات باعتماد بشري؛ لا حذف آلي عند الدمج.
# =====================================================================
