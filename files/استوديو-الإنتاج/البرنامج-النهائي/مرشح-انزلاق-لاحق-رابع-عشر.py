#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق رابع عشر — استرداد بإجماع متنبئَي خانة
مستقلين فوق الحادي عشر.

الثاني عشر (مرآة رأسية لحارس ذيل الحادي عشر) فشل 20/21
ببند التحسن وحده مطابقًا للحادي عشر، والثالث عشر
(استرداد شاذ المدة حصرًا: طويلة مدمجة الذيل أو شظية)
فشل 17/21 مطابقًا للحادي عشر حالة بحالة على محتجزة
أصعب (كلام 25/30 وصامتة 1 للاثنين). التشخيص على
مكشوفة الثالث عشر: سطور مفقودة في جزئي مقبول رغم مرساة
غير مستخدمة كاملة المدة شبيهة بالراوي بدايتها عند خانة
السطر، تُترك لأسباب أحادية: توافقية 0.52 دون عتبة
القوية 0.58 مع وسمَي منقذة/حدث (بداية على بعد 0.03ث
من الخانة المحلية)، أو قطعة انقسام كاملة المدة عند
الخانة (بعد 0.15ث)، أو قوية عادية رفضها قبول v8
النسبي لأن إضافتها تكلف +2 نقاط تدقيق. القاسم المشترك
أن متنبئين مستقلين للخانة — الاستيفاء/الاستقراء المحلي
من الجيران والشبكة الخطية العامة من كل الموضوع —
يتفقان على موضع البداية، وهذا إجماع موضعي أقوى من
وسم اشتباه أحادي أو كلفة تدقيق وحدة واحدة.

مبادئ عامة (لا حفظ حالة ولا بذرة ولا ضبط على محتجزة):
1) استرداد لاحق فوق ناتج الحادي عشر غير المرفوض: سطر
   مفقود يُملأ بمرساة غير مستخدمة كاملة المدة
   (0.65-1.45×وسيط الأقران؛ دون عتبة القصير وفوقها
   شأن الثالث عشر/القص) شبيهة بالراوي (نسبة f0 بين
   0.72 و1.28، توافقية >=0.50، ذروة >=5dB، ليست
   زائدة)، ولو حملت وسم منقذة/حدث أو كانت قطعة
   انقسام، إن أجمع متنبئا الخانة: بداية ضمن 0.60ث من
   الخانة المحلية وضمن 0.85ث من خانة الشبكة العامة
   (تسامح القوية v8 نفسه) والمتنبئان متقاربان
   <=0.85ث، وخطوة الشبكة سليمة النسبة للمدة.
2) حراس ضد الزائفة: لا منافس بحجمها قرب الخانة
   المحلية (حارس v8 نفسه)، ترتيب مراسي رتيب بين
   الجارين، لا تداخل مع موضوع، وسطر أو مرساة
   أسقطتها حراس v7/v9/v10/v11 لا تُسترد أبدًا
   (لا نقض لقرار حارس). دفعة زائفة قصيرة
   (<0.65×الأقران) أو عالية النغمة (f0>1.28) أو
   زائدة لا تُسترد مهما حاذت الخانة.
3) قبول تدقيق محدود: الإضافة تُقبل فقط إن لم تزد
   نقاط تدقيق الحادي عشر عن +2 (وحدة شذوذ واحدة؛
   إعادة تركيب الشبكة قد تنقل بقية سطر مجاور) ولم
   تُنشئ مشتبه LOO جديدًا ولم يكن السطر المضاف
   مشتبه LOO. بلا إضافة يبقى ناتج الحادي عشر
   حرفيًا، ونقاطه تُبلَّغ كما هي بلا إعفاء.
