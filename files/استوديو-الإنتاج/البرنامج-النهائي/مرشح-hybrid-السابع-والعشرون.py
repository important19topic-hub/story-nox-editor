#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-السابع-والعشرون.py — فوق السادس والعشرين
(بوابته المحتجزة نجحت 16/16 opt-in). اختيار الفئة من
حدوده المعلنة فقط: «فصل أطول من 12 كلمة مطابقة أو
فعلان/فعلى أو جمع مفصول بصفة مطابقة قد يمر FP».
مقاس مكشوفًا على السادس والعشرين بلا أي حارس: فصل
14 كلمة مطابقة أبيض/بيضاء 0.9976 وفصل 18 ‏1.0،
وفعلان/فعلى «لمصنع ... عطشان/لمدرسة ... عطشى» بفصل
3 ‏0.8444 وبفصل 7 ‏0.8981 ومجاورة 0.7229، وجمع
مفصول «لمصنع ... أبيض/لمحلات ... بيضاء» 0.8444
و«لمصنع ... متهدم/لمحلات ... متهدمة» 0.9257 و«بالمخازن
... أبيض/بالمحلات ... بيضاء» 0.8454 و«بالبيوت في آخر
القرية القديمة/بالشقق ... القديمة» 0.8698. كلها سلبية
شديدة: قيمة مكان مختلفة في إطار مشترك وصفة لاحقة
يتتبع جنسها قيمة طرفها بلا علامة تصحيح.

المبدأ (قراءة اتفاق موسعة وتتبع أطول): دليل اتفاق
الجنس لا ينتهي عند 12 كلمة مطابقة، وقراءته لا تقف
عند ة وأفعل/فعلاء. ثلاث قراءات صرفية عامة بلا معجم
ولا حفظ أمثلة: (1) قالب فعلان/فعلى صورة جنس لنفس
الجذر الثلاثي (مذكر جذر+ان ومؤنث جذر+ى، بعد تطبيع
ى←ي ونزع ال التعريف)؛ (2) قيمة مكان بصورة جمع غير
عاقل — علامة ات/ين/ون أو تاء غير أصلية أو قالب جمع
تكسير خماسي بألف ثالثة (مفاعل/فواعل ونحوهما) —
اتفاقها مؤنث مفرد مهما كانت صورتها، فقراءتها تضيف
مؤنثًا؛ (3) التتبع يمتد بمادة مطابقة فاصلة حتى 24
كلمة ضمن حد جملة معلن (13-24 للقراءات القائمة،
وما دون ذلك شأن 24/25/26 ولا يُمس؛ وللقراءتين
الجديدتين فعلان والجمع من المجاورة حتى 24 لأنهما
يفلتان عند كل فصل). يكفي بنيويًا: فرق أول قيمة مكان
في إطار مكان صريح (أطر الحادي والعشرين أو ل/ب
ملتصقة)، وكل فرق لاحق صورة جنس لنفس الجذر — قياسية
بـة أو غير قياسية أفعل/فعلاء وفعلى أو فعلان/فعلى —
وجنسها مطابق لقراءة قيمة طرفه الموسعة، أو فرق وحيد
لقيمة جمعية وصفة مؤنثة معرفة مطابقة في آخر الجملة
مفصولة بمادة مطابقة (اتفاق جمع غير عاقل بصفة
مطابقة)، وبلا تصحيح صريح ولا «مو/مش» ولا نفي في
مادة الفصل ولا prefix_incomplete ولا أي حارس قائم
ولا سياق اسم علم ولا تبادل سكن عام (مفردًا أو جمعًا
يبقى) ولا نفس نوع حيوان. السقف 0.50 ومراجعة بشرية
بقص صفري؛ لا رفع درجة أبدًا. فرق لاحق واحد ليس صورة
جنس (ضمير فيه/فيها مثلًا) يبقي الزوج قابلًا للفصل.

