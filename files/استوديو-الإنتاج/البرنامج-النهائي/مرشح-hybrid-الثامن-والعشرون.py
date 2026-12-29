#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الثامن-والعشرون.py — فوق السابع والعشرين
(بوابته المحتجزة نجحت 16/16 opt-in). اختيار الفئة من
حدوده المعلنة فقط: «فصل أطول من 24 كلمة مطابقة أو
جمع تكسير بلا علامة ولا قالب خماسي بصفة مطابقة أو
صفة جمع مطابقة غير معرفة أو غير أخيرة قد يمر FP»
ومعه في متن المرشح: قيمة بلا إطار مكان صريح.
مقاس مكشوفًا على السابع والعشرين بلا أي حارس: فصل
26 كلمة مطابقة أبيض/بيضاء ومتهدم/متهدمة وعطشان/عطشى
وجمع بصفة مطابقة 1.0 وفصل 38 ‏0.9815، وتكسير بصفة
مختلفة «لمصنع أبيض/لشقق بيضاء» 0.8441 و«لأبواب»
0.843 و«لجبال» 0.8435 و«لمدن» 0.8468 ومتهدم/متهدمة
مع شقق 0.9253، وصفة جمع غير معرفة أخيرة «بالبيوت
... قديمة/بالشقق ... قديمة» 0.9171، وبلا إطار مكان
«شفت مصنع ... أبيض/شفت مدرسة ... بيضاء» 0.8438
وفاعل في أول الجملة 0.8136 و«شفت مصنع متهدم/مدرسة
متهدمة» 0.925. في المقابل صفة جمع غير أخيرة وبلا
إطار بصفة مطابقة كانتا محروستين أصلًا عند السابقين،
فلا يدّعي هذا المرشح إصلاحهما؛ يمسّ فقط ما يفلت
فعلًا (حارس قائم أو درجة دون العتبة = لا مساس).
كلها سلبية شديدة: قيمة مختلفة في إطار مشترك وصفة
يتتبع جنسها قيمة طرفها أو صفة مؤنثة مطابقة بعد
جمع غير عاقل، بلا علامة تصحيح.

المبدأ (دليل اتفاق بلا قيود اعتباطية): اتفاق الجنس
دليل بنيوي لا يضعف بطول المادة المطابقة الفاصلة —
بل يقوى ثبات الإطار — ولا يتوقف على تعريف الصفة أو
أخيريتها أو وجود حرف جر مكاني، وقراءة الجمع غير
العاقل لا تقف عند علامات ات/ين/ون وقالب خماسي.
ثلاثة إسقاطات لقيود لا مبرر بنيويًا لها، بلا معجم
أزواج ولا حفظ أمثلة: (1) لا سقف لعدد الكلمات
المطابقة الفاصلة ما دامت الجملتان متساويتين الطول
وكل فرق لاحق صورة جنس لنفس الجذر متتبعة لقيمتها
وبلا نفي في الفصل؛ (2) قوالب جمع التكسير العامة
تُقرأ جمعًا غير عاقل باتفاق مؤنث مفرد: أفعال
(أبواب/أسواق) وأفعلة (أزقة) وفعول (بيوت/قصور)
وفعال (جبال/ديار) ومفاعيل/فواعيل وأفاعيل، وفعل
الثلاثي (شقق/غرف/مدن) قراءة جمع محتملة لا تفعّل
إلا بدليل اتفاق مؤنث صريح لأنها تلتبس بالمفرد؛
(3) الصفة المؤنثة المطابقة بعد فرق وحيد تُقرأ
معرفة أو نكرة، أخيرة أو غير أخيرة، وبإطار مكان أو
بلاه، ما دام أحد الطرفين جمعًا محتملًا أو مؤنث
القراءة. يكفي بنيويًا: فرق أول قيمة (في أي موضع
حتى أول الجملة) وكل فرق لاحق صورة جنس — قياسية بـة
أو أفعل/فعلاء وفعلى أو فعلان/فعلى — متتبعة لقراءة
قيمتها الموسعة، أو فرق وحيد وصفة مؤنثة مطابقة
لاحقة، وبلا تصحيح صريح ولا «مو/مش» ولا نفي في
الفصل ولا prefix_incomplete ولا أي حارس قائم ولا
سياق اسم علم ولا تبادل سكن عام (مفردًا أو جمعًا
يبقى) ولا نفس نوع حيوان ولا فرق أول هو نفسه صورة
جنس (حال ماشيًا/ماشية يبقى). فرق لاحق واحد ليس
صورة جنس (ضمير فيه/فيها مثلًا) يبقي الزوج قابلًا
للفصل. السقف 0.50 ومراجعة بشرية بقص صفري؛ لا رفع
درجة أبدًا.

