#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الخامس-والعشرون.py — فوق الرابع والعشرين
(بوابته المحتجزة نجحت 16/16 opt-in). أضعف فئة باقية
موثقة في حدود الرابع والعشرين ومقاسة مكشوفة عليه: صفة
متفقة الجنس لا تنقلب صورتها بـ«ة» — اتفاق غير قياسي
أفعل/فعلاء (ألوان وعيوب) وأفعل/فعلى (تفضيل): «وصلت
لمصنع أبيض/لمدرسة بيضاء» 0.7229 مجاورة و«وصلت لمصنع
في آخر القرية أبيض/لمدرسة في آخر القرية بيضاء» 0.8444
مفصولة و«رجعت لمخزن ورا السوق أسود/لورشة ورا السوق
سوداء» 0.8424 و«وصلت لمصنع كبير في القرية أبيض/لمدرسة
كبيرة في القرية بيضاء» 0.844 مختلطة بصفة ة، عند الرابع
والعشرين بلا أي حارس، وكلها سلبية شديدة (قيمة مكان
مختلفة في إطار مشترك بلا علامة تصحيح).

المبدأ (امتناع اتفاق جنس غير قياسي): اتفاق الجنس دليل
صرفي مهما كانت صورته. الصورة غير القياسية تُقرأ بقالب
صرفي عام لا بمعجم صفات ولا حفظ أمثلة: مذكر أفعل (ا +
جذر ثلاثي) أو فعيل (جذر تتوسطه ي) يقابله مؤنث فعلاء
(جذر + اء) أو فعلى (جذر + ى/ي، ودنيا/عليا بجذر منتهٍ
بي + ا) بنفس الجذر الثلاثي حرفيًا. يكفي بنيويًا: فرق
أول قيمة مكان في إطار مكان صريح (أطر الحادي والعشرين
أو ل/ب ملتصقة)، وكل فرق لاحق صورة جنس لنفس الجذر —
قياسية بـة (شأن 23/24) أو غير قياسية بالقالب أعلاه —
وجنسها مطابق لجنس القيمة في طرفه (قراءات الثالث
والعشرين الصرفية تشمل ضمير الملكية)، وواحد من الفروق
اللاحقة على الأقل غير قياسي، والفصل عن القيمة <=6
كلمات (مجاورًا أو مفصولًا بمادة مطابقة)، وبلا تصحيح
صريح ولا «مو/مش» ولا نفي في مادة الفصل ولا
prefix_incomplete ولا أي حارس قائم ولا سياق اسم علم
ولا تبادل سكن عام (مفردًا أو جمعًا يبقى) ولا نفس نوع
حيوان. السقف 0.50 ومراجعة بشرية بقص صفري؛ لا رفع
درجة أبدًا. فرق لاحق واحد ليس صورة جنس (ضمير فيه/فيها
مثلًا) يبقي الزوج قابلًا للفصل، فلا يُمتنع.

لا يُمسّ ما حسمه الرابع والعشرون فما دونه: مو X
وكشفه، مرجع عارٍ، حشو، حيوان، قرابة/لون/طقس، سكن
عام، مرادف مدمج، محاولة ناقصة حقيقية، حال عارية
بسرعة/بهدوء، خانة مجاورة/مفصولة بـة وجمع غير عاقل
مجاور. الصمت/المحاذاة/VAD تفويض حرفي للرابع والعشرين
فلا تراجع. اقتراحات الرابع والعشرين المضروبة تُنزَّل
review بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_fifth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). لا دمج في
برنامج.py في هذه الجولة.
حدود: صفة غير قياسية بجذر غير ثلاثي أو قالب آخر
(فعلان/فعلى كسكران/سكرى، أحمر بصيغة جمع حمر) أو فصل
أطول من 6 كلمات أو أطوال مختلفة بذيل غير مطابق أو
قيمة بلا إطار مكان صريح أو جمع غير عاقل مفصول بصفة
مؤنثة مطابقة قد يمر FP؛ حال أو اسم علم ملتصق بل/ب مع
صفة غير قياسية متفقة يُمتنع عنهما فيصيران FN مراجعة
لا قصًا (ثمن معلن كسابقيه)؛ فورمانت/نص مركب لا راوٍ
بشري موسوم، لا سماع/مشاهدة بشرية ولا فحص هاتف، غير
جاهز لاعتماد نشر.
واجهة: pair_similarity_twenty_fifth /
detect_retakes_twenty_fifth /
propose_silence_twenty_fifth / align_twenty_fifth /
select_vad_twenty_fifth / analyze_twenty_fifth /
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
MAX_SEPARATION = 6
__all__ = ["pair_similarity_twenty_fifth",
           "detect_retakes_twenty_fifth",
           "propose_silence_twenty_fifth",
           "align_twenty_fifth",
           "select_vad_twenty_fifth",
           "analyze_twenty_fifth", "run_tests", "main"]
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


def _twenty_fourth():
    return _load("twenty_fifth_twenty_fourth",
                 "مرشح-hybrid-الرابع-والعشرون.py")