همس unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا B-roll ولا
نشر ولا مدفوع ولا ثري دي، ولا فرض افتراضي؛ إن نجحت
بوابته بتحسن محتجزة مثبت مقابل الحادي عشر وصامتة صفر
فـ --opt-in صريح فقط بقرار المنسق، وإن فشلت يُوثَّق
ولا يُوصى به حتى --opt-in.
"""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))

LOCAL_TOL_S = 0.60
LATTICE_TOL_S = 0.85
PREDICTOR_AGREE_S = 0.85
DUR_MIN_FRAC = 0.65
DUR_MAX_FRAC = 1.45
F0_RATIO_LO = 0.72
F0_RATIO_HI = 1.28
HARM_MIN = 0.50
PEAK_MIN = 5.0
RECOVER_CAP = 4
MIN_CORE = 4
POINTS_ALLOW = 2

_c11 = None


def _c11mod():
    global _c11
    if _c11 is None:
        spec = importlib.util.spec_from_file_location(
            "slip14_c11", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-حادي-عشر.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip14_c11"] = m
        spec.loader.exec_module(m)
        _c11 = m
    return _c11


def _chain():
    c11 = _c11mod()
    c10, c9, c8, c7, c2 = c11._chain()
    return c11, c10, c9, c8, c7, c2


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _f0_ratio(z):
    f = (z.get("features") or {}).get("f0_ratio_to_median")
    if f is None:
        f = (z.get("extra_anchor") or {}).get(
            "f0_ratio_to_median")
    return None if f is None else float(f)


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def _peak(z):
    return float(z.get("peak_excess_db") or 0.0)


def _classify(z, peer, c7):
    """صنف إجماع الخانة أو None إن لم تكن قابلة للاسترداد."""
    if peer <= 0:
        return None
    if c7._extra_suspect(z):
        return None
    f0r = _f0_ratio(z)
    if f0r is None or not (F0_RATIO_LO <= f0r <= F0_RATIO_HI):
        return None
    if _harm(z) < HARM_MIN or _peak(z) < PEAK_MIN:
        return None
    ratio = _dur(z) / peer
    if not (DUR_MIN_FRAC <= ratio <= DUR_MAX_FRAC):
        return None
    if z.get("split_piece"):
        return "consensus_split_piece"
    if z.get("rescued_suspect") or z.get("event_suspect"):
        return "consensus_tagged_full"
    return "consensus_full"


def _lattice_slot(i, pairs, pool, n_lines, dur, c7):
    """خانة الشبكة الخطية العامة أو None إن خطوتها غير سليمة."""
    try:
        step, intercept = c7._lattice(
            sorted(pairs), pool, n_lines, dur)
    except Exception:
        return None
    if not c7._step_sane(step, n_lines, dur):
        return None
    return intercept + i * step


def recover_consensus_v14(pairs, pool, n_lines, dur,
                          samples=None, sr=SR,
                          excluded_lines=(), excluded_anchors=(),
                          v11_dropped=None, v10_dropped=None):
    """استرداد سطور مفقودة بإجماع متنبئَي خانة (مبادئ 1-3).

    يرجع (pairs, pool, added, trims) حيث trims دائمًا []
    (لا قص في هذا المرشح؛ البداية هي الموضع) وadded قائمة
    dicts بدليل كل استرداد. بلا استرداد يرجع pairs كما هي
    وpool الأصلية نفسها.
    """
    c11, _c10, _c9, c8, c7, _c2 = _chain()
    cur = sorted(pairs)
    added = []
    if len(cur) < MIN_CORE:
        return cur, pool, added, []
    excl_lines = set(excluded_lines)
    excl_anchors = set(excluded_anchors)

    def audit(pairs_):
        return c11.verify_slip_v11(
            pairs_, pool, n_lines, dur, samples, sr,
            dropped=v11_dropped, v10_dropped=v10_dropped)

    for _round in range(RECOVER_CAP):
        placed = {i for i, _j in cur}
        used = {j for _i, j in cur}
        cands = []
        for i in range(n_lines):
            if i in placed or i in excl_lines:
                continue
            slot = c8.slot_prediction(i, cur, pool, n_lines, dur)
            if slot is None:
                continue
            lat = _lattice_slot(i, cur, pool, n_lines, dur, c7)
            if lat is None:
                continue
            if abs(slot - lat) > PREDICTOR_AGREE_S:
                continue
            peer = c7._peer_median_dur(cur, pool, i)
            for j, z in enumerate(pool):
                if j in used or j in excl_anchors:
                    continue
                cls = _classify(z, peer, c7)
                if cls is None:
                    continue
                dist = abs(float(z["start"]) - slot)
                if dist > LOCAL_TOL_S:
                    continue
                lat_dist = abs(float(z["start"]) - lat)
                if lat_dist > LATTICE_TOL_S:
                    continue
                if not c8._no_rival(i, j, slot, dist, cur, pool):
                    continue
                prev = [(k, m) for k, m in cur if k < i]
                nxt = [(k, m) for k, m in cur if k > i]
                if prev and j <= max(m for _k, m in prev):
                    continue
                if nxt and j >= min(m for _k, m in nxt):
                    continue
                start = float(z["start"])
                end = float(z["end"])
                if prev:
                    pe = float(pool[prev[-1][1]]["end"])
                    if start < pe - 0.3:
                        continue
                if nxt:
                    ns = float(pool[nxt[0][1]]["start"])
                    if end > ns + 0.3 or start >= ns:
                        continue
                if any(start < float(pool[m]["end"]) - 0.3
                       and end > float(pool[m]["start"]) + 0.3
                       for _k, m in cur):
                    continue
                cands.append((dist + lat_dist, i, j, cls,
                              peer, slot, lat, dist, lat_dist))
        if not cands:
            break
        audit_cur = audit(cur)
        points_cur = audit_cur.get("points", 0)
        loo_cur = {s["line"]
                   for s in audit_cur.get("loo_suspects") or []}
        progressed = False
        for _score, i, j, cls, peer, slot, lat, dist, \
                lat_dist in sorted(cands):
            trial = sorted(cur + [(i, j)])
            a = audit(trial)
            loo_trial = {s["line"]
                         for s in a.get("loo_suspects") or []}
            if a.get("points", 0) > points_cur + POINTS_ALLOW:
                continue
            if loo_trial - loo_cur or i in loo_trial:
                continue
            cur = trial
            added.append({
                "line": i, "anchor": j, "class": cls,
                "local_slot_dist_s": round(dist, 3),
                "lattice_slot_dist_s": round(lat_dist, 3),
                "predictor_gap_s": round(abs(slot - lat), 3),
                "slot_s": round(slot, 3),
                "lattice_slot_s": round(lat, 3),
                "dur_ratio": round(_dur(pool[j]) / peer, 3),
                "f0_ratio": _f0_ratio(pool[j]),
                "harmonicity": round(_harm(pool[j]), 3),
                "split_piece": bool(pool[j].get("split_piece")),
                "rescued_suspect": bool(
                    pool[j].get("rescued_suspect")),
                "event_suspect": bool(
                    pool[j].get("event_suspect")),
                "points_before": points_cur,
                "points_after": a.get("points", 0)})
            progressed = True
            break
        if not progressed:
            break
    if not added:
        return sorted(pairs), pool, [], []
    return cur, pool, added, []


def verify_slip_v14(pairs, pool, n_lines, dur,
                    samples=None, sr=SR, dur_expect=None,
                    added=None, v11_dropped=None,
                    v10_dropped=None):
    """تدقيق الحادي عشر كما هو + دليل الإجماع، بلا إعفاء."""
    audit = dict(_c11mod().verify_slip_v11(
        pairs, pool, n_lines, dur, samples, sr, dur_expect,
        dropped=v11_dropped, v10_dropped=v10_dropped))
    audit["consensus_recovered"] = added or []
    if added:
        audit.setdefault("soft_notes", []).append(
            "استرداد إجماع متنبئين %s: مرساة كاملة المدة "
            "شبيهة بالراوي عند خانة محلية وشبكة عامة "
            "متفقتين، نقاط مبلغة كما هي ومراجعة بشرية"
            % [(d["line"], d["class"]) for d in added])
    return audit


def _excluded(meta):
    lines, anchors = set(), set()
    for key in ("slip_v7_dropped", "slip_v9_dropped",
                "slip_v10_dropped", "slip_v11_dropped"):
        for d in meta.get(key) or []:
            if isinstance(d, dict):
                if d.get("line") is not None:
                    lines.add(int(d["line"]))
                if d.get("anchor") is not None:
                    anchors.add(int(d["anchor"]))
            else:
                lines.add(int(d))
    return lines, anchors


def align_slip_later14(lines, samples, sr=SR):
    c11, _c10, _c9, _c8, _c7, c2 = _chain()
    words, meta = c11.align_slip_later11(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later14"
    meta["method"] = ("slip_v11_plus_dual_predictor_"
                      "consensus_slot_recovery")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_v14_action"] = "prev11_rejected_unchanged"
        meta["slip_v14_added"] = []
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
    if not pool or len(pairs) < MIN_CORE or n < 3 \
            or len(pairs) >= n:
        meta["slip_v14_action"] = "no_missing_or_core_unchanged"
        meta["slip_v14_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later14"
        return words, meta
    excl_lines, excl_anchors = _excluded(meta)
    cur, pool2, added, trims = recover_consensus_v14(
        pairs, pool, n, dur, x, sr,
        excluded_lines=excl_lines,
        excluded_anchors=excl_anchors,
        v11_dropped=meta.get("slip_v11_dropped"),
        v10_dropped=meta.get("slip_v10_dropped"))
    if not added or cur == sorted(pairs):
        meta["slip_v14_action"] = "unchanged_from_v11"
        meta["slip_v14_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later14"
        return words, meta
    audit = verify_slip_v14(
        cur, pool2, n, dur, x, sr, added=added,
        v11_dropped=meta.get("slip_v11_dropped"),
        v10_dropped=meta.get("slip_v10_dropped"))
    action = str(meta.get("slip_action") or "v11") \
        + "+v14_consensus_slot_add%s" % (
            [d["line"] for d in added],)
    all_trims = list(meta.get("slip_trims") or []) + trims
    words2, meta2 = c2._accept(
        meta, cur, pool2, norm, normal_idx, action,
        all_trims, audit)
    meta2 = dict(meta2)
    meta2["candidate"] = "absolute_slip_later14"
    meta2["method"] = meta["method"]
    meta2["whisper_detection_claim"] = False
    meta2["slip_v14_action"] = action
    meta2["slip_v14_added"] = added
    meta2["slip_v11_dropped"] = meta.get("slip_v11_dropped") or []
    meta2["slip_v10_dropped"] = meta.get("slip_v10_dropped") or []
    meta2["slip_audit"] = audit
    for w in words2:
        w["source"] = "absolute_slip_later14"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta2["note"] = ("انزلاق v14 فوق v11: استرداد إجماع متنبئين "
                     "%s عند الخانة؛ همس unplaced بلا ادعاء "
                     "كشف" % (added,))
    return words2, meta2


def select_vad_slip_later14(samples, sr=SR):
    sel = dict(_c11mod().select_vad_slip_later11(samples, sr))
    sel["candidate"] = "absolute_slip_later14"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later14(samples, sr=SR, sel=None):
    spans, meta = _c11mod().propose_silence_cuts_slip_later11(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later14"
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
        spans, sel = propose_silence_cuts_slip_later14(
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
