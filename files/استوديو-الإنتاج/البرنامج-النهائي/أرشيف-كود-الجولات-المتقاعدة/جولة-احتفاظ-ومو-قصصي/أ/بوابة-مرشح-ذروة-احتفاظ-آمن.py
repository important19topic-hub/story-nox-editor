#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح ذروة احتفاظ آمن (مسار أ).

32 حالة مركبة 52ث ببذور 9942001-9942032 (تحقق بالبحث قبل
الجولة: لا أثر لهذه البذور في الكود/حالة البناء)، معايير
وحالات مجمدة في CRITERIA/CASES وبصمتها تُكتب بـ --freeze
قبل أي توليد/تشغيل، و--run يرفض بلا بصمة مطابقة ولا يُعاد
ضبط المرشح عليها بعد كشفها. مقارنة ثلاثية على نفس الحالات:
قائم بلا حرس (مرشح ذروة ضجيج وهمس) لاحتفاظ النظام الآمن،
ولاحق (مرشح ذروة ضجيج لاحق، فشل 29/30 احتفاظ 0.60) قبل،
ومرشح الاحتفاظ الآمن بعد. تركيز: احتفاظ آمن >=0.80 دون
إعادة أكل أو جزر زائفة أو ادعاء كشف همس. اقتراحات فقط،
لا فرض افتراضي أبدًا من بيانات مركبة حتى لو نجحت؛ opt-in
صريح فقط. تشغيل: --freeze | --run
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
PROG = os.path.join(HERE, "..", "..", "البرنامج-النهائي")
SPEECH_RMS = 0.22

CRITERIA = {
    "peak_regime_detected_frac_min": 0.92,
    "peak_state_review_frac_min": 0.92,
    "peak_whisper_claim_false_all": True,
    "peak_silence_proposals_total_max": 0,
    "eaten_total_max_s": 0.0,
    "medium_eaten_max_s": 0.0,
    "safe_eaten_max_s": 0.0,
    "peak_anchor_normal_cov_mean_min": 0.85,
    "peak_false_anchor_mean_max_s": 2.0,
    "peak_align_rejected_or_mae035_frac_min": 1.0,
    "peak_align_success_frac_min": 0.75,
    "events_weather_rejected_or_mae035_all": True,
    "event_suspect_or_no_extra_frac_min": 0.80,
    "peak_whisper_placed_total_max": 0,
    "peak_align_mae_mean_max_s": 0.35,
    "peak_align_mae_le_later": True,
    "noise_only_proposals_max": 0,
    "noise_only_false_anchor_max_s": 1.0,
    "noise_only_align_rejected_all": True,
    "whisper_only_claim_false_all": True,
    "whisper_only_proposals_max": 0,
    "whisper_only_whisper_placed_max": 0,
    "nonpeak_regime_false_frac_min": 0.83,
    "safe_regime_retention_frac_min": 0.80,
    "safe_regime_proposals_total_min": 12,
    "safe_after_ge_later": True,
    "nonpeak_silence_proposals_total_min": 12,
    "nonpeak_normal_cov_mean_min": 0.90,
    "clean_stationary_whisper_protected_mean_min": 0.80,
    "nonpeak_align_rejected_or_mae035_all": True,
    "hard_control_rejected_or_mae035_all": True,
    "review_no_speech_proposals_max": 0,
    "proposals_only_required": True,
    "runtime_candidate_per_case_max_s": 30.0,
}

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
CASES = [
    ("peak_w_osc", 9942001, "peak", "white", "osc12_-5pm6", -38, []),
    ("peak_w_jump", 9942002, "peak", "white", "jump_-8_2_-4", -37, []),
    ("peak_b_osc", 9942003, "peak", "blue", "osc14_-6pm7", -39, []),
    ("peak_b_ramp", 9942004, "peak", "blue", "ramp_-10_2", -36, []),
    ("peak_w_rampdn", 9942005, "peak", "white", "ramp_2_-12", -40, []),
    ("peak_b_jump", 9942006, "peak", "blue", "jump_-9_2_-3", -38, []),
    ("peak_w_events", 9942007, "peak_events", "white",
     "jump_-8_2_-3", -37, ["events"]),
    ("peak_b_events", 9942008, "peak_events", "blue",
     "osc12_-5pm6", -39, ["events"]),
    ("peak_w_events2", 9942009, "peak_events", "white",
     "osc14_-4pm7", -36, ["events"]),
    ("peak_b_events2", 9942010, "peak_events", "blue",
     "ramp_-9_2", -40, ["events"]),
    ("peak_w_weather", 9942011, "peak_weather", "white",
     "jump_-7_2_-4", -38, ["weather"]),
    ("peak_b_weather", 9942012, "peak_weather", "blue",
     "osc12_-4pm6", -37, ["weather"]),
    ("peak_noise_w", 9942013, "peak_noise_only", "white",
     "jump_-6_2_-2", -38, ["no_speech", "no_whisper"]),
    ("peak_noise_b", 9942014, "peak_noise_only", "blue",
     "osc12_-4pm5", -38, ["no_speech", "no_whisper"]),
    ("peak_whisper_w", 9942015, "peak_whisper_only", "white",
     "jump_-8_2_-3", -37, ["no_speech"]),
    ("hard_w_m6", 9942016, "hard_control", "white",
     "osc14_-13pm6", -38, []),
    ("hard_b_m6", 9942017, "hard_control", "blue",
     "osc12_-12pm7", -37, []),
    ("mod_w23", 9942018, "moderate", "white", -23, -37, []),
    ("mod_b21", 9942019, "moderate", "blue", -21, -36, []),
    ("mod_w26", 9942020, "moderate", "white", -26, -40, []),
    ("mod_w_osc", 9942021, "moderate", "white",
     "osc12_-25pm5", -38, []),
    ("stat_w30", 9942022, "stationary", "white", -30, -33, []),
    ("stat_b29", 9942023, "stationary", "blue", -29, -33, []),
    ("clean_p47", 9942024, "clean", "pink", -47, -33, []),
    ("clean_p45_ev", 9942025, "clean", "pink", -45, -33,
     ["events"]),
    ("clean_w44", 9942026, "clean", "white", -44, -35, []),
    ("var_fan", 9942027, "variable", "fan", "osc12_-25pm7",
     -33, ["events"]),
    ("var_pink", 9942028, "variable", "pink",
     "jump_-28_-19_-25", -33, ["events"]),
    ("var_fan2", 9942029, "variable", "fan",
     "jump_-30_-20_-27", -34, ["events"]),
    ("var_pink_osc", 9942030, "variable", "pink",
     "osc14_-26pm6", -34, ["events"]),
    ("clean_p50", 9942031, "clean", "pink", -50, -36, []),
    ("mod_w_weather", 9942032, "moderate_weather", "white",
     -24, -38, ["weather"]),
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


def _load(key, filename, base=PROG):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(base, filename))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