def _mod_bare(tok):
    """نزع ال التعريف فقط: ب/ل قد تكون حرف جذر في الصفة
    نفسها (بيضاء لا ب+يضاء)، بخلاف قيمة المكان."""
    t = tok
    if t.startswith(("لال", "بال")) and len(t) > 5:
        t = t[3:]
    elif t.startswith("ال") and len(t) > 3:
        t = t[2:]
    if t.endswith("ا") and len(t) >= 5:
        t = t[:-1]  # ألف تنوين: أبيضًا/سوداءً
    return t


def _irregular_gender_pair(x, y, c21):
    """صورة جنس غير قياسية لنفس الجذر الثلاثي بقالب صرفي.

    يرجع (جذر, مؤنث_x, مؤنث_y) أو None. مذكر أفعل/فعيل
    مقابل مؤنث فعلاء/فعلى؛ لا معجم صفات. التطبيع قبله
    حوّل أ←ا وى←ي وة←ه."""
    bx, by = _mod_bare(x), _mod_bare(y)

    def masc_root(t):
        # أفعل: ا + جذر ثلاثي (ابيض/احمر/اكبر/اعرج)
        if len(t) == 4 and t[0] == "ا" and t[1] != "ا":
            return t[1:]
        # فعيل: جذر تتوسطه ي (كبير/طويل/صغير)
        if len(t) == 4 and t[2] == "ي":
            return t[0] + t[1] + t[3]
        return None

    def fem_root(t):
        # فعلاء: جذر + اء (بيضاء/حمراء/عرجاء)
        if len(t) == 5 and t.endswith("اء"):
            return t[:3]
        # فعلى: جذر + ى (كبرى/صغرى بعد التطبيع كبري)
        if len(t) == 4 and t.endswith("ي"):
            return t[:3]
        # دنيا/عليا: جذر منتهٍ بي + ا
        if len(t) == 4 and t.endswith("يا"):
            return t[:3]
        return None

    mx, fx = masc_root(bx), fem_root(bx)
    my, fy = masc_root(by), fem_root(by)
    if mx and fy and mx == fy:
        return (mx, False, True)
    if fx and my and fx == my:
        return (fx, True, False)
    return None


def _irregular_agreement_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    c24 = _twenty_fourth()
    c23 = c24._twenty_third()
    c22 = c23._twenty_second()
    c21 = c22._twenty_first()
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
    if len(spots) < 2 or spots[0] == 0:
        return None
    i = spots[0]
    later = spots[1:]
    if later[-1] - i - 1 > MAX_SEPARATION + len(later) - 1:
        return None  # فصل أطول من حد الجملة المعلن
    between = ta[i + 1:later[-1]]
    if set(between) & c21._NEG:
        return None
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
    # كل فرق لاحق صورة جنس لنفس الجذر مطابقة لقيمته،
    # وواحد على الأقل غير قياسي (القياسي وحده شأن 23/24)
    irregular = 0
    for j in later:
        ax, ay = ta[j], tb[j]
        irr = _irregular_gender_pair(ax, ay, c21)
        if irr is not None:
            _root, fem_ax, fem_ay = irr
            irregular += 1
        elif c23._modifier_gender_pair(ax, ay, c21) \
                is not None:
            fem_ax = c21._bare(ax).endswith("ه")
            fem_ay = c21._bare(ay).endswith("ه")
            if fem_ax == fem_ay:
                return None
        else:
            return None
        if not any(f == fem_ax for _s, f in rx) \
                or not any(f == fem_ay for _s, f in ry):
            return None
    if not irregular:
        return None
    j = later[-1]
    return (0.50,
            "امتناع خانة مكان باتفاق جنس غير قياسي (خامس "
            "وعشرون): «%s ... %s» مقابل «%s ... %s» "
            "صفة متفقة الجنس بصورة غير قياسية "
            "(أفعل/فعلاء أو فعلى) في %s بلا علامة "
            "تصحيح — قيمة مكان مختلفة حدث قصصي أو "
            "تصحيح صامت لا دليل يفصل، مراجعة بشرية "
            "بقص صفري لا اقتراح قص"
            % (x, ta[j], y, tb[j], frame),
            "place_irregular_gender_agreement_abstain")


