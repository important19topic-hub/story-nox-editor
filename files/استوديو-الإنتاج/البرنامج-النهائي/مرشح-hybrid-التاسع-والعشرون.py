#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-التاسع-والعشرون.py — فوق الثامن والعشرين
(بوابته المحتجزة فشلت رسميًا 16/17 ببند محاذاة الخطط
وحده: MAE أسوأ 0.1086ث > 0.10 المجمدة، مطابقة للسابع
والعشرين بلا تراجع، بينما خطط/أزواج/صمت كاملة).
هذا المرشح يمسّ المحاذاة فقط؛ الأزواج والمحاولات
والصمت وVAD تفويض حرفي للثامن والعشرين فلا كسر لأي
حارس قائم ولا أكل صمت.

تشخيص عام من البوابة المكشوفة (لا حفظ بذور/خطط):
حدود الجمل شبه كاملة (مدى الجملة الأسوأ مطابق
للمرجع عند الطرفين) والخطأ انجراف داخلي متراكم في
جملة طويلة واحدة (31 كلمة، MAE جملة 0.329) إذ
ضُغطت كلماتها الوسطى مبكرًا حتى ‎-0.93ث ثم تمددت
عائدة للنهاية الصحيحة، بينما جملة طويلة شقيقة بنفس
الطول تقريبًا MAE ‏0.020. العائلات الأربع متفقة
فلا يعاقبها الإجماع، لكن توزيعها الداخلي ينحرف
انحرافًا متوسطًا كبيرًا عن أولوية مدة الكلمة
(جذر حروفها) الموزعة على مدى الجملة نفسه:
متوسط انحراف البدايات عن الأولوية 0.321ث (2.7% من
المدى) في المنهارة مقابل 0.133ث (1.0%) في الشقيقة
الجيدة و<=0.104ث في جمل طويلة مكشوفة جيدة أخرى.

المبدأ (انكماش مشروط بأولوية مدة، لا تخفيف عتبة):
جملة طويلة (>= 12 كلمة) من تجميع الخامس عشر بلا
مراسٍ وبلا همس معلن، إن تجاوز متوسط انحراف بدايات
كلماتها عن إعادة توزيع مداها بأولوية جذر الحروف
حدَّين معًا (0.12ث و2% من المدى) فهي مشتبهة
الانجراف الداخلي، فتُكمش بداياتها ونهاياتها مناصفة
نحو إعادة التوزيع مع تثبيت مدى الجملة (أول بداية
وآخر نهاية لا يتغيران). جملة جيدة التوزيع لا تُمسّ
حرفيًا. على المكشوفة: أسوأ خطة 0.1086←0.0814
والخطط المكشوفة الأخرى بلا أي تغيير (لا مشغّل).
الحكم لبوابة محتجزة جديدة تمامًا ببذور جديدة.

حراس أمان: لا تطبيق مع مراسٍ خارجية أو همس معلن أو
محاذاة مرفوضة أو غياب تجميع الخامس عشر؛ رتابة
البدايات ومدة موجبة بعد الانكماش أو رجوع حرفي
للثامن والعشرين معلن في meta.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_twenty_ninth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف).
حدود: انجراف جملة قصيرة (<12 كلمة) لا يُمسّ،
وانجراف متوسطه دون الحدين يبقى، وأولوية جذر الحروف
تقريب مدة لا نطق فعلي فقد يضر انكماش جملة منحرفة
عن الأولوية شرعيًا (وقفات داخلية/تشديد)، فورمانت
مركب لا راوٍ بشري موسوم، لا سماع/مشاهدة بشرية ولا
فحص هاتف، غير جاهز لاعتماد نشر.
واجهة: pair_similarity_twenty_ninth /
detect_retakes_twenty_ninth /
propose_silence_twenty_ninth / align_twenty_ninth /
select_vad_twenty_ninth / analyze_twenty_ninth /
run_tests.
CLI: اختبار | محاولات <تفريغ.json> --opt-in |
     صمت <wav> --opt-in   (بدون --opt-in لا تشغيل)
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_twenty_ninth",
           "detect_retakes_twenty_ninth",
           "propose_silence_twenty_ninth",
           "align_twenty_ninth",
           "select_vad_twenty_ninth",
           "analyze_twenty_ninth", "run_tests", "main"]
_CACHE = {}

_MIN_WORDS = 12
_ALPHA = 0.5
_MEAN_DEV_MIN_S = 0.12
_MEAN_DEV_SPAN_FRAC = 0.02


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _twenty_eighth():
    return _load("twenty_ninth_twenty_eighth",
                 "مرشح-hybrid-الثامن-والعشرون.py")


def pair_similarity_twenty_ninth(text_a, text_b):
    base = _twenty_eighth().pair_similarity_twenty_eighth(
        text_a, text_b)
    return {**base, "twenty_ninth_candidate": True,
            "component": "pair_similarity_twenty_eighth"
                         "_delegated",
            "auto_delete": False, "auto_apply": False}


