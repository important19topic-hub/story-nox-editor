#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الحادي-عشر.py — مرشح حادي عشر فوق العاشر.
يصلح فشل بوابة العاشر المحتجزة المكشوفة (28/29) الوحيد:
زوج سلبي شديد كشف قصصي «كنت أظن الصوت من السطح /
طلع الصوت من القبو مو من السطح» درجة 0.84، إذ عامل
العاشر «مو X» تصحيحَ محاولة دائمًا متى أشارت X للأولى
واحتوى الإطار مفاهيم مشتركة، بلا تمييز نفي قصصي.

المبدأ العام (انتقال الموقف المعرفي، لا حفظ حالة):
«مو X» وحدها لا تحسم. الحاسم موقف الراوي المعرفي في
كل جملة تجاه القضية نفسها:
- ظن/اعتقاد: أظن/أحسب/حسبت/أتوقع/أعتقد/افتكرت/متأكد/
  خيّل/بدا لي ونحوها.
- اكتشاف/انكشاف: طلع/اتضح/تبيّن/اكتشفت/أدركت/عرفت أن
  ونحوها (طلعت/طلعنا حركة خروج لا اكتشاف، فلا تُحسب).
- تقرير عارٍ: لا علامة ظن ولا اكتشاف.
تصحيح المحاولة إعادةُ القضية بالموقف نفسه مع استبدال
خانة و«مو X» (تقرير←تقرير، ظن←ظن، اكتشاف←اكتشاف):
الراوي يصلح صياغته فيُبقى الأخير ويُقترح قص الأول.
أما انتقال الموقف عبر الزوج (ظن←اكتشاف، ظن←تقرير،
تقرير←اكتشاف) مع «مو X» تنفي محتوى الموقف السابق
وتأكيد قيمة جديدة قبل النفي، فهو تقدّم قصصي: ظنٌّ
سابق داخل الحكاية ينكشف خطؤه بحدث لاحق، والجملتان
معًا هما الحبكة؛ قصّ الأولى يمحو الكشف. عندها تُسقّف
الدرجة عند 0.50 (منطقة مراجعة لا اقتراح قص) مهما
رفعها تصحيح العاشر، مع حارس معلن.
استثناءات إصلاح المتكلم الصريح تتغلب على الانتقال:
«أقصد/قصدي/عفوًا/لحظة أعيدها» في الثانية إعلان إصلاح
صياغة لا حدث قصصي. وكذلك الأولى الناقصة/البادئة
(إكمال محاولة) لا تُسقّف. ولا سقف بلا عبارة تصحيح
«مو X» مشيرة للأولى وبلا قيمة جديدة مؤكدة قبل النفي
في إطار الثانية: الانتقال وحده بلا نفي قصصي لا يغيّر
حكم العاشر.
الصمت والمحاذاة وVAD تفويض حرفي للعاشر (نفس مسار
الكود) فلا كسر خطط/أزواج/محاذاة/صمت من هذا الباب؛
التغيير الوحيد حارس الكشف القصصي في الأزواج وكشف
المحاولات (اقتراح العاشر الذي يسقّفه الحارس يُنزَّل
لمراجعة بلا قص).
كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، إبقاء الأخيرة عند التصحيح الحقيقي،
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
لا فرض افتراضي أبدًا حتى لو نجح بوابته (بيانات
مركبة)؛ الدمج --opt-in صريح فقط بمساعدة تذكر نتيجة
البوابة بصدق، وفاشل البوابة لا يُفرض من مركّب.
حدود: معجم موقف يدوي قد يفوت صيغ ظن/اكتشاف أخرى
(يبقى حكم العاشر)، انتقال موقف بلا «مو X» لا يُعالج،
كشف قصصي بموقف واحد متكرر قد يُقترح قصه خطأ،
فورمانت مركب لا راوٍ بشري موسوم، همس تحت الأرضية
غير مكشوف (حماية العاشر كما هي)، لا سماع بشري ولا
فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_eleventh / detect_retakes_eleventh /
propose_silence_eleventh / align_eleventh / select_vad_eleventh /
analyze_eleventh / run_tests.
CLI: اختبار | محاولات <تفريغ.json> | صمت <wav>
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_eleventh",
           "detect_retakes_eleventh",
           "propose_silence_eleventh", "align_eleventh",
           "select_vad_eleventh", "analyze_eleventh",
           "run_tests", "main"]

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