CAND_PATH = os.path.join(PROG, "مرشح-ذروة-احتفاظ-آمن.py")
GATE_PATH = os.path.abspath(__file__)
FP_PATH = os.path.join(
    HERE, "بصمة-بوابة-مرشح-ذروة-احتفاظ-آمن-قبل-التشغيل.txt")
RESULTS_PATH = os.path.join(
    HERE, "نتائج-بوابة-مرشح-ذروة-احتفاظ-آمن.json")


def freeze():
    if os.path.exists(FP_PATH):
        print("البصمة موجودة أصلًا، لا إعادة تجميد", file=sys.stderr)
        return 2
    body = (
        "بصمة بوابة مرشح ذروة احتفاظ آمن المحتجزة — مجمدة قبل "
        "أي توليد/تشغيل\n"
        "fingerprint_sha256: %s\n"
        "candidate_sha256: %s\n"
        "gate_sha256: %s\n"
        "seeds: 9942001-9942032 (32 حالة، تحقق بالبحث قبل "
        "الجولة: لا أثر لهذه البذور في الكود/حالة البناء)\n"
        "criteria: %s\ncases: %s\n"
        % (fingerprint(), _sha(CAND_PATH), _sha(GATE_PATH),
           json.dumps(CRITERIA, ensure_ascii=False, sort_keys=True),
           json.dumps(CASES, ensure_ascii=False)))
    with open(FP_PATH, "w", encoding="utf-8") as fh:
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
    synth = _load("gate_safe_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_safe_v5synth", "تدريب-ديناميكية-أوسع.py")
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
    if "weather" in extras and sent:
        for at, lo, hi, kind in ((14.0, 60, 500, "wind"),
                                 (22.3, 1500, 6500, "rain")):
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
               if k not in ("breath", "wind", "rain"))


