#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الثاني-والعشرون.py — فوق الحادي والعشرين
(بوابته المحتجزة فشلت 14/16: خطط TP12/FP0/FN0 وصمت
16/16، والفشل أزواج TP18/FP2 شديدة 2 من فئة
ل/ب+مكان+صفة متفقة الجنس). يعالج تلك الفئة بمبدأ عام،
لا حفظ جمل البوابة المكشوفة ولا قائمة قيم أماكن.

التشخيص العام: حارس خانة المكان في الحادي والعشرين
يتخطى أي زوج علّمه الأساس incomplete_first ظنًّا أنه
محاولة ناقصة حقيقية. لكن حين يكون الفرق استبدال قيمة
مكان مذكرة بقيمة مؤنثة (أو العكس) وتتبعها مباشرة صفة
من نفس المعجم تنقلب صورتها بالجنس وحده (قديم/قديمة،
واسع/واسعة، مهجور/مهجورة) متفقة مع جنس قيمتها في
الطرفين، فالأولى جملة مكتملة التركيب (فعل + ل/ب أو
حرف جر مكاني أو رأس مكاني أو مفعول حركة + مكان + صفة
متفقة) لا مقطوعة: لا حذف ولا بادئة ولا تكملة، بل
استبدال خانة في إطار مشترك. علامة incomplete_first
هنا زائفة بنيويًا — تظهر عند الأساس في اتجاه مذكر←مؤنث
وتختفي في العكس لنفس البنية، والمحاولة الناقصة
الحقيقية لا تعتمد على جنس الصفة. واتفاق الجنس نفسه
دليل أن الصفة تابعة لقيمة المكان وأن موضع الفرق خانة
مكان، فيسري مبدأ الحادي والعشرين: قيمة مكان مختلفة
بلا علامة تصحيح حدث قصصي أو تصحيح صامت لا دليل يفصل
بينهما؛ السلامة أولًا: سقف 0.50 ومراجعة بشرية بقص
صفري بلا ادعاء اختلاف. ويمتد الإطار إلى ب/ل ملتصقة
بعد أي فعل (سكنت ببيت قديم/بشقة قديمة، نمت بمعسكر
قديم/بخيمة قديمة) لأن اتفاق الجنس يميز قيمة المكان
المموصوفة من حال الحركة العارية (بسرعة/بهدوء بلا صفة
متفقة تبقى كما هي).

المبدأ (امتناع خانة مكان متفقة الجنس): درجة الحادي
والعشرين >=0.55 وبلا حارسه، فرقان متجاوران فقط في
المحاذاة الموضعية (أو فرقان + ذيل زائد واحد في طرف:
مرة/جدًا) ثانيهما صفة معجمية واحدة بصورتي جنسها
(±ة) وأولهما قيمتا مكان اسميتان ينقلب جنسهما مطابقًا
لانقلاب الصفة، في إطار مكان صريح (أطر الحادي
والعشرين: مضاف إليه بعد رأس مكاني، متمم حرف جر
مكاني، مفعول فعل حركة، ل/ب بعد فعل حركة) أو ل/ب
ملتصقة بقيمة المكان. بلا تصحيح صريح ولا «مو/مش» ولا
prefix_incomplete ولا حارس قائم مقفول (حيوان/مرجع
عارٍ/مجهول-مجهول/حشو/تقديم إدراكي/خانة مكان حادي
وعشرون) ولا سياق اسم علم صريح ولا تبادل سكن عام
(بيت/دار يبقى) ولا مرادف مدمج مفاهيميًا (فرق مفاهيمي
فارغ) ولا نفس نوع حيوان. incomplete_first وحدها لا
تعفي: تُعلَّم زائفة بنيويًا عند تحقق البنية أعلاه.