def _tenth():
    return _load("eleventh_tenth", "مرشح-hybrid-العاشر.py")


# =====================================================================
# حارس الكشف القصصي: انتقال الموقف المعرفي مع «مو X»
# =====================================================================
# صيغ مطبّعة كما يخرجها _norm_toks في العاشر (همزة/ة/ى)
_BELIEF = {"اظن", "ظننت", "ظنيت", "احسب", "حسبت", "حسبتها",
           "حسبته", "اتوقع", "توقعت", "اعتقد", "اعتقدت",
           "افتكرت", "افكر", "متاكد", "واثق", "خيل", "يبدو",
           "بدا", "شكيت", "اشك"}
_DISCOVERY = {"طلع", "طلعت الحقيقه", "اتضح", "تبين",
              "اكتشفت", "اكتشفنا", "اكتشف", "ادركت",
              "عرفت", "فهمت", "بان", "ظهرت الحقيقه"}
_REPAIR = {"اقصد", "قصدي", "عفوا", "اعيدها", "اعيد"}
_STOP = {"في", "من", "علي", "الي", "عند", "مع", "ان", "كان",
         "كانت", "كنت", "هو", "هي", "ما", "لا"}


def _stance(text):
    """موقف معرفي: belief / discovery / assertion."""
    tenth = _tenth()
    toks = tenth._norm_toks(text)
    joined = " " + " ".join(toks) + " "
    has_belief = any(t in _BELIEF for t in toks)
    has_disc = any(t in _DISCOVERY for t in toks) or any(
        " " + p + " " in joined
        for p in _DISCOVERY if " " in p)
    # «عرفت/فهمت» اكتشاف فقط مع «أن» بعدها (عرفت الرجل ≠)
    if not any(t in _DISCOVERY - {"عرفت", "فهمت"}
               for t in toks):
        has_disc = any(
            toks[i] in ("عرفت", "فهمت")
            and i + 1 < len(toks) and toks[i + 1] == "ان"
            for i in range(len(toks)))
    if has_disc and not has_belief:
        return "discovery"
    if has_belief and not has_disc:
        return "belief"
    if has_belief and has_disc:
        # ظن واكتشاف في جملة واحدة: الغالب آخر علامة
        last_b = max(i for i, t in enumerate(toks)
                     if t in _BELIEF)
        last_d = max(i for i, t in enumerate(toks)
                     if t in _DISCOVERY)
        return "discovery" if last_d > last_b else "belief"
    return "assertion"


def _narrative_revelation(text_a, text_b, base):
    """كشف قصصي «مو X» بانتقال موقف، أو None.

    الشروط مجتمعة: عبارة تصحيح مشيرة للأولى (من العاشر)،
    انتقال موقف معرفي بين الجملتين، قيمة جديدة مؤكدة في
    إطار الثانية قبل النفي، بلا إصلاح متكلم صريح، وبلا
    أولى ناقصة/بادئة (إكمال محاولة)."""
    tenth = _tenth()
    correction = base.get("correction")
    if not correction:
        return None
    if base.get("incomplete_first") or base.get(
            "prefix_incomplete"):
        return None
    toks_b = tenth._norm_toks(text_b)
    if any(t in _REPAIR for t in toks_b):
        return None
    stance_a, stance_b = _stance(text_a), _stance(text_b)
    if stance_a == stance_b:
        return None
    # قيمة جديدة: كلمة محتوى في إطار الثانية (بلا عبارة
    # النفي) ليست في الأولى ولا علامة موقف/وقف
    set_a = set(tenth._norm_toks(text_a))
    frame_toks = tenth._norm_toks(correction["frame_b"])
    new_value = [t for t in frame_toks
                 if t not in set_a and t not in _STOP
                 and t not in _BELIEF
                 and t not in _DISCOVERY
                 and t not in tenth._CORRECTION_MARKERS]
    if not new_value:
        return None
    return {"stance_a": stance_a, "stance_b": stance_b,
            "corrected": correction["corrected"],
            "new_value": new_value,
            "marker": correction["marker"]}


