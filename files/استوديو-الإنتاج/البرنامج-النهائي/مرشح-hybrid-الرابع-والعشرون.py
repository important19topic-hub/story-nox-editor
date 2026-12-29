#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الرابع-والعشرون.py — فوق الثالث والعشرين
(بوابته المحتجزة نجحت 16/16 opt-in). أضعف فئة باقية
موثقة في حدود الثالث والعشرين ومقاسة مكشوفة عليه: صفة
متفقة الجنس مفصولة عن قيمة المكان بمادة مطابقة —
«وصلت لمصنع في آخر القرية متهدم/لمدرسة في آخر القرية
متهدمة» 0.9257 و«رجعت لمخزن عند الطريق قديم/لورشة عند
الطريق قديمة» 0.9224 و«وقفت عند باب مصنع في القرية
متهدم/باب مدرسة في القرية متهدمة» 0.9573 عند الثالث
والعشرين، وكلها سلبية شديدة (قيمة مكان مختلفة في إطار
مشترك بلا علامة تصحيح)؛ الصفة المجاورة وحدها كانت
محروسة، والفصل بمتمم مكاني مطابق أفلتها.

المبدأ (امتناع اتفاق جنس عن بُعد): اتفاق الجنس دليل
صرفي لا يلغيه الفصل. يكفي بنيويًا بلا حفظ أمثلة ولا
معجم صفات: فرق أول قيمة مكان في إطار مكان صريح (أطر
الحادي والعشرين أو ل/ب ملتصقة)، وكل فرق لاحق صورة
جنس لنفس الجذر تنقلب بالة وحدها (جذر >=3، ليست
عددًا/نفيًا/حرف جر) وجنسه مطابق لجنس القيمة في
طرفه (قراءات الثالث والعشرين الصرفية تشمل ضمير
الملكية)، وواحد من الفروق اللاحقة على الأقل مفصول
عن القيمة بمادة مطابقة (مسافة الفصل <=6 كلمات حتى
يبقى الاتفاق داخل الجملة نفسها)، وبلا تصحيح صريح
ولا «مو/مش» ولا نفي في مادة الفصل ولا prefix_incomplete
ولا أي حارس قائم ولا سياق اسم علم ولا تبادل سكن عام
(مفردًا أو جمعًا يبقى) ولا نفس نوع حيوان. السقف 0.50
ومراجعة بشرية بقص صفري؛ لا رفع درجة أبدًا. فرق لاحق
واحد ليس صورة جنس (ضمير فيه/فيها مثلًا) يبقي الزوج
قابلًا للفصل، فلا يُمتنع.

لا يُمسّ ما حسمه الثالث والعشرون فما دونه: مو X
وكشفه، مرجع عارٍ، حشو، حيوان، قرابة/لون/طقس، سكن
عام، مرادف مدمج، محاولة ناقصة حقيقية، حال عارية
بسرعة/بهدوء، خانة مجاورة وجمع غير عاقل مجاور.
الصمت/المحاذاة/VAD تفويض حرفي للثالث والعشرين فلا
تراجع. اقتراحات الثالث والعشرين المضروبة تُنزَّل
review بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_fourth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). لا دمج في
برنامج.py في هذه الجولة.
حدود: صفة لا تنقلب بالة (أبيض/بيضاء، أكبر/كبرى)
أو فصل أطول من 6 كلمات أو أطوال مختلفة بذيل غير
مطابق أو قيمة بلا إطار مكان صريح أو جمع غير عاقل
مفصول بصفة مؤنثة مطابقة قد يمر FP؛ حال أو اسم علم
ملتصق بل/ب مع صفة متفقة مفصولة يُمتنع عنهما فيصيران
FN مراجعة لا قصًا (ثمن معلن كالمجاور)؛ فورمانت/نص
مركب لا راوٍ بشري موسوم، لا سماع/مشاهدة بشرية ولا
فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_twenty_fourth /
detect_retakes_twenty_fourth /
propose_silence_twenty_fourth / align_twenty_fourth /
select_vad_twenty_fourth / analyze_twenty_fourth /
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
MAX_SEPARATION = 6
__all__ = ["pair_similarity_twenty_fourth",
           "detect_retakes_twenty_fourth",
           "propose_silence_twenty_fourth",
           "align_twenty_fourth",
           "select_vad_twenty_fourth",
           "analyze_twenty_fourth", "run_tests", "main"]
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


def _twenty_third():
    return _load("twenty_fourth_twenty_third",
                 "مرشح-hybrid-الثالث-والعشرون.py")