لا يُمسّ ما حسمه الأساس: مو X وكشفه القصصي، مرجع
عارٍ ومجهول-مجهول، حشو، حيوان، قرابة/لون/طقس، سكن
عام، مرادف مدمج، محاولة ناقصة حقيقية (بادئة/تكملة:
رجعت لمخيم ← رجعت لمخيم قديم، فتحت الباب وشفت ←
...ظلا واقفا). الصمت/المحاذاة/VAD تفويض حرفي للحادي
والعشرين فلا تراجع. اقتراحات الحادي والعشرين
المضروبة تُنزَّل review بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_second وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). الدمج في
برنامج.py لمسار لاحق؛ هذا الملف لا يعدّل أي ملف قائم
ولا حالة البناء.
حدود: صفة غير معجمية أو غير مجاورة لقيمة المكان أو
جنس مكان لا ينقلب أو فرق ثالث غير ذيل زائد قد يمر
FP؛ حال حركة بصفة متفقة الجنس (بسرعة كبيرة/بهدوء
كبير) واسم علم ملتصق بل/ب مع صفة متفقة يُمتنع عنهما
فيصيران FN مراجعة لا قصًا (ثمن الامتناع المعلن)؛
فورمانت/نص مركب لا راوٍ بشري موسوم، لا سماع/مشاهدة
بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_twenty_second /
detect_retakes_twenty_second /
propose_silence_twenty_second / align_twenty_second /
select_vad_twenty_second / analyze_twenty_second /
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
__all__ = ["pair_similarity_twenty_second",
           "detect_retakes_twenty_second",
           "propose_silence_twenty_second",
           "align_twenty_second",
           "select_vad_twenty_second",
           "analyze_twenty_second", "run_tests", "main"]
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


def _twenty_first():
    return _load("twenty_second_twenty_first",
                 "مرشح-hybrid-الحادي-والعشرون.py")


def _fem(tok, c21):
    """مؤنث ظاهري بصورة ة/ه بعد نزع ال/ل/ب."""
    return c21._bare(tok).endswith("ه")


def _gender_adj_pair(x, y, c21):
    """صفة معجمية واحدة بصورتي جنسها: الفرق ة وحدها."""
    bx, by = c21._bare(x), c21._bare(y)
    if bx + "ه" != by and by + "ه" != bx:
        return False
    return c21._is_adjective(x) and c21._is_adjective(y)


def _place_gender_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    c21 = _twenty_first()
    if base["score"] < 0.55:
        return None
    if base.get("correction") \
            or base.get("prefix_incomplete") \
            or base.get("animal_guard") \
            or base.get("sixteenth_guard") \
            or base.get("seventeenth_guard") \
            or base.get("eighteenth_guard") \
            or base.get("nineteenth_guard") \
            or base.get("twentieth_guard") \
            or base.get("twenty_first_guard"):
        return None
    # مرادف مدمج مفاهيميًا: لا فرق مفاهيمي أصلًا
    if not (base.get("diff_a") or base.get("diff_b")):
        return None
    # ملاحظة «سكن عام» في الأساس لا تعفي وحدها: بيت/شقة
    # خانة مكان؛ الإعفاء لتبادل سكن-سكن فقط أدناه
    ta, tb = c21._norm_toks(text_a), c21._norm_toks(text_b)
    if len(ta) < 3 or len(tb) < 3 \
            or abs(len(ta) - len(tb)) > 1:
        return None
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    if set(ta) & set(tb) & c21._NAME_CTX:
        return None
    n = min(len(ta), len(tb))
    spots = [i for i in range(n) if ta[i] != tb[i]]
    # فرقان متجاوران فقط: قيمة مكان ثم صفتها المتفقة؛
    # ذيل زائد واحد في طرف (مرة) لا يغيّر البنية
    if len(spots) != 2 or spots[1] != spots[0] + 1 \
            or spots[0] == 0:
        return None
    i = spots[0]
    x, y = ta[i], tb[i]
    ax, ay = ta[i + 1], tb[i + 1]
    if not _gender_adj_pair(ax, ay, c21):
        return None
    # قيمة منتهية بتاء أصلية (بيت) يرفضها _noun_like
    # ظنًّا أنها فعل مصرّف؛ في بنية قيمة+صفة متفقة
    # الجنس داخل إطار مكان القيمة اسمية بنيويًا
    def _value_like(tok):
        if c21._noun_like(tok):
            return True
        b = c21._bare(tok)
        return len(b) >= 3 and b.endswith("ت") \
            and not b.endswith("ات") \
            and not c21._is_adjective(tok) \
            and b not in c21._NUMBER and b not in c21._NEG
    if not (_value_like(x) and _value_like(y)):
        return None
    # جنس قيمة المكان ينقلب مطابقًا لانقلاب صفتها في
    # الطرفين: اتفاق جنس يثبت اكتمال الأولى وخانة المكان
    if _fem(x, c21) == _fem(y, c21) \
            or _fem(x, c21) != _fem(ax, c21) \
            or _fem(y, c21) != _fem(ay, c21):
        return None
    if {c21._bare(x), c21._bare(y)} <= c21._DWELLING:
        return None  # تبادل سكن عام لا يُمس
    sixteenth = c21._twentieth()._nineteenth() \
        ._eighteenth()._seventeenth()._sixteenth()
    sx = sixteenth._species_of(x)
    sy = sixteenth._species_of(y)
    if sx and sx == sy:
        return None  # نفس نوع الحيوان بصيغتين
    frame = c21._place_frame(ta, tb, i)
    if not frame and x[0] == y[0] and x[0] in "لب" \
            and len(x) > 3 and len(y) > 3:
        frame = "«%s» ملتصقة بقيمة مكان تتبعها صفة " \
                "متفقة الجنس" % x[0]
    if not frame:
        return None
    return (0.50,
            "امتناع خانة مكان متفقة الجنس (ثانٍ وعشرون): "
            "«%s %s» مقابل «%s %s» %s في إطار مشترك بلا "
            "علامة تصحيح — اتفاق جنس الصفة مع قيمة "
            "المكان يثبت اكتمال الأولى فعلامة محاولة "
            "ناقصة زائفة بنيويًا، وقيمة مكان مختلفة حدث "
            "قصصي أو تصحيح صامت لا دليل يفصل، مراجعة "
            "بشرية بقص صفري لا اقتراح قص"
            % (x, ax, y, ay, frame),
            "place_gender_agreement_abstain")


