#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسار ج: تدريب أقسى جديد للإيجنت المحرر — بذرة/خطة لم تُستخدم.
خام مركّب أطول/أصعب: همس -33dB ×3، ضجيج مستمر متغير (مروحة تتأرجح
وتقفز + همهمة + درون + وردي)، ريفيرب 4 نقرات، تداخل صوتين وضحك،
تصحيح اسم/رقم، محاولات معادة/مبتورة/تعثر/تكرار، فخا تكملة مشروعة،
سواد/تجميد ساطع/داكن حي (شمعة+تنفس)/داكن مجمّد/سواد درامي قصير،
ديناميكية حادة (صراخ مقصوص +18، هادئ -12، ضحك عالٍ).
المسار القائم عبر برنامج.py: مسار-موحد + vad-متكيف + داكن-حي،
اقتراحات باعتماد فقط: auto_delete/auto_apply=False، لا B-roll.
العينة محاكاة اقتراح موسومة (تطبيق افتراضي لاقتراحات القص + loudnorm)
وليست حذفًا آليًا ولا اعتماد نشر. لا يعدّل برنامج.py ولا ملفات غيره.
"""
import importlib.util as _ilu, os as _os  # read_json المركزية
_spec = _ilu.spec_from_file_location("أدوات_مشتركة", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", "أدوات-مشتركة.py"))
_mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
read_json = _mod.read_json
import importlib.util, json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.abspath(os.path.join(HERE, "..", "..", "البرنامج-النهائي"))
SR = 16000
SEED = 20280119  # جديدة: لا تطابق بذرة التدريب الأقسى السابق 20271207

def load(key, fn):
    spec = importlib.util.spec_from_file_location(key, os.path.join(FINAL, fn))
    m = importlib.util.module_from_spec(spec)
    sys.modules[key] = m
    spec.loader.exec_module(m)
    return m

PLAN = [
    ("قال لي حارس العمارة إن المصعد يوقف وحده عند الدور المهجور كل ليلة", "normal", 3.2),
    ("لا تفتح باب المصعد إذا سمعت اسمي من داخله", "whisper", 3.0),
    ("اطلع من القبو الحين واقفل الباب وراك بسرعة", "shout", 1.6),
    ("كان معي فهد عند باب المخزن القديم", "name_first", 0.5),
    ("لا لحظة مو فهد", "interjection", 0.4),
    ("كان معي راشد عند باب المخزن القديم", "name_corr", 2.8),
    ("سمعنا الطرق سبعة وثلاثين مرة قبل ما يطلع النور", "num_first", 0.6),
    ("سمعنا الطرق ثمانية وثلاثين مرة قبل ما يطلع النور", "num_corr", 2.6),
    ("نزلت الدرج ووقفت عند", "trunc_first", 0.5),
    ("نزلت الدرج ووقفت عند باب القبو وسمعت سلاسل تجر على الأرض", "trunc_corr", 3.4),
    ("سمعت سمعت صوت يناديني من آخر الممر", "stutter_first", 0.5),
    ("سمعت صوت يناديني من آخر الممر الضيق", "stutter_corr", 2.8),
    ("فتحنا الغرفة الأولى ولقينا كرسي مقلوب ومراية مكسورة", "trap_a", 0.8),
    ("فتحنا الغرفة الثانية ولقينا سرير حديد ونافذة مسكرة", "trap_b", 3.0),
    ("كنت أقرأ بصوت عال وأنا أرجع للخلف خطوة خطوة نحو الباب", "overlap_main", 2.4),
    ("وبعدها صار كل شي ساكت إلا صوت المكيف القديم فوقنا", "quiet", 3.6),
    ("لا ترد عليه إذا ناداك باسمك مرة ثانية أبدا", "whisper2", 3.2),
    ("مشينا في السطح الطويل وكل ما قربنا من غرفة الخزان صار الهواء أبرد "
     "وصارت خطواتنا أثقل لين وقفنا عند الباب الصدئ وسمعنا تنفسا بطيئا "
     "جاي من ورا الحديد كأن أحد ينتظرنا من زمان", "long", 3.0),
    ("رجعنا للبيت قبل الفجر وما تكلمنا عن اللي صار", "repeat_first", 0.6),
    ("رجعنا للبيت قبل الفجر وما تكلمنا أبدا عن اللي صار", "repeat_corr", 2.8),
    ("دخلت المطبخ وشفت الباب الخلفي مفتوح على آخره", "trap_cont_a", 0.9),
    ("دخلت المطبخ مرة ثانية ولقيت الباب الخلفي مسكر بالمفتاح", "trap_cont_b", 3.4),
    ("هو يسمعنا الحين اسكت", "whisper3", 2.6),
    ("طلعنا مع أول ضوء وما رجعنا لذاك المبنى مرة ثانية", "normal", 0.0),
]
EXPECTED_RETAKE_KINDS = ("name_first", "num_first", "trunc_first",
                         "stutter_first", "repeat_first")
TRAP_KINDS = ("trap_a", "trap_cont_a")

def build():
    real = load("j_real", "محاذاة-راوي-واقعي.py")
    v5 = load("j_v5", "تدريب-ديناميكية-أوسع.py")
    words, utts, total = real._build_hard_words(
        SEED, lead=5.0, plan=PLAN, word_gap=(0.0, 0.008))
    clean = real.synth_formant(words, total, SEED)
    rng = np.random.default_rng(SEED + 4242)
    y = clean.copy(); events = []
    for u in utts:
        a, b = int(u["start"] * SR), int(u["end"] * SR)
        seg = y[a:b].copy()
        if u["kind"].startswith("whisper"):
            db = -33.0
            env = np.convolve(np.abs(seg), np.ones(800) / 800, mode="same")
            env /= env.max() + 1e-9
            noise = real._band_noise(len(seg), rng, 400, 4200)
            rms = np.sqrt(np.mean(seg ** 2) + 1e-12)
            seg = (0.2 * seg + 0.8 * noise * env * rms * 2.2) * 10 ** (db / 20)
            events.append({"type": u["kind"], "start": u["start"],
                           "end": u["end"], "rel_db": db})
        elif u["kind"] == "shout":
            seg = np.clip(seg * 10 ** (18 / 20), -0.98, 0.98)
            events.append({"type": "shout_clipped", "start": u["start"],
                           "end": u["end"], "rel_db": 18.0,
                           "clip_ratio": round(float(np.mean(np.abs(seg) >= 0.979)), 4)})
        elif u["kind"] == "quiet":
            seg = seg * 10 ** (-12 / 20)
            events.append({"type": "quiet", "start": u["start"],
                           "end": u["end"], "rel_db": -12.0})
        y[a:b] = seg
    mask = np.zeros(len(y), bool)
    for u in utts:
        if u["kind"] in ("normal", "long", "overlap_main"):
            mask[int(u["start"] * SR):int(u["end"] * SR)] = True
    ref = float(np.sqrt(np.mean(y[mask] ** 2))) or 0.1

    def place(sig, start, db, etype):
        sig = sig / (np.sqrt(np.mean(sig ** 2)) + 1e-12) * ref * 10 ** (db / 20)
        real._add_event(y, sig, start)
        events.append({"type": etype, "start": round(start, 3),
                       "end": round(start + len(sig) / SR, 3), "rel_db": db})

    for t0 in (1.2, 3.3):
        place(real._band_noise(int(0.55 * SR), rng, 500, 3000), t0, -14.0, "lead_breath")
    w2 = next(u for u in utts if u["kind"] == "whisper2")
    place(real._band_noise(int(0.5 * SR), rng, 500, 3000),
          w2["start"] - 1.7, -15.0, "pause_breath")
    place(v5._synth_laugh(rng), utts[0]["end"] + 0.6, 9.0, "laugh")
    place(v5._synth_cry(rng), utts[1]["end"] + 0.7, -4.0, "cry")
    main = next(u for u in utts if u["kind"] == "overlap_main")
    ow, _ou, otot = real._build_hard_words(
        SEED + 7777, lead=0.0,
        plan=[("اسمعني زين هو وراك الحين لا تتحرك أبدا", "normal", 0.0)],
        word_gap=(0.0, 0.01))
    oc = real.synth_formant(ow, otot, SEED + 7777)
    up = np.interp(np.arange(len(oc)) * 1.28, np.arange(len(oc)), oc,
                   left=0.0, right=0.0)
    place(up, main["start"] + 0.3 * (main["end"] - main["start"]),
          -2.0, "overlap_voice")
    place(v5._synth_laugh(rng, dur=1.0), main["end"] - 0.4, 5.0, "laugh_overlap")
    lng = next(u for u in utts if u["kind"] == "long")
    place(v5._synth_cry(rng, dur=1.2), lng["end"] - 0.8, -2.0, "cry_overlap")

    # ضجيج مستمر متغير: مروحة تتأرجح -30..-18 وقفزة +6 أثناء التداخل/الهادئ/الهمس2
    t = np.arange(len(y)) / SR
    fan = real._band_noise(len(y), rng, 120, 900)
    fan = fan / (np.sqrt(np.mean(fan ** 2)) + 1e-12) * ref
    fan_db = -24.0 + 6.0 * np.sin(2 * np.pi * t / 47.0 + 0.7)
    swell = (t >= main["start"] - 2.0) & (t <= w2["end"] + 1.0)
    fan_db = fan_db + np.where(swell, 6.0, 0.0)
    fan = fan * 10 ** (fan_db / 20)
    hum = (np.sin(2 * np.pi * 50 * t) + 0.5 * np.sin(2 * np.pi * 100 * t)
           + 0.25 * np.sin(2 * np.pi * 150 * t))
    hum = hum / (np.sqrt(np.mean(hum ** 2)) + 1e-12) * ref * 10 ** (-26 / 20)
    hum = hum * (1.0 + 0.35 * np.sin(2 * np.pi * t / 13.0))
    layer = {"chords": [(98.0, 146.8, 220.0), (87.3, 130.8, 196.0),
                        (110.0, 164.8, 246.9), (82.4, 123.5, 185.0)]}
    drone = v5._music_track(len(y), layer, rng) * ref * 10 ** (-23 / 20)
    y = y + fan + hum + drone + real._pink_room_noise(len(y), rng) * ref * 10 ** (-28 / 20)
    events.append({"type": "noise_varying", "start": 0.0, "end": round(total, 3),
                   "fan_db_range": [round(float(fan_db.min()), 1),
                                    round(float(fan_db.max()), 1)],
                   "fan_swell_window": [round(float(main["start"] - 2.0), 2),
                                        round(float(w2["end"] + 1.0), 2)],
                   "hum_db": -26.0, "drone_db": -23.0, "pink_db": -28.0})
    dry = y.copy()
    taps = [(0.11, -8.0), (0.23, -13.0), (0.41, -18.0), (0.63, -24.0)]
    for d_s, gdb in taps:
        d = int(d_s * SR); y[d:] += dry[:-d] * 10 ** (gdb / 20)
    events.append({"type": "reverb", "start": 0.0, "end": round(total, 3),
                   "taps": [{"delay_s": d, "gain_db": g} for d, g in taps]})
    peak = np.abs(y).max()
    if peak > 0.99:
        y *= 0.99 / peak
    return real, v5, {"words": words, "utts": utts, "duration": total,
                      "raw": y.astype(np.float64), "events": events, "taps": taps}

def coverage(islands, a, b):
    return round(sum(max(0.0, min(b, z["end"]) - max(a, z["start"]))
                     for z in islands) / max(b - a, 1e-9), 3)

def overlap_s(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))

def make_video(wav, out, dur, utts):
    """حي + سواد4 + تجميد ساطع4 + داكن حي شمعة5 + داكن مجمّد4 +
    داكن حي تنفس5 + سواد درامي0.6 (كلها موسومة)."""
    u = {x["kind"]: x for x in utts}
    black = (utts[5]["start"] + 0.5, utts[5]["start"] + 4.5)
    freeze = (u["overlap_main"]["start"] + 0.3, u["overlap_main"]["start"] + 4.3)
    candle = (u["long"]["end"] + 0.2, u["long"]["end"] + 5.2)
    dark_frozen = (utts[19]["end"] + 0.3, utts[19]["end"] + 4.3)
    breath_dark = (utts[21]["end"] + 0.2, utts[21]["end"] + 5.2)
    dramatic = (utts[22]["end"] + 0.4, utts[22]["end"] + 1.0)
    truth = {"black_frozen": black, "freeze_bright": freeze,
             "dark_alive_candle": candle, "dark_frozen": dark_frozen,
             "dark_alive_breath": breath_dark, "dramatic_black": dramatic}
    segs, cur = [], 0.0
    for name, (a, b) in sorted(truth.items(), key=lambda kv: kv[1][0]):
        if a > cur:
            segs.append((cur, a, "live"))
        segs.append((a, b, name)); cur = b
    if cur < dur:
        segs.append((cur, dur, "live"))
    parts, labels = [], []
    for i, (a, b, kind) in enumerate(segs):
        d = max(b - a, 0.1); lab = f"v{i}"; labels.append(f"[{lab}]")
        if kind == "live":
            src = f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[{lab}]"
        elif kind in ("black_frozen", "dramatic_black"):
            src = f"color=c=black:s=320x568:r=15:d={d}[{lab}]"
        elif kind == "freeze_bright":
            src = (f"[0:v]trim=start={a}:end={a + 0.07},setpts=PTS-STARTPTS,"
                   f"loop=loop=-1:size=1,trim=end={d},setpts=PTS-STARTPTS[{lab}]")
        elif kind == "dark_frozen":
            src = (f"[0:v]trim=start={a}:end={a + 0.07},setpts=PTS-STARTPTS,"
                   f"loop=loop=-1:size=1,trim=end={d},setpts=PTS-STARTPTS,"
                   f"eq=brightness=-0.72:contrast=0.8[{lab}]")
        elif kind == "dark_alive_candle":
            src = (f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,"
                   f"eq=brightness=-0.70:contrast=0.85,"
                   f"drawbox=x='140+30*sin(t*2)':y=260:w=26:h=26:color=orange@0.9:t=fill[{lab}]")
        else:  # تنفس: سطوع داكن يتذبذب ببطء
            src = (f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,"
                   f"eq=brightness='-0.68+0.05*sin(t*1.4)':contrast=0.85:eval=frame[{lab}]")
        parts.append(src)
    fc = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={len(segs)}:v=1:a=0[vout]"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
           f"testsrc2=size=320x568:rate=15:duration={dur:.2f}",
           "-i", wav, "-filter_complex", fc, "-map", "[vout]", "-map", "1:a",
           "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast",
           "-pix_fmt", "yuv420p", "-c:a", "aac", out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError(r.stderr[:800])
    return truth

def run_cli(args, timeout=900):
    r = subprocess.run([sys.executable, os.path.join(FINAL, "برنامج.py")] + args,
                       capture_output=True, text=True, timeout=timeout)
    out = {"args": args, "exit": r.returncode}
    try:
        out["json"] = json.loads(r.stdout)
    except Exception:
        out["stdout_tail"] = r.stdout[-1500:]
    if r.stderr.strip():
        out["stderr_tail"] = r.stderr[-500:]
    return out

def main():
    real, v5, data = build()
    utts, raw, dur = data["utts"], data["raw"], data["duration"]
    wav = os.path.join(HERE, "خام-أقسى-جديد.wav"); real.write_wav(wav, raw)
    script = "\n".join(u["text"] for u in utts)
    script_path = os.path.join(HERE, "سكربت-المحاذاة.txt")
    open(script_path, "w", encoding="utf-8").write(script + "\n")
    sents = [{"start": u["start"], "end": u["end"], "text": u["text"]} for u in utts]
    sents_path = os.path.join(HERE, "جمل-التفريغ.json")
    json.dump({"sentences": sents}, open(sents_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # --- المسار القائم: وحدات + CLI عبر برنامج.py (اقتراحات فقط) ---
    uni_mod = load("j_uni", "مسار-موحد-محاولات-وديناميكية.py")
    uni = uni_mod.unified_proposals(sentences=sents, samples=raw,
                                    align_script=script)
    vad = load("j_vad", "vad-متكيف-ضجيج.py")
    sel = vad.select_vad_mode(raw)
    isl_a, bur_a, meta_a = vad.speech_islands_adaptive(raw)
    isl_sel = isl_a if sel["mode"] == "adaptive" else uni["islands"]
    words_sel, ameta_sel = vad.align_selected(script, raw)
    sil_sel, smeta_sel = vad.propose_silence_cuts_selected(raw)
    cli = {
        "unified_retakes": run_cli(["مسار-موحد", "محاولات", sents_path]),
        "unified_analyze": run_cli(["مسار-موحد", "تحليل", wav,
                                    "--align-script", script_path]),
        "vad_select": run_cli(["vad-متكيف", "اختيار", wav]),
        "vad_silence": run_cli(["vad-متكيف", "صمت", wav]),
    }
    for k in cli:  # تلخيص: لا نحفظ الناتج الكامل في النتائج
        j = cli[k].pop("json", None)
        if isinstance(j, dict):
            cli[k]["summary"] = j.get("summary") or {
                kk: j.get(kk) for kk in ("mode", "v5_coverage",
                                         "adaptive_coverage") if kk in j}
            if "proposals" in j:
                cli[k]["proposals"] = len(j["proposals"])

    # --- قياسات مقابل البيان المرجعي ---
    ev = {}
    for e in data["events"]:
        ev.setdefault(e["type"], []).append(e)
    whisper_cov = {k: coverage(isl_sel, ev[k][0]["start"], ev[k][0]["end"])
                   for k in ("whisper", "whisper2", "whisper3")}
    whisper_cov_uni = {k: coverage(uni["islands"], ev[k][0]["start"],
                                   ev[k][0]["end"]) for k in whisper_cov}
    false_isl = v5._false_island_seconds(isl_sel, utts, data["events"])
    false_isl_uni = v5._false_island_seconds(uni["islands"], utts, data["events"])

    exp = {u["index"] for u in utts if u["kind"] in EXPECTED_RETAKE_KINDS}
    traps = {u["index"] for u in utts if u["kind"] in TRAP_KINDS}
    prop_first = {p["first_index"] for p in uni["retake_proposals"]
                  if p.get("action") == "propose_cut"
                  and p.get("first_index") != p.get("second_index")}
    retakes = {"expected": sorted(exp), "proposed_cut_first": sorted(prop_first),
               "tp": len(exp & prop_first), "fp": len(prop_first - exp),
               "fn": len(exp - prop_first),
               "trap_fp": len(prop_first & traps),
               "proposals_total": len(uni["retake_proposals"]),
               "review_flags": len(uni["review_flags"])}

    def eaten(spans, targets):
        tot = 0.0
        for p in spans:
            c = p.get("proposed_cut") or {}
            if "start" not in c:
                continue
            for a, b in targets:
                tot += overlap_s(c["start"], c["end"], a, b)
        return round(tot, 3)
    speech_spans = [(u["start"], u["end"]) for u in utts]
    whisper_spans = [(ev[k][0]["start"], ev[k][0]["end"]) for k in whisper_cov]
    breath_spans = [(e["start"], e["end"]) for e in
                    ev.get("lead_breath", []) + ev.get("pause_breath", [])]
    long_pauses = [(0.0, 5.0)] + [(u["end"], u["end"] + u["pause_after"])
                                   for u in utts if u["pause_after"] >= 2.4]
    def pause_hit(spans):
        return sum(1 for a, b in long_pauses
                   if any((p.get("proposed_cut") or p)["start"] < b and
                          (p.get("proposed_cut") or p)["end"] > a for p in spans
                          if "start" in (p.get("proposed_cut") or p)))
    sil_uni = [p for p in uni["silence_proposals"]
               if p.get("action") == "propose_cut"]
    silence = {
        "selected_mode": sel["mode"], "vad_selection": sel,
        "selected": {"proposals": len(sil_sel), "speech_eaten_s": eaten(sil_sel, speech_spans),
                     "whisper_eaten_s": eaten(sil_sel, whisper_spans),
                     "breath_eaten_s": eaten(sil_sel, breath_spans),
                     "long_pauses": len(long_pauses), "hit": pause_hit(sil_sel)},
        "unified_v5": {"proposals": len(sil_uni), "speech_eaten_s": eaten(sil_uni, speech_spans),
                       "whisper_eaten_s": eaten(sil_uni, whisper_spans),
                       "breath_eaten_s": eaten(sil_uni, breath_spans),
                       "long_pauses": len(long_pauses), "hit": pause_hit(sil_uni)},
    }
    align_sel = real.timing_metrics(words_sel, data["words"])
    align_uni = real.timing_metrics((uni.get("alignment") or {}).get("words", []),
                                    data["words"])
    flags = uni["review_flags"] + uni["islands"]
    def flagged(e, kinds):
        return any(f.get("kind") in kinds or f.get("type") in kinds
                   for f in flags
                   if f.get("start") is not None and f.get("end") is not None
                   and overlap_s(e["start"], e["end"], f["start"], f["end"])
                   >= 0.4 * (e["end"] - e["start"]))
    nonverbal = {}
    for kind in ("laugh", "cry", "overlap_voice", "laugh_overlap", "cry_overlap"):
        e = ev[kind][0]
        nonverbal[kind] = {"flagged": flagged(e, (kind, "nonverbal_review",
                                                  "overlap_review")),
                           "island_coverage_selected": coverage(isl_sel, e["start"], e["end"])}
    dyn = uni["dynamics_proposals"]
    dynamics = {"range_before_db": uni["dynamics_range"]["before_db"],
                "range_after_simulated_db": uni["dynamics_range"]["after_simulated_db"],
                "proposals": [{"kind": p.get("kind"), "start": p.get("start"),
                               "proposed_gain_db": p.get("proposed_gain_db"),
                               "caution": p.get("caution")} for p in dyn]}

    # --- فيديو + داكن-حي عبر برنامج.py لكل مقطع موسوم ---
    raw_mp4 = os.path.join(HERE, "خام-أقسى-جديد.mp4")
    truth = make_video(wav, raw_mp4, dur, utts)
    dark = {}
    for name, (a, b) in truth.items():
        clip = os.path.join(HERE, "مقاطع-داكن", name + ".mp4")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(a),
                            "-i", raw_mp4, "-t", str(b - a), "-an",
                            "-c:v", "libx264", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", clip],
                           capture_output=True, text=True, timeout=300)
        if r.returncode:
            raise RuntimeError(r.stderr[:500])
        out_json = os.path.join(HERE, "مقاطع-داكن", name + ".json")
        res = run_cli(["داكن-حي", "اقتراح", clip, "-o", out_json])
        j = res.get("json") or {}
        period = j.get("period") or {}
        dark[name] = {"truth": [round(a, 2), round(b, 2)], "cli_exit": res["exit"],
                      "verdict": period.get("verdict"),
                      "confidence": period.get("confidence"),
                      "proposal": bool(period.get("proposal")),
                      "note": period.get("note")}
    dark_ok = {
        "black_frozen_proposed": dark["black_frozen"]["proposal"],
        "dark_frozen_proposed": dark["dark_frozen"]["proposal"],
        "candle_no_proposal": not dark["dark_alive_candle"]["proposal"],
        "breath_no_proposal": not dark["dark_alive_breath"]["proposal"],
        "dramatic_no_proposal": not dark["dramatic_black"]["proposal"],
        "freeze_bright_verdict": dark["freeze_bright"]["verdict"],
    }

    # --- عينة نهائية: محاكاة اقتراح موسومة (قص مقترح افتراضيًا + loudnorm) ---
    cuts = []
    for p in sil_sel:
        c = p.get("proposed_cut") or {}
        if "start" in c:
            cuts.append((c["start"], c["end"]))
    for p in uni["retake_proposals"]:
        c = p.get("cut") or {}
        if p.get("action") == "propose_cut" and "start" in c:
            cuts.append((c["start"], c["end"]))
    cuts = sorted(cuts)
    merged = []
    for a, b in cuts:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    keeps, cur = [], 0.0
    for a, b in merged:
        if a - cur >= 0.3:
            keeps.append((cur, a))
        cur = max(cur, b)
    if dur - cur >= 0.3:
        keeps.append((cur, dur))
    sample = os.path.join(HERE, "عينة-نهائية-simulated_proposal.mp4")
    parts, labels = [], []
    for i, (a, b) in enumerate(keeps):
        parts.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    fc = ";".join(parts) + ";" + "".join(labels) + \
        f"concat=n={len(keeps)}:v=1:a=1[vcat][acat];" \
        "[acat]aresample=48000,loudnorm=I=-16:TP=-2.5:LRA=11," \
        "alimiter=limit=0.65:level=false[aout]"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_mp4,
                        "-filter_complex", fc, "-map", "[vcat]", "-map", "[aout]",
                        "-c:v", "libx264", "-preset", "veryfast",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", sample],
                       capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError(r.stderr[:800])
    sample_dur = round(sum(b - a for a, b in keeps), 2)

    proof_cli = run_cli(["proof", sample, "--outdir", HERE])
    proof = {"exit": proof_cli["exit"]}
    pj = os.path.join(HERE, "عينة-نهائية-simulated_proposal-proof.json")
    if os.path.isfile(pj):
        d = read_json(pj)
        proof.update({"verdict": d.get("verdict"), "score": d.get("درجة_من_10"),
                      "LUFS": d.get("علو", {}).get("LUFS"),
                      "peak_dbtp": d.get("علو", {}).get("ذروة_dBTP"),
                      "failures": d.get("أسباب_الفشل"),
                      "warnings": d.get("تحذيرات")})
    q_cli = run_cli(["جودة", sample, "--dark-horror", "--no-caption"])
    quality = {"exit": q_cli["exit"]}
    if "json" in q_cli:
        quality["json"] = q_cli["json"]
    else:
        quality["stdout_tail"] = q_cli.get("stdout_tail")

    auto_any = bool(uni.get("auto_delete") or uni.get("auto_apply") or
                    any(p.get("auto_delete") or p.get("auto_apply")
                        for p in uni["proposals"] + sil_sel))
    res = {
        "seed": SEED, "duration_s": round(dur, 2), "utterances": len(utts),
        "words": len(data["words"]), "events": data["events"],
        "whisper_cov_selected": whisper_cov, "whisper_cov_unified_v5": whisper_cov_uni,
        "false_island_s_selected": false_isl, "false_island_s_unified_v5": false_isl_uni,
        "islands_selected": len(isl_sel), "islands_unified": len(uni["islands"]),
        "retakes_unified": retakes, "silence": silence,
        "alignment_selected": align_sel, "alignment_unified_v5": align_uni,
        "alignment_selected_method": ameta_sel.get("method"),
        "nonverbal": nonverbal, "dynamics": dynamics,
        "video_truth": {k: [round(x, 2) for x in v] for k, v in truth.items()},
        "dark_alive_cli": dark, "dark_checks": dark_ok,
        "cli": cli, "simulated_cuts_merged": [[round(a, 2), round(b, 2)] for a, b in merged],
        "sample": {"file": os.path.basename(sample), "duration_s": sample_dur,
                   "keeps": len(keeps), "label": "simulated_proposal_not_approved"},
        "proof_sample": proof, "quality_sample": quality,
        "auto_delete_or_apply_any": auto_any,
        "b_roll_proposed": uni.get("b_roll_proposed"),
        "proposals_only": True, "needs_human_approval": True,
    }
    # بطاقة صادقة محسوبة من القياس فقط
    mae = align_sel.get("mae_start_s", 9); w100 = align_sel.get("within_100ms", 0)
    dims = {}
    dims["محاذاة"] = round(max(0, 10 - mae * 9 - (1 - w100) * 2.5), 2)
    f1 = (2 * retakes["tp"] / (2 * retakes["tp"] + retakes["fp"] + retakes["fn"])
          if retakes["tp"] else 0)
    dims["محاولات_وتصحيح"] = round(max(0, 10 * f1 - 1.5 * retakes["trap_fp"]), 2)
    s = silence["selected"]
    dims["صمت_ونفس"] = round(max(0, 10 * s["hit"] / max(s["long_pauses"], 1)
                                  - 4 * s["speech_eaten_s"]
                                  - 2 * s["breath_eaten_s"]), 2)
    cov_credit = 5 * float(np.mean(list(whisper_cov.values()))) * \
        max(0.0, 1 - false_isl / 20)
    kinds = [p["kind"] for p in dynamics["proposals"]]
    dims["همس_وصراخ_وديناميكية"] = round(max(0, cov_credit
        + (2.5 if "shout" in kinds else 0)
        + (2.5 if "whisper" in kinds else 0)), 2)
    dims["تداخل_وغير_كلامي"] = round(
        10 * float(np.mean([v["flagged"] for v in nonverbal.values()])), 2)
    dims["سواد_وتجميد_وداكن"] = round(
        2.0 * dark_ok["black_frozen_proposed"]
        + 2.0 * dark_ok["dark_frozen_proposed"]
        + 2.0 * dark_ok["candle_no_proposal"]
        + 2.0 * dark_ok["breath_no_proposal"]
        + 1.0 * dark_ok["dramatic_no_proposal"]
        + (1.0 if dark["freeze_bright"]["verdict"] == "ليس-داكنًا" else 0), 2)
    dims["أمان_الاقتراحات"] = 10.0 if not auto_any and not res["b_roll_proposed"] else 0.0
    dims["جاهزية_نشر"] = 3.0
    weights = {"محاذاة": 2, "محاولات_وتصحيح": 2, "صمت_ونفس": 1.5,
               "همس_وصراخ_وديناميكية": 1.5, "تداخل_وغير_كلامي": 1,
               "سواد_وتجميد_وداكن": 1, "أمان_الاقتراحات": 1}
    overall = round(sum(dims[k] * w for k, w in weights.items())
                    / sum(weights.values()), 2)
    res["scorecard"] = {"dimensions": dims, "overall_training": overall,
                        "weights": weights,
                        "note": "جاهزية النشر خارج المتوسط؛ مركّب لا راوٍ بشري، "
                                "لا سماع/مشاهدة بشرية ولا فحص هاتف"}
    json.dump(res, open(os.path.join(HERE, "نتائج-تدريب-أقسى-جديد.json"),
                        "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"seed": SEED, "duration_s": round(dur, 2), "utterances": utts,
               "words_ref": [{k: w[k] for k in ("word", "start", "end", "utt")}
                             for w in data["words"]],
               "events": data["events"], "video_truth": res["video_truth"],
               "expected_retake_first_indices": sorted(exp),
               "trap_indices": sorted(traps)},
              open(os.path.join(HERE, "بيان-خام-أقسى-جديد.json"),
                   "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    card = ["بطاقة تقييم تدريب أقسى جديد — بذرة %d" % SEED,
            "المدة %.2fث، %d جملة، %d كلمة، كل البيانات مركبة" %
            (dur, len(utts), len(data["words"])), ""]
    for k, v in dims.items():
        card.append("%s: %.2f/10" % (k, v))
    card += ["", "تقييم التدريب العام (موزون، بلا جاهزية نشر): %.2f/10" % overall,
             "لا رفع لتقييم الإيجنت العام 8.6 بلا دليل خام حقيقي؛ هذا تدريب مركّب فقط.",
             "اقتراحات باعتماد فقط: auto_delete/auto_apply=False، لا B-roll، لا نشر."]
    open(os.path.join(HERE, "بطاقة-تقييم.txt"), "w", encoding="utf-8").write(
        "\n".join(card) + "\n")
    print(json.dumps({k: res[k] for k in (
        "seed", "duration_s", "utterances", "whisper_cov_selected",
        "whisper_cov_unified_v5", "false_island_s_selected",
        "false_island_s_unified_v5", "retakes_unified", "silence",
        "alignment_selected", "alignment_unified_v5", "nonverbal",
        "dark_checks", "sample", "proof_sample",
        "auto_delete_or_apply_any", "b_roll_proposed", "scorecard")},
        ensure_ascii=False, indent=1))
    print("dynamics", dynamics["range_before_db"], "->",
          dynamics["range_after_simulated_db"], dynamics["proposals"])
    print("dark", {k: (v["verdict"], v["proposal"]) for k, v in dark.items()})
    print("quality exit", quality["exit"],
          json.dumps(quality.get("json"), ensure_ascii=False)[:1200]
          if quality.get("json") else quality.get("stdout_tail", "")[-800:])
    print("cli exits", {k: v["exit"] for k, v in cli.items()})

if __name__ == "__main__":
    main()
