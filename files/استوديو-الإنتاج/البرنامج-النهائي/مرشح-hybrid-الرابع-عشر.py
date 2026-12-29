#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الرابع-عشر.py — مرشح رابع عشر فوق الثالث عشر.
يعالج FN الأزواج الوحيدة الباقية في بوابة الثالث عشر
المحتجزة المكشوفة (30/30، أزواج TP17/FP0/FN1 شديدة0):
«لقيت كوخا مهجورا آخر الوادي» / «وجدت بيتا مهجورا آخر
الوادي» درجة 0.5. الصمت والمحاذاة وVAD تفويض حرفي
للثالث عشر، فلا أكل صمت ولا تراجع محاذاة من هذا المرشح.

تشخيص عام (لا حفظ حالة): المعجم المفاهيمي القائم يطبّع
أسماء السكن العام «منزل/دار» إلى مفهوم «بيت» فتمر
إعادة صياغتها، لكن «كوخ/مسكن» خارج الفئة فيضربهما
حارس خانة المكان كأنهما مؤسسة مختلفة (مدرسة/جامعة)
رغم تطابق تسلسل المفاهيم كله عدا موضع السكن الواحد
(درجة قبل الحارس 0.8171 مكشوفة، احتواء 0.8، مشترك 4/5).
المبدأ: إكمال فئة السكن العام البسيط (كوخ/بيت/منزل/
دار/مسكن) — أسماء يتبادلها الراوي لمرجع سكني واحد
مهجور/صغير — لا إلغاء حارس المكان. يُرفع الحارس فقط
إن اجتمع: (1) الفرق المفاهيمي موضع واحد بالضبط من
الفئة في الطرفين وتسلسل المفاهيم متطابق عدا ذلك
الموضع؛ (2) كل الحراس القائمة حراس خانة مكان فقط،
بلا حارس قرابة/لون/طقس وبلا كشف «مو X» قصصي وبلا
تصحيح صريح وبلا تقدم زمني؛ (3) لا نفي (مو/مش/ما/لا/
ليس...) ولا علامة تقدم/تتابع (ثم/بعدها/صار...) في أي
طرف؛ (4) إطار قوي: مشترك >= 3 واحتواء >= 0.75 ودرجة
قبل الحارس >= 0.75. عندها الدرجة = درجة قبل الحارس
مقصوصة عند 0.90، لا درجة مخترعة. خارج الفئة يبقى
الحارس كما هو: قصر/خيمة/شقة/غرفة/مجلس/مدرسة/جامعة
أماكن مميزة النوع أو الوظيفة فاستبدالها حدث مختلف،
وتبادل كوخ/بيت داخل جملة تتابع واحدة فرقه المفاهيمي
صفر فلا يُرفع، والنفي/التقدم يحجبان الرفع دائمًا.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، إبقاء الأخيرة عند التصحيح الحقيقي،
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
لا فرض افتراضي أبدًا حتى لو نجح بوابته (بيانات مركبة)؛
الدمج --opt-in صريح فقط بمساعدة تذكر نتيجة البوابة
بصدق، وفاشل البوابة لا يُفرض من مركّب.
حدود: فئة سكن يدوية ضيقة (كوخ يوصف به بيت صغير
حقًا في سياق آخر قد يُقترح قصه خطأ باعتماد بشري)،
مسكن/كوخ خارج إطار قوي أو مع نفي/تقدم يبقيان FN،
معجم موقف/خانات يدوي موروث، فورمانت مركب لا راوٍ
بشري موسوم، لا سماع بشري ولا فحص هاتف، غير جاهز
لاعتماد نشر.
واجهة: pair_similarity_fourteenth /
detect_retakes_fourteenth / propose_silence_fourteenth /
align_fourteenth / select_vad_fourteenth /
analyze_fourteenth / run_tests.
CLI: اختبار | محاولات <تفريغ.json> | صمت <wav>
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_fourteenth",
           "detect_retakes_fourteenth",
           "propose_silence_fourteenth", "align_fourteenth",
           "select_vad_fourteenth", "analyze_fourteenth",
           "run_tests", "main"]

