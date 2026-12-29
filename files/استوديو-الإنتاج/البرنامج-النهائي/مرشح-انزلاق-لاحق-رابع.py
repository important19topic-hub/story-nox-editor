#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق رابع — منع إنقاذ جزئي منزلق بخطوة جملة.

فشل الثالث في بوابته المكشوفة (16/19): peak_fan_long أنقذ
جزئيًا 3/6 سطور على مراسي الجمل التالية (انزلاق +خطوة كاملة،
MAE 8.5923 وأقصى 9.003) ومرّ التدقيق، لأن 3 نقاط تناسب
شبكة ذاتية تمامًا وحدود الرأس/الذيل المطلقة (1.4/1.6×فاصل)
تتسع لخطوة كاملة عند حذف سطور من الطرفين. البقايا النسبية
وحدها لا تميز تعيينًا منزلقًا بخطوة: الشبكة نفسها بطور مختلف.

مبدأ عام (لا حفظ حالة ولا ضبط على محتجزة):
1) غموض الإزاحة بخطوة: أي تعيين جزئي يُختبر ضد بدائل نفس
   المراسي بإزاحة فهارس السطور ±1/±2 (كلية، وبادئة/لاحقة
   للتدقيق). إن مرّ بديل بتدقيق v2 وكان تفسيره الشامل لا
   يقل عن المرشح إلا بهامش صغير، فالتعيين غامض طوريًا:
   نقطة صلبة ورفض/مراجعة معلنة، لا مرور صامت.
2) التفسير الشامل (explain) يحسم الطور بأدلة خارج البقايا:
   طور الشبكة المطلق (تقاطع سطر0 المستقرأ نسبة للفاصل)،
   وذيل مستقرأ، ومراسي قوية غير مستخدمة لا تقع قرب أي خانة
   سطر (موضوع أو محذوف) في هذا الطور. المنزلق بخطوة يترك
   عادة مرساة قوية عند الطرف بلا خانة وطورًا متأخرًا بخطوة.
3) إنقاذ بالإزاحة مشروط بدليل: بديل إزاحة كلية لا ينافس
   إلا إن حسّن التفسير الشامل تحسينًا واضحًا عن مصدره
   (>=3) وقلّل المراسي القوية غير المفسرة، فلا يُزاح تعيين
   سليم لمجرد طور أجمل (مقدمة صامتة طويلة محتملة)، وعند
   التعادل/الغموض يُرفض بدل اختيار طور صامت.
4) بقية آلية الثالث كما هي: قص مشروط ببنية داخلية، تدقيق
   v3، إصلاح DP، حذف شاذ، بادئة؛ همس unplaced بلا ادعاء
   كشف، اقتراحات فقط auto_delete/auto_apply=False، لا حذف
   آلي ولا B-roll ولا نشر ولا مدفوع ولا ثري دي، ولا فرض
   افتراضي ولا opt-in من هنا.