def pair_similarity_eleventh(text_a, text_b):
    tenth = _tenth()
    base = tenth.pair_similarity_tenth(text_a, text_b)
    score = base["score"]
    guards = list(base.get("guards", []))
    notes = list(base.get("notes", []))
    narrative = _narrative_revelation(text_a, text_b, base)
    if narrative and score > 0.50:
        guards.append(
            "كشف قصصي «%s %s» بانتقال موقف %s←%s (حادي "
            "عشر): النفي ينفي ظنًا/تقريرًا سابقًا داخل "
            "الحكاية وقيمة جديدة «%s» مؤكدة، لا إصلاح "
            "صياغة؛ الجملتان معًا هما الكشف فلا اقتراح قص"
            % (narrative["marker"],
               " ".join(narrative["corrected"]),
               narrative["stance_a"], narrative["stance_b"],
               " ".join(narrative["new_value"])))
        score = 0.50
    return {**base, "score": round(score, 4),
            "score_tenth": base["score"],
            "guards": guards, "notes": notes,
            "narrative_revelation": narrative,
            "severe_penalty": bool(guards) and not (
                base.get("correction") and not narrative),
            "eleventh_candidate": True,
            "component": "pair_similarity_tenth"
                         "+narrative_revelation_stance_guard",
            "auto_delete": False, "auto_apply": False}


def detect_retakes_eleventh(sentences, max_gap=6.0,
                            likely=0.55, review=0.42):
    """كشف العاشر حرفيًا ثم تنزيل اقتراح الكشف القصصي لمراجعة."""
    tenth = _tenth()
    det = tenth.detect_retakes_tenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    proposals, flags = [], list(det["review_flags"])
    for p in det["proposals"]:
        sim = pair_similarity_eleventh(
            p["first"]["text"], p["second"]["text"])
        if sim["narrative_revelation"] \
                and sim["score"] < likely:
            e = dict(p)
            e["action"] = "review"
            e.pop("cut", None)
            e["type"] = "كشف قصصي يستحق مراجعة"
            e["similarity"] = sim
            e["confidence"] = sim["score"]
            e["reason"] = (
                "انتقال موقف معرفي مع «مو X» (حادي عشر): "
                "كشف قصصي لا محاولة معادة؛ تُبقى الجملتان "
                "ومراجعة بشرية عند الشك")
            e["eleventh_candidate"] = True
            e["auto_delete"] = False
            e["auto_apply"] = False
            e["needs_human_approval"] = True
            flags.append(e)
        else:
            p = dict(p)
            p["eleventh_candidate"] = True
            proposals.append(p)
    for e in flags:
        e.setdefault("eleventh_candidate", True)
    return {"proposals": proposals, "review_flags": flags,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True,
            "eleventh_candidate": True,
            "note": "اقتراحات قص فقط؛ تُبقى المحاولة الأخيرة "
                    "عند التصحيح الحقيقي، والكشف القصصي "
                    "«مو X» بانتقال موقف يُبقى بجمليته، "
                    "وباعتماد بشري"}


# =====================================================================
# صمت/محاذاة/VAD: تفويض حرفي للعاشر (لا تغيير مسار)
# =====================================================================
def analyze_eleventh(samples, sr=SR):
    info = dict(_tenth().analyze_tenth(samples, sr))
    info["eleventh_candidate"] = True
    return info


def select_vad_eleventh(samples, sr=SR):
    sel = dict(_tenth().select_vad_tenth(samples, sr))
    sel["candidate"] = "hybrid_eleventh"
    sel["eleventh_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def propose_silence_eleventh(samples, sr=SR, min_silence=0.9,
                             keep=0.25):
    spans, meta = _tenth().propose_silence_tenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    spans = [{**s, "eleventh_candidate": True,
              "auto_delete": False, "auto_apply": False,
              "needs_human_approval": True} for s in spans]
    return spans, {**meta, "eleventh_candidate": True,
                   "component": "propose_silence_tenth_delegated",
                   "auto_delete": False, "auto_apply": False}


def align_eleventh(lines, samples, anchors=None, sr=SR):
    words, meta = _tenth().align_tenth(
        lines, samples, anchors=anchors, sr=sr)
    return words, {**meta, "eleventh_candidate": True,
                   "auto_delete": False, "auto_apply": False}


