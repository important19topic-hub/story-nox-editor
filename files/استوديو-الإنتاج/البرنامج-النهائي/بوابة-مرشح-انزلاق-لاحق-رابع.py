#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح انزلاق لاحق رابع.

36 حالة مركبة ببذور 4713901-4713936 (تحقق بالبحث قبل الجولة:
بادئة 47139 غائبة من ملفات المشروع .py/.txt/.json)، شاملة
بسطر/سطرين محجوبين في مواضع متنوعة وزائفة طويلة/كثيفة/كثيرة
وبنفس الحدة (خطر إنقاذ جزئي منزلق بخطوة)، وذروة/متوسط/صعب/
نظيف/متغير/ضجيج وحده/همس وحده. المعايير والحالات مجمدة في
CRITERIA/CASES وبصمتها تُكتب بـ --freeze قبل أي توليد/تشغيل،
و--run يرفض بلا بصمة مطابقة، وتُشغَّل مرة واحدة ولا ضبط على
المحتجزة بعد كشفها. مقارنة بالثالث (السابق) وبالقائم (انهيار
أعمق) على نفس الحالات: انزلاق صامت (موضوع >=40% وMAE>0.35
أو أقصى>1.0 بلا رفض)، نجاح/موضوع/MAE، محجوب، أكل، احتفاظ
نظيف. لا فرض افتراضي ولا opt-in من المرشح حتى لو نجحت؛ إن
نجح يُدمج لاحقًا --opt-in فقط بقرار المنسق.
تشغيل: python3 بوابة-مرشح-انزلاق-لاحق-رابع.py --freeze | --run
"""
import hashlib
import importlib.util
import json
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

SR = 16000
HERE = os.path.dirname(os.path.abspath(__file__))
SPEECH_RMS = 0.22

CRITERIA = {
    "eaten_total_max_s": 0.0,
    "whisper_placed_total_max": 0,
    "whisper_claim_false_all": True,
    "silent_bad_cand_max": 0,
    "silent_bad_masked_cand_max": 0,
    "speech_success_cand_min": 19,
    "speech_success_ge_prev_minus3": True,
    "global_success_cand_min": 8,
    "global_success_ge_prev_minus2": True,
    "speech_placed_ge_prev_minus18": True,
    "speech_mae_mean_max_s": 0.25,
    "placed_max_err_max_s": 1.0,
    "slip_audit_present_all_speech": True,
    "noise_whisper_only_rejected_all": True,
    "noise_whisper_only_proposals_max": 0,
    "clean_retention_frac_min": 0.80,
    "clean_proposals_total_min": 8,
    "proposals_only_required": True,
    "runtime_candidate_per_case_max_s": 60.0,
}

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
# masked1@k / masked2@k,j : سطور محجوبة -20dB عند فهارس k
CASES = [
    ("glob_long_pink", 4713901, "global", "pink", "osc11_-4pm7", -53, ["falsebursts_long", "events"]),
    ("glob_masked1at3_fan", 4713902, "global", "fan", "jump_-5_6_0", -51, ["falsebursts", "masked1@3"]),
    ("glob_dense_same_white", 4713903, "global", "white", "osc9_-6pm8", -55, ["falsebursts_dense_same", "weather"]),
    ("glob_masked2_blue", 4713904, "global", "blue", "ramp_-6_8", -50, ["falsebursts_dense", "masked2@5,10"]),
    ("glob_many_fan", 4713905, "global", "fan", "osc13_-2pm6", -54, ["falsebursts_many", "events"]),
    ("glob_same_pink", 4713906, "global", "pink", "jump_-7_5_-2", -52, ["falsebursts_same"]),
    ("glob_masked1at8_white", 4713907, "global", "white", "osc15_-5pm7", -49, ["falsebursts_long", "masked1@8", "weather"]),
    ("glob_dense_blue_ev", 4713908, "global", "blue", "osc11_-8pm9", -56, ["falsebursts_dense", "events"]),
    ("glob_masked1at1_fan", 4713909, "global", "fan", "osc9_-1pm5", -48, ["falsebursts", "masked1@1"]),
    ("glob_ramp_many_pink", 4713910, "global", "pink", "ramp_-3_9", -53, ["falsebursts_many", "weather"]),
    ("glob_masked2at0_6_white", 4713911, "global", "white", "osc13_-4pm6", -51, ["falsebursts_dense_same", "masked2@0,6", "events"]),
    ("glob_clean_masked1at7", 4713912, "global", "blue", -40, -52, ["falsebursts", "masked1@7"]),
    ("peak_long_white", 4713913, "peak", "white", "osc11_-3pm6", -54, ["falsebursts_long", "events"]),
    ("peak_dense_fan", 4713914, "peak", "fan", "jump_-4_7_-1", -51, ["falsebursts_dense"]),
    ("peak_masked1_blue", 4713915, "peak", "blue", "osc9_-2pm5", -53, ["falsebursts", "masked1@2", "weather"]),
    ("peak_same_pink", 4713916, "peak", "pink", "osc13_-6pm7", -50, ["falsebursts_same"]),
    ("peak_many_blue", 4713917, "peak", "blue", "ramp_-1_8", -55, ["falsebursts_many", "events"]),
    ("peak_long_fan_ev", 4713918, "peak", "fan", "osc11_-5pm7", -52, ["falsebursts_long", "weather"]),
    ("mod_w16", 4713919, "moderate", "white", -16, -51, []),
    ("mod_pink_osc", 4713920, "moderate", "pink", "osc11_-14pm6", -54, ["events"]),
    ("mod_blue15", 4713921, "moderate", "blue", -15, -49, ["weather"]),
    ("hard_white_jump", 4713922, "hard", "white", "jump_-11_3_-5", -52, ["events"]),
    ("hard_masked1_fan", 4713923, "hard", "fan", "osc9_-6pm6", -55, ["masked1@4"]),
    ("hard_pink_osc", 4713924, "hard", "pink", "osc13_-8pm7", -50, ["weather"]),
    ("clean_p44c", 4713925, "clean", "pink", -44, -52, ["events"]),
    ("clean_p46c", 4713926, "clean", "pink", -46, -50, []),
    ("clean_p42c", 4713927, "clean", "pink", -42, -54, ["weather"]),
    ("var_blue_jump", 4713928, "variable", "blue", "jump_-16_-7_-13", -51, []),
    ("var_fan_osc", 4713929, "variable", "fan", "osc11_-12pm7", -53, ["events"]),
    ("var_white2", 4713930, "variable", "white", "osc9_-13pm6", -49, []),
    ("noise_pink_jump", 4713931, "noise_only", "pink", "jump_-3_5_-1", -52, ["no_speech", "no_whisper"]),
    ("noise_blue2", 4713932, "noise_only", "blue", "osc11_-1pm5", -54, ["no_speech", "no_whisper"]),
    ("noise_fan3", 4713933, "noise_only", "fan", -10, -50, ["no_speech", "no_whisper"]),
    ("whisper_white2", 4713934, "whisper_only", "white", "osc9_-2pm5", -53, ["no_speech"]),
    ("whisper_pink2", 4713935, "whisper_only", "pink", "osc13_-4pm6", -51, ["no_speech"]),
    ("whisper_blue_clean2", 4713936, "whisper_only", "blue", -41, -49, ["no_speech"]),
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
        HERE, "بصمة-بوابة-مرشح-انزلاق-لاحق-رابع-قبل-التشغيل.txt")
    if os.path.exists(path):
        print("البصمة موجودة أصلًا، لا إعادة تجميد", file=sys.stderr)
        return 2
    body = (
        "بصمة بوابة مرشح انزلاق لاحق رابع المحتجزة — "
        "مجمدة قبل أي توليد/تشغيل\n"
        "fingerprint_sha256: %s\ncandidate_sha256: %s\n"
        "gate_sha256: %s\n"
        "seeds: 4713901-4713936 (36 حالة، بادئة 47139 غائبة "
        "من ملفات المشروع قبل الجولة)\ncriteria: %s\ncases: %s\n"
        % (fingerprint(), _sha("مرشح-انزلاق-لاحق-رابع.py"),
           _sha("بوابة-مرشح-انزلاق-لاحق-رابع.py"),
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
    synth = _load("gate_slip4_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_slip4_v5synth", "تدريب-ديناميكية-أوسع.py")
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
    for e in extras:
        if e.startswith("masked"):
            masked_idx = {int(v) for v in
                          e.split("@", 1)[1].split(",")}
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
    cand = _load("gate_slip4_candidate", "مرشح-انزلاق-لاحق-رابع.py")
    prev = _load("gate_slip4_prev", "مرشح-انزلاق-لاحق-ثالث.py")
    base = _load("gate_slip4_base", "مرشح-انهيار-أعمق-لاحق.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, wdb, extras = spec
        lines = LINES96 if cat == "global" else LINES52
        x, truth, dur = build_case(spec)
        t0 = time.time()
        wc, mc = cand.align_slip_later4(lines, x, SR)
        sc, selc = cand.propose_silence_cuts_slip_later4(x, SR)
        runtime = time.time() - t0
        wp, mp = prev.align_slip_later3(lines, x, SR)
        wb, mb = base.align_collapse_deeper(lines, x, SR)
        sp, _selp = prev.propose_silence_cuts_slip_later3(x, SR)
        ac = _align_metrics(wc, lines, truth)
        ap = _align_metrics(wp, lines, truth)
        ab = _align_metrics(wb, lines, truth)
        audit = mc.get("slip_audit") or {}
        rows.append({
            "name": name, "seed": seed, "category": cat,
            "masked": any(e.startswith("masked") for e in extras),
            "whisper_db": wdb, "duration_s": dur,
            "cand_mae_s": ac["normal_mae_s"],
            "cand_placed": ac["normal_placed"],
            "cand_rejected": bool(mc.get("alignment_rejected")),
            "cand_partial": bool(mc.get("partial_alignment")),
            "cand_max_err_s": ac["normal_max_err_s"],
            "slip_action": mc.get("slip_action"),
            "slip_points": audit.get("points"),
            "slip_anomalies": audit.get("anomalies"),
            "prev_mae_s": ap["normal_mae_s"],
            "prev_placed": ap["normal_placed"],
            "prev_rejected": bool(mp.get("alignment_rejected")),
            "prev_max_err_s": ap["normal_max_err_s"],
            "base_mae_s": ab["normal_mae_s"],
            "base_placed": ab["normal_placed"],
            "base_rejected": bool(mb.get("alignment_rejected")),
            "base_max_err_s": ab["normal_max_err_s"],
            "whisper_placed": ac["whisper_placed"],
            "whisper_claim": mc.get("whisper_detection_claim"),
            "eaten_cand_s": round(_eaten(sc, truth), 4),
            "eaten_prev_s": round(_eaten(sp, truth), 4),
            "proposals_cand": len(sc), "proposals_prev": len(sp),
            "state_cand": selc["state"],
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
    masked = [r for r in speech if r["masked"]]
    total_lines = lambda r: 12 if r["category"] == "global" else 6

    def succ(r, who):
        return (not r[who + "_rejected"]
                and r[who + "_mae_s"] is not None
                and r[who + "_mae_s"] <= 0.35
                and r[who + "_placed"] >= 0.8 * total_lines(r))

    def silent_bad(r, who):
        return (not r[who + "_rejected"]
                and r[who + "_placed"] >= 0.4 * total_lines(r)
                and r[who + "_mae_s"] is not None
                and (r[who + "_mae_s"] > 0.35
                     or (r[who + "_max_err_s"] or 0) > 1.0))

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
        "silent_bad_cand_max":
            sum(silent_bad(r, "cand") for r in speech)
            <= CRITERIA["silent_bad_cand_max"],
        "silent_bad_masked_cand_max":
            sum(silent_bad(r, "cand") for r in masked)
            <= CRITERIA["silent_bad_masked_cand_max"],
        "speech_success_cand_min":
            sum(succ(r, "cand") for r in speech)
            >= CRITERIA["speech_success_cand_min"],
        "speech_success_ge_prev_minus3":
            sum(succ(r, "cand") for r in speech)
            >= sum(succ(r, "prev") for r in speech) - 3,
        "global_success_cand_min":
            sum(succ(r, "cand") for r in glob)
            >= CRITERIA["global_success_cand_min"],
        "global_success_ge_prev_minus2":
            sum(succ(r, "cand") for r in glob)
            >= sum(succ(r, "prev") for r in glob) - 2,
        "speech_placed_ge_prev_minus18":
            sum(r["cand_placed"] for r in speech)
            >= sum(r["prev_placed"] for r in speech) - 18,
        "speech_mae_mean_max_s":
            bool(maes) and float(np.mean(maes))
            <= CRITERIA["speech_mae_mean_max_s"],
        "placed_max_err_max_s":
            all(r["cand_max_err_s"] is None
                or r["cand_max_err_s"]
                <= CRITERIA["placed_max_err_max_s"]
                for r in speech),
        "slip_audit_present_all_speech":
            all(r["slip_action"] is not None for r in speech),
        "noise_whisper_only_rejected_all":
            all(r["cand_rejected"] and r["cand_placed"] == 0
                for r in only),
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
        "proposals_only_required":
            all(r["proposals_only"] for r in rows),
        "runtime_candidate_per_case_max_s":
            max(r["runtime_cand_s"] for r in rows)
            <= CRITERIA["runtime_candidate_per_case_max_s"],
    }
    summary = {
        "speech_success_cand": sum(succ(r, "cand") for r in speech),
        "speech_success_prev": sum(succ(r, "prev") for r in speech),
        "speech_total": len(speech),
        "global_success_cand": sum(succ(r, "cand") for r in glob),
        "global_success_prev": sum(succ(r, "prev") for r in glob),
        "global_total": len(glob),
        "silent_bad_cand": sum(silent_bad(r, "cand")
                               for r in speech),
        "silent_bad_prev": sum(silent_bad(r, "prev")
                               for r in speech),
        "masked_cases": len(masked),
        "silent_bad_masked_cand": sum(
            silent_bad(r, "cand") for r in masked),
        "silent_bad_masked_prev": sum(
            silent_bad(r, "prev") for r in masked),
        "speech_placed_cand": sum(r["cand_placed"]
                                  for r in speech),
        "speech_placed_prev": sum(r["prev_placed"]
                                  for r in speech),
        "mae_mean_cand_s": round(float(np.mean(maes)), 4)
        if maes else None,
        "max_err_cand_s": max(
            [r["cand_max_err_s"] for r in speech
             if r["cand_max_err_s"] is not None], default=None),
        "speech_success_base": sum(succ(r, "base") for r in speech),
        "global_success_base": sum(succ(r, "base") for r in glob),
        "silent_bad_base": sum(silent_bad(r, "base") for r in speech),
        "silent_bad_masked_base": sum(
            silent_bad(r, "base") for r in masked),
        "speech_placed_base": sum(r["base_placed"] for r in speech),
        "max_err_base_s": max(
            [r["base_max_err_s"] for r in speech
             if r["base_max_err_s"] is not None], default=None),
        "max_err_prev_s": max(
            [r["prev_max_err_s"] for r in speech
             if r["prev_max_err_s"] is not None], default=None),
        "eaten_cand_total_s": round(
            sum(r["eaten_cand_s"] for r in rows), 4),
        "proposals_cand_total": sum(r["proposals_cand"]
                                    for r in rows),
        "clean_proposals_cand": sum(r["proposals_cand"]
                                    for r in clean),
        "clean_proposals_prev": sum(r["proposals_prev"]
                                    for r in clean),
        "actions": {a: sum(1 for r in rows
                           if r["slip_action"] == a)
                    for a in sorted({r["slip_action"]
                                     for r in rows})},
    }
    return checks, summary


def run():
    path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-انزلاق-لاحق-رابع-قبل-التشغيل.txt")
    if not os.path.exists(path):
        print("لا بصمة مجمدة: شغّل --freeze أولًا", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as _f2_file:
        frozen = _f2_file.read()
    if fingerprint() not in frozen \
            or _sha("مرشح-انزلاق-لاحق-رابع.py") not in frozen:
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
            HERE, "نتائج-بوابة-مرشح-انزلاق-لاحق-رابع.json"),
            "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير بوابة مرشح انزلاق لاحق رابع المحتجزة",
        "بذور 4713901-4713936، بصمة %s" % fingerprint()[:16],
        "%s البوابة %d/%d" % ("نجحت" if passed == len(checks)
                              else "فشلت", passed, len(checks)),
        "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
        "فحوص: %s" % json.dumps(checks, ensure_ascii=False),
        "همس بلا ادعاء كشف ولا توقيت (unplaced)؛ بيانات مركبة "
        "فورمانت لا راوٍ بشري موسوم؛ لا فرض افتراضي ولا opt-in من المرشح حتى لو "
        "نجحت.",
    ]
    for r in rows:
        lines.append(
            "%s %s محجوب%s MAE قائم %s(رفض %s موضوع %d أقصى %s) ثالث %s(رفض %s موضوع %d أقصى %s)"
            "←مرشح %s(رفض %s جزئي %s موضوع %d أقصى %s فعل %s "
            "نقاط %s) أكل %s قص %d" % (
                r["name"], r["category"], r["masked"],
                r["base_mae_s"], r["base_rejected"],
                r["base_placed"], r["base_max_err_s"],
                r["prev_mae_s"], r["prev_rejected"],
                r["prev_placed"], r["prev_max_err_s"],
                r["cand_mae_s"], r["cand_rejected"],
                r["cand_partial"], r["cand_placed"],
                r["cand_max_err_s"], r["slip_action"],
                r["slip_points"], r["eaten_cand_s"],
                r["proposals_cand"]))
    with open(os.path.join(
            HERE, "تقرير-بوابة-مرشح-انزلاق-لاحق-رابع.txt"),
            "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines[:6]))
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--freeze":
        raise SystemExit(freeze())
    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        raise SystemExit(run())
    print("استعمال: --freeze | --run", file=sys.stderr)
    raise SystemExit(2)
