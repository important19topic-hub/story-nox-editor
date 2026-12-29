#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-السادس.py — مرشّح سادس فوق
مرشح-hybrid-الخامس.py. يصلح سبب فشل بوابته المحتجزة
التي صارت مكشوفة (17/18، فشلها الوحيد FP شديدة:
«شفت حصانا أبيض عند البئر / شفت حمارا أبيض عند البئر»
0.845) بمبدأ عام لا بحفظ الحالة:

المبدأ: تنوين نصب الخانات.
1) تطبيع صرفي قبل حارس الخانة: الاسم النكرة المنصوب
   المنوّن يُكتب بألف أخيرة (حصانًا=حصانا، كتابًا=كتابا،
   سكينًا=سكينا، مكانًا=مكانا، ساخنًا=ساخنا). التجذير
   القائم يقرأ «نا» الأخيرة ضميرًا فيقصّها: حصانا←حصا
   فتفوت خانة الحيوان (حصان)، وسكينا←سكي، ومكانا←مكا،
   وساخنا←ساخ؛ ويصادم جذورًا أخرى: كتابا←والد (خانة
   شخص!) وإنسانا←انس. العلاج عام: لكل كلمة منتهية
   بألف نكرة (بلا «ال») يُجرَّب جذعها بلا الألف، ولا
   يُستبدل بها إلا بدليل صرفي: الجذع مفهوم خانة معروف
   (حصان/كتاب/سكين/مكان/إنسان) أو مفهوم الكلمة مقصوص
   من مفهوم الجذع (ساخ/ساخن، مكا/مكان، اما/أمان) أو
   الجذع مفهوم نفسه والكلمة مصادمة لغيره (كتابا/والد).
   كلمات الألف الأصلية لا تُمسّ: كاميرا (جذعها كامير
   مفهومه امير لا خانة)، عصا/ورا/برا/هنا/دنيا، والضمير
   «نا» الفعلي (كتبنا جذعها كتبن لا خانة ولا مفهوم
   نفسه)، و«ها» (كتابها)، و«وا» الجمع. بعد التطبيع
   تلتقي صيغة النصب بالعارية والمؤنثة (حصانا=حصان،
   ساخنا=ساخنة) فلا FN من اختلاف الإعراب وحده.
2) حارس خانة نهائية بعد التطبيع الصرفي: على المفاهيم
   المطبّعة يُعاد حارس الاستبدال الموضعي (عضوان
   مختلفان من خانة واحدة في إطار مشترك يسقّفان عند
   0.50)، ويُستكمل بحارس أحادي الجانب مقيد بتنوين
   النصب: إن كان أحد العضوين المختلفين المحاذيين
   عضو خانة معروفًا وكانت صيغته أو صيغة مقابله منصوبة
   منوّنة بألف (دليل صرفي لا مجرد ألف أصلية)، فالموضع
   موضع خانة والاستبدال حدث مختلف ولو غاب المقابل عن
   معجم الخانات (تمرا/عسلا: تمر تُقرأ مرور فتغيب عن
   الطعام، وعسل عضوها). المرادف الكانن يلتقي قبل
   الحارس فلا يُعاقَب (جواد/فرس=حصان، ظبي=غزال،
   ماعز=عنز، أفعى/ثعبان=حية، هاتف=جوال، مصباح/فانوس
   =نور).
3) إكمال معجم خانات بأعضاء يومية واضحة كانت غائبة
   فلا يحرسها أي تطبيع (غزال/صقر/نسر/قرد/فيل حيوانًا،
   سيف/رمح/منشار/مطرقة شيئًا، بيت/درج/مدخل مكانًا،
   إنسان/فتى شخصًا، تفاح/موز/عنب طعامًا، مكان/زمان)
   بصيغ مفاهيمها بعد التجذير، مع كانن مرادفاتها
   الصريحة أعلاه. هذا إكمال معجم عام لا حفظ أزواج.
