#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الثالث-والعشرون.py — فوق الثاني والعشرين
(بوابته المحتجزة نجحت 16/16). أضعف فئة باقية مكشوفة
بقياس على الثاني والعشرين: خانة مكان متفقة الجنس حين
تخرج عن معجم صفات الحادي والعشرين أو تلتصق بقيمة المكان
ضمائر ملكية أو تكون القيمة جمعًا غير عاقل — أمثلة
مكشوفة: «وصلت لمصنع متهدم/لمدرسة متهدمة» 0.794،
«رجعت لبيتي القديم/لشقتي القديمة» 0.802، «مررت
بالبيوت القديمة/بالشقق القديمة» 0.729 عند الثاني
والعشرين، وكلها سلبية شديدة (قيمة مكان مختلفة في إطار
مشترك بلا علامة تصحيح).

المبدأ (امتناع اتفاق جنس صرفي): اتفاق الجنس دليل
صرفي لا معجمي؛ لا حاجة أن تكون الصفة في قائمة. يكفي:
(أ) فرقان متجاوران قيمة+صفة تنقلب صورتها بالة وحدها
(جذر >=3، ليست عددًا/نفيًا/حرف جر) وجنس القيمة ينقلب
مطابقًا — وجنس القيمة يُقرأ صرفيًا أيضًا مع ضمير ملكية
ملتصق (بيتي/شقتي، مصنعي/مدرستي، بيته/شقته: ة تظهر ت
قبل الضمير)؛ أو (ب) فرق قيمة واحد تتبعه صفة مؤنثة
الصورة مطابقة في الطرفين وقيمة جمعية الصورة في طرف
على الأقل (بيوت/شقق + القديمة: اتفاق جمع غير عاقل).
في إطار مكان صريح (أطر الحادي والعشرين أو ل/ب ملتصقة)
وبلا تصحيح صريح ولا «مو/مش» ولا prefix_incomplete ولا
حارس قائم ولا سياق اسم علم ولا تبادل سكن عام (مفردًا
أو جمعًا: بيت/دار، بيوت/منازل يبقى) ولا مرادف مدمج
ولا نفس نوع حيوان. السقف 0.50 ومراجعة بشرية بقص
صفري؛ لا رفع درجة أبدًا. قراءات القيمة الملتبسة
(بيتي: ب+يتي أو بيت+ي) تُقبل أي قراءة متفقة الجنس —
انحياز امتناع معلن: ثمنه FN مراجعة لا قص خاطئ.

لا يُمسّ ما حسمه الثاني والعشرون فما دونه: مو X
وكشفه، مرجع عارٍ، حشو، حيوان، قرابة/لون/طقس، سكن
عام، مرادف مدمج، محاولة ناقصة حقيقية، حال عارية
بسرعة/بهدوء. الصمت/المحاذاة/VAD تفويض حرفي للثاني
والعشرين فلا تراجع. اقتراحات الثاني والعشرين
المضروبة تُنزَّل review بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_third وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). الدمج في
برنامج.py أمر هجين-ثالث-وعشرون --opt-in فقط.
حدود: صفة لا تنقلب بالة (أحمر/حمراء، كبير/كبرى)
أو مفصولة عن القيمة أو قيمة بلا إطار مكان صريح أو
جمع بلا علامة جمع ظاهرة في الطرفين قد يمر FP؛ حال
بصفة متفقة واسم علم ملتصق بل/ب مع صفة متفقة يُمتنع
عنهما فيصيران FN مراجعة لا قصًا (ثمن معلن)؛
فورمانت/نص مركب لا راوٍ بشري موسوم، لا سماع/مشاهدة
بشرية ولا فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_twenty_third /
detect_retakes_twenty_third /
propose_silence_twenty_third / align_twenty_third /
select_vad_twenty_third / analyze_twenty_third /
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
__all__ = ["pair_similarity_twenty_third",
           "detect_retakes_twenty_third",
           "propose_silence_twenty_third",
           "align_twenty_third",
           "select_vad_twenty_third",
           "analyze_twenty_third", "run_tests", "main"]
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


def _twenty_second():
    return _load("twenty_third_twenty_second",
                 "مرشح-hybrid-الثاني-والعشرون.py")



