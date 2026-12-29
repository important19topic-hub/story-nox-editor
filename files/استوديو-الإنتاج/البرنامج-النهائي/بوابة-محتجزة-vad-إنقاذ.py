#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة محتجزة جديدة تمامًا لإنقاذ VAD المنتقًى (select_vad_mode).

اقتراحات فقط: لا حذف آلي، لا نشر، لا تعديل برنامج.py.
المعايير ومواصفات الحالات مجمدة في CRITERIA/CASES أدناه وبصمتها
تُطبع بـ --freeze قبل أي توليد/تقييم. البذور 88xxxxx لم تُستخدم في
ضبط vad-متكيف-ضجيج.py (المستخدم سابقًا: 1-7، 20271207، 20271220،
20270131، 20270214) ولا في اختباراته.
المقارنة ثلاثية لكل حالة: v5 وحده / المتكيف وحده / المنتقًى.
تشغيل: python3 بوابة-محتجزة-vad-إنقاذ.py --freeze | --run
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

# ---------------- معايير مجمدة (قبل التشغيل) ----------------
CRITERIA = {
    "min_actually_collapsed_cases": 6,      # v5_cov>=0.88 فعلًا وإلا البوابة غير حاسمة=فشل
    "collapsed_must_select_adaptive_frac": 1.0,
    "no_collapse_must_stay_v5_frac": 1.0,   # حالات 11-15 بالبناء
    "selected_false_mean_max_s": 1.5,
    "selected_false_max_s": 3.0,
    "collapsed_false_reduction_vs_v5_min": 0.70,
    "normal_cov_mean_min": 0.90,
    "normal_cov_min_min": 0.75,
    "whisper33_cases_min": 8,
    "whisper33_cov_mean_min": 0.65,
    "whisper33_cov_min_min": 0.40,
    "silence_eaten_total_max_s": 0.05,
    "silence_proposals_collapsed_frac_min": 0.80,
    "noise_only_selected_false_max_s": 1.0,
    "breath_island_cov_mean_max": 0.35,
    "overlap_cov_mean_min": 0.70,
    "selected_false_vs_best_total_slack_s": 2.0,
    "proposals_only_required": True,
    "runtime_per_case_max_s": 60.0,
}

# حالات: (اسم, بذرة, نوع, ضجيج, مستوى dB نسبة للكلام, إضافات)
# نوع: collapse=ضجيج مستمر قد يُسقط v5 / clean=لا انهيار يجب بقاء v5
#       noise_only=ضجيج وحده بلا كلام
CASES = [
    ("fan21_whisper",      8811001, "collapse", "fan",   -21, ["whisper", "breath"]),
    ("pink24_hum_whisper", 8811002, "collapse", "pink",  -24, ["whisper", "hum"]),
    ("brown18_whisper",    8811003, "collapse", "brown", -18, ["whisper"]),
    ("white27_whisper",    8811004, "collapse", "white", -27, ["whisper"]),
    ("fan15_whisper",      8811005, "collapse", "fan",   -15, ["whisper", "breath"]),
    ("drift_pink_whisper", 8811006, "collapse", "drift", -28, ["whisper"]),  # ينحرف إلى -18
    ("fan22_reverb_whisper", 8811007, "collapse", "fan", -22, ["whisper", "reverb"]),
    ("pink23_music_whisper", 8811008, "collapse", "pink", -23, ["whisper", "music"]),
    ("fan20_overlap_whisper", 8811009, "collapse", "fan", -20, ["whisper", "overlap", "breath"]),
    ("blue26_whisper",     8811010, "collapse", "blue",  -26, ["whisper"]),
    ("quiet_room",         8811011, "clean",    "pink",  -45, ["whisper", "breath"]),
    ("music_bed_only",     8811012, "clean",    "pink",  -48, ["music_loud"]),
    ("reverb_clean",       8811013, "clean",    "pink",  -46, ["reverb", "breath"]),
    ("light_noise_overlap", 8811014, "clean",   "fan",   -36, ["overlap"]),
    ("burst_noise_pauses", 8811015, "clean",    "burst", -20, []),
    ("noise_only_fan21",   8811016, "noise_only", "fan", -21, []),
    ("noise_only_pink24",  8811017, "noise_only", "pink", -24, []),
]


