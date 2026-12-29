#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق عاشر — حارس استكمال حدّي قصير عند حافة.

الصامتة في بوابة التاسع المحتجزة (17/21، صامتة 1، أقصى
1.763ث): سطر أخير محجوب -20dB بلا مرساة في المسبح أصلًا،
ودفعة زائفة قصيرة (نسبة مدة 0.53×الأقران، وسم زائدة) قبل
موضعه الحقيقي بـ1.76ث قبلها استكمال خانة السابع لأنها حاذت
خانة مستقرأة عند حافة التايملاين. تفكيك التاسع لا يمسها
لأنها ليست مدمجة طويلة ولا مكوّنات داخلها، وتدقيق الشبكة
نقاطه 0 لأن الاستقراء نفسه بُني ليحاذيها: لا جار بعدي
يحصر الموضع من الطرف الآخر، فمحاذاة الخانة المستقرأة دليل
أحادي الجانب أضعف بكثير من استيفاء بين جارين.

مبادئ عامة (لا حفظ حالة ولا بذرة ولا ضبط على محتجزة):
1) حارس حافة قصير: سطر موضوع بلا جار موضوع على أحد
   الطرفين (قبل أو بعد) ومرساته قصيرة (<0.65×وسيط أقرانه
   النواة، عتبة الشظية/الحدّية القائمة في السابع/الثامن/
   التاسع) وبدايتها ضمن 0.40ث (تسامح خانة الحدّية القائم)
   من خانة مستقرأة من بقية الموضوع وحده: الدليل أحادي
   الجانب والمرساة أضعف صنف، فيُسقط السطر وحده إلى
   unplaced_review إن بقي >=40% و>=3 سطور، كحراس السابع/
   التاسع: مراجعة معلنة خير من موضع صامت خاطئ. الوسم
   زائدة/منقذة/حدث يُبلَّغ في الدليل ولا يُشترط: دفعة
   زائفة بنفس طبقة الصوت قد لا تُوسم زائدة أصلًا.
2) ما لا يُمس: مرساة كاملة المدة عند الحافة (ليست قصيرة)،
   وقصيرة محصورة بين جارين موضوعين (خانتها استيفاء لا
   استقراء)، وقصيرة حافة بعيدة عن الخانة المستقرأة
   (>0.40ث، ليست آلية استكمال خانة ولحراس الانحراف
   القائمة شأنها)، ونواة ناقصة. بلا إسقاط يبقى ناتج
   التاسع حرفيًا، ونقاط تدقيق التاسع تُبلَّغ كما هي بلا
   إعفاء ولا تجميل مع دليل الحارس في meta.
همس unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا B-roll ولا
نشر ولا مدفوع ولا ثري دي، ولا فرض افتراضي؛ إن نجحت بوابته
بتحسن محتجزة مثبت مقابل التاسع وصامتة صفر فـ --opt-in صريح
فقط بقرار المنسق، وإن فشلت يُوثَّق ولا يُوصى به.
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
EDGE_SLOT_TOL_S = 0.40
GUARD_CAP = 4
MIN_CORE = 4
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40

_c9 = None


