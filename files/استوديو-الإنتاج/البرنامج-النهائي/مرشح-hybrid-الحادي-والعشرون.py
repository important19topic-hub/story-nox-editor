#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الحادي-والعشرون.py — فوق العشرين (بوابته
المحتجزة فشلت 15/16 بفشل وحيد موروث)، يعالج خانة
المكان الباقية: «دخلت من باب ورشة ضيق» مقابل «دخلت من
باب مزرعة ضيق» درجة 0.8802 عند العشرين والتاسع عشر
معًا. مكشوفًا قبل هذا المرشح عند العشرين أيضًا: باب/
سور/مدخل/سطح/حوش/طريق/نافذة/غرفة/رصيف/زاوية + ورشة/
مزرعة بدرجات 0.73-0.88، وسور حديقة/ورشة 0.9236،
و«رحت إلى ورشة/مزرعة» 0.574 و«دخلت ورشة/مزرعة»
0.5689 و«مررت بورشة/بمزرعة قديمة» 0.7312.

التشخيص العام (لا حفظ زوج ورشة/مزرعة ولا قائمة قيم
أماكن): حارس المرجع العارٍ (سابع عشر) يستثني الفرق
المنتهي بـ«ة» في الطرفين بعد اسم عارٍ ظنًّا أنه صفة
تابعة متفقة، لكن بعد رأس مكاني/جزئي (باب/سور/مدخل/
سطح/حوش/طريق/نافذة/غرفة/رصيف/زاوية...) الفرق مضاف
إليه يسمّي المكان نفسه لا صفة للرأس — الصفة التابعة
تتفق مع الرأس (باب ضيق) ولفظ المكان المؤنث (ورشة/
مزرعة/استراحة/ساحة/حديقة) لا يصف بابًا مذكرًا.
والإطار القصير (طول 2-3: فعل حركة + مكان، أو حرف جر
مكاني + مكان، أو ل/ب + مكان بعد فعل حركة) تحت حد
طول السابع عشر فلا يصله أي حارس. استبدال قيمة خانة
المكان في إطار مشترك حدث قصصي مختلف أو تصحيح صامت
لا دليل يفصل بينهما؛ السلامة أولًا كسابقيه: سقف
0.50 ومراجعة بشرية بقص صفري بلا ادعاء اختلاف.

المبدأ (امتناع خانة مكان إضافية/حركية): درجة عشرون
>=0.55، فرق خام وحيد موضعي (أو فرقان ثانيهما صفة
معجمية في الطرفين)، بلا تصحيح صريح ولا «مو/مش» ولا
محاولة ناقصة/بادئة ولا حارس قائم مقفول (حيوان/مرجع
عارٍ/مجهول-مجهول/حشو ثامن عشر وتاسع عشر وتقديم
إدراكي عشرون) ولا سكن عام ولا سياق اسم علم صريح،
والفرق واقع في موضع مكان صريح الإطار: (أ) مضاف إليه
بعد رأس مكاني/جزئي عارٍ من فئة مغلقة صغيرة (رؤوس لا
قيم أماكن)، أو (ب) متمم حرف جر مكاني، أو (ج) مفعول
فعل حركة/دخول/سكن مصرّف، أو (د) ل/ب ملتصقة بقيمة
المكان بعد فعل حركة — وقيمتا الفرق اسميتان لا صفة
معجمية ولا لون ولا عدد ولا فعل مصرّف ولا نفس نوع
حيوان ولا تبادل سكن عام. مرادف مدمج مفاهيميًا (فرق
مفاهيمي فارغ: مسجد/جامع، دكان/محل، حديقة/جنينة،
حوش/فناء) لا يُمس، وتصحيح «مو X» واسم علم بسياق
صريح (معي/باسم) وسكن عام (كوخ/بيت) تبقى مقترحة.

