#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الخامس.py — مرشّح خامس فوق
مرشح-hybrid-بعد-اللاحق.py. يصلح أخطاء بوابته المحتجزة
التي صارت مكشوفة (15/18: أزواج TP17/FP2/FN1/شديدة2،
خطط TP11/FP0/FN1) بمبادئ عامة فقط، لا بحفظ أزواجها:

الأخطاء المكشوفة وجذورها العامة:
1) FN «وصلت المسجد / وصلت الجامع» (0.50): مرادفا مكان
   العبادة اليومي (مسجد/جامع/مصلى) لم يُوحَّدا، فقرأهما
   حارس خانة المكان استبدالًا. المبدأ: كانن مرادفات
   أماكن يومية لهجية/فصيحة (مسجد=جامع=مصلى،
   مستشفى=مشفى، مقهى=كوفي، دكان=محل، سوق=بازار،
   حديقة=جنينة) قبل حارس الخانة؛ مؤسسة «جامعة» تبقى
   مفهومًا مستقلًا فلا يبتلعها كانن «جامع».
2) FP شديدة «سماعة سوداء / كاميرا قديمة» (0.7197):
   التجذير قصّ ك الجذرية من «كاميرا» العارية فصارت
   «امير» وفاتت خانة الشيء (مع «ال» تبقى «كامير»).
   المبدأ: استرجاع مفهوم الشيء من الكلمة الخام قبل
   التجذير العدواني لمعجم أشياء/أجهزة يومية تبدأ بكاف
   جذرية أو تُقصّ لواحقها (كاميرا، كمبيوتر، كابل،
   كتاب، كراسي، بطارية، لابتوب، كنيسة، بازار، كراس)،
   واستبدال الصيغة المشوّهة في موضعها؛ وتوسيع خانة
   الشيء بالأجهزة المسترجعة حتى يُسقَّف استبدالها
   الموضعي عند 0.50 كأي خانة.
3) FP شديدة «الكرسي قدام النافذة / ورا النافذة»
   (0.845): «قدام» مفهومها قدام (=أمام) لكن «ورا»
   تُجزَّع «ور» فلا تلتقي بخانة الاتجاه (ورا) ولا
   بزوج تضاد، وسقط حارس hybrid عند إعادة التقييم.
   المبدأ: كانن اتجاه لهجي (ورا/خلف/وراي/خلفي ← ورا،
   برا ← خارج) وتضاد اتجاه صريح على المفاهيم النهائية
   (قدام/ورا، يمين/يسار، يمين/شمال، فوق/تحت،
   داخل/خارج، قبل/بعد، أول/آخر، شمال/جنوب،
   شرق/غرب) يسقّف عند 0.50 متى اختلفت القطبية في
   إطار مشترك؛ والمرادف الاتجاهي نفسه يلتقي
   (ورا=خلف، قدام=أمام) فلا يُعاقَب.
4) FN خطة مخزن الأدوات: اعتراض «دقيقة بس أرتبها» لم
   يُعرف اعتراضًا (فعل تحضير ذاتي بضمير بعد علامة
   انتظار) فلم يُفحص زوج التخطي رغم درجته 0.853.
   المبدأ: اعتراض تحضير ذاتي = جملة قصيرة فيها علامة
   انتظار/وقت قصير (دقيقة/ثانية/لحظة/شوي/استنى/
   انتظر/اصبر/تمهل/خليني) وبقيتها «بس» أو فعل تحضير
   بصيغة المتكلم (أرتب/أجهز/أضبط/أعيد/أبدأ/أكمل/
   أخلص/أراجع/أسجل/أحضر/أثبت + ضمير أو مفعول واحد)
   بلا حدث قصصي؛ «ثانية أسمع الصوت» و«استنى عند
   الباب» ليسا اعتراضًا.

