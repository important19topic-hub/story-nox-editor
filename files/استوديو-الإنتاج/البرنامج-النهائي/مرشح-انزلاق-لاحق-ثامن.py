#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مرشح انزلاق لاحق ثامن — استكمال لاحق فوق الناتج النهائي.

ضعف السابع/السادس المقاس على مكشوفاتهما (كلام 23/30 وشامل
10/12 في محتجزة السابع المكشوفة الآن، وأقصى 0.949): حالات
فاشلة بموضوع ناقص (4/6 أو 9/12) رغم وجود مرساة قوية كاملة
غير مستخدمة عند خانة السطر المفقود تمامًا (نظيفة/محجوبة:
مدة ~3.2ث وتوافقية 0.83-0.89 وذروة عالية وبداية على الحقيقة
ضمن 0.1ث). لماذا تُترك؟ استكمال السابع للمراسي الحدّية فقط
(زائدة/منقذة/قصيرة) بافتراض أن السادس أكمل القوية، واستكمال
السادس يعمل داخل مسارات تعيين بعينها قبل إسقاط المشتبهين،
فمن أُسقط في مسار drop_suspect لا يُعاد النظر فيه أبدًا؛
وشرط قبول الإضافة تدقيق كامل النقاط صفر رغم أن الناتج
المقبول نفسه جزئي بنقاط >0 في الحالات المحتاجة، وتسامح
الخانة 0.40ث أضيق من خطأ نموذج الشبكة الخطية نفسه حين
تتفاوت فواصل السطور (خطأ خانة ~0.6ث منهجي في المنتصف).

مبادئ عامة (لا حفظ حالة ولا بذرة ولا ضبط على محتجزة):
1) استكمال لاحق فوق ناتج السابع النهائي أيًا كان مساره:
   سطر مفقود يُملأ بمرساة غير مستخدمة قوية كاملة (مدة
   0.72-1.45×وسيط الأقران، توافقية >=0.58، ذروة >=7dB،
   ليست زائدة/منقذة/حدثًا) أو حدّية مؤيدة بشروط السابع
   نفسها، بسقف 4 إضافات وترتيب/تداخل سليمين وبلا منافس
   بحجمها قرب الخانة.
2) تنبؤ خانة محلي وتسامح متدرج بقوة المرساة: الخانة
   تُتنبأ باستيفاء الجارين الموضوعين الأقرب (أو استقراء
   بخطوة وسيطة من جهة واحدة) لا بالشبكة الخطية وحدها؛
   تسامح القوية الكاملة 0.85ث لأن انحرافها خطأ نموذج
   غالبًا ومدتها الكاملة تميزها عن الزائفة القصيرة،
   وتسامح الحدّية 0.40ث كما في السابع.
3) قبول نسبي لا كمال مطلق: الإضافة تُقبل فقط إن لم
   تُفاقم نقاط تدقيق v8 عن نقاط الناتج الحالي ولم تُنشئ
   مشتبه قصير-منحرف LOO جديدًا؛ فلا يُشترط صفر نقاط
   على ناتج جزئي مقبول أصلًا، ولا يُسمح بتدهور صامت.
   وتدقيق v8 = v7 + إعفاء خانة محلية: ضعف/انحراف LOO
   عن الشبكة الخطية يُعفى فقط إن حاذت المرساة خانة
   جاريها المحلية بتسامح صنفها وبلا منافس وبقوة
   توافقية/ذروة/مدة، وضعف توافقية لا يُعفى أبدًا.
   إن لم تتغير الأزواج يبقى ناتج السابع حرفيًا.
همس unplaced بلا ادعاء كشف، اقتراحات فقط
auto_delete/auto_apply=False، لا حذف آلي ولا B-roll ولا
نشر ولا مدفوع ولا ثري دي، ولا فرض افتراضي؛ إن نجحت
بوابته بتحسن محتجزة مثبت فـ --opt-in صريح فقط بقرار
المنسق، وإن فشلت أو لم يثبت تحسن يُوثَّق ولا يُوصى به.