لا يُمسّ ما حسمه الأساس: مو X وكشفه القصصي، مرجع
عارٍ ومجهول-مجهول، حشو (ثامن/تاسع عشر وعشرون)،
حيوان، قرابة/لون/طقس، سكن عام، مرادف مدمج، محاولة
ناقصة. الصمت/المحاذاة/VAD تفويض حرفي للعشرين فلا
تراجع. اقتراحات العشرين المضروبة تُنزَّل review بقص
صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_first وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). الدمج في
برنامج.py لمسار لاحق؛ هذا الملف لا يعدّل أي ملف قائم
ولا حالة البناء.
حدود: قيمة مكان بعد رأس خارج فئة الرؤوس المغلقة أو
بفرقين غير صفة ثانية أو بلا إطار مكان صريح قد تمر
FP؛ مرادف مكان مجهول مفاهيميًا في موضع المكان
(عمارة/مبنى) واسم علم مضاف إليه بلا سياق صريح (باب
وليد/خالد) يُمتنع عنهما فيصيران FN مراجعة لا قصًا
(ثمن الامتناع المعلن، كسابع عشر)؛ فورمانت/نص مركب
لا راوٍ بشري موسوم، لا سماع/مشاهدة بشرية ولا فحص
هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_twenty_first /
detect_retakes_twenty_first /
propose_silence_twenty_first / align_twenty_first /
select_vad_twenty_first / analyze_twenty_first /
run_tests.
CLI: اختبار | محاولات <تفريغ.json> --opt-in |
     صمت <wav> --opt-in   (بدون --opt-in لا تشغيل)
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_twenty_first",
           "detect_retakes_twenty_first",
           "propose_silence_twenty_first",
           "align_twenty_first",
           "select_vad_twenty_first",
           "analyze_twenty_first", "run_tests", "main"]
_CACHE = {}
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_NAME_CTX = {"معي", "باسم", "اسمه", "اسمها", "اسمي"}
# رؤوس مكانية/جزئية عارية: المضاف إليه بعدها يسمّي
# المكان (باب ورشة) لا يصف الرأس (باب ضيق). فئة رؤوس
# مغلقة، لا قيم أماكن؛ بيت/دار مستثناة (مضاف إليه اسم
# علم شائع: لبيت وليد/خالد محاولة حقيقية).
_SPATIAL_HEAD = {
    "باب", "بوابه", "سور", "جدار", "حائط", "مدخل",
    "مخرج", "سطح", "حوش", "فناء", "طريق", "شارع",
    "درب", "زقاق", "ممر", "رصيف", "نافذه", "شباك",
    "غرفه", "حجره", "ركن", "زاويه", "وسط", "ضفه",
    "شاطئ", "سفح", "قمه", "اطراف", "حدود", "فتحه",
    "درج", "سلم", "عتبه", "رف", "قبو", "مجلس", "مطبخ"}
_LOC_PREP = {"في", "الي", "من", "عند", "جنب", "قرب",
             "ورا", "وراء", "قدام", "تحت", "فوق", "بين",
             "داخل", "خارج", "نحو", "على", "علي", "حول",
             "وسط", "لدى", "لدي"}
_MOTION = {"دخلت", "رحت", "وصلت", "رجعت", "طلعت",
           "نزلت", "مشيت", "سرت", "توجهت", "غادرت",
           "سكنت", "اقمت", "مررت", "عدت", "جيت", "اتيت",
           "ادخل", "اروح", "اوصل", "ارجع", "اطلع",
           "انزل", "امشي"}
# صفات/ألوان معجمية: موضع صفة لا قيمة مكان (باب ضيق/
# واسع، نافذة ضيقة/واسعة تبقى محاولة قابلة للفصل)
_ADJECTIVE = {
    "غريب", "عجيب", "قديم", "عتيق", "جديد", "كبير",
    "ضخم", "صغير", "طويل", "قصير", "واسع", "رحب",
    "ضيق", "عالي", "مرتفع", "منخفض", "مظلم", "معتم",
    "مضيء", "بعيد", "قريب", "سريع", "بطيء", "هادي",
    "هادئ", "ساكن", "ملبد", "غايم", "غائم", "ضبابي",
    "مغبر", "بارد", "حار", "مهجور", "خربان", "مكسور",
    "مفتوح", "مسكر", "مغلق", "واقف", "جالس", "قاعد",
    "نايم", "نائم", "ماشي", "ثقيل", "خفيف", "قوي",
    "ضعيف", "نظيف", "وسخ", "جميل", "قبيح", "حلو",
    "خالي", "فاضي", "مليان", "هادئه", "ابيض", "اسود",
    "احمر", "ازرق", "اخضر", "اصفر", "بني", "رمادي"}