def pair_similarity_twenty_fifth(text_a, text_b):
    base = _twenty_fourth().pair_similarity_twenty_fourth(
        text_a, text_b)
    out = {**base, "twenty_fifth_candidate": True,
           "component": "pair_similarity_twenty_fourth"
                        "+place_irregular_gender_"
                        "agreement_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _irregular_agreement_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_twenty_fourth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twenty_fifth_guard"] = reason
        out["twenty_fifth_guard_kind"] = kind
        if base.get("incomplete_first"):
            out["incomplete_first_spurious"] = True
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twenty_fifth(sentences, max_gap=6.0,
                                likely=0.55, review=0.42):
    det = _twenty_fourth().detect_retakes_twenty_fourth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twenty_fifth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twenty_fifth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twenty_fifth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع خانة مكان باتفاق "
                        "جنس غير قياسي (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twenty_fifth_guard"],
                "twenty_fifth_guard_kind":
                    sim["twenty_fifth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twenty_fifth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twenty_fifth_candidate": True,
            "component": "detect_retakes_twenty_fourth"
                         "+place_irregular_gender_demotion",
            "twenty_fifth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_fifth(samples, sr=SR,
                                 min_silence=0.9, keep=0.25):
    spans, meta = _twenty_fourth() \
        .propose_silence_twenty_fourth(
            samples, sr=sr, min_silence=min_silence,
            keep=keep)
    out = [{**s, "twenty_fifth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_fifth_candidate": True,
                 "component": "propose_silence_twenty_fourth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twenty_fifth(script, samples, sr=SR, anchors=None):
    words, meta = _twenty_fourth().align_twenty_fourth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twenty_fifth_candidate": True,
                   "component": "align_twenty_fourth_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twenty_fifth(samples, sr=SR):
    info = dict(_twenty_fourth().analyze_twenty_fourth(
        samples, sr))
    info["twenty_fifth_candidate"] = True
    return info


def select_vad_twenty_fifth(samples, sr=SR):
    sel = dict(_twenty_fourth().select_vad_twenty_fourth(
        samples, sr))
    sel["candidate"] = "hybrid_twenty_fifth"
    sel["twenty_fifth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # فئة غير قياسية مكشوفة: كانت FP عند الرابع والعشرين
    for name, a, b in [
            ("أبيض/بيضاء مجاورة يُمتنع",
             "وصلت لمصنع أبيض", "وصلت لمدرسة بيضاء"),
            ("أبيض/بيضاء مفصولة يُمتنع",
             "وصلت لمصنع في آخر القرية أبيض",
             "وصلت لمدرسة في آخر القرية بيضاء"),
            ("أسود/سوداء مفصولة يُمتنع",
             "رجعت لمخزن ورا السوق أسود",
             "رجعت لورشة ورا السوق سوداء"),
            ("أخضر/خضراء مجاورة يُمتنع",
             "وصلت لمعمل أخضر", "وصلت لمكتبة خضراء"),
            ("معرفة الأزرق/الزرقاء يُمتنع",
             "دخلت المصنع الأزرق", "دخلت المدرسة الزرقاء"),
            ("ملكية أصفر/صفراء مفصولة يُمتنع",
             "رجعت لمخزني في الحارة أصفر",
             "رجعت لورشتي في الحارة صفراء"),
            ("مختلطة كبير/كبيرة + أبيض/بيضاء يُمتنع",
             "وصلت لمصنع كبير في القرية أبيض",
             "وصلت لمدرسة كبيرة في القرية بيضاء"),
            ("عكس مؤنث←مذكر مفصول يُمتنع",
             "وصلت لمدرسة في آخر القرية بيضاء",
             "وصلت لمصنع في آخر القرية أبيض")]:
        r = pair_similarity_twenty_fifth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("twenty_fifth_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("سكن عام أبيض/بيضاء لا يُمتنع",
             "رجعت لبيت أبيض", "رجعت لدار بيضاء"),
            ("سكن عام أسود/سوداء لا يُمتنع",
             "رجعت لبيت أسود", "رجعت لدار سوداء"),
            ("تصحيح لون مو X يبقى",
             "شفت مصنع أبيض",
             "لا شفت مصنع أسود مو أبيض"),
            ("ضمير فيه/فيها مع لون يبقى",
             "دخلت مصنع شفت فيه باب أبيض",
             "دخلت مدرسة شفت فيها باب بيضاء"),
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
        r = pair_similarity_twenty_fifth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twenty_fifth_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("خانة مجاورة بـة تبقى محروسة",
             "وصلت لمصنع متهدم", "وصلت لمدرسة متهدمة"),
            ("خانة مفصولة بـة تبقى محروسة",
             "وصلت لمصنع في آخر القرية متهدم",
             "وصلت لمدرسة في آخر القرية متهدمة"),
            ("جمع غير عاقل مجاور يبقى محروسًا",
             "مررت بالبيوت القديمة", "مررت بالشقق القديمة"),
            ("حشو إدراكي يبقى محروسًا",
             "وقفت عند الباب", "شفت قطا واقفا عند الباب"),
            ("حيوان بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_twenty_fifth(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وصلت لمصنع في آخر القرية أبيض"},
        {"start": 2.5, "end": 4.5,
         "text": "وصلت لمدرسة في آخر القرية بيضاء"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_fifth(sents)
    chk("تسلسل: خانة غير قياسية مراجعة بقص صفري",
        det["twenty_fifth_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twenty_fifth_demoted_proposals"])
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
                 "candidate": "hybrid_twenty_fifth",
                 "reason": "مرشح hybrid الخامس والعشرون "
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
                {**detect_retakes_twenty_fifth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _twenty_fourth()._twenty_third() \
                ._twenty_second()._twenty_first() \
                ._twentieth()._nineteenth()._eighteenth() \
                ._seventeenth()._sixteenth()._animal() \
                ._fifteenth()._fourteenth()._thirteenth() \
                ._twelfth()._eleventh()._tenth()._peak() \
                ._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_fifth(x, sr)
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