لا يُمسّ ما حسمه السابع والعشرون فما دونه. الصمت/
المحاذاة/VAD تفويض حرفي للسابع والعشرين فلا تراجع.
اقتراحات السابع والعشرين المضروبة تُنزَّل review
بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_eighth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف).
حدود: ذيل غير مطابق الطول أو فرق لاحق غير جنسي أو
صفة مطابقة مذكرة/فعلى ملتبسة بالنسبي أو قيمة بلا
صفة لاحقة أصلًا قد يمر FP؛ حال أو اسم علم ملتصق
بصفة متفقة مفصولة طويلًا وجمع مرادف غير سكني وقيمة
غير مكان (حيوان/طعام مختلف النوع) باتفاق جنس أو
صفة مؤنثة مطابقة وثلاثي مفرد مذكر بصفة مؤنثة
(لباب بيضاء) يُمتنع عنها فتصير FN مراجعة لا قصًا
(ثمن معلن كسابقيه)؛ فورمانت/نص مركب لا راوٍ بشري
موسوم، لا سماع/مشاهدة بشرية ولا فحص هاتف، غير
جاهز لاعتماد نشر.
واجهة: pair_similarity_twenty_eighth /
detect_retakes_twenty_eighth /
propose_silence_twenty_eighth / align_twenty_eighth /
select_vad_twenty_eighth / analyze_twenty_eighth /
run_tests.
CLI: اختبار | محاولات <تفريغ.json> --opt-in |
     صمت <wav> --opt-in   (بدون --opt-in لا تشغيل)
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_twenty_eighth",
           "detect_retakes_twenty_eighth",
           "propose_silence_twenty_eighth",
           "align_twenty_eighth",
           "select_vad_twenty_eighth",
           "analyze_twenty_eighth", "run_tests", "main"]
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


def _twenty_seventh():
    return _load("twenty_eighth_twenty_seventh",
                 "مرشح-hybrid-السابع-والعشرون.py")


def _chain():
    c27 = _twenty_seventh()
    c26 = c27._twenty_sixth()
    c25 = c26._twenty_fifth()
    c24 = c25._twenty_fourth()
    c23 = c24._twenty_third()
    c22 = c23._twenty_second()
    c21 = c22._twenty_first()
    return c27, c25, c23, c21


def _faalan_gender_pair(x, y, c25):
    """فعلان/فعلى لنفس الجذر الثلاثي: (جذر, مؤنث_x, مؤنث_y).

    مذكر جذر+ان (عطشان/جوعان/سكران) ومؤنث جذر+ى
    (عطشى/جوعى/سكرى، ى مطبعة ي). بلا معجم صفات."""
    bx, by = c25._mod_bare(x), c25._mod_bare(y)

    def masc_root(t):
        if len(t) == 5 and t.endswith("ان") and t[2] != "ا":
            return t[:3]
        return None

    def fem_root(t):
        if len(t) == 4 and t.endswith("ي"):
            return t[:3]
        return None

    mx, fx = masc_root(bx), fem_root(bx)
    my, fy = masc_root(by), fem_root(by)
    if mx and fy and mx == fy:
        return (mx, False, True)
    if fx and my and fx == my:
        return (fx, True, False)
    return None


