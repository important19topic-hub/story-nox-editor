#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-بعد-اللاحق.py — مرشّح بعد اللاحق فوق
مرشح-hybrid-لاحق.py. يصلح أخطاء بوابته المحتجزة التي صارت
مكشوفة (15/18: أزواج TP16/FP1/FN2/شديدة1، خطط FP1/FN2)
بمبادئ عامة فقط، لا بحفظ أزواجها:

الأخطاء المكشوفة وجذورها العامة:
1) FN زوج «طفيت الكشاف… الظلام / أطفأت الفانوس… العتمة»
   (0.3318) رغم تطابق مفاهيم اللاحق تمامًا (dice=1): حارس
   تضاد نور/ظلام حُسب في طبقة hybrid قبل توحيد كانن مصدر
   الضوء (كشاف←نور، فانوس←مصباح←نور) فصار حارسًا بائتًا،
   ومع ذلك منع الرفع وسقّف الدرجة. المبدأ: كل حارس تضاد
   يُعاد تقييمه على المفاهيم النهائية المطبّعة؛ إن لم يختلف
   نمط القطبية فيها (القطبان حاضران في الجملتين أو غائبان)
   سقط الحارس، وإن اختلف بقي. وكذلك عقوبات استبدال
   الخانة (شيء/مكان/طقس) المحسوبة قبل الكانن: تسقط إن
   لم يوجد استبدال خانة موضعي في المفاهيم النهائية
   (علبة←صندوق فلا استبدال). حراس النفي/الأرقام/الشخص/
   الزمن/الضمير لا تسقط أبدًا بهذه القاعدة. ومبدأ مكمل: تطابق المفاهيم
   النهائية شبه التام (concept>=0.85) بلا أي حارس باقٍ
   دليل أقوى من درجة طبقة أقدم بائتة، فتُرفع الدرجة إلى
   جوار درجة المفاهيم بدل متوسط يجرّها للأسفل.
2) FN زوج «حطيت الرسالة… وطلعت / وضعت الخطاب… وخرجت»
   (0.0269): كانن الرسالة المكتوبة منقسم عبر الطبقات
   (رسالة←رسال، خطاب←رسايل) فقرأه حارس الخانة استبدال
   شيء، وفعل المغادرة منقسم (طلعت←صعود، خرجت←خروج).
   المبادئ: كانن واحد لصنف الرسالة المكتوبة
   (رسال/رسايل/مكتوب)، وكانن واحد لأفعال المغادرة
   اللهجية (طلع/خرج/غادر ← خروج؛ صعد بمعنى الارتقاء
   يبقى صعودًا في أصله لكن مفهومه الحالي صعود نفسه —
   انظر حدود الدمج في الأسفل)، وتصادم مؤسسات ة مع
   مذكرها يُفك من الكلمة نفسها (جامعة≠جامع،
   مدرسة≠مدرس، مكتبة≠مكتب، صيدلية≠صيدلي).
3) FP شديدة زوج وFP خطة: كلب/قطة (0.9251) وقطة
   سوداء/كلب أسود: خانة الحيوان تعرف «قط» لا «قطه»،
   ولون المؤنث فعلاء (سوداء/بيضاء/حمراء) لا يلتقي
   بمذكره أفعل (أسود/أبيض/أحمر). المبادئ: تطبيع جنس
   الحيوان (قطه←قط، كلبه←كلب، بطه←بط…) ولون فعلاء
   ← أفعل، وتوسيع معجم خانة الحيوان الشائع، وتوليد
   صيغ ة لأعضاء الخانات حتى لا يفلت استبدال بصيغة
   مؤنثة. استبدال حيوان موضعي في إطار مشترك = حدث
   مختلف يسقّف عند 0.50 كأي خانة.
