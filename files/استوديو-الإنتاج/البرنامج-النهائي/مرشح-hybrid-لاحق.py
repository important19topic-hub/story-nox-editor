#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-لاحق.py — مرشّح لاحق فوق مرشح-hybrid-تالٍ.py
يصلح أخطاء بوابته المحتجزة التي صارت مكشوفة (15/18) بمبادئ
عامة فقط، لا بحفظ إجاباتها:

الأخطاء المكشوفة (بوابة-مرشح-hybrid-تالٍ، TP14/FP0/FN4 أزواجًا،
FP خطة واحدة، أكل كلام صمت 0.352ث):
1) FN أربعة، جذورها صرفية/معجمية عامة:
   أ) ة أخيرة تُقصّ أحيانًا وتبقى أحيانًا في المفهوم نفسه
      (حديقه/حديق، طاوله/طاول) فتُقرأ استبدال خانة أو فرقًا.
      المبدأ: تطبيع ة/ه الأخيرة في المفاهيم (حذفها إن طال
      المفهوم) باستثناء مؤنثات الأشخاص حتى لا يندمج مؤنث
      بمذكر (جاره≠جار، زوجه≠زوج، معلمه≠معلم).
   ب) صيغ لهجية للفعل نفسه لا تلتقي (شلت/رفعت، حطيت/وضعت،
      سرت/مشيت، ونمت/ورقدت بواو عطف ملتصقة بالمفهوم).
      المبدأ: مرادفات صيغ عامة + نزع واو العطف من أول
      المفهوم إن بقي بعده مفهوم معروف.
   ج) كانن غير متسق عبر الطبقات (فانوس←مصباح لكن مصباح←نور
      في v3، وساده/مخده بلا مرادف). المبدأ: توحيد كانن
      مصدر الضوء ومرادفات لهجية عامة (مخدة/وسادة…).
2) FP خطة «جارنا/جارتنا»: نزع ألف التنوين في المرشح التالي
   أكل ألف ضمير الملكية «نا» (جارنا←جارن) ففلت استبدال
   الشخص، وحارس الجنس في hybrid لا يعرف صيغة ة←ت قبل
   الضمير (جارتنا، معلمتنا، طبيبتها، زوجتها…).
   المبادئ: لا نزع ألف إن انتهت الكلمة بضمير (نا/ها/هما)،
   وحارس شخص مؤنث/مذكر يولّد صيغتي ة وت وينزع ضمائر
   الملكية قبل المقارنة، فيسقّف عند 0.50.
3) أكل كلام صمت 0.352ث: بداية جملة متعثرة صُنّفت «دفقة»
   قصيرة قرب جزيرة الكلام التالية، فاقتُرح قصّ فوقها.
   المبدأ: لا قصّ مقترح يعبر دفقة أبدًا؛ دفقة قرب جزيرة
   (≤1.2ث) تُعامل كلامًا محتملًا فتُقلّم حدود القص قبلها
   بحارس 0.15ث ويُخفَّض الاقتراح لمراجعة إن قصُر، وفحص
   ثانٍ أخفّ عتبة داخل القص المقترح يرصد كلامًا مجهورًا
   مستدامًا فات VAD الجزر فيقلّم/يخفّض كذلك.

المحاذاة: مكوّن hybrid كما هو (نجح في البوابتين) يُعاد
تصديره بوسم المرشح اللاحق وتفحصه بوابة محتجزة جديدة تمامًا.
كل النواتج اقتراحات قص فقط: auto_delete=False واعتماد بشري،
إبقاء المحاولة الأخيرة، لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع. لا يُفرض افتراضيًا إلا إن نجح
بوابة-مرشح-hybrid-لاحق.py؛ الدمج للمنسق اختياريًا فقط.
حدود: معجم يدوي بلا تضمين دلالي، فورمانت مركّب لا راوٍ بشري،
لا سماع بشري ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_later / detect_retakes_later /
align_later / propose_silence_later / concepts_later / run_tests
CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_later", "detect_retakes_later",
           "align_later", "propose_silence_later", "concepts_later",
           "run_tests", "main"]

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


def _next():
    return _load("later_next", "مرشح-hybrid-تالٍ.py")


def _hybrid():
    return _next()._hybrid()