"""
import importlib.util
import json
import math
import os
import statistics
import sys

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

AMBIG_MARGIN = 2.0
SHIFT_GAIN_MIN = 3.0
PHASE_HI_FRAC = 0.45
PHASE_LO_FRAC = -0.30
TAIL_HI_FRAC = 1.6
TAIL_LO_FRAC = -0.30
UNEXPLAINED_PEN = 4.0
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40

_c3 = None


def _c3mod():
    global _c3
    if _c3 is None:
        spec = importlib.util.spec_from_file_location(
            "slip4_c3", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-ثالث.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip4_c3"] = m
        spec.loader.exec_module(m)
        _c3 = m
    return _c3


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def explain(pairs, pool, n_lines, dur):
    """تفسير شامل لطور التعيين: طور مطلق + مراسي غير مفسرة.

    لا يستخدم بقايا المراسي المختارة (متماثلة تحت إزاحة
    خطوة)، بل ما يختلف بين الأطوار: تقاطع سطر0 المستقرأ،
    الذيل المستقرأ بعد آخر سطر، والمراسي القوية غير
    المستخدمة البعيدة عن كل خانات السطور في هذا الطور.
    """
    c2 = _c3mod()._c2mod()
    pairs = sorted(pairs)
    if not pairs or n_lines < 1:
        return {"score": -999.0, "step_s": None,
                "intercept_s": None, "phase_frac": None,
                "tail_frac": None, "unexplained_strong": []}
    step, intercept = c2._lattice(pairs, pool, n_lines, dur)
    chosen = [pool[j] for _i, j in pairs]
    median_dur = float(statistics.median(
        [_dur(z) for z in chosen]))
    slots = [intercept + i * step for i in range(n_lines)]
    chosen_js = {j for _i, j in pairs}
    unexplained = []
    for j, z in enumerate(pool):
        if j in chosen_js:
            continue
        if _dur(z) < c2.STRONG_DUR_FRAC * median_dur:
            continue
        if _harm(z) and _harm(z) < c2.STRONG_HARM_MIN:
            continue
        if float(z.get("peak_excess_db") or 0) \
                < c2.STRONG_PEAK_MIN:
            continue
        if (z.get("extra_anchor") or {}).get("extra_suspect"):
            continue
        if any(float(z["start"]) < float(c["end"]) - 0.3
               and float(z["end"]) > float(c["start"]) + 0.3
               for c in chosen):
            continue
        if slots and min(abs(float(z["start"]) - s)
                         for s in slots) <= 0.45 * step:
            continue
        unexplained.append(
            {"start": round(float(z["start"]), 3),
             "dur_s": round(_dur(z), 3)})
    phase = intercept / step if step else 0.0
    tail = dur - (intercept + (n_lines - 1) * step + median_dur)
    tail_frac = tail / step if step else 0.0
    pen = (6.0 * max(0.0, phase - PHASE_HI_FRAC)
           + 6.0 * max(0.0, PHASE_LO_FRAC - phase)
           + 4.0 * max(0.0, tail_frac - TAIL_HI_FRAC)
           + 4.0 * max(0.0, TAIL_LO_FRAC - tail_frac)
           + UNEXPLAINED_PEN * len(unexplained))
    return {"score": round(-pen, 3),
            "step_s": round(step, 3),
            "intercept_s": round(intercept, 3),
            "phase_frac": round(phase, 3),
            "tail_frac": round(tail_frac, 3),
            "unexplained_strong": unexplained}


def shift_alternatives(pairs, n_lines, whole_only=False):
    """بدائل نفس المراسي بإزاحة فهارس ±1/±2.

    كلية دائمًا؛ وبادئة/لاحقة عند التدقيق (انزلاق جزئي
    بعد سطر محجوب يخفيه حذف سطر). يشترط بقاء الفهارس داخل
    [0,n) ومتزايدة بلا تكرار.
    """
    pairs = sorted(pairs)
    out = []
    seen = {tuple(pairs)}

    def add(name, cand):
        cand = sorted(cand)
        idx = [i for i, _j in cand]
        if len(set(idx)) != len(idx):
            return
        if any(i < 0 or i >= n_lines for i in idx):
            return
        key = tuple(cand)
        if key in seen:
            return
        seen.add(key)
        out.append((name, cand))

    for k in (-2, -1, 1, 2):
        add("shift_whole_%+d" % k,
            [(i + k, j) for i, j in pairs])
    if not whole_only:
        for s in range(1, len(pairs)):
            for k in (-2, -1, 1, 2):
                add("shift_suffix%d_%+d" % (s, k),
                    pairs[:s] + [(i + k, j)
                                 for i, j in pairs[s:]])
                add("shift_prefix%d_%+d" % (s, k),
                    [(i + k, j) for i, j in pairs[:s]]
                    + pairs[s:])
    return out


def verify_slip_v4(pairs, pool, n_lines, dur,
                   samples=None, sr=SR):
    """تدقيق v3 + غموض إزاحة بخطوة للتعيين الجزئي."""
    c3 = _c3mod()
    c2 = c3._c2mod()
    audit = dict(c3.verify_slip_v3(
        pairs, pool, n_lines, dur, samples, sr))
    audit["anomalies"] = list(audit.get("anomalies") or [])
    pairs = sorted(pairs)
    exp = explain(pairs, pool, n_lines, dur)
    audit["explain"] = exp
    audit["shift_alternatives_passing"] = []
    audit["step_shift_ambiguous"] = False
    # بدائل الإزاحة لا تغير حكم تعيين فاشل أصلًا بنقاط v3،
    # فتُتخطى توفيرًا للزمن بلا تغيير أي قرار قبول/رفض
    if len(pairs) >= n_lines or len(pairs) < MIN_PLACED \
            or audit.get("points", 0) > 0:
        audit["hard_fail"] = audit.get("points", 0) > 0
        audit["passed"] = audit.get("points", 0) == 0
        return audit
    for name, alt in shift_alternatives(pairs, n_lines):
        alt_audit = c2.verify_slip_v2(alt, pool, n_lines, dur)
        if not alt_audit["passed"]:
            continue
        alt_exp = explain(alt, pool, n_lines, dur)
        rec = {"name": name,
               "pairs": [list(p) for p in alt],
               "explain_score": alt_exp["score"],
               "explain_diff": round(
                   alt_exp["score"] - exp["score"], 3)}
        audit["shift_alternatives_passing"].append(rec)
        if alt_exp["score"] >= exp["score"] - AMBIG_MARGIN:
            audit["step_shift_ambiguous"] = True
    if audit["step_shift_ambiguous"]:
        best_alt = max(
            audit["shift_alternatives_passing"],
            key=lambda r: r["explain_score"])
        audit["anomalies"].append(
            "غموض إزاحة بخطوة جملة: بديل %s يمر وتفسيره "
            "%+.2f مقابل %+.2f (هامش %.1f): مراجعة لا مرور "
            "صامت" % (best_alt["name"],
                      best_alt["explain_score"],
                      exp["score"], AMBIG_MARGIN))
        audit["points"] = audit.get("points", 0) + 2
        if audit.get("first_anomaly_line") is None:
            audit["first_anomaly_line"] = pairs[0][0]
    audit["hard_fail"] = audit.get("points", 0) > 0
    audit["passed"] = audit.get("points", 0) == 0
    return audit


def align_slip_later4(lines, samples, sr=SR):
    c3 = _c3mod()
    c2 = c3._c2mod()
    prev = c2._prevmod()
    norm = []
    for ln in lines:
        if isinstance(ln, dict):
            norm.append({"text": ln["text"],
                         "kind": ln.get("kind", "normal")})
        else:
            norm.append({"text": str(ln), "kind": "normal"})
    normal_idx = [i for i, z in enumerate(norm)
                  if z["kind"] != "whisper"]
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    words, meta = prev.align_collapse_deeper(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later4"
    meta["method"] = ("collapse_deeper_plus_slip_v4_"
                      "step_shift_ambiguity_audit")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_audit"] = {"checked": False, "passed": None,
                              "note": "السابق رفض أصلًا"}
        meta["slip_action"] = "prev_rejected"
        return words, meta
    pool = meta.get("anchors") or []
    pairs = [tuple(p) for p in (meta.get("chosen_pairs") or [])]
    n = len(normal_idx)
    if not pairs or not pool:
        meta["slip_audit"] = {"checked": False, "passed": False,
                              "anomalies": ["لا أزواج/مراسي"]}
        meta["slip_action"] = "unverifiable_rejected"
        return _reject(meta, norm, normal_idx,
                       "تعذر تحقق الانزلاق: لا أزواج مختارة")
    audit0 = verify_slip_v4(pairs, pool, n, dur, x, sr)
    meta["slip_audit"] = audit0
    candidates = [("original", list(pairs))]
    repaired = c2.repair_assignment_v2(pairs, pool, n, dur)
    if repaired is not None:
        candidates.append(("repaired_v2", list(repaired[0])))
        meta["slip_repair_score"] = repaired[1]
    for k, cand in enumerate(
            c2._drop_outliers(pairs, pool, n, dur)):
        candidates.append(("drop_outlier_%d" % (k + 1), cand))
    if repaired is not None:
        for k, cand in enumerate(c2._drop_outliers(
                list(repaired[0]), pool, n, dur)):
            candidates.append(
                ("repaired_drop_%d" % (k + 1), cand))
    ambig = [a["line"] for a in
             audit0.get("ambiguous_long_early") or []]
    if ambig:
        cand = [(i, j) for i, j in pairs if i not in ambig]
        if len(cand) >= MIN_PLACED:
            candidates.append(("drop_ambiguous", cand))
    first = audit0.get("first_anomaly_line")
    if first is not None:
        prefix = [(i, j) for i, j in pairs if i < first]
        if len(prefix) >= MIN_PLACED:
            candidates.append(("prefix_salvage", prefix))
    # بدائل إزاحة كلية مشروطة بدليل تفسيري واضح فقط
    shifted = []
    for name, cand in list(candidates):
        if len(cand) >= n:
            continue
        src_exp = explain(cand, pool, n, dur)
        for alt_name, alt in shift_alternatives(
                cand, n, whole_only=True):
            alt_exp = explain(alt, pool, n, dur)
            gain = alt_exp["score"] - src_exp["score"]
            if gain >= SHIFT_GAIN_MIN and len(
                    alt_exp["unexplained_strong"]) < len(
                    src_exp["unexplained_strong"]):
                shifted.append(
                    ("%s+%s" % (name, alt_name), alt))
    candidates.extend(shifted)
    meta["shift_rescue_candidates"] = [
        name for name, _c in shifted]
    best = None
    seen = set()
    for name, cand in candidates:
        key = tuple(sorted(cand))
        if key in seen or len(cand) < max(
                MIN_PLACED, math.ceil(MIN_PLACED_FRAC * n)):
            continue
        seen.add(key)
        adj_pool, trims = c3.decontaminate_v3(
            cand, pool, n, dur, x, sr)
        variants = [(pool, [])]
        if trims:
            variants.append((adj_pool, trims))
        for var_pool, var_trims in variants:
            audit = verify_slip_v4(
                cand, var_pool, n, dur, x, sr)
            if not audit["passed"]:
                continue
            res_sum = sum(min(abs(float(v)), 2.0)
                          for v in audit["residuals_s"].values())
            orig_map = dict(pairs)
            changed = sum(1 for i, j in cand
                          if i in orig_map and orig_map[i] != j)
            score = len(cand) * 12.0 - res_sum \
                - 0.1 * len(var_trims) - 3.0 * changed \
                + audit["explain"]["score"]
            if name == "original" and not var_trims:
                score += 0.25
            if best is None or score > best[0]:
                best = (score, name, cand, var_pool, var_trims,
                        audit)
    if best is None:
        meta["slip_action"] = "rejected_unrepaired_slip"
        return _reject(
            meta, norm, normal_idx,
            "تحقق انزلاق v4 فشل (%s) وتعذر بديل آمن: رفض معلن"
            % "؛ ".join(audit0["anomalies"]))
    _score, name, cand, adj_pool, trims, audit = best
    action = {"original": "verified_pass" if not trims
              else "verified_decontaminated"}.get(name, name)
    return _accept(meta, cand, adj_pool, norm, normal_idx,
                   action, trims, audit)


def _accept(meta, pairs, pool, norm, normal_idx, action,
            trims, audit):
    c2 = _c3mod()._c2mod()
    words, meta = c2._accept(meta, pairs, pool, norm, normal_idx,
                             action, trims, audit)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later4"
    meta["whisper_detection_claim"] = False
    for w in words:
        w["source"] = "absolute_slip_later4"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta["note"] = ("تحقق انزلاق v4 غموض إزاحة خطوة: %s؛ قص "
                    "مشروط بدليل %d؛ همس unplaced بلا ادعاء كشف"
                    % (action, len(trims)))
    return words, meta


def _reject(meta, norm, normal_idx, reason):
    c2 = _c3mod()._c2mod()
    words, meta = c2._reject(meta, norm, normal_idx, reason)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later4"
    meta["whisper_detection_claim"] = False
    return words, meta


def select_vad_slip_later4(samples, sr=SR):
    sel = dict(_c3mod().select_vad_slip_later3(samples, sr))
    sel["candidate"] = "absolute_slip_later4"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later4(samples, sr=SR, sel=None):
    spans, meta = _c3mod().propose_silence_cuts_slip_later3(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later4"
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
        spans, sel = propose_silence_cuts_slip_later4(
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