4) FN خطط مرتين عند فهرس محاولة يفصلها اعتراض:
   «استنى شوي» و«ثانية واحدة بس» لم يُعرفا اعتراضًا
   (معجم إعادة/حشو ضيق وشرط جذوع محتوى <=1)، فلم
   يُفحص زوج التخطي أصلًا رغم درجته 0.88+. المبادئ:
   اعتراض الانتظار/الوقت القصير يُعرف بمعجم عام
   (استنى/انتظر/اصبر/تمهل/ثانية/دقيقة/لحظة/شوي/بس…)
   إن خلت الجملة القصيرة من حدث/موضوع، وبنيويًا:
   أولى مقطوعة + وسطى قصيرة (<=3 كلمات) + ثانية تكمل
   بادئتها = محاولة معادة باعتراض يُراجع مع القص،
   أيًا كانت الوسطى؛ القص المقترح للأولى فقط.

المحاذاة وقص الصمت: مكوّنا اللاحق كما هما (نجحا في
بوابته: صمت 16/16 أكل 0، محاذاة بلا رجوع) بوسم جديد،
وتفحصهما بوابة محتجزة جديدة تمامًا. كل النواتج اقتراحات
قص فقط: auto_delete=False واعتماد بشري، إبقاء المحاولة
الأخيرة، لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا
مدفوع. لا يُفرض افتراضيًا إلا إن نجح
بوابة-مرشح-hybrid-بعد-اللاحق.py؛ الدمج للمنسق اختياريًا.
حدود: دمج صعود/خروج قد يقرّب «طلعت السطح» من مغادرة
في إطار مشترك ضيق (يحرسه استبدال المكان/الاتجاه)، معجم
يدوي بلا تضمين دلالي، فورمانت مركّب لا راوٍ بشري، لا
سماع بشري ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_after / detect_retakes_after /
align_after / propose_silence_after / concepts_after /
run_tests. CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_after", "detect_retakes_after",
           "align_after", "propose_silence_after",
           "concepts_after", "run_tests", "main"]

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


def _later():
    return _load("after_later", "مرشح-hybrid-لاحق.py")


def _hybrid():
    return _later()._hybrid()


# =====================================================================
# 1) مفاهيم بعد اللاحق: كانن رسالة/مغادرة/جنس حيوان ولون/مؤسسات
# =====================================================================
_AFTER_SYN = {
    # صنف الرسالة المكتوبة: كانن واحد عبر الطبقات
    "رسايل": "رسال", "مكتوب": "رسال",
    # أفعال مغادرة لهجية: طلع/خرج/غادر مفهوم واحد
    "صعود": "خروج", "غادر": "خروج",
    # جنس الحيوان: مؤنثه يلتقي بمذكره/صنفه
    "قطه": "قط", "كلبه": "كلب", "بطه": "بط", "حمامه": "حمام",
    "بومه": "بوم", "بقره": "بقر", "ناقه": "جمل", "عنزه": "عنز",
    "دجاجه": "دجاج", "فرسه": "حصان", "ارنبه": "ارنب",
    # لون فعلاء المؤنث ← أفعل المذكر
    "سوداء": "اسود", "بيضاء": "ابيض", "يضاء": "ابيض",
    "حمراء": "احمر", "صفراء": "اصفر", "خضراء": "اخضر",
    "زرقاء": "ازرق", "بنفسجيه": "بنفسجي", "ذهبيه": "ذهبي",
    "فضيه": "فضي", "رماديه": "رمادي", "ورديه": "وردي",
}

# مؤسسات ة يدمجها التجذير بمذكر شخص/شيء آخر: تُفك من الكلمة
_INSTITUTION_TOKENS = {
    "جامعه": "جامعه", "مدرسه": "مدرسه", "مكتبه": "مكتبه",
    "صيدليه": "صيدليه", "عياده": "عياده",
}
_INSTITUTION_CONCEPTS = {"جامع", "مدرس", "مكتب", "صيدل", "عياد"}