def detect_retakes_twenty_ninth(sentences, max_gap=6.0,
                                likely=0.55, review=0.42):
    det = _twenty_eighth().detect_retakes_twenty_eighth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    return {**det, "twenty_ninth_candidate": True,
            "component": "detect_retakes_twenty_eighth"
                         "_delegated",
            "twenty_ninth_demoted_proposals": 0,
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_twenty_ninth(samples, sr=SR,
                                 min_silence=0.9, keep=0.25):
    spans, meta = _twenty_eighth() \
        .propose_silence_twenty_eighth(
            samples, sr=sr, min_silence=min_silence,
            keep=keep)
    out = [{**s, "twenty_ninth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "twenty_ninth_candidate": True,
                 "component": "propose_silence_twenty_eighth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def _prior_starts_ends(group):
    """إعادة توزيع مدى الجملة بأولوية جذر حروف الكلمة."""
    a = float(group[0]["start"])
    b = float(group[-1]["end"])
    pri = [math.sqrt(max(1, len(str(w.get("word", "")))))
           for w in group]
    tot = sum(pri)
    starts, ends, cum = [], [], 0.0
    for p in pri:
        starts.append(a + (b - a) * cum / tot)
        cum += p
        ends.append(a + (b - a) * cum / tot)
    return starts, ends


def _drift_shrink(words, sentences):
    """(كلمات, تقرير جمل) — انكماش مشروط للطويلة
    المنحرفة داخليًا فقط، والباقي حرفيًا كما هو."""
    groups, pos = [], 0
    for sent in sentences:
        k = len(sent.split())
        groups.append(words[pos:pos + k])
        pos += k
    if pos != len(words) or any(not g for g in groups):
        return words, []
    out, report = [], []
    for si, group in enumerate(groups):
        if len(group) < _MIN_WORDS:
            out += [dict(w) for w in group]
            continue
        a = float(group[0]["start"])
        b = float(group[-1]["end"])
        span = b - a
        if span <= 0:
            out += [dict(w) for w in group]
            continue
        ps, pe = _prior_starts_ends(group)
        mean_dev = statistics.mean(
            abs(float(w["start"]) - s)
            for w, s in zip(group, ps))
        trig = (mean_dev > _MEAN_DEV_MIN_S
                and mean_dev > _MEAN_DEV_SPAN_FRAC * span)
        report.append({
            "sent": si, "words": len(group),
            "span_s": round(span, 3),
            "mean_dev_from_prior_s": round(mean_dev, 4),
            "shrunk": bool(trig)})
        if not trig:
            out += [dict(w) for w in group]
            continue
        for w, s, e in zip(group, ps, pe):
            nw = dict(w)
            nw["start"] = round(
                (1 - _ALPHA) * float(w["start"])
                + _ALPHA * s, 3)
            nw["end"] = round(
                (1 - _ALPHA) * float(w["end"])
                + _ALPHA * e, 3)
            nw["source"] = str(w.get("source", "")) \
                + "+twenty_ninth_drift_shrink"
            out.append(nw)
    return out, report


def align_twenty_ninth(script, samples, sr=SR, anchors=None):
    words, meta = _twenty_eighth().align_twenty_eighth(
        script, samples, sr=sr, anchors=anchors)
    meta = {**meta, "twenty_ninth_candidate": True,
            "auto_delete": False, "auto_apply": False}

    def delegate(reason):
        return words, {**meta,
                       "component": "align_twenty_eighth"
                                    "_delegated",
                       "drift_shrink_applied": False,
                       "drift_shrink_delegate_reason": reason}

    if anchors:
        return delegate("مراسٍ خارجية: تفويض حرفي")
    if isinstance(script, str):
        sentences = [ln.strip()
                     for ln in script.splitlines()
                     if ln.strip()]
    elif isinstance(script, (list, tuple)):
        if any(isinstance(ln, dict)
               and ln.get("kind") == "whisper"
               for ln in script):
            return delegate("أسطر همس معلنة: تفويض حرفي")
        sentences = [(ln.get("text", "")
                      if isinstance(ln, dict) else str(ln))
                     .strip() for ln in script]
        sentences = [s for s in sentences if s]
    else:
        return delegate("مدخل غير معروف: تفويض حرفي")
    if not words or meta.get("alignment_rejected"):
        return delegate("محاذاة ثامن وعشرون مرفوضة/فارغة")
    if not meta.get("ensemble_applied"):
        return delegate("لا تجميع خامس عشر: تفويض حرفي")
    if len(words) != sum(len(s.split()) for s in sentences):
        return delegate("عدد الكلمات لا يطابق السكربت")
    shrunk, report = _drift_shrink(words, sentences)
    if not any(r["shrunk"] for r in report):
        return words, {**meta,
                       "component": "align_twenty_eighth"
                                    "_delegated",
                       "drift_shrink_applied": False,
                       "drift_shrink_report": report}
    starts = [float(w["start"]) for w in shrunk]
    if any(b <= a for a, b in zip(starts, starts[1:])) \
            or any(float(w["end"]) <= float(w["start"])
                   for w in shrunk):
        return words, {**meta,
                       "component": "align_twenty_eighth"
                                    "_delegated",
                       "drift_shrink_applied": False,
                       "drift_shrink_rejected":
                           "رتابة/مدة بعد الانكماش: أُبقي الأصل",
                       "drift_shrink_report": report}
    return shrunk, {
        **meta,
        "component": "align_twenty_eighth"
                     "+long_sentence_drift_shrink",
        "method": str(meta.get("method", ""))
                  + "+twenty_ninth_drift_shrink",
        "drift_shrink_applied": True,
        "drift_shrink_alpha": _ALPHA,
        "drift_shrink_report": report,
        "needs_human_approval": True,
        "proposals_only": True}


def analyze_twenty_ninth(samples, sr=SR):
    info = dict(_twenty_eighth().analyze_twenty_eighth(
        samples, sr))
    info["twenty_ninth_candidate"] = True
    return info


def select_vad_twenty_ninth(samples, sr=SR):
    sel = dict(_twenty_eighth().select_vad_twenty_eighth(
        samples, sr))
    sel["candidate"] = "hybrid_twenty_ninth"
    sel["twenty_ninth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    # جملة طويلة منحرفة داخليًا: ضغط مبكر ثم تمدد
    toks = ("رجعت لمخزن ورا المنجم في آخر الوادي الكبير "
            "بالليل بعد العشاء عند البئر قبل الفجر بوقت "
            "طويل وكانت الدنيا ساكنة والهوا بارد والطريق "
            "فاضي تماما وما فيه احد وكنت وحدي أسود").split()
    n = len(toks)
    drift = []
    for i, t in enumerate(toks):
        frac = (i / n) ** 1.8  # ضغط مبكر شديد
        s = 10.0 + 12.0 * frac
        drift.append({"word": t, "start": round(s, 3),
                      "end": round(s + 0.3, 3),
                      "source": "synthetic"})
    drift[-1]["end"] = 22.0
    out, report = _drift_shrink(drift, [" ".join(toks)])
    chk("طويلة منحرفة تُكمش نحو الأولوية",
        report and report[0]["shrunk"]
        and out[0]["start"] == drift[0]["start"]
        and out[-1]["end"] == drift[-1]["end"]
        and all(b["start"] > a["start"]
                for a, b in zip(out, out[1:])),
        report)
    # جملة طويلة موزعة بالأولوية: لا مساس حرفيًا
    ps, pe = _prior_starts_ends(drift)
    good = [{"word": t, "start": round(s, 3),
             "end": round(e, 3), "source": "synthetic"}
            for t, s, e in zip(toks, ps, pe)]
    out2, report2 = _drift_shrink(good, [" ".join(toks)])
    chk("طويلة جيدة التوزيع لا تُمس",
        report2 and not report2[0]["shrunk"]
        and [(w["start"], w["end"]) for w in out2]
        == [(w["start"], w["end"]) for w in good],
        report2)
    # قصيرة منحرفة: لا مساس (حد الطول)
    short = drift[:6]
    out3, report3 = _drift_shrink(
        short, [" ".join(toks[:6])])
    chk("قصيرة لا تُمس ولو انحرفت",
        report3 == []
        and [(w["start"], w["end"]) for w in out3]
        == [(w["start"], w["end"]) for w in short],
        report3)
    # تفويض الأزواج حرفي الدرجة عن الثامن والعشرين
    a = "وصلت لمصنع في آخر القرية أبيض"
    b = "وصلت لشقق في آخر القرية بيضاء"
    r29 = pair_similarity_twenty_ninth(a, b)
    r28 = _twenty_eighth().pair_similarity_twenty_eighth(a, b)
    chk("أزواج تفويض حرفي للثامن والعشرين",
        r29["score"] == r28["score"] <= 0.50
        and r29["auto_delete"] is False, r29["score"])
    # محاولة ناقصة حقيقية تبقى مقترحة
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "فتحت الباب وشفت"},
        {"start": 2.5, "end": 4.5,
         "text": "فتحت الباب وشفت ظلا واقفا"}]
    det = detect_retakes_twenty_ninth(sents)
    chk("محاولة ناقصة تبقى مقترحة بلا حذف آلي",
        any(p["first_index"] == 0
            for p in det["proposals"])
        and det["auto_delete"] is False
        and det["auto_apply"] is False,
        [p["first_index"] for p in det["proposals"]])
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
                 "candidate": "hybrid_twenty_ninth",
                 "reason": "مرشح hybrid التاسع والعشرون "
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
                {**detect_retakes_twenty_ninth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _twenty_eighth()._twenty_seventh() \
                ._twenty_sixth()._twenty_fifth() \
                ._twenty_fourth()._twenty_third() \
                ._twenty_second()._twenty_first() \
                ._twentieth()._nineteenth() \
                ._eighteenth()._seventeenth()._sixteenth() \
                ._animal()._fifteenth()._fourteenth() \
                ._thirteenth()._twelfth()._eleventh() \
                ._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_twenty_ninth(x, sr)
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