def pair_similarity_twenty_second(text_a, text_b):
    base = _twenty_first().pair_similarity_twenty_first(
        text_a, text_b)
    out = {**base, "twenty_second_candidate": True,
           "component": "pair_similarity_twenty_first"
                        "+place_gender_agreement_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _place_gender_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_twenty_first"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twenty_second_guard"] = reason
        out["twenty_second_guard_kind"] = kind
        if base.get("incomplete_first"):
            out["incomplete_first_spurious"] = True
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twenty_second(sentences, max_gap=6.0,
                                 likely=0.55, review=0.42):
    det = _twenty_first().detect_retakes_twenty_first(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twenty_second(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twenty_second_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twenty_second_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع خانة مكان متفقة "
                        "الجنس (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twenty_second_guard"],
                "twenty_second_guard_kind":
                    sim["twenty_second_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twenty_second_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twenty_second_candidate": True,
            "component": "detect_retakes_twenty_first"
                         "+place_gender_demotion",
            "twenty_second_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_second(samples, sr=SR,
                                  min_silence=0.9, keep=0.25):
    spans, meta = _twenty_first() \
        .propose_silence_twenty_first(
            samples, sr=sr, min_silence=min_silence,
            keep=keep)
    out = [{**s, "twenty_second_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_second_candidate": True,
                 "component": "propose_silence_twenty_first"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twenty_second(script, samples, sr=SR, anchors=None):
    words, meta = _twenty_first().align_twenty_first(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twenty_second_candidate": True,
                   "component": "align_twenty_first_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twenty_second(samples, sr=SR):
    info = dict(_twenty_first().analyze_twenty_first(
        samples, sr))
    info["twenty_second_candidate"] = True
    return info


def select_vad_twenty_second(samples, sr=SR):
    sel = dict(_twenty_first().select_vad_twenty_first(
        samples, sr))
    sel["candidate"] = "hybrid_twenty_second"
    sel["twenty_second_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # خانة مكان متفقة الجنس (مكشوفة، كانت FP عند الحادي
    # والعشرين بعلامة incomplete_first زائفة أو إطار ب)
    for name, a, b in [
            ("ل مصنع مهجور/مدرسة مهجورة يُمتنع <=0.50",
             "وصلت لمصنع مهجور", "وصلت لمدرسة مهجورة"),
            ("ب جسر طويل/قناة طويلة يُمتنع <=0.50",
             "مررت بجسر طويل", "مررت بقناة طويلة"),
            ("ل طريق طويل/سكة طويلة يُمتنع <=0.50",
             "مشيت لطريق طويل", "مشيت لسكة طويلة"),
            ("ب بعد نمت معسكر قديم/خيمة قديمة يُمتنع",
             "نمت بمعسكر قديم", "نمت بخيمة قديمة"),
            ("ب بعد سكنت بيت قديم/شقة قديمة يُمتنع",
             "سكنت ببيت قديم", "سكنت بشقة قديمة"),
            ("إلى حصن قديم/قلعة قديمة يُمتنع <=0.50",
             "رحت إلى حصن قديم", "رحت إلى قلعة قديمة"),
            ("باب مصنع قديم/مدرسة قديمة يُمتنع <=0.50",
             "وقفت عند باب مصنع قديم",
             "وقفت عند باب مدرسة قديمة"),
            ("مفعول حركة بيت قديم/شقة قديمة يُمتنع",
             "دخلت بيت قديم", "دخلت شقة قديمة"),
            ("ذيل مرة معسكر قديم/خيمة قديمة مرة يُمتنع",
             "رجعت لمعسكر قديم", "رجعت لخيمة قديمة مرة"),
            ("عكس خيمة قديمة/معسكر قديم يُمتنع <=0.50",
             "رجعت لخيمة قديمة", "رجعت لمعسكر قديم"),
            ("خانة مكان حادي وعشرون تبقى محروسة",
             "دخلت من باب ورشة ضيق",
             "دخلت من باب مزرعة ضيق")]:
        r = pair_similarity_twenty_second(a, b)
        chk(name, r["score"] <= 0.50
            and (r.get("twenty_second_guard")
                 or r.get("twenty_first_guard")),
            r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("كوخ/بيت سكن عام لا ينكسر",
             "لقيت كوخ مهجور آخر الوادي",
             "لقيت بيت مهجور آخر الوادي"),
            ("بيت/دار سكن عام متفقة الجنس لا تُمس",
             "رجعت لبيت قديم", "رجعت لدار قديمة"),
            ("مسجد/جامع مرادف مدمج لا يُمتنع",
             "وصلت المسجد قبل الفجر",
             "وصلت الجامع قبل الفجر"),
            ("حديقة/جنينة مرادف مدمج لا يُمتنع",
             "دخلت الحديقة قبل المغرب",
             "دخلت الجنينة قبل المغرب"),
            ("تصحيح مو X مكان يبقى",
             "دخلت الورشة قبل الليل",
             "لا دخلت المزرعة مو الورشة"),
            ("معي ناصر/فهد اسم علم لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("حال ب بسرعة/بهدوء لا يُمتنع",
             "مشيت بسرعة نحو مدخل النفق",
             "مشيت بهدوء نحو مدخل النفق"),
            ("محاولة ناقصة حقيقية تبقى",
             "فتحت الباب وشفت",
             "فتحت الباب وشفت ظلا واقفا"),
            ("بادئة مكان ناقصة حقيقية تبقى",
             "رجعت لمخيم", "رجعت لمخيم قديم"),
            ("صفة بعد رأس باب ضيق/واسع لا يُمتنع",
             "باب ضيق مرة", "باب واسع مرة")]:
        r = pair_similarity_twenty_second(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twenty_second_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("حشو إدراكي يبقى محروسًا",
             "وقفت عند الباب", "شفت قطا واقفا عند الباب"),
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
        r = pair_similarity_twenty_second(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وصلت لمصنع مهجور"},
        {"start": 2.5, "end": 4.5,
         "text": "وصلت لمدرسة مهجورة"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_second(sents)
    chk("تسلسل: خانة متفقة الجنس مراجعة بقص صفري",
        det["twenty_second_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twenty_second_demoted_proposals"])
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
                 "candidate": "hybrid_twenty_second",
                 "reason": "مرشح hybrid الثاني والعشرون "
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
                {**detect_retakes_twenty_second(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            c21 = _twenty_first()
            base = c21._twentieth()._nineteenth() \
                ._eighteenth()._seventeenth() \
                ._sixteenth()._animal()._fifteenth() \
                ._fourteenth()._thirteenth()._twelfth() \
                ._eleventh()._tenth()._peak() \
                ._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_second(x, sr)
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