def concepts_after(text):
    """مفاهيم اللاحق + كانن بعد اللاحق + فك تصادم مؤسسات ة."""
    lat = _later()
    out = [_AFTER_SYN.get(c, c) for c in lat.concepts_later(text)]
    ret = _hybrid()._retakes()
    toks = [t[2:] if t.startswith("ال") and len(t) > 3 else t
            for t in ret.tokens(text)]
    found = [_INSTITUTION_TOKENS[t] for t in toks
             if t in _INSTITUTION_TOKENS]
    for inst in found:
        # استبدل موضع المفهوم المدمج الأول بالمؤسسة نفسها
        for i, c in enumerate(out):
            if c in _INSTITUTION_CONCEPTS and c != inst:
                out[i] = inst
                break
    return out


def _slot_classes_after():
    lat = _later()
    classes = {cls: set(members)
               for cls, members in lat._slots_later().items()}
    classes = {cls: {_AFTER_SYN.get(m, m) for m in members}
               for cls, members in classes.items()}
    # معجم حيوان شائع (أشكال مفاهيم بعد التطبيع)
    classes["حيوان"] |= {
        "قط", "كلب", "حصان", "حمار", "جمل", "بقر", "ثور",
        "خروف", "عنز", "دجاج", "ديك", "بط", "حمام", "ارنب",
        "سلحف", "ثعلب", "ذيب", "اسد", "نمر", "فار", "غراب",
        "بوم", "طير", "سمك", "ضفدع", "عقرب", "عنكبوت", "حيه",
    }
    classes["مكان"] |= {"جامعه", "مدرسه", "مكتبه", "صيدليه",
                        "عياده", "جامع", "مسجد", "شاطئ", "حديق"}
    classes["شيء"] |= {"سماع", "كامير", "بطار", "شاحن",
                       "رسال", "محفظ"}
    classes["طعام"] |= {"عصير", "قهو", "شاي", "حليب", "ميا"}
    # صيغ ة مولّدة لأعضاء الخانات: استبدال مؤنث لا يفلت
    for cls in list(classes):
        classes[cls] |= {m + "ه" for m in list(classes[cls])
                         if not m.endswith("ه") and len(m) >= 2}
    return classes


_SLOT_AFTER = None


def _slots_after():
    global _SLOT_AFTER
    if _SLOT_AFTER is None:
        _SLOT_AFTER = _slot_classes_after()
    return _SLOT_AFTER


def _aligned_slot_after(la, lb, da, db):
    for cls, members in _slots_after().items():
        for x in da & members:
            for y in db & members:
                ix, iy = la.index(x), lb.index(y)
                if abs(ix - iy) <= 1 and iy < len(la):
                    return cls, x, y
    return None


# =====================================================================
# 2) إعادة تقييم حراس التضاد على المفاهيم النهائية
# =====================================================================
def _antonym_pattern_differs(ca, cb):
    """هل يختلف نمط قطبية أي زوج تضاد في المفاهيم النهائية؟"""
    hyb = _hybrid()
    for x, y in hyb._ANTONYMS_H:
        x = _AFTER_SYN.get(x, x)
        y = _AFTER_SYN.get(y, y)
        pa, pb = (x in ca, y in ca), (x in cb, y in cb)
        if pa != pb and (x in ca or y in ca) \
                and (x in cb or y in cb):
            return x, y
    return None


_SEVERE_PREFIXES = ("اختلاف نفي", "اختلاف أرقام", "اختلاف زمن",
                    "اختلاف شخص", "اختلاف ضمير", "سؤال مقابل",
                    "تروي التكرار")
_SLOT_PENALTY_PREFIXES = ("اختلاف مكان", "اختلاف طقس",
                          "اختلاف شيء")


