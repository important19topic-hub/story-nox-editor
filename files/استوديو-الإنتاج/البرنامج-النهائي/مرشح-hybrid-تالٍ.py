#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-تالٍ.py — مرشّح تالٍ فوق hybrid-محاذاة-وكشف.py
يصلح أخطاء بوابة hybrid الثلاثة الموثقة بمبادئ عامة، لا بحفظ حالات:

الأخطاء (بوابة-تعميم-hybrid، 26/28، FP=2 وشديدة=1 وFN=1):
1) FP شديدة «شفت كلبا أسود… / شفت قطا أسود…» (0.9178):
   التجذير يجرّد «كلبا» إلى «كلب» لكن «قطا» تبقى «قطا» فلا تدخل
   فئة الحيوان في حارس استبدال الخانة.
   المبدأ: نزع ألف تنوين النصب من آخر الكلمة قبل التجذير/المفاهيم
   (قطا←قط، حصانا←حصان، جملا←جمل، سوارا←سوار…) مع استثناء
   كلمات وظيفية تنتهي بألف أصلية، ثم حارس خانة موضعي: فروق من
   نفس الفئة الدلالية في موضع محاذٍ داخل الإطار المشترك = حدث
   مختلف يُسقّف عند 0.50 مهما تشابه الإطار.
2) FP تكملة «وصلت باب البيت ووقفت / …ثم سمعت صراخا…» (0.7225):
   خريطة مرادفات hybrid تدمج «وصول» (وصلت=وصلتُ مكانًا) في
   «سمع» (وصلني صوت=سمعت) فينهار فعلان مختلفان في مفهوم واحد
   ويُرفع الزوج بالمرادفات فوق عقوبة تكملة v3.
   المبادئ: (أ) فكّ التباس «وصول» سياقيًا: وصول يليه مفهوم صوت
   = سماع، وغيره = وصول/حضور؛ (ب) حارس تكملة تسلسلية: أولى تامة
   + علامة تسلسل جديدة في الثانية (ثم/بعدها/بعدين/عقبها…) +
   محتوى حدثي جديد بعدها = تكملة قصة تُسقّف عند 0.50 ولا يرفعها
   تشابه الإطار؛ (ج) تكملة بلا علامة: أولى تامة محتواة كليًا
   وذيل حدثي طويل جديد يُسقّف عند 0.52.
3) FN «فتحت حقيبتي ولقيت / فتحت شنطتي ووجدت مفتاحا صغيرا» (0.50):
   «حقيبة/شنطة» مرادف لهجي غائب، وحارس الخانة خلط مفعول الإكمال
   في الذيل (مفتاح) باستبدال داخل الإطار.
   المبادئ: (أ) مرادفات لهجية عامة موسعة (حقيبة/شنطة، صندوق/علبة،
   سكّر/قفّل، حطّ/وضع، شال/رفع، حصل/وجد، فانوس/مصباح… بأشكال
   مفاهيمها بعد التجذير)؛ (ب) حارس الخانة موضعي فقط: مفهوم في
   ذيل إكمال بعد طول الأولى ليس استبدالًا؛ (ج) أولى مقطوعة تنتهي
   بفعل متعدٍّ ينتظر مفعولًا (لقيت/وجدت/شفت/سمعت…) وبادئة مفاهيم
   محاذاة بالمرادفات في الثانية الأكمل = محاولة مكتملة تُرفع
   إلى 0.62 ما لم يوجد استبدال خانة محاذٍ أو عقوبة شديدة أخرى
   (نفي/أرقام/شخص/تضاد).

المحاذاة وقص الصمت: مكوّنا hybrid كما هما (نجحا في بوابته:
MAE 0.052 وصمت 12/12) يُعاد تصديرهما بوسم المرشح التالي،
وتفحصهما بوابة محتجزة جديدة لعدم التراجع على بيانات جديدة.

كل النواتج اقتراحات قص فقط: auto_delete=False واعتماد بشري،
إبقاء المحاولة الأخيرة، لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع. لا يُفرض هذا المرشح افتراضيًا إلا إن نجح
بوابة-مرشح-hybrid-تالٍ.py المحتجزة الجديدة؛ الدمج للمنسق.
حدود: معجم يدوي بلا تضمين دلالي، فورمانت مركّب لا راوٍ بشري،
لا سماع بشري ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_next / detect_retakes_next /
align_next / propose_silence_next / concepts_next / run_tests
CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_next", "detect_retakes_next",
           "align_next", "propose_silence_next", "concepts_next",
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


def _hybrid():
    return _load("next_hybrid", "hybrid-محاذاة-وكشف.py")