def fingerprint():
    payload = json.dumps({"criteria": CRITERIA, "cases": CASES},
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# ---------------- توليد مركّب مستقل ----------------
def _colored(n, rng, color):
    white = rng.normal(0, 1, n)
    spec = np.fft.rfft(white)
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 20.0)
    if color == "white":
        shape = np.ones_like(f)
    elif color == "pink":
        shape = 1.0 / np.sqrt(f / 200.0)
    elif color == "brown":
        shape = 200.0 / f
    elif color == "blue":
        shape = np.sqrt(f / 200.0)
        shape[f > 6000] *= 0.2
    elif color == "fan":  # عريض منخفض-متوسط كالمروحة
        shape = np.exp(-0.5 * (np.log(f / 700.0) / 0.9) ** 2)
        shape[f > 3500] *= 0.15
    else:
        raise ValueError(color)
    x = np.fft.irfft(spec * shape, n)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def _speech(n, rng, f0=112.0):
    t = np.arange(n) / SR
    f0t = f0 * (1 + 0.06 * np.sin(2 * np.pi * 0.7 * t + rng.uniform(0, 6)))
    phase = 2 * np.pi * np.cumsum(f0t) / SR
    y = np.zeros(n)
    for k in range(1, 30):
        fk = f0 * k
        form = (np.exp(-0.5 * ((fk - 600) / 350) ** 2)
                + 0.7 * np.exp(-0.5 * ((fk - 1500) / 500) ** 2)
                + 0.4 * np.exp(-0.5 * ((fk - 2600) / 700) ** 2))
        y += form / k * np.sin(k * phase + rng.uniform(0, 6))
    syl = 0.25 + 0.75 * np.abs(np.sin(2 * np.pi * rng.uniform(1.9, 2.6) * t
                                      + rng.uniform(0, 6))) ** 0.8
    y = y * syl
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-12)


def _whisper(n, rng):
    seg = _colored(n, rng, "white")
    spec = np.fft.rfft(seg)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < 400) | (f > 4500)] *= 0.1
    seg = np.fft.irfft(spec, n)
    t = np.arange(n) / SR
    env = 0.3 + 0.7 * np.abs(np.sin(2 * np.pi * rng.uniform(1.6, 2.1) * t)) ** 0.8
    y = seg * env
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-12)


def _reverb(x, rng):
    y = x.copy()
    for delay_ms, gain in ((90, 0.35), (180, 0.22), (320, 0.13), (520, 0.07)):
        d = int(delay_ms * SR / 1000)
        y[d:] += gain * x[:-d]
    return y


