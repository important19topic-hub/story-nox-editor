#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-التاسع.py — مرشّح تاسع فوق مرشح-hybrid-الثامن.py.
يصلح فشلي بوابة الثامن المحتجزة التي صارت مكشوفة
(16/18: خطط TP11/FP0/FN1 وأزواج TP17/FP1/FN1 شديدة1؛
محاذاة بلا مراسٍ أسوأ 0.0705 ومتوسط 0.0430 وwithin100
‏0.8618 ومراسٍ أسوأ 0.0612 ومتوسط 0.0361 وصمت 16/16)
بمبادئ عامة لا بحفظ أزواج/خطط البوابة:

الفشلان المكشوفان وجذراهما العامة:
1) FN خطط باعتراض زمني: «دقيقة أوزنها» بين محاولتين
   لم تُعرف اعتراضًا لأن أفعال التحضير في الخامس قائمة
   جذور مغلقة (رتب/جهز/ضبط...) لا تشمل أفعال معالجة
   عامة (وزن/عدّ/جرّب/تأكد) بضمير مفعول، فلم يُفحص
   زوج التخطي رغم تشابهه 0.922.
2) FP أزواج شديدة طقس: «ثلج/قارس مقابل غائم/رطب»
   ‏0.5708 لأن معجم طقس الثامن أسماء فقط (مطر/ثلج/
   غيم/رطوبة) وصفات الطقس المشتقة (غائم/قارس/رطب/
   جاف/حار/بارد/مشمس/ممطر...) غائبة فلا حارس خانة.
   وFN الزوج الوحيد الموروث «طبيبا/دكتورا» 0.50:
   حارس التنوين الأحادي من السادس يسبق كانن مرادفات
   الثامن (دكتور←طبيب) فيقرأ المرادف المنوّن استبدالًا.

مبادئ التاسع العامة:
أ) اعتراضات زمنية عامة: علامة انتظار/زمن قصير في أول
   الجملة القصيرة (دقيقة/ثانية/لحظة/شوي/مهلة/برهة/
   استنى/انتظر/اصبر/تمهل/خليني/وقف، بصيغ الجمع
   والتثنية) وبقيتها حشو أو فعل معالجة/تحضير بصيغة
   المتكلم: جذر معالجة عام موسّع (وزن/عد/قيس/جرب/
   شيك/تأكد/تحقق/فتش/استعد/تنفس + جذور الخامس) أو
   أي فعل متكلم بضمير مفعول ملتصق (ها/ه/هم/هن/ني)
   عدا جذور الإدراك/الحركة/الكلام القصصية (سمع/شوف/
   لمح/ركض/دخل/نادى...)، مع مفعول واحد أو ضمير جر
   واحد على الأكثر. «ثانية أسمع الصوت» و«دقيقة
   أسمعها» و«استنى عند الباب» ليست اعتراضًا؛ الاعتراض
   لا يقص وحده بل يفتح فحص زوج التخطي فقط وتشابه
   المحاولتين هو الحاسم.
ب) صفات طقس مشتقة في خانة الطقس على الكلمات الخام:
   صفات مذكرة/مؤنثة/لهجة (غائم/غائمة، قارس، رطب،
   جاف، حار، بارد، دافئ، معتدل، مشمس، ممطر، مثلج،
   ضبابي، عاصف، مغبر، صافٍ، هادئ، صيفي، شتوي)
   وأسماء جمع/مصادر (غيوم/أمطار/ثلوج/رياح/عواصف/
   رطوبة/جفاف/حرارة/برودة/صقيع/جليد/رذاذ/ندى)
   بعناقيد كانن للمرادف/الشدة (قارس←برد، حار/قائظ
   ←حر، غائم/ملبد/مكفهر←غيم، ممطر/ماطر/هاطل/رذاذ
   ←مطر، مثلج←ثلج، ضبابي←ضباب، عاصف←عاصفة، مغبر
   ←غبار، مشمس/صحو←صافٍ، خانق←رطب، نسيم←ريح)
   فلا يُحرس مرادف الطقس، وعضوان مختلفان من الخانة
   في استبدال محاذٍ 1-1 داخل إطار مشترك يسقّفان عند
   0.50 كحارس خانات الثامن.