_NUMBER = {"واحد", "وحده", "اثنين", "اثنتين", "ثلاثه",
           "ثلاث", "اربعه", "اربع", "خمسه", "خمس", "سته",
           "ست", "سبعه", "سبع", "ثمانيه", "ثمان", "تسعه",
           "تسع", "عشره", "عشر", "اول", "ثاني", "ثالث",
           "رابع", "خامس", "مره", "مرتين", "مرات"}
# ب + مكان متمم مرور فقط (مررت بورشة)؛ ب + مصدر حال
# (مشيت بسرعة/بهدوء) صفة حركة لا قيمة مكان
_MOTION_B = {"مررت", "عديت", "مريت"}
_DWELLING = {"كوخ", "بيت", "منزل", "دار", "مسكن"}
_NEG = {"مو", "مش", "ما", "لا", "لم", "لن", "ابدا"}


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _twentieth():
    return _load("twenty_first_twentieth",
                 "مرشح-hybrid-العشرون.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _bare(tok):
    """نزع ال/ل/ب ملتصقة وألف تنوين للمقارنة المعجمية."""
    t = tok
    if t.startswith("ال") and len(t) > 3:
        t = t[2:]
    elif len(t) > 3 and t[0] in "لب" \
            and t[1:].startswith("ال"):
        t = t[3:]
    elif len(t) > 3 and t[0] in "لب":
        t = t[1:]
    if t.endswith("ا") and len(t) >= 4:
        t = t[:-1]
    return t


def _is_adjective(tok):
    b = _bare(tok)
    forms = {b, b[:-1] if b.endswith("ه") else b + "ه"}
    return bool(forms & _ADJECTIVE)


def _noun_like(tok):
    b = _bare(tok)
    if len(b) < 3 or b in _NEG or b in _NUMBER \
            or b in _LOC_PREP or _is_adjective(tok):
        return False
    # فعل مصرّف بتاء التصريف لا قيمة مكان (لا جمع «ات»)
    if b.endswith("ت") and not b.endswith("ات"):
        return False
    return True


def _place_frame(ta, tb, i):
    """اسم إطار المكان عند موضع الفرق i أو None."""
    x, y = ta[i], tb[i]
    prev = ta[i - 1] if i > 0 else None
    if prev is None:
        return None
    if prev in _SPATIAL_HEAD:
        return "مضاف إليه بعد رأس مكاني «%s»" % prev
    if prev in _LOC_PREP:
        return "متمم حرف جر مكاني «%s»" % prev
    if prev in _MOTION:
        if x[0] == "ب" and y[0] == "ب" and len(x) > 3:
            if prev in _MOTION_B:
                return "ب + مكان بعد فعل مرور «%s»" % prev
            return None  # ب + حال (بسرعة/بهدوء) لا مكان
        if x[0] == "ل" and y[0] == "ل" and len(x) > 3:
            return "ل + مكان بعد فعل حركة «%s»" % prev
        return "مفعول فعل حركة «%s»" % prev
    return None


def _place_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    if base["score"] < 0.55:
        return None
    if base.get("correction") \
            or base.get("incomplete_first") \
            or base.get("prefix_incomplete") \
            or base.get("animal_guard") \
            or base.get("sixteenth_guard") \
            or base.get("seventeenth_guard") \
            or base.get("eighteenth_guard") \
            or base.get("nineteenth_guard") \
            or base.get("twentieth_guard"):
        return None
    if any("سكن عام" in str(n)
           for n in (base.get("notes") or [])):
        return None
    # مرادف مدمج مفاهيميًا: لا فرق مفاهيمي أصلًا
    if not (base.get("diff_a") or base.get("diff_b")):
        return None
    ta, tb = _norm_toks(text_a), _norm_toks(text_b)
    if len(ta) != len(tb) or len(ta) < 2:
        return None
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    if set(ta) & set(tb) & _NAME_CTX:
        return None
    spots = [i for i, (x, y) in enumerate(zip(ta, tb))
             if x != y]
    if not spots or len(spots) > 2 or spots[0] == 0:
        return None
    place = None
    for i in spots:
        x, y = ta[i], tb[i]
        frame = _place_frame(ta, tb, i)
        if frame and _noun_like(x) and _noun_like(y):
            if {_bare(x), _bare(y)} <= _DWELLING:
                return None  # تبادل سكن عام لا يُمس
            # نفس نوع الحيوان بصيغتين: مرادف نوع
            sixteenth = _twentieth()._nineteenth() \
                ._eighteenth()._seventeenth()._sixteenth()
            sx = sixteenth._species_of(x)
            sy = sixteenth._species_of(y)
            if sx and sx == sy:
                return None
            if place is not None:
                return None  # فرقا مكان: خارج النطاق
            place = (i, frame, x, y)
        else:
            # فرق ثانٍ مقبول فقط صفة معجمية في الطرفين
            if not (_is_adjective(x) and _is_adjective(y)):
                return None
    if place is None:
        return None
    i, frame, x, y = place
    return (0.50,
            "امتناع خانة مكان (حادي وعشرون): «%s» مقابل "
            "«%s» %s في إطار مشترك بلا علامة تصحيح — "
            "قيمة مكان مختلفة حدث قصصي أو تصحيح صامت "
            "لا دليل يفصل، مراجعة بشرية بقص صفري لا "
            "اقتراح قص" % (x, y, frame),
            "place_slot_abstain")


def pair_similarity_twenty_first(text_a, text_b):
    base = _twentieth().pair_similarity_twentieth(
        text_a, text_b)
    out = {**base, "twenty_first_candidate": True,
           "component": "pair_similarity_twentieth"
                        "+place_slot_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _place_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_twentieth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twenty_first_guard"] = reason
        out["twenty_first_guard_kind"] = kind
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twenty_first(sentences, max_gap=6.0,
                                likely=0.55, review=0.42):
    det = _twentieth().detect_retakes_twentieth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twenty_first(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twenty_first_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twenty_first_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع خانة مكان (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twenty_first_guard"],
                "twenty_first_guard_kind":
                    sim["twenty_first_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twenty_first_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twenty_first_candidate": True,
            "component": "detect_retakes_twentieth"
                         "+place_slot_demotion",
            "twenty_first_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_first(samples, sr=SR,
                                 min_silence=0.9, keep=0.25):
    spans, meta = _twentieth().propose_silence_twentieth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "twenty_first_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_first_candidate": True,
                 "component": "propose_silence_twentieth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twenty_first(script, samples, sr=SR, anchors=None):
    words, meta = _twentieth().align_twentieth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twenty_first_candidate": True,
                   "component": "align_twentieth_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twenty_first(samples, sr=SR):
    info = dict(_twentieth().analyze_twentieth(samples, sr))
    info["twenty_first_candidate"] = True
    return info


def select_vad_twenty_first(samples, sr=SR):
    sel = dict(_twentieth().select_vad_twentieth(samples, sr))
    sel["candidate"] = "hybrid_twenty_first"
    sel["twenty_first_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # خانة مكان (مكشوفة، كانت FP عند العشرين)
    for name, a, b in [
            ("باب ورشة/مزرعة يُمتنع <=0.50",
             "دخلت من باب ورشة ضيق",
             "دخلت من باب مزرعة ضيق"),
            ("سور حديقة/ورشة يُمتنع <=0.50",
             "وقفت عند سور حديقة عالي",
             "وقفت عند سور ورشة عالي"),
            ("مدخل استراحة/مزرعة يُمتنع <=0.50",
             "جلست عند مدخل استراحة صغير",
             "جلست عند مدخل مزرعة صغير"),
            ("سطح ورشة/مزرعة يُمتنع <=0.50",
             "وقفت تحت سطح ورشة عال",
             "وقفت تحت سطح مزرعة عال"),
            ("طريق ورشة/مزرعة يُمتنع <=0.50",
             "مشيت على طريق ورشة طويل",
             "مشيت على طريق مزرعة طويل"),
            ("قصير دخلت ورشة/مزرعة يُمتنع <=0.50",
             "دخلت ورشة", "دخلت مزرعة"),
            ("قصير رحت إلى ورشة/مزرعة يُمتنع <=0.50",
             "رحت إلى ورشة", "رحت إلى مزرعة"),
            ("ل ملتصقة رجعت لورشة/لمزرعة يُمتنع <=0.50",
             "رجعت لورشة قديمة", "رجعت لمزرعة قديمة"),
            ("ب ملتصقة مررت بورشة/بمزرعة يُمتنع <=0.50",
             "مررت بورشة قديمة", "مررت بمزرعة قديمة"),
            ("مكان+صفة باب ورشة قديم/مزرعة عتيق يُمتنع",
             "دخلت من باب ورشة قديم",
             "دخلت من باب مزرعة عتيق")]:
        r = pair_similarity_twenty_first(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("twenty_first_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("كوخ/بيت سكن عام لا ينكسر",
             "لقيت كوخ مهجور آخر الوادي",
             "لقيت بيت مهجور آخر الوادي"),
            ("مسجد/جامع مرادف مدمج لا يُمتنع",
             "وصلت المسجد قبل الفجر",
             "وصلت الجامع قبل الفجر"),
            ("دكان/محل مرادف مدمج لا يُمتنع",
             "رحت إلى الدكان القريب",
             "رحت إلى المحل القريب"),
            ("حديقة/جنينة مرادف مدمج لا يُمتنع",
             "دخلت الحديقة قبل المغرب",
             "دخلت الجنينة قبل المغرب"),
            ("باب الحوش/الفناء مرادف مدمج لا يُمتنع",
             "وقفت عند باب الحوش",
             "وقفت عند باب الفناء"),
            ("تصحيح مو X مكان يبقى",
             "دخلت الورشة قبل الليل",
             "لا دخلت المزرعة مو الورشة"),
            ("معي ناصر/فهد اسم علم لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("صفة بعد رأس باب ضيق/واسع لا يُمتنع",
             "باب ضيق مرة", "باب واسع مرة"),
            ("صفة مؤنثة نافذة ضيقة/واسعة لا يُمتنع",
             "نافذة ضيقة مرة", "نافذة واسعة مرة"),
            ("صفة بعد مكان معرف باب الورشة ضيق/واسع",
             "باب الورشة ضيق مرة",
             "باب الورشة واسع مرة"),
            ("حال ب بسرعة/بهدوء لا يُمتنع",
             "مشيت بسرعة نحو مدخل النفق",
             "مشيت بهدوء نحو مدخل النفق"),
            ("محاولة ناقصة تبقى",
             "فتحت الباب وشفت",
             "فتحت الباب وشفت ظلا واقفا")]:
        r = pair_similarity_twenty_first(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twenty_first_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("حشو إدراكي عشرون يبقى محروسًا",
             "وقفت عند الباب", "شفت قطا واقفا عند الباب"),
            ("تحوّل موضوع تاسع عشر يبقى محروسًا",
             "وقفت عند رصيف المحطة",
             "نيص صغير واقف عند رصيف المحطة"),
            ("مرجع عارٍ سنجاب/قنفذ يبقى محروسًا",
             "لقيت سنجاب صغير عند فتحة المخزن",
             "لقيت قنفذ صغير عند فتحة المخزن"),
            ("حيوان بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية"),
            ("قرابة ابن عمي/خالي تبقى محروسة",
             "ناديت ابن عمي من عند السوق",
             "ناديت ابن خالي من عند السوق"),
            ("لون أخضر/أصفر يبقى محروسًا",
             "كان لون باب المخزن أخضر",
             "كان لون باب المخزن أصفر"),
            ("طقس ضبابي/مغبر يبقى محروسًا",
             "كان الجو ضبابي والهواء بارد",
             "كان الجو مغبر والهواء حار"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_twenty_first(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "دخلت من باب ورشة ضيق"},
        {"start": 2.5, "end": 4.5,
         "text": "دخلت من باب مزرعة ضيق"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_first(sents)
    chk("تسلسل: خانة مكان مراجعة بقص صفري",
        det["twenty_first_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twenty_first_demoted_proposals"])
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
                 "candidate": "hybrid_twenty_first",
                 "reason": "مرشح hybrid الحادي والعشرون "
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
                {**detect_retakes_twenty_first(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _twentieth()._nineteenth()._eighteenth() \
                ._seventeenth()._sixteenth()._animal() \
                ._fifteenth()._fourteenth()._thirteenth() \
                ._twelfth()._eleventh()._tenth()._peak() \
                ._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_first(x, sr)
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