# =====================================================================
# 1) طبقة مفاهيم المرشح التالي
# =====================================================================
# كلمات تنتهي بألف أصلية لا ألف تنوين: لا تُنزع
_ALIF_EXCEPTIONS = {"انا", "هذا", "هذي", "ذا", "ما", "لا", "اذا",
                    "كذا", "اما", "لولا", "هيا", "دنيا", "عليا",
                    "رضا", "عصا", "فتى", "هدى", "موسى", "عيسى"}


def _strip_tanwin_alif(text):
    """نزع ألف تنوين النصب من آخر كل كلمة قبل التجذير.

    «قطا»←«قط» و«حصانا»←«حصان» و«جملا»←«جمل» و«سوارا»←«سوار»
    و«نورا»←«نور» و«أبدا»←«أبد»؛ الكلمات الوظيفية بألف أصلية
    مستثناة. مبدأ صرفي عام لا قائمة حالات."""
    out = []
    for tok in str(text).split():
        core = tok.strip(".,!?؟،؛:\"'()«»-—…")
        if len(core) >= 3 and core.endswith("ا") \
                and core not in _ALIF_EXCEPTIONS:
            tok = tok.replace(core, core[:-1], 1)
        out.append(tok)
    return " ".join(out)


# مرادفات لهجية/عامة إضافية بأشكال المفاهيم بعد تجذير القائم/v3
# (حقيب=حقيبة، شنط=شنطة، علب=علبة، انوس=فانوس، ستان=بستان…)
_EXTRA_SYN = {
    "شنط": "حقيب", "علب": "صندوق", "انوس": "نور",
    "سكر": "اقفل", "حط": "وضع", "شال": "ارفع",
    "حصل": "وجد", "صحت": "نداء", "صاح": "نداء",
    "ضيع": "قريه", "ستان": "حديق", "جيت": "وصول",
    "جا": "وصول", "اتى": "وصول", "ناول": "اخذ",
    "مسك": "اخذ", "امسك": "اخذ", "طالع": "نظر",
    "شاف": "رؤيه", "لمح": "رؤيه", "دكان": "دكان",
    "محفظ": "حقيب", "كيس": "كيس",
}
# مفاهيم صوت: «وصول» قبلها = سماع (وصلني صوت/همس/صراخ)
_SOUND_CONCEPTS = {"صوت", "همس", "صراخ", "طرق", "نباح", "حس"}


def concepts_next(text):
    """مفاهيم المرشح التالي: نزع تنوين + مفاهيم v3 + مرادفات
    hybrid (بلا دمج «وصول» في «سمع») + مرادفات إضافية + فك
    التباس «وصول» سياقيًا."""
    hyb = _hybrid()
    v3 = hyb._v3()
    clean = _strip_tanwin_alif(text)
    raw = v3.concepts_v3(clean)
    synmap = dict(hyb._SYNMAP)
    synmap.pop("وصول", None)  # لا دمج وصول/سمع: التباس سياقي
    out = []
    for i, c in enumerate(raw):
        if c == "وصول":
            nxt = raw[i + 1:i + 3]
            c = "سمع" if any(x in _SOUND_CONCEPTS for x in nxt) \
                else "وصول"
            out.append(c)
            continue
        c = synmap.get(c, c)
        c = _EXTRA_SYN.get(c, c)
        out.append(c)
    return out


# فئات خانة دلالية: فئات hybrid بعد تطبيع مفاهيمها بطبقة المرشح
# + أعضاء عامة بأشكال مفاهيمها (سوار/وسادة/شنطة بعد التطبيع…)
def _slot_classes_next():
    hyb = _hybrid()
    classes = {}
    for cls, members in hyb._SLOT_CLASSES.items():
        norm = set()
        for m in members:
            mm = _EXTRA_SYN.get(m, m)
            norm.add(mm)
        classes[cls] = norm
    classes["شيء"] |= {"سوار", "وساده", "حقيب", "صندوق", "كيس",
                        "رسال", "خاتم", "مفتاح", "سكي"}
    classes["حيوان"] |= {"كلب", "قط", "حصان", "جمل", "ذيب",
                          "ثعلب", "غراب", "بومه", "حيه", "عقرب"}
    classes["مكان"] |= {"دكان", "زقاق", "ممر", "سوق"}
    return classes


_SLOT_NEXT = None


def _slots():
    global _SLOT_NEXT
    if _SLOT_NEXT is None:
        _SLOT_NEXT = _slot_classes_next()
    return _SLOT_NEXT