_CACHE = {}

# فئة السكن العام البسيط (مفاهيم بعد تطبيع القائم:
# منزل/دار يصلان «بيت» أصلًا). قصر/خيمة/شقة/غرفة/
# مجلس/مؤسسات خارجها عمدًا: نوع/وظيفة مميزة.
_DWELLING = {"كوخ", "بيت", "منزل", "دار", "مسكن"}
_NEG = {"مو", "مش", "ما", "لا", "ليس", "ليست", "ماني",
        "ماهو", "مب", "لم", "لن", "غير"}
_PROGRESS = {"ثم", "بعدها", "بعدين", "بعد", "صار", "صارت",
             "اصبح", "أصبح", "لاحقا", "لاحقًا", "اخيرا",
             "أخيرا", "تالي", "التالي"}
_DIACRITICS = re.compile(r"[ً-ٰٟ]")


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _thirteenth():
    return _load("fourteenth_thirteenth",
                 "مرشح-hybrid-الثالث-عشر.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


# =====================================================================
# أزواج: رفع حارس مكان عن تبادل سكن عام فقط، بشروط صلبة
# =====================================================================
def _dwelling_exemption(text_a, text_b, base):
    """يعيد (درجة مرفوعة, سبب) أو None. لا يمس أي حارس
    غير مكان، ولا نفي/تقدم/كشف قصصي/تصحيح."""
    if base["score"] >= 0.55:
        return None
    if base.get("narrative_revelation") \
            or base.get("correction") \
            or base.get("progression_marker") \
            or base.get("weather_guard"):
        return None
    guards = base.get("guards") or []
    if not guards or not all(
            "مكان" in g for g in guards):
        return None
    raw = base.get("raw_slot_guard")
    if raw and raw[0] != "مكان":
        return None
    diff_a, diff_b = base.get("diff_a") or [], \
        base.get("diff_b") or []
    if len(diff_a) != 1 or len(diff_b) != 1:
        return None
    if diff_a[0] not in _DWELLING \
            or diff_b[0] not in _DWELLING \
            or diff_a[0] == diff_b[0]:
        return None
    ca, cb = base.get("concepts_a") or [], \
        base.get("concepts_b") or []
    if len(ca) != len(cb) or len(ca) < 4:
        return None
    spots = [i for i, (x, y) in enumerate(zip(ca, cb))
             if x != y]
    if len(spots) != 1 \
            or ca[spots[0]] != diff_a[0] \
            or cb[spots[0]] != diff_b[0]:
        return None
    if len(base.get("shared_concepts") or []) < 3 \
            or base.get("containment_sixth", 0) < 0.75:
        return None
    pre = base.get("score_fifth")
    if pre is None or pre < 0.75:
        return None
    toks = set(_norm_toks(text_a)) | set(_norm_toks(text_b))
    if toks & _NEG or toks & _PROGRESS:
        return None
    return (round(min(float(pre), 0.90), 4),
            "تبادل سكن عام (%s/%s) في إطار مفاهيمي متطابق "
            "عدا موضع السكن، بلا نفي/تقدم/حارس آخر: حارس "
            "المكان لا ينطبق على إعادة صياغة مرجع سكني "
            "واحد (رابع عشر)" % (diff_a[0], diff_b[0]))


def pair_similarity_fourteenth(text_a, text_b):
    base = _thirteenth().pair_similarity_thirteenth(
        text_a, text_b)
    out = {**base, "fourteenth_candidate": True,
           "component": "pair_similarity_thirteenth"
                        "+dwelling_synonym_exemption",
           "auto_delete": False, "auto_apply": False}
    found = _dwelling_exemption(text_a, text_b, base)
    if found:
        score, reason = found
        out["score"] = score
        out["score_thirteenth"] = base["score"]
        out["dwelling_exemption"] = reason
        out["severe_penalty"] = False
        out["notes"] = list(base.get("notes") or []) + [reason]
    return out


# =====================================================================
# محاولات: ثالث عشر + اقتراح تبادل سكن (مجاور أو باعتراض)
# =====================================================================
def detect_retakes_fourteenth(sentences, max_gap=6.0,
                              likely=0.55, review=0.42):
    th = _thirteenth()
    det = th.detect_retakes_thirteenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    sents = [s for s in (sentences or [])
             if isinstance(s, dict) and s.get("text")]
    proposed = {p["first_index"] for p in det["proposals"]}
    added = []

    def consider(i, j, interjection=None):
        if i in proposed:
            return
        a, b = sents[i], sents[j]
        gap = float(b.get("start", 0.0)) \
            - float(a.get("end", 0.0))
        if gap > max_gap:
            return
        sim = pair_similarity_fourteenth(a["text"], b["text"])
        if not sim.get("dwelling_exemption") \
                or sim["score"] < likely:
            return
        conf = min(0.97, 0.55 + 0.45 * sim["score"]
                   - 0.02 * max(0.0, gap - 1.0) - 0.03)
        prop = {
            "first_index": i, "second_index": j,
            "type": "محاولة معادة بتبادل سكن عام",
            "action": "propose_cut",
            "cut": {"start": round(float(a["start"]), 3),
                    "end": round(float(a["end"]), 3)},
            "first": {"start": round(float(a["start"]), 3),
                      "end": round(float(a["end"]), 3),
                      "text": a["text"]},
            "second": {"start": round(float(b["start"]), 3),
                       "end": round(float(b["end"]), 3),
                       "text": b["text"]},
            "gap_seconds": round(gap, 3),
            "similarity": sim,
            "confidence": round(conf, 3),
            "reason": sim["dwelling_exemption"]
                      + "؛ تُبقى الأخيرة (رابع عشر)",
            "keep": "الأخيرة",
            "fourteenth_candidate": True,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}
        if interjection is not None:
            prop["interjection_index"] = interjection
            prop["interjection"] = {
                "text": sents[interjection]["text"]}
        added.append(prop)
        proposed.add(i)

    for i in range(len(sents) - 1):
        consider(i, i + 1)
    for i in range(len(sents) - 2):
        if i in proposed:
            continue
        if th._is_rescuable_interjection(
                sents[i + 1]["text"], sents[i]["text"],
                sents[i + 2]["text"]):
            consider(i, i + 2, interjection=i + 1)
    proposals = sorted(det["proposals"] + added,
                       key=lambda p: p["first_index"])
    added_idx = {p["first_index"] for p in added}
    review_flags = [r for r in det["review_flags"]
                    if r["first_index"] not in added_idx]
    for p in proposals + review_flags:
        p["fourteenth_candidate"] = True
        p["auto_delete"] = False
        p["auto_apply"] = False
        p["needs_human_approval"] = True
    return {**det, "proposals": proposals,
            "review_flags": review_flags,
            "dwelling_proposals": len(added),
            "fourteenth_candidate": True,
            "component": "detect_retakes_thirteenth"
                         "+dwelling_synonym_exemption",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


# =====================================================================
# صمت/محاذاة/VAD: تفويض حرفي للثالث عشر (لا مس)
# =====================================================================
def propose_silence_fourteenth(samples, sr=SR,
                               min_silence=0.9, keep=0.25):
    spans, meta = _thirteenth().propose_silence_thirteenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "fourteenth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "fourteenth_candidate": True,
                 "component": "propose_silence_thirteenth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_fourteenth(lines, samples, anchors=None, sr=SR):
    words, meta = _thirteenth().align_thirteenth(
        lines, samples, anchors=anchors, sr=sr)
    return words, {**meta, "fourteenth_candidate": True,
                   "auto_delete": False, "auto_apply": False}


def analyze_fourteenth(samples, sr=SR):
    info = dict(_thirteenth().analyze_thirteenth(samples, sr))
    info["fourteenth_candidate"] = True
    return info


def select_vad_fourteenth(samples, sr=SR):
    sel = dict(_thirteenth().select_vad_thirteenth(samples, sr))
    sel["candidate"] = "hybrid_fourteenth"
    sel["fourteenth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


# =====================================================================
# اختبارات ذاتية على بيانات مكشوفة فقط
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    def sents(rows):
        return [{"start": i * 3.0, "end": i * 3.0 + 2.0,
                 "text": t} for i, t in enumerate(rows)]

    # FN المكشوفة من بوابة الثالث عشر
    h = pair_similarity_fourteenth(
        "لقيت كوخا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي")
    chk("fn_exposed_dwelling_pair_fixed",
        h["score"] >= 0.55 and h.get("dwelling_exemption")
        and h["score_thirteenth"] == 0.5
        and not h["auto_delete"], h)
    det = detect_retakes_fourteenth(sents([
        "لقيت كوخا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي"]))
    chk("fn_exposed_detect_proposes_keep_last",
        [p["first_index"] for p in det["proposals"]] == [0]
        and det["dwelling_proposals"] == 1
        and det["proposals"][0]["keep"] == "الأخيرة"
        and not det["auto_delete"]
        and not det["auto_apply"], det["proposals"])
    # تعميمات سكن عام مكشوفة (إطارات مختلفة)
    for a, b in (
            ("دخلت كوخا صغيرا عند طرف الغابة",
             "دخلت بيتا صغيرا عند طرف الغابة"),
            ("وقفت قدام الكوخ المهجور بالليل",
             "وقفت قدام البيت المهجور بالليل"),
            ("لقيت مسكنا مهجورا آخر الوادي",
             "وجدت بيتا مهجورا آخر الوادي"),
            ("سكنت كوخا قديما قرب النهر",
             "سكنت منزلا قديما قرب النهر"),
            ("وجدت بيتا مهجورا آخر الوادي",
             "لقيت كوخا مهجورا آخر الوادي")):
        h = pair_similarity_fourteenth(a, b)
        chk("dwelling_generalizes:" + a[:16],
            h["score"] >= 0.55
            and h.get("dwelling_exemption"), h)
    # باعتراض تصحيحي/انتظار: يُقترح
    det = detect_retakes_fourteenth(sents([
        "لقيت كوخا مهجورا آخر الوادي",
        "لا لحظة",
        "وجدت بيتا مهجورا آخر الوادي"]))
    chk("dwelling_with_interjection",
        [p["first_index"] for p in det["proposals"]] == [0],
        det["proposals"])
    # خارج الفئة: قصر/خيمة/مؤسسة/غرفة تبقى محجوبة
    for a, b in (
            ("لقيت قصرا مهجورا آخر الوادي",
             "وجدت بيتا مهجورا آخر الوادي"),
            ("لقيت خيمة مهجورة آخر الوادي",
             "وجدت كوخا مهجورا آخر الوادي"),
            ("لقيت كوخا مهجورا آخر الوادي",
             "وجدت مدرسة مهجورة آخر الوادي"),
            ("قابلته عند باب المدرسة القديمة",
             "قابلته عند باب الجامعة القديمة"),
            ("نمت في غرفة أخوي ذيك الليلة",
             "نمت في مجلس البيت ذيك الليلة")):
        h = pair_similarity_fourteenth(a, b)
        chk("non_dwelling_place_still_guarded:" + a[:16],
            h["score"] < 0.55
            and not h.get("dwelling_exemption"), h)
    # تبادل داخل تتابع / نفي / تقدم: لا رفع
    for a, b in (
            ("دخلت الكوخ ثم مشيت إلى البيت الكبير",
             "دخلت البيت ثم مشيت إلى الكوخ الكبير"),
            ("ما لقيت كوخا مهجورا آخر الوادي",
             "لقيت بيتا مهجورا آخر الوادي"),
            ("كان الكوخ آخر الوادي",
             "صار البيت آخر الوادي بعدها")):
        h = pair_similarity_fourteenth(a, b)
        chk("swap_negation_progression_blocked:" + a[:16],
            h["score"] < 0.55
            and not h.get("dwelling_exemption"), h)
    # مو X قصصي وقرابة ولون وطقس: بلا مس
    for a, b in (
            ("كنت أظن الصوت من السطح",
             "طلع الصوت من القبو مو من السطح"),
            ("ناديت ابن عمي من عند الحظيرة",
             "ناديت ابن خالي من عند الحظيرة"),
            ("كان لون باب المشغل كحلي",
             "كان لون باب المشغل زيتي"),
            ("كان جو السهل ضبابي والهواء بارد",
             "كان جو السهل مغبر والهواء حار")):
        h = pair_similarity_fourteenth(a, b)
        chk("severe_guards_untouched:" + a[:16],
            h["score"] < 0.55
            and not h.get("dwelling_exemption"), h)
    # إنقاذ اعتراض الثالث عشر يبقى
    det = detect_retakes_fourteenth(sents([
        "كان معي سالم عند سلم الصومعة الحديدي",
        "لا لحظة مو فيصل",
        "كان معي فيصل عند سلم الصومعة الحديدي"]))
    chk("thirteenth_interjection_rescue_kept",
        [p["first_index"] for p in det["proposals"]] == [0],
        det["proposals"])

    # بوابات مكشوفة كلها (منها الثالث عشر): قبل/بعد بصدق
    th = _thirteenth()

    def metrics(pairs, fn):
        tp = fp = fn_ = tn = sev = 0
        for row in pairs:
            p = fn(row[0], row[1])["score"] >= 0.55
            t, s = row[2], row[3] if len(row) > 3 else False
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
            ("eighth", "بوابة-مرشح-hybrid-الثامن.py"),
            ("ninth", "بوابة-مرشح-hybrid-التاسع.py"),
            ("tenth", "بوابة-مرشح-hybrid-العاشر.py"),
            ("twelfth", "بوابة-مرشح-hybrid-الثاني-عشر.py"),
            ("thirteenth", "بوابة-مرشح-hybrid-الثالث-عشر.py")):
        gate = _load("fourteenth_exposed_" + name, fn_)
        before = metrics(gate.GATE_PAIRS,
                         th.pair_similarity_thirteenth)
        after = metrics(gate.GATE_PAIRS,
                        pair_similarity_fourteenth)
        exposed[name] = {"before_thirteenth": before,
                         "after_fourteenth": after}
        chk("exposed_pairs_no_fp_regression:" + name,
            after["fp"] <= before["fp"]
            and after["severe_fp"] <= before["severe_fp"]
            and after["tp"] >= before["tp"]
            and after["fn"] <= before["fn"], exposed[name])
    chk("exposed_thirteenth_fn_fixed",
        exposed["thirteenth"]["before_thirteenth"]["fn"] == 1
        and exposed["thirteenth"]["after_fourteenth"]
        == {"tp": 18, "fp": 0, "fn": 0, "tn": 18,
            "severe_fp": 0}, exposed["thirteenth"])

    # صمت صفري مفوّض: لا أكل ولا حذف، مراجعة بقص صفري
    spans, meta = propose_silence_fourteenth(np.zeros(SR * 3))
    chk("silence_delegated_zero_safe",
        meta["auto_delete"] is False
        and all(not s["auto_delete"] and not s["auto_apply"]
                for s in spans)
        and all(s["proposed_cut"]["end"]
                - s["proposed_cut"]["start"] == 0.0
                for s in spans
                if s.get("action") != "propose_cut"), meta)

    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_pairs": exposed}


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
        print(json.dumps(detect_retakes_fourteenth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _thirteenth()._twelfth()._eleventh() \
            ._tenth()._peak()._adaptivemod()
        x, sr = base.read_wav(argv[1])
        spans, meta = propose_silence_fourteenth(x, sr)
        print(json.dumps(
            {"spans": spans,
             "blocked": meta.get("silence_proposals_blocked"),
             "review_zero_cut": meta.get("review_zero_cut")},
            ensure_ascii=False, indent=1, default=str))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> | صمت <wav>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