# =====================================================================
# 1) طبقة مفاهيم المرشح اللاحق
# =====================================================================
# لا نزع ألف تنوين إن كانت ألف ضمير ملكية/متصل (جارنا، بيتها،
# شفنا، وصلنا) أو كلمة وظيفية بألف أصلية
_PRONOUN_ALIF_SUFFIXES = ("هما", "نا", "ها")


def _strip_tanwin_alif_later(text):
    nxt = _next()
    out = []
    for tok in str(text).split():
        core = tok.strip(".,!?؟،؛:\"'()«»-—…")
        if len(core) >= 3 and core.endswith("ا") \
                and core not in nxt._ALIF_EXCEPTIONS \
                and not core.endswith(_PRONOUN_ALIF_SUFFIXES):
            tok = tok.replace(core, core[:-1], 1)
        out.append(tok)
    return " ".join(out)


# مؤنثات أشخاص لا تُطبَّع ة فيها حتى لا تندمج بمذكرها
_FEM_PERSON = {
    "جاره", "زوجه", "ابنه", "معلمه", "طبيبه", "حارسه", "صديقه",
    "شيخه", "عجوزه", "شابه", "خاله", "امراه", "حرمه", "فتاه",
    "صبيه", "شرطيه", "بنت", "اخت", "جده", "عمه", "والده",
    "سيده", "انسه", "طفله",
}
# مفاهيم ه أخيرة ليست ة تأنيث/وحدة بل جزء معنى مميز
_H_KEEP = _FEM_PERSON | {"حيه", "وجه", "قصه", "سنه", "ميه",
                         "جمله"}  # جمله/جمل مدمجان أصلًا في v3


def _norm_h(concept):
    """تطبيع ة/ه أخيرة: حديقه←حديق وطاوله←طاول وقريه←قري،
    مع حماية مؤنثات الأشخاص والمفاهيم القصيرة."""
    c = str(concept)
    if len(c) >= 4 and c.endswith("ه") and c not in _H_KEEP:
        return c[:-1]
    return c


# مرادفات صيغ/لهجة عامة بأشكال المفاهيم (بعد تجذير القائم/v3)
_LATER_SYN = {
    # رفع/شال بصيغه
    "شلت": "ارفع", "شال": "ارفع", "يشيل": "ارفع", "اشيل": "ارفع",
    "شيل": "ارفع", "رفع": "ارفع",
    # حطّ/وضع بصيغه
    "حطي": "وضع", "حط": "وضع", "احط": "وضع", "يحط": "وضع",
    # سار/مشى بصيغه
    "سرت": "مشي", "سار": "مشي", "يسير": "مشي", "سير": "مشي",
    # نام/رقد بصيغه (واو العطف تُنزع قبلها في الأسفل)
    "نم": "نوم", "نام": "نوم", "رقد": "نوم", "رقاد": "نوم",
    # كانن مصدر الضوء واحد: فانوس/مصباح/كشاف ← نور (كانن v3)
    "مصباح": "نور", "انوس": "نور", "كشاف": "نور",
    # وسادة/مخدة
    "مخد": "وساد", "مخده": "وساد",
    # مرادفات لهجية عامة إضافية (أشكال مفاهيم)
    "بقال": "دكان", "بقاله": "دكان", "سوق": "سوق",
    "عزبه": "مزرعه", "ضيعه": "قريه",
    "كنبه": "كنب", "اريكه": "كنب",
    "بطاني": "بطانيه", "بطا": "بطانيه", "لحاف": "بطانيه",
    "وشل": "ارفع", "وسر": "مشي",
    "كوب": "كوب", "كاس": "كوب", "فنجان": "كوب",
    "صح": "طبق", "صحن": "طبق",
    "ابغ": "اريد", "ابغي": "اريد", "بدي": "اريد",
    "شوي": "قليل", "شويه": "قليل", "حبه": "قليل",
    "كثير": "جدا",
    "الحين": "الان", "دحين": "الان", "هلق": "الان",
    "لسه": "بعد", "لسا": "بعد",
    "عشان": "لان", "علشان": "لان",
    "زي": "مثل", "مثل": "مثل",
    "كده": "كذا", "كذا": "كذا",
    "وين": "اين", "فين": "اين",
    "ليه": "لماذا", "ليش": "لماذا",
    "مين": "من", "منو": "من",
    "ايش": "ماذا", "شو": "ماذا", "شنو": "ماذا",
    "طيب": "حسن", "زين": "حسن", "تمام": "حسن",
    "خايف": "خوف", "مرعوب": "خوف",
    "تعبان": "تعب", "مرهق": "تعب",
    "جوعان": "جوع", "عطشان": "عطش",
    "زعلان": "حزن", "حزين": "حزن",
    "فرحان": "فرح", "مبسوط": "فرح",
    "ساكت": "صمت", "هادي": "صمت",
    "صياح": "صراخ", "عياط": "بكاء",
    "ضحك": "ضحك", "قهقه": "ضحك",
}