ج) كانن يسبق حارس التنوين: الكلمة المنوّنة نصبًا
   (ألف أخيرة) التي جذعها عضو خانة/كانن معروف تُستبدل
   بعضوها الكانن (طبيبا/دكتورا←طبيب، جوادا←حصان،
   منزلا←بيت، غائما←غيم) قبل إعادة تقييم الزوج
   بالثامن، ولا يُعتمد التقييم الجديد إلا إن كان في
   الأصلي حارس تنوين أحادي واختفى في الجديد بلا
   حارس خانة خام وارتفعت الدرجة؛ استبدال خانة حقيقي
   منوّن (كتابا/دفترا، طبيبا/مهندسا، باردا/حارا)
   يبقى محروسًا لأن الكانن نفسه مختلف.
المحاذاة وقص الصمت: مكوّنا الثامن حرفيًا بوسم جديد،
وتفحصهما بوابة محتجزة جديدة تمامًا. كل النواتج
اقتراحات قص فقط: auto_delete=False وauto_apply=False
واعتماد بشري، إبقاء المحاولة الأخيرة، لا حذف آلي ولا
B-roll ولا ثري دي ولا نشر ولا مدفوع. لا يُفرض
افتراضيًا أبدًا حتى لو نجح بوابته (بيانات مركبة)؛
الدمج في برنامج.py للمنسق أمر اختياري صريح --opt-in
فقط بمساعدة تذكر نتيجة البوابة بصدق.
حدود: معجم طقس/مرادفات يدوي بلا تضمين دلالي (صفة
غائبة قد تفلت ومرادف غير مسجل قد يُحرس)، اعتراض
زمني بفعل معالجة قد يفتح فحص تخطٍّ لحدث قصصي قصير
والتشابه وحده يحسم، فورمانت مركّب لا راوٍ بشري
موسوم، محاذاة بلا نموذج فونيمي، لا سماع بشري ولا
فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_ninth / detect_retakes_ninth /
align_ninth / propose_silence_ninth / run_tests.
CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_ninth", "detect_retakes_ninth",
           "align_ninth", "propose_silence_ninth",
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


def _eighth():
    return _load("ninth_eighth", "مرشح-hybrid-الثامن.py")


# =====================================================================
# 1) صفات طقس مشتقة: خانة طقس موسّعة بعناقيد كانن
# =====================================================================
# الصيغ مطبّعة (ة←ه، إ/أ/آ←ا، ى←ي، ئ←ي، ؤ←و) وبلا «ال».
_WEATHER_CANON = {
    # سماء/غيوم
    "غايم": "غيم", "ملبد": "غيم", "مكفهر": "غيم",
    "سحاب": "غيم", "سحابه": "غيم", "غيوم": "غيم",
    "مشمس": "صافي", "صحو": "صافي", "صافي": "صافي",
    # هطول
    "ممطر": "مطر", "ماطر": "مطر", "هاطل": "مطر",
    "منهمر": "مطر", "امطار": "مطر", "رذاذ": "مطر",
    "مثلج": "ثلج", "ثلجي": "ثلج", "ثلوج": "ثلج",
    # رؤية/هواء
    "ضبابي": "ضباب", "شبوره": "ضباب", "مغبر": "غبار",
    "عاصف": "عاصفه", "عواصف": "عاصفه", "رياح": "ريح",
    "هواء": "ريح", "نسيم": "ريح", "هادي": "هادي",
    # حرارة/رطوبة: الشدة والمرادف عنقود واحد
    "قارس": "برد", "زمهرير": "برد", "بارد": "برد",
    "بروده": "برد", "حار": "حر", "قايظ": "حر",
    "قيظ": "حر", "حراره": "حر", "دافي": "دافي",
    "معتدل": "معتدل", "منعش": "معتدل",
    "رطب": "رطب", "خانق": "رطب", "رطوبه": "رطب",
    "جاف": "جاف", "جفاف": "جاف",
    # أسماء/صفات مشتقة أخرى
    "صقيع": "جليد", "جليد": "جليد", "ندي": "ندي",
    "صيفي": "صيفي", "شتوي": "شتوي",
}
_WEATHER_MEMBERS = {
    "مطر", "ثلج", "ضباب", "غيم", "ريح", "عاصفه", "رعد",
    "برق", "شمس", "قمر", "نجم", "برد", "حر", "صافي",
    "غبار", "دافي", "معتدل", "رطب", "جاف", "هادي",
    "جليد", "ندي", "صيفي", "شتوي",
}


