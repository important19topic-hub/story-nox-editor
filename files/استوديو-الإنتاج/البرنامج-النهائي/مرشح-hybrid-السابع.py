#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مرشح-hybrid-السابع.py — مرشّح سابع فوق مرشح-hybrid-السادس.py
يركّز المحاذاة نفسها لا المحاولات (محاولات/صمت السادس كما
هما بوسم سابع). يصلح سبب فشل بوابة السادس المحتجزة التي
صارت مكشوفة (16/18: أزواج وخطط وصمت كاملة، وفشل محاذاة
فقط: أسوأ خطة «كوخ البستان» MAE ‏1.3961ث بلا مراسٍ و
0.0943ث بمراسٍ) بمبادئ عامة لا بحفظ الخطة أو بذرتها:

تشخيص الانهيار (مقاس على خطط بوابة السادس الأربع المكشوفة):
1) مكوّن الحارس G (align_with_guard) ينهار أحيانًا بإزاحة
   ثوانٍ كاملة (كوخ: G ‏1.6968ث، دكان: G ‏1.2739ث) بينما
   مكوّن الجزر V سليم (0.0903/0.0491ث) والجزر نفسها
   مطابقة للجمل 13/13 في الخطط الأربع.
2) درجة اختيار hybrid لكل جملة (تغطية جزر − انحراف سرعة)
   عمياء عن «أي جزيرة»: جملة G مزاحة فوق جزيرة كلام أخرى
   تأخذ تغطية ~1.0 (كوخ جمل 6/7/10: تغطية 0.995-1.0 رغم
   خطأ 2.4-4.9ث)، وانحراف السرعة غير المسقوف قد يقلب
   الاختيار لصالح المزاح (كوخ جملة 6: درجة G ‏0.992 مقابل
   V ‏0.787).
3) الاختيار لكل جملة منفردًا بلا قيد تسلسل، ثم
   repair_word_timing يفرض الرتابة فينشر إزاحة جملة واحدة
   خاطئة على كل ما بعدها (كوخ جمل 8-12 اختيرت V سليمة
   لكن خطأها صار 1.2-2.1ث بعد الإصلاح).
4) بمراسٍ: الوسيط الثلاثي Ga/Gi/Vae عند اتفاق <=0.08
   وإلا Ga وحده؛ Gi (حارس نوافذ جزر) أضعف مكوّن بمراسٍ
   (كوخ 0.1257ث) فيجرّ الوسيط، وGa وحده 0.0908ث، بينما
   Vae ‏0.0857ث — فجاء hybrid ‏0.0943 أسوأ من كل مكوّناته
   تقريبًا.

مبادئ السابع العامة:
أ) مرشحون متعددون لكل جملة لا اثنان: بلا مراسٍ
   G/V(تدفق جزر robust)/Vh(تدفق جزر hybrid)/Gi(حارس داخل
   نوافذ جزر مسندة DP)، وبمراسٍ Ga/Vae/V. يضاف دائمًا
   مرشح «إجماع وسيطي» (وسيط كل كلمة عبر المرشحين: مناعة
   ضد انهيار مكوّن واحد) ومزائج الأزواج المتفقة
   (وسيط فرق بدايات <=0.05ث).
ب) درجة لكل مرشح بأدلة موضع لا تغطية عمياء: خروج عن
   نافذة متوقعة (جزيرة مسندة أو مرساة موثوقة) مسقوف،
   بُعد حدود عن النافذة، انحراف عن الإجماع الوسيطي
   مسقوف (المنهار شاذ عن الباقين)، تغطية جزر، انحراف
   سرعة مسقوف عند 0.25 فلا يقلب موضعًا، وتشتت مدة/حرف.
ج) اختيار تسلسلي DP على الجمل كلها: انتقال يعاقب التداخل
   وانكسار ترتيب البدايات بشدة، فلا تُختار جملة مزاحة
   وسط جيران سليمين ولا ينشر الإصلاح إزاحتها. أقصى إزاحة
   إصلاح تُقاس وتُعلن في meta.
