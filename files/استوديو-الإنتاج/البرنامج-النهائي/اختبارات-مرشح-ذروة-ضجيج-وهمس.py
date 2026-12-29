#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات وحدة مرشح ذروة ضجيج وهمس على بذور تطوير مكشوفة
الأسلوب 5519xxx فقط (لا بذور بوابته المحتجزة 8851xxx)."""
import importlib.util
import json
import os
import sys

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
SPEECH = 0.22


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def build(seed, color, level, whisper_db=-38, speech=True,
          whisper=True):
    synth = _load("peak_test_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    rng = np.random.default_rng(seed)
    dur, n = 52.0, int(52.0 * SR)
    voice, truth = np.zeros(n), []

    def place(seg, at, kind, db=0.0):
        seg = np.asarray(seg, float)
        seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) \
            * SPEECH * 10 ** (db / 20)
        a = int(at * SR)
        voice[a:a + len(seg)] += seg[:max(0, n - a)]
        truth.append((round(at, 3), round(at + len(seg) / SR, 3),
                      kind))

    if speech:
        for s in (2., 10., 18., 27., 36., 45.):
            length = float(rng.uniform(2.8, 3.4))
            place(synth._speech(int(length * SR), rng,
                                f0=float(rng.uniform(98, 132))),
                  s + rng.uniform(-.3, .3), "normal")
    if whisper:
        for at in (6.2, 32.2):
            place(synth._whisper(int(2.2 * SR), rng),
                  at + rng.uniform(-.4, .4), "whisper", whisper_db)
    t = np.arange(n) / SR
    if isinstance(level, str) and level.startswith("osc"):
        head, rest = level[3:].split("_", 1)
        c, a = rest.split("pm")
        lvl = float(c) + float(a) * np.sin(
            2 * np.pi * t / float(head) + rng.uniform(0, 6))
    elif isinstance(level, str) and level.startswith("jump"):
        v = [float(z) for z in level.split("_")[1:]]
        lvl = np.where(t < 21, v[0], v[1])
        lvl = np.where(t > 39, v[2], lvl)
    elif isinstance(level, str) and level.startswith("ramp"):
        _, lo, hi = level.split("_")
        lvl = np.linspace(float(lo), float(hi), n)
    else:
        lvl = np.full(n, float(level))
    x = voice + synth._colored(n, rng, color) * SPEECH \
        * 10 ** (lvl / 20)
    pk = np.abs(x).max()
    if pk > 0.98:
        x = x / pk * 0.98
    return x, truth


LINES = [
    {"text": "خرج الرجل من البيت ليلا وحيدا", "kind": "normal"},
    {"text": "سمع صوتا خافتا خلف الباب", "kind": "whisper"},
    {"text": "مشى في الزقاق الضيق ببطء شديد", "kind": "normal"},
    {"text": "توقف عند النافذة المكسورة طويلا", "kind": "normal"},
    {"text": "ناداه صوت يشبه صوت أمه", "kind": "normal"},
    {"text": "همس آخر لا يكاد يسمع أبدا", "kind": "whisper"},
    {"text": "ركض نحو الشارع الرئيسي بسرعة كبيرة",
     "kind": "normal"},
    {"text": "وصل إلى البيت قبل الفجر بقليل", "kind": "normal"},
]
# ترتيب زمني: عادي،همس،عادي،عادي،عادي،همس،عادي،عادي
# (الهمس عند 6.2 و32.2 والجمل عند 2/10/18/27/36/45)


def run_tests():
    cand = _load("peak_candidate_tests",
                 "مرشح-ذروة-ضجيج-وهمس.py")
    checks = {}

    def cov(isls, a, b):
        return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
                   for z in isls) / (b - a)

    # 1) ذروة أبيض متغير حتى +2 وهمس -38: review بلا ادعاء،
    # قص صفر، مراسي تغطي الجمل، محاذاة عادية دقيقة وهمس بلا وقت
    x, truth = build(5519001, "white", "osc13_-4pm6", -38)
    sel = cand.select_vad_peak(x)
    spans, _ = cand.propose_silence_cuts_peak(x, sel=sel)
    checks["peak_white_review_no_claim"] = (
        sel["state"] == "review"
        and sel["whisper_detection_claim"] is False
        and sel["peak_analysis"]["peak_regime"] is True)
    checks["peak_white_zero_silence_proposals"] = len(spans) == 0
    ncov = [cov(sel["anchors"], a, b)
            for a, b, k in truth if k == "normal"]
    checks["peak_white_anchor_normal_cov"] = \
        float(np.mean(ncov)) >= 0.85
    words, meta = cand.align_peak(LINES, x)
    starts = {}
    for w in words:
        starts.setdefault(w["sent"], w["start"])
    truth_starts = [a for a, b, k in truth if k == "normal"]
    normal_sents = [i for i, z in enumerate(LINES)
                    if z["kind"] == "normal"]
    mae = float(np.mean([abs(starts[i] - t) for i, t
                         in zip(normal_sents, truth_starts)])) \
        if len(starts) == len(normal_sents) else 99.0
    checks["peak_white_align_mae_le_035"] = (
        not meta["alignment_rejected"] and mae <= 0.35)
    checks["peak_white_whisper_unplaced"] = (
        all(w["kind"] != "whisper" for w in words)
        and len(meta["unplaced_lines"]) == 2
        and meta["whisper_detection_claim"] is False)

    # 2) ذروة أزرق قفزات وهمس -40
    x2, truth2 = build(5519011, "blue", "jump_-9_2_-2", -40)
    sel2 = cand.select_vad_peak(x2)
    spans2, _ = cand.propose_silence_cuts_peak(x2, sel=sel2)
    checks["peak_blue_jump_review_zero_cuts"] = (
        sel2["state"] == "review" and len(spans2) == 0
        and sel2["whisper_detection_claim"] is False)

    # 3) ضجيج ذروة وحده: review، مراسي شبه صفر، محاذاة مرفوضة
    x3, _ = build(5519012, "white", "osc11_-3pm5",
                  speech=False, whisper=False)
    sel3 = cand.select_vad_peak(x3)
    words3, meta3 = cand.align_peak(LINES, x3)
    anchor_s = sum(z["end"] - z["start"] for z in sel3["anchors"])
    checks["peak_noise_only_review_rejected"] = (
        sel3["state"] == "review" and anchor_s <= 1.0
        and meta3["alignment_rejected"] is True
        and words3 == [])

    # 4) همس وحده تحت ذروة: لا ادعاء كشف ولا قص
    x4, _ = build(5519013, "blue", "osc13_-4pm6", -37,
                  speech=False, whisper=True)
    sel4 = cand.select_vad_peak(x4)
    spans4, _ = cand.propose_silence_cuts_peak(x4, sel=sel4)
    checks["peak_whisper_only_no_claim_no_cuts"] = (
        sel4["whisper_detection_claim"] is False
        and len(spans4) == 0 and sel4["state"] == "review")

    # 5) نظيف: لا نظام ذروة وسلوك القائم (اقتراحات صمت موجودة)
    x5, _ = build(5519008, "pink", -48, -33)
    sel5 = cand.select_vad_peak(x5)
    spans5, _ = cand.propose_silence_cuts_peak(x5, sel=sel5)
    checks["clean_not_peak_proposals_exist"] = (
        sel5["peak_analysis"]["peak_regime"] is False
        and len(spans5) > 0)

    # 6) متوسط أزرق -20: لا ذروة
    x6, _ = build(5519006, "blue", -20, -36)
    checks["moderate_blue_not_peak"] = \
        cand.analyze_peak(x6)["peak_regime"] is False

    # 7) اقتراحات فقط في كل الحالات
    checks["proposals_only_all"] = all(
        s["auto_delete"] is False and s["auto_apply"] is False
        and s["proposals_only"] is True
        for s in (sel, sel2, sel3, sel4, sel5))

    # 8) رفض معلن عند سطور أكثر من المراسي في الذروة
    many = LINES + [{"text": "جملة إضافية لا مرساة لها هنا",
                     "kind": "normal"}] * 4
    words8, meta8 = cand.align_peak(many, x)
    checks["peak_too_many_lines_rejected"] = (
        meta8["alignment_rejected"] is True and words8 == [])

    passed = sum(1 for v in checks.values() if v)
    return {"passed": passed, "total": len(checks),
            "checks": checks,
            "dev_mae_peak_white": round(mae, 4),
            "dev_anchor_cov": [round(v, 3) for v in ncov]}


if __name__ == "__main__":
    res = run_tests()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] == res["total"] else 1)