def _distant_agreement_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    c23 = _twenty_third()
    c22 = c23._twenty_second()
    c21 = c22._twenty_first()
    if base["score"] < 0.55:
        return None
    if base.get("correction") \
            or base.get("prefix_incomplete"):
        return None
    if any(k.endswith("_guard") and v
           for k, v in base.items()):
        return None  # حارس قائم حسم الزوج، لا مساس
    if not (base.get("diff_a") or base.get("diff_b")):
        return None  # مرادف مدمج مفاهيميًا
    ta, tb = c21._norm_toks(text_a), c21._norm_toks(text_b)
    if len(ta) != len(tb) or len(ta) < 5:
        return None
    if "مو" in ta or "مو" in tb or "مش" in ta or "مش" in tb:
        return None
    if set(ta) & set(tb) & c21._NAME_CTX:
        return None
    spots = [i for i in range(len(ta)) if ta[i] != tb[i]]
    if len(spots) < 2 or spots[0] == 0:
        return None
    i = spots[0]
    later = spots[1:]
    if not any(j > i + 1 for j in later):
        return None  # مجاور فقط: شأن الثالث والعشرين
    if later[-1] - i - 1 > MAX_SEPARATION + len(later) - 1:
        return None  # فصل أطول من حد الجملة المعلن
    between = ta[i + 1:later[-1]]
    if set(between) & c21._NEG:
        return None
    x, y = ta[i], tb[i]
    rx, ry = c23._value_readings(x, c21), \
        c23._value_readings(y, c21)
    if not (c23._value_like(x, rx, c21)
            and c23._value_like(y, ry, c21)):
        return None
    stems_x = {s for s, _f in rx}
    stems_y = {s for s, _f in ry}
    if stems_x & c21._DWELLING and stems_y & c21._DWELLING:
        return None  # تبادل سكن عام مفرد
    if stems_x & c23._DWELLING_PLURAL \
            and stems_y & c23._DWELLING_PLURAL:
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
    # كل فرق لاحق صورة جنس لنفس الجذر مطابقة لقيمته
    for j in later:
        ax, ay = ta[j], tb[j]
        if c23._modifier_gender_pair(ax, ay, c21) is None:
            return None
        fem_ax = c21._bare(ax).endswith("ه")
        fem_ay = c21._bare(ay).endswith("ه")
        if fem_ax == fem_ay:
            return None
        if not any(f == fem_ax for _s, f in rx) \
                or not any(f == fem_ay for _s, f in ry):
            return None
    j = later[-1]
    return (0.50,
            "امتناع خانة مكان باتفاق جنس عن بُعد (رابع "
            "وعشرون): «%s ... %s» مقابل «%s ... %s» "
            "صفة متفقة الجنس مفصولة بمادة مطابقة في %s "
            "بلا علامة تصحيح — قيمة مكان مختلفة حدث "
            "قصصي أو تصحيح صامت لا دليل يفصل، مراجعة "
            "بشرية بقص صفري لا اقتراح قص"
            % (x, ta[j], y, tb[j], frame),
            "place_distant_gender_agreement_abstain")