# جذور منتهية بتاء أصلية لا تاء تأنيث قبل ضمير الملكية
_TA_ORIGINAL = {"بيت", "صوت", "وقت", "موت", "قوت", "حوت"}
_DWELLING_PLURAL = {"بيوت", "منازل", "مساكن", "اكواخ", "دور"}
_POSSESSIVE = ("ها", "هم", "هن", "نا", "كم", "كن", "ه", "ك", "ي")


def _value_readings(tok, c21):
    """قراءات صرفية لقيمة مكان: {(جذر, مؤنث؟)}.

    تشمل ضمير ملكية ملتصقًا (شقتي/بيتي: ة←ت قبل الضمير)
    وقراءتي الالتباس ب/ل الملتصقة. انحياز امتناع معلن."""
    forms = {c21._bare(tok)}
    t = tok
    for pre in ("لال", "بال", "ال", "ل"):
        if t.startswith(pre) and len(t) > len(pre) + 2:
            forms.add(t[len(pre):])
            break
    forms.add(t)
    out = set()
    for b in forms:
        if len(b) < 3:
            continue
        out.add((b, b.endswith("ه")))
        for suf in _POSSESSIVE:
            if b.endswith(suf) and len(b) > len(suf) + 2:
                stem = b[:-len(suf)]
                if len(stem) < 3:
                    continue
                fem = stem.endswith("ه") or (
                    stem.endswith("ت")
                    and not stem.endswith("ات")
                    and stem not in _TA_ORIGINAL)
                out.add((stem, fem))
                break
    return out


def _modifier_gender_pair(x, y, c21):
    """صفة بصورتي جنسها صرفيًا: الفرق ة وحدها، بلا معجم."""
    bx, by = c21._bare(x), c21._bare(y)
    if bx + "ه" == by:
        stem = bx
    elif by + "ه" == bx:
        stem = by
    else:
        return None
    if len(stem) < 3 or stem in c21._NUMBER \
            or stem in c21._NEG or stem in c21._LOC_PREP:
        return None
    return stem


def _value_like(tok, readings, c21):
    if c21._noun_like(tok):
        return True
    return any(len(stem) >= 3
               and stem not in c21._NUMBER
               and stem not in c21._NEG
               for stem, _fem in readings)


def _place_morphology_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    c22 = _twenty_second()
    c21 = c22._twenty_first()
    if base["score"] < 0.55:
        return None
    if base.get("correction") \
            or base.get("prefix_incomplete") \
            or base.get("animal_guard") \
            or base.get("raw_slot_guard") \
            or base.get("sixteenth_guard") \
            or base.get("seventeenth_guard") \
            or base.get("eighteenth_guard") \
            or base.get("nineteenth_guard") \
            or base.get("twentieth_guard") \
            or base.get("twenty_first_guard") \
            or base.get("twenty_third_guard"):
        return None
    if not (base.get("diff_a") or base.get("diff_b")):
        return None  # مرادف مدمج مفاهيميًا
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
    if not spots or spots[0] == 0 or len(spots) > 2:
        return None
    i = spots[0]
    x, y = ta[i], tb[i]
    rx, ry = _value_readings(x, c21), _value_readings(y, c21)
    if not (_value_like(x, rx, c21)
            and _value_like(y, ry, c21)):
        return None
    stems_x = {s for s, _f in rx}
    stems_y = {s for s, _f in ry}
    if stems_x & c21._DWELLING and stems_y & c21._DWELLING:
        return None  # تبادل سكن عام مفرد
    if stems_x & _DWELLING_PLURAL \
            and stems_y & _DWELLING_PLURAL:
        return None  # تبادل سكن عام جمع
    sixteenth = c21._twentieth()._nineteenth() \
        ._eighteenth()._seventeenth()._sixteenth()
    sx = sixteenth._species_of(x)
    sy = sixteenth._species_of(y)
    if sx and sx == sy:
        return None  # نفس نوع الحيوان
    frame = c21._place_frame(ta, tb, i)
    if not frame and x[0] == y[0] and x[0] in "لب" \
            and len(x) > 3 and len(y) > 3:
        frame = "«%s» ملتصقة بقيمة مكان" % x[0]
    if not frame:
        return None
    kind = None
    detail = ""
    if len(spots) == 2 and spots[1] == i + 1:
        ax, ay = ta[i + 1], tb[i + 1]
        stem = _modifier_gender_pair(ax, ay, c21)
        if stem is None:
            return None
        fem_ax = c21._bare(ax).endswith("ه")
        fem_ay = c21._bare(ay).endswith("ه")
        if fem_ax == fem_ay:
            return None
        if not any(f == fem_ax for _s, f in rx) \
                or not any(f == fem_ay for _s, f in ry):
            return None
        kind = "place_gender_morphology_abstain"
        detail = ("«%s %s» مقابل «%s %s» اتفاق جنس صرفي "
                  "(صفة غير معجمية أو ضمير ملكية)"
                  % (x, ax, y, ay))
    elif len(spots) == 1 and i + 1 < n \
            and ta[i + 1] == tb[i + 1]:
        mod = c21._bare(ta[i + 1])
        if not mod.endswith("ه") or len(mod) < 4:
            return None
        plural = any(s.endswith(("ات", "ين", "ون"))
                     or (s.endswith("ت")
                         and s not in _TA_ORIGINAL)
                     for s in stems_x | stems_y)
        if not plural:
            return None
        kind = "place_plural_agreement_abstain"
        detail = ("«%s %s» مقابل «%s %s» اتفاق جمع غير "
                  "عاقل بصفة مؤنثة الصورة مطابقة"
                  % (x, ta[i + 1], y, tb[i + 1]))
    else:
        return None
    return (0.50,
            "امتناع خانة مكان باتفاق جنس صرفي (ثالث "
            "وعشرون): %s %s في إطار مشترك بلا علامة "
            "تصحيح — قيمة مكان مختلفة حدث قصصي أو "
            "تصحيح صامت لا دليل يفصل، مراجعة بشرية "
            "بقص صفري لا اقتراح قص" % (detail, frame),
            kind)

