#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-السادس-عشر.py — فوق حيوان-لاحق الناجح opt-in
(بوابته المحتجزة الثانية 16/16)، يعالج أضعف نقطة باقية
موثقة في تقريره: «نوع مجهول مقابل مجهول آخر في إطار قوي
قد يمر» FP شديدة، لأن حارس الحيوان يعرف نوعًا واحدًا على
الأقل، فاستبدال مرجعين خارج كل المعاجم (سنجاب/قنفذ،
صرصور/خفاش مكشوفتان بدرجة ~0.92) يُقترح قصًّا.

المبدأ العام (امتناع مرجع مجهول-مجهول، لا مطاردة معجم):
فرق خام وحيد موضعي في إطار مشترك قوي (طول متساوٍ >=4،
مشترك >=3، درجة حيوان-لاحق >=0.55) واقع في موضع مرجع
صريح الإطار — بعد فعل إدراك (شفت/لمحت/سمعت...) أو بعد
«صوت/عند/مع» ونحوها، أو مرجع معرّف بـ«ال» في الطرفين،
أو منصوب منوّن في الطرفين بلا اتفاق صفة بعد نكرة — هو
غامض بنيويًا: قد يكون حدثًا قصصيًا بمرجع مختلف (حيوان/
شيء/شخص خارج المعجم) أو تصحيحًا صامتًا، ولا دليل يفصل.
السلامة أولًا (FP شديدة أخطر من FN مراجعة): سقف 0.50
ومراجعة بشرية بقص صفري، بلا ادعاء اختلاف.

استثناءات تحفظ المحاولات الحقيقية القابلة للفصل:
- تصحيح صريح معلن (base correction) يبقى مقترحًا.
- سياق اسم علم صريح (معي/باسم/اسمه/اسمها/اسمي) يبقى.
- فرق مفاهيمي فارغ (مرادف مدمج مفاهيميًا: جواد/حصان،
  مصباح/فانوس) لا يُمس، ونفس نوع الحيوان (وزة/إوزة).
- فرق في موضع المسند الأول (حملت/شلت مرادف فعل) وفرق
  صفة باتفاق تنوين بعد نكرة (صوتا غريبا/عجيبا) وفرق
  بلا إطار مرجع (ملبد/غائم، أطالع/أنظر) لا يُمتنع عنه.
- سكن عام رابع عشر (كوخ/بيت) لا ينكسر.
الصمت/المحاذاة/VAD تفويض حرفي لحيوان-لاحق فلا تراجع.
اقتراحات حيوان-لاحق المضروبة تُنزَّل review بقص صفري.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري؛ لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع، ولا فرض افتراضي أبدًا حتى لو نجحت
بوابته (بيانات مركبة). الواجهة opt-in صريحة: دوال
*_sixteenth وCLI لا ينفّذ إلا بـ--opt-in (بدونه
candidate_ran=False ولا قراءة ملف). التكامل في برنامج.py
للمنسق وحده؛ هذا الملف لا يعدّل أي ملف قائم ولا حالة
البناء.
حدود: مرجع مجهول عارٍ بلا إطار مرجع صريح (لهجة بلا
تنوين ولا تعريف وبعد فعل غير إدراكي) قد يمر؛ تصحيح
صامت وحيد المرجع بلا علامة يصير FN مراجعة لا قصًا
(ثمن الامتناع المعلن)؛ مرادف مرجع مجهول مفاهيميًا
يُمتنع عنه كذلك؛ فورمانت/نص مركب لا راوٍ بشري موسوم،
لا سماع/مشاهدة بشرية ولا فحص هاتف، غير جاهز لاعتماد
نشر.
واجهة: pair_similarity_sixteenth /
detect_retakes_sixteenth / propose_silence_sixteenth /
align_sixteenth / select_vad_sixteenth /
analyze_sixteenth / run_tests.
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
__all__ = ["pair_similarity_sixteenth",
           "detect_retakes_sixteenth",
           "propose_silence_sixteenth", "align_sixteenth",
           "select_vad_sixteenth", "analyze_sixteenth",
           "run_tests", "main"]
_CACHE = {}
_DIACRITICS = re.compile(r"[ً-ٰٟ]")
_PERCEPTION = {"شفت", "لمحت", "رايت", "سمعت", "لاحظت",
               "ابصرت", "شاهدت", "سمع", "شاف"}
_REFERENT_PREV = {"صوت", "عند", "مع", "جنب", "قرب",
                  "ورا", "قدام", "تحت", "فوق", "بين"}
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


def _animal():
    return _load("sixteenth_animal_later",
                 "مرشح-حيوان-لاحق.py")


def _norm_toks(text):
    t = _DIACRITICS.sub("", str(text))
    t = t.translate(str.maketrans(
        {"إ": "ا", "أ": "ا", "آ": "ا", "ى": "ي", "ة": "ه",
         "ؤ": "و", "ئ": "ي"}))
    return [w.strip(".,!?؟،:؛\"'«»()") for w in t.split()
            if w.strip(".,!?؟،:؛\"'«»()")]