def _plural_like(stems, c23):
    """صورة جمع غير عاقل صرفيًا بلا معجم: علامة ات/ين/ون،
    تاء غير أصلية، أو قالب تكسير خماسي بألف ثالثة."""
    for s in stems:
        if s.endswith(("ات", "ين", "ون")) and len(s) >= 4:
            return True
        if s.endswith("ت") and len(s) >= 4 \
                and s not in c23._TA_ORIGINAL:
            return True
        if len(s) == 5 and s[2] == "ا" \
                and not s.endswith("ه") and s[0] != "ا":
            return True
    return False


def _extended_readings(readings, stems, c23):
    """قراءات القيمة + مؤنث مفرد إن كانت جمعًا غير عاقل."""
    out = set(readings)
    if _plural_like(stems, c23):
        out |= {(s, True) for s in stems}
    return out


def _broken_plural_possible(stems, c23, c21):
    """جمع تكسير محتمل صرفيًا بلا معجم أزواج: علامات
    السابع والعشرين أو قوالب التكسير العامة أفعال/
    أفعلة/فعول/فعال/مفاعيل/فواعيل/أفاعيل، وفعل
    الثلاثي قراءة محتملة تلتبس بالمفرد فلا تفعّل
    إلا بدليل اتفاق مؤنث صريح في الحارس."""
    if _plural_like(stems, c23):
        return True
    for s in stems:
        for f in {s, c21._bare(s)}:
            if len(f) == 5 and f[0] == "ا" and f[3] == "ا":
                return True  # أفعال: أبواب/أسواق/أنهار
            if len(f) == 5 and f[0] == "ا" and f.endswith("ه"):
                return True  # أفعلة: أزقة/أودية
            if len(f) == 4 and f[2] in "وا":
                return True  # فعول/فعال: بيوت/جبال
            if len(f) == 6 and f[2] == "ا" and f[4] == "ي":
                return True  # مفاعيل/فواعيل: مفاتيح
            if len(f) == 6 and f[0] == "ا" and f[2] == "ا":
                return True  # أفاعيل: أحاديث
            if len(f) == 3:
                return True  # فعل: شقق/غرف/مدن (محتمل)
    return False


def _extended_readings28(readings, stems, c23, c21):
    """قراءات القيمة + مؤنث مفرد إن كانت جمعًا غير
    عاقل محتملًا بقالب تكسير عام."""
    out = set(readings)
    if _broken_plural_possible(stems, c23, c21):
        out |= {(s, True) for s in stems}
    return out


def _fem_adj_candidate(tok, c21):
    """صفة مؤنثة الصورة: ة أو فعلاء، معرفة أو نكرة.
    بلا حرف جر ملتصق (بسرعة حال لا صفة قيمة) وبلا
    فعلى الملتبسة بالنسبي. درجة ترجيح للاختيار بين
    مرشحين (فعلاء > نكرة ة > معرفة ة) أو 0."""
    if tok[0] in "لب" and not tok.startswith("ال"):
        return 0
    bare = c21._bare(tok)
    if len(bare) < 4 or bare in c21._NUMBER \
            or bare in c21._NEG or bare in c21._LOC_PREP:
        return 0
    if bare.endswith("اء"):
        return 3
    if bare.endswith("ه"):
        return 1 if tok.startswith("ال") else 2
    return 0


