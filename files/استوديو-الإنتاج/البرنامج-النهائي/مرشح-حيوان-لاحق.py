#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-حيوان-لاحق.py — مرشح لاحق فوق الخامس عشر يصلح
فئة FP الشديدة «حيوان بطة/إوزة» في كاشف المحاولات.

التشخيص (مكشوف، بوابة الخامس عشر): «شفت بطة بيضاء فوق
الماء» / «شفت إوزة بيضاء فوق الماء» درجة 0.9175 فتُقترح
قصًّا في الأزواج وفي خطة ساقية-البستان (خطط TP12/FP1
وأزواج TP18/FP1 شديدة 1، فشل 29/31). السبب بنيوي لا
حالة محفوظة: مفاهيم السلسلة تُخرج «بط» و«اوز»، بينما
خانة الحيوان القائمة تعرف أشكالًا خامًا مثل «بطه/وزه»
ولا تعرف «اوز» ولا «بط» مفهوميًا، فلا حارس خانة يضرب
استبدال نوع الحيوان في إطار مشترك، وتغلب مشابهة الإطار.

المبدأ العام (لا حفظ زوج/بذرة):
1) خانة حيوان مفهومية موسّعة: أنواع شائعة بصيغ مفاهيم
   السلسلة الفعلية (بط/اوز/بجع/حمام/غراب/بوم/دجاج/سمك/
   حيه/حيا/عقرب/عنكبو/فار/سحل/سلحف/نحل/راش=فراشة...)
   مع توحيد مرادفات النوع الواحد فقط (وزه=اوز إملائيًا،
   حيه=حيا ثعبان/حية)؛ الجنس/العمر المميز (ديك/دجاج،
   جرو/كلب، مهر/حصان، ناق/جمله) يبقى نوعًا مختلفًا
   حمايةً من FP الشديدة. استبدال نوعين مختلفين داخل
   إطار مشترك قوي = حدث مختلف: سقف 0.50 ومراجعة،
   حتى لو رافقه فرق آخر (لون/زمن) ما دامت الدرجة فوق
   عتبة الاقتراح أصلًا.
2) امتناع مرجع مجهول: فرق مفهومي وحيد موضعي أحد طرفيه
   حيوان معروف والآخر مفهوم مجهول في الإطار نفسه =
   قد يكون نوعًا غير معجمي أو مرادفًا مجهولًا؛ لا يُقترح
   قص ولا يُدّعى اختلاف: سقف 0.50 ومراجعة بشرية. هذا
   يعمّم الحماية لأسماء حيوان خارج المعجم بدل مطاردتها.
3) سياق الاسم العلم: أسماء أشخاص تصادف ألفاظ حيوان
   (فهد/ريم/غزال) في إطار اسم صريح (معي/باسم/اسمه/
   اسمها) لا يضربها الحارس؛ تصحيح اسم شخص محاولة
   حقيقية (عيب بنيوي كشفته بوابة أولى فشلت 14/16:
   سالم/فهد نُزّلت خطأ فصار FN خطة، فصارت تلك البوابة
   مكشوفة والحكم لبوابة محتجزة ثانية جديدة تمامًا).
4) استثناءات صريحة: تصحيح ذاتي معلن (لا/مو + المصحَّح)
   بلا علامة اعتقاد/كشف قصصي يبقى محاولة حقيقية تُقترح
   (تُبقى الأخيرة)؛ أما «كنت أظنها بطة/طلعت إوزة مو بطة»
   فكشف قصصي بانتقال موقف معرفي فيُحرس بسقف 0.50 ولو
   حمل «مو». نفس الحيوان بمرادف/إعادة صياغة لا يُمس.
5) المحاولات: اقتراحات الخامس عشر التي يضربها الحارس
   تُنزَّل إلى review_flags بقص صفري، لا تُحذف صامتًا.
   الصمت/المحاذاة/VAD/التحليل تفويض حرفي للخامس عشر
   فلا تراجع صوت/محاذاة من هذا المرشح.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع. لا فرض افتراضي أبدًا حتى لو نجح بوابته
