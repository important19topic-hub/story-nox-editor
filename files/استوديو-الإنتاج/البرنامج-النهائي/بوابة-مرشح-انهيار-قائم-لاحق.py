#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح انهيار قائم لاحق.

32 حالة مركبة ببذور 8765001-8765032 (تحقق بالبحث قبل الجولة:
بادئة «876500» غائبة من ملفات المشروع النصية/الكود/JSON)،
همس -47..-53 بلا ادعاء كشف، 10 حالات شاملة 96ث أقسى من
بوابة مرساة زائدة المكشوفة (ذروات أعلى/قفزات/زائدة كثيفة/
نفس حدة/أطول/أحداث/طقس) وذروة/متوسط/صعب/نظيف/متغير/
ضجيج وحده/همس وحده. المعايير والحالات مجمدة في
CRITERIA/CASES وبصمتها تُكتب بـ --freeze قبل أي توليد/تشغيل،
و--run يرفض بلا بصمة مطابقة، ولا ضبط على المحتجزة بعد
كشفها. مقارنة بالسابق (مرساة زائدة) على نفس الحالات:
محاذاة/رفض، أكل، احتفاظ نظيف، خداع/انهيار، إنقاذ مراسي.
لا فرض افتراضي أبدًا من مركب حتى لو نجحت؛ --opt-in فقط.
تشغيل: python3 بوابة-مرشح-انهيار-قائم-لاحق.py --freeze | --run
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
    "speech_align_rejected_or_mae035_all": True,
    "speech_align_success_frac_min": 0.80,
    "speech_align_mae_mean_max_s": 0.35,
    "cand_success_gt_prev_speech": True,
    "global_rejected_or_mae035_all": True,
    "global_success_frac_min": 0.90,
    "cand_success_gt_prev_global": True,
    "noise_whisper_only_rejected_all": True,
    "noise_whisper_only_proposals_max": 0,
    "clean_retention_frac_min": 0.80,
    "clean_proposals_total_min": 8,
    "deception_measurable_consistent_all": True,
    "collapse_flagged_when_deception_all": True,
    "severe_collapse_zero_cuts_all": True,
    "proposals_only_required": True,
    "runtime_candidate_per_case_max_s": 40.0,
}

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
CASES = [
    ("glob_peak_w2", 8765001, "global", "white", "osc9_-2pm7", -49, ["falsebursts"]),
    ("glob_peak_b2", 8765002, "global", "blue", "jump_-10_6_-2", -51, ["falsebursts", "events"]),
    ("glob_ramp_w", 8765003, "global", "white", "ramp_-6_8", -48, ["falsebursts"]),
    ("glob_var_ev_wx2", 8765004, "global", "white", "osc13_-8pm10", -50, ["falsebursts", "events", "weather"]),
    ("glob_same_pitch2", 8765005, "global", "white", "osc11_-2pm6", -52, ["falsebursts_same"]),
    ("glob_long_extra2", 8765006, "global", "blue", "jump_-8_5_0", -47, ["falsebursts_long"]),
    ("glob_dense", 8765007, "global", "white", "osc15_-6pm8", -53, ["falsebursts_dense"]),
    ("glob_pink_peak", 8765008, "global", "pink", "osc11_-14pm8", -49, ["falsebursts", "events"]),
    ("glob_fan_peak", 8765009, "global", "fan", "osc13_-10pm9", -50, ["falsebursts", "weather"]),
    ("glob_clean_hard", 8765010, "global", "pink", -44, -47, ["falsebursts"]),
    ("peak_w2", 8765011, "peak", "white", "osc9_0pm5", -50, ["events"]),
    ("peak_b2", 8765012, "peak", "blue", "ramp_-4_8", -52, []),
    ("peak_weather2", 8765013, "peak", "white", "jump_-6_6_-2", -49, ["weather"]),
    ("peak_fan", 8765014, "peak", "fan", "osc11_-6pm8", -51, ["events"]),
    ("mod_w18", 8765015, "moderate", "white", -18, -48, []),
    ("mod_b16", 8765016, "moderate", "blue", -16, -50, ["events"]),
    ("mod_osc2", 8765017, "moderate", "white", "osc13_-14pm7", -49, []),
    ("hard_w2", 8765018, "hard", "white", "osc15_-8pm7", -51, ["events", "weather"]),
    ("hard_b2", 8765019, "hard", "blue", "jump_-12_4_-4", -52, ["events"]),
    ("hard_w3", 8765020, "hard", "white", "osc9_-4pm8", -53, ["events"]),
    ("clean_p48b", 8765021, "clean", "pink", -48, -47, []),
    ("clean_p46b", 8765022, "clean", "pink", -46, -49, ["events"]),
    ("clean_p50b", 8765023, "clean", "pink", -50, -52, []),
    ("var_fan2", 8765024, "variable", "fan", "osc13_-18pm9", -48, ["events"]),
    ("var_pink2", 8765025, "variable", "pink", "jump_-22_-12_-18", -50, []),
    ("var_w2", 8765026, "variable", "white", "osc9_-10pm7", -51, []),
    ("noise_peak2", 8765027, "noise_only", "white", "osc11_-1pm5", -50, ["no_speech", "no_whisper"]),
    ("noise_jump", 8765028, "noise_only", "blue", "jump_-8_4_-2", -52, ["no_speech", "no_whisper"]),
    ("noise_mod2", 8765029, "noise_only", "white", -14, -49, ["no_speech", "no_whisper"]),
    ("whisper_peak2", 8765030, "whisper_only", "white", "osc13_-2pm6", -50, ["no_speech"]),
    ("whisper_clean2", 8765031, "whisper_only", "pink", -46, -47, ["no_speech"]),
    ("whisper_blue", 8765032, "whisper_only", "blue", "osc11_-10pm8", -53, ["no_speech"]),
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
        HERE, "بصمة-بوابة-مرشح-انهيار-قائم-لاحق-قبل-التشغيل.txt")
    if os.path.exists(path):
        print("البصمة موجودة أصلًا، لا إعادة تجميد", file=sys.stderr)
        return 2
    body = (
        "بصمة بوابة مرشح انهيار قائم لاحق المحتجزة — "
        "مجمدة قبل أي توليد/تشغيل\n"
        "fingerprint_sha256: %s\ncandidate_sha256: %s\n"
        "gate_sha256: %s\n"
        "seeds: 8765001-8765032 (32 حالة، بادئة 876500 غائبة "
        "من ملفات المشروع قبل الجولة)\ncriteria: %s\ncases: %s\n"
        % (fingerprint(), _sha("مرشح-انهيار-قائم-لاحق.py"),
           _sha("بوابة-مرشح-انهيار-قائم-لاحق.py"),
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
    if "no_speech" not in extras:
        for s in starts:
            length = float(rng.uniform(2.8, 3.4))
            at = s + rng.uniform(-.3, .3)
            place(synth._speech(int(length * SR), rng,
                                f0=float(rng.uniform(98, 132))),
                  at, "normal")
            sent.append((at, at + length))
    if "no_whisper" not in extras:
        for at in ([13.5, 44.0, 74.5] if glob else [6.2, 32.2]):
            place(synth._whisper(int(2.2 * SR), rng),
                  at + rng.uniform(-.4, .4), "whisper", whisper_db)
    for flag, lo_d, hi_d, lo_f, hi_f in (
            ("falsebursts", 1.2, 1.8, 150, 190),
            ("falsebursts_same", 1.2, 1.8, 98, 132),
            ("falsebursts_long", 2.0, 2.6, 150, 190),
            ("falsebursts_dense", 1.2, 1.8, 150, 190)):
        if flag in extras and sent:
            dense = flag == "falsebursts_dense"
            for i in range(9 if dense else 6):
                at = (4.0 + 10.1 * i if dense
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
        errs = [abs(starts[i] - tt) for i, tt
                in zip(sents, truths) if i in starts]
        out[kind + "_placed"] = len(errs)
        out[kind + "_mae_s"] = round(float(np.mean(errs)), 4) \
            if errs else None
    return out


def evaluate():
    cand = _load("gate_collapse_candidate",
                 "مرشح-انهيار-قائم-لاحق.py")
    prev = _load("gate_collapse_prev",
                 "مرشح-محاذاة-مرساة-زائدة.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, wdb, extras = spec
        lines = LINES96 if cat == "global" else LINES52
        x, truth, dur = build_case(spec)
        t0 = time.time()
        wc, mc = cand.align_collapse_later(lines, x, SR)
        sc, selc = cand.propose_silence_cuts_collapse_later(x, SR)
        runtime = time.time() - t0
        wp, mp = prev.align_extra_anchor(lines, x, SR)
        sp, _selp = prev.propose_silence_cuts_extra_anchor(x, SR)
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
            "prev_mae_s": ap["normal_mae_s"],
            "prev_placed": ap["normal_placed"],
            "prev_rejected": bool(mp.get("alignment_rejected")),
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
    ok_align = lambda r: r["cand_rejected"] or (
        r["cand_mae_s"] is not None and r["cand_mae_s"] <= 0.35)
    succ = lambda r: (not r["cand_rejected"]
                      and r["cand_mae_s"] is not None
                      and r["cand_mae_s"] <= 0.35)
    succ_prev = lambda r: (not r["prev_rejected"]
                           and r["prev_mae_s"] is not None
                           and r["prev_mae_s"] <= 0.35)
    maes = [r["cand_mae_s"] for r in speech
            if r["cand_mae_s"] is not None]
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
        "speech_align_rejected_or_mae035_all":
            all(ok_align(r) for r in speech),
        "speech_align_success_frac_min":
            sum(succ(r) for r in speech) / len(speech)
            >= CRITERIA["speech_align_success_frac_min"],
        "speech_align_mae_mean_max_s":
            bool(maes) and float(np.mean(maes))
            <= CRITERIA["speech_align_mae_mean_max_s"],
        "cand_success_gt_prev_speech":
            sum(succ(r) for r in speech)
            > sum(succ_prev(r) for r in speech),
        "global_rejected_or_mae035_all":
            all(ok_align(r) for r in glob),
        "global_success_frac_min":
            sum(succ(r) for r in glob) / len(glob)
            >= CRITERIA["global_success_frac_min"],
        "cand_success_gt_prev_global":
            sum(succ(r) for r in glob)
            > sum(succ_prev(r) for r in glob),
        "noise_whisper_only_rejected_all":
            all(r["cand_rejected"] for r in only),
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
        "deception_measurable_consistent_all":
            all((not r["deception_risk"])
                or r["coverage_measurable"] is False
                for r in rows),
        "collapse_flagged_when_deception_all":
            all((not r["deception_risk"]) or r["collapse_risk"]
                for r in rows),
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
        "mae_mean_cand_s": round(float(np.mean(maes)), 4)
        if maes else None,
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
        "rescued_total": sum(r["rescued"] for r in rows),
        "split_pieces_total": sum(r["split_pieces"] for r in rows),
        "max_island_cov": max(r["island_cov"] for r in rows),
    }
    return checks, summary


def run():
    path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-انهيار-قائم-لاحق-قبل-التشغيل.txt")
    if not os.path.exists(path):
        print("لا بصمة مجمدة: شغّل --freeze أولًا", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as _f2_file:
        frozen = _f2_file.read()
    if fingerprint() not in frozen \
            or _sha("مرشح-انهيار-قائم-لاحق.py") not in frozen:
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
            HERE, "نتائج-بوابة-مرشح-انهيار-قائم-لاحق.json"),
            "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير بوابة مرشح انهيار قائم لاحق المحتجزة",
        "بذور 8765001-8765032، بصمة %s" % fingerprint()[:16],
        "%s البوابة %d/%d" % ("نجحت" if passed == len(checks)
                              else "فشلت", passed, len(checks)),
        "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
        "فحوص: %s" % json.dumps(checks, ensure_ascii=False),
        "همس -47..-53 بلا ادعاء كشف ولا توقيت (unplaced)؛ "
        "بيانات مركبة فورمانت لا راوٍ بشري موسوم؛ لا فرض "
        "افتراضي حتى لو نجحت، --opt-in صريح فقط.",
    ]
    for r in rows:
        lines.append(
            "%s %s همس%s MAE سابق %s(رفض %s)←مرشح %s(رفض %s "
            "هامش %s) أكل %s←%s قص %d←%d إنقاذ %d تقسيم %d "
            "خداع %s انهيار %s شديد %s" % (
                r["name"], r["category"], r["whisper_db"],
                r["prev_mae_s"], r["prev_rejected"],
                r["cand_mae_s"], r["cand_rejected"],
                r["cand_margin"],
                r["eaten_prev_s"], r["eaten_cand_s"],
                r["proposals_prev"], r["proposals_cand"],
                r["rescued"], r["split_pieces"],
                r["deception_risk"], r["collapse_risk"],
                r["collapse_severe"]))
    report = "\n".join(lines) + "\n"
    with open(os.path.join(
            HERE, "تقرير-بوابة-مرشح-انهيار-قائم-لاحق.txt"),
            "w", encoding="utf-8") as fh:
        fh.write(report)
    print(report)
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    if "--freeze" in sys.argv:
        raise SystemExit(freeze())
    raise SystemExit(run())