def _unbounded_agreement_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    _c27, c25, c23, c21 = _chain()
    if base["score"] < 0.55:
        return None
    if base.get("correction") \
            or base.get("prefix_incomplete"):
        return None
    if any(k.endswith("_guard") and v
           for k, v in base.items()):
        return None  # حارس قائم حسم الزوج، لا مساس
    if not (base.get("diff_a") or base.get("diff_b")):
        return None  # مرادف مدمج مفاهيميًا
    ta, tb = c21._norm_toks(text_a), c21._norm_toks(text_b)
    if len(ta) != len(tb) or len(ta) < 3:
        return None
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    if set(ta) & set(tb) & c21._NAME_CTX:
        return None
    spots = [i for i in range(len(ta)) if ta[i] != tb[i]]
    if not spots:
        return None
    i = spots[0]
    x, y = ta[i], tb[i]
    # فرق أول هو نفسه صورة جنس = حال/صفة لا قيمة مكان
    if c23._modifier_gender_pair(x, y, c21) is not None \
            or _faalan_gender_pair(x, y, c25) is not None \
            or c25._irregular_gender_pair(x, y, c21) \
            is not None:
        return None
    rx, ry = c23._value_readings(x, c21), \
        c23._value_readings(y, c21)
    if not (c23._value_like(x, rx, c21)
            and c23._value_like(y, ry, c21)):
        return None
    stems_x = {s for s, _f in rx}
    stems_y = {s for s, _f in ry}
    if stems_x & c21._DWELLING and stems_y & c21._DWELLING:
        return None  # تبادل سكن عام مفرد
    if stems_x & c23._DWELLING_PLURAL \
            and stems_y & c23._DWELLING_PLURAL:
        return None  # تبادل سكن عام جمع
    sixteenth = c21._twentieth()._nineteenth() \
        ._eighteenth()._seventeenth()._sixteenth()
    sx = sixteenth._species_of(x)
    sy = sixteenth._species_of(y)
    if sx and sx == sy:
        return None  # نفس نوع الحيوان
    frame = c21._place_frame(ta, tb, i) if i > 0 else None
    if not frame and x[0] == y[0] and x[0] in "لب" \
            and len(x) > 3 and len(y) > 3:
        frame = "«%s» ملتصقة بقيمة مكان" % x[0]
    frame_txt = frame or "بلا إطار مكان صريح، دليل " \
                         "الاتفاق وحده"
    plural_x = _broken_plural_possible(stems_x, c23, c21)
    plural_y = _broken_plural_possible(stems_y, c23, c21)
    erx = _extended_readings28(rx, stems_x, c23, c21)
    ery = _extended_readings28(ry, stems_y, c23, c21)

    if len(spots) == 1:
        # صفة مؤنثة مطابقة لاحقة: معرفة/نكرة، أخيرة/
        # غير أخيرة، بإطار أو بلاه — ما دام أحد
        # الطرفين جمعًا محتملًا أو مؤنث القراءة
        if not (plural_x or plural_y
                or any(f for _s, f in rx)
                or any(f for _s, f in ry)):
            return None
        cand = [( _fem_adj_candidate(ta[j], c21), j)
                for j in range(i + 1, len(ta))]
        cand = [(w, j) for w, j in cand if w]
        if not cand:
            return None
        _w, j = max(cand)
        if set(ta[i + 1:j]) & c21._NEG:
            return None
        adj = ta[j]
        sep = j - i - 1
        return (0.50,
                "امتناع خانة مكان بصفة مؤنثة مطابقة "
                "(ثامن وعشرون): «%s ... %s» مقابل "
                "«%s ... %s» صفة مؤنثة مطابقة %s %s بعد "
                "%d كلمات مطابقة فاصلة في %s بلا علامة "
                "تصحيح — قيمة مختلفة حدث قصصي أو تصحيح "
                "صامت لا دليل يفصل، مراجعة بشرية بقص "
                "صفري لا اقتراح قص"
                % (x, adj, y, adj,
                   "معرفة" if adj.startswith("ال")
                   else "غير معرفة",
                   "أخيرة" if j == len(ta) - 1
                   else "غير أخيرة",
                   sep, frame_txt),
                "place_identical_feminine_adjective_"
                "abstain")

    later = spots[1:]
    identical_between = (later[-1] - i - 1) \
        - (len(later) - 1)
    between = ta[i + 1:later[-1]]
    if set(between) & c21._NEG:
        return None
    # كل فرق لاحق صورة جنس لنفس الجذر مطابقة لقيمته
    # بقراءتها الموسعة؛ بلا سقف لطول الفصل المطابق
    faalan = 0
    for j in later:
        ax, ay = ta[j], tb[j]
        fa = _faalan_gender_pair(ax, ay, c25)
        irr = c25._irregular_gender_pair(ax, ay, c21)
        if fa is not None:
            _root, fem_ax, fem_ay = fa
            faalan += 1
        elif irr is not None:
            _root, fem_ax, fem_ay = irr
        elif c23._modifier_gender_pair(ax, ay, c21) \
                is not None:
            fem_ax = c21._bare(ax).endswith("ه")
            fem_ay = c21._bare(ay).endswith("ه")
            if fem_ax == fem_ay:
                return None
        else:
            return None
        if not any(f == fem_ax for _s, f in erx) \
                or not any(f == fem_ay for _s, f in ery):
            return None
    j = later[-1]
    kind = ("place_unbounded_separation_gender_"
            "agreement_abstain"
            if identical_between > 24
            else "place_broken_plural_gender_"
                 "agreement_abstain"
            if (plural_x or plural_y)
            and not (_plural_like(stems_x, c23)
                     or _plural_like(stems_y, c23))
            and not faalan
            else "place_frameless_gender_agreement_"
                 "abstain"
            if not frame
            else "place_gender_agreement_abstain")
    return (0.50,
            "امتناع خانة مكان باتفاق جنس بلا قيود "
            "اعتباطية (ثامن وعشرون): «%s ... %s» مقابل "
            "«%s ... %s» صفة متفقة الجنس بعد %d كلمات "
            "مطابقة فاصلة في %s بلا علامة تصحيح — قيمة "
            "مكان مختلفة حدث قصصي أو تصحيح صامت لا دليل "
            "يفصل، مراجعة بشرية بقص صفري لا اقتراح قص"
            % (x, ta[j], y, tb[j], identical_between,
               frame_txt),
            kind)