تحسين زمن فقط (لا تغيير قرار): بوابته الأولى فشلت 20/21
ببند الزمن وحده (62.62ث>60ث). التشخيص بالقياس: سلسلة
السابع تعيد حساب frame_features للإطارات نفسها ~122 ألف
مرة في حالة شاملة واحدة (تدقيق/إزالة تلوث متكررة بنوافذ
متداخلة) بينما الإطارات الفريدة ~3.4 ألف. لذا تُركَّب
هنا ذاكرة إطارات دقيقة على نسخة الثالث داخل سلسلة هذا
المرشح وحده: نفس الحساب حرفيًا (نافذة Hann نفسها وFFT
نفسه) يُعاد استعمال نتيجته للمصفوفة نفسها وموضع الإطار
نفسه، وتُفرَّغ الذاكرة عند كل استدعاء علوي فلا تعيش عبر
مصفوفات مختلفة ولا تتأثر بتعديل لاحق للمصفوفة. لا عتبة
ولا ترتيب ولا قرار تغيّر؛ التكافؤ يُفحص ناتجًا حرفيًا
مقابل النسخة قبل التحسين على حالات مكشوفة.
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

STRONG_TOL_S = 0.85
STRONG_MIN_FRAC = 0.72
STRONG_MAX_FRAC = 1.45
STRONG_HARM_MIN = 0.58
STRONG_PEAK_MIN = 7.0
RIVAL_MARGIN_S = 0.35
SLOT_CAP = 4
MIN_CORE = 4

_c7 = None

# ذاكرة إطارات دقيقة (تحسين زمن فقط): مفتاحها هوية المصفوفة
# نفسها ومعدل العينة وموضع بداية الإطار، وقيمتها نتيجة حساب
# الثالث حرفيًا مع مرجع للمصفوفة يمنع إعادة استعمال هويتها.
_FRAME_CACHE = {}
_HANN_CACHE = {}
_FRAME_CACHE_CAP = 60000


def _cached_frame_features(c3, samples, sr, a, b):
    """frame_features الثالث نفسه مع إعادة استعمال الإطار.

    كل إطار يُحسب بالصيغة الأصلية حرفيًا أول مرة (متوسط،
    RMS، Hann، rfft/irfft، lag/harm/f0)؛ التكرار اللاحق
    للمصفوفة والموضع نفسيهما يرجع التuple نفسه، فلا تتغير
    أي قيمة ولا قرار. المصفوفة تُعامل ثابتة أثناء الاستدعاء
    العلوي الواحد، والذاكرة تُفرَّغ عند كل استدعاء علوي.
    """
    x = np.asarray(samples, dtype=np.float64)
    win = int(c3.FRAME_S * sr)
    hop = int(c3.HOP_S * sr)
    out = []
    start_i = max(0, int(a * sr))
    end_i = min(len(x), int(b * sr))
    lo_lag = int(sr / 260.0)
    hi_lag = int(sr / 70.0)
    nfft = 1
    while nfft < 2 * win:
        nfft *= 2
    hann = _HANN_CACHE.get(win)
    if hann is None:
        hann = np.hanning(win)
        _HANN_CACHE[win] = hann
    i = start_i
    while i + win <= end_i:
        key = (id(x), sr, i)
        hit = _FRAME_CACHE.get(key)
        if hit is not None and hit[0] is x:
            out.append(hit[1])
        else:
            seg = x[i:i + win]
            seg = seg - seg.mean()
            rms = float(np.sqrt(np.mean(seg ** 2))) + 1e-12
            spec = np.fft.rfft(seg * hann, nfft)
            ac = np.fft.irfft(
                spec * np.conj(spec), nfft)[:hi_lag + 1]
            if ac[0] > 1e-12:
                lag = lo_lag + int(
                    np.argmax(ac[lo_lag:hi_lag + 1]))
                harm = float(ac[lag] / ac[0])
                f0 = sr / lag
            else:
                harm, f0 = 0.0, 0.0
            frame = (i / sr, 20.0 * math.log10(rms), f0, harm)
            if len(_FRAME_CACHE) >= _FRAME_CACHE_CAP:
                _FRAME_CACHE.clear()
            _FRAME_CACHE[key] = (x, frame)
            out.append(frame)
        i += hop
    return out