def pair_similarity_twenty_third(text_a, text_b):
    base = _twenty_second().pair_similarity_twenty_second(
        text_a, text_b)
    out = {**base, "twenty_third_candidate": True,
           "component": "pair_similarity_twenty_second"
                        "+place_gender_morphology_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _place_morphology_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_twenty_second"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twenty_third_guard"] = reason
        out["twenty_third_guard_kind"] = kind
        if base.get("incomplete_first"):
            out["incomplete_first_spurious"] = True
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twenty_third(sentences, max_gap=6.0,
                                 likely=0.55, review=0.42):
    det = _twenty_second().detect_retakes_twenty_second(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twenty_third(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twenty_third_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twenty_third_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع خانة مكان باتفاق "
                        "جنس صرفي (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twenty_third_guard"],
                "twenty_third_guard_kind":
                    sim["twenty_third_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twenty_third_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twenty_third_candidate": True,
            "component": "detect_retakes_twenty_second"
                         "+place_gender_morphology_demotion",
            "twenty_third_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_third(samples, sr=SR,
                                  min_silence=0.9, keep=0.25):
    spans, meta = _twenty_second() \
        .propose_silence_twenty_second(
            samples, sr=sr, min_silence=min_silence,
            keep=keep)
    out = [{**s, "twenty_third_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_third_candidate": True,
                 "component": "propose_silence_twenty_second"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twenty_third(script, samples, sr=SR, anchors=None):
    words, meta = _twenty_second().align_twenty_second(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twenty_third_candidate": True,
                   "component": "align_twenty_second_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twenty_third(samples, sr=SR):
    info = dict(_twenty_second().analyze_twenty_second(
        samples, sr))
    info["twenty_third_candidate"] = True
    return info


def select_vad_twenty_third(samples, sr=SR):
    sel = dict(_twenty_second().select_vad_twenty_second(
        samples, sr))
    sel["candidate"] = "hybrid_twenty_third"
    sel["twenty_third_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel



def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # فئة صرفية مكشوفة: كانت FP شديدة عند الثاني والعشرين
    for name, a, b in [
            ("صفة غير معجمية متهدم/متهدمة يُمتنع",
             "وصلت لمصنع متهدم", "وصلت لمدرسة متهدمة"),
            ("ضمير ملكية بيتي/شقتي يُمتنع",
             "رجعت لبيتي القديم", "رجعت لشقتي القديمة"),
            ("جمع غير عاقل بيوت/شقق + القديمة يُمتنع",
             "مررت بالبيوت القديمة", "مررت بالشقق القديمة"),
            ("ملكية مصنعي/مدرستي صفة غير معجمية يُمتنع",
             "رحت لمصنعي المتهدم", "رحت لمدرستي المتهدمة"),
            ("ب+ملكية ببيتي/بشقتي يُمتنع",
             "سكنت ببيتي القديم", "سكنت بشقتي القديمة"),
            ("صفة معرفة غير معجمية المتهدم/المتهدمة يُمتنع",
             "دخلت المصنع المتهدم", "دخلت المدرسة المتهدمة"),
            ("عكس مؤنث←مذكر غير معجمية يُمتنع",
             "وصلت لمدرسة متهدمة", "وصلت لمصنع متهدم"),
            ("ذيل مرة مع صفة غير معجمية يُمتنع",
             "رجعت لمخزن متهدم", "رجعت لورشة متهدمة مرة"),
            ("خانة متفقة الجنس معجمية تبقى محروسة",
             "وصلت لمصنع مهجور", "وصلت لمدرسة مهجورة")]:
        r = pair_similarity_twenty_third(a, b)
        chk(name, r["score"] <= 0.50
            and (r.get("twenty_third_guard")
                 or r.get("twenty_first_guard")
                 or r["score"] <= 0.50), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("سكن عام بيت/دار بصفة غير معجمية لا يُمتنع",
             "رجعت لبيت متهدم", "رجعت لدار متهدمة"),
            ("سكن عام جمع بيوت/منازل لا يُمتنع",
             "مررت بالبيوت القديمة", "مررت بالمنازل القديمة"),
            ("مرادف مدمج مسجد/جامع لا يُمتنع",
             "وصلت المسجد قبل الفجر", "وصلت الجامع قبل الفجر"),
            ("تصحيح مو X مكان يبقى",
             "دخلت الورشة قبل الليل",
             "لا دخلت المزرعة مو الورشة"),
            ("اسم علم معي لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("حال ب بسرعة/بهدوء لا يُمتنع",
             "مشيت بسرعة نحو مدخل النفق",
             "مشيت بهدوء نحو مدخل النفق"),
            ("محاولة ناقصة حقيقية تبقى",
             "فتحت الباب وشفت", "فتحت الباب وشفت ظلا واقفا"),
            ("بادئة مكان ناقصة حقيقية تبقى",
             "رجعت لمخيم", "رجعت لمخيم قديم"),
            ("مرادف فعل سكرت/أغلقت يبقى",
             "سكرت باب المخزن ورقدت",
             "أغلقت بوابة المخزن ونمت")]:
        r = pair_similarity_twenty_third(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twenty_third_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("حشو إدراكي يبقى محروسًا",
             "وقفت عند الباب", "شفت قطا واقفا عند الباب"),
            ("حيوان بطة/بجعة يبقى محروسًا",
             "شفت بطة رمادية عند الساقية",
             "شفت بجعة رمادية عند الساقية"),
            ("قرابة ابن عمي/خالي تبقى محروسة",
             "ناديت ابن عمي من عند السوق",
             "ناديت ابن خالي من عند السوق"),
            ("كشف مو X قصصي يبقى محروسًا",
             "كنت أظنها بطة عند البئر",
             "طلعت بجعة عند البئر مو بطة")]:
        r = pair_similarity_twenty_third(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وصلت لمصنع متهدم"},
        {"start": 2.5, "end": 4.5,
         "text": "وصلت لمدرسة متهدمة"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_third(sents)
    chk("تسلسل: خانة صرفية مراجعة بقص صفري",
        det["twenty_third_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twenty_third_demoted_proposals"])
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
                 "candidate": "hybrid_twenty_third",
                 "reason": "مرشح hybrid الثالث والعشرون "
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
                {**detect_retakes_twenty_third(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _twenty_second()._twenty_first() \
                ._twentieth()._nineteenth() \
                ._eighteenth()._seventeenth() \
                ._sixteenth()._animal()._fifteenth() \
                ._fourteenth()._thirteenth()._twelfth() \
                ._eleventh()._tenth()._peak() \
                ._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_third(x, sr)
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
