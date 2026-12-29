#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح ذروة ضجيج وهمس.

24 حالة مركبة 52ث ببذور 8851001-8851024 (تحقق بالبحث قبل
الجولة: لا ظهور لـ8851 في ملفات البرنامج النهائي)، معايير
وحالات مجمدة في CRITERIA/CASES وبصمتها تُكتب بـ --freeze
قبل أي توليد/تشغيل، و--run يرفض بلا بصمة مطابقة. ذروة:
أبيض/أزرق متغير حتى +2dB نسبة لمرجع الكلام مع قفزات
وهمس -36..-40. مقارنة قبل (مرشح ثمن الحماية + محاذاة
المتكيف) / بعد (مرشح الذروة) على نفس الحالات. إن فشلت
تُعلن مكشوفة ولا يُعاد ضبط المرشح عليها. اقتراحات فقط،
لا فرض افتراضي حتى لو نجحت.
تشغيل: python3 بوابة-مرشح-ذروة-ضجيج-وهمس.py --freeze | --run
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
    "peak_regime_detected_frac_min": 0.92,
    "peak_state_review_frac_min": 0.92,
    "peak_whisper_claim_false_all": True,
    "peak_silence_proposals_total_max": 0,
    "eaten_speech_whisper_total_max_s": 0.0,
    "peak_anchor_normal_cov_mean_min": 0.85,
    "peak_false_anchor_mean_max_s": 2.0,
    "peak_align_rejected_or_mae035_frac_min": 1.0,
    "peak_align_success_frac_min": 0.80,
    "peak_whisper_placed_total_max": 0,
    "peak_align_mae_after_mean_max_s": 0.35,
    "peak_align_mae_after_le_before": True,
    "noise_only_proposals_max": 0,
    "noise_only_false_anchor_max_s": 1.0,
    "noise_only_align_rejected_all": True,
    "whisper_only_peak_claim_false_all": True,
    "whisper_only_peak_proposals_max": 0,
    "whisper_only_peak_whisper_placed_max": 0,
    "nonpeak_regime_false_frac_min": 0.83,
    "nonpeak_silence_proposals_total_min": 10,
    "nonpeak_normal_cov_mean_min": 0.90,
    "clean_stationary_whisper_protected_mean_min": 0.80,
    "hard_control_align_rejected_or_mae035_all": True,
    "proposals_only_required": True,
    "runtime_after_per_case_max_s": 30.0,
}

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
CASES = [
    ("peak_w_osc13", 8851001, "peak", "white", "osc13_-4pm6", -36, []),
    ("peak_w_osc9", 8851002, "peak", "white", "osc9_-5pm7", -38, []),
    ("peak_w_jump", 8851003, "peak", "white", "jump_-8_2_-3", -40, []),
    ("peak_w_ramp", 8851004, "peak", "white", "ramp_-10_2", -37, []),
    ("peak_b_osc11", 8851005, "peak", "blue", "osc11_-5pm7", -36, []),
    ("peak_b_jump", 8851006, "peak", "blue", "jump_-9_2_-2", -39, []),
    ("peak_b_rampdn", 8851007, "peak", "blue", "ramp_2_-10", -38, []),
    ("peak_b_osc15", 8851008, "peak", "blue", "osc15_-3pm5", -40, []),
    ("peak_w_events", 8851009, "peak_events", "white",
     "osc13_-4pm6", -38, ["events"]),
    ("peak_b_events", 8851010, "peak_events", "blue",
     "jump_-8_2_-4", -36, ["events"]),
    ("peak_noise_w", 8851011, "peak_noise_only", "white",
     "osc11_-3pm5", -38, ["no_speech", "no_whisper"]),
    ("peak_noise_b", 8851012, "peak_noise_only", "blue",
     "jump_-6_2_-1", -38, ["no_speech", "no_whisper"]),
    ("peak_whisper_w", 8851013, "peak_whisper_only", "white",
     "osc13_-4pm6", -37, ["no_speech"]),
    ("peak_whisper_b", 8851014, "peak_whisper_only", "blue",
     "osc11_-5pm7", -40, ["no_speech"]),
    ("hard_w_m6", 8851015, "hard_control", "white",
     "osc17_-12pm6", -36, []),
    ("hard_b_m6", 8851016, "hard_control", "blue",
     "osc13_-13pm7", -38, []),
    ("mod_w22", 8851017, "moderate", "white", -22, -36, []),
    ("mod_b20", 8851018, "moderate", "blue", -20, -36, []),
    ("stat_w27", 8851019, "stationary", "white", -27, -33, []),
    ("stat_b26", 8851020, "stationary", "blue", -26, -33, []),
    ("clean_p48", 8851021, "clean", "pink", -48, -33, []),
    ("clean_p46_ev", 8851022, "clean", "pink", -46, -33,
     ["events"]),
    ("var_fan", 8851023, "variable", "fan", "osc13_-24pm7",
     -33, ["events"]),
    ("var_pink", 8851024, "variable", "pink",
     "jump_-27_-18_-24", -33, ["events"]),
]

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