def _species_of(tok):
    canon = getattr(_animal(), "_ANIMAL_CANON", {})
    forms = {tok, tok[2:] if tok.startswith("ال") else tok}
    forms |= {f[:-1] for f in list(forms)
              if f.endswith("ا") and len(f) > 3}
    forms |= {f + "ه" for f in list(forms)}
    for f in forms:
        if f in canon:
            return canon[f]
    return None


def _unknown_referent_guard(text_a, text_b, base):
    """(سقف, سبب, نوع) أو None. لا يرفع درجة أبدًا."""
    if base["score"] < 0.55 or base.get("animal_guard"):
        return None
    if base.get("correction"):
        return None
    # مرادف مدمج مفاهيميًا: لا فرق مفاهيمي أصلًا
    if not (base.get("diff_a") or base.get("diff_b")):
        return None
    if any("سكن عام" in str(n)
           for n in (base.get("notes") or [])):
        return None
    ta, tb = _norm_toks(text_a), _norm_toks(text_b)
    if len(ta) != len(tb) or len(ta) < 4:
        return None
    if set(ta) & set(tb) & _NAME_CTX:
        return None
    spots = [i for i, (x, y) in enumerate(zip(ta, tb))
             if x != y]
    if len(spots) != 1 or spots[0] == 0:
        return None
    i = spots[0]
    if len(ta) - 1 < 3:
        return None
    x, y, prev = ta[i], tb[i], ta[i - 1]
    # نفس نوع الحيوان بصيغتين: مرادف نوع لا استبدال
    sx, sy = _species_of(x), _species_of(y)
    if sx and sx == sy:
        return None
    frame = None
    if prev in _PERCEPTION:
        frame = "بعد فعل إدراك «%s»" % prev
    elif prev in _REFERENT_PREV:
        frame = "بعد «%s»" % prev
    elif x.startswith("ال") and y.startswith("ال") \
            and len(x) > 3 and len(y) > 3:
        frame = "مرجع معرّف بـ«ال» في الطرفين"
    elif x.endswith("ا") and y.endswith("ا") \
            and len(x) >= 4 and len(y) >= 4 \
            and not prev.endswith("ا"):
        frame = "مرجع منصوب منوّن في الطرفين"
    if frame is None:
        return None
    return (0.50,
            "امتناع مرجع مجهول-مجهول (سادس عشر): «%s» "
            "مقابل «%s» فرق وحيد %s في إطار مشترك قوي "
            "بلا علامة تصحيح — قد يكون مرجعًا قصصيًا "
            "مختلفًا خارج المعجم أو تصحيحًا صامتًا، "
            "مراجعة بشرية بقص صفري لا اقتراح قص"
            % (x, y, frame),
            "unknown_referent_abstain")


def pair_similarity_sixteenth(text_a, text_b):
    base = _animal().pair_similarity_animal_later(
        text_a, text_b)
    out = {**base, "sixteenth_candidate": True,
           "component": "pair_similarity_animal_later"
                        "+unknown_referent_abstain",
           "auto_delete": False, "auto_apply": False}
    found = _unknown_referent_guard(text_a, text_b, base)
    if found:
        cap, reason, kind = found
        out["score_animal_later"] = base["score"]
        out["score"] = min(float(base["score"]), cap)
        out["sixteenth_guard"] = reason
        out["sixteenth_guard_kind"] = kind
        out["severe_penalty"] = True
        out["guards"] = list(base.get("guards") or []) \
            + [reason]
        out["notes"] = list(base.get("notes") or []) \
            + [reason]
    return out


