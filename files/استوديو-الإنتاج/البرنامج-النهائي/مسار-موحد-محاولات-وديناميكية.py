#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مسار-موحد-محاولات-وديناميكية.py — وحدة واحدة تنسّق:
  إصلاح-fp-fn.py (v4: محاولات/امتناع خانة وقطبية)
  + تدريب-ديناميكية-أوسع.py (v5: جزر/همس/صمت/محاذاة/تصحيح
    اسم ورقم وتاريخ/تعليم ضحك وبكاء وتداخل/ديناميكية)
في مسار اقتراحات واحد موحّد الحالة.

قواعد التنسيق المعلنة (لا ضبط خفي على بيانات):
1) اقتراحا قص لنفس المحاولة الأولى من v4 وv5 يُدمجان في اقتراح
   واحد بمصدرين، لا اقتراحين مكررين؛ الثقة هي الأدنى وتُقصّ عند
   0.82 متى وُجد علم تصحيح، وتُبقى المحاولة الأخيرة.
2) تعارض جوهري: تصحيح الاسم/الرقم/التاريخ عند v5 هو نفسه
   «استبدال خانة» يمتنع عنه v4. الحسم بالسياق لا بالنص وحده:
   - اعتراض قصير بين المحاولتين، أو إعادة سريعة (فجوة <= 1.0ث):
     يبقى اقتراح قص v5 مع تحذير امتناع v4 ملحق وثقة <= 0.78.
   - تصحيح شكلي متأخر (فجوة > 1.0ث) بلا اعتراض ولم يقترحه v4:
     يُخفَّض إلى علم مراجعة فقط؛ فتقدّم سردي برقم/اسم جديد بعد
     وقفة لا يُميَّز آليًا عن تصحيح، وكلفة حذف معلومة أشد.
     (مقايضة معلنة: تصحيح حقيقي متأخر يصير مراجعة لا اقتراحًا.)
   - استبدال خانة معلومة الفئة عند v4 (شيء/مكان/طقس معروف
     معجميًا لا مرجع مجهول كاسم علم) بلا اعتراض صريح: يُخفَّض
     لمراجعة ولو سريعًا؛ فهو معلومة قصصية محتملة لا تصحيح اسم.
     وتجاوز الامتناع يشترط إطار تصحيح >= 4 رموز أو اعتراضًا.
   - اقتراح v5 عادي يعارضه امتناع v4 على الزوج نفسه: يُخفَّض
     لمراجعة؛ v4 هو مرجع FP الشديدة.
   - اقتراح v4 يعارضه علم v5 «اسم شيء» (frame_noun) بلا اقتراح
     v5: يُخفَّض لمراجعة (خطر استبدال شيء).
   على مستوى الزوج وحده بلا توقيت/اعتراض لا يُتجاوز امتناع v4
   أبدًا (pair_decision_unified)؛ التصحيح يُرفق كتلميح مراجعة.
3) الاعتراض القصير بين محاولتين لا يُقصّ ضمنيًا: علم قرار مستقل
   (قص/إبقاء الاعتراض) بانتظار اعتماد.
4) قص الصمت v5 يُنسَّق مع الباقي: أي تداخل مع محاولة مُبقاة أو
   همس أو ضحك/بكاء أو تداخل صوتين يُقلَّم منه، وإن لم يبقَ
   >= 0.3ث يُخفَّض لمراجعة. تداخله مع محاولة مقترح قصها يجعله
   معلّقًا على اعتماد قصها (depends_on_retake_approval).
5) المحاذاة اختيارية صراحة فقط: align_script/script_text
   افتراضيًا None فلا محاذاة ولا فرض افتراضي في --align-script.
   كلمات داخل محاولة مقترح قصها تُعلَّم ولا تُحذف، وثقة كلمات
   التداخل/غير الكلامي تُقصّ عند 0.5.
6) ديناميكية الضحك/البكاء/الهمس/الصراخ اقتراح مستوى فقط،
   وتداخلها مع علم تداخل صوتين يضيف تحذيرًا لا يغيّر الكسب.

