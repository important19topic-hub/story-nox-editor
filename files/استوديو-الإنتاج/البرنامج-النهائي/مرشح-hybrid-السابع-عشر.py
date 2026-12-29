#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-السابع-عشر.py — فوق السادس عشر الناجح opt-in
(بوابته المحتجزة 16/16)، يعالج حدّه الباقي الموثق:
«مرجع مجهول عارٍ بلا إطار مرجع صريح قد يمر» — لهجة بلا
تنوين ولا تعريف وبعد فعل غير إدراكي (لقيت سنجاب صغير /
لقيت قنفذ صغير بدرجة ~0.95 عند السادس عشر)، أو مرجع
عارٍ في أول الجملة (سنجاب صغير واقف / قنفذ...)، أو بعد
حرف جر/مضاف (لبيت سالم/خالد، باب قبو/سرداب عارٍ).

المبدأ العام (امتناع مرجع عارٍ، لا مطاردة معجم): فرق خام
وحيد موضعي في إطار مشترك قوي (طول متساوٍ >=4، مشترك
>=3، درجة سادس عشر >=0.55) واقع في موضع مرجع عارٍ
نحويًا — فاعل أول الجملة، أو بعد كان/صار، أو مفعول بعد
فعل غير إدراكي، أو بعد حرف جر، أو مضاف إليه بعد اسم
عارٍ — غامض بنيويًا: قد يكون حدثًا قصصيًا بمرجع مختلف
خارج المعجم أو تصحيحًا صامتًا، ولا دليل يفصل. السلامة
أولًا (FP شديدة أخطر من FN مراجعة): سقف 0.50 ومراجعة
بشرية بقص صفري، بلا ادعاء اختلاف.

تمييز المواضع القابلة للفصل (لا يُمتنع عنها):
- مسند/صفة خبرية بعد اسم معرّف (الصوت غريب/عجيب، الجو
  ملبد/غائم) وفعل مضارع قبل مفعول معرّف (أطالع/أنظر
  الطريق): موضع مسند لا مرجع.
- فرق فعلي الطرفين (ماضٍ بتاء حملت/شلت) وفرق ببادئة
  جر (بسرعة/بهدوء) واسم فاعل خبري بعد كان/أول الجملة
  قبل حرف جر (واقف/جالس عند) وصفة شائعة/قالب فعيل أو
  أفعل أو مؤنثة بعد اسم عارٍ (باب قديم/عتيق).
- حراس القائمة لا تُمس ولا تُكسر: تصحيح «مو X» الصريح
  وكشف «مو X» القصصي، قرابة/لون/طقس/حيوان (ما حرسه
  الأساس بسقف يبقى، وما مرّ منه عارٍ بلا إطار يمتنع
  عنه هنا مراجعةً لا قصًّا)، سياق اسم علم صريح
  (معي/باسم/اسمه/اسمها/اسمي) يبقى محاولة، مرادف مدمج
  مفاهيميًا (مصباح/فانوس، جواد/حصان) فرقه فارغ، نفس
  نوع الحيوان (وزة/إوزة)، سكن عام (كوخ/بيت).
الصمت/المحاذاة/VAD تفويض حرفي للسادس عشر فلا تراجع.
اقتراحات السادس عشر المضروبة تُنزَّل review بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_seventeenth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). التكامل في برنامج.py
للمنسق وحده؛ هذا الملف لا يعدّل أي ملف قائم ولا حالة
البناء.
حدود: مرجع عارٍ بصيغة صفة/اسم فاعل خبري أو ببادئة جر
أو بعد اسم معرّف قد يمر؛ تصحيح صامت وحيد المرجع العاري
بلا علامة يصير FN مراجعة لا قصًا (ثمن الامتناع المعلن)؛
مرادف مرجع عارٍ مجهول مفاهيميًا يُمتنع عنه كذلك؛
فورمانت/نص مركب لا راوٍ بشري موسوم، لا سماع/مشاهدة
بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_seventeenth /
detect_retakes_seventeenth / propose_silence_seventeenth /
align_seventeenth / select_vad_seventeenth /
analyze_seventeenth / run_tests.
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
__all__ = ["pair_similarity_seventeenth",
           "detect_retakes_seventeenth",
           "propose_silence_seventeenth", "align_seventeenth",
           "select_vad_seventeenth", "analyze_seventeenth",
           "run_tests", "main"]
_CACHE = {}
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_NAME_CTX = {"معي", "باسم", "اسمه", "اسمها", "اسمي"}
_COPULA = {"كان", "كنت", "كانت", "صار", "صارت", "يصير",
           "يكون", "اصبح", "أصبح"}
_PRONOUN = {"انا", "أنا", "هو", "هي", "احنا", "نحن", "انت",
            "انتي", "هم", "هن"}
