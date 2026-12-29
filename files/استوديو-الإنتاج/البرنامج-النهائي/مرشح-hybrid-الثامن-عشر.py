#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الثامن-عشر.py — فوق السابع عشر (بوابته
المحتجزة فشلت 15/16)، يعالج فشلها الوحيد الموثق: FP
جملة حشو/تمهيد مشهد قبل جملة المرجع العاري في خطة
محطة-القطار («وقفت على رصيف المحطة أطالع السكة» مقابل
«نيص صغير واقف عند رصيف المحطة» بدرجة 0.626 عند
السابع عشر والسادس عشر معًا؛ حارس العارٍ نزّل اقتراح
المرجع نفسه وبقي FP الحشو).

تشخيص عام لا حفظ حالة: الجملتان كاملتان بمقترحين
مختلفين، والمشترك بينهما إطار موقع/وقفة فقط
(وقف/رصيف/محط)، ولكل طرف محتوى جديد لا يقابله شيء
في الطرف الآخر (فرق مفاهيمي ثنائي: نظر/سكة مقابل
نيص/صغير/عند). المحاولة المعادة الحقيقية القابلة
للفصل تختلف عادة في خانة واحدة (فعل مرادف، صفة،
مرجع) أو تكون ناقصة/مصححة صراحة؛ أما جملتان كاملتان
تضيف كل منهما مفهومين جديدين على الأقل ولا يتجاوز
احتواء الأصغر 0.70 فهما تقدّم سردي (تمهيد مشهد ثم
تقديم مرجع/حدث جديد) لا إعادة للمقترح نفسه، وإن
تشابهتا بإطار الموقع.

المبدأ (امتناع تقدّم سردي ثنائي المحتوى): درجة سابع
عشر >=0.55، بلا تصحيح صريح ولا «مو/مش» ولا محاولة
ناقصة/بادئة، وفرق مفاهيمي >=2 في الطرفين، واحتواء
<=0.70، ومفاهيم كل طرف >=4 — سقف 0.50 ومراجعة
بشرية بقص صفري بلا ادعاء اختلاف. السلامة أولًا:
FP قص جملة تمهيد سليمة أخطر من FN مراجعة لإعادة
صياغة واسعة غير مدمجة مفاهيميًا (ثمن معلن).

لا يُمسّ ما حسمه الأساس: مرجع عارٍ ومجهول-مجهول
وحيوان وقرابة/لون/طقس (مقفولة أصلًا بسقفها)،
تصحيح «مو X» وكشفه القصصي، سياق اسم علم صريح،
سكن عام، مرادف مدمج، محاولة ناقصة، وإعادة طويلة
عالية الاحتواء (>0.70) ولو فرقها ثنائي.
الصمت/المحاذاة/VAD تفويض حرفي للسابع عشر فلا
تراجع. اقتراحات السابع عشر المضروبة تُنزَّل review
بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_eighteenth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). التكامل في
برنامج.py للمنسق وحده؛ هذا الملف لا يعدّل أي ملف
قائم ولا حالة البناء.
حدود: حشو بفرق أحادي (جملة تمهيد قصيرة محتواها
داخل التالية) أو باحتواء >0.70 قد يمر FP؛ إعادة
صياغة حقيقية واسعة بفرق ثنائي واحتواء منخفض تصير
FN مراجعة لا قصًا؛ فورمانت/نص مركب لا راوٍ بشري
موسوم، لا سماع/مشاهدة بشرية ولا فحص هاتف، غير
جاهز لاعتماد نشر.
واجهة: pair_similarity_eighteenth /
detect_retakes_eighteenth / propose_silence_eighteenth /
align_eighteenth / select_vad_eighteenth /
analyze_eighteenth / run_tests.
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
__all__ = ["pair_similarity_eighteenth",
           "detect_retakes_eighteenth",
           "propose_silence_eighteenth", "align_eighteenth",
           "select_vad_eighteenth", "analyze_eighteenth",
           "run_tests", "main"]