def _weather_of(tok):
    """عضو خانة الطقس الكانن لكلمة خام، أو None. التطبيع
    الصرفي من الثامن (ال/ضمير/تأنيث/تنوين) فتلتقي
    غائمة/رطبة/جافة/حارة/باردة/مشمسة/ممطرة/ضبابية
    بصيغها المذكرة قبل الكانن."""
    eighth = _eighth()
    for cand in eighth._stem_candidates(tok):
        canon = _WEATHER_CANON.get(cand, cand)
        if canon in _WEATHER_MEMBERS:
            return canon
    return None


def _weather_guard(text_a, text_b):
    """استبدال طقس محاذٍ 1-1 بعضوين مختلفين. يرجع
    (عضو_أ, عضو_ب, كلمة_أ, كلمة_ب) أو None."""
    eighth = _eighth()
    ta, tb = eighth._tokens(text_a), eighth._tokens(text_b)
    na = [eighth._norm_raw(t) for t in ta]
    nb = [eighth._norm_raw(t) for t in tb]
    wa = [_weather_of(t) for t in ta]
    wb = [_weather_of(t) for t in tb]

    def same(i, j):
        return na[i] == nb[j] or (wa[i] and wa[i] == wb[j])

    n, m = len(ta), len(tb)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
    for j in range(1, m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            dp[i][j] = min(
                dp[i - 1][j] + 1, dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + (0 if same(i - 1, j - 1)
                                    else 1))
    subs, i, j = [], n, m
    while i > 0 and j > 0:
        if dp[i][j] == dp[i - 1][j - 1] + (
                0 if same(i - 1, j - 1) else 1):
            if not same(i - 1, j - 1):
                subs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif dp[i][j] == dp[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    for i, j in reversed(subs):
        if wa[i] and wb[j] and wa[i] != wb[j]:
            return (wa[i], wb[j], ta[i], tb[j])
    return None


# =====================================================================
# 2) كانن يسبق حارس التنوين الأحادي
# =====================================================================
def _canonicalize_tanwin(text):
    """استبدال الكلمة المنوّنة نصبًا بعضوها الكانن المعروف
    (خانة الثامن أو طقس التاسع) قبل أي حارس تنوين."""
    eighth = _eighth()
    out, changed = [], []
    for tok in eighth._tokens(text):
        norm = eighth._norm_raw(tok)
        canon = None
        if norm.endswith("ا") and len(norm) >= 4 \
                and not norm.startswith("ال"):
            canon = eighth._slot_of(tok) or _weather_of(tok)
        if canon and canon != norm:
            out.append(canon)
            changed.append((tok, canon))
        else:
            out.append(tok)
    return " ".join(out), changed


def pair_similarity_ninth(text_a, text_b):
    eighth = _eighth()
    base = eighth.pair_similarity_eighth(text_a, text_b)
    score = base["score"]
    guards = list(base.get("guards", []))
    notes = list(base.get("notes", []))
    superseded = []
    # ج) كانن قبل حارس التنوين: إعادة تقييم بالكانن إن
    # كان الحارس الأحادي حاضرًا واختفى بلا حارس خانة خام
    tanwin_guards = [g for g in guards
                     if "تنوين نصب" in g and "أحادي" in g]
    canon_changed = []
    if tanwin_guards:
        ca, cha = _canonicalize_tanwin(text_a)
        cb, chb = _canonicalize_tanwin(text_b)
        canon_changed = cha + chb
        if canon_changed and (ca != text_a or cb != text_b):
            alt = eighth.pair_similarity_eighth(ca, cb)
            alt_tanwin = [g for g in alt.get("guards", [])
                          if "تنوين نصب" in g and "أحادي" in g]
            if alt["score"] > score and not alt_tanwin \
                    and not alt.get("raw_slot_guard"):
                score = alt["score"]
                superseded = tanwin_guards
                guards = [g for g in guards
                          if g not in tanwin_guards]
                notes.append(
                    "كانن مرادفات يسبق حارس التنوين الأحادي "
                    f"(تاسع): {canon_changed} — المنوّن مرادف "
                    "العضو نفسه لا استبدال خانة")
    # ب) حارس صفات الطقس المشتقة في إطار مشترك
    weather = None
    contain = base.get("containment_sixth", 0.0)
    shared = base.get("shared_concepts", [])
    incomplete = base.get("incomplete_first", False)
    ret = eighth._seventh()._sixth()._fifth()._after() \
        ._hybrid()._retakes()
    v3 = eighth._seventh()._v3()
    restart = any(t in v3.RESTART_MARKERS
                  for t in ret.tokens(text_b)[:3])
    if contain >= 0.45 and len(shared) >= 2 \
            and not incomplete and not restart:
        weather = _weather_guard(text_a, text_b)
    if weather:
        wa, wb, ta_, tb_ = weather
        if score > 0.50:
            score = 0.50
        guards.append(
            f"استبدال طقس مشتق على الكلمات الخام (تاسع): "
            f"{ta_}({wa}) مقابل {tb_}({wb}) — طقس مختلف "
            "رغم تشابه الإطار")
    return {**base, "score": round(score, 4),
            "score_eighth": base["score"],
            "guards": guards, "notes": notes,
            "superseded_tanwin_guards": superseded,
            "canon_tanwin_changed": canon_changed,
            "weather_guard": list(weather) if weather else None,
            "severe_penalty": bool(guards),
            "ninth_candidate": True,
            "component": "pair_similarity_eighth"
                         "+weather_derived_guard"
                         "+canon_before_tanwin",
            "auto_delete": False, "auto_apply": False}


# =====================================================================
# 3) اعتراضات زمنية عامة + كشف محاولات تاسع
# =====================================================================
_TEMPORAL_MARKERS = {
    "دقيقه", "دقايق", "دقيقتين", "ثانيه", "ثواني",
    "ثانيتين", "لحظه", "لحظات", "لحظتين", "شوي", "شويه",
    "مهله", "برهه", "استني", "انتظر", "انتظري", "اصبر",
    "اصبري", "تمهل", "خليني", "خلني", "وقف", "هدي",
}
_HANDLING_ROOTS = (
    "وزن", "عد", "قيس", "جرب", "شيك", "تاكد", "تحقق",
    "فتش", "استعد", "تنفس", "هدا", "رتاح",
    "رتب", "جهز", "ضبط", "عيد", "بدا", "كمل", "خلص",
    "راجع", "سجل", "حضر", "ثبت", "شغل", "دور", "مسك",
    "حط", "شيل", "رفع", "نزل", "قفل", "فتح", "سكر",
    "طفي", "ولع", "صور", "كتب", "قرا", "حسب", "قارن",
)
_STORY_ROOTS = (
    "سمع", "شوف", "شاف", "حس", "لمح", "طالع", "راقب",
    "ركض", "مشي", "جري", "دخل", "طلع", "وصل", "رجع",
    "هرب", "نادي", "صرخ", "كلم", "سال", "اكل", "شرب",
    "نام", "قعد", "جلس", "وقف", "خاف", "بكي", "ضحك",
)
_FILLER_NINTH = {
    "بس", "طيب", "يعني", "قليلا", "قليل", "واحده",
    "واحد", "علي", "لي", "من", "جديد", "الاول", "اول",
    "ثاني", "مره", "شوي", "شويه",
}
_PREP_PRONOUNS = {"منها", "منه", "فيها", "فيه", "عليها",
                  "عليه", "لها", "له", "بها", "به", "معها",
                  "معه"}


def _verb_body(tok):
    """(جذر, ضمير_مفعول_ملتصق؟) لفعل متكلم يبدأ بألف."""
    t = _eighth()._norm_raw(tok)
    t = re.sub(r"[\u064b-\u0652]", "", t)
    if not t.startswith("ا") or len(t) < 3:
        return None, False
    body = t[1:]
    pronoun = False
    for suf in ("ها", "هم", "هن", "ني", "ه"):
        if body.endswith(suf) and len(body) - len(suf) >= 2:
            body = body[:-len(suf)]
            pronoun = True
            break
    return body, pronoun


def _is_handling_verb(tok):
    body, pronoun = _verb_body(tok)
    if not body:
        return False
    if body.startswith(_STORY_ROOTS):
        return False
    if body in _HANDLING_ROOTS or body.startswith(
            tuple(r for r in _HANDLING_ROOTS if len(r) >= 3)):
        return True
    # فعل معالجة عام بضمير مفعول ملتصق: أوزنها/أعدّها/
    # أجرّبها/أفتشها — الضمير يربطه بشيء يُعالج الآن
    return pronoun and len(body) >= 2


def _is_interjection_ninth(text):
    """اعتراض زمني عام قصير بلا حدث قصصي (فوق الخامس/v3)."""
    eighth = _eighth()
    fifth = eighth._seventh()._sixth()._fifth()
    if fifth._is_interjection_fifth(text):
        return True
    ret = fifth._after()._hybrid()._retakes()
    toks = [eighth._norm_raw(t) for t in ret.tokens(text)]
    toks = [re.sub(r"[\u064b-\u0652]", "", t) for t in toks]
    if not (0 < len(toks) <= 5):
        return False
    while toks and toks[0] in ("بس", "طيب", "يعني"):
        toks = toks[1:]
    if not toks or toks[0] not in _TEMPORAL_MARKERS:
        return False
    rest = toks[1:]
    if not rest:
        return True
    seen_verb = False
    objects = 0
    for t in rest:
        if t in _FILLER_NINTH or t in _TEMPORAL_MARKERS:
            continue
        if _is_handling_verb(t) and not seen_verb:
            seen_verb = True
            continue
        if seen_verb and objects == 0 and (
                t in _PREP_PRONOUNS or len(t) >= 2):
            objects += 1
            continue
        return False
    return seen_verb or all(
        t in _FILLER_NINTH or t in _TEMPORAL_MARKERS
        for t in rest)


def detect_retakes_ninth(sentences, max_gap=6.0, likely=0.55,
                         review=0.42):
    eighth = _eighth()
    fifth = eighth._seventh()._sixth()._fifth()
    hyb = fifth._after()._hybrid()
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
                "ninth_candidate": True}

    pairs = [(i, i + 1) for i in range(len(sents) - 1)]
    for i in range(len(sents) - 2):
        mid = sents[i + 1]["text"]
        if _is_interjection_ninth(mid) \
                or v3._is_interjection(mid, ret):
            pairs.append((i, i + 2))
        elif len(ret.tokens(mid)) <= 3:
            sim = pair_similarity_ninth(sents[i]["text"],
                                        sents[i + 2]["text"])
            if sim["incomplete_first"] \
                    or sim["prefix_incomplete"]:
                pairs.append((i, i + 2))
    for i, j in sorted(set(pairs)):
        if i in proposed:
            continue
        a, b = sents[i], sents[j]
        if len(ret.content_stems(a["text"])) < 2:
            continue
        gap = b["start"] - a["end"]
        sim = pair_similarity_ninth(a["text"], b["text"])
        skip = j - i - 1
        if gap <= max_gap and (sim["score"] >= likely or (
                sim["prefix_incomplete"]
                and sim["score"] >= review)):
            conf = min(0.97, 0.55 + 0.45 * sim["score"]
                       - 0.02 * max(0.0, gap - 1.0) - 0.03 * skip)
            if sim["prefix_incomplete"] \
                    or sim["incomplete_first"]:
                conf = max(conf, 0.85)
            kind = ("محاولة ناقصة" if sim["incomplete_first"]
                    else "محاولة معادة باعتراض" if skip
                    else "محاولة معادة")
            proposals.append(entry(
                i, j, sim, gap, kind, conf,
                "نفس المعنى في محاولة تالية قريبة (مرشح "
                "تاسع)؛ تُبقى الأخيرة"
                + ("؛ بينهما اعتراض زمني قصير يُراجع مع القص"
                   if skip else "")))
            proposed.add(i)
        elif j == i + 1 and gap <= max_gap \
                and sim["score"] >= review:
            e = entry(i, j, sim, gap, "تشابه يستحق مراجعة",
                      sim["score"],
                      "تشابه متوسط أو حارس استبدال/تكملة/شخص؛ "
                      "قد تكون تكملة أو حدثًا مختلفًا")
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
                p["ninth_candidate"] = True
                proposals.append(p)
    except Exception:
        pass
    proposals.sort(key=lambda p: p["cut"]["start"])
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "ninth_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "وباعتماد بشري"}


def propose_silence_ninth(samples, sr=16000, min_silence=0.9,
                          keep=0.25):
    spans, meta = _eighth().propose_silence_eighth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    for span in spans:
        if isinstance(span, dict):
            span["auto_delete"] = False
            span["auto_apply"] = False
            span["needs_human_approval"] = True
    return spans, {**meta, "ninth_candidate": True,
                   "component": "propose_silence_eighth",
                   "auto_delete": False, "auto_apply": False}


def align_ninth(script_text, samples, anchors=None, sr=16000):
    """محاذاة الثامن حرفيًا بوسم تاسع (بلا مراسٍ سابع،
    بمراسٍ إجماع Ga/Gi/Vae بلا V وحارس شذوذ)."""
    words, meta = _eighth().align_eighth(
        script_text, samples, anchors=anchors, sr=sr)
    return words, {**meta, "ninth_candidate": True,
                   "component": "align_eighth",
                   "auto_delete": False, "auto_apply": False}


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: بوابة الثامن المكشوفة
# وأمثلة تعميم اعتراض زمني/طقس مشتق/كانن تنوين؛ لا بيانات
# البوابة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    eighth = _eighth()

    # فشلا الثامن المكشوفان يُصلحان بمبدأ عام
    h = pair_similarity_ninth(
        "كان الجو ثلج والهواء قارس",
        "كان الجو غائم والهواء رطب")
    chk("exposed_eighth_weather_fp_fixed",
        h["score"] < 0.55 and h["weather_guard"], h)
    h = pair_similarity_ninth(
        "شفت طبيبا يعبر عند باب العيادة",
        "لمحت دكتورا يمر قرب بوابة العيادة")
    chk("exposed_eighth_tanwin_fn_fixed",
        h["score"] >= 0.55 and h["superseded_tanwin_guards"]
        and h["score_eighth"] < 0.55, h)
    chk("exposed_eighth_interjection_fixed",
        _is_interjection_ninth("دقيقة أوزنها"))

    # تعميم اعتراضات زمنية عامة ورفض حدث قصصي
    for t, want in (
            ("دقيقة أوزنها", True), ("لحظة أعدّها", True),
            ("ثواني أجرّبها", True), ("شوي أتأكد منها", True),
            ("دقيقتين أفتشها", True),
            ("لحظة واحدة أوزن السلة", True),
            ("بس دقيقة أشيّكها", True),
            ("مهلة أتنفس", True), ("وقف أعدّ النقود", True),
            ("خليني أتحقق منها", True),
            ("ثانية أسمع الصوت", False),
            ("دقيقة أسمعها", False),
            ("استنى عند الباب", False),
            ("دقيقة بس سمعت صوتا", False),
            ("بعد دقيقة وصلت البيت", False),
            ("لحظة ركضت صوب الباب", False),
            ("سمعت صوتا غريبا", False)):
        chk(f"interjection:{t}",
            _is_interjection_ninth(t) == want, t)

    # تعميم صفات طقس مشتقة (مذكر/مؤنث/جمع) تُحرس
    for a, b in (
            ("كان الجو مشمس والهواء جاف",
             "كان الجو غائم والهواء رطب"),
            ("صارت السماء غائمة قبل المغرب",
             "صارت السماء صافية قبل المغرب"),
            ("كان الهواء باردا عند الفجر",
             "كان الهواء حارا عند الفجر"),
            ("نزلت أمطار غزيرة على القرية",
             "نزلت ثلوج كثيفة على القرية"),
            ("كان الجو ضبابيا عند البحيرة",
             "كان الجو مغبرا عند البحيرة"),
            ("صار الهواء عاصفا آخر الليل",
             "صار الهواء هادئا آخر الليل")):
        h = pair_similarity_ninth(a, b)
        chk(f"weather_guard:{a[:18]}",
            h["score"] < 0.55 and h["weather_guard"], h)
    # مرادفات/عناقيد طقس لا تُحرس (لا FN)
    for a, b in (
            ("كان الجو غائم فوق القرية",
             "كان الجو ملبد فوق القرية"),
            ("كان الهواء قارس عند الفجر",
             "كان الهواء بارد عند الفجر"),
            ("كان الجو ممطر ذيك الليلة",
             "كان الجو ماطر ذيك الليلة"),
            ("صارت السماء مشمسة بعد الظهر",
             "صارت السماء صافية بعد الظهر"),
            ("كان الهواء رطب داخل القبو",
             "كان الهواء خانق داخل القبو")):
        h = pair_similarity_ninth(a, b)
        chk(f"weather_synonym_not_guarded:{a[:18]}",
            h["score"] >= 0.55 and not h["weather_guard"], h)

    # كانن تنوين: مرادف منوّن يُنقَذ وخانة مختلفة تبقى
    for a, b, want in (
            ("شفت جوادا أبيض عند البئر",
             "شفت حصانا أبيض عند البئر", True),
            ("سكنت منزلا قديما جنب السوق",
             "سكنت بيتا قديما جنب السوق", True),
            ("قابلت معلما عند باب المدرسة",
             "قابلت أستاذا عند باب المدرسة", True),
            ("حملت كتابا ثقيلا إلى السيارة",
             "حملت دفترا ثقيلا إلى السيارة", False),
            ("شفت طبيبا عند باب العيادة",
             "شفت مهندسا عند باب العيادة", False),
            ("كان الجو باردا عند الفجر",
             "كان الجو حارا عند الفجر", False)):
        h = pair_similarity_ninth(a, b)
        chk(f"canon_tanwin:{a[:18]}",
            (h["score"] >= 0.55) == want, h)

    # بوابات مكشوفة: أزواج كل البوابات السابقة قبل/بعد
    # بلا تراجع، وبوابة الثامن تصلح تمامًا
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

    exposed = {}
    for name, fn_ in (
            ("hybrid", "بوابة-تعميم-hybrid.py"),
            ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
            ("later", "بوابة-مرشح-hybrid-لاحق.py"),
            ("after", "بوابة-مرشح-hybrid-بعد-اللاحق.py"),
            ("fifth", "بوابة-مرشح-hybrid-الخامس.py"),
            ("sixth", "بوابة-مرشح-hybrid-السادس.py"),
            ("seventh", "بوابة-مرشح-hybrid-السابع.py"),
            ("v3", "بوابة-تعميم-v3.py"),
            ("eighth", "بوابة-مرشح-hybrid-الثامن.py")):
        gate = _load(f"ninth_exposed_{name}", fn_)
        before = metrics(gate.GATE_PAIRS,
                         eighth.pair_similarity_eighth)
        after = metrics(gate.GATE_PAIRS,
                        pair_similarity_ninth)
        exposed[name] = {"before_eighth": before,
                         "after_ninth": after}
        chk(f"exposed_pairs_no_regression:{name}",
            after["tp"] >= before["tp"]
            and after["fp"] <= before["fp"]
            and after["fn"] <= before["fn"]
            and after["severe_fp"] <= before["severe_fp"],
            exposed[name])
    chk("exposed_eighth_pairs_fully_fixed",
        exposed["eighth"]["after_ninth"] == {
            "tp": 18, "fp": 0, "fn": 0, "tn": 18,
            "severe_fp": 0}, exposed["eighth"])

    # خطط بوابة الثامن المكشوفة الأربع: FN الاعتراض يصلح
    gate_eighth = _load("ninth_gate_eighth",
                        "بوابة-مرشح-hybrid-الثامن.py")

    def plan_sents(spec):
        sents_out, t = [], spec["lead"]
        for text, _label, gap in spec["plan"]:
            dur = max(0.8, 0.35 * len(text.split()))
            sents_out.append({"start": round(t, 3),
                              "end": round(t + dur, 3),
                              "text": text})
            t += dur + gap
        return sents_out

    plans_exposed = {}
    for name, spec in gate_eighth.GATE_PLANS.items():
        sents = plan_sents(spec)
        expected = [i for i, (_t, label, _g)
                    in enumerate(spec["plan"])
                    if label == "propose_cut_retake"]
        before = sorted(
            p["first_index"] for p in
            eighth.detect_retakes_eighth(sents)["proposals"])
        det = detect_retakes_ninth(sents)
        after = sorted(p["first_index"]
                       for p in det["proposals"])
        plans_exposed[name] = {"expected": expected,
                               "before_eighth": before,
                               "after_ninth": after}
        chk(f"exposed_eighth_plan_fixed:{name}",
            after == expected and not det["auto_delete"]
            and not det["auto_apply"], plans_exposed[name])
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_pairs": exposed,
            "exposed_eighth_plans": plans_exposed}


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
        print(json.dumps(detect_retakes_ninth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