_PREP = {"في", "من", "علي", "على", "الي", "إلى", "عن",
         "بعد", "قبل", "داخل", "خارج", "وسط", "حول",
         "نحو", "صوب", "عند", "مع", "جنب", "قرب", "ورا",
         "قدام", "تحت", "فوق", "بين", "لدى", "لدي"}
_NEG = {"مو", "مش", "ما", "لا", "لم", "لن", "ليس", "ليست",
        "ماني", "ماهو", "مب", "ابدا", "أبدا"}
_NUMBER = {"واحد", "وحده", "اثنين", "اثنتين", "ثلاثه",
           "ثلاث", "اربعه", "اربع", "خمسه", "خمس", "سته",
           "ست", "سبعه", "سبع", "ثمانيه", "ثمان", "تسعه",
           "تسع", "عشره", "عشر", "اول", "ثاني", "ثالث",
           "رابع", "خامس", "مره", "مرتين", "مرات"}
# صفات شائعة عامة (موضع صفة لا مرجع) بصيغة مطبعة
_ADJECTIVE = {
    "غريب", "عجيب", "قديم", "عتيق", "جديد", "كبير", "ضخم",
    "صغير", "طويل", "قصير", "واسع", "رحب", "ضيق", "عالي",
    "مرتفع", "منخفض", "مظلم", "معتم", "مضيء", "بعيد",
    "قريب", "سريع", "بطيء", "هادي", "هادئ", "ساكن",
    "ملبد", "غايم", "غائم", "ضبابي", "مغبر", "بارد", "حار",
    "مهجور", "خربان", "مكسور", "مفتوح", "مسكر", "مغلق",
    "واقف", "جالس", "قاعد", "نايم", "نائم", "ماشي",
    "ثقيل", "خفيف", "قوي", "ضعيف", "نظيف", "وسخ",
    "جميل", "قبيح", "حلو", "مر", "صدئ", "صدي"}