كل إصلاحات الخامس المكشوفة محفوظة (كانن أماكن/اتجاه،
استرجاع أشياء خام، تضاد اتجاه، اعتراض تحضير) لأن
السادس طبقة فوقه يعيد تقييم المفاهيم المطبّعة ولا
يخفض حارسًا قائمًا. المحاذاة وقص الصمت مكوّنا الخامس
كما هما بوسم سادس، وتفحصهما بوابة محتجزة جديدة تمامًا.
كل النواتج اقتراحات قص فقط: auto_delete=False و
auto_apply=False واعتماد بشري، إبقاء المحاولة الأخيرة،
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
لا يُفرض افتراضيًا مهما كانت نتيجة بوابته؛ الدمج في
برنامج.py أمر اختياري صريح --opt-in فقط.
حدود: معجم خانات/مرادفات يدوي بلا تضمين دلالي، تنوين
ة/ى/ء لا ألف له فيعتمد على التجذير القائم، اسم منصوب
غائب عن المعجم بمقابل غائب أيضًا قد يفلت، فورمانت
مركّب لا راوٍ بشري، لا سماع بشري ولا فحص هاتف، غير
جاهز لاعتماد نشر.
واجهة: pair_similarity_sixth / detect_retakes_sixth /
align_sixth / propose_silence_sixth / concepts_sixth /
run_tests. CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_sixth", "detect_retakes_sixth",
           "align_sixth", "propose_silence_sixth",
           "concepts_sixth", "run_tests", "main"]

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


def _fifth():
    return _load("sixth_fifth", "مرشح-hybrid-الخامس.py")


# =====================================================================
# 1) كانن مرادفات صريحة + إكمال معجم الخانات
# =====================================================================
_SIXTH_SYN = {
    # مرادفات حيوان صريحة تلتقي قبل حارس الخانة
    "جواد": "حصان", "ظبي": "غزال", "ماعز": "عنز",
    "افع": "حيه",
    # إنسان تُجزَّع نسان؛ فتى مرادف شاب القائم
    "نسان": "انسان", "فتي": "شاب",
}

# أعضاء خانات يومية واضحة غائبة عن معجم الخامس، بصيغة
# مفهومها بعد التجذير (زرافة=زراف، سحلية=سحل، ليمون=ليم…)
_SLOT_ADD = {
    "حيوان": {"غزال", "صقر", "نسر", "قرد", "فيل", "زراف",
              "خنزير", "سحل", "كبش", "تيس", "مهر"},
    "شيء": {"سيف", "رمح", "درع", "سهم", "قوس", "فاس",
            "منشار", "مطرق", "مسمار"},
    "مكان": {"بيت", "درج", "مدخل", "مخرج", "مكان"},
    "شخص": {"انسان"},
    "طعام": {"تفاح", "موز", "عنب", "ليم", "رتقال", "طيخ",
             "خيار", "طماطم", "طاطس", "ارز"},
    "زمن": {"زمان"},
}

_SLOT_SIXTH = None


def _slots_sixth():
    global _SLOT_SIXTH
    if _SLOT_SIXTH is None:
        fifth = _fifth()
        classes = {cls: {_SIXTH_SYN.get(m, m) for m in members}
                   for cls, members in fifth._slots_fifth().items()}
        for cls, members in _SLOT_ADD.items():
            classes.setdefault(cls, set()).update(members)
        for cls in list(classes):
            classes[cls] |= {m + "ه" for m in list(classes[cls])
                             if not m.endswith("ه") and len(m) >= 2}
        _SLOT_SIXTH = classes
    return _SLOT_SIXTH


def _slot_members_all():
    out = set()
    for members in _slots_sixth().values():
        out |= members
    return out


def _base_concepts(text):
    """مفاهيم الخامس + كانن السادس، بلا تطبيع تنوين بعد."""
    return [_SIXTH_SYN.get(c, c)
            for c in _fifth().concepts_fifth(text)]


# =====================================================================
# 2) تطبيع تنوين النصب: ألف النكرة المنصوبة قبل التجذير
# =====================================================================
# كلمات ألفها أصلية لا تنوين نصب: ظرف/ضمير/اسم مقصور/دخيل.
# قائمة مغلقة صغيرة؛ غيرها يُحسم بالدليل الصرفي لا بالقائمة.
_ALIF_ORIGINAL = {
    "ورا", "برا", "هنا", "دنيا", "عصا", "كاميرا", "انا",
    "هذا", "اذا", "ماذا", "لماذا", "كيفا", "معا", "يا",
    "ما", "لا", "الا", "حتى", "لدى", "متى", "اولا",
}


def _norm_token(tok):
    return _fifth()._norm_token(tok)


