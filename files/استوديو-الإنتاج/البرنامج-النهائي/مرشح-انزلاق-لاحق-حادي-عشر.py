#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق حادٍ عشر — قصير مشتبه الوسم عند حافة
بلا جار بعدي يُسقط بغض النظر عن بعد الخانة.

الصامتة في بوابة العاشر المحتجزة (17/21، صامتة 1، أقصى
1.646ث): سطر أخير محجوب بلا مرساة حقيقية، ودفعة زائفة
قصيرة (نسبة مدة 0.477×الأقران، وسم منقذة/حدث لا زائدة)
وُضعت من الأساس نفسه عند آخر سطر بلا جار بعدي يحصر
موضعها، وبعدها عن الخانة المستقرأة من بقية الموضوع
0.775ث أكبر من تسامح 0.40ث فلم يمسها حارس العاشر الذي
يشترط محاذاة الخانة. لكن البعد الكبير عن الخانة ليس
براءة هنا: مرساة قصيرة مشتبهة الوسم في آخر الموضوع
دليلها أحادي الجانب أصلًا (لا جار بعدي)، فإن حاذت
الخانة فهي آلية استكمال حدّي (يحرسها العاشر)، وإن بعدت
عنها فالبعد نفسه دليل انحراف عن شبكة بقية السطور.
في الحالتين لا يوجد ما يثبت أنها السطر الأخير لا دفعة
زائفة قبله، وموضع صامت خاطئ أخطر من مراجعة معلنة.

مبادئ عامة (لا حفظ حالة ولا بذرة ولا ضبط على محتجزة):
1) حارس حافة بعدية قصير مشتبه: فوق العاشر، سطر موضوع
   له جار قبلي ولا جار بعدي (آخر الموضوع) ومرساته قصيرة
   (<0.65×وسيط أقرانه النواة، عتبة الشظية القائمة) وتحمل
   وسم اشتباه (زائدة أو منقذة أو حدث): يُسقط وحده إلى
   unplaced_review بغض النظر عن بعد بدايتها عن الخانة
   المستقرأة من بقية الموضوع (يُبلَّغ البعد دليلًا ولا
   يُشترط حد له، وغياب تنبؤ خانة لا يمنع)، إن بقي
   >=40% و>=3 سطور، كحراس السابع/التاسع/العاشر.
2) ما لا يُمس بهذا الحارس: قصير حافة بلا أي وسم اشتباه
   وبعيد عن الخانة (قد يكون شظية حقيقية من سطر أخير
   خافت؛ العاشر يمسه فقط إن حاذى خانة مستقرأة)، وكاملة
   المدة ولو مشتبهة الوسم، وقصير مشتبه محصور بين جارين
   (خانته استيفاء)، وقصير مشتبه عند أول الموضوع بلا جار
   قبلي وبعيد عن الخانة (هذا الحارس للذيل بلا جار بعدي
   كما وُثّق خيطه؛ العاشر يحرس محاذاته)، ونواة ناقصة.
   بلا إسقاط يبقى ناتج العاشر حرفيًا، ونقاط تدقيقه
   تُبلَّغ كما هي بلا إعفاء مع دليل الحارس في meta.