_CACHE = {}
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_NAME_CTX = {"معي", "باسم", "اسمه", "اسمها", "اسمي"}


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _seventeenth():
    return _load("eighteenth_seventeenth",
                 "مرشح-hybrid-السابع-عشر.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _progression_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    if base["score"] < 0.55:
        return None
    # ما حسمه الأساس لا يُمسّ: تصحيح/كشف مو X، ناقصة،
    # حراس مرجع عارٍ/مجهول/حيوان المقفولة بسقفها
    if base.get("correction") \
            or base.get("incomplete_first") \
            or base.get("prefix_incomplete") \
            or base.get("animal_guard") \
            or base.get("sixteenth_guard") \
            or base.get("seventeenth_guard"):
        return None
    if any("سكن عام" in str(n)
           for n in (base.get("notes") or [])):
        return None
    ta, tb = _norm_toks(text_a), _norm_toks(text_b)
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    if set(ta) & set(tb) & _NAME_CTX:
        return None
    da = base.get("diff_a") or []
    db = base.get("diff_b") or []
    if len(da) < 2 or len(db) < 2:
        return None  # اختلاف خانة واحدة: إعادة قابلة للفصل
    cont = base.get("containment_sixth")
    if cont is None or cont > 0.70:
        return None  # احتواء عالٍ: نفس المقترح غالبًا
    ca = base.get("concepts_a") or []
    cb = base.get("concepts_b") or []
    if len(ca) < 4 or len(cb) < 4:
        return None  # جملة قصيرة: لا دليل مقترحين كاملين
    shared = base.get("shared_concepts") or []
    return (0.50,
            "امتناع تقدّم سردي ثنائي المحتوى (ثامن عشر): "
            "جملتان كاملتان مشتركهما إطار فقط %s ولكل "
            "طرف محتوى جديد لا مقابل له (%s مقابل %s) "
            "واحتواء %.2f — تمهيد مشهد ثم مرجع/حدث "
            "جديد لا محاولة معادة، مراجعة بشرية بقص "
            "صفري لا اقتراح قص"
            % (shared, da, db, cont),
            "narrative_progression_abstain")


def pair_similarity_eighteenth(text_a, text_b):
    base = _seventeenth().pair_similarity_seventeenth(
        text_a, text_b)
    out = {**base, "eighteenth_candidate": True,
           "component": "pair_similarity_seventeenth"
                        "+narrative_progression_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _progression_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_seventeenth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["eighteenth_guard"] = reason
        out["eighteenth_guard_kind"] = kind
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_eighteenth(sentences, max_gap=6.0,
                              likely=0.55, review=0.42):
    det = _seventeenth().detect_retakes_seventeenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_eighteenth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "eighteenth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("eighteenth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع تقدّم سردي (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["eighteenth_guard"],
                "eighteenth_guard_kind":
                    sim["eighteenth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "eighteenth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "eighteenth_candidate": True,
            "component": "detect_retakes_seventeenth"
                         "+narrative_progression_demotion",
            "eighteenth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_eighteenth(samples, sr=SR,
                               min_silence=0.9, keep=0.25):
    spans, meta = _seventeenth().propose_silence_seventeenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "eighteenth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "eighteenth_candidate": True,
                 "component": "propose_silence_seventeenth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_eighteenth(script, samples, sr=SR, anchors=None):
    words, meta = _seventeenth().align_seventeenth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "eighteenth_candidate": True,
                   "component": "align_seventeenth_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_eighteenth(samples, sr=SR):
    info = dict(_seventeenth().analyze_seventeenth(samples, sr))
    info["eighteenth_candidate"] = True
    return info


def select_vad_eighteenth(samples, sr=SR):
    sel = dict(_seventeenth().select_vad_seventeenth(samples, sr))
    sel["candidate"] = "hybrid_eighteenth"
    sel["eighteenth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # تقدّم سردي: تمهيد مشهد ثم مرجع عارٍ جديد (مكشوفة)
    for name, a, b in [
            ("حشو محطة مكشوف يُمتنع <=0.50",
             "وقفت على رصيف المحطة أطالع السكة",
             "نيص صغير واقف عند رصيف المحطة"),
            ("حشو باب الحوش يُمتنع <=0.50",
             "وقفت عند باب الحوش أطالع الطريق",
             "ظبي صغير واقف عند باب الحوش"),
            ("حشو حافة البئر يُمتنع <=0.50",
             "وقفت على حافة البئر أطالع الماء",
             "غراب صغير واقف عند حافة البئر"),
            ("حشو سور المزرعة يُمتنع <=0.50",
             "وقفت جنب سور المزرعة أراقب النخل",
             "حصان صغير واقف جنب سور المزرعة")]:
        r = pair_similarity_eighteenth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("eighteenth_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("مسند أطالع/أنظر لا يُمتنع",
             "وقفت على سطح الدار أطالع الوادي",
             "وقفت على سطح الدار أنظر الوادي"),
            ("إعادة طويلة عالية الاحتواء لا تُمتنع",
             "رجعت إلى البيت القديم بعد منتصف الليل "
             "وأنا تعبان",
             "رجعت إلى البيت القديم بعد منتصف الليل "
             "وأنا مرهق جدا"),
            ("حملت/شلت لا يُمتنع",
             "حملت حقيبة السفر إلى الرصيف",
             "شلت حقيبة السفر إلى الرصيف"),
            ("معي ناصر/فهد اسم علم لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("تصحيح مو X يبقى",
             "سمعت صوت بطة عند الماء",
             "لا سمعت صوت إوزة عند الماء مو بطة"),
            ("وزة/إوزة نفس النوع لا يُمتنع",
             "لقيت وزة بيضاء عند الماء",
             "لقيت إوزة بيضاء عند الماء"),
            ("كوخ/بيت سكن عام لا ينكسر",
             "لقيت كوخ مهجور آخر الوادي",
             "لقيت بيت مهجور آخر الوادي"),
            ("مصباح/فانوس مرادف مدمج لا يُمتنع",
             "علقت مصباح قديم فوق باب الدكان",
             "علقت فانوس قديم فوق باب الدكان")]:
        r = pair_similarity_eighteenth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("eighteenth_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("مرجع عارٍ سنجاب/قنفذ يبقى محروسًا",
             "لقيت سنجاب صغير عند فتحة المخزن",
             "لقيت قنفذ صغير عند فتحة المخزن"),
            ("مجهول-مجهول بعد إدراك يبقى محروسًا",
             "شفت سنجابا صغيرا فوق الغصن",
             "شفت قنفذا صغيرا فوق الغصن"),
            ("حيوان بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_eighteenth(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وقفت على رصيف المحطة أطالع السكة"},
        {"start": 5.0, "end": 7.0,
         "text": "نيص صغير واقف عند رصيف المحطة"},
        {"start": 7.6, "end": 9.6,
         "text": "ضربان صغير واقف عند رصيف المحطة"},
        {"start": 10.0, "end": 12.0,
         "text": "فتحت الباب وشفت"},
        {"start": 12.5, "end": 14.5,
         "text": "فتحت الباب ولمحت ظلا واقفا"}]
    det = detect_retakes_eighteenth(sents)
    chk("تسلسل: حشو قبل مرجع عارٍ مراجعة بقص صفري",
        det["eighteenth_demoted_proposals"] == 1
        and all(p["first_index"] not in (0, 1)
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["eighteenth_demoted_proposals"])
    chk("تسلسل: محاولة ناقصة حقيقية تبقى مقترحة",
        any(p["first_index"] == 3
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
                 "candidate": "hybrid_eighteenth",
                 "reason": "مرشح hybrid الثامن عشر اختياري "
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
                {**detect_retakes_eighteenth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _seventeenth()._sixteenth()._animal() \
                ._fifteenth()._fourteenth()._thirteenth() \
                ._twelfth()._eleventh()._tenth()._peak() \
                ._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_eighteenth(x, sr)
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
