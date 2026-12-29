#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق ثالث عشر — استرداد سطر مفقود من مرساة
شاذة المدة عند خانته فوق الحادي عشر.

الثاني عشر (مرآة رأسية لحارس ذيل الحادي عشر) فشل بوابته
20/21 ببند التحسن وحده: مطابق للحادي عشر حالة بحالة،
فحراس الحافة استنفدت ما تفعّله في هذا المولّد. الفئة
الباقية المقاسة على مكشوفات الحادي عشر والثاني عشر هي
سطور مفقودة في محاذاة جزئية مقبولة رغم وجود مرساة غير
مستخدمة شبيهة بالراوي بدايتها عند خانة السطر، تُترك فقط
لشذوذ مدتها: طويلة مدمجة الذيل (نسبة 1.35-1.66×الأقران،
بلا وسوم اشتباه، بداية على الحقيقة ضمن ~0.1ث، أُسقطت
long_untrimmed أو رفضها قبول v8 النسبي لأن نقاطها +2)
أو شظية قصيرة جدًا (0.66ث، توافقية ونغمة راوٍ، بعد خانة
0.46ث فتجاوزت تسامح حدّية v7/v8 ‏0.40ث وحد مدتها
0.70ث). البداية هي ما تحتاجه المحاذاة؛ شذوذ المدة وحده
لا ينفي بداية مؤيدة بالخانة والجيران، وموضع معلن بمراجعة
أفضل من سطر مفقود صامتًا في جزئي مقبول.

مبادئ عامة (لا حفظ حالة ولا بذرة ولا ضبط على محتجزة):
1) استرداد لاحق فوق ناتج الحادي عشر غير المرفوض: سطر
   مفقود يُملأ بمرساة غير مستخدمة ليست قطعة انقسام،
   بدايتها ضمن 0.85ث من خانة محلية متنبأة من الموضوع
   (تسامح قوية v8 نفسه)، شبيهة بالراوي (نسبة f0 بين
   0.72 و1.28، توافقية >=0.58، ذروة >=5dB، ليست زائدة،
   ولا سبب اشتباه نغمة/توافقية)، ومدتها شاذة حصرًا:
   طويلة >1.25×وسيط الأقران بلا أي وسم اشتباه (تُقص
   ذيليًا عند الموضع إلى بداية+1.15×الأقران كقص
   decontaminate القائم، والأصل محفوظ في الدليل) أو
   شظية <=0.75ث و<0.35×الأقران (توضع كما هي موسومة
   شظية مراجعة). مدة عادية لا تُمس هنا (شأن v8).
2) حراس ضد الزائفة: ترتيب مراسي رتيب بين الجارين،
   لا تداخل بعد القص مع موضوع، لا منافس بحجمها قرب
   الخانة (حارس v8 نفسه)، وسطر أو مرساة أسقطتها حراس
   v7/v9/v10/v11 لا تُسترد أبدًا (لا نقض لقرار حارس).
3) قبول تدقيق محدود: الإضافة تُقبل فقط إن لم تزد نقاط
   تدقيق الحادي عشر عن +2 (شذوذها المعلن وحده)، ولم
   تُنشئ مشتبه LOO جديدًا، وكل شذوذ جديد يذكر السطر
   المضاف نفسه. بلا إضافة يبقى ناتج الحادي عشر حرفيًا،
   ونقاطه تُبلَّغ كما هي بلا إعفاء.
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

SLOT_TOL_S = 0.85
LONG_MIN_FRAC = 1.25
TAIL_TRIM_FRAC = 1.15
FRAG_MAX_S = 0.75
FRAG_MAX_FRAC = 0.35
F0_RATIO_LO = 0.72
F0_RATIO_HI = 1.28
HARM_MIN = 0.58
PEAK_MIN = 5.0
RECOVER_CAP = 4
MIN_CORE = 4
POINTS_ALLOW = 2

_c11 = None