همس unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا B-roll ولا
نشر ولا مدفوع ولا ثري دي، ولا فرض افتراضي؛ إن نجحت
بوابته بتحسن محتجزة مثبت مقابل العاشر وصامتة صفر
فـ --opt-in صريح فقط بقرار المنسق، وإن فشلت يُوثَّق
ولا يُوصى به حتى --opt-in.
"""
import importlib.util
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

SHORT_MAX_FRAC = 0.65
GUARD_CAP = 4
MIN_CORE = 4
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40

_c10 = None


def _c10mod():
    global _c10
    if _c10 is None:
        spec = importlib.util.spec_from_file_location(
            "slip11_c10", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-عاشر.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip11_c10"] = m
        spec.loader.exec_module(m)
        _c10 = m
    return _c10


def _chain():
    c10 = _c10mod()
    c9 = c10._c9mod()
    c8 = c9._c8mod()
    c7 = c8._c7mod()
    c2 = c7._c6mod()._c5mod()._c4mod()._c3mod()._c2mod()
    return c10, c9, c8, c7, c2


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _suspect_tags(z, c7):
    return {
        "extra_suspect": bool(c7._extra_suspect(z)),
        "rescued_suspect": bool(z.get("rescued_suspect")),
        "event_suspect": bool(z.get("event_suspect")),
    }


def guard_edge_suspect_v11(pairs, pool, n_lines, dur):
    """إسقاط قصير مشتبه الوسم بلا جار بعدي (مبدأ 1).

    يرجع (pairs, dropped) حيث dropped قائمة dicts بدليل
    كل إسقاط شاملًا بعد الخانة المستقرأة إن توفر تنبؤها،
    بلا اشتراط أي حد للبعد. بلا مشتبه يرجع pairs كما هي.
    """
    _c10, _c9, c8, c7, _c2 = _chain()
    cur = sorted(pairs)
    dropped = []
    if len(cur) < MIN_CORE:
        return cur, dropped
    min_placed = max(MIN_PLACED,
                     math.ceil(MIN_PLACED_FRAC * n_lines))
    for _round in range(GUARD_CAP):
        acted = False
        for i, j in list(cur):
            others = [(k, m) for k, m in cur if k != i]
            if len(others) < MIN_CORE:
                continue
            has_before = any(k < i for k, _m in others)
            has_after = any(k > i for k, _m in others)
            if not has_before or has_after:
                continue
            z = pool[j]
            tags = _suspect_tags(z, c7)
            if not any(tags.values()):
                continue
            peer = c7._peer_median_dur(cur, pool, i)
            if peer <= 0 or _dur(z) >= SHORT_MAX_FRAC * peer:
                continue
            if len(cur) - 1 < min_placed:
                continue
            slot = c8.slot_prediction(i, others, pool,
                                      n_lines, dur)
            dist = None if slot is None else round(
                abs(float(z["start"]) - slot), 3)
            dropped.append({
                "line": i, "anchor": j,
                "side": "no_after",
                "dur_ratio": round(_dur(z) / peer, 3),
                "slot_dist_s": dist,
                **tags})
            cur = [(k, m) for k, m in cur if k != i]
            acted = True
            break
        if not acted:
            break
    return cur, dropped


def verify_slip_v11(pairs, pool, n_lines, dur,
                    samples=None, sr=SR, dur_expect=None,
                    dropped=None, v10_dropped=None):
    """تدقيق العاشر كما هو + دليل الحارس، بلا إعفاء نقاط."""
    audit = dict(_c10mod().verify_slip_v10(
        pairs, pool, n_lines, dur, samples, sr, dur_expect,
        dropped=v10_dropped))
    audit["edge_suspect_dropped"] = dropped or []
    if dropped:
        audit.setdefault("soft_notes", []).append(
            "حارس حافة بعدية أسقط %s إلى مراجعة: مرساة "
            "قصيرة مشتبهة الوسم بلا جار بعدي، دليل أحادي "
            "الجانب وبعد الخانة مبلغ لا مشروط، نقاط مبلغة "
            "كما هي ومراجعة بشرية"
            % [d["line"] for d in dropped])
    return audit


def align_slip_later11(lines, samples, sr=SR):
    c10, _c9, _c8, _c7, c2 = _chain()
    words, meta = c10.align_slip_later10(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later11"
    meta["method"] = ("slip_v10_plus_trailing_edge_short_"
                      "suspect_guard_any_slot_dist")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_v11_action"] = "prev10_rejected_unchanged"
        meta["slip_v11_dropped"] = []
        return words, meta
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    n = len(normal_idx)
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    pool = meta.get("anchors") or []
    pairs = [tuple(p) for p in (meta.get("chosen_pairs") or [])]
    if not pool or len(pairs) < MIN_CORE or n < 3:
        meta["slip_v11_action"] = "insufficient_core_unchanged"
        meta["slip_v11_dropped"] = []
        for w in words:
            w["source"] = "absolute_slip_later11"
        return words, meta
    cur, dropped = guard_edge_suspect_v11(pairs, pool, n, dur)
    if cur == sorted(pairs):
        meta["slip_v11_action"] = "unchanged_from_v10"
        meta["slip_v11_dropped"] = []
        for w in words:
            w["source"] = "absolute_slip_later11"
        return words, meta
    audit = verify_slip_v11(
        cur, pool, n, dur, x, sr, dropped=dropped,
        v10_dropped=meta.get("slip_v10_dropped"))
    action = str(meta.get("slip_action") or "v10") \
        + "+v11_edge_suspect_drop%s" % (
            [d["line"] for d in dropped],)
    words2, meta2 = c2._accept(
        meta, cur, pool, norm, normal_idx, action,
        meta.get("slip_trims") or [], audit)
    meta2 = dict(meta2)
    meta2["candidate"] = "absolute_slip_later11"
    meta2["method"] = meta["method"]
    meta2["whisper_detection_claim"] = False
    meta2["slip_v11_action"] = action
    meta2["slip_v11_dropped"] = dropped
    meta2["slip_v10_dropped"] = meta.get("slip_v10_dropped") or []
    meta2["slip_audit"] = audit
    for w in words2:
        w["source"] = "absolute_slip_later11"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta2["note"] = ("انزلاق v11 فوق v10: حارس حافة بعدية "
                     "قصير مشتبه أسقط %s إلى مراجعة؛ همس "
                     "unplaced بلا ادعاء كشف" % (dropped,))
    return words2, meta2


def select_vad_slip_later11(samples, sr=SR):
    sel = dict(_c10mod().select_vad_slip_later10(samples, sr))
    sel["candidate"] = "absolute_slip_later11"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later11(samples, sr=SR, sel=None):
    spans, meta = _c10mod().propose_silence_cuts_slip_later10(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later11"
    meta["whisper_detection_claim"] = False
    meta["auto_delete"] = False
    meta["auto_apply"] = False
    meta["needs_human_approval"] = True
    meta["proposals_only"] = True
    for sp in spans:
        sp["auto_delete"] = False
        sp["auto_apply"] = False
        sp["needs_human_approval"] = True
    return spans, meta


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("اختبار", "test"):
        spans, sel = propose_silence_cuts_slip_later11(
            np.zeros(48000), SR)
        checks = {"no_speech_no_cuts": spans == [],
                  "whisper_claim_false":
                      sel["whisper_detection_claim"] is False,
                  "proposals_only": sel["auto_delete"] is False
                  and sel["auto_apply"] is False}
        print(json.dumps({"checks": checks,
                          "passed": sum(checks.values()),
                          "total": len(checks)},
                         ensure_ascii=False))
        return 0 if all(checks.values()) else 1
    print("استعمال: اختبار", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