(بيانات مركبة)؛ الواجهة opt-in صريحة: دوال
*_animal_later وCLI لا ينفّذ محاولات/صمت إلا بـ--opt-in
(بدونه candidate_ran=False ولا قراءة ملف). التكامل في
برنامج.py للمنسق وحده؛ هذا الملف لا يعدّل أي ملف قائم.
حدود: معجم حيوان يدوي (نوع مجهول مقابل مجهول آخر في
إطار قوي قد يمر، يحرسه الامتناع جزئيًا فقط)، مرادف
نوع مجهول يُمتنع عنه فيصير FN مراجعة لا قصًا، فورمانت/
نص مركب لا راوٍ بشري موسوم، لا سماع/مشاهدة بشرية ولا
فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_animal_later /
detect_retakes_animal_later / propose_silence_animal_later /
align_animal_later / select_vad_animal_later /
analyze_animal_later / run_tests.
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
__all__ = ["pair_similarity_animal_later",
           "detect_retakes_animal_later",
           "propose_silence_animal_later",
           "align_animal_later", "select_vad_animal_later",
           "analyze_animal_later", "run_tests", "main"]

_CACHE = {}

# مفهوم -> نوع موحّد. الصيغ هي مفاهيم السلسلة الفعلية
# (مفحوصة على أمثلة مكشوفة عامة) + أشكال خام احتياطية.
_ANIMAL_CANON = {}
for _species, _forms in {
    "بط": ("بط", "بطه"),
    "اوز": ("اوز", "وزه", "اوزه"),
    "بجع": ("بجع", "بجعه"),
    "حمام": ("حمام", "حمامه"),
    "عصفور": ("عصفور",),
    "غراب": ("غراب",),
    "بوم": ("بوم", "بومه"),
    "صقر": ("صقر",),
    "نسر": ("نسر",),
    "دجاج": ("دجاج", "دجاجه"),
    "ديك": ("ديك",),
    "سمك": ("سمك", "سمكه"),
    "ثعبان": ("حيه", "حيا", "ثعبان"),
    "عقرب": ("عقرب",),
    "عنكبوت": ("عنكبو", "عنكبوت"),
    "فار": ("فار",),
    "سحليه": ("سحل", "سحليه"),
    "سلحفاه": ("سلحف", "سلحفاه"),
    "ضفدع": ("ضفدع",),
    "نحل": ("نحل", "نحله"),
    "فراشه": ("راش", "فراشه"),
    "قط": ("قط", "قطه"),
    "كلب": ("كلب", "كلبه"),
    "جرو": ("جرو",),
    "حصان": ("حصان",),
    "مهر": ("مهر",),
    "حمار": ("حمار",),
    "جمل": ("جمله", "جمل"),
    "ناقه": ("ناق", "ناقه"),
    "بقر": ("بقر", "بقره"),
    "ثور": ("ثور",),
    "خروف": ("خروف",),
    "كبش": ("كبش",),
    "نعجه": ("نعج", "نعجه"),
    "عنز": ("عنز",),
    "تيس": ("تيس",),
    "غزال": ("غزال",),
    "وعل": ("وعل",),
    "ريم": ("ريم",),
    "ارنب": ("ارنب",),
    "ذيب": ("ذيب", "ذئب"),
    "ثعلب": ("ثعلب",),
    "اسد": ("اسد",),
    "نمر": ("نمر",),
    "فيل": ("فيل",),
    "قرد": ("قرد",),
    "زرافه": ("زراف", "زرافه"),
    "خنزير": ("خنزير",),
    "دب": ("دب",),
    "ضبع": ("ضبع",),
    "فهد": ("فهد",),
}.items():
    for _f in _forms:
        _ANIMAL_CANON[_f] = _species

_BELIEF = {"اظن", "أظن", "حسبت", "حسبته", "حسبتها",
           "اتوقع", "أتوقع", "ظنيت", "افتكرت", "اعتقدت"}
_REVEAL = {"طلع", "طلعت", "اتضح", "تبين", "اكتشفت",
           "طلعوا", "طلعن"}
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