المحاذاة وقص الصمت: مكوّنا بعد اللاحق كما هما بوسم
جديد، وتفحصهما بوابة محتجزة جديدة تمامًا. كل النواتج
اقتراحات قص فقط: auto_delete=False واعتماد بشري، إبقاء
المحاولة الأخيرة، لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع. لا يُفرض افتراضيًا إلا إن نجح
بوابة-مرشح-hybrid-الخامس.py؛ الدمج للمنسق اختياريًا.
حدود: معجم مرادفات/أشياء يدوي بلا تضمين دلالي، كانن
«محل» قد يقرّب «محل» بمعنى مكان عام، فورمانت مركّب لا
راوٍ بشري، لا سماع بشري ولا فحص هاتف، غير جاهز لاعتماد
نشر.
واجهة: pair_similarity_fifth / detect_retakes_fifth /
align_fifth / propose_silence_fifth / concepts_fifth /
run_tests. CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_fifth", "detect_retakes_fifth",
           "align_fifth", "propose_silence_fifth",
           "concepts_fifth", "run_tests", "main"]

_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        path = os.path.join(HERE, filename)
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _after():
    return _load("fifth_after", "مرشح-hybrid-بعد-اللاحق.py")


# =====================================================================
# 1) كانن مرادفات أماكن/اتجاه + استرجاع أشياء من الكلمة الخام
# =====================================================================
_FIFTH_SYN = {
    # مكان عبادة: جامع/مصلى = مسجد (جامعة مؤسسة مستقلة)
    "جامع": "مسجد", "مصل": "مسجد",
    # أماكن يومية لهجية/فصيحة
    "مشف": "مستشفي", "كوف": "مقه", "محل": "دكان",
    "جنين": "حديق",
    # اتجاه لهجي: ورا المجزّعة ور تلتقي بورا/خلف
    "ور": "ورا", "بر": "خارج",
}

# كلمة خام (مطبّعة: بلا ال، ة=ه، أ/إ=ا) ← (مفهوم كانن،
# صيغ مشوّهة ينتجها التجذير وتُستبدل في موضعها)
_RAW_RECOVERY = {
    "كاميرا": ("كامير", ("امير",)),
    "كاميرات": ("كامير", ("امير",)),
    "كمبيوتر": ("كمبيوتر", ("مبيوتر",)),
    "كابل": ("كابل", ("ابل",)),
    "كتاب": ("كتاب", ("والد",)),
    "كراسي": ("كرس", ("راس", "كراس")),
    "بطاريه": ("بطار", ("طار",)),
    "لابتوب": ("لابتوب", ("توب",)),
    "كنيسه": ("كنيسه", ("نيس", "كنيس")),
    "بازار": ("سوق", ("ازار", "بازار")),
    "كراس": ("دفتر", ("راس", "كراس")),
    "جنينه": ("حديق", ("جنين",)),
    "محل": ("دكان", ("مكان",)),
    "مصلى": ("مسجد", ("مصل",)),
    "مشفى": ("مستشفي", ("مشف",)),
    "كوفي": ("مقه", ("كوف",)),
    "ميكروفون": ("ميكروف", ()),
    "مايك": ("مايك", ()),
    "راديو": ("راديو", ()),
    "مسجل": ("مسجل", ()),
    "نظاره": ("نظار", ()),
    "دفتر": ("دفتر", ()),
}


def _norm_token(tok):
    t = tok
    if t.startswith("ال") and len(t) > 3:
        t = t[2:]
    return (t.replace("ة", "ه").replace("أ", "ا")
             .replace("إ", "ا").replace("آ", "ا"))


def concepts_fifth(text):
    """مفاهيم بعد اللاحق + كانن الخامس + استرجاع خام."""
    aft = _after()
    out = [_FIFTH_SYN.get(c, c) for c in aft.concepts_after(text)]
    ret = aft._hybrid()._retakes()
    for tok in ret.tokens(text):
        hit = _RAW_RECOVERY.get(_norm_token(tok))
        if not hit:
            continue
        canon, mangled = hit
        if canon in out:
            continue
        for m in mangled:
            if m in out:
                out[out.index(m)] = canon
                break
        else:
            out.append(canon)
    return [_FIFTH_SYN.get(c, c) for c in out]


