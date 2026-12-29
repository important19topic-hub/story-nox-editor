#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-العشرون.py — فوق التاسع عشر (بوابته
المحتجزة نجحت 16/16)، يعالج حدّه المعلن الأول: حشو
يقدّم مرجعه بفعل إدراك مصرّف قد يمر FP. مكشوفًا قبل
هذا المرشح عند التاسع عشر: «وقفت عند الباب» مقابل
«شفت قطا واقفا عند الباب» درجة 0.8552، و«وقفت عند
باب الحوش أطالع الطريق» مقابل «شفت ظبي صغير واقف عند
باب الحوش يطالع الطريق» درجة 0.9079، و«جلست عند
الساقية» مقابل «لمحت بطة بيضاء جالسة عند الساقية»
درجة 0.8772، و«وقفت عند الباب» مقابل «شفت قط عند
الباب» (بلا مسند وضعية) درجة 0.6345 — لأن جملة
الإدراك ليست تقديمية اسمية عند التاسع عشر فلا امتناع.

تشخيص عام لا حفظ حالة ولا قائمة كيانات/أماكن: البنية
نفسها بثوب آخر. جملة التمهيد موقف/مشهد للراوي بلا
إدراك وبلا مرجع جديد، والتالية جملة إدراك مصرّفة
(شفت/لمحت/سمعت/لاحظت/رأيت/شاهدت/أبصرت/حسيت أو
مضارعها للمتكلم) مفعولها مركّب اسمي نكرة لمرجع جديد
— كيان + معدِّل اختياري + مسند وضعية أو ظرف مكان أو
مضارع غائب — ومفهوما الإدراك والكيان كلاهما في فرق
طرفها لا مقابل لهما في التمهيد، والمشترك إطار
مكان/وضعية فقط. هذا تقدّم سردي (وصلت ثم أدركت
المرجع) لا إعادة للموقف. المحاولة المعادة الحقيقية
تحفظ الإدراك والمرجع معًا: إدراك مقابل إدراك بنفس
الكيان (شفت/لمحت قطا أسود...) أو مرجع مذكور أصلًا
في التمهيد، فلا امتناع عندها.

المبدأ (امتناع تقديم إدراكي): درجة تاسع عشر >=0.55،
بلا تصحيح صريح ولا «مو/مش» ولا محاولة ناقصة/بادئة
ولا حارس قائم مقفول، وطرف واحد فقط تقديم إدراكي
بمرجع نكرة جديد والآخر موقف/مشهد خالٍ من أي فعل
إدراك، ومشترك مفاهيمي >=2 ومفاهيم الطرف الإدراكي
>=4 — سقف 0.50 ومراجعة بشرية بقص صفري بلا ادعاء
اختلاف. السلامة أولًا: FP قص جملة تمهيد سليمة أخطر
من FN مراجعة لإعادة صياغة أضافت إدراك مرجع جديد
(ثمن معلن).

لا يُمسّ ما حسمه الأساس: مرجع عارٍ ومجهول-مجهول
وحيوان وقرابة/لون/طقس وتحوّل موضوع التاسع عشر،
تصحيح «مو X» وكشفه القصصي، سياق اسم علم صريح، سكن
عام، مرادف مدمج، محاولة ناقصة. الصمت/المحاذاة/VAD
تفويض حرفي للتاسع عشر فلا تراجع. اقتراحات التاسع
عشر المضروبة تُنزَّل review بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twentieth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). التكامل في
برنامج.py للمنسق وحده؛ هذا الملف لا يعدّل أي ملف
قائم ولا حالة البناء.
حدود: حشو بمرجع معرّف («شفت القط واقفا...») أو
مذكور/مرادف في التمهيد أو بإدراك في الطرفين بمرجع
مختلف غير حيواني أو بلا مسند وضعية/مكان/مضارع غائب
بعد الكيان قد يمر FP؛ إعادة صياغة حقيقية أضافت
إدراك مرجع نكرة جديد تصير FN مراجعة لا قصًا؛
فورمانت/نص مركب لا راوٍ بشري موسوم، لا سماع/مشاهدة
بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_twentieth /
detect_retakes_twentieth / propose_silence_twentieth /
align_twentieth / select_vad_twentieth /
analyze_twentieth / run_tests.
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
__all__ = ["pair_similarity_twentieth",
           "detect_retakes_twentieth",
           "propose_silence_twentieth", "align_twentieth",
           "select_vad_twentieth", "analyze_twentieth",
           "run_tests", "main"]