_KNOWN_CACHE = None


def _known_concepts():
    global _KNOWN_CACHE
    if _KNOWN_CACHE is None:
        hyb, nxt = _hybrid(), _next()
        known = set(hyb._SYNMAP) | set(hyb._SYNMAP.values())
        known |= set(nxt._EXTRA_SYN) | set(nxt._EXTRA_SYN.values())
        known |= set(_LATER_SYN) | set(_LATER_SYN.values())
        for members in hyb._SLOT_CLASSES.values():
            known |= set(members)
        _KNOWN_CACHE = known
    return _KNOWN_CACHE


def _map_concept(c, synmap):
    nxt = _next()
    # واو عطف ملتصقة: ونم←نم، ورقد←رقد — فقط إن لم يكن
    # المفهوم الكامل معروفًا بذاته (وجد/وجه/وقف لا تُمسّ)
    if len(c) >= 3 and c.startswith("و") \
            and c not in _known_concepts() \
            and c[1:] in _known_concepts():
        c = c[1:]
    for _ in range(3):  # سلاسل كانن: فانوس←مصباح←نور
        nc = synmap.get(c, c)
        nc = nxt._EXTRA_SYN.get(nc, nc)
        nc = _LATER_SYN.get(nc, nc)
        if nc == c:
            break
        c = nc
    return _norm_h(c)


def concepts_later(text):
    """مفاهيم اللاحق: تنوين محمي الضمائر + مفاهيم v3 + مرادفات
    hybrid/التالي/اللاحق بسلاسل كانن + فك التباس «وصول» +
    تطبيع ة أخيرة محمي مؤنثات الأشخاص."""
    hyb, nxt = _hybrid(), _next()
    v3 = hyb._v3()
    clean = _strip_tanwin_alif_later(text)
    raw = v3.concepts_v3(clean)
    synmap = dict(hyb._SYNMAP)
    synmap.pop("وصول", None)
    out = []
    for i, c in enumerate(raw):
        if c == "وصول":
            nxt_raw = raw[i + 1:i + 3]
            c = "سمع" if any(x in nxt._SOUND_CONCEPTS
                             for x in nxt_raw) else "وصول"
            out.append(c)
            continue
        out.append(_map_concept(c, synmap))
    return _refine_person_concepts(text, out)


def _refine_person_concepts(text, concepts):
    """التجذير يدمج مؤنث الشخص بمذكره في المفهوم (جارتنا←جار،
    زوجتي←زوج، أمي←والده أصلًا مميزة). إن ظهرت صيغة مؤنثة
    في الكلمات وكان مفهوم المذكر حاضرًا، يُستبدل موضع واحد
    بالمؤنث حتى لا يندمج شخصان في مفهوم واحد."""
    forms = _person_forms_later(text)
    pairs = list(_hybrid()._PERSON_GENDER_PAIRS) \
        + _PERSON_PAIRS_LATER_EXTRA
    out = list(concepts)
    for fem, masc in pairs:
        if _fem_variants(fem) & forms and masc in out \
                and fem not in out:
            out[out.index(masc)] = fem
    return out


def _slot_classes_later():
    nxt = _next()
    classes = {}
    for cls, members in nxt._slots().items():
        classes[cls] = {_norm_h(_LATER_SYN.get(m, m))
                        for m in members}
    # أشخاص بصيغتي ة/ت والمذكر (جار/جاره/جارت…)
    classes["شخص"] |= {"جار", "جاره", "جارت", "زوج", "زوجه",
                        "زوجت", "ابن", "ابنه", "ابنت", "معلم",
                        "معلمه", "معلمت", "طبيب", "طبيبه",
                        "طبيبت", "حارس", "حارسه", "حارست",
                        "صديق", "صديقه", "صديقت", "شيخ", "شيخه",
                        "شيخت", "خال", "خاله", "خالت", "عم",
                        "عمه", "عمت", "جد", "جده", "جدت",
                        "اخ", "اخت", "ام", "اب", "امراه", "رجل"}
    classes["شيء"] |= {"وساد", "مخد", "طاول", "كوب", "طبق",
                        "بطاني", "نور"}
    classes["مكان"] |= {"دكان", "مزرع", "قري", "حديق"}
    return classes