def pair_similarity_twenty_fourth(text_a, text_b):
    base = _twenty_third().pair_similarity_twenty_third(
        text_a, text_b)
    out = {**base, "twenty_fourth_candidate": True,
           "component": "pair_similarity_twenty_third"
                        "+place_distant_gender_agreement_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _distant_agreement_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_twenty_third"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["twenty_fourth_guard"] = reason
        out["twenty_fourth_guard_kind"] = kind
        if base.get("incomplete_first"):
            out["incomplete_first_spurious"] = True
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_twenty_fourth(sentences, max_gap=6.0,
                                 likely=0.55, review=0.42):
    det = _twenty_third().detect_retakes_twenty_third(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_twenty_fourth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "twenty_fourth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("twenty_fourth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع خانة مكان باتفاق "
                        "جنس عن بُعد (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["twenty_fourth_guard"],
                "twenty_fourth_guard_kind":
                    sim["twenty_fourth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "twenty_fourth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "twenty_fourth_candidate": True,
            "component": "detect_retakes_twenty_third"
                         "+place_distant_agreement_demotion",
            "twenty_fourth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_fourth(samples, sr=SR,
                                  min_silence=0.9, keep=0.25):
    spans, meta = _twenty_third() \
        .propose_silence_twenty_third(
            samples, sr=sr, min_silence=min_silence,
            keep=keep)
    out = [{**s, "twenty_fourth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_fourth_candidate": True,
                 "component": "propose_silence_twenty_third"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_twenty_fourth(script, samples, sr=SR, anchors=None):
    words, meta = _twenty_third().align_twenty_third(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "twenty_fourth_candidate": True,
                   "component": "align_twenty_third_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_twenty_fourth(samples, sr=SR):
    info = dict(_twenty_third().analyze_twenty_third(
        samples, sr))
    info["twenty_fourth_candidate"] = True
    return info


def select_vad_twenty_fourth(samples, sr=SR):
    sel = dict(_twenty_third().select_vad_twenty_third(
        samples, sr))
    sel["candidate"] = "hybrid_twenty_fourth"
    sel["twenty_fourth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # فئة مفصولة مكشوفة: كانت FP شديدة عند الثالث والعشرين
    for name, a, b in [
            ("مفصولة بمتمم في آخر القرية يُمتنع",
             "وصلت لمصنع في آخر القرية متهدم",
             "وصلت لمدرسة في آخر القرية متهدمة"),
            ("مفصولة عند الطريق يُمتنع",
             "رجعت لمخزن عند الطريق قديم",
             "رجعت لورشة عند الطريق قديمة"),
            ("ملكية مفصولة بيتي/شقتي يُمتنع",
             "رجعت لبيتي في آخر الحارة قديم",
             "رجعت لشقتي في آخر الحارة قديمة"),
            ("صفتان إحداهما مفصولة يُمتنع",
             "وصلت لمصنع كبير في القرية متهدم",
             "وصلت لمدرسة كبيرة في القرية متهدمة"),
            ("ذيل مطابق بعد الصفة يُمتنع",
             "مررت بمخزن ورا السوق متهدم بالليل",
             "مررت بورشة ورا السوق متهدمة بالليل"),
            ("عكس مؤنث←مذكر مفصول يُمتنع",
             "وصلت لمدرسة في آخر القرية متهدمة",
             "وصلت لمصنع في آخر القرية متهدم"),
            ("معرفة مفصولة يُمتنع",
             "دخلت المصنع في آخر القرية المتهدم",
             "دخلت المدرسة في آخر القرية المتهدمة"),
            ("رأس مكاني باب مفصول يُمتنع",
             "وقفت عند باب مصنع في القرية متهدم",
             "وقفت عند باب مدرسة في القرية متهدمة")]:
        r = pair_similarity_twenty_fourth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("twenty_fourth_guard"), r["score"])
    # محاولات قابلة للفصل تبقى مقترحة
    for name, a, b in [
            ("سكن عام مفصول بيت/دار لا يُمتنع",
             "رجعت لبيت في آخر القرية متهدم",
             "رجعت لدار في آخر القرية متهدمة"),
            ("مرادف مسجد/جامع مفصول لا يُمتنع",
             "وصلت المسجد في آخر القرية قبل الفجر",
             "وصلت الجامع في آخر القرية قبل الفجر"),
            ("تصحيح مو X مفصول يبقى",
             "دخلت الورشة في آخر القرية متهدمة",
             "لا دخلت المخزن في آخر القرية متهدم مو الورشة"),
            ("ضمير فيه/فيها فرق غير جنسي يبقى",
             "دخلت مصنع شفت فيه رجل طويل",
             "دخلت مدرسة شفت فيها رجل طويلة"),
            ("قيمة واحدة وحال مفصولة تبقى",
             "رجعت للبيت في الليل ماشيا بسرعة",
             "رجعت للبيت في الليل ماشية بسرعة"),
            ("حيوان بلا إطار مكان يبقى",
             "شفت حصان عند البئر طويل",
             "شفت فرس عند البئر طويلة"),
            ("اسم علم معي لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("حال ب بسرعة/بهدوء لا يُمتنع",
             "مشيت بسرعة نحو مدخل النفق",
             "مشيت بهدوء نحو مدخل النفق"),
            ("محاولة ناقصة حقيقية تبقى",
             "فتحت الباب وشفت", "فتحت الباب وشفت ظلا واقفا"),
            ("مرادف فعل سكرت/أغلقت يبقى",
             "سكرت باب المخزن ورقدت",
             "أغلقت بوابة المخزن ونمت")]:
        r = pair_similarity_twenty_fourth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("twenty_fourth_guard"), r["score"])
    # حراس القائمة تبقى بسقفها (لا رفع درجة أبدًا)
    for name, a, b in [
            ("خانة مجاورة ثالث وعشرون تبقى محروسة",
             "وصلت لمصنع متهدم", "وصلت لمدرسة متهدمة"),
            ("جمع غير عاقل مجاور يبقى محروسًا",
             "مررت بالبيوت القديمة", "مررت بالشقق القديمة"),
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
        r = pair_similarity_twenty_fourth(a, b)
        chk(name, r["score"] <= 0.50, r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "وصلت لمصنع في آخر القرية متهدم"},
        {"start": 2.5, "end": 4.5,
         "text": "وصلت لمدرسة في آخر القرية متهدمة"},
        {"start": 5.0, "end": 7.0,
         "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_fourth(sents)
    chk("تسلسل: خانة مفصولة مراجعة بقص صفري",
        det["twenty_fourth_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r.get("first_index") == 0
                and r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["twenty_fourth_demoted_proposals"])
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
                 "candidate": "hybrid_twenty_fourth",
                 "reason": "مرشح hybrid الرابع والعشرون "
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
                {**detect_retakes_twenty_fourth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _twenty_third()._twenty_second() \
                ._twenty_first()._twentieth()._nineteenth() \
                ._eighteenth()._seventeenth()._sixteenth() \
                ._animal()._fifteenth()._fourteenth() \
                ._thirteenth()._twelfth()._eleventh() \
                ._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_fourth(x, sr)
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