لا يُمسّ ما حسمه السادس والعشرون فما دونه. الصمت/
المحاذاة/VAD تفويض حرفي للسادس والعشرين فلا تراجع.
اقتراحات السادس والعشرين المضروبة تُنزَّل review
بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_seventh وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف).
حدود: فصل أطول من 24 كلمة مطابقة أو أطوال مختلفة
بذيل غير مطابق أو قيمة بلا إطار مكان صريح أو جمع
تكسير بلا علامة ولا قالب خماسي (شقق وحدها مثلًا)
بصفة مطابقة أو صفة جمع مطابقة غير معرفة أو غير
أخيرة قد يمر FP؛ حال أو اسم علم ملتصق بل/ب مع صفة
متفقة مفصولة طويلًا وجمع مرادف غير سكني بصفة مؤنثة
أخيرة يُمتنع عنهما فيصيران FN مراجعة لا قصًا (ثمن
معلن كسابقيه)؛ فورمانت/نص مركب لا راوٍ بشري موسوم،
لا سماع/مشاهدة بشرية ولا فحص هاتف، غير جاهز لاعتماد
نشر.
واجهة: pair_similarity_twenty_seventh /
detect_retakes_twenty_seventh /
propose_silence_twenty_seventh / align_twenty_seventh /
select_vad_twenty_seventh / analyze_twenty_seventh /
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
MAX_SEPARATION = 24
__all__ = ["pair_similarity_twenty_seventh",
           "detect_retakes_twenty_seventh",
           "propose_silence_twenty_seventh",
           "align_twenty_seventh",
           "select_vad_twenty_seventh",
           "analyze_twenty_seventh", "run_tests", "main"]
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


def _twenty_sixth():
    return _load("twenty_seventh_twenty_sixth",
                 "مرشح-hybrid-السادس-والعشرون.py")


def _chain():
    c26 = _twenty_sixth()
    c25 = c26._twenty_fifth()
    c24 = c25._twenty_fourth()
    c23 = c24._twenty_third()
    c22 = c23._twenty_second()
    c21 = c22._twenty_first()
    return c26, c25, c23, c21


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


def _longer_plural_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    _c26, c25, c23, c21 = _chain()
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
    if not spots or spots[0] == 0:
        return None
    i = spots[0]
    x, y = ta[i], tb[i]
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
    frame = c21._place_frame(ta, tb, i)
    if not frame and x[0] == y[0] and x[0] in "لب" \
            and len(x) > 3 and len(y) > 3:
        frame = "«%s» ملتصقة بقيمة مكان" % x[0]
    if not frame:
        return None
    plural_x = _plural_like(stems_x, c23)
    plural_y = _plural_like(stems_y, c23)
    erx = _extended_readings(rx, stems_x, c23)
    ery = _extended_readings(ry, stems_y, c23)

    if len(spots) == 1:
        # جمع مفصول بصفة مؤنثة معرفة مطابقة أخيرة
        if not (plural_x or plural_y):
            return None
        j = len(ta) - 1
        sep = j - i - 1
        if not (1 <= sep <= MAX_SEPARATION):
            return None
        adj = ta[j]
        bare = c21._bare(adj)
        if not (adj.startswith("ال") and bare.endswith("ه")
                and len(bare) >= 4):
            return None
        if set(ta[i + 1:j]) & c21._NEG:
            return None
        return (0.50,
                "امتناع خانة مكان بجمع مفصول بصفة مطابقة "
                "(سابع وعشرون): «%s ... %s» مقابل «%s ... %s» "
                "صفة مؤنثة معرفة مطابقة بعد %d كلمات مطابقة "
                "فاصلة في %s بلا علامة تصحيح — قيمة مكان "
                "مختلفة حدث قصصي أو تصحيح صامت لا دليل "
                "يفصل، مراجعة بشرية بقص صفري لا اقتراح قص"
                % (x, adj, y, adj, sep, frame),
                "place_separated_plural_identical_"
                "adjective_abstain")

    later = spots[1:]
    identical_between = (later[-1] - i - 1) \
        - (len(later) - 1)
    if identical_between > MAX_SEPARATION:
        return None  # أطول من حد الجملة المعلن
    between = ta[i + 1:later[-1]]
    if set(between) & c21._NEG:
        return None
    # كل فرق لاحق صورة جنس لنفس الجذر مطابقة لقيمته
    # بقراءتها الموسعة؛ ويلزم دليل جديد: فصل >12 أو
    # فعلان/فعلى أو قيمة جمعية (ما دون ذلك حسمه السابق)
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
    if identical_between <= 12 and not faalan \
            and not (plural_x or plural_y):
        return None  # شأن 24/25/26، لا يُمس
    j = later[-1]
    kind = ("place_faalan_gender_agreement_abstain"
            if faalan and identical_between <= 12
            and not (plural_x or plural_y)
            else "place_separated_plural_gender_"
                 "agreement_abstain"
            if (plural_x or plural_y)
            and identical_between <= 12 and not faalan
            else "place_longer_separation_gender_"
                 "agreement_abstain")
    return (0.50,
            "امتناع خانة مكان باتفاق جنس مفصول أطول/جمع/"
            "فعلان (سابع وعشرون): «%s ... %s» مقابل "
            "«%s ... %s» صفة متفقة الجنس بعد %d كلمات "
            "مطابقة فاصلة في %s بلا علامة تصحيح — قيمة "
            "مكان مختلفة حدث قصصي أو تصحيح صامت لا دليل "
            "يفصل، مراجعة بشرية بقص صفري لا اقتراح قص"
            % (x, ta[j], y, tb[j], identical_between,
               frame),
            kind)