# أفعال متعدية إن انتهت بها الأولى فهي مقطوعة تنتظر مفعولًا
_DANGLING_NEXT = {"شف", "شاف", "سمع", "لقي", "وجد", "جدت", "قال",
                  "مسك", "فتح", "نادي", "ناد", "لمح", "حصل",
                  "اخذ", "شال", "وضع", "حط", "راي"}
_CONNECTORS = {"و", "ثم", "في", "علي", "من", "الي", "لما",
               "عشان", "حتي", "ان", "أن", "بس", "لكن", "عند"}
_SEQ_MARKERS = ("ثم", "بعدها", "بعدين", "عقبها", "عقب", "تاليا",
                "بعد ذلك", "وبعدين", "وبعدها", "ثم بعد")


def _incomplete_first(text_a, hyb_result):
    hyb = _hybrid()
    ret = hyb._retakes()
    raw = str(text_a).strip()
    if raw.endswith(("—", "…", "...", "ـ", "-")):
        return True
    if hyb_result.get("prefix_incomplete"):
        return True
    if any("مقطوعة" in c for c in hyb_result.get("cues_v3", [])):
        return True
    toks = ret.tokens(_strip_tanwin_alif(text_a))
    if not toks:
        return False
    last = toks[-1]
    return last in _CONNECTORS or ret.stem(last) in _DANGLING_NEXT \
        or last in _DANGLING_NEXT


def _aligned_slot_substitution(la, lb, da, db):
    """استبدال خانة موضعي: مفهوما فئة واحدة في موضع محاذٍ
    (|فرق الموضع|<=1) وداخل طول الأولى، لا في ذيل إكمال بعدها."""
    for cls, members in _slots().items():
        xa = [x for x in da & members]
        xb = [x for x in db & members]
        for x in xa:
            for y in xb:
                ix, iy = la.index(x), lb.index(y)
                if abs(ix - iy) <= 1 and iy < len(la):
                    return cls, x, y
    return None


def pair_similarity_next(text_a, text_b):
    """تشابه المرشح التالي فوق hybrid بالمبادئ الأربعة أعلاه.
    يعيد score + score_hybrid + notes/guards معلنة."""
    hyb = _hybrid()
    h = hyb.pair_similarity_hybrid(text_a, text_b)
    la, lb = concepts_next(text_a), concepts_next(text_b)
    ca, cb = set(la), set(lb)
    shared = ca & cb
    da, db = ca - cb, cb - ca
    contain = len(shared) / min(len(ca), len(cb)) if ca and cb else 0.0
    dice = 2 * len(shared) / (len(ca) + len(cb)) if (ca or cb) else 0.0
    incomplete = _incomplete_first(text_a, h)
    slot = _aligned_slot_substitution(la, lb, da, db) \
        if da and db and contain >= 0.45 and len(shared) >= 2 \
        else None
    # عقوبات hybrid الشديدة غير حارس خانة ذيلي/غير محاذٍ تبقى حارسة
    other_guards = [g for g in h.get("guards", [])
                    if not g.startswith("استبدال خانة")]
    severe_other = bool(other_guards) or (
        h.get("severe_penalty") and not h.get("guards"))
    score = h["score"]
    notes, guards = [], []
    # رفع بالمرادفات المطبعة: فروق صغيرة وبلا شديدة أخرى
    if not severe_other and not slot and len(da) <= 3 \
            and len(db) <= 3 and ca and cb:
        concept_score = 0.6 * dice + 0.4 * contain
        if concept_score > score:
            raised = min(1.0, 0.5 * score + 0.5 * concept_score + 0.08)
            if raised > score:
                score = raised
                notes.append(
                    f"مفاهيم مطبعة/مرادفات: dice={dice:.2f} "
                    f"contain={contain:.2f}")
    # أولى مقطوعة + بادئة محاذاة + ثانية أكمل = محاولة مكتملة
    if incomplete and len(lb) > len(la) and la and not slot \
            and not severe_other:
        head = lb[:len(la)]
        match = sum(1 for x, y in zip(la, head) if x == y) / len(la)
        if match >= 0.66 and len(shared) >= 2:
            if score < 0.62:
                score = 0.62
            notes.append(
                f"أولى مقطوعة بفعل متعدٍّ وبادئة محاذاة "
                f"{match:.2f} وثانية أكمل: محاولة مكتملة")
    # حارس استبدال خانة موضعي بعد نزع التنوين
    restart = any(t in _hybrid()._v3().RESTART_MARKERS
                  for t in _hybrid()._retakes().tokens(text_b)[:3])
    if slot and not incomplete and not restart:
        cls, x, y = slot
        score = min(score, 0.50)
        guards.append(
            f"استبدال خانة {cls} موضعي بعد نزع التنوين: {x} "
            f"مقابل {y} — حدث مختلف رغم تشابه الإطار")
    # حارس تكملة تسلسلية بعلامة جديدة في الثانية
    toks_a = _hybrid()._retakes().tokens(text_a)
    toks_b = _hybrid()._retakes().tokens(text_b)
    if not incomplete and contain >= 0.4 and len(shared) >= 2:
        for marker in _SEQ_MARKERS:
            mtoks = marker.split()
            in_a = any(toks_a[i:i + len(mtoks)] == mtoks
                       for i in range(len(toks_a)))
            pos = next((i for i in range(len(toks_b))
                        if toks_b[i:i + len(mtoks)] == mtoks), None)
            if pos is not None and not in_a:
                tail_text = " ".join(toks_b[pos + len(mtoks):])
                tail_new = set(concepts_next(tail_text)) - ca
                if len(tail_new) >= 2:
                    score = min(score, 0.50)
                    guards.append(
                        f"تكملة تسلسلية: علامة «{marker}» جديدة "
                        f"ومحتوى حدثي بعدها {sorted(tail_new)} "
                        "والأولى تامة — تكملة قصة لا إعادة")
                    break
    # حارس تكملة بلا علامة: أولى تامة محتواة وذيل حدثي طويل
    if not incomplete and contain >= 0.99 and len(db) >= 4 \
            and len(lb) >= 1.6 * max(len(la), 1) and len(la) >= 3:
        score = min(score, 0.52)
        guards.append(
            f"تكملة بلا علامة: أولى تامة محتواة وذيل جديد "
            f"{sorted(db)} — أحداث جديدة لا إعادة")
    if severe_other and score > 0.52:
        score = 0.52
        guards.append("سقف عقوبة شديدة أخرى من hybrid")
    return {"score": round(score, 4), "score_hybrid": h["score"],
            "score_v3": h["score_v3"], "score_old": h["score_old"],
            "dice_next": round(dice, 4),
            "containment_next": round(contain, 4),
            "concepts_a": la, "concepts_b": lb,
            "shared_concepts": sorted(shared),
            "diff_a": sorted(da), "diff_b": sorted(db),
            "incomplete_first": incomplete,
            "notes": notes, "guards": guards,
            "guards_hybrid": h.get("guards", []),
            "severe_penalty": severe_other or bool(guards),
            "prefix_incomplete": h.get("prefix_incomplete", False),
            "auto_delete": False}