ضمانات صلبة في كل ناتج: status=بانتظار اعتماد،
auto_delete=False، auto_apply=False، needs_human_approval=True،
لا B-roll، لا حذف آلي، لا نشر. أي True شاذ من وحدة فرعية
يُصفَّر دفاعيًا ويُسجَّل في coordination_log.
لا يعدّل هذا الملف برنامج.py ولا ملفات v4/v5؛ الدمج في
برنامج.py قرار المنسق لاحقًا.

واجهة:
  unified_proposals(sentences=None, samples=None,
                    script_text=None, align_script=None, sr=16000)
  pair_decision_unified(text_a, text_b)
  evaluate_unified_plan(plan_name, seed)  # قياس على خام v5 الموسوم
CLI: اختبار | محاولات <json> |
     تحليل <wav> [--align-script <ملف-نص>]   # صريح فقط
حدود: كل القياسات على مركّب/مؤلف لا راوٍ بشري موسوم؛ v4 معجمي،
عتبة 1.0ث سياسة تنسيق تحتاج تحققًا بشريًا، محاذاة بلا فونيم.
لا سماع/مشاهدة بشرية ولا فحص هاتف؛ غير جاهز لاعتماد نشر.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATUS = "بانتظار اعتماد"
FAST_CORRECTION_GAP_S = 1.0
__all__ = ["unified_proposals", "pair_decision_unified",
           "evaluate_unified_plan", "STATUS",
           "FAST_CORRECTION_GAP_S"]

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


def _v4():
    return _load("unified_fp_fn_v4", "إصلاح-fp-fn.py")


def _v5():
    return _load("unified_wider_v5", "تدريب-ديناميكية-أوسع.py")