def _slot_classes_fifth():
    aft = _after()
    classes = {cls: {_FIFTH_SYN.get(m, m) for m in members}
               for cls, members in aft._slots_after().items()}
    classes["مكان"] |= {"مسجد", "كنيسه", "دكان", "مقه",
                        "مستشفي", "سوق", "حديق"}
    classes["شيء"] |= {
        "كامير", "كمبيوتر", "لابتوب", "كابل", "كتاب",
        "دفتر", "كرس", "بطار", "راديو", "مسجل", "مايك",
        "ميكروف", "نظار", "سماع", "جوال", "شاحن",
        "خزان", "سكين", "ملعق", "كوب", "قلم",
    }
    classes["اتجاه"] |= {"قدام", "ورا", "خارج", "دخول",
                         "يمين", "يسار", "شمال", "جنوب",
                         "شرق", "غرب", "فوق", "تحت"}
    for cls in list(classes):
        classes[cls] |= {m + "ه" for m in list(classes[cls])
                         if not m.endswith("ه") and len(m) >= 2}
    return classes


_SLOT_FIFTH = None


def _slots_fifth():
    global _SLOT_FIFTH
    if _SLOT_FIFTH is None:
        _SLOT_FIFTH = _slot_classes_fifth()
    return _SLOT_FIFTH


def _aligned_slot_fifth(la, lb, da, db):
    for cls, members in _slots_fifth().items():
        for x in da & members:
            for y in db & members:
                ix, iy = la.index(x), lb.index(y)
                if abs(ix - iy) <= 1 and iy < len(la):
                    return cls, x, y
    return None


_DIRECTION_ANTONYMS = (
    ("قدام", "ورا"), ("يمين", "يسار"), ("يمين", "شمال"),
    ("فوق", "تحت"), ("دخول", "خارج"), ("قبل", "بعد"),
    ("اول", "اخر"), ("شمال", "جنوب"), ("شرق", "غرب"),
)


def _direction_antonym(ca, cb):
    """قطبية اتجاه مختلفة بين الجملتين في المفاهيم النهائية."""
    for x, y in _DIRECTION_ANTONYMS:
        if (x in ca and y in cb and y not in ca
                and x not in cb) or (
                y in ca and x in cb and x not in ca
                and y not in cb):
            return x, y
    return None


