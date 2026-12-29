#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-التاسع-عشر.py — فوق الثامن عشر (بوابته
المحتجزة نجحت 16/16)، يعالج حدّه المعلن: حشو بفرق
مفاهيمي أحادي (تمهيد قصير محتواه داخل التالية) أو
باحتواء عالٍ (>0.70) قد يمر FP. مكشوفًا قبل هذا
المرشح: «وقفت عند رصيف المحطة» مقابل «نيص صغير واقف
عند رصيف المحطة» درجة 0.9014 عند الثامن عشر (فرق
التمهيد صفر واحتواء 1.0)، و«وقفت عند باب الحوش أطالع
الطريق» مقابل «ظبي صغير واقف عند باب الحوش يطالع
الطريق» درجة 0.9518 (احتواء 1.0) — لأن شرط الثامن
عشر (فرق >=2 في الطرفين واحتواء <=0.70) لا ينطبق
أصلًا، فلا امتناع.

تشخيص عام لا حفظ حالة ولا قائمة كيانات/أماكن: الفارق
البنيوي ليس عدد المفاهيم بل تحوّل الموضوع. جملة
التمهيد جملة موقف/مشهد مسندها فعل مصرّف للراوي
(وقفت/جلست/كنت/وصلت) أو مشهد بـ«كان»، والجملة
التالية جملة تقديمية (presentational) تبدأ بمركّب
اسمي نكرة لمرجع جديد — كيان + معدِّل اختياري + مسند
وضعية (واقف/جالس/نايم/مختبي) أو فعل مضارع للغائب
أو ظرف مكان — أو بفعل تقديم (طلع/ظهر/بان + كيان).
الكيان التقديمي محتوى جديد لا مقابل له في التمهيد
(مفهومه في فرق طرفه)، والمشترك إطار مكان/وضعية فقط.
المحاولة المعادة الحقيقية تحفظ نوع الجملة وموضوعها:
موقف مقابل موقف، أو تقديم مقابل تقديم (مرجع عارٍ
يحرسه السابع عشر)، أو تصحيح/ناقصة. لذلك لا يُشترط
هنا فرق ثنائي ولا سقف احتواء: تحوّل الموضوع مع
تقديم مرجع جديد دليل تقدّم سردي ولو كان التمهيد
محتوًى كليًا في التالية.

المبدأ (امتناع تحوّل موضوع وتقديم مرجع): درجة ثامن
عشر >=0.55، بلا تصحيح صريح ولا «مو/مش» ولا محاولة
ناقصة/بادئة، وطرف واحد فقط تقديمي بمرجع جديد
والآخر موقف/مشهد، ومشترك مفاهيمي >=2، ومفاهيم
الطرف التقديمي >=3 — سقف 0.50 ومراجعة بشرية بقص
صفري بلا ادعاء اختلاف. السلامة أولًا: FP قص جملة
تمهيد سليمة أخطر من FN مراجعة لإعادة صياغة حوّلت
الموضوع ولفظت مرجعًا جديدًا (ثمن معلن).

لا يُمسّ ما حسمه الأساس: مرجع عارٍ ومجهول-مجهول
وحيوان وقرابة/لون/طقس (مقفولة أصلًا بسقفها أو
ببنية متماثلة الطرفين)، تصحيح «مو X» وكشفه
القصصي، سياق اسم علم صريح، سكن عام، مرادف مدمج،
محاولة ناقصة، وامتناع الثامن عشر نفسه. الصمت/
المحاذاة/VAD تفويض حرفي للثامن عشر فلا تراجع.
اقتراحات الثامن عشر المضروبة تُنزَّل review بقص
صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_nineteenth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). التكامل في
برنامج.py للمنسق وحده؛ هذا الملف لا يعدّل أي ملف
قائم ولا حالة البناء.
حدود: حشو يقدّم مرجعه بفعل إدراك مصرّف في الطرفين
(«وقفت عند الباب» ثم «شفت قطًا واقفًا عند الباب») أو
بمرجع مذكور/مرادف في التمهيد أو بلا مسند وضعية/
مكان/مضارع غائب قد يمر FP؛ إعادة صياغة حقيقية
حوّلت موقف الراوي إلى تقديم مرجع بلفظ جديد تصير
FN مراجعة لا قصًا؛ فورمانت/نص مركب لا راوٍ بشري
موسوم، لا سماع/مشاهدة بشرية ولا فحص هاتف، غير
جاهز لاعتماد نشر.
واجهة: pair_similarity_nineteenth /
detect_retakes_nineteenth / propose_silence_nineteenth /
align_nineteenth / select_vad_nineteenth /
analyze_nineteenth / run_tests.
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
__all__ = ["pair_similarity_nineteenth",
           "detect_retakes_nineteenth",
           "propose_silence_nineteenth", "align_nineteenth",
           "select_vad_nineteenth", "analyze_nineteenth",
           "run_tests", "main"]