def pair_similarity_twenty_seventh(text_a, text_b):
    base = _twenty_sixth().pair_similarity_twenty_sixth(
        text_a, text_b)
    out = {**base, "twenty_seventh_candidate": True,
           "component": "pair_similarity_twenty_sixth"
                        "+longer_separation_plural_"
                        "faalan_agreement_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _longer_plural_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_twenty_sixth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twenty_seventh_guard"] = reason
        out["twenty_seventh_guard_kind"] = kind
        if base.get("incomplete_first"):
            out["incomplete_first_spurious"] = True
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twenty_seventh(sentences, max_gap=6.0,
                                  likely=0.55, review=0.42):
    det = _twenty_sixth().detect_retakes_twenty_sixth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twenty_seventh(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twenty_seventh_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twenty_seventh_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع خانة مكان باتفاق "
                        "جنس مفصول أطول/جمع/فعلان (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twenty_seventh_guard"],
                "twenty_seventh_guard_kind":
                    sim["twenty_seventh_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twenty_seventh_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twenty_seventh_candidate": True,
            "component": "detect_retakes_twenty_sixth"
                         "+longer_plural_faalan_demotion",
            "twenty_seventh_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_seventh(samples, sr=SR,
                                   min_silence=0.9, keep=0.25):
    spans, meta = _twenty_sixth() \
        .propose_silence_twenty_sixth(
            samples, sr=sr, min_silence=min_silence,
            keep=keep)
    out = [{**s, "twenty_seventh_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_seventh_candidate": True,
                 "component": "propose_silence_twenty_sixth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twenty_seventh(script, samples, sr=SR, anchors=None):
    words, meta = _twenty_sixth().align_twenty_sixth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twenty_seventh_candidate": True,
                   "component": "align_twenty_sixth_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twenty_seventh(samples, sr=SR):
    info = dict(_twenty_sixth().analyze_twenty_sixth(
        samples, sr))
    info["twenty_seventh_candidate"] = True
    return info


def select_vad_twenty_seventh(samples, sr=SR):
    sel = dict(_twenty_sixth().select_vad_twenty_sixth(
        samples, sr))
    sel["candidate"] = "hybrid_twenty_seventh"
    sel["twenty_seventh_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # فئات مكشوفة كانت FP عند السادس والعشرين
    for name, a, b in [
            ("أبيض/بيضاء فصل14 يُمتنع",
             "وصلت لمصنع في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر أبيض",
             "وصلت لمدرسة في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر بيضاء"),
            ("أبيض/بيضاء فصل18 يُمتنع",
             "وصلت لمصنع في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر بوقت "
             "طويل وكانت الدنيا ساكنة أبيض",
             "وصلت لمدرسة في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر بوقت "
             "طويل وكانت الدنيا ساكنة بيضاء"),
            ("متهدم/متهدمة ة فصل14 يُمتنع",
             "وصلت لمصنع في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر متهدم",
             "وصلت لمدرسة في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر متهدمة"),
            ("عطشان/عطشى فصل3 يُمتنع",
             "وصلت لمصنع في آخر القرية عطشان",
             "وصلت لمدرسة في آخر القرية عطشى"),
            ("عطشان/عطشى فصل7 يُمتنع",
             "وصلت لمصنع في آخر القرية ورا السوق الكبير "
             "بالليل عطشان",
             "وصلت لمدرسة في آخر القرية ورا السوق الكبير "
             "بالليل عطشى"),
            ("جوعان/جوعى معرفة يُمتنع",
             "دخلت المصنع في آخر الحي الجوعان",
             "دخلت المدرسة في آخر الحي الجوعى"),
            ("مفرد/جمع أبيض/بيضاء فصل3 يُمتنع",
             "وصلت لمصنع في آخر القرية أبيض",
             "وصلت لمحلات في آخر القرية بيضاء"),
            ("مفرد/جمع متهدم/متهدمة فصل3 يُمتنع",
             "وصلت لمصنع في آخر القرية متهدم",
             "وصلت لمحلات في آخر القرية متهدمة"),
            ("مفرد/جمع تكسير أبيض/بيضاء يُمتنع",
             "وصلت لمصنع في آخر القرية أبيض",
             "وصلت لمخازن في آخر القرية بيضاء"),
            ("جمع/جمع أبيض/بيضاء فصل3 يُمتنع",
             "مررت بالمخازن في آخر القرية أبيض",
             "مررت بالمحلات في آخر القرية بيضاء"),
            ("جمع مفصول بصفة مطابقة يُمتنع",
             "مررت بالبيوت في آخر القرية القديمة",
             "مررت بالشقق في آخر القرية القديمة"),
            ("جمع مفصول طويل بصفة مطابقة يُمتنع",
             "مررت بالبيوت في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء القديمة",
             "مررت بالشقق في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء القديمة")]:
        r = pair_similarity_twenty_seventh(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("twenty_seventh_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("سكن عام أبيض/بيضاء فصل14 لا يُمتنع",
             "رجعت لبيت في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر أبيض",
             "رجعت لدار في آخر القرية ورا السوق الكبير "
             "بالليل بعد العشاء عند النهر قبل الفجر بيضاء"),
            ("سكن عام عطشان/عطشى لا يُمتنع",
             "رجعت لبيت في آخر القرية عطشان",
             "رجعت لدار في آخر القرية عطشى"),
            ("سكن عام جمع بصفة مطابقة لا يُمتنع",
             "مررت بالبيوت في آخر القرية القديمة",
             "مررت بالمنازل في آخر القرية القديمة"),
            ("تصحيح لون مو X يبقى",
             "شفت مصنع أبيض", "لا شفت مصنع أسود مو أبيض"),
            ("ضمير فيه/فيها مع لون فصل طويل يبقى",
             "دخلت مصنع شفت فيه باب في آخر الحي بالليل "
             "بعد العشاء عند النهر قبل الفجر أبيض",
             "دخلت مدرسة شفت فيها باب في آخر الحي بالليل "
             "بعد العشاء عند النهر قبل الفجر بيضاء"),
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
        r = pair_similarity_twenty_seventh(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twenty_seventh_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("خانة فصل7-12 تبقى محروسة",
             "وصلت لمصنع في آخر القرية ورا السوق الكبير "
             "بالليل أبيض",
             "وصلت لمدرسة في آخر القرية ورا السوق الكبير "
             "بالليل بيضاء"),
            ("خانة مجاورة بـة تبقى محروسة",
             "وصلت لمصنع متهدم", "وصلت لمدرسة متهدمة"),
            ("جمع غير عاقل مجاور يبقى محروسًا",
             "مررت بالبيوت القديمة", "مررت بالشقق القديمة"),
            ("حشو إدراكي يبقى محروسًا",
             "وقفت عند الباب",
             "شفت قطا واقفا عند الباب"),
            ("حيوان بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_twenty_seventh(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وصلت لمصنع في آخر القرية ورا السوق "
                 "الكبير بالليل بعد العشاء عند النهر قبل "
                 "الفجر أبيض"},
        {"start": 2.5, "end": 4.5,
         "text": "وصلت لمدرسة في آخر القرية ورا السوق "
                 "الكبير بالليل بعد العشاء عند النهر قبل "
                 "الفجر بيضاء"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_seventh(sents)
    chk("تسلسل: خانة فصل أطول مراجعة بقص صفري",
        det["twenty_seventh_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twenty_seventh_demoted_proposals"])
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
                 "candidate": "hybrid_twenty_seventh",
                 "reason": "مرشح hybrid السابع والعشرون "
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
                {**detect_retakes_twenty_seventh(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _twenty_sixth()._twenty_fifth() \
                ._twenty_fourth()._twenty_third() \
                ._twenty_second()._twenty_first() \
                ._twentieth()._nineteenth() \
                ._eighteenth()._seventeenth()._sixteenth() \
                ._animal()._fifteenth()._fourteenth() \
                ._thirteenth()._twelfth()._eleventh() \
                ._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_seventh(x, sr)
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
