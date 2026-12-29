#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق سابع — بقية ترك-واحد واستكمال خانة مؤيد.

حدود السادس الموثقة: شامل المكشوفة بقي 7/12، وفي محتجزة
السادس ساءت حالة واحدة MAE 0.0822←0.2322 وأقصى 0.982ث
لأن سطرًا إضافيًا وُضع بشظية قصيرة منحرفة؛ بقيتها الشبكية
المحسوبة معها (أصغر المحلي/العام) أخفت انحرافها عن عتبة
مشتبه القصير-المنحرف في الخامس، فمرّت ورفع عدد الموضوع
نتيجتها فوق بديل أنظف أقل بسطر. وسطور شاملة مفقودة لها
مراسي عند خاناتها محجوبة لمجرد وسم زائدة/منقذة/قصيرة رغم
محاذاة الخانة.

مبادئ عامة (لا حفظ حالة ولا بذرة ولا ضبط على محتجزة):
1) حارس قصير-منحرف ببقية ترك-واحد (LOO): بقية كل سطر
   موضوع تُحسب من شبكة بقية الموضوع وحده (وسيط فاصل/
   تقاطع)، فلا يخفي السطر انحرافه بسحبه الشبكة. مرساة
   أقصر من 0.78×وسيط أقرانها النواة وبقية LOO >=0.65ث
   مشتبهة: تُسقط وحدها إلى unplaced_review ويبقى الباقي
   إن نجح تدقيق السادس وبقي >=40% و>=3؛ وإلا يبقى ناتج
   السادس حرفيًا (لا تدهور إضافي). مرساة كاملة المدة
   منحرفة لا تُمس هنا (قد تكون محجوبة حقيقية).
2) استكمال خانة مؤيد بلا منافس: سطر غير موضوع يُملأ من
   مرساة غير مستخدمة (حتى زائدة/منقذة/شظية) فقط إن
   كانت بدايتها ضمن 0.40ث من خانة شبكة نواة >=4 بخطوة
   معقولة، ومدتها >=0.70ث و>=0.28×المتوقع، وتوافقيتها
   >=0.55 وذروتها >=6dB، ولا منافس غير مستخدم بحجمها
   تقريبًا قرب الخانة (هامش تفرد)، وترتيبها/تداخلها
   سليم، وبسقف 4 إضافات. كل إضافة تُقبل فقط بتدقيق
   v7 ناجح وحارس LOO نظيف.
3) تدقيق v7 = تدقيق السادس + إعفاء ضعف الخانة المؤيدة:
   مرساة ضعيفة لوسم زائدة/منقذة/قصيرة تُعفى فقط ببقية
   LOO <=0.40ث وتفرد وتوافقية/ذروة/مدة كما في (2) وسقف
   4؛ ضعف توافقية لا يُعفى أبدًا، ومنافس قوي يبقي الحجب.
همس unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا B-roll ولا
نشر ولا مدفوع ولا ثري دي، ولا فرض افتراضي؛ إن نجحت
بوابته فـ --opt-in صريح فقط بقرار المنسق، وإن فشلت
يُوثَّق مكشوفًا ولا يُوصى به حتى opt-in.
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

SHORT_PEER_RATIO = 0.78
LOO_RESID_SUSPECT_S = 0.65
SLOT_TOL_S = 0.40
SLOT_MIN_DUR_S = 0.70
SLOT_MIN_FRAC = 0.28
SLOT_HARM_MIN = 0.55
SLOT_PEAK_MIN = 6.0
RIVAL_MARGIN_S = 0.35
SLOT_CAP = 4
MIN_PLACED = 3
MIN_PLACED_FRAC = 0.40

_c6 = None