def _severe_after(text_a, text_b, ca, cb, slot_after=None):
    """عقوبة شديدة باقية بعد إعادة التقييم: نفي/أرقام/شخص…
    تبقى دائمًا؛ التضاد يبقى فقط إن اختلف نمط قطبيته في
    المفاهيم النهائية، وعقوبة خانة شيء/مكان/طقس تبقى فقط
    إن وجد استبدال خانة موضعي في المفاهيم النهائية.
    يعيد (باقية؟، ملاحظات سقوط بائت)."""
    hyb = _hybrid()
    h = hyb.pair_similarity_hybrid(text_a, text_b)
    notes = []
    severe = False
    for pen in h.get("penalties_v3", []):
        if pen.startswith(_SEVERE_PREFIXES):
            severe = True
        elif pen.startswith(_SLOT_PENALTY_PREFIXES):
            if slot_after:
                severe = True
            else:
                notes.append(
                    "عقوبة خانة بائتة سقطت بإعادة التقييم على "
                    f"المفاهيم النهائية: {pen}")
        elif pen.startswith("تضاد قطبية"):
            if _antonym_pattern_differs(ca, cb):
                severe = True
            else:
                notes.append(
                    "حارس تضاد بائت سقط بإعادة التقييم على "
                    f"المفاهيم النهائية: {pen}")
    for g in h.get("guards", []):
        if g.startswith("تضاد قطبية"):
            if _antonym_pattern_differs(ca, cb):
                severe = True
            elif not any("بائت" in n for n in notes):
                notes.append(
                    "حارس تضاد بائت سقط بإعادة التقييم على "
                    f"المفاهيم النهائية: {g}")
        elif g.startswith("اختلاف شخص"):
            severe = True
        # استبدال خانة hybrid يُعاد حسابه بخانات بعد اللاحق
    return severe, notes, h


# =====================================================================
# 3) تشابه الزوج بعد اللاحق
# =====================================================================
def pair_similarity_after(text_a, text_b):
    lat = _later()
    base = lat.pair_similarity_later(text_a, text_b)
    la, lb = concepts_after(text_a), concepts_after(text_b)
    ca, cb = set(la), set(lb)
    shared = ca & cb
    da, db = ca - cb, cb - ca
    contain = len(shared) / min(len(ca), len(cb)) if ca and cb else 0.0
    dice = 2 * len(shared) / (len(ca) + len(cb)) if (ca or cb) else 0.0
    concept_score = 0.6 * dice + 0.4 * contain
    incomplete = base.get("incomplete_first", False)
    slot = _aligned_slot_after(la, lb, da, db) \
        if da and db and contain >= 0.45 and len(shared) >= 2 \
        else None
    gender = [g for g in base.get("guards", [])
              if "مؤنث/مذكر" in g]
    cont_guards = [g for g in base.get("guards", [])
                   if g.startswith("تكملة")]
    severe, stale_notes, _h = _severe_after(
        text_a, text_b, ca, cb, slot_after=slot)
    score = base["score"]
    notes, guards = list(stale_notes), []
    if not severe and not slot and not gender and not cont_guards \
            and len(da) <= 3 and len(db) <= 3 and ca and cb:
        if concept_score >= 0.85:
            raised = min(1.0, concept_score - 0.08)
            if raised > score:
                score = raised
                notes.append(
                    "تطابق مفاهيم نهائية شبه تام بلا حارس باقٍ: "
                    f"dice={dice:.2f} contain={contain:.2f} "
                    "يتقدم على درجة طبقة أقدم")
        elif concept_score > score:
            raised = min(1.0, 0.5 * score + 0.5 * concept_score + 0.08)
            if raised > score:
                score = raised
                notes.append(
                    f"مفاهيم بعد اللاحق: dice={dice:.2f} "
                    f"contain={contain:.2f}")
    if incomplete and len(lb) > len(la) and la and not slot \
            and not gender and not severe and not cont_guards:
        head = lb[:len(la)]
        match = sum(1 for x, y in zip(la, head) if x == y) / len(la)
        if match >= 0.66 and len(shared) >= 2 and score < 0.62:
            score = 0.62
            notes.append(
                f"أولى مقطوعة وبادئة محاذاة {match:.2f} وثانية "
                "أكمل: محاولة مكتملة")
    ret = _hybrid()._retakes()
    v3 = _hybrid()._v3()
    restart = any(t in v3.RESTART_MARKERS
                  for t in ret.tokens(text_b)[:3])
    if slot and not incomplete and not restart:
        cls, x, y = slot
        score = min(score, 0.50)
        guards.append(
            f"استبدال خانة {cls} موضعي (مفاهيم بعد اللاحق): "
            f"{x} مقابل {y} — حدث مختلف رغم تشابه الإطار")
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
    return {"score": round(score, 4), "score_later": base["score"],
            "score_next": base["score_next"],
            "score_hybrid": base["score_hybrid"],
            "dice_after": round(dice, 4),
            "containment_after": round(contain, 4),
            "concepts_a": la, "concepts_b": lb,
            "shared_concepts": sorted(shared),
            "diff_a": sorted(da), "diff_b": sorted(db),
            "incomplete_first": incomplete,
            "notes": notes, "guards": guards,
            "guards_later": base.get("guards", []),
            "severe_penalty": severe or bool(guards),
            "prefix_incomplete": base.get("prefix_incomplete", False),
            "auto_delete": False}