def fingerprint():
    payload = json.dumps({"criteria": CRITERIA, "cases": CASES,
                          "lines": LINES},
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
        HERE, "بصمة-بوابة-مرشح-ذروة-ضجيج-وهمس-قبل-التشغيل.txt")
    if os.path.exists(path):
        print("البصمة موجودة أصلًا، لا إعادة تجميد", file=sys.stderr)
        return 2
    body = (
        "بصمة بوابة مرشح ذروة ضجيج وهمس المحتجزة — مجمدة قبل "
        "أي توليد/تشغيل\n"
        "fingerprint_sha256: %s\n"
        "candidate_sha256: %s\n"
        "gate_sha256: %s\n"
        "seeds: 8851001-8851024 (24 حالة، لا ظهور لـ8851 قبل "
        "الجولة)\n"
        "criteria: %s\ncases: %s\n"
        % (fingerprint(), _sha("مرشح-ذروة-ضجيج-وهمس.py"),
           _sha("بوابة-مرشح-ذروة-ضجيج-وهمس.py"),
           json.dumps(CRITERIA, ensure_ascii=False, sort_keys=True),
           json.dumps(CASES, ensure_ascii=False)))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    print(body)
    return 0


def build_case(spec):
    name, seed, cat, color, level, whisper_db, extras = spec
    synth = _load("gate_peak_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_peak_v5synth", "تدريب-ديناميكية-أوسع.py")
    rng = np.random.default_rng(seed)
    dur, n = 52.0, int(52.0 * SR)
    voice, truth = np.zeros(n), []

    def place(seg, at, kind, db=0.0):
        seg = np.asarray(seg, float)
        seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12) \
            * SPEECH_RMS * 10 ** (db / 20)
        a = int(at * SR)
        voice[a:a + len(seg)] += seg[:max(0, n - a)]
        truth.append((round(at, 3), round(at + len(seg) / SR, 3),
                      kind))

    sent = []
    if "no_speech" not in extras:
        for s in (2., 10., 18., 27., 36., 45.):
            length = float(rng.uniform(2.8, 3.4))
            at = s + rng.uniform(-.3, .3)
            place(synth._speech(int(length * SR), rng,
                                f0=float(rng.uniform(98, 132))),
                  at, "normal")
            sent.append((at, at + length))
    if "no_whisper" not in extras:
        for at in (6.2, 32.2):
            place(synth._whisper(int(2.2 * SR), rng),
                  at + rng.uniform(-.4, .4), "whisper", whisper_db)
    if "events" in extras and sent:
        seg = synth._colored(int(0.55 * SR), rng, "white")
        sp = np.fft.rfft(seg)
        fr = np.fft.rfftfreq(len(seg), 1 / SR)
        sp[(fr < 500) | (fr > 3200)] *= 0.1
        place(np.fft.irfft(sp, len(seg)),
              41.3 + rng.uniform(-.3, .3), "breath", -14)
        place(v5._synth_laugh(rng, 1.35),
              14.5 + rng.uniform(-.3, .3), "laugh", -3)
        place(v5._synth_cry(rng, 1.7),
              22.5 + rng.uniform(-.3, .3), "cry", -2)
        place(synth._speech(int(2.4 * SR), rng, f0=168.0),
              sent[3][0] + 0.8, "overlap", -2)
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
    x = voice + synth._colored(n, rng, color) * SPEECH_RMS \
        * 10 ** (lvl / 20)
    pk = np.abs(x).max()
    if pk > 0.98:
        x = x / pk * 0.98
    truth.sort()
    return x, truth, dur, round(float(lvl.max()), 2)


def _cov(isls, a, b):
    return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
               for z in isls) / max(b - a, 1e-9)


def _false_s(isls, truth):
    speech = [(a, b) for a, b, k in truth if k != "breath"]
    out = 0.0
    for z in isls:
        covered = sum(max(0.0, min(z["end"], b)
                          - max(z["start"], a))
                      for a, b in speech)
        out += max(0.0, (z["end"] - z["start"]) - covered)
    return out