def _install_frame_cache(c7):
    """تركيب الذاكرة على نسخة الثالث في سلسلة هذا المرشح فقط."""
    c3 = c7._c6mod()._c5mod()._c4mod()._c3mod()
    if getattr(c3, "_slip8_frame_cache_installed", False):
        return
    c3._slip8_frame_features_original = c3.frame_features
    c3.frame_features = (
        lambda samples, sr, a, b:
        _cached_frame_features(c3, samples, sr, a, b))
    c3._slip8_frame_cache_installed = True


def _c7mod():
    global _c7
    if _c7 is None:
        spec = importlib.util.spec_from_file_location(
            "slip8_c7", os.path.join(
                HERE, "مرشح-انزلاق-لاحق-سابع.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["slip8_c7"] = m
        spec.loader.exec_module(m)
        _install_frame_cache(m)
        _c7 = m
    return _c7


def _dur(z):
    return float(z["end"]) - float(z["start"])


def _harm(z):
    return float((z.get("features") or {}).get(
        "harmonicity") or 0.0)


def _peak(z):
    return float(z.get("peak_excess_db") or 0.0)


def slot_prediction(i, pairs, pool, n_lines, dur):
    """تنبؤ خانة محلي: استيفاء جارين أو استقراء بخطوة وسيطة."""
    pairs = sorted(pairs)
    if not pairs:
        return None
    before = [(k, m) for k, m in pairs if k < i]
    after = [(k, m) for k, m in pairs if k > i]
    if before and after:
        (a, ja), (b, jb) = before[-1], after[0]
        sa, sb = float(pool[ja]["start"]), float(pool[jb]["start"])
        return sa + (sb - sa) * (i - a) / (b - a)
    steps = []
    for (a, ja), (b, jb) in zip(pairs, pairs[1:]):
        if b > a:
            steps.append((float(pool[jb]["start"])
                          - float(pool[ja]["start"])) / (b - a))
    step = float(statistics.median(steps)) if steps \
        else dur / max(n_lines, 1)
    ref = dur / max(n_lines, 1)
    if not (ref > 0 and 0.70 <= step / ref <= 1.30):
        return None
    if before:
        a, ja = before[-1]
        return float(pool[ja]["start"]) + (i - a) * step
    b, jb = after[0]
    return float(pool[jb]["start"]) - (b - i) * step


def _is_strong_full(z, peer):
    return (peer > 0
            and STRONG_MIN_FRAC * peer <= _dur(z)
            <= STRONG_MAX_FRAC * peer
            and _harm(z) >= STRONG_HARM_MIN
            and _peak(z) >= STRONG_PEAK_MIN
            and not _c7mod()._extra_suspect(z)
            and not z.get("rescued_suspect")
            and not z.get("event_suspect"))


def _no_rival(i, j, slot, dist, pairs, pool):
    z = pool[j]
    used = {m for _k, m in pairs}
    for jj, zz in enumerate(pool):
        if jj == j or jj in used:
            continue
        if _dur(zz) < 0.8 * _dur(z):
            continue
        if _harm(zz) < STRONG_HARM_MIN:
            continue
        if abs(float(zz["start"]) - slot) <= dist + RIVAL_MARGIN_S \
                and abs(float(zz["start"])
                        - float(z["start"])) > 0.30:
            return False
    return True


def _local_corroborated(i, pairs, pool, n_lines, dur):
    """محاذاة خانة محلية بتسامح الصنف وبلا منافس (مبدأ 3)."""
    c7 = _c7mod()
    pair_map = dict(pairs)
    if i not in pair_map:
        return False
    others = [(k, m) for k, m in sorted(pairs) if k != i]
    if len(others) < MIN_CORE:
        return False
    slot = slot_prediction(i, others, pool, n_lines, dur)
    if slot is None:
        return False
    z = pool[pair_map[i]]
    dist = abs(float(z["start"]) - slot)
    peer = c7._peer_median_dur(pairs, pool, i)
    if _is_strong_full(z, peer):
        tol = STRONG_TOL_S
    elif _dur(z) >= max(c7.SLOT_MIN_DUR_S,
                         c7.SLOT_MIN_FRAC * peer) \
            and _harm(z) >= c7.SLOT_HARM_MIN \
            and _peak(z) >= c7.SLOT_PEAK_MIN:
        tol = c7.SLOT_TOL_S
    else:
        return False
    return dist <= tol and _no_rival(
        i, pair_map[i], slot, dist, pairs, pool)


def verify_slip_v8(pairs, pool, n_lines, dur,
                   samples=None, sr=SR, dur_expect=None):
    """تدقيق v7 + إعفاء ضعف/LOO محاذٍ لخانته المحلية فقط."""
    audit = dict(_c7mod().verify_slip_v7(
        pairs, pool, n_lines, dur, samples, sr, dur_expect))
    audit["anomalies"] = list(audit.get("anomalies") or [])
    forgiven = []
    for w in list(audit.get("weak_chosen") or []):
        if len(forgiven) >= SLOT_CAP:
            break
        i = w["line"]
        reasons = "،".join(w.get("reasons") or [])
        if "توافقية" in reasons:
            continue
        if _local_corroborated(i, pairs, pool, n_lines, dur):
            forgiven.append(i)
    loo = list(audit.get("loo_suspects") or [])
    loo_forgiven = [s["line"] for s in loo
                    if _local_corroborated(
                        s["line"], pairs, pool, n_lines, dur)]
    if forgiven:
        audit["anomalies"] = [
            a for a in audit["anomalies"]
            if not any(a.startswith("مرساة ضعيفة لسطر %d:" % i)
                       for i in forgiven)]
        audit["points"] = max(
            0, audit.get("points", 0) - 2 * len(forgiven))
    if loo_forgiven:
        audit["loo_suspects"] = [
            s for s in loo if s["line"] not in loo_forgiven]
        audit["anomalies"] = [
            a for a in audit["anomalies"]
            if not any(a.startswith(
                "قصير منحرف ببقية ترك-واحد سطر %d:" % i)
                for i in loo_forgiven)]
        audit["points"] = max(
            0, audit.get("points", 0) - 2 * len(loo_forgiven))
    audit["local_slot_forgiven"] = forgiven
    audit["local_loo_forgiven"] = loo_forgiven
    if forgiven or loo_forgiven:
        audit.setdefault("soft_notes", []).append(
            "خانة محلية مؤيدة %s وLOO معفى محليًا %s: محاذاة "
            "جارين وبلا منافس، ثقة أقل ومراجعة"
            % (forgiven, loo_forgiven))
        if audit["points"] == 0:
            audit["first_anomaly_line"] = None
    audit["hard_fail"] = audit.get("points", 0) > 0
    audit["passed"] = audit.get("points", 0) == 0
    return audit


def slot_complete_v8(pairs, pool, n_lines, dur,
                     samples=None, sr=SR, dur_expect=None):
    """إضافات لاحقة فوق الناتج النهائي بقبول نسبي (مبادئ 1-3)."""
    c7 = _c7mod()
    cur = sorted(pairs)
    added = []
    if len(cur) < MIN_CORE:
        return cur, added
    for _round in range(SLOT_CAP):
        placed = {i for i, _j in cur}
        used = {j for _i, j in cur}
        cands = []
        for i in range(n_lines):
            if i in placed:
                continue
            slot = slot_prediction(i, cur, pool, n_lines, dur)
            if slot is None:
                continue
            peer = c7._peer_median_dur(cur, pool, i)
            for j, z in enumerate(pool):
                if j in used:
                    continue
                dist = abs(float(z["start"]) - slot)
                strong = _is_strong_full(z, peer)
                if strong:
                    if dist > STRONG_TOL_S:
                        continue
                    if not _no_rival(i, j, slot, dist, cur, pool):
                        continue
                    cls = 0
                else:
                    # حدّية مؤيدة بشروط السابع (مدة/توافقية/
                    # ذروة/تفرد) لكن عن الخانة المحلية لا
                    # الشبكة الخطية، بتسامحها الأضيق نفسه
                    marginal = c7._extra_suspect(z) \
                        or bool(z.get("rescued_suspect")) \
                        or (peer > 0 and _dur(z) < 0.65 * peer)
                    if not marginal or dist > c7.SLOT_TOL_S:
                        continue
                    if _dur(z) < max(c7.SLOT_MIN_DUR_S,
                                     c7.SLOT_MIN_FRAC * peer) \
                            or _harm(z) < c7.SLOT_HARM_MIN \
                            or _peak(z) < c7.SLOT_PEAK_MIN:
                        continue
                    if not _no_rival(i, j, slot, dist, cur, pool):
                        continue
                    cls = 1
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
                cands.append((cls, dist, i, j))
        if not cands:
            break
        audit_cur = verify_slip_v8(cur, pool, n_lines, dur,
                                   samples, sr, dur_expect)
        points_cur = audit_cur.get("points", 0)
        loo_cur = {s["line"]
                   for s in audit_cur.get("loo_suspects") or []}
        progressed = False
        for _cls, _dist, i, j in sorted(cands):
            trial = sorted(cur + [(i, j)])
            audit = verify_slip_v8(trial, pool, n_lines, dur,
                                   samples, sr, dur_expect)
            loo_trial = {s["line"]
                         for s in audit.get("loo_suspects") or []}
            if audit.get("points", 0) <= points_cur \
                    and not (loo_trial - loo_cur) \
                    and i not in loo_trial:
                cur = trial
                added.append(i)
                progressed = True
                break
        if not progressed:
            break
    return cur, added


def align_slip_later8(lines, samples, sr=SR):
    _FRAME_CACHE.clear()
    c7 = _c7mod()
    c6 = c7._c6mod()
    c2 = c6._c5mod()._c4mod()._c3mod()._c2mod()
    words, meta = c7.align_slip_later7(lines, samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later8"
    meta["method"] = ("slip_v7_plus_posthoc_strong_slot_"
                      "completion_local_prediction_relative_audit")
    meta["whisper_detection_claim"] = False
    if meta.get("alignment_rejected") or not words:
        meta["slip_v8_action"] = "prev7_rejected_unchanged"
        meta["slip_v8_added"] = []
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
        meta["slip_v8_action"] = "insufficient_core_unchanged"
        meta["slip_v8_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later8"
        return words, meta
    cur, added = slot_complete_v8(pairs, pool, n, dur, x, sr)
    if not added or cur == sorted(pairs):
        meta["slip_v8_action"] = "unchanged_from_v7"
        meta["slip_v8_added"] = []
        for w in words:
            w["source"] = "absolute_slip_later8"
        return words, meta
    audit = verify_slip_v8(cur, pool, n, dur, x, sr)
    action = str(meta.get("slip_action") or "v7") \
        + "+v8_posthoc_slot_add%s" % (added,)
    words2, meta2 = c2._accept(
        meta, cur, pool, norm, normal_idx, action,
        meta.get("slip_trims") or [], audit)
    meta2 = dict(meta2)
    meta2["candidate"] = "absolute_slip_later8"
    meta2["method"] = meta["method"]
    meta2["whisper_detection_claim"] = False
    meta2["slip_v8_action"] = action
    meta2["slip_v8_added"] = added
    meta2["slip_audit"] = audit
    for w in words2:
        w["source"] = "absolute_slip_later8"
        w["auto_delete"] = False
        w["auto_apply"] = False
    meta2["note"] = ("انزلاق v8 فوق v7: استكمال لاحق قوي/حدّي "
                     "بخانة محلية وقبول نسبي %s؛ همس unplaced "
                     "بلا ادعاء كشف" % (added,))
    return words2, meta2


def select_vad_slip_later8(samples, sr=SR):
    _FRAME_CACHE.clear()
    sel = dict(_c7mod().select_vad_slip_later7(samples, sr))
    sel["candidate"] = "absolute_slip_later8"
    sel["whisper_detection_claim"] = False
    sel["auto_delete"] = False
    sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    sel["proposals_only"] = True
    return sel


def propose_silence_cuts_slip_later8(samples, sr=SR, sel=None):
    _FRAME_CACHE.clear()
    spans, meta = _c7mod().propose_silence_cuts_slip_later7(
        samples, sr)
    meta = dict(meta)
    meta["candidate"] = "absolute_slip_later8"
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
        spans, sel = propose_silence_cuts_slip_later8(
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