_SLOT_LATER = None


def _slots_later():
    global _SLOT_LATER
    if _SLOT_LATER is None:
        _SLOT_LATER = _slot_classes_later()
    return _SLOT_LATER


def _aligned_slot_later(la, lb, da, db):
    for cls, members in _slots_later().items():
        for x in da & members:
            for y in db & members:
                ix, iy = la.index(x), lb.index(y)
                if abs(ix - iy) <= 1 and iy < len(la):
                    return cls, x, y
    return None


# =====================================================================
# 2) حارس شخص مؤنث/مذكر بصيغ ة/ت وضمائر ملكية
# =====================================================================
_PERSON_PAIRS_LATER_EXTRA = [
    ("زوجه", "زوج"), ("ابنه", "ابن"), ("ام", "اب"),
    ("ام", "ابو"), ("والده", "والد"), ("اخت", "اخو"),
    ("امراه", "رجل"), ("بنت", "ابن"), ("سيده", "سيد"),
    ("طفله", "طفل"),
]
_POSSESSIVE_SUFFIXES = ("هما", "هم", "هن", "كم", "كن", "نا",
                        "ها", "ي", "ه", "ك")


def _person_forms_later(text):
    ret = _hybrid()._retakes()
    forms = set()
    for tok in ret.tokens(text):
        cands = {tok}
        if tok.startswith("ال") and len(tok) > 3:
            cands.add(tok[2:])          # الجارة←جاره
        for cand in list(cands):
            for suf in _POSSESSIVE_SUFFIXES:
                if cand.endswith(suf) and len(cand) > len(suf) + 1:
                    cands.add(cand[:-len(suf)])
                    break
        forms |= cands
    return forms


def _fem_variants(fem):
    out = {fem}
    if fem.endswith("ه"):
        out.add(fem[:-1] + "ت")   # جاره←جارت قبل الضمير
    if fem.endswith("ت"):
        out.add(fem[:-1] + "ه")   # زوجت←زوجه
    return out


def _gender_guard_later(text_a, text_b):
    hyb = _hybrid()
    pairs = list(hyb._PERSON_GENDER_PAIRS) \
        + _PERSON_PAIRS_LATER_EXTRA
    fa, fb = _person_forms_later(text_a), _person_forms_later(text_b)
    for fem, masc in pairs:
        fems = _fem_variants(fem)
        if (fems & fa and masc in fb and not (fems & fb)) or \
                (masc in fa and fems & fb and masc not in fb):
            return fem, masc
    return None


