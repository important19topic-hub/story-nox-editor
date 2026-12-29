#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لمرشح محاذاة شاملة وهمس أخفت.

24 حالة مركبة ببذور 9953001-9953024 (تحقق بالبحث قبل الجولة:
لا بذور 9953xxxx في ملفات البرنامج النهائي)، همس -43..-48،
حالات شاملة 96ث بمراسي مجهورة زائفة في الفجوات وذروة/متوسط/
نظيف/ضجيج وحده/همس وحده/أحداث/طقس/متغير. معايير وحالات
مجمدة في CRITERIA/CASES وبصمتها تُكتب بـ --freeze قبل أي
توليد/تشغيل، و--run يرفض بلا بصمة مطابقة ولا يُعاد ضبط
المرشح عليها بعد كشفها. مقارنة بالقائم (ذروة احتفاظ آمن)
على نفس الحالات: محاذاة/رفض، زائفة، أكل كلام/همس، احتفاظ
نظيف، خداع تغطية. لا ادعاء كشف همس؛ اقتراحات فقط ولا فرض
افتراضي أبدًا من مركب حتى لو نجحت.
تشغيل: python3 بوابة-مرشح-محاذاة-شاملة-وهمس-أخفت.py --freeze | --run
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
    "speech_align_rejected_or_mae035_all": True,
    "speech_align_success_frac_min": 0.70,
    "speech_align_mae_mean_max_s": 0.35,
    "cand_success_ge_incumbent": True,
    "global_rejected_or_mae035_all": True,
    "global_success_frac_min": 0.50,
    "noise_whisper_only_rejected_all": True,
    "noise_whisper_only_proposals_max": 0,
    "clean_retention_frac_min": 0.80,
    "clean_proposals_total_min": 8,
    "deception_measurable_consistent_all": True,
    "proposals_only_required": True,
    "runtime_candidate_per_case_max_s": 40.0,
}