def _accusative_stem(tok):
    """جذع صيغة النصب المنوّنة إن دلّ الدليل الصرفي عليها.

    يرجع الجذع (بلا ألف التنوين) أو None. الدليل واحد من:
    الجذع مفهوم خانة معروف، أو مفهوم الكلمة مقصوص من
    مفهوم الجذع، أو الجذع مفهوم نفسه والكلمة مصادمة.
    """
    t = _norm_token(tok)
    if len(t) < 3 or not t.endswith("ا"):
        return None
    if t.startswith("ال") and len(t) > 3:
        return None                    # المعرفة لا تنوّن
    if t in _ALIF_ORIGINAL or t.endswith(("وا", "ها")):
        return None                    # جمع/ضمير ها لا تنوين
    stem = t[:-1]
    if len(stem) < 2:
        return None
    tok_c = _base_concepts(t)
    stem_c = _base_concepts(stem)
    if not stem_c or tok_c == stem_c:
        return None                    # لا فرق: قلما/قلم، جدا/جد
    members = _slot_members_all()
    if any(c in members for c in stem_c):
        return stem                    # حصانا/كتابا/سكينا/مكانا
    for tc in tok_c:
        for sc in stem_c:
            if tc != sc and sc.startswith(tc) \
                    and len(sc) - len(tc) <= 2:
                return stem            # ساخ/ساخن، مكا/مكان، اما/امان
    if stem in stem_c and not any(c in members for c in tok_c):
        return stem                    # جذع مفهوم نفسه وكلمة مصادمة
    return None


def _is_tanwin_form(tok):
    """دليل صيغة نصب منوّنة بألف في الكلمة الخام.

    أوسع من _accusative_stem: يكفي أن تكون ألفًا نكرة
    ليست أصلية ولا ضميرًا، لأن الحارس الأحادي يحتاج
    دليل الموضع المنصوب ولو غاب الجذع عن المعجم
    (تمرا). «نا» الأخيرة لا تُقبل إلا بدليل الجذع حتى
    لا تُقرأ ضمير الفعل (كتبنا) تنوينًا.
    """
    t = _norm_token(tok)
    if len(t) < 4 or not t.endswith("ا"):
        return False
    if t.startswith("ال") and len(t) > 3:
        return False
    if t in _ALIF_ORIGINAL or t.endswith(("وا", "ها")):
        return False
    if t.endswith("نا"):
        return _accusative_stem(tok) is not None
    return True


def concepts_sixth(text):
    """مفاهيم الخامس بعد تطبيع تنوين النصب وكانن السادس."""
    fifth = _fifth()
    ret = fifth._after()._hybrid()._retakes()
    toks = ret.tokens(text)
    if not toks:
        return _base_concepts(text)
    rebuilt = []
    for tok in toks:
        stem = _accusative_stem(tok)
        rebuilt.append(stem if stem else tok)
    return _base_concepts(" ".join(rebuilt))


def _token_concept_map(text):
    """مفهوم مطبّع ← أول كلمة خام أنتجته (لدليل التنوين)."""
    fifth = _fifth()
    ret = fifth._after()._hybrid()._retakes()
    out = {}
    for tok in ret.tokens(text):
        for c in concepts_sixth(tok):
            out.setdefault(c, tok)
    return out


def _aligned_slot_sixth(la, lb, da, db, text_a, text_b):
    """حارس خانة نهائية على المفاهيم المطبّعة.

    يرجع (خانة, عضو_أ, عضو_ب, نوع) حيث النوع «خانة»
    لعضوين من خانة واحدة، أو «تنوين-أحادي» لعضو خانة
    معروف يقابله مفهوم مختلف في موضع منصوب منوّن.
    """
    la_i = {c: i for i, c in enumerate(la)}
    lb_i = {c: i for i, c in enumerate(lb)}
    for cls, members in _slots_sixth().items():
        for x in da & members:
            for y in db & members:
                if abs(la_i[x] - lb_i[y]) <= 1:
                    return cls, x, y, "خانة"
    members = _slot_members_all()
    map_a = _token_concept_map(text_a)
    map_b = _token_concept_map(text_b)
    for x in da:
        for y in db:
            if abs(la_i[x] - lb_i[y]) > 1:
                continue
            if x not in members and y not in members:
                continue
            raw_a, raw_b = map_a.get(x, ""), map_b.get(y, "")
            if _is_tanwin_form(raw_a) or _is_tanwin_form(raw_b):
                cls = next((c for c, ms in _slots_sixth().items()
                            if x in ms or y in ms), "خانة")
                return cls, x, y, "تنوين-أحادي"
    return None