def detect_retakes_sixteenth(sentences, max_gap=6.0,
                             likely=0.55, review=0.42):
    det = _animal().detect_retakes_animal_later(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    kept, demoted = [], []
    for p in det["proposals"]:
        sim = pair_similarity_sixteenth(
            p["first"]["text"], p["second"]["text"])
        p = {**p, "sixteenth_candidate": True,
             "auto_delete": False, "auto_apply": False,
             "needs_human_approval": True}
        if sim.get("sixteenth_guard") \
                and sim["score"] < likely:
            demoted.append({
                **p, "action": "review",
                "type": "مراجعة امتناع مرجع مجهول (لا قص)",
                "cut": {"start": p["cut"]["start"],
                        "end": p["cut"]["start"]},
                "similarity": sim,
                "reason": sim["sixteenth_guard"],
                "sixteenth_guard_kind":
                    sim["sixteenth_guard_kind"]})
        else:
            kept.append(p)
    reviews = [{**r, "sixteenth_candidate": True,
                "auto_delete": False, "auto_apply": False}
               for r in det["review_flags"]] + demoted
    return {**det, "proposals": kept,
            "review_flags": reviews,
            "sixteenth_candidate": True,
            "component": "detect_retakes_animal_later"
                         "+unknown_referent_demotion",
            "sixteenth_demoted_proposals": len(demoted),
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_sixteenth(samples, sr=SR,
                              min_silence=0.9, keep=0.25):
    spans, meta = _animal().propose_silence_animal_later(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "sixteenth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "sixteenth_candidate": True,
                 "component": "propose_silence_animal_later"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def align_sixteenth(script, samples, sr=SR, anchors=None):
    words, meta = _animal().align_animal_later(
        script, samples, sr=sr, anchors=anchors)
    return words, {**meta, "sixteenth_candidate": True,
                   "component": "align_animal_later_delegated",
                   "auto_delete": False, "auto_apply": False}


def analyze_sixteenth(samples, sr=SR):
    info = dict(_animal().analyze_animal_later(samples, sr))
    info["sixteenth_candidate"] = True
    return info


def select_vad_sixteenth(samples, sr=SR):
    sel = dict(_animal().select_vad_animal_later(samples, sr))
    sel["candidate"] = "hybrid_sixteenth"
    sel["sixteenth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


def run_tests():
    checks = []

    def chk(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok),
                       "detail": str(detail)})

    for name, a, b in [
            ("سنجاب/قنفذ مجهول-مجهول يُمتنع <=0.50",
             "شفت سنجابا صغيرا فوق الغصن",
             "شفت قنفذا صغيرا فوق الغصن"),
            ("صرصور/خفاش بعد صوت يُمتنع <=0.50",
             "سمعت صوت صرصور عند الشباك",
             "سمعت صوت خفاش عند الشباك"),
            ("منظار/مجهر معرّف يُمتنع <=0.50",
             "حملت المنظار إلى سطح البيت",
             "حملت المجهر إلى سطح البيت"),
            ("عند سالم/خالد بلا علامة يُمتنع <=0.50",
             "رحت عند سالم بعد صلاة العشاء",
             "رحت عند خالد بعد صلاة العشاء")]:
        r = pair_similarity_sixteenth(a, b)
        chk(name, r["score"] <= 0.50
            and r.get("sixteenth_guard"), r["score"])
    for name, a, b in [
            ("وزة/إوزة نفس النوع لا يُمتنع",
             "شفت وزة بيضاء فوق الماء",
             "شفت إوزة بيضاء فوق الماء"),
            ("جواد/حصان مرادف مدمج لا يُمتنع",
             "شفت جوادا أسودا عند الباب",
             "شفت حصانا أسودا عند الباب"),
            ("معي ناصر/فهد اسم علم لا يُمتنع",
             "كان معي ناصر عند باب الضيعة",
             "كان معي فهد عند باب الضيعة"),
            ("تصحيح صريح بلا اعتقاد يبقى",
             "سمعت صوت بطة عند الماء",
             "لا سمعت صوت إوزة عند الماء مو بطة"),
            ("صوتا غريبا/عجيبا صفة لا يُمتنع",
             "سمعت صوتا غريبا ورا الجدار",
             "سمعت صوتا عجيبا ورا الجدار"),
            ("حملت/شلت مسند أول لا يُمتنع",
             "حملت سلة الرطب إلى البوابة",
             "شلت سلة الرطب إلى البوابة"),
            ("كوخ/بيت سكن عام لا ينكسر",
             "لقيت كوخا مهجورا آخر الوادي",
             "وجدت بيتا مهجورا آخر الوادي")]:
        r = pair_similarity_sixteenth(a, b)
        chk(name, r["score"] >= 0.55
            and not r.get("sixteenth_guard"), r["score"])
    sents = [
        {"start": 0.0, "end": 2.0,
         "text": "شفت سنجابا صغيرا فوق الغصن"},
        {"start": 2.5, "end": 4.5,
         "text": "شفت قنفذا صغيرا فوق الغصن"},
        {"start": 5.0, "end": 7.0, "text": "فتحت الباب وشفت"},
        {"start": 7.5, "end": 9.5,
         "text": "فتحت الباب ولمحت ظلا واقفا"}]
    det = detect_retakes_sixteenth(sents)
    chk("تسلسل: مجهول-مجهول مراجعة بقص صفري لا اقتراح",
        det["sixteenth_demoted_proposals"] == 1
        and all(p["first_index"] != 0
                for p in det["proposals"])
        and any(r["action"] == "review"
                and r["cut"]["end"] == r["cut"]["start"]
                for r in det["review_flags"]),
        det["sixteenth_demoted_proposals"])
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
                 "candidate": "hybrid_sixteenth",
                 "reason": "مرشح hybrid السادس عشر اختياري "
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
                {**detect_retakes_sixteenth(sents),
                 "candidate_ran": True},
                ensure_ascii=False, indent=1))
            return 0
        if argv[0] in ("صمت", "silence") and len(argv) >= 2:
            base = _animal()._fifteenth()._fourteenth() \
                ._thirteenth()._twelfth()._eleventh() \
                ._tenth()._peak()._adaptivemod()
            x, sr = base.read_wav(argv[1])
            spans, meta = propose_silence_sixteenth(x, sr)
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