_CACHE = {}
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_NAME_CTX = {"معي", "باسم", "اسمه", "اسمها", "اسمي"}
# أفعال إدراك مصرّفة للمتكلم (ماضٍ ومضارع)، لا كيانات
_PERC = {"شفت", "لمحت", "سمعت", "لاحظت", "رايت",
         "شاهدت", "ابصرت", "حسيت", "شممت", "اشوف",
         "المح", "اسمع", "الاحظ", "اشاهد", "اري"}
_POSTURE = {"واقف", "واقفه", "جالس", "جالسه", "قاعد",
            "قاعده", "نايم", "نايمه", "مختبي", "مختبيه",
            "مستخبي", "مستخبيه", "رابض", "ممدد", "ساكت",
            "ساكته", "منتظر", "منتظره", "حاضر", "حاضره"}
_PREP = {"عند", "على", "جنب", "ورا", "وراء", "قدام",
         "تحت", "فوق", "خلف", "امام", "قرب", "بين"}
_NOT_ENTITY = _PREP | _POSTURE | {
    "انا", "هو", "هي", "كان", "كانت", "كنت", "صار",
    "مو", "مش", "لا", "في", "من", "الي", "مع", "و"}
_SCENE_HEADS = {"كان", "كانت", "كنت", "صار", "انا"}
_FIRST_PRESENT = {"اطالع", "انظر", "اشوف", "اسمع",
                  "امشي", "اقف", "اجلس", "اظن", "احسب"}


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _nineteenth():
    return _load("twentieth_nineteenth",
                 "مرشح-hybrid-التاسع-عشر.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _finite_verb(tok):
    # تاء التصريف لا جمع المؤنث «ات» (خطوات/كلمات أسماء)
    return tok.endswith("ت") and not tok.endswith("ات") \
        and len(tok) >= 3 or tok in _FIRST_PRESENT


def _perc_head(tok):
    if tok in _PERC:
        return True
    return tok.startswith("و") and tok[1:] in _PERC


def _perc_presentational(toks):
    """(كيان,) أو None: فعل إدراك + كيان نكرة + معدِّل
    اختياري + مسند وضعية/ظرف مكان/مضارع غائب."""
    if len(toks) < 3 or not _perc_head(toks[0]):
        return None
    entity = toks[1]
    # الكيان بعد فعل الإدراك اسم بموضعه ولو انتهى بتاء
    # (صوت/وقت) فلا فحص فعل مصرّف عليه
    if entity in _NOT_ENTITY \
            or _perc_head(entity) or len(entity) < 2:
        return None
    if entity.startswith("ال") and len(entity) > 3:
        return None  # مرجع معرّف: معروف سلفًا، لا تقديم
    for pos in (2, 3):
        if pos >= len(toks):
            break
        pred = toks[pos]
        if pos == 3:
            mod = toks[2]
            if mod in _PREP or _finite_verb(mod):
                return None
        if pred in _POSTURE or pred in _PREP:
            return (entity,)
        if pred.startswith("ي") and len(pred) >= 4 \
                and pred not in _POSTURE:
            return (entity,)
    return None


def _stance_scene(toks):
    if not toks:
        return False
    head = toks[0]
    if head in _SCENE_HEADS or _finite_verb(head):
        return True
    return head.startswith("ال") and len(head) > 3


def _perc_guard(text_a, text_b, base):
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
            or base.get("nineteenth_guard"):
        return None
    if any("سكن عام" in str(n)
           for n in (base.get("notes") or [])):
        return None
    ta, tb = _norm_toks(text_a), _norm_toks(text_b)
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    if set(ta) & set(tb) & _NAME_CTX:
        return None
    pa, pb = _perc_presentational(ta), \
        _perc_presentational(tb)
    if (pa is None) == (pb is None):
        return None  # إدراك في الطرفين أو لا إدراك: إعادة
    if pa is not None:
        (entity,), other_toks = pa, tb
        concepts = base.get("concepts_a") or []
        diff = base.get("diff_a") or []
    else:
        (entity,), other_toks = pb, ta
        concepts = base.get("concepts_b") or []
        diff = base.get("diff_b") or []
    if any(_perc_head(t) for t in other_toks):
        return None  # التمهيد أدرك أصلًا: إعادة/تكملة
    if not _stance_scene(other_toks):
        return None
    if len(concepts) < 4:
        return None
    shared = base.get("shared_concepts") or []
    if len(shared) < 2:
        return None
    # الإدراك والكيان جديدان فعلًا: مفهوماهما (بترتيب
    # المفاهيم الموازي للكلمات) في فرق طرفهما، ولفظ
    # الكيان غير مذكور في الطرف الآخر
    if len(concepts) < 2 or concepts[0] not in diff \
            or concepts[1] not in diff:
        return None
    if entity in other_toks:
        return None
    cont = base.get("containment_sixth")
    return (0.50,
            "امتناع تقديم إدراكي (عشرون): موقف/مشهد بلا "
            "إدراك مقابل جملة إدراك مصرّفة بمرجع نكرة "
            "جديد «%s» لا مقابل له ولا لفعل الإدراك، "
            "والمشترك إطار فقط %s واحتواء %s — تقدّم "
            "سردي، مراجعة بشرية بقص صفري لا اقتراح قص"
            % (entity, shared,
               "%.2f" % cont if cont is not None else "?"),
            "perception_presentational_abstain")


def pair_similarity_twentieth(text_a, text_b):
    base = _nineteenth().pair_similarity_nineteenth(
        text_a, text_b)
    out = {**base, "twentieth_candidate": True,
           "component": "pair_similarity_nineteenth"
                        "+perception_presentational_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _perc_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_nineteenth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twentieth_guard"] = reason
        out["twentieth_guard_kind"] = kind
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twentieth(sentences, max_gap=6.0,
                             likely=0.55, review=0.42):
    det = _nineteenth().detect_retakes_nineteenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twentieth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twentieth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twentieth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع تقديم إدراكي (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twentieth_guard"],
                "twentieth_guard_kind":
                    sim["twentieth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twentieth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twentieth_candidate": True,
            "component": "detect_retakes_nineteenth"
                         "+perception_demotion",
            "twentieth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twentieth(samples, sr=SR,
                              min_silence=0.9, keep=0.25):
    spans, meta = _nineteenth().propose_silence_nineteenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "twentieth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twentieth_candidate": True,
                 "component": "propose_silence_nineteenth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twentieth(script, samples, sr=SR, anchors=None):
    words, meta = _nineteenth().align_nineteenth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twentieth_candidate": True,
                   "component": "align_nineteenth_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twentieth(samples, sr=SR):
    info = dict(_nineteenth().analyze_nineteenth(samples, sr))
    info["twentieth_candidate"] = True
    return info


def select_vad_twentieth(samples, sr=SR):
    sel = dict(_nineteenth().select_vad_nineteenth(samples, sr))
    sel["candidate"] = "hybrid_twentieth"
    sel["twentieth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # حشو تقديم إدراكي (مكشوفة، كانت FP عند التاسع
    # عشر بدرجات 0.63-0.91)
    for name, a, b in [
            ("حشو شفت قطا واقفا يُمتنع <=0.50",
             "وقفت عند الباب", "شفت قطا واقفا عند الباب"),
            ("حشو عالي الاحتواء شفت ظبي يُمتنع <=0.50",
             "وقفت عند باب الحوش أطالع الطريق",
             "شفت ظبي صغير واقف عند باب الحوش يطالع الطريق"),
            ("حشو لمحت بطة جالسة يُمتنع <=0.50",
             "جلست عند الساقية",
             "لمحت بطة بيضاء جالسة عند الساقية"),
            ("حشو سمعت نيص واقف يُمتنع <=0.50",
             "وقفت عند رصيف المحطة",
             "سمعت نيص صغير واقف عند رصيف المحطة"),
            ("حشو بلا مسند وضعية يُمتنع <=0.50",
             "وقفت عند الباب", "شفت قط عند الباب"),
            ("حشو كنت واقف ثم شفت رجل يُمتنع <=0.50",
             "كنت واقف عند الحوش",
             "شفت رجل واقف عند الحوش"),
            ("حشو مضارع أشوف يُمتنع <=0.50",
             "أقف عند الباب", "أشوف قط واقف عند الباب"),
            ("حشو سمعت صوت خطوات يُمتنع <=0.50",
             "وقفت عند باب المخزن",
             "سمعت صوت خطوات عند باب المخزن")]:
        r = pair_similarity_twentieth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("twentieth_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("إدراكان نفس المرجع شفت/لمحت لا يُمتنع",
             "شفت قطا أسود عند الباب",
             "لمحت قطا أسود عند الباب"),
            ("مرجع مذكور قبل إدراكه لا يُمتنع",
             "شفت قط عند الباب", "شفت قط واقف عند الباب"),
            ("تمهيد فيه إدراك لا يُمتنع",
             "وقفت عند الباب وشفت ظلا",
             "وقفت عند الباب ولمحت ظلا"),
            ("مسند أطالع/أنظر موقفين لا يُمتنع",
             "وقفت على سطح الدار أطالع الوادي",
             "وقفت على سطح الدار أنظر الوادي"),
            ("معي ناصر/فهد اسم علم لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("تصحيح مو X يبقى",
             "سمعت صوت بطة عند الماء",
             "لا سمعت صوت إوزة عند الماء مو بطة"),
            ("كوخ/بيت سكن عام لا ينكسر",
             "لقيت كوخ مهجور آخر الوادي",
             "لقيت بيت مهجور آخر الوادي"),
            ("محاولة ناقصة إدراك تبقى",
             "فتحت الباب وشفت",
             "فتحت الباب وشفت ظلا واقفا")]:
        r = pair_similarity_twentieth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twentieth_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("تحوّل موضوع تاسع عشر يبقى محروسًا",
             "وقفت عند رصيف المحطة",
             "نيص صغير واقف عند رصيف المحطة"),
            ("مرجع عارٍ سنجاب/قنفذ يبقى محروسًا",
             "لقيت سنجاب صغير عند فتحة المخزن",
             "لقيت قنفذ صغير عند فتحة المخزن"),
            ("حيوان إدراكي بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية"),
            ("قرابة ابن عمي/خالي تبقى محروسة",
             "ناديت ابن عمي من عند السوق",
             "ناديت ابن خالي من عند السوق"),
            ("لون أخضر/أصفر يبقى محروسًا",
             "كان لون باب المخزن أخضر",
             "كان لون باب المخزن أصفر"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_twentieth(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0, "text": "وقفت عند الباب"},
        {"start": 5.0, "end": 7.0,
         "text": "شفت قطا واقفا عند الباب"},
        {"start": 7.6, "end": 9.6,
         "text": "شفت كلبا واقفا عند الباب"},
        {"start": 10.0, "end": 12.0,
         "text": "فتحت الباب وشفت"},
        {"start": 12.5, "end": 14.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twentieth(sents)
    chk("تسلسل: حشو إدراكي مراجعة بقص صفري",
        det["twentieth_demoted_proposals"] == 1
        and all(p["first_index"] not in (0, 1)
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twentieth_demoted_proposals"])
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
                 "candidate": "hybrid_twentieth",
                 "reason": "مرشح hybrid العشرون اختياري "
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
                {**detect_retakes_twentieth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _nineteenth()._eighteenth()._seventeenth() \
                ._sixteenth()._animal()._fifteenth() \
                ._fourteenth()._thirteenth()._twelfth() \
                ._eleventh()._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twentieth(x, sr)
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