def _c11mod():
    global _c11
    if _c11 is None:
        spec = importlib.util.spec_from_file_location(
            "slip13_c11", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-حادي-عشر.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip13_c11"] = m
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
    """صنف شذوذ المدة أو None إن لم تكن قابلة للاسترداد."""
    if peer <= 0 or z.get("split_piece"):
        return None
    if c7._extra_suspect(z):
        return None
    reasons = z.get("suspect_reasons") or []
    if any("f0" in r or "توافقية" in r for r in reasons):
        return None
    f0r = _f0_ratio(z)
    if f0r is None or not (F0_RATIO_LO <= f0r <= F0_RATIO_HI):
        return None
    if _harm(z) < HARM_MIN or _peak(z) < PEAK_MIN:
        return None
    d = _dur(z)
    if d > LONG_MIN_FRAC * peer:
        if z.get("rescued_suspect") or z.get("event_suspect"):
            return None
        return "long_tail_merged"
    if d <= FRAG_MAX_S and d < FRAG_MAX_FRAC * peer:
        return "short_fragment"
    return None


def recover_anomalous_v13(pairs, pool, n_lines, dur,
                          samples=None, sr=SR,
                          excluded_lines=(), excluded_anchors=(),
                          v11_dropped=None, v10_dropped=None):
    """استرداد سطور مفقودة من مراسي شاذة المدة (مبادئ 1-3).

    يرجع (pairs, pool2, added, trims) حيث pool2 نسخة قد
    تحمل قصًا ذيليًا لمرساة طويلة مستردة، وadded قائمة
    dicts بدليل كل استرداد. بلا استرداد يرجع pairs كما هي
    وpool الأصلية نفسها.
    """
    c11, _c10, _c9, c8, c7, _c2 = _chain()
    cur = sorted(pairs)
    added = []
    trims = []
    pool2 = list(pool)
    if len(cur) < MIN_CORE:
        return cur, pool, added, trims
    excl_lines = set(excluded_lines)
    excl_anchors = set(excluded_anchors)

    def audit(pairs_, pool_):
        return c11.verify_slip_v11(
            pairs_, pool_, n_lines, dur, samples, sr,
            dropped=v11_dropped, v10_dropped=v10_dropped)

    for _round in range(RECOVER_CAP):
        placed = {i for i, _j in cur}
        used = {j for _i, j in cur}
        cands = []
        for i in range(n_lines):
            if i in placed or i in excl_lines:
                continue
            slot = c8.slot_prediction(i, cur, pool2, n_lines, dur)
            if slot is None:
                continue
            peer = c7._peer_median_dur(cur, pool2, i)
            for j, z in enumerate(pool2):
                if j in used or j in excl_anchors:
                    continue
                cls = _classify(z, peer, c7)
                if cls is None:
                    continue
                dist = abs(float(z["start"]) - slot)
                if dist > SLOT_TOL_S:
                    continue
                if not c8._no_rival(i, j, slot, dist, cur, pool2):
                    continue
                prev = [(k, m) for k, m in cur if k < i]
                nxt = [(k, m) for k, m in cur if k > i]
                if prev and j <= max(m for _k, m in prev):
                    continue
                if nxt and j >= min(m for _k, m in nxt):
                    continue
                start = float(z["start"])
                end = float(z["end"])
                if cls == "long_tail_merged":
                    end = start + TAIL_TRIM_FRAC * peer
                if prev:
                    pe = float(pool2[prev[-1][1]]["end"])
                    if start < pe - 0.3:
                        continue
                if nxt:
                    ns = float(pool2[nxt[0][1]]["start"])
                    if end > ns + 0.3 or start >= ns:
                        continue
                if any(start < float(pool2[m]["end"]) - 0.3
                       and end > float(pool2[m]["start"]) + 0.3
                       for _k, m in cur):
                    continue
                cands.append((dist, i, j, cls, peer, slot))
        if not cands:
            break
        audit_cur = audit(cur, pool2)
        points_cur = audit_cur.get("points", 0)
        loo_cur = {s["line"]
                   for s in audit_cur.get("loo_suspects") or []}
        anom_cur = set(audit_cur.get("anomalies") or [])
        progressed = False
        for dist, i, j, cls, peer, slot in sorted(cands):
            trial_pool = list(pool2)
            z = dict(pool2[j])
            trim = None
            if cls == "long_tail_merged":
                new_end = round(
                    float(z["start"]) + TAIL_TRIM_FRAC * peer, 3)
                trim = {"line": i, "kind": "v13_tail_merged_trim",
                        "from": [round(float(z["start"]), 3),
                                 round(float(z["end"]), 3)],
                        "to": [round(float(z["start"]), 3),
                               new_end]}
                z["original_start"] = round(float(z["start"]), 3)
                z["original_end"] = round(float(z["end"]), 3)
                z["end"] = new_end
                z["decontaminated"] = "v13_tail_merged_trim"
            else:
                z["recovered_fragment"] = True
            trial_pool[j] = z
            trial = sorted(cur + [(i, j)])
            a = audit(trial, trial_pool)
            loo_trial = {s["line"]
                         for s in a.get("loo_suspects") or []}
            new_anom = [x for x in (a.get("anomalies") or [])
                        if x not in anom_cur]
            if a.get("points", 0) > points_cur + POINTS_ALLOW:
                continue
            if loo_trial - loo_cur or i in loo_trial:
                continue
            if any(("سطر %d" % i) not in x for x in new_anom):
                continue
            cur = trial
            pool2 = trial_pool
            if trim:
                trims.append(trim)
            added.append({
                "line": i, "anchor": j, "class": cls,
                "slot_dist_s": round(dist, 3),
                "slot_s": round(slot, 3),
                "dur_ratio": round(_dur(pool[j]) / peer, 3),
                "f0_ratio": _f0_ratio(pool[j]),
                "harmonicity": round(_harm(pool[j]), 3),
                "points_before": points_cur,
                "points_after": a.get("points", 0)})
            progressed = True
            break
        if not progressed:
            break
    if not added:
        return sorted(pairs), pool, [], []
    return cur, pool2, added, trims


def verify_slip_v13(pairs, pool, n_lines, dur,
                    samples=None, sr=SR, dur_expect=None,
                    added=None, v11_dropped=None,
                    v10_dropped=None):
    """تدقيق الحادي عشر كما هو + دليل الاسترداد، بلا إعفاء."""
    audit = dict(_c11mod().verify_slip_v11(
        pairs, pool, n_lines, dur, samples, sr, dur_expect,
        dropped=v11_dropped, v10_dropped=v10_dropped))
    audit["anomalous_recovered"] = added or []
    if added:
        audit.setdefault("soft_notes", []).append(
            "استرداد شاذ المدة %s: بداية عند الخانة شبيهة "
            "بالراوي، طويلة مقصوصة ذيليًا أو شظية موسومة، "
            "نقاط مبلغة كما هي ومراجعة بشرية"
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


def align_slip_later13(lines, samples, sr=SR):
    c11, _c10, _c9, _c8, _c7, c2 = _chain()
    words, meta = c11.align_slip_later11(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later13"
    meta["method"] = ("slip_v11_plus_anomalous_duration_"
                      "slot_recovery")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_v13_action"] = "prev11_rejected_unchanged"
        meta["slip_v13_added"] = []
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
        meta["slip_v13_action"] = "no_missing_or_core_unchanged"
        meta["slip_v13_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later13"
        return words, meta
    excl_lines, excl_anchors = _excluded(meta)
    cur, pool2, added, trims = recover_anomalous_v13(
        pairs, pool, n, dur, x, sr,
        excluded_lines=excl_lines,
        excluded_anchors=excl_anchors,
        v11_dropped=meta.get("slip_v11_dropped"),
        v10_dropped=meta.get("slip_v10_dropped"))
    if not added or cur == sorted(pairs):
        meta["slip_v13_action"] = "unchanged_from_v11"
        meta["slip_v13_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later13"
        return words, meta
    audit = verify_slip_v13(
        cur, pool2, n, dur, x, sr, added=added,
        v11_dropped=meta.get("slip_v11_dropped"),
        v10_dropped=meta.get("slip_v10_dropped"))
    action = str(meta.get("slip_action") or "v11") \
        + "+v13_anomalous_slot_add%s" % (
            [d["line"] for d in added],)
    all_trims = list(meta.get("slip_trims") or []) + trims
    words2, meta2 = c2._accept(
        meta, cur, pool2, norm, normal_idx, action,
        all_trims, audit)
    meta2 = dict(meta2)
    meta2["candidate"] = "absolute_slip_later13"
    meta2["method"] = meta["method"]
    meta2["whisper_detection_claim"] = False
    meta2["slip_v13_action"] = action
    meta2["slip_v13_added"] = added
    meta2["slip_v11_dropped"] = meta.get("slip_v11_dropped") or []
    meta2["slip_v10_dropped"] = meta.get("slip_v10_dropped") or []
    meta2["slip_audit"] = audit
    for w in words2:
        w["source"] = "absolute_slip_later13"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta2["note"] = ("انزلاق v13 فوق v11: استرداد شاذ المدة "
                     "%s عند الخانة؛ همس unplaced بلا ادعاء "
                     "كشف" % (added,))
    return words2, meta2


def select_vad_slip_later13(samples, sr=SR):
    sel = dict(_c11mod().select_vad_slip_later11(samples, sr))
    sel["candidate"] = "absolute_slip_later13"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later13(samples, sr=SR, sel=None):
    spans, meta = _c11mod().propose_silence_cuts_slip_later11(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later13"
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
        spans, sel = propose_silence_cuts_slip_later13(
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