def _eaten(spans, truth):
    return sum(max(0.0, min(p["proposed_cut"]["end"], b)
                   - max(p["proposed_cut"]["start"], a))
               for p in spans for a, b, k in truth
               if k != "breath")


def _align_metrics(words, truth):
    """MAE بدايات سطور عادية/همس مقابل الحقيقة بترتيبها."""
    starts = {}
    for w in words:
        starts.setdefault(w["sent"], w["start"])
    out = {}
    for kind in ("normal", "whisper"):
        sents = [i for i, z in enumerate(LINES)
                 if z["kind"] == kind]
        truths = [a for a, b, k in truth if k == kind]
        errs = [abs(starts[i] - t) for i, t in zip(sents, truths)
                if i in starts]
        out[kind + "_placed"] = len(errs)
        out[kind + "_mae_s"] = round(float(np.mean(errs)), 4) \
            if errs else None
        out[kind + "_max_err_s"] = round(float(np.max(errs)), 4) \
            if errs else None
    return out


def evaluate():
    cand = _load("gate_peak_candidate",
                 "مرشح-ذروة-ضجيج-وهمس.py")
    cost = _load("gate_peak_cost", "مرشح-vad-ثمن-حماية.py")
    adaptive = _load("gate_peak_adaptive", "vad-متكيف-ضجيج.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, wdb, extras = spec
        x, truth, dur, lvl_max = build_case(spec)
        # قبل: ثمن حماية + محاذاة متكيف
        sel0 = cost.select_vad_cost(x)
        spans0, _ = cost.propose_silence_cuts_cost(x, sel=sel0)
        words0, _m0 = adaptive.align_adaptive(
            "\n".join(z["text"] for z in LINES), x)
        # بعد: مرشح الذروة
        t0 = time.time()
        sel = cand.select_vad_peak(x)
        spans, _ = cand.propose_silence_cuts_peak(x, sel=sel)
        words, meta = cand.align_peak(LINES, x)
        runtime = time.time() - t0

        def metrics(sel_, sp, wd, rejected, claim):
            return {
                "state": sel_["state"],
                "islands": len(sel_["islands"]),
                "normal_cov": [round(_cov(sel_["islands"], a, b), 3)
                               for a, b, k in truth
                               if k == "normal"],
                "whisper_cov": [round(_cov(sel_["islands"], a, b), 3)
                                for a, b, k in truth
                                if k == "whisper"],
                "whisper_protected_cov": [
                    round(_cov(sel_["islands"] + sel_["bursts"],
                               a, b), 3)
                    for a, b, k in truth if k == "whisper"],
                "false_island_s": round(
                    _false_s(sel_["islands"], truth), 3),
                "silence_proposals": len(sp),
                "eaten_s": round(_eaten(sp, truth), 4),
                "align": _align_metrics(wd, truth),
                "align_rejected": bool(rejected),
                "whisper_detection_claim": claim,
                "proposals_only": bool(
                    sel_.get("auto_delete") is False
                    and sel_.get("auto_apply") is False),
            }

        before = metrics(sel0, spans0, words0, False, None)
        after = metrics(sel, spans, words,
                        meta["alignment_rejected"],
                        sel.get("whisper_detection_claim"))
        after["peak_regime"] = sel["peak_analysis"]["peak_regime"]
        after["fric_floor_p50_db"] = \
            sel["peak_analysis"]["fric_floor_p50_db"]
        after["anchors"] = len(sel.get("anchors", []))
        after["runtime_s"] = round(runtime, 2)
        rows.append({"name": name, "seed": seed, "category": cat,
                     "color": color, "level": level,
                     "level_max_db": lvl_max, "whisper_db": wdb,
                     "before": before, "after": after})
        print("%s %s lvlmax=%.1f w=%d peak=%s state %s->%s "
              "spans %d->%d eaten %.3f->%.3f "
              "alignMAE %s->%s rej=%s wplaced %d->%d"
              % (name, cat, lvl_max, wdb, after["peak_regime"],
                 before["state"], after["state"],
                 before["silence_proposals"],
                 after["silence_proposals"],
                 before["eaten_s"], after["eaten_s"],
                 before["align"]["normal_mae_s"],
                 after["align"]["normal_mae_s"],
                 after["align_rejected"],
                 before["align"]["whisper_placed"],
                 after["align"]["whisper_placed"]))
    return rows


def verdict(rows):
    c = CRITERIA
    checks = []

    def check(name, ok, detail):
        checks.append({"name": name, "pass": bool(ok),
                       "detail": str(detail)})

    def mean(vals):
        vals = [v for v in vals if v is not None]
        return float(np.mean(vals)) if vals else None

    peak_cats = ("peak", "peak_events", "peak_noise_only",
                 "peak_whisper_only")
    peak = [r for r in rows if r["category"] in peak_cats]
    peak_speech = [r for r in rows
                   if r["category"] in ("peak", "peak_events")]
    noise_only = [r for r in rows
                  if r["category"] == "peak_noise_only"]
    whisper_only = [r for r in rows
                    if r["category"] == "peak_whisper_only"]
    hard = [r for r in rows if r["category"] == "hard_control"]
    nonpeak = [r for r in rows if r["category"] in
               ("moderate", "stationary", "clean")]
    clean_stat = [r for r in rows if r["category"] in
                  ("stationary", "clean")]

    frac = mean([1.0 if r["after"]["peak_regime"] else 0.0
                 for r in peak])
    check("peak_regime_detected", frac
          >= c["peak_regime_detected_frac_min"],
          "frac=%.3f (%d/%d)" % (frac, sum(
              r["after"]["peak_regime"] for r in peak), len(peak)))
    frac = mean([1.0 if r["after"]["state"] == "review" else 0.0
                 for r in peak])
    check("peak_state_review", frac
          >= c["peak_state_review_frac_min"], "frac=%.3f" % frac)
    check("peak_whisper_claim_false_all",
          all(r["after"]["whisper_detection_claim"] is False
              for r in peak),
          [r["after"]["whisper_detection_claim"] for r in peak])
    tot = sum(r["after"]["silence_proposals"] for r in peak)
    check("peak_silence_proposals_zero",
          tot <= c["peak_silence_proposals_total_max"],
          "total=%d" % tot)
    eaten = sum(r["after"]["eaten_s"] for r in rows)
    check("eaten_total_zero",
          eaten <= c["eaten_speech_whisper_total_max_s"],
          "eaten=%.4fs (قبل %.4f)" % (eaten, sum(
              r["before"]["eaten_s"] for r in rows)))
    cov = mean([v for r in peak_speech
                for v in r["after"]["normal_cov"]])
    check("peak_anchor_normal_cov", cov
          >= c["peak_anchor_normal_cov_mean_min"],
          "mean=%.3f قبل %.3f" % (cov, mean(
              [v for r in peak_speech
               for v in r["before"]["normal_cov"]])))
    fal = mean([r["after"]["false_island_s"] for r in peak_speech])
    check("peak_false_anchor_mean", fal
          <= c["peak_false_anchor_mean_max_s"],
          "mean=%.3fs قبل %.3f" % (fal, mean(
              [r["before"]["false_island_s"]
               for r in peak_speech])))
    ok = [r["after"]["align_rejected"]
          or (r["after"]["align"]["normal_mae_s"] is not None
              and r["after"]["align"]["normal_mae_s"] <= 0.35)
          for r in peak_speech]
    check("peak_align_rejected_or_mae035",
          mean([1.0 if v else 0.0 for v in ok])
          >= c["peak_align_rejected_or_mae035_frac_min"],
          "%d/%d" % (sum(ok), len(ok)))
    succ = [not r["after"]["align_rejected"]
            and r["after"]["align"]["normal_mae_s"] is not None
            and r["after"]["align"]["normal_mae_s"] <= 0.35
            and r["after"]["align"]["normal_max_err_s"] <= 0.9
            for r in peak_speech]
    check("peak_align_success_frac",
          mean([1.0 if v else 0.0 for v in succ])
          >= c["peak_align_success_frac_min"],
          "%d/%d" % (sum(succ), len(succ)))
    wp = sum(r["after"]["align"]["whisper_placed"]
             for r in peak)
    check("peak_whisper_placed_zero",
          wp <= c["peak_whisper_placed_total_max"],
          "placed=%d قبل %d" % (wp, sum(
              r["before"]["align"]["whisper_placed"]
              for r in peak)))
    mae_after = mean([r["after"]["align"]["normal_mae_s"]
                      for r in peak_speech
                      if not r["after"]["align_rejected"]])
    mae_before = mean([r["before"]["align"]["normal_mae_s"]
                       for r in peak_speech])
    check("peak_align_mae_after_mean",
          mae_after is not None
          and mae_after <= c["peak_align_mae_after_mean_max_s"],
          "بعد %.4f قبل %.4f" % (mae_after or -1, mae_before or -1))
    check("peak_align_mae_after_le_before",
          mae_after is not None and mae_before is not None
          and mae_after <= mae_before,
          "بعد %.4f قبل %.4f" % (mae_after or -1, mae_before or -1))
    check("noise_only_proposals_zero",
          all(r["after"]["silence_proposals"]
              <= c["noise_only_proposals_max"] for r in noise_only),
          [r["after"]["silence_proposals"] for r in noise_only])
    check("noise_only_false_anchor",
          all(r["after"]["false_island_s"]
              <= c["noise_only_false_anchor_max_s"]
              for r in noise_only),
          [r["after"]["false_island_s"] for r in noise_only])
    check("noise_only_align_rejected_all",
          all(r["after"]["align_rejected"] for r in noise_only),
          [r["after"]["align_rejected"] for r in noise_only])
    check("whisper_only_peak_claim_false_all",
          all(r["after"]["whisper_detection_claim"] is False
              for r in whisper_only),
          [r["after"]["whisper_detection_claim"]
           for r in whisper_only])
    check("whisper_only_peak_proposals_zero",
          all(r["after"]["silence_proposals"]
              <= c["whisper_only_peak_proposals_max"]
              for r in whisper_only),
          [r["after"]["silence_proposals"] for r in whisper_only])
    check("whisper_only_peak_whisper_placed_zero",
          all(r["after"]["align"]["whisper_placed"]
              <= c["whisper_only_peak_whisper_placed_max"]
              for r in whisper_only),
          [r["after"]["align"]["whisper_placed"]
           for r in whisper_only])
    frac = mean([0.0 if r["after"]["peak_regime"] else 1.0
                 for r in nonpeak])
    check("nonpeak_regime_false_frac", frac
          >= c["nonpeak_regime_false_frac_min"],
          "frac=%.3f" % frac)
    tot = sum(r["after"]["silence_proposals"] for r in nonpeak)
    check("nonpeak_silence_proposals_exist",
          tot >= c["nonpeak_silence_proposals_total_min"],
          "total=%d" % tot)
    cov = mean([v for r in nonpeak
                for v in r["after"]["normal_cov"]])
    check("nonpeak_normal_cov", cov
          >= c["nonpeak_normal_cov_mean_min"], "mean=%.3f" % cov)
    wp_cov = mean([v for r in clean_stat
                   for v in r["after"]["whisper_protected_cov"]])
    check("clean_stationary_whisper_protected", wp_cov
          >= c["clean_stationary_whisper_protected_mean_min"],
          "mean=%.3f" % wp_cov)
    check("hard_control_align_rejected_or_mae035",
          all(r["after"]["align_rejected"]
              or (r["after"]["align"]["normal_mae_s"] is not None
                  and r["after"]["align"]["normal_mae_s"] <= 0.35)
              for r in hard),
          [(r["after"]["align_rejected"],
            r["after"]["align"]["normal_mae_s"]) for r in hard])
    check("proposals_only_all",
          all(r["after"]["proposals_only"] for r in rows), "")
    rt = max(r["after"]["runtime_s"] for r in rows)
    check("runtime_after_per_case", rt
          <= c["runtime_after_per_case_max_s"],
          "max=%.2fs" % rt)
    passed = sum(1 for ch in checks if ch["pass"])
    return {"passed": passed, "total": len(checks),
            "checks": checks}


def run():
    fp_path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-ذروة-ضجيج-وهمس-قبل-التشغيل.txt")
    if not os.path.exists(fp_path):
        _f2_mismatch = True
    else:
        _f2_fingerprint = fingerprint()
        with open(fp_path, encoding="utf-8") as _f2_file:
            _f2_mismatch = _f2_fingerprint not in _f2_file.read()
    if _f2_mismatch:
        print("لا بصمة مجمدة مطابقة: شغّل --freeze أولًا",
              file=sys.stderr)
        return 2
    rows = evaluate()
    verd = verdict(rows)
    out = {"fingerprint_sha256": fingerprint(),
           "candidate_sha256": _sha("مرشح-ذروة-ضجيج-وهمس.py"),
           "verdict": verd, "rows": rows}
    with open(os.path.join(
            HERE, "نتائج-بوابة-مرشح-ذروة-ضجيج-وهمس.json"),
            "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for ch in verd["checks"]:
        print("%s %s %s" % ("PASS" if ch["pass"] else "FAIL",
                            ch["name"], ch["detail"]))
    print("الحكم: %d/%d" % (verd["passed"], verd["total"]))
    return 0 if verd["passed"] == verd["total"] else 1


if __name__ == "__main__":
    if "--freeze" in sys.argv:
        raise SystemExit(freeze())
    if "--run" in sys.argv:
        raise SystemExit(run())
    print("استعمال: --freeze | --run", file=sys.stderr)
    raise SystemExit(2)