def _fifteenth():
    return _load("animal_later_fifteenth",
                 "مرشح-hybrid-الخامس-عشر.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _species(concepts):
    return {_ANIMAL_CANON[c] for c in concepts
            if c in _ANIMAL_CANON}


def _animal_guard(text_a, text_b, base):
    """يعيد (سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا،
    ولا يمس تصحيحًا صريحًا بلا كشف قصصي، ولا نفس النوع."""
    if base["score"] < 0.55:
        return None
    ca = base.get("concepts_a") or []
    cb = base.get("concepts_b") or []
    diff_a = base.get("diff_a") or []
    diff_b = base.get("diff_b") or []
    shared = base.get("shared_concepts") or []
    if len(shared) < 3:
        return None
    toks_a, toks_b = _norm_toks(text_a), _norm_toks(text_b)
    # سياق اسم علم صريح: لفظ الحيوان اسم شخص هنا
    if set(toks_a) & set(toks_b) & {
            "معي", "باسم", "اسمه", "اسمها", "اسمي"}:
        return None
    narrative = bool(base.get("narrative_revelation")) or (
        any(t.startswith(s) for t in toks_a
            for s in _BELIEF)
        and any(t.startswith(s) for t in toks_b
                for s in _REVEAL))
    # تصحيح ذاتي صريح بلا انتقال موقف: محاولة حقيقية
    if base.get("correction") and not narrative:
        return None
    sp_a, sp_b = _species(diff_a), _species(diff_b)
    # 0) كشف قصصي: نوع جديد يظهر في الثانية مكان نوع
    # الاعتقاد في الأولى (قد يبقى الأول في ذيل «مو X»
    # فيصير مشتركًا مفاهيميًا ولا يظهر في الفرق)
    if narrative:
        all_a, all_b = _species(ca), _species(cb)
        new_b = all_b - all_a
        if all_a and new_b:
            return (0.50,
                    "كشف قصصي حيوان (حيوان-لاحق): اعتقاد "
                    "%s ثم ظهور %s بانتقال موقف — يُبقى "
                    "بجمليته، لا اقتراح قص"
                    % ("/".join(sorted(all_a)),
                       "/".join(sorted(new_b))),
                    "animal_narrative_revelation")
    # 1) استبدال نوعين مختلفين في إطار مشترك
    if sp_a and sp_b and sp_a != sp_b:
        kind = ("كشف قصصي حيوان" if narrative
                else "استبدال خانة حيوان")
        return (0.50,
                "%s (حيوان-لاحق): %s مقابل %s في إطار "
                "مشترك — حدث مختلف/كشف يُبقى، لا اقتراح قص"
                % (kind, "/".join(sorted(sp_a)),
                   "/".join(sorted(sp_b))),
                "animal_species_substitution")
    # 2) امتناع: فرق وحيد موضعي حيوان معروف مقابل مجهول
    if (len(ca) == len(cb) and len(ca) >= 4
            and len(diff_a) == 1 and len(diff_b) == 1):
        spots = [i for i, (x, y) in enumerate(zip(ca, cb))
                 if x != y]
        if len(spots) == 1:
            x, y = ca[spots[0]], cb[spots[0]]
            if (x in _ANIMAL_CANON) != (y in _ANIMAL_CANON):
                known = _ANIMAL_CANON.get(x) \
                    or _ANIMAL_CANON.get(y)
                unknown = y if x in _ANIMAL_CANON else x
                return (0.50,
                        "امتناع مرجع مجهول مقابل حيوان "
                        "(حيوان-لاحق): %s مقابل «%s» غير "
                        "المعجمي في موضع الحيوان نفسه — "
                        "مراجعة بشرية، لا اقتراح قص"
                        % (known, unknown),
                        "animal_unknown_referent_abstain")
    return None


def pair_similarity_animal_later(text_a, text_b):
    base = _fifteenth().pair_similarity_fifteenth(
        text_a, text_b)
    out = {**base, "animal_later_candidate": True,
           "component": "pair_similarity_fifteenth"
                        "+animal_slot_guard",
           "auto_delete": False, "auto_apply": False}
    found = _animal_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_fifteenth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["animal_guard"] = reason
        out["animal_guard_kind"] = kind
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_animal_later(sentences, max_gap=6.0,
                                likely=0.55, review=0.42):
    det = _fifteenth().detect_retakes_fifteenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_animal_later(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "animal_later_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("animal_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p,
                "action": "review",
                "type": "مراجعة حارس حيوان (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["animal_guard"],
                "animal_guard_kind":
                    sim["animal_guard_kind"],
            })
        else:
            kept.append(p)
    reviews = [{**r, "animal_later_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "animal_later_candidate": True,
            "component": "detect_retakes_fifteenth"
                         "+animal_slot_guard_demotion",
            "animal_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_animal_later(samples, sr=SR,
                                 min_silence=0.9, keep=0.25):
    spans, meta = _fifteenth().propose_silence_fifteenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "animal_later_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "animal_later_candidate": True,
                 "component": "propose_silence_fifteenth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_animal_later(script, samples, sr=SR, anchors=None):
    words, meta = _fifteenth().align_fifteenth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "animal_later_candidate": True,
                   "component": "align_fifteenth_delegated",
                   "auto_delete": False,
                   "auto_apply": False}