# =====================================================================
# 2) تشابه الزوج الخامس
# =====================================================================
def pair_similarity_fifth(text_a, text_b):
    aft = _after()
    base = aft.pair_similarity_after(text_a, text_b)
    la, lb = concepts_fifth(text_a), concepts_fifth(text_b)
    ca, cb = set(la), set(lb)
    shared = ca & cb
    da, db = ca - cb, cb - ca
    contain = len(shared) / min(len(ca), len(cb)) if ca and cb else 0.0
    dice = 2 * len(shared) / (len(ca) + len(cb)) if (ca or cb) else 0.0
    concept_score = 0.6 * dice + 0.4 * contain
    incomplete = base.get("incomplete_first", False)
    slot = _aligned_slot_fifth(la, lb, da, db) \
        if da and db and contain >= 0.45 and len(shared) >= 2 \
        else None
    antonym = _direction_antonym(ca, cb) \
        if contain >= 0.45 and len(shared) >= 2 else None
    gender = [g for g in base.get("guards", [])
              if "مؤنث/مذكر" in g]
    cont_guards = [g for g in base.get("guards", [])
                   if g.startswith("تكملة")]
    severe, stale_notes, _h = aft._severe_after(
        text_a, text_b, ca, cb, slot_after=slot)
    score = base["score"]
    notes, guards = list(stale_notes), []
    if not severe and not slot and not antonym and not gender \
            and not cont_guards and len(da) <= 3 and len(db) <= 3 \
            and ca and cb:
        if concept_score >= 0.85:
            raised = min(1.0, concept_score - 0.08)
            if raised > score:
                score = raised
                notes.append(
                    "تطابق مفاهيم خامسة شبه تام بلا حارس باقٍ: "
                    f"dice={dice:.2f} contain={contain:.2f} "
                    "يتقدم على درجة طبقة أقدم")
        elif concept_score > score:
            raised = min(1.0, 0.5 * score + 0.5 * concept_score + 0.08)
            if raised > score:
                score = raised
                notes.append(
                    f"مفاهيم خامسة: dice={dice:.2f} "
                    f"contain={contain:.2f}")
    if incomplete and len(lb) > len(la) and la and not slot \
            and not antonym and not gender and not severe \
            and not cont_guards:
        head = lb[:len(la)]
        match = sum(1 for x, y in zip(la, head) if x == y) / len(la)
        if match >= 0.66 and len(shared) >= 2 and score < 0.62:
            score = 0.62
            notes.append(
                f"أولى مقطوعة وبادئة محاذاة {match:.2f} وثانية "
                "أكمل: محاولة مكتملة")
    ret = aft._hybrid()._retakes()
    v3 = aft._hybrid()._v3()
    restart = any(t in v3.RESTART_MARKERS
                  for t in ret.tokens(text_b)[:3])
    if slot and not incomplete and not restart:
        cls, x, y = slot
        score = min(score, 0.50)
        guards.append(
            f"استبدال خانة {cls} موضعي (مفاهيم خامسة): "
            f"{x} مقابل {y} — حدث مختلف رغم تشابه الإطار")
    if antonym and not incomplete and not restart:
        score = min(score, 0.50)
        guards.append(
            f"تضاد اتجاه في المفاهيم النهائية: "
            f"{antonym[0]} مقابل {antonym[1]} — موضع مختلف")
    for g in gender:
        score = min(score, 0.50)
        guards.append(g)
    for g in cont_guards:
        score = min(score, 0.50 if g.startswith("تكملة تسلسلية")
                    else 0.52)
        guards.append(g)
    if severe and score > 0.52:
        score = 0.52
        guards.append("سقف عقوبة شديدة باقية بعد إعادة التقييم")
    return {"score": round(score, 4), "score_after": base["score"],
            "score_later": base["score_later"],
            "score_hybrid": base["score_hybrid"],
            "dice_fifth": round(dice, 4),
            "containment_fifth": round(contain, 4),
            "concepts_a": la, "concepts_b": lb,
            "shared_concepts": sorted(shared),
            "diff_a": sorted(da), "diff_b": sorted(db),
            "incomplete_first": incomplete,
            "notes": notes, "guards": guards,
            "guards_after": base.get("guards", []),
            "severe_penalty": severe or bool(guards),
            "prefix_incomplete": base.get("prefix_incomplete", False),
            "auto_delete": False}


# =====================================================================
# 3) اعتراض تحضير ذاتي + كشف محاولات خامس
# =====================================================================
_WAIT_MARKERS = {
    "استنى", "استني", "انتظر", "انتظري", "اصبر", "اصبري",
    "تمهل", "ثانيه", "ثواني", "دقيقه", "دقايق", "لحظه",
    "لحظات", "شوي", "شويه", "خليني", "خلني",
}
_PREP_ROOTS = ("رتب", "جهز", "ضبط", "عيد", "بدا", "كمل",
               "خلص", "راجع", "سجل", "حضر", "ثبت", "شغل")
_FILLER = {"بس", "طيب", "يعني", "قليلا", "قليل", "واحده",
           "واحد", "علي", "لي", "من", "جديد", "الاول",
           "اول", "ثاني", "مره"}


def _is_prep_verb(tok):
    """فعل تحضير بصيغة المتكلم: ا+جذر (+ضمير ها/ه/ني)."""
    t = _norm_token(tok)
    if not t.startswith("ا") or len(t) < 4:
        return False
    body = t[1:]
    for suf in ("ها", "ني", "ه"):
        if body.endswith(suf) and len(body) > len(suf) + 2:
            body = body[:-len(suf)]
            break
    return body in _PREP_ROOTS or body.startswith(
        tuple(r for r in _PREP_ROOTS if len(r) >= 3))