# أفعال قصصية شائعة بلا تاء ماضٍ (موضع مفعول بعدها مرجع)
_VERB = {
    "طلع", "نزل", "دخل", "خرج", "راح", "جاء", "جا", "وصل",
    "وقف", "قعد", "جلس", "مشي", "مشى", "جري", "جرى",
    "ركض", "فتح", "سكر", "طرق", "نادي", "نادى", "لقي",
    "لقى", "وجد", "شال", "حمل", "حط", "رفع", "اخذ", "أخذ",
    "ترك", "مسك", "شد", "دفع", "سحب", "رمي", "رمى",
    "شايل", "حاطط", "رافع", "ماسك", "لابس", "راكب"}


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _sixteenth():
    return _load("seventeenth_sixteenth",
                 "مرشح-hybrid-السادس-عشر.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _bare_form(tok):
    """نزع ألف تنوين النصب للمقارنة المعجمية فقط."""
    return tok[:-1] if tok.endswith("ا") and len(tok) >= 4 \
        else tok


def _faail(tok):
    return len(tok) == 4 and tok[1] == "ا"


def _faiil(tok):
    return len(tok) == 4 and tok[2] == "ي"


def _afal(tok):
    return len(tok) == 4 and tok[0] == "ا"


def _verb_like_prev(prev):
    return prev in _VERB or (
        prev.endswith("ت") and len(prev) >= 3)


def _bare_referent_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    if base["score"] < 0.55 or base.get("animal_guard") \
            or base.get("sixteenth_guard"):
        return None
    # حراس مو X / تصحيح وكشف قصصي: قرار الأساس وحده
    if base.get("correction"):
        return None
    if not (base.get("diff_a") or base.get("diff_b")):
        return None
    if any("سكن عام" in str(n)
           for n in (base.get("notes") or [])):
        return None
    ta, tb = _norm_toks(text_a), _norm_toks(text_b)
    if len(ta) != len(tb) or len(ta) < 4:
        return None
    if set(ta) & set(tb) & _NAME_CTX:
        return None
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    spots = [i for i, (x, y) in enumerate(zip(ta, tb))
             if x != y]
    if len(spots) != 1 or len(ta) - 1 < 3:
        return None
    i = spots[0]
    x, y = ta[i], tb[i]
    prev = ta[i - 1] if i > 0 else None
    nxt = ta[i + 1] if i + 1 < len(ta) else None
    if len(x) < 3 or len(y) < 3:
        return None
    if x in _NEG or y in _NEG or x in _NUMBER \
            or y in _NUMBER or x in _PREP or y in _PREP \
            or x in _PRONOUN or y in _PRONOUN \
            or x in _COPULA or y in _COPULA:
        return None
    # نفس نوع الحيوان بصيغتين: مرادف نوع لا استبدال
    sx = _sixteenth()._species_of(x)
    sy = _sixteenth()._species_of(y)
    if sx and sx == sy:
        return None
    # فرق فعلي/بادئة جر/صفة: موضع مسند أو صفة لا مرجع
    if x.endswith("ت") and y.endswith("ت"):
        return None
    if x.startswith("ب") and y.startswith("ب") \
            and len(x) >= 4 and len(y) >= 4:
        return None
    if _bare_form(x) in _ADJECTIVE \
            or _bare_form(y) in _ADJECTIVE:
        return None
    if nxt and nxt.startswith("ال") and len(nxt) > 3 \
            and x[0] in "ايتن" and y[0] in "ايتن":
        return None  # فعل مضارع قبل مفعول معرّف
    prev_is_verb = prev is not None and _verb_like_prev(prev)
    prev_is_prep = prev in _PREP if prev else False
    if prev is not None and not prev_is_verb \
            and not prev_is_prep and prev not in _COPULA:
        # بعد اسم عارٍ: صفة تابعة بقالبها لا مضاف إليه
        if _faiil(x) and _faiil(y):
            return None
        if _afal(x) and _afal(y):
            return None
        if x.endswith("ه") and y.endswith("ه"):
            return None
    # تحديد موضع المرجع العاري
    if i == 0:
        if _faail(x) and _faail(y) \
                and (nxt is None or nxt in _PREP):
            return None  # اسم فاعل خبري أول الجملة
        frame = "فاعل عارٍ أول الجملة"
    elif prev.startswith("ال") and len(prev) > 3:
        return None  # خبر/مسند بعد اسم معرّف لا مرجع عارٍ
    elif prev in _PRONOUN or prev in _NEG \
            or prev in _NUMBER or _bare_form(prev) \
            in _ADJECTIVE:
        return None
    elif prev in _COPULA:
        if _faail(x) and _faail(y) \
                and (nxt is None or nxt in _PREP):
            return None  # اسم فاعل خبري بعد كان
        frame = "مرجع عارٍ بعد «%s»" % prev
    elif prev_is_prep:
        frame = "مرجع عارٍ بعد حرف جر «%s»" % prev
    elif prev_is_verb:
        frame = "مفعول عارٍ بعد فعل غير إدراكي «%s»" % prev
    else:
        frame = "مضاف إليه عارٍ بعد «%s»" % prev
    return (0.50,
            "امتناع مرجع مجهول عارٍ (سابع عشر): «%s» "
            "مقابل «%s» فرق وحيد %s في إطار مشترك قوي "
            "بلا تنوين ولا تعريف ولا علامة تصحيح — قد "
            "يكون مرجعًا قصصيًا مختلفًا خارج المعجم أو "
            "تصحيحًا صامتًا، مراجعة بشرية بقص صفري لا "
            "اقتراح قص" % (x, y, frame),
            "bare_unknown_referent_abstain")


def pair_similarity_seventeenth(text_a, text_b):
    base = _sixteenth().pair_similarity_sixteenth(
        text_a, text_b)
    out = {**base, "seventeenth_candidate": True,
           "component": "pair_similarity_sixteenth"
                        "+bare_unknown_referent_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _bare_referent_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_sixteenth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["seventeenth_guard"] = reason
        out["seventeenth_guard_kind"] = kind
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_seventeenth(sentences, max_gap=6.0,
                               likely=0.55, review=0.42):
    det = _sixteenth().detect_retakes_sixteenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_seventeenth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "seventeenth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("seventeenth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع مرجع عارٍ (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["seventeenth_guard"],
                "seventeenth_guard_kind":
                    sim["seventeenth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "seventeenth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "seventeenth_candidate": True,
            "component": "detect_retakes_sixteenth"
                         "+bare_unknown_demotion",
            "seventeenth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_seventeenth(samples, sr=SR,
                                min_silence=0.9, keep=0.25):
    spans, meta = _sixteenth().propose_silence_sixteenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "seventeenth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "seventeenth_candidate": True,
                 "component": "propose_silence_sixteenth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_seventeenth(script, samples, sr=SR, anchors=None):
    words, meta = _sixteenth().align_sixteenth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "seventeenth_candidate": True,
                   "component": "align_sixteenth_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_seventeenth(samples, sr=SR):
    info = dict(_sixteenth().analyze_sixteenth(samples, sr))
    info["seventeenth_candidate"] = True
    return info


def select_vad_seventeenth(samples, sr=SR):
    sel = dict(_sixteenth().select_vad_sixteenth(samples, sr))
    sel["candidate"] = "hybrid_seventeenth"
    sel["seventeenth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    for name, a, b in [
            ("لقيت سنجاب/قنفذ عارٍ يُمتنع <=0.50",
             "لقيت سنجاب صغير عند فتحة المخزن",
             "لقيت قنفذ صغير عند فتحة المخزن"),
            ("فاعل أول الجملة سنجاب/قنفذ يُمتنع <=0.50",
             "سنجاب صغير واقف عند باب الحوش",
             "قنفذ صغير واقف عند باب الحوش"),
            ("طلع سنجاب/قنفذ يُمتنع <=0.50",
             "طلع سنجاب من تحت كوم الحطب",
             "طلع قنفذ من تحت كوم الحطب"),
            ("رفعت منظار/مجهر عارٍ يُمتنع <=0.50",
             "رفعت منظار قديم من فوق الصندوق",
             "رفعت مجهر قديم من فوق الصندوق"),
            ("لبيت سالم/خالد عارٍ يُمتنع <=0.50",
             "مشيت لبيت سالم بعد صلاة العشاء",
             "مشيت لبيت خالد بعد صلاة العشاء"),
            ("باب قبو/سرداب عارٍ يُمتنع <=0.50",
             "دخلت من باب قبو مظلم",
             "دخلت من باب سرداب مظلم"),
            ("كان سنجاب/قنفذ واقف يُمتنع <=0.50",
             "كان سنجاب واقف عند الباب",
             "كان قنفذ واقف عند الباب")]:
        r = pair_similarity_seventeenth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("seventeenth_guard"), r["score"])
    for name, a, b in [
            ("أطالع/أنظر مسند لا يُمتنع",
             "وقفت عند السور أطالع الطريق",
             "وقفت عند السور أنظر الطريق"),
            ("الصوت غريب/عجيب خبر لا يُمتنع",
             "كان الصوت غريب ورا الجدار",
             "كان الصوت عجيب ورا الجدار"),
            ("الجو ملبد/غائم طقس مرادف لا يُمتنع",
             "كان الجو ملبد فوق الوادي",
             "كان الجو غائم فوق الوادي"),
            ("حملت/شلت مسند أول لا يُمتنع",
             "حملت سلة الرطب إلى البوابة",
             "شلت سلة الرطب إلى البوابة"),
            ("بسرعة/بهدوء حال لا يُمتنع",
             "مشيت بسرعة نحو باب الحوش",
             "مشيت بهدوء نحو باب الحوش"),
            ("كنت واقف/جالس عند لا يُمتنع",
             "كنت واقف عند باب الحوش",
             "كنت جالس عند باب الحوش"),
            ("معي ناصر/فهد اسم علم لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("تصحيح مو X يبقى",
             "سمعت صوت بطة عند الماء",
             "لا سمعت صوت إوزة عند الماء مو بطة"),
            ("مصباح/فانوس مرادف مدمج لا يُمتنع",
             "علقت مصباح قديم فوق باب الدكان",
             "علقت فانوس قديم فوق باب الدكان"),
            ("وزة/إوزة نفس النوع لا يُمتنع",
             "لقيت وزة بيضاء عند الماء",
             "لقيت إوزة بيضاء عند الماء"),
            ("كوخ/بيت سكن عام لا ينكسر",
             "لقيت كوخ مهجور آخر الوادي",
             "لقيت بيت مهجور آخر الوادي")]:
        r = pair_similarity_seventeenth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("seventeenth_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("لون أخضر/أصفر يبقى محروسًا",
             "كان لون الباب أخضر من زمان",
             "كان لون الباب أصفر من زمان"),
            ("قرابة عمي/خالي تبقى محروسة",
             "ناديت ابن عمي من عند السوق",
             "ناديت ابن خالي من عند السوق"),
            ("حيوان بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية")]:
        r = pair_similarity_seventeenth(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "لقيت سنجاب صغير عند فتحة المخزن"},
        {"start": 2.5, "end": 4.5,
         "text": "لقيت قنفذ صغير عند فتحة المخزن"},
        {"start": 5.0, "end": 7.0, "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب ولمحت ظلا واقفا"}]
    det = detect_retakes_seventeenth(sents)
    chk("تسلسل: مرجع عارٍ مراجعة بقص صفري لا اقتراح",
        det["seventeenth_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["seventeenth_demoted_proposals"])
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
                 "candidate": "hybrid_seventeenth",
                 "reason": "مرشح hybrid السابع عشر اختياري "
                           "صريح فقط: أضف --opt-in لتشغيله؛ "
                           "بدونه لا قراءة ملف ولا تشغيل "
                           "ولا فرض افتراضي",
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
                {**detect_retakes_seventeenth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _sixteenth()._animal()._fifteenth() \
                ._fourteenth()._thirteenth()._twelfth() \
                ._eleventh()._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_seventeenth(x, sr)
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