def build_case(spec):
    name, seed, kind, color, level_db, extras = spec
    rng = np.random.default_rng(seed)
    dur = 44.0
    n = int(dur * SR)
    truth = []  # (start,end,kind)
    voice = np.zeros(n)
    if kind != "noise_only":
        starts = [2.0, 9.0, 17.0, 26.0, 35.0]
        for i, s in enumerate(starts):
            length = float(rng.uniform(2.6, 3.4))
            seg = _speech(int(length * SR), rng,
                          f0=float(rng.uniform(98, 132))) * SPEECH_RMS
            voice[int(s * SR):int(s * SR) + len(seg)] += seg
            truth.append((s, s + length, "normal"))
        if "whisper" in extras:
            # همس -33dB نسبة RMS الكلام، في وقفة بين جملتين
            ws, wl = 13.2, 2.2
            seg = _whisper(int(wl * SR), rng) * SPEECH_RMS * 10 ** (-33 / 20)
            voice[int(ws * SR):int(ws * SR) + len(seg)] += seg
            truth.append((ws, ws + wl, "whisper"))
        if "breath" in extras:
            bs, bl = 22.4, 0.55
            seg = _colored(int(bl * SR), rng, "white")
            sp = np.fft.rfft(seg); fr = np.fft.rfftfreq(len(seg), 1 / SR)
            sp[(fr < 500) | (fr > 3200)] *= 0.1
            seg = np.fft.irfft(sp, len(seg))
            seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-12)
            voice[int(bs * SR):int(bs * SR) + len(seg)] += \
                seg * SPEECH_RMS * 10 ** (-14 / 20)
            truth.append((bs, bs + bl, "breath"))
        if "overlap" in extras:
            os_, ol = 30.6, 2.4
            seg = _speech(int(ol * SR), rng, f0=168.0) * SPEECH_RMS * 0.8
            voice[int(os_ * SR):int(os_ * SR) + len(seg)] += seg
            truth.append((os_, os_ + ol, "overlap"))
        if "reverb" in extras:
            voice = _reverb(voice, rng)
    x = voice.copy()
    if color == "burst":  # ضجيج في الوقفات فقط، لا مستمر تحت الكلام
        noise = _colored(n, rng, "fan") * SPEECH_RMS * 10 ** (level_db / 20)
        mask = np.ones(n)
        for a, b, _k in truth:
            mask[int(max(0, a - 0.3) * SR):int((b + 0.3) * SR)] = 0
        x += noise * mask
    elif color == "drift":
        noise = _colored(n, rng, "pink")
        gain = np.linspace(10 ** (-28 / 20), 10 ** (-18 / 20), n)
        x += noise * SPEECH_RMS * gain
    else:
        x += _colored(n, rng, color) * SPEECH_RMS * 10 ** (level_db / 20)
    if "hum" in extras:
        t = np.arange(n) / SR
        x += SPEECH_RMS * 10 ** (-30 / 20) * np.sqrt(2) * np.sin(2 * np.pi * 50 * t)
        x += SPEECH_RMS * 10 ** (-36 / 20) * np.sqrt(2) * np.sin(2 * np.pi * 150 * t)
    if "music" in extras or "music_loud" in extras:
        t = np.arange(n) / SR
        lvl = -20 if "music_loud" in extras else -26
        music = np.zeros(n)
        for i, root in enumerate((110.0, 98.0, 87.3, 130.8) * 3):
            a, b = i * 3.7, min(dur, (i + 1) * 3.7)
            seg_t = t[int(a * SR):int(b * SR)]
            chord = sum(np.sin(2 * np.pi * root * m * seg_t) / m
                        for m in (1, 1.5, 2, 3))
            music[int(a * SR):int(b * SR)] += chord
        music /= (np.sqrt(np.mean(music ** 2)) + 1e-12)
        x += music * SPEECH_RMS * 10 ** (lvl / 20)
    peak = np.abs(x).max()
    if peak > 0.98:
        x = x / peak * 0.98  # قياس موحد يحفظ النسب dB
    return x, truth, dur