# ---------------------------------------------------------------- أدوات
def _clean_sentences(sentences):
    """نفس تنظيف القائم (نص صالح ونهاية>بداية>=0 وفرز بالبداية)
    حتى تتطابق فهارس v4 وv5 على القائمة نفسها."""
    out = []
    for s in sentences or []:
        if not isinstance(s, dict):
            continue
        text = str(s.get("text", "")).strip()
        if not text and s.get("words"):
            text = " ".join(str(w.get("word", ""))
                            for w in s["words"])
        try:
            start, end = float(s["start"]), float(s["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if text and end > start >= 0:
            out.append({"start": start, "end": end, "text": text})
    return sorted(out, key=lambda s: s["start"])


def _sanitize(obj, log, path="ناتج"):
    """تصفير دفاعي لأي حذف/تطبيق آلي شاذ من وحدة فرعية."""
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k in ("auto_delete", "auto_apply") and v:
                obj[k] = False
                log.append({"event": "sanitized_auto_flag",
                            "path": path, "field": k})
            else:
                _sanitize(v, log, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _sanitize(v, log, f"{path}[{i}]")
    return obj


def _stamp(item, category, sources):
    item = dict(item)
    item["category"] = category
    item["status"] = STATUS
    item["auto_delete"] = False
    item["auto_apply"] = False
    item["needs_human_approval"] = True
    item["sources"] = sorted(set(sources))
    return item


def _overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


# ---------------------------------------------------------------- زوج
def pair_decision_unified(text_a, text_b):
    """قرار زوج بلا سياق توقيت: اقتراح القص من v4 فقط، وتصحيح
    v5 الشكلي تلميح مراجعة لا يتجاوز امتناع v4 وحده."""
    sim = _v4().pair_similarity_v4(text_a, text_b)
    corr = _v5()._correction_between_v5(text_a, text_b)
    propose = sim["decision"] == "اقتراح-قص" and not sim["abstain"]
    return {
        "score": sim["score"], "decision": sim["decision"],
        "propose_cut": bool(propose), "abstain": bool(sim["abstain"]),
        "slot_risks": sim["slot_risks"], "polarity": sim["polarity"],
        "correction_hint": corr,
        "correction_hint_note": (
            "تصحيح شكلي محتمل؛ لا اقتراح من الزوج وحده، يحتاج "
            "سياق تسلسل (اعتراض/فجوة) وحسمًا بشريًا"
            if corr and not propose else None),
        "status": STATUS, "auto_delete": False,
        "auto_apply": False, "needs_human_approval": True}


# ------------------------------------------------------- دمج المحاولات
def _merge_retakes(det4, det5, log):
    """دمج اقتراحات/أعلام v4 وv5 بقواعد التنسيق المعلنة أعلاه."""
    proposals = {}          # first_index -> اقتراح (أو مفتاح within)
    order = []

    def put(key, item):
        if key not in proposals:
            order.append(key)
        proposals[key] = item

    abstain_pairs = {}
    for f in det4.get("review_flags", []):
        if "امتناع" in str(f.get("type", "")):
            abstain_pairs[(f.get("first_index"),
                           f.get("second_index"))] = f
    corr_flags5 = {}
    for f in det5.get("review_flags", []):
        if f.get("type") == "correction_review":
            corr_flags5[(f.get("first_index"),
                         f.get("second_index"))] = f
    proposed5_first = {p.get("first_index")
                       for p in det5.get("proposals", [])
                       if p.get("action") == "propose_cut"}

    for p in det4.get("proposals", []):
        if p.get("action") != "propose_cut":
            continue
        first = p.get("first_index")
        key = (("within", first, (p.get("cut") or {}).get("start"))
               if first == p.get("second_index") else first)
        put(key, _stamp(p, "retake", ["v4-fp-fn"]))

    downgraded = []
    for p in det5.get("proposals", []):
        if p.get("action") != "propose_cut":
            continue
        first, second = p.get("first_index"), p.get("second_index")
        item = _stamp(p, "retake", ["v5-dynamics"])
        if first in proposals and isinstance(first, int):
            base = proposals[first]
            base["sources"] = sorted(set(base["sources"]
                                         + ["v5-dynamics"]))
            if p.get("correction_flag"):
                base["correction_flag"] = p["correction_flag"]
            inter = p.get("interjection") or \
                (p.get("correction_flag") or {}).get("interjection")
            if inter:
                base["interjection"] = inter
            if isinstance(second, int) and isinstance(
                    base.get("second_index"), int):
                base["second_index"] = max(base["second_index"],
                                           second)
            conf = min(float(base.get("confidence", 0.8)),
                       float(p.get("confidence", 0.8)))
            if base.get("correction_flag"):
                conf = min(conf, 0.82)
            base["confidence"] = round(conf, 3)
            if "تصحيح" in str(p.get("type", "")) and \
                    "تصحيح" not in str(base.get("type", "")):
                base["type"] = f"{base.get('type')} + {p['type']}"
            base["reason"] = (str(base.get("reason", "")) + "؛ " +
                              str(p.get("reason", ""))).strip("؛ ")
            log.append({"event": "duplicate_retake_merged",
                        "first_index": first,
                        "sources": base["sources"]})
            continue
        # اقتراح v5 وحده: فحص تعارض/تأخر قبل قبوله اقتراحًا
        gap = float(p.get("gap_seconds", 0.0) or 0.0)
        abstain = abstain_pairs.get((first, second))
        inter = p.get("interjection") or \
            (p.get("correction_flag") or {}).get("interjection")
        if inter:
            item["interjection"] = inter
        corr = (p.get("correction_flag") or {}).get(
            "correction") or {}
        slot_risks = ((abstain or {}).get("similarity") or {}).get(
            "slot_risks") or []
        known_category_slot = bool(slot_risks) and not all(
            "مجهول" in r for r in slot_risks)
        if abstain and p.get("correction_flag") and not inter and (
                known_category_slot
                or int(corr.get("frame_tokens", 0)) < 4):
            downgraded.append((item, "استبدال خانة معلومة الفئة/"
                               "إطار قصير يعارضه امتناع v4 بلا "
                               "اعتراض صريح: مراجعة لا قص"))
            log.append({"event": "known_slot_correction_downgraded",
                        "first_index": first,
                        "slot_risks": slot_risks,
                        "frame_tokens": corr.get("frame_tokens")})
            continue
        if p.get("correction_flag") and not inter \
                and gap > FAST_CORRECTION_GAP_S:
            downgraded.append((item, "تصحيح شكلي متأخر بلا اعتراض "
                               f"(فجوة {gap:.2f}ث > "
                               f"{FAST_CORRECTION_GAP_S}ث): مراجعة "
                               "لا اقتراح قص، قد يكون تقدّمًا سرديًا"))
            log.append({"event": "slow_correction_downgraded",
                        "first_index": first, "gap_seconds": gap})
            continue
        if abstain and not p.get("correction_flag"):
            downgraded.append((item, "امتناع v4 (خانة/قطبية) يعارض "
                               "اقتراح v5 العادي: مراجعة"))
            log.append({"event": "v5_proposal_vs_v4_abstain",
                        "first_index": first})
            continue
        if abstain and p.get("correction_flag"):
            item["v4_abstain_caution"] = {
                "type": abstain.get("type"),
                "reason": abstain.get("reason"),
                "similarity_decision": (abstain.get("similarity")
                                        or {}).get("decision")}
            item["confidence"] = round(min(
                float(item.get("confidence", 0.78)), 0.78), 3)
            item["reason"] = (str(item.get("reason", "")) +
                              "؛ تحذير: v4 ممتنع لاستبدال خانة، "
                              "فالحسم البشري أنه تصحيح لا تقدّم "
                              "سردي شرط قبل أي قص")
            log.append({"event": "correction_over_abstain_pending",
                        "first_index": first, "gap_seconds": gap,
                        "interjection": bool(p.get("interjection"))})
        put(first, item)

    # اقتراح v4 وحده يعارضه علم اسم-شيء من v5 بلا اقتراح v5
    for key in list(order):
        item = proposals.get(key)
        if not item or item["sources"] != ["v4-fp-fn"]:
            continue
        first = item.get("first_index")
        if first in proposed5_first:
            continue
        for (fi, _si), f in corr_flags5.items():
            if fi == first and (f.get("correction") or {}).get(
                    "kind") == "frame_noun":
                downgraded.append((item, "علم v5 اسم-شيء يعارض "
                                   "اقتراح v4: مراجعة لا قص"))
                log.append({"event": "v4_proposal_vs_frame_noun",
                            "first_index": first})
                del proposals[key]
                order.remove(key)
                break

    # أعلام مراجعة: دمج المكرر، وإسقاط ما التحق باقتراح
    flags, seen = [], {}
    merged_flag_pairs = {(p.get("first_index"),
                          p.get("second_index"))
                         for p in proposals.values()
                         if p.get("correction_flag")}
    raw_flags = ([(f, "v4-fp-fn")
                  for f in det4.get("review_flags", [])] +
                 [(f, "v5-dynamics")
                  for f in det5.get("review_flags", [])])
    for f, src in raw_flags:
        pair = (f.get("first_index"), f.get("second_index"))
        if f.get("type") == "correction_review" and \
                pair in merged_flag_pairs:
            log.append({"event": "correction_flag_attached",
                        "first_index": pair[0]})
            continue
        if pair in abstain_pairs and src == "v4-fp-fn" and any(
                p.get("first_index") == pair[0]
                and p.get("v4_abstain_caution")
                for p in proposals.values()):
            continue  # التحق كتحذير بالاقتراح، لا عبء مكرر
        key = (pair, f.get("type"))
        if key in seen:
            seen[key]["sources"] = sorted(
                set(seen[key]["sources"] + [src]))
            continue
        item = _stamp(f, "review", [src])
        item.pop("cut", None)
        item["action"] = "propose_review"
        seen[key] = item
        flags.append(item)

    for item, why in downgraded:
        item = dict(item)
        item.pop("cut", None)
        item["category"] = "review"
        item["action"] = "propose_review"
        item["downgrade_reason"] = why
        item["status"] = STATUS
        flags.append(item)

    # قرار الاعتراض مستقل عن قص المحاولة الأولى
    for p in list(proposals.values()):
        inter = p.get("interjection")
        if inter:
            flags.append(_stamp({
                "type": "interjection_decision",
                "first_index": inter.get("index"),
                "start": inter.get("start"),
                "end": inter.get("end"),
                "text": inter.get("text"),
                "action": "propose_review",
                "note": "اعتراض قصير بين محاولتين: قرار قص/إبقاء "
                        "مستقل باعتماد بشري، لا يُقصّ ضمنيًا"},
                "review", p["sources"]))

    retakes = [proposals[k] for k in order if k in proposals]
    retakes.sort(key=lambda p: (p.get("cut") or {}).get(
        "start", (p.get("first") or {}).get("start", 0.0)))
    return retakes, flags


# --------------------------------------------------------- تنسيق الصمت
def _coordinate_silence(silence, protected, cut_spans, log):
    """تقليم قص الصمت عن المحمي، وتعليقه على اعتماد قص محاولة."""
    out = []
    for span in silence:
        item = _stamp(span, "silence", ["v5-dynamics"])
        cut = item.get("proposed_cut") or {}
        a, b = cut.get("start"), cut.get("end")
        if a is not None and b is not None and b > a:
            segments = [(a, b)]
            hit = []
            for prot in protected:
                if _overlap(a, b, prot["start"], prot["end"]) > 0:
                    hit.append(prot.get("kind", "protected"))
                    nxt = []
                    for s0, s1 in segments:
                        if prot["end"] <= s0 or prot["start"] >= s1:
                            nxt.append((s0, s1))
                            continue
                        if prot["start"] > s0:
                            nxt.append((s0, prot["start"]))
                        if prot["end"] < s1:
                            nxt.append((prot["end"], s1))
                    segments = nxt
            if hit:
                segments = [(s0, s1) for s0, s1 in segments
                            if s1 - s0 >= 0.3]
                if segments:
                    s0, s1 = max(segments, key=lambda z: z[1] - z[0])
                    item["proposed_cut_original"] = dict(cut)
                    item["proposed_cut"] = {
                        "start": round(s0, 3), "end": round(s1, 3)}
                    item["trimmed_for_protected"] = sorted(set(hit))
                    log.append({"event": "silence_trimmed",
                                "protected": sorted(set(hit)),
                                "from": [a, b],
                                "to": [round(s0, 3), round(s1, 3)]})
                else:
                    item["proposed_cut_original"] = dict(cut)
                    item["proposed_cut"] = None
                    item["action"] = "propose_review"
                    item["category"] = "review"
                    item["downgrade_reason"] = (
                        "قص الصمت يتداخل كليًا تقريبًا مع محمي "
                        f"({', '.join(sorted(set(hit)))})")
                    log.append({"event": "silence_downgraded",
                                "protected": sorted(set(hit))})
            if item.get("proposed_cut"):
                c = item["proposed_cut"]
                if any(_overlap(c["start"], c["end"],
                                s["start"], s["end"]) > 0
                       for s in cut_spans):
                    item["depends_on_retake_approval"] = True
                    item["note"] = (str(item.get("note", "")) +
                                    "؛ يتداخل محاولة مقترح قصها: "
                                    "لا يُنفَّذ إلا بعد اعتماد قصها")
                    log.append({"event": "silence_depends_on_retake",
                                "span": [c["start"], c["end"]]})
        if item.get("bursts_inside"):
            item["caution"] = ("دفقات/أعلام داخل الوقفة: سماع "
                               "بشري قبل اعتماد القص")
        out.append(item)
    return out


# ------------------------------------------------------------- المسار
def unified_proposals(sentences=None, samples=None,
                      script_text=None, align_script=None,
                      sr=16000, min_silence=0.9):
    """مسار واحد: محاولات/تصحيح + صمت + محاذاة (صريحة فقط) +
    تعليم ضحك/بكاء/تداخل + ديناميكية، كلها بانتظار اعتماد."""
    log = []
    v4, v5 = _v4(), _v5()
    # المحاذاة لا تُفرض افتراضيًا: نص صريح فقط
    script = align_script if align_script is not None \
        else script_text
    alignment_requested = script is not None and \
        str(script).strip() != ""
    if isinstance(samples, (str, os.PathLike)):
        samples = v5._read_wav(str(samples))
        sr = v5.SR
    has_audio = samples is not None and len(samples) > 0

    islands, bursts, vad_flags, silence_raw = [], [], [], []
    alignment = None
    sents = _clean_sentences(sentences)
    sentences_source = "input" if sents else None

    if has_audio:
        silence_raw, smeta = v5.propose_silence_cuts_v5(
            samples, sr, min_silence=min_silence)
        islands = smeta.get("islands_list", [])
        bursts = smeta.get("bursts_list", [])
        vad_flags = smeta.get("review_flags", [])
        if alignment_requested:
            words, ameta = v5.align_wider(str(script), samples, sr)
            islands = ameta.get("islands", islands)
            bursts = ameta.get("bursts", bursts)
            vad_meta = ameta.get("vad", {})
            vad_flags = vad_meta.get("review_flags", vad_flags)
            alignment = {"words": words,
                         "method": ameta.get("method"),
                         "per_sentence": ameta.get("per_sentence"),
                         "note": ameta.get("note"),
                         "requested_explicitly": True,
                         "status": STATUS,
                         "auto_delete": False, "auto_apply": False,
                         "needs_human_approval": True}
            if not sents:
                lines = [ln.strip() for ln in
                         str(script).splitlines() if ln.strip()]
                win = {r["sent"]: r["window"] for r in
                       ameta.get("per_sentence", [])}
                sents = _clean_sentences([
                    {"start": win[i][0], "end": win[i][1],
                     "text": lines[i]}
                    for i in sorted(win) if i < len(lines)])
                sentences_source = "derived_from_alignment" \
                    if sents else None
                if sents:
                    log.append({"event": "sentences_derived",
                                "count": len(sents),
                                "note": "نوافذ محاذاة تقريبية؛ "
                                        "فهارس المحاولات عليها"})
    elif alignment_requested:
        log.append({"event": "alignment_skipped_no_audio"})

    # محاولات + تصحيح
    retakes, review_flags = [], []
    if sents:
        det4 = v4.detect_retakes_v4(sents)
        det5 = v5.detect_corrections_v5(sents)
        retakes, review_flags = _merge_retakes(det4, det5, log)
    else:
        log.append({"event": "retakes_skipped_no_sentences"})

    # تعليم غير كلامي/تداخل من v5 كأعلام مراجعة موحدة
    nonverbal_flags = []
    for f in vad_flags:
        item = _stamp(f, "nonverbal", ["v5-dynamics"])
        item["action"] = "propose_review"
        nonverbal_flags.append(item)
    for b in bursts:
        item = _stamp(b, "review", ["v5-dynamics"])
        item["action"] = "propose_review"
        nonverbal_flags.append(item)

    # صمت منسّق مع المحمي والمقصوص المقترح
    protected = []
    for isl in islands:
        if isl.get("kind") in ("whisper", "laugh", "cry",
                               "music_like"):
            protected.append({"start": isl["start"],
                              "end": isl["end"],
                              "kind": isl["kind"]})
    for f in nonverbal_flags:
        if f.get("type") in ("overlap_review",
                             "nonverbal_review"):
            protected.append({"start": f["start"], "end": f["end"],
                              "kind": f.get("kind")
                              or f["type"]})
    for p in retakes:
        second = p.get("second") or {}
        if second.get("start") is not None:
            protected.append({"start": second["start"],
                              "end": second["end"],
                              "kind": "kept_attempt"})
    cut_spans = [p["cut"] for p in retakes if p.get("cut")]
    silence = _coordinate_silence(silence_raw, protected,
                                  cut_spans, log) \
        if has_audio else []

    # ديناميكية + تحذير تداخل
    dynamics = {"proposals": [], "range_before_db": None,
                "range_after_db": None}
    if has_audio and islands:
        dynamics = v5.dynamics_proposals_v5(samples, islands, sr)
        overlap_spans = [f for f in nonverbal_flags
                         if f.get("type") == "overlap_review"]
        stamped = []
        for p in dynamics.get("proposals", []):
            item = _stamp(p, "dynamics", ["v5-dynamics"])
            if item.get("start") is not None and any(
                    _overlap(item["start"], item["end"],
                             o["start"], o["end"]) > 0
                    for o in overlap_spans):
                item["caution"] = ("يتداخل علم تداخل صوتين: "
                                   "مراجعة سماعية قبل اعتماد الكسب")
                log.append({"event": "dynamics_overlap_caution",
                            "kind": item.get("kind")})
            stamped.append(item)
        dynamics = {**dynamics, "proposals": stamped}

    # تعليم كلمات المحاذاة بلا حذف
    if alignment:
        cut_first = {p.get("first_index") for p in retakes
                     if p.get("first_index")
                     != p.get("second_index")}
        risky = [f for f in nonverbal_flags
                 if f.get("type") in ("overlap_review",
                                      "nonverbal_review")]
        for w in alignment["words"]:
            if w.get("sent") in cut_first:
                w["proposal_status"] = (
                    "داخل محاولة مقترح قصها — بانتظار اعتماد، "
                    "لا تُحذف آليًا")
            if any(_overlap(w["start"], w["end"],
                            f["start"], f["end"]) > 0
                   for f in risky):
                w["confidence"] = min(
                    float(w.get("confidence", 0.8)), 0.5)
                w["confidence_note"] = (
                    "تداخل/غير كلامي محتمل: ثقة محاذاة أقل")

    all_flags = review_flags + nonverbal_flags
    proposals = (retakes +
                 [s for s in silence
                  if s.get("action") == "propose_cut"] +
                 dynamics["proposals"])
    result = {
        "status": STATUS,
        "auto_delete": False, "auto_apply": False,
        "needs_human_approval": True,
        "b_roll_proposed": False,
        "align_script_forced_default": False,
        "alignment_requested_explicitly": bool(
            alignment_requested and has_audio),
        "sentences_source": sentences_source,
        "sentences": sents,
        "proposals": proposals,
        "retake_proposals": retakes,
        "silence_proposals": silence,
        "dynamics_proposals": dynamics["proposals"],
        "dynamics_range": {
            "before_db": dynamics.get("range_before_db"),
            "after_simulated_db": dynamics.get("range_after_db")},
        "review_flags": all_flags,
        "islands": islands,
        "alignment": alignment,
        "coordination_log": log,
        "summary": {
            "retake_proposals": len(retakes),
            "correction_proposals": sum(
                1 for p in retakes if p.get("correction_flag")),
            "silence_proposals": sum(
                1 for s in silence
                if s.get("action") == "propose_cut"),
            "dynamics_proposals": len(dynamics["proposals"]),
            "review_flags": len(all_flags),
            "nonverbal_or_overlap_flags": sum(
                1 for f in nonverbal_flags
                if f.get("type") in ("nonverbal_review",
                                     "overlap_review")),
            "islands": len(islands),
            "aligned_words": len(alignment["words"])
            if alignment else 0,
            "coordination_events": len(log)},
        "note": "اقتراحات فقط بانتظار اعتماد بشري صريح؛ "
                "auto_delete=False دائمًا، لا B-roll، "
                "لا محاذاة بلا نص صريح"}
    return _sanitize(result, log)


def evaluate_unified_plan(plan_name="heldout", seed=None):
    """قياس المسار الموحد على خام v5 الموسوم (بذرة قابلة للجديد)
    بنفس مقاييس v5 للمقارنة المباشرة وعدم التراجع."""
    v5 = _v5()
    data = v5.build_wider(plan_name, seed)
    utts, ref, raw = (data["utterances"], data["words_ref"],
                      data["raw"])
    sents = [{"start": u["start"], "end": u["end"],
              "text": u["text"]} for u in utts]
    script = "\n".join(u["text"] for u in utts)
    uni = unified_proposals(sentences=sents, samples=raw,
                            align_script=script)
    whisper = next(u for u in utts if u["kind"] == "whisper")
    expected = {u["index"] for u in utts if u["kind"] in
                ("name_first", "num_first", "date_first")}
    proposed = {p["first_index"] for p in uni["retake_proposals"]
                if p.get("first_index") != p.get("second_index")}
    eaten = round(sum(
        _overlap(s["proposed_cut"]["start"],
                 s["proposed_cut"]["end"], u["start"], u["end"])
        for s in uni["silence_proposals"] if s.get("proposed_cut")
        for u in utts), 3)
    real = v5._realistic()
    words = uni["alignment"]["words"] if uni["alignment"] else []
    ev = {e["type"]: e for e in data["events"]}
    flags = uni["islands"] + uni["review_flags"]
    nonverbal = {}
    for kind in ("laugh", "cry", "overlap_voice"):
        e = ev[kind]
        nonverbal[kind] = v5._event_flagged(
            flags, e, kinds=(kind, "nonverbal_review",
                             "overlap_review"))
    firsts = [p.get("first_index")
              for p in uni["retake_proposals"]
              if p.get("first_index") != p.get("second_index")]
    return {
        "plan": plan_name, "seed": data["seed"],
        "duration_s": round(data["duration"], 2),
        "whisper_coverage": v5._coverage(
            uni["islands"], whisper["start"], whisper["end"]),
        "false_island_s": v5._false_island_seconds(
            uni["islands"], utts, data["events"]),
        "silence_proposals": uni["summary"]["silence_proposals"],
        "silence_speech_eaten_s": eaten,
        "alignment": real.timing_metrics(words, ref),
        "retakes": {"expected": sorted(expected),
                    "proposed": sorted(proposed),
                    "tp": len(expected & proposed),
                    "fp": len(proposed - expected),
                    "fn": len(expected - proposed)},
        "duplicate_retake_firsts": len(firsts) - len(set(firsts)),
        "nonverbal_flagged": nonverbal,
        "summary": uni["summary"],
        "coordination_log": uni["coordination_log"],
        "auto_delete_any": any(
            p.get("auto_delete") for p in uni["proposals"]),
        "auto_apply_any": any(
            p.get("auto_apply") for p in uni["proposals"]),
        "all_pending": all(
            p.get("status") == STATUS for p in uni["proposals"]),
        "_unified": uni, "_data": data}


def _self_test():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:240]})

    pair = pair_decision_unified(
        "حطيت المفتاح فوق الطاولة ورجعت",
        "حطيت المحفظة فوق الطاولة ورجعت")
    chk("زوج استبدال شيء: امتناع بلا اقتراح",
        pair["abstain"] and not pair["propose_cut"], pair)
    uni = unified_proposals(sentences=[
        {"start": 0.0, "end": 2.0,
         "text": "ناديت فهد عند بوابة المزرعة مرتين"},
        {"start": 2.6, "end": 4.6,
         "text": "ناديت سلمان عند بوابة المزرعة مرتين"}])
    chk("تصحيح اسم سريع: اقتراح واحد بتحذير v4 وبانتظار اعتماد",
        len(uni["retake_proposals"]) == 1
        and uni["retake_proposals"][0].get("v4_abstain_caution")
        and uni["retake_proposals"][0]["status"] == STATUS
        and not uni["auto_delete"], uni["summary"])
    chk("بلا صوت/نص صريح: لا محاذاة مفروضة",
        uni["alignment"] is None
        and not uni["align_script_forced_default"]
        and not uni["b_roll_proposed"])
    ok = sum(c["pass"] for c in checks)
    return {"checks": checks, "passed": ok, "total": len(checks),
            "ok": ok == len(checks), "auto_delete": False}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "test"):
        res = _self_test()
        for c in res["checks"]:
            print(("✓" if c["pass"] else "✗"), c["name"],
                  ("— " + c["detail"]) if c["detail"] else "")
        print(f"\n{res['passed']}/{res['total']} ناجح")
        return 0 if res["ok"] else 1
    if argv[0] in ("محاولات", "retakes") and len(argv) > 1:
        with open(argv[1], encoding="utf-8") as fh:
            data = json.load(fh)
        sents = data.get("sentences", data) \
            if isinstance(data, dict) else data
        print(json.dumps(unified_proposals(sentences=sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("تحليل", "analyze") and len(argv) > 1:
        script = None
        if "--align-script" in argv:
            i = argv.index("--align-script")
            if i + 1 >= len(argv):
                print("استخدام: تحليل <wav> "
                      "[--align-script <ملف-نص>]")
                return 2
            with open(argv[i + 1], encoding="utf-8") as fh:
                script = fh.read()
        # بلا --align-script صريح: لا محاذاة إطلاقًا
        print(json.dumps(
            unified_proposals(samples=argv[1],
                              align_script=script),
            ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <json> | "
          "تحليل <wav> [--align-script <ملف-نص>]")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
