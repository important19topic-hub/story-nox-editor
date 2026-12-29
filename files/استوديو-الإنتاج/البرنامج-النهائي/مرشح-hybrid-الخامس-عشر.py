#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-الخامس-عشر.py — مرشح خامس عشر فوق الرابع عشر.
يعالج فشل بوابة الرابع عشر المحتجزة المكشوفة الوحيد
(29/30): محاذاة خطط MAE أسوأ 0.1007 > 0.10 موروثة،
بينما الأزواج/الخطط/الصمت كاملة. الأزواج والمحاولات
والصمت وVAD تفويض حرفي للرابع عشر، فلا كسر لمو X
القصصي ولا حراس قرابة/لون/طقس/مكان ولا أكل صمت.

تشخيص عام (لا حفظ بذور/خطط مكشوفة): على خطط بوابتي
الثالث عشر والرابع عشر المكشوفتين حدود الجمل شبه كاملة
والخطأ توزيع داخلي للكلمات. اختيار السابع التسلسلي
يخلط مرشحين مترابطين (Gi نسخة حارس بمراسٍ جزر، وV/Vh
عائلة تدفق واحدة) ويعاقب الانحراف عن إجماع يضم الأضعف،
فجاء أسوأ من أفضل مرشحيه (صومعة مكشوفة: اختيار 0.1007
مقابل حارس/هجين 0.0887). المبدأ: متوسط مقلّم لكل كلمة
من أربع عائلات مستقلة نسبيًا — حارس خام/منظّف G، تدفق
جزيرة هجين Vh، تدفق جزيرة صرف V، وDP أنوية مقاطع داخل
امتداد جملة الرابع عشر — يُحذف الأعلى والأدنى لكل كلمة
ويُتوسط الوسطيان، فيُرفض شذوذ عائلة واحدة بلا اختيار
جملة-جملة بدرجة إجماع ملوثة بالمترابطين. على المكشوفة
الثماني: متوسط MAE ‏0.0621←0.0576 وأسوأ 0.1007←0.0830
وwithin100 ‏0.786←0.793 (قياس تطوير مكشوف، والحكم
لبوابة محتجزة جديدة تمامًا).

حراس أمان: التجميع فقط لسكربت عادي بلا مراسٍ وبلا
أسطر همس معلنة وأرضية غير خطرة ومحاذاة رابع عشر غير
مرفوضة؛ غير ذلك (مراسٍ/همس/ذروة/ضجيج/رفض) تفويض حرفي
للرابع عشر فلا تتغير المراسي ولا حالات الصوت. كل مرشح
يُتحقق من عدد كلماته ورتابة بداياته وقربه من الرابع
عشر، واتفاق العائلات (p90 انحراف عن الوسيط <= 0.25ث)
وإلا رجوع معلن للرابع عشر. إصلاح توقيت قائم بعد
التجميع ورتابة نهائية أو رجوع.

كل النواتج اقتراحات فقط auto_delete/auto_apply=False
وباعتماد بشري، لا حذف آلي ولا B-roll ولا ثري دي ولا
نشر ولا مدفوع. لا فرض افتراضي أبدًا حتى لو نجح بوابته
(بيانات مركبة)؛ الدمج --opt-in صريح فقط بمساعدة تذكر
نتيجة البوابة بصدق، وفاشل البوابة لا يُفرض من مركّب.
حدود: التجميع يضاعف كلفة المحاذاة تقريبًا (توليد
العائلات فوق محاذاة الرابع عشر)، وDP الأنوية داخل
امتداد جملة قد يخطئ إن كان الامتداد نفسه مدمجًا/منحرفًا،
والمتوسط المقلّم لا يصلح انهيارًا مشتركًا بين العائلات
(يحرسه الاتفاق/الرجوع لا يصلحه)، فورمانت مركب لا راوٍ
بشري موسوم، لا سماع بشري ولا فحص هاتف، غير جاهز
لاعتماد نشر.
واجهة: pair_similarity_fifteenth /
detect_retakes_fifteenth / propose_silence_fifteenth /
align_fifteenth / select_vad_fifteenth /
analyze_fifteenth / run_tests.
CLI: اختبار | محاولات <تفريغ.json> | صمت <wav>
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 16000
__all__ = ["pair_similarity_fifteenth",
           "detect_retakes_fifteenth",
           "propose_silence_fifteenth", "align_fifteenth",
           "select_vad_fifteenth", "analyze_fifteenth",
           "run_tests", "main"]