# ---------------- قياس ----------------
def _load(key, filename):
    spec = importlib.util.spec_from_file_location(
        key, os.path.join(HERE, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _cov(islands, a, b):
    return sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
               for z in islands) / max(b - a, 1e-9)


def _false_s(islands, truth):
    speech = [(a, b) for a, b, k in truth if k != "breath"]
    out = 0.0
    for z in islands:
        covered = sum(max(0.0, min(z["end"], b) - max(z["start"], a))
                      for a, b in speech)
        out += max(0.0, (z["end"] - z["start"]) - covered)
    return out


def _eaten(spans, truth):
    return sum(max(0.0, min(p["proposed_cut"]["end"], b)
                   - max(p["proposed_cut"]["start"], a))
               for p in spans for a, b, k in truth if k != "breath")


def evaluate():
    vad = _load("vad_gate_rescue", "vad-متكيف-ضجيج.py")
    v5 = vad._v5mod()
    rows = []
    for spec in CASES:
        name, seed, kind, color, level_db, extras = spec
        x, truth, dur = build_case(spec)
        t0 = time.time()
        sel = vad.select_vad_mode(x)
        isl = {}
        isl["v5"], _b, _m = v5.speech_islands_v5(x)
        isl["adaptive"], _b, _m = vad.speech_islands_adaptive(x)
        isl["selected"] = isl[sel["mode"]]
        spans = {}
        spans["v5"], _ = v5.propose_silence_cuts_v5(x)
        spans["adaptive"], _ = vad.propose_silence_cuts_adaptive(x)
        spans["selected"] = spans[sel["mode"]]
        runtime = time.time() - t0
        modes = {}
        for mode in ("v5", "adaptive", "selected"):
            normals = [(a, b) for a, b, k in truth if k == "normal"]
            whispers = [(a, b) for a, b, k in truth if k == "whisper"]
            breaths = [(a, b) for a, b, k in truth if k == "breath"]
            overlaps = [(a, b) for a, b, k in truth if k == "overlap"]
            modes[mode] = {
                "islands": len(isl[mode]),
                "coverage": round(sum(z["end"] - z["start"]
                                      for z in isl[mode]) / dur, 3),
                "normal_cov": round(float(np.mean(
                    [_cov(isl[mode], a, b) for a, b in normals])), 3)
                    if normals else None,
                "whisper33_cov": round(float(np.mean(
                    [_cov(isl[mode], a, b) for a, b in whispers])), 3)
                    if whispers else None,
                "breath_island_cov": round(float(np.mean(
                    [_cov(isl[mode], a, b) for a, b in breaths])), 3)
                    if breaths else None,
                "overlap_cov": round(float(np.mean(
                    [_cov(isl[mode], a, b) for a, b in overlaps])), 3)
                    if overlaps else None,
                "false_island_s": round(_false_s(isl[mode], truth), 3),
                "silence_proposals": len(spans[mode]),
                "silence_eaten_s": round(_eaten(spans[mode], truth), 3),
                # v5 لا يضع auto_apply في كل اقتراح؛ غيابه = لا تطبيق
                "proposals_only": all(
                    p.get("auto_delete") is False
                    and p.get("auto_apply", False) is False
                    and p.get("needs_human_approval", True)
                    for p in spans[mode]),
            }
        rows.append({"case": name, "seed": seed, "kind": kind,
                     "noise": color, "level_db": level_db,
                     "extras": extras, "duration_s": dur,
                     "selected_mode": sel["mode"],
                     "v5_collapsed": sel["v5_collapsed"],
                     "selector": sel, "modes": modes,
                     "runtime_s": round(runtime, 2)})
        print("%s seed=%d kind=%s mode=%s v5false=%.2f adfalse=%.2f "
              "selfalse=%.2f whisper_sel=%s" % (
                  name, seed, kind, sel["mode"],
                  modes["v5"]["false_island_s"],
                  modes["adaptive"]["false_island_s"],
                  modes["selected"]["false_island_s"],
                  modes["selected"]["whisper33_cov"]), flush=True)
    return rows


def judge(rows):
    c = CRITERIA
    collapsed = [r for r in rows if r["v5_collapsed"]
                 and r["kind"] == "collapse"]
    clean = [r for r in rows if r["kind"] == "clean"]
    speech_rows = [r for r in rows if r["kind"] != "noise_only"]
    noise_only = [r for r in rows if r["kind"] == "noise_only"]
    whisper_rows = [r for r in collapsed
                    if r["modes"]["selected"]["whisper33_cov"] is not None]
    breath = [r["modes"]["selected"]["breath_island_cov"] for r in rows
              if r["modes"]["selected"]["breath_island_cov"] is not None]
    overlap = [r["modes"]["selected"]["overlap_cov"] for r in rows
               if r["modes"]["selected"]["overlap_cov"] is not None]
    checks = []

    def check(name, cond, detail):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)})

    check("enough_actually_collapsed",
          len(collapsed) >= c["min_actually_collapsed_cases"],
          "collapsed=%d/%d" % (len(collapsed),
                               sum(1 for r in rows if r["kind"] == "collapse")))
    frac = (np.mean([r["selected_mode"] == "adaptive" for r in collapsed])
            if collapsed else 0)
    check("collapsed_selects_adaptive",
          frac >= c["collapsed_must_select_adaptive_frac"],
          "frac=%.2f" % frac)
    frac_clean = np.mean([r["selected_mode"] == "v5" for r in clean])
    check("no_collapse_stays_v5",
          frac_clean >= c["no_collapse_must_stay_v5_frac"],
          "frac=%.2f modes=%s" % (frac_clean,
                                  [r["selected_mode"] for r in clean]))
    falses = [r["modes"]["selected"]["false_island_s"] for r in speech_rows]
    check("selected_false_mean",
          float(np.mean(falses)) <= c["selected_false_mean_max_s"],
          "mean=%.3f" % np.mean(falses))
    check("selected_false_max",
          max(falses) <= c["selected_false_max_s"], "max=%.3f" % max(falses))
    v5f = sum(r["modes"]["v5"]["false_island_s"] for r in collapsed)
    self_ = sum(r["modes"]["selected"]["false_island_s"] for r in collapsed)
    red = 1 - self_ / v5f if v5f > 0 else 0
    check("collapsed_false_reduction",
          red >= c["collapsed_false_reduction_vs_v5_min"],
          "v5=%.2f selected=%.2f reduction=%.3f" % (v5f, self_, red))
    ncov = [r["modes"]["selected"]["normal_cov"] for r in speech_rows]
    check("normal_cov_mean", float(np.mean(ncov)) >= c["normal_cov_mean_min"],
          "mean=%.3f" % np.mean(ncov))
    check("normal_cov_min", min(ncov) >= c["normal_cov_min_min"],
          "min=%.3f" % min(ncov))
    wcov = [r["modes"]["selected"]["whisper33_cov"] for r in whisper_rows]
    check("whisper33_cases", len(wcov) >= c["whisper33_cases_min"],
          "n=%d" % len(wcov))
    check("whisper33_cov_mean",
          bool(wcov) and float(np.mean(wcov)) >= c["whisper33_cov_mean_min"],
          "mean=%s values=%s" % (round(float(np.mean(wcov)), 3) if wcov else None, wcov))
    check("whisper33_cov_min",
          bool(wcov) and min(wcov) >= c["whisper33_cov_min_min"],
          "min=%s" % (min(wcov) if wcov else None))
    eaten = sum(r["modes"]["selected"]["silence_eaten_s"] for r in rows)
    check("silence_eaten_total", eaten <= c["silence_eaten_total_max_s"],
          "eaten=%.3f" % eaten)
    prop_frac = (np.mean([r["modes"]["selected"]["silence_proposals"] >= 1
                          for r in collapsed]) if collapsed else 0)
    check("silence_proposals_collapsed",
          prop_frac >= c["silence_proposals_collapsed_frac_min"],
          "frac=%.2f" % prop_frac)
    nof = [r["modes"]["selected"]["false_island_s"] for r in noise_only]
    check("noise_only_selected_false",
          bool(nof) and max(nof) <= c["noise_only_selected_false_max_s"],
          "values=%s modes=%s" % (nof, [r["selected_mode"] for r in noise_only]))
    check("breath_not_island",
          bool(breath) and float(np.mean(breath)) <= c["breath_island_cov_mean_max"],
          "mean=%s values=%s" % (round(float(np.mean(breath)), 3) if breath else None, breath))
    check("overlap_cov",
          bool(overlap) and float(np.mean(overlap)) >= c["overlap_cov_mean_min"],
          "mean=%s values=%s" % (round(float(np.mean(overlap)), 3) if overlap else None, overlap))
    tot = {m: sum(r["modes"][m]["false_island_s"] for r in speech_rows)
           for m in ("v5", "adaptive", "selected")}
    check("selected_vs_best_false",
          tot["selected"] <= min(tot["v5"], tot["adaptive"])
          + c["selected_false_vs_best_total_slack_s"],
          "totals=%s" % {k: round(v, 2) for k, v in tot.items()})
    check("proposals_only",
          all(r["modes"][m]["proposals_only"] for r in rows
              for m in ("v5", "adaptive", "selected")), "")
    check("runtime", max(r["runtime_s"] for r in rows)
          <= c["runtime_per_case_max_s"],
          "max=%.2fs" % max(r["runtime_s"] for r in rows))
    passed = sum(1 for ch in checks if ch["pass"])
    return {"passed": passed, "total": len(checks),
            "gate_pass": passed == len(checks), "checks": checks,
            "totals_false_s": {k: round(v, 3) for k, v in tot.items()}}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--freeze":
        print(json.dumps({"fingerprint_sha256": fingerprint(),
                          "criteria": CRITERIA, "cases": CASES},
                         ensure_ascii=False, indent=1))
        return 0
    if argv and argv[0] == "--run":
        rows = evaluate()
        verdict = judge(rows)
        out = {"fingerprint_sha256": fingerprint(), "criteria": CRITERIA,
               "cases_spec": CASES, "rows": rows, "verdict": verdict}
        path = os.path.join(HERE, "نتائج-بوابة-محتجزة-vad-إنقاذ.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print(json.dumps(verdict, ensure_ascii=False, indent=1))
        print("wrote", path)
        return 0 if verdict["gate_pass"] else 1
    print("استعمال: --freeze | --run", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