# =====================================================================
# 4) اعتراض انتظار/وقت + كشف محاولات بعد اللاحق
# =====================================================================
_WAIT_TOKENS = {
    "استنى", "استني", "انتظر", "انتظري", "اصبر", "اصبري",
    "تمهل", "وقف", "وقفي", "ثانيه", "ثواني", "دقيقه", "دقايق",
    "لحظه", "لحظات", "شوي", "شويه", "قليلا", "قليل", "بس",
    "واحده", "واحد", "طيب", "يعني", "خليني", "خلني", "اقصد",
    "اسف", "عفوا", "اعيد", "نعيد", "لا", "اه", "اوه", "امم",
    "همم", "اا", "حاضر", "تمام", "زين",
}
_WAIT_CONCEPTS = {"انتظار", "زمن_قصير", "مره_ثاني", "احد",
                  "قليل", "اصبر", "بطء", "وقف"}


def _is_interjection_after(text):
    """اعتراض انتظار/وقت/تصحيح قصير بلا حدث أو موضوع."""
    ret = _hybrid()._retakes()
    toks = ret.tokens(text)
    if not (0 < len(toks) <= 4):
        return False
    if all(t in _WAIT_TOKENS for t in toks):
        return True
    cons = set(concepts_after(text))
    return bool(cons) and cons <= _WAIT_CONCEPTS \
        and len(toks) <= 3