def _is_interjection_fifth(text):
    """اعتراض انتظار/تحضير ذاتي قصير بلا حدث قصصي."""
    aft = _after()
    if aft._is_interjection_after(text):
        return True
    ret = aft._hybrid()._retakes()
    toks = [_norm_token(t) for t in ret.tokens(text)]
    if not (0 < len(toks) <= 5):
        return False
    if not any(t in _WAIT_MARKERS for t in toks):
        # إعادة/بدء صريحة من جديد بلا علامة انتظار
        return any(_is_prep_verb(t) for t in toks) and all(
            _is_prep_verb(t) or t in _FILLER for t in toks)
    rest = [t for t in toks if t not in _WAIT_MARKERS]
    if not rest:
        return True
    # البقية: حشو/فعل تحضير، ويُسمح بمفعول واحد بعد الفعل
    seen_prep = False
    objects = 0
    for t in rest:
        if t in _FILLER:
            continue
        if _is_prep_verb(t):
            seen_prep = True
            continue
        if seen_prep and objects == 0:
            objects += 1
            continue
        return False
    return seen_prep or all(t in _FILLER for t in rest)


def detect_retakes_fifth(sentences, max_gap=6.0, likely=0.55,
                         review=0.42):
    """اقتراحات قص محاولات خامسة. لا حذف آلي؛ تُبقى
    الأخيرة، والاعتراض الوسطى يُراجع مع القص لا يُقص وحده."""
    aft = _after()
    hyb = aft._hybrid()
    v3, ret = hyb._v3(), hyb._retakes()
    sents = ret._clean_sentences(sentences)
    proposals, flags, proposed = [], [], set()

    def entry(i, j, sim, gap, kind, conf, reason):
        a, b = sents[i], sents[j]
        return {"first_index": i, "second_index": j, "type": kind,
                "action": "propose_cut",
                "cut": {"start": round(a["start"], 3),
                        "end": round(a["end"], 3)},
                "first": {"start": round(a["start"], 3),
                          "end": round(a["end"], 3),
                          "text": a["text"]},
                "second": {"start": round(b["start"], 3),
                           "end": round(b["end"], 3),
                           "text": b["text"]},
                "gap_seconds": round(gap, 3), "similarity": sim,
                "confidence": round(conf, 3), "reason": reason,
                "keep": "الأخيرة", "auto_delete": False,
                "needs_human_approval": True,
                "fifth_candidate": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    for i in range(len(sents) - 2):
        mid = sents[i + 1]["text"]
        if _is_interjection_fifth(mid) \
                or v3._is_interjection(mid, ret):
            pairs.append((i, i + 2))
        elif len(ret.tokens(mid)) <= 3:
            sim = pair_similarity_fifth(sents[i]["text"],
                                        sents[i + 2]["text"])
            if sim["incomplete_first"] or sim["prefix_incomplete"]:
                pairs.append((i, i + 2))
    for i, j in sorted(set(pairs)):
        if i in proposed:
            continue
        a, b = sents[i], sents[j]
        if len(ret.content_stems(a["text"])) < 2:
            continue
        gap = b["start"] - a["end"]
        sim = pair_similarity_fifth(a["text"], b["text"])
        skip = j - i - 1
        if gap <= max_gap and (sim["score"] >= likely or (
                sim["prefix_incomplete"] and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0) - 0.03 * skip)
            if sim["prefix_incomplete"] or sim["incomplete_first"]:
                conf = max(conf, 0.85)
            kind = ("محاولة ناقصة" if sim["incomplete_first"]
                    else "محاولة معادة باعتراض" if skip
                    else "محاولة معادة")
            proposals.append(entry(
                i, j, sim, gap, kind, conf,
                "نفس المعنى في محاولة تالية قريبة (مرشح "
                "خامس)؛ تُبقى الأخيرة"
                + ("؛ بينهما اعتراض قصير يُراجع مع القص" if skip
                   else "")))
            proposed.add(i)
        elif j == i + 1 and gap <= max_gap and sim["score"] >= review:
            e = entry(i, j, sim, gap, "تشابه يستحق مراجعة",
                      sim["score"],
                      "تشابه متوسط أو حارس استبدال/تكملة/شخص؛ قد "
                      "تكون تكملة أو حدثًا مختلفًا")
            e["action"] = "review"
            e.pop("cut", None)
            flags.append(e)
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
                p["fifth_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "fifth_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def align_fifth(script_text, samples, anchors=None, sr=16000):
    """محاذاة بعد اللاحق كما هي بوسم خامس."""
    words, meta = _after().align_after(
        script_text, samples, anchors=anchors, sr=sr)
    return words, {**meta, "fifth_candidate": True,
                   "component": "align_after"}


def propose_silence_fifth(samples, sr=16000, min_silence=0.9,
                          keep=0.25):
    """قص صمت بعد اللاحق المحروس كما هو بوسم خامس."""
    spans, meta = _after().propose_silence_after(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    return spans, {**meta, "fifth_candidate": True,
                   "component": "propose_silence_after"}


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: أخطاء بوابة بعد اللاحق
# وبوابات سابقة مكشوفة وأزواج ضبط؛ لا بيانات البوابة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # أخطاء بوابة بعد اللاحق المكشوفة تُصلح بالمبادئ العامة
    h = pair_similarity_fifth("مشيت في الحي حتى وصلت المسجد",
                              "سرت في الحي لين وصلت الجامع")
    chk("exposed_masjid_fn_fixed", h["score"] >= 0.55, h)
    for a, b in (("لقيت سماعة سوداء في درج المكتب",
                  "لقيت كاميرا قديمة في درج المكتب"),
                 ("حطيت الكرسي قدام النافذة وجلست",
                  "حطيت الكرسي ورا النافذة وجلست")):
        h = pair_similarity_fifth(a, b)
        chk(f"exposed_severe_fp_fixed:{a[:16]}",
            h["score"] < 0.55 and h["guards"], h)
    # تعميم مرادفات أماكن/أشياء/اتجاه بألفاظ أخرى
    for a, b, want in (
            ("وصلت المصلى قبل المغرب وقعدت",
             "وصلت المسجد قبل المغرب وجلست", True),
            ("قابلته عند الكنيسة بعد العصر",
             "قابلته عند المسجد بعد العصر", False),
            ("قابلته عند الجامعة بعد الظهر",
             "قابلته عند الجامع بعد الظهر", False),
            ("دخلت الدكان أشتري خبزا ورجعت",
             "دخلت المحل أشتري خبزا وعدت", True),
            ("قعدت في الكوفي أطالع الشارع",
             "جلست في المقهى أطالع الشارع", True),
            ("حطيت جوالي على الطاولة وجلست",
             "حطيت سماعة على الطاولة وجلست", False),
            ("لقيت لابتوب قديم في الخزانة",
             "لقيت كمبيوتر قديم في الخزانة", False),
            ("شلت الكاميرا من الدرج وطلعت",
             "رفعت كاميرا من الدرج وخرجت", True),
            ("وقفت قدام الباب أنتظر أخوي",
             "توقفت أمام الباب أنتظر أخي", True),
            ("حطيت الصندوق ورا الباب وجلست",
             "وضعت الصندوق خلف الباب وقعدت", True),
            ("مشيت يمين عند الإشارة ورجعت",
             "سرت شمال عند الإشارة وعدت", False),
            ("قعدت داخل الخيمة أستريح",
             "جلست برا الخيمة أستريح", False),
            ("حطيت الكتاب فوق الطاولة",
             "حطيت الكتاب تحت الطاولة", False)):
        h = pair_similarity_fifth(a, b)
        chk(f"generalizes:{a[:18]}",
            (h["score"] >= 0.55) == want, h)
    # اعتراض تحضير ذاتي: تعميم ورفض حدث قصصي
    for t, want in (("دقيقة بس أرتبها", True),
                    ("لحظة أضبط الكاميرا", True),
                    ("خليني أعيدها", True),
                    ("ثانية أجهز نفسي", True),
                    ("أعيد من جديد", True),
                    ("ثانية أسمع الصوت", False),
                    ("استنى عند الباب", False),
                    ("دقيقة بس سمعت صوتا", False),
                    ("سمعت صوتا", False)):
        chk(f"interjection:{t}",
            _is_interjection_fifth(t) == want, t)

    def metrics(pairs, fn):
        tp = fp = fn_ = tn = sev = 0
        for row in pairs:
            a, b, t = row[0], row[1], row[2]
            s = row[3] if len(row) > 3 else False
            p = fn(a, b)["score"] >= 0.55
            tp += p and t
            fp += p and not t
            sev += p and not t and s
            fn_ += (not p) and t
            tn += (not p) and not t
        return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
                "severe_fp": sev}

    def plan_sents(spec):
        sents, t = [], spec["lead"]
        for text, _label, gap in spec["plan"]:
            dur = max(0.8, 0.35 * len(text.split()))
            sents.append({"start": round(t, 3),
                          "end": round(t + dur, 3), "text": text})
            t += dur + gap
        return sents

    # بوابة بعد اللاحق المكشوفة: أزواج وخطط إصلاح كامل
    gate_after = _load("fifth_gate_after",
                       "بوابة-مرشح-hybrid-بعد-اللاحق.py")
    aft = _after()
    m_after = metrics(gate_after.GATE_PAIRS,
                      aft.pair_similarity_after)
    m_fifth = metrics(gate_after.GATE_PAIRS, pair_similarity_fifth)
    chk("exposed_after_gate_pairs_fixed",
        m_fifth["tp"] == 18 and m_fifth["fp"] == 0
        and m_fifth["fn"] == 0 and m_fifth["severe_fp"] == 0,
        {"after": m_after, "fifth": m_fifth})
    plan_metrics = {}
    for name, spec in gate_after.GATE_PLANS.items():
        det = detect_retakes_fifth(plan_sents(spec))
        proposed = sorted(p["first_index"]
                          for p in det["proposals"])
        expected = [i for i, (_t, label, _g)
                    in enumerate(spec["plan"])
                    if label == "propose_cut_retake"]
        plan_metrics[name] = {"expected": expected,
                              "proposed": proposed}
        chk(f"exposed_after_plan_fixed:{name}",
            proposed == expected, plan_metrics[name])
    # بوابات مكشوفة سابقة: بلا تراجع
    exposed = {}
    for name, fn_file in (("hybrid", "بوابة-تعميم-hybrid.py"),
                          ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
                          ("later", "بوابة-مرشح-hybrid-لاحق.py")):
        g = _load(f"fifth_gate_{name}", fn_file)
        exposed[name] = metrics(g.GATE_PAIRS, pair_similarity_fifth)
        chk(f"exposed_{name}_gate_no_regression",
            exposed[name]["fp"] == 0 and exposed[name]["fn"] == 0,
            exposed[name])
    hyb = aft._hybrid()
    v3, ret = hyb._v3(), hyb._retakes()
    pairs = [(a, b, t) for a, b, t in v3.HELDOUT_PAIRS]
    pairs += [(a, b, t) for a, b, g, t in ret.LABELED_PAIRS
              if g <= 6]
    m_tune_after = metrics(pairs, aft.pair_similarity_after)
    m_tune_fifth = metrics(pairs, pair_similarity_fifth)
    chk("tuning_pairs_no_regression_vs_after",
        m_tune_fifth["tp"] >= m_tune_after["tp"]
        and m_tune_fifth["fp"] <= m_tune_after["fp"]
        and m_tune_fifth["fn"] <= m_tune_after["fn"],
        {"after": m_tune_after, "fifth": m_tune_fifth})
    det = detect_retakes_fifth(plan_sents(
        gate_after.GATE_PLANS["مخزن-الأدوات"]))
    chk("no_auto_delete", not det["auto_delete"] and all(
        not p["auto_delete"] and p["needs_human_approval"]
        for p in det["proposals"] + det["review_flags"]))
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_after_gate_pairs": {"after": m_after,
                                         "fifth": m_fifth},
            "exposed_after_gate_plans": plan_metrics,
            "exposed_prev_gates": exposed,
            "tuning_pairs": {"after": m_tune_after,
                             "fifth": m_tune_fifth}}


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
        print(json.dumps(detect_retakes_fifth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