def _c9mod():
    global _c9
    if _c9 is None:
        spec = importlib.util.spec_from_file_location(
            "slip10_c9", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-تاسع.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip10_c9"] = m
        spec.loader.exec_module(m)
        _c9 = m
    return _c9


def _dur(z):
    return float(z["end"]) - float(z["start"])


def guard_edge_short_v10(pairs, pool, n_lines, dur):
    """إسقاط قصير حافة محاذٍ لخانة مستقرأة (مبدأ 1).

    يرجع (pairs, dropped) حيث dropped قائمة dicts بدليل
    كل إسقاط. بلا مشتبه يرجع pairs كما هي.
    """
    c9 = _c9mod()
    c8 = c9._c8mod()
    c7 = c8._c7mod()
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
            if has_before and has_after:
                continue
            peer = c7._peer_median_dur(cur, pool, i)
            if peer <= 0 or _dur(pool[j]) >= SHORT_MAX_FRAC * peer:
                continue
            slot = c8.slot_prediction(i, others, pool,
                                      n_lines, dur)
            if slot is None:
                continue
            dist = abs(float(pool[j]["start"]) - slot)
            if dist > EDGE_SLOT_TOL_S:
                continue
            if len(cur) - 1 < min_placed:
                continue
            z = pool[j]
            dropped.append({
                "line": i, "anchor": j,
                "side": "no_after" if has_before else "no_before",
                "dur_ratio": round(_dur(z) / peer, 3),
                "slot_dist_s": round(dist, 3),
                "extra_suspect": bool(c7._extra_suspect(z)),
                "rescued_suspect": bool(z.get("rescued_suspect")),
                "event_suspect": bool(z.get("event_suspect"))})
            cur = [(k, m) for k, m in cur if k != i]
            acted = True
            break
        if not acted:
            break
    return cur, dropped


def verify_slip_v10(pairs, pool, n_lines, dur,
                    samples=None, sr=SR, dur_expect=None,
                    dropped=None):
    """تدقيق التاسع كما هو + دليل الحارس، بلا إعفاء نقاط."""
    audit = dict(_c9mod().verify_slip_v9(
        pairs, pool, n_lines, dur, samples, sr, dur_expect))
    audit["edge_short_dropped"] = dropped or []
    if dropped:
        audit.setdefault("soft_notes", []).append(
            "حارس حافة قصير أسقط %s إلى مراجعة: مرساة قصيرة "
            "عند خانة مستقرأة بلا جار على أحد الطرفين، دليل "
            "أحادي الجانب لا يكفي لموضع صامت، نقاط مبلغة "
            "كما هي ومراجعة بشرية"
            % [d["line"] for d in dropped])
    return audit


def align_slip_later10(lines, samples, sr=SR):
    c9 = _c9mod()
    c2 = c9._c8mod()._c7mod()._c6mod()._c5mod()._c4mod() \
        ._c3mod()._c2mod()
    words, meta = c9.align_slip_later9(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later10"
    meta["method"] = ("slip_v9_plus_edge_short_extrapolated_"
                      "slot_guard")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_v10_action"] = "prev9_rejected_unchanged"
        meta["slip_v10_dropped"] = []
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
        meta["slip_v10_action"] = "insufficient_core_unchanged"
        meta["slip_v10_dropped"] = []
        for w in words:
            w["source"] = "absolute_slip_later10"
        return words, meta
    cur, dropped = guard_edge_short_v10(pairs, pool, n, dur)
    if cur == sorted(pairs):
        meta["slip_v10_action"] = "unchanged_from_v9"
        meta["slip_v10_dropped"] = []
        for w in words:
            w["source"] = "absolute_slip_later10"
        return words, meta
    audit = verify_slip_v10(cur, pool, n, dur, x, sr,
                            dropped=dropped)
    action = str(meta.get("slip_action") or "v9") \
        + "+v10_edge_short_drop%s" % (
            [d["line"] for d in dropped],)
    words2, meta2 = c2._accept(
        meta, cur, pool, norm, normal_idx, action,
        meta.get("slip_trims") or [], audit)
    meta2 = dict(meta2)
    meta2["candidate"] = "absolute_slip_later10"
    meta2["method"] = meta["method"]
    meta2["whisper_detection_claim"] = False
    meta2["slip_v10_action"] = action
    meta2["slip_v10_dropped"] = dropped
    meta2["slip_audit"] = audit
    for w in words2:
        w["source"] = "absolute_slip_later10"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta2["note"] = ("انزلاق v10 فوق v9: حارس حافة قصير "
                     "أسقط %s إلى مراجعة؛ همس unplaced بلا "
                     "ادعاء كشف" % (dropped,))
    return words2, meta2


def select_vad_slip_later10(samples, sr=SR):
    sel = dict(_c9mod().select_vad_slip_later9(samples, sr))
    sel["candidate"] = "absolute_slip_later10"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later10(samples, sr=SR, sel=None):
    spans, meta = _c9mod().propose_silence_cuts_slip_later9(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later10"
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
        spans, sel = propose_silence_cuts_slip_later10(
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