def _c6mod():
    global _c6
    if _c6 is None:
        spec = importlib.util.spec_from_file_location(
            "slip7_c6", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-سادس.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip7_c6"] = m
        spec.loader.exec_module(m)
        _c6 = m
    return _c6


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def _peak(z):
    return float(z.get("peak_excess_db") or 0.0)


def _extra_suspect(z):
    return bool((z.get("extra_anchor") or {}).get(
        "extra_suspect"))


def _lattice(pairs, pool, n_lines, dur):
    c2 = _c6mod()._c5mod()._c4mod()._c3mod()._c2mod()
    return c2._lattice(sorted(pairs), pool, n_lines, dur)


def _step_sane(step, n_lines, dur):
    ref = dur / max(n_lines, 1)
    return ref > 0 and 0.70 <= step / ref <= 1.30


def _peer_median_dur(pairs, pool, skip_line):
    durs = [_dur(pool[j]) for i, j in pairs if i != skip_line]
    if not durs:
        return 0.0
    raw = float(statistics.median(durs))
    core = [d for d in durs if d <= 1.35 * raw]
    return float(statistics.median(core)) if core else raw


def loo_residuals(pairs, pool, n_lines, dur):
    """بقية كل سطر عن شبكة بقية الموضوع؛ {} إن نقصت النواة."""
    pairs = sorted(pairs)
    out = {}
    if len(pairs) < 5:
        return out
    for i, j in pairs:
        others = [(k, m) for k, m in pairs if k != i]
        step, intercept = _lattice(others, pool, n_lines, dur)
        if not _step_sane(step, n_lines, dur):
            continue
        out[i] = float(pool[j]["start"]) - (intercept + i * step)
    return out


def loo_suspects(pairs, pool, n_lines, dur):
    """قصير مقابل الأقران + منحرف ببقية ترك-واحد (مبدأ 1)."""
    pairs = sorted(pairs)
    res = loo_residuals(pairs, pool, n_lines, dur)
    out = []
    for i, j in pairs:
        if i not in res or abs(res[i]) < LOO_RESID_SUSPECT_S:
            continue
        peer = _peer_median_dur(pairs, pool, i)
        if peer <= 0 or _dur(pool[j]) >= SHORT_PEER_RATIO * peer:
            continue
        out.append({"line": i, "kind": "short_deviant_loo",
                    "dur_ratio": round(_dur(pool[j]) / peer, 3),
                    "loo_residual_s": round(res[i], 3)})
    return out


def _slot_corroborated(i, j, pairs, pool, n_lines, dur):
    """خانة مؤيدة بلا منافس لسطر i بمرساة j (مبدأ 2/3)."""
    z = pool[j]
    others = [(k, m) for k, m in sorted(pairs) if k != i]
    if len(others) < 4:
        return False
    step, intercept = _lattice(others, pool, n_lines, dur)
    if not _step_sane(step, n_lines, dur):
        return False
    slot = intercept + i * step
    dist = abs(float(z["start"]) - slot)
    if dist > SLOT_TOL_S:
        return False
    peer = _peer_median_dur(pairs, pool, i) or _dur(z)
    if _dur(z) < max(SLOT_MIN_DUR_S, SLOT_MIN_FRAC * peer):
        return False
    if _harm(z) < SLOT_HARM_MIN or _peak(z) < SLOT_PEAK_MIN:
        return False
    used = {m for _k, m in pairs}
    for jj, zz in enumerate(pool):
        if jj == j or jj in used:
            continue
        if _dur(zz) < 0.8 * _dur(z):
            continue
        if _harm(zz) < SLOT_HARM_MIN:
            continue
        if abs(float(zz["start"]) - slot) <= dist + RIVAL_MARGIN_S \
                and abs(float(zz["start"])
                        - float(z["start"])) > 0.30:
            return False
    return True


def verify_slip_v7(pairs, pool, n_lines, dur,
                   samples=None, sr=SR, dur_expect=None):
    """تدقيق السادس + إعفاء ضعف خانة مؤيدة + حارس LOO."""
    c6 = _c6mod()
    audit = dict(c6.verify_slip_v6(
        pairs, pool, n_lines, dur, samples, sr, dur_expect))
    audit["anomalies"] = list(audit.get("anomalies") or [])
    pair_map = dict(pairs)
    forgiven = []
    for w in list(audit.get("weak_chosen") or []):
        if len(forgiven) >= SLOT_CAP:
            break
        i = w["line"]
        if i not in pair_map:
            continue
        reasons = "،".join(w.get("reasons") or [])
        if "توافقية" in reasons:
            continue
        if i in (audit.get("corroborated_fragments") or []):
            continue
        if _slot_corroborated(i, pair_map[i], pairs, pool,
                              n_lines, dur):
            forgiven.append(i)
    if forgiven:
        audit["slot_corroborated"] = forgiven
        audit["anomalies"] = [
            a for a in audit["anomalies"]
            if not any(a.startswith("مرساة ضعيفة لسطر %d:" % i)
                       for i in forgiven)]
        audit["points"] = max(
            0, audit.get("points", 0) - 2 * len(forgiven))
        audit.setdefault("soft_notes", []).append(
            "خانة مؤيدة بلا منافس %s: بقية ترك-واحد <=0.40ث "
            "وتفرد وتوافقية/ذروة قويتان، ثقة أقل ومراجعة"
            % forgiven)
        if audit["points"] == 0:
            audit["first_anomaly_line"] = None
    else:
        audit["slot_corroborated"] = []
    suspects = loo_suspects(pairs, pool, n_lines, dur)
    audit["loo_suspects"] = suspects
    for s in suspects:
        audit["anomalies"].append(
            "قصير منحرف ببقية ترك-واحد سطر %d: نسبة مدة %.2f "
            "بقية %+.2fث: إسقاط/مراجعة لا مرور صامت" % (
                s["line"], s["dur_ratio"], s["loo_residual_s"]))
        audit["points"] = audit.get("points", 0) + 2
        if audit.get("first_anomaly_line") is None \
                or s["line"] < audit["first_anomaly_line"]:
            audit["first_anomaly_line"] = s["line"]
    audit["hard_fail"] = audit.get("points", 0) > 0
    audit["passed"] = audit.get("points", 0) == 0
    return audit


def slot_complete(pairs, pool, n_lines, dur,
                  samples=None, sr=SR, dur_expect=None):
    """إضافات خانة مؤيدة متتابعة، كل واحدة بتدقيق v7 ناجح."""
    cur = sorted(pairs)
    added = []
    for _round in range(SLOT_CAP):
        if len(cur) < 4:
            break
        step, intercept = _lattice(cur, pool, n_lines, dur)
        if not _step_sane(step, n_lines, dur):
            break
        placed = {i for i, _j in cur}
        used = {j for _i, j in cur}
        cands = []
        for i in range(n_lines):
            if i in placed:
                continue
            slot = intercept + i * step
            for j, z in enumerate(pool):
                if j in used:
                    continue
                dist = abs(float(z["start"]) - slot)
                if dist > SLOT_TOL_S:
                    continue
                # قوية كاملة استكملها السادس أصلًا؛ هنا الحدّية
                marginal = _extra_suspect(z) \
                    or bool(z.get("rescued_suspect")) \
                    or _dur(z) < 0.65 * (
                        _peer_median_dur(cur, pool, i) or _dur(z))
                if not marginal:
                    continue
                prev_js = [m for k, m in cur if k < i]
                next_js = [m for k, m in cur if k > i]
                if prev_js and j <= max(prev_js):
                    continue
                if next_js and j >= min(next_js):
                    continue
                if any(float(z["start"])
                       < float(pool[m]["end"]) - 0.3
                       and float(z["end"])
                       > float(pool[m]["start"]) + 0.3
                       for _k, m in cur):
                    continue
                if _slot_corroborated(i, j, cur + [(i, j)], pool,
                                      n_lines, dur):
                    cands.append((dist, i, j))
        progressed = False
        for _dist, i, j in sorted(cands):
            trial = sorted(cur + [(i, j)])
            audit = verify_slip_v7(trial, pool, n_lines, dur,
                                   samples, sr, dur_expect)
            if audit["passed"] and not audit["loo_suspects"]:
                cur = trial
                added.append(i)
                progressed = True
                break
        if not progressed:
            break
    return cur, added


def align_slip_later7(lines, samples, sr=SR):
    c6 = _c6mod()
    c2 = c6._c5mod()._c4mod()._c3mod()._c2mod()
    words, meta = c6.align_slip_later6(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later7"
    meta["method"] = ("slip_v6_plus_loo_short_deviant_guard_"
                      "slot_corroborated_completion")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_v7_action"] = "prev6_rejected_unchanged"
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
    if not pool or len(pairs) < 4 or n < 3:
        meta["slip_v7_action"] = "insufficient_core_unchanged"
        return words, meta
    min_placed = max(MIN_PLACED, math.ceil(MIN_PLACED_FRAC * n))
    # مبدأ 1: إسقاط قصير منحرف LOO واحدًا واحدًا بتدقيق ناجح
    dropped = []
    cur = sorted(pairs)
    for _ in range(3):
        suspects = loo_suspects(cur, pool, n, dur)
        if not suspects or len(cur) - 1 < min_placed:
            break
        worst = max(suspects,
                    key=lambda s: abs(s["loo_residual_s"]))
        trial = [(i, j) for i, j in cur
                 if i != worst["line"]]
        audit = verify_slip_v7(trial, pool, n, dur, x, sr)
        if not audit["passed"]:
            break
        cur = trial
        dropped.append(worst["line"])
    # مبدأ 2: استكمال خانة مؤيد فوق الناتج الحالي
    completed, added = slot_complete(cur, pool, n, dur, x, sr)
    if added:
        cur = completed
    if cur == sorted(pairs):
        meta["slip_v7_action"] = "unchanged_from_v6"
        meta["slip_v7_dropped"] = []
        meta["slip_v7_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later7"
        return words, meta
    audit = verify_slip_v7(cur, pool, n, dur, x, sr)
    if not audit["passed"] or audit["loo_suspects"]:
        # لا تدهور إضافي: ناتج السادس حرفيًا
        meta["slip_v7_action"] = "v7_trial_failed_kept_v6"
        meta["slip_v7_dropped"] = []
        meta["slip_v7_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later7"
        return words, meta
    action = str(meta.get("slip_action") or "v6") \
        + "+v7_loo_drop%s_slot_add%s" % (dropped, added)
    words2, meta2 = c2._accept(
        meta, cur, pool, norm, normal_idx, action,
        meta.get("slip_trims") or [], audit)
    meta2 = dict(meta2)
    meta2["candidate"] = "absolute_slip_later7"
    meta2["method"] = meta["method"]
    meta2["whisper_detection_claim"] = False
    meta2["slip_v7_action"] = action
    meta2["slip_v7_dropped"] = dropped
    meta2["slip_v7_added"] = added
    meta2["slip_audit"] = audit
    for w in words2:
        w["source"] = "absolute_slip_later7"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta2["note"] = ("انزلاق v7 فوق v6: إسقاط قصير منحرف LOO "
                     "%s واستكمال خانة مؤيدة %s؛ همس unplaced "
                     "بلا ادعاء كشف" % (dropped, added))
    return words2, meta2


def select_vad_slip_later7(samples, sr=SR):
    sel = dict(_c6mod().select_vad_slip_later6(samples, sr))
    sel["candidate"] = "absolute_slip_later7"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later7(samples, sr=SR, sel=None):
    spans, meta = _c6mod().propose_silence_cuts_slip_later6(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later7"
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
        spans, sel = propose_silence_cuts_slip_later7(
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