# =====================================================================
# 3) تشابه الزوج اللاحق
# =====================================================================
def pair_similarity_later(text_a, text_b):
    """تشابه اللاحق فوق التالي بالمبادئ الأربعة أعلاه.
    يعيد score + score_next/hybrid + notes/guards معلنة."""
    nxt, hyb = _next(), _hybrid()
    n = nxt.pair_similarity_next(text_a, text_b)
    h = hyb.pair_similarity_hybrid(text_a, text_b)
    la, lb = concepts_later(text_a), concepts_later(text_b)
    ca, cb = set(la), set(lb)
    shared = ca & cb
    da, db = ca - cb, cb - ca
    contain = len(shared) / min(len(ca), len(cb)) if ca and cb else 0.0
    dice = 2 * len(shared) / (len(ca) + len(cb)) if (ca or cb) else 0.0
    incomplete = n.get("incomplete_first", False)
    slot = _aligned_slot_later(la, lb, da, db) \
        if da and db and contain >= 0.45 and len(shared) >= 2 \
        else None
    gender = _gender_guard_later(text_a, text_b)
    # عقوبات شديدة أخرى: من hybrid (غير خانة) ومن التالي
    # (تكملة تسلسلية/بلا علامة) تبقى حارسة
    other_guards = [g for g in h.get("guards", [])
                    if not g.startswith("استبدال خانة")]
    cont_guards = [g for g in n.get("guards", [])
                   if g.startswith("تكملة")]
    severe_other = bool(other_guards) or (
        h.get("severe_penalty") and not h.get("guards"))
    score = n["score"]
    notes, guards = [], []
    if not severe_other and not slot and not gender \
            and not cont_guards and len(da) <= 3 and len(db) <= 3 \
            and ca and cb:
        concept_score = 0.6 * dice + 0.4 * contain
        if concept_score > score:
            raised = min(1.0, 0.5 * score + 0.5 * concept_score + 0.08)
            if raised > score:
                score = raised
                notes.append(
                    f"مفاهيم لاحقة مطبعة: dice={dice:.2f} "
                    f"contain={contain:.2f}")
    if incomplete and len(lb) > len(la) and la and not slot \
            and not gender and not severe_other and not cont_guards:
        head = lb[:len(la)]
        match = sum(1 for x, y in zip(la, head) if x == y) / len(la)
        if match >= 0.66 and len(shared) >= 2:
            if score < 0.62:
                score = 0.62
            notes.append(
                f"أولى مقطوعة وبادئة محاذاة {match:.2f} وثانية "
                "أكمل: محاولة مكتملة")
    restart = any(t in hyb._v3().RESTART_MARKERS
                  for t in hyb._retakes().tokens(text_b)[:3])
    if slot and not incomplete and not restart:
        cls, x, y = slot
        score = min(score, 0.50)
        guards.append(
            f"استبدال خانة {cls} موضعي (مفاهيم لاحقة): {x} "
            f"مقابل {y} — حدث مختلف رغم تشابه الإطار")
    if gender:
        fem, masc = gender
        score = min(score, 0.50)
        guards.append(
            f"اختلاف شخص مؤنث/مذكر بصيغ ة/ت والضمائر: "
            f"{fem} مقابل {masc} — شخص مختلف")
    for g in cont_guards:
        score = min(score, 0.50 if g.startswith("تكملة تسلسلية")
                    else 0.52)
        guards.append(g)
    if severe_other and score > 0.52:
        score = 0.52
        guards.append("سقف عقوبة شديدة أخرى من hybrid")
    return {"score": round(score, 4), "score_next": n["score"],
            "score_hybrid": h["score"], "score_v3": h["score_v3"],
            "score_old": h["score_old"],
            "dice_later": round(dice, 4),
            "containment_later": round(contain, 4),
            "concepts_a": la, "concepts_b": lb,
            "shared_concepts": sorted(shared),
            "diff_a": sorted(da), "diff_b": sorted(db),
            "incomplete_first": incomplete,
            "notes": notes, "guards": guards,
            "guards_next": n.get("guards", []),
            "guards_hybrid": h.get("guards", []),
            "severe_penalty": severe_other or bool(guards),
            "prefix_incomplete": h.get("prefix_incomplete", False),
            "auto_delete": False}