_CACHE = {}

# ثوابت معلنة (مبادئ عامة + مكشوفة فقط؛ الحكم لبوابة
# محتجزة جديدة تمامًا ببذور جديدة)
_NUC_PROMINENCE_DB = 0.5   # امتداد جملة معلوم الكلام
_NUC_MIN_DIST_FRAMES = 11  # 110ms حد أدنى لمقطع منطوق
_AGREE_P90_MAX_S = 0.25
_CAND_MEDDEV_MAX_S = 0.35


def _load(key, filename):
    if key not in _CACHE:
        spec = importlib.util.spec_from_file_location(
            key, os.path.join(HERE, filename))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _fourteenth():
    return _load("fifteenth_fourteenth",
                 "مرشح-hybrid-الرابع-عشر.py")


def _v3():
    return _load("fifteenth_v3", "تدريب-واقعي-أصعب.py")


# =====================================================================
# أزواج/محاولات/صمت/VAD: تفويض حرفي للرابع عشر (لا مس)
# =====================================================================
def pair_similarity_fifteenth(text_a, text_b):
    base = _fourteenth().pair_similarity_fourteenth(
        text_a, text_b)
    return {**base, "fifteenth_candidate": True,
            "component": "pair_similarity_fourteenth_delegated",
            "auto_delete": False, "auto_apply": False}