def detect_retakes_after(sentences, max_gap=6.0, likely=0.55,
                         review=0.42):
    """اقتراحات قص محاولات بعد اللاحق. لا حذف آلي؛ تُبقى
    الأخيرة، والاعتراض الوسطى يُراجع مع القص لا يُقص وحده."""
    hyb = _hybrid()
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
                "after_later_candidate": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    for i in range(len(sents) - 2):
        mid = sents[i + 1]["text"]
        if _is_interjection_after(mid) \
                or v3._is_interjection(mid, ret):
            pairs.append((i, i + 2))
        elif len(ret.tokens(mid)) <= 3:
            # بنيوي: أولى مقطوعة + وسطى قصيرة + إكمال بادئة
            sim = pair_similarity_after(sents[i]["text"],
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
        sim = pair_similarity_after(a["text"], b["text"])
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
                "نفس المعنى في محاولة تالية قريبة (مرشح بعد "
                "اللاحق)؛ تُبقى الأخيرة"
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
                p["after_later_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "after_later_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def align_after(script_text, samples, anchors=None, sr=16000):
    """محاذاة اللاحق/hybrid كما هي بوسم بعد اللاحق."""
    words, meta = _later().align_later(
        script_text, samples, anchors=anchors, sr=sr)
    return words, {**meta, "after_later_candidate": True,
                   "component": "align_later"}


def propose_silence_after(samples, sr=16000, min_silence=0.9,
                          keep=0.25):
    """قص صمت اللاحق المحروس بالدفقات كما هو بوسم جديد."""
    spans, meta = _later().propose_silence_later(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    return spans, {**meta, "after_later_candidate": True,
                   "component": "propose_silence_later"}


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: أخطاء بوابة اللاحق وبوابات
# سابقة مكشوفة وأزواج ضبط؛ لا بيانات البوابة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # FN الزوجان المكشوفان يُصلحان بالمبادئ العامة
    for a, b in (
            ("طفيت الكشاف وقعدت في الظلام",
             "أطفأت الفانوس وجلست في العتمة"),
            ("حطيت الرسالة على الطاولة وطلعت",
             "وضعت الخطاب فوق الميز وخرجت")):
        h = pair_similarity_after(a, b)
        chk(f"exposed_fn_fixed:{a[:16]}", h["score"] >= 0.55, h)
    # FP الشديدة والخطة المكشوفتان: استبدال حيوان
    for a, b in (("سمعت صوت كلب ورا السور",
                  "سمعت صوت قطة ورا السور"),
                 ("شفت قطة سوداء عند الخزان",
                  "شفت كلبا أسود عند الخزان")):
        h = pair_similarity_after(a, b)
        chk(f"exposed_animal_fp_fixed:{a[:16]}",
            h["score"] < 0.55 and h["guards"], h)
    # تعميم الحيوان/اللون بألفاظ أخرى
    for a, b, want in (
            ("شفت قطا أبيض عند الباب", "شفت قطة بيضاء عند الباب",
             True),
            ("سمعت صوت حصان ورا السور", "سمعت صوت حمار ورا السور",
             False),
            ("شفت أرنبا عند الحديقة", "شفت سلحفاة عند الحديقة",
             False),
            ("كانت السيارة حمراء قدام البيت",
             "كانت السيارة أحمر قدام البيت", True)):
        h = pair_similarity_after(a, b)
        chk(f"animal_color_generalizes:{a[:16]}",
            (h["score"] >= 0.55) == want, h)
    # تعميم حارس بائت: قطبان حاضران في الجملتين بكانن مختلف
    h = pair_similarity_after("فتحت الباب ولقيته مقفل من داخل",
                              "فتحت البوابة ووجدته مقفلا من الداخل")
    chk("stale_polarity_generalizes", h["score"] >= 0.55, h)
    # تضاد حقيقي مختلف القطبية يبقى محروسًا
    for a, b in (("النور شغال والغرفة مضيئة",
                  "النور مطفي والغرفة مظلمة"),
                 ("حطيت الكتاب فوق الطاولة",
                  "حطيت الكتاب تحت الطاولة"),
                 ("ما دخلت غرفة التخزين ذيك الليلة",
                  "دخلت غرفة التخزين ذيك الليلة وفتحت الصندوق"),
                 ("دقيت باب الجيران ثلاث مرات",
                  "دقيت باب الجيران سبع مرات")):
        h = pair_similarity_after(a, b)
        chk(f"severe_guard_kept:{a[:16]}", h["score"] < 0.55, h)
    # تعميم رسالة/مغادرة ومؤسسات
    for a, b, want in (
            ("تركت المكتوب على المكتب وغادرت",
             "تركت الرسالة على المكتب وطلعت", True),
            ("قابلته عند الجامعة بعد الظهر",
             "قابلته عند الجامع بعد الظهر", False),
            ("دخلت المكتبة وجلست أقرأ",
             "دخلت المكتب وجلست أقرأ", False)):
        h = pair_similarity_after(a, b)
        chk(f"canon_generalizes:{a[:16]}",
            (h["score"] >= 0.55) == want, h)
    # اعتراض انتظار/وقت: تعميم ورفض حدث قصير
    for t, want in (("استنى شوي", True), ("ثانية واحدة بس", True),
                    ("اصبر قليلا", True), ("تمهل بس", True),
                    ("انتظر لحظة", True), ("سمعت صوتا", False),
                    ("دخلت الغرفة", False), ("وقف عند الباب", False)):
        chk(f"interjection:{t}",
            _is_interjection_after(t) == want, t)
    # FN الخطط المكشوف: كشف عبر اعتراض في خطتي مدرسة/سطح
    gate_later = _load("after_gate_later",
                       "بوابة-مرشح-hybrid-لاحق.py")

    def plan_sents(spec):
        sents, t = [], spec["lead"]
        for text, _label, gap in spec["plan"]:
            dur = max(0.8, 0.35 * len(text.split()))
            sents.append({"start": round(t, 3),
                          "end": round(t + dur, 3), "text": text})
            t += dur + gap
        return sents

    plan_metrics = {}
    for name, spec in gate_later.GATE_PLANS.items():
        det = detect_retakes_after(plan_sents(spec))
        proposed = sorted(p["first_index"]
                          for p in det["proposals"])
        expected = [i for i, (_t, label, _g)
                    in enumerate(spec["plan"])
                    if label == "propose_cut_retake"]
        plan_metrics[name] = {"expected": expected,
                              "proposed": proposed}
        chk(f"exposed_plan_fixed:{name}",
            proposed == expected, plan_metrics[name])
    # أزواج بوابة اللاحق المكشوفة: إصلاح كامل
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

    lat = _later()
    m_later = metrics(gate_later.GATE_PAIRS,
                      lat.pair_similarity_later)
    m_after = metrics(gate_later.GATE_PAIRS, pair_similarity_after)
    chk("exposed_later_gate_pairs_fixed",
        m_after["tp"] == 18 and m_after["fp"] == 0
        and m_after["fn"] == 0 and m_after["severe_fp"] == 0,
        {"later": m_later, "after": m_after})
    # بوابات مكشوفة سابقة: بلا تراجع
    exposed = {}
    for name, fn_file in (("hybrid", "بوابة-تعميم-hybrid.py"),
                          ("next", "بوابة-مرشح-hybrid-تالٍ.py")):
        g = _load(f"after_gate_{name}", fn_file)
        exposed[name] = metrics(g.GATE_PAIRS, pair_similarity_after)
        chk(f"exposed_{name}_gate_no_regression",
            exposed[name]["fp"] == 0 and exposed[name]["fn"] == 0,
            exposed[name])
    hyb = _hybrid()
    v3, ret = hyb._v3(), hyb._retakes()
    pairs = [(a, b, t) for a, b, t in v3.HELDOUT_PAIRS]
    pairs += [(a, b, t) for a, b, g, t in ret.LABELED_PAIRS
              if g <= 6]
    m_tune_later = metrics(pairs, lat.pair_similarity_later)
    m_tune_after = metrics(pairs, pair_similarity_after)
    chk("tuning_pairs_no_regression_vs_later",
        m_tune_after["tp"] >= m_tune_later["tp"]
        and m_tune_after["fp"] <= m_tune_later["fp"]
        and m_tune_after["fn"] <= m_tune_later["fn"],
        {"later": m_tune_later, "after": m_tune_after})
    # لا حذف آلي في الكشف
    det = detect_retakes_after(plan_sents(
        gate_later.GATE_PLANS["سطح-العمارة"]))
    chk("no_auto_delete", not det["auto_delete"] and all(
        not p["auto_delete"] and p["needs_human_approval"]
        for p in det["proposals"] + det["review_flags"]))
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_later_gate_pairs": {"later": m_later,
                                         "after": m_after},
            "exposed_later_gate_plans": plan_metrics,
            "exposed_prev_gates": exposed,
            "tuning_pairs": {"later": m_tune_later,
                             "after": m_tune_after}}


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
        print(json.dumps(detect_retakes_after(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