# =====================================================================
# اختبارات ذاتية على بيانات مكشوفة فقط (فشل العاشر + بوابات سابقة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # فشل بوابة العاشر المكشوف يُصلَح بالمبدأ
    h = pair_similarity_eleventh(
        "كنت أظن الصوت من السطح",
        "طلع الصوت من القبو مو من السطح")
    chk("exposed_tenth_fp_fixed",
        h["score"] < 0.55 and h["score_tenth"] >= 0.55
        and h["narrative_revelation"], h)
    # انتقالات موقف قصصية (أمثلة تطوير مكشوفة)
    for a, b in (
            ("حسبت الخطوات من الممر",
             "اتضح أن الخطوات من الدرج مو من الممر"),
            ("كنت متأكد أن الباب مقفل من داخل",
             "اكتشفت أن الباب مقفل من برا مو من داخل"),
            ("الظل كان جاي من الشباك",
             "طلع الظل جاي من الباب مو من الشباك"),
            ("كنت أتوقع النداء من الحوش",
             "النداء كان من السطح مو من الحوش")):
        h = pair_similarity_eleventh(a, b)
        chk("narrative_stance:" + a[:14],
            h["score"] < 0.55
            and h["narrative_revelation"], h)
    # نفس الموقف = تصحيح محاولة يبقى مقترحًا
    for a, b in (
            ("كان الصوت يجي من السطح",
             "كان الصوت يجي من القبو مو من السطح"),
            ("كنت أظن المفتاح في الدرج",
             "كنت أظن المفتاح في الجيب مو في الدرج"),
            ("طلع الصوت من السطح فوقنا",
             "طلع الصوت من القبو مو من السطح"),
            ("وصلنا الرصيف الساعة تسعة بالليل",
             "لا وصلنا الرصيف الساعة تسعة الصبح مو بالليل"),
            ("طلعت من الباب الخلفي ورحت السيارة",
             "طلعت من الباب الأمامي مو الخلفي ورحت السيارة")):
        h = pair_similarity_eleventh(a, b)
        chk("same_stance_correction:" + a[:14],
            h["score"] >= 0.55
            and not h["narrative_revelation"], h)
    # إصلاح متكلم صريح يتغلب على الانتقال
    h = pair_similarity_eleventh(
        "كنت أظن الصوت من السطح",
        "عفوا أقصد الصوت من القبو مو من السطح")
    chk("explicit_repair_overrides",
        h["score"] >= 0.55
        and not h["narrative_revelation"], h)
    # كشف المحاولات: قصصي مراجعة لا قص، وتصحيح يقترح
    det = detect_retakes_eleventh([
        {"start": 0.0, "end": 2.0,
         "text": "كنت أظن الصوت من السطح"},
        {"start": 2.5, "end": 4.5,
         "text": "طلع الصوت من القبو مو من السطح"},
        {"start": 5.0, "end": 7.0,
         "text": "كان الباب مفتوحا على مصراعيه"},
        {"start": 7.5, "end": 9.5,
         "text": "كان الباب مقفلا مو مفتوحا"}])
    chk("detect_narrative_review_not_cut",
        [p["first_index"] for p in det["proposals"]] == [2]
        and any(e["first_index"] == 0
                and e["action"] == "review"
                for e in det["review_flags"])
        and not det["auto_delete"]
        and not det["auto_apply"], det)
    # بوابات مكشوفة: أزواج سابقة بلا تراجع عن العاشر
    tenth = _tenth()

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
            ("tenth", "بوابة-مرشح-hybrid-العاشر.py")):
        gate = _load("eleventh_exposed_" + name, fn_)
        before = metrics(gate.GATE_PAIRS,
                         tenth.pair_similarity_tenth)
        after = metrics(gate.GATE_PAIRS,
                        pair_similarity_eleventh)
        exposed[name] = {"before_tenth": before,
                         "after_eleventh": after}
        chk("exposed_pairs_no_regression:" + name,
            after["tp"] >= before["tp"]
            and after["fp"] <= before["fp"]
            and after["fn"] <= before["fn"]
            and after["severe_fp"] <= before["severe_fp"],
            exposed[name])
    # تفويض صمت/محاذاة: صوت صفري لا اقتراحات ولا حذف
    spans, meta = propose_silence_eleventh(np.zeros(SR * 3))
    chk("silence_delegation_safe",
        meta["auto_delete"] is False
        and all(not s["auto_delete"] for s in spans), meta)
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
        print(json.dumps(detect_retakes_eleventh(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _tenth()._peak()._adaptivemod()
        x, sr = base.read_wav(argv[1])
        spans, meta = propose_silence_eleventh(x, sr)
        print(json.dumps({"spans": spans,
                          "blocked": meta.get(
                              "silence_proposals_blocked"),
                          "analysis": meta.get("tenth_analysis")},
                         ensure_ascii=False, indent=1,
                         default=str))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> | صمت <wav>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