def detect_retakes_fifteenth(sentences, max_gap=6.0,
                             likely=0.55, review=0.42):
    det = _fourteenth().detect_retakes_fourteenth(
        sentences, max_gap=max_gap, likely=likely,
        review=review)
    for p in det["proposals"] + det["review_flags"]:
        p["fifteenth_candidate"] = True
        p["auto_delete"] = False
        p["auto_apply"] = False
        p["needs_human_approval"] = True
    return {**det, "fifteenth_candidate": True,
            "component": "detect_retakes_fourteenth_delegated",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_fifteenth(samples, sr=SR,
                              min_silence=0.9, keep=0.25):
    spans, meta = _fourteenth().propose_silence_fourteenth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    out = [{**s, "fifteenth_candidate": True,
            "auto_delete": False, "auto_apply": False}
           for s in spans]
    return out, {**meta, "fifteenth_candidate": True,
                 "component": "propose_silence_fourteenth"
                              "_delegated",
                 "auto_delete": False, "auto_apply": False}


def analyze_fifteenth(samples, sr=SR):
    info = dict(_fourteenth().analyze_fourteenth(samples, sr))
    info["fifteenth_candidate"] = True
    return info


def select_vad_fifteenth(samples, sr=SR):
    sel = dict(_fourteenth().select_vad_fourteenth(samples, sr))
    sel["candidate"] = "hybrid_fifteenth"
    sel["fifteenth_candidate"] = True
    sel["auto_delete"] = sel["auto_apply"] = False
    sel["needs_human_approval"] = True
    return sel


# =====================================================================
# محاذاة: متوسط مقلّم لأربع عائلات، بتفويض حرفي خارج شروط الأمان
# =====================================================================
def _letters(word):
    return max(1, len([c for c in word if c.isalpha()]))


def _syllables(word):
    return max(1.0, min(5.0, _letters(word) / 2.3))


def _nuclei_candidate(sentences, base_words, samples, sr=SR):
    """DP كلمات↔أنوية مقاطع داخل امتداد كل جملة من الرابع
    عشر. جملة بلا أنوية كافية تبقى كلماتها من الرابع عشر
    معلنة في meta، لا تخمين."""
    v3 = _v3()
    real = v3._realistic()
    cont = real._continuous()
    fix, v2 = cont._fix(), cont._v2()
    x = np.asarray(samples, dtype=np.float64)
    db, voiced, _vad = fix.compute_energy_and_voiced_probability(
        np.asarray(x, dtype=np.float32))
    env = np.convolve(db, np.ones(5) / 5, mode="same")
    nov = cont._novelty(cont._logmel(x, sr))
    onset = v2.spectral_flux_onset(x, sr)
    lf = cont._log_f0(x, sr)
    hop = 0.01
    out, kept = [], 0
    pos = 0
    for si, sent in enumerate(sentences):
        toks = sent.split()
        k = len(toks)
        ws = base_words[pos:pos + k]
        pos += k
        a, b = ws[0]["start"], ws[-1]["end"]
        ia, ib = int(a / hop), int(b / hop)
        cand = [i for i in range(max(2, ia),
                                 min(len(env) - 2, ib))
                if env[i] >= env[i - 1] and env[i] >= env[i + 1]
                and env[i] > env[i - 2] and env[i] > env[i + 2]]
        peaks = []
        for i in sorted(cand, key=lambda i: -env[i]):
            if any(abs(i - q) < _NUC_MIN_DIST_FRAMES
                   for q in peaks):
                continue
            lm = env[max(ia, i - 30):i + 1].min()
            rm = env[i:min(ib, i + 31)].min()
            if env[i] - max(lm, rm) >= _NUC_PROMINENCE_DB:
                peaks.append(i)
        peaks = sorted(peaks)
        if len(peaks) < k:
            kept += 1
            out += [dict(w) for w in ws]
            continue
        bnd = [int(round(a / hop))]
        bscore = [0.0]
        for j in range(1, len(peaks)):
            lo, hi = peaks[j - 1] + 3, peaks[j] - 3
            if hi <= lo:
                kk = (peaks[j - 1] + peaks[j]) // 2
            else:
                seg = nov[lo:hi] + 0.7 * onset[lo:hi] \
                    - 0.06 * (env[lo:hi] - env[lo:hi].min())
                kk = lo + int(np.argmax(seg))
            bnd.append(kk)
            jump = float(np.median(lf[kk + 2:kk + 7])
                         - np.median(lf[max(0, kk - 7):kk - 2])) \
                if kk + 7 < len(lf) else 0.0
            bscore.append(
                0.7 * float(onset[kk]) + 0.25 * float(nov[kk])
                + 1.4 * float(np.clip(jump / 0.05, -1.5, 1.5)))
        bnd.append(int(round(b / hop)))
        bscore.append(0.0)
        preds = np.array([_syllables(t) for t in toks], float)
        preds = preds * (len(peaks) / preds.sum())
        exp = preds / preds.sum() * (b - a)
        m = len(peaks)
        inf = float("inf")
        dp = {(0, 0): 0.0}
        back = {}
        for i in range(k + 1):
            for j in range(m + 1):
                cur = dp.get((i, j))
                if cur is None:
                    continue
                if j < m:  # تخطي نواة زائفة مكلف
                    c = cur + 3.0
                    if c < dp.get((i, j + 1), inf):
                        dp[(i, j + 1)] = c
                        back[(i, j + 1)] = ((i, j), 0)
                if i < k:
                    for mm in range(1, 7):
                        if j + mm > m:
                            break
                        dur = (bnd[j + mm] - bnd[j]) * hop
                        c = cur + 2.2 * (mm - preds[i]) ** 2 \
                            + (math.log(max(dur, 0.06)
                                        / max(exp[i], 0.06)) ** 2) \
                            - (bscore[j + mm] if j + mm < m
                               else 0.0)
                        if c < dp.get((i + 1, j + mm), inf):
                            dp[(i + 1, j + mm)] = c
                            back[(i + 1, j + mm)] = ((i, j), mm)
        if (k, m) not in dp:
            kept += 1
            out += [dict(w) for w in ws]
            continue
        spans, state = [], (k, m)
        while state != (0, 0):
            prev, mm = back[state]
            if mm:
                spans.append((bnd[prev[1]] * hop,
                              bnd[state[1]] * hop))
            state = prev
        spans.reverse()
        if len(spans) != k:
            kept += 1
            out += [dict(w) for w in ws]
            continue
        for i, tok in enumerate(toks):
            s, e = spans[i]
            out.append({"word": tok, "sent": si,
                        "start": round(float(s), 3),
                        "end": round(float(max(e, s + 0.05)), 3),
                        "confidence": 0.8,
                        "source": "sentence_nuclei_dp_fifteenth"})
    return out, {"nuclei_sentences_kept_base": kept,
                 "sentences": len(sentences)}


def align_fifteenth(lines, samples, anchors=None, sr=SR):
    x = np.asarray(samples, dtype=np.float64)
    base_words, base_meta = _fourteenth().align_fourteenth(
        lines, x, anchors=anchors, sr=sr)
    meta = {**base_meta, "fifteenth_candidate": True,
            "auto_delete": False, "auto_apply": False}

    def delegate(reason):
        return base_words, {
            **meta, "ensemble_applied": False,
            "ensemble_delegate_reason": reason,
            "component": "align_fourteenth_delegated"}

    if anchors:
        return delegate("مراسٍ خارجية: تفويض حرفي للرابع عشر")
    if isinstance(lines, str):
        sentences = [ln.strip() for ln in lines.splitlines()
                     if ln.strip()]
        script = lines
    elif isinstance(lines, (list, tuple)):
        if any(isinstance(ln, dict)
               and ln.get("kind") == "whisper" for ln in lines):
            return delegate("أسطر همس معلنة: تفويض حرفي")
        sentences = [ln.get("text", "") if isinstance(ln, dict)
                     else str(ln) for ln in lines]
        sentences = [s.strip() for s in sentences if s.strip()]
        script = "\n".join(sentences)
    else:
        return delegate("مدخل غير معروف: تفويض حرفي")
    if not sentences or not base_words \
            or base_meta.get("alignment_rejected"):
        return delegate("محاذاة رابع عشر مرفوضة/فارغة")
    script_words = script.split()
    if len(base_words) != len(script_words):
        return delegate("عدد كلمات الرابع عشر لا يطابق السكربت")
    try:
        info = analyze_fifteenth(x, sr)
    except Exception as exc:
        return delegate(f"فشل تحليل أرضية: {type(exc).__name__}")
    if info.get("unsafe_whisper_floor"):
        return delegate("أرضية احتكاك خطرة: تفويض حرفي")
    v3 = _v3()
    try:
        islands, _bursts, _im = v3.speech_islands(x, sr)
    except Exception as exc:
        return delegate(f"فشل جزر كلام: {type(exc).__name__}")
    if len(islands) < max(1, len(sentences) // 2):
        return delegate("جزر كلام أقل من نصف الجمل: تفويض حرفي")
    real = v3._realistic()
    cand, errors = {}, {}

    def add(name, fn):
        try:
            words = fn()
            if len(words) != len(script_words):
                errors[name] = (f"{len(words)} كلمة مقابل "
                                f"{len(script_words)}")
                return
            starts = [float(w["start"]) for w in words]
            if any(b2 <= a2 for a2, b2 in zip(starts, starts[1:])):
                errors[name] = "بدايات غير رتيبة"
                return
            dev = float(np.median(np.abs(
                np.array(starts)
                - np.array([w["start"] for w in base_words]))))
            if dev > _CAND_MEDDEV_MAX_S:
                errors[name] = f"انحراف وسيطي عن الرابع عشر {dev:.3f}"
                return
            cand[name] = words
        except Exception as exc:
            errors[name] = f"{type(exc).__name__}: {exc}"

    add("guard", lambda: real.align_with_guard(script, x)[0])
    add("flux_hybrid",
        lambda: v3.align_harder(script, x, sr=sr,
                                mode="hybrid")[0])
    add("flux", lambda: v3.align_harder(script, x, sr=sr)[0])
    nuc_meta = {}
    def _nuc():
        words, nm = _nuclei_candidate(sentences, base_words, x, sr)
        nuc_meta.update(nm)
        return words
    add("sentence_nuclei", _nuc)
    if len(cand) < 4:
        return delegate(f"عائلات متاحة {sorted(cand)} فقط: {errors}")
    starts_arr = np.array([[float(w["start"]) for w in cand[n]]
                           for n in cand])
    med = np.median(starts_arr, axis=0)
    agree_p90 = float(np.percentile(
        np.abs(starts_arr - med), 90))
    if agree_p90 > _AGREE_P90_MAX_S:
        return delegate(
            f"اتفاق عائلات ضعيف p90={agree_p90:.3f}ث: رجوع آمن")
    words = []
    pos = 0
    sent_of = []
    for si, sent in enumerate(sentences):
        sent_of += [si] * len(sent.split())
    for i, tok in enumerate(script_words):
        ss = sorted(float(cand[n][i]["start"]) for n in cand)
        ee = sorted(float(cand[n][i]["end"]) for n in cand)
        words.append({
            "word": tok, "sent": sent_of[i], "kind": "normal",
            "start": round(float(np.mean(ss[1:-1])), 3),
            "end": round(float(np.mean(ee[1:-1])), 3),
            "confidence": 0.85,
            "source": "trimmed_mean_4families_fifteenth"})
    try:
        words, repair = real._continuous()._spliced() \
            .repair_word_timing(words, duration=len(x) / sr)
    except Exception as exc:
        return delegate(f"فشل إصلاح توقيت: {type(exc).__name__}")
    starts = [w["start"] for w in words]
    if any(b2 <= a2 for a2, b2 in zip(starts, starts[1:])):
        return delegate("بدايات غير رتيبة بعد التجميع")
    return words, {
        **meta, "ensemble_applied": True,
        "method": str(base_meta.get("method", ""))
                  + "+fifteenth_trimmed_mean_4families",
        "component": "align_fourteenth+trimmed_mean_"
                     "guard_fluxhybrid_flux_sentencenuclei",
        "ensemble_candidates": sorted(cand),
        "ensemble_candidate_errors": errors,
        "ensemble_agree_p90_s": round(agree_p90, 4),
        "nuclei_meta": nuc_meta,
        "timing_repair_fifteenth": repair,
        "whisper_detection_claim": False,
        "needs_human_approval": True, "proposals_only": True}


# =====================================================================
# اختبارات ذاتية على بيانات مكشوفة فقط
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    def sents(rows):
        return [{"start": i * 3.0, "end": i * 3.0 + 2.0,
                 "text": t} for i, t in enumerate(rows)]

    # أزواج/محاولات مفوّضة: سكن يصلح ومو X/قرابة/لون/طقس تحرس
    h = pair_similarity_fifteenth(
        "لقيت كوخا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي")
    chk("dwelling_pair_kept", h["score"] >= 0.55
        and not h["auto_delete"], h)
    for a, b in (
            ("كنت أظن الصوت من السطح",
             "طلع الصوت من القبو مو من السطح"),
            ("ناديت ابن عمي من عند الحظيرة",
             "ناديت ابن خالي من عند الحظيرة"),
            ("كان لون باب المشغل كحلي",
             "كان لون باب المشغل زيتي"),
            ("كان جو السهل ضبابي والهواء بارد",
             "كان جو السهل مغبر والهواء حار"),
            ("لقيت قصرا مهجورا آخر الوادي",
             "وجدت بيتا مهجورا آخر الوادي")):
        h = pair_similarity_fifteenth(a, b)
        chk("severe_guards_untouched:" + a[:16],
            h["score"] < 0.55, h)
    det = detect_retakes_fifteenth(sents([
        "كنت أظن الصوت من السطح",
        "طلع الصوت من القبو مو من السطح",
        "لقيت كوخا مهجورا آخر الوادي",
        "وجدت بيتا مهجورا آخر الوادي"]))
    chk("retakes_mo_x_safe_dwelling_proposed",
        [p["first_index"] for p in det["proposals"]] == [2]
        and not det["auto_delete"] and not det["auto_apply"],
        det["proposals"])

    # أزواج بوابات مكشوفة كلها: مطابقة الرابع عشر حرفيًا
    fourteenth = _fourteenth()

    def metrics(pairs, fn):
        tp = fp = fn_ = tn = sev = 0
        for row in pairs:
            p = fn(row[0], row[1])["score"] >= 0.55
            t, s = row[2], row[3] if len(row) > 3 else False
            tp += p and t
            fp += p and not t
            sev += p and not t and s
            fn_ += (not p) and t
            tn += (not p) and not t
        return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
                "severe_fp": sev}

    exposed = {}
    for name, fn_ in (
            ("hybrid", "بوابة-تعميم-hybrid.py"),
            ("next", "بوابة-مرشح-hybrid-تالٍ.py"),
            ("later", "بوابة-مرشح-hybrid-لاحق.py"),
            ("after", "بوابة-مرشح-hybrid-بعد-اللاحق.py"),
            ("fifth", "بوابة-مرشح-hybrid-الخامس.py"),
            ("sixth", "بوابة-مرشح-hybrid-السادس.py"),
            ("seventh", "بوابة-مرشح-hybrid-السابع.py"),
            ("v3", "بوابة-تعميم-v3.py"),
            ("eighth", "بوابة-مرشح-hybrid-الثامن.py"),
            ("ninth", "بوابة-مرشح-hybrid-التاسع.py"),
            ("tenth", "بوابة-مرشح-hybrid-العاشر.py"),
            ("twelfth", "بوابة-مرشح-hybrid-الثاني-عشر.py"),
            ("thirteenth", "بوابة-مرشح-hybrid-الثالث-عشر.py"),
            ("fourteenth", "بوابة-مرشح-hybrid-الرابع-عشر.py")):
        gate = _load("fifteenth_exposed_" + name, fn_)
        before = metrics(gate.GATE_PAIRS,
                         fourteenth.pair_similarity_fourteenth)
        after = metrics(gate.GATE_PAIRS,
                        pair_similarity_fifteenth)
        exposed[name] = {"before_fourteenth": before,
                         "after_fifteenth": after}
        chk("exposed_pairs_identical:" + name,
            after == before, exposed[name])

    # صمت صفري مفوّض
    spans, meta = propose_silence_fifteenth(np.zeros(SR * 3))
    chk("silence_delegated_zero_safe",
        meta["auto_delete"] is False
        and all(not s["auto_delete"] and not s["auto_apply"]
                for s in spans)
        and all(s["proposed_cut"]["end"]
                - s["proposed_cut"]["start"] == 0.0
                for s in spans
                if s.get("action") != "propose_cut"), meta)

    # محاذاة مكشوفة: خطط بوابتي 13/14 قبل/بعد (تطوير مكشوف)
    v3 = _v3()
    real = v3._realistic()
    align_exposed = {}
    for gname, fn_ in (
            ("thirteenth", "بوابة-مرشح-hybrid-الثالث-عشر.py"),
            ("fourteenth", "بوابة-مرشح-hybrid-الرابع-عشر.py")):
        gate = _load("fifteenth_align_" + gname, fn_)
        rows = []
        for name, spec in gate.GATE_PLANS.items():
            data = v3._build_plan_audio(
                spec["plan"], spec["seed"], lead=spec["lead"])
            script = "\n".join(u["text"]
                               for u in data["utterances"])
            bw, _bm = fourteenth.align_fourteenth(
                script, data["realistic"])
            fw, fm = align_fifteenth(script, data["realistic"])
            rows.append({
                "plan": name,
                "mae_before": real.timing_metrics(
                    bw, data["words_ref"])["mae_start_s"],
                "mae_after": real.timing_metrics(
                    fw, data["words_ref"])["mae_start_s"],
                "within_before": real.timing_metrics(
                    bw, data["words_ref"])["within_100ms"],
                "within_after": real.timing_metrics(
                    fw, data["words_ref"])["within_100ms"],
                "ensemble_applied": fm.get("ensemble_applied")})
        align_exposed[gname] = rows
        chk("exposed_align_worst_improves:" + gname,
            max(r["mae_after"] for r in rows)
            < max(r["mae_before"] for r in rows)
            and all(r["ensemble_applied"] for r in rows), rows)
    all_rows = [r for rows in align_exposed.values()
                for r in rows]
    chk("exposed_align_mean_improves",
        float(np.mean([r["mae_after"] for r in all_rows]))
        < float(np.mean([r["mae_before"] for r in all_rows])),
        all_rows)
    chk("exposed_align_worst_le_010",
        max(r["mae_after"] for r in all_rows) <= 0.10, all_rows)

    # تفويض حرفي: مراسٍ وهمس معلن وصمت
    gate = _load("fifteenth_align_fourteenth",
                 "بوابة-مرشح-hybrid-الرابع-عشر.py")
    spec = list(gate.GATE_PLANS.values())[0]
    data = v3._build_plan_audio(spec["plan"], spec["seed"],
                                lead=spec["lead"])
    utts = data["utterances"]
    script = "\n".join(u["text"] for u in utts)
    anchors = [{"text": u["text"],
                "start": max(0.0, u["start"] - 0.12),
                "end": u["end"] + 0.30} for u in utts]
    bw, _ = fourteenth.align_fourteenth(
        script, data["realistic"], anchors=anchors)
    fw, fm = align_fifteenth(script, data["realistic"],
                             anchors=anchors)
    chk("anchored_delegated_exact",
        fw == bw and fm["ensemble_applied"] is False, fm)
    lines = [{"text": "خرج الراوي من المخزن ليلا وحيدا",
              "kind": "normal"},
             {"text": "سمع همسا خافتا خلف السور",
              "kind": "whisper"}]
    bw, _ = fourteenth.align_fourteenth(lines, data["realistic"])
    fw, fm = align_fifteenth(lines, data["realistic"])
    chk("whisper_lines_delegated_exact",
        fw == bw and fm["ensemble_applied"] is False, fm)
    fw, fm = align_fifteenth("جملة واحدة قصيرة هنا",
                             np.zeros(SR * 3))
    chk("silence_align_safe_no_claim",
        fm["auto_delete"] is False
        and fm.get("whisper_detection_claim") is not True, fm)

    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_pairs": exposed,
            "exposed_align": align_exposed}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("اختبار", "test"):
        res = run_tests()
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if res["all_pass"] else 1
    if argv[0] in ("محاولات", "retakes") and len(argv) >= 2:
        with open(argv[1], encoding="utf-8") as f:
            sents = json.load(f)
        if isinstance(sents, dict):
            sents = sents.get("sentences") \
                or sents.get("utterances") or []
        print(json.dumps(detect_retakes_fifteenth(sents),
                         ensure_ascii=False, indent=1))
        return 0
    if argv[0] in ("صمت", "silence") and len(argv) >= 2:
        base = _fourteenth()._thirteenth()._twelfth() \
            ._eleventh()._tenth()._peak()._adaptivemod()
        x, sr = base.read_wav(argv[1])
        spans, meta = propose_silence_fifteenth(x, sr)
        print(json.dumps(
            {"spans": spans,
             "blocked": meta.get("silence_proposals_blocked"),
             "review_zero_cut": meta.get("review_zero_cut")},
            ensure_ascii=False, indent=1, default=str))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json> | صمت <wav>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