def detect_retakes_next(sentences, max_gap=6.0, likely=0.55,
                        review=0.42):
    """اقتراحات قص محاولات المرشح التالي. لا حذف آلي؛ تُبقى
    الأخيرة. نفس هيكل hybrid بدرجة المرشح التالي."""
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
                "next_candidate": True}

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
        sim = pair_similarity_next(a["text"], b["text"])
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
                "نفس المعنى في محاولة تالية قريبة (مرشح تالٍ فوق "
                "hybrid)؛ تُبقى الأخيرة"
                + ("؛ بينهما اعتراض قصير يُراجع مع القص" if skip
                   else "")))
            proposed.add(i)
        elif j == i + 1 and gap <= max_gap and sim["score"] >= review:
            e = entry(i, j, sim, gap, "تشابه يستحق مراجعة",
                      sim["score"],
                      "تشابه متوسط أو حارس استبدال/تكملة؛ قد تكون "
                      "تكملة أو حدثًا مختلفًا")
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
                p["next_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "needs_human_approval": True,
            "next_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def align_next(script_text, samples, anchors=None, sr=16000):
    """محاذاة hybrid كما هي بوسم المرشح التالي (لا تغيير)."""
    words, meta = _hybrid().align_hybrid(
        script_text, samples, anchors=anchors, sr=sr)
    return words, {**meta, "next_candidate": True,
                   "component": "align_hybrid"}


def propose_silence_next(samples, sr=16000, min_silence=0.9,
                         keep=0.25):
    """قص صمت hybrid/v3 كما هو بوسم المرشح التالي."""
    spans, meta = _hybrid().propose_silence_hybrid(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    return spans, {**meta, "next_candidate": True,
                   "component": "propose_silence_hybrid"}


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: أخطاء hybrid الثلاثة وبوابته
# وأزواج ضبط v3/القائم؛ لا بيانات البوابة المحتجزة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:400]})

    # الأخطاء الثلاثة الموثقة تُصلح بالمبادئ العامة
    h = pair_similarity_next("شفت كلبا أسود عند البوابة",
                             "شفت قطا أسود عند البوابة")
    chk("tanwin_slot_fp_fixed", h["score"] < 0.55 and h["guards"], h)
    h = pair_similarity_next(
        "وصلت باب البيت ووقفت",
        "وصلت باب البيت ووقفت ثم سمعت صراخا من الداخل وركضت")
    chk("thumma_continuation_fp_fixed",
        h["score"] < 0.55 and h["guards"], h)
    h = pair_similarity_next("فتحت حقيبتي ولقيت",
                             "فتحت شنطتي ووجدت مفتاحا صغيرا")
    chk("dangling_laqit_fn_fixed", h["score"] >= 0.55, h)
    # تعميم المبدأ نفسه على ألفاظ أخرى (ليست بيانات بوابة جديدة)
    for a, b in (("شفت حصانا أبيض عند السور",
                  "شفت جملا أبيض عند السور"),
                 ("لقيت خاتما ذهبيا تحت الوسادة",
                  "لقيت سوارا ذهبيا تحت الوسادة")):
        h = pair_similarity_next(a, b)
        chk(f"tanwin_generalizes:{a[:14]}", h["score"] < 0.55, h)
    h = pair_similarity_next(
        "دخلت الحوش وقفلت الباب",
        "دخلت الحوش وقفلت الباب ثم سمعت طرقا قويا ورجعت")
    chk("thumma_generalizes", h["score"] < 0.55, h)
    h = pair_similarity_next("فتحت الصندوق وشفت",
                             "فتحت العلبة ولمحت رسالة قديمة")
    chk("dangling_generalizes", h["score"] >= 0.55, h)
    # إعادة فيها «ثم» في الطرفين لا تُحرس كتكملة
    h = pair_similarity_next(
        "دخلت الغرفة ثم وقفت عند الشباك",
        "دخلت الحجرة ثم وقفت عند النافذة")
    chk("thumma_in_both_retake", h["score"] >= 0.55, h)
    # وصلني صوت = سماع، ووصلت مكانًا = وصول (فك التباس)
    chk("wasal_disambiguation",
        concepts_next("وصلني صوت غريب")[0] == "سمع"
        and concepts_next("وصلت البيت")[0] == "وصول",
        [concepts_next("وصلني صوت غريب"),
         concepts_next("وصلت البيت")])
    # أزواج بوابة hybrid المكشوفة: لا تراجع وإصلاح الثلاثة
    gate = _load("next_gate_hybrid", "بوابة-تعميم-hybrid.py")
    hyb = _hybrid()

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
    mh = metrics(gate.GATE_PAIRS, hyb.pair_similarity_hybrid)
    mn = metrics(gate.GATE_PAIRS, pair_similarity_next)
    chk("exposed_hybrid_gate_pairs_fixed",
        mn["tp"] == 12 and mn["fp"] == 0 and mn["fn"] == 0,
        {"hybrid": mh, "next": mn})
    # أزواج ضبط v3/القائم: لا تراجع عن hybrid
    v3, ret = hyb._v3(), hyb._retakes()
    pairs = [(a, b, t) for a, b, t in v3.HELDOUT_PAIRS]
    pairs += [(a, b, t) for a, b, g, t in ret.LABELED_PAIRS if g <= 6]
    mh2 = metrics(pairs, hyb.pair_similarity_hybrid)
    mn2 = metrics(pairs, pair_similarity_next)
    chk("tuning_pairs_no_regression_vs_hybrid",
        mn2["tp"] >= mh2["tp"] and mn2["fp"] <= mh2["fp"]
        and mn2["fn"] <= mh2["fn"],
        {"hybrid": mh2, "next": mn2})
    # اعتراض قصير + لا حذف آلي
    sents = [{"start": 0.0, "end": 2.0,
              "text": "نزلت الدرج ببطء وناديت"},
             {"start": 2.7, "end": 3.2, "text": "لا لحظة"},
             {"start": 3.7, "end": 6.0,
              "text": "نزلت السلم على مهل وناديت أخي فما رد"}]
    det = detect_retakes_next(sents)
    chk("interjection_retake_proposed",
        any(p["first_index"] == 0 and p["second_index"] == 2
            for p in det["proposals"]), det["proposals"])
    chk("no_auto_delete", not det["auto_delete"] and all(
        not p["auto_delete"] and p["needs_human_approval"]
        for p in det["proposals"] + det["review_flags"]))
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_gate_pairs": {"hybrid": mh, "next": mn},
            "tuning_pairs": {"hybrid": mh2, "next": mn2}}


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
        print(json.dumps(detect_retakes_next(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