def detect_retakes_later(sentences, max_gap=6.0, likely=0.55,
                         review=0.42):
    """اقتراحات قص محاولات اللاحق. لا حذف آلي؛ تُبقى الأخيرة."""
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
                "later_candidate": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    pairs += [(i, i + 2) for i in range(len(sents) - 2)
              if v3._is_interjection(sents[i + 1]["text"], ret)]
    for i, j in sorted(pairs):
        if i in proposed:
            continue
        a, b = sents[i], sents[j]
        if len(ret.content_stems(a["text"])) < 2:
            continue
        gap = b["start"] - a["end"]
        sim = pair_similarity_later(a["text"], b["text"])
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
                "نفس المعنى في محاولة تالية قريبة (مرشح لاحق فوق "
                "التالي/hybrid)؛ تُبقى الأخيرة"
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
                p["later_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "later_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def align_later(script_text, samples, anchors=None, sr=16000):
    """محاذاة hybrid كما هي بوسم المرشح اللاحق (لا تغيير)."""
    words, meta = _hybrid().align_hybrid(
        script_text, samples, anchors=anchors, sr=sr)
    return words, {**meta, "later_candidate": True,
                   "component": "align_hybrid"}


# =====================================================================
# 4) قص صمت محروس بالدفقات وفحص كلام ثانٍ أخفّ
# =====================================================================
_BURST_GUARD_S = 0.15       # حارس حول أي دفقة
_BURST_NEAR_ISLAND_S = 1.2  # قرب جزيرة = كلام محتمل
_MIN_SAFE_CUT_S = 0.35      # أقصر من هذا يُخفَّض لمراجعة


def _relaxed_voiced_runs(samples, sr, a, b):
    """كلام مجهور مستدام داخل [a,b] بعتبة أخفّ من VAD الجزر:
    إطارات دورية منخفضة التسطّح فوق الأرضية، run ≥0.12ث.
    يعيد قائمة (بداية, نهاية) أو [] عند غياب الأدوات."""
    try:
        import numpy as np
        v3 = _hybrid()._v3()
        f = v3._frame_features(samples, sr)
    except Exception:
        return []
    db, per, flat, hop = f["db"], f["periodicity"], \
        f["flatness"], f["hop_s"]
    if len(db) == 0:
        return []
    floor = float(np.percentile(db, 10))
    voiced = (db >= floor + 3.5) & (per >= 0.25) & (flat <= 0.15)
    runs, i = [], 0
    while i < len(voiced):
        if voiced[i]:
            j = i
            while j + 1 < len(voiced) and voiced[j + 1]:
                j += 1
            s, e = i * hop, (j + 1) * hop
            if e - s >= 0.12 and s < b and e > a:
                runs.append((round(s, 3), round(e, 3)))
            i = j + 1
        else:
            i += 1
    return runs


def _guard_silence_spans(spans, islands, bursts, samples=None,
                         sr=16000):
    """تقليم/تخفيض اقتراحات قص الصمت حتى لا تعبر دفقة أو
    كلامًا مجهورًا فات VAD. دالة نقية قابلة للاختبار بلا صوت
    (samples=None يلغي الفحص الثاني فقط)."""
    out, downgraded, trimmed = [], 0, 0
    for span in spans:
        p = dict(span)
        cut = dict(p["proposed_cut"])
        a, b = cut["start"], cut["end"]
        reasons = []
        # دفقات داخل القص المقترح أو ملاصقة له
        inside = [x for x in bursts
                  if x["start"] < b + _BURST_GUARD_S
                  and x["end"] > a - _BURST_GUARD_S]
        for x in inside:
            near_next = any(
                0 <= isl["start"] - x["end"] <= _BURST_NEAR_ISLAND_S
                for isl in islands)
            near_prev = any(
                0 <= x["start"] - isl["end"] <= _BURST_NEAR_ISLAND_S
                for isl in islands)
            # لا قصّ عبر الدفقة أبدًا: أبقِ الجانب الأطول الآمن
            left = (a, min(b, x["start"] - _BURST_GUARD_S))
            right = (max(a, x["end"] + _BURST_GUARD_S), b)
            # دفقة قرب جزيرة: الجانب نحو الجزيرة كلام محتمل،
            # فلا يُقترح قصّ من جهتها أصلًا
            if near_next and not near_prev:
                right = (right[0], right[0])
            if near_prev and not near_next:
                left = (left[1], left[1])
            cand = max((left, right), key=lambda s: s[1] - s[0])
            if cand[1] - cand[0] < b - a - 1e-9:
                trimmed += 1
                reasons.append(
                    f"دفقة {x['start']}-{x['end']}ث"
                    + (" قرب جزيرة كلام: كلام محتمل قُلّم القص "
                       "قبلها" if (near_next or near_prev)
                       else " داخل الصمت: قُلّم القص حولها"))
            a, b = cand
            if b - a <= 0:
                break
        # فحص كلام مجهور مستدام داخل القص المتبقي (بعيدًا عن
        # حوافه حتى لا تُحسب ذيول صدى الجزر المجاورة)
        if samples is not None and b - a > 0.5:
            runs = [r for r in _relaxed_voiced_runs(
                samples, sr, a + 0.2, b - 0.2)
                if r[1] > a + 0.2 and r[0] < b - 0.2]
            if runs:
                s0 = runs[0][0]
                left = (a, min(b, s0 - _BURST_GUARD_S))
                if left[1] - left[0] < b - a - 1e-9:
                    trimmed += 1
                    reasons.append(
                        f"كلام مجهور مستدام عند {s0}ث داخل القص "
                        "المقترح فات VAD الجزر: قُلّم قبله")
                a, b = left
        if b - a < _MIN_SAFE_CUT_S:
            # اقتراح قصير/خطر: مراجعة بشرية بلا قص مقترح آكل
            p["action"] = "propose_review"
            p["proposed_cut"] = {"start": round(a, 3),
                                 "end": round(max(a, b), 3)}
            p["downgraded_to_review"] = True
            downgraded += 1
            reasons.append(
                "القص الآمن المتبقي أقصر من "
                f"{_MIN_SAFE_CUT_S}ث: مراجعة لا قص")
        else:
            p["proposed_cut"] = {"start": round(a, 3),
                                 "end": round(b, 3)}
            p["downgraded_to_review"] = False
        p["burst_guard_reasons"] = reasons
        p["auto_delete"] = False
        p["needs_human_approval"] = True
        if reasons:
            p["note"] = (p.get("note", "") + " | حارس دفقات: "
                         + "؛ ".join(reasons)).strip(" |")
        out.append(p)
    return out, {"downgraded_to_review": downgraded,
                 "trimmed_by_burst_guard": trimmed}


def propose_silence_later(samples, sr=16000, min_silence=0.9,
                          keep=0.25):
    """قص صمت hybrid/v3 محروسًا بالدفقات والفحص الثاني."""
    spans, meta = _hybrid().propose_silence_hybrid(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    guarded, gmeta = _guard_silence_spans(
        spans, meta.get("islands_list", []),
        meta.get("bursts_list", []), samples=samples, sr=sr)
    return guarded, {**meta, **gmeta, "later_candidate": True,
                     "component": "propose_silence_hybrid+"
                                  "burst_guard"}


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: أخطاء بوابة التالي وبوابات
# hybrid/التالي المكشوفة وأزواج ضبط؛ لا بيانات البوابة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # FN الأربعة المكشوفة تُصلح بالمبادئ العامة
    for a, b in (
            ("رفعت الوسادة ولقيت", "شلت المخدة ووجدت ورقة مطوية"),
            ("طفيت الفانوس ونمت", "أطفأت المصباح ورقدت"),
            ("مشيت في الضيعة لين وصلت البستان",
             "سرت في القرية حتى وصلت الحديقة"),
            ("حطيت الكتاب على الطاولة وجلست",
             "وضعت الكتاب فوق الميز وقعدت")):
        h = pair_similarity_later(a, b)
        chk(f"exposed_fn_fixed:{a[:16]}", h["score"] >= 0.55, h)
    # FP الخطة المكشوفة: جارنا/جارتنا
    h = pair_similarity_later("شفت جارنا واقفا عند المصعد",
                              "شفت جارتنا واقفة عند المصعد")
    chk("exposed_gender_fp_fixed",
        h["score"] < 0.55 and h["guards"], h)
    # تعميم الجنس بصيغ ة/ت وضمائر أخرى (ليست بيانات بوابة جديدة)
    for a, b in (("ناديت معلمتنا من باب الفصل",
                  "ناديت معلمنا من باب الفصل"),
                 ("سألت طبيبتها عن الدواء", "سألت طبيبها عن الدواء"),
                 ("رجعت زوجته قبل المغرب", "رجع زوجها قبل المغرب"),
                 ("شفت أختنا عند الدرج", "شفت أخونا عند الدرج")):
        h = pair_similarity_later(a, b)
        chk(f"gender_generalizes:{a[:16]}", h["score"] < 0.55, h)
    # نفس الشخص بالضمير نفسه إعادة لا تُحرس
    h = pair_similarity_later("ناديت جارنا من عند الباب فما رد",
                              "ناديت جارنا من قرب البوابة فما رد")
    chk("same_person_possessive_retake", h["score"] >= 0.55, h)
    # تعميم ة/صيغ/كانن بألفاظ أخرى
    for a, b in (("قعدت على الكنبة وطفيت الكشاف",
                  "جلست على الأريكة وأطفأت الفانوس"),
                 ("شلت البطانية عن السرير",
                  "رفعت اللحاف عن التخت"),
                 ("حطيت الكاس على الطاولة",
                  "وضعت الكوب فوق الميز")):
        h = pair_similarity_later(a, b)
        chk(f"concept_generalizes:{a[:16]}", h["score"] >= 0.55, h)
    # مؤنثات الأشخاص لا تندمج بمذكرها في المفاهيم
    chk("fem_person_not_merged",
        concepts_later("الجارة") != concepts_later("الجار")
        and concepts_later("المعلمة") != concepts_later("المعلم"),
        [concepts_later("الجارة"), concepts_later("الجار"),
         concepts_later("المعلمة"), concepts_later("المعلم")])
    # ضمير نا لا يؤكل بتنوين
    chk("pronoun_na_protected",
        _strip_tanwin_alif_later("جارنا بيتها شفنا قطا")
        == "جارنا بيتها شفنا قط",
        _strip_tanwin_alif_later("جارنا بيتها شفنا قطا"))
    # أزواج بوابة التالي المكشوفة: إصلاح كامل بلا تراجع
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
    nxt, hyb = _next(), _hybrid()
    gate_next = _load("later_gate_next", "بوابة-مرشح-hybrid-تالٍ.py")
    m_next = metrics(gate_next.GATE_PAIRS, nxt.pair_similarity_next)
    m_later = metrics(gate_next.GATE_PAIRS, pair_similarity_later)
    chk("exposed_next_gate_pairs_fixed",
        m_later["tp"] == 18 and m_later["fp"] == 0
        and m_later["fn"] == 0,
        {"next": m_next, "later": m_later})
    gate_hyb = _load("later_gate_hyb", "بوابة-تعميم-hybrid.py")
    m_h = metrics(gate_hyb.GATE_PAIRS, pair_similarity_later)
    chk("exposed_hybrid_gate_pairs_no_regression",
        m_h["tp"] == 12 and m_h["fp"] == 0 and m_h["fn"] == 0, m_h)
    v3, ret = hyb._v3(), hyb._retakes()
    pairs = [(a, b, t) for a, b, t in v3.HELDOUT_PAIRS]
    pairs += [(a, b, t) for a, b, g, t in ret.LABELED_PAIRS if g <= 6]
    m_tune_next = metrics(pairs, nxt.pair_similarity_next)
    m_tune_later = metrics(pairs, pair_similarity_later)
    chk("tuning_pairs_no_regression_vs_next",
        m_tune_later["tp"] >= m_tune_next["tp"]
        and m_tune_later["fp"] <= m_tune_next["fp"]
        and m_tune_later["fn"] <= m_tune_next["fn"],
        {"next": m_tune_next, "later": m_tune_later})
    # حارس دفقات: وحدة نقية بلا صوت
    spans = [{"type": "silence_trim", "start": 19.58, "end": 20.66,
              "proposed_cut": {"start": 19.83, "end": 20.41},
              "auto_delete": False, "action": "propose_cut",
              "note": ""},
             {"type": "silence_trim", "start": 10.5, "end": 13.72,
              "proposed_cut": {"start": 10.75, "end": 13.47},
              "auto_delete": False, "action": "propose_cut",
              "note": ""},
             {"type": "silence_trim", "start": 0.0, "end": 3.0,
              "proposed_cut": {"start": 0.25, "end": 2.75},
              "auto_delete": False, "action": "propose_cut",
              "note": ""}]
    islands = [{"start": 17.1, "end": 19.58},
               {"start": 20.66, "end": 20.96},
               {"start": 7.96, "end": 10.5},
               {"start": 13.72, "end": 15.56},
               {"start": 3.0, "end": 5.0}]
    bursts = [{"start": 20.08, "end": 20.16},
              {"start": 13.26, "end": 13.28},
              {"start": 1.5, "end": 1.6}]
    guarded, gmeta = _guard_silence_spans(spans, islands, bursts)
    chk("burst_near_island_downgraded_no_eat",
        guarded[0]["action"] == "propose_review"
        and guarded[0]["proposed_cut"]["end"] <= 20.06,
        guarded[0])
    chk("burst_before_island_trimmed",
        guarded[1]["action"] == "propose_cut"
        and guarded[1]["proposed_cut"]["end"] <= 13.11,
        guarded[1])
    chk("burst_mid_silence_not_crossed",
        not (guarded[2]["proposed_cut"]["start"] < 1.6
             and guarded[2]["proposed_cut"]["end"] > 1.5),
        guarded[2])
    # لا حذف آلي في الكشف
    sents = [{"start": 0.0, "end": 2.0,
              "text": "شفت جارنا واقفا عند المصعد"},
             {"start": 2.5, "end": 4.5,
              "text": "شفت جارتنا واقفة عند المصعد"}]
    det = detect_retakes_later(sents)
    chk("gender_plan_no_proposal", not det["proposals"], det)
    chk("no_auto_delete", not det["auto_delete"] and all(
        not p["auto_delete"] and p["needs_human_approval"]
        for p in det["proposals"] + det["review_flags"]))
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_next_gate_pairs": {"next": m_next,
                                        "later": m_later},
            "exposed_hybrid_gate_pairs": m_h,
            "tuning_pairs": {"next": m_tune_next,
                             "later": m_tune_later}}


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
            sents = sents.get("sentences") or sents.get("utterances") or []
        print(json.dumps(detect_retakes_later(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
