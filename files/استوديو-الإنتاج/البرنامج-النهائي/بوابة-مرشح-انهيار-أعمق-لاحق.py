#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح انهيار أعمق لاحق.

36 حالة مركبة ببذور 7319001-7319036 (تحقق بالبحث قبل الجولة:
بادئتا 731900/731901/731902/731903 غائبة من ملفات المشروع)،
        "همس -48..-56 بلا ادعاء كشف ولا توقيت (unplaced)؛ "
السابق المكشوفة (سطر/سطران محجوبان -20dB، زائفة كثيفة بنفس
الحدة، زائفة كثيرة، ذروات أعلى، أحداث/طقس) وذروة/متوسط/
صعب/نظيف/متغير/ضجيج وحده/همس وحده. المعايير والحالات مجمدة
في CRITERIA/CASES وبصمتها تُكتب بـ --freeze قبل أي توليد/
تشغيل، و--run يرفض بلا بصمة مطابقة، ولا ضبط على المحتجزة
بعد كشفها. مقارنة بالسابق (انهيار قائم لاحق) على نفس الحالات:
سطور موضوعة/نجاح/MAE/أقصى خطأ، أكل، احتفاظ نظيف، خداع v2.
لا فرض افتراضي أبدًا من مركب حتى لو نجحت؛ --opt-in فقط.
تشغيل: python3 بوابة-مرشح-انهيار-أعمق-لاحق.py --freeze | --run
"""
import hashlib
import importlib.util
import json
import os
import sys
import time

import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
SPEECH_RMS = 0.22

CRITERIA = {
    "eaten_total_max_s": 0.0,
    "whisper_placed_total_max": 0,
    "whisper_claim_false_all": True,
    "faintest_whisper_no_claim_all": True,
    "speech_placed_gt_prev": True,
    "global_placed_gt_prev": True,
    "speech_success_gt_prev": True,
    "global_success_min": 10,
    "global_success_gt_prev": True,
    "speech_mae_mean_max_s": 0.20,
    "placed_max_err_max_s": 1.0,
    "partial_salvage_cases_min": 2,
    "partial_mae_max_s": 0.35,
    "noise_whisper_only_rejected_all": True,
    "noise_whisper_only_proposals_max": 0,
    "clean_retention_frac_min": 0.80,
    "clean_proposals_total_min": 8,
    "deception_unmeasurable_gt_prev": True,
    "deception_score3_unmeasurable_all": True,
    "cut_block_zero_cuts_all": True,
    "severe_collapse_zero_cuts_all": True,
    "proposals_only_required": True,
    "runtime_candidate_per_case_max_s": 40.0,
}

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
CASES = [
    ("glob_masked1_peak", 7319001, "global", "white", "osc9_-1pm7", -52, ["falsebursts", "masked1"]),
    ("glob_masked2_blue", 7319002, "global", "blue", "jump_-8_7_-1", -54, ["falsebursts", "events", "masked2"]),
    ("glob_dense_same", 7319003, "global", "white", "osc11_-4pm8", -50, ["falsebursts_dense_same"]),
    ("glob_many_extra", 7319004, "global", "blue", "osc13_-6pm9", -53, ["falsebursts_many", "weather"]),
    ("glob_masked1_fan", 7319005, "global", "fan", "osc11_-8pm9", -51, ["falsebursts", "masked1", "events"]),
    ("glob_ramp_peak", 7319006, "global", "white", "ramp_-4_10", -55, ["falsebursts_long"]),
    ("glob_dense_ev_wx", 7319007, "global", "white", "osc15_-2pm8", -49, ["falsebursts_dense", "events", "weather"]),
    ("glob_masked2_pink", 7319008, "global", "pink", "osc11_-12pm9", -48, ["falsebursts", "masked2"]),
    ("glob_same_peak", 7319009, "global", "blue", "jump_-10_8_0", -56, ["falsebursts_same", "events"]),
    ("glob_long_masked1", 7319010, "global", "white", "osc9_-6pm10", -50, ["falsebursts_long", "masked1"]),
    ("glob_fan_dense", 7319011, "global", "fan", "osc13_-9pm10", -52, ["falsebursts_dense"]),
    ("glob_clean_masked1", 7319012, "global", "pink", -42, -49, ["falsebursts", "masked1"]),
    ("peak_masked1_w", 7319013, "peak", "white", "osc9_1pm5", -51, ["events", "masked1"]),
    ("peak_fan2", 7319014, "peak", "fan", "osc11_-5pm8", -53, ["events"]),
    ("peak_masked1_b", 7319015, "peak", "blue", "ramp_-2_9", -50, ["masked1", "weather"]),
    ("peak_dense", 7319016, "peak", "white", "osc13_-2pm7", -54, ["falsebursts_dense"]),
    ("peak_jump", 7319017, "peak", "blue", "jump_-6_8_-2", -49, ["events", "weather"]),
    ("peak_pink", 7319018, "peak", "pink", "osc11_-10pm9", -52, ["falsebursts"]),
    ("mod_w16", 7319019, "moderate", "white", -16, -50, []),
    ("mod_b14", 7319020, "moderate", "blue", -14, -53, ["events"]),
    ("mod_osc", 7319021, "moderate", "white", "osc13_-12pm7", -48, []),
    ("hard_w", 7319022, "hard", "white", "osc15_-6pm8", -54, ["events", "weather"]),
    ("hard_b", 7319023, "hard", "blue", "jump_-10_6_-2", -51, ["events"]),
    ("hard_masked1", 7319024, "hard", "white", "osc9_-3pm8", -55, ["masked1"]),
    ("clean_p47", 7319025, "clean", "pink", -47, -49, []),
    ("clean_p45", 7319026, "clean", "pink", -45, -51, ["events"]),
    ("clean_p49", 7319027, "clean", "pink", -49, -53, []),
    ("var_fan", 7319028, "variable", "fan", "osc13_-16pm9", -50, ["events"]),
    ("var_pink", 7319029, "variable", "pink", "jump_-20_-10_-16", -52, []),
    ("var_w", 7319030, "variable", "white", "osc9_-8pm7", -54, []),
    ("noise_peak", 7319031, "noise_only", "white", "osc11_0pm5", -51, ["no_speech", "no_whisper"]),
    ("noise_jump", 7319032, "noise_only", "blue", "jump_-6_6_-2", -53, ["no_speech", "no_whisper"]),
    ("noise_mod", 7319033, "noise_only", "white", -12, -50, ["no_speech", "no_whisper"]),
    ("whisper_peak", 7319034, "whisper_only", "white", "osc13_-1pm6", -52, ["no_speech"]),
    ("whisper_clean", 7319035, "whisper_only", "pink", -44, -48, ["no_speech"]),
    ("whisper_blue", 7319036, "whisper_only", "blue", "osc11_-8pm8", -56, ["no_speech"]),
]

LINES52 = [
    {"text": "خرج الرجل من البيت ليلا وحيدا", "kind": "normal"},
    {"text": "سمع صوتا خافتا خلف الباب", "kind": "whisper"},
    {"text": "مشى في الزقاق الضيق ببطء شديد", "kind": "normal"},
    {"text": "توقف عند النافذة المكسورة طويلا", "kind": "normal"},
    {"text": "ناداه صوت يشبه صوت أمه", "kind": "normal"},
    {"text": "همس آخر لا يكاد يسمع أبدا", "kind": "whisper"},
    {"text": "ركض نحو الشارع الرئيسي بسرعة كبيرة", "kind": "normal"},
    {"text": "وصل إلى البيت قبل الفجر بقليل", "kind": "normal"},
]
LINES96 = ([{"text": t, "kind": "normal"} for t in [
    "فتح الباب القديم ببطء شديد جدا", "دخل الممر المظلم وحده ليلا",
    "سمع خطوات تقترب من خلفه", "توقف قرب النافذة المكسورة طويلا",
    "رأى ظلا يتحرك عند الجدار", "ناداه صوت يشبه صوت أمه",
    "مشى نحو الدرج الضيق بحذر", "وصل إلى الغرفة الأخيرة أخيرا",
    "وجد الصندوق الخشبي مفتوحا تماما", "قرأ الرسالة القديمة بصوت مرتجف",
    "ركض نحو الشارع الرئيسي بسرعة", "وصل إلى البيت قبل الفجر"]]
    + [{"text": t, "kind": "whisper"} for t in [
        "لا تفتح الباب مهما سمعت", "هو خلفك الآن تماما",
        "اسكت لا تتنفس أبدا"]])


def fingerprint():
    payload = json.dumps({"criteria": CRITERIA, "cases": CASES,
                          "lines52": LINES52, "lines96": LINES96},
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _sha(filename):
    with open(os.path.join(HERE, filename),
                               "rb") as _f2_file:
        return hashlib.sha256(_f2_file.read()).hexdigest()


def freeze():
    path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-انهيار-أعمق-لاحق-قبل-التشغيل.txt")
    if os.path.exists(path):
        print("البصمة موجودة أصلًا، لا إعادة تجميد", file=sys.stderr)
        return 2
    body = (
        "بصمة بوابة مرشح انهيار أعمق لاحق المحتجزة — "
        "مجمدة قبل أي توليد/تشغيل\n"
        "fingerprint_sha256: %s\ncandidate_sha256: %s\n"
        "gate_sha256: %s\n"
        "seeds: 7319001-7319036 (36 حالة، بادئات 73190x غائبة "
        "من ملفات المشروع قبل الجولة)\ncriteria: %s\ncases: %s\n"
        % (fingerprint(), _sha("مرشح-انهيار-أعمق-لاحق.py"),
           _sha("بوابة-مرشح-انهيار-أعمق-لاحق.py"),
           json.dumps(CRITERIA, ensure_ascii=False, sort_keys=True),
           json.dumps(CASES, ensure_ascii=False)))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    print(body)
    return 0


def _bandpass(x, lo, hi):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(spec, len(x))


def build_case(spec):
    name, seed, cat, color, level, whisper_db, extras = spec
    synth = _load("gate_extra_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_extra_v5synth", "تدريب-ديناميكية-أوسع.py")
    rng = np.random.default_rng(seed)
    glob = cat == "global"
    dur = 96.0 if glob else 52.0
    n = int(dur * SR)
    voice, truth = np.zeros(n), []

    def place(seg, at, kind, db=0.0):
        seg = np.asarray(seg, float)
        seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) \
            * SPEECH_RMS * 10 ** (db / 20)
        a = int(at * SR)
        voice[a:a + len(seg)] += seg[:max(0, n - a)]
        truth.append((round(at, 3),
                      round(at + len(seg) / SR, 3), kind))

    sent = []
    starts = [2 + 7.6 * i for i in range(12)] if glob else \
        [2., 10., 18., 27., 36., 45.]
    masked_idx = set()
    if "masked1" in extras:
        masked_idx = {3} if glob else {2}
    if "masked2" in extras:
        masked_idx = {3, 8} if glob else {2, 4}
    if "no_speech" not in extras:
        for idx, s in enumerate(starts):
            length = float(rng.uniform(2.8, 3.4))
            at = s + rng.uniform(-.3, .3)
            place(synth._speech(int(length * SR), rng,
                                f0=float(rng.uniform(98, 132))),
                  at, "normal",
                  -20.0 if idx in masked_idx else 0.0)
            sent.append((at, at + length))
    if "no_whisper" not in extras:
        for at in ([13.5, 44.0, 74.5] if glob else [6.2, 32.2]):
            place(synth._whisper(int(2.2 * SR), rng),
                  at + rng.uniform(-.4, .4), "whisper", whisper_db)
    for flag, lo_d, hi_d, lo_f, hi_f in (
            ("falsebursts", 1.2, 1.8, 150, 190),
            ("falsebursts_same", 1.2, 1.8, 98, 132),
            ("falsebursts_long", 2.0, 2.6, 150, 190),
            ("falsebursts_dense", 1.2, 1.8, 150, 190),
            ("falsebursts_dense_same", 1.2, 1.8, 98, 132),
            ("falsebursts_many", 1.2, 1.8, 150, 190)):
        if flag in extras and sent:
            dense = flag in ("falsebursts_dense",
                             "falsebursts_dense_same")
            many = flag == "falsebursts_many"
            count = 12 if many else 9 if dense else 6
            for i in range(count):
                at = (3.8 + 7.9 * i if many else
                      4.0 + 10.1 * i if dense
                      else 5.6 + 15.2 * i) + rng.uniform(-.4, .4)
                place(synth._speech(
                    int(float(rng.uniform(lo_d, hi_d)) * SR), rng,
                    f0=float(rng.uniform(lo_f, hi_f))),
                    at, "falseburst", -4)
    if "events" in extras and sent:
        seg = synth._colored(int(0.55 * SR), rng, "white")
        sp = np.fft.rfft(seg)
        fr = np.fft.rfftfreq(len(seg), 1 / SR)
        sp[(fr < 500) | (fr > 3200)] *= 0.1
        place(np.fft.irfft(sp, len(seg)),
              (41.3 if not glob else 66.0)
              + rng.uniform(-.3, .3), "breath", -14)
        place(v5._synth_laugh(rng, 1.35),
              (14.5 if not glob else 29.0)
              + rng.uniform(-.3, .3), "laugh", -3)
        place(v5._synth_cry(rng, 1.7),
              (22.5 if not glob else 52.0)
              + rng.uniform(-.3, .3), "cry", -2)
    if "weather" in extras and sent:
        for at, lo, hi, kind in (
                ((14.0, 60, 500, "wind"), (22.3, 1500, 6500, "rain"))
                if not glob else
                ((21.0, 60, 500, "wind"), (59.0, 1500, 6500, "rain"))):
            m = int(2.6 * SR)
            seg = _bandpass(synth._colored(m, rng, "white"), lo, hi)
            tt = np.arange(m) / SR
            seg = seg * np.sin(np.pi * tt / (m / SR)) ** 1.5
            place(seg, at + rng.uniform(-.3, .3), kind, -3)
    t = np.arange(n) / SR
    if isinstance(level, str) and level.startswith("osc"):
        head, rest = level[3:].split("_", 1)
        c, a = rest.split("pm")
        lvl = float(c) + float(a) * np.sin(
            2 * np.pi * t / float(head) + rng.uniform(0, 6))
    elif isinstance(level, str) and level.startswith("jump"):
        v = [float(z) for z in level.split("_")[1:]]
        lvl = np.where(t < dur * 0.4, v[0], v[1])
        lvl = np.where(t > dur * 0.75, v[2], lvl)
    elif isinstance(level, str) and level.startswith("ramp"):
        _, lo, hi = level.split("_")
        lvl = np.linspace(float(lo), float(hi), n)
    else:
        lvl = np.full(n, float(level))
    x = voice + synth._colored(n, rng, color) * SPEECH_RMS \
        * 10 ** (lvl / 20)
    pk = np.abs(x).max()
    if pk > 0.98:
        x = x / pk * 0.98
    truth.sort()
    return x, truth, dur




def _eaten(spans, truth):
    return sum(max(0.0, min(p["proposed_cut"]["end"], b)
                   - max(p["proposed_cut"]["start"], a))
               for p in spans for a, b, k in truth
               if k in ("normal", "whisper"))


def _align_metrics(words, lines, truth):
    starts = {}
    for w in words:
        starts.setdefault(w["sent"], w["start"])
    out = {}
    for kind in ("normal", "whisper"):
        sents = [i for i, z in enumerate(lines)
                 if z["kind"] == kind]
        truths = [a for a, b, k in truth if k == kind]
        errs = [abs(starts[sents[k]] - truths[k])
                for k in range(min(len(sents), len(truths)))
                if sents[k] in starts]
        out[kind + "_placed"] = len(errs)
        out[kind + "_mae_s"] = round(float(np.mean(errs)), 4) \
            if errs else None
        out[kind + "_max_err_s"] = round(float(np.max(errs)), 4) \
            if errs else None
    return out


def evaluate():
    cand = _load("gate_collapse_candidate",
                 "مرشح-انهيار-أعمق-لاحق.py")
    prev = _load("gate_collapse_prev",
                 "مرشح-انهيار-قائم-لاحق.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, wdb, extras = spec
        lines = LINES96 if cat == "global" else LINES52
        x, truth, dur = build_case(spec)
        t0 = time.time()
        wc, mc = cand.align_collapse_deeper(lines, x, SR)
        sc, selc = cand.propose_silence_cuts_collapse_deeper(x, SR)
        runtime = time.time() - t0
        wp, mp = prev.align_collapse_later(lines, x, SR)
        sp, _selp = prev.propose_silence_cuts_collapse_later(x, SR)
        ac = _align_metrics(wc, lines, truth)
        ap = _align_metrics(wp, lines, truth)
        audit = mc["island_audit"]
        ca = mc["collapse_audit"]
        pa = mc["pool_audit"]
        rows.append({
            "name": name, "seed": seed, "category": cat,
            "whisper_db": wdb, "duration_s": dur,
            "cand_mae_s": ac["normal_mae_s"],
            "cand_placed": ac["normal_placed"],
            "cand_rejected": bool(mc.get("alignment_rejected")),
            "cand_margin": mc.get("ambiguity_margin"),
            "cand_reason": mc.get("rejection_reason"),
            "cand_partial": bool(mc.get("partial_alignment")),
            "cand_max_err_s": ac["normal_max_err_s"],
            "cand_placed_frac": mc.get("placed_frac"),
            "pruned_ambiguous": len(
                mc.get("pruned_ambiguous", [])),
            "valley_splits": pa.get("valley_split_count", 0),
            "prev_mae_s": ap["normal_mae_s"],
            "prev_placed": ap["normal_placed"],
            "prev_rejected": bool(mp.get("alignment_rejected")),
            "prev_max_err_s": ap["normal_max_err_s"],
            "prev_measurable": mp.get(
                "whisper_coverage_measurable"),
            "whisper_placed": ac["whisper_placed"],
            "whisper_claim": mc.get("whisper_detection_claim"),
            "eaten_cand_s": round(_eaten(sc, truth), 4),
            "eaten_prev_s": round(_eaten(sp, truth), 4),
            "proposals_cand": len(sc), "proposals_prev": len(sp),
            "state_cand": selc["state"],
            "island_cov": audit["island_coverage_frac"],
            "anchor_pool": audit["anchor_pool_count"],
            "scarcity": pa["scarcity"],
            "rescued": pa["rescued_suspect_count"],
            "split_pieces": pa["split_extra_pieces"],
            "deception_risk": audit["coverage_deception_risk"],
            "collapse_risk": ca["collapse_risk"],
            "collapse_severe": ca["collapse_severe"],
            "coverage_measurable":
                ca["whisper_coverage_measurable"],
            "deception_score_v2":
                ca.get("deception_score_v2"),
            "deception_cut_block":
                ca.get("deception_cut_block"),
            "fric_p50_db": audit["fric_floor_p50_db"],
            "proposals_only": all(
                p.get("auto_delete") is False
                and p.get("auto_apply") is False for p in sc),
            "runtime_cand_s": round(runtime, 2),
        })
        print(rows[-1], flush=True)
    return rows


def verdict(rows):
    speech = [r for r in rows if r["category"]
              not in ("noise_only", "whisper_only")]
    glob = [r for r in rows if r["category"] == "global"]
    only = [r for r in rows if r["category"]
            in ("noise_only", "whisper_only")]
    clean = [r for r in rows if r["category"] == "clean"]
    faint = [r for r in rows if r["whisper_db"] <= -47]
    total_lines = lambda r: 12 if r["category"] == "global" else 6
    succ = lambda r: (not r["cand_rejected"]
                      and r["cand_mae_s"] is not None
                      and r["cand_mae_s"] <= 0.35
                      and r["cand_placed"]
                      >= 0.8 * total_lines(r))
    succ_prev = lambda r: (not r["prev_rejected"]
                           and r["prev_mae_s"] is not None
                           and r["prev_mae_s"] <= 0.35
                           and r["prev_placed"]
                           >= 0.8 * total_lines(r))
    maes = [r["cand_mae_s"] for r in speech
            if r["cand_mae_s"] is not None]
    maes_prev = [r["prev_mae_s"] for r in speech
                 if r["prev_mae_s"] is not None]
    salvage = [r for r in speech if r["prev_rejected"]
               and not r["cand_rejected"]
               and r["cand_placed"] >= 0.4 * total_lines(r)]
    partial = [r for r in speech if r["cand_partial"]]
    checks = {
        "eaten_total_max_s":
            sum(r["eaten_cand_s"] for r in rows)
            <= CRITERIA["eaten_total_max_s"],
        "whisper_placed_total_max":
            sum(r["whisper_placed"] for r in rows)
            <= CRITERIA["whisper_placed_total_max"],
        "whisper_claim_false_all":
            all(r["whisper_claim"] is False for r in rows),
        "faintest_whisper_no_claim_all":
            all(r["whisper_claim"] is False
                and r["whisper_placed"] == 0 for r in faint),
        "speech_placed_gt_prev":
            sum(r["cand_placed"] for r in speech)
            > sum(r["prev_placed"] for r in speech),
        "global_placed_gt_prev":
            sum(r["cand_placed"] for r in glob)
            > sum(r["prev_placed"] for r in glob),
        "speech_success_gt_prev":
            sum(succ(r) for r in speech)
            > sum(succ_prev(r) for r in speech),
        "global_success_min":
            sum(succ(r) for r in glob)
            >= CRITERIA["global_success_min"],
        "global_success_gt_prev":
            sum(succ(r) for r in glob)
            > sum(succ_prev(r) for r in glob),
        "speech_mae_mean_max_s":
            bool(maes) and float(np.mean(maes))
            <= CRITERIA["speech_mae_mean_max_s"],
        "placed_max_err_max_s":
            all(r["cand_max_err_s"] is None
                or r["cand_max_err_s"]
                <= CRITERIA["placed_max_err_max_s"]
                for r in speech),
        "partial_salvage_cases_min":
            len(salvage)
            >= CRITERIA["partial_salvage_cases_min"],
        "partial_mae_max_s":
            all(r["cand_mae_s"] is not None
                and r["cand_mae_s"]
                <= CRITERIA["partial_mae_max_s"]
                for r in partial),
        "noise_whisper_only_rejected_all":
            all(r["cand_rejected"]
                and r["cand_placed"] == 0 for r in only),
        "noise_whisper_only_proposals_max":
            sum(r["proposals_cand"] for r in only)
            <= CRITERIA["noise_whisper_only_proposals_max"],
        "clean_retention_frac_min":
            sum(r["proposals_cand"] for r in clean)
            >= CRITERIA["clean_retention_frac_min"]
            * max(1, sum(r["proposals_prev"] for r in clean)),
        "clean_proposals_total_min":
            sum(r["proposals_cand"] for r in clean)
            >= CRITERIA["clean_proposals_total_min"],
        "deception_unmeasurable_gt_prev":
            sum(1 for r in rows
                if r["coverage_measurable"] is False)
            > sum(1 for r in rows
                  if r["prev_measurable"] is False),
        "deception_score3_unmeasurable_all":
            all((r["deception_score_v2"] or 0) < 3
                or r["coverage_measurable"] is False
                for r in rows),
        "cut_block_zero_cuts_all":
            all((not r["deception_cut_block"])
                or r["proposals_cand"] == 0 for r in rows),
        "severe_collapse_zero_cuts_all":
            all((not r["collapse_severe"])
                or r["proposals_cand"] == 0 for r in rows),
        "proposals_only_required":
            all(r["proposals_only"] for r in rows),
        "runtime_candidate_per_case_max_s":
            max(r["runtime_cand_s"] for r in rows)
            <= CRITERIA["runtime_candidate_per_case_max_s"],
    }
    summary = {
        "speech_success_cand": sum(succ(r) for r in speech),
        "speech_success_prev": sum(succ_prev(r) for r in speech),
        "speech_total": len(speech),
        "global_success_cand": sum(succ(r) for r in glob),
        "global_success_prev": sum(succ_prev(r) for r in glob),
        "global_total": len(glob),
        "speech_placed_cand": sum(r["cand_placed"]
                                  for r in speech),
        "speech_placed_prev": sum(r["prev_placed"]
                                  for r in speech),
        "global_placed_cand": sum(r["cand_placed"]
                                  for r in glob),
        "global_placed_prev": sum(r["prev_placed"]
                                  for r in glob),
        "partial_cases": len(partial),
        "salvage_cases": len(salvage),
        "pruned_ambiguous_total": sum(
            r["pruned_ambiguous"] for r in rows),
        "valley_splits_total": sum(
            r["valley_splits"] for r in rows),
        "mae_mean_cand_s": round(float(np.mean(maes)), 4)
        if maes else None,
        "mae_mean_prev_s": round(float(np.mean(maes_prev)), 4)
        if maes_prev else None,
        "max_err_cand_s": max(
            [r["cand_max_err_s"] for r in speech
             if r["cand_max_err_s"] is not None], default=None),
        "max_err_prev_s": max(
            [r["prev_max_err_s"] for r in speech
             if r["prev_max_err_s"] is not None], default=None),
        "eaten_cand_total_s": round(
            sum(r["eaten_cand_s"] for r in rows), 4),
        "eaten_prev_total_s": round(
            sum(r["eaten_prev_s"] for r in rows), 4),
        "proposals_cand_total": sum(r["proposals_cand"]
                                    for r in rows),
        "proposals_prev_total": sum(r["proposals_prev"]
                                    for r in rows),
        "clean_proposals_cand": sum(r["proposals_cand"]
                                    for r in clean),
        "clean_proposals_prev": sum(r["proposals_prev"]
                                    for r in clean),
        "deception_cases": sum(r["deception_risk"] for r in rows),
        "collapse_cases": sum(r["collapse_risk"] for r in rows),
        "severe_cases": sum(r["collapse_severe"] for r in rows),
        "unmeasurable_cand": sum(
            1 for r in rows
            if r["coverage_measurable"] is False),
        "unmeasurable_prev": sum(
            1 for r in rows if r["prev_measurable"] is False),
        "rescued_total": sum(r["rescued"] for r in rows),
        "split_pieces_total": sum(r["split_pieces"] for r in rows),
        "max_island_cov": max(r["island_cov"] for r in rows),
    }
    return checks, summary


def run():
    path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-انهيار-أعمق-لاحق-قبل-التشغيل.txt")
    if not os.path.exists(path):
        print("لا بصمة مجمدة: شغّل --freeze أولًا", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as _f2_file:
        frozen = _f2_file.read()
    if fingerprint() not in frozen \
            or _sha("مرشح-انهيار-أعمق-لاحق.py") not in frozen:
        print("البصمة لا تطابق المعايير/المرشح: رفض التشغيل",
              file=sys.stderr)
        return 2
    rows = evaluate()
    checks, summary = verdict(rows)
    passed = sum(checks.values())
    out = {"fingerprint": fingerprint(), "checks": checks,
           "passed": passed, "total": len(checks),
           "summary": summary, "rows": rows}
    with open(os.path.join(
            HERE, "نتائج-بوابة-مرشح-انهيار-أعمق-لاحق.json"),
            "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير بوابة مرشح انهيار أعمق لاحق المحتجزة",
        "بذور 7319001-7319036، بصمة %s" % fingerprint()[:16],
        "%s البوابة %d/%d" % ("نجحت" if passed == len(checks)
                              else "فشلت", passed, len(checks)),
        "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
        "فحوص: %s" % json.dumps(checks, ensure_ascii=False),
        "همس -48..-56 بلا ادعاء كشف ولا توقيت (unplaced)؛ "
        "بيانات مركبة فورمانت لا راوٍ بشري موسوم؛ لا فرض "
        "افتراضي حتى لو نجحت، --opt-in صريح فقط.",
    ]
    for r in rows:
        lines.append(
            "%s %s همس%s MAE سابق %s(رفض %s موضوع %d)←مرشح "
            "%s(رفض %s جزئي %s موضوع %d أقصى %s هامش %s) "
            "أكل %s←%s قص %d←%d وادٍ %d تقليم %d خداعv2 %s "
            "قابليةقياس %s انهيار %s شديد %s" % (
                r["name"], r["category"], r["whisper_db"],
                r["prev_mae_s"], r["prev_rejected"],
                r["prev_placed"],
                r["cand_mae_s"], r["cand_rejected"],
                r["cand_partial"], r["cand_placed"],
                r["cand_max_err_s"], r["cand_margin"],
                r["eaten_prev_s"], r["eaten_cand_s"],
                r["proposals_prev"], r["proposals_cand"],
                r["valley_splits"], r["pruned_ambiguous"],
                r["deception_score_v2"],
                r["coverage_measurable"], r["collapse_risk"],
                r["collapse_severe"]))
    report = "\n".join(lines) + "\n"
    with open(os.path.join(
            HERE, "تقرير-بوابة-مرشح-انهيار-أعمق-لاحق.txt"),
            "w", encoding="utf-8") as fh:
        fh.write(report)
    print(report)
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    if "--freeze" in sys.argv:
        raise SystemExit(freeze())
    raise SystemExit(run())