# (اسم، بذرة، فئة، لون، مستوى/نمط، همس dB، إضافات)
CASES = [
    ("glob_peak_w", 9953001, "global", "white", "osc11_-4pm6", -46, ["falsebursts"]),
    ("glob_peak_b", 9953002, "global", "blue", "jump_-7_2_-3", -48, ["falsebursts"]),
    ("glob_mod_w", 9953003, "global", "white", -22, -44, ["falsebursts"]),
    ("glob_var_w", 9953004, "global", "white", "osc13_-16pm8", -45, ["falsebursts", "events"]),
    ("glob_clean_p", 9953005, "global", "pink", -48, -43, ["falsebursts"]),
    ("glob_peak_ev", 9953006, "global", "white", "osc13_-4pm6", -47, ["falsebursts", "events", "weather"]),
    ("peak_w", 9953007, "peak", "white", "osc11_-4pm6", -46, []),
    ("peak_b", 9953008, "peak", "blue", "ramp_-9_2", -48, ["events"]),
    ("peak_weather", 9953009, "peak", "white", "jump_-8_2_-3", -45, ["weather"]),
    ("mod_w22", 9953010, "moderate", "white", -22, -44, []),
    ("mod_b20", 9953011, "moderate", "blue", -20, -46, ["events"]),
    ("mod_osc", 9953012, "moderate", "white", "osc13_-18pm7", -47, []),
    ("stat_w29", 9953013, "stationary", "white", -29, -43, []),
    ("clean_p48", 9953014, "clean", "pink", -48, -44, []),
    ("clean_p46_ev", 9953015, "clean", "pink", -46, -45, ["events"]),
    ("clean_p50", 9953016, "clean", "pink", -50, -48, []),
    ("var_fan", 9953017, "variable", "fan", "osc13_-20pm9", -45, ["events"]),
    ("var_pink", 9953018, "variable", "pink", "jump_-24_-14_-20", -46, ["events"]),
    ("var_loud_w", 9953019, "variable", "white", "osc9_-12pm8", -47, []),
    ("noise_peak_w", 9953020, "noise_only", "white", "osc11_-3pm5", -46, ["no_speech", "no_whisper"]),
    ("noise_mod_w", 9953021, "noise_only", "white", -18, -46, ["no_speech", "no_whisper"]),
    ("whisper_peak", 9953022, "whisper_only", "white", "osc13_-4pm6", -45, ["no_speech"]),
    ("whisper_clean", 9953023, "whisper_only", "pink", -48, -43, ["no_speech"]),
    ("hard_w_m6", 9953024, "hard", "white", "osc15_-12pm6", -44, ["events", "weather"]),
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
        HERE, "بصمة-بوابة-مرشح-محاذاة-شاملة-وهمس-أخفت-قبل-التشغيل.txt")
    if os.path.exists(path):
        print("البصمة موجودة أصلًا، لا إعادة تجميد", file=sys.stderr)
        return 2
    body = (
        "بصمة بوابة مرشح محاذاة شاملة وهمس أخفت المحتجزة — "
        "مجمدة قبل أي توليد/تشغيل\n"
        "fingerprint_sha256: %s\ncandidate_sha256: %s\n"
        "gate_sha256: %s\n"
        "seeds: 9953001-9953024 (24 حالة، لا بذور 9953xxxx "
        "قبل الجولة)\ncriteria: %s\ncases: %s\n"
        % (fingerprint(), _sha("مرشح-محاذاة-شاملة-وهمس-أخفت.py"),
           _sha("بوابة-مرشح-محاذاة-شاملة-وهمس-أخفت.py"),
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
    synth = _load("gate_glob_synth", "بوابة-محتجزة-vad-إنقاذ.py")
    v5 = _load("gate_glob_v5synth", "تدريب-ديناميكية-أوسع.py")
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
    if "falsebursts" in extras and sent:
        # مراسي مجهورة زائفة في فجوات: كلام بصوت آخر قصير
        for i in range(6):
            at = 5.6 + 15.2 * i + rng.uniform(-.4, .4)
            place(synth._speech(
                int(float(rng.uniform(1.2, 1.8)) * SR), rng,
                f0=float(rng.uniform(150, 190))),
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
        # سطور 96: همس آخر القائمة لكن توقيته بين العادية؛
        # المقارنة بترتيب النوع نفسه في الحقيقة
        errs = [abs(starts[i] - tt) for i, tt
                in zip(sents, truths) if i in starts]
        out[kind + "_placed"] = len(errs)
        out[kind + "_mae_s"] = round(float(np.mean(errs)), 4) \
            if errs else None
    return out


def evaluate():
    cand = _load("gate_glob_candidate",
                 "مرشح-محاذاة-شاملة-وهمس-أخفت.py")
    inc = _load("gate_glob_incumbent",
                "مرشح-ذروة-احتفاظ-آمن.py")
    rows = []
    for spec in CASES:
        name, seed, cat, color, level, wdb, extras = spec
        lines = LINES96 if cat == "global" else LINES52
        x, truth, dur = build_case(spec)
        t0 = time.time()
        wc, mc = cand.align_global_whisper(lines, x, SR)
        sc, selc = cand.propose_silence_cuts_global_whisper(x, SR)
        runtime = time.time() - t0
        wi, mi = inc.align_peak_safe_retention(lines, x, SR)
        si, _seli = inc.propose_silence_cuts_peak_safe_retention(x, SR)
        ac = _align_metrics(wc, lines, truth)
        ai = _align_metrics(wi, lines, truth)
        audit = mc["island_audit"]
        rows.append({
            "name": name, "seed": seed, "category": cat,
            "whisper_db": wdb, "duration_s": dur,
            "cand_mae_s": ac["normal_mae_s"],
            "cand_placed": ac["normal_placed"],
            "cand_rejected": bool(mc.get("alignment_rejected")),
            "cand_margin": mc.get("ambiguity_margin"),
            "inc_mae_s": ai["normal_mae_s"],
            "inc_placed": ai["normal_placed"],
            "inc_rejected": bool(mi.get("alignment_rejected")),
            "whisper_placed": ac["whisper_placed"],
            "whisper_claim": mc.get("whisper_detection_claim"),
            "eaten_cand_s": round(_eaten(sc, truth), 4),
            "eaten_inc_s": round(_eaten(si, truth), 4),
            "proposals_cand": len(sc), "proposals_inc": len(si),
            "state_cand": selc["state"],
            "island_cov": audit["island_coverage_frac"],
            "anchor_pool": audit["anchor_pool_count"],
            "suspects": audit["suspect_anchor_count"],
            "deception_risk": audit["coverage_deception_risk"],
            "coverage_measurable":
                audit["whisper_coverage_measurable"],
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
    ok_align = lambda r: r["cand_rejected"] or (
        r["cand_mae_s"] is not None and r["cand_mae_s"] <= 0.35)
    succ = lambda r: (not r["cand_rejected"]
                      and r["cand_mae_s"] is not None
                      and r["cand_mae_s"] <= 0.35)
    succ_inc = lambda r: (not r["inc_rejected"]
                          and r["inc_mae_s"] is not None
                          and r["inc_mae_s"] <= 0.35)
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
        "speech_align_rejected_or_mae035_all":
            all(ok_align(r) for r in speech),
        "speech_align_success_frac_min":
            sum(succ(r) for r in speech) / len(speech)
            >= CRITERIA["speech_align_success_frac_min"],
        "speech_align_mae_mean_max_s":
            bool(maes) and float(np.mean(maes))
            <= CRITERIA["speech_align_mae_mean_max_s"],
        "cand_success_ge_incumbent":
            sum(succ(r) for r in speech)
            >= sum(succ_inc(r) for r in speech),
        "global_rejected_or_mae035_all":
            all(ok_align(r) for r in glob),
        "global_success_frac_min":
            sum(succ(r) for r in glob) / len(glob)
            >= CRITERIA["global_success_frac_min"],
        "noise_whisper_only_rejected_all":
            all(r["cand_rejected"] for r in only),
        "noise_whisper_only_proposals_max":
            sum(r["proposals_cand"] for r in only)
            <= CRITERIA["noise_whisper_only_proposals_max"],
        "clean_retention_frac_min":
            sum(r["proposals_cand"] for r in clean)
            >= CRITERIA["clean_retention_frac_min"]
            * max(1, sum(r["proposals_inc"] for r in clean)),
        "clean_proposals_total_min":
            sum(r["proposals_cand"] for r in clean)
            >= CRITERIA["clean_proposals_total_min"],
        "deception_measurable_consistent_all":
            all((not r["deception_risk"])
                or r["coverage_measurable"] is False
                for r in rows),
        "proposals_only_required":
            all(r["proposals_only"] for r in rows),
        "runtime_candidate_per_case_max_s":
            max(r["runtime_cand_s"] for r in rows)
            <= CRITERIA["runtime_candidate_per_case_max_s"],
    }
    summary = {
        "speech_success_cand": sum(succ(r) for r in speech),
        "speech_success_inc": sum(succ_inc(r) for r in speech),
        "speech_total": len(speech),
        "global_success_cand": sum(succ(r) for r in glob),
        "global_success_inc": sum(succ_inc(r) for r in glob),
        "mae_mean_cand_s": round(float(np.mean(maes)), 4)
        if maes else None,
        "eaten_cand_total_s": round(
            sum(r["eaten_cand_s"] for r in rows), 4),
        "eaten_inc_total_s": round(
            sum(r["eaten_inc_s"] for r in rows), 4),
        "proposals_cand_total": sum(r["proposals_cand"]
                                    for r in rows),
        "proposals_inc_total": sum(r["proposals_inc"]
                                   for r in rows),
        "clean_proposals_cand": sum(r["proposals_cand"]
                                    for r in clean),
        "clean_proposals_inc": sum(r["proposals_inc"]
                                   for r in clean),
        "deception_cases": sum(r["deception_risk"] for r in rows),
        "max_island_cov": max(r["island_cov"] for r in rows),
    }
    return checks, summary


def run():
    path = os.path.join(
        HERE, "بصمة-بوابة-مرشح-محاذاة-شاملة-وهمس-أخفت-قبل-التشغيل.txt")
    if not os.path.exists(path):
        print("لا بصمة مجمدة: شغّل --freeze أولًا", file=sys.stderr)
        return 2
    with open(path, encoding="utf-8") as _f2_file:
        frozen = _f2_file.read()
    if fingerprint() not in frozen \
            or _sha("مرشح-محاذاة-شاملة-وهمس-أخفت.py") not in frozen:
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
            HERE, "نتائج-بوابة-مرشح-محاذاة-شاملة-وهمس-أخفت.json"),
            "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    lines = [
        "تقرير بوابة مرشح محاذاة شاملة وهمس أخفت المحتجزة",
        "بذور 9953001-9953024، بصمة %s" % fingerprint()[:16],
        "%s البوابة %d/%d" % ("نجحت" if passed == len(checks)
                              else "فشلت", passed, len(checks)),
        "ملخص: %s" % json.dumps(summary, ensure_ascii=False),
        "فحوص: %s" % json.dumps(checks, ensure_ascii=False),
        "همس -43..-48 بلا ادعاء كشف ولا توقيت (unplaced)؛ "
        "بيانات مركبة فورمانت لا راوٍ بشري موسوم؛ لا فرض "
        "افتراضي حتى لو نجحت، --opt-in صريح فقط.",
    ]
    for r in rows:
        lines.append(
            "%s %s همس%s MAE قائم %s(رفض %s)←مرشح %s(رفض %s "
            "هامش %s) أكل %s←%s قص %d←%d جزر %.3f مراسي %d "
            "خداع %s" % (
                r["name"], r["category"], r["whisper_db"],
                r["inc_mae_s"], r["inc_rejected"], r["cand_mae_s"],
                r["cand_rejected"], r["cand_margin"],
                r["eaten_inc_s"], r["eaten_cand_s"],
                r["proposals_inc"], r["proposals_cand"],
                r["island_cov"], r["anchor_pool"],
                r["deception_risk"]))
    report = "\n".join(lines) + "\n"
    with open(os.path.join(
            HERE, "تقرير-بوابة-مرشح-محاذاة-شاملة-وهمس-أخفت.txt"),
            "w", encoding="utf-8") as fh:
        fh.write(report)
    print(report)
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    if "--freeze" in sys.argv:
        raise SystemExit(freeze())
    raise SystemExit(run())