# =====================================================================
# 3) تشابه الزوج السادس
# =====================================================================
def pair_similarity_sixth(text_a, text_b):
    fifth = _fifth()
    aft = fifth._after()
    base = fifth.pair_similarity_fifth(text_a, text_b)
    la, lb = concepts_sixth(text_a), concepts_sixth(text_b)
    ca, cb = set(la), set(lb)
    shared = ca & cb
    da, db = ca - cb, cb - ca
    contain = len(shared) / min(len(ca), len(cb)) if ca and cb else 0.0
    dice = 2 * len(shared) / (len(ca) + len(cb)) if (ca or cb) else 0.0
    concept_score = 0.6 * dice + 0.4 * contain
    incomplete = base.get("incomplete_first", False)
    slot = _aligned_slot_sixth(la, lb, da, db, text_a, text_b) \
        if da and db and contain >= 0.45 and len(shared) >= 2 \
        else None
    antonym = fifth._direction_antonym(ca, cb) \
        if contain >= 0.45 and len(shared) >= 2 else None
    gender = [g for g in base.get("guards", [])
              if "مؤنث/مذكر" in g]
    cont_guards = [g for g in base.get("guards", [])
                   if g.startswith("تكملة")]
    severe, stale_notes, _h = aft._severe_after(
        text_a, text_b, ca, cb,
        slot_after=slot[:3] if slot else None)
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
                    "تطابق مفاهيم سادسة مطبّعة التنوين شبه تام بلا "
                    f"حارس باقٍ: dice={dice:.2f} "
                    f"contain={contain:.2f}")
        elif concept_score > score:
            raised = min(1.0, 0.5 * score + 0.5 * concept_score + 0.08)
            if raised > score:
                score = raised
                notes.append(
                    f"مفاهيم سادسة: dice={dice:.2f} "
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
        cls, x, y, kind = slot
        score = min(score, 0.50)
        if kind == "خانة":
            guards.append(
                f"استبدال خانة {cls} موضعي بعد تطبيع تنوين "
                f"النصب (مفاهيم سادسة): {x} مقابل {y} — حدث "
                "مختلف رغم تشابه الإطار")
        else:
            guards.append(
                f"حارس خانة نهائية أحادي بتنوين نصب: موضع "
                f"{cls} فيه {x} مقابل {y} المنصوب المنوّن — "
                "استبدال خانة ولو غاب المقابل عن المعجم")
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
    return {"score": round(score, 4), "score_fifth": base["score"],
            "score_after": base["score_after"],
            "score_later": base["score_later"],
            "score_hybrid": base["score_hybrid"],
            "dice_sixth": round(dice, 4),
            "containment_sixth": round(contain, 4),
            "concepts_a": la, "concepts_b": lb,
            "shared_concepts": sorted(shared),
            "diff_a": sorted(da), "diff_b": sorted(db),
            "incomplete_first": incomplete,
            "notes": notes, "guards": guards,
            "guards_fifth": base.get("guards", []),
            "severe_penalty": severe or bool(guards),
            "prefix_incomplete": base.get("prefix_incomplete", False),
            "auto_delete": False, "auto_apply": False}


# =====================================================================
# 4) كشف محاولات سادس (اعتراض تحضير الخامس كما هو)
# =====================================================================
def detect_retakes_sixth(sentences, max_gap=6.0, likely=0.55,
                         review=0.42):
    """اقتراحات قص محاولات سادسة. لا حذف/تطبيق آلي؛ تُبقى
    الأخيرة، والاعتراض الوسطى يُراجع مع القص لا يُقص وحده."""
    fifth = _fifth()
    aft = fifth._after()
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
                "auto_apply": False,
                "needs_human_approval": True,
                "sixth_candidate": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    for i in range(len(sents) - 2):
        mid = sents[i + 1]["text"]
        if fifth._is_interjection_fifth(mid) \
                or v3._is_interjection(mid, ret):
            pairs.append((i, i + 2))
        elif len(ret.tokens(mid)) <= 3:
            sim = pair_similarity_sixth(sents[i]["text"],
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
        sim = pair_similarity_sixth(a["text"], b["text"])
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
                "سادس)؛ تُبقى الأخيرة"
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
                p["auto_apply"] = False
                p["needs_human_approval"] = True
                p["sixth_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "sixth_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def align_sixth(script_text, samples, anchors=None, sr=16000):
    """محاذاة الخامس كما هي بوسم سادس."""
    words, meta = _fifth().align_fifth(
        script_text, samples, anchors=anchors, sr=sr)
    return words, {**meta, "sixth_candidate": True,
                   "component": "align_fifth"}


def propose_silence_sixth(samples, sr=16000, min_silence=0.9,
                          keep=0.25):
    """قص صمت الخامس المحروس كما هو بوسم سادس وبلا تطبيق آلي."""
    spans, meta = _fifth().propose_silence_fifth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    for span in spans:
        if isinstance(span, dict):
            span["auto_delete"] = False
            span["auto_apply"] = False
            span["needs_human_approval"] = True
    return spans, {**meta, "sixth_candidate": True,
                   "component": "propose_silence_fifth",
                   "auto_delete": False, "auto_apply": False}


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: بوابة الخامس المكشوفة
# وبوابات سابقة مكشوفة وأزواج ضبط وأمثلة تعميم تنوين؛
# لا بيانات البوابة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    fifth = _fifth()
    # فشل بوابة الخامس المكشوف الوحيد يُصلح بالمبدأ العام
    h = pair_similarity_sixth("شفت حصانا أبيض عند البئر",
                              "شفت حمارا أبيض عند البئر")
    chk("exposed_fifth_severe_fp_fixed",
        h["score"] < 0.55 and h["guards"]
        and h["score_fifth"] >= 0.55, h)
    # تطبيع التنوين: صيغة النصب تلتقي بالعارية/المؤنثة
    for a, b in (("شفت حصانا أبيض عند البئر",
                  "لمحت حصان أبيض قرب البئر"),
                 ("لقيت كتابا قديما في الدرج",
                  "وجدت كتاب قديم داخل الدرج"),
                 ("حملت سكينا حادة وطلعت",
                  "شلت سكين حاد وخرجت"),
                 ("وقفت مكانا ضيقا عند الباب",
                  "توقفت مكان ضيق قرب الباب"),
                 ("شفت إنسانا غريبا عند السوق",
                  "لمحت إنسان غريب قرب السوق"),
                 ("شربت شايا ساخنا مع الفطور",
                  "شربت شاي ساخن مع الفطور")):
        h = pair_similarity_sixth(a, b)
        chk(f"tanwin_same_noun_meets:{a[:18]}",
            h["score"] >= 0.55, h)
    # استبدال خانة منصوب منوّن عبر خانات مختلفة = شديد
    for a, b in (("شفت غزالا أبيض عند البركة",
                  "شفت صقرا أبيض عند البركة"),
                 ("حملت سيفا قديما وطلعت",
                  "حملت رمحا قديما وطلعت"),
                 ("دخلت بيتا مهجورا آخر الليل",
                  "دخلت كهفا مهجورا آخر الليل"),
                 ("قابلت رجلا غريبا عند السوق",
                  "قابلت شيخا غريبا عند السوق"),
                 ("أكلت تفاحا أحمر بعد العشاء",
                  "أكلت موزا أحمر بعد العشاء"),
                 ("ركبت قطارا سريعا إلى المدينة",
                  "ركبت باصا سريعا إلى المدينة"),
                 ("أكلت تمرا حلوا بعد الفطور",
                  "أكلت عسلا حلوا بعد الفطور"),
                 ("لقيت كتابا قديما في الدرج",
                  "لقيت دفترا قديما في الدرج")):
        h = pair_similarity_sixth(a, b)
        chk(f"tanwin_slot_substitution:{a[:18]}",
            h["score"] < 0.55 and h["guards"], h)
    # مرادف كانن منصوب لا يُعاقَب
    for a, b in (("شفت حصانا أبيض عند البئر",
                  "لمحت جوادا أبيض قرب البئر"),
                 ("شفت غزالا أبيض عند البركة",
                  "لمحت ظبيا أبيض قرب البركة"),
                 ("حطيت جوالا جديدا في جيبي",
                  "وضعت هاتفا جديدا داخل جيبي"),
                 ("شلت مصباحا قديما من الرف",
                  "رفعت فانوسا قديما من الرف")):
        h = pair_similarity_sixth(a, b)
        chk(f"tanwin_synonym_meets:{a[:18]}",
            h["score"] >= 0.55, h)
    # ألف أصلية/ضمير لا تُقرأ تنوينًا ولا تُشوَّه
    chk("alif_original_untouched",
        concepts_sixth("حطيت الكاميرا ورا الباب")
        == _base_concepts("حطيت الكاميرا ورا الباب")
        and _accusative_stem("كتبنا") is None
        and _accusative_stem("كتابها") is None
        and not _is_tanwin_form("ورا")
        and not _is_tanwin_form("كتبنا"),
        concepts_sixth("حطيت الكاميرا ورا الباب"))
    h = pair_similarity_sixth("حطيت الصندوق ورا الباب وجلست",
                              "وضعت الصندوق خلف الباب وقعدت")
    chk("direction_synonym_still_meets", h["score"] >= 0.55, h)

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

    # بوابة الخامس المكشوفة: أزواج وخطط قبل/بعد
    gate_fifth = _load("sixth_gate_fifth",
                       "بوابة-مرشح-hybrid-الخامس.py")
    m_fifth = metrics(gate_fifth.GATE_PAIRS,
                      fifth.pair_similarity_fifth)
    m_sixth = metrics(gate_fifth.GATE_PAIRS, pair_similarity_sixth)
    chk("exposed_fifth_gate_pairs_fixed",
        m_sixth["tp"] == 18 and m_sixth["fp"] == 0
        and m_sixth["fn"] == 0 and m_sixth["severe_fp"] == 0,
        {"fifth": m_fifth, "sixth": m_sixth})
    plan_metrics = {}
    for name, spec in gate_fifth.GATE_PLANS.items():
        det = detect_retakes_sixth(plan_sents(spec))
        proposed = sorted(p["first_index"]
                          for p in det["proposals"])
        expected = [i for i, (_t, label, _g)
                    in enumerate(spec["plan"])
                    if label == "propose_cut_retake"]
        plan_metrics[name] = {"expected": expected,
                              "proposed": proposed}
        chk(f"exposed_fifth_plan_fixed:{name}",
            proposed == expected, plan_metrics[name])
    # بوابات مكشوفة سابقة: بلا تراجع
    exposed = {}
    for name, fn_file in (("hybrid", "بوابة-تعميم-hybrid.py"),
                          ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
                          ("later", "بوابة-مرشح-hybrid-لاحق.py"),
                          ("after",
                           "بوابة-مرشح-hybrid-بعد-اللاحق.py")):
        g = _load(f"sixth_gate_{name}", fn_file)
        exposed[name] = metrics(g.GATE_PAIRS, pair_similarity_sixth)
        chk(f"exposed_{name}_gate_no_regression",
            exposed[name]["fp"] == 0 and exposed[name]["fn"] == 0,
            exposed[name])
    hyb = fifth._after()._hybrid()
    v3, ret = hyb._v3(), hyb._retakes()
    pairs = [(a, b, t) for a, b, t in v3.HELDOUT_PAIRS]
    pairs += [(a, b, t) for a, b, g, t in ret.LABELED_PAIRS
              if g <= 6]
    m_tune_fifth = metrics(pairs, fifth.pair_similarity_fifth)
    m_tune_sixth = metrics(pairs, pair_similarity_sixth)
    chk("tuning_pairs_no_regression_vs_fifth",
        m_tune_sixth["tp"] >= m_tune_fifth["tp"]
        and m_tune_sixth["fp"] <= m_tune_fifth["fp"]
        and m_tune_sixth["fn"] <= m_tune_fifth["fn"],
        {"fifth": m_tune_fifth, "sixth": m_tune_sixth})
    det = detect_retakes_sixth(plan_sents(
        gate_fifth.GATE_PLANS["ورشة-النجار"]))
    chk("no_auto_delete_or_apply",
        not det["auto_delete"] and not det["auto_apply"] and all(
            not p["auto_delete"] and not p["auto_apply"]
            and p["needs_human_approval"]
            for p in det["proposals"] + det["review_flags"]))
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_fifth_gate_pairs": {"fifth": m_fifth,
                                         "sixth": m_sixth},
            "exposed_fifth_gate_plans": plan_metrics,
            "exposed_prev_gates": exposed,
            "tuning_pairs": {"fifth": m_tune_fifth,
                             "sixth": m_tune_sixth}}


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
        print(json.dumps(detect_retakes_sixth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