كل النواتج اقتراحات فقط: auto_delete=False و
auto_apply=False واعتماد بشري، إبقاء المحاولة الأخيرة،
لا حذف آلي ولا B-roll ولا ثري دي ولا نشر ولا مدفوع.
لا يُفرض افتراضيًا مهما كانت نتيجة بوابته؛ الدمج في
برنامج.py لمسار ج أمر اختياري صريح --opt-in فقط.
حدود: إن أخطأ إسناد الجزر نفسه (جزيرة ضجيج زائدة/كلام
مفقود) أخطأ V/Vh/Gi معًا وصار الإجماع ضدهم؛ فورمانت
مركّب لا راوٍ بشري موسوم، محاذاة بلا نموذج فونيمي،
معجم خانات يدوي، لا سماع بشري ولا فحص هاتف، غير جاهز
لاعتماد نشر.
واجهة: pair_similarity_seventh / detect_retakes_seventh /
align_seventh / propose_silence_seventh / run_tests.
CLI: اختبار | محاولات <تفريغ.json>
"""
from __future__ import annotations

import importlib.util
import itertools
import json
import math
import os
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
__all__ = ["pair_similarity_seventh", "detect_retakes_seventh",
           "align_seventh", "propose_silence_seventh",
           "run_tests", "main"]

_CACHE = {}


def _load(key, filename):
    if key not in _CACHE:
        path = os.path.join(HERE, filename)
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
        _CACHE[key] = mod
    return _CACHE[key]


def _sixth():
    return _load("seventh_sixth", "مرشح-hybrid-السادس.py")


def _hybrid():
    return _sixth()._fifth()._after()._hybrid()


def _v3():
    return _hybrid()._v3()


def _realistic():
    return _hybrid()._realistic()


# =====================================================================
# 1) محاولات وصمت السادس كما هما بوسم سابع (التركيز محاذاة)
# =====================================================================
def pair_similarity_seventh(text_a, text_b):
    h = _sixth().pair_similarity_sixth(text_a, text_b)
    return {**h, "seventh_candidate": True,
            "component": "pair_similarity_sixth"}


def detect_retakes_seventh(sentences, max_gap=6.0, likely=0.55,
                           review=0.42):
    res = _sixth().detect_retakes_sixth(
        sentences, max_gap=max_gap, likely=likely, review=review)
    for p in res["proposals"] + res["review_flags"]:
        p["auto_delete"] = False
        p["auto_apply"] = False
        p["needs_human_approval"] = True
        p["seventh_candidate"] = True
    return {**res, "seventh_candidate": True,
            "component": "detect_retakes_sixth",
            "auto_delete": False, "auto_apply": False,
            "needs_human_approval": True}


def propose_silence_seventh(samples, sr=16000, min_silence=0.9,
                            keep=0.25):
    spans, meta = _sixth().propose_silence_sixth(
        samples, sr=sr, min_silence=min_silence, keep=keep)
    for span in spans:
        if isinstance(span, dict):
            span["auto_delete"] = False
            span["auto_apply"] = False
            span["needs_human_approval"] = True
    return spans, {**meta, "seventh_candidate": True,
                   "component": "propose_silence_sixth",
                   "auto_delete": False, "auto_apply": False}


# =====================================================================
# 2) محاذاة سابعة: مرشحون + إجماع وسيطي + اختيار تسلسلي DP
# =====================================================================
# أوزان معلنة ثابتة (ضُبطت على خطط بوابتي الخامس/السادس
# المكشوفتين فقط؛ الحكم لبوابة محتجزة جديدة تمامًا)
_W = {"cov": 0.5, "outside": 0.9, "bdist": 0.15, "cons": 0.9,
      "cv": 0.3, "bonus": 0.03, "overlap": 2.5}


def _sentences_of(script_text):
    sents = [ln.strip() for ln in str(script_text).splitlines()
             if ln.strip()]
    return sents or [str(script_text)]


def _split_by_sentences(words, sentences):
    out, pos = [], 0
    for s in sentences:
        k = len(s.split())
        out.append(words[pos:pos + k])
        pos += k
    return out


def _meddiff(a, b):
    return statistics.median(
        [abs(x["start"] - y["start"]) for x, y in zip(a, b)])


def _blend(a, b, wa):
    return [{"word": x["word"],
             "start": round(wa * x["start"]
                            + (1 - wa) * y["start"], 3),
             "end": round(wa * x["end"]
                          + (1 - wa) * y["end"], 3)}
            for x, y in zip(a, b)]


def _island_anchors(sentences, samples, sr):
    """نوافذ متوقعة لكل جملة من إسناد DP جمل↔جزر؛ جزيرة
    لعدة جمل تُقسم بتناسب الحروف، وجملة على جزيرتين
    نافذتها تغطيهما. None عند فشل الإسناد."""
    v3 = _v3()
    islands, bursts, _meta = v3.speech_islands(samples, sr)
    chunks = v3._assign_sentences(sentences, islands, bursts)
    if not chunks:
        return None, islands
    anchors = [None] * len(sentences)
    for ch in chunks:
        idx = ch["sentences"]
        chars = [max(1, sum(len(w)
                             for w in sentences[i].split()))
                 for i in idx]
        total = sum(chars)
        t = ch["start"]
        for i, c in zip(idx, chars):
            dur = (ch["end"] - ch["start"]) * c / total
            anchors[i] = {"text": sentences[i],
                          "start": round(t, 3),
                          "end": round(t + dur, 3)}
            t += dur
    if any(a is None for a in anchors):
        return None, islands
    return anchors, islands


def _select_sequence(sentences, cand_by_name, windows, islands):
    """اختيار DP تسلسلي: درجة موضع/إجماع لكل مرشح جملة +
    انتقال يعاقب التداخل وانكسار الترتيب. يعيد (words,
    per_sentence meta)."""
    names = list(cand_by_name)
    by = {n: _split_by_sentences(cand_by_name[n], sentences)
          for n in names}
    cps_all = []
    for n in names:
        for si, s in enumerate(sentences):
            w = by[n][si]
            span = max(w[-1]["end"] - w[0]["start"], 0.01)
            cps_all.append(len(s) / span)
    med_cps = statistics.median(cps_all) if cps_all else 13.0
    per = []
    for si, s in enumerate(sentences):
        base = {n: by[n][si] for n in names}
        cons = [{"word": base[names[0]][i]["word"],
                 "start": round(statistics.median(
                     [base[n][i]["start"] for n in names]), 3),
                 "end": round(statistics.median(
                     [base[n][i]["end"] for n in names]), 3)}
                for i in range(len(base[names[0]]))]
        cands = dict(base)
        cands["consensus"] = cons
        for a, b in itertools.combinations(names, 2):
            if _meddiff(base[a], base[b]) <= 0.05:
                cands[f"blend_{a}_{b}"] = _blend(
                    base[a], base[b],
                    0.6 if a in ("G", "Ga") else 0.5)
        win = windows[si] if windows else None
        scored = []
        for name, w in cands.items():
            a, b = w[0]["start"], w[-1]["end"]
            span = max(b - a, 0.01)
            cov = (sum(max(0.0, min(b, i["end"])
                           - max(a, i["start"]))
                       for i in islands) / span) if islands else 0.0
            outside = (max(0.0, win["start"] - a,
                           b - win["end"]) if win else 0.0)
            bdist = ((min(abs(a - win["start"]), 1.0)
                      + min(abs(b - win["end"]), 1.0))
                     if win else 0.0)
            cons_dev = statistics.median(
                [abs(x["start"] - c["start"])
                 for x, c in zip(w, cons)])
            cps_pen = min(0.25, 0.5 * abs(math.log(
                max(len(s) / span, 1.0) / med_cps)))
            dpc = [(x["end"] - x["start"])
                   / max(len(x["word"]), 1) for x in w]
            mean_dpc = statistics.mean(dpc) if dpc else 0.0
            cv = (statistics.pstdev(dpc) / mean_dpc
                  if len(dpc) > 1 and mean_dpc > 0 else 0.0)
            score = (_W["cov"] * cov
                     - _W["outside"] * min(outside, 1.5)
                     - _W["bdist"] * bdist
                     - _W["cons"] * min(cons_dev, 1.5)
                     - cps_pen
                     - _W["cv"] * min(cv, 1.0)
                     + (_W["bonus"] if name == "consensus"
                        or name.startswith("blend") else 0.0))
            scored.append({"name": name, "words": w,
                           "score": round(score, 4),
                           "coverage": round(cov, 3),
                           "outside_window_s": round(outside, 3),
                           "consensus_dev_s": round(cons_dev, 3)})
        per.append(scored)
    # DP على الجمل
    dp = [{i: -c["score"] for i, c in enumerate(per[0])}]
    back = []
    for si in range(1, len(sentences)):
        cur, bk = {}, {}
        for j, cand in enumerate(per[si]):
            w = cand["words"]
            best, barg = float("inf"), None
            for i, pcand in enumerate(per[si - 1]):
                pw = pcand["words"]
                gap = w[0]["start"] - pw[-1]["end"]
                trans = 0.0
                if gap < 0:
                    trans += _W["overlap"] * min(-gap, 3.0) + 0.5
                elif gap > 6.0:
                    trans += 0.05 * min(gap - 6.0, 10.0)
                if w[0]["start"] <= pw[0]["start"]:
                    trans += 2.0
                cost = dp[si - 1][i] + trans - cand["score"]
                if cost < best:
                    best, barg = cost, i
            cur[j], bk[j] = best, barg
        dp.append(cur)
        back.append(bk)
    j = min(dp[-1], key=dp[-1].get)
    picks = [j]
    for si in range(len(sentences) - 1, 0, -1):
        j = back[si - 1][j]
        picks.append(j)
    picks.reverse()
    words, per_sent = [], []
    for si, j in enumerate(picks):
        cand = per[si][j]
        chosen = [dict(w, sent=si,
                       source=f"seventh_{cand['name']}",
                       confidence=0.85)
                  for w in cand["words"]]
        words += chosen
        per_sent.append({
            "sent": si, "text": sentences[si],
            "pick": cand["name"], "score": cand["score"],
            "coverage": cand["coverage"],
            "outside_window_s": cand["outside_window_s"],
            "consensus_dev_s": cand["consensus_dev_s"],
            "candidates": {c["name"]: c["score"]
                           for c in per[si]},
            "words": len(chosen)})
    return words, per_sent


def align_seventh(script_text, samples, anchors=None, sr=16000):
    """محاذاة سابعة باختيار تسلسلي وإجماع وسيطي. (words, meta)

    بلا مراسٍ: مرشحون G/V/Vh/Gi. بمراسٍ مطابقة للسكربت
    جملةً جملة: Ga/Vae/V ونوافذ الدرجة هي المراسٍ نفسها.
    أي فشل شامل = رجوع معلن لمحاذاة السادس."""
    samples = np.asarray(samples, dtype=np.float64)
    duration = len(samples) / sr
    sentences = _sentences_of(script_text)
    script_words = [w.replace("**", "")
                    for w in str(script_text).split()]
    real, v3 = _realistic(), _v3()
    anchors_ok = None
    if anchors:
        anchor_words = []
        for a in anchors:
            anchor_words += [w.replace("**", "")
                             for w in str(a.get("text", "")).split()]
        if anchor_words == script_words and all(
                float(a["end"]) > float(a["start"])
                for a in anchors) \
                and len(anchors) == len(sentences):
            anchors_ok = anchors
    try:
        cand = {}
        errors = {}
        island_anchors, islands = _island_anchors(
            sentences, samples, sr)

        def add(name, fn):
            try:
                words = fn()
                if len(words) == len(script_words):
                    cand[name] = words
                else:
                    errors[name] = (f"{len(words)} كلمة مقابل "
                                    f"{len(script_words)}")
            except Exception as exc:  # مرشح فاشل يُعلن ولا يُسقط الكل
                errors[name] = f"{type(exc).__name__}: {exc}"

        if anchors_ok:
            add("Ga", lambda: real.align_with_guard(
                script_text, samples,
                anchors_ext=anchors_ok)[0])
            add("Vae", lambda: v3.align_harder_default(
                script_text,
                real.enhance_for_alignment(samples)[0],
                anchors=anchors_ok, sr=sr)[0])
            add("V", lambda: v3.align_harder(
                script_text, samples, sr=sr)[0])
            windows = [{"start": float(a["start"]),
                        "end": float(a["end"])}
                       for a in anchors_ok]
            mode = "anchored"
        else:
            add("G", lambda: real.align_with_guard(
                script_text, samples)[0])
            add("V", lambda: v3.align_harder(
                script_text, samples, sr=sr)[0])
            add("Vh", lambda: v3.align_harder(
                script_text, samples, sr=sr, mode="hybrid")[0])
            if island_anchors:
                add("Gi", lambda: real.align_with_guard(
                    script_text, samples,
                    anchors_ext=island_anchors)[0])
            windows = island_anchors
            mode = "unanchored"
        if len(cand) < 2:
            raise ValueError(
                f"مرشحون متاحون {sorted(cand)} فقط: {errors}")
        words, per_sent = _select_sequence(
            sentences, cand, windows, islands)
        pre_starts = [w["start"] for w in words]
        words, repair = real._continuous()._spliced() \
            .repair_word_timing(words, duration=duration)
        max_shift = max(
            (abs(w["start"] - p)
             for w, p in zip(words, pre_starts)), default=0.0)
        starts = [w["start"] for w in words]
        if any(b <= a for a, b in zip(starts, starts[1:])):
            raise ValueError("بدايات كلمات غير رتيبة بعد الإصلاح")
        picks = {}
        for p in per_sent:
            picks[p["pick"]] = picks.get(p["pick"], 0) + 1
        meta = {"method": f"seventh_sequence_consensus_{mode}",
                "anchors_used": len(anchors_ok or []),
                "candidates_available": sorted(cand),
                "candidate_errors": errors,
                "islands": len(islands),
                "picks": picks, "per_sentence": per_sent,
                "timing_repair": repair,
                "repair_max_shift_s": round(max_shift, 4)}
    except Exception as exc:
        words, meta = _sixth().align_sixth(
            script_text, samples, anchors=anchors_ok, sr=sr)
        meta = {**meta,
                "method": "seventh_fallback_align_sixth",
                "fallback_reason": f"{type(exc).__name__}: {exc}"}
    meta.update({
        "seventh_candidate": True,
        "audio_duration": round(duration, 3),
        "forced_aligner_available": False,
        "auto_delete": False, "auto_apply": False,
        "note": "محاذاة سابعة: مرشحون متعددون + إجماع وسيطي "
                "+ اختيار تسلسلي DP بأدلة موضع؛ ليست محاذاة "
                "فونيمية ولا توقيت ASR؛ الرجوع للسادس معلن "
                "عند حدوثه"})
    return words, meta


# =====================================================================
# اختبارات ذاتية (بيانات مكشوفة فقط: بوابة السادس المكشوفة
# وأمثلة اختيار تسلسلي مركّبة؛ لا بيانات البوابة الجديدة)
# =====================================================================
def run_tests():
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:500]})

    # اختيار تسلسلي: مرشح مزاح ثوانٍ وسط سليمين يُرفض،
    # وتغطيته فوق جزيرة أخرى لا تنقذه
    sents = ["جملة أولى هنا", "جملة ثانية هنا", "جملة ثالثة هنا"]

    def mk(spans):
        words = []
        for a, b in spans:
            step = (b - a) / 3
            words += [{"word": "كلمة", "start": round(a + i * step, 3),
                       "end": round(a + (i + 1) * step, 3)}
                      for i in range(3)]
        return words

    good = mk([(1.0, 3.0), (4.0, 6.0), (7.0, 9.0)])
    shifted = mk([(1.0, 3.0), (7.0, 9.0), (7.0, 9.0)])
    islands = [{"start": 1.0, "end": 3.0},
               {"start": 4.0, "end": 6.0},
               {"start": 7.0, "end": 9.0}]
    windows = [dict(i) for i in islands]
    words, per = _select_sequence(
        sents, {"G": shifted, "V": good, "Gi": good},
        windows, islands)
    chk("sequence_rejects_shifted_candidate",
        per[1]["pick"] != "G"
        and abs(words[3]["start"] - 4.0) < 0.2,
        [(p["pick"], p["score"]) for p in per])
    # إجماع وسيطي مناعة ضد انهيار مكوّن واحد
    words2, per2 = _select_sequence(
        sents, {"G": shifted, "V": good, "Vh": good, "Gi": good},
        windows, islands)
    chk("consensus_immune_to_one_collapse",
        abs(words2[3]["start"] - 4.0) < 0.2
        and abs(words2[6]["start"] - 7.0) < 0.2,
        [p["pick"] for p in per2])
    # محاولات السادس بلا تراجع على بوابته المكشوفة
    gate_sixth = _load("seventh_gate_sixth",
                       "بوابة-مرشح-hybrid-السادس.py")

    def metrics(pairs, fn):
        tp = fp = fn_ = tn = sev = 0
        for a, b, t, s in pairs:
            p = fn(a, b)["score"] >= 0.55
            tp += p and t
            fp += p and not t
            sev += p and not t and s
            fn_ += (not p) and t
            tn += (not p) and not t
        return {"tp": tp, "fp": fp, "fn": fn_, "tn": tn,
                "severe_fp": sev}

    m = metrics(gate_sixth.GATE_PAIRS, pair_similarity_seventh)
    chk("exposed_sixth_gate_pairs_no_regression",
        m == {"tp": 18, "fp": 0, "fn": 0, "tn": 18,
              "severe_fp": 0}, m)

    def plan_sents(spec):
        sents_out, t = [], spec["lead"]
        for text, _label, gap in spec["plan"]:
            dur = max(0.8, 0.35 * len(text.split()))
            sents_out.append({"start": round(t, 3),
                              "end": round(t + dur, 3),
                              "text": text})
            t += dur + gap
        return sents_out

    for name, spec in gate_sixth.GATE_PLANS.items():
        det = detect_retakes_seventh(plan_sents(spec))
        proposed = sorted(p["first_index"]
                          for p in det["proposals"])
        expected = [i for i, (_t, label, _g)
                    in enumerate(spec["plan"])
                    if label == "propose_cut_retake"]
        chk(f"exposed_sixth_plan_no_regression:{name}",
            proposed == expected
            and not det["auto_delete"]
            and not det["auto_apply"],
            {"expected": expected, "proposed": proposed})
    # محاذاة خطة الانهيار المكشوفة نفسها: قبل/بعد
    v3, real = _v3(), _realistic()
    spec = gate_sixth.GATE_PLANS["كوخ-البستان"]
    ev = v3.evaluate_plan(spec["plan"], spec["seed"],
                          lead=spec["lead"], label="كوخ-البستان")
    data = ev["_data"]
    utts, ref = data["utterances"], data["words_ref"]
    script = "\n".join(u["text"] for u in utts)
    sixth_words, _sm = _sixth().align_sixth(
        script, data["realistic"])
    seventh_words, seventh_meta = align_seventh(
        script, data["realistic"])
    mae_sixth = real.timing_metrics(
        sixth_words, ref)["mae_start_s"]
    mae_seventh = real.timing_metrics(
        seventh_words, ref)["mae_start_s"]
    chk("exposed_collapse_plan_alignment_fixed",
        mae_sixth > 1.0 and mae_seventh <= 0.10
        and "fallback" not in seventh_meta["method"],
        {"mae_sixth": mae_sixth, "mae_seventh": mae_seventh,
         "picks": seventh_meta.get("picks"),
         "repair_max_shift_s":
             seventh_meta.get("repair_max_shift_s")})
    anchors = [{"text": u["text"],
                "start": max(0.0, u["start"] - 0.12),
                "end": u["end"] + 0.30} for u in utts]
    sixth_aw, _sam = _sixth().align_sixth(
        script, data["realistic"], anchors=anchors)
    seventh_aw, seventh_ameta = align_seventh(
        script, data["realistic"], anchors=anchors)
    mae_sixth_a = real.timing_metrics(
        sixth_aw, ref)["mae_start_s"]
    mae_seventh_a = real.timing_metrics(
        seventh_aw, ref)["mae_start_s"]
    chk("exposed_collapse_plan_anchored_fixed",
        mae_seventh_a <= 0.09 and mae_seventh_a < mae_sixth_a
        and "fallback" not in seventh_ameta["method"],
        {"mae_sixth_anchored": mae_sixth_a,
         "mae_seventh_anchored": mae_seventh_a,
         "picks": seventh_ameta.get("picks")})
    passed = sum(c["pass"] for c in checks)
    return {"passed": passed, "total": len(checks),
            "all_pass": passed == len(checks), "checks": checks,
            "exposed_collapse_mae": {
                "sixth": mae_sixth, "seventh": mae_seventh,
                "sixth_anchored": mae_sixth_a,
                "seventh_anchored": mae_seventh_a}}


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
        print(json.dumps(detect_retakes_seventh(sents),
                         ensure_ascii=False, indent=1))
        return 0
    print("استخدام: اختبار | محاولات <تفريغ.json>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