def _align_metrics(words, truth):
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
    cand = _load("gate_safe_candidate", "مرشح-ذروة-احتفاظ-آمن.py")
    later = _load("gate_safe_later", "مرشح-ذروة-ضجيج-لاحق.py")
    prev = later._prevmod()
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, wdb, extras = spec
        x, truth, dur, lvl_max = build_case(spec)
        # قائم بلا حرس (احتفاظ) + لاحق (قبل) + مرشح (بعد)
        sel0 = prev.select_vad_peak(x)
        spans0, _ = prev.propose_silence_cuts_peak(x, sel=sel0)
        sel1 = later.select_vad_peak_later(x)
        spans1, _ = later.propose_silence_cuts_peak_later(
            x, sel=sel1)
        words1, meta1 = later.align_peak_later(LINES, x)
        t0 = time.time()
        sel = cand.select_vad_peak_safe_retention(x)
        spans, sel2 = cand.propose_silence_cuts_peak_safe_retention(
            x, sel=sel)
        words, meta = cand.align_peak_safe_retention(LINES, x)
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

        unguarded = {"silence_proposals": len(spans0),
                     "eaten_s": round(_eaten(spans0, truth), 4)}
        before = metrics(sel1, spans1, words1,
                         meta1["alignment_rejected"],
                         sel1.get("whisper_detection_claim"))
        after = metrics(sel, spans, words,
                        meta["alignment_rejected"],
                        sel.get("whisper_detection_claim"))
        after["peak_regime"] = sel["peak_analysis"]["peak_regime"]
        after["fric_floor_p50_db"] = \
            sel["peak_analysis"]["fric_floor_p50_db"]
        after["medium_whisper_risk"] = sel.get(
            "medium_whisper_risk")
        after["anchors"] = len(meta.get("anchors", []))
        after["event_suspect_anchors"] = len(
            meta.get("event_suspect_anchors", []))
        after["ambiguity_margin"] = meta.get("ambiguity_margin")
        after["silence_guard"] = {
            k: sel2.get("silence_guard", {}).get(k)
            for k in ("spans_in", "spans_kept", "spans_blocked",
                      "cut_fraction")}
        after["runtime_s"] = round(runtime, 2)
        rows.append({"name": name, "seed": seed, "category": cat,
                     "color": color, "level": level,
                     "level_max_db": lvl_max, "whisper_db": wdb,
                     "unguarded": unguarded,
                     "before": before, "after": after})
        print("%s %s lvlmax=%.1f w=%d peak=%s fric=%s state %s "
              "spans %d/%d->%d eaten %.3f/%.3f->%.3f alignMAE "
              "%s->%s rej=%s/%s susp=%d wplaced %d"
              % (name, cat, lvl_max, wdb, after["peak_regime"],
                 after["fric_floor_p50_db"], after["state"],
                 unguarded["silence_proposals"],
                 before["silence_proposals"],
                 after["silence_proposals"],
                 unguarded["eaten_s"], before["eaten_s"],
                 after["eaten_s"],
                 before["align"]["normal_mae_s"],
                 after["align"]["normal_mae_s"],
                 before["align_rejected"],
                 after["align_rejected"],
                 after["event_suspect_anchors"],
                 after["align"]["whisper_placed"]), flush=True)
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

    def rej_or_mae(r, side="after"):
        a = r[side]
        return a["align_rejected"] or (
            a["align"]["normal_mae_s"] is not None
            and a["align"]["normal_mae_s"] <= 0.35)

    peak_cats = ("peak", "peak_events", "peak_weather",
                 "peak_noise_only", "peak_whisper_only")
    peak = [r for r in rows if r["category"] in peak_cats]
    peak_speech = [r for r in rows if r["category"] in
                   ("peak", "peak_events", "peak_weather")]
    ev_wx = [r for r in rows if r["category"] in
             ("peak_events", "peak_weather")]
    noise_only = [r for r in rows
                  if r["category"] == "peak_noise_only"]
    whisper_only = [r for r in rows
                    if r["category"] == "peak_whisper_only"]
    hard = [r for r in rows if r["category"] == "hard_control"]
    medium = [r for r in rows if r["category"] in
              ("moderate", "moderate_weather")]
    nonpeak = [r for r in rows if r["category"] in
               ("moderate", "moderate_weather", "stationary",
                "clean", "variable")]
    clean_stat = [r for r in rows if r["category"] in
                  ("stationary", "clean")]
    safe = [r for r in rows
            if r["after"]["fric_floor_p50_db"] is not None
            and r["after"]["fric_floor_p50_db"] < -38.0
            and r["category"] in ("clean", "variable",
                                  "stationary")]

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
    check("eaten_total_zero", eaten <= c["eaten_total_max_s"],
          "eaten=%.4fs (بلا حرس %.4f لاحق %.4f)" % (
              eaten, sum(r["unguarded"]["eaten_s"] for r in rows),
              sum(r["before"]["eaten_s"] for r in rows)))
    med_eaten = sum(r["after"]["eaten_s"] for r in medium)
    check("medium_eaten_zero", med_eaten <= c["medium_eaten_max_s"],
          "medium eaten=%.4fs (بلا حرس %.4f لاحق %.4f) spans "
          "بلا حرس/لاحق/مرشح %d/%d/%d"
          % (med_eaten,
             sum(r["unguarded"]["eaten_s"] for r in medium),
             sum(r["before"]["eaten_s"] for r in medium),
             sum(r["unguarded"]["silence_proposals"]
                 for r in medium),
             sum(r["before"]["silence_proposals"] for r in medium),
             sum(r["after"]["silence_proposals"] for r in medium)))
    safe_eaten = sum(r["after"]["eaten_s"] for r in safe)
    check("safe_eaten_zero", safe_eaten <= c["safe_eaten_max_s"],
          "safe eaten=%.4fs (بلا حرس %.4f لاحق %.4f)"
          % (safe_eaten,
             sum(r["unguarded"]["eaten_s"] for r in safe),
             sum(r["before"]["eaten_s"] for r in safe)))
    cov = mean([v for r in peak_speech
                for v in r["after"]["normal_cov"]])
    check("peak_anchor_normal_cov", cov
          >= c["peak_anchor_normal_cov_mean_min"],
          "mean=%.3f لاحق %.3f" % (cov, mean(
              [v for r in peak_speech
               for v in r["before"]["normal_cov"]])))
    fal = mean([r["after"]["false_island_s"] for r in peak_speech])
    check("peak_false_anchor_mean", fal
          <= c["peak_false_anchor_mean_max_s"],
          "mean=%.3fs لاحق %.3f" % (fal, mean(
              [r["before"]["false_island_s"]
               for r in peak_speech])))
    ok = [rej_or_mae(r) for r in peak_speech]
    check("peak_align_rejected_or_mae035",
          mean([1.0 if v else 0.0 for v in ok])
          >= c["peak_align_rejected_or_mae035_frac_min"],
          "%d/%d (لاحق %d/%d)" % (
              sum(ok), len(ok),
              sum(rej_or_mae(r, "before") for r in peak_speech),
              len(peak_speech)))
    succ = [not r["after"]["align_rejected"]
            and r["after"]["align"]["normal_mae_s"] is not None
            and r["after"]["align"]["normal_mae_s"] <= 0.35
            and r["after"]["align"]["normal_max_err_s"] <= 0.9
            for r in peak_speech]
    check("peak_align_success_frac",
          mean([1.0 if v else 0.0 for v in succ])
          >= c["peak_align_success_frac_min"],
          "%d/%d" % (sum(succ), len(succ)))
    check("events_weather_rejected_or_mae035",
          all(rej_or_mae(r) for r in ev_wx),
          [(r["name"], r["before"]["align"]["normal_mae_s"],
            r["after"]["align"]["normal_mae_s"],
            r["after"]["align_rejected"]) for r in ev_wx])
    flagged = [r["after"]["event_suspect_anchors"] >= 1
               or r["after"]["anchors"] <= 6 for r in ev_wx]
    check("event_suspect_or_no_extra",
          mean([1.0 if v else 0.0 for v in flagged])
          >= c["event_suspect_or_no_extra_frac_min"],
          "%d/%d suspects=%s" % (
              sum(flagged), len(flagged),
              [r["after"]["event_suspect_anchors"] for r in ev_wx]))
    wp = sum(r["after"]["align"]["whisper_placed"] for r in peak)
    check("peak_whisper_placed_zero",
          wp <= c["peak_whisper_placed_total_max"],
          "placed=%d لاحق %d" % (wp, sum(
              r["before"]["align"]["whisper_placed"]
              for r in peak)))
    mae_after = mean([r["after"]["align"]["normal_mae_s"]
                      for r in peak_speech
                      if not r["after"]["align_rejected"]])
    mae_before = mean([r["before"]["align"]["normal_mae_s"]
                       for r in peak_speech])
    check("peak_align_mae_mean",
          mae_after is not None
          and mae_after <= c["peak_align_mae_mean_max_s"],
          "مرشح %.4f لاحق %.4f" % (mae_after or -1,
                                    mae_before or -1))
    check("peak_align_mae_le_later",
          mae_after is not None and mae_before is not None
          and mae_after <= mae_before + 1e-9,
          "مرشح %.4f لاحق %.4f" % (mae_after or -1,
                                    mae_before or -1))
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
    check("whisper_only_claim_false_all",
          all(r["after"]["whisper_detection_claim"] is False
              for r in whisper_only),
          [r["after"]["whisper_detection_claim"]
           for r in whisper_only])
    check("whisper_only_proposals_zero",
          all(r["after"]["silence_proposals"]
              <= c["whisper_only_proposals_max"]
              for r in whisper_only),
          [r["after"]["silence_proposals"] for r in whisper_only])
    check("whisper_only_whisper_placed_zero",
          all(r["after"]["align"]["whisper_placed"]
              <= c["whisper_only_whisper_placed_max"]
              for r in whisper_only),
          [r["after"]["align"]["whisper_placed"]
           for r in whisper_only])
    frac = mean([0.0 if r["after"]["peak_regime"] else 1.0
                 for r in nonpeak])
    check("nonpeak_regime_false_frac", frac
          >= c["nonpeak_regime_false_frac_min"],
          "frac=%.3f" % frac)
    safe_unguarded = sum(r["unguarded"]["silence_proposals"]
                         for r in safe)
    safe_before = sum(r["before"]["silence_proposals"]
                      for r in safe)
    safe_after = sum(r["after"]["silence_proposals"] for r in safe)
    check("safe_regime_retention",
          safe_unguarded > 0
          and safe_after / safe_unguarded
          >= c["safe_regime_retention_frac_min"],
          "آمن احتكاك<-38: %d حالة اقتراحات بلا حرس %d لاحق %d "
          "(%.2f) مرشح %d (%.2f)" % (
              len(safe), safe_unguarded, safe_before,
              safe_before / max(safe_unguarded, 1), safe_after,
              safe_after / max(safe_unguarded, 1)))
    check("safe_regime_proposals_total",
          safe_after >= c["safe_regime_proposals_total_min"],
          "مرشح %d" % safe_after)
    check("safe_after_ge_later",
          safe_after >= safe_before if c["safe_after_ge_later"]
          else True,
          "لاحق %d مرشح %d" % (safe_before, safe_after))
    tot = sum(r["after"]["silence_proposals"] for r in nonpeak)
    check("nonpeak_silence_proposals_exist",
          tot >= c["nonpeak_silence_proposals_total_min"],
          "total=%d لاحق %d بلا حرس %d" % (
              tot, sum(r["before"]["silence_proposals"]
                       for r in nonpeak),
              sum(r["unguarded"]["silence_proposals"]
                  for r in nonpeak)))
    cov = mean([v for r in nonpeak
                for v in r["after"]["normal_cov"]])
    check("nonpeak_normal_cov", cov
          >= c["nonpeak_normal_cov_mean_min"], "mean=%.3f" % cov)
    wp_cov = mean([v for r in clean_stat
                   for v in r["after"]["whisper_protected_cov"]])
    check("clean_stationary_whisper_protected", wp_cov
          >= c["clean_stationary_whisper_protected_mean_min"],
          "mean=%.3f" % wp_cov)
    check("nonpeak_align_rejected_or_mae035",
          all(rej_or_mae(r) for r in nonpeak),
          [(r["name"], r["after"]["align"]["normal_mae_s"],
            r["after"]["align_rejected"]) for r in nonpeak])
    check("hard_control_rejected_or_mae035",
          all(rej_or_mae(r) for r in hard),
          [(r["after"]["align_rejected"],
            r["after"]["align"]["normal_mae_s"]) for r in hard])
    rev = [r for r in rows
           if r["after"]["state"] in ("review", "no_speech")]
    check("review_no_speech_no_cut",
          all(r["after"]["silence_proposals"]
              <= c["review_no_speech_proposals_max"] for r in rev),
          "%d حالة review/no_speech اقتراحات %s" % (
              len(rev), [r["after"]["silence_proposals"]
                         for r in rev]))
    check("proposals_only_all",
          all(r["after"]["proposals_only"] for r in rows), "")
    rt = max(r["after"]["runtime_s"] for r in rows)
    check("runtime_candidate_per_case", rt
          <= c["runtime_candidate_per_case_max_s"],
          "max=%.2fs" % rt)
    passed = sum(1 for ch in checks if ch["pass"])
    return {"passed": passed, "total": len(checks),
            "checks": checks}


def run():
    if not os.path.exists(FP_PATH) or fingerprint() not in \
            open(FP_PATH, encoding="utf-8").read():
        print("لا بصمة مجمدة مطابقة: شغّل --freeze أولًا",
              file=sys.stderr)
        return 2
    rows = evaluate()
    verd = verdict(rows)
    out = {"fingerprint_sha256": fingerprint(),
           "candidate_sha256": _sha(CAND_PATH),
           "gate_sha256": _sha(GATE_PATH),
           "verdict": verd, "rows": rows}
    with open(RESULTS_PATH, "w", encoding="utf-8") as fh:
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