def pair_similarity_twenty_eighth(text_a, text_b):
    base = _twenty_seventh().pair_similarity_twenty_seventh(
        text_a, text_b)
    out = {**base, "twenty_eighth_candidate": True,
           "component": "pair_similarity_twenty_seventh"
                        "+unbounded_agreement_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _unbounded_agreement_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_twenty_seventh"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twenty_eighth_guard"] = reason
        out["twenty_eighth_guard_kind"] = kind
        if base.get("incomplete_first"):
            out["incomplete_first_spurious"] = True
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twenty_eighth(sentences, max_gap=6.0,
                                  likely=0.55, review=0.42):
    det = _twenty_seventh().detect_retakes_twenty_seventh(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twenty_eighth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twenty_eighth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twenty_eighth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع خانة مكان باتفاق "
                        "جنس بلا قيود اعتباطية (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twenty_eighth_guard"],
                "twenty_eighth_guard_kind":
                    sim["twenty_eighth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twenty_eighth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twenty_eighth_candidate": True,
            "component": "detect_retakes_twenty_seventh"
                         "+unbounded_agreement_demotion",
            "twenty_eighth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_eighth(samples, sr=SR,
                                   min_silence=0.9, keep=0.25):
    spans, meta = _twenty_seventh() \
        .propose_silence_twenty_seventh(
            samples, sr=sr, min_silence=min_silence,
            keep=keep)
    out = [{**s, "twenty_eighth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_eighth_candidate": True,
                 "component": "propose_silence_twenty_seventh"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twenty_eighth(script, samples, sr=SR, anchors=None):
    words, meta = _twenty_seventh().align_twenty_seventh(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twenty_eighth_candidate": True,
                   "component": "align_twenty_seventh_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twenty_eighth(samples, sr=SR):
    info = dict(_twenty_seventh().analyze_twenty_seventh(
        samples, sr))
    info["twenty_eighth_candidate"] = True
    return info


def select_vad_twenty_eighth(samples, sr=SR):
    sel = dict(_twenty_seventh().select_vad_twenty_seventh(
        samples, sr))
    sel["candidate"] = "hybrid_twenty_eighth"
    sel["twenty_eighth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    f26 = ("في آخر القرية ورا السوق الكبير بالليل بعد "
           "العشاء عند النهر قبل الفجر بوقت طويل وكانت "
           "الدنيا ساكنة والهوا بارد والطريق فاضي تماما "
           "وما فيه احد")
    f38 = (f26 + " وكنت ماشي على رجلي وسامع صوت الماي "
           "من بعيد وقلبي يدق بسرعة")
    # فئات مكشوفة كانت FP عند السابع والعشرين
    for name, a, b in [
            ("أبيض/بيضاء فصل26 يُمتنع",
             "وصلت لمصنع " + f26 + " أبيض",
             "وصلت لمدرسة " + f26 + " بيضاء"),
            ("أبيض/بيضاء فصل38 يُمتنع",
             "وصلت لمصنع " + f38 + " أبيض",
             "وصلت لمدرسة " + f38 + " بيضاء"),
            ("متهدم/متهدمة فصل26 يُمتنع",
             "وصلت لمصنع " + f26 + " متهدم",
             "وصلت لمدرسة " + f26 + " متهدمة"),
            ("عطشان/عطشى فصل26 يُمتنع",
             "وصلت لمصنع " + f26 + " عطشان",
             "وصلت لمدرسة " + f26 + " عطشى"),
            ("جمع فصل26 صفة مطابقة يُمتنع",
             "مررت بالبيوت " + f26 + " القديمة",
             "مررت بالشقق " + f26 + " القديمة"),
            ("تكسير شقق أبيض/بيضاء يُمتنع",
             "وصلت لمصنع في آخر القرية أبيض",
             "وصلت لشقق في آخر القرية بيضاء"),
            ("تكسير شقق متهدم/متهدمة يُمتنع",
             "وصلت لمصنع في آخر القرية متهدم",
             "وصلت لشقق في آخر القرية متهدمة"),
            ("تكسير أبواب أبيض/بيضاء يُمتنع",
             "وصلت لمصنع في آخر القرية أبيض",
             "وصلت لأبواب في آخر القرية بيضاء"),
            ("تكسير جبال أبيض/بيضاء يُمتنع",
             "وصلت لمصنع في آخر القرية أبيض",
             "وصلت لجبال في آخر القرية بيضاء"),
            ("تكسير مدن أبيض/بيضاء يُمتنع",
             "وصلت لمصنع في آخر القرية أبيض",
             "وصلت لمدن في آخر القرية بيضاء"),
            ("صفة جمع غير معرفة أخيرة تُمنع",
             "مررت بالبيوت في آخر القرية قديمة",
             "مررت بالشقق في آخر القرية قديمة"),
            ("بلا إطار أبيض/بيضاء يُمتنع",
             "شفت مصنع في آخر القرية أبيض",
             "شفت مدرسة في آخر القرية بيضاء"),
            ("بلا إطار متهدم/متهدمة يُمتنع",
             "شفت مصنع في آخر القرية متهدم",
             "شفت مدرسة في آخر القرية متهدمة"),
            ("فاعل أول الجملة أبيض/بيضاء يُمتنع",
             "المصنع في آخر القرية أبيض",
             "المدرسة في آخر القرية بيضاء"),
            ("فاعل تكسير أبيض/بيضاء يُمتنع",
             "المصنع في آخر القرية أبيض",
             "الشقق في آخر القرية بيضاء")]:
        r = pair_similarity_twenty_eighth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("twenty_eighth_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("سكن عام فصل26 لا يُمتنع",
             "رجعت لبيت " + f26 + " أبيض",
             "رجعت لدار " + f26 + " بيضاء"),
            ("سكن عام جمع غير معرفة لا يُمتنع",
             "مررت بالبيوت في آخر القرية قديمة",
             "مررت بالمنازل في آخر القرية قديمة"),
            ("ضمير فيه/فيها فصل26 يبقى",
             "دخلت مصنع شفت فيه باب " + f26 + " أبيض",
             "دخلت مدرسة شفت فيها باب " + f26 + " بيضاء"),
            ("تصحيح لون مو X يبقى",
             "شفت مصنع أبيض", "لا شفت مصنع أسود مو أبيض"),
            ("مرادف مسجد/جامع يبقى",
             "وصلت المسجد في آخر القرية قبل الفجر",
             "وصلت الجامع في آخر القرية قبل الفجر"),
            ("قيمة واحدة وحال تبقى",
             "رجعت للبيت في الليل ماشيا بسرعة",
             "رجعت للبيت في الليل ماشية بسرعة"),
            ("اسم علم معي لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("حال ب بسرعة/بهدوء لا يُمتنع",
             "مشيت بسرعة نحو مدخل النفق",
             "مشيت بهدوء نحو مدخل النفق"),
            ("محاولة ناقصة حقيقية تبقى",
             "فتحت الباب وشفت", "فتحت الباب وشفت ظلا واقفا"),
            ("مرادف فعل سكرت/أغلقت يبقى",
             "سكرت باب المخزن ورقدت",
             "أغلقت بوابة المخزن ونمت")]:
        r = pair_similarity_twenty_eighth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twenty_eighth_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("خانة فصل14 تبقى محروسة",
             "وصلت لمصنع في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر أبيض",
             "وصلت لمدرسة في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر بيضاء"),
            ("جمع مفصول بصفة مطابقة معرفة يبقى محروسًا",
             "مررت بالبيوت في آخر القرية القديمة",
             "مررت بالشقق في آخر القرية القديمة"),
            ("صفة جمع غير أخيرة تبقى محروسة",
             "مررت بالبيوت قديمة ورا السوق الكبير",
             "مررت بالشقق قديمة ورا السوق الكبير"),
            ("بلا إطار صفة مطابقة يبقى محروسًا",
             "شفت البيوت في آخر القرية القديمة",
             "شفت الشقق في آخر القرية القديمة"),
            ("حيوان بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_twenty_eighth(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وصلت لمصنع " + f26 + " أبيض"},
        {"start": 2.5, "end": 4.5,
         "text": "وصلت لمدرسة " + f26 + " بيضاء"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_eighth(sents)
    chk("تسلسل: خانة فصل بلا سقف مراجعة بقص صفري",
        det["twenty_eighth_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twenty_eighth_demoted_proposals"])
    chk("تسلسل: محاولة ناقصة حقيقية تبقى مقترحة",
        any(p["first_index"] == 2
            for p in det["proposals"]),
        [p["first_index"] for p in det["proposals"]])
    chk("لا حذف/تطبيق آلي",
        det["auto_delete"] is False
        and det["auto_apply"] is False)
    return {"all_pass": all(c["ok"] for c in checks),
            "passed": sum(c["ok"] for c in checks),
            "total": len(checks), "checks": checks,
            "auto_delete": False, "auto_apply": False}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "test"):
        res = run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if argv[0] in ("محاولات", "retakes", "صمت", "silence"):
        if "--opt-in" not in argv:
            print(json.dumps(
                {"candidate_ran": False,
                 "candidate": "hybrid_twenty_eighth",
                 "reason": "مرشح hybrid الثامن والعشرون "
                           "اختياري صريح فقط: أضف --opt-in "
                           "لتشغيله؛ بدونه لا قراءة ملف ولا "
                           "تشغيل ولا فرض افتراضي",
                 "auto_delete": False, "auto_apply": False},
                ensure_ascii=False, indent=1))
            return 0
        argv = [a for a in argv if a != "--opt-in"]
        if argv[0] in ("محاولات", "retakes") \
                and len(argv) >= 2:
            with open(argv[1], encoding="utf-8") as f:
                sents = json.load(f)
            if isinstance(sents, dict):
                sents = sents.get("sentences") \
                    or sents.get("utterances") or []
            print(json.dumps(
                {**detect_retakes_twenty_eighth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _twenty_seventh()._twenty_sixth() \
                ._twenty_fifth() \
                ._twenty_fourth()._twenty_third() \
                ._twenty_second()._twenty_first() \
                ._twentieth()._nineteenth() \
                ._eighteenth()._seventeenth()._sixteenth() \
                ._animal()._fifteenth()._fourteenth() \
                ._thirteenth()._twelfth()._eleventh() \
                ._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_eighth(x, sr)
            print(json.dumps(
                {"candidate_ran": True, "spans": spans,
                 "blocked": meta.get(
                     "silence_proposals_blocked"),
                 "review_zero_cut": meta.get(
                     "review_zero_cut")},
                ensure_ascii=False, indent=1, default=str))
            return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> --opt-in"
          " | صمت <wav> --opt-in")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