def analyze_animal_later(samples, sr=SR):
    info = dict(_fifteenth().analyze_fifteenth(samples, sr))
    info["animal_later_candidate"] = True
    return info


def select_vad_animal_later(samples, sr=SR):
    sel = dict(_fifteenth().select_vad_fifteenth(samples, sr))
    sel["candidate"] = "animal_later"
    sel["animal_later_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


# =====================================================================
# اختبارات ذاتية على بيانات مكشوفة فقط (لا بيانات البوابة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    duck = pair_similarity_animal_later(
        "شفت بطة بيضاء فوق الماء",
        "شفت إوزة بيضاء فوق الماء")
    chk("بطة/إوزة مكشوفة تُحرس <=0.50",
        duck["score"] <= 0.50 and duck.get("animal_guard"),
        duck["score"])
    same = pair_similarity_animal_later(
        "شفت وزة بيضاء فوق الماء",
        "شفت إوزة بيضاء فوق الماء")
    chk("وزة/إوزة نفس النوع لا تُحرس",
        same["score"] >= 0.55
        and not same.get("animal_guard"), same["score"])
    syn = pair_similarity_animal_later(
        "شفت جوادا أسودا عند الباب",
        "شفت حصانا أسودا عند الباب")
    chk("جواد/حصان مرادف لا يُحرس", syn["score"] >= 0.55,
        syn["score"])
    corr = pair_similarity_animal_later(
        "شفت بطة بيضاء فوق الماء",
        "لا شفت إوزة بيضاء فوق الماء مو بطة")
    chk("تصحيح صريح بلا اعتقاد يبقى مقترحًا",
        corr["score"] >= 0.55
        and not corr.get("animal_guard"), corr["score"])
    narr = pair_similarity_animal_later(
        "كنت أظنها بطة عند البركة",
        "طلعت إوزة عند البركة مو بطة")
    chk("كشف قصصي حيوان يُحرس <=0.50",
        narr["score"] <= 0.50, narr["score"])
    dwell = pair_similarity_animal_later(
        "لقيت كوخا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي")
    chk("سكن عام رابع عشر لا ينكسر",
        dwell["score"] >= 0.55, dwell["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "شفت بطة بيضاء فوق الماء"},
        {"start": 2.5, "end": 4.5,
         "text": "شفت إوزة بيضاء فوق الماء"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب ولمحت ظلا واقفا"},
    ]
    det = detect_retakes_animal_later(sents)
    chk("تسلسل: بطة/إوزة مراجعة بقص صفري لا اقتراح",
        det["animal_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["animal_demoted_proposals"])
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
                 "candidate": "animal_later",
                 "reason": "مرشح حيوان-لاحق اختياري صريح "
                           "فقط: أضف --opt-in لتشغيله؛ "
                           "بدونه لا قراءة ملف ولا تشغيل "
                           "ولا فرض افتراضي",
                 "auto_delete": False,
                 "auto_apply": False},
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
                {**detect_retakes_animal_later(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _fifteenth()._fourteenth() \
                ._thirteenth()._twelfth()._eleventh() \
                ._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_animal_later(x, sr)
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