_CACHE = {}
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_NAME_CTX = {"معي", "باسم", "اسمه", "اسمها", "اسمي"}
# مسند وضعية: اسم فاعل لوضع جسدي/حضور، لا قائمة كيانات
_POSTURE = {"واقف", "واقفه", "جالس", "جالسه", "قاعد",
            "قاعده", "نايم", "نايمه", "مختبي", "مختبيه",
            "مستخبي", "مستخبيه", "رابض", "ممدد", "ساكت",
            "ساكته", "منتظر", "منتظره", "حاضر", "حاضره"}
_PREP = {"عند", "على", "جنب", "ورا", "وراء", "قدام",
         "تحت", "فوق", "خلف", "امام", "قرب", "بين"}
_EXIST = {"طلع", "طلعت", "ظهر", "ظهرت", "بان", "بانت",
          "خرج", "خرجت"}
_NOT_ENTITY = _PREP | _EXIST | {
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


def _eighteenth():
    return _load("nineteenth_eighteenth",
                 "مرشح-hybrid-الثامن-عشر.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _finite_verb(tok):
    # فعل ماضٍ مصرّف للمتكلم/المخاطب ينتهي بتاء، أو
    # مضارع متكلم معروف الصيغة؛ الأسماء لا تنتهي بتاء
    # التصريف هذه في صيغ القصص المعتادة
    return tok.endswith("ت") and len(tok) >= 3 \
        or tok in _FIRST_PRESENT


def _presentational(toks):
    """(كيان, إزاحة مفهوم الكيان) أو None.

    تقديم مرجع: [فعل تقديم] كيان [معدِّل] مسند وضعية/
    مضارع غائب/ظرف مكان. النكرة شرط لمسند المكان
    وحده (تقديم مرجع جديد)، والمعرفة بمسند وضعية
    تحوّل موضوع أيضًا؛ مشهد معرفة بصفة/مكان
    («الليل هادي عند الوادي») ليس تقديمًا.
    """
    if len(toks) < 3:
        return None
    off = 1 if toks[0] in _EXIST else 0
    if len(toks) < off + 3:
        return None
    entity = toks[off]
    if entity in _NOT_ENTITY or _finite_verb(entity) \
            or len(entity) < 2:
        return None
    definite = entity.startswith("ال") and len(entity) > 3
    for pos in (off + 1, off + 2):
        if pos >= len(toks):
            break
        pred = toks[pos]
        if pos == off + 2:
            mod = toks[off + 1]
            if mod in _PREP or _finite_verb(mod):
                return None
        if pred in _POSTURE:
            return entity, off
        if pred in _PREP and not definite:
            return entity, off
        if pred.startswith("ي") and len(pred) >= 4 \
                and pred not in _POSTURE:
            return entity, off
    return None


def _stance_scene(toks):
    """جملة موقف راوٍ أو مشهد، لا تقديم مرجع."""
    if not toks:
        return False
    head = toks[0]
    if head in _SCENE_HEADS or _finite_verb(head):
        return True
    # مشهد اسمي معرفة («الليل هادي عند الوادي») بشرط
    # ألا يكون تقديمًا بمسند وضعية
    return head.startswith("ال") and len(head) > 3 \
        and _presentational(toks) is None


def _topic_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    if base["score"] < 0.55:
        return None
    # ما حسمه الأساس لا يُمسّ: تصحيح/كشف مو X، ناقصة،
    # حراس مرجع عارٍ/مجهول/حيوان/تقدّم ثنائي المقفولة
    if base.get("correction") \
            or base.get("incomplete_first") \
            or base.get("prefix_incomplete") \
            or base.get("animal_guard") \
            or base.get("sixteenth_guard") \
            or base.get("seventeenth_guard") \
            or base.get("eighteenth_guard"):
        return None
    if any("سكن عام" in str(n)
           for n in (base.get("notes") or [])):
        return None
    ta, tb = _norm_toks(text_a), _norm_toks(text_b)
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    if set(ta) & set(tb) & _NAME_CTX:
        return None
    pa, pb = _presentational(ta), _presentational(tb)
    if (pa is None) == (pb is None):
        return None  # نوع جملة متماثل: إعادة/خانة قائمة
    if pa is not None:
        (entity, off), other_toks = pa, tb
        concepts = base.get("concepts_a") or []
        diff = base.get("diff_a") or []
    else:
        (entity, off), other_toks = pb, ta
        concepts = base.get("concepts_b") or []
        diff = base.get("diff_b") or []
    if not _stance_scene(other_toks):
        return None
    if len(concepts) < 3:
        return None
    shared = base.get("shared_concepts") or []
    if len(shared) < 2:
        return None  # لا إطار مشترك يفسّر التشابه
    # المرجع جديد فعلًا: مفهوم الكيان (بترتيب المفاهيم
    # الموازي للكلمات) في فرق طرفه، ولفظه غير مذكور
    # في الطرف الآخر؛ المذكور/المرادف المشترك إعادة
    # صياغة لا تقديم
    if off >= len(concepts) or concepts[off] not in diff:
        return None
    bare = entity[2:] if entity.startswith("ال") else entity
    if entity in other_toks or bare in other_toks:
        return None
    cont = base.get("containment_sixth")
    return (0.50,
            "امتناع تحوّل موضوع وتقديم مرجع (تاسع عشر): "
            "موقف/مشهد مقابل جملة تقديمية بمرجع جديد "
            "«%s» لا مقابل له، والمشترك إطار فقط %s "
            "واحتواء %s — تقدّم سردي ولو كان الفرق "
            "أحاديًا أو الاحتواء عاليًا، مراجعة بشرية "
            "بقص صفري لا اقتراح قص"
            % (entity, shared,
               "%.2f" % cont if cont is not None else "?"),
            "topic_shift_presentational_abstain")


def pair_similarity_nineteenth(text_a, text_b):
    base = _eighteenth().pair_similarity_eighteenth(
        text_a, text_b)
    out = {**base, "nineteenth_candidate": True,
           "component": "pair_similarity_eighteenth"
                        "+topic_shift_presentational_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _topic_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_eighteenth"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["nineteenth_guard"] = reason
        out["nineteenth_guard_kind"] = kind
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_nineteenth(sentences, max_gap=6.0,
                              likely=0.55, review=0.42):
    det = _eighteenth().detect_retakes_eighteenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_nineteenth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "nineteenth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("nineteenth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع تحوّل موضوع (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["nineteenth_guard"],
                "nineteenth_guard_kind":
                    sim["nineteenth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "nineteenth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "nineteenth_candidate": True,
            "component": "detect_retakes_eighteenth"
                         "+topic_shift_demotion",
            "nineteenth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_nineteenth(samples, sr=SR,
                               min_silence=0.9, keep=0.25):
    spans, meta = _eighteenth().propose_silence_eighteenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "nineteenth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "nineteenth_candidate": True,
                 "component": "propose_silence_eighteenth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_nineteenth(script, samples, sr=SR, anchors=None):
    words, meta = _eighteenth().align_eighteenth(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "nineteenth_candidate": True,
                   "component": "align_eighteenth_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_nineteenth(samples, sr=SR):
    info = dict(_eighteenth().analyze_eighteenth(samples, sr))
    info["nineteenth_candidate"] = True
    return info


def select_vad_nineteenth(samples, sr=SR):
    sel = dict(_eighteenth().select_vad_eighteenth(samples, sr))
    sel["candidate"] = "hybrid_nineteenth"
    sel["nineteenth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # حشو أحادي الفرق/عالي الاحتواء (مكشوفة، كانت FP
    # عند الثامن عشر بدرجات 0.85-0.97)
    for name, a, b in [
            ("حشو قصير محتوًى كليًا يُمتنع <=0.50",
             "وقفت عند رصيف المحطة",
             "نيص صغير واقف عند رصيف المحطة"),
            ("حشو جلست محتوًى كليًا يُمتنع <=0.50",
             "جلست جنب باب الحوش",
             "ظبي صغير جالس جنب باب الحوش"),
            ("حشو عالي الاحتواء يطالع يُمتنع <=0.50",
             "وقفت عند باب الحوش أطالع الطريق",
             "ظبي صغير واقف عند باب الحوش يطالع الطريق"),
            ("حشو بلا معدِّل فرق وحيد يُمتنع <=0.50",
             "وقفت عند باب الحوش",
             "رجل واقف عند باب الحوش"),
            ("حشو قبل حيوان بلون يُمتنع <=0.50",
             "وقفت عند الباب",
             "قط أسود واقف عند الباب"),
            ("حشو قبل قرابة تقديمية يُمتنع <=0.50",
             "وقفت عند باب البيت",
             "ابن عمي واقف عند باب البيت"),
            ("حشو قبل تقديم بطلع يُمتنع <=0.50",
             "وقفت عند الوادي",
             "طلع ذئب صغير عند الوادي"),
            ("حشو كنت واقف يُمتنع <=0.50",
             "كنت واقف عند باب الحوش",
             "ظبي صغير واقف عند باب الحوش")]:
        r = pair_similarity_nineteenth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("nineteenth_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("مسند أطالع/أنظر موقفين لا يُمتنع",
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
            ("تقديميتان ظل واقف/جالس لا يُمتنع",
             "ظل واقف عند الباب",
             "ظل جالس عند الباب"),
            ("مرجع مذكور قبل تقديمه لا يُمتنع",
             "لقيت نيص صغير واقف عند رصيف المحطة",
             "نيص صغير واقف عند رصيف المحطة")]:
        r = pair_similarity_nineteenth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("nineteenth_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("مرجع عارٍ سنجاب/قنفذ يبقى محروسًا",
             "لقيت سنجاب صغير عند فتحة المخزن",
             "لقيت قنفذ صغير عند فتحة المخزن"),
            ("تقديميتان نيص/ضربان تبقيان محروستين",
             "نيص صغير واقف عند رصيف المحطة",
             "ضربان صغير واقف عند رصيف المحطة"),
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
             "كان جو الميناء ضبابي والهواء بارد",
             "كان جو الميناء مغبر والهواء حار"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_nineteenth(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وقفت عند رصيف المحطة"},
        {"start": 5.0, "end": 7.0,
         "text": "نيص صغير واقف عند رصيف المحطة"},
        {"start": 7.6, "end": 9.6,
         "text": "ضربان صغير واقف عند رصيف المحطة"},
        {"start": 10.0, "end": 12.0,
         "text": "فتحت الباب وشفت"},
        {"start": 12.5, "end": 14.5,
         "text": "فتحت الباب ولمحت ظلا واقفا"}]
    det = detect_retakes_nineteenth(sents)
    chk("تسلسل: حشو أحادي قبل مرجع مراجعة بقص صفري",
        det["nineteenth_demoted_proposals"] == 1
        and all(p["first_index"] not in (0, 1)
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["nineteenth_demoted_proposals"])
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
                 "candidate": "hybrid_nineteenth",
                 "reason": "مرشح hybrid التاسع عشر اختياري "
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
                {**detect_retakes_nineteenth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _eighteenth()._seventeenth()._sixteenth() \
                ._animal()._fifteenth()._fourteenth() \
                ._thirteenth()._twelfth()._eleventh() \
                ._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_nineteenth(x, sr)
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
